// ネットから観光地を探す(日本語版Wikipediaの検索API。鍵は不要)
// 定番の146か所は index.html にあり、ここでは「発見」に出す場所を見つける
const Discover=(()=>{
 const API='https://ja.wikipedia.org/w/api.php';
 // 出発地の中心(index.html の質問1と同じ順)
 const HOME=[[43.06,141.35],[38.26,140.87],[35.68,139.76],[35.17,136.9],[34.69,135.5],[34.39,132.46],[33.59,130.4],[26.21,127.68]];
 // 探す中心。シェア用リンクに番号が入るので、並びは変えない。増やすときは国外(WD)のいちばん最後に足す
 // 国内: 名前|緯度|経度
 const JP=`札幌|43.06|141.35
函館|41.77|140.73
旭川|43.77|142.36
釧路|42.98|144.38
網走|44.02|144.27
帯広|42.92|143.2
青森|40.82|140.74
盛岡|39.7|141.15
仙台|38.26|140.87
秋田|39.72|140.1
山形|38.25|140.34
福島|37.75|140.47
会津若松|37.49|139.93
水戸|36.37|140.47
日光|36.75|139.6
前橋|36.39|139.06
さいたま|35.86|139.65
千葉|35.6|140.12
館山|35|139.87
東京|35.68|139.76
小田原|35.26|139.15
新潟|37.92|139.04
富山|36.7|137.21
金沢|36.56|136.65
福井|36.06|136.22
甲府|35.66|138.57
長野|36.65|138.18
松本|36.24|137.97
高山|36.14|137.25
静岡|34.98|138.38
伊豆|34.9|138.95
名古屋|35.17|136.9
伊勢|34.49|136.71
大津|35|135.87
京都|35.01|135.77
大阪|34.69|135.5
神戸|34.69|135.2
姫路|34.82|134.69
豊岡|35.54|134.82
奈良|34.69|135.8
和歌山|34.23|135.17
新宮|33.72|135.99
鳥取|35.5|134.24
松江|35.47|133.05
岡山|34.66|133.93
広島|34.39|132.46
尾道|34.41|133.2
山口|34.18|131.47
萩|34.41|131.4
徳島|34.07|134.55
高松|34.34|134.05
松山|33.84|132.77
高知|33.56|133.53
福岡|33.59|130.4
佐賀|33.25|130.3
長崎|32.75|129.88
熊本|32.8|130.71
大分|33.24|131.61
宮崎|31.91|131.42
鹿児島|31.6|130.56
屋久島|30.35|130.53
奄美|28.38|129.49
那覇|26.21|127.68
名護|26.59|127.98
久米島|26.34|126.77
宮古島|24.8|125.28
石垣島|24.34|124.16`;
 // 国外: 名前|国|緯度|経度|旅費の目安(千円)|泊数
 const WD=`ソウル|韓国|37.57|126.98|75|2
釜山|韓国|35.18|129.08|65|2
済州|韓国|33.45|126.56|72|2
台北|台湾|25.04|121.56|79|2
台中|台湾|24.15|120.67|79|2
台南|台湾|22.99|120.2|79|2
高雄|台湾|22.63|120.3|78|2
香港|香港|22.3|114.17|110|2
マカオ|マカオ|22.2|113.54|112|2
ハノイ|ベトナム|21.03|105.85|115|3
ホーチミン|ベトナム|10.78|106.7|120|3
フエとダナン|ベトナム|16.25|107.9|125|3
バンコク|タイ|13.75|100.5|130|3
チェンマイ|タイ|18.79|98.98|135|3
アユタヤ|タイ|14.35|100.57|132|3
マニラ|フィリピン|14.59|120.98|112|3
クアラルンプール|マレーシア|3.14|101.69|140|3
シンガポール|シンガポール|1.29|103.85|165|3
シェムリアップ|カンボジア|13.41|103.87|165|3
バリ島|インドネシア|-8.5|115.26|175|4
ジョグジャカルタ|インドネシア|-7.8|110.37|170|4
グアム|アメリカ|13.44|144.79|150|3
シドニー|オーストラリア|-33.87|151.21|290|4
メルボルン|オーストラリア|-37.81|144.96|300|4
ホノルル|アメリカ|21.31|-157.86|320|4
ローマ|イタリア|41.9|12.5|340|5
フィレンツェ|イタリア|43.77|11.26|350|5
ヴェネツィア|イタリア|45.44|12.33|350|5
ミラノ|イタリア|45.46|9.19|335|5
バルセロナ|スペイン|41.39|2.17|350|5
マドリード|スペイン|40.42|-3.7|345|5
グラナダ|スペイン|37.18|-3.6|360|5
リスボン|ポルトガル|38.72|-9.14|355|5
パリ|フランス|48.86|2.35|360|5
イスタンブール|トルコ|41.01|28.97|260|4
プラハ|チェコ|50.09|14.42|310|5
ウィーン|オーストリア|48.21|16.37|330|5
ザルツブルク|オーストリア|47.8|13.04|340|5
ブダペスト|ハンガリー|47.5|19.04|310|5
ベルリン|ドイツ|52.52|13.4|330|5
ミュンヘン|ドイツ|48.14|11.58|340|5
アムステルダム|オランダ|52.37|4.9|350|5
ブリュッセル|ベルギー|50.85|4.35|345|5
アテネ|ギリシャ|37.98|23.73|340|5
バンクーバー|カナダ|49.28|-123.12|330|5
サンフランシスコ|アメリカ|37.77|-122.42|360|5
ロサンゼルス|アメリカ|34.05|-118.24|350|5
ロンドン|イギリス|51.51|-0.13|410|5
エディンバラ|イギリス|55.95|-3.19|430|5
ニューヨーク|アメリカ|40.75|-73.98|430|5
ワシントンD.C.|アメリカ|38.9|-77.04|430|5
ボストン|アメリカ|42.36|-71.06|430|5
チューリッヒ|スイス|47.37|8.54|440|5
ジュネーヴ|スイス|46.2|6.14|445|5
コペンハーゲン|デンマーク|55.68|12.57|410|5
ストックホルム|スウェーデン|59.33|18.07|410|5
オスロ|ノルウェー|59.91|10.75|430|5
ヘルシンキ|フィンランド|60.17|24.94|405|5
レイキャビク|アイスランド|64.15|-21.94|480|5
クスコ|ペルー|-13.53|-71.97|560|7
メキシコシティ|メキシコ|19.43|-99.13|420|6
クライストチャーチ|ニュージーランド|-43.53|172.64|410|6`;
 const HUB=[...JP.split('\n').map(l=>{const p=l.split('|');return{name:p[0],lat:+p[1],lon:+p[2]}}),
  ...WD.split('\n').map(l=>{const p=l.split('|');return{name:p[0],land:p[1],lat:+p[2],lon:+p[3],base:+p[4],nt:+p[5]}})];
 // 好みごとに、名前の終わりで観光地を見分ける
 const KJ={n:'滝|渓谷|峡|岬|湖|高原|海岸|砂丘|湿原|山|岳|千枚田',h:'城|神社|大社|神宮|八幡宮|天満宮|寺|宿|古墳',f:'市場|商店街|横丁|中華街|ワイナリー|門前町',o:'温泉|温泉郷',c:'美術館|博物館|文学館|記念館|庭園|タワー',a:'動物園|水族館|植物園|牧場|スキー場|ロープウェイ|吊橋|吊り橋|鍾乳洞',p:'遊園地|ゆうえんち|ランド|ランドパーク|パーク|ワールド|スペイン村|ドイツ村|サファリ|の国|水族館|動物園|サーキット'};
 const KW={n:'公園|滝|山|湖|ビーチ|渓谷|庭園|島',h:'宮殿|城|寺院|寺|教会|大聖堂|聖堂|修道院|モスク|神殿|門|遺跡|廟|宮',f:'市場|マーケット|通り|夜市|広場',o:'温泉|ビーチ|庭園|公園|島',c:'美術館|博物館|劇場|歌劇場|オペラハウス|広場|タワー|橋|図書館',a:'動物園|水族館|植物園|国立公園',p:'遊園地|ランド|パーク|ワールド|ハリウッド|シー|公園|水族館|動物園|スタジオ'};
 // テーマパークや遊園地だと説明に書いてあるものだけを「遊び」にする
 const FUN=/テーマパーク|遊園地|レジャー(ランド|施設|センター)|アミューズメントパーク|動物園|水族館|サファリ|アスレチック/;
 const BAD=/病院|大学|学校|学院|高校|駅$|事件|会社|一覧|城郭|計画|ダム$|自衛隊|刑務所|霊園|体育館|競技場|野球場|[鉱銅銀]山$|護国神社|護國神社/;
 const GONE=/閉館|閉園|閉鎖|廃止|廃業|休館中|休園中|休業中|解体|焼失|取り壊|構想|建設中|計画中|未成|かつて(存在|営業|運営)|にあった|していた(美術館|博物館|温泉|施設|動物園|水族館|遊園地|スキー場)|(あった|していた|だった)(遊園地|テーマパーク)|架空|卸売市場|企業である/;
 const NOPIC=/map|地図|location|logo|ロゴ|aerial|gsi|mlit|survey|\.(svg|png|gif|tiff?|webp)$/i;
 const rad=x=>x*Math.PI/180;
 const km=(a,b,c,d)=>{const s=Math.sin(rad(c-a)/2)**2+Math.cos(rad(a))*Math.cos(rad(c))*Math.sin(rad(d-b)/2)**2;return 12742*Math.asin(Math.sqrt(s))};
 // 片道の交通費の目安(千円)。直線距離から計算し、飛行機の距離では頭打ちにする
 const fare=d=>d<=80?d*.022:Math.min(20,1.8+(d-80)*.042);
 // 国内の予算の段 i に合う[費用,泊数]。合わなければnull
 // xは入園料などの加算
 function plan(i,d,x=0){
  const f=2*fare(d);
  if(i===0){const c=Math.max(3,Math.round(3+f+x));return d<=90&&c<=10?[c,0]:null}
  if(i===3){const c=33+f+x;return c>70?[Math.round(c),2]:null}
  const c=Math.round(14+f+x);return i===1?(d>=45&&c<=30?[c,1]:null):(c>30&&c<=70?[c,1]:null)}
 const wait=ms=>new Promise(r=>setTimeout(r,ms));
 // 同時に2件までにして、Wikipediaに負担をかけない
 let run=0;const line=[];
 async function call(p){
  if(run>=2)await new Promise(r=>line.push(r));run++;
  try{const q=new URLSearchParams({action:'query',format:'json',formatversion:2,origin:'*',...p});
   const c=new AbortController(),t=setTimeout(()=>c.abort(),12000);
   try{const r=await fetch(API+'?'+q,{signal:c.signal});if(!r.ok)throw Error(r.status);const j=await r.json();if(j.error)throw Error(j.error.code);return j}finally{clearTimeout(t)}
  }finally{run--;line.shift()?.()}}
 const intro=p=>(p.description||'')+' '+trimText(p.extract);
 // 名前と説明から好みを決める。テーマパークは入園料として5千円を足す
 const kind=(p,K,ax)=>{const n=plainName(p.title);return new RegExp(`(${K.p})$`).test(n)&&FUN.test(intro(p))?'p':ax&&ax!=='p'?ax:Object.keys(K).find(x=>x!=='p'&&new RegExp(`(${K[x]})$`).test(n))};
 const fee=(ax,p)=>ax==='p'?(/動物園|水族館/.test(intro(p))?2:5):0;
 const PROP={prop:'coordinates|pageimages|extracts|description',colimit:50,exintro:1,explaintext:1,exsentences:2,exlimit:20,piprop:'name',pilicense:'free'};
 const plainName=t=>t.replace(/\s*[\(（].*?[\)）]$/,'');
 const trimText=t=>{let s=(t||'').replace(/\s+/g,' ');for(let i=0;i<3;i++)s=s.replace(/[（(][^（()）]*[）)]/g,'');const m=s.match(/^.*?。/);s=m?m[0]:s;return s.length>110?s.slice(0,108)+'…':s};
 function toSpot(p,h,cost,nt,ax){
  const hub=HUB[h],src=(p.description||'')+' '+(p.extract||'');
  const pref=hub.land?(hub.name===hub.land?hub.land:hub.name+'、'+hub.land):(src.match(/北海道|東京都|京都府|大阪府|(?:神奈川|和歌山|鹿児島|[^\s、。「」は・]{2})県/)||[hub.name+'周辺'])[0];
  const c=p.coordinates[0];
  return{s:{id:'w'+p.pageid,w:p.pageid,hub:h,name:plainName(p.title),title:p.title,pref,text:trimText(p.extract),lat:c.lat,lon:c.lon,file:p.pageimage},cost,nt,ax}}
 // 写真のライセンスを確かめ、撮影者名を付ける。確かめられない写真の場所は使わない
 async function credit(list){
  if(!list.length)return[];
  const j=await call({titles:list.map(o=>'File:'+o.s.file).join('|'),prop:'imageinfo',iiprop:'extmetadata|url|size',iiurlwidth:960,iiextmetadatafilter:'Artist|LicenseShortName'});
  const key=s=>s.replace(/^[^:]*:/,'').replace(/_/g,' '),m=new Map((j.query?.pages||[]).map(p=>[key(p.title),p]));
  return list.filter(o=>{const p=m.get(key('x:'+o.s.file)),i=p?.imageinfo?.[0],e=i?.extmetadata,l=e?.LicenseShortName?.value;
   if(p?.imagerepository!=='shared'||!l||!/^(CC|Public domain|PD|FAL)/i.test(l)||i.width<500)return false;
   const by=new DOMParser().parseFromString(e.Artist?.value||'','text/html').body.textContent.replace(/\s+/g,' ').trim();
   if(!/^https:\/\//.test(i.thumburl||''))return false;
   o.s.img=i.thumburl;o.s.credit=(by.slice(0,60)||'撮影者はリンク先')+'、'+l.replace('Public domain','パブリックドメイン');o.s.creditUrl=i.descriptionurl;return true})}
 const rnd=n=>Math.floor(Math.random()*n);
 function hubs(i,home,area){
  const[a,b]=HOME[home],out=[];
  HUB.forEach((h,k)=>{const d=km(a,b,h.lat,h.lon);
   if(area===1||(area===2&&i===3)){if(h.land)out.push([k,d]);}
   if(area!==1&&!h.land){if(i===0?d<=60:i===1?d>=55&&d<=230:i===2?d>=240:d>=640)out.push([k,d])}});
  return out}
 // 予算の段iに合う場所を探す。axes=好みの強い順、T=[名前,説明,下限,上限]、OUT=地域別の加算
 async function find(i,{home,area,season,axes,quiet,T,OUT,skip,fun=0,need=2}){
  let H=hubs(i,home,area).filter(([k])=>{const h=HUB[k];if(!h.land)return true;const c=h.base+OUT[home];return c>T[i][2]&&c<=T[i][3]});
  if(area===2&&i===3){const w=H.filter(([k])=>HUB[k].land),j=H.filter(([k])=>!HUB[k].land);H=Math.random()<.5&&j.length?j:w}
  if(!H.length)return[];
  const found=[],ids=new Set,used=new Set;let err=null,ok=false,n=0;
  // 1周で2回、ちがう町と好みで探し、写真の確認はまとめて1回
  for(let lap=0;lap<3&&found.length<need;lap++){
   const cand=[];
   for(let t=0;t<2;t++,n++){
    let pool=H.filter(([k])=>!used.has(k));if(!pool.length)pool=H;
    const[k]=pool[rnd(pool.length)],h=HUB[k],K=h.land?KW:KJ;used.add(k);
    const ax=fun===2?axes[n%3]:n<axes.length&&n<3?axes[n]:null,words=ax?K[ax]:K.n+'|'+K.h+'|'+K.c;
    try{
     // 国内は「観光」に触れている記事だけにして、よく引用される順に見る
     const j=await call({...PROP,generator:'search',gsrnamespace:0,gsrlimit:20,gsroffset:H.length<3&&lap?20*lap:0,gsrsort:'incoming_links_desc',gsrsearch:`nearcoord:${h.land?40:i===0?75:ax==='p'?90:60}km,${h.lat},${h.lon} ${ax==='p'?(h.land?'':n%2?'"遊園地" ':'"テーマパーク" '):h.land?'':'"観光" '}intitle:/(${words})$/`});ok=true;
     const tail=new RegExp(`(${words})$`),got=[];
     for(const p of(j.query?.pages||[]).sort((a,b)=>a.index-b.index)){
      const name=plainName(p.title),c=p.coordinates?.[0],id='w'+p.pageid;
      if(ids.has(id)||skip.has(id)||skip.has(name)||!c||!p.pageimage||!p.extract||!tail.test(name)||BAD.test(name)||NOPIC.test(p.pageimage)||GONE.test((p.description||'')+p.extract))continue;
      if(season===3&&/(山|岳|高原|湿原|ビーチ|千枚田)$/.test(name))continue;
      if(season<3&&/スキー場$/.test(name))continue;
      const kd=kind(p,K,ax);if((ax==='p'&&kd!=='p')||(fun===1&&kd==='p'))continue;
      const pl=h.land?[h.base+OUT[home],h.nt]:plan(i,km(...HOME[home],c.lat,c.lon),fee(kd,p));if(!pl)continue;
      got.push(toSpot(p,k,pl[0],pl[1],kd))}
     // 上位から選ぶ。静かな場所が好みなら、もう少し下まで見る
     const top=got.slice(0,quiet?12:7).sort(()=>Math.random()-.5).slice(0,3);
     for(const o of top)ids.add(o.s.id);cand.push(top);
    }catch(e){err=e;await wait(600)}}
   // 2つの町を交互に並べる
   const mix=[];for(let q=0;q<3;q++)for(const c of cand)if(c[q])mix.push(c[q]);
   try{found.push(...await credit(mix))}catch(e){err=e}}
  if(!ok&&err)throw err;
  return found}
 // シェア用リンクから同じ場所を読み直す
 async function load(list,{home,OUT}){
  if(!list.length)return[];
  const j=await call({...PROP,pageids:list.map(x=>x.id).join('|')}),m=new Map((j.query?.pages||[]).map(p=>[p.pageid,p])),out=[];
  for(const x of list){const p=m.get(x.id),h=HUB[x.hub];if(!p?.coordinates||!h||!p.pageimage)continue;
   const K=h.land?KW:KJ,kd=kind(p,K),c=p.coordinates[0],pl=h.land?[h.base+OUT[home],h.nt]:plan(x.i,km(...HOME[home],c.lat,c.lon),fee(kd,p));if(!pl)continue;
   const o=toSpot(p,x.hub,pl[0],pl[1],kd);o.i=x.i;out.push(o)}
  return credit(out)}
 return{find,load,HUB,plan,hubs,km}
})();
