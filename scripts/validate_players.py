import sys;sys.path.insert(0,'scripts')
from rate import *
nm=Q.groupby('id').name.last()
for s in ['2023','2024','2025','2026']:
    z=D[(D.lg=='ipl')&(D.season==s)&(D.legal<120)&(D.wk<10)].copy();asof=z.dt.min();R,i=fit(asof);assert np.isfinite(R.bat.dropna()).all()
    M=re_table(D);l2=np.minimum(z.legal+((z.wide==0)&(z.nb==0)),120);w2=np.minimum(z.wk+z.w,10)
    z['v']=z.rt+M[l2,w2]-M[z.legal,z.wk];z['v']-=z.groupby(['inn','over']).v.transform('mean')
    F=fill(R,list(set(z.bat)|set(z.bowl)))
    z['pb']=z.bat.map(F.bat);z['po']=z.bowl.map(F.bowl)
    b=z.groupby('bat').agg(a=('v','mean'),p=('pb','first'),n=('v','size')).query('n>=100');o=z.groupby('bowl').agg(a=('v','mean'),p=('po','first'),n=('v','size')).query('n>=100')
    X=np.c_[z.pb,z.po];X=X-X.mean(0);c=np.linalg.lstsq(X,z.v,rcond=None)[0]
    # actual-XI match strength v result margin proxy: sum of predicted values on balls faced is leaky, so use mean of players who appeared
    mm=[]
    for m,g in Q[(Q.lg=='ipl')&(Q.season==s)].groupby('mid'):
        t=g.team.unique()
        if len(t)!=2:continue
        st=[]
        for k in t:
            P=fill(R,list(dict.fromkeys(g[g.team==k].id)));st.append((P.bat*np.clip(P.bpm,0,25)).nlargest(8).sum()+(P.bowl*np.clip(P.opm,0,24)).nlargest(7).sum())
        sc=z[z.mid==m].groupby('bat_team').rt.sum()
        if len(sc)==2:mm.append((st[0]-st[1],sc.get(t[0],0)-sc.get(t[1],0)))
    mm=np.array(mm)
    print(s,'batters r=%.2f (n=%d) | bowlers r=%.2f (n=%d) | ball-level slope bat %.2f bowl %.2f | actual-XI diff vs margin r=%.2f, acc %.2f'%(np.corrcoef(b.a,b.p)[0,1],len(b),np.corrcoef(-o.a,o.p)[0,1],len(o),c[0],-c[1],np.corrcoef(mm.T)[0,1],((mm[:,0]>0)==(mm[:,1]>0)).mean()))
R,i=fit(pd.Timestamp('2026-12-17'));R['name']=nm.reindex(R.index)
print({k:round(v,3) for k,v in i['Lb'].items()});print({k:round(v,3) for k,v in i['Lo'].items()})
a=R[R.index.isin(Q[(Q.lg=='ipl')&(Q.season=='2026')].id)]
print(a[a.bat_w>150].nlargest(22,'bat')[['name','bat','bat_w','bpm']].round(2).to_string());print(a[a.bowl_w>150].nlargest(22,'bowl')[['name','bowl','bowl_w','opm']].round(2).to_string())
