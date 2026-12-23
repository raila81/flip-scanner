import numpy as np,random
from trend import P,ts
def port(h,x,st,tp,T,cost,mx=10):
    ev=[]
    for c,p in P.items():
        a=p['a'];s=(p['r'][h]<x)&(p['v7']>1e5)
        ev+=[(a[i+1,0],c,i) for i in np.nonzero(s)[0] if i+1<len(a)]
    ev.sort();op=[];last={};out=[]
    for t,c,i in ev:
        op=[o for o in op if o>t]
        if len(op)>=mx or last.get(c,0)>=t:continue
        a=P[c]['a'];b=a[i+1,1];end=min(len(a)-1,i+T*6);r=None
        for j in range(i+1,end+1):
            if a[j,3]<=b*(1-st):r=(min(a[j,1],b*(1-st)) if j>i+1 else b*(1-st))*.99/b;break
            if a[j,2]>=b*(1+tp):r=1+tp;break
        if r is None:j=end;r=a[end,4]/b
        op.append(a[j,0]);last[c]=a[j,0];out.append((t,r-1-cost,c))
    return out
cut=ts(2026)
for h,x in((6,-.15),(6,-.2),(6,-.25),(6,-.3),(18,-.3),(18,-.4)):
  for st,tp,T in((.25,.2,3),(.25,.2,30),(.08,.2,1),(.25,.4,30)):
    L=[]
    for cost in(.01,.02):
        o=port(h,x,st,tp,T,cost);A=[r for t,r,c in o if t<cut];B=[r for t,r,c in o if t>=cut];L.append('%+.1f/%+.1f'%(100*np.mean(A),100*np.mean(B)))
    d={}
    for t,r,c in port(h,x,st,tp,T,.01):d.setdefault(t//864e5//3,[]).append(r)
    g=list(d.values());rnd=random.Random(1);m=np.mean([sum(map(sum,rnd.choices(g,k=len(g))))<=0 for _ in range(1500)])
    r=np.sort([r for t,r,c in o]);print(h*4,'h',x,'stop',st,'tp',tp,'d',T,'n',len(A),len(B),'1%cost',L[0],'2%cost',L[1],'luck %.0f%%'%(100*m),'win %.0f%%'%(100*(r>0).mean()),'blocks',len(g))
