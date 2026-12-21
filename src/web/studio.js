'use strict';
let verifyOnce=false,cardSize='1:1';
let reportLabels=[];
function exportCard(format,collect=false){
 const source=$('canvas'),out=document.createElement('canvas');
 cardSize=$('#cardSize').value;
 const [w,h]=({'1:1':[1080,1080],'4:5':[1080,1350],'9:16':[1080,1920],'16:9':[1920,1080]})[cardSize];
 out.width=w;out.height=h;
 const ctx=out.getContext('2d'),scale=Math.min(w/source.width,h/source.height);
 ctx.fillStyle=cardMode==='annual'?'#191919':'#111';
 ctx.fillRect(0,0,w,h);
 ctx.drawImage(source,(w-source.width*scale)/2,(h-source.height*scale)/2,source.width*scale,source.height*scale);
 const url=out.toDataURL(format==='pdf'?'image/jpeg':'image/png',.96).split(',')[1];
 if(collect)return {w,h,jpeg:url};
 msg(format,{image:format==='pdf'?{w,h,jpeg:url}:url})
}
function qualityLabel(){
 const q=R.quality;
 if(!q||page===8)return '';
 const state=importing(syncState)&&syncState.a===a?'pending':!D.total?'none':q.state;
 const summary={
  partial:T('История может быть неполной','History may be incomplete'),
  complete:T('Импорт доступной истории завершён','Available history imported'),
  stale:T('Данные устарели. Обновите историю','History is out of date. Refresh to update it'),
  none:T('Нет данных','Unavailable'),pending:T('Импорт продолжается','Import in progress')
 };
 return ' · '+summary[state];
}
function storagePanel(){
 return panel(T('Локальные данные','Local data'),'<div class="stack"><select id="forgetScope">'+opt('',T('Выберите область','Choose scope'),'')+opt('account',T('Весь аккаунт ','Entire account ')+a,'')+R.chats.map(([id,cat,n])=>opt(id,(n||id)+' · '+kind(cat),'')).join('')+'</select>'+btn('forget',T('Удалить данные…','Delete data…'))+'</div>')
}
function healthPage(){
 const h=R.health,q=h.quality,s=syncState?.a===a?syncState:{};
 const size=n=>fmt(n/1048576)+' '+T('МиБ','MiB');
 const check=v=>v==null?'—':v?'OK':T('Ошибка','Error');
 return grid(metric(T('Вся база','Database'),size(h.bytes),'database')+metric(title(1),h.messages==null?'…':fmt(h.messages),'messages-square').replace('<article>','<article data-health-count>')+
 metric(title(3),fmt(h.chats),'panels-top-left')+metric(title(2),fmt(h.people),'users'),'metrics')+
 grid(panel(T('Хранилище','Storage'),line('Gram Analytics',h.build)+line('SQLite',h.sqlite+' · '+h.mode)+line(T('Схема','Schema'),h.schema)+
 line(T('Диагностика, мс','Diagnostics, ms'),fmt(h.ms))+line(T('Запросы в очереди','Queued views'),h.views)+line(T('Очередь событий','Event queue'),h.queue)+
 line(T('Кэш · сводки / чаты','Cache · views / chats'),h.cache+' / '+h.fragments)+line(T('Блоки · кэш / расчёт','Blocks · hits / builds'),fmt(h.hits)+' / '+fmt(h.rebuilt))+line('SQLite quick_check',check(h.checked))+
 line(T('Итоги выборки','Selection totals'),check(h.consistent))+(h.excluded!=null?line(T('Вне выборки','Outside selection'),fmt(h.excluded)):'')+
 (h.checkedAt?line(T('Проверено','Checked'),when(h.checkedAt)):h.previous?line(T('Предыдущая проверка','Previous check'),when(h.previous.checkedAt)+' · SQLite '+check(h.previous.checked)+' · '+check(h.previous.consistent)):line(T('Проверка','Check'),T('Не проводилась для этой выборки','Not run for this selection')))+
 '<div class="row">'+btn('verifyDb',T('Проверить','Check'),'check')+btn('healthExport','JSON','download')+btn('refresh',T('Сбросить кэш','Clear cache'))+'</div>')+
 panel(T('Импорт аккаунта','Account import'),line(T('Сохранённые позиции','Saved checkpoints'),q.saved)+line(T('Не завершено','Unfinished'),q.pending)+
 line(T('Повреждено','Invalid'),q.invalid)+line(T('Чаты без позиции импорта','Chats without a checkpoint'),q.missing)+line(T('Последний полный импорт','Last full import'),q.last?when(q.last):'—')+
 line(T('Сообщений в секунду','Messages per second'),s.rate??'—')+line(T('Повторы запросов','Retries'),s.retries??'—')+line(T('Ошибки','Failures'),s.failed??'—')+line(T('Последняя ошибка','Last error'),s.reason||R.warning?errorText(s.reason||R.warning):'—')))+
 panel(T('Резервные копии SQLite','SQLite snapshots'),
 '<p class="muted">'+T('Копия SQLite содержит имена, настройки и позиции импорта всех аккаунтов. Файл хранится без шифрования в папке плагина. Плагин оставляет три последние автоматические копии.','Each SQLite backup includes names, settings and import checkpoints for all accounts. Files are unencrypted in the plugin folder. The plugin keeps the three most recent scheduled backups.')+'</p>'+
 '<div class="row">'+btn('makeSnapshot',T('Создать копию','Back up now'),'database','primary')+
 '<select id="schedule">'+[T('Вручную','Manual'),T('Ежедневно','Daily'),T('Еженедельно','Weekly')].map((n,i)=>opt([0,1,7][i],n,h.schedule)).join('')+'</select>'+btn('schedule',T('Применить','Apply'))+'</div>'+
 h.backups.map(([name,n],i)=>'<div class="item between"><span>'+esc(name.replace(/(\d{4})(\d\d)(\d\d)(\d\d)(\d\d)\d+\.sqlite/,'$3.$2.$1 $4:$5'))+' · '+size(n)+'</span>'+btn('restoreDb'+i,T('Восстановить','Restore'))+'</div>').join(''))
}
function studioAction(x){
 if(x==='buildPdf'){
  modal(T('Состав PDF','PDF contents'),'<p class="muted">'+T('Выберите страницы и перетащите их в нужном порядке.','Choose pages and drag to reorder.')+'</p><div id="reportList" style="max-height:46vh;overflow:auto">'+reportLabels.map((s,i)=>'<div class="item" draggable="true">⠿ '+check('reportPage',i,s,true)+'</div>').join('')+'</div>',btn('sendPdf',T('Сохранить PDF','Save PDF'),'download','primary'));
  let source;
  $('#reportList').ondragstart=e=>{source=e.target.closest('.item');e.dataTransfer.setData('text/plain','page')};
  $('#reportList').ondragover=e=>{e.preventDefault();let target=e.target.closest('.item');if(source&&target&&target!==source)target[e.clientY>target.getBoundingClientRect().top+target.offsetHeight/2?'after':'before'](source)};
  return true
 }
 if(x==='sendPdf'){
  const order=selected('reportPage').map(Number),old=slide;
  if(!order.length){notify(T('Выберите страницы','Select pages'));return true}
  const pages=[];
  try{for(const index of order){slide=index;wrapped();pages.push(exportCard('pdf',true))}}
  finally{slide=old;wrapped()}
  $('dialog').close();msg('pdf',{image:{pages}});return true
 }
 if(x==='verifyDb'){
   verifyOnce=true;load();
   const b=document.querySelector('[data-act=verifyDb]');
   if(b)b.outerHTML='<span role="status" id="checkPhase">1/3 · SQLite</span>'+btn('stopCheck',T('Отменить','Cancel'));
   return true
 }
 if(x==='healthExport'){msg(x);return true}
 if(x==='makeSnapshot'){wait();msg('snapshot');return true}
 if(x==='schedule'){msg(x,{days:Number($('#schedule').value)});return true}
 if(x.startsWith('restoreDb')){
  const i=Number(x.slice(9));
  modal(T('Заменить данные всех аккаунтов?','Replace all accounts?'),esc(R.health.backups[i][0])+'<p>'+T('Перед заменой плагин сохранит текущую базу. Более поздние записи останутся только в этой копии.','The plugin backs up the current database first. Records added after the selected backup will remain only in that new copy.')+'</p>',btn('recoverDb'+i,T('Заменить','Replace')));return true
 }
 if(x.startsWith('recoverDb')){const name=R.health.backups[Number(x.slice(9))][0];$('dialog').close();wait();msg('recover',{name,confirm:true});return true}
 return false
}
