// GAME PRICE CHECKER の通知。ウィッシュリスト中のゲームがセールになったか・最低価格が更新されたかを、ページを閉じている間に調べる。
// ホーム画面に追加した Android の Chrome などが、1日1回ほど periodicsync を起こす（起こす間隔はブラウザが決める）。
// 何をウィッシュリストしているかは、ページ側が Cache Storage の state.json に書いておく。
const STATE='gamepricechecker-state', KEY=new URL('state.json',self.registration.scope).href;
const CAT={a:'S',n:'N',x:'X',c:'P',o:'G'}, NAME={S:'Steam',N:'Nintendo Store',P:'PlayStation Store',X:'Xbox',G:'GOG'};
const shard=k=>{let n=0; for(const c of k) n=(n*31+c.charCodeAt(0))%65521; return String(n%64).padStart(2,'0');};
const yen=p=>p?'¥'+p.toLocaleString('ja-JP'):'無料';
const last=h=>h&&h.length?h[h.length-1]:-1;
self.addEventListener('install',()=>self.skipWaiting());
self.addEventListener('activate',e=>e.waitUntil(self.clients.claim()));

async function check(){
  const box=await caches.open(STATE), r=await box.match(KEY); if(!r) return;
  const state=await r.json(); if(!state.on||!state.items.length) return;
  const files={}, get=u=>files[u]||(files[u]=fetch(u,{cache:'no-cache'}).then(r=>r.ok?r.json():{}));
  const near=await get('history-deals.json'); let changed=false;
  for(const w of state.items){
    let best=null, sale=null;      // sale = 通常価格より安いストアのうち、いちばん安いもの
    for(const c of Object.keys(NAME)){
      let v=-1;
      for(const id of w.ids){const x=last(near[id+'|'+c]); if(x>=0){v=x; break;}}
      if(v<0) for(const id of w.ids) if(CAT[id[0]]===c){const x=last((await get('history/'+shard(id)+'.json'))[id]); if(x>=0){v=x; break;}}
      if(v<0) continue;
      if(!best||v<best.p) best={p:v,s:NAME[c]};
      const n=(w.n||{})[c], off=n>v?Math.round((1-v/n)*100):0; if(off>0&&(!sale||v<sale.p)) sale={p:v,s:NAME[c],from:n,off};
    }
    if(!best||w.low==null) continue;
    const at=Math.floor(Date.now()/1000), start=sale&&w.sale===0, lower=best.p<w.low, was=w.low, now=sale?sale.p||.1:0;
    if(w.n&&now!==w.sale){w.sale=now; changed=true;}
    if(!start&&!lower) continue;
    w.news=start?{p:sale.p,from:sale.from,s:sale.s,at,sale:1,off:sale.off,best:sale.p<=was?1:0}:{p:best.p,from:was,s:best.s,at};
    if(lower) w.low=best.p;
    changed=true;
    const n=w.news;
    if(state.en){const free=p=>p?'¥'+p.toLocaleString('en-US'):'Free'; await self.registration.showNotification((start?'On sale: ':'New lowest price: ')+w.title,{body:free(n.p)+' at '+n.s+(start?' (-'+n.off+'%, regular '+free(n.from)+')'+(n.best?' Lowest price so far':''):' (lowest so far was '+free(was)+')'),icon:'icon-192.png',tag:'low-'+w.k}); continue;}
    await self.registration.showNotification((start?'セール開始: ':'最低価格を更新: ')+w.title,{body:n.s+'で'+yen(n.p)+(start?'（-'+n.off+'%、通常 '+yen(n.from)+'）'+(n.best?' これまでの最低価格です':''):'（これまでの最低 '+yen(was)+'）'),icon:'icon-192.png',tag:'low-'+w.k});
  }
  if(changed) await box.put(KEY,new Response(JSON.stringify(state)));
}
self.addEventListener('periodicsync',e=>{if(e.tag==='lowest') e.waitUntil(check());});
self.addEventListener('notificationclick',e=>{
  e.notification.close();
  e.waitUntil(self.clients.matchAll({type:'window'}).then(l=>{
    const c=l.find(c=>c.url.startsWith(self.registration.scope));
    return c?c.focus().then(()=>c.postMessage('watch')):self.clients.openWindow('./#watch');
  }));
});
