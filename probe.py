import urllib.request,re,json,time
UA='0021ohfuchi-game-deals/1.0 (+https://0021ohfuchi.github.io/game-deals/)'
def g(u,ua=UA):
    try:
        r=urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':ua,'Accept-Language':'ja'}),timeout=40); return r.status,r.read().decode('utf-8','replace')
    except Exception as e: return repr(e),''
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(locale='ja-JP',viewport={'width':1280,'height':3000})
    pg.goto('https://www.xbox.com/ja-JP/games/browse/DynamicChannel.GameDeals',wait_until='domcontentloaded'); pg.wait_for_selector('main a[href*="/games/store/"]')
    print('## start')
    J='()=>{const a=[...document.querySelectorAll(\'main a[href*="/games/store/"]\')];return [a.length,a.slice(-2).map(x=>[x.href,x.getAttribute("aria-label"),x.title,x.innerText,[...x.querySelectorAll("img")].map(i=>i.src)])]}'
    print(pg.evaluate(J))
    t=time.time()
    for i in range(12):
        pg.get_by_role('button',name='もっと表示する').click(); n=(i+2)*25
        pg.wait_for_function('n=>document.querySelectorAll(\'main a[href*="/games/store/"]\').length>=n',arg=n,timeout=30000)
    print(time.time()-t,pg.evaluate(J)); b.close()
