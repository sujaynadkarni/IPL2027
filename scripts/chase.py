"""Chase win probability, so second-innings balls are judged against the target.
Writes derived/values.pkl: v_re (runs-based value) and v_wp (win-chance change, rescaled to runs) for each ball."""
import sys,json,os;sys.path.insert(0,'scripts')
from rate_v1 import *
from scipy.optimize import minimize
D['row']=np.arange(len(D))
meta=[]
for (m,l) in D[['mid','lg']].drop_duplicates().values:
    j=json.load(open(f'data/{l}/{m}.json'));i=j['info'];inn=[x for x in j['innings'] if not x.get('super_over')]
    if len(inn)<2:continue
    t=inn[1].get('target',{});o=i['outcome'];w=o.get('winner')
    res=1. if w==inn[1]['team'] else 0. if w else (.5 if o.get('result')=='tie' else np.nan)
    meta.append((m,t.get('runs',np.nan),t.get('overs',np.nan),res,'method' in o))
X=pd.DataFrame(meta,columns=['mid','target','tov','res','dls']).set_index('mid');X.to_pickle('derived/chase_meta.pkl')
d=D[(D.legal<120)&(D.wk<10)].copy();M=re_table(D)
l1=d.legal.values;w1=d.wk.values;l2=np.minimum(l1+((d.wide==0)&(d.nb==0)).values,120);w2=np.minimum(w1+d.w.values,10)
d['v_re']=d.rt+M[l2,w2]-M[l1,w1]
d=d.join(X,on='mid')
f=D[D.inn==1].groupby(['mid','lg','season']).rt.sum().reset_index().groupby(['lg','season']).rt.agg(['mean','size'])
base=D[(D.lg=='ipl')&(D.date>='2023')&(D.inn==1)].groupby('mid').rt.sum().mean();f['s']=(f['mean']*f['size']+base*10)/(f['size']+10)/base
d=d.join(f.s,on=['lg','season'])
c=(d.inn==2)&(d.lg!='hnd')&(d.tov==20)&d.res.notna()&~(d.dls==True)
z=d[c];r1=(z.target-z.score).values;r2=r1-z.rt.values
def feats(l,w,r,s,ip):
    b=120-l;g=(M[l,w]*s-r);sd=np.sqrt(b+3.);wl=10-w
    return np.c_[np.ones(len(b)),g/sd,g/sd*b/120,np.log(wl+.5),np.sqrt(b/120),r/(b+3.),g/sd*wl/10,ip,ip*g/sd]
def prob(F,a):return 1/(1+np.exp(-np.clip(F@a,-30,30)))
def wp(a,l,w,r,s,ip):
    p=prob(feats(np.minimum(l,119),np.minimum(w,9),r,s,ip),a);end=(l>=120)|(w>=10)
    return np.where(r<=0,1.,np.where(end,np.where(r==1,.5,0.),p))
ip=(z.lg=='ipl').values;ipf=ip.astype(float);F=feats(z.legal.values,z.wk.values,r1,z.s.values,ipf);age=z.dt.values;y=z.res.values
def nll(a,i,u):
    p=prob(F[i],a);p=np.clip(p,1e-9,1-1e-9);u=u/u.sum();return -(u*(y[i]*np.log(p)+(1-y[i])*np.log(1-p))).sum()+1e-5*(a**2).sum(),F[i].T@(u*(p-y[i]))+2e-5*a
fitp=lambda i:minimize(nll,np.zeros(F.shape[1]),args=(i,0.5**((z.dt[i].max()-z.dt[i]).dt.days.values/500)),jac=True,method='BFGS').x
tr=(z.date<'2026-03').values;a=fitp(tr);p=prob(F,a);h=~tr&(z.lg=='ipl').values
q=pd.cut(p[h],[0,.05,.2,.4,.6,.8,.95,1]);print('held-out IPL 2026 calibration');print(pd.DataFrame({'p':p[h],'won':y[h],'q':q}).groupby('q',observed=True).agg(pred=('p','mean'),won=('won','mean'),balls=('p','size')).round(2).to_string())
a=fitp(np.ones(len(y),bool))
dw=wp(a,l2[c.values],w2[c.values],r2,z.s.values,ipf)-wp(a,z.legal.values,z.wk.values,r1,z.s.values,ipf)
ip=(z.lg=='ipl').values;k=np.polyfit(z.v_re[ip],dw[ip],1)[0];print('1 run is worth %.2f%% win chance on average in an IPL chase'%(100*k))
d['v_wp']=d.v_re;d.loc[c,'v_wp']=dw/k
print('share of 2nd-inns balls target-aware %.2f'%c[d.inn==2].mean(),'sd re/wp',d.v_re[c].std().round(2),d.v_wp[c].std().round(2))
d.set_index('row')[['v_re','v_wp']].to_pickle('derived/values.pkl')
