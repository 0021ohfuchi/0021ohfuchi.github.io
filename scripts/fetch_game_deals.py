# 「GAME PRICE CHECKER」（/gamepricechecker/）のデータを集めて gamepricechecker/data.json に書く。
# GitHub Actions（.github/workflows/gamepricechecker.yml）が定期的に実行する。API キーは要らない。
#
# 取得元
#   Steam      … 日本のセール売れ筋、日本円の価格、日本語の名前、期間限定の無料
#   GOG        … 日本円の価格
#   CheapShark … 海外を含む約15ストアのドル価格と過去最安値（円に換算して「目安」として出す）
#   Epic       … 毎週の無料配布（開始・終了の時刻が正確）
#   GamerPower … そのほかの無料配布（リンク表記が利用条件）
#   Nintendo   … Nintendo Store のセール・ランキングのソフトと、その円価格・セール終了日（Switch / Switch 2）
#   PlayStation… PlayStation Store の「すべてのセール」の円価格（PS5 / PS4）
#   Xbox       … Microsoft のゲームのお得情報の円価格・ジャンル・説明（Xbox Series X|S / Xbox One）
#   Yahoo!ショッピング・楽天市場（ゲオの楽天市場店を含む）… Switch / PlayStation のパッケージ版（新品・中古）
#     公式の API を使うので、リポジトリの Secrets に次のキーがあるときだけ動く。
#       YAHOO_CLIENT_ID                       … Yahoo!デベロッパーネットワークの Client ID
#       RAKUTEN_APP_ID と RAKUTEN_ACCESS_KEY  … 楽天ウェブサービスのアプリ ID とアクセスキー
#     Amazon は自動での価格収集を規約で禁じ、公式 API にも販売実績が要るため、ページから検索リンクだけを出す。
# Nintendo と PlayStation の一覧は画面を開かないと中身が出ないので、Playwright（Chromium）で開いて読む。
# ほかに書き出すファイル
#   gamepricechecker/info-deals.json    … 作品ごとの [ジャンル, 説明, 最後に見た日]。一度調べた作品はもう一度開かない
#   gamepricechecker/history-deals.json … ストアごとの価格の記録（変わったときだけ書き足す）。価格グラフに使う
# どれかが取れなくても、その部分だけ前回の内容を残して先へ進む。
import gzip, html, json, os, re, sys, time, unicodedata, urllib.parse, urllib.request, urllib.error
from datetime import datetime, timezone

DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'gamepricechecker')
OUT = os.path.join(DIR, 'data.json')
UA = '0021ohfuchi-gamepricechecker/1.0 (+https://0021ohfuchi.github.io/gamepricechecker/)'
STEAM_TOP = 150     # Steam の売れ筋から見る本数
NS_PAGES = 10       # Nintendo Store のセール一覧（人気順）を見るページ数（1ページ18本）
PS_PAGES = 8        # PlayStation Store のセール一覧を見るページ数（1ページ24件、追加コンテンツは除く）
XB_PAGES = 14       # Xbox のお得情報を見る回数（1回25件）
INFO_MAX = 250      # ジャンルと説明を調べるために開くページの数（ストアごと、1回の実行で）
PK_MAX = 80         # パッケージ版の価格を1回に調べる本数（前に調べたのが古い順。残りは次回以降）
GOG_MAX = 80        # GOG の円価格を調べる本数（1本ごとに1回の通信になるため）
DAY = 86400
NOW = int(time.time())
CS = 'https://www.cheapshark.com/api/1.0/'


def get(url, wait=0.0, headers=None, text=False):
    for n in range(3):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept': 'application/json', 'Accept-Encoding': 'gzip', **(headers or {})})
            raw = urllib.request.urlopen(req, timeout=60).read()
            body = (gzip.decompress(raw) if raw[:2] == b'\x1f\x8b' else raw).decode('utf-8')
            if wait:
                time.sleep(wait)
            return body if text else json.loads(body)
        except urllib.error.HTTPError as e:
            if e.code != 429 and e.code < 500 or n == 2:
                raise
            time.sleep(min(int(e.headers.get('Retry-After') or 0) or 20 * (n + 1), 90))
        except (urllib.error.URLError, ValueError):      # ValueError … 中身が JSON になっていない（一時的な応答不良）
            if n == 2:
                raise
            time.sleep(15)


def norm(s):
    """ストアごとの表記ゆれ（記号・大文字小文字）を消して、同じゲームかどうかを比べる"""
    s = re.sub(r'[™®©]', '', s or '')
    s = unicodedata.normalize('NFKC', s).lower()
    return ''.join(c for c in s if c.isalnum())


TAIL = re.compile(r'\s*(?:[-–:：/&＆,(（]|and\b)*\s*(?:for Nintendo Switch|Xbox One|Xbox Series X ?\|? ?S|PS[45]|Standard Edition|スタンダード ?・?エディション|通常版|デジタル版)\s*[)）」』]*\s*$', re.I)


SW2 = re.compile(r'[\s\-–—:：]*(?:Nintendo Switch ?2 Edition|for Nintendo Switch(?: ?2)?(?=\s|$))(\s*[+＋](?!.*セット\s*$).*$)?', re.I)


def plain(t):
    """Switch 2 版の題名から「Nintendo Switch 2 Edition」と、続く「+ 追加分の名前」を除き、Switch 版と同じ題名にする"""
    t = re.sub(r'[™®©]', '', t or '')
    u = re.sub(r'\s+', ' ', SW2.sub(' ', t)).strip()
    return u if u != t.strip() and norm(u) else t


def same(t):
    """別のストアの同じゲームを見つけるための題名。機種名や「通常版」にあたる言葉を除く（Deluxe などは別の商品なので残す）"""
    t = plain(t)
    while True:
        u = TAIL.sub('', t)
        if u == t or not norm(u):
            return norm(re.sub(r'[+＋]', 'plus', re.sub(r'[&＆]', ' and ', t)))      # 「S」と「S+」、「Ⅰ＆Ⅱ」と「Ⅲ」を区別する
        t = u


def chunks(a, n):
    return [a[i:i + n] for i in range(0, len(a), n)]


def day_of(t):
    """発売日をエポックからの日数（日本時間）で。3年より先（未定の仮の日付）は 0"""
    return (t + 9 * 3600) // DAY if t and t < NOW + 3 * 365 * DAY else 0


def iso(s):
    return int(datetime.fromisoformat(s.replace('Z', '+00:00')).timestamp())


# ---------- ジャンルと説明 ----------
# ストアごとに呼び方が違うので、共通のジャンルに直して、番号のビットの和で持つ（ページ側の GENRES と同じ並び）
GENRES = ['RPG', 'シューティング', '格闘', 'レース', 'スポーツ', '音楽・リズム', 'ホラー', 'パズル', 'ストラテジー', 'シミュレーション',
          'テーブル・パーティー', 'ノベル・恋愛', 'アドベンチャー', 'アクション', 'その他']
STEAM_TAGS = {0: (122, 4231, 4434, 4474, 1754, 17305, 21725, 10695), 1: (1774, 1663, 3814, 4637, 4885, 4255, 353880, 620519, 5547, 4758, 1023537),
              2: (1743, 4736, 6506), 3: (699, 4102), 4: (701, 1254546, 1746, 5727, 7038, 5914, 1254552), 5: (1621, 1752), 6: (1667, 3978, 1721),
              7: (1664, 5537, 1665, 1730), 8: (9, 1676, 1741, 1645, 1670, 4364, 14139, 3813), 9: (599, 10235, 87918, 1100687, 16598, 4328, 220585),
              10: (1770, 1666, 7178, 17389, 791774, 32322), 11: (3799, 9551, 31579), 12: (21, 4106, 1698, 4486), 13: (19, 4106, 4231, 1625, 1646, 42804, 4158, 1628)}
WORDS = [(r'ロール ?プレイング|RPG', 1), (r'シューティング|シューター', 2), (r'格闘', 4), (r'レース|レーシング|ドライビング', 8),
         (r'スポーツ|ゴルフ|サッカー|テニス|バスケ|バレー|ボクシング|野球|レスリング|釣り|競馬|乗馬', 16), (r'音楽|リズム|ダンス', 32), (r'ホラー', 64),
         (r'パズル|クイズ|脳トレ', 128), (r'ストラテジー|戦略', 256), (r'シミュレー', 512),
         (r'テーブル|トランプ|カード|麻雀|囲碁|ボード|ピンボール|パーティー|カジノ', 1024), (r'テキストアドベンチャー|ノベル|恋愛|乙女', 2048),
         (r'アドベンチャー', 4096), (r'アクション|プラットフォーマー|アーケード', 8192)]


def genres(names):
    """ストアのジャンル名 → 共通のジャンル。どれにも当てはまらなければ「その他」"""
    t = ' '.join(names)
    n = sum(bit for w, bit in WORDS if re.search(w, t))
    return n or (1 << 14 if names else 0)


def steam_genres(tags):
    return sum(1 << k for k, v in STEAM_TAGS.items() if set(v) & set(tags)) or (1 << 14 if tags else 0)


def brief(s, n=180):
    s = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', html.unescape(s or ''))).strip()
    return s if len(s) <= n else s[:n].rstrip() + '…'


def ns_info(i):
    h = get(f'https://store-jp.nintendo.com/item/software/D{i}', .7, text=True)
    m = re.search(r'"shortDescription":("(?:[^"\\]|\\.)*")', h) or re.search(r'"longDescription":("(?:[^"\\]|\\.)*")', h)
    names = [t for n, t in re.findall(r'/list/tag/(\d{4})\?page=1[^>]*>(?:<[^>]+>)*([^<]+)', h) if int(n) <= 39 or n in ('0053', '0054')]
    return [genres(names) or 1 << 14, brief(json.loads(m[1])) if m else '']


def ps_page(path):
    """[ジャンル, 説明, 発売日, 評価(%), 評価の数]。path は concept/番号 か product/ID"""
    return ps_parse(get('https://store.playstation.com/ja-jp/' + path, .7, text=True))


def ps_parse(h):
    d = ''
    for m in re.findall(r'<script[^>]*ld\+json[^>]*>(.*?)</script>', h, re.S):
        try:
            d = d or json.loads(m).get('description', '')
        except ValueError:
            pass
    g = re.search(r'#genre-value"><span[^>]*>([^<]*)', h)
    r = re.search(r'"releaseDate":"(\d{4}-[^"]+Z)"', h)
    v = re.search(r'"averageRating":([\d.]+),"totalRatingsCount":(\d+)', h)
    return [genres([g[1]] if g else []) or 1 << 14, brief(d), day_of(iso(r[1])) if r else 0,
            round(float(v[1]) * 20) if v else 0, int(v[2]) if v else 0]


def ps_info(path):
    return ps_page(path)[:2]


def fill_info(info, todo, limit, label):
    """todo = [(記録に使う名前, 調べる関数)]。まだ調べていないものだけを開く"""
    n = bad = 0
    for k, fn in todo:
        if k in info or n >= limit:
            continue
        n += 1
        try:
            info[k] = fn()
            bad = 0
        except urllib.error.HTTPError as e:
            if e.code in (404, 410):
                info[k] = [0, '']
                continue
            bad += 1
        except Exception:
            bad += 1
        if bad >= 5:
            print(label, 'の説明は続けて読めなかったので、ここで止める', file=sys.stderr)
            break
    print(label, 'の説明を調べた数', n, flush=True)


# ---------- 価格の記録 ----------
def record(hist, key, price):
    """[時, 価格, 時, 価格, …] の形で、変わったときだけ書き足す。時 = エポックからの時間数。価格 -1 = 一覧に無く、わからない"""
    h = hist.setdefault(key, [])
    if not h and price < 0:
        del hist[key]
    elif not h or h[-1] != price:
        t = NOW // 3600
        if h and h[-2] == t:
            h[-1] = price
        else:
            h += [t, price]
        del h[:-400]            # 200回分まで


def load_json(name, default):
    try:
        with open(os.path.join(DIR, name), encoding='utf-8') as fp:
            return json.load(fp)
    except (OSError, ValueError):
        return default


def save_rows(name, d):
    """1行に1件ずつ書く（差分が小さくなり、リポジトリが太らない）"""
    path = os.path.join(DIR, name)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    rows = ',\n'.join(json.dumps(k) + ':' + json.dumps(v, ensure_ascii=False, separators=(',', ':')) for k, v in sorted(d.items()))
    with open(path, 'w', encoding='utf-8') as fp:
        fp.write('{\n' + rows + '\n}\n')


# ---------- Steam ----------
def steam_search(params, limit):
    ids, start = [], 0
    while len(ids) < limit:
        q = {'query': '', 'category1': 998, 'cc': 'jp', 'l': 'japanese', 'json': 1, 'start': start, 'count': 50, **params}
        items = get('https://store.steampowered.com/search/results/?' + urllib.parse.urlencode(q), 1).get('items') or []
        new = [int(m[1]) for m in (re.search(r'/apps/(\d+)/', i.get('logo', '')) for i in items) if m]
        new = [i for i in new if i not in ids]
        if not new:
            break
        ids += new
        start += len(items)
    return ids[:limit]


def steam_names(ids):
    """英語の題名。GOG など英語の題名しか無いストアと、同じゲームを見分けるために使う"""
    out = {}
    for part in chunks(ids, 50):
        q = {'ids': [{'appid': i} for i in part], 'context': {'language': 'english', 'country_code': 'JP'}, 'data_request': {}}
        d = get('https://api.steampowered.com/IStoreBrowseService/GetItems/v1/?' + urllib.parse.urlencode({'input_json': json.dumps(q)}), 1)
        out.update({x['appid']: x['name'] for x in d['response'].get('store_items', []) if x.get('success') == 1 and x.get('name')})
    return out


STEAM_DATA = {'include_assets': True, 'include_basic_info': True, 'include_tag_count': 12,
              'include_release': True, 'include_reviews': True, 'include_ratings': True}      # ratings = 成人向けなどの印


def steam_item(x):
    """Steam の応答1件 → 題名・種類・価格など。買えず見られない作品は None"""
    if x.get('success') != 1 or not x.get('visible'):
        return None
    it = {'ja': x['name'], 'type': x.get('type', 0), 'adult': bool({3, 4} & set(x.get('content_descriptorids') or []))}
    it['gn'] = steam_genres(x.get('tagids') or [])
    it['d'] = brief((x.get('basic_info') or {}).get('short_description'))
    it['day'] = day_of((x.get('release') or {}).get('steam_release_date'))
    v = (x.get('reviews') or {}).get('summary_filtered') or {}
    it['rv'] = [v.get('percent_positive') or 0, v.get('review_count') or 0]
    a = x.get('assets') or {}
    if a.get('asset_url_format') and a.get('header'):
        it['img'] = 'https://shared.fastly.steamstatic.com/store_item_assets/' + \
            a['asset_url_format'].replace('${FILENAME}', a['header'])
    b = x.get('best_purchase_option')
    if b and b.get('final_price_in_cents') is not None:
        it['p'] = round(int(b['final_price_in_cents']) / 100)
        it['n'] = round(int(b.get('original_price_in_cents') or b['final_price_in_cents']) / 100)
        ends = [e['discount_end_date'] for e in b.get('active_discounts') or [] if e.get('discount_end_date')]
        if ends:
            it['e'] = min(ends)
    elif x.get('is_free'):      # もともと無料（通常価格も 0）
        it['p'] = it['n'] = 0
    return it


def steam_items(ids):
    out = {}
    for part in chunks(ids, 50):
        q = {'ids': [{'appid': i} for i in part], 'context': {'language': 'japanese', 'country_code': 'JP'}, 'data_request': STEAM_DATA}
        d = get('https://api.steampowered.com/IStoreBrowseService/GetItems/v1/?' +
                urllib.parse.urlencode({'input_json': json.dumps(q)}), 1)
        for x in d['response'].get('store_items', []):
            it = steam_item(x)
            if it:
                out[x['appid']] = it
    return out


def steam_query(sort, data=None, lang='japanese', limit=10 ** 6, **filters):
    """Steam のゲームを、1回に1000本ずつ全部たどる。sort 2 = 番号順（途中で順番が変わらず、もれが出ない） / 12 = 日本での人気順"""
    start = 0
    while start < limit:
        q = {'query': {'start': start, 'count': 1000, 'sort': sort, 'filters': {'type_filters': {'include_games': True}, **filters}},
             'context': {'language': lang, 'country_code': 'JP'}, 'data_request': data or {}}
        r = get('https://api.steampowered.com/IStoreQueryService/Query/v1/?' + urllib.parse.urlencode({'input_json': json.dumps(q)}), 1)['response']
        n = len(r.get('ids') or [])
        if not n:
            break
        yield from r.get('store_items') or []
        start += n


# ---------- GOG ----------
def gog_price(title):
    d = get('https://catalog.gog.com/v1/catalog?' + urllib.parse.urlencode(
        {'limit': 8, 'query': 'like:' + re.sub(r'[™®©]', '', title), 'countryCode': 'JP', 'currencyCode': 'JPY', 'locale': 'en-US'}), .4)
    for p in d.get('products', []):
        pr = p.get('price') or {}
        if p.get('productType') == 'game' and norm(p['title']) == norm(title) and (pr.get('finalMoney') or {}).get('currency') == 'JPY':
            return {'s': 'GOG', 'p': round(float(pr['finalMoney']['amount'])), 'n': round(float(pr['baseMoney']['amount'])),
                    'u': p['storeLink'], 'y': 1}
    return None


# ---------- 価格の比較 ----------
def plat(o):
    return o.get('h', 'PC')     # 機種: PC（書かない）/ NS = Switch / PS = PlayStation / XB = Xbox


def ids_of(g):
    return [(k, g[k]) for k in ('app', 'ns', 'ps', 'xb', 'id') if g.get(k)]


def yen_low(offers, h):
    v = [o['p'] for o in offers if o.get('y') and plat(o) == h and not o.get('pk')]
    return min(v) if v else None


def build_pc(rate):
    top = steam_search({'filter': 'topsellers', 'specials': 1}, STEAM_TOP)
    if not top:
        raise RuntimeError('Steam の売れ筋が空')
    stores = {s['storeID']: s['storeName'] for s in get(CS + 'stores', 1.5) if s['isActive']}
    meta = {}   # Steam の appid → CheapShark の情報
    for part in chunks(top, 25):
        for d in get(CS + 'deals?' + urllib.parse.urlencode({'steamAppID': ','.join(map(str, part)), 'storeID': 1, 'pageSize': 60}), 1.5):
            meta.setdefault(int(d['steamAppID']), d)
    for page in (0, 1):   # 売れ筋以外の、評価が高くて割引も大きいゲーム
        for d in get(CS + 'deals?' + urllib.parse.urlencode(
                {'onSale': 1, 'steamRating': 80, 'metacritic': 70, 'sortBy': 'DealRating', 'pageSize': 60, 'pageNumber': page}), 1.5):
            if d.get('steamAppID') and float(d['salePrice']) > 0:
                meta.setdefault(int(d['steamAppID']), d)
    apps = top + [a for a in meta if a not in top]
    steam = steam_items(apps)

    detail = {}
    for part in chunks([m['gameID'] for m in meta.values()], 25):
        r = get(CS + 'games?ids=' + ','.join(part), 1.5)
        if isinstance(r, dict):
            detail.update(r)

    games, gog_n = [], 0
    for app in apps:
        s, m = steam.get(app), meta.get(app)
        if s and s['type'] != 0:      # DLC などは除く
            continue
        if not s and not m:
            continue
        g = {'app': app, 'title': m['title'] if m else s['ja'], 'offers': []}
        if m:
            g['id'] = m['gameID']
            if int(m['steamRatingPercent'] or 0):
                g['rate'], g['revs'] = int(m['steamRatingPercent']), int(m['steamRatingCount'])
        if s:
            g['ja'], g['gn'], g['d'] = s['ja'], s['gn'], s['d']
            if s['adult']:
                g['nsfw'] = 1             # 成人向けの印。ページでは最初は隠す
        img = (s or {}).get('img') or (m or {}).get('thumb')
        if img:
            g['img'] = img
        if s and s.get('p'):
            o = {'s': 'Steam', 'p': s['p'], 'n': s['n'], 'u': f'https://store.steampowered.com/app/{app}/', 'y': 1}
            if s.get('e'):
                o['e'] = s['e']
            g['offers'].append(o)
        info = detail.get(m['gameID']) if m else None
        if info:
            low = info.get('cheapestPriceEver') or {}
            if low.get('price'):
                g['low'] = {'p': round(float(low['price']) * rate), 'd': low.get('date')}
            for d in info['deals']:
                name = stores.get(d['storeID'])
                if not name or float(d['price']) <= 0:
                    continue
                if name == 'Steam' and any(o['s'] == 'Steam' for o in g['offers']):
                    continue          # 日本の価格がわかっているので、アメリカの価格は出さない
                if name == 'GOG' and gog_n < GOG_MAX:
                    gog_n += 1
                    try:
                        o = gog_price(m['title'])
                    except Exception as e:
                        print('GOG:', m['title'], e, file=sys.stderr)
                        o = None
                    if o:
                        g['offers'].append(o)
                        continue
                g['offers'].append({'s': name, 'p': round(float(d['price']) * rate), 'n': round(float(d['retailPrice']) * rate),
                                    'usd': float(d['price']), 'u': 'https://www.cheapshark.com/redirect?dealID=' + d['dealID']})
        if not g['offers']:
            continue
        g['offers'].sort(key=lambda o: o['p'])
        games.append(g)
    return games


# ---------- Switch / PlayStation ----------
def read_pages(urls, link):
    """ページを順に開いて [(画面の読み上げ用テキスト, {リンク先: 画像})] を返す。link = 商品へのリンクの CSS セレクタ"""
    from playwright.sync_api import sync_playwright
    out = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        page = b.new_page(locale='ja-JP', timezone_id='Asia/Tokyo', viewport={'width': 1280, 'height': 1600})
        for u in urls:
            try:
                page.goto(u, wait_until='domcontentloaded', timeout=60000)
                page.wait_for_selector(link, state='attached', timeout=30000)
                for _ in range(6):    # 下の方の画像も読み込ませる
                    page.mouse.wheel(0, 1500)
                    page.wait_for_timeout(300)
                imgs = page.evaluate("""sel => Object.fromEntries([...document.querySelectorAll(sel)].map(a => {
                    const box = a.closest('li') || a;
                    const src = [...box.querySelectorAll('img')].map(i => i.currentSrc || i.src).filter(x => x.startsWith('https://'));
                    return [a.getAttribute('href'), src.pop() || ''];
                }))""", link)
                out.append((page.locator('main').first.aria_snapshot(), imgs))
            except Exception as e:
                print('ページを読めませんでした:', u, repr(e)[:200], file=sys.stderr)
            time.sleep(1)
        b.close()
    if not out:
        raise RuntimeError('1ページも読めなかった')
    return out


def snap_links(snap):
    """読み上げ用テキストから (リンクの名前, リンク先, 次のリンクまでの行) を取り出す"""
    out = []
    for raw in snap.splitlines():
        t = raw.strip()
        t = t[2:] if t.startswith('- ') else t
        if t.startswith("'"):           # 名前に : などがあると、行全体が ' ' で囲まれる
            t = t[1:].replace("''", "'")
        m = re.match(r'link "((?:[^"\\]|\\.)*)"', t)
        if m:
            out.append([re.sub(r'\\(.)', r'\1', m[1]), '', []])
        elif out and t.startswith('/url:') and not out[-1][1]:
            out[-1][1] = t[5:].strip().strip('"')
        elif out:
            out[-1][2].append(t)
    return out


def ns_title(name):
    """Nintendo Store の商品リンクの名前から (題名, 機種) を取り出す"""
    hw = 'Switch 2' if name.startswith('Switch 2 のロゴ') else 'Switch'
    name = re.sub(r'^Switch 2 のロゴ\s*', '', name)
    # 「題名 （順位） ソフト 題名 価格 円 …」の形なので、前後で同じ部分を題名とする
    t = re.match(r'(.+) (?:\d+ )?(?:ソフト|ソフトセット) \1(?: |$)', name)
    return (t[1] if t else re.split(r' (?:\d+ )?(?:ソフト|ソフトセット) ', name)[0]), hw


def ps_price(lines):
    """PlayStation Store の商品の行から (価格, 通常価格)。無料は 0、価格が無ければ None"""
    words = [re.sub(r'^(?:text|generic|paragraph|deletion)\b[^:]*: *', '', x).strip('"') for x in lines]
    m = re.search(r'特別価格 (¥[\d,]+|無料) 通常価格 ¥([\d,]+)', ' '.join(words))
    if m:
        return (0 if m[1] == '無料' else int(re.sub(r'\D', '', m[1]))), int(m[2].replace(',', ''))
    for w in words:
        if w == '無料':
            return 0, 0
        if re.fullmatch(r'¥[\d,]+', w):
            return (int(re.sub(r'\D', '', w)),) * 2
    return None


def nintendo():
    base = 'https://store-jp.nintendo.com'
    urls = [f'{base}/list/software/?isSale=true&softType=TITLE&srule=most-popular&page={n}' for n in range(1, NS_PAGES + 1)]
    items = {}
    for snap, imgs in read_pages(urls + [base + '/software/ranking/switch/'], 'a[href*="/item/software/D7"]'):
        for name, href, _ in snap_links(snap):
            m = re.search(r'/item/software/D(7\d{13})', href)
            if not m or int(m[1]) in items:
                continue
            title, hw = ns_title(name)
            if re.search(r'Switch\W*2', title, re.I):
                title, hw = plain(title), 'Switch 2'
            items[int(m[1])] = {'title': title, 'img': imgs.get(href), 'hw': hw}
    if not items:
        raise RuntimeError('Nintendo Store の一覧が空')
    prices = {}
    for part in chunks(list(items), 50):
        d = get('https://api.ec.nintendo.com/v1/price?country=JP&lang=ja&ids=' + ','.join(map(str, part)), 1)
        prices.update({p['title_id']: p for p in d['prices']})
    games, free = [], []
    for i, it in items.items():
        p = prices.get(i) or {}
        if p.get('sales_status') != 'onsale' or not p.get('regular_price'):
            continue
        n = int(p['regular_price']['raw_value'])
        d = p.get('discount_price')
        cut = int(d['raw_value']) if d else n
        u = f'{base}/item/software/D{i}'
        end = iso(d['end_datetime']) if d and d.get('end_datetime') else None
        if n and not cut:
            f = {'title': it['title'], 'store': 'Nintendo Store', 'h': 'NS', 'yen': n, 'url': u}
            if it['img']:
                f['img'] = it['img']
            if end:
                f['end'], f['exact'] = end, 1
            free.append(f)
        elif cut:
            o = {'s': 'Nintendo Store', 'h': 'NS', 'hw': it['hw'], 'p': cut, 'n': n, 'u': u, 'y': 1}
            if end:
                o['e'] = end
            g = {'ns': i, 'title': it['title'], 'offers': [o]}
            if it['img']:
                g['img'] = it['img']
            games.append(g)
    return games, free


PS_SALE = 'https://store.playstation.com/ja-jp/category/3f772501-f6f8-49b7-abac-874a88ca4897/'
PS_SKIP = {'追加コンテンツ', 'エピソード', 'アドオン', 'シーズンパス', 'ゲーム内通貨', '仮想通貨', 'コスチューム', 'アバター', 'テーマ', 'アイテム',
           'レベル', 'マップ', 'キャラクター', '車両', '武器', '楽曲', '追加パック', '拡張パック', 'アドオンパック', 'サウンドトラック', 'バンドル（追加コンテンツ）'}


def playstation():
    games, free, seen = [], [], set()
    for snap, imgs in read_pages([PS_SALE + str(n) for n in range(1, PS_PAGES + 1)], 'main a[href*="/product/"]'):
        for name, href, lines in snap_links(snap):
            m = re.search(r'/product/([\w-]+)', href)
            if not m or m[1] in seen:
                continue
            seen.add(m[1])
            words = [re.sub(r'^(?:text|generic|paragraph|deletion)\b[^:]*: *', '', x).strip('"') for x in lines]
            text = ' '.join(words)
            pr = re.search(r'特別価格 (¥[\d,]+|無料) 通常価格 ¥([\d,]+)', text)
            if not pr or re.search(r'DLC|(?:シーズン|エクスパンション|エキスパンション)・?パス', name) or any(w in PS_SKIP for w in words) or any(k in text.split() for k in PS_SKIP):
                continue
            cut = 0 if pr[1] == '無料' else int(re.sub(r'\D', '', pr[1]))
            n = int(pr[2].replace(',', ''))
            hw = ' / '.join(k for k in ('PS5', 'PS4') if k in text) or 'PlayStation'
            u = 'https://store.playstation.com/ja-jp/product/' + m[1]
            img = re.sub(r'\?.*$', '?w=440', imgs.get(href) or '')
            title = re.sub(r'\s*[-‐–]?\s*[(（]?\s*PS4\s*[&＆/]\s*(?:PS)?5\s*[)）]?\s*$', '', name)
            if n and not cut:
                f = {'title': title, 'store': 'PlayStation Store', 'h': 'PS', 'yen': n, 'url': u}
                free.append({**f, 'img': img} if img else f)
                continue
            g = {'ps': m[1], 'title': title,
                 'offers': [{'s': 'PlayStation Store', 'h': 'PS', 'hw': hw, 'p': cut, 'n': n, 'u': u, 'y': 1}]}
            games.append({**g, 'img': img} if img else g)
    if not games:
        raise RuntimeError('PlayStation Store の一覧が空')
    return games, free


# ---------- Xbox ----------
XB_SALE = 'https://www.xbox.com/ja-JP/games/browse/DynamicChannel.GameDeals'


def xbox_browse(url, clicks, minutes=60):
    """Xbox の一覧を開き、「もっと表示する」を押しながら作品の情報を順に集める"""
    from playwright.sync_api import sync_playwright
    out, stop = {}, time.time() + minutes * 60

    def add(rows):
        for x in rows.values() if isinstance(rows, dict) else rows:
            out.setdefault(x['productId'], x)
    with sync_playwright() as p:
        b = p.chromium.launch()
        page = b.new_page(locale='ja-JP', timezone_id='Asia/Tokyo', viewport={'width': 1280, 'height': 1600})
        page.route('**/*', lambda r: r.abort() if r.request.resource_type in ('image', 'media', 'font') else r.continue_())
        first = page.goto(url, wait_until='domcontentloaded', timeout=60000).text()
        m = re.search(r'__PRELOADED_STATE__\s*=\s*(\{.*?\});?\s*(?:</script>|window\.|\n)', first, re.S)
        add(json.loads(m[1])['core2']['products']['productSummaries'])
        more = page.get_by_role('button', name='もっと表示する')
        more.wait_for(timeout=30000)
        page.wait_for_timeout(3000)
        for n in range(clicks):
            try:
                with page.expect_response(lambda r: 'xboxcomfd/browse' in r.url and r.request.method == 'POST', timeout=30000) as r:
                    more.click(timeout=15000)
                add(r.value.json()['productSummaries'])
            except Exception as e:      # 最後まで開いたときも、ボタンが消えてここに来る
                print('Xbox: ここまで', n, '回', len(out), '本', type(e).__name__, flush=True)
                break
            if time.time() > stop:
                print('Xbox: 時間切れ', len(out), '本', flush=True)
                break
            page.wait_for_timeout(350)
        b.close()
    return list(out.values())


def xbox_item(x):
    """作品の情報 → {id, title, p, n, e, img, hw, gn, d}。Xbox 本体で遊べないもの・価格の無いものは None"""
    on = x.get('availableOn') or []
    if x.get('productKind') != 'Game' or not {'XboxOne', 'XboxSeriesX'} & set(on):
        return None
    pr = [q for q in (x.get('specificPrices') or {}).get('purchaseable') or []
          if q.get('currency') == 'JPY' and (q.get('eligibilityInfo') or {}).get('eligibility') in (None, 'None')]
    if not pr:
        return None
    q = min(pr, key=lambda q: q['listPrice'])
    t = re.sub(r'\s*[(（]ゲーム プレビュー[)）]', '', x['title'])
    t = re.sub(r'[\s\-:：]*(?:通常版|スタンダード・?エディション|Standard Edition|デジタル版)\s*$', '', t, flags=re.I)
    t = re.sub(r'^[『「](.+)[』」]$', r'\1', t.strip()) or x['title']
    it = {'id': x['productId'], 'title': t, 'p': round(q['listPrice']), 'n': round(max(q['msrp'], q['listPrice'])), 'gn': genres(x.get('categories') or []),
          'd': brief(x.get('shortDescription') or x.get('description')),
          'hw': ' / '.join(v for k, v in (('XboxSeriesX', 'Series X|S'), ('XboxOne', 'One')) if k in on)}
    it['day'] = day_of(iso(x['releaseDate'][:19] + '+00:00')) if re.match(r'(?:19|20)\d\d-', x.get('releaseDate') or '') else 0
    it['rv'] = [round((x.get('averageRating') or 0) * 20), x.get('ratingCount') or 0]
    m = re.match(r'(\d\d)/(\d\d)/(\d{4}) (\S+)', q.get('endDateUtc') or '')
    if m and it['p'] < it['n'] and int(m[3]) < 2100:
        it['e'] = iso(f'{m[3]}-{m[1]}-{m[2]}T{m[4]}+00:00')
    img = ((x.get('images') or {}).get('boxArt') or (x.get('images') or {}).get('poster') or {}).get('url')
    if img:
        it['img'] = img
    return it


def xbox():
    games, free = [], []
    for x in xbox_browse(XB_SALE, XB_PAGES, 10):
        it = xbox_item(x)
        if not it or it['p'] >= it['n']:
            continue
        u = f"https://www.xbox.com/ja-JP/games/store/game/{it['id'].lower()}"
        img = {'img': it['img'] + '?w=440&h=440'} if it.get('img') else {}
        if not it['p']:
            free.append({'title': it['title'], 'store': 'Xbox', 'h': 'XB', 'yen': it['n'], 'url': u, 'gn': it['gn'], 'd': it['d'],
                         **({'end': it['e'], 'exact': 1} if it.get('e') else {}), **img})
            continue
        games.append({'xb': it['id'], 'title': it['title'], 'gn': it['gn'], 'd': it['d'], **img,
                      'offers': [{'s': 'Xbox', 'h': 'XB', 'hw': it['hw'], 'p': it['p'], 'n': it['n'], 'u': u, 'y': 1, **({'e': it['e']} if it.get('e') else {})}]})
    if not games:
        raise RuntimeError('Xbox の一覧が空')
    return games, free


# ---------- 機種をまたいでまとめる ----------
def split(games, h):
    """前回のデータから、その機種の分だけを取り出す（取得に失敗したときに使う）"""
    keep = {'PC': ('app', 'id', 'ja', 'rate', 'revs', 'low'), 'NS': ('ns',), 'PS': ('ps',), 'XB': ('xb',)}[h]
    out = []
    for g in games:
        o = [x for x in g['offers'] if plat(x) == h and not x.get('pk')]
        if o:
            out.append({**{k: v for k, v in g.items() if k in keep or k in ('title', 'img', 'gn')}, 'offers': o})
    return out


def merge_games(lists, prev):
    """題名が同じものは1つにまとめて、機種ごとの価格を並べる。並び順は各ストアでの人気の順位を交互に混ぜる"""
    out, by, rank = [], {}, {}
    for games in lists:
        for n, g in enumerate(games):
            names = {same(t) for t in (g['title'], g.get('ja')) if t} - {''}
            hit = next((by[k] for k in names if k in by), None)
            if hit is not None and plat(g['offers'][0]) != 'PC':
                hit['offers'] += g['offers']
                hit['gn'] = hit.get('gn', 0) | g.get('gn', 0)
                for k in ('ns', 'ps', 'xb', 'd', 'img'):
                    if g.get(k):
                        hit.setdefault(k, g[k])
                rank[id(hit)] = min(rank[id(hit)], n)
                continue
            out.append(g)
            rank[id(g)] = n
            for k in names:
                by.setdefault(k, g)
    old = {i: g for g in prev for i in ids_of(g)}
    price = {o['u']: o['p'] for g in prev for o in g['offers'] if o.get('y') and not o.get('pk')}      # 商品ごとの、前回の価格
    for g in out:
        g['offers'].sort(key=lambda o: o['p'])
        # 前回より円の最安値が下がった機種があれば印を付ける（3日間）
        was = next((old[i] for i in ids_of(g) if i in old), None)
        if not was:
            continue
        for h in ('PC', 'NS', 'PS', 'XB'):
            a, b = yen_low(was['offers'], h), yen_low(g['offers'], h)
            # 同じ商品が安くなったときだけ。別の版（Switch 版など）が加わって最安が下がった場合は含めない
            if a and b and b < a and any(o['p'] == b < price.get(o['u'], 0) for o in g['offers'] if o.get('y') and plat(o) == h):
                g['drop'] = {'h': h, 'from': a, 'at': NOW}
        d = was.get('drop')
        if d and 'drop' not in g and NOW - d['at'] < 3 * DAY and yen_low(was['offers'], d['h']) == yen_low(g['offers'], d['h']):
            g['drop'] = d
    out.sort(key=lambda g: rank[id(g)])
    return out


# ---------- パッケージ版（新品・中古） ----------
PK_NG = re.compile(r'周辺機器|サウンドトラック|サントラ|攻略|ガイドブック|設定資料|画集|アートブック|ケースのみ|空箱|ソフト無|ソフトなし|特典のみ|フィルム|カバー|'
                   r'ダウンロード版|DL版|ダウンロードコード|オンラインコード|コード販売|プロダクトコード|追加コンテンツ|ポスター|フィギュア|ぬいぐるみ|'
                   r'アミーボ|amiibo|キーホルダー|Tシャツ|本体|同梱|コントローラー|ジョイコン|Joy-?Con|セーブデータ|代行|輸入版|海外版|北米版|アジア版|欧州版', re.I)


def pk_hw(name, h):
    """商品名から機種を読み取る。その機種のソフトに見えなければ None"""
    n = unicodedata.normalize('NFKC', name)
    if h == 'NS':
        if re.search(r'(?:Switch|スイッチ)\s*2(?!\d)', n, re.I):
            return 'Switch 2'
        return 'Switch' if re.search(r'Switch|スイッチ|\bNSW?\b', n, re.I) else None
    v = re.findall(r'(?:PS|プレイステーション|プレステ|PlayStation)\s*([45])(?!\d)', n, re.I)
    return ' / '.join('PS' + x for x in sorted(set(v), reverse=True)) or None


def pk_match(name, title):
    """商品名がその題名のソフトか。続編（題名のすぐ後に数字が続くもの）や周辺商品は除く"""
    if PK_NG.search(name.replace(title, '')):
        return False
    a, b = norm(name), norm(title)
    i = a.find(b)
    if len(b) < 3 or i < 0:
        return False
    rest = a[i + len(b):]
    return not re.match(r'(?:\d|ii|iv|vi)', rest)


def pk_search(title, h, hw, low):
    """[(店, 商品名, 価格, 中古か, 送料込みか, URL)]"""
    word = 'Switch' if h == 'NS' else 'PS5' if 'PS5' in hw else 'PS4'
    q = re.sub(r'[^\w ]+', ' ', unicodedata.normalize('NFKC', re.sub(r'[™®©]', '', title)), flags=re.U).strip() + ' ' + word
    out = []
    if os.environ.get('YAHOO_CLIENT_ID', '').strip():
        for cond in ('new', 'used'):
            d = get('https://shopping.yahooapis.jp/ShoppingWebService/V3/itemSearch?' + urllib.parse.urlencode(
                {'appid': os.environ['YAHOO_CLIENT_ID'].strip(), 'query': q, 'condition': cond, 'in_stock': 'true', 'sort': '+price',
                 'price_from': low, 'results': 50}), 1.2)
            out += [('Yahoo!ショッピング', (x.get('seller') or {}).get('name', ''), x['name'], int(x['price']), x.get('condition') == 'used',
                     (x.get('shipping') or {}).get('code') == 2, x['url']) for x in d.get('hits', []) if x.get('inStock', True)]
    if os.environ.get('RAKUTEN_APP_ID', '').strip() and os.environ.get('RAKUTEN_ACCESS_KEY', '').strip():
        for shop in ({}, {'shopCode': 'geoonline1'}):
            d = get('https://openapi.rakuten.co.jp/ichibams/api/IchibaItem/Search/20260701?' + urllib.parse.urlencode(
                {'applicationId': os.environ['RAKUTEN_APP_ID'].strip(), 'keyword': q, 'availability': 1, 'sort': '+itemPrice', 'minPrice': low,
                 'hits': 30, 'formatVersion': 2, **shop}), 1.2,
                {'accessKey': os.environ['RAKUTEN_ACCESS_KEY'].strip(), 'Referer': 'https://0021ohfuchi.github.io/'})
            for x in d.get('items') or d.get('Items') or []:
                geo = x.get('shopCode') == 'geoonline1' or bool(shop)
                out.append(('ゲオ（楽天市場店）' if geo else '楽天市場', '' if geo else x.get('shopName', ''), x['itemName'], int(x['itemPrice']),
                            '中古' in x['itemName'], x.get('postageFlag') == 0, x['itemUrl']))
    return out


def add_packages(games, prev, refresh=True):
    old = {i: g for g in prev for i in ids_of(g)}
    for g in games:               # 前に調べた分を引き継ぐ（4日より古いものは捨てる）
        was = next((old[i] for i in ids_of(g) if i in old), None)
        if was and was.get('pkAt') and NOW - was['pkAt'] < 4 * DAY:
            g['pkAt'] = was['pkAt']
            g['offers'] += [o for o in was['offers'] if o.get('pk')]
    todo = [g for g in games if any(o.get('h') and not o.get('pk') for o in g['offers'])]
    done = err = 0
    for g in sorted(todo, key=lambda g: g.get('pkAt', 0))[:PK_MAX] if refresh else []:
        title = re.sub(r'\s*for Nintendo Switch$', '', g['title'])
        found = {}
        try:
            if not re.search(r'デジタル|Digital|Deluxe|デラックス|Bundle|バンドル', title, re.I):
                for h in ('NS', 'PS'):
                    dl = [o for o in g['offers'] if o.get('h') == h and not o.get('pk')]
                    if not dl:
                        continue
                    n = max(o['n'] for o in dl)
                    for s, shop, name, p, used, free, u in pk_search(title, h, dl[0].get('hw', ''), max(300, round(n * .12))):
                        hw = pk_hw(name, h)
                        if not hw or not pk_match(name, title) or p > n * 3:
                            continue
                        k = (s, h, hw, used)
                        if k not in found or p < found[k]['p']:
                            found[k] = {'s': s, 'h': h, 'hw': hw, 'pk': 'used' if used else 'new', 'p': p, 'n': max(p, n), 'u': u, 'y': 1,
                                        **({'shop': shop} if shop else {}), **({'fs': 1} if free else {})}
        except Exception as e:
            err += 1
            # URL にキーが入っているので、エラーは種類だけを記録に残す
            print('パッケージ版:', g['title'], type(e).__name__, getattr(e, 'code', ''), file=sys.stderr)
            if err >= 3 and not done:
                raise RuntimeError('ショップの検索に続けて失敗') from None
            continue
        done += 1
        g['pkAt'] = NOW
        g['offers'] = [o for o in g['offers'] if not o.get('pk')] + list(found.values())
    for g in games:
        g['offers'].sort(key=lambda o: o['p'])
    return done


# ---------- 無料配布 ----------
def epic_free():
    d = get('https://store-site-backend-static.ak.epicgames.com/freeGamesPromotions?locale=ja&country=JP&allowCountries=JP')
    now, soon = [], []
    for e in d['data']['Catalog']['searchStore']['elements']:
        pr = e.get('promotions') or {}
        maps = (e.get('offerMappings') or []) + ((e.get('catalogNs') or {}).get('mappings') or [])
        slug = maps[0].get('pageSlug') if maps else e.get('productSlug')
        slug = re.sub(r'/home$', '', slug) if slug and slug != '[]' else ''
        imgs = {i['type']: i['url'] for i in e.get('keyImages') or []}
        yen = ((e.get('price') or {}).get('totalPrice') or {}).get('originalPrice') or 0
        base = {'title': e['title'], 'store': 'Epic Games', 'exact': 1, 'offer': f"{e['namespace']}-{e['id']}",     # offer … まとめて購入画面に送るときの番号
                'url': 'https://store.epicgames.com/ja/' + (('p/' + slug) if slug else 'free-games')}
        img = imgs.get('OfferImageWide') or imgs.get('DieselStoreFrontWide') or imgs.get('Thumbnail')
        if re.search(r'[ぁ-んァ-ヶ]', e.get('description') or ''):
            base['d'] = brief(e['description'])
        if img:
            base['img'] = img + '?h=270&w=480&resize=1'
        if yen:
            base['yen'] = yen
        for key, dest in (('promotionalOffers', now), ('upcomingPromotionalOffers', soon)):
            for grp in pr.get(key) or []:
                for o in grp['promotionalOffers']:
                    if o['discountSetting']['discountPercentage'] != 0:   # 0 = 無料（「元の価格の0%」）
                        continue
                    st, en = iso(o['startDate']), iso(o['endDate'])
                    if en > NOW:
                        dest.append({**base, 'start': st, 'end': en})
    return now, soon


def steam_free():
    ids = steam_search({'specials': 1, 'maxprice': 'free'}, 50)
    out = []
    for app, x in (steam_items(ids) if ids else {}).items():
        if x['type'] == 0 and x.get('p') == 0 and x.get('n'):
            f = {'title': x['ja'], 'store': 'Steam', 'yen': x['n'], 'url': f'https://store.steampowered.com/app/{app}/',
                 'app': app, 'gn': x['gn'], 'd': x['d']}
            if x.get('img'):
                f['img'] = x['img']
            if x.get('e'):
                f['end'], f['exact'] = x['e'], 1
            out.append(f)
    return out


STORE_NAMES = {'epicgames': 'Epic Games', 'epicgamesstore': 'Epic Games', 'itchio': 'itch.io', 'steam': 'Steam', 'gog': 'GOG',
               'indiegala': 'IndieGala', 'stove': 'STOVE'}


def gamerpower_free(rate):
    out, found = [], {}
    for h, platform in (('PC', 'pc'), ('PS', 'ps5'), ('PS', 'ps4'), ('NS', 'switch'), ('XB', 'xbox-series-xs'), ('XB', 'xbox-one')):
        r = get('https://www.gamerpower.com/api/giveaways?type=game&platform=' + platform, .5)
        for x in r if isinstance(r, list) else []:    # 配布が無いときは一覧ではなくメッセージが返る
            found.setdefault(x['id'], (h, x))
    for h, x in found.values():
        if x.get('status') != 'Active':
            continue
        m = re.match(r'^(.*?)\s*\(([^()]*)\)\s*((?:\w+\s+)?Key\s+)?Giveaway\s*$', x['title'], re.I)
        title = m[1] if m else re.sub(r'\s*Giveaway\s*$', '', x['title'], flags=re.I)
        store = m[2] if m else ''
        f = {'title': title, 'store': STORE_NAMES.get(norm(store), store or 'その他'), 'url': x['open_giveaway_url'],
             'img': x['thumbnail'], 'gp': 1}
        if h != 'PC':
            f['h'] = h
        if re.search(r'\bkey\b', x['title'], re.I):
            f['key'] = 1             # キー配布は、会員登録やポイントなどの条件が付くことが多い
        w = re.match(r'\$([\d.]+)', x.get('worth') or '')
        if w:
            f['yen'], f['about'] = round(float(w[1]) * rate), 1
        if re.match(r'\d{4}-', x.get('end_date') or ''):
            f['end'] = int(datetime.strptime(x['end_date'], '%Y-%m-%d %H:%M:%S').replace(tzinfo=timezone.utc).timestamp())
            if f['end'] < NOW:
                continue
        out.append(f)
    return out


def merge_free(lists, prev):
    """正確な情報（Epic・Steam 公式）を先に入れ、同じゲーム・同じストアの重複は足りない項目だけ補う"""
    seen, out = {}, []
    first = {(norm(f['title']), f['store']): f.get('since') for f in prev}
    for f in [f for li in lists for f in li]:
        k = (norm(f['title']), f['store'])
        if k in seen:
            for a in ('yen', 'about', 'img', 'd', 'gn', 'app'):
                if a in f and a not in seen[k] and not (a == 'about' and 'yen' in seen[k] and seen[k]['yen'] != f.get('yen')):
                    seen[k][a] = f[a]
            continue
        seen[k] = f
        f['since'] = first.get(k) or NOW
        out.append(f)
    out.sort(key=lambda f: f.get('end') or 9e12)
    return out


def describe_free(free, prev, games):
    """無料のゲームに、ジャンル・説明・Steam の番号を付ける。同じゲームが価格の一覧に無ければ Steam で探す"""
    old = {(norm(f['title']), f['store']): f for f in prev}
    by = {same(t): g for g in games for t in (g['title'], g.get('ja')) if t}
    asked = 0
    for f in free:
        g, was = by.get(same(f['title'])), old.get((norm(f['title']), f['store'])) or {}
        for src in (g or {}, was):
            for k in ('app', 'gn', 'd'):
                if src.get(k):
                    f.setdefault(k, src[k])
        if was.get('q'):
            f['q'] = 1                  # 前に探した
        if f.get('app') or f.get('q') or f.get('h') or asked >= 40:
            continue
        asked += 1
        f['q'] = 1
        q = {'term': re.sub(r'[™®©]', '', f['title']), 'category1': 998, 'cc': 'jp', 'l': 'english', 'json': 1, 'start': 0, 'count': 10}
        for i in get('https://store.steampowered.com/search/results/?' + urllib.parse.urlencode(q), 1).get('items') or []:
            m = re.search(r'/apps/(\d+)/', i.get('logo', ''))
            if m and norm(i.get('name')) == norm(f['title']):
                x = steam_items([int(m[1])]).get(int(m[1]))
                if x and not x.get('adult'):
                    f['app'], f['gn'] = int(m[1]), x['gn']
                    if x['d']:
                        f['d'] = x['d']
                break


def add_info(games):
    """ジャンルと説明を info-deals.json にまとめる。Switch と PlayStation は商品ページを1回だけ開いて調べる"""
    info = load_json('info-deals.json', {})
    day = NOW // DAY
    todo = {'ns': [], 'ps': []}
    for g in games:
        d = g.pop('d', '')
        if d and g.get('gn'):
            k = 'a%s' % g['app'] if g.get('app') else 'x' + g['xb'] if g.get('xb') else None
            if k:
                info[k] = [g['gn'], d, day]
                continue
        if g.get('ns'):
            todo['ns'].append((f"n{g['ns']}", lambda i=g['ns']: ns_info(i)))
        elif g.get('ps'):
            todo['ps'].append((f"p{g['ps']}", lambda i=g['ps']: ps_info('product/' + i)))
    for k, name in (('ns', 'Nintendo'), ('ps', 'PlayStation')):
        fill_info(info, todo[k], INFO_MAX, name)
    live = set()
    for g in games:
        for k in (f"a{g.get('app')}", f"n{g.get('ns')}", f"p{g.get('ps')}", f"x{g.get('xb')}"):
            if k in info:
                live.add(k)
                g['gn'] = g.get('gn', 0) | info[k][0]
                if len(info[k]) < 3 or day - info[k][2] > 7:
                    info[k] = info[k][:2] + [day]
    save_rows('info-deals.json', {k: v for k, v in info.items() if k in live or len(v) > 2 and day - v[2] < 60})


def add_history(games):
    """ストアごとの価格を記録する。S=Steam G=GOG N=Nintendo P=PlayStation X=Xbox K=パッケージ新品 W=海外ストアの最安（円換算）"""
    hist = load_json('history-deals.json', {})
    seen = set()
    for g in games:
        now = {}
        for o in g['offers']:
            if o.get('pk'):
                k = 'K' if o['pk'] == 'new' else None
            else:
                k = {'NS': 'N', 'PS': 'P', 'XB': 'X'}.get(o.get('h')) or {'Steam': 'S', 'GOG': 'G'}.get(o['s'] if o.get('y') else '') or 'W'
            if k and (k not in now or o['p'] < now[k]['p']):
                now[k] = o
        for k, o in now.items():
            i = {'N': f"n{g.get('ns')}", 'P': f"p{g.get('ps')}", 'X': f"x{g.get('xb')}"}.get(k) or next(a + str(g[b]) for a, b in (('a', 'app'), ('n', 'ns'), ('p', 'ps'), ('x', 'xb'), ('g', 'id')) if g.get(b))
            key = f'{i}|{k}'
            seen.add(key)
            last = (hist.get(key) or [0, 0])[-1]
            # 海外の価格は為替だけでも毎回少し動くので、3%より小さい動きは記録しない
            if k == 'W' and last > 0 and abs(o['p'] - last) < last * .03:
                continue
            record(hist, key, o['p'])
    for key in hist:
        if key not in seen:
            record(hist, key, -1)
    save_rows('history-deals.json', hist)


def main():
    try:
        with open(OUT, encoding='utf-8') as fp:
            data = json.load(fp)
    except (OSError, ValueError):
        data = {}
    ok = data.setdefault('ok', {})    # 取得元ごとの、最後に成功した時刻
    failed = []

    def run(name, fn, default):
        try:
            r = fn()
            ok[name] = NOW
            return r
        except Exception as e:
            failed.append(name)
            print(f'{name}: 取得できませんでした: {e!r}', file=sys.stderr)
            return default

    data['rate'] = run('rate', lambda: round(get('https://open.er-api.com/v6/latest/USD')['rates']['JPY'], 2), data.get('rate'))
    if not data['rate']:
        sys.exit('為替レートが取れず、前回の値も無い')

    prev = data.get('free', [])
    live = [f for f in prev if not f.get('end') or f['end'] > NOW]
    epic = run('epic', epic_free, None)
    now, soon = epic if epic else ([f for f in live if f.get('exact') and f['store'] == 'Epic Games'], data.get('soon', []))
    steam = run('steamFree', steam_free, [f for f in live if f['store'] == 'Steam' and not f.get('gp')])
    gp = run('gamerpower', lambda: gamerpower_free(data['rate']), [f for f in live if f.get('gp')])
    old = data.get('games', [])
    pc = run('games', lambda: build_pc(data['rate']), None)
    ns, ns_free = run('switch', nintendo, None) or (split(old, 'NS'), [f for f in live if f['store'] == 'Nintendo Store'])
    ps, ps_free = run('playstation', playstation, None) or (split(old, 'PS'), [f for f in live if f['store'] == 'PlayStation Store'])
    xb, xb_free = run('xbox', xbox, None) or (split(old, 'XB'), [f for f in live if f['store'] == 'Xbox' and not f.get('gp')])
    data['games'] = merge_games([pc if pc is not None else split(old, 'PC'), ns, ps, xb], old)
    keys = [k for k in ('YAHOO_CLIENT_ID', 'RAKUTEN_APP_ID') if os.environ.get(k, '').strip()]
    if keys:
        run('package', lambda: add_packages(data['games'], old), None)
    else:
        add_packages(data['games'], old, refresh=False)
    data['pk'] = [k.split('_')[0].lower() for k in keys]
    data['free'] = merge_free([now, steam, ns_free, ps_free, xb_free, gp], prev)
    run('describe', lambda: describe_free(data['free'], prev, data['games']), None)
    run('info', lambda: add_info(data['games']), None)
    for g in data['games']:
        g.pop('d', None)
    run('history', lambda: add_history(data['games']), None)
    data['soon'] = sorted(soon, key=lambda f: f['start'])
    data['updated'] = NOW

    if len(set(failed) - {'package', 'describe', 'info', 'history'}) == 8:
        sys.exit('すべての取得元で失敗したので、書き換えない')
    with open(OUT, 'w', encoding='utf-8') as fp:
        json.dump(data, fp, ensure_ascii=False, separators=(',', ':'))
        fp.write('\n')
    print(f"無料 {len(data['free'])} 本 / 価格 {len(data['games'])} 本 / 1ドル {data['rate']} 円 / 失敗: {failed or 'なし'}")


if __name__ == '__main__':
    main()
