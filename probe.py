import re,json,urllib.parse,collections
from fetch_game_deals import get,xbox_browse
print('## start')
def t(n,f):
    try: f()
    except Exception as e: print('ERR',n,repr(e)[:300])
def gog():
    B='https://catalog.gog.com/v1/catalog?'
    f=get(B+urllib.parse.urlencode({'limit':1,'countryCode':'JP','currencyCode':'JPY','locale':'en-US'}),1)
    print('GOGkeys',list(f),list(f['filters'])); T=f['filters'].get('tags') or []
    print([ (x['name'],x['slug']) for x in T if re.search('sex|nud|nsfw|hent|erot|adult|mature|ero',x['name'],re.I)])
    for q in ('Succubus Prison','The Witcher 3','HENTAI PRISON','Cyberpunk 2077'):
        for x in get(B+urllib.parse.urlencode({'limit':2,'query':'like:'+q,'countryCode':'JP','currencyCode':'JPY','locale':'en-US'}),1)['products'][:2]: print(x['title'],[g['name'] for g in x.get('tags') or []],x.get('ratings'))
t('gog',gog)
def ns():
    D=json.JSONDecoder()
    for q in ('Hentai','限界凸'):
        h=get('https://store-jp.nintendo.com/search/?q='+urllib.parse.quote(q),1,text=True); print(q,len(h),'resultProducts' in h)
        if '"resultProducts":' in h:
            P=D.raw_decode(re.sub(r':undefined(?=[,}])',':null',h[h.index('"resultProducts":')+17:]))[0]
            for p in P[:2]: print(json.dumps(p,ensure_ascii=False)[:1800])
            i=P[0]['id']; x=get('https://store-jp.nintendo.com/item/software/D'+i,1,text=True)
            print(P[0]['name'],[x[max(0,m.start()-100):m.end()+160] for m in re.finditer('セクシャル|CERO|IARC|contentDescriptor|ratingName|"rating',x)][:6])
t('ns',ns)
def ps():
    for q in ('Hentai','Waifu'):
        h=get('https://store.playstation.com/ja-jp/search/'+q,1,text=True); c=re.findall(r'/ja-jp/(?:concept|product)/[\w-]+',h)[:2]; print(q,c)
        for u in c[:1]:
            x=get('https://store.playstation.com'+u,1,text=True); print([x[m.start():m.end()+500] for m in re.finditer(r'"contentRating"',x)][:2])
t('ps',ps)
def xb():
    R=xbox_browse('https://www.xbox.com/ja-JP/games/browse',3,3); x=R[0]; print(list(x)); print(json.dumps(x.get('contentRating'),ensure_ascii=False)[:900])
    print(collections.Counter(d for y in R for d in ((y.get('contentRating') or {}).get('descriptors') or []) if isinstance(d,str)))
t('xb',xb)
