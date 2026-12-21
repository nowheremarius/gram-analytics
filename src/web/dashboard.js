'use strict';
let layoutDraft=null;
const defaultLayout=()=>({order:Array.from({length:14},(_,i)=>i),hidden:[],wide:[1,11]});
function widgets(){
 const p=D.prev;
 return [metrics,daily,types,()=>metric(title(2),fmt(D.people),'users',change(D.people,p?.people)),
 ()=>metric(title(3),fmt(D.rows.length),'panels-top-left',change(D.rows.length,p?.chats)),
 ()=>metric(T('Пиковый день','Peak day'),dateStr(peak(sums())),'calendar-days','',true),
 ()=>metric(T('Пиковый час','Peak hour'),peak(D.hours)+':00','clock-3','',true),
 ()=>topList(true),()=>topList(false),()=>daily(true),hours,heat,
 ()=>metric(T('Дней подряд','Day streak'),fmt(D.streak),'activity'),
 ()=>metric(T('Активные дни','Active days'),fmt(Object.keys(D.daily).length),'calendar-days')]
}
function overview(){
 const layout=R.layout||defaultLayout(),items=widgets();
 return '<div class="board">'+layout.order.filter(i=>!layout.hidden.includes(i)&&(!effectiveScope()||i!==7)).map(i=>{
  let span=i===0||layout.wide.includes(i)?4:[3,4,5,6,12,13].includes(i)?1:2;
  return '<div class="widget span'+span+'">'+items[i]()+'</div>'
 }).join('')+'</div>'
}
function layoutForm(){
 const labels=[T('Главные показатели','Summary'),title(4),title(5),title(2),title(3),T('Пиковый день','Peak day'),T('Пиковый час','Peak hour'),T('Топ-5 · ','Top 5 · ')+title(2),T('Топ-5 · ','Top 5 · ')+title(3),T('Дни · столбцы','Day bars'),T('Часы','Hours'),T('Тепловая карта','Heatmap'),T('Дней подряд','Day streak'),T('Активные дни','Active days')];
 const rows=layoutDraft.order.map(i=>'<div class="item" draggable="true" data-tile="'+i+'"><span>⠿</span><div class="grow">'+check('tiles',i,labels[i],!layoutDraft.hidden.includes(i))+'</div>'+(i?check('widths',i,T('Во всю ширину','Full width'),layoutDraft.wide.includes(i)):'')+'</div>').join('');
 modal(T('Порядок блоков · мышь или Alt + ↑/↓','Drag rows or use Alt + ↑/↓'),'<div id="tileList">'+rows+'</div>',btn('resetBoard',T('По умолчанию','Defaults'))+btn('saveBoard',T('Сохранить','Save'),'check','primary'));
 let source;
 $('#tileList').onkeydown=e=>{
  if(!e.altKey||!['ArrowDown','ArrowUp'].includes(e.key))return;
  const row=e.target.closest('[data-tile]'),up=e.key==='ArrowUp';
  const target=up?row.previousElementSibling:row.nextElementSibling;
  if(!target)return;
  e.preventDefault();target[up?'before':'after'](row);e.target.focus()
 };
 $('#tileList').ondragstart=e=>{source=e.target.closest('[data-tile]');e.dataTransfer.setData('text/plain',source.dataset.tile)};
 $('#tileList').ondragover=e=>{e.preventDefault();let target=e.target.closest('[data-tile]');if(source&&target&&target!==source)target[e.clientY>target.getBoundingClientRect().top+target.offsetHeight/2?'after':'before'](source)}
}
function welcomePanel(){
 return panel(T('Добро пожаловать в Gram Analytics','Welcome to Gram Analytics'),
 '<p>'+T('Проверьте аккаунт, срок хранения и исключения. Загрузите историю или начните с новых сообщений. Словарь и экспериментальный индекс по умолчанию выключены.','Review your account, retention period and exclusions. Import past messages or start with new ones. The dictionary and experimental index are off by default.')+'</p><div class="row">'+btn('nav8',title(8),'settings-2')+btn('help',T('Справка','Help'))+btn('welcome',T('Пропустить','Skip'))+'</div>')
}
function dashboardAction(x){
 if(x==='inbox'){
  const names={finished:T('Импорт завершён','Import finished'),stopped:T('Импорт остановлен','Import stopped'),error:T('Ошибка импорта','Import failed'),partial:T('Импорт с пропусками','Partial import'),backup:T('Создана копия','Snapshot saved')};
  modal(T('Уведомления','Notifications'),'<div class="choice">'+(R.inbox.items.map(([t,k,n])=>line(names[k]+(k==='backup'?'':' · +'+fmt(n)),when(t))).join('')||emptyList())+'</div>',btn('noticeRead',T('Прочитано','Read'))+btn('noticeMute',R.inbox.muted?T('Включить','Enable'):T('Отключить','Mute'))+btn('noticeClear',T('Очистить','Clear')));return true
 }
 if(x==='noticeClear'){modal(T('Очистить уведомления?','Clear notifications?'),'',btn('noticeDelete',T('Очистить','Clear')));return true}
 if(['noticeRead','noticeMute','noticeDelete','welcome'].includes(x)){
  $('dialog').close();msg('inbox',{action:({noticeRead:'read',noticeMute:'mute',noticeDelete:'clear',welcome:'welcome'})[x],confirm:x==='noticeDelete'});return true
 }
 if(x==='editBoard'||x==='resetBoard'){layoutDraft=x==='resetBoard'?defaultLayout():R.layout||defaultLayout();layoutForm();return true}
 if(x==='saveBoard'){
  let order=all('[data-tile]').map(el=>Number(el.dataset.tile)),hidden=order.filter(i=>!selected('tiles').includes(String(i)));
  if(hidden.length===order.length){notify(T('Оставьте хотя бы один блок','Keep at least one widget'));return true}
  $('dialog').close();msg('dashboard',{layout:{order,hidden,wide:selected('widths').map(Number)}});return true
 }
 if(x==='commands'){commands();return true}
 if(x==='help'){
  modal('Gram Analytics '+releaseVersion,'<p>'+T('Ctrl+K открывает поиск по чатам и разделам. Внизу боковой панели можно настроить меню. Чтобы переставить блоки обзора, нажмите «Настроить обзор».','Press Ctrl+K to find a chat or page. Customize the menu at the bottom of the sidebar. Use Edit dashboard to rearrange widgets.')+'</p><p>'+T('В разделе «Обзор» выберите скорость и запустите импорт. После остановки он продолжится с сохранённой позиции. В карточке чата можно отдельно запросить недостающие данные о реакциях и стикерах.','Start the import from Overview and choose a speed. You can resume from the last checkpoint. Open a chat in Analytics to fetch missing reaction and sticker details.')+'</p><p>'+T('В базе есть имена, ID, даты и статистика сообщений. Для просмотра переписки плагин запрашивает текст у Telegram. Копии SQLite содержат данные всех аккаунтов и заметки. Храните их в закрытой папке.','The database contains names, IDs, dates and message statistics. Chat previews request message text from Telegram. Keep SQLite backups private. They contain notes and data for every account.')+'</p>',btn('close',T('Понятно','Got it')));return true
 }
 return false
}
function commands(){
 if(pendingView||!R||R.a!==a)return;
 modal(T('Разделы и чаты','Pages and chats'),'<input id="commandQuery" autofocus placeholder="'+T('Поиск','Search')+'"><div id="commandItems" class="choice"></div>');
 const input=$('#commandQuery');
 input.oninput=()=>{
  const matches=n=>n.toLowerCase().includes(input.value.toLowerCase());
  $('#commandItems').innerHTML=pages.map((_,i)=>i!==2&&(!R.basic||basicPages.includes(i))&&matches(title(i))?btn('nav'+i,title(i),navIcons[i]):'').join('')+
  D.rows.filter(r=>matches(r.name)).slice(0,40).map(r=>'<button data-id="'+r.c+'">'+esc(r.name)+'</button>').join('');
 };
 input.oninput();input.focus();
 $('#commandItems').addEventListener('click',e=>{if(e.target.closest('button'))$('dialog').close()});
 input.onkeydown=e=>{if(e.key==='Enter')$('#commandItems button')?.click()}
}
document.addEventListener('keydown',e=>{
 if(!R||pendingView||$('dialog').open)return;
 if(e.ctrlKey&&e.code==='KeyK'){e.preventDefault();commands()}
 if(e.key==='F1'){e.preventDefault();run('help')}
})
