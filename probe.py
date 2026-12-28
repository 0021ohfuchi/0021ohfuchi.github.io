import re,json,html,urllib.request,urllib.error,urllib.parse
from fetch_game_deals import get, UA, steam_search, steam_items
print('## start')
def t(name,fn):
    try: print('==',name,fn())
    except urllib.error.HTTPError as e: print('==',name,'HTTP',e.code,dict(e.headers).get('Server'),e.read()[:200])
    except Exception as e: print('==',name,repr(e)[:300])
def gq():
    q='query s($country:String!,$count:Int,$start:Int){Catalog{searchStore(country:$country,locale:"ja",count:$count,start:$start,category:"games/edition/base",sortBy:"releaseDate",sortDir:"DESC"){paging{total} elements{title id namespace price(country:$country){totalPrice{discountPrice originalPrice currencyCode}}}}}}'
    r=urllib.request.Request('https://graphql.epicgames.com/graphql',json.dumps({'query':q,'variables':{'country':'JP','count':3,'start':0}}).encode(),{'User-Agent':UA,'Content-Type':'application/json'}); return urllib.request.urlopen(r,timeout=40).read().decode()[:1200]
t('epic graphql',gq)
def cs():
    lo=50
    for p in (75,100,125,150,200):
        d=get(f'https://www.cheapshark.com/api/1.0/deals?storeID=25&pageSize=60&pageNumber={p}',1.5); print('page',p,len(d),d[0] if d else '')
t('cs',cs)
t('cs titles',lambda:[x['title'] for p in (3,12,40) for x in get(f'https://www.cheapshark.com/api/1.0/deals?storeID=25&pageSize=60&pageNumber={p}',1.5)][::4])
t('cs reviews',lambda:[(x['title'],x['steamAppID'],x['releaseDate'],x['normalPrice']) for x in get('https://www.cheapshark.com/api/1.0/deals?storeID=25&pageSize=20&sortBy=Reviews',1.5)])
for u in ('games/free?format=json&page=1','games/top-sellers?format=json&page=60','games/store?format=json&page=3','games/on-sale?format=json&page=1'):
    def f():
        d=get('https://itch.io/'+u,1); c=d['content']; return d['num_items'],re.findall(r'class="title game_link"[^>]*>([^<]*)',c)[:12],re.findall(r'<div class="price_tag.*?</div></div>',c)[:3],re.findall(r'class="game_genre">([^<]*)',c)[:6]
    t(u,f)
def sf():
    i=steam_search({'filter':'topsellers','maxprice':'free'},100); x=steam_items(i[:50]); return len(i),[(v['ja'],v['type'],v.get('p'),v.get('n')) for v in x.values()][:25]
t('steam free',sf)
def raw():
    q={'ids':[{'appid':730},{'appid':570}],'context':{'language':'japanese','country_code':'JP'},'data_request':{'include_basic_info':True}}
    return [{k:v for k,v in x.items() if k in('name','is_free','type','is_free_temporarily','best_purchase_option')} for x in get('https://api.steampowered.com/IStoreBrowseService/GetItems/v1/?'+urllib.parse.urlencode({'input_json':json.dumps(q)}))['response']['store_items']]
t('steam raw',raw)
L={i[0]:i for i in json.load(open('ps.json'))}
for c in json.load(open('hi.json'))[:36]:
    def f():
        h=get(f'https://store.playstation.com/ja-jp/concept/{c}',1,text=True); o={}
        for n,k,v in re.findall(r'data-qa="mfeUpsell#productEdition(\d+)#(editionName|ctaWithPrice#offer\d+#(?:finalPrice|originalPrice|discountInfo|serviceBranding|[a-zA-Z]+))"[^>]*>(?:<[^>]+>)*([^<]{0,40})',h): o.setdefault(n,[]).append((k.split('#',1)[-1].replace('ctaWithPrice#',''),v))
        return L[c][1:4],list(o.values())
    t(str(c),f)
