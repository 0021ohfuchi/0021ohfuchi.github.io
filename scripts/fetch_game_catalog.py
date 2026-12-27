# 「ゲーム最安チェッカー」（/game-deals/）の検索に使う、セール中でないものも含めた全作品の一覧を作る。
# game-deals/catalog-ns.json（Switch）・catalog-ps.json（PlayStation）・catalog-pc.json（Steam の人気作）に書く。
# GitHub Actions（.github/workflows/game-catalog.yml）が、毎週1回は full、ほかの日は prices で実行する。
#   full   … 各ストアの全ページを開いて、作品の一覧と価格を作り直す（1時間ほど）
#   prices … 作品の一覧はそのままで、価格だけを新しくする（Switch と Steam。PlayStation は full のときだけ）
# 1作品 = [id, 題名, 価格, 通常価格, セール終了(無ければ0), 画像, 機種]。並びは人気順。
import base64, json, os, re, sys, threading, time
from fetch_game_deals import get, chunks, iso, snap_links, ns_title, ps_price, steam_search, steam_items, NOW

DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'game-deals')
STEAM_N = 5000       # Steam は人気順にこの本数まで
IMG_N = 6000         # 画像の URL を入れる本数（ファイルを小さくするため、人気の低いものは省く）
GIF = base64.b64decode('R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7')
PAUSE = .7           # ストアに負担をかけないための、1ページごとの待ち時間（秒）
NS_IMG = 'https://store-jp.nintendo.com/dw/image/v2/BFGJ_PRD/on/demandware.static/-/Sites-all-master-catalog/ja_JP/'
PS_IMG = 'https://image.api.playstation.com/'
PC_IMG = 'https://shared.fastly.steamstatic.com/store_item_assets/steam/apps/'


def load(name):
    try:
        with open(os.path.join(DIR, f'catalog-{name}.json'), encoding='utf-8') as fp:
            return json.load(fp)
    except (OSError, ValueError):
        return {'at': 0, 'items': []}


def save(name, items):
    with open(os.path.join(DIR, f'catalog-{name}.json'), 'w', encoding='utf-8') as fp:
        rows = ',\n'.join(json.dumps(i, ensure_ascii=False, separators=(',', ':')) for i in items)
        fp.write(f'{{"at":{NOW},"items":[\n{rows}\n]}}\n')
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
        out.append([i[0], i[1], int(d['raw_value']) if d else n, n, iso(d['end_datetime']) if d and d.get('end_datetime') else 0, i[5], i[6]])
    return out


def ns_full():
    items, seen = [], set()

    def page(snap, imgs):
        for name, href, _ in snap_links(snap):
            m = re.search(r'/item/software/D(7\d{13})', href)
            if m and int(m[1]) not in seen:
                seen.add(int(m[1]))
                title, hw = ns_title(name)
                img = (imgs.get(href) or '').split('?')[0]
                img = img[len(NS_IMG):] if img.startswith(NS_IMG) and len(items) < IMG_N else ''
                items.append([int(m[1]), title, 0, 0, 0, img, 2 if hw == 'Switch 2' else 1])
    rate = crawl(lambda n: f'https://store-jp.nintendo.com/list/software/?softType=TITLE&srule=most-popular&page={n}',
                 'a[href*="/item/software/D7"]', r'([\d,]+)件', 18, page)
    save('ns', ns_prices(keep_missing(items, load('ns')['items'], rate)))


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
            img = img[len(PS_IMG):] if img.startswith(PS_IMG) and len(items) < IMG_N else ''
            items.append([int(m[1]), re.sub(r'\s*[-‐–]?\s*[(（]?\s*PS4\s*[&＆/]\s*(?:PS)?5\s*[)）]?\s*$', '', name), p[0], p[1], 0, img, 0])
    rate = crawl(lambda n: f'https://store.playstation.com/ja-jp/pages/browse/{n}',
                 'main a[href*="/concept/"]', r'結果([\d,]+)件', 24, page)
    print('画像', sum(1 for i in items if i[5]), '本')
    save('ps', keep_missing(items, load('ps')['items'], rate))


# ---------- PC（Steam） ----------
def pc_items(ids):
    out = []
    for app, x in steam_items(ids).items():
        if x['type'] != 0 or x.get('adult') or 'p' not in x:
            continue
        img = (x.get('img') or '').split('?')[0]
        out.append([app, x['ja'], x['p'], x['n'], x.get('e', 0), img[len(PC_IMG):] if img.startswith(PC_IMG) else '', 0])
    return out


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else 'full'
    failed = []

    def run(name, fn):
        try:
            fn()
        except Exception as e:
            failed.append(name)
            print(f'{name}: 失敗（前回のまま）: {e!r}'[:400], file=sys.stderr, flush=True)

    if mode != 'prices':
        jobs = [('ns', ns_full), ('ps', ps_full), ('pc', lambda: save('pc', pc_items(steam_search({'filter': 'topsellers'}, STEAM_N))))]
        if mode != 'full':        # ns / ps / pc … そのストアだけ作り直す
            jobs = [j for j in jobs if j[0] == mode]
    else:
        jobs = [('ns', lambda: save('ns', ns_prices(load('ns')['items']))), ('pc', lambda: save('pc', pc_items([i[0] for i in load('pc')['items']])))]
    ts = [threading.Thread(target=run, args=j) for j in jobs]
    for t in ts:
        t.start()
    for t in ts:
        t.join()
    if len(failed) == len(jobs):
        sys.exit('すべて失敗')


if __name__ == '__main__':
    main()
