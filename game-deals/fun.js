// お楽しみ: 上のドット絵を押すと、押したものごとにちょっとしたことが起こる。全部見つけると虹がかかり、冒険者が金色になる。
// 絵は bg/ の景色（1マス3px・横320マスのくり返し）に合わせて、上に重ねた canvas に同じ大きさのマスで描く。
(function(){
  const head=document.querySelector('header'), hero=document.querySelector('.hero'); if(!head||!hero) return;
  const PX=3, TILE=320, TALL=46, calm=matchMedia('(prefers-reduced-motion:reduce)');
  const cv=document.createElement('canvas'), c=cv.getContext('2d'), say=document.createElement('div');
  cv.setAttribute('aria-hidden','true'); cv.style.cssText='position:absolute;left:0;bottom:0;z-index:2;pointer-events:none;image-rendering:pixelated';
  say.setAttribute('role','status'); say.className='say'; say.hidden=true; head.append(cv,say);

  // ものの場所（景色を描いたときの位置。x, y, 幅, 高さ）
  const TREES=[6,16,44,70,120,130,166,214,226,250,290,308];
  const THINGS=[['castle',182,17,13,13],['mill',95,18,9,13],['house',142,33,8,7],['house2',30,33,8,7],['flag',237,32,5,8]]
    .concat([58,108,176,268,282].map(x=>['bush',x-1,36,7,4]),TREES.map(x=>['tree',x-1,31,8,9]),[[22,26],[58,19],[150,24],[188,30],[262,22],[300,17]].map(([x,h])=>['mountain',x-h*.45,40-h,h*.9,h*.5]));
  const NAMES={hero:'冒険者がコインを取った！',castle:'お城から花火！',mill:'風がふいた！',house:'ネコが出てきた！',house2:'えんとつからハート！',flag:'チェックポイント！',bush:'スライムがいた！',tree:'りんごが落ちた！',mountain:'山が噴火した！',ground:'花が咲いた！',sky:''};
  // 画面の幅で見えないもの（スマホの旗など）は数えない
  const kinds=()=>{const half=head.clientWidth/2/PX; return Object.keys(NAMES).filter(k=>{const v=THINGS.filter(t=>t[0]===k); return !v.length||v.some(t=>Math.abs(t[1]+t[3]/2-TILE/2)<half-2);});};
  let found; try{found=new Set(JSON.parse(localStorage.getItem('deals.eggs'))||[]);}catch(e){found=new Set();}
  const gold=()=>hero.classList.toggle('gold',kinds().every(k=>found.has(k))); gold();

  const ART={
    cat:[['k..k....','kkkk...k','kykyk..k','kkkkkkkk','.kkkkkk.','.k.k.k.k'],{k:'#3a2f3f',y:'#ffd21f'}],
    slime:[['..gggg..','.gwggwg.','gggggggg','gkggkggg','gggggggg'],{g:'#4cc9f0',w:'#ffffff',k:'#12324a'}],
    apple:[['..g.','.rr.','rrrr','rrrr','.rr.'],{r:'#e5383b',g:'#2f8f4e'}],
    heart:[['r.r','rrr','.r.'],{r:'#ff5d8f'}],
    coin:[['.yy.','yooy','yooy','yooy','.yy.'],{y:'#ffd21f',o:'#fff3a0'}],
    bird:[['w...w','.w.w.','..w..'],{w:'#ffffff'}],bird2:[['.....','wwwww','..w..'],{w:'#ffffff'}],
    flower:[['.p.','pyp','.p.','.g.','.g.'],{p:'#ff7aa8',y:'#ffd21f',g:'#2f8f4e'}],flower2:[['.p.','pyp','.p.','.g.','.g.'],{p:'#ffffff',y:'#ffb703',g:'#2f8f4e'}],
    leaf:[['g.','gg'],{g:'#8bdb86'}]};
  let list=[], W=0, H=0, last=0, on=false;
  function fit(){
    const w=Math.ceil(head.clientWidth/PX), h=Math.ceil(head.clientHeight/PX);
    if(w!==W||h!==H){W=w; H=h; cv.width=w; cv.height=h; cv.style.width=w*PX+'px'; cv.style.height=h*PX+'px';}
  }
  const rnd=(a,b)=>a+Math.random()*(b-a), pick=a=>a[Math.floor(Math.random()*a.length)];
  // p = {x,y, vx,vy(マス/秒), g(重力), life(秒), wait, c(色) か art, size, floor(跳ねる高さ), draw(独自の描き方)}
  const add=p=>{if(list.length<700) list.push(Object.assign({vx:0,vy:0,g:0,life:1,wait:0,size:1,age:0},p));};
  const burst=(x,y,n,cols,v,o)=>{for(let i=0;i<n;i++){const a=i/n*Math.PI*2, s=v*rnd(.55,1); add(Object.assign({x,y,vx:Math.cos(a)*s,vy:Math.sin(a)*s,g:14,life:rnd(.7,1.3),c:pick(cols)},o));}};
  function frame(t){
    const dt=Math.min(.05,(t-last)/1000||.016); last=t; c.clearRect(0,0,W,H);
    const now=list; list=[];          // 描いている途中に増えた分は、新しい list に入る
    const keep=now.filter(p=>{
      if(p.wait>0){p.wait-=dt; if(p.wait<=0&&p.start) p.start(p); return true;}
      p.age+=dt; if(p.age>p.life) return false;
      p.vy+=p.g*dt; p.x+=p.vx*dt; p.y+=p.vy*dt;
      if(p.floor!=null&&p.y>p.floor){p.y=p.floor; p.vy*=-.45; p.vx*=.6;}
      c.globalAlpha=p.age>p.life*.75?(p.life-p.age)/(p.life*.25):1;
      if(p.draw) p.draw(p);
      else if(p.art) sprite(typeof p.art==='function'?p.art(p):p.art,p.x,p.y,p.clip);
      else{c.fillStyle=p.c; c.fillRect(Math.round(p.x),Math.round(p.y),p.size,p.size);}
      return true;
    });
    list=keep.concat(list); c.globalAlpha=1;
    if(list.length) requestAnimationFrame(frame); else on=false;
  }
  function sprite(n,x,y,clip){       // clip = この高さより下は描かない（地面や茂みから出てくるように見せる）
    const [rows,pal]=ART[n]; x=Math.round(x); y=Math.round(y);
    rows.forEach((l,j)=>{if(clip==null||y+j<clip) for(let i=0;i<l.length;i++) if(pal[l[i]]){c.fillStyle=pal[l[i]]; c.fillRect(x+i,y+j,1,1);}});
  }
  const run=()=>{if(!on){on=true; last=performance.now(); requestAnimationFrame(frame);}};
  const PARTY=['#ffd21f','#ff5d8f','#4cc9f0','#8bdb86','#ffffff','#b48cff'];
  function firework(x,y,wait){
    const top=Math.max(8,y-rnd(16,30)), up=.55;
    add({x,y,vy:(top-y)/up,life:up,wait,c:'#fff3a0'});
    add({x,y:top,life:.01,wait:wait+up,start:()=>burst(x,top,26,[pick(PARTY),pick(PARTY),'#ffffff'],20,{g:10})});
  }
  // 起こること。x, y = そのものの左上（canvas のマス）、gy = 地面、tx, ty = 押したところ
  const DO={
    hero(x,y){
      hero.animate([{marginBottom:0},{marginBottom:'48px',easing:'ease-in',offset:.5},{marginBottom:0}],{duration:620,easing:'ease-out'});
      add({x:x+3,y:y-12,vy:-16,g:26,life:.9,wait:.2,art:'coin'}); add({x:x+5,y:y-14,life:.01,wait:.35,start:()=>burst(x+5,y-13,10,['#ffd21f','#fff3a0'],12,{g:0,life:.5})});
    },
    castle(x,y){for(let i=0;i<5;i++) firework(x+rnd(0,12),y,i*.32);},
    mill(x,y,gy){
      add({x:x+3.5,y:y+3.5,life:2.6,draw:p=>{const a=p.age*(p.age<1.8?11:6); c.fillStyle='#6b5a4a'; for(let k=0;k<4;k++) for(let r=1;r<6;r++) c.fillRect(Math.round(p.x+Math.cos(a+k*Math.PI/2)*r),Math.round(p.y+Math.sin(a+k*Math.PI/2)*r),1,1);}});
      for(let i=0;i<26;i++) add({x:x-rnd(10,60),y:rnd(gy-34,gy-4),vx:rnd(45,80),vy:rnd(-5,5),life:rnd(1.4,2.4),wait:rnd(0,.8),art:i%3?null:'leaf',c:'#ffffff',draw:i%3?p=>{c.fillStyle='rgba(255,255,255,.85)'; c.fillRect(Math.round(p.x),Math.round(p.y),6,1);}:null});
    },
    house(x,y,gy){const d=Math.random()<.5?-1:1; add({x:x+1,y:gy-6,vx:9*d,life:3.2,art:'cat'}); add({x:x+3,y:gy-9,vx:9*d,vy:-3,life:1.2,wait:.3,art:'heart'});},
    house2(x,y){for(let i=0;i<7;i++) add({x:x+4,y:y-2,vx:rnd(-2,4),vy:rnd(-13,-8),life:rnd(1.2,2),wait:i*.18,art:'heart'});},
    flag(x,y){burst(x+1,y,34,PARTY,22,{g:26,life:1.6}); for(let i=0;i<8;i++) add({x:x+1,y:y+6,vy:-26,life:.6,wait:i*.07,c:'#ffd21f'});},
    bush(x,y,gy){add({x:x,y:gy-2,vy:-24,vx:rnd(-4,4),g:46,life:1.05,clip:gy-1,art:'slime'}); burst(x+3,gy-3,8,['#46ad5c','#8bdb86'],10,{g:24,life:.7});},
    tree(x,y,gy){const n=Math.random()<.25?3:1; for(let i=0;i<n;i++) add({x:x+rnd(0,4),y:y+2,vx:rnd(-3,3),g:60,life:2.4,wait:i*.15,floor:gy-5,art:'apple'});
      add({x:x+1,y:y,vx:rnd(14,24)*(Math.random()<.5?-1:1),vy:-9,life:2.4,art:p=>Math.floor(p.age*8)%2?'bird':'bird2'});},
    mountain(x,y,gy,w){for(let i=0;i<46;i++) add({x:x+w/2,y:y,vx:rnd(-13,13),vy:rnd(-34,-14),g:36,life:rnd(1,2),wait:rnd(0,.7),size:i%4?1:2,c:pick(['#ff7b00','#ffd21f','#e5383b','#ffb703'])});},
    ground(x,y,gy,w,tx){for(let i=0;i<7;i++){const h=rnd(tx-16,tx+16); add({x:h,y:gy,vy:-10,life:3.4,wait:i*.09,clip:gy,floor:null,art:i%2?'flower':'flower2',start:p=>{p.top=gy-5;}}); }
      list.forEach(p=>{if(p.start&&(p.art==='flower'||p.art==='flower2')&&!p.draw){const n=p.art; p.draw=q=>{if(q.y<=gy-5){q.y=gy-5; q.vy=0;} sprite(n,q.x,q.y,gy);};}});},
    sky(x,y,gy,w,tx,ty){
      if(document.documentElement.dataset.theme==='dark'){
        NAMES.sky='流れ星！';
        for(let i=0;i<3;i++) add({x:tx+rnd(-20,30)+18,y:Math.max(2,ty-14+rnd(-6,6)),vx:-70,vy:34,life:.7,wait:i*.28,draw:p=>{for(let k=0;k<9;k++){c.globalAlpha=(1-k/9)*(1-p.age/p.life*.5); c.fillStyle=k?'#c9d4ff':'#fff6c8'; c.fillRect(Math.round(p.x+k*1.6),Math.round(p.y-k*.8),k?1:2,k?1:2);}}});
      }else{NAMES.sky='鳥が飛んでいった！'; for(let i=0;i<5;i++) add({x:tx+i*5-10,y:ty+Math.abs(i-2)*3,vx:20,vy:-7,life:2.6,art:p=>Math.floor(p.age*7+i)%2?'bird':'bird2'});}
    }};
  function rainbow(){
    const cols=['#ff5d5d','#ffb04a','#ffe45c','#7ddc7a','#5bb8ff','#a98bff'], r=Math.min(W*.45,H*.8);
    add({x:W/2,y:H-6,life:7,draw:p=>{const to=Math.PI*Math.min(1,p.age/1.4); cols.forEach((k,i)=>{c.fillStyle=k; for(let a=0;a<to;a+=.6/r) c.fillRect(Math.round(p.x-Math.cos(a)*(r-i*2)),Math.round(p.y-Math.sin(a)*(r-i*2)*.85),2,2);});}});
    for(let i=0;i<8;i++) firework(rnd(W*.1,W*.9),H-10,.8+i*.3);
  }
  let timer=0;
  function tell(text,px){
    say.textContent=text; say.hidden=false; say.style.left=Math.max(4,Math.min(head.clientWidth-say.offsetWidth-4,px-say.offsetWidth/2))+'px';
    clearTimeout(timer); timer=setTimeout(()=>{say.hidden=true;},2600);
  }
  // 押したところにあるもの。小さいものは、まわり少しまで当たりにする
  function hit(e){
    fit();
    const b=head.getBoundingClientRect(), hb=hero.getBoundingClientRect(), px=e.clientX-b.left, py=e.clientY-b.top;
    if(e.clientX>hb.left-10&&e.clientX<hb.right+10&&e.clientY>hb.top-10&&e.clientY<hb.bottom+6) return {k:'hero',x:(hb.left-b.left)/PX,y:(hb.top-b.top)/PX,px};
    const ox=(b.width/2-TILE*PX/2)/PX, oy=b.height/PX-TALL, tx=px/PX, ty=py/PX, cx=((tx-ox)%TILE+TILE)%TILE, cy=ty-oy;
    for(const pad of [0,3]) for(const [k,x,y,w,h] of THINGS) if(!(pad&&k==='mountain')&&cx>=x-pad&&cx<x+w+pad&&cy>=y-pad&&cy<y+h+pad) return {k,x:tx-cx+x+(k==='mountain'?0:1),y:oy+y,w,tx,ty,px};
    return {k:cy>=36?'ground':'sky',x:tx,y:ty,tx,ty,px};
  }
  const busy=e=>e.target.closest('button,input,a,select,label,form,h1');
  head.addEventListener('click',e=>{
    if(busy(e)) return;
    const o=hit(e), all=kinds().every(k=>found.has(k));
    DO[o.k](o.x,o.y,H-6,o.w||0,o.tx,o.ty);
    if(calm.matches) list=[]; else run();
    found.add(o.k); try{localStorage.setItem('deals.eggs',JSON.stringify([...found]));}catch(e){}
    const n=kinds().filter(k=>found.has(k)).length, total=kinds().length;
    if(!all&&n===total){gold(); if(!calm.matches) rainbow(); tell('ぜんぶ見つけた！ 冒険者が金色になった！',o.px);}
    else tell(NAMES[o.k]+(all?'':' '+n+'/'+total),o.px);
  });
  head.addEventListener('mousemove',e=>{head.style.cursor=!busy(e)&&!['sky','ground'].includes(hit(e).k)?'pointer':'';});
})();
