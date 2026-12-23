from load import *;from multiprocessing import Pool;import itertools,random
F=sys.argv[1] if len(sys.argv)>1 else 'setA.pkl'
R,P=load(F);REF={c:prep(v) for c,v in pickle.load(open('ref.pkl','rb')).items()}
VS=pickle.load(open('varsr.pkl','rb'))
G=[(h,x,st,tp,T) for h in(6,18) for x in(-.15,-.2,-.25,-.3,-.4) for st in(.15,.25) for tp in(.1,.2,.4) for T in(1,3,10)]
N=7812+860+len(G)+4+4
FR={'1a crash 1 day':(6,-.25,.25,.2,3),'1b crash 3 days':(18,-.4,.25,.2,3)}
def g1(a):
    h,x=a;ev=signals(P,h,x);return {(h,x,*e):port(P,ev,*e) for e in itertools.product((.15,.25),(.1,.2,.4),(1,3,10))}
def compare(o,st,tp,T,cost=.01,seed=3):
    rnd=random.Random(seed);d1=[];d2=[];mc={}
    for t,r,c,i,x in o:
        p=P[c];m=dt.datetime.fromtimestamp(t/1000,dt.timezone.utc);k=(c,m.year,m.month)
        if k not in mc:
            lo=ts(m.year,m.month);hi=ts(m.year+m.month//12,m.month%12+1);mc[k]=[exits(p,j,st,tp,T)[1]-1-cost for j in np.nonzero((p['t']>=lo)&(p['t']<hi))[0]]
        d1.append((t,r-np.mean(mc[k])))
        q=REF['SOL'];q=q if q['t'][0]<=t else REF['BTC'];a=np.searchsorted(q['t'],t);b=min(np.searchsorted(q['t'],x),len(q['t'])-1);d2.append((t,r-(q['a'][b,1]/q['a'][a,1]-1-cost)))
    return d1,d2
def report(n,o,st,tp,T,days=3):
    r=np.array([z[1] for z in o]);d1,d2=compare(o,st,tp,T);s,s0,ds,raw=dsr(o,N,VS,days)
    ab=[[z[1] for z in o if lo<=z[0]<hi] for lo,hi in((0,ts(2024)),(ts(2024),9e15))]
    print(f'{n}: {len(o)} trades, {len(blocks(o,days))} events, avg {100*r.mean():+.2f}%, won {100*(r>0).mean():.0f}%, luck {100*luck(o,days):.1f}% | 2020-23 {100*np.mean(ab[0]):+.2f}% ({len(ab[0])}) 2024-26 {100*np.mean(ab[1]):+.2f}% ({len(ab[1])}) | vs random {100*np.mean([z[1] for z in d1]):+.2f}% luck {100*luck(d1,days):.1f}% | vs SOL {100*np.mean([z[1] for z in d2]):+.2f}% luck {100*luck(d2,days):.1f}% | Sharpe/event {s:.3f} bar {s0:.3f} deflated {ds:.3f}',flush=True)
    y={}
    for z in o:y.setdefault(dt.datetime.fromtimestamp(z[0]/1000,dt.timezone.utc).year,[]).append(z[1])
    print('    by year',{k:f'{100*np.mean(v):+.1f} ({len(v)})' for k,v in sorted(y.items())})
def walk(res,days=3):
    out=[];pick=[]
    for y in range(2020,2027):
        for m in(1,7):
            lo=ts(y,m);hi=ts(y+(m==7),1 if m==7 else 7);best=max(res,key=lambda k:tstat([z for z in res[k] if z[4]<lo],days))
            if tstat([z for z in res[best] if z[4]<lo],days)<=-9:continue
            w=[z for z in res[best] if lo<=z[0]<hi];out+=w;pick.append((f'{y}H{1+(m==7)}',best,len(w),round(100*np.mean([z[1] for z in w]),1) if w else None))
    return out,pick
if __name__=='__main__':
    print(len(P),'coins; first/last',min(p['t'][0] for p in P.values())/3.15576e10+1970,'removed or stopped before Nov 2026:',sum(p['t'][-1]<ts(2026,11) for p in P.values()))
    with Pool(8) as pl:res={k:v for d in pl.map(g1,[(h,x) for h in(6,18) for x in(-.15,-.2,-.25,-.3,-.4)]) for k,v in d.items()}
    for n,(h,x,*e) in FR.items():
        report(n,res[(h,x,*e)],*e);report(n+' at 2% cost',[(t,r-.01,*z) for t,r,*z in res[(h,x,*e)]],*e)
    w,p=walk(res);r=[z[1] for z in w];print('walk-forward',len(w),'trades avg %+.2f%% luck %.1f%%'%(100*np.mean(r),100*luck(w)));[print('   ',*q) for q in p]
    print('all grid: green',sum(np.mean([z[1] for z in v])>0 for v in res.values() if v),'of',len(res))
    pickle.dump(res,open('res1.pkl','wb'))
