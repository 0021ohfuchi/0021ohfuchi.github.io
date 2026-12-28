import json,time,urllib.request
from fetch_game_deals import get,UA
print('## start')
S=[s for s in get('https://www.cheapshark.com/api/1.0/stores',1.5) if s['isActive']]; print([(s['storeID'],s['storeName']) for s in S])
def cnt(q):
    r=urllib.request.urlopen(urllib.request.Request('https://www.cheapshark.com/api/1.0/deals?pageSize=1&'+q,headers={'User-Agent':UA})); time.sleep(1.5); return r.headers.get('X-Total-Page-Count'),{k:v for k,v in r.headers.items() if 'imit' in k.lower()}
for s in S: print(s['storeName'],cnt('storeID='+s['storeID']),cnt('storeID='+s['storeID']+'&onSale=1')[0])
for q in ('storeID=15&lowerPrice=0&upperPrice=5','storeID=15&lowerPrice=5&upperPrice=10','storeID=15&lowerPrice=50'): print(q,cnt(q))
d=get('https://www.cheapshark.com/api/1.0/deals?storeID=15&pageSize=60&pageNumber=20&sortBy=Title&lowerPrice=0&upperPrice=5',1.5); print(len(d),[(x['title'],x['steamAppID'],x['salePrice']) for x in d][:30])
