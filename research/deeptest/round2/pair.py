from base import *
import bisect
def build():
    R=raw();C={};btc=dict((x[0],x[1]) for x in R[('p','BTC')]);bf=np.array(R[('f','BTC')],float)
    spot0={b:v[0][0] for (k,b),v in R.items() if k=='s'}
    for (k,b),v in R.items():
        if k!='p' or b=='BTC' or not R.get(('f',b)):continue
        a=np.array(v,float)
        z=np.nonzero(a[:,6]>0)[0];a=a[:z[-1]+1]
        a=a[[t in btc for t in a[:,0]]]
        if len(a)<20:continue
        c=np.cumsum(np.insert(a[:,6],0,0));n=np.arange(len(a));lo=np.maximum(n-42,0);v7=(c[n]-c[lo])/np.maximum(n-lo,1)
        f=np.array(R[('f',b)],float);t=a[:,0];q=np.array([btc[x] for x in t])
        fi=lambda F,x:np.searchsorted(F[:,0],x+6e4,'right')
        cf=np.concatenate([[0],np.cumsum(f[:,2])]);cb=np.concatenate([[0],np.cumsum(bf[:,2])])
        # funding in price units of the coin, summed at each payment
        pf=np.interp(f[:,0],t,a[:,1]);cfp=np.concatenate([[0],np.cumsum(f[:,2]*pf)]);qb=np.interp(bf[:,0],t,q);cbp=np.concatenate([[0],np.cumsum(bf[:,2]*qb)])
        C[b]=dict(t=t,o=a[:,1],h=a[:,2],c=a[:,4],v=v7,q=q,F=cfp[fi(f,t)],B=cbp[fi(bf,t)],new=t[0]-min(spot0.get(b,9e15),t[0])<=30*DAY,first=min(spot0.get(b,9e15),t[0]))
    return C
def one(c,i,end,st):
    """short coin, long BTC from open of candle i until time end; return on both legs' money"""
    t=c['t'];e=c['o'][i];lim=e*(1+st) if st else 9e99;j=i
    while True:
        if c['h'][j]>=lim:
            px=max(lim*1.03,c['o'][j]);k=j;tm=t[j]+1;break
        if j+1>=len(t):
            tm=t[j]+H;k=j;px=c['c'][j]*(1.1 if t[j]<END-2*DAY else 1);break
        if t[j+1]-t[j]>DAY:tm=t[j]+H;k=j;px=c['c'][j]*1.1;break
        j+=1
        if t[j]>=end:px=c['o'][j];k=j;tm=t[j];break
    r=1-px/e+(c['F'][k]-c['F'][i])/e+c['q'][k]/c['q'][i]-1-(c['B'][k]-c['B'][i])/c['q'][i]-.006
    return r/2,tm
def book(C,ev,st,mx=10):
    ev=sorted(ev,key=lambda z:(z[0],hh(z[1],z[0])));op=[];last={};out=[]
    for t,b,i,end in ev:
        op=[x for x in op if x>t]
        if len(op)>=mx or last.get(b,0)>=t:continue
        r,x=one(C[b],i,end,st);op.append(x);last[b]=x;out.append((t,r,b,i,x))
    return out
def ev4(C,w):
    o=[]
    for b,c in C.items():
        if not c['new'] or c['t'][0]<ts(2019,12):continue
        i=np.searchsorted(c['t'],c['t'][0]+w*DAY)
        if i<len(c['t']) and c['v'][i]>1e5 and c['t'][i]>=ts(2020):o.append((c['t'][i],b,i))
    return o
def ev5(C,E,size,pre,post):
    o=[]
    for d,b,x,_,s in E:
        c=C.get(b)
        if x<size or not c:continue
        t0=(d-pre)*DAY;i=np.searchsorted(c['t'],t0)
        if i>=42 and i<len(c['t']) and c['t'][i]-t0<DAY and c['v'][i]>1e5 and c['t'][i]>=ts(2020):o.append((c['t'][i],b,i,(d+post)*DAY))
    return o
def stab(o):return [(z[0],z[1]-.04*(z[4]-z[0])/DAY/365) for z in o]
if __name__=='__main__':
    C=build();E=[e for e in pickle.load(open('events.pkl','rb'))];rnd=random.Random(7)
    print(S,len(C),'futures coins,',sum(c['new'] for c in C.values()),'new at futures start, stopped',sum(c['t'][-1]<END-2*DAY for c in C.values()))
    q=sorted((abs(np.diff(np.log(c['o']))).max(),b) for b,c in C.items())[-6:];print('biggest 4h jumps (data check)',[(b,round(float(x),2)) for x,b in q])
    r4={(w,h,st):book(C,[(t,b,i,t+h*DAY) for t,b,i in ev4(C,w)],st) for w in(3,7,14) for h in(30,60,90) for st in(.4,.6,1.)}
    o=r4[(7,60,.6)];cmpd=[]
    for t,r,b,i,x in o:
        old=[(c,k) for a,c in C.items() if c['first']<t-365*DAY for k in [np.searchsorted(c['t'],t)] if k<len(c['t']) and c['t'][k]==t and c['v'][k]>1e5]
        if len(old)>=3:cmpd.append((t,r-np.mean([one(c,k,t+60*DAY,.6)[0] for c,k in rnd.sample(old,min(20,len(old)))])))
    report('4 new-coin fade',o,60,{'older coins, same moment':cmpd,'4% a year':stab(o)},r4)
    r5={(s,a,p):book(C,ev5(C,E,s,a,p),.6) for s in(.01,.02,.05) for a in(7,14,30) for p in(0,7,14)}
    o=r5[(.02,14,7)];cmpd=[]
    for t,r,b,i,x in o:
        c=C[b];k=[j for j in range(42,len(c['t'])-126) if c['v'][j]>1e5 and c['t'][j]>=ts(2020)]
        if k:cmpd.append((t,r-np.mean([one(c,j,c['t'][j]+21*DAY,.6)[0] for j in rnd.sample(k,min(30,len(k)))])))
    report('5 unlock fade',o,30,{'random dates, same coin':cmpd,'4% a year':stab(o)},r5);pickle.dump((r4,r5),open(f'r45{S}.pkl','wb'))
