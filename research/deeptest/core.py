import numpy as np,pickle,datetime as dt,hashlib,bisect
H=4*36e5;DAY=864e5
ts=lambda y,m=1:dt.datetime(y,m,1,tzinfo=dt.timezone.utc).timestamp()*1000
def prep(v):
    a=np.array(v,float);n=len(a)
    if n<100:return None
    t=a[:,0];cl=a[:,4];run=np.zeros(n,int)
    for i in range(1,n):run[i]=run[i-1]+1 if t[i]-t[i-1]==H else 0
    c=np.cumsum(np.insert(a[:,6],0,0));v7=np.full(n,np.nan);v7[41:]=(c[42:]-c[:-42])/42
    r={h:np.concatenate([np.full(h,np.nan),cl[h:]/cl[:-h]-1]) for h in(6,18)}
    return dict(a=a,t=t,run=run,v7=v7,r=r)
def exits(p,i,st,tp,T):
    """buy at open of candle i; returns (exit time, multiple before costs)"""
    a=p['a'];n=len(a);b=a[i,1];stop=b*(1-st);end=a[i,0]+T*DAY;j=i
    while True:
        if a[j,0]>=end:return a[j,0],a[j,1]/b
        if a[j,3]<=stop:return a[j,0],(min(a[j,1],stop) if j>i else stop)*.99/b
        if tp and a[j,2]>=b*(1+tp):return a[j,0],1+tp
        if j+1>=n or a[j+1,0]-a[j,0]>DAY:return a[j,0]+H,a[j,4]*.9/b
        j+=1
def signals(P,h,x,extra=None):
    ev=[]
    for c,p in P.items():
        s=(p['r'][h]<x)&(p['v7']>1e5)&(p['run']>=41)
        for i in np.nonzero(s)[0]:
            if i+1<len(p['t']) and p['t'][i+1]-p['t'][i]==H and(extra is None or extra(c,p,i)):ev.append((p['t'][i+1],c,i+1))
    ev.sort();return ev
def port(P,ev,st,tp,T,cost=.01,mx=10):
    op=[];last={};out=[]
    for t,c,i in ev:
        op=[o for o in op if o>t]
        if len(op)>=mx or last.get(c,0)>=t:continue
        x,m=exits(P[c],i,st,tp,T);op.append(x);last[c]=x;out.append((t,m-1-cost,c,i,x))
    return out
def blocks(o,days=3):
    d={}
    for z in o:d.setdefault(z[0]//(days*DAY),[]).append(z[1])
    return np.array([[sum(v),len(v)] for v in d.values()])
def tstat(o,days=3):
    if len(o)<20:return -9
    g=blocks(o,days);m=g[:,0].sum()/g[:,1].sum();return m/(np.sqrt(((g[:,0]-m*g[:,1])**2).sum())/g[:,1].sum()+1e-12)
def luck(o,days=3,B=20000,seed=1):
    """share of event re-draws with an average at or under zero"""
    g=blocks(o,days);r=np.random.default_rng(seed);k=0
    for _ in range(B//1000):
        ix=r.integers(0,len(g),(1000,len(g)));k+=(g[ix,0].sum(1)<=0).sum()
    return k/B
def norm_cdf(x):
    from math import erf;return .5*(1+erf(x/2**.5))
def norm_inv(p):
    from statistics import NormalDist;return NormalDist().inv_cdf(p)
def dsr(o,N,varSR,days=3):
    """Deflated Sharpe on event returns (mean trade return per event); varSR = variance of tried rules' Sharpe per event"""
    g=blocks(o,days);x=g[:,0]/g[:,1];n=len(x);s=x.mean()/x.std(ddof=1);z=(x-x.mean())/x.std();sk=(z**3).mean();ku=(z**4).mean()
    e=.5772156649;s0=np.sqrt(varSR)*((1-e)*norm_inv(1-1/N)+e*norm_inv(1-1/(N*np.e)))
    f=lambda b:norm_cdf((s-b)*np.sqrt(n-1)/np.sqrt(1-sk*s+(ku-1)/4*s*s));return s,s0,f(s0),f(0)
