from s1 import *
def main():
    pf=R['pf'];C={}
    for b in P:
        if not pf.get(b) or not R.get(('f',b)) or not R.get(('p',b)):continue
        f=np.array(R[('f',b)],float);q=np.array(R[('p',b)],float);p=P[b];com,ia,ib=np.intersect1d(p['t'],q[:,0],return_indices=True)
        if len(com)<100:continue
        cs=np.concatenate([[0],np.cumsum(f[:,2])]);ix=lambda t:np.searchsorted(f[:,0],t+6e4,'right')
        k=ix(com);a7=(cs[k]-cs[ix(com-7*DAY)])/21;a3=(cs[k]-cs[ix(com-3*DAY)])/9;old=com-7*DAY>=f[0,0]
        C[b]=dict(t=com,s=p['a'][ia,1],f=q[ib,1],a7=np.where(old,a7,np.nan),a3=a3,v=np.minimum(p['v7'][ia-1],1e18),fu=f)
    print(len(C),'coins with spot, futures and funding')
    def sim(th,rand=None):
        ev=[]
        for b,c in C.items():
            s=(c['a7']>=th)&(c['v']>1e5)&(c['t']>=ts(2020));ev+=[(c['t'][i],b,i) for i in np.nonzero(s)[0]]
        ev.sort();op=[];last={};out=[]
        for t,b,i in ev:
            op=[x for x in op if x>t]
            if len(op)>=10 or last.get(b,0)>=t:continue
            r,x,up=one(b,i);op.append(x);last[b]=x;out.append((t,r,b,i,x,up))
        return out
    def one(b,i,end=None):
        c=C[b];t=c['t'];j=i;hc=0
        while True:
            if j+1>=len(t):break
            if t[j+1]-t[j]>DAY:hc=.1;break
            j+=1
            if end and t[j]>=end or not end and(c['a3'][j]<.0001 or t[j]-t[i]>=30*DAY):break
        if j+1>=len(t) and t[j]<ts(2026,11):hc=.1
        f=c['fu'];m=(f[:,0]>t[i]+6e4)&(f[:,0]<=t[j]+6e4);px=np.interp(f[m,0],t[i:j+1],c['f'][i:j+1]);fund=(f[m,2]*px).sum()/c['f'][i]
        r=c['s'][j]/c['s'][i]*(1-hc)-c['f'][j]/c['f'][i]+fund-.006;return r/2,t[j],c['f'][i:j+1].max()/c['f'][i]-1
    res={th:sim(th) for th in(.0002,.0003,.0005,.001)};o=res[.0003]
    rnd=random.Random(5);SOL,BTC=REF['SOL'],REF['BTC'];dr=[];ds=[];dc=[]
    for t,r,b,i,x,up in o:
        c=C[b];m=dt.datetime.fromtimestamp(t/1000,dt.timezone.utc);lo=ts(m.year,m.month);hi=ts(m.year+m.month//12,m.month%12+1);k=np.nonzero((c['t']>=lo)&(c['t']<hi))[0]
        dr.append((t,r-np.mean([one(b,rnd.choice(k),None)[0] for _ in range(8)])))
        q=SOL if SOL['t'][0]<=t else BTC;a=np.searchsorted(q['t'],t);e=min(np.searchsorted(q['t'],x),len(q['t'])-1);ds.append((t,r-(q['a'][e,1]/q['a'][a,1]-1-.01)));dc.append((t,r-.04*(x-t)/DAY/365))
    M=lambda z:100*np.mean([y[1] for y in z]);s,s0,d,raw=dsr(o,N,VS,30)
    for n,z in(('3 funding collector',o),('  minus random times',dr),('  minus SOL',ds),('  minus 4%/yr stablecoin',dc)):print(n,len(z),'trades %+.2f%% a trade'%M(z),'luck %.1f%%'%(100*luck(z,30)))
    h=np.array([(z[4]-z[0])/DAY for z in o]);R1=np.array([z[1] for z in o]);print('events',len(blocks(o,30)),'won %.0f%%'%(100*(R1>0).mean()),'days held median %.1f'%np.median(h),'yearly rate while in a trade %.1f%%'%(100*R1.sum()/h.sum()*365),'| portfolio of 10 slots per year on all money %.1f%%'%(100*R1.sum()/10/6.9),'| coin rose 80%%+ during trade (short leg would be wiped without topping up): %d'%sum(z[5]>.8 for z in o),'| worst',np.round(np.sort(R1)[:5]*100,1),'| deflated Sharpe %.3f (sharpe %.2f, bar %.2f)'%(d,s,s0))
    y={}
    for z in o:y.setdefault(dt.datetime.fromtimestamp(z[0]/1000,dt.timezone.utc).year,[]).append(z[1])
    print('by year',{k:f'{100*np.mean(v):+.2f} ({len(v)})' for k,v in sorted(y.items())})
    for th,q in res.items():print('  entry',th,len(q),'%+.2f%%'%M(q))
    w,p=walk(res,30);print('walk-forward',len(w),'%+.2f%%'%M(w),'luck %.1f%%'%(100*luck(w,30)),p)
    pickle.dump(res,open('res3.pkl','wb'))
if __name__=='__main__':main()
