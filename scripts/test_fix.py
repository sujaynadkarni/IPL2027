import sys;sys.path.insert(0,'scripts')
from rate import *
T={}
for s in ['2023','2024','2025','2026']:
    z=D[(D.lg=='ipl')&(D.season==s)&(D.legal<120)&(D.wk<10)].copy()
    for m in ('v_re','v_wp'):z[m]-=z.groupby(['inn','over'])[m].transform('mean')
    T[s]=z
for mix in (0,.5,1.):
    g=[]
    for s,z in T.items():
        R,_=fit(z.dt.min(),mix=mix);F=fill(R,list(set(z.bat)|set(z.bowl)));p=z.bat.map(F.bat)-z.bowl.map(F.bowl);p-=p.mean()
        g.append([np.corrcoef(p,z.v_re)[0,1],np.corrcoef(p,z.v_wp)[0,1],np.polyfit(p,z.v_re,1)[0],np.polyfit(p,z.v_wp,1)[0]])
    g=np.array(g);print('target-aware share',mix,'| r with runs value',g[:,0].round(4),'mean %.4f'%g[:,0].mean(),'| r with win value',g[:,1].round(4),'mean %.4f'%g[:,1].mean(),'| slopes',g[:,2:].mean(0).round(2),flush=True)
