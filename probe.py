import json,urllib.parse,re
from fetch_game_deals import get,steam_items
print('## start')
def t(n,f):
    try: print('==',n,str(f())[:900])
    except Exception as e: print('==',n,repr(e)[:300])
def q(st,ct,sort,extra={},data=None):
    b={'query':{'start':st,'count':ct,'sort':sort,'filters':{'released_only':True,'type_filters':{'include_games':True},**extra}},'context':{'language':'japanese','country_code':'JP'},'data_request':data or {}}
    return get('https://api.steampowered.com/IStoreQueryService/Query/v1/?'+urllib.parse.urlencode({'input_json':json.dumps(b)}),1)
def show(d):
    r=d['response']; I=r.get('store_items') or r.get('ids') or []
    return r.get('metadata'),len(I),[(x.get('appid'),x.get('name')) for x in I[:12]]
for so in (0,1,2,10,11,12): t(('sort',so),lambda:show(q(0,50,so)))
t('1000',lambda:show(q(0,1000,2)))
t('deep',lambda:show(q(20000,1000,2)))
t('full',lambda:json.dumps(q(0,1,2,data={'include_reviews':True}),ensure_ascii=False))
U='https://store.steampowered.com/search/results/?'
def s(st,p,c=50): return get(U+urllib.parse.urlencode({'query':'','category1':998,'cc':'jp','l':'japanese','json':1,'count':c,'start':st,**p}),1).get('items') or []
t('count100',lambda:len(s(0,{},100)))
for name,p in (('all',{}),('jp',{'supportedlang':'japanese'})):
    for st in (3000,8000,15000,25000,40000):
        def f():
            ids=[int(m[1]) for m in (re.search(r'/apps/(\d+)/',i['logo']) for i in s(st,p)) if m]; it=steam_items(ids)
            rv=sorted(x['rv'][1] for x in it.values()); return len(ids),sum('p' in x and x['type']==0 for x in it.values()),rv[::5],[x['ja'][:20] for x in it.values()][:5]
        t((name,st),f)
