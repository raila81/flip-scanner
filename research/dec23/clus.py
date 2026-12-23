import pickle,numpy as np,collections
from trend import stat,ts
R=pickle.load(open('trend.pkl','rb'));cut=ts(2026)
Q={}
for e,x,tl in R:
    a,b=stat(tl,0,cut),stat(tl,cut,9e15)
    if a and b:Q[(e,x)]=(a,b,tl)
G=[k for k,q in Q.items() if q[0][1]>0 and q[1][1]>0]
print(collections.Counter(k[0] for k in G).most_common(15));print(collections.Counter(k[1] for k in G).most_common(12))
print('by entry: share of its 84 exits green both')
def ln(k):
    a,b,tl=Q[k];r=np.sort([t[1] for t in tl])[::-1];yr=[stat(tl,ts(2024),ts(2025)),stat(tl,ts(2025),ts(2026)),stat(tl,ts(2026),ts(2026,7)),stat(tl,ts(2026,7),9e15)]
    print(k,'old n%d %+.1f%% t%.1f new n%d %+.1f%% t%.1f'%(a[0],a[1]*100,a[2],b[0],b[1]*100,b[2]),'no-best3 %+.1f%%'%(r[3:].mean()*100),'win %.0f%%'%(100*(r>0).mean()),[f'{y[1]*100:+.1f}({y[0]})' if y else None for y in yr])
for k in sorted(G,key=lambda k:-min(Q[k][0][2],Q[k][1][2]))[:14]:ln(k)
