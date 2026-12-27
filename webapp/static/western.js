// 离线版报告与交互版共用同一份星图坐标与数据表。只提取绘图原语和表格单元格。
(() => {
  'use strict';
  const escape = {'&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#39;'};
  const e = value => String(value ?? '—').replace(/[&<>"']/g, ch => escape[ch]);
  const list = (xs, fn) => Array.from(xs, fn).join('');
  const aspects = [[0,'合相'],[60,'六合'],[90,'刑相'],[120,'拱相'],[180,'对冲']];
  const methods = {placidus:'Placidus',whole:'整宫制',equal:'等宫制'};
  const symbols = {太阳:'☉',月亮:'☽',ASC:'ASC',MC:'MC',DSC:'DSC',IC:'IC'};
  const names = {ASC:'上升',MC:'天顶',DSC:'下降',IC:'天底'};
  const ink = {
    '#142f42':'#d6dcff', '#fffdf8':'#0b1026', '#15766d':'#7ee6ff', '#b64f35':'#d6afff', '#b18432':'#ffdc85',
    '#f9e7de':'#2b1e37', '#f2ead7':'#2d2535', '#e0f0ec':'#102a3d', '#e6edf6':'#212049',
    '#a2442c':'#ff9eae', '#896528':'#ffdc97', '#116b65':'#79e8fc', '#315c87':'#b6aeff',
    '#7e9292':'#a5b4f0', '#ced4cd':'#4d5389', '#94a19d':'#7279c5', '#f3f2e9':'#1b2146',
    '#9dafa9':'#656da3', '#d4dbd7':'#333a68', '#879c99':'#878fc4'
  };
  const allowed = new Set(('viewBox width height role text-anchor font-family stroke-linecap stroke-linejoin '+
    'd x y cx cy r rx transform fill stroke opacity stroke-width stroke-dasharray stroke-opacity font-size font-weight paint-order data-angle').split(' '));

  function diagram(doc, second) {
    const svg = doc.querySelector('.diagram svg');
    if (!svg) throw new Error('报告缺少星图，请重新排盘。');
    for (const node of [svg,...svg.querySelectorAll('*')]) {
      if (!['svg','title','desc','g','text','rect','path','circle'].includes(node.localName)) {
        node.remove();
        continue;
      }
      for (const attr of [...node.attributes]) {
        if (!allowed.has(attr.name) || /url\s*\(/i.test(attr.value)) {
          node.removeAttribute(attr.name);
        } else if (attr.name === 'fill' || attr.name === 'stroke') {
          const c = ink[attr.value] || 'none';
          attr.value = second && c === '#7ee6ff' ? '#d6afff' : c;
        }
      }
    }
    svg.classList.add('west-svg');
    return svg.outerHTML;
  }

  const degree = value => {
    const minutes = Math.floor(Number(value) * 60);
    return `${Math.floor(minutes/60)}°${String(minutes%60).padStart(2,'0')}′`;
  };

  function person(c, key, paired) {
    const input = c.input;
    const pts = {...c.bodies,...c.angles};
    const order = paired ? ['太阳','月亮','ASC'] : ['太阳','月亮','ASC','MC','DSC','IC'];
    const core = list(order, k => {
      const x = pts[k];
      return `<div class="west-pos"><span><b>${symbols[k]}</b>${names[k] || k}</span>
        <strong>${e(x.sign)}</strong><span>${e(degree(x.degree))}</span><small>${e(x.house)} 宫</small></div>`;
    });
    const stats = c.distribution.bodies, els = Object.entries(stats.elements);
    const bar = list(els, ([,n],i) => n ? `<i class="west-el-${i}" style="flex:${Number(n)}"></i>` : '');
    const legend = list(els, ([k,n],i) => `<span><i class="west-el-${i}"></i>${e(k)} ${e(n)}</span>`);
    const ambient = list(Object.entries(stats.modalities), ([k,n]) => `<span>${e(k)} ${e(n)}</span>`);
    const backward = Object.entries(c.bodies).filter(([,v])=>v.retrograde).map(([key])=>key);
    const [day, time] = input.local.split('T');
    const location = `${Number(input.lat).toFixed(5)}°, ${Number(input.lon).toFixed(5)}°`;
    return `<section class="west-person west-${key}">
      <div class="west-id"><b>${key}</b><div><h3>${e(input.label)}</h3>
        <p>${e(day)}　${e(time.slice(0,8))}　UTC${e(time.slice(8))}</p>
        <p>${e(input.tz)}　·　${e(location)}</p></div></div>
      <div class="west-points">${core}</div>
      <div class="west-elements"><div class="west-bar">${bar}</div>
        <div class="west-count">${legend}</div>
        <div class="west-modes">${ambient}<small>十天体</small></div>
      </div>
      ${paired ? '' : `<div class="west-back"><small>逆行天体</small>${e(backward.join('、')||'无')}</div>`}
    </section>`;
  }

  function filters(rows) {
    const switches = [[-1, '全部'],...aspects].map(([a, label]) => {
      const count = a === -1 ? rows.length : rows.filter(r=>r.angle===a).length;
      if (a !== -1 && !count) return '';
      return `<button type="button" class="west-c${a}" data-west-filter="${a}" aria-pressed="${a===-1}">
        ${a===-1?'':'<i></i>'}${label} <small>${count}</small></button>`;
    });
    return `<div class="west-filters" role="group" aria-label="筛选相位">${switches.join('')}</div>`;
  }

  function table(src, title, tag) {
    if (!src) throw new Error('星盘数据表缺失，请重新排盘。');
    const head = list(src.querySelectorAll('thead th'), n => `<th scope="col">${e(n.textContent)}</th>`);
    const body = list(src.querySelectorAll('tbody tr'), r => {
      const attr = r.hasAttribute('data-angle') ? ` data-angle="${e(r.dataset.angle)}"` : '';
      return `<tr${attr}>${list(r.cells, cell => {
        const cls = cell.querySelector('.rev') ? 'west-rev' : cell.querySelector('.deg') ? 'west-kind'
          : cell.querySelector('.A') ? 'west-cell-a' : cell.querySelector('.B') ? 'west-cell-b' : '';
        return `<td class="${cls}">${e(cell.textContent)}</td>`;
      })}</tr>`;
    });
    return `<div class="west-scroll" tabindex="0" role="region" aria-label="${title}">
      <table class="west-table west-${tag}"><thead><tr>${head}</tr></thead><tbody>${body}</tbody></table>
      ${body ? '' : '<p class="west-hint">未检出符合当前容许度的相位。</p>'}
      </div>`;
  }

  function article(chart, doc, index) {
    const dual = chart.kind === 'synastry';
    const caption = dual ? '<span class="west-cell-a">内圈 A</span>　<span class="west-cell-b">外圈 B</span>　·　以 A 盘宫线为准' : '上升点居左　·　黄经逆时针递增';
    const profiles = dual ? person(chart.a,'A',true)+person(chart.b,'B',true) : person(chart,index===2?'B':'A',false);
    const tabs = dual ? [['overlays','双向落宫'],['aspects','跨盘相位']] : [['bodies','天体与四轴'],['houses','十二宫位'],['aspects','本命相位']];
    const rawTables = doc.querySelectorAll('table:not(.summary)');
    const selectors = filters(chart.aspects);
    const tips = {
      bodies:'度数按星座内位置显示，落宫使用未取整的黄经计算。',
      houses:'宫主星按传统和现代口径列示。空宫表示没有本次列出的天体。',
      overlays:'A 的点位使用 B 的宫头计算落宫，B 的点位使用 A 的宫头。',
      aspects:dual ? 'A、B 的点位来自各自的出生时刻，跨盘相位按实际偏差排序。' : '相位按实际偏差排序。入相和出相只标注两天体之间的相对运动。'
    };
    return `<article class="west-article" data-west-page="${index}" ${index ? 'hidden':''}>
      <div class="west-overview">
        <div class="west-diagram">
          <button type="button" class="west-zoom" aria-label="放大星盘" title="放大星盘" data-west-zoom>
            ${diagram(doc,index===2)}
          </button>
          <div class="west-caption"><div>${caption}</div>
            <button type="button" data-west-zoom>
              <svg viewBox="0 0 20 20" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.5"><path d="M3 8V3H8M12 3H17V8M3 12V17H8M12 17H17V12"/></svg>放大</button>
          </div>${selectors}
        </div>
        <div class="west-stack">${profiles}</div>
      </div>
      <section class="west-detail">
        <div class="west-tabs" role="group" aria-label="盘面明细">
          ${list(tabs,([kind,label],i)=>`<button type="button" data-west-tab="${kind}" aria-pressed="${!i}">${label}</button>`)}
        </div>
        ${list(tabs,([kind,label],i)=>`<div data-west-detail="${kind}" ${i?'hidden':''}>
          ${kind==='aspects' ? selectors : ''}${table(rawTables[i],label,kind)}
          <p class="west-hint">${tips[kind]}</p></div>`)}
      </section></article>`;
  }

  function zoomChart(page) {
    const dlg = document.createElement('dialog');
    dlg.className = 'west-lightbox';
    dlg.setAttribute('aria-label','放大星盘');
    dlg.innerHTML = `<div class="west-actions"><button type="button" data-resize="-1" aria-label="缩小">−</button>
      <span></span><button type="button" data-resize="1" aria-label="放大">＋</button>
      <button type="button" class="west-close">关闭</button></div>
      <div tabindex="0" class="west-canvas"></div>`;
    const frame = dlg.querySelector('.west-canvas');
    const chart = page.querySelector('.west-svg').cloneNode(true);
    frame.append(chart);
    document.body.append(dlg);
    dlg.addEventListener('close',()=>dlg.remove(),{once:true});
    dlg.querySelector('.west-close').onclick = () => dlg.close();
    dlg.addEventListener('click', ev=>{ if(ev.target===dlg) dlg.close(); });
    dlg.showModal();
    const buttons = dlg.querySelectorAll('[data-resize]');
    const base = Math.min(frame.clientWidth,frame.clientHeight);
    let scale = base < 480 ? 2 : 1;
    const size = () => {
      const w = Math.round(base*scale);
      chart.style.width = w+'px';
      frame.scrollTo((w-frame.clientWidth)/2,(w-frame.clientHeight)/2);
      buttons[0].disabled = scale === 1;
      buttons[1].disabled = scale === 3;
      dlg.querySelector('.west-actions span').textContent = Math.round(scale*100)+'%';
    };
    buttons.forEach(b=>b.onclick = () => { scale += Number(b.dataset.resize)*.5; size(); });
    size();
  }

  document.addEventListener('click', ev => {
    const b = ev.target.closest('.west-view button');
    if (!b) return;
    const root = b.closest('.west-view'), page = b.closest('.west-article');
    if (b.hasAttribute('data-west-view')) {
      root.querySelectorAll('[data-west-view]').forEach(x => x.setAttribute('aria-pressed',String(x===b)));
      root.querySelectorAll('[data-west-page]').forEach(x => x.hidden = x.dataset.westPage !== b.dataset.westView);
    } else if (b.hasAttribute('data-west-zoom')) {
      zoomChart(page);
    } else if (b.hasAttribute('data-west-tab')) {
      page.querySelectorAll('[data-west-tab]').forEach(x=>x.setAttribute('aria-pressed',String(x===b)));
      page.querySelectorAll('[data-west-detail]').forEach(x=>x.hidden=x.dataset.westDetail!==b.dataset.westTab);
    } else if (b.hasAttribute('data-west-filter')) {
      const choice = b.dataset.westFilter;
      page.querySelectorAll('[data-west-filter]').forEach(x=>x.setAttribute('aria-pressed',String(x.dataset.westFilter===choice)));
      page.querySelectorAll('[data-angle]').forEach(x=>x.style.display = choice==='-1'||x.dataset.angle===choice?'':'none');
    }
  });

  window.renderWestern = (mode, data, reportHTML) => {
    const src = new DOMParser().parseFromString(reportHTML,'text/html');
    const dual = mode === 'synastry', charts = dual ? [data,data.a,data.b] : [data];
    const tabs = dual ? `<div class="west-views" role="group" aria-label="选择星盘">
      ${list(['双人比较盘','A 本命盘','B 本命盘'],(label,i)=>`<button type="button" aria-pressed="${!i}" data-west-view="${i}">${label}</button>`)}
      </div>` : '';
    const docs = src.querySelectorAll('main > article');
    if (docs.length !== charts.length) throw new Error('星盘图表未完整生成，请重试。');
    const s = data.settings;
    return `<div class="west-view"><div class="west-head">${tabs}
        <div>${e(s.zodiac)}　/　${e(methods[s.house_system] || s.house_system)}　/　${e(s.frame)}</div>
      </div>
      ${list(charts, (c,i) => article(c,docs[i],i))}
      <p class="west-credits">${e(s.ephemeris)} ${e(s.version)}　·　坐标按纬度、经度排列。图上圆点标出实际位置，标注截取至整分。</p>
    </div>`;
  };
})();
