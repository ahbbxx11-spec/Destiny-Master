// 每份报告只跟随当次排盘。临时任务在页面内存中，手动保存才写入本机浏览器。
(() => {
'use strict';
const sessions = new Map();
const prompts = {
  natal:['性格与情绪','事业与协作','关系与沟通'],
  synastry:['双方需求','沟通摩擦','合作与边界'],
  bazi:['命局与喜忌','事业与成长','大运与流年'],
  ziwei:['命宫与身宫','事业与迁移','关系与相处'],
  qimen:['沟通与谈判','求职选择','出行准备'],
  name:['姓氏连读','寓意与出处','候选对比'],
  huangli:['今日宜忌','日程安排','生活与穿搭'],
  fengshui:['坐向复核','人宅分组','流年方位']
};
const readme = {
  name:'会包含姓氏、候选姓名、四柱和评分，不含原始出生日期或偏好字原文。',
  qimen:'会包含起局日期、时刻和九宫数据。',
  huangli:'会包含查询日期、宜忌、吉时和配色等信息。',
  fengshui:'会包含宅卦、坐向、命卦及飞星，不含出生年份。',
  synastry:'两人分别用 A、B 标记。请确认有权使用双方资料。'
};
const cleanHeading=s=>s.replace(/^(?:[一二三四五六七八九十]+|\d+)[.．、]\s*/,'');
function validReport(r){
 return r && typeof r.title==='string'&&Array.isArray(r.sections)&&r.sections.every(s=>s&&typeof s.heading==='string')&&Array.isArray(r.sources)
}
function attach(env){
 const {entry,key,params,request,ic,esc,notify,persist}=env;
 const root=document.querySelector('#reading-root'),toggle=document.querySelector('#open-reading');
 const sid=entry.id;
 let s=sessions.get(sid);
 const prior=validReport(entry.reading)?entry.reading:null;
 if(!s||s.key!==key){
   const report=prior?.chart_key===key?prior:null;
   s={key,step:report?'done':'new',question:report?.question||'',report,run:0,open:false,job:null,stored:!!report&&env.stored};
   sessions.set(sid,s)
 }
 if(s.report)entry.reading=s.report;
 // 限制浏览器内存，不清除尚未结束的任务。
 for(const [id,state] of sessions){
   if(sessions.size<=30)break;
   if(id!==sid&&!state.job)sessions.delete(id)
 }
 const alive=()=>root.isConnected&&sessions.get(sid)===s;
 const remote=(action,data={})=>request('reading/'+action,data);
 const base={chart:params,chart_key:key};
 const btn=(act,label,ico='',cls='')=>`<button class="btn ${cls}" type="button" data-ai="${act}">${ico?ic(ico):''}${label}</button>`;
 const sources=files=>`<ul class="ai-files">${files.map(f=>`<li>${esc(f)}</li>`).join('')}</ul>`;
 const titleLine=()=>`<div class="ai-top"><strong>${ic('star')} AI 深度解读</strong>
    <button type="button" class="round" data-ai="close" aria-label="收起解读">${ic('close')}</button></div>`;
 const hide=()=>{s.open=false;paint()};
 const rerun=async()=>{
   s.open=true;s.step='preparing';s.message='';s.preview=null;paint();
   const run=++s.run;
   try{
     const p=await remote('preview',base);if(run!==s.run)return;
     s.preview=p;s.step='form'
   }catch(err){if(run!==s.run)return;s.message=err.message;s.step='failed'}
   s.draw()
 };
 function form(){
   const p=s.preview;
   const notice=readme[entry.mode]||'';
   const details=`<details class="ai-disclosure"><summary>查看将发送的盘面与引用资料</summary>
     <p>以下是引擎提取的盘面字段。你的提问会单独发送。</p>
     <pre tabindex="0">${esc(JSON.stringify(p.facts,null,2))}</pre>
     <b>采用的项目资料</b>${sources(p.sources)}</details>`;
   return `<div class="ai-form">
     <div class="ai-topic"><label for="ai-question">想重点了解什么？<span>选填，留空生成综合报告</span></label>
      <div class="ai-presets">${prompts[entry.mode].map(label=>btn('topic',label)).join('')}</div>
      <textarea id="ai-question" maxlength="400" rows="3" placeholder="可以补充具体情境或问题，请勿填写身份证号、电话等个人信息。">${esc(s.question)}</textarea>
      <small id="ai-n">${s.question.length} / 400</small>
     </div>
     <div class="ai-notice">
      <span class="ai-route">${ic('book')} ${esc(p.mode_label)}　·　${esc(p.skill)}</span>
      <p>确认后通过本机 Codex 向 OpenAI 发送盘面摘要、提问和项目规则，使用当前账号额度。${notice}不会自动附上昵称、原始出生时间或地点。盘面仍可能具有识别性。</p>
      ${details}
     </div>
     </div>
     ${p.ready?'':'<p class="ai-error">没有找到 Codex CLI，请检查安装后重试。</p>'}
     <div class="ai-buttons">${s.report?btn('previous','返回上次报告','back'):''}${p.ready?btn('start','确认发送并生成','star','ai-primary'):btn('retry','重新检查','rotate')}</div>`
 }
 function reportView(){
   const r=s.report;
   const sections=r.sections.map((sect,i)=>`<section class="ai-section" id="reading-part-${i}">
    <h3><span>${String(i+1).padStart(2,'0')}</span>${esc(cleanHeading(sect.heading))}</h3>
    <p class="ai-basis"><b>盘面依据</b>${esc(sect.evidence)}</p>
    <p>${esc(sect.analysis)}</p>
    <p class="ai-advice"><b>可以试试</b>${esc(sect.advice)}</p>
   </section>`).join('');
   const actions=`<div class="ai-buttons">${s.stored?'<span class="ai-stored">已保存解读</span>':btn('save','保存解读','save') }
     ${btn('html','下载 HTML','download') }${btn('md','Markdown','download') }${btn('rerun','重新解读','rotate')}</div>`;
   return `<div class="ai-meta"><span>${esc(r.provider)}　/　${esc(r.skill)}</span><span>${esc(r.created_at?.slice(0,16).replace('T',' '))}</span></div>
    <article class="ai-read"><h2>${esc(r.title)}</h2>
    ${r.question?`<p class="ai-question">关注的问题　${esc(r.question)}</p>`:''}
    <p class="ai-summary">${esc(r.summary)}</p>
    ${actions}
    <nav class="ai-contents" aria-label="报告章节">${r.sections.map((sect,i)=>`<button data-jump="${i}">${i+1}　${esc(cleanHeading(sect.heading))}</button>`).join('')}</nav>
    ${sections}
    <div class="ai-limit"><b>解读边界</b><p>${esc(r.limitations)}</p>
    <details class="ai-disclosure"><summary>本次引用的项目资料</summary>${sources(r.sources)}</details>
    <p>AI 生成的解读可能有误，仅供民俗文化研究和娱乐参考。</p></div>
    ${actions}<button type="button" data-ai="close" class="ai-return">收起报告，查看盘面 ${ic('down')}</button>
    </article>`
 }
 function paint(){
   if(!alive())return;
   const running=['running','stopping','starting'].includes(s.step);
   toggle.innerHTML=ic('star')+(running?'解读中…':s.open?'收起解读':s.report?'查看 AI 解读':'AI 深度解读');
   toggle.setAttribute('aria-expanded',String(s.open));root.hidden=!s.open;
   if(!s.open){root.innerHTML='';return}
   let inner;
   if(s.step==='form')inner=form();
   else if(s.step==='done')inner=reportView();
   else if(s.step==='failed'||s.step==='cancelled'){
     inner=`<div class="ai-feedback"><p class="${s.step==='failed'?'ai-error':''}">${esc(s.message)}</p>
      <div class="ai-buttons">${s.report?btn('previous','查看上次报告','back'):''}${btn('retry','重新核对','rotate')}</div></div>`
   }else if(s.step==='offline'){
     inner=`<div class="ai-feedback"><p>暂时无法查询原任务。重新连接只查询进度，不会再次发送盘面。</p>
        <div class="ai-buttons">${btn('reconnect','重新连接','rotate')}${btn('cancel','取消生成')}</div></div>`
   }else{
     const msg=s.step==='preparing'?'正在本机核对盘面和 Skill':s.step==='starting'?'正在提交解读':s.step==='stopping'?'正在停止解读':'正在生成详细分析报告';
     inner=`<div class="ai-working" role="status"><span class="ai-orbit"></span><div><strong>${msg}</strong>
      <p id="ai-elapsed">${running?'可收起面板查看原盘，请保持页面打开。':'尚未向模型发送数据。'}</p></div>
       ${s.step==='running'?btn('cancel','取消生成'):''}</div>`
   }
   root.innerHTML=titleLine()+inner
 }
 s.draw=paint;
 async function begin(){
   if(s.step!=='form'||!s.preview?.ready)return;
   const run=++s.run;
   s.step='starting';s.started=Date.now();s.message='';paint();
   try{
    const answer=await remote('start',{...base,preview_key:s.preview.preview_key,question:s.question,consent:true});
    if(run!==s.run){remote('cancel',{job:answer.job}).catch(()=>{});return}
    s.job=answer.job;step(answer,run)
   }catch(e){if(run!==s.run)return;s.step='failed';s.message=e.message;s.draw()}
 }
 async function poll(run,missed=0){
  if(run!==s.run||!s.job)return;
  try{step(await remote('status',{job:s.job}),run)}
  catch(e){
   if(run!==s.run)return;
   if(missed<3){setTimeout(()=>poll(run,missed+1),1750);return}
   if(e.message.includes('任务已过期')){s.step='failed';s.message=e.message;s.job=null}
   else s.step='offline';
   s.draw()
  }
 }
 function step(answer,run){
   if(run!==s.run)return;
   const last=s.step;
   if(answer.state==='running'||answer.state==='stopping'){
     s.step=last==='stopping'?'stopping':answer.state;
     if(s.step!==last)s.draw();
     if(alive()&&root.querySelector('#ai-elapsed'))root.querySelector('#ai-elapsed').textContent='已用 '+Math.floor((Date.now()-s.started)/1000)+' 秒 · 可收起面板查看盘面，请保持页面打开。';
     setTimeout(()=>poll(run),1400);return
   }
   s.job=null;
   if(answer.state==='done'&&validReport(answer.report)&&answer.report.chart_key===s.key){
    s.report=answer.report;s.entry.reading=s.report;s.stored=false;s.step='done';s.preview=null;
    if(alive()&&!s.open)notify('AI 报告已生成，点击查看解读')
   }else{s.step=answer.state==='cancelled'?'cancelled':'failed';s.message=answer.message||'报告与当前盘面不符，请重新核对。'}
   s.draw()
 }
 s.entry=entry;
 toggle.onclick=()=>{
   if(s.open)return hide();
   s.open=true;
   if(s.step==='new')rerun();else paint();
   root.scrollIntoView({block:'nearest'})
 };
 root.oninput=e=>{if(e.target.id==='ai-question'){s.question=e.target.value;root.querySelector('#ai-n').textContent=s.question.length+' / 400'}};
 root.onclick=async e=>{
   const b=e.target.closest('button');if(!b)return;
   if(b.dataset.jump!==undefined){root.querySelector('#reading-part-'+b.dataset.jump)?.scrollIntoView({block:'start'});return}
   switch(b.dataset.ai){
    case 'start':begin();break;
    case 'reconnect':if(s.step==='offline'){s.step='running';paint();poll(s.run)}break;
    case 'close':hide();toggle.scrollIntoView({block:'nearest'});toggle.focus({preventScroll:true});break;
    case 'retry':case 'rerun':rerun();root.scrollIntoView({block:'nearest'});break;
    case 'previous':s.step='done';paint();break;
    case 'topic':{
      const el=root.querySelector('textarea'),v=b.textContent;
      if(!el.value.includes(v))el.value=(el.value.trim()?el.value.trim()+'，':'')+v;
      el.value=el.value.slice(0,400);el.dispatchEvent(new Event('input',{bubbles:true}));el.focus();break
    }
    case 'cancel':{
      const run=s.run;
      if(!s.job||!['running','offline'].includes(s.step))return;
      const wasOffline=s.step==='offline';
      s.step='stopping';paint();
      try{const result=await remote('cancel',{job:s.job});if(wasOffline)step(result,run)}
      catch(err){if(run===s.run&&s.job){s.step=wasOffline?'offline':'running';paint();notify('取消失败，请再试一次')}}
      break
    }
    case 'save':if(persist(s.report)){s.stored=true;paint()}break;
    case 'html':case 'md':{
      const web=b.dataset.ai==='html',r=s.report;
      const text=web?readingExport.html(r):readingExport.markdown(r);
      const url=URL.createObjectURL(new Blob([text],{type:(web?'text/html':'text/markdown')+';charset=utf-8'}));
      const a=document.createElement('a');a.href=url;a.download=r.mode_label+'-AI解读-'+r.created_at.slice(0,10)+(web?'.html':'.md');
      a.click();setTimeout(()=>URL.revokeObjectURL(url),10000);break
    }
   }
 };
 paint()
}
function remove(id){
 const s=sessions.get(id);if(!s)return;
 s.run++;
 if(s.job)fetch('/api/reading/cancel',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({job:s.job})}).catch(()=>{});
 if(s.entry)delete s.entry.reading;
 Object.assign(s,{stored:false,open:false,preview:null,report:null,question:'',job:null,step:'new'});
 s.draw();sessions.delete(id)
}
window.readings={attach,remove};
})();
