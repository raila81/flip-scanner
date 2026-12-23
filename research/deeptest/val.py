from s1 import *
D=pickle.load(open('../lab/maj.pkl','rb'));D={k:v[12:] for k,v in D.items() if k not in('AVA','HNT')};Q={c:q for c,v in D.items() if (q:=prep(v))}
for n,(h,x,*e) in FR.items():
    o=port(Q,signals(Q,h,x),*e);a=[z[1] for z in o if z[0]<ts(2026)];b=[z[1] for z in o if z[0]>=ts(2026)];print('ENGINE on Dec 23 Solana coins',n,len(a),len(b),'%+.1f %+.1f'%(100*np.mean(a),100*np.mean(b)))
for n,(h,x,*e) in FR.items():
    ev=[z for z in signals(P,h,x) if z[0]>=ts(2020)];o=port(P,ev,*e);u=port(P,ev,*e,mx=10**6)
    print(n,'2020+:',len(o),'%+.2f%%'%(100*np.mean([z[1] for z in o])),'| no 10-trade limit',len(u),'%+.2f%%'%(100*np.mean([z[1] for z in u])),'| forced close (removed/gap)',sum(z[4]-P[z[2]]['t'][-1]>0 for z in o),'| zero cost %+.2f%%'%(100*np.mean([z[1]+.01 for z in o])))
