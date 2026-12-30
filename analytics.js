// アクセス解析（GoatCounter: https://www.goatcounter.com/ ）。Cookie は使わない。
// 計測するページの <head> で <script defer src="/analytics.js"></script> と読み込む。
//
// 管理画面: https://0021ohfuchi.goatcounter.com/
(function(){
  var CODE='0021ohfuchi';

  // ?lang=en や SNS が付ける文字でページが別々に数えられないよう、パスだけにそろえる
  window.goatcounter={path:location.pathname.replace(/\/index\.html$/,'/')};

  var s=document.createElement('script');
  s.async=true;
  s.src='https://gc.zgo.at/count.js';
  s.setAttribute('data-goatcounter','https://'+CODE+'.goatcounter.com/count');
  document.head.appendChild(s);
})();
