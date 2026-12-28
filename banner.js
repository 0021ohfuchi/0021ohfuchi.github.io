// トップページのバナー: 音ゲー風のアニメーション（canvas に描くだけ。音は出ない）
// キーの形のノーツ（D F J K）が右から流れ、判定の枠で叩かれる。下はキーボード。ライト / ダークで色が変わる
// 見えていない間は止める。端末で「動きを減らす」にしている人には、止まった絵を出す
(function(){
  const cv=document.getElementById('bannerCv'); if(!cv||!cv.getContext) return;
  const g=cv.getContext('2d'), root=document.documentElement;
  const BPM=150, S16=60/BPM/4, SPEED=166, JX=74, LY=33, LH=39, CY=LY+LH/2; // 高さ 100 の座標で描く
  const RED='#f0434a', BLUE='#2f9be8', RED2='#b3242c', BLUE2='#1a69a8', YEL='#ffd23f';
  // 1 文字 = 16 分音符。大文字の B は大きいノーツ
  const CHART=('F...J...D...K...'+'F.J.K...F.J.D...'+'F.JFK...J.FJD...'+'FJKD..J.B.......'+
               'F.K.J.D.F.K.J.D.'+'F.JFK.D.J.FJD.K.'+'FJKDF...JFDKJ...'+'FJFKDKJ.B.......').split('');
  const N=CHART.length, LOOP=N*S16, notes=[];
  CHART.forEach((c,i)=>{ if(c!=='.') notes.push({t:i*S16,k:c==='B'?'F':c,big:c==='B',n:notes.length}); });
  const isRed=k=>k==='F'||k==='J';
  const KEYS='ASDFGHJKL'.split('');
  const rnd=i=>{const x=Math.sin(i*127.1+311.7)*43758.5453; return x-Math.floor(x);};
  let W=300, k=1;
  function size(){
    const r=cv.getBoundingClientRect(), d=Math.min(2,window.devicePixelRatio||1);
    cv.width=Math.max(1,Math.round(r.width*d)); cv.height=Math.max(1,Math.round(r.height*d));
    k=cv.height/100; W=cv.width/k;
  }
  function rr(x,y,w,h,r){ g.beginPath(); g.moveTo(x+r,y); g.arcTo(x+w,y,x+w,y+h,r); g.arcTo(x+w,y+h,x,y+h,r); g.arcTo(x,y+h,x,y,r); g.arcTo(x,y,x+w,y,r); g.closePath(); }
  // キーキャップ。press: 0〜1 で沈む
  function cap(x,y,s,top,side,label,ink,press){
    const d=s*.13, p=(press||0)*d;
    g.fillStyle=side; rr(x-s/2,y-s/2+d*.6,s,s,s*.2); g.fill();
    g.fillStyle=top; rr(x-s/2,y-s/2-d*.6+p,s,s-d*.2,s*.2); g.fill();
    g.fillStyle='rgba(255,255,255,.22)'; rr(x-s*.38,y-s*.42-d*.6+p,s*.76,s*.2,s*.1); g.fill();
    if(label){ g.fillStyle=ink; g.font='800 '+(s*.52)+'px "Arial Rounded MT Bold","Helvetica Neue",Arial,sans-serif'; g.textAlign='center'; g.textBaseline='middle'; g.fillText(label,x,y+s*.03-d*.6+p); }
  }
  function frame(T){
    const dark=root.dataset.theme==='dark', beat=T/(S16*4), bp=beat-Math.floor(beat), kick=Math.pow(1-bp,3);
    const cyc=Math.floor(T/LOOP), lt=T-cyc*LOOP;
    g.setTransform(k,0,0,k,0,0);
    // 背景: ゆっくり流れる斜めの帯
    g.fillStyle=dark?'#141a3c':'#58c4f5'; g.fillRect(0,0,W,100);
    g.fillStyle=dark?'#1b2350':'#74d0f8';
    const off=(T*9)%36;
    for(let x=-60-off;x<W+40;x+=36){ g.beginPath(); g.moveTo(x+30,0); g.lineTo(x+48,0); g.lineTo(x+18,LY); g.lineTo(x,LY); g.fill(); }
    // イコライザー
    const bw=5.2, nb=Math.ceil(W/bw);
    for(let i=0;i<nb;i++){
      const a=.5+.5*Math.sin(T*(2.1+rnd(i)*3.4)+rnd(i+50)*6.3), h=3+a*13*(.55+.45*rnd(i+9))+kick*7*rnd(i+Math.floor(beat)*7);
      g.fillStyle=dark?'rgba(120,150,255,.55)':'rgba(255,255,255,.75)'; g.fillRect(i*bw+.8,LY-h,bw-1.6,h);
    }
    // レーン
    g.fillStyle=dark?'#0a0d1f':'#1c2340'; g.fillRect(0,LY,W,LH);
    g.fillStyle='rgba(255,255,255,'+(.05+kick*.05)+')'; g.fillRect(0,LY+3,W,LH-6);
    // 小節線
    const bar=S16*16;
    for(let n=Math.floor((T-1)/bar);n*bar<T+W/SPEED;n++){ const x=JX+(n*bar-T)*SPEED; if(x>-2){ g.fillStyle='rgba(255,255,255,.35)'; g.fillRect(x-.4,LY+3,.8,LH-6); } }
    g.fillStyle=dark?'#6f83ff':'#fff'; g.fillRect(0,LY,W,1.4); g.fillRect(0,LY+LH-1.4,W,1.4);
    // 直前に叩いたノーツ
    let last=null,lastC=0; const press={};
    for(let c=cyc;c>=Math.max(0,cyc-1);c--) for(const n of notes){ const dt=T-(c*LOOP+n.t); if(dt<0) continue; if(!last||dt<last.dt){last={dt,n};lastC=c*notes.length+n.n+1;} if(dt<.16) press[n.k]=Math.max(press[n.k]||0,1-dt/.16); }
    const hit=last&&last.dt<.3?last:null;
    // 判定の枠
    if(hit&&hit.dt<.18){ const a=1-hit.dt/.18; g.fillStyle=isRed(hit.n.k)?'rgba(240,67,74,'+a*.3+')':'rgba(47,155,232,'+a*.3+')'; g.fillRect(0,LY+1.4,JX+24,LH-2.8); }
    const js=27*(1+kick*.05); g.lineWidth=1.6; g.strokeStyle='rgba(255,255,255,.9)'; rr(JX-js/2,CY-js/2,js,js,js*.22); g.stroke();
    g.fillStyle='rgba(255,255,255,.14)'; g.fill();
    // ノーツ（遠いものから描く）
    for(let c=cyc+1;c>=cyc;c--) for(let i=notes.length-1;i>=0;i--){ const n=notes[i], x=JX+(c*LOOP+n.t-T)*SPEED; if(x<JX||x>W+25) continue; const red=isRed(n.k); cap(x,CY,n.big?31:21,red?RED:BLUE,red?RED2:BLUE2,n.k,'#fff',0); }
    // 叩いた瞬間の光
    if(hit){
      const q=hit.dt/.3, e=1-Math.pow(1-q,2), red=isRed(hit.n.k), col=red?'240,67,74':'47,155,232', b=hit.n.big?1.5:1;
      g.lineWidth=2.6*(1-q); g.strokeStyle='rgba(255,255,255,'+(1-q)+')'; const s=(24+e*20)*b; rr(JX-s/2,CY-s/2,s,s,s*.24); g.stroke();
      for(let i=0;i<(hit.n.big?16:9);i++){ const a=rnd(lastC*13+i)*6.283, r=(9+e*(14+rnd(lastC+i*7)*16))*b, z=3.4*(1-q); g.fillStyle=i%3?'rgba('+col+','+(1-q)+')':'rgba(255,210,63,'+(1-q)+')'; g.save(); g.translate(JX+Math.cos(a)*r,CY+Math.sin(a)*r*.8); g.rotate(a+e*2); g.fillRect(-z/2,-z/2,z,z); g.restore(); }
    }
    // コンボ
    if(last){
      const up=Math.max(0,1-last.dt/.12), c=(lastC-1)%999+1;
      g.textAlign='center'; g.textBaseline='alphabetic'; g.lineJoin='round';
      const txt=(s,x,y,sz,f)=>{ g.font='italic 900 '+sz+'px "Arial Black","Helvetica Neue",Arial,sans-serif'; g.lineWidth=sz*.26; g.strokeStyle=dark?'#0a0d1f':'#1c2340'; g.strokeText(s,x,y); g.fillStyle=f; g.fillText(s,x,y); };
      txt(String(c),JX,22-up*1.6,17*(1+up*.12),'#fff'); txt('COMBO',JX,29.5,5.6,YEL);
      if(last.dt<.34){ g.globalAlpha=Math.min(1,(.34-last.dt)*8); txt('PERFECT',JX+48,27-Math.min(1,last.dt/.1)*3,8.4,YEL); g.globalAlpha=1; }
    }
    // キーボード
    const ky=LY+LH; g.fillStyle=dark?'#20264a':'#c9d3e2'; g.fillRect(0,ky,W,100-ky);
    const ks=22, gap=3, x0=W/2-4*(ks+gap); // A S D F G H J K L の G が真ん中
    for(let i=-Math.ceil(W/(ks+gap));i<Math.ceil(W/(ks+gap))+9;i++){
      const x=x0+i*(ks+gap); if(x<-ks||x>W+ks) continue; const l=KEYS[i]||'', on=l==='D'||l==='F'||l==='J'||l==='K', p=press[l]||0, red=isRed(l);
      if(p&&on){ g.fillStyle=(red?'rgba(240,67,74,':'rgba(47,155,232,')+p*.7+')'; rr(x-ks/2-3,ky+3-1,ks+6,ks+10,7); g.fill(); }
      cap(x,ky+17,ks,on?(red?RED:BLUE):(dark?'#39427a':'#fff'),on?(red?RED2:BLUE2):(dark?'#2a3160':'#a3b0c6'),l,on?'#fff':(dark?'#aab4ee':'#7c89a3'),p);
    }
  }
  const still=window.matchMedia&&matchMedia('(prefers-reduced-motion:reduce)');
  let raf=0, vis=true, base=performance.now()-4000, stop=0;
  const now=()=>(performance.now()-base)/1000;
  function loop(){ raf=0; if(!vis||document.hidden) return; frame(now()); raf=requestAnimationFrame(loop); }
  function draw(){ // 止まった絵を描くか、動かすか
    if(still&&still.matches){ cancelAnimationFrame(raf); raf=0; frame(5.63); return; }
    if(vis&&!document.hidden){ if(stop){base+=performance.now()-stop; stop=0;} if(!raf) raf=requestAnimationFrame(loop); }
    else { if(!stop) stop=performance.now(); cancelAnimationFrame(raf); raf=0; }
  }
  size(); draw();
  if(window.ResizeObserver) new ResizeObserver(()=>{size(); if(raf===0||still&&still.matches) draw(); else frame(now());}).observe(cv); else addEventListener('resize',()=>{size();draw();});
  if(window.IntersectionObserver) new IntersectionObserver(e=>{vis=e[e.length-1].isIntersecting; draw();}).observe(cv);
  document.addEventListener('visibilitychange',draw);
  if(still&&still.addEventListener) still.addEventListener('change',draw);
  new MutationObserver(()=>{if(!raf) draw();}).observe(root,{attributes:true,attributeFilter:['data-theme']});
  window.__banner=frame; // 確認用
})();
