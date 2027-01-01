import datetime as dt
import io
import unittest
import urllib.error
from email.message import Message
from unittest.mock import patch

import monitor as m

NOW = dt.datetime(2026, 12, 10, 9, tzinfo=dt.timezone.utc)
TITLE = "Projekt ustawy o wychowaniu w trzeźwości i przeciwdziałaniu alkoholizmowi"
ELI_URL = "https://eli.gov.pl/eli/DU/2026/1540/ogl"
OLD_TIME = "2026-12-10T01:53:00+00:00"


def api(urls, valid):
    url = urls[0]
    if url.endswith("/acts/DU/2026"):
        result = {"count": 1, "items": [{"pos": 1540, "title": "Zmiana akcyzy alkoholu",
                                         "promulgation": "2026-11-23"}]}
    elif url.endswith("/acts/DU/2025"):
        result = {"count": 1, "items": [{"pos": 988, "title": "Rozporządzenie w sprawie stawek"}]}
    elif url.endswith("/acts/DU/2025/988"):
        result = {"address": "WDU20250000988", "title": "Rozporządzenie w sprawie stawek",
                  "status": "obowiązujący"}
    elif url.endswith("/acts/DU/2026/1540"):
        result = {"address": "WDU20260001540", "title": "Zmiana akcyzy alkoholu",
                  "status": "obowiązujący", "entryIntoForce": "2027-01-01"}
    elif url.endswith("/sejm/term"):
        result = [{"num": 10, "current": True}, {"num": 11, "current": False}]
    elif url.endswith("/prints"):
        result = [{"number": "19", "title": TITLE, "deliveryDate": "2025-02-01"},
                  {"number": "2007", "title": TITLE, "deliveryDate": "2025-11-21"},
                  {"number": "2007-A", "title": TITLE, "deliveryDate": "2026-03-01"}]
    elif "/processes?" in url:
        result = [{"number": "19", "title": TITLE, "processStartDate": "2025-01-01",
                   "changeDate": "2026-12-08T12:00:00"}]
    else:
        number = url.rsplit("/", 1)[1]
        stages = [{"stageName": "Przekazano do podpisu", "date": "2026-11-20"},
                  {"stageName": "Prezydent podpisał ustawę", "stageType": "PresidentSignature", "date": "2026-12-07"},
                  {"stageName": "Uchwalono", "stageType": "End"}]
        if number == "3155":
            stages += [{"stageName": "Skierowano do komisji po wecie", "date": "2026-12-08"}]
        result = {"number": number, "title": TITLE, "changeDate": "2026-11-20", "passed": True,
                  "processStartDate": "2025-09-10", "stages": stages}
    if not valid(result):
        raise AssertionError(f"Bad fixture: {url} {result}")
    return result


class ReportTests(unittest.TestCase):
    def test_complete_run_preserves_age_independent_processes_and_records_actual_stage(self):
        new = m.build_report({"items": []}, api, NOW)
        records = {x["url"]: x for x in new["items"]}
        self.assertEqual(new["health"], "ok")
        self.assertEqual(new["last_success_at"], new["last_attempt_at"])
        self.assertEqual(new["sejm_term"], 10)
        self.assertEqual(records[ELI_URL]["effective"], "2027-01-01")
        fee = records["https://eli.gov.pl/eli/DU/2025/988/ogl"]
        self.assertEqual(fee["category"], "Napoje")
        self.assertIn("5 zł/kg", fee["milestones"][0]["summary"])
        self.assertIn(m.project_url(10, "19"), records)
        self.assertIn(m.project_url(10, "2007-A"), records)
        alcohol = records[m.project_url(10, "2007")]
        self.assertEqual(alcohol["date"], "2025-11-21")
        self.assertEqual(alcohol["process_updated"], "2026-12-07")
        self.assertIn("Potwierdź", alcohol["process_status"])
        self.assertIn("po wecie", records[m.project_url(10, "3155")]["process_status"])

    def test_failed_term_and_act_do_not_overwrite_recent_data(self):
        def partial(urls, valid):
            url = urls[0]
            if url.endswith("/sejm/term") or url.endswith("/1540"):
                raise m.SourceError("HTTP 503")
            return api(urls, valid)
        old_item = {"kind": "act", "title": "Stawka", "url": ELI_URL, "last_verified": "2026-12-09"}
        new = m.build_report({"items": [old_item], "updated": OLD_TIME, "errors": []}, partial, NOW)
        records = {x["url"]: x for x in new["items"]}
        self.assertEqual(new["health"], "incomplete")
        self.assertEqual(new["last_success_at"], OLD_TIME)
        self.assertNotEqual(new["last_attempt_at"], OLD_TIME)
        self.assertEqual(new["sources"]["sejm_processes"]["status"], "incomplete")
        self.assertEqual(records[ELI_URL], old_item)
        self.assertIn(m.project_url(10, "2007"), records)
        self.assertTrue(all("term is not defined" not in msg for msg in new["errors"]))

    def test_legacy_partial_without_known_success_does_not_invent_date(self):
        def fail(urls, valid):
            raise m.SourceError("HTTP 503")
        old = {"items": [{"url": ELI_URL, "title": "Akt"}], "updated": OLD_TIME, "errors": ["503"]}
        new = m.build_report(old, fail, NOW)
        self.assertIsNone(new["last_success_at"])
        self.assertIn(old["items"][0], new["items"])
        reference = next(x for x in new["items"] if x.get("category") == "Napoje")
        self.assertEqual(reference["milestones"][0]["date"], "2027-01-01")
        self.assertEqual(reference["effective"], "")


class RolloverTests(unittest.TestCase):
    JANUARY = dt.datetime(2026, 12, 31, 23, 30, tzinfo=dt.timezone.utc)
    FEE = "https://eli.gov.pl/eli/DU/2025/988/ogl"
    FEE_PATH = "/acts/DU/2025/988"

    def january_api(self, checked, fail_detail=False):
        def fetch(urls, valid):
            url = urls[0]
            checked.append(url)
            if url.endswith("/acts/DU/2027"):
                row = {"count": 0, "items": []}
                self.assertTrue(valid(row))
                return row
            if fail_detail and url.endswith(self.FEE_PATH):
                raise m.SourceError("HTTP 503")
            return api(urls, valid)
        return fetch

    def test_january_fetches_pinned_act_without_loading_its_archived_index(self):
        checked = []
        report = m.build_report({"items": []}, self.january_api(checked), self.JANUARY)
        fee = next(x for x in report["items"] if x["url"] == self.FEE)
        self.assertEqual(fee["last_verified"], "2027-01-01")
        self.assertEqual(fee["milestones"][0]["date"], "2027-01-01")
        self.assertEqual(sum(u.endswith(self.FEE_PATH) for u in checked), 1)
        self.assertFalse(any(u.endswith("/acts/DU/2025") for u in checked))
        self.assertEqual(report["health"], "ok")

    def test_january_pinned_act_failure_keeps_old_verification_and_marks_eli_incomplete(self):
        old = m.build_report({"items": []}, api, NOW)
        checked = []
        report = m.build_report(old, self.january_api(checked, fail_detail=True), self.JANUARY)
        fee = next(x for x in report["items"] if x["url"] == self.FEE)
        self.assertEqual(fee["last_verified"], "2026-12-10")
        self.assertEqual(report["sources"]["eli"]["status"], "incomplete")
        self.assertEqual(report["sources"]["sejm_processes"]["status"], "ok")
        self.assertEqual(report["last_success_at"], old["last_success_at"])
        self.assertNotEqual(report["last_attempt_at"], old["last_attempt_at"])
        self.assertIn("HTTP 503", report["errors"][0])


class FetchTests(unittest.TestCase):
    class Response(io.BytesIO):
        status = 200
        def __init__(self, content, content_type):
            super().__init__(content)
            self.headers = Message()
            self.headers["content-type"] = content_type

    @patch.object(m.time, "sleep", return_value=None)
    def test_http_and_html_response_trigger_verified_official_fallback(self, sleep):
        primary, fallback = ("https://eli.gov.pl/api/acts/DU/2026", "https://api.sejm.gov.pl/eli/acts/DU/2026")
        with patch.object(m.urllib.request, "urlopen", side_effect=[
            urllib.error.HTTPError(primary, 503, "Service Unavailable", {}, None),
            self.Response(b"<html>not an official report</html>", "text/html"),
            self.Response(b'{"items":[]}', "application/json"),
        ]) as open_:
            self.assertEqual(m.get_json((primary, fallback), lambda x: isinstance(x, dict)), {"items": []})
        self.assertEqual([x.args[0].full_url for x in open_.call_args_list], [primary, primary, fallback])

    @patch.object(m.time, "sleep", return_value=None)
    def test_invalid_json_and_wrong_structure_never_count_as_success(self, sleep):
        url = "https://eli.gov.pl/api/acts/DU/2026"
        with patch.object(m.urllib.request, "urlopen", side_effect=[
            self.Response(b"not-json", "application/json"),
            self.Response(b'{"other":[]}', "application/json"),
            self.Response(b'{"wrong":[]}', "application/json"),
        ]):
            with self.assertRaisesRegex(m.SourceError, "struktura"):
                m.get_json((url,), lambda x: "items" in x)


if __name__ == "__main__":
    unittest.main()
