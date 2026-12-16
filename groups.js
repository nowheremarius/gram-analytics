'use strict';
let currentGroup='',groupSelection=new Set(),editingGroup='',groupOffset=0;
function groupFilter(){
 return !privacy&&![8,15,17].includes(page)?currentGroup:''
}
function groupPicker(){
 if(privacy||R.a!==a||!R.groups?.length||[8,15,17].includes(page))return '';
 return '<select id="localGroup" style="max-width:160px" aria-label="'+T('Категории','Categories')+'">'+opt('',T('Все категории','All categories'),currentGroup)+R.groups.map(g=>opt(g.uid,g.icon+' '+g.title,currentGroup)).join('')+'</select>'
}
function categoryPanel(){
 const labels=T('Категории контактов','Contact categories');
 if(currentGroup)return '<div class="row xtabs">'+btn('allGroups',T('Все категории','All categories'),'arrow-left')+'</div>';
 const names=new Map(D.rows.map(r=>[r.c,r]));
 const cards=R.groups.map(g=>{
  let active=g.members.map(id=>names.get(id)).filter(Boolean);
  const sum=k=>fmt(active.reduce((n,r)=>n+r[k],0));
  return '<div class="item between"><button data-act="selectGroup'+g.uid+'" style="border-left:4px solid '+g.color+'">'+esc(g.icon+' '+g.title)+'</button><small>'+active.length+' / '+g.members.length+' · ↑ '+sum('s')+' ↓ '+sum('i')+' · '+title(5)+' '+sum('m')+'</small>'+btn('editGroup'+g.uid,T('Изменить','Edit'))+'</div>'
 }).join('');
 return '<details class="xtabs"><summary>'+labels+' · '+R.groups.length+'</summary><article>'+btn('createGroup',T('Создать категорию','Create category'))+'<p class="muted">'+T('Сначала указано число активных контактов за период, затем размер категории. Один контакт может входить в несколько категорий.','The first number counts active contacts in this period. The second counts all contacts in the category. Categories can overlap.')+'</p>'+cards+'</article></details>'
}
function groupRows(){
 const term=$('#groupSearch').value.toLowerCase(),peers=D.rows.filter(r=>r.cat==='person'&&r.name.toLowerCase().includes(term));
 groupOffset=Math.min(groupOffset,Math.max(0,Math.floor((peers.length-1)/60)*60));
 const slice=peers.slice(groupOffset,groupOffset+60);
 $('#groupList').innerHTML=slice.map(r=>check('groupContact',r.c,r.name,groupSelection.has(r.c))).join('')||emptyList();
 $('#groupList').onchange=e=>{if(e.target.checked)groupSelection.add(e.target.value);else groupSelection.delete(e.target.value)};
 $('#groupBulk').onclick=()=>{for(const r of peers)groupSelection.add(r.c);groupRows()};
 $('#groupPage').textContent=(peers.length?groupOffset+1:0)+'–'+(groupOffset+slice.length)+' / '+peers.length;
 $('#groupPrev').disabled=!groupOffset;$('#groupNext').disabled=groupOffset+60>=peers.length
}
function editCategory(g={}){
 editingGroup=g.uid||'';groupSelection=new Set(g.members||[]);groupOffset=0;
 modal(T('Категория контактов','Contact category'),
 '<div class="row"><input type="color" id="groupColor" value="'+(g.color||'#85bffe')+'"><input size="3" maxlength="4" id="groupIcon" value="'+esc(g.icon||'✦')+'"><input id="groupTitle" maxlength="48" placeholder="'+T('Название','Name')+'" value="'+esc(g.title)+'"></div>'+
 '<input id="groupSearch" placeholder="'+T('Найти в текущей выборке','Search in current selection')+'"><div class="row"><button id="groupBulk">'+T('Выбрать найденных','Select matches')+'</button><button id="groupPrev">‹</button><small id="groupPage"></small><button id="groupNext">›</button></div><div id="groupList" class="choice"></div>',
 (g.uid?btn('deleteGroup',T('Удалить','Delete')):'')+btn('saveGroup',T('Сохранить','Save'),'check','primary'));
 $('#groupSearch').oninput=()=>{groupOffset=0;groupRows()};
 $('#groupPrev').onclick=()=>{groupOffset-=60;groupRows()};
 $('#groupNext').onclick=()=>{groupOffset+=60;groupRows()};
 groupRows()
}
function groupAction(x){
 if(privacy)return false;
 if(x==='allGroups'||x.startsWith('selectGroup')){currentGroup=x==='allGroups'?'':x.slice(11);reset();load();return true}
 if(x==='createGroup'||x.startsWith('editGroup')){editCategory(R.groups.find(g=>g.uid===x.slice(9)));return true}
 if(x==='deleteGroup'){modal(T('Удалить категорию?','Delete category?'),T('Статистика контактов сохранится.','Contact statistics will remain.'),btn('dropGroup',T('Удалить','Delete')));return true}
 if(x==='saveGroup'||x==='dropGroup'){
  const q={uid:editingGroup,remove:x==='dropGroup'};
  if(!q.remove){
   q.title=$('#groupTitle').value.trim();q.icon=$('#groupIcon').value;q.color=$('#groupColor').value;q.members=[...groupSelection];
   if(!q.title||!q.members.length){notify(T('Укажите название и выберите контакты','Name the category and choose contacts'));return true}
  }
  $('dialog').close();msg('groupEdit',q);return true
 }
 return false
}
