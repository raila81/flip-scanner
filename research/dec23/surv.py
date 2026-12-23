import pickle,numpy as np
from grid import EX,ENT
R=pickle.load(open('sig.pkl','rb'));o=np.load('g.npy');E=np.array([r['E'] for r in R]);lane=np.array([r['lane'] for r in R])
S=np.nonzero(lane=='surv')[0]
x=o[S,0]
i=EX.index((2,None,'hold',0));b=S[np.argsort(-x[:,i])[:6]]
for k in b:
    r=R[k];p=r['path'];j=np.searchsorted(p[:,0],r['E']);print(r['sym'],round(float(o[k,0,i]),2),'paper',r['paper'],'path',[(int(a-r['E']),float('%.3g'%c),d) for a,c,d in p[max(0,j-2):j+6]])
print('ended early share by hours',{h:round(float(np.mean([not any(a-5<=R[k]['E'] and R[k]['E']+h*3600<=c for a,c in R[k]['cov']) for k in S])),2) for h in(.5,1,4,12)})
f=lambda k:np.array([np.nan if R[s]['f'][k] is None else float(R[s]['f'][k]) for s in S])
liq,mc,vol,chg1,age,fh,buy,d1=map(f,('liq','mc','vol','chg1','age','fh','buyers','d1'))
cut=np.quantile(E[S],.6);old=E[S]<=cut
def line(n,m,xi,ei=0):
    v=o[S,ei,xi][m];ok=np.isfinite(v);v=np.clip(v[ok],-1,3);q=old[m][ok]
    if len(v)<8:return
    s=np.sort(v)[::-1];d=(E[S][m][ok]//86400).astype(int);u=np.unique(d);rg=np.random.default_rng(1);by=[v[d==a] for a in u]
    bs=[np.concatenate([by[c] for c in rg.integers(0,len(u),len(u))]).mean() for _ in range(1500)]
    print(f'{n:34}{ENT[ei]:6}{str(EX[xi]):26} n{len(v):4} avg {v.mean()*100:+5.1f}% old {v[q].mean()*100:+5.1f} new {v[~q].mean()*100:+5.1f} win {(v>0).mean():.0%} no-best3 {s[3:].mean()*100:+5.1f} luck {np.mean(np.array(bs)<=0):.0%}')
al=np.ones(len(S),bool);G={'all':al,'pool20k+':liq>=20000,'pool30k+':liq>=30000,'pool40k+':liq>=40000,'pool60k+':liq>=60000,'vol<mc':vol<mc,'pool40k+ vol<mc':(liq>=40000)&(vol<mc),'d1<.25 pool20k+':(d1<.25)&(liq>=20000),'mc100-500k 20-60 under high':(mc>=1e5)&(mc<5e5)&(fh>-60)&(fh<=-20)}
for n,m in G.items():
    for e in[(2,None,'hold',0),(10,.2,'tp',1.2),(60,.2,'tp',1.35),(240,.2,'tp',1.35),(240,.2,'trail',.2),(720,.2,'tp',1.6),(720,.35,'tp',2.)]:line(n,m,EX.index(e))
