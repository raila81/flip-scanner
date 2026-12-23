from base import *
sys.path.insert(0,'../deep');import load as L
def prepall():
    _,P=L.load('../deep/set%s.pkl'%S)
    for p in P.values():
        a=p['a'];z=np.nonzero(a[:,6]>0)[0];n=z[-1]+1;cl=a[:n,4];p['n']=n;w=np.lib.stride_tricks.sliding_window_view;p['hi']={};p['lo']={}
        for d in(10,20,40,55):
            x=np.full(n,np.inf)
            if n>d*6:x[d*6:]=w(cl,d*6).max(1)[:-1]
            p['hi'][d]=x
        for d in(5,10,20):
            x=np.full(n,-np.inf)
            if n>d*6:x[d*6:]=w(cl,d*6).min(1)[:-1]
            p['lo'][d]=np.append(np.nonzero(cl<x)[0],10**9)
        p['gap']=np.append(np.nonzero(np.diff(a[:n,0])>DAY)[0],10**9)
    return P
def out6(p,i,x):
    a=p['a'];n=p['n'];q=p['lo'][x];j=q[np.searchsorted(q,i)];g=p['gap'][np.searchsorted(p['gap'],i)]
    if g<=j and g<n-1:return a[g,4]*.9/a[i,1]-1-.01,a[g,0]+H
    if j+1<n:return a[j+1,1]/a[i,1]-1-.01,a[j+1,0]
    k=n-1;return a[k,4]*(.9 if a[k,0]<END-2*DAY else 1)/a[i,1]-1-.01,a[k,0]+H
def run(e,x,mx=10):
    ev=[]
    for b,p in P.items():
        a=p['a'];n=p['n'];s=np.nonzero((a[:n,4]>p['hi'][e])&(p['v7'][:n]>1e5)&(p['run'][:n]>=41))[0]
        ev+=[(a[i+1,0],b,i+1) for i in s if i+1<n and a[i+1,0]-a[i,0]==H and a[i+1,0]>=ts(2020)]
    ev.sort(key=lambda z:(z[0],hh(z[1],z[0])));op=[];last={};out=[]
    for t,b,i in ev:
        op=[q for q in op if q>t]
        if len(op)>=mx or last.get(b,0)>=t:continue
        r,q=out6(P[b],i,x);op.append(q);last[b]=q;out.append((t,r,b,i,q))
    return out
P=prepall();REF={c:np.array(v,float) for c,v in pickle.load(open('ref.pkl','rb')).items()}
def rr(a):return a,run(*a)
if __name__=='__main__':
    G=[(e,x) for e in(10,20,40,55) for x in(5,10,20) if x<e]
    import multiprocessing as mp
    with mp.get_context('fork').Pool(8) as pl:res=dict(pl.map(rr,G))
    o=res[(20,10)];d1=[];d2=[];mc={}
    for t,r,b,i,x in o:
        p=P[b];m=dt.datetime.fromtimestamp(t/1000,dt.timezone.utc);k=(b,m.year,m.month)
        if k not in mc:
            tt=p['a'][:p['n'],0];mc[k]=np.mean([out6(p,j,10)[0] for j in np.nonzero((tt>=ts(m.year,m.month))&(tt<ts(m.year+m.month//12,m.month%12+1)))[0]])
        d1.append((t,r-mc[k]));q=REF['SOL'] if REF['SOL'][0,0]<=t else REF['BTC'];a=np.searchsorted(q[:,0],t);e=min(np.searchsorted(q[:,0],x),len(q)-1);d2.append((t,r-(q[e,1]/q[a,1]-1-.01)))
    report('6 trend riding',o,30,{'random times, same coin and month':d1,'SOL same days':d2},res);u=run(20,10,10**6);print('   extra, no 10-trade limit:',len(u),'%+.2f%%'%M(u),'luck %.1f%%'%(100*luck(u,30)))
    s=sorted(o,key=lambda z:-z[1]);print('   without best 3 trades %+.2f%%'%M(s[3:]),'best',[(z[2],round(z[1]*100)) for z in s[:5]])
