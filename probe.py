import urllib.request,urllib.parse,json,time
UA='0021ohfuchi-game-deals/1.0 (+https://0021ohfuchi.github.io/game-deals/)'
def g(u): return json.loads(urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':UA}),timeout=60).read())
print('## start')
B={'limit':100,'countryCode':'JP','currencyCode':'JPY','locale':'en-US','productType':'in:game,pack','order':'desc:trending'}
for x in ({'page':1},{'page':100},{'page':101},{'page':1,'price':'discounted:eq:true'},{'page':1,'discounted':'eq:true'}):
    try:
        d=g('https://catalog.gog.com/v1/catalog?'+urllib.parse.urlencode({**B,**x})); print(x,{k:v for k,v in d.items() if k not in('products','filters')},len(d['products']),[p['title'] for p in d['products']][:4])
    except Exception as e: print(x,repr(e),getattr(e,'read',lambda:b'')()[:300])
d=g('https://catalog.gog.com/v1/catalog?'+urllib.parse.urlencode({**B,'page':1})); print(json.dumps(d['products'][0])[:3000])
try: print('ROB',urllib.request.urlopen('https://catalog.gog.com/robots.txt').read()[:300])
except Exception as e: print('ROB',e)
t=time.time(); sa=None; n=0
for i in range(4):
    p={**B,'order':'desc:trending'}; 
    if sa: p['searchAfter']=sa
    d=g('https://catalog.gog.com/v1/catalog?'+urllib.parse.urlencode(p)); sa=d.get('searchAfter') or (d['products'][-1].get('searchAfter')); print(i,sa,d['products'][0]['title'])
e=g('https://store-site-backend-static.ak.epicgames.com/freeGamesPromotions?locale=ja&country=JP&allowCountries=JP')
for x in e['data']['Catalog']['searchStore']['elements']: print('EPIC',x['title'],x['namespace'],x['id'],x.get('offerType'),(x.get('price') or {}).get('totalPrice',{}).get('discountPrice'))
