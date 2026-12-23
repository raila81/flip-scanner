# one look at the unlock 5%+ rule: python3 stage2.py A (dry run) | B (the real one, once)
import sys;W=sys.argv[1];sys.argv=['x','0']
import base,pair;from pair import *;import os,json
from ev import side,usable
bad=set(json.load(open('drop.json')));fr=raw
def rawB():
    R=pickle.load(open('futU.pkl','rb'));A=pickle.load(open('futA.pkl','rb'));R[('p','BTC')]=A[('p','BTC')];R[('f','BTC')]=A[('f','BTC')];return {k:v for k,v in R.items() if v}
if W=='B':
    assert not os.path.exists('r2B.pkl'),'set B was already used';pair.raw=rawB
C=build();E=[e for e in pickle.load(open('events.pkl','rb')) if side(e[1])=='AB'.index(W) and usable(e[1]) and (W=='A' or e[1] not in bad)]
o=book(C,ev5(C,E,.05,14,7),.6);rnd=random.Random(7);d=[]
for t,r,b,i,x in o:
    c=C[b];k=[j for j in range(42,len(c['t'])-126) if c['v'][j]>1e5 and c['t'][j]>=ts(2020)]
    if k:d.append((t,r-np.mean([one(c,j,c['t'][j]+21*DAY,.6)[0] for j in rnd.sample(k,min(500,len(k)))])))
r=np.array([z[1] for z in o]);lo=[z for z in o if z[0]<ts(2024)];hi=[z for z in o if z[0]>=ts(2024)];s4=stab(o);L=100*luck(o,30)
print(f'SET {W}: {len(o)} trades, {len(blocks(o,30))} events, {len({z[2] for z in o})} coins | avg {100*r.mean():+.2f}% median {100*np.median(r):+.2f}% won {100*(r>0).mean():.0f}% luck {L:.1f}% worst {np.round(np.sort(r)[:4]*100)} best {np.round(np.sort(r)[-4:]*100)}')
print(f'2020-23 {M(lo):+.2f}% ({len(lo)}) | 2024-26 {M(hi):+.2f}% ({len(hi)}) | minus random dates {M(d):+.2f}% ({len(d)}) luck {100*luck(d,30):.1f}% | minus 4% a year {M(s4):+.2f}% luck {100*luck(s4,30):.1f}%')
T={'avg above zero 2020-23':M(lo)>0,'avg above zero 2024-26':M(hi)>0,'better than random dates':M(d)>0,'better than 4% a year':M(s4)>0,'luck 5% or less':L<=5};print(T,'=> PASS' if all(T.values()) else '=> FAIL')
y={}
for z in o:y.setdefault(dt.datetime.fromtimestamp(z[0]/1000,dt.timezone.utc).year,[]).append(z[1])
print('by year',{a:f'{100*np.mean(v):+.1f} ({len(v)})' for a,v in sorted(y.items())})
if W=='B':pickle.dump((o,d),open('r2B.pkl','wb'))
