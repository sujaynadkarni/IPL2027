"""Post-auction IPL 2027 squads. India TV list is the base; Cricket Times + Wikipedia are cross-checks.
Usage: python3 scripts/build_squads.py <folder>, where the folder holds text copies of the two articles
(indiatv.txt, crictimes.txt) and the Wikipedia page (wiki.html). The saved pages are not in this repo;
the result, derived/squads_raw.csv, is."""
import re,csv,sys,unicodedata
import site;sys.path.append(site.getusersitepackages())
from bs4 import BeautifulSoup
pages=sys.argv[1]
T=['Chennai Super Kings','Delhi Capitals','Gujarat Titans','Kolkata Knight Riders','Lucknow Super Giants','Mumbai Indians','Punjab Kings','Rajasthan Royals','Royal Challengers Bengaluru','Sunrisers Hyderabad']
A=dict(zip(T,['CSK','DC','GT','KKR','LSG','MI','PBKS','RR','RCB','SRH']))
clean=lambda n:re.sub(r'\s+',' ',re.sub(r'\([^)]*\)','',n)).strip(' .')
key=lambda n:re.sub('[^a-z]','',unicodedata.normalize('NFKD',n).lower())
itv={}
for l in open(pages+'/indiatv.txt'):
    for t in T:
        if l.strip().startswith(t+':'):
            l2=re.sub(r'(\(15\.25cr\)) ',r'\1, ',l.strip()[len(t)+1:]); itv[A[t]]=[clean(x) for x in l2.split(',') if clean(x)]
ct={};cur=None;txt=open(pages+'/crictimes.txt').read().split('Full squads of all 10 teams after the IPL 2027 auction\n')[-1]
for l in txt.splitlines():
    for t in T:
        if l.strip().startswith(t+' ('): cur=A[t]; ct[cur]=[]
    if cur and (l.startswith('Retained:') or l.startswith('Bought')): ct[cur]+=[clean(x) for x in l.split(':',1)[1].split(',')]
soup=BeautifulSoup(open(pages+'/wiki.html').read(),'html.parser')
nat={};wt={}
for tb in soup.find_all('table'):
    txtb=tb.get_text(' ',strip=True)
    for tr in tb.find_all('tr'):
        c=[x.get_text(' ',strip=True) for x in tr.find_all(['td','th'])]
        if len(c)==4 and re.search('₹',c[3]): 
            ttl=next((A[t] for t in T if t in txtb[:400]),None); nat[key(clean(re.sub(r'\[.*?\]','',c[1])))]=c[2]; wt[key(clean(c[1]))]=ttl
        if len(c)>=7 and any(t in c for t in T) and c[0].isdigit(): 
            nat[key(clean(c[1]))]=c[2]; wt[key(clean(c[1]))]=A.get(c[5],c[5])
print('wiki rows',len(nat))
import difflib
rows=[]
for t in itv:
    c=ct[t]; used=set()
    print(t,len(itv[t]),len(c))
    for n in itv[t]:
        m=difflib.get_close_matches(key(n),[key(x) for x in c],1,0.72)
        w=difflib.get_close_matches(key(n),list(nat),1,0.78)
        if m: used.add(m[0])
        else: print('   not in CricketTimes:',n)
        if not w: print('   no wiki match:',n)
        elif wt[w[0]]!=t: print('   wiki team differs:',n,w[0],wt[w[0]])
        rows.append((t,n,nat[w[0]] if w else ''))
    for x in c:
        if key(x) not in used: print('   only in CricketTimes:',x)
csv.writer(open('derived/squads_raw.csv','w')).writerows([('team','player','country')]+rows)
import collections
print({t:(sum(r[0]==t for r in rows),sum(r[0]==t and r[2] not in('India','') for r in rows)) for t in itv})
