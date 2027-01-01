const $=id=>document.getElementById(id);
const tabs=['Dashboard','Tobacco','Vaping','Saszetki','Alkohol','Legislacja','Akcyza','Stara akcyza','Granice','Rynek','Kalendarz','Archiwum','Źródła'];
const categories=['Tobacco','Vaping','Saszetki','Alkohol','Napoje','Akcyza'];
const alcoholRates=[['Alkohol etylowy','hl czystego alkoholu 100% vol.',8391,10109],['Piwo','hl × °Plato',11.47,13.82],['Wino','hl wyrobu',233,280.83],['Cydr / perry ≤5% (właściwe CN)','hl wyrobu',97,116.40],['Pozostałe napoje fermentowane','hl wyrobu',233,280.83],['Wyroby pośrednie','hl wyrobu',467,562.93]];
function rates(){let p=panel('Alkohol — stawki standardowe według aktów źródłowych');p.append(el('p','Stan zweryfikowany 2 grudnia 2026. Stawki 2027 od 1 stycznia; szczególne ulgi i klasyfikację CN sprawdź osobno.'));table(p,['Produkt','PLN za','2026','2027','Różnica'],alcoholRates.map(([n,u,a,b])=>[n,u,a.toFixed(2),b.toFixed(2),(b-a).toFixed(2)+' ('+((b/a-1)*100).toFixed(1)+'%)']));p.append(link('2026 — Dz.U. 2026 poz. 412, art. 165a i art. 96','https://eli.gov.pl/eli/DU/2026/412/ogl'),el('br'),link('2027 — Dz.U. 2026 poz. 1540, art. 1 i 5','https://eli.gov.pl/eli/DU/2026/1540/ogl'));let a=panel('Pozostałe stawki — zakres weryfikacji');a.append(el('p','Niepełna tabela. Dla tytoniu i nikotyny sprawdź aktualne artykuły ustawy i stawki minimalne; dla urządzeń także datę rozpoczęcia stosowania nowych zasad.'),link('Dz.U. 2026 poz. 1398 — zmiany vaping','https://eli.gov.pl/eli/DU/2026/1398/ogl'),el('br'),link('Stawki MF',refs[5][1]))}
let data=[],report=null,tab='Dashboard',month=new Date(),visible=[];
const el=(tag,text,cls)=>{let e=document.createElement(tag);if(text!=null)e.textContent=text;if(cls)e.className=cls;return e};
const link=(text,url)=>{let a=el('a',text);try{const u=new URL(url);if(u.protocol==='https:'){a.href=u.href;a.target='_blank';a.rel='noopener noreferrer'}}catch{}return a};
const day=n=>typeof n==='string'&&/^\d{4}-\d{2}-\d{2}$/.test(n)&&!isNaN(Date.parse(n));
const today=()=>new Intl.DateTimeFormat('sv-SE',{timeZone:'Europe/Warsaw'}).format(new Date());
const fmt=d=>day(d)?d:'Nie ustalono';
const recent=(d,n)=>day(d)&&Date.parse(d)<=Date.parse(today())&&Date.parse(today())-Date.parse(d)<n*86400000;
function classify(x){let t=x.title.toLowerCase(),a=new Set([x.category]);for(const [c,r] of [['Tobacco',/tytoni|papieros|nowatorsk/],['Vaping',/elektroniczn|waporyzac|vaping/],['Saszetki',/saszet|nikotyn/],['Alkohol',/alkohol|trzeźwoś|piw|win[ao]/],['Napoje',/kaucyjn|opakowań po napojach/],['Akcyza',/akcyz/],['Stara akcyza',/banderol|znak.?.? akcyzy|legalizac/],['Granice',/przewoz|przewóz|import|celn/]])if(r.test(t))a.add(c);if(x.url.endsWith('/2026/1398/ogl')){a.add('Vaping');a.add('Stara akcyza')}if(x.url.endsWith('/2026/1540/ogl'))a.add('Alkohol');return [...a].filter(Boolean)}
function normalize(j){if(!j||!Array.isArray(j.items)||!Number.isFinite(Date.parse(j.updated)))throw Error('Niepoprawny raport');const m=new Map();for(const x of j.items){if(!x||typeof x.title!=='string'||typeof x.url!=='string')continue;m.set(x.url,{...x,cats:classify(x)})}return [...m.values()]}
function status(x){if(x.kind==='project')return 'Druk sejmowy — etap do weryfikacji';if(x.kind==='news')return 'Informacja źródłowa';if(day(x.effective)&&x.effective>today())return 'Akt opublikowany — przyszła data ogólna';return 'Akt opublikowany — sprawdź status i zakres'}
function panel(title){let a=el('section');a.append(el('h3',title));$('special').append(a);return a}
function table(parent,headers,rows){let s=el('div',null,'scroll'),t=el('table'),h=el('tr');headers.forEach(v=>h.append(el('th',v)));t.append(h);rows.forEach(row=>{let tr=el('tr');row.forEach(v=>{let td=el('td');v instanceof Node?td.append(v):td.textContent=v;tr.append(td)});t.append(tr)});s.append(t);parent.append(s)}
const refs=[['ELI / Dziennik Ustaw','https://eli.gov.pl/'],['Sejm','https://www.sejm.gov.pl/'],['RCL','https://legislacja.gov.pl/'],['Senat','https://www.senat.gov.pl/'],['Prezydent','https://www.prezydent.pl/'],['MF — stawki','https://podatki.gov.pl/akcyza/stawki-podatkowe'],['Ministerstwo Zdrowia','https://www.gov.pl/web/zdrowie'],['KAS','https://www.gov.pl/web/kas'],['EUR-Lex','https://eur-lex.europa.eu/'],['GUS','https://stat.gov.pl/'],['Eurostat','https://ec.europa.eu/eurostat'],['UOKiK','https://uokik.gov.pl/']];
const sourceLabels={eli:'ELI / Dziennik Ustaw',sejm_prints:'Sejm: druki',sejm_processes:'Sejm: przebieg prac'};
function dateTime(value){return value&&Number.isFinite(Date.parse(value))?new Date(value).toLocaleString('pl-PL',{timeZone:'Europe/Warsaw'}):'Brak zapisu'}
function sources(){
 let p=panel('Źródła i pokrycie');
 if(report?.sources)table(p,['Pobieranie','Ostatni wynik','Ostatni pełny odczyt'],
  Object.entries(sourceLabels).map(([id,name])=>{
   const s=report.sources[id];return [name,s?.status==='ok'?'Pełny odczyt':s?.status==='incomplete'?'Niepełny odczyt':'Brak danych',dateTime(s?.last_success_at)];
  }));
 table(p,['Źródło','Tryb'],refs.map(([n,u],i)=>[link(n,u),i<2?'Pobieranie automatyczne':'Link do samodzielnej weryfikacji']));
 if(report?.errors?.length){let d=el('details',null,'article-detail');d.append(el('summary','Szczegóły błędów pobierania'));let ul=el('ul');for(const error of report.errors)ul.append(el('li',error));d.append(ul);p.append(d)}
}
function calc(){rates();let p=panel('Kalkulator scenariuszowy — akcyza jednostkowa');p.append(el('p','Wprowadź zweryfikowane stawki w tej samej jednostce. Wynik nie obejmuje VAT, marży ani opłat. Dla podstaw mieszanych oblicz składniki oddzielnie.'));let fields=[['Stawka poprzednia (PLN)','old'],['Stawka nowa (PLN)','new'],['Podstawa produktu w jednostkach stawki (np. 0,02 kg)','qty']];for(let [n,id] of fields){let l=el('label',n),i=el('input');i.id=id;i.type='number';i.min='0';i.step='any';l.append(i);p.append(l)}let b=el('button','Oblicz'),out=el('p');p.append(b,out);b.onclick=()=>{let a=fields.map(([,id])=>$(id).valueAsNumber);out.textContent=a.every(v=>Number.isFinite(v)&&v>=0)?'Zmiana na produkt: '+((a[1]-a[0])*a[2]).toLocaleString('pl-PL',{style:'currency',currency:'PLN'})+'; zmiana stawki: '+(a[0]?((a[1]/a[0]-1)*100).toFixed(2)+'%':'nie dotyczy'):'Uzupełnij poprawne wartości.'};p.append(link('Aktualne stawki — Ministerstwo Finansów',refs[5][1]))}
function borders(){let p=panel('UE — orientacyjne progi użytku własnego');p.append(el('p','Nie są to gwarantowane limity przewozu ani zasady handlu. Sprawdź kraj docelowy i zasady przywozu spoza UE.'));table(p,['Produkt','Orientacyjna ilość'],[['Papierosy','800 szt.'],['Cygaretki','400 szt.'],['Cygara','200 szt.'],['Tytoń','1 kg'],['Napoje spirytusowe','10 l'],['Wino wzmacniane','20 l'],['Wino','90 l (maks. 60 l musującego)'],['Piwo','110 l']]);p.append(link('Komisja Europejska — zasady przewozu','https://europa.eu/youreurope/citizens/travel/carry/alcohol-tobacco-cash/index_pl.htm'))}
function eventsOf(x){
 const milestones=Array.isArray(x.milestones)?x.milestones.filter(d=>d&&day(d.date)):[];
 return [...(x.kind==='act'&&day(x.effective)?[{date:x.effective,title:x.title,url:x.url}]:[]),...milestones];
}
function calendar(){
 let p=panel('Kalendarz wejścia w życie i zmian stawek'),nav=el('div',null,'cal-nav'),prev=el('button','Poprzedni'),next=el('button','Następny'),y=month.getFullYear(),m=month.getMonth();
 prev.onclick=()=>{month=new Date(y,m-1,1);render()};next.onclick=()=>{month=new Date(y,m+1,1);render()};
 nav.append(prev,el('strong',month.toLocaleDateString('pl-PL',{month:'long',year:'numeric'})),next);p.append(nav);
 const events=data.flatMap(eventsOf);
 let g=el('div',null,'calendar');
 for(let s of ['Pn','Wt','Śr','Cz','Pt','So','Nd'])g.append(el('strong',s));
 for(let i=0;i<(new Date(y,m,1).getDay()+6)%7;i++)g.append(el('div'));
 for(let d=1;d<=new Date(y,m+1,0).getDate();d++){
  const date=[y,String(m+1).padStart(2,'0'),String(d).padStart(2,'0')].join('-'),a=events.filter(x=>x.date===date);
  let b=el('button',String(d)+(a.length?' · '+a.length:''),'day'+(a.length?' event':''));
  b.disabled=!a.length;b.setAttribute('aria-label',date+(a.length?' — wydarzenia: '+a.length:''));
  b.onclick=()=>{$('caldetails').replaceChildren(...a.map(x=>{const row=el('div');row.append(link(x.title,x.url));if(x.summary)row.append(el('p',x.summary));return row}))};g.append(b);
 }
 p.append(g);let d=el('div');d.id='caldetails';p.append(d);p.append(el('p','Daty cząstkowe i okresy przejściowe wymagają odrębnej weryfikacji.','muted'));
}
function matches(x){let q=$('q').value.toLocaleLowerCase('pl');if(q&&!JSON.stringify(x).toLocaleLowerCase('pl').includes(q))return false;if($('cat').value&&!x.cats.includes($('cat').value))return false;if($('kind').value&&x.kind!==$('kind').value)return false;if($('from').value&&(!day(x.date)||x.date<$('from').value))return false;if($('to').value&&(!day(x.date)||x.date>$('to').value))return false;if(categories.includes(tab)||['Stara akcyza','Granice'].includes(tab))return x.cats.includes(tab);if(tab==='Legislacja')return ['act','project'].includes(x.kind);if(tab==='Rynek')return x.kind==='news';if(tab==='Kalendarz')return eventsOf(x).length>0;return tab!=='Źródła'}
function card(x){
 let a=el('article'),top=el('div',null,'article-top'),tags=el('div'),state=el('span',status(x),'badge '+(x.kind==='project'?'project':day(x.effective)&&x.effective>today()?'warning':'act'));
 tags.append(el('span',x.cats.join(' • '),'badge'));top.append(tags,state);
 let meta=el('div',null,'article-meta');meta.append(el('span','Data: '+fmt(x.date)),el('span','Weryfikacja: '+(x.last_verified||'brak')),el('span','Wejście w życie: '+fmt(x.kind==='act'?x.effective:null)));
 let d=el('details',null,'article-detail');d.append(el('summary','Szczegóły i wpływ na biznes'),el('p',x.summary||'Brak streszczenia źródłowego.'),el('p','Wpływ na ceny, marżę, zapasy i asortyment: nieustalony. Rekomendacja: sprawdzić pełny tekst i zakres produktów przed decyzją.'),el('p','Klasyfikacja tytułu jest automatyczna; nie jest potwierdzeniem interpretacji prawa.'));
 if(x.process_status)d.append(el('p',x.process_status+' • Data etapu lub aktualizacji: '+(x.process_updated||'brak')+(x.process_detail_verified?' • Sprawdzono etapy: '+x.process_detail_verified:'')),link('Przebieg procesu Sejmu',x.process_url));
 if(Array.isArray(x.milestones))for(const e of x.milestones){if(!e||!day(e.date))continue;d.append(el('p',e.date+' · '+e.title+': '+e.summary),link('Opublikowana tabela stawek',e.url))}
 let actions=el('div',null,'article-actions');actions.append(d,link('Otwórz źródło',x.url));a.append(top,el('h3',x.title),meta,actions);return a;
}
const displayNames={Dashboard:'Przegląd',Tobacco:'Tytoń',Vaping:'E-papierosy',Saszetki:'Saszetki nikotynowe',Alkohol:'Alkohol',Napoje:'Napoje',Legislacja:'Legislacja',Akcyza:'Akcyza','Stara akcyza':'Banderole',Granice:'Przewóz przez granice',Rynek:'Rynek i konkurencja',Kalendarz:'Kalendarz',Archiwum:'Archiwum',Źródła:'Źródła danych'};
const subtitles={Dashboard:'Najważniejsze informacje, nadchodzące terminy i obraz rynku w jednym miejscu.',Tobacco:'Akty prawne i informacje dotyczące tytoniu i papierosów.',Vaping:'Zmiany dotyczące urządzeń, płynów i nowych zasad akcyzy.',Saszetki:'Monitoring przepisów dotyczących produktów nikotynowych.',Alkohol:'Regulacje, akcyza i informacje dotyczące napojów alkoholowych.',Napoje:'Regulacje dotyczące napojów i ich opakowań, w tym system kaucyjny i opłaty.',Legislacja:'Opublikowane akty prawne oraz druki sejmowe. Sprawdź etap procesu.',Akcyza:'Porównanie stawek podatkowych i kalkulator wpływu na koszt jednostkowy.','Stara akcyza':'Banderole, legalizacja i przepisy przejściowe.',Granice:'Zasady przewozu i orientacyjne progi użytku własnego.',Rynek:'Obserwacje rynkowe ze wskazaniem dostępności danych.',Kalendarz:'Daty wejścia w życie aktów i szczególne terminy prawne.',Archiwum:'Pełny rejestr informacji z wyszukiwarką i eksportem.',Źródła:'Sprawdź pochodzenie informacji i zakres monitoringu.'};
function dashboard(){
 for(const [name,value,caption] of [['Wszystkie wpisy',report?data.length:'—','W rejestrze'],['Ostatnie 7 dni',report?data.filter(x=>recent(x.date,7)).length:'—','Nowe dokumenty'],['Ostatnie 30 dni',report?data.filter(x=>recent(x.date,30)).length:'—','Nowe dokumenty'],['Druki sejmowe',report?data.filter(x=>x.kind==='project').length:'—','Proces legislacyjny']]){let a=el('div',null,'metric');a.append(el('span',name),el('strong',String(value)),el('small',caption));$('metrics').append(a)}
 let p=panel('Pokrycie kategorii');p.append(el('p','Liczba przypisanych wpisów; kategorie mogą się nakładać.','muted'));
 const counts=categories.map(c=>[c,data.filter(x=>x.cats.includes(c)).length]),max=Math.max(1,...counts.map(x=>x[1]));for(let [c,n] of counts){let row=el('div',null,'coverage-row'),track=el('div',null,'bar-track'),bar=el('div',null,'bar');row.append(el('span',displayNames[c]||c),el('strong',String(n)));bar.style.width=(100*n/max)+'%';track.append(bar);p.append(row,track)}
 let u=panel('Najbliższe terminy');let upcoming=data.flatMap(eventsOf).filter(x=>x.date>=today()).sort((a,b)=>a.date.localeCompare(b.date)).slice(0,3);
 for(let x of upcoming){let row=el('div',null,'date-card'),chip=el('div',null,'date-chip'),copy=el('div',null,'date-copy');chip.append(el('strong',x.date.slice(8,10)+'.'+x.date.slice(5,7)),el('span',x.date.slice(0,4)));copy.append(link(x.title,x.url));row.append(chip,copy);u.append(row)}
 if(!upcoming.length)u.append(el('p',report?'Brak nadchodzących dat ogólnych w bieżącym raporcie.':'Ładowanie raportu…','muted'));
 u.append(el('p','Daty ogólne i wybrane zmiany stawek; wyjątki i zakres wymagają sprawdzenia.','muted'));
}
function render(){
 for(let b of $('nav').querySelectorAll('button[data-tab]')){const active=b.dataset.tab===tab;b.classList.toggle('active',active);if(active)b.setAttribute('aria-current','page');else b.removeAttribute('aria-current')}
 $('heading').textContent=displayNames[tab]||tab;$('crumb').textContent=displayNames[tab]||tab;$('description').textContent=subtitles[tab]||'';$('special').replaceChildren();$('special').classList.toggle('dashboard',tab==='Dashboard');$('metrics').replaceChildren();$('feed').hidden=tab==='Źródła';$('feed-title').textContent=tab==='Dashboard'?'Najnowsze informacje':tab==='Archiwum'?'Wszystkie informacje':'Powiązane informacje';
 if(tab==='Dashboard')dashboard();
 if(tab==='Akcyza')calc();if(['Vaping','Stara akcyza','Kalendarz','Dashboard'].includes(tab))verifiedEvents();if(tab==='Kalendarz')calendar();if(tab==='Granice')borders();
 if(tab==='Stara akcyza')panel('Banderole i przepisy przejściowe').append(el('p','Terminy sprzedaży i legalizacji nie są ustalone automatycznie. Sprawdź podstawę prawną dla konkretnej kategorii.'));
 if(tab==='Rynek')panel('Obserwacje cenowe').append(el('p','Brak zweryfikowanej automatycznej bazy cen. Nie publikujemy szacunków jako obserwacji.'));
 if(tab==='Źródła')sources();
 visible=data.filter(matches).sort((a,b)=>($('sort').value==='asc'?1:-1)*String(a.date||'').localeCompare(String(b.date||'')));
 $('count').textContent=tab==='Źródła'?'':visible.length+' '+(visible.length===1?'wynik':visible.length%10>=2&&visible.length%10<=4&&!(visible.length%100>=12&&visible.length%100<=14)?'wyniki':'wyników');
 $('items').replaceChildren(...visible.map(card));if(!visible.length&&tab!=='Źródła')$('items').append(el('p',report?'Brak wpisów spełniających filtry.':'Ładowanie danych lub raport niedostępny.','empty'));
}
function verifiedEvents(){
 let p=panel('Potwierdzone terminy szczególne');p.classList.add('deadline-panel');p.append(el('p','Przepisy dotyczące e-papierosów · Dz.U. 2026 poz. 1398','muted'));
 let dates=[['2027-01-01','Zmiana akcyzy na płyn do e-papierosów','2,20 PLN/ml. Art. 1 pkt 2 i art. 4.'],['2027-02-28','Ważność wybranych znaków akcyzy','Tylko szczególna grupa płynów w jednorazowych e-papierosach, które przestają być klasyfikowane jako jednorazowe i zostały wprowadzone do sprzedaży przed rozpoczęciem stosowania nowych zasad. Art. 2 ust. 14. Nie jest to termin uniwersalny.']];
 for(let [d,title,t] of dates){let left=Math.ceil((Date.parse(d)-Date.parse(today()))/86400000),row=el('div',null,'date-card'),chip=el('div',null,'date-chip'),copy=el('div',null,'date-copy');chip.append(el('strong',d.slice(8,10)+'.'+d.slice(5,7)),el('span',d.slice(0,4)));copy.append(el('strong',title),el('p',t),el('span',left>=0?'Pozostało '+left+' dni':'Termin minął','deadline-count'));row.append(chip,copy);p.append(row)}
 p.append(link('Sprawdź podstawę prawną','https://eli.gov.pl/eli/DU/2026/1398/ogl'));let details=el('details',null,'article-detail');details.append(el('summary','Rekomendowane działanie biznesowe'),el('p','Sprawdzić klasyfikację produktów u dostawcy, warunki legalizacji i harmonogram zapasów. To rekomendacja, nie interpretacja indywidualna.'));p.append(details)
}
const AUTO_REFRESH_MS=5*60*1000;
let loading=false,lastCheck=0;
function refreshStatus(candidates){
 const success=report?.last_success_at||(!report?.health&&Array.isArray(report?.errors)&&!report.errors.length?report.updated:null);
 const stale=!!success&&Date.now()-Date.parse(success)>4*60*60*1000;
 const partial=report?.health==='incomplete'||!!report?.errors?.length;
 $('updated').textContent=report?dateTime(success):'Raport niedostępny';
 const messages=[];
 if(!candidates.length)messages.push(report?'Nie udało się pobrać nowego raportu. Wyświetlam zapisane dane.':'Raport niedostępny. Spróbuj ponownie.');
 if(report){
  messages.push('Ostatnia próba pobrania ze źródeł: '+dateTime(report.last_attempt_at||report.updated)+'.');
  if(partial){
   const failed=Object.entries(sourceLabels).filter(([id])=>report.sources?.[id]?.status==='incomplete').map(([,name])=>name);
   messages.push('Niepełny odczyt'+(failed.length?': '+failed.join(', '):'')+'. Część wpisów może pochodzić z wcześniejszej aktualizacji. Szczegóły w zakładce Źródła danych.');
  }
  if(stale)messages.push('Od pełnego odczytu minęły ponad 4 godziny.');
  if(!success&&!partial)messages.push('Brak zapisu ostatniego pełnego odczytu.');
 }
 $('notice').textContent=messages.join(' ');
 $('notice').classList.toggle('warning',!candidates.length||partial||stale||!success);
}
async function load(){
 if(loading)return;loading=true;lastCheck=Date.now();$('refresh').disabled=true;
 const previous=report?.updated;
 try{
  const urls=['https://raw.githubusercontent.com/kowalskaagnieszkam-cmd/Market-Radar-PL/main/report.json','report.json'];
  const candidates=(await Promise.all(urls.map(async u=>{try{let r=await fetch(u+'?v='+Date.now(),{cache:'no-store',signal:AbortSignal.timeout(10000)});if(!r.ok)throw Error();let j=await r.json();normalize(j);return j}catch{return null}}))).filter(Boolean);
  if(candidates.length){
   const j=candidates.sort((a,b)=>Date.parse(b.updated)-Date.parse(a.updated))[0];
   if(!report||Date.parse(j.updated)>=Date.parse(report.updated)){report=j;data=normalize(j)}
   try{localStorage.setItem('radar:last',JSON.stringify(report))}catch{}
  }else if(!report){try{let saved=JSON.parse(localStorage.getItem('radar:last'));data=normalize(saved);report=saved}catch{report=null}}
  refreshStatus(candidates);
  if(previous!==report?.updated||!report){
   const calcValues=['old','new','qty'].map(k=>$(k)?.value);
   render();
   ['old','new','qty'].forEach((k,i)=>{if($(k)&&calcValues[i]!=null)$(k).value=calcValues[i]});
  }
 }finally{loading=false;$('refresh').disabled=false}
}
function checkWhenVisible(){if(!document.hidden&&Date.now()-lastCheck>=30*1000)load()}
function csvCell(v){let s=String(v??'');if(/^[\s]*[=+@-]/.test(s))s="'"+s;return '"'+s.replaceAll('"','""')+'"'}
function exportStatus(x){
 if(x.kind==='project')return x.process_status||status(x);
 if(x.kind==='act'&&day(x.effective)&&x.effective>today())return 'Akt opublikowany. Ogólna data wejścia w życie: '+x.effective;
 if(x.kind==='act'&&x.legal_status)return x.legal_status;
 return status(x);
}
$('export').onclick=()=>{
 const fields=['title','category','date','kind','effective','legal_status','source_legal_status','summary','url','last_verified','process_url','process_updated','process_detail_verified','milestone_date','milestone_summary','milestone_source'];
 const rows=visible.map(x=>{
  const milestones=Array.isArray(x.milestones)?x.milestones:[];
  return {...x,source_legal_status:x.legal_status,legal_status:exportStatus(x),
   milestone_date:milestones.map(e=>e.date).join(' | '),
   milestone_summary:milestones.map(e=>e.title+': '+e.summary).join(' | '),
   milestone_source:milestones.map(e=>e.url).join(' | ')};
 });
 const csv='\ufeff'+fields.join(';')+'\r\n'+rows.map(x=>fields.map(k=>csvCell(x[k])).join(';')).join('\r\n');
 const u=URL.createObjectURL(new Blob([csv],{type:'text/csv;charset=utf-8'})),a=el('a');
 a.href=u;a.download='market-radar-'+today()+'.csv';a.click();setTimeout(()=>URL.revokeObjectURL(u),1000);
};

const groups=[['Przegląd',['Dashboard','Kalendarz']],['Kategorie',['Tobacco','Vaping','Saszetki','Alkohol','Napoje']],['Regulacje',['Legislacja','Akcyza','Stara akcyza','Granice']],['Informacje',['Rynek','Archiwum','Źródła']]];
const icons={Dashboard:'M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z',Kalendarz:'M4 5h16v16H4z M4 10h16 M8 3v4 M16 3v4',Tobacco:'M5 8h14v8H5z M16 8v8 M9 8v8',Vaping:'M9 3h6v4H9z M8 7h8v14H8z M11 11h2',Saszetki:'M5 6h14v12H5z M8 9h8 M8 15h8',Napoje:'M8 3h8v4l2 3v10H6V10l2-3z M6 13h12',Alkohol:'M6 3h12l-2 9a4 4 0 0 1-8 0z M12 16v5 M8 21h8',Legislacja:'M6 3h9l3 3v15H6z M9 10h6 M9 14h6 M9 18h4',Akcyza:'M12 3v18 M16 7H9a3 3 0 0 0 0 6h6a3 3 0 0 1 0 6H8', 'Stara akcyza':'M4 5h16v14H4z M8 9h8 M8 13h8',Granice:'M3 8h18 M3 16h18 M8 4 3 8l5 4 M16 12l5 4-5 4',Rynek:'M4 20V4 M4 20h16 M7 16l5-6 4 3 4-7',Archiwum:'M4 7h16v14H4z M3 3h18v4H3z M9 11h6',Źródła:'M6 6h12v14H6z M9 3h6 M9 10h6 M9 14h6'};
function icon(t){let span=el('span',null,'nav-icon'),svg=document.createElementNS('http://www.w3.org/2000/svg','svg'),path=document.createElementNS('http://www.w3.org/2000/svg','path');svg.setAttribute('viewBox','0 0 24 24');svg.setAttribute('aria-hidden','true');path.setAttribute('d',icons[t]);svg.append(path);span.append(svg);return span}
for(let c of categories){let o=el('option',displayNames[c]||c);o.value=c;$('cat').append(o)}
for(let [group,names] of groups){let g=el('div',null,'nav-group');g.append(el('div',group,'nav-label'));for(let t of names){let b=el('button');b.dataset.tab=t;b.append(icon(t),el('span',displayNames[t]||t));b.onclick=()=>{tab=t;render();window.scrollTo({top:0,behavior:'auto'})};g.append(b)}$('nav').append(g)}
for(let k of ['q','cat','kind','from','to','sort'])$(k).addEventListener('input',render);
$('clear').onclick=()=>{for(let k of ['q','cat','kind','from','to'])$(k).value='';$('sort').value='desc';render()};
$('refresh').onclick=load;render();load();setInterval(checkWhenVisible,AUTO_REFRESH_MS);document.addEventListener('visibilitychange',checkWhenVisible);window.addEventListener('focus',checkWhenVisible);window.addEventListener('online',checkWhenVisible);
