'use strict';
let calendarAt='',calendarMode='month',achievementFilter='all',entryDraft;
const dayAt=(s,n)=>{let d=new Date(s+'T12:00:00');d.setDate(d.getDate()+n);return iso(d)};
function calendarPage(){
 let notes=R.journal.notes;
 if(!calendarAt||calendarAt<D.lo||calendarAt>D.hi)calendarAt=D.hi;
 let focus=new Date(calendarAt+'T12:00:00'),month=calendarAt.slice(0,7),y=focus.getFullYear();
 let start=month+'-01',end=iso(new Date(y,focus.getMonth()+1,0,12));
 if(calendarMode==='week'){start=dayAt(calendarAt,-((focus.getDay()+6)%7));end=dayAt(start,6)}
 if(calendarMode==='year'){start=y+'-01-01';end=y+'-12-31'}
 const cells=[];
 for(let d=start;d<=end;d=dayAt(d,1))cells.push([d,sumOn(d)]);
 const max=Math.max(1,...cells.map(v=>v[1]));
 let controls=tabs(calendarMode,[['year',T('Год','Year')],['month',T('Месяц','Month')],['week',T('Неделя','Week')]],'calMode')+
 '<div class="row">'+btn('calPrev','','chevron-left','',T('Раньше','Earlier'))+'<input type="date" id="calAt" min="'+D.lo+'" max="'+D.hi+'" value="'+calendarAt+'">'+btn('calGo',T('Перейти','Go'))+btn('calNext','','chevron-right','',T('Позже','Later'))+'</div>';
 const yearView=calendarMode==='year';
 let days='<div class="calGrid '+(yearView?'calYear':'')+'">'+(yearView?'':week().map(d=>'<small>'+d+'</small>').join(''))+
 cells.map(([d,n],i)=>{
  let hit=notes.some(g=>g.start<=d&&g.end>=d);
  let shift=i?'':(yearView?'grid-row:':'grid-column:')+((new Date(d+'T12:00:00').getDay()+6)%7+1)+';';
  return '<button '+(d<D.lo||d>D.hi?'disabled':'')+' style="'+shift+'--intensity:'+Math.round(n?10+45*Math.sqrt(n/max):0)+'%" data-act="calDay'+d+'" title="'+dateStr(d)+' · '+fmt(n)+'">'+(yearView?(hit?'•':''):Number(d.slice(8))+(hit?' •':'')+'<small>'+fmt(n)+'</small>')+'</button>'
 }).join('')+'</div>';
 const events=notes.filter(x=>x.end>=start&&x.start<=end);
 return panel(yearView?String(y):monthName(month),'<div class="between">'+controls+'</div>'+days)+
 grid(panel(T('Мои события','My events'),btn('addnotes',T('Добавить событие','Add event'))+events.map(x=>entryCard(x,'notes')).join(''))+
 panel(T('Отклонения от предыдущих 28 дней','Changes vs preceding 28 days'),R.journal.anomalies.map(([d,n,avg])=>btn('calDay'+d,dateStr(d)+' · '+fmt(n)+' / Ø '+fmt(avg)+' · Δ '+fmt(n-avg),'','memory')).join('')||emptyList()))
}
function sumOn(d){return (D.daily[d]||[]).reduce((x,y)=>x+y,0)}
function entryCard(x,k){
 const peer=D.rows.find(v=>v.c===x.code);
 return '<div class="item between"><div class="grow" style="border-left:3px solid '+(x.color||'var(--accent)')+';padding-left:12px"><small>'+dateStr(x.start)+(x.end===x.start?'':' — '+dateStr(x.end))+'</small><h3>'+esc((x.icon||'')+' '+x.title)+'</h3>'+
 (k==='notes'?'<small>'+esc([x.category,peer?.name].filter(Boolean).join(' · '))+'</small><p>'+esc(x.body)+'</p>':goalProgress(x))+'</div>'+btn('edit'+k+x.uid,T('Изменить','Edit'))+'</div>'
}
function goalLabels(){return {total:total(),sent:sent(),days:T('Активные дни','Active days'),limit:T('Верхний предел','Upper bound')}}
function goalProgress(x){
 let state=x.start>ago(0)?T('Запланировано','Planned'):x.end<ago(0)?T('Завершено','Ended'):T('В процессе','Active');
 return '<small>'+state+' · '+goalLabels()[x.metric]+' · '+fmt(x.value)+' / '+fmt(x.target)+'</small><progress max="'+x.target+'" value="'+x.value+'"></progress>'
}
function goalsPage(){
 const stats=[[total(),D.total,10000],[sent(),D.sent,1000],[inc(),D.total-D.sent,1000],[title(2),D.people,25],[title(5),D.rows.reduce((x,r)=>x+r.m,0),500],[T('Дней подряд','Day streak'),D.streak,30],[goalLabels().days,Object.keys(D.daily).length,365]];
 let next=[100,1000,5000,10000,25000,50000,100000,250000,500000,1000000,2000000,5000000,10000000].find(v=>v>D.sent);
 let estimate=[7,30,90].map(n=>{
  let count=0;for(let i=1;i<=n;i++)count+=D.daily[ago(i)]?.[0]||0;
  let days=count&&next?Math.ceil((next-D.sent)*n/count):0;
  return line(n+T(' дн.',' days')+' · '+fmt(count/n)+T(' в день',' per day'),days&&days<36500&&D.lo<=ago(n)?dateStr(ago(-days)):'—')
 }).join('');
 return grid(panel(T('Личные цели','Personal goals'),btn('addgoals',T('Создать цель','Create goal'),'trophy')+R.journal.goals.map(x=>entryCard(x,'goals')).join(''))+
 panel(sent()+' · '+(next?fmt(next):'—'),estimate+'<p class="muted">'+T('Дата рассчитана по среднему за полные дни. Пропуски в истории могут сдвинуть прогноз.','The estimate uses the daily average for completed days. Gaps in the history can shift the date.')+'</p>'))+
 tabs(achievementFilter,[['all',T('Все','All')],['yes',T('Получены','Earned')],['no',T('Остальные','Remaining')]],'achFilter')+
 grid(stats.filter(([,v,n])=>achievementFilter==='all'||(v>=n)===(achievementFilter==='yes')).map(([label,v,n])=>panel(label,icons[v>=n?'trophy':'activity']+' '+fmt(v)+' / '+fmt(n)+'<progress value="'+v+'" max="'+n+'"></progress>')).join(''))
}
function entryForm(k,x={}){
 entryDraft={kind:k,uid:x.uid};
 const start=x.start||(k==='notes'?calendarAt:ago(0));
 let fields='<input id="entryTitle" maxlength="80" placeholder="'+T('Название','Title')+'" value="'+esc(x.title)+'"><div class="row"><input type="date" id="entryStart" value="'+start+'"><input type="date" id="entryEnd" value="'+(x.end||(k==='notes'?start:ago(-29)))+'"></div>';
 fields+=k==='notes'?'<input id="entryBody" maxlength="500" placeholder="'+T('Описание','Description')+'" value="'+esc(x.body)+'"><div class="row"><input type="color" id="entryColor" value="'+(x.color||'#87beff')+'"><input id="entryIcon" size="3" maxlength="4" value="'+esc(x.icon||'✦')+'"><input id="entryCategory" placeholder="'+T('Категория','Category')+'" value="'+esc(x.category)+'"></div><select id="entryCode">'+opt('',T('Без чата','No chat'),x.code)+D.rows.map(r=>opt(r.c,r.name,x.code)).join('')+'</select>':
 '<div class="row"><select id="entryMetric">'+Object.entries(goalLabels()).map(([v,n])=>opt(v,n,x.metric)).join('')+'</select><input type="number" id="entryTarget" min="1" value="'+(x.target||100)+'"></div>';
 modal(k==='notes'?T('Событие','Event'):title(17),fields,(x.uid?btn('deleteEntry',T('Удалить','Delete')):'')+btn('saveEntry',T('Сохранить','Save'),'check','primary'))
}
function calendarAction(x){
 if(x.startsWith('calDay')){from=until=x.slice(6);period='custom';page=0;reset();load();return true}
 if(x.startsWith('calMode')){calendarMode=x.slice(7);render();return true}
 if(['calGo','calNext','calPrev'].includes(x)){
  let t=new Date(calendarAt+'T12:00:00'),i=x==='calNext'?1:-1;
  if(calendarMode==='week')t.setDate(t.getDate()+7*i);
  else if(calendarMode==='year')t.setFullYear(t.getFullYear()+i,0,1);
  else t.setMonth(t.getMonth()+i,1);
  let d=x==='calGo'?$('#calAt').value:iso(t);calendarAt=d<D.lo?D.lo:d>D.hi?D.hi:d;render();return true
 }
 if(x.startsWith('achFilter')){achievementFilter=x.slice(9);render();return true}
 for(let k of ['notes','goals']){
  if(x==='add'+k||x.startsWith('edit'+k)){entryForm(k,R.journal[k].find(v=>v.uid===x.slice(9)));return true}
 }
 if(x==='deleteEntry'){modal(T('Удалить запись?','Delete entry?'),'',btn('removeEntry',T('Удалить','Delete')));return true}
 if(x==='removeEntry'||x==='saveEntry'){
  let data={...entryDraft,remove:x==='removeEntry'};
  if(!data.remove){
   for(let id of ['Title','Start','End','Body','Color','Icon','Category','Code','Metric','Target'])data[id.toLowerCase()]=$('#entry'+id)?.value;
   if(!data.title.trim()||!data.start||!data.end||data.start>data.end||data.target!==undefined&&!(Number(data.target)>0)){notify(T('Проверьте поля','Check the fields'));return true}
  }
  $('dialog').close();msg('entry',data);return true
 }
 return false
}
