// トップページのバナー: 横スクロールゲーム風のドット絵（絵は banner/、書き出しは scripts/banner_art.py）
// 冒険者が歩き、山・丘・手前の景色がそれぞれ違う速さで流れる。ライトは昼（雲）、ダークは夜（またたく星・流れ星）
// 見えていない間は止める。端末で「動きを減らす」にしている人には、止まった絵を出す
(function(){
  const cv=document.getElementById('bannerCv'); if(!cv||!cv.getContext) return;
  const g=cv.getContext('2d'), root=document.documentElement;
  const UW=250, UH=250/3;                      // 1 ドット = 1 とした、バナーの大きさ
  const V={far:1.5,mid:4,near:15,clouds:2.2};  // 流れる速さ（ドット / 秒）
  const STEP=.2;                               // 歩くコマの長さ（秒）
  const TH={
    day:{sky:['#9bdcff','#d8f1ff'],orb:'sun',back:'clouds',roof:'#e0574f',pole:'#6b5a4a'},
    night:{sky:['#0b1030','#1a2458'],orb:'moon',back:'stars',roof:'#7a3558',pole:'#4a4f7d'}};
  const SIZE={far:[320,46],mid:[320,46],near:[320,46],clouds:[240,34],stars:[160,40],sun:[18,18],moon:[18,18],hero:[20,12]};
  const rnd=i=>{const x=Math.sin(i*127.1+311.7)*43758.5453; return x-Math.floor(x);};
  const imgs={}, spr={}; let k=1, theme='', ready=false;
  const load=n=>imgs[n]||(imgs[n]=new Promise((ok,ng)=>{const i=new Image(); i.onload=()=>ok(i); i.onerror=ng; i.src='banner/'+n+'.svg';}));
  const names=t=>[t+'-far',t+'-mid',t+'-near',TH[t].orb,TH[t].back,'hero'];
  const now0=()=>root.dataset.theme==='dark'?'night':'day';
  // 今の大きさに合わせて、絵を 1 枚ずつ描いておく（毎回の描画は写すだけ）
  function bake(t){
    return Promise.all(names(t).map(n=>load(n).then(im=>{
      const s=SIZE[n.replace(/^(day|night)-/,'')], c=document.createElement('canvas'); c.width=Math.max(1,Math.round(s[0]*k)); c.height=Math.max(1,Math.round(s[1]*k));
      const x=c.getContext('2d'); x.imageSmoothingEnabled=false; x.drawImage(im,0,0,c.width,c.height); spr[n]=c;
    })));
  }
  function box(x,y,w,h,c){ g.fillStyle=c; const a=Math.round(x*k),b=Math.round(y*k); g.fillRect(a,b,Math.round((x+w)*k)-a,Math.round((y+h)*k)-b); }
  function tile(n,off,y){ const c=spr[n]; if(!c) return; let x=-Math.round((off*k)%c.width); if(x>0) x-=c.width; for(;x<cv.width;x+=c.width) g.drawImage(c,x,Math.round(y*k)); }
  // 層の中の位置 x（0〜320）を、画面の位置にする
  const at=(x,off)=>{let p=(x-off)%320; if(p<-20) p+=320; return p;};
  function frame(T){
    const t=theme, P=TH[t], Y=UH-46, o={far:15+T*V.far,mid:15+T*V.mid,near:15+T*V.near};
    const sky=g.createLinearGradient(0,0,0,cv.height*.75); sky.addColorStop(0,P.sky[0]); sky.addColorStop(1,P.sky[1]); g.fillStyle=sky; g.fillRect(0,0,cv.width,cv.height);
    if(t==='day') tile('clouds',5+T*V.clouds,14/6);
    else{
      tile('stars',T*.25,0); tile('stars',T*.25,40);
      for(let i=0;i<16;i++){ const a=Math.sin(T*(1.2+rnd(i)*2)+rnd(i+40)*6.3); if(a>.35){ const x=rnd(i+80)*UW, y=3+rnd(i+120)*44, c=i%3?'#fff6c8':'#c9d4ff'; box(x,y,1,1,c); if(a>.8&&i%2){box(x-1,y,3,1,c);box(x,y-1,1,3,c);} } }
      const q=T%9; if(q<.7){ const s=Math.floor(T/9), x=60+rnd(s)*130-q*70, y=6+rnd(s+5)*12+q*32; for(let i=0;i<9;i++){ g.globalAlpha=(1-i/9)*Math.min(1,(.7-q)*5); box(x+i*1.6,y-i*.74,1.3,1.3,'#fff6c8'); } g.globalAlpha=1; }
    }
    if(spr[P.orb]) g.drawImage(spr[P.orb],Math.round((UW-25-18)*k),Math.round(56/6*k));
    tile(t+'-far',o.far,Y); tile(t+'-mid',o.mid,Y);
    // 城の旗と、風車の羽根
    const f=Math.floor(T/.28)%2, cx=at(182,o.mid);
    for(const i of [0,6,12]){ box(cx+i,Y+17,f?2:1,1,P.roof); box(cx+i,Y+18,f?1:2,1,P.roof); }
    const mx=at(98,o.mid), my=Y+22, B=Math.floor(T/.22)%2?[[0,-2],[0,-1],[-2,0],[-1,0],[1,0],[2,0],[0,1],[0,2]]:[[-2,-2],[2,-2],[-1,-1],[1,-1],[-1,1],[1,1],[-2,2],[2,2]];
    B.forEach(b=>box(mx+b[0],my+b[1],1,1,P.pole)); box(mx,my,1,1,P.pole);
    tile(t+'-near',o.near,Y);
    const fx=at(238,o.near); box(fx,Y+33,2,1,'#ffd21f'); box(fx,Y+34,f?2:3,1,'#ffd21f'); box(fx,Y+35,f?3:2,1,'#ffd21f');
    // 冒険者。ときどき跳ねる
    const j=T%6.5, up=j>5.8?Math.sin((j-5.8)/.7*Math.PI)*9:0, h=spr.hero;
    if(h){ const w=h.width/2, n=up?0:Math.floor(T/STEP)%2; g.drawImage(h,Math.round(n*w),0,Math.floor(w),h.height,Math.round(50*k),Math.round((UH-34/6-12-up)*k),Math.floor(w),h.height); }
  }
  const still=window.matchMedia&&matchMedia('(prefers-reduced-motion:reduce)');
  let raf=0, vis=true, base=performance.now(), stop=0;
  const now=()=>(performance.now()-base)/1000;
  function loop(){ raf=0; if(!vis||document.hidden||!ready) return; frame(now()); raf=requestAnimationFrame(loop); }
  function draw(){
    if(!ready) return;
    if(still&&still.matches){ cancelAnimationFrame(raf); raf=0; frame(0); return; }
    if(vis&&!document.hidden){ if(stop){base+=performance.now()-stop; stop=0;} if(!raf) raf=requestAnimationFrame(loop); }
    else { if(!stop) stop=performance.now(); cancelAnimationFrame(raf); raf=0; }
  }
  function setup(){
    const r=cv.getBoundingClientRect(), d=Math.min(2,window.devicePixelRatio||1), w=Math.max(1,Math.round(r.width*d)), hh=Math.max(1,Math.round(r.height*d)), t=now0(), nk=w/UW;
    if(cv.width===w&&cv.height===hh&&t===theme&&ready) return;
    k=nk;
    bake(t).then(()=>{ if(t!==now0()||k!==nk) return; if(cv.width!==w||cv.height!==hh){cv.width=w; cv.height=hh;} theme=t; ready=true; g.imageSmoothingEnabled=false; frame(still&&still.matches?0:stop?(stop-base)/1000:now()); draw(); }).catch(()=>{});
  }
  setup();
  if(window.ResizeObserver) new ResizeObserver(setup).observe(cv); else addEventListener('resize',setup);
  if(window.IntersectionObserver) new IntersectionObserver(e=>{vis=e[e.length-1].isIntersecting; draw();}).observe(cv);
  document.addEventListener('visibilitychange',draw);
  if(still&&still.addEventListener) still.addEventListener('change',draw);
  new MutationObserver(setup).observe(root,{attributes:true,attributeFilter:['data-theme']});
  window.__banner=frame; // 確認用
})();
