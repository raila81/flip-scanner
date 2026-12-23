# set B: only the coins with a 5%+ unlock are downloaded; the rest of set B stays sealed
import sys;sys.argv=['x','0'];from ev import *;from concurrent.futures import ThreadPoolExecutor
E=[e for e in pickle.load(open('events.pkl','rb')) if e[2]>=.05 and side(e[1])==1 and usable(e[1]) and 18262<=e[0]-14 and e[0]-14<20758]
B=sorted({e[1] for e in E});J=[(k,b,sorted(F[b],key=len)[0]) for b in B for k in 'pf'];print(len(B),'coins',len(E),'unlocks')
def j(a):
    k,b,s=a
    for n in range(3):
        try:return (k,b),(dl.fu(s) if k=='f' else dl.kl(b,'fut',s))
        except Exception as e:x=e
    print('FAIL',a,repr(x)[:90]);return (k,b),None
with ThreadPoolExecutor(48) as p:R=dict(p.map(j,J))
pickle.dump(R,open('futU.pkl','wb'));print('empty',[k for k,v in R.items() if not v])
