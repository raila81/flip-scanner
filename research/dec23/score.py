import pickle,numpy as np,datetime as dt
from grid import EX,ENT
R=pickle.load(open('sig.pkl','rb'));o=np.load('g.npy');E=np.array([r['E'] for r in R]);lane=np.array([r['lane'] for r in R])
F={k:np.array([np.nan if r['f'][k] is None else float(r['f'][k]) for r in R]) for k in R[0]['f'] if k not in('src','fam')}
F['liqmc']=F['liq']/F['mc'];F['volmc']=F['vol']/F['mc'];F['bs']=F['buys']/F['sells']
fam=np.array([r['f']['fam'] for r in R]);src=np.array([r['f']['src'] for r in R]);day=(E//86400).astype(int)
def show(m,ei,xi):
    v=o[m,ei,xi];v=v[np.isfinite(v)];return v
print('BASE per lane, best 3 exits, entry now')
for L in('main','surv','big'):
    for ei in range(len(ENT)):
        m=lane==L;mm=np.nanmean(o[m,ei],0);b=np.argsort(-mm)[:2];print(L,ENT[ei],np.isfinite(o[m,ei,0]).sum(),[(EX[i],round(float(mm[i])*100,1)) for i in b],'median exit rule %.1f%%'%(np.median(mm)*100))
filt=[('all',np.ones(len(R),bool))]
for k,v in F.items():
    if k=='hour':continue
    for q in(.2,.33,.5,.67,.8):
        c=np.nanquantile(v,q);filt+=[(f'{k}<={c:.3g}',v<=c),(f'{k}>{c:.3g}',v>c)]
filt+=[('notfamous',fam!='exact'),('famous',fam!='none')]+[('src '+s,src==s) for s in set(src)]
seen=set();ff=[]
for n,m in filt:
    if m.tobytes() not in seen and m.sum()>=60:seen.add(m.tobytes());ff.append((n,m))
combos=[]
for a in range(len(ff)):
    for b in range(a,len(ff)):
        combos.append((ff[a][0]+(' & '+ff[b][0] if b>a else ''),ff[a][1]&ff[b][1]))
print(len(ff),'filters',len(combos),'combos',len(EX)*len(ENT),'rules')
for L in('main','surv','big'):
    idx=np.nonzero(lane==L)[0];cut=np.quantile(E[idx],.6);tr=idx[E[idx]<=cut];te=idx[E[idx]>cut]
    A=np.array([m for _,m in combos],dtype=np.float32);res=[]
    for ei in range(len(ENT)):
        def st(ix):
            x=np.clip(o[ix,ei],-1,3);ok=np.isfinite(x).astype(np.float32);x=np.nan_to_num(x)
            n=A[:,ix]@ok;s=A[:,ix]@x;s2=A[:,ix]@(x*x);mu=s/np.maximum(n,1);sd=np.sqrt(np.maximum(s2/np.maximum(n,1)-mu**2,1e-9));return n,mu,mu/(sd/np.sqrt(np.maximum(n,1)))
        n,mu,tv=st(tr);n2,mu2,tv2=st(te);res.append((n,mu,tv,n2,mu2,tv2))
    n,mu,tv,n2,mu2,tv2=[np.stack([r[i] for r in res]) for i in range(6)]
    mn=40 if L=='main' else 25
    ok=(n>=mn)&(n2>=mn*.4);score=np.where(ok,tv,-99);order=np.argsort(-score.ravel())
    top=order[:500];g=mu2.ravel()[top]
    print(f'\n== {L}: train {len(tr)} test {len(te)} from {dt.datetime.fromtimestamp(cut,dt.timezone.utc):%b %d}; candidates {ok.sum()}, train-green {(ok&(mu>0)).sum()}, green both {(ok&(mu>0)&(mu2>0)).sum()}; top500 by train t: test green {(g>0).mean():.0%} mean {g.mean()*100:.1f}%  | all test mean {mu2[ok].mean()*100:.1f}%')
    used={};c=0
    for k in top:
        e,f,x=np.unravel_index(k,score.shape)
        if used.get(f,0)>=1:continue
        used[f]=1;print(f'{ENT[e]:6}{str(EX[x]):28}{combos[f][0]:44} train n{int(n[e,f,x])} {mu[e,f,x]*100:+.1f}% t{tv[e,f,x]:.1f} | test n{int(n2[e,f,x])} {mu2[e,f,x]*100:+.1f}% t{tv2[e,f,x]:.1f}');c+=1
        if c>=14:break
