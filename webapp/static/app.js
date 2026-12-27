(() => {
'use strict';
const $=s=>document.querySelector(s), $$=s=>Array.from(document.querySelectorAll(s));
const paths={
  history:'M3 12a9 9 0 1 0 2.6-6.4L3 8M3 3v5h5M12 7v5l3.5 2',
  settings:'M9.3 4.1 10 2h4l.7 2.1 2.3 1.3 2.2-.4 2 3.4-1.5 1.8v3.6l1.5 1.8-2 3.4-2.2-.4-2.3 1.3L14 22h-4l-.7-2.1L7 18.6l-2.2.4-2-3.4 1.5-1.8v-3.6L2.8 8.4l2-3.4 2.2.4zM15.4 12a3.4 3.4 0 1 0-6.8 0 3.4 3.4 0 1 0 6.8 0',
  expand:'M4 9V4h5M15 4h5v5M20 15v5h-5M9 20H4v-5',reduce:'M3 9h6V3m6 0v6h6M3 15h6v6m6 0v-6h6',
  rotate:'M19 8c-2-1.2-4.2-1.6-7-1.6-5.5 0-10 2.5-10 5.6s4.5 5.6 10 5.6 10-2.5 10-5.6M15 9l4-1 0-4',
  play:'M7 4v16l12-8z',pause:'M8 5v14M16 5v14',
  help:'M22 12a10 10 0 1 0-20 0 10 10 0 1 0 20 0M9 9a3 3 0 1 1 5 2.2c-1.4 1.1-2 1.4-2 2.8M12 17h.01',
  star:'M10.1 3.1c1.3 6.5 2.2 7.4 8.5 8.9-6.3 1.5-7.2 2.4-8.5 8.9C8.8 14.4 7.9 13.5 1.6 12c6.3-1.5 7.2-2.4 8.5-8.9ZM19 1v6m-3-3h6M20 16v5m-2.5-2.5h5',
  circle:'M20 12a8 8 0 1 1-16 0 8 8 0 1 1 16 0M9 12h6m-3-3v6M2 12h2m16 0h2M12 2v2m0 16v2',
  sample:'M3 12c1.8-3.3 5-6 9-6s7.2 2.7 9 6c-1.8 3.3-5 6-9 6s-7.2-2.7-9-6ZM14.7 12a2.7 2.7 0 1 1-5.4 0 2.7 2.7 0 1 1 5.4 0',
  user:'M16 7.6a4 4 0 1 0-8 0 4 4 0 1 0 8 0M4.5 21v-1a6 6 0 0 1 6-5.5h3a6 6 0 0 1 6 5.5v1',
  pair:'M14 8a3.6 3.6 0 1 0-7.2 0A3.6 3.6 0 1 0 14 8M3 20a5.8 5.8 0 0 1 5.8-5.3h3A5.8 5.8 0 0 1 17.6 20M17 4.5a3.6 3.6 0 0 1 0 6.8m1.5 3.7a5.6 5.6 0 0 1 3.3 5',
  date:'M5 5h14a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V7a2 2 0 0 1 2-2ZM3 10h18M8 3v4m8-4v4M8 14h1m3 0h1m3 0h1m-9 3h1m3 0h1',
  time:'M21.5 12a9.5 9.5 0 1 1-19 0 9.5 9.5 0 1 1 19 0M12 6.5V12l3.5 2.2',
  pin:'M19.5 10c0 5-7.5 12-7.5 12S4.5 15 4.5 10a7.5 7.5 0 1 1 15 0ZM15 10a3 3 0 1 1-6 0 3 3 0 1 1 6 0',
  down:'m6 9 6 6 6-6',arrow:'M4 12h16m-6-6 6 6-6 6',back:'M20 12H4m6-6-6 6 6 6',
  adjust:'M3 7h4m4 0h10M3 17h10m4 0h4M11 7a2 2 0 1 1-4 0 2 2 0 1 1 4 0M17 17a2 2 0 1 1-4 0 2 2 0 1 1 4 0',
  shield:'M12 2.5 4.2 5v6c0 5 3 8 7.8 10.5C16.8 19 19.8 16 19.8 11V5ZM9 12l2 2 4-4',
  close:'M6 6l12 12M6 18 18 6',search:'M18 10.5a7.5 7.5 0 1 0-15 0 7.5 7.5 0 1 0 15 0M16 16l5.5 5.5',
  save:'M6 3h12v18l-6-4-6 4Z',check:'m4 12 5 5L20 6',plus:'M5 12h14M12 5v14',
  trash:'M3 6h18m-15 0 1 15h10l1-15M9 6V3h6v3m-5 4v7m4-7v7',download:'M12 3v12m-5-5 5 5 5-5M4 16v5h16v-5',
  book:'M12 6c-3-3-6-3-10-2v14c4-1 7-1 10 2 3-3 6-3 10-2V4c-4-1-7-1-10 2Zm0 0v14'
};
const ic=key=>`<svg class="ic" viewBox="0 0 24 24" aria-hidden="true"><path d="${paths[key]}"/></svg>`;
const esc=v=>String(v??'').replace(/[&<>"']/g,k=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[k]));
const storeKey='destiny-ui.v1.';
function read(k,alt){try{return JSON.parse(localStorage.getItem(storeKey+k)??'null')??alt}catch{return alt}}
function store(k,v){try{localStorage.setItem(storeKey+k,JSON.stringify(v));return true}catch{return false}}
$$('[data-ico]').forEach(el=>el.outerHTML=ic(el.dataset.ico));
const modes={
  natal:['西方占星','绘制星盘','生成星盘','本命星盘'],synastry:['西方占星','绘制星盘','生成双人合盘','双人合盘'],
  bazi:['八字命理','八字命理','八字排盘','四柱八字'],ziwei:['紫微斗数','紫微斗数','紫微排盘','紫微命盘'],
  qimen:['奇门遁甲','奇门遁甲','按时起局','奇门九宫'],fengshui:['风水罗盘','风水罗盘','查看宅盘','风水宅盘'],
  huangli:['每日黄历','每日黄历','查看黄历','每日黄历'],name:['中文取名','中文取名','生成候选','姓名候选']
};
const houses=[["placidus","Placidus · 普拉西德制"],["whole","Whole Sign · 整宫制"],["equal","Equal · 等宫制"]];
const arr=Object.keys(modes).filter(k=>k!=='synastry');
let mode='natal',dual='a',advanced=false,token=0,current=null,recent=[],busy=false;
const west=()=>['natal','synastry'].includes(mode);
const pad=n=>('0'+n).slice(-2);
function date(d=new Date()){return d.getFullYear()+'-'+pad(d.getMonth()+1)+'-'+pad(d.getDate())}
function hm(d=new Date()){return pad(d.getHours())+':'+pad(d.getMinutes())}
const year=()=>String(new Date().getFullYear());
const blank=()=>({label:'',date:'',time:'',city:'',tz:'',lat:'',lon:''});
function initial(m){
 switch(m){
  case 'natal': case 'synastry':return {a:blank(),b:blank(),houses:'placidus'};
  case 'huangli':return {date:date()};
  case 'qimen':return {date:date(),time:hm()};
  case 'fengshui':return {birth_year:'',gender:'男',orientation:'',year:year()};
  case 'name':return {date:'',time:'',gender:'男',surname:'',style:'',elements:'',preferred_chars:'',avoid_chars:'',count:'10'};
  default:return {date:'',time:'',label:'',gender:'男',year:year()}
 }
}
const forms=Object.fromEntries(Object.keys(modes).map(m=>[m,initial(m)]));
const model=()=>forms[mode],person=()=>west()?model()[mode==='synastry'?dual:'a']:model();

const input=(key,title,ico,val,placeholder='',type='text',options='',optional=false)=>{
 const picker=type==='date'||type==='time';
 return `<div class="field"><label for="f-${key}">${title}${optional?'<small>选填</small>':''}</label>
 <div class="control ${picker?'date-picker':''}">${ico?ic(ico):''}<input id="f-${key}" type="${type}" value="${esc(val)}" name="${key}" class="${ico?'withicon ':''}${!val&&picker?'empty':''}" placeholder="${esc(placeholder)}" ${options} autocomplete="off">${picker?' <span class="ph">'+placeholder+'</span>':''}</div></div>`
};
const select=(key,title,choices,val,ico)=>`<div class="field"><label for="f-${key}">${title}</label><div class="control">${ico?ic(ico):''}<select id="f-${key}" name="${key}" class="${ico?'withicon':''}">${choices.map(x=>`<option value="${esc(x[0])}" ${val===x[0]?'selected':''}>${esc(x[1])}</option>`).join('')}</select>${ic('down')}</div></div>`;
const row=(a,b,cls='')=>`<div class="row ${cls}">${a}${b}</div>`;
const gender=()=>`<div class="field"><span class="caption-label">性别</span><div class="segments">${['男','女'].map(v=>`<button type="button" data-gender="${v}" aria-pressed="${model().gender===v}">${v}</button>`).join('')}</div></div>`;
const dateLine=(d,base='出生')=>row(input('date',base+'日期','date',d.date,'请选择日期','date'),input('time',base+'时间','time',d.time,'请选择时间','time'),'dateline');
const yr=(key,txt)=>input(key,txt,'date',model()[key],'四位年份','number','min="1" max="9999"');
const more=(title,summary,inner)=>`<button class="disclose" type="button" data-act="more" aria-expanded="${advanced}">${ic('adjust')}${title}<small>${esc(summary)}</small>${ic('down')}</button>${advanced?'<div class="adv-grid">'+inner+'</div>':''}`;
function fields(){
 const d=person(),data=model();
 const nickname=input('label','姓名或昵称','user',d.label,'请输入姓名或昵称','text','maxlength="34"',true);
 if(west()){
  const two=mode==='synastry',house=houses.find(x=>x[0]===data.houses)[1].split(' · ')[0];
  return (two?`<div class="dual-person">${['a','b'].map(k=>`<button type="button" data-person="${k}" aria-pressed="${dual===k}">${k.toUpperCase()} · ${esc(data[k].label||'出生资料')}</button>`).join('')}</div>`:'')
    +nickname+dateLine(d)
    +`<div class="field"><label for="open-city">出生地点</label><div class="control">${ic('pin')}<button id="open-city" type="button" class="selectlike withicon ${d.city?'':'ph'}" data-act="city">${esc(d.city||'搜索出生城市')}</button>${ic('down')}</div></div>`
    +(d.tz==='Asia/Urumqi'?'<p class="advice">当前使用乌鲁木齐时间。若记录为北京时间，请改为 Asia/Shanghai。</p>':'')
    +more('高级设置',house+(d.tz?' · '+d.tz:''),select('houses','宫位制',houses,data.houses)+coords(d)+'<p class="advice">城市为参考点。北纬、东经为正，南纬、西经为负。时区可填地区名称或出生时的 UTC 偏移。</p>')
 }
 if(mode==='huangli')return input('date','公历日期','date',d.date,'选择日期','date')+`<div class="segments">${['昨天','今天','明天'].map((v,i)=>`<button type="button" data-day="${i-1}" aria-pressed="${date(new Date(new Date().setDate(new Date().getDate()+i-1)))===d.date}">${v}</button>`).join('')}</div><p class="note">查询当日农历、干支、宜忌、吉时与方位，查看配色和穿搭灵感。</p><button class="btn" type="button" data-act="gallery">${ic("book")}知宜生活卡片库</button>`;
 if(mode==='qimen')return dateLine(d,'起局')+`<button class="btn" type="button" data-act="now">${ic('time')}使用此刻</button><p class="note">按提问或事件发生时的当地公历时间起局。采用拆补法定局、转盘法排盘。</p>`;
 if(mode==='fengshui')return row(yr('birth_year','出生年份'),gender())+input('orientation','已确认的住宅坐向','circle',d.orientation,'如 坐北朝南，或 朝135°')+yr('year','流年年份')+'<p class="note">度数前请标明坐或朝。住宅坐向需要单独确认，仅凭入户门方向无法确定。</p>';
 if(mode==='name')return row(input('surname','姓氏','user',d.surname,'如 张、欧阳','text','maxlength="2"'),gender())+dateLine(d)+row(select('style','取名风格',['','清雅','温润','明朗','旷达','端方'].map(s=>[s,s||'不限']),d.style),input('count','候选数量',null,d.count,'1 至 50','number','min="1" max="50"'))+more('用字偏好',d.elements||'五行与避用字',input('elements','已确认的喜用五行',null,d.elements,'如 水,木','text','',true)+row(input('preferred_chars','偏好字',null,d.preferred_chars,'如 清宁'),input('avoid_chars','避用字',null,d.avoid_chars,'如 远'))+'<p class="advice">未指定五行时仅按表层数量筛选，不等同于喜用神。</p>');
 return nickname+dateLine(d)+(mode==='bazi'?row(gender(),yr('year','流年起始年份')):gender())+'<p class="note">'+(mode==='bazi'?'使用公历出生时刻排定四柱，查看十神、藏干、五行和大运流年。':'根据公历出生时刻排十二宫，区分早子时和晚子时。')+'</p>'
}
function coords(d){return row(input('lat','纬度',null,d.lat,'北纬为正','number','step="any" min="-89.99999" max="89.99999"'),input('lon','经度',null,d.lon,'东经为正','number','step="any" min="-180" max="180"'))+input('tz','出生时区','time',d.tz,'Asia/Shanghai 或 +08:00')}
function render(){
 const m=modes[mode],next=mode==='synastry'&&dual==='a';
 $('#systems').innerHTML=arr.map(k=>`<button type="button" data-mode="${k}" aria-current="${(west()?'natal':mode)===k}">${modes[k][0]}</button>`).join('');
 $('#formhost').innerHTML=`<form class="panel" id="calculator">
 <div class="panel-head"><h1>${ic('star')}${m[1]}</h1><button type="button" class="text-action" data-act="sample" title="查看示例排盘">${ic('sample')}查看示例</button></div>
 ${west()?`<div class="segments"><button type="button" data-mode="natal" aria-pressed="${mode==='natal'}">${ic('user')}本命星盘</button><button type="button" data-mode="synastry" aria-pressed="${mode==='synastry'}">${ic('pair')}双人合盘</button></div>`:''}
 <div class="form-fields">${fields()}
 <p role="alert" class="form-error" hidden></p>
 <button type="submit" class="submit">${ic('star')}${next?'下一步 · 填写 B 方':m[2]}${ic('arrow')}</button></div>
 <p class="privacy">${ic('shield')}本机排盘 · AI 解读经确认后联网</p></form>`;
 document.title=m[0]+' · 命理大师';
}
function listen(e){
 if(!e.target.name||!e.target.closest('#calculator'))return;
 const d=person(),k=e.target.name;
 if(k==='houses')model().houses=e.target.value;
 else {d[k]=e.target.value;if(west()&&['lat','lon'].includes(k)){$('#open-city').textContent=d.city='自定义坐标';$('#open-city').classList.remove('ph')}}
 e.target.classList.toggle('empty',!e.target.value);
 if(k==='date'&&mode==='huangli') $$('[data-day]').forEach(btn=>{
   const day=new Date();day.setDate(day.getDate()+Number(btn.dataset.day));btn.setAttribute('aria-pressed',String(date(day)===d.date));
 });
 $('.form-error').hidden=true
}
document.addEventListener('input',listen);
document.addEventListener('change',e=>{listen(e);if(e.target.name==='houses')$('.disclose small').textContent=houses.find(x=>x[0]===model().houses)[1].split(' · ')[0];});
function edit(m=mode){
 token++;busy=false;current=null;
 if(west()&&['natal','synastry'].includes(m)&&mode!==m){
  if(!forms[m].a.date&&!forms[m].a.city&&!forms[m].a.label)forms[m].a={...model().a}
 }
 mode=m;dual='a';advanced=false;
 $('#result').hidden=true;$('#result').innerHTML='';$('#workspace').hidden=false;
 render();window.scrollTo({top:0});if(innerWidth<951)$('#systems [aria-current=true]').scrollIntoView({block:'nearest',inline:'center'});
 skyUI.ensure()
}

function clock(){let now=new Date();$('#clock').textContent=date(now).replaceAll('-','.')+'  '+hm(now)+':'+pad(now.getSeconds())}
function signal(ok){
 $('#signal').className=ok?'ok':'bad';$('#engine').textContent=ok?'本地引擎在线':'连接已断开'
}
async function health(){
 try{const r=await fetch('/api/health');signal(r.ok&&(await r.json()).service==='destiny-master')}catch{signal(false)}
}
function setMotion(on){
 window.skyUI.motion(on);
 const el=$('#motion');el.innerHTML=ic(on?'pause':'play');
 el.title=on?'暂停动效':'播放动效';el.setAttribute('aria-label',el.title)
}
function expand(yes){
 document.body.classList.toggle('expanded',yes);const el=$('#expand');
 el.innerHTML=ic(yes?'reduce':'expand');el.title=yes?'缩小星盘':'放大星盘';el.setAttribute('aria-label',el.title);window.skyUI.refresh()
}
setMotion(read('motion',skyUI.active()));document.documentElement.dataset.density=read('density','normal');
render();clock();setInterval(clock,1000);health();setInterval(health,30000);

const popup=$('#popup');
function pop(title,html){
 $('#popbody').innerHTML=`<div class="pophead"><h2 id="pop-title">${esc(title)}</h2><button type="button" class="round" data-act="dismiss" aria-label="关闭">${ic('close')}</button></div><div class="pop-content">${html}</div>`;
 popup.setAttribute('aria-labelledby','pop-title');if(!popup.open)popup.showModal();popup.scrollTop=0
}
popup.onclick=e=>{if(e.target===popup)popup.close()};
document.addEventListener('keydown',e=>{if(e.key==='Escape'&&!popup.open&&document.body.classList.contains('expanded'))expand(false)});
let toastTimeout;
function notify(text){
 const el=$('#notice');el.textContent=text;el.hidden=false;clearTimeout(toastTimeout);toastTimeout=setTimeout(()=>el.hidden=true,2450)
}
const cityData=fetch('/cities.json').then(r=>r.json()).catch(()=>[]);
let cities=[];
const flat=s=>s.toLowerCase().replace(/['’\s-]/g,'');
async function cityDialog(){
 pop('选择出生地点',`<div class="control">${ic('search')}<input type="search" class="withicon" id="city-search" placeholder="输入城市名、拼音或英文" autocomplete="off" aria-label="搜索城市"></div>
 <div class="scroll-list" id="matches"></div><button class="btn" data-act="custom">${ic('pin')}手动输入经纬度与时区</button>
 <p class="advice"><small>城市坐标为参考点，可在高级设置中修正。<br>本地摘编自 <a href="https://www.geonames.org/" target="_blank" rel="noreferrer">GeoNames</a> · <a href="https://creativecommons.org/licenses/by/4.0/" target="_blank" rel="noreferrer">CC BY 4.0</a></small></p>`);
 const field=$('#city-search');field.focus();cities=await cityData;
 if(!field.isConnected)return;
 function search(){
   const q=flat(field.value).replace(/市$/,'');
   const data=cities.map(([name,area,lat,lon,tz,en],i)=>{
    let cn=flat(name),enq=flat(en),a=flat(area);
    const rank=!q||cn===q||enq===q?1:cn.startsWith(q)||enq.startsWith(q)?2:(cn+a+a+cn+enq).includes(q)?3:0;
    return {name,area,lat,lon,tz,en,rank,i}
   }).filter(x=>x.rank).sort((a,b)=>a.rank-b.rank).slice(0,60)
   $('#matches').innerHTML=data.map(c=>`<button class="list-line" data-city="${c.i}"><span><strong>${esc(c.name)}${c.area===c.name?'':' · '+esc(c.area)}</strong><small>${esc(c.en)}　${esc(c.tz)}</small></span>${ic('plus')}</button>`).join('')||'<p class="note">没有找到城市，可手动输入坐标和时区。</p>';
   $('#matches').scrollTop=0
 }
 field.oninput=search;search();
 field.onkeydown=e=>{if(e.key==='Enter'&&!e.isComposing)$('#matches button')?.click()}
}
function settings(){
 pop('界面设置',`<div class="setting-row"><div><h3>动态星空</h3><p>控制粒子、星核和轨道动画</p></div><button class="switch" role="switch" data-act="motion" aria-label="动态星空" aria-checked="${skyUI.active()}"></button></div>
 <h3>星空亮度</h3><div class="segments">${['low','normal','high'].map((s,i)=>`<button data-light="${s}" aria-pressed="${document.documentElement.dataset.density===s}">${['柔和','标准','明亮'][i]}</button>`).join('')}</div>
 <button class="btn" data-act="resetSky">${ic('rotate')}恢复星盘方向</button>
 <div class="sep"></div><p>计算记录在刷新页面后清除。手动保存的资料只保存在此浏览器，可从历史记录中删除。</p>`)
}
const meanings=['行动和创造','资源和实际条件','信息和交流','感受和联结'];
const styles=['发起新安排','维持并深化','灵活调整'];
let index=0;
window.showSign=async id=>{
 index=(id+12)%12;const n=index,[name,en,path]=SIGNS[n];
 pop('星座图鉴',`<div class="sign-card"><svg class="ic" viewBox="0 0 24 24"><path d="${path}"/></svg><h3>${name}座</h3><span>${en.toUpperCase()}</span></div><div id="sign-more">正在读取星座资料…</div><button class="btn" data-act="sun">${ic("date")}按公历生日查询太阳星座</button>`)
 const target=$('#sign-more');
 try{
 const res=await request('calculate',{mode:'zodiac',query:name}),q=res.signs[0];if(!target.isConnected)return;
 target.innerHTML=`<div class="sign-card"><div class="meta-row"><b>${q.element}</b><b>${q.modality}模式</b><b>${q.polarity}</b></div></div>
 <p style="margin:18px 0 8px">在西方占星中，${q.element}侧重${meanings[n%4]}，${q.modality}模式侧重${styles[n%3]}。这些是传统象征，不代表个人能力。</p>
 <div class="sign-line">黄经区间 <b>${q.start_longitude_deg}° – ${q.start_longitude_deg+30}°</b></div>
 <div class="sign-line">起始中气 <b>${q.start_term}</b></div>
 <div class="sign-line">对宫星座 <b>${q.opposite}</b></div>
 <div class="sign-line">守护星 <b>${q.traditional_ruler}${q.modern_ruler!==q.traditional_ruler?'（传统） · '+q.modern_ruler+'（现代）':''}</b></div>
 <div class="sign-switch"><button class="round" aria-label="上一星座" data-step="-1">${ic('back')}</button>${pad(n+1)} / 12<button class="round" aria-label="下一星座" data-step="1">${ic('arrow')}</button></div>`
 }catch(e){target.textContent=e.message}
};
async function request(endpoint,params){
 let res;
 try{res=await fetch('/api/'+endpoint,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(params),signal:AbortSignal.timeout(25000)})}
 catch(e){health();throw new Error('无法连接本机服务，请检查启动窗口是否仍在运行。')}
 if(!res.ok){const err=await res.json();throw new Error(err.message||'无法完成计算，请核对输入。')}
 if(endpoint==='report')return res.text();
 const data=await res.json();
 if(endpoint==='calculate')Object.defineProperty(data,'chartKey',{value:res.headers.get('X-Chart-Key')});
 return data
}
function help(){
 pop('使用说明',`<h3>选择工具</h3><p>顶部可切换七项工具。点击“查看示例”可直接查看用示例资料计算的结果，不会改变你当前填写的内容。</p>
 <h3>查看星盘</h3><p>首页粒子图为可旋转的视觉演示，点选外圈符号可查看星座分类。提交后才会生成实际盘面。双人合盘分别录入 A、B，比较盘宫线以 A 为准。</p>
 <h3>日期与出生地</h3><p>使用公历与当地时间。西方星盘请核对出生时区和坐标，尤其注意历史夏令时。没有确切时间时不要自行填写正午。</p>
 <h3>AI 深度解读</h3><p>排盘后点击“AI 深度解读”，查看将发送的盘面摘要，按需填写问题。确认后通过本机 Codex 联网生成，使用当前登录账号的额度。可取消或重新生成。保存解读会同时保留排盘资料和报告。</p>
 <h3>记录与导出</h3><p>点击“保存”可在此浏览器保留资料，历史记录按原输入重新计算。保存过的报告可直接重读，不会自动发起 AI 请求。导出文件包含所填资料，请妥善保管。</p>`)
}
function sample(m){
 const d=initial(m);
 if(west()){
  Object.assign(d.a,{label:'格林尼治示例',date:'2023-10-14',time:'18:56',city:'格林尼治',lat:51.47694444444,lon:0,tz:'Europe/London'});
  Object.assign(d.b,{label:'华盛顿示例',date:'2019-12-26',time:'00:14',city:'华盛顿',lat:38.9,lon:-77.03333333333,tz:'America/New_York'})
 }else if(m==='fengshui'){Object.assign(d,{birth_year:'1990',orientation:'朝135°'})}
 else if(m!=='huangli'&&m!=='qimen'){Object.assign(d,{date:'1990-05-04',time:'14:30'});if(m==='name')d.surname='张'}
 return d
}
function validate(p,where=''){
 if(!p.date||!p.time)throw Error(where+'请填写完整的日期和时间。');
 if(p.lat===''||p.lon===''||!p.tz.trim())throw Error(where+'请先选择出生城市，或填写经纬度和时区。')
}
function payload(d){
 const time=p=>p.date+' '+p.time;
 function pack(p,label){validate(p,label+' · ');return {label:p.label.trim()||label,birth:time(p),tz:p.tz.trim(),lat:Number(p.lat),lon:Number(p.lon)}}
 if(mode==='natal')return {mode,person:pack(d.a,'本命盘'),houses:d.houses};
 if(mode==='synastry')return {mode,a:pack(d.a,'A'),b:pack(d.b,'B'),houses:d.houses};
 if(mode==='huangli'){if(!d.date)throw Error('请选择公历日期。');return {mode,date:d.date}}
 if(mode==='fengshui'){
  if(!d.birth_year||!d.orientation.trim()||!d.year)throw Error('请填写出生年份、已确认的住宅坐向和流年年份。');
  return {mode,...d}
 }
 if(!d.date||!d.time)throw Error('请填写完整的日期和时间。');
 if(mode==='name'&&!d.surname.trim())throw Error('请填写姓氏。');
 if(mode==='bazi'&&!d.year)throw Error('请填写流年起始年份。');
 const {label,date,time:_,...rest}=d;return {mode,...rest,birth:time(d)}
}
function hint(message){
 const el=$('.form-error');el.hidden=false;el.textContent=message;el.scrollIntoView({block:'nearest'})
}
function title(entry){
 const d=entry.fields,k=entry.mode;
 if(k==='natal')return [d.a.label,d.a.date,d.a.city].filter(Boolean).join(' · ');
 if(k==='synastry')return [d.a.label||d.a.date,d.b.label||d.b.date].join(' × ');
 if(k==='fengshui')return d.orientation+' · '+d.year+' 年';
 return [d.label||d.surname,d.date,d.time,d.gender].filter(Boolean).join(' · ')
}
const saved=()=>read('records',[]).filter(e=>arr.concat('synastry').includes(e.mode)&&e.fields);
function historyPanel(){
 const archive=saved(),temp=recent.filter(e=>!archive.some(a=>a.id===e.id));
 const list=(items,perm)=>items.map((e,i)=>`<div class="list-line">
 <button data-load="${perm?'saved':'recent'}" data-key="${esc(e.id)}"><span><strong>${modes[e.mode][3]}${e.demo?' · 示例':''}${e.reading?' · 含解读':''}</strong>
 <small>${esc(title(e))}</small></span></button><button class="round" type="button" data-remove="${esc(e.id)}" title="删除记录" aria-label="删除记录">${ic('trash')}</button></div>`).join('');
 pop('历史记录',(archive.length?'<h3>保存在此浏览器</h3><div class="scroll-list">'+list(archive,true)+'</div>':'')+(temp.length?'<h3>本次打开 · 刷新后清除</h3><div class="scroll-list">'+list(temp,false)+'</div>':'')+
 (archive.length||temp.length?'<p class="advice">点击记录将使用原始输入重新计算。</p>':`<div class="empty-info">${ic('history')}<p>还没有排盘记录</p><p><small>完成一次排盘后，可在这里重新查看。</small></p></div>`))
}
function save(){
 const entries=saved(),already=entries.some(e=>e.id===current.entry.id);
 if(!already&&!store('records',[{...current.entry,reading:undefined},...entries]))return notify('浏览器存储不可用，请改用导出');
 savedButton();notify('已保存到本机浏览器')
}
function savedButton(){
 const b=$('#save-btn');if(!b||!current)return;
 const ok=saved().some(e=>e.id===current.entry.id);
 b.innerHTML=ic(ok?'check':'save')+(ok?'已保存':'保存排盘');b.disabled=ok
}
function download(standalone){
 const {data,report,entry}=current;
 const content=standalone?report:JSON.stringify(data,null,2);
 const url=URL.createObjectURL(new Blob([content],{type:standalone?'text/html;charset=utf-8':'application/json;charset=utf-8'}));
 const a=document.createElement('a');a.href=url;a.download=modes[entry.mode][3]+'-'+date()+(standalone?'.html':'.json');
 a.click();setTimeout(()=>URL.revokeObjectURL(url),10000)
}


async function submit(d,existing=null,demo=false){
 if(busy)return;
 let params;
 try{
  if(!existing&&!demo&&mode==='synastry'&&dual==='a'){validate(d.a,'A · ');dual='b';advanced=false;render();return}
  params=payload(d)
 }catch(e){return hint(e.message)}
 const ticket=++token;
 busy=true;$('.form-error').hidden=true;
 const btn=$('#calculator .submit');btn.disabled=true;
 btn.innerHTML=ic('star')+'计算中…';
 const entry=existing||{mode,fields:JSON.parse(JSON.stringify(d)),demo,id:String(Date.now())};
 try{
  const [data,report]=await Promise.all([request('calculate',params),west()?request('report',params):null]);
  if(ticket!==token)return;
  const details=west()?window.renderWestern(mode,data,report):window.renderEastern(mode,data);
  current={entry,data,report};
  recent=[entry,...recent.filter(x=>x.id!==entry.id)].slice(0,30);
  $('#result').innerHTML=`<div class="resultbar"><button class="back" data-act="edit">${ic('back')}${entry.demo?'返回填写':'修改资料'}</button>
  <div class="exporters"><button class="btn" id="save-btn" data-act="save">${ic('save')}保存排盘</button>
  <button class="btn" data-act="json">${ic('download')}导出 JSON</button>
  ${west()?'<button class="btn accent" data-act="report">'+ic('book')+'下载星盘报告</button>':''}</div></div>
  <div class="result-title"><h1>${modes[mode][3]}${entry.demo?'<small>示例</small>':''}</h1><p>${esc(west()?title(entry):entry.fields.label)}</p>
  <button id="open-reading" aria-expanded="false" aria-controls="reading-root">${ic('star')}AI 深度解读</button></div>
  <div id="reading-root" hidden></div>
  ${details}<div class="result-end"><button class="btn" data-act="edit">${ic('back')}返回编辑</button><button class="btn" data-act="fresh">${ic('plus')}新建查询</button></div>`;
  savedButton();$('#workspace').hidden=true;$('#result').hidden=false;window.scrollTo({top:0});
  window.readings.attach({entry,params,key:data.chartKey,request,ic,esc,notify,
    stored:!!entry.reading && saved().some(v=>v.id===entry.id&&v.reading?.created_at===entry.reading.created_at),
    persist(report){
      const next=[{...entry,reading:report},...saved().filter(x=>x.id!==entry.id)];
      if(!store('records',next)){notify('存储空间不足，请下载报告');return false}
      savedButton();notify('排盘和解读已保存在此浏览器');return true
    }
  });
  document.title=modes[mode][3]+' · 命理大师';
 }catch(e){if(ticket===token){render();hint(e.message)}}
 finally{if(ticket===token)busy=false}
}
document.addEventListener('submit',e=>{if(e.target.id==='calculator'){e.preventDefault();submit(model())}});
document.addEventListener('click',e=>{
 const btn=e.target.closest('button');if(!btn)return;
 const b=btn.dataset;
 if(b.mode){edit(b.mode);return}
 if(b.gender){model().gender=b.gender;render();return}
 if(b.person){dual=b.person;advanced=false;render();return}
 if(b.day){const t=new Date();t.setDate(t.getDate()+Number(b.day));model().date=date(t);render();return}
 if(b.city){
  const [name,region,lat,lon,tz]=cities[+b.city];
  Object.assign(person(),{city:name===region?name:name+' · '+region,lat,lon,tz});
  popup.close();render();return
 }
 if(b.light){
   store('density',b.light);document.documentElement.dataset.density=b.light;
   $$('[data-light]').forEach(x=>x.setAttribute('aria-pressed',String(x===btn)));return
 }
 if(b.step){showSign(index+Number(b.step));return}
 if(b.load){
  const item=(b.load==='saved'?saved():recent).find(x=>x.id===b.key);if(!item)return historyPanel();
  popup.close();edit(item.mode);forms[item.mode]=JSON.parse(JSON.stringify(item.fields));render();submit(model(),item);return
 }
 if(b.remove){
  pop('删除这条记录？',`<p>将从本次浏览和本机已保存的记录中移除。</p><div class="row"><button class="btn" data-act="history">取消</button><button class="btn warn" data-drop="${esc(b.remove)}">删除</button></div>`);return
 }
 if(b.drop){
  if(saved().some(e=>e.id===b.drop)&&!store('records',saved().filter(e=>e.id!==b.drop)))return pop('删除失败','请检查浏览器存储权限。');
  recent=recent.filter(e=>e.id!==b.drop);window.readings.remove(b.drop);
  if(current?.entry.id===b.drop){forms[mode]=initial(mode);edit()}
  savedButton();historyPanel();return
 }
 switch(b.act){
 case 'home':edit('natal');break;
 case 'motion':setMotion(!skyUI.active());store('motion',skyUI.active());$('#popbody .switch')?.setAttribute('aria-checked',String(skyUI.active()));break;
 case 'resetSky':skyUI.reset();popup.close();break;
 case 'expand':expand(!document.body.classList.contains('expanded'));break;
 case 'help':help();break;
 case 'gallery':gallery();break;
 case 'sun':sunForm();break;
 case 'settings':settings();break;
 case 'history':historyPanel();break;
 case 'dismiss':popup.close();break;
 case 'city':cityDialog();break;
 case 'custom':popup.close();advanced=true;render();$('#f-lat').focus();break;
 case 'more':advanced=!advanced;render();if(advanced)$('#calculator .submit').scrollIntoView({block:'nearest'});break;
 case 'now':model().date=date();model().time=hm();render();break;
 case 'sample':submit(sample(mode),null,true);break;
 case 'edit':edit();break;
 case 'fresh':forms[mode]=initial(mode);edit();break;
 case 'save':save();break;
 case 'report':download(true);break;
 case 'json':download(false);break
 }
});

function sunForm(){
 pop('按生日查星座',`<form class="adv-in" id="birthday">
 <div class="field"><label for="sun-date">公历生日</label><div class="control"><input id="sun-date" type="date" required></div></div>
 <div class="field"><label for="sun-zone">出生时区<small>选填</small></label><div class="control"><input id="sun-zone" placeholder="如 Asia/Shanghai 或 +08:00"></div></div>
 <p class="note">不确定时区可留空。若生日接近换座时刻，结果会保留两种可能。</p>
 <button type="submit" class="submit">查询太阳星座</button><div id="sun-info" aria-live="polite"></div></form>`)
 $('#birthday').onsubmit=async e=>{
   e.preventDefault();const el=$('#sun-info');
   try{
     const d=await request('calculate',{mode:'sun',date:$('#sun-date').value,tz:$('#sun-zone').value.trim()});
     if(!el.isConnected)return;
     const single=d.resolution==='single';
     el.innerHTML=(single?[d.sun]:d.candidates).map(q=>`<button type="button" class="list-line" data-view-sign="${q.start_longitude_deg/30}"><strong>${esc(q.sign)}</strong> ${esc(q.element)} · ${esc(q.modality)}${ic('arrow')}</button>`).join('')+(single?'':`<p>交界时间约为 ${esc(d.transition_at.replace('T',' '))}。需要核对出生时刻和时区。</p>`);
     el.querySelectorAll('button').forEach(el=>el.onclick=()=>showSign(+el.dataset.viewSign))
   }catch(err){el.textContent=err.message}
 }
}
async function gallery(){
 pop('知宜生活卡片库','<div id="card-shelf">正在读取本地归档…</div>');
 const shelf=$('#card-shelf');
 try{
  const r=await fetch('/api/cards'),{dates}=await r.json();
  if(!shelf.isConnected)return;
  if(!dates?.length){shelf.textContent='暂时没有完整的双卡归档。';return}
  let i=dates.indexOf(model().date);if(i<0)i=dates.length-1;
  const draw=()=>{
   const d=dates[i];
   shelf.innerHTML=`<div class="shelf-head"><button class="btn" id="prev" ${i?'':'disabled'} aria-label="上一期">${ic('back')}</button>
   <div class="control"><select aria-label="选择归档日期">${dates.map((v,n)=>`<option value="${n}" ${n===i?'selected':''}>${v}</option>`).reverse().join('')}</select>${ic('down')}</div>
   <button class="btn" id="next" ${i===dates.length-1?'disabled':''} aria-label="下一期">${ic('arrow')}</button></div>
   <div class="shelf-pair">${[1,2].map(n=>`<div><a href="/api/cards/${d}/${n}.png" target="_blank" rel="noreferrer"><img alt="${d} · 知宜生活卡片 ${n}" src="/api/cards/${d}/${n}.png"></a><a download="${d}-${n}.png" href="/api/cards/${d}/${n}.png">下载原图 0${n}</a></div>`).join('')}</div><p class="advice">第 ${i+1} / ${dates.length} 期　·　点击卡片查看原图</p>`;
   $('#prev').onclick=()=>{i--;draw()};$('#next').onclick=()=>{i++;draw()};
   shelf.querySelector('select').onchange=e=>{i=+e.target.value;draw()}
  };draw()
 }catch{if(shelf.isConnected)shelf.textContent='读取失败，请检查本机服务。'}
}
})();
