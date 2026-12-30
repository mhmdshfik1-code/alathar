// محرك المشاهد السينمائية لـ«الأثر»: كل حاجة مرسومة بالكود (مفيش صور بشر، ومفيش ترخيص مطلوب).
// window.setup(cfg) ثم window.frame(t) لكل فريم. الزمن حتمي: نفس المدخلات = نفس الفيديو.
(function(){
const GOLD='#C9A35E',IVORY='#EDE4D3',INK='#0B0E13',SAND='#9C8B70';
let C,X,W,H,cfg,R,S={},grain,ov;
function rng(seed){let s=seed>>>0||1;return()=>{s^=s<<13;s>>>=0;s^=s>>17;s^=s<<5;s>>>=0;return s/4294967296;};}
function ease(x){x=Math.max(0,Math.min(1,x));return x*x*(3-2*x);}
function mkGrain(){const g=document.createElement('canvas');g.width=W/2;g.height=H/2;const c=g.getContext('2d');const d=c.createImageData(g.width,g.height);for(let i=0;i<d.data.length;i+=4){const v=Math.random()*255;d.data[i]=d.data[i+1]=d.data[i+2]=v;d.data[i+3]=255;}c.putImageData(d,0,0);return g;}
// ---------- طبقات مشتركة ----------
function dust(t,n,col,speed,size){if(!S.dust){const r=rng(cfg.seed+7);S.dust=[...Array(n)].map(()=>({x:r(),y:r(),z:.3+r()*.7,p:r()*6.28}));}
 X.save();X.globalCompositeOperation='lighter';for(const p of S.dust){const x=((p.x+t*speed*p.z*.01+Math.sin(t*.3+p.p)*.01)%1+1)%1*W,y=((p.y-t*speed*.004*p.z)%1+1)%1*H;const a=(.25+.35*Math.sin(t*1.3+p.p*3))*p.z;const s=size*p.z*(W/1080);const g=X.createRadialGradient(x,y,0,x,y,s*3);g.addColorStop(0,col.replace('A',a.toFixed(3)));g.addColorStop(1,col.replace('A','0'));X.fillStyle=g;X.fillRect(x-s*3,y-s*3,s*6,s*6);}X.restore();}
function rays(t,cx,cy,col,n,alpha){X.save();X.globalCompositeOperation='lighter';X.translate(cx,cy);X.rotate(t*.02);for(let i=0;i<n;i++){const a=i/n*Math.PI*2+Math.sin(t*.2+i)*.05;X.rotate(Math.PI*2/n);const L=Math.max(W,H)*1.2;const g=X.createLinearGradient(0,0,L,0);g.addColorStop(0,col.replace('A',(alpha*(.6+.4*Math.sin(t*.5+i*1.7))).toFixed(3)));g.addColorStop(1,col.replace('A','0'));X.fillStyle=g;X.beginPath();X.moveTo(0,0);X.lineTo(L,-L*.035);X.lineTo(L,L*.035);X.closePath();X.fill();}X.restore();}
function glow(x,y,r,col){const g=X.createRadialGradient(x,y,0,x,y,r);g.addColorStop(0,col);g.addColorStop(1,'rgba(0,0,0,0)');X.fillStyle=g;X.fillRect(x-r,y-r,2*r,2*r);}
function stars(t,n,yMax){if(!S.stars){const r=rng(cfg.seed+3);S.stars=[...Array(n)].map(()=>({x:r(),y:r()*yMax,s:r()*r()*2.2+.3,p:r()*6.28,f:.5+r()*2}));}
 for(const s of S.stars){const a=.35+.65*Math.abs(Math.sin(t*s.f*.6+s.p));X.fillStyle=`rgba(237,228,211,${(a*.9).toFixed(3)})`;X.beginPath();X.arc(s.x*W,s.y*H,s.s*(W/1080),0,7);X.fill();}}
function dunes(t,layers,cols,base,amp,speed){if(!S.dunes){const r=rng(cfg.seed+11);S.dunes=[...Array(layers)].map(()=>({f:.6+r()*.7,p:r()*6.28,f2:1.7+r()*1.5,p2:r()*6.28,sk:.25+r()*.3}));}
 for(let l=0;l<layers;l++){const D=S.dunes[l],y0=H*(base+l*.075),A=H*amp*(1-l*.1),off=t*speed*(l+1)*.003;const pts=[];
  for(let i=0;i<=120;i++){const u=i/120,x=(u+off)*Math.PI*2;const ridge=1-Math.abs(Math.sin(x*D.f+D.p+Math.sin(x*D.f*.5)*D.sk));const soft=.25*Math.sin(x*D.f2+D.p2);pts.push([u*W,y0-(ridge*.85+soft*.3)*A]);}
  let top=Math.min(...pts.map(p=>p[1]));const g=X.createLinearGradient(0,top,0,y0+A*.6);g.addColorStop(0,cols[l][0]);g.addColorStop(1,cols[l][1]);X.fillStyle=g;
  X.beginPath();X.moveTo(0,H);for(const [x,y] of pts)X.lineTo(x,y);X.lineTo(W,H);X.closePath();X.fill();
  X.strokeStyle=`rgba(230,190,120,${(.16-l*.035).toFixed(3)})`;X.lineWidth=1.5*(W/1080);X.beginPath();pts.forEach(([x,y],i)=>i?X.lineTo(x,y):X.moveTo(x,y));X.stroke();}}
function sky(c1,c2,c3){const g=X.createLinearGradient(0,0,0,H);g.addColorStop(0,c1);g.addColorStop(.6,c2);g.addColorStop(1,c3);X.fillStyle=g;X.fillRect(0,0,W,H);}
function fog(t,y,col,n){if(!S.fog){const r=rng(cfg.seed+19);S.fog=[...Array(n)].map(()=>({x:r(),y:r(),s:.3+r()*.5,v:.3+r()}));}
 for(const f of S.fog){const x=((f.x+t*.006*f.v)%1.4-.2)*W,yy=H*y+f.y*H*.12;const g=X.createRadialGradient(x,yy,0,x,yy,W*f.s);g.addColorStop(0,col);g.addColorStop(1,'rgba(0,0,0,0)');X.fillStyle=g;X.fillRect(x-W,yy-W,2*W,2*W);}}
function star8(cx,cy,r){X.beginPath();for(let i=0;i<16;i++){const a=i*Math.PI/8,rr=i%2?r*.72:r;X.lineTo(cx+Math.cos(a)*rr,cy+Math.sin(a)*rr);}X.closePath();}
function geometric(t,alpha,reveal){const s=Math.min(W,H)*.22;X.save();X.translate(W/2,H/2);X.rotate(t*.012);X.translate(-W/2,-H/2);X.lineWidth=1.4*(W/1080);
 const cols=Math.ceil(W/s)+2,rows=Math.ceil(H/s)+2;let k=0;for(let j=-1;j<rows;j++)for(let i=-1;i<cols;i++){k++;const cx=i*s+(j%2?s/2:0),cy=j*s*.87;const d=Math.hypot(cx-W/2,cy-H/2)/Math.hypot(W/2,H/2);const v=ease((reveal-d*.8)*3);if(v<=0)continue;
  X.strokeStyle=`rgba(201,163,94,${(alpha*v*(1-d*.6)).toFixed(3)})`;star8(cx,cy,s*.42);X.stroke();X.beginPath();X.arc(cx,cy,s*.2,0,7);X.stroke();}X.restore();}
const HG=['M60 35 C60 76 95 88 97 100 C95 112 60 124 60 165','M140 35 C140 76 105 88 103 100 C105 112 140 124 140 165'];
function hourglass(t,dur,cx,cy,sc){X.save();X.translate(cx-100*sc,cy-100*sc);X.scale(sc,sc);X.strokeStyle=GOLD;X.lineWidth=4;X.lineCap='round';X.shadowColor='rgba(201,163,94,.6)';X.shadowBlur=30;
 for(const d of HG)X.stroke(new Path2D(d));X.fillStyle=GOLD;X.fillRect(46,26,108,9);X.fillRect(46,165,108,9);X.shadowBlur=0;
 const p=ease(t/dur*.9+.05);// رمل فوق بيقل وتحت بيزيد
 X.fillStyle='rgba(201,163,94,.75)';X.beginPath();const top=70+p*26;X.moveTo(78+p*16,top);X.quadraticCurveTo(100,top+6,122-p*16,top);X.lineTo(100,97);X.closePath();X.fill();
 const ph=6+p*22;X.beginPath();X.moveTo(64,163);X.quadraticCurveTo(100,163-ph*2,136,163);X.closePath();X.fill();
 if(!S.sand){const r=rng(cfg.seed+5);S.sand=[...Array(60)].map(()=>({o:r(),x:(r()-.5)*1.6}));}
 for(const g of S.sand){const u=((t*.9+g.o)%1);const y=99+u*(160-ph-99);X.fillStyle=`rgba(237,200,130,${(.9-u*.3).toFixed(2)})`;X.fillRect(100+g.x,y,1.2,2.2);}X.restore();}
function ruins(t){X.save();const y0=H*.72;X.fillStyle='#07090d';X.fillRect(0,y0,W,H-y0);const r=rng(cfg.seed+23);const n=9;for(let i=0;i<n;i++){const x=W*(.05+i*.11+r()*.02),h=H*(.08+r()*.16),w=W*.035;X.fillRect(x,y0-h,w,h);X.fillRect(x-w*.25,y0-h-W*.012,w*1.5,W*.012);if(i%3==1){X.beginPath();X.moveTo(x+w,y0-h*.85);X.arc(x+w+W*.04,y0-h*.85,W*.04,Math.PI,0);X.lineTo(x+w+W*.08,y0-h*.85-4);X.lineWidth=W*.012;X.strokeStyle='#07090d';X.stroke();}}X.restore();}
// ---------- المشاهد ----------
function drawImg(t,d,mode){const im=S.img;if(!im)return;const p=ease(t/d);const iw=im.width,ih=im.height;
 let sc=Math.max(W/iw,H/ih);let z,cx,cy;
 if(mode==='map'){sc=Math.max(H/ih,W/iw)*1.15;z=1.0+.05*p;const span=Math.max(0,iw*sc*z-W);cx=-(span*(cfg.panFrom??.15)+span*((cfg.panTo??.6)-(cfg.panFrom??.15))*p);cy=(H-ih*sc*z)/2;}
 else{z=1.04+.10*p;const fx=cfg.fx??.5,fy=cfg.fy??.5;cx=W/2-iw*sc*z*(fx+(cfg.dx??.03)*p);cy=H/2-ih*sc*z*(fy+(cfg.dy??-.02)*p);}
 X.save();X.filter=mode==='map'?'sepia(.5) brightness(.72) contrast(1.1) saturate(.85)':'brightness(.8) contrast(1.1) saturate(.85)';X.drawImage(im,cx,cy,iw*sc*z,ih*sc*z);X.restore();
 // درجة لون الأثر: حبر في الضل، ذهبي في النور
 X.save();X.globalCompositeOperation='multiply';const g=X.createLinearGradient(0,0,0,H);g.addColorStop(0,'rgba(120,130,170,.55)');g.addColorStop(1,'rgba(120,100,80,.6)');X.fillStyle=g;X.fillRect(0,0,W,H);X.restore();
 X.save();X.globalCompositeOperation='soft-light';X.fillStyle='rgba(201,163,94,.35)';X.fillRect(0,0,W,H);X.restore();}
const SCENES={
 photo(t,d){X.fillStyle='#000';X.fillRect(0,0,W,H);drawImg(t,d,'photo');rays(t,W*(cfg.rx??.7),H*(cfg.ry??.15),'rgba(255,215,150,A)',16,.035);dust(t,60,'rgba(255,215,150,A)',.8,1.5);},
 map(t,d){X.fillStyle='#000';X.fillRect(0,0,W,H);drawImg(t,d,'map');const sw=((t/d)*1.6-.3)*W;const lg=X.createLinearGradient(sw-W*.25,0,sw+W*.25,0);lg.addColorStop(0,'rgba(255,220,160,0)');lg.addColorStop(.5,'rgba(255,220,160,.10)');lg.addColorStop(1,'rgba(255,220,160,0)');X.fillStyle=lg;X.fillRect(0,0,W,H);dust(t,40,'rgba(255,215,150,A)',.5,1.3);},
 night_desert(t,d){sky('#04060b','#101827','#2a2233');glow(W*.72,H*.18,W*.35,'rgba(237,228,211,.10)');stars(t,260,.6);glow(W*.72,H*.18,W*.05,'rgba(237,228,211,.9)');dunes(t,4,[['#2a2a36','#121219'],['#1d1d27','#0c0c12'],['#14141c','#08080c'],['#0c0c11','#040406']],.64,.12,1.2);dust(t,70,'rgba(201,163,94,A)',1,1.6);},
 dawn_dunes(t,d){sky('#0b0e16','#3a2a24','#c08a4a');rays(t,W*.5,H*.66,'rgba(255,200,120,A)',22,.05);glow(W*.5,H*.66,W*.6,'rgba(255,190,110,.35)');dunes(t,4,[['#8a5f3a','#4a3020'],['#6a4529','#33221a'],['#4a2f1d','#1f150e'],['#2a1b11','#0c0806']],.68,.11,1);dust(t,90,'rgba(255,215,150,A)',1.4,1.8);},
 hourglass(t,d){sky('#06080c','#0d121a','#06080c');const hy=H>W?H*.38:H*.42;rays(t,W/2,hy,'rgba(201,163,94,A)',18,.06);glow(W/2,hy,W*.5,'rgba(201,163,94,.12)');geometric(t,.10,1);hourglass(t,d,W/2,hy,Math.min(W,H)*.0034);dust(t,60,'rgba(201,163,94,A)',.6,1.4);},
 geometric(t,d){sky('#07090e','#0e131c','#07090e');glow(W/2,H/2,W*.7,'rgba(201,163,94,.10)');geometric(t,.42,t/d*1.6+.1);rays(t,W/2,H/2,'rgba(201,163,94,A)',12,.04);dust(t,50,'rgba(201,163,94,A)',.5,1.3);},
 manuscript(t,d){sky('#0a0c10','#121418','#0a0c10');const g=X.createRadialGradient(W/2,H/2,0,W/2,H/2,Math.max(W,H)*.7);g.addColorStop(0,'rgba(60,46,28,.55)');g.addColorStop(1,'rgba(0,0,0,0)');X.fillStyle=g;X.fillRect(0,0,W,H);
  geometric(t*.5,.07,1);const sw=((t/d)*1.4-.2)*W;const lg=X.createLinearGradient(sw-W*.3,0,sw+W*.3,0);lg.addColorStop(0,'rgba(255,220,160,0)');lg.addColorStop(.5,'rgba(255,220,160,.06)');lg.addColorStop(1,'rgba(255,220,160,0)');X.fillStyle=lg;X.fillRect(0,0,W,H);
  const m=Math.min(W,H)*.05;X.strokeStyle='rgba(201,163,94,.35)';X.lineWidth=2;X.strokeRect(m,m,W-2*m,H-2*m);X.strokeStyle='rgba(201,163,94,.15)';X.strokeRect(m*1.35,m*1.35,W-2.7*m,H-2.7*m);for(const [x,y] of [[m,m],[W-m,m],[m,H-m],[W-m,H-m]]){X.strokeStyle='rgba(201,163,94,.5)';star8(x,y,m*.5);X.stroke();}
  dust(t,40,'rgba(255,215,150,A)',.4,1.2);},
 ruins(t,d){sky('#05070c','#141a26','#2b2636');stars(t,180,.5);glow(W*.25,H*.2,W*.04,'rgba(237,228,211,.85)');glow(W*.25,H*.2,W*.3,'rgba(237,228,211,.08)');ruins(t);fog(t,.66,'rgba(120,120,140,.10)',8);dust(t,40,'rgba(201,163,94,A)',.8,1.2);},
 stars(t,d){sky('#020306','#070a12','#0d1320');for(let i=0;i<7;i++)glow(W*(.1+i*.14),H*(.15+i*.1),W*.28,'rgba(120,130,170,.05)');X.save();X.translate(W/2,H*1.1);X.rotate(t*.006);X.translate(-W/2,-H*1.1);stars(t,420,1);X.restore();glow(W/2,H*.95,W*.9,'rgba(201,163,94,.08)');dust(t,30,'rgba(201,163,94,A)',.4,1.2);},
};
// ---------- الكتابة المتحركة ----------
function words(el){return [...el.querySelectorAll('.w')];}
function revealWords(el,t,t0,t1,stagger){const ws=words(el);const n=ws.length;ws.forEach((w,i)=>{const s=t0+(t1-t0)*(i/Math.max(1,n));const v=ease((t-s)/stagger);w.style.opacity=v.toFixed(3);w.style.transform=`translateY(${((1-v)*18).toFixed(1)}px)`;w.style.filter=`blur(${((1-v)*6).toFixed(1)}px)`;});}
window.setup=async function(c){cfg=c;W=c.W;H=c.H;C=document.getElementById('c');C.width=W;C.height=H;X=C.getContext('2d');grain=mkGrain();ov=document.getElementById('ov');ov.innerHTML=c.overlay||'';S={};
 if(c.img){S.img=new Image();S.img.src='file://'+c.img;await S.img.decode();}};
window.frame=function(t){const d=cfg.dur;const z=1+.06*ease(t/d)*(cfg.zoom??1);X.save();X.translate(W/2,H/2);X.scale(z,z);X.translate(-W/2,-H/2);SCENES[cfg.scene](t,d);X.restore();
 // فينيت + حبيبات فيلم
 const v=X.createRadialGradient(W/2,H/2,Math.min(W,H)*.3,W/2,H/2,Math.max(W,H)*.75);v.addColorStop(0,'rgba(0,0,0,0)');v.addColorStop(1,'rgba(0,0,0,.78)');X.fillStyle=v;X.fillRect(0,0,W,H);
 X.globalAlpha=.05;X.drawImage(grain,-(t*977%W/2),-(t*631%H/2),W*1.5,H*1.5);X.globalAlpha=1;
 const tx=document.getElementById('tx');if(tx)revealWords(tx,t,cfg.t0??.15,cfg.t1??d*.8,cfg.stagger??.55);
 // ترجمة متعددة جوه نفس المشهد: كل مجموعة ليها وقت ظهور واختفاء
 document.querySelectorAll('.capg').forEach(g=>{const a=+g.dataset.a,b=+g.dataset.b;const vis=t>=a-0.01&&t<b;g.style.display=vis?'block':'none';const r=+(g.dataset.r||b);if(vis)revealWords(g,t,a+.05,a+Math.max(.4,(Math.min(r,b)-a)*.75),.35);});
 document.querySelectorAll('.fade').forEach(e=>{e.style.opacity=ease((t-(+e.dataset.at||0))/.8).toFixed(3);});
 // fade للمشهد كله
 const fi=cfg.fin??.35,fo=cfg.fout??.35;const f=Math.min(fi>0?ease(t/fi):1,fo>0?ease((d-t)/fo):1);document.getElementById('cut').style.opacity=((1-f)*(cfg.black?1:.82)).toFixed(3);};
// كل نص ظاهر في آخر كل جزء من المشهد: مكانه بالبكسل، ومتغطي بنص تاني ولا لأ، وأول كلمة في يمين السطر ولا لأ
window.layout=function(){const d=cfg.dur,bad=new Set(),text=[];const times=[...document.querySelectorAll('.capg')].map(g=>Math.min(+(g.dataset.r||g.dataset.b),d)-.05);if(!times.length)times.push(d-.05);
 for(const t of times){window.frame(Math.max(0,t));const bl=new Map();const tw=document.createTreeWalker(document.getElementById('ov'),NodeFilter.SHOW_TEXT);
  while(tw.nextNode()){const n=tw.currentNode;if(!n.data.trim())continue;let vis=1;for(let e=n.parentElement;e&&e.id!=='ov';e=e.parentElement){const c=getComputedStyle(e);if(c.display==='none')vis=0;vis*=+c.opacity;}if(vis<.1)continue;
   const box=n.parentElement.closest('div');if(!bl.has(box))bl.set(box,[]);const r=document.createRange();r.selectNodeContents(n);const fs=parseFloat(getComputedStyle(n.parentElement).fontSize);
   for(const q of r.getClientRects())if(q.width>1){const m=(q.top+q.bottom)/2;bl.get(box).push({l:q.left,r:q.right,t:m-fs*.45,b:m+fs*.45,s:n.data.trim()});}}
  const L=[...bl.entries()].map(([el,rs])=>({el,rs,s:el.textContent.replace(/\s+/g,' ').trim()}));
  for(const {el,rs,s} of L){if(!text.includes(s))text.push(s);const q=s.slice(0,40);
   if(rs.some(r=>r.l<8||r.r>W-8||r.t<8||r.b>H-8))bad.add('نص برّه الكادر: «'+q+'»');
   const w=[...el.querySelectorAll('.w')].map(x=>x.getBoundingClientRect());if(getComputedStyle(el).direction!=='rtl'||w.some((x,i)=>i&&Math.abs(x.top-w[i-1].top)<5&&x.left>w[i-1].left))bad.add('الكلام مش مترتب من اليمين: «'+q+'»');}
  for(let i=0;i<L.length;i++)for(let j=i+1;j<L.length;j++)if(L[i].rs.some(a=>L[j].rs.some(b=>Math.min(a.r,b.r)-Math.max(a.l,b.l)>4&&Math.min(a.b,b.b)-Math.max(a.t,b.t)>.25*Math.min(a.b-a.t,b.b-b.t))))bad.add('نص متغطي: «'+L[i].s.slice(0,30)+'» مع «'+L[j].s.slice(0,30)+'»');}
 return {bad:[...bad],text};};
})();
