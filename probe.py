import urllib.request,re,json,time
UA='0021ohfuchi-game-deals/1.0 (+https://0021ohfuchi.github.io/game-deals/)'
def g(u,ua=UA):
    try:
        r=urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':ua,'Accept-Language':'ja'}),timeout=40); return r.status,r.read().decode('utf-8','replace')
    except Exception as e: return repr(e),''
for u in ['https://store-jp.nintendo.com/item/software/D70010000004497','https://store.playstation.com/ja-jp/concept/10005176','https://store.playstation.com/ja-jp/product/JP0102-PPSA31247_00-REREQUIEM0000000']:
    s,h=g(u); print('##',u,s,len(h))
    for m in re.findall(r'<meta[^>]+(?:description|og:)[^>]*>',h)[:8]: print(m[:300])
    for m in re.findall(r'<script[^>]*ld\+json[^>]*>(.*?)</script>',h,re.S)[:3]: print('LD',m[:900])
    print('TAG',re.findall(r'/list/tag/\d+[^>]*>(?:<[^>]+>)*([^<]+)',h)[:12])
    for m in re.finditer(r'genre',h): print('G',h[max(0,m.start()-80):m.start()+160].replace('\n',' ')); 
    i=h.find('shortDescription'); print('SD',h[i:i+300])
for u in ['https://reco-public.rec.mp.microsoft.com/channels/Reco/V8.0/Lists/Computed/Deal?Market=jp&Language=ja&ItemTypes=Game&deviceFamily=Windows.Xbox&count=20&skipitems=0','https://displaycatalog.mp.microsoft.com/v7.0/products?bigIds=9P3J32CTXLRZ,BX3M8L83BBRW&market=JP&languages=ja-jp&fieldsTemplate=details']:
    s,h=g(u); print('##',u[:60],s,len(h),h[:200])
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(locale='ja-JP',viewport={'width':1280,'height':3000})
    pg.goto('https://www.xbox.com/ja-JP/games/browse/DynamicChannel.GameDeals',wait_until='domcontentloaded'); pg.wait_for_selector('a[href*="/games/store/"]')
    J='()=>{const a=[...document.querySelectorAll(\'main a[href*="/games/store/"]\')];return [a.length,a.slice(-2).map(x=>[x.href,x.getAttribute("aria-label"),x.title,x.innerText,[...x.querySelectorAll("img")].map(i=>i.src)])]}'
    print(pg.evaluate(J))
    t=time.time()
    for i in range(12):
        pg.get_by_role('button',name='もっと表示する').click(); n=(i+2)*25
        pg.wait_for_function('n=>document.querySelectorAll(\'main a[href*="/games/store/"]\').length>=n',arg=n,timeout=30000)
    print(time.time()-t,pg.evaluate(J)); b.close()
