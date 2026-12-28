import json,urllib.parse,collections
from fetch_game_deals import get,steam_items,steam_search,chunks
print('## start')
x=steam_items([1034140,1126320,955560,611790]); print({k:(v['ja'],v['adult'],v.get('p')) for k,v in x.items()})
c=collections.Counter(); one=[]
for p in chunks(json.load(open('ad.json')),50):
    q={'ids':[{'appid':a} for a in p],'context':{'language':'japanese','country_code':'JP'},'data_request':{'include_ratings':True}}
    for y in get('https://api.steampowered.com/IStoreBrowseService/GetItems/v1/?'+urllib.parse.urlencode({'input_json':json.dumps(q)}),.7)['response']['store_items']:
        d=y.get('content_descriptorids') or []; c.update(d or ['none']); 
        if 1 in d and 2 not in d: one.append(y.get('name'))
print(c,len(one),one[::6])
s=steam_search({'filter':'topsellers'},300); print(len(s),[a for a,v in steam_items(s).items() if v['adult']])
