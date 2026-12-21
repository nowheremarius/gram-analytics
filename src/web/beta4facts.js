'use strict';
// Each row defines two mutually exclusive claims; an indeterminate middle band emits neither.
const factPairs = [
 ['volume','Сообщений за сутки больше','Daily message volume rose','Сообщений за сутки меньше','Daily message volume fell',1.25,.8,40,1],
 ['sent','Вы пишете чаще','You send messages more often','Вы пишете реже','You send messages less often',1.25,.8,30,1],
 ['received','Входящих сообщений больше','More messages arrive','Входящих сообщений меньше','Fewer messages arrive',1.25,.8,30,1],
 ['days','Больше дней с перепиской','More days with messages','Меньше дней с перепиской','Fewer days with messages',1.25,.8,40,1],
 ['weekend','Выходные активнее будней','Weekends are busier than weekdays','Будни активнее выходных','Weekdays are busier than weekends',1.3,.77,70,3],
 ['night','После полуночи активнее','After midnight is more active','После полуночи тише','After midnight is quieter',1.4,.6,80,3],
 ['morning','Утро активнее вечера','Mornings are busier than evenings','Вечер активнее утра','Evenings are busier than mornings',1.4,.7,80,3],
 ['concentration','Три контакта получают основную долю исходящих','Three contacts receive most sent messages','Исходящие распределены между многими контактами','Sent messages are spread across many contacts',.75,.35,80,3],
 ['initiated','Чаще начинаете разговор вы','You start more conversations','Собеседники начинают разговор чаще','Contacts start more conversations',.65,.35,20,9],
 ['reply','Вы отвечаете быстрее','You reply faster','Собеседники отвечают быстрее','Contacts reply faster',1.4,.7,20,9],
 ['chars','Текстовые сообщения обычно длинные','Text messages tend to be long','Текстовые сообщения обычно короткие','Text messages tend to be short',120,25,50,1],
 ['voice','Голосовые занимают заметную долю','Voice messages account for a substantial share','Голосовые используются редко','Voice messages are uncommon',.2,.025,80,5],
 ['media','Медиа занимают заметную долю','Media makes up a substantial share','Медиа отправляется редко','Media is uncommon',.4,.05,80,5],
 ['variation','Активность заметно неравномерна','Activity varies substantially by day','Активность по дням стабильна','Daily activity is relatively stable',1.5,.55,100,3],
 ['month','Последний полный месяц активнее','The latest full month was busier','Последний полный месяц тише','The latest full month was quieter',1.25,.8,60,3],
 ['balance','Большинство сообщений исходящие','Most messages are sent','Большинство сообщений входящие','Most messages are received',.7,.3,50,1],
 ['streak','Длинная серия активных дней','There is a long active-day streak','Переписка не длится много дней подряд','Activity seldom runs for many days in a row',14,3,60,3],
 ['returns','Переписка возобновлялась после длительных пауз','Conversations regularly resumed after long gaps','Длительные паузы редко заканчивались возобновлением','Long gaps rarely ended in a resumption',4,.5,90,9],
 ['session','Разговоры обычно длительные','Conversations typically last longer','Разговоры обычно короткие','Conversations are usually short',900,120,12,9],
 ['gap','Большие интервалы между активными днями','Active days are usually far apart','Между активными днями мало времени','Active days are usually close together',7,1.01,10,3],
 ['active','Переписка идёт почти каждый день','Messages arrive almost every day','Дней без переписки больше','Days without messages are more common',.8,.3,28,3],
 ['saturday','Суббота активнее воскресенья','Saturday is busier than Sunday','Воскресенье активнее субботы','Sunday is busier than Saturday',1.5,.66,80,3],
 ['season','Первый квартал активнее третьего','First quarters are busier than third quarters','Третий квартал активнее первого','Third quarters are busier than first quarters',1.35,.74,90,3],
 ['leader','Лидер личного общения сменился','The leading private contact changed','Лидер личного общения остался прежним','The leading private contact stayed the same',.9,.1,4,9],
 ['recent','Последняя неделя активнее предыдущей','The last week was busier than the previous one','Последняя неделя тише предыдущей','The last week was quieter than the previous one',1.4,.71,40,3],
].map(([id,ru,en,ruLow,enLow,high,low,min,page],i)=>({id,ru,en,ruLow,enLow,high,low,min,page,priority:100-i}));
const factMedian = x => x.length ? x.slice().sort((a,b)=>a-b)[Math.floor((x.length-1)/2)] : null;
function factMetrics(d, socialInfo) {
  const out={}, put=(id,n,v,label)=>{if(Number.isFinite(v))out[id]={n,v,label}}, sum=x=>x.reduce((a,b)=>a+b,0);
  const ratio=(id,n,a,b)=>b>0&&put(id,n,a/b,fmt(a)+' / '+fmt(b));
  const share=(id,n,a,b)=>b>0&&put(id,n,a/b,fmt(a)+' / '+fmt(b));
  const end=new Date(d.hi+'T00:00:00Z'), start=new Date(d.lo+'T00:00:00Z'), dates=[];
  const dateAt=(delta)=>new Date(+end+delta*86400000).toISOString().slice(0,10);
  if (!Number.isFinite(+end) || !Number.isFinite(+start)) return out;
  for(let i=0;i<d.days;i++){const dt=new Date(+start+i*86400000),k=dt.toISOString().slice(0,10);const [s,r]=d.daily[k]||[0,0];dates.push({k,r,s,n:r+s,wd:dt.getUTCDay()})}
  const by=(lo,hi)=>dates.filter(x=>x.k>=lo&&x.k<=hi);
  const period=(id,len,key,show)=>{let p=by(dateAt(-len),dateAt(-1)), q=by(dateAt(-2*len),dateAt(-len-1));if(p.length!==len||q.length!==len)return;
   const metric=x=>key==='days'?x.filter(z=>z.n).length:sum(x.map(z=>z[key]));
   const a=metric(p),b=metric(q);
   if(show)show(a,b);
   ratio(id,sum([...p,...q].map(z=>z.n)),a,b);
   if(out[id]) out[id].period=[q[0].k,q.at(-1).k,p[0].k,p.at(-1).k];
  };
  for(const [id,key] of [['volume','n'],['sent','s'],['received','r'],['days','days']])period(id,30,key);
  period('recent',7,'n');
  function daysRatio(id,a,b){let p=dates.filter(x=>a.includes(x.wd)),q=dates.filter(x=>b.includes(x.wd));if(p.length>=4&&q.length>=4)ratio(id,d.total,sum(p.map(x=>x.n))/p.length,sum(q.map(x=>x.n))/q.length);}
  daysRatio('weekend',[0,6],[1,2,3,4,5]); daysRatio('saturday',[6],[0]);
  ratio('night',d.total,sum(d.hours.slice(0,5))/5,sum(d.hours.slice(5))/19);
  ratio('morning',d.total,sum(d.hours.slice(5,9))/4,sum(d.hours.slice(17,23))/6);
  const stats=Object.values(socialInfo), sent=d.rows.filter(r=>r.cat==='person').map(r=>r.s).sort((a,b)=>b-a);
  if(sent.length>=4)share('concentration',sum(sent),sum(sent.slice(0,3)),sum(sent));
  const initiations=[0,1].map(i=>sum(stats.map(v=>v.starts[i])));
  share('initiated',sum(initiations),initiations[1],sum(initiations));
  const sides=[0,1].map(i=>{const r=stats.map(v=>v.responses[i]).filter(Boolean);return [sum(r.map(x=>x.mean*x.n)),sum(r.map(x=>x.n))]});
  if(sides.every(x=>x[1]>=10))ratio('reply',sum(sides.map(x=>x[1])),sides[0][0]/sides[0][1],sides[1][0]/sides[1][1]);
  const text=d.types.text||{};ratio('chars',text.n||0,text.length||0,text.n||0);
  share('voice',d.total,d.types.voice?.n||0,d.total);
  share('media',d.total,sum(Object.entries(d.types).filter(([k])=>!['text','other'].includes(k)).map(([,v])=>v.n)),d.total);
  const mean=d.total/dates.length;
  if(dates.length>=28)ratio('variation',d.total,Math.sqrt(sum(dates.map(x=>(x.n-mean)**2))/dates.length),mean);
  const wholeMonths=dates.filter(x=>x.k.slice(0,7)!==d.hi.slice(0,7)), monthGroups={};
  for(const x of wholeMonths)(monthGroups[x.k.slice(0,7)]??=[]).push(x);
  const complete=Object.values(monthGroups).filter(x=>Number(x[0].k.slice(8))===1&&x.length===new Date(Date.UTC(Number(x[0].k.slice(0,4)),Number(x[0].k.slice(5,7)),0)).getUTCDate());
  if(complete.length>=2){const [p,q]=complete.slice(-2);const a=sum(q.map(x=>x.n)),b=sum(p.map(x=>x.n));ratio('month',a+b,a/q.length,b/p.length);if(out.month)out.month.period=[p[0].k,p.at(-1).k,q[0].k,q.at(-1).k]}
  share('balance',d.total,d.sent,d.total);
  put('streak',d.total,d.streak,fmt(d.streak)+T(' дн.',' days'));
  if(stats.length&&dates.length>=90){const n=sum(stats.map(v=>v.returns));put('returns',dates.length,n,fmt(n)+T(' возвращений',' resumptions'))}
  const sessions=sum(stats.map(v=>v.sessions));ratio('session',sessions,sum(stats.map(v=>v.duration)),sessions);
  const active=dates.map((x,i)=>x.n?i:-1).filter(x=>x>=0);
  if(active.length>1){const m=factMedian(active.slice(1).map((x,i)=>x-active[i]));put('gap',active.length,m,fmt(m)+T(' дн.',' days'))}
  share('active',dates.length,active.length,dates.length);
  const matureYears=new Set(complete.map(x=>x[0].k.slice(0,4)).filter(y=>complete.filter(x=>x[0].k.startsWith(y)).length===12));
  if(matureYears.size){const q=(lo,hi)=>dates.filter(x=>matureYears.has(x.k.slice(0,4))&&Number(x.k.slice(5,7))>=lo&&Number(x.k.slice(5,7))<=hi);const p=q(1,3),q3=q(7,9),a=sum(p.map(x=>x.n)),b=sum(q3.map(x=>x.n));ratio('season',a+b,a/p.length,b/q3.length);}
  if(complete.length>=2){const [p,q]=complete.slice(-2).map(x=>x[0].k.slice(0,7));const leader=m=>Object.entries(socialInfo).map(([id,x])=>[id,sum(x.months[m]||[])]).filter(x=>x[1]>=20).sort((a,b)=>b[1]-a[1]||a[0].localeCompare(b[0]));const [l,r]=[leader(p),leader(q)];if(l.length>=2&&r.length>=2){const [a,b]=[l[0],r[0]]; const name=id=>d.rows.find(x=>x.c===id)?.name||'—';put('leader',l.length+r.length,Number(a[0]!==b[0]),name(a[0])+' ('+p+', '+fmt(a[1])+') → '+name(b[0])+' ('+q+', '+fmt(b[1])+')')}}
  return out;
}
function factSelect(metrics) {
  return factPairs.flatMap(rule=>{
    const m=metrics[rule.id]; if(!m||m.n<rule.min)return [];
    const high=m.v>=rule.high; if(!high&&m.v>rule.low)return [];
    return [{...rule,...m,id:rule.id+(high?'-high':'-low'),text:high?T(rule.ru,rule.en):T(rule.ruLow,rule.enLow)}];
  });
}
const factsState = new Map();
function factState(){if(privacy)return {hide:new Set(),pin:new Set(),offset:0};if(!factsState.has(a)){
 let saved={};try{saved=JSON.parse(localStorage.getItem('gramAnalytics.facts.'+a)||'{}')||{}}catch{}
 factsState.set(a,{hide:new Set(Array.isArray(saved.hide)?saved.hide:[]),pin:new Set(Array.isArray(saved.pin)?saved.pin.slice(0,3):[]),offset:0});
 }return factsState.get(a)}
function saveFactState(state){if(!privacy)try{localStorage.setItem('gramAnalytics.facts.'+a,JSON.stringify({hide:[...state.hide],pin:[...state.pin]}))}catch{}}
function factLine(f){
 const scale=f.values?Math.max(...f.values,1):1;
 const bars=f.values?'<div aria-hidden="true" style="display:grid;gap:3px">'+f.values.map((x,i)=>'<div style="height:3px;border-radius:3px;background:var(--accent);opacity:'+(i?.95:.45)+';width:'+100*x/scale+'%"></div>').join('')+'</div>':'';
 return '<b>'+esc(f.text)+'</b><p>'+esc(f.label)+(f.period?' · '+f.period.slice(0,2).join(' – ')+' / '+f.period.slice(2).join(' – '):'')+'</p>'+bars;
}
function viewFacts(){
 const metrics=factMetrics(D,social());
 if(R.quality?.state!=='complete')for(const k of ['volume','sent','received','days','recent','month','leader','season','variation','gap','active','returns','streak'])delete metrics[k];
 return factSelect(metrics);
}
const observationChanges=[
 ['initiative','Доля начатых вами разговоров','Your share of new sessions',v=>[v.starts[1],v.starts[0]+v.starts[1]],15,9],
 ['replytime','Среднее время вашего ответа, с','Your mean reply time, s',v=>[v.replySeconds,v.replyCount],15,9],
 ['textlength','Средняя длина сообщения','Average text length',v=>[v.chars,v.texts],30,1],
 ['voiceshare','Доля голосовых','Voice message share',v=>[100*v.voices,v.messages],50,5],
 ['mediashare','Доля медиа','Media share',v=>[100*v.media,v.messages],50,5],
 ['nightshare','Доля сообщений с 00:00 до 05:00','Share of messages from midnight to 05:00',v=>[100*v.late,v.messages],50,3],
 ['weekendshare','Доля сообщений в выходные','Weekend message share',v=>[100*v.weekend,v.messages],50,3],
 ['resumptions','Возобновления после 30 дней тишины','Resumptions after 30 quiet days',v=>[v.returns,v.messages?1:0],1,9]
];
function comparisonFacts(windows){
 if(!windows||windows.length!==2)return [];
 const [old,current]=windows;
 return observationChanges.flatMap(([id,ru,en,fn,min,page])=>{
  const [[an,ad],[bn,bd]]=[fn(old),fn(current)];
  if(ad<min||bd<min||!an||!bn)return [];
  const a=an/ad,b=bn/bd,ratio=b/a;
  if(ratio>.8&&ratio<1.25)return [];
  const high=b>a, label=fmt(a)+' → '+fmt(b)+' ('+fmt(ad)+' / '+fmt(bd)+')';
  return [{id:id+(high?'-high':'-low'),page,label,values:[a,b],period:[old.first,old.last,current.first,current.last],
   text:T(ru,en)+' · '+(high?T('рост','rise'):T('снижение','fall'))}];
 });
}
function factsPage(){
 const state=factState(), all=[...(R.quality?.state==='complete'?comparisonFacts(R.extra?.factWindows):[]),...viewFacts()].filter(f=>!state.hide.has(f.id.split('-')[0]));
 const pinned=all.filter(f=>state.pin.has(f.id)), rest=all.filter(f=>!state.pin.has(f.id));
 const at=state.offset%Math.max(rest.length,1);
 const chosen=[...pinned,...rest.slice(at).concat(rest.slice(0,at))].slice(0,6);
 return '<div class="actions">'+btn('factsRotate',T('Другая подборка','Rotate selection'))+btn('factsRestore',T('Вернуть скрытые','Restore hidden'))+'</div>'+
 grid(chosen.map(f=>panel(T('Наблюдение','Observation'),factLine(f)+'<div class="actions">'+btn('factsOpen'+f.page,T('К статистике','View statistics'))+
 (!privacy?btn('factsPin'+f.id,state.pin.has(f.id)?T('Открепить','Unpin'):T('Закрепить','Pin'))+btn('factsHide'+f.id.split('-')[0],T('Скрыть тип','Hide type')):'')+'</div>')).join('')||
 panel(T('Наблюдения','Observations'),T('Недостаточно сопоставимых данных.','Not enough comparable data.')));
}
function factAction(x){
 if(!x.startsWith('facts'))return false;
 const state=factState();
 if(x.startsWith('factsOpen')){page=Number(x.slice(9));load();return true}
 if(x==='factsForecast'){load(false,true);return true}
 if(x==='factsRotate')state.offset+=3;
 if(x==='factsRestore')state.hide.clear();
 if(!privacy&&x.startsWith('factsPin')){const k=x.slice(8);if(state.pin.has(k))state.pin.delete(k);else if(state.pin.size<3)state.pin.add(k)}
 if(!privacy&&x.startsWith('factsHide'))state.hide.add(x.slice(9));
 saveFactState(state);render();return true;
}
function communicationFacts(){
 const lengths=R.extra?.textLengths, best=viewFacts().sort((a,b)=>b.priority-a.priority).slice(0,4);
 const summary=[7,30,90].map(n=>{
  const end=Date.parse(D.hi+'T00:00:00Z')-86400000, begin=new Date(end-(n-1)*86400000).toISOString().slice(0,10);
  const prior=new Date(end-(2*n-1)*86400000).toISOString().slice(0,10), split=new Date(end-n*86400000).toISOString().slice(0,10);
  if(begin<D.lo)return '';
  let n1=0,n2=0,active=0;for(const [k,v] of Object.entries(D.daily)){if(k>=begin&&Date.parse(k)<=end){n1+=v[0]+v[1];active++}else if(k>=prior&&k<=split)n2+=v[0]+v[1]}
  return line(n+T(' полных дн.',' complete days'),fmt(active)+' / '+n+T(' активных',' active')+' · '+fmt(n1)+(prior>=D.lo?' / '+fmt(n2):'')+' '+total());
 }).join('');
 return panel(T('Стиль общения','Communication style'),best.map(factLine).join('')+(lengths?line(T('Длина текста: медиана / среднее','Text length: median / mean'),fmt(lengths.median)+' / '+fmt(lengths.mean)+' · '+fmt(lengths.n)):'' )+summary+(best.length||summary?'':emptyList()));
}

function communicationForecast(){
 if(privacy||D.rows[0]?.cat!=='person')return '';
 const v=R.model.activityForecast;
 const enough=R.quality?.state==='complete';
 return panel(T('Эксперимент · активность','Experiment · activity'),
  '<p>'+T('Оценивает сообщения, а не чувства или намерения.','Estimates messaging activity, not feelings or intentions.')+'</p>'+
  (v?line(T('Обычный интервал между активными днями','Typical interval between active days'),v.gap==null?'—':fmt(v.gap)+T(' дн.',' days'))+
   line(T('Изменение объёма за 30 полных дней','Volume change across 30 complete days'),v.trend?.join(' → ')||'—')+
   v.windows.map(w=>line(w.days+T(' дн.',' days'),enough&&w.probability!=null
    ?fmt(w.probability*100)+'% · '+w.range.join('–')+' '+total()
    :T('Нет надёжной оценки','No reliable estimate')+' · '+w.trials+T(' проверок',' trials')+(w.range?(' · '+T('Исторический диапазон','Historical range')+': '+w.range.join('–')):''))).join('')+
   '<p class="muted">'+T('Вероятность доступна только для достаточно полной истории при калибровке и преимуществе над базовой оценкой.','Probability is shown only for sufficiently complete history when calibration and a baseline improvement are verified.')+'</p>':'')+
  btn('factsForecast',v?T('Повторить расчёт','Recalculate'):T('Рассчитать','Run forecast')));
}
