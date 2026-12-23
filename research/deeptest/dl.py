import json,re,io,sys,zipfile,hashlib,pickle,urllib.request,time,threading,http.client
from concurrent.futures import ThreadPoolExecutor
B='https://s3-ap-northeast-1.amazonaws.com/data.binance.vision'
SET=int(sys.argv[1]) # 0=A 1=B
S=json.load(open('syms.json'))
OLD=set("SOL BONK WIF BOME JUP JTO PYTH RAY ORCA PENGU TRUMP PNUT ACT PUMP POPCAT FARTCOIN MOODENG GOAT AI16Z CHILLGUY GRIFFAIN MELANIA MEW MYRO SLERF ZEREBRO ARC SWARMS VINE KMNO DRIFT TNSR W IO RENDER HNT GRASS LAYER SONIC ME FIDA AIXBT PIPPIN USELESS MET ZBT CLOUD BAN FWOG LUCE GIGA PONKE AVA HIPPO TURBO WEN SAMO MOTHER".split())
STABLE=set("USDC BUSD TUSD USDP PAX USDS USDSB SUSD DAI FDUSD UST USTC USD1 USDE BFUSD XUSD RLUSD AEUR EUR EURI GBP AUD TRY BRL RUB UAH NGN ZAR IDRT BIDR BVND BKRW VAI PAXG XAUT XAU U".split())
def ok(b):
    if b in OLD or b in STABLE or b.startswith('USD'):return 0
    if re.search(r'(UP|DOWN|BULL|BEAR)$',b) and b not in('JUP','SYRUP','UP') :return 0
    return int(hashlib.md5((b+'USDT').encode()).hexdigest(),16)%2==SET
def get(u):
    for k in range(5):
        try:return urllib.request.urlopen(u,timeout=30).read()
        except urllib.error.HTTPError as e:
            if e.code==404:return None
        except Exception:pass
        time.sleep(1+k)
    raise IOError(u)
def keys(p):
    m='';o=[]
    while True:
        x=get(f'{B}?prefix={p}&marker={m}').decode();k=re.findall(r'<Key>([^<]+)</Key>',x);o+=[i for i in k if i.endswith('.zip')]
        if '<IsTruncated>true' not in x:return o
        m=k[-1]
def rows(k):
    d=get(f'{B}/{k}')
    if not d:return []
    z=zipfile.ZipFile(io.BytesIO(d));return [l.split(',') for l in z.read(z.namelist()[0]).decode().split('\n') if l and l[0].isdigit()]
def ms(t):
    t=int(t);return t//1000 if t>1e14 else t
def kl(b,kind='spot',sym=None):
    s=sym or b+'USDT';p=('data/spot' if kind=='spot' else 'data/futures/um')+f'/monthly/klines/{s}/4h/'
    o={}
    for k in keys(p):
        for r in rows(k):o[ms(r[0])]=(ms(r[0]),*map(float,r[1:6]),float(r[7]))
    return [o[t] for t in sorted(o)]
def fu(b):
    o={}
    for k in keys(f'data/futures/um/monthly/fundingRate/{b}/'):
        for r in rows(k):o[ms(r[0])]=(ms(r[0]),float(r[1]),float(r[2]))
    return [o[t] for t in sorted(o)]
if __name__=='__main__':
    bs=[s[:-4] for s in S['spot'] if ok(s[:-4])];F=set(S['fund'])
    pf={b:(b+'USDT' if b+'USDT' in F else '1000'+b+'USDT' if '1000'+b+'USDT' in F else None) for b in bs}
    print(len(bs),'coins',sum(v is not None for v in pf.values()),'with futures',flush=True)
    def j(a):
        k,b=a
        try:return a,(kl(b) if k=='s' else fu(pf[b]) if k=='f' else kl(b,'fut',pf[b]))
        except Exception as e:print('FAIL',a,e,flush=True);return a,None
    J=[('s',b) for b in bs]+[(k,b) for b in bs if pf[b] for k in 'fp'];R={};t=time.time()
    with ThreadPoolExecutor(48) as p:
        for n,(a,v) in enumerate(p.map(j,J)):
            R[a]=v
            if n%100==0:print(n,len(J),round(time.time()-t),flush=True)
    R['pf']=pf;pickle.dump(R,open('setAB'[:3]+'AB'[SET]+'.pkl','wb'));print('done',round(time.time()-t),'fails',sum(v is None for v in R.values()))
