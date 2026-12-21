'use strict';
function metadataPanels(d){
 const rank=items=>items.map(([id,n])=>line(esc(id),fmt(n))).join('')||'—';
 const members=panel(T('Авторы сообщений в группах','Group authors by ID'),line(T('Известных авторов','Known authors'),d.members?fmt(d.members):'—')+
  line(T('Сообщений с автором','Messages with author'),d.authors?fmt(d.authors):'—')+rank(d.participants));
 return d.authors||scope==='group'?grid(members):'';
}


function emojiSeries(items){
 if(!items?.length)return '';
 return panel(T('Эмодзи по месяцам','Monthly emoji'),
 '<small>'+T('Число эмодзи из словаря и число проверенных сообщений за месяц.','Monthly counts of dictionary emoji and sampled messages.')+'</small>'+
 items.slice().reverse().map(v=>line(monthName(v.month)+' · '+v.top.map(([symbol,n])=>esc(symbol)+' '+fmt(n)).join('  '),fmt(v.n)+' / '+fmt(v.samples))).join(''));
}
function durationPanel(){
 const rows=['voice','round','video','audio'].filter(k=>D.types[k]);
 if(!rows.length)return '';
 return grid(rows.map(k=>{
  const t=D.types[k];
  return panel(kind(k),line(T('С длительностью','With duration'),fmt(t.timed)+' / '+fmt(t.n))+
    line(T('Всего секунд','Total seconds'),t.timed?fmt(t.ms/1000):'—')+
    line(T('Среднее, с','Mean, sec'),t.timed?fmt(t.ms/(1000*t.timed)):'—'));
 }).join(''));
}



function metadataAction(action){
 if(!['metadataAsk','metadataStart'].includes(action))return false;
 if(!c||privacy||!D.rows.length||D.rows[0].cat==='saved')return true;
 if(action==='metadataAsk'){
  modal(T('Дозагрузка метаданных','Fetch missing details'),
   '<p>'+esc(D.rows[0].name)+' · '+dateStr(D.lo)+' – '+dateStr(D.hi)+'</p><p>'+T('Плагин запросит у Telegram выбранные сообщения по ID. В базе сохранятся доступные реакции, ID авторов групп, стикеров и наборов. Текст сообщений не сохраняется.','The plugin requests existing messages from Telegram by ID. It stores available reactions, group author IDs and sticker and set IDs. Message text is discarded.')+'</p>'+
   '<p>'+T('При остановке сохранится последняя обработанная страница. Для продолжения выберите тот же чат и период. Telegram может вернуть не все поля.','Stopping keeps the last completed page. Resume with the same chat and dates. Some fields may be unavailable.')+'</p>'+
   '<label>'+T('Лимит сообщений за запуск','Messages per run')+' <select id="metaLimit">'+[100,500,1000].map(n=>opt(n,fmt(n),100)).join('')+'</select></label>',
   btn('metadataStart',T('Запросить у Telegram','Request from Telegram'),'download','primary'));
 }else{
  const limit=Number($('#metaLimit').value);
  wait();msg('metadata',{c,limit,lo:D.lo,hi:D.hi,confirm:true});
 }
 return true
}

