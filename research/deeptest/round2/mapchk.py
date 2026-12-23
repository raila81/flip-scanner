# name check only: is the Binance ticker the same coin as the unlock file? Compares TODAY's price (outside the test window).
import sys;sys.argv=['x','0']
from ev import *
import urllib.request
g=lambda u:json.load(urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'research/1.0'}),timeout=30))
E=[e for e in pickle.load(open('events.pkl','rb')) if e[2]>=.05 and side(e[1])==1 and usable(e[1])]
ids={e[1]:json.load(open(f'unl/{e[4]}.json'))['gecko_id'] for e in E}
cg=g('https://api.coingecko.com/api/v3/simple/price?vs_currencies=usd&ids='+','.join(ids.values()))
bn={x['symbol']:float(x['price']) for x in g('https://fapi.binance.com/fapi/v1/ticker/price')}
for b,i in ids.items():
    s=sorted(F[b],key=len)[0];m=re.match(r'^1(0{3,6}|M)',s);k=1 if not m else (1e6 if m[1]=='M' else 10**len(m[1]))
    p=bn.get(s);c=cg.get(i,{}).get('usd');r=p/k/c if p and c else None
    if r is None or abs(r-1)>.05:print(b,s,i,p,c,r)
print(len(ids),'checked')
