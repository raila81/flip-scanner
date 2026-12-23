import sys,json,re,collections,pickle,time
side0=int(sys.argv[1]);sys.argv=['x','0'];from ev import F,side,usable;import dl,urllib.request
from concurrent.futures import ThreadPoolExecutor
_g=dl.get
def get(u):
    return _g(re.sub(r'[^\x00-\x7f]+',lambda m:urllib.request.quote(m[0]),u))
dl.get=get
bad={x['symbol'] for x in json.load(open('fx.json'))['symbols'] if x.get('underlyingType')!='COIN'}|{'BLUEBIRDUSDT','FOOTBALLUSDT','BTCSTUSDT_'}
have=set()
if side0==0:
    R0=pickle.load(open('../deep/setA.pkl','rb'));have={b for (k,b) in [k for k in R0 if k!='pf'] if k=='p' and R0[('p',b)]}
bs={b:v for b,v in F.items() if usable(b) and side(b)==side0 and b not in have and b.isascii()|True and not set(v)&bad}
print(len(have),'have,',len(bs),'to load;',[b for b,v in bs.items() if len(v)>1][:10],flush=True)
J=[(k,b,v) for b,vs in bs.items() for v in [sorted(vs,key=len)[0]] for k in 'fp']
if side0==0:J+=[('p','BTC','BTCUSDT'),('f','BTC','BTCUSDT')]
def j(a):
    k,b,s=a
    try:return (k,b),(dl.fu(s) if k=='f' else dl.kl(b,'fut',s))
    except Exception as e:print('FAIL',a,repr(e)[:90],flush=True);return (k,b),None
t=time.time();R={}
with ThreadPoolExecutor(48) as p:
    for n,(a,v) in enumerate(p.map(j,J)):
        R[a]=v
        if n%100==0:print(n,len(J),round(time.time()-t),flush=True)
pickle.dump(R,open('fut'+'AB'[side0]+'.pkl','wb'));print('done',round(time.time()-t),'empty',[k for k,v in R.items() if not v][:20])
