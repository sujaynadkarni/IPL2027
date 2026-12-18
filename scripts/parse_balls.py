"""Every T20 ball since 2021 from Cricsheet -> derived/balls.pkl"""
import json,glob,site,sys
sys.path.append(site.getusersitepackages())
import pandas as pd
FULL={'India','Australia','England','South Africa','New Zealand','Pakistan','Sri Lanka','Bangladesh','West Indies','Afghanistan','Zimbabwe','Ireland'}
NOTB={'run out','retired hurt','retired out','obstructing the field','retired not out','hit the ball twice','timed out'}
R=[];seen=set();P=[]
for lg in ['ipl','t20s','bbl','ntb','psl','cpl','sat','hnd','ilt','mlc','sma','lpl','bpl','ssm']:
    for f in glob.glob(f'data/{lg}/*.json'):
        mid=f.split('/')[-1][:-5]
        if mid in seen: continue
        j=json.load(open(f));i=j['info'];d=i['dates'][0]
        if d<'2021-01-01' or i.get('gender')!='male': continue
        if lg=='t20s' and not set(i['teams'])<=FULL: continue
        seen.add(mid);reg=i['registry']['people']
        for t,ps in i['players'].items():
            for p in ps: P.append((mid,lg,d,str(i['season']),t,reg.get(p,p),p))
        for k,inn in enumerate(j['innings']):
            if inn.get('super_over') or k>1: continue
            legal=0;score=0;wk=0
            bt=inn['team'];order={}
            for o in inn['overs']:
                for b in o['deliveries']:
                    e=b.get('extras',{});wide='wides' in e;nb='noballs' in e
                    for p in (b['batter'],b['non_striker']): order.setdefault(p,len(order)+1)
                    ws=b.get('wickets',[]);real=[w for w in ws if w['kind'] not in('retired hurt','retired not out')]
                    bw=any(w['kind'] not in NOTB for w in ws)
                    R.append((mid,lg,d,str(i['season']),k+1,bt,o['over'],legal,wk,score,reg.get(b['batter'],b['batter']),reg.get(b['bowler'],b['bowler']),order[b['batter']],
                      b['runs']['batter'],b['runs']['total'],e.get('byes',0)+e.get('legbyes',0),int(wide),int(nb),len(real),int(bw)))
                    score+=b['runs']['total'];wk+=len(real);legal+=not(wide or nb)
c=['mid','lg','date','season','inn','bat_team','over','legal','wk','score','bat','bowl','pos','rb','rt','byes','wide','nb','w','bw']
D=pd.DataFrame(R,columns=c);D.to_pickle('derived/balls.pkl')
Q=pd.DataFrame(P,columns=['mid','lg','date','season','team','id','name']);Q.to_pickle('derived/players.pkl')
print(len(D));print(D.groupby('lg').agg(balls=('mid','size'),matches=('mid','nunique'),last=('date','max')))
