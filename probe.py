import urllib.request,re,json,time,collections
UA='0021ohfuchi-game-deals/1.0 (+https://0021ohfuchi.github.io/game-deals/)'
def g(u): return urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':UA}),timeout=60).read().decode('utf-8','replace')
print('## start')
h=g('https://store-jp.nintendo.com/item/software/D70010000004497')
i=h.find('"tagList":{'); print('NSTAG',h[i:i+2600])
i=h.find('shortDescription'); 
for m in re.finditer(r'"(c_[a-zA-Z]*(?:[Gg]enre|[Tt]ag)[a-zA-Z]*)":(.{0,300})',h): print('NSC',m[1],m[2][:300])
print('LINKTAG',re.findall(r'href="([^"]*list/tag/[^"]*)"',h)[:10])
for u in json.load(open('game-deals/catalog-ps.json'))['items'][:12]:
    try:
        x=g(f'https://store.playstation.com/ja-jp/concept/{u[0]}'); print('PSG',u[1][:30],re.findall(r'#genre-value"><span[^>]*>([^<]*)',x)); time.sleep(.7)
    except Exception as e: print('PSE',u[0],repr(e))
from playwright.sync_api import sync_playwright
U='https://www.xbox.com/ja-JP/games/browse/DynamicChannel.GameDeals'
cat=collections.Counter(); av=collections.Counter(); resp=[]
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(locale='ja-JP',viewport={'width':1280,'height':2000})
    pg.on('response',lambda r: resp.append(r) if 'browse' in r.url and 'xboxservices' in r.url else None)
    pg.goto(U,wait_until='domcontentloaded'); pg.wait_for_timeout(6000)
    st=pg.evaluate('()=>JSON.stringify(window.__PRELOADED_STATE__&&window.__PRELOADED_STATE__.core2.products.productSummaries||null)')
    s=json.loads(st) if st else {}
    one=next(iter(s.values()),{}); one.pop('description',0); print('SUM',json.dumps(one,ensure_ascii=False)[:5000])
    t=time.time()
    for k in range(6):
        n=len(resp); pg.get_by_role('button',name='もっと表示する').click()
        for _ in range(60):
            pg.wait_for_timeout(300)
            if len(resp)>n: break
    print('T',time.time()-t,len(resp))
    for r in resp[:1]:
        print('REQ',r.request.method,r.url,r.status,(r.request.post_data or '')[:600]); print({k:v for k,v in r.request.headers.items() if k not in('user-agent',)})
        d=r.json(); print('RK',list(d),str(d)[:300]); 
    for r in resp:
        d=r.json(); P=d.get('productSummaries') or []
        P=P if isinstance(P,list) else list(P.values()); print('N',len(P))
        for x in P: cat.update(x.get('categories') or []); av['/'.join(x.get('availableOn') or [])]+=1
    print(cat,av); b.close()
