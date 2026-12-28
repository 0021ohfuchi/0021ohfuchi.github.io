# 「GAME PRICE CHECKER」（/gamepricechecker/）の検索に使う、セール中でないものも含めた全作品の一覧を作る。
# gamepricechecker/catalog-ns.json（Switch）・catalog-ps.json（PlayStation）・catalog-pc.json（Steam の人気作と、ほかのストアにもある作品）・catalog-st.json（Steam の残り全部）・catalog-xb.json（Xbox）・catalog-gog.json（GOG）・catalog-ep.json（Epic Games）・catalog-it.json（itch.io の人気作）・catalog-ov.json（海外ストア）に書く。
# 作品の説明は info/、価格の記録は history/ に、64個に分けて書く（ページでは開いた作品の分だけ読み込む）。
# GitHub Actions（.github/workflows/gamepricechecker-catalog.yml）が、毎週1回は full、ほかの日は prices で実行する。
#   full   … 各ストアの全ページを開いて、作品の一覧と価格を作り直す（1時間ほど）
#   prices … 毎日の更新。Xbox はセール中のものだけを調べ直し、ほかは一覧ごと作り直す
# 1作品 = [id, 題名, 価格, 通常価格, セール終了(無ければ0), 画像, 機種, ジャンル, 発売日, 評価(%), 評価の数]。発売日 -1 は発売前。並びは各ストアの人気順。
# 通常価格も 0 のものは、もともと無料のゲーム。Epic と itch.io だけはドル価格（小数）で、ページ側で円に換算する
# 発売日 = エポックからの日数。Switch は評価が公開されておらず、発売日も一覧の「新しい順」の位置から推定する。Steam だけ、最後に英語の題名が付く（日本語と違うとき）
import base64, html, json, os, re, sys, threading, time, urllib.parse
from fetch_game_deals import get, chunks, iso, day_of, snap_links, ps_price, steam_items, steam_item, steam_query, steam_names, STEAM_DATA, brief, NOW, DAY, CS, \
    norm, same, ps_parse, genres, XB_SALE, ns_info, ps_page, fill_info, record, load_json, save_rows, xbox_browse, xbox_item

INFO = {}            # 今回わかった説明
ADULT = set()        # 今回見つけた、Steam で成人向けの印が付いた作品の番号
RESET = set()        # 価格を通常版のものに直した作品。別の版の価格で付けた記録を捨てる
SHARDS = 64
DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'gamepricechecker')
PS_ED = int(os.environ.get('PS_ED') or 600)     # PlayStation の、版ごとの価格を確かめるために開くページの数（1回の実行で）
XB_CLICKS = 760      # Xbox の一覧で「もっと表示する」を押す回数の上限（1回25件）
INFO_N = {'ns': int(os.environ.get('INFO_NS') or 400), 'ps': int(os.environ.get('INFO_PS') or 200)}   # 説明とジャンルを調べる本数（1回の実行で、人気順）
IMG_N = 3000         # 一覧のファイルに画像を入れる本数。それより後ろの作品の画像は img/ に500本ずつ分けて、表示するときに読む
IMG_CHUNK = 500
GIF = base64.b64decode('R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7')
PAUSE = .7           # ストアに負担をかけないための、1ページごとの待ち時間（秒）
NS_IMG = 'https://store-jp.nintendo.com/dw/image/v2/BFGJ_PRD/on/demandware.static/-/Sites-all-master-catalog/ja_JP/'
PS_IMG = 'https://image.api.playstation.com/'
XB_IMG = 'https://store-images.s-microsoft.com/image/'
PC_IMG = 'https://shared.fastly.steamstatic.com/store_item_assets/steam/apps/'


def load(name):
    try:
        with open(os.path.join(DIR, f'catalog-{name}.json'), encoding='utf-8') as fp:
            d = json.load(fp)
            d['items'] = [i + [0] * (11 - len(i)) for i in d['items']]
            for n in range(IMG_N, len(d['items']), IMG_CHUNK):      # 分けておいた画像を戻す
                for i, img in zip(d['items'][n:n + IMG_CHUNK], load_json(f'img/{name}-{n // IMG_CHUNK:02d}.json', [])):
                    i[5] = i[5] or img
            return d
    except (OSError, ValueError):
        return {'at': 0, 'items': []}


def save(name, items):
    known = {i[0]: i for i in load(name)['items']}
    none = [0] * 11
    # 前に調べたジャンル・画像・発売日・評価は引き継ぐ
    items = [[*i[:5], i[5] or known.get(i[0], none)[5] or '', i[6], *((i[n] if n < len(i) else 0) or known.get(i[0], none)[n] for n in range(7, 11)), *i[11:]] for i in items]
    write(name, items)


def write(name, items, at=None):
    os.makedirs(os.path.join(DIR, 'img'), exist_ok=True)
    for n in range(IMG_N, len(items), IMG_CHUNK):
        with open(os.path.join(DIR, 'img', f'{name}-{n // IMG_CHUNK:02d}.json'), 'w', encoding='utf-8') as fp:
            fp.write(json.dumps([i[5] for i in items[n:n + IMG_CHUNK]], separators=(',', ':')).replace('","', '",\n"') + '\n')
    items = [i if n < IMG_N else [*i[:5], '', *i[6:]] for n, i in enumerate(items)]
    with open(os.path.join(DIR, f'catalog-{name}.json'), 'w', encoding='utf-8') as fp:
        rows = ',\n'.join(json.dumps(i, ensure_ascii=False, separators=(',', ':')) for i in items)
        fp.write(f'{{"at":{at or NOW},"items":[\n{rows}\n]}}\n')
    print(f'{name}: {len(items)} 本')


def crawl(url, link, count_re, per_page, on_page):
    """全ページを順に開き、on_page(読み上げ用テキスト, {リンク先: 画像}) を呼ぶ。読めたページの割合を返す"""
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch()
        # 縦に長い画面で開くと、下の方の画像の URL も最初から入る。画像そのものは読み込まない
        page = b.new_page(locale='ja-JP', timezone_id='Asia/Tokyo', viewport={'width': 1280, 'height': 7000})
        # 読み込みを失敗させると画像の枠ごと消えるストアがあるので、1ピクセルの画像を返す
        page.route('**/*', lambda r: r.fulfill(content_type='image/gif', body=GIF) if r.request.resource_type == 'image'
                   else r.abort() if r.request.resource_type in ('media', 'font') else r.continue_())
        n, last, ok, bad = 1, 1, 0, 0
        while n <= last:
            for t in range(3):
                try:
                    page.goto(url(n), wait_until='domcontentloaded', timeout=60000)
                    page.wait_for_selector(link, state='attached', timeout=30000)
                    page.wait_for_timeout(400)
                    snap = page.locator('main').first.aria_snapshot()
                    if n == 1:
                        m = re.search(count_re, snap)
                        last = -(-int(m[1].replace(',', '')) // per_page)
                        print(url(1), '全', m[1], '件', last, 'ページ', flush=True)
                    imgs = page.evaluate("""sel => Object.fromEntries([...document.querySelectorAll(sel)].map(a => {
                        const src = [...(a.closest('li') || a).querySelectorAll('img')].map(i => i.currentSrc || i.src).filter(x => x.startsWith('https://'));
                        return [a.getAttribute('href'), src.pop() || ''];
                    }))""", link)
                    on_page(snap, imgs)
                    ok += 1
                    break
                except Exception as e:
                    if t == 2:
                        bad += 1
                        print('読めないページ:', url(n), repr(e)[:150], file=sys.stderr, flush=True)
                        if n == 1 or bad > 30:
                            raise RuntimeError('ページを読めない') from None
                    time.sleep(3 * (t + 1))
            if n % 100 == 0:
                print(url(n).split('/')[2], n, '/', last, flush=True)
            n += 1
            time.sleep(PAUSE)
        b.close()
    return ok / last


def keep_missing(new, old, rate):
    """読めなかったページがあるときは、前回あった作品を消さずに残す"""
    if rate < 1:
        seen = {i[0] for i in new}
        new += [i for i in old if i[0] not in seen]
    return new


# ---------- Switch ----------
def ns_prices(items):
    price = {}
    for part in chunks([i[0] for i in items], 50):
        d = get('https://api.ec.nintendo.com/v1/price?country=JP&lang=ja&ids=' + ','.join(map(str, part)), .6)
        price.update({p['title_id']: p for p in d['prices']})
    out = []
    for i in items:
        p = price.get(i[0]) or {}
        if p.get('sales_status') not in ('onsale', 'preorder') or not p.get('regular_price'):
            continue          # 販売が終わったもの・まだ買えないもの
        d = p.get('discount_price')
        n = int(p['regular_price']['raw_value'])
        if p['sales_status'] == 'preorder':
            i = [*i[:8], -1, *i[9:]]        # -1 = 発売前
        out.append([i[0], i[1], int(d['raw_value']) if d else n, n, iso(d['end_datetime']) if d and d.get('end_datetime') else 0, *i[5:]])
    return out


def ns_list(order):
    """Nintendo Store の一覧を最後まで読む。1ページ18本の商品の情報が、ページの中に JSON で入っている"""
    out, dec, bad = {}, json.JSONDecoder(), 0
    for n in range(1, 1600):
        try:
            h = get(f'https://store-jp.nintendo.com/list/software/?srule={order}&page={n}', .45, text=True)
            i = h.index('"resultProducts":') + 17
            rows = dec.raw_decode(re.sub(r':undefined(?=[,}])', ':null', h[i:]))[0]
        except Exception as e:
            bad += 1
            print('読めないページ:', order, n, repr(e)[:100], file=sys.stderr, flush=True)
            if n == 1 or bad > 20:
                raise RuntimeError('Nintendo Store の一覧を読めない') from None
            continue
        new = [x for x in rows if x['id'] not in out]
        if not new:
            break
        for x in new:
            out[x['id']] = (x, n)
        if n % 200 == 0:
            print('ns', order, n, flush=True)
    print('ns', order, len(out), '本', '読めないページ', bad, flush=True)
    return out, bad


def ns_days():
    """「新しい順」の何ページ目かと、そのページの作品の販売開始日から、全作品の発売日を推定する"""
    found, _ = ns_list('new-arrival')
    pages = {}
    for i, (x, n) in found.items():
        if re.fullmatch(r'7001\d{10}', i):
            pages.setdefault(n, []).append(int(i))
    last = max(pages)
    marks = []
    for n in [*range(1, 40), *range(40, 60, 3), *range(60, 200, 10), *range(200, last, 25), last]:
        if n not in pages:
            continue
        # 先頭の10ページほどは予約中・発売前の作品なので、買えるものだけを見る
        sale = {p['title_id'] for p in get('https://api.ec.nintendo.com/v1/price?country=JP&lang=ja&ids=' + ','.join(map(str, pages[n])), .4)['prices']
                if p.get('sales_status') == 'onsale'}
        ds = []
        for i in [i for i in pages[n] if i in sale][:4]:
            try:
                m = re.search(r'"validFrom":\{"default":"(\d{4}-[^"]+)"', get(f'https://store-jp.nintendo.com/item/software/D{i}', .45, text=True))
                if m:
                    ds.append(day_of(iso(m[1])))
            except Exception:
                pass
        if ds:                 # ページの公開日は発売日より前のことがあるので、いちばん遅い日を使う
            marks.append([n, min(max(ds), day_of(NOW))])
    for a, b in reversed(list(zip(marks, marks[1:]))):      # 前のページほど新しいはずなので、そろえる
        a[1] = max(a[1], b[1])
    print('ns 発売日の目印', marks[:4], '…', marks[-2:])
    out = {}
    for i, (x, n) in found.items():
        if not i.isdigit():
            continue
        a = max((m for m in marks if m[0] <= n), default=marks[0])
        b = min((m for m in marks if m[0] >= n), default=marks[-1])
        out[int(i)] = a[1] if a[0] == b[0] else round(a[1] + (b[1] - a[1]) * (n - a[0]) / (b[0] - a[0]))
    return out


def ns_full():
    found, bad = ns_list('most-popular')
    try:
        days = ns_days()
    except Exception as e:
        days = {}
        print('ns: 発売日は前回のまま:', repr(e)[:200], file=sys.stderr)
    items = []
    for i, (x, _) in found.items():
        if not re.fullmatch(r'70(?:01|07)\d{10}', i):       # 7001 = ソフト、7007 = ソフトセット。パッケージ版だけの商品は除く
            continue
        img = ((x.get('imageUrl') or {}).get('squareHeroBanner') or '').split('?')[0]
        tags = [t['displayName'] for t in x.get('displayTags') or [] if (t.get('link') or '')[-4:].isdigit() and (int(t['link'][-4:]) <= 39 or t['link'][-4:] in ('0053', '0054'))]
        items.append([int(i), x['name'], 0, 0, 0, img[len(NS_IMG):] if img.startswith(NS_IMG) else '',
                      (2 if x.get('productClassCode') == 'BEE' else 1) + (4 if i.startswith('7007') else 0), genres(tags), days.get(int(i), 0), 0, 0])
    if len(items) < 10000:
        raise RuntimeError(f'Nintendo Store の一覧が {len(items)} 本しか読めない')
    save('ns', ns_prices(keep_missing(items, load('ns')['items'], 0 if bad else 1)))


# ---------- PlayStation ----------
def ps_full():
    items, seen = [], set()

    def page(snap, imgs):
        for name, href, lines in snap_links(snap):
            m = re.search(r'/concept/(\d+)', href)
            if not m or int(m[1]) in seen:
                continue
            p = ps_price(lines)
            if not p:
                continue
            seen.add(int(m[1]))
            img = (imgs.get(href) or '').split('?')[0]
            img = img[len(PS_IMG):] if img.startswith(PS_IMG) else ''
            items.append([int(m[1]), re.sub(r'\s*[-‐–]?\s*[(（]?\s*PS4\s*[&＆/]\s*(?:PS)?5\s*[)）]?\s*$', '', name), p[0], p[1], 0, img, 0, 0, 0, 0, 0])
    rate = crawl(lambda n: f'https://store.playstation.com/ja-jp/pages/browse/{n}',
                 'main a[href*="/concept/"]', r'結果([\d,]+)件', 24, page)
    print('画像', sum(1 for i in items if i[5]), '本')
    save('ps', keep_missing(items, load('ps')['items'], rate))
    ps_fix()


def ps_standard(h):
    """作品ページから、通常版の [価格, 通常価格, セール終了, 商品 ID]。見つからなければ None"""
    cache = {}
    for m in re.findall(r'<script[^>]*type="application/json"[^>]*>(.*?)</script>', h, re.S):
        try:
            for k, v in (json.loads(m).get('cache') or {}).items():
                if isinstance(v, dict):
                    cache.setdefault(k, {}).update(v)
        except (ValueError, AttributeError):
            pass
    std = lambda p: p.get('storeDisplayClassification') == 'FULL_GAME' and (p.get('edition') or {}).get('type') != 'PREMIUM'
    first = next(((v.get('defaultProduct') or {}).get('__ref', '')[8:] for k, v in cache.items() if k.startswith('Concept:') and v.get('defaultProduct')), '')
    found = {}
    for k, v in cache.items():
        pr = v.get('price') or {}
        m = re.match(r'GameCTA:[^:]*:[^:]*:([\w-]+?_00-\w{16})', k)
        # PlayStation Plus の加入者だけの価格（ゲームカタログ・体験・追加割引）は除く
        if not m or pr.get('serviceBranding') != ['NONE'] or pr.get('currencyCode') != 'JPY' or pr.get('isTiedToSubscription') or not pr.get('basePriceValue'):
            continue
        p = cache.get('Product:' + m[1]) or {}
        if p.get('topCategory') == 'GAME' and not re.search(r'part (?:one|1)\b|パート ?1|starter', f"{p.get('name')} {(p.get('edition') or {}).get('name')}", re.I):
            e = int(pr['endTime']) // 1000 if pr.get('endTime') and pr['discountedValue'] < pr['basePriceValue'] else 0
            found[m[1]] = (not std(p), not re.search(r'standard|スタンダード|通常版', (p.get('edition') or {}).get('name') or '', re.I), m[1] != first and std(cache.get('Product:' + first) or {}), pr['basePriceValue'], pr['discountedValue'], e, m[1])
    if not found:
        return None
    _, _, _, n, p, e, i = min(found.values())
    return [p, n, e, i]


def ps_fix():
    """一覧に出る価格は、作品ページで最初に選ばれている版のもの（デラックス版のことがある）なので、通常版の価格に直す。
    ps-edition.json = {作品: [一覧の通常価格, 調べた日, 価格, 通常価格, セール終了, 商品 ID]}"""
    d, known, today = load('ps'), load_json('ps-edition.json', {}), NOW // DAY
    other = {}
    for s in ('xb', 'ns', 'pc', 'gog'):
        for i in load(s)['items']:
            for t in {i[1], i[11] if len(i) > 11 and i[11] else i[1]} if i[3] else ():
                k = same(t)
                other[k] = min(other.get(k, 9e9), i[3])
    todo = []
    for rank, i in enumerate(d['items']):
        k = known.get(str(i[0]))
        if not i[3] or len(i) > 11 and i[11]:        # もともと無料のもの・すでに直したもの
            continue
        if k and k[0] == i[3]:
            if k[3] != i[3]:
                todo.append((0, rank, i))            # 版が違うとわかっている … セールが変わるので毎回見る
            elif today - k[1] > 45 and rank < 1000:
                todo.append((3, rank, i))
        elif i[3] > other.get(same(i[1]), 9e9) * 1.02:
            todo.append((1, rank, i))                # ほかのストアより高い … 別の版の疑い
        else:
            todo.append((2, rank, i))
    todo.sort(key=lambda t: t[:2])
    n = bad = fixed = 0
    for kind, _, i in todo:
        k = was = known.get(str(i[0]))
        if n < PS_ED and bad < 5:
            n += 1
            try:
                h = get(f'https://store.playstation.com/ja-jp/concept/{i[0]}', .6, text=True)
                r = ps_standard(h)
                known[str(i[0])] = k = [i[3], today, *(r or [i[2], i[3], 0, ''])]
                v = ps_parse(h)                      # 同じページから、発売日や評価もわかる
                i[7], i[8:11] = v[0] or i[7], v[2:5]
                INFO[f'c{i[0]}'] = v[1]
                bad = 0
            except Exception as e:
                bad += 1
                print('ps 版:', i[0], repr(e)[:120], file=sys.stderr)
        if k and k[0] == i[3] and k[3] != i[3]:
            fixed += 1
            if not was or was[3] != k[3]:
                RESET.add(f'c{i[0]}')
            over = k[4] and k[4] < NOW
            i[2:5] = [k[3] if over else k[2], k[3], 0 if over else k[4]]
            i[11:] = [k[5]]
    print('ps: 版を調べた数', n, '/ 残り', max(0, len(todo) - n), '/ 通常版に直した数', fixed, flush=True)
    save_rows('ps-edition.json', known)
    write('ps', d['items'], d['at'])


# ---------- PC（Steam） ----------
STEAM_REST = {}      # catalog-st.json に入れた作品 {番号: 価格}


def pc_full():
    """Steam のゲームを全部（14万本ほど）。よく遊ばれているもの・ほかのストアにもあるものは catalog-pc.json、
    残りは catalog-st.json（検索したときだけ読む）に入れる。残りの1作品 = [番号, 題名, 価格, 通常価格, セール終了, ジャンル, 発売日, 評価(%), 評価の数, 印(1 = 成人向け / 2 = 画像の場所が img/st-NNN.json にある), 英語の題名(違うとき)]"""
    found = {}
    for kind in ({'released_only': True}, {'coming_soon_only': True}):
        for x in steam_query(2, STEAM_DATA, **kind) if 'released_only' in kind else steam_query(12, STEAM_DATA, limit=8000, **kind):
            it = steam_item(x)
            if it and it['type'] == 0 and 'p' in it and (it['n'] or 'released_only' in kind):      # 発売前のものは、予約の価格があるものだけ
                found.setdefault(x['appid'], it)
        print('pc:', *kind, len(found), '本', flush=True)
    if len(found) < 100000:
        raise RuntimeError(f'Steam の一覧が {len(found)} 本しか読めない')
    apps = {v[1] for v in load_json('ov-prices.json', {}).values()} | {i[6] for i in load('ep')['items']}
    more = sorted(({i[0] for i in load('pc')['items']} | apps) - set(found) - {0})      # 一覧に出てこないが、前に見つけたもの・ほかのストアの記録にあるもの
    found.update({a: x for a, x in steam_items(more).items() if x['type'] == 0 and 'p' in x})
    print('pc: 一覧に無いもの', len(more), '→', len(found), '本', flush=True)
    rank = {}
    for x in steam_query(12, released_only=True, limit=60000):
        rank.setdefault(x['appid'], len(rank))
    for n, x in enumerate(steam_query(12, coming_soon_only=True, limit=3000)):       # 予約中のものは、人気順のあいだに混ぜる
        rank.setdefault(x['appid'], n * 8 + 40)
    en, en_d = {}, {}
    for x in steam_query(2, {'include_basic_info': True}, 'english', released_only=True):
        if x.get('name'):
            en[x['appid']] = x['name']
            en_d[x['appid']] = brief((x.get('basic_info') or {}).get('short_description'), 300)
    if len(en) < 100000:
        raise RuntimeError(f'Steam の英語の題名が {len(en)} 本しか読めない')
    other = {}           # ほかのストアにある題名 → 通常価格（円）。0 = 比べられない
    for s in ('ns', 'ps', 'xb', 'gog', 'ep', 'it'):
        for i in load(s)['items']:
            for t in {i[1], i[11] if s == 'ep' and len(i) > 11 and i[11] else i[1]} if i[3] else ():
                other.setdefault(same(t), []).append(0 if s in ('ep', 'it') else i[3])
    items, rest, img = [], [], {}
    for app, x in found.items():
        jp, cnt, free, r = bool(re.search(r'[ぁ-んァ-ヶ]', x['ja'] + x['d'])), x['rv'][1], not x['n'], rank.get(app, 10 ** 6)      # jp = 日本語で紹介されている
        name = en.get(app) if en.get(app) and norm(en[app]) != norm(x['ja']) else None
        # 同じ題名の作品がほかのストアにある（知られていない作品は、価格が大きく違えば別のゲームとみなす）
        twin = not free and any(cnt >= 100 or not n or n <= x['n'] * 3 and x['n'] <= n * 3 for t in {x['ja'], name or x['ja']} for n in other.get(same(t), ()))
        path = (x.get('img') or '').split('?')[0]
        path = path[len(PC_IMG):] if path.startswith(PC_IMG) else ''
        if (cnt >= 1000 or jp and cnt >= 100 or r < 3000) if free else (cnt >= 200 or jp and cnt >= 30 or r < 8000 or twin or app in apps):
            items.append([app, x['ja'], x['p'], x['n'], x.get('e', 0), path, int(x['adult']), x['gn'], x['day'], *x['rv']] + ([name] if name else []))
            INFO[f'a{app}'] = x['d']
        else:
            far = bool(path) and path != f'{app}/header.jpg'
            if far:
                img.setdefault(app // 10 % 500, {})[app] = path
            rest.append([app, x['ja'], x['p'], x['n'], x.get('e', 0), x['gn'], x['day'], *x['rv'], int(x['adult']) + 2 * far] + ([name] if name else []))
            if x['n']:
                STEAM_REST[app] = x['p']
    items.sort(key=lambda i: (rank.get(i[0], 10 ** 6), -i[10]))
    save('pc', items)
    texts = {f'{n:02d}': {} for n in range(SHARDS)}      # 英語表示で使う、英語の説明（info-en/）
    for i in items:
        if en_d.get(i[0]):
            texts[shard(f'a{i[0]}')][f'a{i[0]}'] = en_d[i[0]]
    for n, d in texts.items():
        save_rows(f'info-en/{n}.json', d)
    rest.sort()
    with open(os.path.join(DIR, 'catalog-st.json'), 'w', encoding='utf-8') as fp:
        rows = ',\n'.join(json.dumps(i, ensure_ascii=False, separators=(',', ':')) for i in rest)
        fp.write(f'{{"at":{NOW},"items":[\n{rows}\n]}}\n')
    for n in range(500):
        save_rows(f'img/st-{n:03d}.json', img.get(n, {}))
    print('pc: 検索用の残り', len(rest), '本 / 成人向けの印', sum(i[6] for i in items), '+', sum(i[9] & 1 for i in rest), '本', flush=True)


# ---------- GOG ----------
GOG_IMG = 'https://images.gog-statics.com/'
GOG_GENRES = [(r'role-playing|rpg', 1), (r'shooter|fps', 2), (r'fighting', 4), (r'racing', 8), (r'sport', 16), (r'music|rhythm', 32), (r'horror', 64),
              (r'puzzle', 128), (r'strategy|tactical|4x', 256), (r'simulat|managerial|building', 512), (r'card|board|party|chess', 1024),
              (r'visual novel|romance', 2048), (r'adventure|point-and-click', 4096), (r'action|platformer|arcade|metroidvania|roguelike', 8192)]


def gog_full():
    """GOG のゲーム（本編とセット）を全部。1ページ100本、人気順。日本円の価格"""
    items, seen, page, last = [], set(), 1, 1
    while page <= min(last, 100):
        d = get('https://catalog.gog.com/v1/catalog?' + urllib.parse.urlencode(
            {'limit': 100, 'page': page, 'order': 'desc:trending', 'productType': 'in:game,pack', 'countryCode': 'JP', 'currencyCode': 'JPY', 'locale': 'en-US'}), .8)
        last = d['pages']
        for x in d['products']:
            pr = x.get('price') or {}
            if x['slug'] in seen or (pr.get('finalMoney') or {}).get('currency') != 'JPY':
                continue
            seen.add(x['slug'])
            words = ' '.join(g['name'] for g in (x.get('genres') or []) + (x.get('tags') or [])).lower()
            day = re.match(r'(\d{4})\.(\d\d)\.(\d\d)', x.get('releaseDate') or '')
            img = x.get('coverHorizontal') or ''
            items.append([x['slug'], x['title'], round(float(pr['finalMoney']['amount'])), round(float(pr['baseMoney']['amount'])), 0,
                          re.sub(r'\.\w+$', '', img[len(GOG_IMG):]) if img.startswith(GOG_IMG) else '',
                          int(any(g['name'] in ('NSFW', 'Hentai', 'Eroge') for g in x.get('tags') or [])),      # 機種のところは、成人向けの印に使う
                          sum(b for w, b in GOG_GENRES if re.search(w, words)) or (1 << 14 if words else 0),
                          day_of(iso('-'.join(day.groups()) + 'T00:00:00+00:00')) if day else 0, 0, 0])
        page += 1
    if len(items) < 3000:
        raise RuntimeError(f'GOG の一覧が {len(items)} 本しか読めない')
    save('gog', items)


# ---------- Epic Games ----------
EP_RANGE = (0, 1, 2, 3, 4, 5, 7, 10, 13, 17, 25, 35, 50)      # 1回の検索で3000件までしか見られないので、価格で分ける
ADDON = re.compile(r'\b(?:soundtrack|ost|music|artbook|art book|season (?:pass|\d+)|(?:year|battle|season|expansion|friends?) ?\d* pass|expansions?|dlc|skins?|upgrade|add-?ons?|costumes?|outfits?|attire|'
                   r'coins?|credits|currency|points|gems|crystals|krystals|platinum|gold bars|ranks|cosmetics?|packs?|wallpapers?|kit|card backs?|characters?|material|modding|mod tool|tier|emotes?|vehicles?|toricoins|creators|offer|accessory|items?|colorful)\b|points_|\(\d+ bonus|^\d{3,}\b', re.I)
WHOLE = re.compile(r'\b(?:edition|collection|complete|goty|game of the year|trilogy|remaster(?:ed)?|deluxe|ultimate|premium|bundle)\b', re.I)


def ep_game(t, heads, often):
    # Steam の番号が無い商品は題名だけが頼りなので、追加コンテンツらしいものを除く
    if re.search(r'\b(?:cosmetic|skin|costume|outfit|upgrade|music|event bundle|radio bundle|premium account|subscription|seasonal box|cubes|army set)\b', t, re.I):
        return False
    if WHOLE.search(t) and not re.search(r'\bpacks?\b', t, re.I):
        return True
    if ADDON.search(t):
        return False
    for m in re.finditer(r'\s*[:–-]\s+|\s{2,}', t):      # 「本編の題名: 追加分の名前」
        h = norm(t[:m.start()])
        if h in heads or often.get(h, 0) >= 3:
            return False
    return True


def ep_full():
    """Epic のゲームを全部。公式の一覧は機械では読めないので CheapShark から。日本円の価格はわからず、ドル価格"""
    found = {}
    for a, b in zip(EP_RANGE, EP_RANGE[1:]):
        for n in range(50):
            r = shark(f'deals?storeID=25&pageSize=60&pageNumber={n}&lowerPrice={a}&upperPrice={b}')
            found.update({x['gameID']: x for x in r if float(x['normalPrice']) > 0})
            if len(r) < 60:
                break
    if len(found) < 3000:
        raise RuntimeError(f'Epic の一覧が {len(found)} 件しか読めない')
    apps = sorted({int(x['steamAppID']) for x in found.values() if x.get('steamAppID')})
    steam, en = steam_items(apps), steam_names(apps)
    heads = {norm(x['title']) for x in found.values()}
    for c in ('pc', 'gog', 'xb', 'ps', 'ns'):
        for i in load(c)['items']:
            heads |= {norm(i[1]), norm(i[11]) if len(i) > 11 and c == 'pc' else ''}
    heads.discard('')
    often = {}
    for x in found.values():
        for h in {norm(x['title'][:m.start()]) for m in re.finditer(r'\s*[:–-]\s+', x['title'])}:
            often[h] = often.get(h, 0) + 1
    items = []
    for x in sorted(found.values(), key=lambda x: (-int(x['steamRatingCount'] or 0), -(x['releaseDate'] or 0))):
        t, app = x['title'], int(x['steamAppID'] or 0)
        s = steam.get(app)
        if s and s['adult']:
            ADULT.add(app)
        if s and s['type'] != 0:
            continue
        one = bool(s) and norm(en.get(app)) == norm(t)      # デラックス版などは、Steam の通常版の番号が付いていることがある
        if not one and not ep_game(t, heads, often):
            continue
        n = float(x['normalPrice'])
        p = float(x['salePrice']) or n                      # 期間限定の無料は「無料配布中」に出す
        img = (s or {}).get('img', '').split('?')[0] or x.get('thumb') or ''
        title = s['ja'] if one else t
        items.append([int(x['gameID']), title, p, n, 0, img[len(PC_IMG):] if img.startswith(PC_IMG) else img, app if one else 0,
                      s['gn'] if s else 0, s['day'] if one else day_of(x['releaseDate']), 0, 0, t if norm(t) != norm(title) else '', x['dealID']])
        if one:
            INFO[f'a{app}'] = s['d']
    print('ep: 全', len(found), '件のうち、ゲーム', len(items), '本', flush=True)
    save('ep', items)


# ---------- 海外ストア（Fanatical・GreenManGaming など） ----------
SHARK_MAX = 320      # CheapShark に1回の実行で聞く回数。多すぎると止められるので、残りのストアは次の日に回す
asked = 0


def shark(path):
    global asked
    asked += 1
    return get(CS + path, 2.4)


def ov_full():
    """CheapShark にある海外ストアの価格。評価の数が多い順に、ストアごとに3000本まで。前に調べたのが古いストアから順に調べる
    ov-prices.json  … 番号 → [題名, Steam の番号, ストア, 価格, 通常価格, ストア, …]（集めたままの記録。ドル）
    catalog-ov.json … [番号, Steam の番号, 題名, 画像, ジャンル, 発売日, Steam の円価格, 通常価格, ストア, 価格, 通常価格, ストア, …]。
                      題名から Steam の通常価格までは、ほかの一覧に無い作品だけ（あれば空か 0）
    low/NN.json     … 作品 → [番号, 0, 0, ストア, 記録を始めてからの最安, その日(0 = 記録の最初から), …]"""
    names = {s['storeID']: s['storeName'] for s in shark('stores') if s['isActive']}
    over = [i for i, n in names.items() if n not in ('Steam', 'GOG', 'Epic Games Store')]
    seen = load_json('catalog-ov.json', {}).get('seen', {})
    found = load_json('ov-prices.json', {})
    for s in sorted(over, key=lambda s: seen.get(s, 0)):
        if asked + 50 > SHARK_MAX:
            print('ov:', names[s], 'は次回', flush=True)
            continue
        new = {}
        try:
            for n in range(50):
                r = shark(f'deals?storeID={s}&steamRating=1&sortBy=Reviews&pageSize=60&pageNumber={n}')
                for x in r:
                    p, full = float(x['salePrice']), float(x['normalPrice'])
                    if p > 0 and full > 0:
                        new.setdefault(x['gameID'], [x['title'], int(x['steamAppID'] or 0), p, max(p, full)])
                if len(r) < 60:
                    break
        except Exception as e:      # 途中で止められたら、読めた分だけ入れ替えて、残りのストアは次回に
            print('ov:', names[s], '途中まで:', repr(e)[:100], file=sys.stderr, flush=True)
            asked_out = True
        else:
            asked_out = False
            for v in found.values():        # 最後まで読めたストアは、前の価格を消してから入れる
                for n in range(2, len(v), 3):
                    if v[n] == int(s):
                        del v[n:n + 3]
                        break
            seen[s] = NOW
        for g, (t, a, p, full) in new.items():
            v = found.setdefault(g, [t, a])
            for n in range(2, len(v), 3):
                if v[n] == int(s):
                    v[n + 1:n + 3] = [p, full]
                    break
            else:
                v += [int(s), p, full]
        print('ov:', names[s], len(new), '本', flush=True)
        if asked_out:
            break
    found = {g: v for g, v in found.items() if len(v) > 2}
    if len(found) < 1000:
        raise RuntimeError(f'海外ストアの価格が {len(found)} 本しか読めない')
    save_rows('ov-prices.json', found)

    pc = {i[0]: i for i in load('pc')['items'] if i[3]}
    ep = {str(i[0]): i for i in load('ep')['items']}
    ep_app = {i[6] for i in ep.values() if i[6]}
    more = sorted({v[1] for v in found.values() if v[1] and v[1] not in pc})
    steam, en = steam_items(more), steam_names(more)
    ADULT.update(a for a, x in steam.items() if x['adult'])
    title = {**{a: {same(i[1]), same(i[11]) if len(i) > 11 else ''} for a, i in pc.items()}, **{a: {same(t)} for a, t in en.items()}}
    main = {}                       # Steam の番号ごとの、通常版にあたる番号
    rank = lambda g: (same(found[g][0]) not in title.get(found[g][1], ()), len(found[g][0]))
    for g, v in found.items():
        if v[1] and (v[1] not in main or rank(g) < rank(main[v[1]])):
            main[v[1]] = g
    low = {k: v for d in shards('low').values() for k, v in d.items()}
    rows, day = [], day_of(NOW)
    for g, (t, a, *deals) in found.items():
        i = steam.get(a) or {}
        if not (g in ep or (a in pc or i and i['type'] == 0) and (main.get(a) == g or WHOLE.search(t) and not ADDON.search(t))):
            continue
        one = bool(a) and main.get(a) == g and (g not in ep or ep[g][6] == a)
        key = f'a{a}' if one else f'g{g}'
        old = (low.get(key) or [0, 0, 0])[3:]
        was = {old[n]: old[n + 1:n + 3] for n in range(0, len(old), 3)}
        for n in range(0, len(deals), 3):
            k, p = deals[n], deals[n + 1]
            if k not in was:
                was[k] = [p, 0]
            elif p < was[k][0]:
                was[k] = [p, day]
        low[key] = [int(g), 0, 0, *(v for k in sorted(was) for v in (k, *was[k]))]
        if g in ep or one and (a in pc or a in ep_app):
            rows.append([int(g), a if one else 0, '', '', 0, 0, 0, 0, *deals])
        else:
            img = (i.get('img') or '').split('?')[0]
            rows.append([int(g), a if one else 0, i.get('ja') if one and i.get('ja') else t, img[len(PC_IMG):] if img.startswith(PC_IMG) else '',
                         i.get('gn') or (pc[a][7] if a in pc else 0), i.get('day', 0) if one else 0,
                         i.get('p') or 0 if one else 0, i.get('n') or 0 if one else 0, *deals])
    for i in ep.values():           # Epic の最安も同じところに
        key = f'a{i[6]}' if i[6] else f'g{i[0]}'
        v = low.setdefault(key, [i[0], 0, 0])
        n = next((n for n in range(3, len(v), 3) if v[n] == 25), None)
        if n is None:
            v += [25, i[2], 0]
        elif i[2] < v[n + 1]:
            v[n + 1:n + 3] = [i[2], day]
    os.makedirs(os.path.join(DIR, 'low'), exist_ok=True)
    box = {f'{n:02d}': {} for n in range(SHARDS)}
    for k, v in low.items():
        box[shard(k)][k] = v
    for n, d in box.items():
        save_rows(f'low/{n}.json', d)
    with open(os.path.join(DIR, 'catalog-ov.json'), 'w', encoding='utf-8') as fp:
        fp.write('{"at":%d,"seen":%s,"stores":%s,"items":[\n%s\n]}\n' % (NOW, json.dumps(seen, separators=(',', ':')), json.dumps(names, separators=(',', ':')),
                 ',\n'.join(json.dumps(i, ensure_ascii=False, separators=(',', ':')) for i in rows)))
    print('ov:', len(rows), '本', {names[s]: sum(int(s) in i[8::3] for i in rows) for s in over}, flush=True)


def cs_full():
    """CheapShark に聞きすぎないよう、Epic は1日おきに。Epic を調べる日は、海外ストアを減らす"""
    if NOW - load('ep')['at'] > 1.5 * DAY:
        try:
            ep_full()
        except Exception as e:
            print('ep: 失敗（前回のまま）:', repr(e)[:300], file=sys.stderr, flush=True)
    ov_full()


def adult_scan():
    apps = sorted({v[1] for v in load_json('ov-prices.json', {}).values() if v[1]} | {i[6] for i in load('ep')['items'] if i[6]})
    ADULT.update(a for a, x in steam_items(apps).items() if x['adult'])


def save_adult():
    """adult.json = Steam で成人向けの印が付いた作品の [番号, 題名（英語）]。ほかのストアの同じ作品を隠すのに使う"""
    old = {a: t for a, t in load_json('adult.json', [])}
    new = sorted(ADULT - set(old))
    if new:
        old.update({a: t for a, t in steam_names(new).items() if t})
        with open(os.path.join(DIR, 'adult.json'), 'w', encoding='utf-8') as fp:
            fp.write('[\n' + ',\n'.join(json.dumps(x, ensure_ascii=False, separators=(',', ':')) for x in sorted(old.items())) + '\n]\n')
    print('成人向けの印:', len(old), '本（今回', len(new), '本追加）', flush=True)


# ---------- itch.io ----------
IT_IMG = 'https://img.itch.zone/'
IT_NG = re.compile(r'nsfw|18\+|\badults?\b|hentai|erotic|lewd|\bsex|naughty|porn|nude|\bkink|fetish|smut|spicy', re.I)


def it_full():
    """itch.io の人気作（有料の売れ筋・セール中・無料）。日本円の価格は無く、ドル価格"""
    items = {}
    for kind, pages in (('top-sellers', 60), ('on-sale', 40), ('free', 20)):
        for n in range(1, pages + 1):
            d = get(f'https://itch.io/games/{kind}?format=json&page={n}', 1)
            for c in re.split(r'<div [^>]*class="game_cell [^>]*>', d['content'])[1:]:
                a = re.search(r'href="https://([\w-]+)\.itch\.io/([\w-]+)"', c)
                v = re.search(r'<div [^>]*class="price_value"[^>]*>\$([\d,.]+)<', c)
                name = re.search(r'<a [^>]*class="title game_link"[^>]*>([^<]*)</a>', c)
                text = re.search(r'<div [^>]*class="game_text"[^>]*>([^<]*)', c)
                if not a or not name or (kind != 'free' and not v) or (kind == 'free' and 'price_value' in c):
                    continue
                title, text = html.unescape(name[1]).strip(), html.unescape(text[1]) if text else ''
                if IT_NG.search(title + ' ' + text) or re.search(r'\bDLC\b', title):
                    continue
                p = float(v[1].replace(',', '')) if v else 0
                cut = re.search(r'<div [^>]*class="sale_tag"[^>]*>-(\d+)%', c)
                off = int(cut[1]) if cut else 0
                img = re.search(r'data-lazy_src="https://img\.itch\.zone/([^"]+)"', c)
                g = re.search(r'<div [^>]*class="game_genre"[^>]*>([^<]*)', c)
                g = g[1].lower() if g else ''
                gn = sum(b for w, b in GOG_GENRES if re.search(w, g)) or (2048 if 'interactive fiction' in g else 1 << 14 if g else 0)
                i = f'{a[1]}/{a[2]}'
                items.setdefault(i, [i, title, p, round(p / (1 - off / 100), 2) if 0 < off < 100 else p, 0, img[1] if img else '', 0, gn, 0, 0, 0])
                INFO['i' + i] = text
            if not d.get('num_items'):
                break
    if len(items) < 500:
        raise RuntimeError(f'itch.io の一覧が {len(items)} 本しか読めない')
    save('it', list(items.values()))


# ---------- Xbox ----------
def xb_sale():
    """セール中の作品をすべて開き、価格を入れ直す。前回セール中で今回一覧に無いものは通常価格に戻す"""
    new = xb_rows(xbox_browse(XB_SALE, 170, 45))
    if len(new) < 500:
        raise RuntimeError(f'Xbox のセールが {len(new)} 本しか読めない')
    by = {i[0]: i for i in new}
    old = load('xb')['items']
    items = []
    for i in old:
        n = by.pop(i[0], None)
        items.append([*n[:5], i[5] or n[5], *n[6:]] if n else [i[0], i[1], i[3], i[3], 0, *i[5:]])
    save('xb', items + list(by.values()))


def xb_rows(found):
    rows = []
    for x in found:
        it = xbox_item(x)
        if not it:
            continue
        img = it.get('img') or ''
        rows.append([it['id'], it['title'], it['p'], it['n'], it.get('e', 0), img[len(XB_IMG):] if img.startswith(XB_IMG) else '',
                     (1 if 'Series' in it['hw'] else 0) + (2 if 'One' in it['hw'] else 0), it['gn'], it['day'], *it['rv']])
        INFO['x' + it['id']] = it['d']
    return rows


def xb_full():
    rows = xb_rows(xbox_browse('https://www.xbox.com/ja-JP/games/browse', XB_CLICKS, 75))
    old = load('xb')['items']
    if len(rows) < 100:
        raise RuntimeError(f'Xbox の一覧が {len(rows)} 本しか読めない')
    save('xb', keep_missing(rows, old, 0 if len(rows) < len(old) * .9 else 1))


def xb_names():
    """names-en.json = {Xbox の番号: 英語の題名（日本語と違うものだけ。"" = 同じ・見つからない）}。英語表示で使う。まだ調べていない作品だけ調べる"""
    names, items = load_json('names-en.json', {}), load('xb')['items']
    todo = [i for i in items if i[0] not in names]
    for part in chunks(todo, 20):
        d = get('https://displaycatalog.mp.microsoft.com/v7.0/products?' + urllib.parse.urlencode(
            {'bigIds': ','.join(i[0] for i in part), 'market': 'JP', 'languages': 'en-US', 'fieldsTemplate': 'Browse'}), .4)
        got = {p['ProductId'].upper(): (p.get('LocalizedProperties') or [{}])[0].get('ProductTitle') or '' for p in d.get('Products', [])}
        for i in part:
            t = got.get(i[0].upper(), '')
            names[i[0]] = t if t and norm(t) != norm(i[1]) else ''
    live = {i[0] for i in items}
    save_rows('names-en.json', {k: v for k, v in names.items() if k in live})
    print('xb: 英語の題名', len(todo), '本を調べた /', sum(map(bool, names.values())), '本', flush=True)


# ---------- 説明・価格の記録 ----------
def shard(key):
    n = 0
    for c in key:
        n = (n * 31 + ord(c)) % 65521
    return f'{n % SHARDS:02d}'


def shards(folder):
    return {f'{n:02d}': load_json(f'{folder}/{n:02d}.json', {}) for n in range(SHARDS)}


PRE = {'ns': 'n', 'ps': 'c', 'pc': 'a', 'xb': 'x', 'gog': 'o'}


def add_history(names):
    hist = shards('history')
    for name in PRE:
        d = load(name)
        for i in d['items']:
            k = f'{PRE[name]}{i[0]}'
            if k in RESET:
                hist[shard(k)].pop(k, None)
            if name in names or name == 'ps' and 'psfix' in names:
                record(hist[shard(k)], k, i[2])
            elif k not in hist[shard(k)]:       # まだ記録の無い作品は、一覧を作ったときの価格から始める
                hist[shard(k)][k] = [d['at'] // 3600, i[2]]
    for app, p in STEAM_REST.items():
        record(hist[shard(f'a{app}')], f'a{app}', p)
    for n, d in hist.items():
        save_rows(f'history/{n}.json', d)


def add_info():
    """Steam と Xbox は一覧と一緒に説明が取れる。Switch と PlayStation は、同じ題名がそちらに無い作品だけ、人気順に少しずつ調べる"""
    info = shards('info')
    for k, d in INFO.items():
        if d:
            info[shard(k)][k] = d
    known = {norm(i[1]) for n in ('pc', 'xb') for i in load(n)['items']}
    done = {}

    def one(name, fn):
        items = load(name)
        have = {k: 1 for d in info.values() for k in d}
        rows = items['items']
        if name == 'ps':            # PlayStation は、人気の300本と、人気順・番号の新しい順を交互に。発売日と評価もここで調べる
            have = {f'c{i[0]}': 1 for i in rows if i[8]}
            top, a, b = rows[:300], rows[300:], sorted(rows, key=lambda i: -i[0])
            rows = top + [i for p in zip(a, b) for i in p]
            keep = {i[0] for i in top}
        else:
            keep = set()
        todo = [(f'{PRE[name]}{i[0]}', lambda i=i[0]: fn(i)) for i in rows if i[0] in keep or norm(i[1]) not in known]
        fill_info(have, todo, INFO_N[name], name)
        new = {k: v for k, v in have.items() if v != 1}
        done.update(new)
        for i in items['items']:
            v = new.get(f'{PRE[name]}{i[0]}')
            if v:
                i[7] = v[0] or i[7]
                if len(v) > 2:
                    i[8:11] = v[2:5]
        if new:
            write(name, items['items'], items['at'])
    ts = [threading.Thread(target=one, args=a) for a in (('ns', ns_info), ('ps', lambda i: ps_page(f'concept/{i}')))]
    for t in ts:
        t.start()
    for t in ts:
        t.join()
    for k, v in done.items():
        info[shard(k)][k] = v[1]
    for n, d in info.items():
        save_rows(f'info/{n}.json', d)


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else 'full'
    failed = []

    def run(name, fn):
        try:
            fn()
        except Exception as e:
            failed.append(name)
            print(f'{name}: 失敗（前回のまま）: {e!r}'[:400], file=sys.stderr, flush=True)

    if mode == 'info':            # 説明だけ
        jobs = []
    elif mode != 'prices':
        jobs = [('ns', ns_full), ('ps', ps_full), ('pc', pc_full), ('gog', gog_full), ('xb', xb_full), ('cs', cs_full), ('it', it_full)]
        if 'ov' in mode.split(','):      # 海外ストアだけ
            jobs.append(('ov', ov_full))
        if 'psfix' in mode:       # PlayStation の版の確認だけ
            jobs.append(('psfix', ps_fix))
        if 'adult' in mode.split(','):   # 海外ストアで見つけた作品に、成人向けの印があるかだけを調べる
            jobs.append(('adult', adult_scan))
        if mode != 'full':        # ns / ps / pc / gog / xb / it / cs（Epic と海外ストア） / ov / psfix …  そのストアだけ作り直す（gog,pc のように並べてもよい）
            jobs = [j for j in jobs if j[0] in mode.split(',')]
    else:
        jobs = [('ns', ns_full), ('pc', pc_full), ('gog', gog_full), ('xb', xb_sale), ('ps', ps_full), ('cs', cs_full), ('it', it_full)]
    print('集めるもの:', [j[0] for j in jobs], flush=True)
    ts = [threading.Thread(target=run, args=j) for j in jobs]
    for t in ts:
        t.start()
    for t in ts:
        t.join()
    if mode in ('full', 'prices') or set(mode.split(',')) & {'xb', 'xben'}:
        try:
            xb_names()
        except Exception as e:
            print('xb: 英語の題名を読めなかった:', repr(e)[:200], file=sys.stderr)
    if jobs and len(failed) == len(jobs):
        sys.exit('すべて失敗')
    save_adult()
    add_history([j[0] for j in jobs if j[0] not in failed])
    add_info()


if __name__ == '__main__':
    main()
