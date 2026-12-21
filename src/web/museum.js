'use strict';
let eraDraft=[];
function museumPage(){
 const names=new Map(D.rows.map(x=>[x.c,x.name])),first=Object.keys(D.daily).sort()[0];
 const oldest=D.rows.filter(x=>x.cat==='person').sort((x,y)=>x.first-y.first);
 const historic=R.anniversaries||[];
 const years={};for(const [d,pair] of Object.entries(D.daily))years[d.slice(0,4)]=(years[d.slice(0,4)]||0)+pair[0]+pair[1];
 const canEdit=!privacy&&period==='all'&&!scope&&!currentGroup;
 return grid(metric(T('Первое событие','First event'),dateStr(first),'history','',true)+metric(T('Пиковый год','Peak year'),peak(years),'trophy')+
 metric(T('Пиковый месяц','Peak month'),monthName(peak(D.months)),'calendar-days','',true)+metric(T('Дней подряд','Day streak'),D.streak,'activity'),'metrics')+
 panel(T('Эпохи общения','Communication eras'),'<div class="between"><p class="muted">'+(R.manual?T('Свои границы по месяцам','Custom monthly boundaries'):T('Границы зависят от числа сообщений и состава личных контактов в соседних двухмесячных периодах. Пропуски могут изменить результат.','Boundaries depend on message counts and shared contacts in adjacent two-month periods. Missing history can affect the dates.'))+'</p>'+(canEdit?btn('eraEditor',T('Изменить эпохи','Edit eras'),'settings-2'):privacy?'':'<small>'+T('Редактирование доступно за всё время без фильтров','Edit with all dates and no filters')+'</small>')+'</div>'+
 '<div class="eraStrip">'+R.eras.map((x,i)=>{
 const previous=R.eras[i-1];
 return '<article><small>'+dateStr(x.start)+' — '+dateStr(x.until)+'</small><h2>'+esc(x.title||monthName(x.month))+'</h2><div class="metric sm">'+fmt(x.total)+'</div><small>'+fmt(x.days)+T(' дн.',' days')+' · '+fmt(x.total/x.days)+T(' в день ',' per day ')+(previous?change(x.total/x.days,previous.total/previous.days):'')+'</small>'+
 line(T('Пик','Peak'),monthName(x.best)+' · '+fmt(x.peak))+x.leaders.map(([id,n])=>'<div data-id="'+id+'">'+line(names.get(id)||'—',fmt(n))+'</div>').join('')+btn('eraView'+i,T('Открыть период','Open period'),'arrow-up-right')+'</article>'
 }).join('')+'</div>')+
 grid(panel(T('Самые давние контакты','Earliest contacts'),oldest.slice(0,10).map(x=>'<div data-id="'+x.c+'">'+line(x.name,dateStr(iso(new Date(x.first*1000))))+'</div>').join('')||emptyList())+
 panel(T('Ближайшие годовщины','Upcoming anniversaries'),historic.map(x=>{
 const remaining=x.days===0?T('Сегодня','Today'):x.days===1?T('Завтра','Tomorrow'):T('Дней до даты: ','Days until: ')+fmt(x.days);
 return `<button class="item anniversary" data-id="${x.c}">${avatar(x.c,x.name)}<span class="grow"><b>${esc(x.name)}</b><small>${dateStr(x.first)} → ${dateStr(x.next)} · ${T('Лет','Years')}: ${x.years}</small></span><span>${remaining}<small>${T('Сообщений','Messages')}: ${fmt(x.count)}</small></span></button>`
 }).join('')+(historic.length?`<p class="muted">${T('По первому доступному сообщению: при неполной истории дата может отличаться. 29 февраля отмечается 28 февраля в невисокосный год.','Based on the first available message: incomplete history can shift dates. February 29 falls on February 28 in non-leap years.')}</p>`:emptyList())))+milestonesPanel()
}
function drawEras(){
 const rows=eraDraft.map((x,i)=>'<div class="row"><input class="eraMonth" type="month" '+(!i?'disabled':'')+' min="'+D.lo.slice(0,7)+'" max="'+D.hi.slice(0,7)+'" value="'+x.month+'">'+
 '<input class="eraName" maxlength="64" placeholder="'+monthName(x.month)+'" value="'+esc(x.title)+'">'+(i?btn('eraJoin'+i,T('К предыдущей','Merge up')):'')+'</div>').join('');
 modal(T('Начало и название эпохи','Era starts and names'),'<div class="stack" style="max-height:48vh;overflow:auto">'+rows+'</div>',btn('eraAuto',T('Авто','Auto'))+btn('eraAdd',T('Добавить','Add'))+btn('eraSave',T('Сохранить','Save'),'check','primary'))
}
function museumAction(x){
 if(x.startsWith('eraView')){let era=R.eras[Number(x.slice(7))];from=era.start;until=era.until;period='custom';page=0;reset();load();return true}
 if(!x.startsWith('era')||privacy)return false;
 if(x==='eraEditor'){eraDraft=R.eras.map(({month,title})=>({month,title}));drawEras();return true}
 if(x==='eraAuto'){modal(T('Сбросить свои эпохи?','Reset custom eras?'),'',btn('eraReset',T('Сбросить','Reset')));return true}
 if(x==='eraReset'){$('dialog').close();msg('eras',{items:[]});return true}
 const names=all('.eraName');eraDraft=all('.eraMonth').map((field,i)=>({month:field.value,title:names[i].value}));
 if(x.startsWith('eraJoin')){eraDraft.splice(Number(x.slice(7)),1);drawEras();return true}
 if(x==='eraAdd'){
  const available=monthsInRange().find(m=>!eraDraft.some(x=>x.month===m));
  if(!available){notify(T('Свободных месяцев нет','No free months'));return true}
  eraDraft.push({month:available,title:''});eraDraft.sort((a,b)=>a.month.localeCompare(b.month));drawEras();return true
 }
 if(x==='eraSave'){
  if(eraDraft.some((d,i)=>d.month<D.lo.slice(0,7)||d.month>D.hi.slice(0,7)||i&&d.month<=eraDraft[i-1].month)){notify(T('Проверьте порядок месяцев','Check month order'));return true}
  $('dialog').close();msg('eras',{items:eraDraft});return true
 }
 return false
}
