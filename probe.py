import re,json,html
from fetch_game_deals import get
print('## start')
for c in (10000819,10009213,10003330,234363,10005673,10014471):
    h=get(f'https://store.playstation.com/ja-jp/concept/{c}',1,text=True)
    C={}
    for m in re.findall(r'<script[^>]*type="application/json"[^>]*>(.*?)</script>',h,re.S):
        try: d=json.loads(m)
        except ValueError: continue
        for k,v in (d.get('cache') or {}).items():
            if isinstance(v,dict): C.setdefault(k,{}).update(v)
    print('==',c,len(C),sorted({k.split(':')[0] for k in C}))
    for k,v in C.items():
        if k.startswith('Product:') : print('P',k,json.dumps({a:b for a,b in v.items() if a in('name','edition','topCategory','storeDisplayClassification','webctas','platforms','isAgeRestricted')},ensure_ascii=False)[:700])
        if k.startswith('GameCTA:') : print('C',k[:110],json.dumps({a:b for a,b in v.items() if a in('type','price')},ensure_ascii=False)[:800])
        if k.startswith('Concept:'): print('K',k,json.dumps({a:b for a,b in v.items() if a in('name','defaultProduct','products','selectableProducts')},ensure_ascii=False)[:500])
for u in ('games/on-sale?format=json&page=1','games/store?format=json&page=1','games/free?format=json&page=1'):
    x=get('https://itch.io/'+u,1)['content']; print('==',u,re.findall(r'<div class="game_cell_data">.*?game_platform',x,re.S)[:2]); print(re.findall(r'<div dir="auto" class="[^"]*"',x)[:2])
d=get('https://www.cheapshark.com/api/1.0/deals?storeID=25&pageSize=3&sortBy=Reviews&lowerPrice=0&upperPrice=5',1.5); print(d)
import urllib.request
for a,b in ((0,2),(2,4),(4,7),(7,10),(10,15),(15,25),(25,50)):
    r=urllib.request.urlopen(urllib.request.Request(f'https://www.cheapshark.com/api/1.0/deals?storeID=25&pageSize=1&lowerPrice={a}&upperPrice={b}',headers={'User-Agent':'0021ohfuchi-game-deals/1.0'})); print(a,b,r.headers.get('X-Total-Page-Count')); import time; time.sleep(1.5)
