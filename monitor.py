import json, urllib.request, urllib.parse, datetime, re, pathlib, concurrent.futures
today=datetime.date.today()
p=pathlib.Path('report.json')
old=json.loads(p.read_text()) if p.exists() else {'items':[]}
items={x['url']:x for x in old['items']}
errors=[]
def get(url):
    req=urllib.request.Request(url,headers={'User-Agent':'MarketRadarPL/3.1','Accept':'application/json'})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req,timeout=20) as r: return json.load(r)
        except (OSError, ValueError):
            if attempt == 2: raise
            import time
            time.sleep(2**attempt)
def relevant(t):
    return bool(re.search(r'akcyz|tytoni|nikotyn|papieros|alkohol|trzeźwoś|wyrobów nowatorskich|banderol',t,re.I)) and not (re.search(r'paliw|energii elektrycznej|samochod|olejów napędowych',t,re.I) and not re.search(r'tytoni|alkohol|nikotyn|papieros',t,re.I))
def category(t):
    t=t.lower()
    return 'Saszetki' if 'saszet' in t else 'Vaping' if 'elektroniczn' in t else 'Alkohol' if re.search('alkohol|trzeźwoś',t) else 'Tobacco' if re.search('tytoni|nikotyn|papieros',t) else 'Akcyza'
def act(year,x):
    title=x.get('title','')
    url=f"https://eli.gov.pl/eli/DU/{year}/{x['pos']}/ogl"
    try: detail=get(f"https://api.sejm.gov.pl/eli/acts/DU/{year}/{x['pos']}")
    except Exception as e:
        errors.append('ELI szczegóły '+url+': '+str(e))
        if url in items: return items[url]
        detail={}
    return {'category':category(title),'date':x.get('promulgation') or x.get('announcementDate') or '', 'title':title,'summary':'Akt opublikowany. Przepisy przejściowe wymagają analizy tekstu.','effective':detail.get('entryIntoForce') or x.get('entryIntoForce') or 'do weryfikacji','url':url,'kind':'act','legal_status':detail.get('status') or x.get('status') or 'do weryfikacji','last_verified':today.isoformat() if detail else None}
jobs=[]
for year in {today.year,(today-datetime.timedelta(days=365)).year}:
    try:
        for x in get(f'https://api.sejm.gov.pl/eli/acts/DU/{year}').get('items',[]):
            if relevant(x.get('title','')): jobs.append((year,x))
    except Exception as e: errors.append('ELI '+str(year)+': '+str(e))
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
    for x in pool.map(lambda z:act(*z),jobs): items[x['url']]=x
try:
    terms=get('https://api.sejm.gov.pl/sejm/term')
    term=max(x['num'] for x in terms)
    prints=get(f'https://api.sejm.gov.pl/sejm/term{term}/prints')
    for x in prints:
        title=x.get('title','')
        date=x.get('deliveryDate') or ''
        if not relevant(title) or (date and date[:10]<(today-datetime.timedelta(days=365)).isoformat()): continue
        url=f"https://api.sejm.gov.pl/sejm/term{term}/prints/{x['number']}"
        items[url]={'category':category(title),'date':date,'title':title,'summary':'Druk sejmowy. Aktualny etap i wynik procesu wymagają sprawdzenia.','effective':'nie ustalono','url':url,'kind':'project','legal_status':'druk sejmowy','last_verified':today.isoformat()}
except Exception as e: errors.append('Sejm: '+str(e))
try:
    # Oficjalny endpoint procesów: https://api.sejm.gov.pl/sejm.html#proces-legislacyjny
    for offset in range(0, 1000, 100):
        processes=get(f'https://api.sejm.gov.pl/sejm/term{term}/processes?offset={offset}&limit=100&sort_by=-lastModified')
        if not isinstance(processes,list): raise ValueError('Nieoczekiwany format listy procesów')
        for x in processes:
            title=x.get('title','')
            if not relevant(title) or not x.get('number'): continue
            date=(x.get('changeDate') or x.get('processStartDate') or '')[:10]
            if date and date<(today-datetime.timedelta(days=365)).isoformat(): continue
            url=f"https://api.sejm.gov.pl/sejm/term{term}/prints/{x['number']}"
            if url not in items: continue
            record=items[url]
            record['process_url']=f"https://api.sejm.gov.pl/sejm/term{term}/processes/{x['number']}"
            record['process_updated']=date
            record['process_status']='Opublikowano akt — sprawdź tekst' if x.get('ELI') else 'Uchwalono według danych Sejmu — sprawdź dalszy etap' if x.get('passed') is True else 'Etap wymaga weryfikacji'
            record['process_eli']=x.get('ELI')
        if len(processes)<100: break
except Exception as e: errors.append('Sejm procesy: '+str(e))
items={k:v for k,v in items.items() if relevant(v['title'])}
tmp=p.with_suffix('.tmp')
tmp.write_text(json.dumps({'updated':datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='minutes'),'errors':errors,'items':sorted(items.values(),key=lambda x:x.get('date') or '',reverse=True)},ensure_ascii=False,indent=2))
tmp.replace(p)
if errors: print('Source warnings:',errors)
