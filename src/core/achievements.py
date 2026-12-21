from core import *
from calendar import monthrange

# Stable keys are derived only from condition and threshold, not position or label.
ACHIEVEMENT_GROUPS = [
('sent','out', 'messages', [(100,'Первые слова','First Words'),(1000,'Разговорился','Warming Up'),(5000,'На связи','In Touch'),(10000,'Печатная машинка','Typewriter'),(25000,'Без тормозов','No Brakes'),(50000,'Многословный','Verbose'),(100000,'Сотка','One Hundred Thousand'),(250000,'Клавиатурный воин','Keyboard Warrior'),(500000,'Полмиллиона','Half a Million'),(1000000,'Миллионер','Millionaire'),(2500000,'Живой сервер','Living Server'),(5000000,'За гранью','Beyond the Limit')]),
('sent','streak','days',[(7,'Привычка','Habit'),(30,'Без выходных','No Days Off'),(100,'Постоянный клиент','Regular'),(180,'Полгода вместе','Half a Year Together'),(365,'Год онлайн','A Year Online'),(500,'Не пропадал','Never Disappeared'),(1000,'Ты вообще выходишь?','Do You Ever Log Off?'),(2000,'Часть системы','Part of the System')]),
('private','peer','messages',[(100,'Знакомство','Getting Acquainted'),(1000,'Один на один','One on One'),(10000,'Есть о чём поговорить','Much to Talk About'),(50000,'Свой человек','One of Us'),(100000,'Отдельная вселенная','A Universe of Your Own'),(250000,'Биография','Biography'),(500000,'Архив цивилизации','Archive of Civilization')]),
('private','age','years',[(3,'Спустя годы','Years Later'),(5,'Старая школа','Old School'),(10,'Целая эпоха','An Entire Era')]),
('unusual','night','messages',[(1000,'Сова','Night Owl'),(10000,'Бессонница','Insomnia')]),
('unusual','morning','messages',[(1000,'Жаворонок','Early Bird')]),
('unusual','return','years',[(1,'Машина времени','Time Machine'),(3,'Некромант','Necromancer')]),
('unusual','chars','characters',[(1000000,'Романист','Novelist'),(10000000,'Библиотека','Library')]),
('unusual','long','characters',[(3000,'Слишком много букв','Too Many Letters')]),
('unusual','voice','hours',[(10,'Радиоведущий','Radio Host'),(100,'Подкастер','Podcaster')]),
('unusual','photo','photos',[(1000,'Папарацци','Paparazzi')]),
('unusual','video','videos',[(1000,'Кинорежиссёр','Film Director')]),
('unusual','silence','days',[(30,'Тишина в эфире','Radio Silence')]),
('unusual','peerstreak','days',[(100,'День сурка','Groundhog Day')]),
('unusual','peerout','messages',[(1337,'1337','1337')]),
('social','people','chats',[(10,'Небольшой круг','Small Circle'),(50,'Общительный','Sociable'),(100,'Связи решают','Connections Matter'),(250,'Диспетчер','Dispatcher'),(500,'Телефонная книга','Phone Book')]),
('social','daypeople','chats',[(25,'Центр внимания','Center of Attention')]),
('social','groups','chats',[(50,'Везде свой','At Home Everywhere')]),
('social','starts','conversations',[(100,'Переговорщик','Negotiator')]),
]
ACHIEVEMENTS = tuple(
    dict(key=f'{metric}-{threshold}', category=category, metric=metric, unit=unit,
         target=threshold, ru=ru, en=en,
         rarity=min(5, i*6//len(rows)) if len(rows)>2 else min(5,2+i*2))
    for category,metric,unit,rows in ACHIEVEMENT_GROUPS
    for i,(threshold,ru,en) in enumerate(rows)
)

def achievement_progress(value, threshold):
    return (value >= threshold, max(0, threshold-value))

def calendar_years(a,b):
    return b.year-a.year-int((b.month,b.day)<(a.month,min(a.day,monthrange(b.year,a.month)[1])))

def achievement_rows(st, a, cfg, since=None):
    cats={c:cat for c,cat in st.db.execute('select c,cat from chat where a=?',(a,))
          if c not in cfg['exclude'] and cat not in cfg['hide']}
    skip=set(cfg['skip'])
    sql='select c,t,o,k,n,ms from msg where a=? and t>=? order by t,c,id'
    for c,t,o,k,n,ms in st.db.execute(sql,(a,since if since is not None else -9223372036854775808)):
        if c in cats and k not in skip:
            yield c,cats[c],t,o,k,n,ms

def achievement_score(rows, complete=0, gap=480, now=None, checkpoint=None):
    now=now or datetime.now().date()
    val=Counter()
    first={}
    leader={}
    by_metric={}
    for spec in ACHIEVEMENTS:
        by_metric.setdefault(spec['metric'], []).append(spec)
    def update(metric,value,d,peer=None):
        if value<=val[metric]:
            return
        pending=by_metric[metric]
        while pending and pending[0]['target']<=value:
            spec=pending.pop(0)
            first.setdefault(spec['key'],(d.isoformat(),peer))
        val[metric]=value
        leader[metric]=peer
    peers={}
    groups=set()
    today_peers=set()
    active_streak=0
    last_out=None
    prev_day=None
    earliest=None
    voice_ms=0
    last_ts=-1
    daily={}
    if checkpoint:
        val.update(checkpoint['values'])
        first.update(checkpoint['first'])
        leader.update(checkpoint['leader'])
        peers=checkpoint['peers']
        for state in peers.values():
            state[0]=date.fromisoformat(state[0])
            state[2]=date.fromisoformat(state[2])
        groups.update(checkpoint['groups'])
        today_peers.update(checkpoint['todayPeers'])
        active_streak=checkpoint['streak']
        voice_ms=checkpoint['voice']
        last_ts=checkpoint['time']
        daily=checkpoint['daily']
        earliest,prev_day,last_out=[date.fromisoformat(x) if x else None for x in checkpoint['dates']]
    def periods_of_silence(end):
        # Only fully covered local days, not including either boundary message.
        if not complete or not earliest:
            return
        limit=min(end,datetime.fromtimestamp(complete).date(),now)
        start=(last_out or earliest)+DAY
        count=(limit-start).days
        if count>val['silence']:
            update('silence',min(count,30),start+DAY*29)
            if count>30:
                val['silence']=count
    pair=None
    slot=-1
    dt=None
    for peer,cat,t,o,k,n,ms in rows:
        last_ts=t
        dt,slot=local_slot(t,dt,slot)
        d=dt.date()
        earliest=earliest or d
        if d!=prev_day:
            today_peers.clear()
            prev_day=d
            pair=daily.setdefault(d.isoformat(),[0,0])
        elif pair is None:
            pair=daily[d.isoformat()]
        pair[0]+=1
        pair[1]+=o
        if o:
            update('out',val['out']+1,d)
            if d!=last_out:
                active_streak=active_streak+1 if last_out and d-last_out==DAY else 1
                periods_of_silence(d)
                update('streak',active_streak,d)
                last_out=d
            if dt.hour<5:
                update('night',val['night']+1,d)
            elif dt.hour<8:
                update('morning',val['morning']+1,d)
            update('chars',val['chars']+(n or 0),d)
            update('long',n or 0,d)
            if k=='voice':
                voice_ms+=ms or 0
                update('voice',voice_ms/3600000,d)
            if k in ('photo','video'):
                update(k,val[k]+1,d)
            if cat=='group' and peer not in groups:
                groups.add(peer)
                update('groups',len(groups),d)
        if cat!='person':
            continue
        state=peers.setdefault(peer,[d,None,None,0,0,0])
        started,prior,prior_day,count,out,streak=state
        count+=1
        if o:
            out+=1
            if out==1:
                update('people',val['people']+1,d)
            if prior is not None and t-prior>=gap*60:
                update('starts',val['starts']+1,d,peer)
        if prior_day!=d:
            streak=streak+1 if prior_day and d-prior_day==DAY else 1
            today_peers.add(peer)
            update('daypeople',len(today_peers),d)
            if prior_day is not None:
                update('return',calendar_years(prior_day,d),d,peer)
            update('age',calendar_years(started,d),d,peer)
            update('peerstreak',streak,d,peer)
        update('peer',count,d,peer)
        update('peerout',out,d,peer)
        state[:]=[started,t,d,count,out,streak]
    if checkpoint is not None:
        checkpoint.update(values=dict(val),first=dict(first),leader=dict(leader),peers=peers,
                          groups=sorted(groups),todayPeers=sorted(today_peers),streak=active_streak,
                          voice=voice_ms,time=last_ts,daily=daily,dates=[earliest,prev_day,last_out])
    periods_of_silence(now)
    return [
        dict(spec, value=round(val[spec['metric']],3),
             earned=spec['key'] in first,
             remaining=round(achievement_progress(val[spec['metric']],spec['target'])[1],3),
             crossed=first.get(spec['key'],(None,None))[0],
             peer=first.get(spec['key'],(None,leader.get(spec['metric'])))[1],
             source='local',
             insufficient=spec['metric']=='silence' and not complete)
        for spec in ACHIEVEMENTS]

def achievement_snapshot(st,a,private=False):
    if not a or private:
        return {}
    cfg=st.filters(a)
    covered=st.get('complete:'+str(a),0) if not st.get('incomplete:'+str(a)) else 0
    # Filter skips may turn actual activity into apparent silence; never treat this as covered.
    silence_cover=0 if any(cfg.get(k) for k in ('skip','hide','exclude','days')) else covered
    gap=60*st.get('rules:'+str(a),{}).get('breakHours',8)
    from hashlib import sha256
    rev=tuple(st.db.execute('select c,v from revision where a=? order by c',(a,)))
    base=(a,st.get('epoch:*'),st.get('epoch:'+str(a)),analytic_filters(cfg),silence_cover,gap,
          time.tzname,time.timezone,time.altzone,time.daylight)
    token=(base,rev,date.today())
    if not getattr(st,'reader',False) or getattr(st,'achievement_token',None)!=token or getattr(st,'bypass',False):
        key=sha256(repr(base).encode()).hexdigest()
        state=read_piece(st,a,'score:*',key) or {}
        since=state.get('time',-1)+1
        rows=achievement_rows(st,a,cfg,since)
        result=achievement_score(rows,silence_cover,gap,checkpoint=state)
        if state['time']>=since or not since:
            write_piece(st,a,'score:'+str(state['time']),key,state)
        st.achievement_values=result
        st.achievement_daily=state['daily']
        st.achievement_token=token
    egg=st.get('achievementEgg:'+str(a),'')
    return dict(items=st.achievement_values,gap=gap,pins=st.get('achievementPins:'+str(a),[]),egg=egg)

def achievement_update(st,a,q):
    if not a:
        raise ValueError('account')
    op=q.get('action')
    if op=='egg' and st.get('achievementEgg:'+str(a))=='ready':
        with st.db:
            st.put('achievementEgg:'+str(a),'seen')
    elif op=='pin':
        key=q.get('key')
        if key not in {item['key'] for item in ACHIEVEMENTS}:
            raise ValueError('achievement')
        pins=st.get('achievementPins:'+str(a),[])
        if key in pins:
            pins.remove(key)
        elif len(pins)<3:
            pins.append(key)
        else:
            raise ValueError('pins')
        with st.db:
            st.put('achievementPins:'+str(a),pins)
