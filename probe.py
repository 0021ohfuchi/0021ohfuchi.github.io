import urllib.request,re,json,time
UA='0021ohfuchi-game-deals/1.0 (+https://0021ohfuchi.github.io/game-deals/)'
def g(u):
    r=urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':UA}),timeout=60); return r.read().decode('utf-8','replace')
print('## start')
D=json.JSONDecoder()
def prods(u):
    h=g(u); i=h.find('"resultProducts":'); return D.raw_decode(h[i+17:].replace('undefined','null'))[0],h
P,h=prods('https://store-jp.nintendo.com/list/software/?srule=most-popular&page=1'); print(len(P)); print(json.dumps(P[5],ensure_ascii=False)[:3500])
print('TOTAL',re.findall(r'"total":(\d+)',h)[:5])
for n in (1,2,3,30,300,1000):
    t=time.time(); P,_=prods(f'https://store-jp.nintendo.com/list/software/?srule=new-arrival&page={n}'); print(n,round(time.time()-t,1),len(P),[(p['id'],p['name'][:14],[v for k,v in p.items() if 'elease' in k]) for p in P][:20:4])
for u in [x[0] for x in json.load(open('game-deals/catalog-ps.json'))['items'][:3]]:
    h=g(f'https://store.playstation.com/ja-jp/concept/{u}'); print(u,re.findall(r'"releaseDate":"([^"]+)"',h)[:3],re.findall(r'"averageRating":([\d.]+),"totalRatingsCount":(\d+)',h)[:2])
