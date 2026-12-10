"""Generate the public report. Each source can fail without erasing its last entries."""
import argparse
import concurrent.futures
import datetime as dt
import http.client
import json
import pathlib
import random
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from zoneinfo import ZoneInfo

SEJM = "https://api.sejm.gov.pl/sejm"
ELI_HOSTS = ("https://eli.gov.pl/api", "https://api.sejm.gov.pl/eli")
SOURCES = ("eli", "sejm_prints", "sejm_processes")
LABELS = {"eli": "ELI / Dziennik Ustaw", "sejm_prints": "Sejm – druki",
          "sejm_processes": "Sejm – przebieg prac"}
TRACKED = {10: {"2007", "2010", "2362", "3155", "3310"}}
TRACKED_ACTS = {(2025, 988)}  # Zbiórka opakowań po napojach: tytuł aktu nie podaje produktów.
PROCESS_PAGE_SIZE = 100
PROCESS_PAGE_LIMIT = 10
DATE = re.compile(r"\d{4}-\d{2}-\d{2}")


class SourceError(Exception):
    pass


def get_json(urls, valid):
    """Retry transient errors, validate JSON/schema, then try the official mirror."""
    issues = []
    for url in urls:
        label = urllib.parse.urlsplit(url)
        path = label.netloc + label.path
        req = urllib.request.Request(url, headers={"User-Agent": "MarketRadarPL/3.2",
                                                  "Accept": "application/json"})
        attempts = 2 if len(urls) > 1 else 3
        for attempt in range(attempts):
            retry = True
            try:
                with urllib.request.urlopen(req, timeout=12) as response:
                    content_type = response.headers.get_content_type()
                    if content_type not in {"application/json", "text/json"} and not content_type.endswith("+json"):
                        raise SourceError(f"HTTP {response.status}, typ {content_type}, oczekiwano JSON")
                    try:
                        value = json.load(response)
                    except (ValueError, UnicodeError) as error:
                        raise SourceError(f"HTTP {response.status}, niepoprawny JSON") from error
                if not valid(value):
                    raise SourceError("nieoczekiwana struktura odpowiedzi")
                return value
            except urllib.error.HTTPError as error:
                message = f"HTTP {error.code}"
                retry = error.code in {408, 425, 429} or 500 <= error.code < 600
            except (OSError, http.client.HTTPException, SourceError) as error:
                message = str(error) or type(error).__name__
            note = f"{path}: {message}"
            print(f"Próba {attempt + 1}: {note}", file=sys.stderr, flush=True)
            if not retry:
                break
            if attempt + 1 < attempts:
                time.sleep(2**attempt + random.uniform(0, .5))
        issues.append(note)
    raise SourceError(" / ".join(issues))


def date_only(value):
    value = value[:10] if isinstance(value, str) else ""
    if DATE.fullmatch(value):
        try:
            return dt.date.fromisoformat(value).isoformat()
        except ValueError:
            pass
    return ""


def object_list(value):
    return isinstance(value, list) and all(isinstance(row, dict) for row in value)


def has_titles(rows, key):
    number = r"\d+" if key == "pos" else r"\d+(?:-[A-Za-z0-9]+)*"
    return object_list(rows) and all(re.fullmatch(number, str(row.get(key, ""))) and
                                     isinstance(row.get("title"), str) for row in rows)


def relevant(title):
    core = r"akcyz|tytoni|nikotyn|papieros|alkohol|trzeźwoś|wyrobów nowatorskich|banderol"
    beverages = r"system[uie]? kaucyjn|opłat[ayę] produktow|opakowań po napojach"
    excluded = r"paliw|energii elektrycznej|samochod|olejów napędowych"
    return bool(re.search(beverages, title, re.I) or (
        re.search(core, title, re.I) and (
            not re.search(excluded, title, re.I) or
            re.search(r"tytoni|alkohol|nikotyn|papieros", title, re.I))))


def category(title):
    title = title.lower()
    for name, pattern in (("Saszetki", r"saszet"), ("Vaping", r"elektroniczn"),
                          ("Alkohol", r"alkohol|trzeźwoś"), ("Tobacco", r"tytoni|nikotyn|papieros"),
                          ("Napoje", r"kaucyjn|produktow|opakowań po napojach")):
        if re.search(pattern, title):
            return name
    return "Akcyza"


def get_eli(path, valid, fetch):
    return fetch(tuple(host + path for host in ELI_HOSTS), valid)


def collect_eli(items, today, fetch, warn):
    jobs = {}
    for year in (today.year, today.year - 1):
        try:
            index = get_eli(f"/acts/DU/{year}", lambda v: isinstance(v, dict) and
                            has_titles(v.get("items"), "pos") and v.get("count") == len(v["items"]), fetch)
            for row in index["items"]:
                id_ = (year, int(row["pos"]))
                if id_ in TRACKED_ACTS or relevant(row["title"]):
                    jobs[id_] = row
        except SourceError as error:
            warn("eli", str(error))

    # Explicitly watched acts are checked even after a year rollover or a failed index.
    for id_ in sorted(TRACKED_ACTS):
        jobs.setdefault(id_, {})

    def resolve(job):
        (year, pos), row = job
        address = f"WDU{year}{pos:07d}"
        url = f"https://eli.gov.pl/eli/DU/{year}/{pos}/ogl"
        try:
            detail = get_eli(f"/acts/DU/{year}/{pos}", lambda v: isinstance(v, dict)
                             and v.get("address") == address and isinstance(v.get("title"), str)
                             and bool(v["title"].strip()), fetch)
        except SourceError as error:
            return url, row, None, str(error), (year, pos)
        return url, row, detail, "", (year, pos)

    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        for url, row, detail, error, id_ in pool.map(resolve, jobs.items()):
            if error:
                warn("eli", error)
                if url in items or not row:
                    continue
            fields = detail or {}
            items[url] = {
                "category": "Napoje" if id_ in TRACKED_ACTS else category(fields.get("title") or row["title"]),
                "date": date_only(fields.get("promulgation") or row.get("promulgation")),
                "title": fields.get("title") or row["title"],
                "summary": ("Akt opublikowany. Przepisy przejściowe wymagają analizy tekstu."
                            if detail else "Akt w wykazie ELI. Trwa weryfikacja szczegółów."),
                "effective": date_only(fields.get("entryIntoForce") or row.get("entryIntoForce")),
                "url": url, "kind": "act", "legal_status": fields.get("status") or row.get("status") or "",
                "last_verified": today.isoformat() if detail else None,
            }



def add_beverage_reference(items):
    # This is the verified published schedule, not an estimate or a draft rate.
    url = "https://eli.gov.pl/eli/DU/2025/988/ogl"
    record = items.setdefault(url, {
        "category": "Napoje", "kind": "act", "url": url, "date": "2025-07-24", "effective": "",
        "title": "Tekst jednolity rozporządzenia w sprawie stawek opłat produktowych dla opakowań",
        "legal_status": "obowiązujący", "last_verified": "2026-12-10",
    })
    record["category"] = "Napoje"
    record["summary"] = (
        "Opłata produktowa za niedobór zbiórki opakowań po napojach, nie kaucja dla klienta. "
        "Stawki z załącznika, tabela 3; przed zastosowaniem sprawdź ewentualne późniejsze zmiany."
    )
    if record.get("legal_status") == "obowiązujący":
        record["milestones"] = [{
            "date": "2027-01-01",
            "title": "Zmiana stawki opłaty za niedobór zbiórki opakowań po napojach",
            "summary": ("Według opublikowanej tabeli: 1 → 5 zł/kg dla objętych plastikowych butelek "
                        "jednorazowych do 3 l i metalowych puszek do 1 l; 0,05 → 0,25 zł/kg dla objętych "
                        "szklanych butelek wielokrotnego użytku do 1,5 l. To nie zmiana kaucji."),
            "url": "https://eli.gov.pl/api/acts/DU/2025/988/text/I/D20250988.pdf#page=3",
        }]
    else:
        record.pop("milestones", None)


def project_url(term, number):
    return f"{SEJM}/term{term}/prints/{number}"


def update_project(items, term, number, title, date, today, from_print=False):
    url = project_url(term, number)
    if url not in items:
        items[url] = {
            "category": "Napoje" if (term, number) in {(10, "3155"), (10, "3310")} else category(title),
            "date": date, "title": title, "summary": "Projekt. Nie jest podstawą do stosowania nowych przepisów.",
            "effective": "", "url": url, "kind": "project", "legal_status": "druk sejmowy",
        }
    record = items[url]
    if from_print:
        record.update(title=title, date=date or record.get("date", ""))
    record["last_verified"] = today.isoformat()
    return record


def process_fields(row, detailed):
    # 'passed' is not proof of signature, publication or current law (e.g. a later veto).
    if row.get("ELI"):
        return "Sejm wskazuje publikację. Datę wejścia w życie sprawdź w Dzienniku Ustaw.", date_only(row.get("changeDate"))
    if detailed:
        dated = [(date_only(stage.get("date")), index, stage) for index, stage in enumerate(row["stages"])
                 if date_only(stage.get("date")) and stage.get("stageName")]
        if dated:
            date, _, stage = max(dated)
            name = stage["stageName"]
            if stage.get("stageType") == "PresidentSignature":
                return "Sejm odnotował podpis. Potwierdź w Kancelarii Prezydenta lub Dzienniku Ustaw.", date
            if stage.get("decision"):
                name += f" ({stage['decision']})"
            return "Według Sejmu: " + name, date
    return "Bieżący etap sprawdź w przebiegu prac Sejmu.", date_only(row.get("changeDate") or row.get("processStartDate"))


def record_process(items, term, row, today, detailed=False):
    number = str(row["number"])
    item = update_project(items, term, number, row["title"],
                          date_only(row.get("processStartDate")), today)
    item["process_url"] = f"{SEJM}/term{term}/processes/{number}"
    # A list response has no dated stages; don't overwrite a recent detailed status.
    process_status, process_updated = process_fields(row, detailed)
    if detailed or not item.get("process_detail_verified") or row.get("ELI"):
        item.update(process_status=process_status, process_updated=process_updated,
                    process_eli=row.get("ELI"))
    if detailed:
        item["process_detail_verified"] = today.isoformat()


def collect_sejm(items, today, fetch, warn, previous_term):
    cutoff = (today - dt.timedelta(days=365)).isoformat()
    term = None
    try:
        terms = fetch((f"{SEJM}/term",), lambda v: object_list(v) and
                      sum(isinstance(x.get("num"), int) and x.get("current") is True for x in v) == 1)
        term = next(x["num"] for x in terms if x.get("current") is True and isinstance(x.get("num"), int))
    except SourceError as error:
        warn("sejm_prints", str(error))
        warn("sejm_processes", "Nie potwierdzono bieżącej kadencji Sejmu.")
        term = previous_term if isinstance(previous_term, int) else None

    if term:
        try:
            prints = fetch((f"{SEJM}/term{term}/prints",), lambda v: bool(v) and has_titles(v, "number"))
            for row in prints:
                number = str(row["number"])
                date = date_only(row.get("deliveryDate"))
                watched = number in TRACKED.get(term, set())
                if watched or (relevant(row["title"]) and date >= cutoff):
                    update_project(items, term, number, row["title"], date, today, from_print=True)
        except SourceError as error:
            warn("sejm_prints", str(error))
        try:
            for page in range(PROCESS_PAGE_LIMIT):
                query = f"offset={page * PROCESS_PAGE_SIZE}&limit={PROCESS_PAGE_SIZE}&sort_by=-lastModified"
                rows = fetch((f"{SEJM}/term{term}/processes?{query}",),
                             lambda v: has_titles(v, "number") and len(v) <= PROCESS_PAGE_SIZE
                             and (page > 0 or bool(v)))
                for row in rows:
                    number = str(row["number"])
                    date = date_only(row.get("changeDate") or row.get("processStartDate"))
                    # A project may have a recent stage even if its print was excluded by age.
                    if number in TRACKED.get(term, set()) or (relevant(row["title"]) and date >= cutoff):
                        record_process(items, term, row, today)
                if len(rows) < PROCESS_PAGE_SIZE:
                    break
        except SourceError as error:
            warn("sejm_processes", str(error))

    # Watch priority projects even when a print is old, pagination or term lookup fails.
    for watched_term, numbers in TRACKED.items():
        for number in sorted(numbers):
            try:
                row = fetch((f"{SEJM}/term{watched_term}/processes/{number}",),
                            lambda v: isinstance(v, dict) and str(v.get("number")) == number and
                            isinstance(v.get("title"), str) and object_list(v.get("stages")))
                record_process(items, watched_term, row, today, detailed=True)
            except SourceError as error:
                warn("sejm_processes", str(error))
    return term


def instant(now):
    return now.astimezone(dt.timezone.utc).isoformat(timespec="seconds")


def safe_time(value):
    if not isinstance(value, str):
        return None
    try:
        stamp = dt.datetime.fromisoformat(value)
        return value if stamp.tzinfo else None
    except ValueError:
        return None


def build_report(old, fetch=get_json, now=None):
    now = now or dt.datetime.now(dt.timezone.utc)
    today = now.astimezone(ZoneInfo("Europe/Warsaw")).date()
    # Do not mutate the snapshot used as the fallback.
    items = {x["url"]: dict(x) for x in old["items"]}
    errors = {key: [] for key in SOURCES}

    def warn(key, message):
        errors[key].append(message)
        print(f"{LABELS[key]}: {message}", file=sys.stderr, flush=True)

    collect_eli(items, today, fetch, warn)
    add_beverage_reference(items)
    term = collect_sejm(items, today, fetch, warn, old.get("sejm_term"))
    attempted = instant(now)
    legacy_success = safe_time(old.get("updated")) if old.get("errors") == [] else None
    old_success = safe_time(old.get("last_success_at")) or legacy_success
    sources = {}
    for key in SOURCES:
        failures = errors[key]
        previous = old.get("sources", {}).get(key, {})
        sources[key] = {"status": "incomplete" if failures else "ok",
                        "last_success_at": (safe_time(previous.get("last_success_at")) or old_success)
                        if failures else attempted,
                        "error_count": len(failures)}
    complete = not any(errors.values())
    return {
        "updated": attempted,  # Previous clients sort this as report publication time, not source freshness.
        "last_attempt_at": attempted,
        "last_success_at": attempted if complete else old_success,
        "health": "ok" if complete else "incomplete",
        "sources": sources,
        "sejm_term": term,
        "errors": [f"{LABELS[key]}: {message}" for key in SOURCES for message in errors[key]],
        "items": sorted(items.values(), key=lambda x: (x.get("date") or "", x["url"]), reverse=True),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", type=pathlib.Path, default=pathlib.Path("report.json"))
    args = parser.parse_args()
    path = args.report
    old = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"items": []}
    report = build_report(old)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)
    print(f"Raport: {len(report['items'])} wpisów, stan: {report['health']}, błędy: {len(report['errors'])}")


if __name__ == "__main__":
    main()
