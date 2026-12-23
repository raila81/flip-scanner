import pickle,numpy as np,itertools
from multiprocessing import Pool
FEE,TXC,SIZE=.003,.001,50.
R=None
def init():
    global R
    R=pickle.load(open('sig.pkl','rb'))
EX=[]
for T in(2,5,10,30,60,240,720):
    for st in(.1,.2,.35,None):
        for kind in[('tp',1.1),('tp',1.2),('tp',1.35),('tp',1.6),('tp',2.),('tp',3.),('trail',.1),('trail',.2),('trail',.35),('hold',0)]:
            EX.append((T,st)+kind)
ENT=['now','dip15','dip30','up10','wait5']
def sell(v,S):
    x=v/S if S>0 else 1e9
    return v/(1+x)*(1-FEE)
def one(i):
    r=R[i];p=r['path'];t,px,S=p[:,0],p[:,1],p[:,2];n=len(t);out=np.full((len(ENT),len(EX)),np.nan,dtype=np.float32)
    cov=[c for c in r['cov'] if c[0]-5<=r['E']+2<=c[1]][0]
    hi=int(np.searchsorted(t,cov[1],'right'));lo=int(np.searchsorted(t,cov[0]-.001));at=lambda x:min(hi-1,max(lo,int(np.searchsorted(t,x,'right'))-1))
    s=at(r['E']+2)
    for ei,en in enumerate(ENT):
        w=slice(s,at(r['E']+1800)+1);b=s
        if en!='now':
            if en=='wait5':
                if r['E']+302>cov[1]:continue
                b=at(r['E']+302)
            else:
                c=px[w]<=px[s]*(1-int(en[3:])/100) if en[:3]=='dip' else px[w]>=px[s]*1.1
                h=np.nonzero(c)[0]
                if not len(h):continue
                b=at(t[s+h[0]]+2)
        if px[b]<=0 or S[b]<1:continue
        tb=max(t[b],r['E']+2);q0=SIZE/r['sol'];pe=px[b]*(1+q0/S[b]);tok=SIZE*(1-FEE)/pe
        x=px[b:hi];tt=t[b:hi];cm=np.maximum.accumulate(x);first=lambda c:(lambda h:int(h[0]) if len(h) else 10**9)(np.nonzero(c)[0])
        # one-tick glitches: ignore price jumps of 5x+ in one tick
        g=np.nonzero(x[1:]>x[:-1]*5)[0]
        if len(g):x=x[:g[0]+1];tt=tt[:g[0]+1];cm=cm[:g[0]+1]
        sti={st:first(x<=pe*(1-st)) if st else 10**9 for st in(.1,.2,.35,None)}
        ki={}
        for k in{e[2:] for e in EX}:
            if k[0]=='tp':
                j=10**9
                for c in np.nonzero(x>=pe*k[1])[0][:300]:
                    a=min(len(x)-1,int(np.searchsorted(tt,tt[c]+1,'right'))-1)
                    if x[a]>=pe*k[1]:j=int(c);break
                ki[k]=j
            elif k[0]=='trail':ki[k]=first((cm>=pe*1.1)&(x<=cm*(1-k[1])))
            else:ki[k]=10**9
        for xi,(T,st,k,v) in enumerate(EX):
            je=max(0,int(np.searchsorted(tt,tb+T*60,'right'))-1);a,c=sti[st],ki[(k,v)];j=min(a,c)
            if j<=je and j<10**9:
                if c<a and k=='tp':val=tok*pe*v;pool=S[b+j]
                else:
                    jj=min(len(x)-1,int(np.searchsorted(tt,tt[j]+2,'right'))-1);val=tok*x[jj];pool=S[b+jj]
            else:val=tok*x[je];pool=S[b+je]
            out[ei,xi]=sell(val/r['sol'],pool)*r['sol']/SIZE-1-2*TXC
    return out
if __name__=='__main__':
    init()
    with Pool(9,init) as p:o=np.array(p.map(one,range(len(R)),chunksize=10))
    np.save('g.npy',o);print(o.shape,np.isfinite(o[:,:,0]).sum(0))
