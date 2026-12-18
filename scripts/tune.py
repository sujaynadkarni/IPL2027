import sys;sys.path.insert(0,'scripts')
from rate import *
T={}
M=re_table(D)
for s in ['2023','2024','2025','2026']:
    z=D[(D.lg=='ipl')&(D.season==s)&(D.legal<120)&(D.wk<10)].copy()
    l2=np.minimum(z.legal+((z.wide==0)&(z.nb==0)),120);w2=np.minimum(z.wk+z.w,10)
    z['v']=z.rt+M[l2,w2]-M[z.legal,z.wk];z['v']-=z.groupby(['inn','over']).v.transform('mean');T[s]=z
for half in (600,):
 for kb,ko in ((250,300),(700,700)):
  for ot in (.7,1.):
   for kl in (30,1500,6000,1e6):
      g=[]
      for s,z in T.items():
        R,_=fit(z.dt.min(),half=half,k_bat=kb,k_bowl=ko,other=ot,k_lg=kl);F=fill(R,list(set(z.bat)|set(z.bowl)))
        p=z.bat.map(F.bat)-z.bowl.map(F.bowl);p=p-p.mean();c=np.polyfit(p,z.v,1)[0]
        X=np.c_[z.bat.map(F.bat),-z.bowl.map(F.bowl)];X=X-X.mean(0);c2=np.linalg.lstsq(X,z.v,rcond=None)[0]
        g.append((np.sum(z.v**2)-np.sum((z.v-p)**2),c,np.corrcoef(p,z.v)[0,1],c2[0],c2[1]))
      g=np.array(g);print(half,kb,ko,ot,kl,'gain',g[:,0].round(0),'total %.0f'%g[:,0].sum(),'slope %.2f r %.4f bat %.2f bowl %.2f'%tuple(g[:,1:].mean(0)),flush=True)
