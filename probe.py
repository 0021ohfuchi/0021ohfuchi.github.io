import json,urllib.parse
from fetch_game_deals import get
print('## start')
ids=[1034140,1109140,1091500,292030,2524850,1172470]
ids+=[i for i in json.load(open('ad.json'))]
for c in ('JP','US'):
    q={'ids':[{'appid':a} for a in ids],'context':{'language':'japanese','country_code':c},'data_request':{'include_basic_info':True,'include_tag_count':20,'include_ratings':True,'include_all_purchase_options':False}}
    for x in get('https://api.steampowered.com/IStoreBrowseService/GetItems/v1/?'+urllib.parse.urlencode({'input_json':json.dumps(q)}),1)['response']['store_items']:
        print(c,x.get('appid') or x.get('id'),x.get('success'),x.get('visible'),x.get('unvailable_for_country_restriction'),x.get('name'),{k:v for k,v in x.items() if 'descr' in k or 'rating' in k or 'adult' in k},x.get('tagids'))
