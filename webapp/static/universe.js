/* 粒子星图。预绘高密度恒星与流线，逐帧更新轨道和闪烁的亮点。 */
(()=> {
'use strict';
const $=s=>document.querySelector(s), stage=$('#stage'), dial=$('#dial'),sky=$('#sky'),dust=$('#drift')
const PI=Math.PI,TAU=PI*2, sin=Math.sin,cos=Math.cos;
let seed=502;const rand=()=>((seed=Math.imul(seed,1664525)+1013904223>>>0)/4294967296),bell=()=>rand()+rand()+rand()+rand()-2;
const signs=window.SIGNS.map(x=>new Path2D(x[2]));
const colors=['#66eeff','#85afff','#9781ff','#c380ff','#91ecff','#ffe7be'];
let w,h,dim,dpr,bg,front,shell,stars,core,coreDust=[],nodes=[],frame,resizeTimer,selected=-1;
let run=!matchMedia('(prefers-reduced-motion:reduce)').matches,clock=0,lastTime=0,roll=0,velocity=0,grab=null;
const make=(s,range=1000)=>{const cv=document.createElement('canvas');cv.width=cv.height=Math.round(s);const c=cv.getContext('2d');c.translate(cv.width/2,cv.height/2);c.scale(cv.width/range,cv.width/range);return c};
function size(cv,x,y){cv.width=Math.ceil(dpr*x);cv.height=Math.ceil(dpr*y);const c=cv.getContext('2d');c.scale(dpr,dpr);return c}
function spot(c,x,y,r,color,power=1){
 const g=c.createRadialGradient(x,y,0,x,y,r);
 g.addColorStop(0,color);g.addColorStop(.15,color+'bb');g.addColorStop(.47,color+'47');g.addColorStop(1,color+'00');
 c.globalAlpha=power;c.fillStyle=g;c.fillRect(x-r,y-r,2*r,2*r);c.globalAlpha=1
}
function dot(c,x,y,r,color,a=1){c.fillStyle=color;c.globalAlpha=a;c.beginPath();c.arc(x,y,r,0,TAU);c.fill();c.globalAlpha=1}
function line(c,x,y,X,Y,color,lw=1){c.strokeStyle=color;c.lineWidth=lw;c.beginPath();c.moveTo(x,y);c.lineTo(X,Y);c.stroke()}
function ring(c,r,color,lw=1,a=0,b=TAU){
 c.strokeStyle=color;c.lineWidth=lw;c.beginPath();c.arc(0,0,r,a,b);c.stroke()
}
function flare(c,x,y,r,col='#9cceff',bright=1){
 c.save();c.translate(x,y);c.globalCompositeOperation='lighter';
 spot(c,0,0,r*1.45,col,bright*.49);spot(c,0,0,r*.37,col,bright);
 c.scale(1,.85);c.fillStyle='#effcff';c.globalAlpha=bright*.85;
 c.beginPath();for(let i=0;i<4;i++){c.moveTo(-r*.079,0);c.quadraticCurveTo(-.025*r,.13*r,0,r);c.quadraticCurveTo(.025*r,.13*r,r*.079,0);c.rotate(PI/2)}c.fill();
 dot(c,0,0,r*.092,'#ffffff',bright);c.restore()
}
function haze(c,x,y,r,sy,rot,col,pow){c.save();c.translate(x,y);c.rotate(rot);c.scale(1,sy);spot(c,0,0,r,col,pow);c.restore()}
function backdrop(){
 seed=381437; w=innerWidth;h=innerHeight;bg=size(sky,w,h);front=size(dust,w,h);stars=[];
 const c=bg;c.globalCompositeOperation='lighter';
 haze(c,w*.18,h*.33,w*.37,.48,-.51,'#193e97',.22)
 haze(c,w*.55,h*.40,w*.41,.35,-.45,'#47218b',.32)
 haze(c,w*.82,h*.76,w*.35,.49,.3,'#342196',.27)
 const band=(x,k)=> k===0?h*(.605+.115*sin(8*x-.91)+.05*sin(14*x+.55)):h*(.74+.135*sin(6.5*x+2.3)-.052*cos(12*x))
 const galaxy=['#4c8eff','#556fff','#467fff','#888bff','#a37aff','#895bef','#7177ff','#5941e6','#895bef','#ba78ff'];
 for(let k=0;k<2;k++){
  for(let j=0;j<230;j++){
   const f=rand(),x=w*f,y=band(f,k)+bell()*47;
   haze(c,x,y,55+90*rand(),.42,cos(8*f-.91)*.49,galaxy[~~(f*10)],rand()*.034)
  }
  for(let j=0;j<Math.min(w*16,25400);j++){
   const f=rand(),deviation=bell()*(5+rand()*rand()*138),x=w*f,y=band(f,k)+deviation+(14+10*cos(f*21))*sin(f*24+k*3)
   c.fillStyle=galaxy[~~(f*10)];c.globalAlpha=(.11+rand()*.48)*(k?.66:1);const r=rand()**4*1.55+.34;c.fillRect(x,y,r,r)
  }
  c.globalAlpha=1;
 }
 for(let i=0;i<w*h/285;i++){
  const x=rand()*w,y=rand()*h,s=rand()**5,r=.22+s*.84,a=.25+rand()*.69;
  const col=colors[~~(rand()*colors.length)];
  dot(c,x,y,r,col,a*.9);if(s>.62)spot(c,x,y,s*4.4,col,.19*a);
  if(i%13===0)stars.push([x,y,r,col,rand()*TAU])
 }
 for(let i=0;i<w/75;i++)flare(c,rand()*w,rand()*h,rand()*9+3,i%3?'#aab6ff':'#7edfff',rand()*.52+.3);
 // 暗色的连星线，不表示观测星位
 for(const [fx,fy,q] of [[.015,.36,1],[.91,.19,1.25],[.53,.75,.85],[.06,.88,.82],[.975,.73,.9],[.43,.12,.8]]){
  let x=w*fx,y=h*fy;
  for(let j=0;j<7;j++){
   const X=x+(rand()-.25)*78*q,Y=y+bell()*75*q;
   line(c,x,y,X,Y,'#8997fa55',.62);dot(c,x,y,1.35,'#cbd9ff',.76);spot(c,x,y,7,'#b0a2ff',.43);x=X;y=Y
  }
 }
}
function makeCore(){
 const c=make(Math.min(1380,dim*dpr*1.12),640);
 seed=95;coreDust=[];c.globalCompositeOperation='lighter';
 spot(c,0,0,310,'#2020bd',.26);
 // 外圆和两段半圆间插值，沿两股流线布点
 function flow(t,v,shift){
   const m=t<PI/2?1:-1;
   const x0=-sin(t), y0=cos(t), x1=-sin(2*t)*.5, y1=m*(1+cos(2*t))*.5;
   const wave=sin(t)*sin(v*PI);
   return [228*(x1+(x0-x1)*v +wave*.036*sin(t*16+shift+v*14)),
    228*(y1+(y0-y1)*v+wave*.057*cos(t*10+shift+v*12))]
 }
 for(let side=0;side<2;side++){
   const cols=side?['#ac49ff','#c772ff','#8e48ff','#fb9cff','#635fff']:['#259dff','#36eaff','#347aff','#a9faff','#55b5ff'];
   spot(c,1,-117,165,cols[0],.26);spot(c,-104,-102,150,cols[2],.18)
   for(let l=0;l<126;l++){
    const v=rand(),shift=rand()*9;c.beginPath();c.globalAlpha=.023+rand()*.12;c.strokeStyle=cols[~~(rand()*4)];c.lineWidth=.3+rand()*.82;
    for(let j=0;j<=120;j++){
     const t=.08+(j/120)*(PI-.1),[x,y]=flow(t,v,shift);c.lineTo(x,y)
    }
    c.stroke()
   }
   c.globalAlpha=1;
   for(let l=0;l<35000;l++){
     const v=rand()**1.25,t=rand()*PI,shift=~~(rand()*7);
     let [x,y]=flow(t,v,shift);
     const fuzz=2+rand()**3*27;
     x+=bell()*fuzz;y+=bell()*fuzz;
     const r=rand()**5*1.48+.35,a=rand()*(.3+.72*(1-v)**2)*(sin(t*.85)*.87+.15),col=cols[~~(rand()*5)];
     c.fillStyle=col;c.globalAlpha=Math.min(.98,a);c.fillRect(x,y,r,r);
     if(l%153===0)coreDust.push([x*(side?-1:1),y*(side?-1:1),rand()*6.28,col]);
   }
   c.globalAlpha=1;
   // 绕极的粒子涡旋
   c.save();c.translate(0,-114);
   for(let l=0;l<20000;l++){
    const z=rand(),r=Math.sqrt(z)*116+bell()*3;
    const t=r*.031+~~(rand()*11)*TAU/11+bell()*.22
    const col=cols[~~(rand()*5)],sz=.3+rand()**4*1.45;
    c.fillStyle=col;c.globalAlpha=rand()*(.16+.5*(1-z)**4);c.fillRect(cos(t)*r,sin(t)*r,sz,sz)
   }
   c.globalAlpha=1;
   for(let j=0;j<35;j++){
    const a=rand()*TAU;
    c.strokeStyle=cols[~~(rand()*4)];c.lineWidth=rand()*1.3+.32;c.globalAlpha=.14*rand();c.beginPath()
    for(let th=0;th<3.6;th+=.048){let r=8+th*26;c.lineTo(r*cos(a+th),r*sin(a+th))}c.stroke()
   }
   c.globalAlpha=1;spot(c,0,0,70,cols[0],.98);spot(c,0,0,35,cols[1],.94);flare(c,0,0,41,cols[3],1);
   c.restore();c.rotate(PI)
 }
 for(let i=0;i<17500;i++){
   const t=rand()*TAU,r=228+bell()*(3+rand()**3*59);
   c.fillStyle=sin(t+.8)>0?'#9567ff':'#47afff';
   c.globalAlpha=rand()*.61;let s=rand()**4*1.64+.34;c.fillRect(cos(t)*r,sin(t)*r,s,s)
 }
 c.globalAlpha=1;
 ring(c,229,'#a0baff99',.82);ring(c,233,'#6e8cff66',.75);
 return c.canvas
}
function makeDial(){
 const c=make(Math.min(dim*dpr*1.28,1950),1100);seed=920;nodes=[];
 spot(c,0,0,530,'#251063',.18);
 c.globalCompositeOperation='lighter';
 for(const r of [242,247,265,318,332,349,366,371,449,455,478,492]){
   ring(c,r,r===449||r===366?'#b0bcffb3':'#94acff5c',r===449?1.45:1)
 }
 for(let i=0;i<360;i++){
   const t=i*PI/180, x=cos(t),y=sin(t),l=i%10===0?19:i%5===0?12:5;
   line(c,x*456,y*456,x*(456+l),y*(456+l),i%5===0?'#cddfffcc':'#a9b9ff88',i%5===0?1.65:1.06)
   if(i%2===0)line(c,x*350,y*350,x*(i%10===0?364:356),y*(i%10===0?364:356),'#c4dcff94',.9)
   if(i%15===0){
     dot(c,x*319,y*319,2.7,'#c2dfff',.7);
     dot(c,x*492,y*492,i%45?2.15:3,'#e0d5ff',.9)
   }
 }
 for(let i=0;i<12;i++){
   const a=(i*30-75)*PI/180,x=cos(a),y=sin(a);
   line(c,358*x,358*y,456*x,456*y,'#acbcff86',1.18)
   for(let j=0;j<2;j++)dot(c,(j?449:371)*x,(j?449:371)*y,2.6,'#e3dbff',.78)
   const b=a-PI/12;
   ring(c,477,i%3===0?'#95dcffa8':'#b4bcff57',i%3===0?2.6:1,b-.185,b+.185);
   if(i%3===0){
    c.save();c.rotate(b);c.fillStyle='#e2e7ff';c.beginPath();c.moveTo(514,0);c.lineTo(491,-5);c.lineTo(476,0);c.lineTo(491,5);c.closePath();c.fill();
    line(c,270,0,349,0,'#cfdaff99',.8);c.restore();
   }
   let t=b+PI/4;
   line(c,cos(b)*318,sin(b)*318,cos(t)*318,sin(t)*318,'#99afff4d',.97);
   line(c,cos(b)*318,sin(b)*318,cos(b+PI/3)*318,sin(b+PI/3)*318,'#93abff40',.82)
 }
 for(let i=0;i<12;i++){
    let t=rand()*TAU;
    ring(c,rand()*34+269,'#90c2ff78',.92,t,t+.35+rand()*.8)
 }
 for(let i=0;i<2200;i++){
    const t=rand()*TAU,r=245+rand()*105;
    dot(c,cos(t)*r,sin(t)*r,.3+rand()**4*1.55,i%3===0?'#91ceff':'#ac91ff',.28+rand()*.54)
 }
 for(let i=0;i<12;i++){
   let t=i*TAU/12;
   const x=cos(t)*318,y=sin(t)*318;
   if(i%2===1)flare(c,x,y,10+rand()*8,i%4===1?'#95daff':'#d9acff',.95)
 }
 c.setLineDash([2,7]);ring(c,342,'#b5c6ffae',1.8);ring(c,505,'#7198f394',1.45);ring(c,275,'#b3acff87',1.47);c.setLineDash([]);
 return c.canvas
}
function planet(c,x,y,r,col,light){
 c.save();c.translate(x,y);c.rotate(-.7);
 spot(c,0,0,r*3,col,.33);
 const g=c.createRadialGradient(-.3*r,-.45*r,.025*r,.12*r,.19*r,1.15*r)
 g.addColorStop(0,light);g.addColorStop(.32,col);g.addColorStop(.74,'#161533');g.addColorStop(.95,'#201854');g.addColorStop(1,col);
 dot(c,0,0,r,g,1);ring(c,r,light,.9,PI,1.78*PI)
 c.restore()
}
function draw(){
 const c=dial.getContext('2d'),scale=dial.width/1460;
 c.setTransform(scale,0,0,scale,dial.width/2,dial.height/2);c.clearRect(-733,-733,1466,1466);
 c.save();c.globalCompositeOperation='lighter';
 c.rotate(roll);c.drawImage(shell,-550,-550,1100,1100);
 for(let i=0;i<12;i++){
  const t=roll-PI/2+i*PI/6;
  let x=cos(t)*408,y=sin(t)*408;
  const on=i===selected;
  if(on){
   c.save();c.rotate(t);c.beginPath();c.arc(0,0,448,-PI/12,PI/12);c.arc(0,0,372,PI/12,-PI/12,true);c.fillStyle='#796afa50';c.fill();c.restore()
  }
  c.save();c.rotate(-roll);
  if(on)spot(c,x,y,60,'#59cfff',.45)
  c.translate(x,y);const sc=on?1.86:1.53;c.scale(sc,sc);c.translate(-12,-12);
  c.strokeStyle=on?'#99faff':'#dcdcff';c.lineWidth=1.39;c.lineCap='round';c.lineJoin='round';c.shadowColor='#9289ff';c.shadowBlur=8;c.stroke(signs[i]);c.restore()
 }
 c.rotate(-roll+clock*.075+.51);c.drawImage(core,-320,-320,640,640);
 for(const [x,y,t,col] of coreDust){
  const bri=sin(t*6+clock*1.8);if(bri>.5)dot(c,x,y,1.5+bri*.3,col,bri-.4);
 }
 c.restore();
 for(const [r,ratio,tilt,angle,col,shine,sz] of [[601,.38,-.405,3.43,'#53bfff','#edffff',15.8],[568,.49,.556,.54,'#ab76ff','#fff0ff',13.3],[527,.79,-.94,5.96,'#e0a465','#fff7e0',8.5]]){
  c.save();c.rotate(tilt);
  let a=angle+clock*.053;
  c.globalCompositeOperation='lighter';
  c.strokeStyle=col+'68';c.lineWidth=1.23;c.beginPath();c.ellipse(0,0,r,r*ratio,0,0,TAU);c.stroke();
  let x=cos(a)*r,y=sin(a)*r*ratio;
  for(let j=0;j<46;j++){
    let k=a-.012*j;c.beginPath();c.globalAlpha=.41*(1-j/46);c.ellipse(0,0,r,r*ratio,0,k-.012,k+.004);c.strokeStyle=shine;c.lineWidth=2.5;c.stroke()
  }
  c.globalAlpha=1;c.globalCompositeOperation='source-over';planet(c,x,y,sz,col,shine);
  flare(c,-x,-y,17,col,.9);
  c.restore()
 }
 for(const [a,r,l] of [[.46,477,28],[3.89,474,21],[5.15,332,25],[2.12,458,17],[1.41,263,12],[-.4,274,15]]){
  flare(c,cos(a+roll)*r,sin(a+roll)*r,l*(1+.14*sin(clock*1.4+a*5)),'#9fafff',.93)
 }
}
function paintStars(){
 const c=front;c.clearRect(0,0,w,h);c.globalCompositeOperation='lighter';
 for(const [x,y,r,col,ph] of stars){
  let v=.5+.49*cos(clock*(.9+ph*.2)+ph*2.5),X=(x+sin(clock*.093+ph)*12),Y=y+9*cos(clock*.12+ph)
  dot(c,X,Y,r*1.25,col,v);if(r>.85)spot(c,X,Y,5,col,.48*v)
 }
}
function keys(){
 $('#signkeys').querySelectorAll('button').forEach((el,i)=>{
 const a=roll-PI/2+i*PI/6;
 el.style.left=(50+40.8*cos(a))+'%';el.style.top=(50+40.8*sin(a))+'%'
 })
}
function setup(){
 const size=stage.getBoundingClientRect().width;
 if(size<1)return;
 dpr=Math.min(devicePixelRatio||1,2);
 dim=Math.round(size);dial.width=dial.height=Math.round(dim*1.46*Math.max(1.5,dpr));
 core=makeCore();shell=makeDial();keys();draw()
}
function refresh(){if(!stage.offsetWidth)return;setup()}
function loop(t){
 frame=0;
 if(document.hidden||!run)return;
 if(!lastTime||t-lastTime>32){
  const delta=Math.min((t-lastTime)/1000,.066);lastTime=t;clock+=delta;
  if(!grab&&Math.abs(velocity)>.0002){roll+=velocity;velocity*=.94;keys()}
  if(stage.offsetWidth&&stage.getBoundingClientRect().bottom>0)draw();
  if(Math.floor(clock*15)!==Math.floor((clock-delta)*15))paintStars()
 }
 frame=requestAnimationFrame(loop)
}
function motion(enabled){
 run=enabled;document.body.classList.toggle('paused',!run);
 if(run&&!frame&&!document.hidden)frame=requestAnimationFrame(loop)
}
const tip=$('#star-tip');
function hover(id){
 selected=id;
 if(id<0||grab){tip.hidden=true;selected=-1}
 else{tip.textContent=window.SIGNS[id][0]+'座  ·  '+window.SIGNS[id][1];tip.hidden=false}
 if(!run)draw()
}
window.SIGNS.forEach(([name],id)=>{
 let b=document.createElement('button');b.setAttribute('aria-label',name+'座');b.dataset.sign=id;
 b.onmouseenter=b.onfocus=()=>hover(id);b.onmouseleave=b.onblur=()=>hover(-1);
 b.onclick=()=>{if(!stage.moving)window.showSign?.(id)};
 $('#signkeys').append(b)
})
stage.onpointerdown=e=>{
 if(e.button!==0)return;
 const r=stage.getBoundingClientRect();velocity=0;stage.moving=false;
 const mouseAngle=p=>Math.atan2(p.clientY-r.top-r.height/2,p.clientX-r.left-r.width/2);
 grab={x:e.clientX,y:e.clientY,get:mouseAngle,a:mouseAngle(e)};stage.classList.add('grabbing')
};
stage.onpointermove=e=>{
 if(!grab)return;
 if(!stage.moving&&Math.hypot(e.clientX-grab.x,e.clientY-grab.y)<5)return;
 if(!stage.moving){stage.moving=true;stage.setPointerCapture(e.pointerId);hover(-1)}
 const a=grab.get(e);velocity=Math.atan2(sin(a-grab.a),cos(a-grab.a));roll+=velocity;grab.a=a;keys();if(!run)draw()
};
function end(){grab=null;stage.classList.remove('grabbing');setTimeout(()=>stage.moving=false,15)}
window.addEventListener('pointerup',end);window.addEventListener('pointercancel',end);
window.addEventListener('resize',()=>{clearTimeout(resizeTimer);resizeTimer=setTimeout(()=>{dpr=Math.min(devicePixelRatio||1,2);backdrop();paintStars();setup()},130)});
document.addEventListener('visibilitychange',()=>motion(run));
window.skyUI={motion,refresh,ensure:()=>{if(Math.round(stage.getBoundingClientRect().width)!==dim)refresh()},active:()=>run,reset:()=>{roll=0;velocity=0;keys();draw()}};
dpr=Math.min(devicePixelRatio||1,2);backdrop();paintStars();setup();motion(run);
})();
