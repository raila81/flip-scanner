import pickle,sys,re
from core import *
REAL={'ARB','BB','CKB','MOB','PHB','TRB','BNB','SHIB','DGB','YB','AMB','VIB'}
def load(f):
    R=pickle.load(open(f,'rb'));P={};n=0
    for (k,b),v in [(k,v) for k,v in R.items() if k!='pf']:
        if k!='s' or not v:continue
        if (b.endswith('B') and b not in REAL) or b in('RWUSD','KGST','BETH','BNSOL'):n+=1;continue
        p=prep(v)
        if p:P[b]=p
    return R,P
