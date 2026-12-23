import json,urllib.request,time,pickle
from concurrent.futures import ThreadPoolExecutor
C="SOL BONK WIF BOME JUP JTO PYTH RAY ORCA PENGU TRUMP PNUT ACT PUMP POPCAT FARTCOIN MOODENG GOAT AI16Z CHILLGUY GRIFFAIN MELANIA MEW MYRO SLERF ZEREBRO ARC SWARMS VINE KMNO DRIFT TNSR W IO RENDER HNT GRASS LAYER SONIC ME FIDA AIXBT PIPPIN USELESS MET ZBT CLOUD BAN FWOG LUCE GIGA PONKE AVA HIPPO TURBO WEN SAMO MOTHER".split()
def g(u):
    for k in range(4):
        try:return json.load(urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0'}),timeout=20))
        except urllib.error.HTTPError as e:
            if e.code==400:return None
            time.sleep(3*(k+1))
        except Exception:time.sleep(2)
def one(c):
    best=None
    for base,syms in(('https://api.binance.com/api/v3/klines',[c+'USDT']),('https://fapi.binance.com/fapi/v1/klines',[c+'USDT','1000'+c+'USDT'])):
        for s in syms:
            st=1704067200000;out=[]
            while True:
                d=g(f'{base}?symbol={s}&interval=4h&limit=1000&startTime={st}')
                if not d:break
                out+=[[int(x[0]),*map(float,x[1:6]),float(x[7])] for x in d]
                if len(d)<1000:break
                st=d[-1][0]+1
            if out and(best is None or len(out)>len(best)):best=out
    return c,best
with ThreadPoolExecutor(6) as p:r={c:v for c,v in p.map(one,C) if v}
pickle.dump(r,open('maj.pkl','wb'))
import datetime as dt
f=lambda t:dt.datetime.fromtimestamp(t/1000,dt.timezone.utc).strftime('%y-%m-%d')
print(len(r),{c:(f(v[0][0]),f(v[-1][0]),round(v[-1][4]/v[0][1],2)) for c,v in r.items()});print('missing',[c for c in C if c not in r])
