'use strict';
function blockNames(){
 return {overview:T('Сводка','Overview'),top:T('Топ чатов','Top chats'),balance:T('Баланс переписки','Message balance'),media:T('Медиа','Media'),sent:T('Исходящие','Outgoing')};
}
function builderSpec(){
 return {name:$('#presetName')?.value.trim(),blocks:selected('composeBlock'),ratio:$('#composeRatio').value,tone:$('#composeTone').value,format:$('#composeFormat').value};
}
function builderRows(){
 if($('#composeAll').checked)return D.rows;
 const ids=new Set(JSON.parse($('#composePeers').dataset.selected||'[]'));
 return D.rows.filter(r=>ids.has(r.c));
}
function reportCanvas(key,rows,spec){
 const canvas=document.createElement('canvas');
 const [w,h]={'1:1':[1080,1080],'4:5':[1080,1350],'9:16':[1080,1920],'16:9':[1920,1080]}[spec.ratio];
 canvas.width=w;canvas.height=h;
 const ctx=canvas.getContext('2d');
 const [bg,ink,muted,accent]={paper:['#faf9f5','#202324','#57595a','#147962'],dark:['#191919','#fafafa','#bdbdbd','#8ad4be'],blue:['#10203e','#f3f6ff','#b4c6de','#7dc0ff']}[spec.tone];
 ctx.fillStyle=bg;ctx.fillRect(0,0,w,h);
 const margin=w*.07,inner=w-2*margin;
 function write(text,y,size,color=ink,x=margin,width=inner){
  drawText(ctx,String(text),x,y,size,width,color,1);
 }
 write('Gram Analytics     /     '+dateStr(D.lo)+' – '+dateStr(D.hi),h*.085,31,muted);
 write(blockNames()[key],h*.2,w>h?78:60);
 const sum=k=>rows.reduce((n,r)=>n+r[k],0);
 if(key==='overview'||key==='balance'){
  const total=sum('n'),out=sum('s');
  write(key==='overview'?fmt(total):pct(out,total),h*.44,136,accent);
  write(key==='overview'?T('Сообщений','Messages'):T('Доля исходящих','Outgoing share'),h*.53,46);
  ctx.fillStyle=muted;ctx.fillRect(margin,h*.66,inner,24);
  ctx.fillStyle=accent;ctx.fillRect(margin,h*.66,inner*out/total,24);
  write(sent()+'   '+fmt(out)+'      /      '+inc()+'   '+fmt(total-out),h*.78,39);
 }else{
  const k={top:'n',media:'m',sent:'s'}[key];
  const list=rows.filter(r=>r[k]>0).sort((a,b)=>b[k]-a[k]).slice(0,7);
  if(list.length===1){
   write(reportName(list[0]),h*.41,64);
   write(fmt(list[0][k]),h*.64,134,accent);
   write(k==='m'?T('Медиафайлов','Media items'):k==='s'?sent():T('Сообщений','Messages'),h*.76,42,muted);
  }else if(!list.length)write(T('Нет событий','No events'),h*.46,48,muted);
  if(list.length>1)list.forEach((r,i)=>{
   const y=h*(.30+i*.088);
   write(reportName(r),y,36,ink,margin,inner*.69);
   write(fmt(r[k]),y,35,accent,margin+inner*.73,inner*.27);
   ctx.fillStyle=accent;ctx.fillRect(margin,y+16,inner*r[k]/list[0][k],8);
  });
 }
 write(T('Чатов в выборке · ','Chats in sample · ')+fmt(rows.length)+'     /     '+T('По данным клиента','Recorded activity'),h*.943,29,muted);
 return canvas;
}
function builderPreview(){
 const spec=builderSpec(),rows=builderRows(),box=$('#composePreview');
 box.replaceChildren();
 if(!rows.length||!spec.blocks.length){box.textContent=T('Выберите чаты и блоки','Select chats and blocks');return}
 for(const k of spec.blocks){
  const card=reportCanvas(k,rows,spec);card.removeAttribute('id');
  card.style.cssText='max-height:210px;width:auto;max-width:100%;margin:0;border-radius:8px';
  box.append(card);
 }
}
function compose(spec={}){
 const names=blockNames(),order=[...new Set([...(spec.blocks||[]),...Object.keys(names)])];
 const options=(values,current)=>values.map(v=>opt(v,v,current)).join('');
 const presets=privacy?'':'<div class="row"><select id="composeSaved">'+opt('',T('Шаблон','Template'),'')+R.templates.map((t,i)=>opt(i,t.name,'')).join('')+'</select><input id="presetName" maxlength="48" placeholder="'+T('Имя макета','Layout name')+'" value="'+esc(spec.name||'')+'">'+btn('savePreset',T('Сохранить','Save'))+(spec.name?btn('deletePreset',T('Удалить','Delete')):'')+'</div>';
 const blocks=order.map(k=>'<div class="item" data-block="'+k+'"><div class="grow">'+check('composeBlock',k,names[k],(spec.blocks||['overview','top']).includes(k))+'</div>'+btn('moveUp_'+k,'↑')+btn('moveDown_'+k,'↓')+'</div>').join('');
 const peers='<label><input id="composeAll" type="checkbox" checked>'+T('Все чаты выборки','All filtered chats')+'</label><div id="composePeers" hidden><input id="peerSearch" placeholder="'+T('Поиск','Search')+'"><div class="choice" style="max-height:148px"></div><div class="row"><button id="peerEarlier" type="button">←</button><small id="peerPage"></small><button id="peerLater" type="button">→</button></div></div>';
 modal(T('Конструктор отчётов','Report builder'),'<small>'+dateStr(D.lo)+' — '+dateStr(D.hi)+' · '+T('Даты и категория взяты из отчёта. В шаблоне сохраняется только макет. PDF включает все выбранные блоки, PNG — первый.','The report supplies the dates and category. Templates save the layout only. PDF includes every selected block. PNG saves the first.')+'</small>'+presets+peers+blocks+
 '<div class="row"><select id="composeTone">'+['dark','paper','blue'].map((v,i)=>opt(v,[T('Тёмный','Dark'),T('Бумага','Paper'),T('Синий','Blue')][i],spec.tone)).join('')+'</select><select id="composeRatio">'+options(['1:1','4:5','9:16','16:9'],spec.ratio||cardSize)+'</select><select id="composeFormat">'+options(['pdf','png'],spec.format)+'</select></div><div id="composePreview" style="display:flex;gap:8px;overflow:auto"></div>',btn('sendComposition',T('Экспорт','Export'),'download','primary'));
 const chosen=new Set();
 let offset=0;
 const step=40;
 const updatePeers=()=>{
  const text=$('#peerSearch').value.toLowerCase();
  const matches=D.rows.filter(r=>reportName(r).toLowerCase().includes(text));
  $('#peerPage').textContent=(matches.length?offset+1:0)+'–'+Math.min(offset+step,matches.length)+' / '+matches.length;
  $('#peerEarlier').disabled=!offset;
  $('#peerLater').disabled=offset+step>=matches.length;
  $('#composePeers .choice').scrollTop=0;
  $('#composePeers .choice').innerHTML=matches.slice(offset,offset+step).map(r=>check('composePeer',r.c,reportName(r),chosen.has(r.c))).join('');
  $('#composePeers').dataset.selected=JSON.stringify([...chosen]);
 };
 $('#peerSearch').oninput=()=>{offset=0;updatePeers()};
 $('#peerEarlier').onclick=()=>{offset=Math.max(0,offset-step);updatePeers()};
 $('#peerLater').onclick=()=>{offset+=step;updatePeers()};
 $('#composeSaved')?.addEventListener('change',e=>compose(R.templates[e.target.value]||{}));
 $('#composeAll').onchange=e=>{$('#composePeers').hidden=e.target.checked;if(!e.target.checked)updatePeers()};
 $('#composePeers').onchange=e=>{
  if(e.target.dataset.group==='composePeer'){
   if(e.target.checked)chosen.add(e.target.value);else chosen.delete(e.target.value);
   $('#composePeers').dataset.selected=JSON.stringify([...chosen]);
  }
 };
 $('#composePreview').parentElement.onchange=()=>{if($('#composePreview'))builderPreview()};
 builderPreview();
}
function builderAction(x){
 if(x==='makeReport'){compose();return true}
 if(/^move(Up|Down)_/.test(x)){
  const row=$('[data-block="'+x.split('_')[1]+'"]'),up=x.startsWith('moveUp');
  const other=up?row.previousElementSibling:row.nextElementSibling;
  if(other?.dataset.block){if(up)other.before(row);else other.after(row);builderPreview()}
  return true
 }
 if(!['savePreset','deletePreset','sendComposition'].includes(x))return false;
 const spec=builderSpec(),rows=builderRows();
 if(x!=='sendComposition'){
  if(privacy)return true;
  if(!spec.name||(!spec.blocks.length&&x==='savePreset')){notify(T('Укажите имя и блоки','Specify name and blocks'));return true}
  spec.remove=x==='deletePreset';
  if(spec.remove&&!R.templates.some(t=>t.name===spec.name))return true;
  $('dialog').close();msg('template',{template:spec});return true
 }
 if(!rows.length||!spec.blocks.length)return true;
 const cards=spec.blocks.map(k=>reportCanvas(k,rows,spec));
 $('dialog').close();
 if(spec.format==='png')msg('png',{image:cards[0].toDataURL('image/png').split(',')[1]});
 else msg('pdf',{image:{pages:cards.map(c=>({w:c.width,h:c.height,jpeg:c.toDataURL('image/jpeg',.94).split(',')[1]}))}});
 return true
}
