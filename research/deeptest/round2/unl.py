import json,urllib.request,concurrent.futures as F,collections,sys
B='https://defillama-datasets.llama.fi/'
L=json.load(urllib.request.urlopen(B+'emissionsProtocolsList'))
def g(s):
    for k in range(3):
        try:
            d=urllib.request.urlopen(B+'emissions/'+urllib.request.quote(s),timeout=40).read();open('unl/'+s.replace('/','_')+'.json','wb').write(d);return s,len(d)
        except Exception as e:err=str(e)
    return s,err
with F.ThreadPoolExecutor(12) as p:r=list(p.map(g,L))
print(len(L),'slugs, failed',[x for x in r if isinstance(x[1],str)][:10])
