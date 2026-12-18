import site,sys,re,unicodedata
sys.path.append(site.getusersitepackages())
import pandas as pd
Q=pd.read_pickle('derived/players.pkl');S=pd.read_csv('derived/squads_raw.csv').fillna('')
al=pd.read_csv('data/names.csv').groupby('identifier').name.apply(list).to_dict()
Q['ipl']=Q.lg=='ipl'
g=Q.groupby('id').agg(name=('name','last'),n=('mid','nunique'),ipl=('ipl','sum'),last=('date','max'),lgs=('lg',lambda x:','.join(sorted(set(x)))),teams=('team',lambda x:'/'.join(list(dict.fromkeys(list(x)[::-1]))[:3])))
nz=lambda s:re.sub('[^a-z ]','',unicodedata.normalize('NFKD',s).lower().replace('-',' ')).split()
for r in S.itertuples():
    q=nz(r.player);c=[]
    for pid,x in g.iterrows():
        best=0
        for a in [x['name']]+al.get(pid,[]):
            m=nz(a)
            if not m: continue
            sc=(m[-1]==q[-1])*2+(m[0][0]==q[0][0])+(' '.join(m)==' '.join(q))*3
            best=max(best,sc)
        if best>=3: c.append((best,x.ipl,x.n,pid,x['name'],x['last'],x.lgs,x.teams))
    c.sort(reverse=True)
    print(f'{r.team}|{r.player}|{r.country} :: '+' ;; '.join(f'{b[3]} {b[4]} s{b[0]} ipl{b[1]} n{b[2]} {b[5]} {b[6]} [{b[7]}]' for b in c[:3]))
