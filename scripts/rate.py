"""v2: target-aware chases (chase.py) and one batting limit for all.
Player ratings = run value per ball vs an IPL-average player, opposition- and league-adjusted.
1. Each ball's value = runs + change in expected remaining runs (so wickets cost what they really cost at that moment).
2. Ridge regression: value ~ over x innings x league-season + batter + bowler + league quality. Recent balls count more.
3. Team = best 12 (impact player), max 4 overseas, a keeper, players limited to the balls they normally bat/bowl."""
import site,sys
sys.path.append(site.getusersitepackages())
import warnings;warnings.filterwarnings("ignore",message=".*encountered in matmul.*")
import numpy as np,pandas as pd,scipy.sparse as sp
from scipy.sparse.linalg import lsqr
from scipy.optimize import milp,LinearConstraint,Bounds
D=pd.read_pickle('derived/balls.pkl');Q=pd.read_pickle('derived/players.pkl')
D['dt']=pd.to_datetime(D.date)
D=D.join(pd.read_pickle('derived/values.pkl'))
Q['dt']=pd.to_datetime(Q.date)
def re_table(d):
    x=d[(d.lg=='ipl')&(d.inn==1)&(d.date>='2023')].copy()
    fin=x.groupby('mid').rt.sum();x['rem']=x.mid.map(fin)-x.score
    M=np.zeros((122,12))
    g=x.groupby(['legal','wk']).rem.agg(['sum','size'])
    S=np.zeros((122,12));N=np.zeros((122,12))
    for (l,w),r in g.iterrows():
        if l<120 and w<10:S[l,w]=r['sum'];N[l,w]=r['size']
    for l in range(120):
        for w in range(10):
            # local smoothing over neighbouring balls; fallback shape for rare states
            k=np.arange(max(0,l-4),min(120,l+5));n=N[k,w].sum()
            prior=(120-l)*1.5*max(0.12,1-(w/10)**1.6*(0.35+0.65*(120-l)/120))
            M[l,w]=(S[k,w].sum()+prior*40)/(n+40)
    for l in range(120): # more wickets down can't be better
        M[l,:10]=np.minimum.accumulate(M[l,:10])
    M[:,10:]=0;M[120:]=0
    return M
def fit(asof,half=600,k_bat=700,k_bowl=700,other=0.7,k_lg=6000.,mix=0.5):
    d=D[(D.dt<asof)&(D.dt>=asof-pd.Timedelta(days=1500))]
    M=re_table(D[D.dt<asof]) if (D[(D.dt<asof)&(D.lg=='ipl')].date>='2023').sum()>20000 else re_table(D)
    d=d[(d.legal<120)&(d.wk<10)].copy()
    l2=np.minimum(d.legal+((d.wide==0)&(d.nb==0)),120);w2=np.minimum(d.wk+d.w,10)
    d['v']=mix*d.v_wp+(1-mix)*d.v_re
    wt=0.5**((asof-d.dt).dt.days/half)*np.where(d.lg=='ipl',1,other);wt=wt.values
    ctx=pd.factorize(d.lg+d.season+'_'+d.inn.astype(str)+'_'+pd.cut(d.over,[-1,1,5,10,14,17,20]).astype(str))[0]
    b,bi=pd.factorize(d.bat);o,oi=pd.factorize(d.bowl);L,Li=pd.factorize(d.lg)
    n=len(d);nl=len(Li);r=np.arange(n)
    def share(c,m):
        S=np.zeros((m,nl));np.add.at(S,(c,L),wt);tot=S.sum(1);return S/np.maximum(tot[:,None],1e-9),tot
    sb,tb=share(b,len(bi));so,to=share(o,len(oi))
    X=sp.hstack([sp.csr_matrix((np.ones(n),(r,ctx))),sp.csr_matrix((np.ones(n),(r,b))),sp.csr_matrix((np.ones(n),(r,o))),
                 sp.csr_matrix(sb[b]),sp.csr_matrix(so[o])]).tocsr()
    nc=ctx.max()+1
    pen=np.r_[np.full(nc,1.),np.full(len(bi),k_bat),np.full(len(oi),k_bowl),np.full(2*nl,k_lg)]
    W=sp.diags(np.sqrt(wt));A=sp.vstack([W@X,sp.diags(np.sqrt(pen))]);y=np.r_[np.sqrt(wt)*(d.v.values),np.zeros(len(pen))]
    c=lsqr(A,y,iter_lim=400,atol=1e-9,btol=1e-9)[0]
    cb=c[nc:nc+len(bi)];co=c[nc+len(bi):nc+len(bi)+len(oi)];Lb=c[-2*nl:-nl];Lo=c[-nl:]
    B=pd.DataFrame({'id':bi,'bat':cb+sb@Lb,'bat_w':tb});O=pd.DataFrame({'id':oi,'bowl':-(co+so@Lo),'bowl_w':to})
    # centre on IPL-average (ball weighted)
    ipl=(d.lg=='ipl').values
    mb=np.average(B.bat.values[b[ipl]],weights=wt[ipl]);mo=np.average(O.bowl.values[o[ipl]],weights=wt[ipl])
    B['bat']-=mb;O['bowl']-=mo
    # usage: balls faced / bowled per match, recent, IPL emphasised
    q=Q[(Q.dt<asof)&(Q.dt>=asof-pd.Timedelta(days=900))];q=q.assign(w=0.5**((asof-q.dt).dt.days/half)*np.where(q.lg=='ipl',2,1))
    q=q[q.lg!='hnd'];dd=d[(d.lg!='hnd')&(d.dt>=asof-pd.Timedelta(days=900))]
    nm=q.groupby('id').agg(mw=('w','sum'),nmat=('mid','nunique'))
    fw=(0.5**((asof-dd.dt).dt.days/half)*np.where(dd.lg=='ipl',2,1))*(dd.wide==0)
    nm['bpm']=fw.groupby(dd.bat).sum()/nm.mw
    lg=(fw*(dd.nb==0));nm['opm']=lg.groupby(dd.bowl).sum()/nm.mw
    nm['pos']=(fw*dd.pos).groupby(dd.bat).sum()/fw.groupby(dd.bat).sum()
    R=B.merge(O,on='id',how='outer').merge(nm.fillna({'bpm':0,'opm':0}).reset_index(),on='id',how='outer')
    info=dict(Lb=dict(zip(Li,Lb)),Lo=dict(zip(Li,Lo)))
    return R.set_index('id'),info
def team(P,k=12,full=False,stretch=1.2):
    """P: rows with bat,bowl,bpm,opm,overseas,keeper. Pick XII maximising batting+bowling run value per match."""
    n=len(P);capb=np.maximum(P.bpm.values*stretch,1.5);capo=np.where(P.opm.values<5,0,np.clip(P.opm.values*1.25,0,24))
    # vars x(12), f balls faced, g balls bowled
    c=-np.r_[np.full(n,0.),P.bat.values,P.bowl.values]
    I=np.eye(n);Z=np.zeros((n,n))
    cons=[LinearConstraint(np.r_[np.ones(n),np.zeros(2*n)][None],k,k),
     LinearConstraint(np.r_[P.overseas.values.astype(float),np.zeros(2*n)][None],0,4),
     LinearConstraint(np.r_[np.zeros(n),np.ones(n),np.zeros(n)][None],115,115),
     LinearConstraint(np.r_[np.zeros(2*n),np.ones(n)][None],120,120),
     LinearConstraint(np.c_[-np.diag(capb),I,Z],-np.inf,0),LinearConstraint(np.c_[-np.diag(capo),Z,I],-np.inf,0)]
    if P.keeper.any():cons.append(LinearConstraint(np.r_[P.keeper.values.astype(float),np.zeros(2*n)][None],1,np.inf))
    if 'lock' in P and P.lock.any():cons.append(LinearConstraint(np.r_[P.lock.values.astype(float),np.zeros(2*n)][None],P.lock.sum(),np.inf))
    r=milp(c,constraints=cons,integrality=np.r_[np.ones(n),np.zeros(2*n)],bounds=Bounds(0,np.r_[np.ones(n),np.full(2*n,60)]))
    if r.x is None:return (np.nan,)*3+(None,) if full else np.nan
    x,f,g=r.x[:n]>.5,r.x[n:2*n],r.x[2*n:]
    bt,bo=(f*P.bat.values).sum(),(g*P.bowl.values).sum()
    return (bt+bo,bt,bo,P[x].assign(f=f[x],g=g[x])) if full else bt+bo
def fill(R,ids):
    P=R.reindex(ids).copy();lb,lo=np.nanpercentile(R.bat,20),np.nanpercentile(R.bowl,20)
    P['bat']=P.bat.fillna(min(lb,-.25));P['bowl']=P.bowl.fillna(min(lo,-.25));P[['bpm','opm','bat_w','bowl_w']]=P[['bpm','opm','bat_w','bowl_w']].fillna(0)
    return P
