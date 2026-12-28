import time,urllib.request,urllib.error,json,urllib.parse
from fetch_game_deals import UA
print('## start')
def q(u):
    try:
        r=urllib.request.urlopen(urllib.request.Request('https://www.cheapshark.com/api/1.0/'+u,headers={'User-Agent':UA}),timeout=60); b=r.read(); return 200,len(b),dict(r.headers)
    except urllib.error.HTTPError as e: return e.code,e.read()[:300],dict(e.headers)
a=q('stores'); print(a[0],a[2])
pc=[i[0] for i in json.load(open('pcids.json'))]
t=time.time()
for n in range(140):
    r=q('deals?'+urllib.parse.urlencode({'steamAppID':','.join(map(str,pc[n*60%4700:n*60%4700+60])),'storeID':1,'pageSize':60}))
    if r[0]!=200: print(n,round(time.time()-t),r); break
    time.sleep(1.5)
else: print('140 ok',round(time.time()-t))
for w in (30,60,60,120,300):
    time.sleep(w); r=q('stores'); print('after',w,r[0],r[2].get('Retry-After'))
    if r[0]==200: break
