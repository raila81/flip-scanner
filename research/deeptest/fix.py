import sys;sys.argv=['x','0'];import dl,pickle,urllib.parse
R=pickle.load(open('setA.pkl','rb'));q=urllib.parse.quote
for (k,b),v in list((k,v) for k,v in R.items() if k!='pf'):
    if v is None:
        s=q(b+'USDT');g=dl.get
        dl.get=lambda u,g=g:g(u if u.isascii() else q(u,safe=':/?&=%'))
        R[(k,b)]=dl.kl(b) if k=='s' else dl.kl(b,'fut',b+'USDT') if k=='p' else dl.fu(b+'USDT');dl.get=g;print(k,b,len(R[(k,b)]))
pickle.dump(R,open('setA.pkl','wb'));pickle.dump({c:dl.kl(c) for c in('SOL','BTC')},open('ref.pkl','wb'))
