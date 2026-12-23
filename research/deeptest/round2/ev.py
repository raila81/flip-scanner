import json,glob,collections,hashlib,re,datetime as dt,bisect,pickle,sys
sys.argv=['x','0'];import dl
S=json.load(open('../deep/syms.json'));CG={c['id']:c['symbol'].upper() for c in json.load(open('cg.json'))}
F=collections.defaultdict(list)
for x in S['fund']:
    if x.endswith('USDT'):F[re.sub(r'^1(0{3,6}|M)(?=[A-Z])','',x[:-4])].append(x)
ALIAS={'MATIC':'POL','FTM':'S'}
side=lambda b:int(hashlib.md5((b+'USDT').encode()).hexdigest(),16)%2
def usable(b):return b not in dl.OLD and b not in dl.STABLE and not b.startswith('USD')
if __name__=='__main__':
    O=[];no=[]
    for f in sorted(glob.glob('unl/*.json')):
        j=json.load(open(f));b=CG.get(j.get('gecko_id'))
        if not b or b not in F:no.append((f[4:-5],b));continue
        nc=set(j['categories'].get('noncirculating') or []);tot=collections.Counter()
        for s in j['documentedData']['data']:
            if s['label'] in nc:continue
            for r in s['data']:tot[r['timestamp']//86400]+=r['unlocked'] or 0
        ds=sorted(tot);day=collections.Counter();ins=collections.Counter()
        for e in j['metadata'].get('events') or []:
            if e['unlockType']!='cliff' or e['category']=='noncirculating' or e.get('kind')!='scheduled':continue
            d=int(e['timestamp'])//86400;n=sum(e['noOfTokens']);day[d]+=n
            if e['category'] in('insiders','privateSale'):ins[d]+=n
        for d,n in ins.items():
            i=bisect.bisect_left(ds,d-1)
            c=tot[ds[i]] if i<len(ds) and i>0 else 0
            if c>0:O.append((d,b,n/c,day[d]/c,f[4:-5]))
    O.sort();pickle.dump(O,open('events.pkl','wb'))
    lim=lambda d:dt.datetime(2020,1,1).timestamp()/86400<=d<dt.datetime(2026,11,1).timestamp()/86400
    print('projects matched',len({o[4] for o in O}),'not matched',len(no),no[:12])
    for th in(.005,.01,.02,.03,.05,.1):
        for s in(0,1):
            u=[o for o in O if o[2]>=th and lim(o[0]) and usable(o[1]) and side(o[1])==s];print(th,'AB'[s],len(u),'events',len({o[1] for o in u}),'coins',end=' | ')
        print(collections.Counter(dt.datetime.utcfromtimestamp(o[0]*86400).year for o in O if o[2]>=th and lim(o[0]) and usable(o[1]) and side(o[1])==0))
    # new futures coins
    b=[x for x in F if usable(x)];print('futures coins usable: A',sum(side(x)==0 for x in b),'B',sum(side(x)==1 for x in b))
