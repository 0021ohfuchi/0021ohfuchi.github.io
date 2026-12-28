import json,urllib.parse,re,collections
from fetch_game_deals import get,steam_items,steam_search
print('## start')
U='https://store.steampowered.com/search/results/?'
def s(p,json_=1): return get(U+urllib.parse.urlencode({'cc':'jp','l':'japanese','json':1,'count':50,'start':0,**p}),1)
def t(n,f):
    try: print('==',n,f())
    except Exception as e: print('==',n,repr(e)[:200])
t('needy',lambda:s({'term':'needy girl overdose','category1':998})['items'])
t('needy nocat',lambda:s({'term':'needy girl overdose'})['items'])
t('item',lambda:{k:(v['ja'],v['type'],v['adult'],v.get('p'),v.get('n'),v['rv'],v['day']) for k,v in steam_items([1451940]).items()})
def raw():
    q={'ids':[{'appid':1451940}],'context':{'language':'japanese','country_code':'JP'},'data_request':{'include_ratings':True,'include_basic_info':True}}
    return get('https://api.steampowered.com/IStoreBrowseService/GetItems/v1/?'+urllib.parse.urlencode({'input_json':json.dumps(q)}),1)
t('raw',lambda:json.dumps(raw(),ensure_ascii=False)[:1500])
drop=[];tot=0;pos=None
for st in range(0,6000,50):
    I=s({'filter':'topsellers','category1':998,'start':st}).get('items') or []
    tot+=len(I)
    for n,i in enumerate(I):
        if not re.search(r'/apps/(\d+)/',i.get('logo','')): drop.append((st+n,i))
        if 'NEEDY' in i['name'].upper(): print('FOUND',st+n,i)
    if not I: break
print('total',tot,'end',st,'drop',len(drop)); print([(a,b['name'],b['logo'][-90:]) for a,b in drop][:60])
for p in ({'category1':998},{'category1':998,'sort_by':'Reviews_DESC'},{'category1':998,'filter':'topsellers'},{'category1':998,'sort_by':'_ASC','supportedlang':'japanese'}):
    def f():
        h=get(U+urllib.parse.urlencode({'cc':'jp','l':'japanese','infinite':1,'start':0,'count':50,**p}),1); return h.get('total_count'),re.findall(r'class="title">([^<]*)',h['results_html'])[:12]
    t(p,f)
