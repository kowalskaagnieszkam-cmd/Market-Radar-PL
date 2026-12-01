import json, urllib.request, datetime, re, pathlib
today=datetime.date.today()
p=pathlib.Path('report.json')
old=json.loads(p.read_text()) if p.exists() else {'items':[]}
items={x['url']:x for x in old['items']}
def get(url):
    with urllib.request.urlopen(url,timeout=45) as r: return json.load(r)
for year in {today.year,(today-datetime.timedelta(days=90)).year}:
    data=get(f'https://api.sejm.gov.pl/eli/acts/DU/{year}')
    for x in data.get('items',[]):
        title=x.get('title','')
        t=title.lower()
        if not re.search(r'akcyz|tytoni|nikotyn|papieros|alkohol|trzeźwoś|wyrobów nowatorskich',t): continue
        date=x.get('announcementDate') or x.get('promulgation') or ''
        if date and date[:10] < (today-datetime.timedelta(days=365)).isoformat(): continue
        category='Saszetki' if 'saszet' in t else 'Vaping' if 'elektroniczn' in t else 'Alkohol' if re.search('alkohol|trzeźwoś',t) else 'Tobacco' if re.search('tytoni|nikotyn|papieros',t) else 'Wszystkie'
        url='https://eli.gov.pl/eli/DU/'+str(year)+'/'+str(x['pos'])+'/ogl'
        items[url]={'category':category,'date':date,'title':title,'summary':'Akt opublikowany w Dzienniku Ustaw. Zakres zmian i przepisy przejściowe wymagają analizy pełnego tekstu.','effective':x.get('entryIntoForce') or 'sprawdź treść aktu','url':url}
p.write_text(json.dumps({'updated':datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='minutes'),'items':sorted(items.values(),key=lambda x:x['date'],reverse=True)},ensure_ascii=False,indent=2))
