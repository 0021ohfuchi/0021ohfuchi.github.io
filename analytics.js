// アクセス解析（GoatCounter: https://www.goatcounter.com/ ）。Cookie は使わない。
// 計測するページの <head> で <script defer src="/analytics.js"></script> と読み込む。
//
// ★ 下の 'YOUR-CODE' は仮の値。GoatCounter に登録したときに決めたコードに書き換える。
//    例: 管理画面が https://abc.goatcounter.com なら 'abc'
//    仮の値のままなら何も読み込まず、どこにも送信しない。
(function(){
  var CODE='YOUR-CODE';
  if(!/^[a-z0-9][a-z0-9-]*$/.test(CODE)) return; // 仮の値（大文字）はここで止まる

  // ?lang=en や SNS が付ける文字でページが別々に数えられないよう、パスだけにそろえる
  window.goatcounter={path:location.pathname.replace(/\/index\.html$/,'/')};

  var s=document.createElement('script');
  s.async=true;
  s.src='https://gc.zgo.at/count.js';
  s.setAttribute('data-goatcounter','https://'+CODE+'.goatcounter.com/count');
  document.head.appendChild(s);
})();
