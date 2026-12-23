import pickle,sys,random,itertools,hashlib,datetime as dt,numpy as np
from core import *
from multiprocessing import Pool
S='AB'[int(sys.argv[1])] if len(sys.argv)>1 and sys.argv[1] in '01' else 'A'
N=8740+66;VS=pickle.load(open('varsr.pkl','rb'));M=lambda z:100*np.mean([y[1] for y in z]) if len(z) else float('nan')
hh=lambda c,t:hashlib.md5(f'{c}{int(t)}'.encode()).hexdigest()
END=ts(2026,11)
def raw():
    R={}
    for f in ('../deep/set%s.pkl'%S,'fut%s.pkl'%S)+(('futA.pkl',) if S=='B' else ()):
        for k,v in pickle.load(open(f,'rb')).items():
            if k!='pf' and v and (f!='futA.pkl' or S=='A' or k[1]=='BTC'):R[k]=v
    return R
def dsr2(o,days,var=None):
    g=blocks(o,days);return dsr(o,N,1/(len(g)-1) if var is None else var,days)
def walk(res,days):
    out=[];pick=[]
    for y in range(2020,2027):
        for m in(1,7):
            lo=ts(y,m);hi=ts(y+(m==7),1 if m==7 else 7);tv={k:tstat([z for z in v if z[4]<lo],days) for k,v in res.items()};b=max(tv,key=tv.get)
            if tv[b]<=-9:continue
            w=[z for z in res[b] if lo<=z[0]<hi];out+=w;pick.append((f'{y}H{1+(m==7)}',b,len(w),round(M(w),1)))
    return out,pick
def report(n,o,days,cmp,res):
    o=[z for z in o if z[0]>=ts(2020)];r=np.array([z[1] for z in o]);k=len(blocks(o,days));s,s0,d,p=dsr2(o,days);old=dsr2(o,days,VS)
    print(f'== {n}: {len(o)} trades, {k} events, {len({z[2] for z in o})} coins, avg {100*r.mean():+.2f}%, median {100*np.median(r):+.2f}%, won {100*(r>0).mean():.0f}%, luck {100*luck(o,days):.1f}%, days held {np.median([(z[4]-z[0])/DAY for z in o]):.0f}, worst {np.round(np.sort(r)[:4]*100)}')
    lo=[z for z in o if z[0]<ts(2024)];hi=[z for z in o if z[0]>=ts(2024)];print(f'   2020-23 {M(lo):+.2f}% ({len(lo)}) 2024-26 {M(hi):+.2f}% ({len(hi)}) | Sharpe/event {s:.2f} bar {s0:.2f} deflated {d:.3f} | old bar {old[1]:.2f} deflated {old[2]:.3f}')
    for q,c in cmp.items():print(f'   minus {q}: {len(c)} trades {M(c):+.2f}% luck {100*luck(c,days):.1f}%')
    y={}
    for z in o:y.setdefault(dt.datetime.fromtimestamp(z[0]/1000,dt.timezone.utc).year,[]).append(z[1])
    print('   by year',{a:f'{100*np.mean(v):+.1f} ({len(v)})' for a,v in sorted(y.items())})
    w,pk=walk(res,days);print(f'   walk-forward {len(w)} trades {M(w):+.2f}% luck {100*luck(w,days) if len(w)>20 else -1:.1f}%',[(a,b,c,float(e)) for a,b,c,e in pk])
    print('   settings green',sum(M(v)>0 for v in res.values() if v),'of',len(res),{str(a):f'{M(v):+.1f} ({len(v)})' for a,v in res.items()})
    g=blocks(o,days);sd=(g[:,0]/g[:,1]).std();print(f'   events needed for a true +1% / +2% a trade: {(2.49*sd/.01)**2:.0f} / {(2.49*sd/.02)**2:.0f}')
