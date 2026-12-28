// 英語表示。日本語のページをそのまま動かし、画面に出る文を英語に置き換える（index.html の文を変えたら、ここも直す）
// 言語は index.html の head で決めて window.LANG に入れてある（?lang=en → 前に選んだもの → ブラウザの言語。トップページと共通の home.lang）
window.TR=s=>s;
(function(){
  const done=()=>document.documentElement.classList.remove('wait');
  if(window.LANG!=='en'){done(); return;}
  const HTML={
    aboutBody:`<p>This site collects game prices for PC, Switch, PlayStation and Xbox so you can see where a game is cheapest. <b>All prices are for stores in Japan, in Japanese yen.</b></p>
<ul>
<li><b>Compare prices</b><br>Tap a game to see its description and the price at each store. Tap a store to open its page.</li>
<li><b>Find games on sale</b><br>Filter by genre or store, and sort by popularity, release date, discount or price.</li>
<li><b>Claim free giveaways</b><br>These games are free for a limited time. Tap one under "Giveaways" to open the page where you can claim it. You need an account at that store.</li>
<li><b>Find free-to-play games</b><br>Check "Show free-to-play games" under "All". Some of them have in-game purchases.</li>
<li><b>Adult games are hidden</b><br>Games centered on sexual content are hidden at first. If you are 18 or older, you can show them with "Show adult games". They are detected automatically, so there may be mistakes. Games rated 18+ for violence and the like are not hidden.</li>
<li><b>Search by nickname</b><br>Short names such as "FF7" work too.</li>
<li><b>Get sale alerts</b><br>Open a game and tap ☆ to add it to your wishlist. You will be told when a sale starts, and when the price drops below its previous lowest.</li>
<li><b>Change the look</b><br>Choose large, medium or small cards. Tap the sun or moon at the top right to switch between day and night.</li>
<li><b>Just for fun</b><br>Tap the pixel art at the top and something will happen.</li>
</ul>
<h4>Good to know</h4>
<ul>
<li>You can't buy games on this site. Prices change, so check the store before you buy.</li>
<li>The Japanese stores may not accept payment from, or accounts registered in, other countries.</li>
<li>Prices marked "~" are estimates converted from US dollars. Yen prices aren't available for Epic Games, so the real price may differ. itch.io sells in dollars.</li>
<li>Stores outside Japan, such as Fanatical and Gamesplanet, appear when you check "Include overseas stores".</li>
<li>Some titles and descriptions are only available in Japanese.</li>
<li>Your wishlist and settings are stored only in this browser.</li>
</ul>
<h4>Contact</h4>
<p>Send price mistakes, missing games and requests here.<br>X: <a href="https://x.com/tama71037107" target="_blank" rel="noopener">@tama71037107</a><br>Email: <a href="mailto:ohfuchi0021@gmail.com">ohfuchi0021@gmail.com</a><br><a href="/privacy.html#en">Privacy policy</a></p>
<p class="meta">Data: <a href="https://www.cheapshark.com/">CheapShark</a>, <a href="https://www.gamerpower.com/">GamerPower</a>, <a href="https://www.exchangerate-api.com">ExchangeRate-API</a> and each store. This is a personal site, not affiliated with any of these companies.</p>`,
    footBody:`<p>Yen prices are for downloads from the Japanese stores of Steam, GOG, Nintendo, PlayStation and Xbox (discounts only for PlayStation Plus or Game Pass members are not included). Physical copies are matched by product name, so other editions or products may be mixed in; check the platform, condition and shipping before you buy. Prices marked "~" are converted from US dollars and will differ from the actual amount. Some products can't be bought from, or registered in, certain countries, so check with the store first.</p>
<p>Data: <a href="https://www.cheapshark.com/">CheapShark</a>, <a href="https://www.gamerpower.com/">GamerPower</a>, Steam, GOG, Epic Games Store, itch.io, Nintendo Store, PlayStation Store, Xbox, <a href="https://www.exchangerate-api.com">ExchangeRate-API</a>. This is a personal tool, not affiliated with any of these companies.</p>
<p><a href="/privacy.html#en">Privacy policy</a></p>`};
  const D={
    'ゲーム価格比較サイト':'Compare game prices in Japan','読み込み中…':'Loading…','サイトについて':'About','検索':'Search','ゲーム名':'Game title','すべて':'All','セール中':'On sale','無料配布中':'Giveaways','ウィッシュリスト':'Wishlist','閉じる':'Close','いちばん上へ戻る':'Back to top','無料':'Free','まもなく':'Soon',
    'RPG':'RPG','シューティング':'Shooter','格闘':'Fighting','レース':'Racing','スポーツ':'Sports','音楽・リズム':'Music & rhythm','ホラー':'Horror','パズル':'Puzzle','ストラテジー':'Strategy','シミュレーション':'Simulation','テーブル・パーティー':'Board & party','ノベル・恋愛':'Visual novel & romance','アドベンチャー':'Adventure','アクション':'Action','その他':'Other','ジャンル未登録':'No genre',
    '新着':'New','キー配布・条件あり':'Key giveaway, conditions apply','終了日の記載なし':'No end date given','セール開始':'Sale started','最低価格を更新':'New lowest price','ここが最安':'Cheapest here','最安':'Lowest:',
    '説明を読み込んでいます…':'Loading description…','説明を読み込めませんでした。':"Couldn't load the description.",'説明はまだ登録されていません。各ストアのページで確認できます。':'No description yet. See the store page.',
    'いまは作品一覧にないため、最後に確認したときの価格です。':'This game is no longer in the list, so this is the last price we saw.','価格比較':'Price comparison','過去の最安価格':'Lowest recorded prices','調べています…':'Checking…','価格グラフ':'Price history',
    'パッケージ版を探す:':'Find a physical copy:','ゲオ（楽天市場店）':'GEO (Rakuten)','楽天市場':'Rakuten','Yahoo!ショッピング':'Yahoo! Shopping',
    '終了が近い順':'Ending soonest','配布が新しい順':'Newest giveaway','通常価格が高い順':'Highest regular price','人気順':'Popularity','新しい順':'Release date','割引率が高い順':'Biggest discount','安い順':'Lowest price','追加した順':'Date added','一致した順':'Best match','ジャンルごと':'By genre','ストアごと':'By store',
    'カードの大きさ':'Card size','大':'L','中':'M','小':'S','ジャンル':'Genre','ストア':'Store','並び順':'Sort by',
    '発売日のデータを集めているところです。そろうまでは順番が変わりません。発売日が新しい順です。発売前の作品は最後に並びます。Switchの発売日は推定です。':'Newest releases first. Unreleased games come last. Switch release dates are estimates.',
    '発売日が新しい順です。発売前の作品は最後に並びます。Switchの発売日は推定です。':'Newest releases first. Unreleased games come last. Switch release dates are estimates.',
    'Epic Gamesは人気順を公開していないので、同じゲームのSteamでの評価の件数が多い順です。':"Epic Games doesn't publish popularity, so games are sorted by number of Steam reviews.",
    '各ストアの人気ランキングを合わせた順です。':"Based on each store's popularity ranking combined.",
    'この条件に合うゲームはありません。':'No games match these filters.','絞り込みを解除':'Clear filters','全作品を読み込んでいます…':'Loading all games…','いま無料になっているゲームは見つかりませんでした。':'No giveaways right now.','次の無料ゲーム':'Coming up free','価格のデータがまだありません。':'No price data yet.',
    '気になるゲームを開いて ☆ を押すと、ここに並びます。':'Open a game you like and tap ☆ to add it here.','セールになったときにお知らせします。':"You'll be told when it goes on sale.",'価格を調べています…':'Checking prices…','Steamのほかの作品も調べています…':'Searching more Steam games…',
    '無料ゲームを表示':'Show free-to-play games','体験版・アプリを表示':'Show demos and apps','成人向けも表示':'Show adult games','海外ストアも含める':'Include overseas stores','中古も最安に含める':'Include used copies',
    'ウィッシュリストのゲームがセールになりました':'Games on your wishlist are on sale','ウィッシュリストのゲームが安くなりました':'Prices dropped on your wishlist','ウィッシュリストを開く':'Open wishlist','新しいセールあり':'New sale',
    'ウィッシュリストのゲームがセールになると、ここを開いたときにお知らせします。iPhoneでは、ホーム画面に追加すると端末の通知も使えます。':"You'll see a notice here when a game on your wishlist goes on sale. On iPhone, add this site to your Home Screen to use device notifications.",
    'セールの開始は、ここを開いたときにお知らせします。端末の通知を使うには、ブラウザの設定でこのサイトの通知を許可してください。':'New sales are shown when you open this site. To use device notifications, allow them for this site in your browser settings.',
    'ウィッシュリストのゲームがセールになったら、端末の通知でお知らせします。':'Get a device notification when a game on your wishlist goes on sale.','通知をオンにする':'Turn on notifications','通知をオフにする':'Turn off notifications','通知はオンです。':'Notifications are on. ',
    '閉じている間も、1日1回ほど自動で確認します。':'Prices are checked about once a day, even while the site is closed.',
    'いまは、このページを開いたときに確認します。ホーム画面に追加すると、AndroidのChromeなどでは、閉じている間も1日1回ほど確認してお知らせします。':'For now, prices are checked when you open this page. If you add it to your Home Screen, Chrome on Android and some other browsers also check about once a day while it is closed.',
    '性的な内容の作品も表示します。18歳以上ですか？':'This shows games with sexual content. Are you 18 or older?','昼（明るい表示）に切り替える':'Switch to day (light)','夜（暗い表示）に切り替える':'Switch to night (dark)',
    'データを読み込めませんでした。時間をおいて開き直してください。':"Couldn't load the data. Please try again later.",'Webサービス by Yahoo! JAPAN':'Web Services by Yahoo! JAPAN'};
  // 数や名前が入る文。上から順に全部あてる
  const R=[
    [/^「([\s\S]*)」で(\d+)件見つかりました$/,(_,q,n)=>n+(n==='1'?' result':' results')+' for "'+q+'"'],
    [/^成人向けの([\d,]+)件を隠しています。$/,'$1 adult games hidden.'],
    [/^(.+)の([\d,]+)商品を、同じゲームは1枚にまとめて([\d,]+)本表示しています$/,'Showing $3 games ($2 products) from $1. Editions of the same game share one card.'],
    [/^(.+)の人気順です。$/,'Sorted by popularity on $1.'],
    [/^(.+)をすべて見る$/,(_,a)=>'See all: '+tr(a)],
    [/^(.+)で探す$/,'Search $1'],
    [/^(.+)をウィッシュリストに入れる$/,'Add $1 to wishlist'],[/^(.+)を開く$/,'Open $1'],
    [/^(.+)の評価 (.+)（(.+)）$/,'$1 rating $2 ($3)'],
    [/^(.+) 更新(?:（(\d+)時間前。自動更新が止まっている可能性があります）)?$/,(_,t,h)=>'Updated '+t+(h?' ('+h+' hours ago; automatic updates may have stopped)':'')],
    [/^押すとそのサイトを開きます。(?:一部は(.+)時点の価格です。)?$/,(_,t)=>'Tap to open the store.'+(t?' Some prices are as of '+t+'.':'')],
    [/^ほか([\d,]+)本$/,'and $1 more'],[/^([\d,]+)本$/,'$1 games'],
    [/^(.+)（([\d,]+)）$/,(_,a,n)=>tr(a)+' ('+n+')'],
    [/^あと(\d+)(分|時間)(?:（(.+)まで）)?$/,(_,n,u,t)=>n+(u==='分'?' min':' h')+' left'+(t?' (until '+t+')':'')],
    [/^（(.+)）$/,(_,a)=>'('+tr(a)+')'],
    [/海外ストアの価格には接続できませんでした。少し待ってからもう一度試してください。/,"Couldn't reach the overseas store prices. Please try again in a moment."],
    [/見つかりませんでした。別の呼び方や、題名の一部でも試してください。/,'No results. Try another name or part of the title.'],
    [/作品一覧の一部を読み込めなかったため、出ていない作品があります。/,"Part of the game list couldn't be loaded, so some games are missing."],
    [/これまでの最低 /,'Lowest so far '],[/ドル価格の目安/,'estimate from USD'],[/海外の目安/,'overseas estimate'],[/送料別かも/,'shipping may be extra'],[/パッケージ新品/,'physical, new'],[/中古/,'used'],[/ソフトセット/,'bundle'],
    [/((?:[A-Z][a-z]{2} \d+)(?:, [\d:]+ [AP]M JST)?)ごろまで/g,'until around $1'],[/((?:[A-Z][a-z]{2} \d+)(?:, [\d:]+ [AP]M JST)?)まで/g,'until $1'],[/((?:[A-Z][a-z]{2} \d+)(?:, [\d:]+ [AP]M JST)?)から/g,'from $1'],
    [/約¥/g,'~¥'],[/無料/g,'Free'],[/最低価格を更新/g,'new lowest price'],[/・/g,', ']];
  const JP=/[ぁ-んァ-ヶ一-龠約「（]/;
  function tr(s){
    const t=s.replace(/\s+/g,' ').trim(); if(!t||!JP.test(t)) return s;
    let v=D[t]; if(v==null){v=t; R.forEach(([a,b])=>{v=v.replace(a,b);});}
    return v===t?s:(/^\s/.test(s)?' ':'')+v+(/\s$/.test(s)?' ':'');
  }
  window.TR=tr;
  // 作品の題名と説明は訳さない（説明の欄の「読み込んでいます」などだけ、丸ごと一致したときに訳す）
  const skip=n=>{const p=n.parentElement; return !p||p.closest('script,style,.pic,.open>b,.panel h3,[data-raw]');};
  function text(n){
    if(!JP.test(n.data)||skip(n)) return;
    const v=n.parentElement.closest('.desc')?D[n.data.trim()]||n.data:tr(n.data); if(v!==n.data) n.data=v;
  }
  const attr=e=>['aria-label','title','placeholder'].forEach(a=>{const s=e.getAttribute(a); if(s&&JP.test(s)){const v=tr(s); if(v!==s) e.setAttribute(a,v);}});
  function walk(n){
    if(n.nodeType===3){text(n); return;}
    if(n.nodeType!==1) return;
    attr(n); n.querySelectorAll('[aria-label],[title],[placeholder]').forEach(attr);
    const w=document.createTreeWalker(n,4); let t; while(t=w.nextNode()) text(t);
  }
  Object.keys(HTML).forEach(k=>{const e=document.getElementById(k); if(e) e.innerHTML=HTML[k];});
  document.title='GAME PRICE CHECKER | Compare game prices in Japan';
  walk(document.body); done();
  new MutationObserver(l=>l.forEach(m=>{if(m.type==='childList') m.addedNodes.forEach(walk); else if(m.type==='attributes') attr(m.target); else text(m.target);}))
    .observe(document.body,{childList:true,subtree:true,characterData:true,attributes:true,attributeFilter:['aria-label','title','placeholder']});
})();
