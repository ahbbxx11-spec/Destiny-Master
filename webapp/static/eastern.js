// 各图只读取排盘端返回的字段。仅在这里统计字数、算显示比例、调整格子布局。
(() => {
  'use strict';
  const escape = {'&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#39;'};
  const e = value => String(value ?? '—').replace(/[&<>"']/g, c => escape[c]);
  const all = (seq, fn) => (seq || []).map(fn).join('');
  const text = values => (values || []).filter(x => x !== null && x !== undefined && x !== '').join(' · ');
  const group = (label, inner, sub = '', extra = '') =>
    `<section class="east-panel ${extra}"><h3 class="east-title">${e(label)}${sub ? `<small>${e(sub)}</small>` : ''}</h3>${inner}</section>`;
  const columns = (first, second) => `<div class="east-cols">${first}${second}</div>`;
  const note = content => `<p class="east-note">${e(content)}</p>`;
  const preview = (title, intro, meta) =>
    `<div class="east-info"><strong>${e(title)}</strong><span>${e(intro)}</span><small>${e(meta)}</small></div>`;
  const pairs = rows => `<dl class="east-kv">${all(rows, ([k,v]) => `<div><dt>${e(k)}</dt><dd>${e(v)}</dd></div>`)}</dl>`;
  const details = (label, body) => `<details class="east-more"><summary>${e(label)}</summary>${body}</details>`;
  const four = obj => ['year','month','day','time'].map(k => obj[k]);
  const elements = ['木','火','土','金','水'];
  const color = key => 'east-tone-' + elements.indexOf(key);
  const compass = [4,9,2,3,5,7,8,1,6];

  function elementWheel(pillars) {
    const parts = pillars.map(p => p.wuxing).join('');
    const stats = elements.map(el => ({el, n:[...parts].filter(k => k === el).length}));
    const total = stats.reduce((s,v) => s + v.n, 0);
    let offset = 0;
    const rings = all(stats, ({el,n}) => {
      if (!n || !total) return '';
      const pct = 100*n/total, start = offset;
      offset += pct;
      return `<circle class="${color(el)}" cx="104" cy="104" r="76" stroke="currentColor" pathLength="100" stroke-dasharray="${pct-.75} 100" stroke-dashoffset="-${start}"/>`;
    });
    return `<div class="east-wheel">
      <svg viewBox="0 0 208 208" aria-hidden="true" fill="none" stroke="currentColor">
        <circle cx="104" cy="104" r="94" pathLength="120" stroke-dasharray=".32 1.68" stroke-width="6" opacity=".52"/>
        <circle cx="104" cy="104" r="60" opacity=".24"/>
        <g stroke-width="12" transform="rotate(-90 104 104)">${rings}</g>
        <g stroke="none" fill="currentColor" text-anchor="middle">
          <text x="104" y="108" font-size="40">${total}</text>
          <text x="104" y="133" font-size="13">干支总数</text>
        </g>
      </svg>
      <div>${all(stats, ({el,n}) => `<span class="${color(el)}">${el}<b>${n}</b></span>`)}</div>
    </div>` + note('按四柱天干、地支逐字统计，不计藏干。数量不代表旺衰。');
  }

  function bazi(data) {
    const list = four(data.pillars), y = data.yun;
    const row = (label, value) => `<tr><th scope="row">${label}</th>${all(list, (p,i) => `<td>${value(p,i)}</td>`)}</tr>`;
    const symbol = (p,i) => `<span class="east-symbol ${color(p.wuxing[i])}">${e(i ? p.zhi : p.gan)}<small>${e(p.wuxing[i])}</small></span>`;
    const board = `<table class="east-pillars">
      <thead>${row('四柱', (_,i) => ['年柱','月柱','日柱','时柱'][i])}</thead>
      <tbody>
      ${row('主星', p => e(p.shishen_gan))}
      ${row('天干', p => symbol(p,0))}
      ${row('地支', p => symbol(p,1))}
      ${row('藏干', p => all(p.hide_gan,(v,i) => `<div>${e(v)} <small>${e(p.shishen_zhi[i])}</small></div>`))}
      ${row('纳音', p => e(p.nayin))}
      ${row('地势', p => e(p.dishi))}
      ${row('旬空', p => e(p.xun_kong))}
      </tbody></table>`;
    const late = data.late_zi_note;
    const timeline = `<ol class="east-timeline">${all(y.da_yun, d => {
      const active = y.liu_nian_from >= d.start_year && y.liu_nian_from <= d.end_year;
      return `<li class="${active ? 'east-current' : ''}"><small>${e(d.start_year)} – ${e(d.end_year)}</small>
        <strong>${e(d.ganzhi)}</strong><span>${e(d.start_age)} – ${e(d.end_age)} 岁</span></li>`;
    })}</ol>`;
    const years = y.liu_nian.length ? `<div class="east-years">${all(y.liu_nian,d => `<span>${e(d.year)} <b>${e(d.ganzhi)}</b> · ${e(d.age)} 岁</span>`)}</div>` : note('所选年份未匹配到大运，暂无对应流年数据。');
    return preview(`日主 ${data.day_master}${data.day_master_wuxing}`, text([data.solar_date, data.gender]), `农历 ${data.lunar_date}`)
      + columns(group('四柱命盘', board),
          group('五行分布', elementWheel(list) + pairs([['命宫',data.ming_gong],['身宫',data.shen_gong],['胎元',data.tai_yuan]])))
      + (late ? group('晚子时取法', pairs(Object.entries(late))) : '')
      + group('大运', timeline + note(y.qi_yun_desc), `${y.qi_yun_date} 起运`)
      + group('流年', years, text([`${y.liu_nian_from} 年起`, y.current_da_yun ? `${y.current_da_yun}大运` : '']));
  }

  function qimen(data) {
    const q = data.qimen_info, z = data.zhi_fu_zhi_shi;
    const cells = compass.map(n => data.palaces[n]);
    const grid = `<div class="east-nine">${all(cells,p => {
      const active = p.八神 === '值符' || p.八门 === z.值使门;
      return `<div class="east-palace ${active ? 'east-current' : ''}">
        <div class="east-palace-head"><b class="${color(p.宫五行)}">${e(p.八卦)} · ${e(p.宫位)}</b><small>${e(p.方位)}</small></div>
        <strong>${e(p.八门 || '中宫')}</strong> <span>${e(p.八神 || '')}</span>
        <div>${all(p.天盘, item => `<div>${e(item.star)} <b>${e(item.gan)}</b></div>`)}</div>
        <small>地盘 ${e(p.地盘干)}</small>
      </div>`;
    })}</div>`;
    const tools = Object.entries(data.yong_shen).map(([key,v]) => {
      let value = v;
      if (Array.isArray(v)) value = text(v);
      else if (v && typeof v === 'object') {
        const missing = (v.落宫 || []).some(s => s.includes('未上盘'));
        value = text([v.干, missing ? '落宫待核验' : text(v.落宫)]);
      }
      return [key, value];
    });
    const marks = cells.filter(p => p.标记.length).map(p => [p.八卦 + p.宫位, p.标记.join('、')]);
    return preview(q.ju_number, text([data.time_info.solar_time, q.solar_term, q.yuan_period]), four(data.bazi_info).join('　'))
      + columns(group('奇门九宫',grid + note('上南下北，左东右西。高亮格为值符或值使所在宫。'), q.pan_method),
        group('值符与值使',pairs([
          ['农历', data.time_info.lunar_date.replace(/^农历\s*/,'')],
          ['值符',text([z.值符星,z.值符所临宫])],['值符原宫',z.值符原落宫],['值使',text([z.值使门,z.值使所落宫])],
          ['旬首',text([z.旬首,`遁${z.旬首遁干}`])],['旬空',text([z.旬空,...z.空亡落宫])],
          ['旬内序数',z.时辰旬内序数],['符头',q.futou],['盘态',text(z.盘态)],['定局',q.ju_method],...tools.slice(0,2)])))
      + group('用神落宫', pairs(tools.slice(2)) + details('查看各宫标记', marks.length ? pairs(marks) : note('本盘没有附加标记。')));
  }

  function fengshui(d) {
    const user = d.user_info, h = d.house_info, year = d.yearly_flying_stars;
    const directions = ['东南','正南','西南','正东','中宫','正西','东北','正北','西北'];
    const attributes = new Map([...user.lucky_directions,...user.unlucky_directions].map(v => v.split('/')));
    const uncertain = h.sitting_mountain_candidates.length > 1;
    const grid = `<div class="east-nine">${all(directions, k => {
      const matches = dir => dir && k.replace('正','') === dir.replace('正','');
      const role = matches(h.sitting_direction) ? '坐' : matches(h.facing_direction) ? '向' : '';
      return `<div class="east-palace east-fly ${role || k==='中宫'?'east-current':''}">
        <small>${e(k)}${role ? ' · '+role : ''}</small>
        <strong>${e(year.stars_position[k])}</strong>
        <span>${e(attributes.get(k) || '中星')}</span></div>`;
    })}</div>`;
    return preview(`${year.year} 年飞星`, text([user.birth_year+' 年生',user.gender]), h.input)
      + columns(group('流年九宫',grid + note('数字为流年飞星，下方为个人命卦对应的方位名称。'), '上南下北'),
        group('宅卦与命卦',pairs([
          ['命卦',text([user.ming_gua,user.group])],['宅卦',text([h.zai_gua,h.house_group,uncertain?'待复核':''])],
          ['人宅分组',uncertain ? '待复核坐向' : h.is_match ? '同组' : '不同组'],
          ['坐方',text([h.sitting_direction,h.sitting_degree+'°'])],['朝向',text([h.facing_direction,h.facing_degree+'°'])],
          ['传统吉方',user.lucky_directions.map(v => v.split('/')[0]).join('、')],
          ['传统凶方',user.unlucky_directions.map(v => v.split('/')[0]).join('、')],
          ['坐山候选',h.sitting_mountain_candidates.join('、')],['距山界',h.mountain_boundary_distance+'°']
        ]) + note(uncertain ? '接近二十四山分界，坐向和宅卦需再测量确认。' : '若只输入方向，角度为该方向的代表值。')));
  }

  function ziwei({chart: c, input}) {
    // 宫位依引擎实际地支放置，巳午未申在上，寅丑子亥在下。
    const byBranch = new Map(c.palaces.map(p => [p.earthlyBranch, p]));
    const sectors = [...'巳午未申辰酉卯戌寅丑子亥'].map(b => byBranch.get(b));
    const stars = list => all(list, s => `<span>${e(s.name)}<small>${e(s.brightness || '')}</small>${s.mutagen ? `<b class="east-hua">${e(s.mutagen)}</b>` : ''}</span>`);
    const palace = p => p.name.endsWith('宫') ? p.name : p.name + '宫';
    const focus = `<div class="east-core"><small>${e(c.chineseDate)}</small>
        <strong>${e(c.fiveElementsClass)}</strong>
        <span>命主　${e(c.soul)}　 /　 身主　${e(c.body)}</span>
        <span>命宫　${e(c.earthlyBranchOfSoulPalace)}　　 /　 身宫　${e(c.earthlyBranchOfBodyPalace)}</span></div>`;
    const board = `<div class="east-zgrid">${focus}${all(sectors, p =>
      `<div class="east-zcell ${p.isBodyPalace || palace(p)==='命宫'?'east-current':''}">
        <div class="east-palace-head"><b>${e(palace(p))}${p.isBodyPalace?' · 身':''}</b><small>${e(p.heavenlyStem+p.earthlyBranch)}</small></div>
        <div class="east-stars">${stars(p.majorStars) || '<small>无主星</small>'}</div>
        <div class="east-stars east-secondary">${stars(p.minorStars)}</div>
        <small>大限 ${e(p.decadal.range.join(' – '))} 岁</small>
      </div>`)}</div>`;
    const extra = sectors.map(p => [palace(p), text([p.adjectiveStars.map(s=>s.name).join('、'),p.changsheng12, p.boshi12, p.jiangqian12, p.suiqian12])]);
    return preview(c.time, text([input.solar, c.gender]), `农历 ${c.lunarDate}`)
      + group('紫微十二宫', board + details('杂曜与十二神',note('依次为杂曜、长生、博士、将前、岁前。') + pairs(extra)), '主星 · 辅星 · 四化');
  }

  function name(d) {
    const basis = d.bazi_basis, labels = {element_fit:'五行',sound:'音律',culture:'文化',usability:'实用',preference_bonus:'偏好加分'};
    const cards = all(d.candidates, (c,i) => {
      const a = c.allusion;
      const scores = Object.entries(c.score_breakdown).map(([key, n])=>[labels[key], d.method.weights[key] ? n+' / '+d.method.weights[key] : '+'+n]);
      const ring = `<svg viewBox="0 0 70 70" aria-hidden="true" fill="none" stroke-width="2"><circle cx="35" cy="35" r="31" stroke="#26395b"/>
        <circle cx="35" cy="35" r="31" stroke="currentColor" stroke-linecap="round" transform="rotate(-90 35 35)" pathLength="100" stroke-dasharray="${e(c.score)} 100"/></svg>`;
      return `<article class="east-panel east-name">
        <div class="east-name-top">
          <div><small>${String(i+1).padStart(2,'0')}　/　${e(c.elements.join(' · '))}</small>
          <strong>${e(c.name)}</strong></div>
          <span class="east-score">${ring}${e(c.score)}<small>分</small></span>
        </div>
        <div>${e(c.meaning)}</div>
        ${a.verified ? `<div class="east-quote">“${e(a.quote)}”<small>${e(a.source)}</small></div>` : ''}
        ${details('读音与分项评分',
           pairs([['名字拼音',c.pinyin],['全名声调',c.tones.join(' – ')],...scores]) +
           note(text([...c.sound_notes,...c.warnings])))}
      </article>`;
    });
    const label = basis.target_source === 'user_confirmed_xiyong' ? '用户指定' : '表层补偏';
    return preview(`${d.method.returned_candidates} 个候选`, text([d.input.surname+'姓',d.input.style,four(basis.pillars).join(' ')]), `${label} · ${basis.target_elements.join('、')}`)
      + (cards ? `<div class="east-names">${cards}</div>` : note('暂无符合条件的组合，可放宽风格或避用字限制再试。'))
      + note(text([label==='表层补偏' ? '表层补偏只按干支数量筛选，不等同于喜用神。' : '', d.corpus.note,
          '分数只用于候选排序。使用前请复核读音、典故原文、谐音及家庭避讳。']));
  }

  function huangli(d) {
    const day = d.日期, info = d.今日能量, fit = d.搭配灵感, signs=d.生肖;
    const lists = `<div class="east-actions">${all(['宜','忌'], k =>
       `<div><strong>${k}</strong><div>${all(d.宜忌[k],v=>`<span>${e(v)}</span>`)}</div></div>`)}</div>`;
    const slots = `<div class="east-years">${all(d.吉时.全部黄道吉时,s =>
       `<span><b>${e(s.时段)}</b>　${e(s.时辰)} · ${e(s.值神)}</span>`)}</div>`;
    const colorList = {'红色':'#ff7570','橙色':'#ffa057','紫色':'#bc91ff','棕色':'#b38561','咖啡色':'#855939',
      '白色':'#f6f8ff','银色':'#c0cddf','黄色':'#ffdd6c','金色':'#e2b159','青色':'#5cdedc','绿色':'#54d6a1',
      '蓝色':'#507aff','黑色':'#0e1221','灰色':'#858a94'};
    const swatches = (label, content) => `<div class="east-swatches"><small>${label}</small>
      ${all(content.split('、'), c =>
        `<span><svg viewBox="0 0 20 20" aria-hidden="true" width="18" height="18"><circle cx="10" cy="10" r="9" fill="${e(colorList[c] || 'none')}" stroke="#fff" stroke-opacity=".35"/></svg>${e(c)}</span>`)}</div>`;
    return preview(day.公历, text([day.星期,day.农历,day.节气]), day.干支)
      + columns('<div class="east-stack">' + group('黄历宜忌',lists, text([info.十二建星,info.值神,info.黄黑道]))
        + group('黄道吉时',slots || note('未列出吉时'), '时段 · 时辰 · 值神') + '</div>',
        group('生肖与方位', pairs([['生肖年',day.生肖],['冲煞',text([signs.冲,'煞'+d.方位.煞方])],
          ['六合',signs.六合生肖.join('、')],['三合',signs.三合生肖.join('、')],
          ...Object.entries(d.方位).filter(([k])=>k!=='煞方')])))
      + columns(group('搭配灵感',swatches('主色',fit.主色) + swatches('搭配色',fit.搭配色)
        + pairs([['配饰',fit.配饰],['数字',fit.数字.join('、')]]) + note(fit.性质)),
        group('建星与值神', pairs([['十二建星',info.十二建星],['值神',info.值神],['纳音',info.纳音],
          ['吉神宜趋',info.吉神宜趋.join('、')],['凶煞宜忌',info.凶煞宜忌.join('、')]])));
  }

  const views = new Map(Object.entries({bazi, ziwei, qimen, name, fengshui, huangli}));
  window.renderEastern = (mode, data) => {
    const render = views.get(mode);
    return `<div class="east-view">${render && data?.status === 'success' ? render(data) : note(data?.message || '尚无可显示的排盘数据。')}</div>`;
  };
})();
