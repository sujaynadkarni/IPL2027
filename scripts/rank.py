import sys,re,json;sys.path.insert(0,'scripts')
from rate import *
cfg=json.loads(sys.argv[1]) if len(sys.argv)>1 else {}
S=pd.read_csv('derived/squads_raw.csv').fillna('')
auto={}
for l in open('derived/map_candidates.txt'):
    a,_,b=l.partition(' :: ');t,p,_c=a.rstrip(' :\n').split('|');m=re.match(r'(\w{8}) ',b);auto[(t,p)]=m[1] if m else None
nid=Q.groupby('name').id.last()
ov={'Sarfaraz Khan':nid['SN Khan'],'Varun Chakaravarthy':'5b7ab5a9','Mohd Arshad Khan':'12314277','Mukul Choudhary':nid['MD Choudhary'],'Saurabh Dubey':nid['SR Dubey'],
 'Vyshak Vijaykumar':'54e52590','Vaibhav Sooryavanshi':'470f446b','Rasikh Salam Dar':'b8527c3d','Aman Rao Perala':'d25e7bb5','Smaran Ravichandran':'c1e53c3f','Manvanth Kumar':'73aee6dd',
 'Rahul Kumar':None,'Navpreet Singh':None}
S['id']=[ov[r.player] if r.player in ov else auto[(r.team,r.player)] for r in S.itertuples()]
S['id']=[i if i else 'x_'+p.replace(' ','') for i,p in zip(S.id,S.player)]
assert S.id.is_unique,S[S.id.duplicated(keep=False)]
OS={'Nathan Smith','Sonny Baker','Paul Walter','Mahli Beardman','Anrich Nortje','Ben Stokes','Dan Lawrence','Shamar Joseph','Spencer Johnson','Dushmantha Chameera','Matheesha Pathirana','Trent Boult','Richard Gleeson','Nikhil Chaudhary','Nahid Rana','James Coles','JJ Basson','Tom Curran','Shai Hope','Shimron Hetmyer','Rachin Ravindra'}
assert OS<=set(S.player)
S['overseas']=[int(p in OS or c not in('','India')) for p,c in zip(S.player,S.country)]
K={'Sanju Samson','Kartik Sharma','Urvil Patel','Rishabh Pant','KL Rahul','Jos Buttler','Kumar Kushagra','Anuj Rawat','Tom Banton','Tim Seifert','Finn Allen','Nicholas Pooran','Josh Inglis','Siddharth Joon','Quinton de Kock','Ryan Rickelton','Prabhsimran Singh','Vishnu Vinod','Tejasvi Dahiya','Dhruv Jurel','Donovan Ferreira','Lhuan-dre Pretorius','Phil Salt','Jitesh Sharma','Jordan Cox','Heinrich Klaasen','Ishan Kishan','Salil Arora','Abishek Porel','Shai Hope'}
assert K<=set(S.player),K-set(S.player)
S['keeper']=S.player.isin(K).astype(int)
asof=pd.Timestamp('2026-12-17')
def squads(**kw):
    R,_=fit(asof,**kw);F=fill(R,list(S.id));P=S.set_index('id').join(F.drop(columns=[c for c in F if c in S]));return P
def main():
    P=squads(**cfg);rows=[];rng=np.random.default_rng(1)
    best=[]
    for t,g in P.groupby('team'):
        tot,bt,bo,x=team(g,full=True);sim=[]
        for _ in range(60):
            h=g[rng.random(len(g))>.18];v=team(h);sim.append(v)
        rows.append((t,tot,bt,bo,np.nanmean(sim),g.overseas.sum()))
        x=x.sort_values('pos');best.append(x.assign(bat_runs=x.f*x.bat,bowl_runs=x.g*x.bowl)[['team','player','overseas','bat_runs','bowl_runs']]);print(f'\n{t} {tot:.1f} (bat {bt:.1f}, bowl {bo:.1f}) injuries-avg {np.nanmean(sim):.1f}');print('  '+', '.join(f"{r.player}{'*' if r.overseas else ''} [{r.f*r.bat:+.1f}/{r.g*r.bowl:+.1f}]" for r in x.itertuples()))
    T=pd.DataFrame(rows,columns=['team','best12','bat','bowl','with_absences','overseas']).sort_values('best12',ascending=False);print(T.round(1).to_string(index=False))
    T.to_csv('derived/team_strength.csv',index=False);pd.concat(best).round(2).to_csv('derived/best12.csv',index=False);P.round(3).to_csv('derived/player_ratings_2027.csv')
    alt={}
    for n,kw in {'recent':dict(half=300),'long':dict(half=1000),'shrunk':dict(k_bat=800,k_bowl=800),'loose':dict(k_bat=150,k_bowl=180),'ipl-heavy':dict(other=.35),'all-leagues-equal':dict(other=1.),'runs-only':dict(mix=0.),'win-only':dict(mix=1.)}.items():
        A=squads(**{**cfg,**kw});alt[n]={t:team(g) for t,g in A.groupby('team')}
    for n,st in {'stretch1.1':1.1,'stretch1.35':1.35}.items():alt[n]={t:team(g,stretch=st) for t,g in P.groupby('team')}
    A=pd.DataFrame(alt);print(A.round(1).to_string());print(A.rank(ascending=False).astype(int).assign(avg=A.rank(ascending=False).mean(axis=1)).sort_values('avg').to_string())
if __name__=='__main__':main()
