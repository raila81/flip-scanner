from s1 import *;sys.argv=["x","0"];import dl
from concurrent.futures import ThreadPoolExecutor
def main():
    pf=R['pf'];ev=[e for e in signals(P,6,-.25) if e[0]>=ts(2020)];h=[e for e in ev if pf.get(e[1])]
    day=lambda t:dt.datetime.fromtimestamp(t/1000,dt.timezone.utc).strftime('%Y-%m-%d')
    need=sorted({(pf[c],day(t+d)) for t,c,i in h for d in(-DAY-6e5,-6e5)});print(len(ev),'crash signals',len(h),'with futures',len(need),'files',flush=True)
    def j(k):
        try:rows=dl.get(f'{dl.B}/data/futures/um/daily/metrics/{k[0]}/{k[0]}-metrics-{k[1]}.zip')
        except Exception:return k,None
        if not rows:return k,None
        z=dl.zipfile.ZipFile(dl.io.BytesIO(rows));o={}
        for l in z.read(z.namelist()[0]).decode().split('\n')[1:]:
            q=l.split(',')
            if len(q)>3 and q[2]:
                s=q[0].strip('"');u=dt.datetime.fromisoformat(s).replace(tzinfo=dt.timezone.utc).timestamp()*1000;o[u]=float(q[2])
        return k,o
    with ThreadPoolExecutor(40) as p:M=dict(p.map(j,need))
    pickle.dump(M,open('oi.pkl','wb'))
    def at(s,t):
        o=M.get((s,day(t-6e5)))
        if not o:return None
        k=[u for u in o if t-36e5<=u<=t];return o[max(k)] if k and o[max(k)]>0 else None
    ch={}
    for t,c,i in h:
        a,b=at(pf[c],t-DAY),at(pf[c],t)
        if a and b:ch[(t,c)]=b/a-1
    v=np.array(list(ch.values()));print('open interest known for',len(ch),'median change %.0f%%'%(100*np.median(v)))
    X=(.25,.2,3);res={f:port(P,[e for e in h if ch.get((e[0],e[1]),9)<=-f],*X) for f in(.05,.1,.15,.25)}
    o=res[.15];report('2 forced-selling crash',o,*X)
    u=port(P,[e for e in h if ch.get((e[0],e[1]),-9)>-.15],*X);print('   crashes WITHOUT the 15%% fall: %d trades %+.2f%%'%(len(u),100*np.mean([z[1] for z in u])))
    for f,q in res.items():print('   fall',f,len(q),'%+.2f%%'%(100*np.mean([z[1] for z in q])))
    w,p=walk(res);print('walk-forward',len(w),'%+.2f%%'%(100*np.mean([z[1] for z in w])),p)
if __name__=='__main__':main()
