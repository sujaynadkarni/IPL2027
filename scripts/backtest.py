import sys;sys.path.insert(0,'scripts')
from rate import *
import json,glob
from itertools import product
norm=lambda t:{'Royal Challengers Bangalore':'Royal Challengers Bengaluru'}.get(t,t)
res=[]
for f in glob.glob('data/ipl/*.json'):
    i=json.load(open(f))['info']
    if i['dates'][0]<'2023':continue
    o=i['outcome'];a,b=map(norm,i['teams']);w=norm(o.get('winner') or o.get('eliminator') or '')
    res.append((str(i['season']),i['dates'][0],a,b,w,'stage' in i['event'],f.split('/')[-1][:-5]))
G=pd.DataFrame(res,columns=['season','date','a','b','w','po','mid'])
Q['team']=Q.team.map(norm)
# overseas proxy: has never played SMAT / for India
ind=set(Q[(Q.lg=='sma')|((Q.lg=='t20s')&(Q.team=='India'))].id)
def run(**kw):
    out=[]
    for s in ['2023','2024','2025','2026']:
        g=G[G.season==s];asof=pd.Timestamp(g.date.min());R,_=fit(asof,**kw)
        st={}
        for t in sorted(set(g.a)):
            q=Q[(Q.lg=='ipl')&(Q.season==s)&(Q.team==t)];c=q.groupby('id').mid.nunique()
            P=fill(R,list(c.index));P['overseas']=[0 if i in ind else 1 for i in P.index];P['keeper']=0
            st[t]=team(P)
        l=g[(~g.po)&(g.w!='')];
        win=l.w.value_counts()
        for t in st:out.append((s,t,st[t],win.get(t,0)/((l.a==t)|(l.b==t)).sum()))
        g2=g[g.w!=''];dif=g2.a.map(st)-g2.b.map(st);ok=((dif>0)==(g2.w==g2.a)).mean()
        out[-1]=out[-1]
        acc.setdefault(str(kw),[]).append((s,round(ok,3)))
    return pd.DataFrame(out,columns=['season','team','str','win'])
acc={}
for kw in [dict()]:
    o=run(**kw);z=o.assign(s2=o.str-o.groupby('season').str.transform('mean'),w2=o.win-.5)
    print(kw,'pooled r=%.2f'%z.s2.corr(z.w2),{s:round(x.str.corr(x.win,method='spearman'),2) for s,x in o.groupby('season')},'match acc',acc[str(kw)],'slope',round(np.polyfit(z.s2,z.w2,1)[0],4),flush=True)
    if not kw:
        o.to_csv('derived/backtest.csv',index=False)
        for s,x in o.groupby('season'):print(s,[(t.split()[0][:4]+t.split()[-1][:3],round(v,1),round(w,2)) for t,v,w in x.sort_values('str',ascending=False)[['team','str','win']].values])
