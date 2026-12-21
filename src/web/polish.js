let scope='',skin={},pendingView=0,previewToken=0,viewTimer=0;
function monthName(v){
 if(!/^\d{4}-\d{2}$/.test(v))return v;
 return localFormat('month',{month:'long'}).format(new Date(v+'-01T12:00:00'))+' '+v.slice(0,4)
}
function displayDate(v){return /^\d{4}-\d\d-\d\d$/.test(v)?dateStr(v):monthName(v)}
const palette={mono:['#f5f5f5','#191919'],blue:['#87beff','#155ab0'],mint:['#75dbbb','#006b52'],violet:['#b8a0ff','#6237c7'],peach:['#ffb37c','#a93c07'],rose:['#ff9bb9','#ad2052']};
function accentFor(theme,color){
 if(theme==='graphite'&&(!color||color==='mono'))return '#a9c7ed';
 return (palette[color]||palette.mono)[+(theme==='light')]
}
function applySkin(v){
 let root=document.documentElement;
 root.style.setProperty('--accent',accentFor(cfg.theme,v.color));
 root.dataset.motion=v.motion||'full';
 root.toggleAttribute('data-compact',!!v.compact);
 root.dataset.size=v.size||'normal';root.dataset.soft='yes';
 root.style.setProperty('--snow-opacity',String((v.snowOpacity??45)/100));
 let flakes=$('#flakes');
 if(!v.snow||root.dataset.motion!=='full'||document.hidden||matchMedia('(prefers-reduced-motion: reduce)').matches){flakes?.remove();return}
 if(flakes)return;
 flakes=document.createElement('div');flakes.id='flakes';flakes.setAttribute('aria-hidden','true');
 for(let i=0;i<34;i++){let f=document.createElement('i');f.style.cssText=`left:${(i*67)%100}%;animation-duration:${9+i%9}s;animation-delay:-${i%15}s;width:${2+i%3}px`;flakes.append(f)}
 document.body.append(flakes)
}
document.addEventListener('visibilitychange',()=>applySkin(skin));
matchMedia('(prefers-reduced-motion: reduce)').addEventListener('change',()=>applySkin(skin));
function appearance(){
 const names=T(['Нейтральный','Небо','Мята','Сирень','Персик','Роза'],['Neutral','Sky','Mint','Lilac','Peach','Rose']);
 return panel(T('Оформление','Appearance'),`<div class="stack" id="appearance">
 <label>${T('Тема','Theme')}<select id="theme">${opt('dark',T('Монохром','Monochrome'),cfg.theme)+opt('graphite',T('Графит','Graphite'),cfg.theme)+opt('light',T('Светлая','Light'),cfg.theme)}</select></label><div class="row">${Object.keys(palette).map((v,i)=>`<button data-act="tint-${v}" class="swatch" aria-pressed="${(skin.color||'mono')===v}" title="${names[i]}" aria-label="${names[i]}" style="--tint:${palette[v][+(cfg.theme==='light')]}"></button>`).join('')}</div>
 <div class="theme-samples" aria-label="${T('Образцы тем','Theme samples')}">${['dark','graphite','light'].map((v,i)=>`<button type="button" data-act="prefsTheme-${v}" class="sample-${v}">${T(['Монохром','Графит','Светлая'],['Monochrome','Graphite','Light'])[i]}</button>`).join('')}</div>
 <div class="row"><label>${T('Плотность','Density')}<select id="density">${['dense','normal','large'].map((v,i)=>opt(v,T(['Компактная','Стандартная','Просторная'],['Compact','Standard','Spacious'])[i],skin.size||'normal')).join('')}</select></label>
 <label>${T('Анимации','Motion')}<select id="motion">${['off','minimal','medium','full'].map((v,i)=>opt(v,T(['Отключены','Минимальные','Умеренные','Полные'],['Off','Minimal','Moderate','Full'])[i],skin.motion||'full')).join('')}</select></label>
 ${check('snow','1',T('Снег','Snow'),skin.snow)}<label>${T('Прозрачность снега','Snow opacity')}<input id="snowOpacity" type="range" min="10" max="80" value="${skin.snowOpacity??45}"></label></div>
 <div class="look-preview" aria-hidden="true"><i></i><span>${T('Пример строки','Sample row')}</span><b>24</b></div><div class="actions">${btn('defaultStyle',T('Сбросить оформление','Reset appearance'))}</div></div>`,'full')
}
function styleAction(action){
 if(action.startsWith('tint-')){
  skin.color=action.slice(5);
  all('.swatch').forEach(el=>el.setAttribute('aria-pressed',el.dataset.act===action));
 }else if(action==='defaultStyle'){
  cfg.theme=document.documentElement.className='dark';skin={compact:!!skin.compact,color:'mono',size:'normal',snowOpacity:45,snow:false,motion:'full'};
  const card=document.createElement('template');
  card.innerHTML=appearance();
  $('#appearance').innerHTML=card.content.querySelector('#appearance').innerHTML;
  const effects=$('#prefsEffects');
  if(effects)for(const sel of ['#motion','input[data-group=snow]','#snowOpacity']){
    const next=$('#appearance '+sel), old=effects.querySelector(sel);
    if(next&&old)old.closest('label').replaceWith(next.closest('label'))
  }
 }else if(action==='saveStyle'){
  msg('style',{theme:cfg.theme,style:{color:'mono',size:'normal',...skin}})
 }else return false;
 applySkin(skin);if(action!=='saveStyle')msg('style',{theme:cfg.theme,style:{color:'mono',size:'normal',...skin},quiet:true});return true
}
function drawText(ctx,v,x,y,size,width,color,maxLines=1){
 const text=String(v??'');ctx.fillStyle=color;
 const set=n=>{ctx.font='600 '+n+'px "Segoe UI",sans-serif'};
 const fits=t=>ctx.measureText(t).width<=width;
 let z=size,lines=[];
 for(;z>=Math.min(size,24);z-=2){
  set(z);lines=[''];
  for(let part of text.split(/(\s+)/)){
   let i=lines.length-1;
   if(fits(lines[i]+part))lines[i]+=part;
   else if(lines[i])lines.push(part.trimStart());
   else lines[i]=part
  }
  if(lines.length<=maxLines&&lines.every(fits))break
 }
 if(z<Math.min(size,24)){z=Math.min(size,24);set(z);lines=[text]}
 lines.forEach((s,i)=>{
  if(!fits(s)){let chars=Array.from(s);while(chars.length&&!fits(chars.join('')+'…'))chars.pop();s=chars.join('')+'…'}
  ctx.fillText(s,x,y+(i-(lines.length-1)/2)*z*1.14)
 })
}
function scopeMenu(){
 return `<select id="scope" aria-label="${T('Тип чата','Chat type')}">${opt('',T('Все чаты','All chats'),scope)+['person','group','channel','bot','saved'].map((v,i)=>opt(v,T(['Личные','Группы','Каналы','Боты','Избранное'],['Private','Groups','Channels','Bots','Saved'])[i],scope)).join('')}</select>`
}
function jump(code,mid=0){
 return `<button type="button" class="jump" data-jump="${esc(code)}" data-mid="${mid}" title="${mid?T('К сообщению','Go to message'):T('Перейти к чату','Open chat')}" aria-label="${mid?T('К сообщению','Go to message'):T('Перейти к чату','Open chat')}">${icons['arrow-up-right']}</button>`
}

let privateReport=false;
function reportName(r){return privateReport&&page===7?T('Чат ','Chat ')+(D.rows.indexOf(r)+1):r.name}
function pinButton(code){
 const active=R.pins?.includes(code),text=active?T('Открепить','Unpin'):T('Закрепить','Pin');
 return `<button data-pin="${esc(code)}" title="${text}" aria-label="${text}" class="jump star ${active?'pinned':''}" aria-pressed="${!!active}">${active?'★':'☆'}</button>`
}
function favorites(){
 const pinned=(R.pins||[]).map(id=>D.rows.find(r=>r.c===id)).filter(Boolean);
 return pinned.length?`<div class="row favorites">${pinned.map(r=>`<button data-id="${r.c}">${avatar(r.c,r.name)}<span class="ellipsis">${esc(r.name)}</span><small>${fmt(r.n)}</small></button>`).join('')}</div>`:''
}
function openChat(code,mid=0,older=false,preview=false){
 if(privacy)return;
 const token=++previewToken;
 const name=D.rows.find(r=>r.c===code)?.name||code;
 modal(name,`<div id="chatPane">${T('Загружаем сообщения…','Loading messages…')}</div>`);
 msg('open',{c:code,mid,older,preview,token});
 setTimeout(()=>{if(token===previewToken&&$('#chatPane')&&!$('#chatPane .bubbles'))chatPanel({code,mid,issue:'timeout'})},20000)
}
function chatPanel(r){
 let pane=$('#chatPane');if(!pane)return;
 const items=r.items||[],focus=r.mid&&!r.older;
 const found=items.some(m=>m[0]===r.mid);
 const missing=focus&&!found;
 let note=r.issue==='wait'?T('Telegram просит подождать.','Please wait before retrying.'):r.issue||!items.length?T('Переписка недоступна.','Chat unavailable.'):missing?T('Telegram не вернул это сообщение. Ниже показаны сообщения рядом с ним.','Telegram did not return this message. Nearby messages appear below.'):'';
 pane.innerHTML=`<div class="between"><small>ID ${esc(r.code.slice(1))}${focus?' · № '+r.mid:''}</small><small>${T('Только просмотр','Read only')}</small></div><p>${esc(note)}</p><div class="bubbles">${items.map(([id,t,out,k,text])=>`<div class="bubble ${out?'mine':''} ${focus&&id===r.mid?'target':''}"><small>${out?T('Вы','You'):T('Входящее','Incoming')} · ${when(t)} · № ${id}</small><div>${k==='text'?'':'['+esc(kind(k))+'] '}${esc(text)}</div></div>`).join('')}</div><div class="actions">${items.length?btn('older',T('Ранее','Earlier')):btn('retryChat',T('Повторить','Retry'))}${btn('close',T('Закрыть','Close'))}</div>`;
 let box=$('.bubbles'),target=$('.bubble.target');
 if(target)target.scrollIntoView({block:'center'});else box.scrollTop=box.scrollHeight;
 let prev=$('[data-act=older]');if(prev)prev.onclick=()=>openChat(r.code,items[0][0],true,true);
 let retry=$('[data-act=retryChat]');if(retry)retry.onclick=()=>openChat(r.code,r.mid,r.older,true)
}
function rewindYear(){
 let dt=new Date(ago(0)+'T12:00:00'),m=dt.getMonth();dt.setFullYear(dt.getFullYear()-1);
 if(dt.getMonth()!==m)dt.setDate(0);
 pastDay=iso(dt);load()
}
function memories(){
 let day=(pastDay||ago(0)).slice(5);
 const dates=Object.keys(D.daily).filter(d=>d.slice(5)===day).sort().reverse();
 return panel(T('В этот день','On this day'),dates.map(d=>`<button class="memory" data-day="${d}">${dateStr(d)} · ↑ ${fmt(D.daily[d][0])} ↓ ${fmt(D.daily[d][1])}</button>`).join('')||T('За этот день событий нет','No activity on this date'),'memories')
}

// Preferences stay mounted so navigating categories never discards unsaved input.
let prefsGroup=0,prefsOpened=false,prefsAccount=null,prefsPositions={},prefsQuery='';
function mountPreferences(){
 const layout=$('#prefsLayout');if(!layout)return;
 if(prefsAccount!==a){prefsAccount=a;prefsGroup=0;prefsOpened=false;prefsPositions={};prefsQuery=''}
 const body=$('#prefsBody .grid'), cards=[...body.children];
 const effects=panel(T('Эффекты','Effects'),'<div class="stack" id="prefsEffects"></div>');
 body.insertAdjacentHTML('beforeend',effects);
 const effectCard=body.lastElementChild;
 effectCard.lastElementChild.insertAdjacentHTML('beforeend','<div class="look-preview motion-preview" aria-hidden="true"><i></i><span>'+T('Пример движения','Motion preview')+'</span><b>●</b></div>');
 for (const sel of ['#motion','input[data-group=snow]','#snowOpacity']) {
   const el=$(sel); if(el) effectCard.lastElementChild.append(el.closest('label'));
 }
 body.insertAdjacentHTML('beforeend',panel(T('Производительность','Performance'),btn('nav15',T('Диагностика и кэш','Diagnostics and cache'))));
 const perf=body.lastElementChild;
 body.insertAdjacentHTML('beforeend',panel(T('Цели','Goals'),btn('nav17',T('Открыть цели','Open goals'))));
 const goals=body.lastElementChild;
 const groups=[
  [T('Основные','General'),cards[7]],
  [T('Оформление','Appearance'),cards[0]],
  [T('Навигация','Navigation'),cards[2]],
  [T('Эффекты','Effects'),effectCard],
  [T('Аналитика','Analytics'),cards[5],cards[6]],
  [T('Цели','Goals'),goals],
  [T('Импорт','Import'),cards[3]],
  [T('Производительность','Performance'),perf],
  [T('Конфиденциальность','Privacy'),cards[9],cards[10]],
  [T('Управление данными','Data management'),cards[8],cards[4],cards[11]],
  [T('О плагине','About'),cards[1]]
 ];
 for(const [i,[name,...items]] of groups.entries()){
   for(const el of items.filter(Boolean))el.dataset.prefGroup=i;
 }
 $('#prefsMenu').innerHTML=groups.map(([name],i)=>btn('prefsGroup'+i,name)).join('');
 $('#preferences').value=prefsQuery;
 preferenceSearch(prefsQuery);
}
function preferenceSearch(value){
 prefsQuery=value;
 const q=value.trim().toLocaleLowerCase(), cards=all('[data-pref-group]');
 const matches=cards.filter(el=>el.textContent.toLocaleLowerCase().includes(q));
 if(q&&matches.length&&!matches.some(el=>+el.dataset.prefGroup===prefsGroup)){prefsGroup=+matches[0].dataset.prefGroup}
 if(q) prefsOpened=!!matches.length;
 $('#prefsLayout').classList.toggle('prefs-open',prefsOpened);
 $('#matches').textContent=q&&!matches.length?T('Ничего не найдено','No matches'):'';
 const save=$('#prefsBody [data-act=save]');
 if(save)save.hidden=![0,8].includes(prefsGroup)||!matches.length;
 cards.forEach(el=>{
   el.hidden=+el.dataset.prefGroup!==prefsGroup || !matches.includes(el);
   for(const control of el.querySelectorAll('label,button,p,small,h2')){
     control.classList.toggle('pref-match',!!q && control.textContent.toLocaleLowerCase().includes(q));
   }
 });
 all('#prefsMenu button').forEach((el,i)=>{
   el.setAttribute('aria-pressed',String(i===prefsGroup));
   el.hidden=!!q&&!matches.some(card=>+card.dataset.prefGroup===i);
 });
}
function preferencesAction(action){
 if(!$('#prefsLayout'))return false;
 if(action.startsWith('prefsTheme-')){
   $('#theme').value=action.slice(11);
   $('#theme').dispatchEvent(new Event('change',{bubbles:true}));
   return true
 }
 if(action==='prefsResetNavigation'){msg('navigation',{layout:sideDefault()});return true}
 if(action==='prefsResetEffects'){
   skin.motion='full';skin.snow=false;skin.snowOpacity=45;
   $('#motion').value='full';$('input[data-group=snow]').checked=false;$('#snowOpacity').value='45';
   applySkin(skin);msg('style',{theme:cfg.theme,style:{color:'mono',size:'normal',...skin},quiet:true});return true
 }
 if(action==='prefsResetPrivacy'){
   all('[data-group=hide],[data-group=skip],[data-group=exclude]').forEach(el=>el.checked=false);
   $('input[data-group=collectHidden]').checked=false;return true
 }
 const section=$('section');
 prefsPositions[prefsGroup]=section.scrollTop;
 if(action==='prefsBack'){
   prefsOpened=false;preferenceSearch('');$('#preferences').value='';section.scrollTop=0;return true
 }
 if(action.startsWith('prefsGroup')){
   prefsGroup=Number(action.slice(10));prefsOpened=true;preferenceSearch(prefsQuery);section.scrollTop=prefsPositions[prefsGroup]||0;return true
 }
 return false
}
