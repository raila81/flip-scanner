import pickle,numpy as np,datetime as dt,itertools
from multiprocessing import Pool
D=pickle.load(open('maj.pkl','rb'));[D.pop(k,None) for k in('SOL_','AVA','HNT')]
ts=lambda y,m=1:dt.datetime(y,m,1,tzinfo=dt.timezone.utc).timestamp()*1000
sol=np.array(D['SOL']);sc=sol[:,4]
def sma(x,n):
    c=np.cumsum(np.insert(x,0,0));o=np.full(len(x),np.nan);o[n-1:]=(c[n:]-c[:-n])/n;return o
SR={n:dict(zip(sol[:,0],sc>sma(sc,n*6))) for n in(20,50)}
def rmax(x,n):
    o=np.full(len(x),np.nan)
    if len(x)>n:
        w=np.lib.stride_tricks.sliding_window_view(x,n);o[n:]=w.max(1)[:-1]
    return o
def pre():
    P={}
    for c,v in D.items():
        a=np.array(v)[12:]
        if len(a)<200:continue
        z=np.nonzero(a[:,6]>0)[0];a=a[:z[-1]+1];cl=a[:,4]
        P[c]=dict(a=a,hh={n:rmax(a[:,2],n*6) for n in(3,5,10,20,40)},s20=sma(cl,120),s50=sma(cl,300),v7=sma(a[:,6],42),v1=sma(a[:,6],6),
          r={n:np.concatenate([np.full(n,np.nan),cl[n:]/cl[:-n]-1]) for n in(6,18,42)},reg={n:np.array([SR[n].get(t,False) for t in a[:,0]]) for n in(20,50)})
    return P
P=pre()
ENT=[('brk',n,rg,vm) for n in(3,5,10,20,40) for rg in(0,20,50) for vm in(0,2)]+[('dip',h,x,rg) for h in(6,18,42) for x in(-.15,-.25,-.4) for rg in(0,20,50,'up')]+[('surge',m,x,rg) for m in(2,3,5) for x in(.1,.2,.4) for rg in(0,20,50)]
EXI=[(st,tp,tr,T) for st in(.08,.15,.25) for tp,tr in((.1,0),(.2,0),(.4,0),(1.,0),(0,.1),(0,.2),(0,.3)) for T in(1,3,10,30)]
def sig(p,e):
    a=p['a'];cl=a[:,4]
    if e[0]=='brk':
        s=cl>p['hh'][e[1]]
        if e[2]:s&=p['reg'][e[2]]
        if e[3]:s&=p['v1']>e[3]*p['v7']
    elif e[0]=='dip':
        s=p['r'][e[1]]<e[2]
        if e[3]=='up':s&=cl>p['s50']
        elif e[3]:s&=p['reg'][e[3]]
    else:
        s=(p['v1']>e[1]*p['v7'])&(p['r'][6]>e[2])
        if e[3]:s&=p['reg'][e[3]]
    s=s&(p['v7']>1e5);return np.nonzero(s)[0]
def run(e):
    out=[]
    for x in EXI:
        st,tp,tr,T=x;tl=[]
        for c,p in P.items():
            a=p['a'];nx=0
            for i in sig(p,e):
                if i<nx or i+1>=len(a):continue
                b=a[i+1,1];stop=b*(1-st);pk=b;end=min(len(a)-1,i+T*6);res=None
                for j in range(i+1,end+1):
                    o,h,l=a[j,1],a[j,2],a[j,3]
                    if l<=stop:res=min(o,stop)*.99/b if j>i+1 else stop*.99/b;break
                    if tp and h>=b*(1+tp):res=1+tp;break
                    pk=max(pk,h)
                    if tr:stop=max(stop,pk*(1-tr))
                if res is None:j=end;res=a[end,4]/b
                tl.append((a[i,0],res-1-.01,c));nx=j+1
        out.append((e,x,tl))
    return out
def stat(tl,lo,hi):
    v=[(t//(7*864e5),r) for t,r,c in tl if lo<=t<hi]
    if len(v)<20:return None
    w,r=map(np.array,zip(*v));u,ix=np.unique(w,return_inverse=True);s=np.bincount(ix,r-r.mean());return len(r),r.mean(),r.mean()/(np.sqrt((s**2).sum())/len(r)+1e-9)
if __name__=='__main__':
    with Pool(9) as p:R=[y for z in p.imap_unordered(run,ENT,chunksize=1) for y in z]
    pickle.dump(R,open('trend.pkl','wb'));cut=ts(2026);Q=[]
    for e,x,tl in R:
        a,b=stat(tl,0,cut),stat(tl,cut,9e15)
        if a and b:Q.append((e,x,a,b,tl))
    print(len(R),'rules',len(Q),'usable; green 24-25',sum(q[2][1]>0 for q in Q),'green 2026',sum(q[3][1]>0 for q in Q),'both',sum(q[2][1]>0 and q[3][1]>0 for q in Q))
    for fam in('brk','dip','surge'):
        q=sorted([q for q in Q if q[0][0]==fam],key=lambda q:-q[2][2]);t=q[:40]
        print(fam,len(q),'all: old %.2f%% new %.2f%%'%(100*np.mean([z[2][1] for z in q]),100*np.mean([z[3][1] for z in q])),'top40 by old t: new green %.0f%% mean %.2f%%'%(100*np.mean([z[3][1]>0 for z in t]),100*np.mean([z[3][1] for z in t])))
        for z in q[:7]:
            yr=[stat(z[4],ts(2024),ts(2025)),stat(z[4],ts(2025),ts(2026)),stat(z[4],ts(2026),ts(2026,7)),stat(z[4],ts(2026,7),9e15)]
            print('  ',z[0],z[1],'old n%d %+.1f%% t%.1f'%(z[2][0],z[2][1]*100,z[2][2]),'new n%d %+.1f%% t%.1f'%(z[3][0],z[3][1]*100,z[3][2]),'| 24/25/26H1/H2',[f'{y[1]*100:+.1f}({y[0]})' if y else None for y in yr])
    print('SOL yearly',[round(float(sol[sol[:,0]<b][-1,4]/sol[sol[:,0]>=a][0,1]-1),2) for a,b in((ts(2024),ts(2025)),(ts(2025),ts(2026)),(ts(2026),9e15))])
