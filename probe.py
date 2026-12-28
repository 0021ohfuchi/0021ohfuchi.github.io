import re,json,html,urllib.request,urllib.error,urllib.parse
from fetch_game_deals import get, UA
print('## start')
def t(name,fn):
    try: print('==',name,fn())
    except urllib.error.HTTPError as e: print('==',name,'HTTP',e.code,e.read()[:200])
    except Exception as e: print('==',name,repr(e)[:300])
def raw(u,n=1200): return get(u,.5,text=True)[:n]
t('eg robots',lambda:raw('https://egdata.app/robots.txt',600))
for u in ('https://api.egdata.app/','https://api.egdata.app/offers?limit=2&country=JP','https://api.egdata.app/sales?country=JP&limit=2','https://api.egdata.app/openapi','https://api.egdata.app/doc','https://api.egdata.app/search/v2/search?country=JP&limit=2'):
    t(u,lambda:raw(u,1500))
def post(u,b):
    r=urllib.request.Request(u,json.dumps(b).encode(),{'User-Agent':UA,'Content-Type':'application/json','Accept':'application/json'}); return urllib.request.urlopen(r,timeout=40).read().decode()[:1500]
t('eg search',lambda:post('https://api.egdata.app/search?country=JP',{'limit':2,'page':1,'offerType':'BASE_GAME'}))
t('eg v2',lambda:post('https://api.egdata.app/search/v2/search?country=JP',{'limit':2,'page':1,'offerType':'BASE_GAME'}))
for p in (0,1,30,49,50):
    def f():
        d=get(f'https://www.cheapshark.com/api/1.0/deals?storeID=25&pageSize=60&pageNumber={p}',1.5); return len(d),[(x['title'],x['salePrice'],x['normalPrice']) for x in d[:3]]
    t(f'cs epic {p}',f)
t('itch robots',lambda:raw('https://itch.io/robots.txt',900))
def it(u):
    d=get(u,1); c=d['content']; return d.keys(),d.get('num_items'),c[:2600]
t('itch top',lambda:it('https://itch.io/games/top-sellers?format=json&page=1'))
t('itch sale xml',lambda:raw('https://itch.io/games/on-sale.xml',2500))
t('itch html',lambda:re.findall(r'[\d,]+ results',get('https://itch.io/games/store',1,text=True))[:3])
def ps(c):
    h=get(f'https://store.playstation.com/ja-jp/concept/{c}',1,text=True)
    out=[len(h)]
    for m in re.finditer(r'"(?:basePrice|discountedPrice)":"[^"]*"',h): out.append(h[max(0,m.start()-60):m.end()+40])
    print([ (x) for x in re.findall(r'"name":"([^"]{2,60})"',h)][:40])
    print(re.findall(r'<(?:h3|label|span)[^>]*data-qa="mfeUpsell[^"]*"[^>]*>([^<]*)',h)[:40])
    print(re.findall(r'data-qa="([^"]*(?:rice|dition)[^"]*)"[^>]*>([^<]{0,60})',h)[:60])
    return out[:14]
t('ps gta',lambda:ps(10000730))
