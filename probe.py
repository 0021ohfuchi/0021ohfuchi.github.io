import urllib.request,re,json
UA='0021ohfuchi-game-deals/1.0 (+https://0021ohfuchi.github.io/game-deals/)'
def g(u):
    r=urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':UA}),timeout=60); return r.read().decode('utf-8','replace')
print('## start')
for u in ['https://store-jp.nintendo.com/list/software/?srule=most-popular&page=1','https://store-jp.nintendo.com/item/software/D70010000130791']:
    h=g(u); print('NS',len(h),'D7件',len(set(re.findall(r'D70\d{12}',h))))
    for m in list(re.finditer(r'"([A-Za-z_]*(?:[Rr]elease|[Dd]ate|validFrom)[A-Za-z_]*)":(.{0,80})',h))[:25]: print('  ',m[1],m[2])
    i=h.find('D70010000130791'); print('  CTX',h[max(0,i-300):i+1500])
    print('  SORT',re.findall(r'srule[^"]{0,40}|"[a-z-]*(?:newest|new|release)[a-z-]*"',h)[:20])
for u in ['https://store.playstation.com/ja-jp/pages/browse/1','https://store.playstation.com/ja-jp/concept/10000730']:
    h=g(u); print('PS',len(h),len(set(re.findall(r'/concept/(\d+)',h))))
    for m in list(re.finditer(r'"([A-Za-z_]*(?:[Rr]elease|[Ss]tarRating|averageRating|totalRatings)[A-Za-z_]*)":(.{0,120})',h))[:14]: print('  ',m[1],m[2])
    print('  DD',re.findall(r'releaseDate-value"[^>]*>([^<]*)',h)[:2],re.findall(r'star-rating[^>]*>([^<]*)',h)[:4])
u='https://api.steampowered.com/IStoreBrowseService/GetItems/v1/?input_json='+urllib.parse.quote(json.dumps({"ids":[{"appid":1245620},{"appid":413150}],"context":{"language":"japanese","country_code":"JP"},"data_request":{"include_release":True,"include_reviews":True}}))
print('ST',g(u)[:2500])
