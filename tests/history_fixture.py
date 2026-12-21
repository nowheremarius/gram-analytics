"""Synthetic SQLite fixtures. Usage: python tests/history_fixture.py output_dir 5000000"""
import sys,time,math,sqlite3
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src/core'))
from core import Store
def generate(folder,n):
    dest=folder/str(n)
    dest.mkdir(parents=True,exist_ok=False)
    t=time.perf_counter()
    st=Store(str(dest/'analytics.db'))
    db=st.db
    with db:
        db.execute('drop index timeline')
        db.execute('drop index dialogue')
        db.execute('create temp table nums(i integer primary key)')
        db.executemany('insert into nums values(?)',((i,) for i in range(1,50001)))
        for a,count,dialogs in [(7,n,1100),(8,3210,24)]:
            weights=[1/(j+1)**1.37 for j in range(dialogs)]
            scale=(count-dialogs)/sum(weights)
            left=count
            for j,w in enumerate(weights):
                c=('u','u','g','c','u','u','g','u')[j%8]+str(100+j)
                cat=('person','person','group','channel','bot','person','group','person')[j%8]
                size=1+int(w*scale) if j+1<dialogs else left
                left-=size
                db.execute('insert into chat values(?,?,?,?)',(a,c,cat,'Fixture '+str(j)+(' Очень длинное название'*6 if j%19==0 else '')))
                db.execute('insert into revision values(?,?,1)',(a,c))
                span=min(1825,8+size//3)*86400
                start=1797638400-span-j%150*86400
                for offset in range(0,size,50000):
                    db.execute("""insert into msg select ?,?,k,?+cast(?*(k*1.0/?)*(0.5+0.5*k/?) as integer),
                    (k*17+?)%10<?,
                    case k%19 when 1 then 'photo' when 2 then 'voice' when 3 then 'video' when 4 then 'sticker' else 'text' end,
                    k%237,k%31,case when k%19 between 1 and 4 then k*73%500000 end,
                    case when k%19=2 then 3000+k%45000 end,k%11=0,k%53=0,k%37=0
                    from (select i+? k from nums where i<=?)""",(a,c,start,span,size,size,j,0 if cat=='channel' else 3+j%5,offset,size-offset))
                st.put(f'full:{a}:{c}',[size,0,0])
            st.put(f'filters:{a}',dict(hide=['bot'],exclude=['u105']))
            st.put(f'basic:{a}',False)
            st.put(f'welcome:{a}',True)
            st.put(f'complete:{a}',1797638400)
    with db:
        db.execute('create index timeline on msg(a,t)')
        db.execute('create index dialogue on msg(a,c,t)')
    db.close()
    (dest/'fixture.ok').touch()
    print(n,round(time.perf_counter()-t,2),flush=True)
if __name__=='__main__':
    for n in sys.argv[2:]:generate(Path(sys.argv[1]),int(n))
