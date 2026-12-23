import pickle,re,sys
src=open('chk.py').read();sl=src[src.index('def slow'):src.index("for n,o,h,st in")]
from pair import *
R=pickle.load(open('futU.pkl','rb'));A=pickle.load(open('futA.pkl','rb'));bk={x[0]:x for x in A[('p','BTC')]};bfu=A[('f','BTC')];exec(sl)
E=pickle.load(open('events.pkl','rb'));o,_=pickle.load(open('r2B.pkl','rb'));d=[]
for z in random.Random(5).sample(o,30):
    end=[(e[0]+7)*DAY for e in E if e[1]==z[2] and e[2]>=.05 and 0<=z[0]-(e[0]-14)*DAY<DAY][0];d.append((abs(slow(z[2],z[0],end,.6)-z[1])*100,z[2]))
print('30 trades, biggest difference in points',[(round(float(a),3),b) for a,b in sorted(d)[-3:]]);print('stopped out or worse than -20%:',sum(z[1]<-.2 for z in o),'of',len(o))
