import urllib.request,re,json
UA='0021ohfuchi-game-deals/1.0 (+https://0021ohfuchi.github.io/game-deals/)'
U='https://www.xbox.com/ja-JP/games/browse/DynamicChannel.GameDeals'
print('## plain')
try:
    r=urllib.request.urlopen(urllib.request.Request(U,headers={'User-Agent':UA}),timeout=60); h=r.read().decode(); print(r.status,len(h))
    i=h.find('__PRELOADED_STATE__'); print('STATE',i,h[i:i+200])
    m=re.search(r'__PRELOADED_STATE__\s*=\s*(\{.*?\});?\s*(?:</script>|window\.|\n)',h,re.S)
    if m:
        try:
            d=json.loads(m[1]); print('KEYS',list(d)); 
            for k,v in d.items(): print('K',k,(list(v) if isinstance(v,dict) else str(v))[:20])
            c=d.get('core2') or {}
            print('C2',json.dumps(c.get('channels'))[:1500]); p=(c.get('products') or {}).get('productSummaries') or {}
            print('PS',len(p),json.dumps(next(iter(p.values()),None),ensure_ascii=False)[:3000])
        except Exception as e: print('ERR',repr(e),m[1][-200:])
    print('LINKS',len(set(re.findall(r'/games/store/[^"/]+/\w+',h))))
except Exception as e: print(repr(e))
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(locale='ja-JP',viewport={'width':1280,'height':3000})
    pg.on('response',lambda r: print('RES',r.status,r.request.method,r.url[:200]) if 'xboxservices' in r.url or 'emerald' in r.url else None)
    pg.on('console',lambda m: print('CON',m.text[:300]) if m.type=='error' else None)
    r=pg.goto(U,wait_until='domcontentloaded'); pg.wait_for_timeout(15000)
    print('## pw',r.status,pg.title(),pg.url); print(pg.locator('body').inner_text()[:1500])
    b.close()
