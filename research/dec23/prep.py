import json,glob,os,pickle,collections,re,sys
from multiprocessing import Pool
import numpy as np
sys.path.insert(0,'/Users/rainerlang/Crypto/flip-scanner/scanner')
import playbooks as PB
B='/Users/rainerlang/Crypto/backups/'
def ld(a):
    tok,fl=a;pts=set();sp=[];sol=None
    for f in fl:
        try:d=json.load(open(f))
        except Exception:continue
        p=[(t,x,s) for t,x,s in d.get('path') or [] if x and s is not None]
        if not p:continue
        sp.append((p[0][0],p[-1][0]));pts.update(p);sol=sol or d.get('solUsd')
    if not pts:return None
    sp.sort();cov=[]
    for a,b in sp:
        if cov and a<=cov[-1][1]+120:cov[-1][1]=max(cov[-1][1],b)
        else:cov.append([a,b])
    return tok,np.array(sorted(pts),dtype=float),cov,sol
if __name__=='__main__':
    books=json.load(open(B+'vps-dec23/books.json'))['trades'];track=json.load(open(B+'vps-dec23/track.json'))
    fl=collections.defaultdict(list)
    for f in glob.glob(B+'feed-dec23/feed/*_*.json'):fl[os.path.basename(f)[:-5].rsplit('_',1)[1]].append(f)
    P={}
    with Pool(8) as p:
        for r in p.imap_unordered(ld,fl.items(),chunksize=20):
            if r:P[r[0]]=r[1:]
    first={}
    for x in books.values():
        if x['book'].endswith('_chain') or x.get('mirror') or not x.get('entryT') or x['source'] in('curve','meta') or x['logged']<'2026-10-22T18:30':continue
        k=(x['token'],'surv' if x['source']=='survivors' else 'big' if x['source']=='big' else 'main')
        if k[0] in P and (k not in first or x['entryT']<first[k]['entryT']) and x.get('candle') is not None and x['book'] not in('entry_limit','freshdip'):first[k]=x
    out=[]
    for (tok,lane),x in first.items():
        path,cov,sol=P[tok];E=x['entryT']
        if not any(a-5<=E+2<=b for a,b in cov):continue
        tr=(track.get(tok) or {}).get('features') or {};ft=x['features'];d=ft.get('drain') or {}
        ch=tr.get('chart') or {}
        f=dict(liq=x['liq0'],mc=x['mc0'],chg1=ft.get('chg1'),run2=ft.get('runup2h'),fh=ft.get('fromHighAll'),buyers=ft.get('buyers24'),d1=d.get('d1'),d5=d.get('d5'),d10=d.get('d10'),
          age=tr.get('age_h') or ft.get('firstSeenAgeH'),holders=tr.get('holders'),chg6=tr.get('chg6'),chg24=tr.get('chg24'),vol=tr.get('vol24'),tpb=tr.get('tradesPerBuyer'),
          bigSell=tr.get('bigSellUsd'),bigBuy=tr.get('bigBuyUsd'),hasX=tr.get('hasX'),hasWeb=tr.get('hasWeb'),warns=ft.get('warns'),plan=ft.get('planOk'),src=x['source'],
          fam=PB.famous_kind({'name':x['name'],'symbol':x['symbol']}) or 'none',buys=tr.get('buys24'),sells=tr.get('sells24'),hour=int(E//3600%24))
        out.append(dict(tok=tok,lane=lane,sym=x['symbol'],E=E,path=path,cov=cov,sol=sol or 150,f=f,paper=x['entry']))
    out.sort(key=lambda r:r['E']);pickle.dump(out,open('sig.pkl','wb'))
    import datetime as dt
    print(len(P),'coins',len(out),'signals',collections.Counter(r['lane'] for r in out),collections.Counter(r['f']['src'] for r in out))
    print('months',collections.Counter(dt.datetime.fromtimestamp(r['E'],dt.timezone.utc).strftime('%Y-%V') for r in out))
    for h in(.17,.5,1,2,4,12,24,48):print(h,'h covered',np.mean([any(a-5<=r['E']+2 and r['E']+h*3600<=b for a,b in r['cov']) for r in out]).round(2),end='; ')
    print({k:round(np.mean([r['f'][k] is not None for r in out]),2) for k in out[0]['f']})
