from s1 import *
for n,(h,x,*e) in FR.items():
    ev=[z for z in signals(P,h,x) if z[0]>=ts(2020)];u=port(P,ev,*e,mx=10**6);g={}
    for z in u:g.setdefault(z[0]//(3*DAY),[]).append(z[1])
    k=sorted(g,key=lambda b:-sum(g[b]));day=lambda b:dt.datetime.fromtimestamp(b*3*DAY/1000,dt.timezone.utc).strftime('%Y-%m-%d')
    print(n,'no limit: avg %+.2f%% luck %.1f%%'%(100*np.mean([z[1] for z in u]),100*luck(u)),'events',len(g),'avg per event %+.2f%%'%(100*np.mean([np.mean(v) for v in g.values()])),'| biggest events',[(day(b),len(g[b]),round(100*np.mean(g[b]),1)) for b in k[:5]],'| without best 3 events %+.2f%%'%(100*np.mean([r for b in k[3:] for r in g[b]])))
    d1,d2=compare(u,*e);print('   vs random %+.2f%% luck %.1f%%, vs SOL %+.2f%% luck %.1f%%'%(100*np.mean([z[1] for z in d1]),100*luck(d1),100*np.mean([z[1] for z in d2]),100*luck(d2)))
    S=[np.mean([z[1] for z in port(P,sorted(ev,key=lambda z:(z[0],hashlib.md5((z[1]+str(s)).encode()).hexdigest())),*e)]) for s in range(30)]
    print('   10-trade limit, coin order shuffled 30 times: %+.2f%% to %+.2f%%, middle %+.2f%%'%(100*min(S),100*max(S),100*np.median(S)))
    r=[z for z in u if z[0]//(3*DAY)==k[0]]
