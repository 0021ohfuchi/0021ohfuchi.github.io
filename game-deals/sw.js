// GAME PRICE CHECKER の通知。ウィッシュリスト中のゲームの最低価格が更新されたかを、ページを閉じている間に調べる。
// ホーム画面に追加した Android の Chrome などが、1日1回ほど periodicsync を起こす（起こす間隔はブラウザが決める）。
// 何をウィッシュリストしているかは、ページ側が Cache Storage の state.json に書いておく。
const STATE='game-deals-state', KEY=new URL('state.json',self.registration.scope).href;
const CAT={a:'S',n:'N',x:'X',c:'P',o:'G'}, NAME={S:'Steam',N:'Nintendo Store',P:'PlayStation Store',X:'Xbox',G:'GOG'};
const shard=k=>{let n=0; for(const c of k) n=(n*31+c.charCodeAt(0))%65521; return String(n%64).padStart(2,'0');};
const last=h=>h&&h.length?h[h.length-1]:-1;
self.addEventListener('install',()=>self.skipWaiting());
self.addEventListener('activate',e=>e.waitUntil(self.clients.claim()));

async function check(){
  const box=await caches.open(STATE), r=await box.match(KEY); if(!r) return;
  const state=await r.json(); if(!state.on||!state.items.length) return;
  const files={}, get=u=>files[u]||(files[u]=fetch(u,{cache:'no-cache'}).then(r=>r.ok?r.json():{}));
  const near=await get('history-deals.json'); let changed=false;
  for(const w of state.items){
    let best=null;
    for(const c of Object.keys(NAME)){
      let v=-1;
      for(const id of w.ids){const x=last(near[id+'|'+c]); if(x>=0){v=x; break;}}
      if(v<0) for(const id of w.ids) if(CAT[id[0]]===c){const x=last((await get('history/'+shard(id)+'.json'))[id]); if(x>=0){v=x; break;}}
      if(v>=0&&(!best||v<best.p)) best={p:v,s:NAME[c]};
    }
    if(!best||w.low==null||best.p>=w.low) continue;
    w.news={p:best.p,from:w.low,s:best.s,at:Math.floor(Date.now()/1000)}; w.low=best.p; changed=true;
    await self.registration.showNotification('最低価格を更新: '+w.title,{body:best.s+'で'+(best.p?'¥'+best.p.toLocaleString('ja-JP'):'無料')+'（これまでの最低 ¥'+w.news.from.toLocaleString('ja-JP')+'）',icon:'icon-192.png',tag:'low-'+w.k});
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
