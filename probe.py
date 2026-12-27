import urllib.request,re,json,time
UA='0021ohfuchi-game-deals/1.0 (+https://0021ohfuchi.github.io/game-deals/)'
def g(u):
    r=urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':UA}),timeout=60); return r.read().decode('utf-8','replace')
print('## start')
D=json.JSONDecoder()
def prods(n):
    h=g(f'https://store-jp.nintendo.com/list/software/?srule=new-arrival&page={n}'); i=h.find('"resultProducts":'); return D.raw_decode(h[i+17:].replace('undefined','null'))[0]
h=g('https://store-jp.nintendo.com/item/software/D70010000130791')
for m in list(re.finditer(r'20[12]\d[-年./]\d{1,2}[-月./]\d{1,2}',h))[:25]: print(m[0],'|',h[max(0,m.start()-70):m.start()].replace('\n',' '))
for m in list(re.finditer('発売日|配信日|配信開始',h))[:8]: print('W',h[max(0,m.start()-60):m.end()+160].replace('\n',' '))
for n in (1,2,4,8,15,40,120,300,600,900,1100):
    p=[x for x in prods(n) if x['id'].startswith('7001')][0]; h=g('https://store-jp.nintendo.com/item/software/D'+p['id'])
    print(n,p['name'][:16],p['salePrice'],re.findall(r'"validFrom":\{"default":"([^"]+)"',h)[:1],re.findall(r'(?:発売日|配信日|配信開始日?)(?:<[^>]+>|\s|:)*([^<]{4,20})',h)[:3],p['hasPreOrder']); time.sleep(.5)
