import pickle,numpy as np
from grid import EX,ENT
R=pickle.load(open('sig.pkl','rb'));o=np.load('g.npy');E=np.array([r['E'] for r in R]);lane=np.array([r['lane'] for r in R])
g=lambda k:np.array([np.nan if r['f'][k] is None else float(r['f'][k]) for r in R])
S=lane=='surv';cut=np.quantile(E[S],.6);vm=g('vol')/g('mc')
print('survivor, volume under X times market cap (old/new avg %, n)')
for T in(240,720):
  for st in(.1,.2,.35):
    print(T//60,'h stop',st,[(tp,x,'%+.0f/%+.0f n%d'%(100*np.nanmean(np.clip(o[S&(vm<x)&(E<=cut),0,EX.index((T,st,'tp',tp))],-1,3)),100*np.nanmean(np.clip(o[S&(vm<x)&(E>cut),0,EX.index((T,st,'tp',tp))],-1,3)),(S&(vm<x)).sum())) for tp in(1.35,1.6,2.) for x in(.7,1,1.5)])
try:
    from sklearn.ensemble import HistGradientBoostingRegressor as H
except ImportError: print('no sklearn');H=None
ks=[k for k in R[0]['f'] if k not in('src','fam','hour')];X=np.column_stack([g(k) for k in ks]+[vm,g('liq')/g('mc'),g('buys')/g('sells'),[r['f']['fam']=='exact' for r in R]])
if H:
  for L in('main','surv'):
    ix=np.nonzero(lane==L)[0]
    for e in((5,.2,'trail',.2),(10,.2,'tp',1.35),(10,.2,'tp',2.),(30,.2,'tp',1.6),(60,.2,'tp',1.35)):
        y=np.clip(o[:,0,EX.index(e)],-1,3);r=[]
        for a,b in((.4,.6),(.6,.8),(.8,1.)):
            tr=ix[:int(a*len(ix))];te=ix[int(a*len(ix)):int(b*len(ix))];tr=tr[np.isfinite(y[tr])];te=te[np.isfinite(y[te])]
            p=np.mean([H(max_depth=3,learning_rate=.05,max_iter=80,min_samples_leaf=20,l2_regularization=5,random_state=s,max_features=.5).fit(X[tr],y[tr]).predict(X[te]) for s in range(5)],0)
            q=np.quantile(p,.8);r.append('all %+.1f top20%% %+.1f (n%d)'%(y[te].mean()*100,y[te][p>=q].mean()*100,(p>=q).sum()))
        print(L,e,r)
