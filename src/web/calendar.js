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
  const states={success:T('Выполнено','Met'),unknown:T('Недостаточно истории','Insufficient history'),exceeded:T('Лимит превышен','Limit exceeded'),'not-met':T('Не выполнено','Not met'),active:state};
 const range=x.lo&&x.hi?dateStr(x.lo)+' – '+dateStr(x.hi):'';
 return '<small>'+([x.state==='paused'?T('На паузе','Paused'):x.state==='finished'?T('Завершено','Finished'):states[x.result]||state,goalLabels()[x.metric],range].filter(Boolean).join(' · '))+' · '+fmt(x.value)+' / '+fmt(x.target)+'</small><progress max="'+x.target+'" value="'+x.value+'"></progress>'+
 '<small>'+(x.direction==='limit'?(x.value>x.target?T('Превышение: ','Over by: ')+fmt(x.value-x.target):T('Запас: ','Remaining allowance: ')+fmt(x.target-x.value)):T('Осталось: ','Remaining: ')+fmt(Math.max(0,x.target-x.value)))+'</small>'+
 (x.history?.length?'<details><summary>'+T('История периодов','Period history')+'</summary>'+x.history.map(v=>'<small>'+dateStr(v.lo)+' – '+dateStr(v.hi)+' · '+fmt(v.value)+' · '+(states[v.result]||'—')+'</small>').join('')+'</details>':'')

}
let goalSubpage='awards', awardCategory='all', eggOwner=null;
function revealStatisticsEgg(){
 if(privacy||!R.a||R.journal?.egg!=='ready'||eggOwner===R.a||[8,15].includes(page))return '';
 const owner=R.a;
 eggOwner=owner;
 queueMicrotask(()=>{if(eggOwner===owner&&R.a===owner&&!privacy) msg('entry',{kind:'achievement',action:'egg'})});
 return page===17?'':panel(T('Пу пу пу…','Boo hoo hoo…'),T('Зато всё посчитано','But everything is counted'));
}
function goalsPage(){
 const saved=R.journal.achievements||{},items=saved.items||[], pins=saved.pins||[];
 const heading=tabs(goalSubpage,[['awards',T('Достижения','Achievements')],['mine',T('Мои цели','My goals')]],'goalSubpage');
 if(goalSubpage==='mine') return heading+grid(panel(T('Мои цели','My goals'),btn('addgoals',T('Создать цель','Create goal'),'trophy')+R.journal.goals.map(x=>entryCard(x,'goals')).join('')));
 if(!saved.items) return heading+panel(T('Достижения','Achievements'),T('Данные недоступны','Data unavailable'));
 const categories={all:T('Все категории','All categories'),sent:T('Исходящие','Outgoing'),private:T('Личные диалоги','Private chats'),unusual:T('Необычное','Unusual'),social:T('Социальное','Social')};
 const labels={
 out:T('Исходящие сообщения','Sent messages'),streak:T('Дни подряд с исходящими','Consecutive days with outgoing messages'),
 peer:T('Сообщения в одном личном диалоге','Messages in one private chat'),age:T('Календарные годы между первым и последним сообщениями','Calendar years between first and last message'),
 night:T('Исходящие с 00:00 до 05:00','Outgoing from 00:00 to 05:00'),morning:T('Исходящие с 05:00 до 08:00','Outgoing from 05:00 to 08:00'),
 return:T('Годы между сообщениями в личном диалоге','Years between messages in a private chat'),chars:T('Отправленные символы','Characters sent'),long:T('Символы в одном исходящем','Characters in a single outgoing message'),
 voice:T('Часы голосовых','Hours of voice messages'),photo:T('Отправленные фото','Photos sent'),video:T('Отправленные видео','Videos sent'),
 silence:T('Полные дни без исходящих','Full days without outgoing messages'),peerstreak:T('Дней подряд с одним собеседником','Consecutive days with one contact'),
 peerout:T('Исходящие в одном личном диалоге','Outgoing in one private chat'),people:T('Личные диалоги с исходящими','Private chats with outgoing messages'),
 daypeople:T('Активные личные диалоги за сутки','Active private chats in one day'),groups:T('Группы с исходящими','Groups with outgoing messages'),
 starts:T('Начатые разговоры после паузы ≥ ','Conversations started after a gap ≥ ')+fmt(saved.gap||480)+T(' мин',' min')};
 const rarity=[T('Обычное','Common'),T('Необычное','Uncommon'),T('Редкое','Rare'),T('Эпическое','Epic'),T('Легендарное','Legendary'),T('Мифическое','Mythic')];
 const colors=['var(--muted)','#409979','#5b8ee0','#a36ad6','#b17936','#c75270'];
 const row=x=>panel(T(x.ru,x.en),'<div class="muted">'+labels[x.metric]+'</div><p>'+icons[x.earned?'trophy':'activity']+' <b style="color:'+colors[x.rarity]+'">'+rarity[x.rarity]+'</b> · '+fmt(x.value)+' / '+fmt(x.target)+'</p><progress aria-label="'+esc(T(x.ru,x.en))+'" value="'+x.value+'" max="'+x.target+'"></progress><p>'+ (x.earned?T('Получено: ','Earned: ')+(x.crossed?dateStr(x.crossed):T('дата неизвестна','date unknown')):x.insufficient?T('История не подтверждена','History coverage not confirmed'):T('Осталось: ','Remaining: ')+fmt(x.remaining))+'</p>'+
 (x.peer&&D.rows.some(r=>r.c===x.peer)?'<button data-id="'+esc(x.peer)+'">'+T('Открыть профиль','Open profile')+'</button>':'')+
 (x.earned&&(pins.includes(x.key)||pins.length<3)?btn('awardPin'+x.key,pins.includes(x.key)?T('Открепить','Unpin'):T('Закрепить','Pin')):''));
 const earned=items.filter(x=>x.earned).length;
 const near=items.filter(x=>!x.earned&&!x.insufficient&&x.value>0).sort((a,b)=>b.value/b.target-a.value/a.target).slice(0,3);
 const selected=items.filter(x=>(awardCategory==='all'||x.category===awardCategory)&&(achievementFilter==='all'||(achievementFilter==='yes')===x.earned));
 return heading+panel(T('Общий прогресс','Overall progress'),'<b>'+earned+' / 53</b><progress aria-label="'+T('Общий прогресс','Overall progress')+'" value="'+earned+'" max="53"></progress><p class="muted">'+T('По всей доступной истории аккаунта, с учётом исключений.','Based on all available account history, with exclusions applied.')+'</p>')+
 (saved.egg?panel(T('Пу пу пу…','Boo hoo hoo…'),T('Зато всё посчитано','But everything is counted')):'')+
 (pins.length?'<h3>'+T('Закреплённые','Pinned')+'</h3>'+grid(items.filter(x=>x.earned&&pins.includes(x.key)).map(row).join('')):'')+
 (near.length?'<h3>'+T('Ближайшие','Closest')+'</h3>'+grid(near.map(row).join('')):'')+
 tabs(awardCategory,Object.entries(categories),'awardCategory')+
 tabs(achievementFilter,[['all',T('Все','All')],['yes',T('Получены','Earned')],['no',T('Закрыты','Locked')]],'achFilter')+
 grid(selected.map(row).join(''))
}
function entryForm(k,x={}){
 entryDraft={kind:k,uid:x.uid};
 const start=x.start||(k==='notes'?calendarAt:ago(0));
 let fields='<input id="entryTitle" maxlength="80" placeholder="'+T('Название','Title')+'" value="'+esc(x.title)+'"><div class="row"><input type="date" id="entryStart" value="'+start+'"><input type="date" id="entryEnd" value="'+(x.end||(k==='notes'?start:ago(-29)))+'"></div>';
 fields+=k==='notes'?'<input id="entryBody" maxlength="500" placeholder="'+T('Описание','Description')+'" value="'+esc(x.body)+'"><div class="row"><input type="color" id="entryColor" value="'+(x.color||'#87beff')+'"><input id="entryIcon" size="3" maxlength="4" value="'+esc(x.icon||'✦')+'"><input id="entryCategory" placeholder="'+T('Категория','Category')+'" value="'+esc(x.category)+'"></div><select id="entryCode">'+opt('',T('Без чата','No chat'),x.code)+D.rows.map(r=>opt(r.c,r.name,x.code)).join('')+'</select>':
 '<div class="row"><select id="entryMetric">'+Object.entries(goalLabels()).map(([v,n])=>opt(v,n,x.metric)).join('')+'</select><input type="number" id="entryTarget" min="1" value="'+(x.target||100)+'"></div>';
 if(k==='goals'){
  const pick=(id,label,opts,val)=>'<label>'+label+' <select id="entry'+id+'">'+opts.map(([k,v])=>opt(k,v,val)).join('')+'</select></label>';
  fields+='<div class="row">'+pick('Direction',T('Условие','Condition'),[['reach',T('Достичь','Reach')],['limit',T('Не превысить','Do not exceed')]],x.direction||(x.metric==='limit'?'limit':'reach'))+
   pick('Period',T('Период','Period'),[['day',T('День','Day')],['week',T('Неделя','Week')],['month',T('Месяц','Month')],['custom',T('Свой','Custom')]],x.period||'week')+
   pick('State',T('Состояние','State'),[['active',T('Активна','Active')],['paused',T('Пауза','Paused')],['finished',T('Завершена','Finished')]],x.state||'active')+'</div>';
 }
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
 if(x.startsWith('goalSubpage')){goalSubpage=x.slice(11);render();return true}
 if(x.startsWith('awardCategory')){awardCategory=x.slice(13);render();return true}
 if(x.startsWith('awardPin')){msg('entry',{kind:'achievement',action:'pin',key:x.slice(8)});return true}
 if(x.startsWith('achFilter')){achievementFilter=x.slice(9);render();return true}
 for(let k of ['notes','goals']){
  if(x==='add'+k||x.startsWith('edit'+k)){entryForm(k,R.journal[k].find(v=>v.uid===x.slice(9)));return true}
 }
 if(x==='deleteEntry'){modal(T('Удалить запись?','Delete entry?'),'',btn('removeEntry',T('Удалить','Delete')));return true}
 if(x==='removeEntry'||x==='saveEntry'){
  let data={...entryDraft,remove:x==='removeEntry'};
  if(!data.remove){
   for(let id of ['Title','Start','End','Body','Color','Icon','Category','Code','Metric','Target','Direction','Period','State'])data[id.toLowerCase()]=$('#entry'+id)?.value;
   if(!data.title.trim()||!data.start||!data.end||data.start>data.end||data.target!==undefined&&!(Number(data.target)>0)){notify(T('Проверьте поля','Check the fields'));return true}
  }
  $('dialog').close();msg('entry',data);return true
 }
 return false
}
