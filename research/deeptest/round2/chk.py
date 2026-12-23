from pair import *
C=build();R=raw();r4,r5=pickle.load(open('r45A.pkl','rb'));E=pickle.load(open('events.pkl','rb'));rnd=random.Random(3)
# 1 second way: walk raw candles and funding rows one by one, plain dictionaries
bk={x[0]:x for x in R[('p','BTC')]};bfu=R[('f','BTC')]
def slow(b,t0,end,st):
    K=[x for x in R[('p',b)] if x[6]>0 and x[0] in bk];K=[x for x in K if x[0]>=t0];e=K[0][1];be=bk[t0][1];ex=None;pt=None
    for n,x in enumerate(K):
        if n and x[0]-pt[0]>864e5:ex=(pt[0],pt[4]*1.1);break
        if n and x[0]>=end:ex=(x[0],x[1]);break
        if x[2]>=e*(1+st):ex=(x[0],max(e*(1+st)*1.03,x[1]));break
        pt=x
    if not ex:ex=(pt[0],pt[4]*(1.1 if pt[0]<END-2*DAY else 1))
    px={x[0]:x[1] for x in K};fs=0;fb=0
    near=lambda d,t:d[max(q for q in (t//H*H,t//H*H-H,t//H*H-2*H) if q in d)]
    for f in R[('f',b)]:
        if t0+6e4<f[0]<=ex[0]+6e4:fs+=f[2]*near(px,f[0])/e
    for f in bfu:
        if t0+6e4<f[0]<=ex[0]+6e4:fb+=f[2]*near({k:v[1] for k,v in bk.items() if abs(k-f[0])<3*H},f[0])/be
    return (1-ex[1]/e+fs+bk[ex[0]][1]/be-1-fb-.006)/2
for n,o,h,st in(('4',r4[(7,60,.6)],60,.6),('5',r5[(.02,14,7)],None,.6)):
    d=[]
    for z in rnd.sample(o,25):
        if h:end=z[0]+h*DAY
        else:
            ends=[(e[0]+7)*DAY for e in E if e[1]==z[2] and e[2]>=.02 and 0<=z[0]-(e[0]-14)*DAY<DAY];end=ends[0]
        d.append((abs(slow(z[2],z[0],end,st)-z[1])*100,z[2]))
    print(n,'second calculation, biggest difference in points',sorted(d)[-3:])
print('coin -> project',sorted({(e[1],e[4]) for e in E if e[1] in {z[2] for z in r5[(.02,14,7)]}}))
for n,o,days in(('4 frozen',r4[(7,60,.6)],60),('5 frozen',r5[(.02,14,7)],30)):
    raw_=[];hed=[];stp=0
    for z in o:
        c=C[z[2]];i=z[3];k=min(np.searchsorted(c['t'],z[4]),len(c['t'])-1);raw_.append(c['o'][k]/c['o'][i]-1);hed.append(c['q'][k]/c['q'][i]-1)
    print(n,'coin moved avg %+.1f%% median %+.1f%%, BTC avg %+.1f%%'%(100*np.mean(raw_),100*np.median(raw_),100*np.mean(hed)),'stopped %d of %d'%(sum(z[1]<-.2 for z in o),len(o)),'funding avg %+.2f%% on the bet'%(100*np.mean([(C[z[2]]['F'][min(np.searchsorted(C[z[2]]['t'],z[4]),len(C[z[2]]['t'])-1)]-C[z[2]]['F'][z[3]])/C[z[2]]['o'][z[3]] for z in o])))
# extras: big unlocks
for k,l in(((.05,14,7),21),((.05,30,7),37)):
    o=r5[k];d=[]
    for t,r,b,i,x in o:
        c=C[b];q=[j for j in range(42,len(c['t'])-6*l) if c['v'][j]>1e5];d.append((t,r-np.mean([one(c,j,c['t'][j]+l*DAY,.6)[0] for j in rnd.sample(q,min(30,len(q)))]))) if q else 0
    print('extra: unlock 5%+',k,len(o),'trades',len(blocks(o,30)),'events %+.2f%% luck %.1f%%'%(M(o),100*luck(o,30)),'minus random dates %+.2f%% luck %.1f%%'%(M(d),100*luck(d,30)),'coins',len({z[2] for z in o}))
