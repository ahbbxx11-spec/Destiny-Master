// 下载文件只使用报告内容。所有动态值均为纯文本，不执行模型给出的标记。
(() => {
  'use strict';

  const text = value => String(value ?? '').replace(/\r\n?/g, '\n').trim();
  const oneLine = value => text(value).replace(/\s+/g, ' ');
  const escape = value => text(value).replace(/[&<>"']/g, ch =>
    ({'&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#39;'}[ch]));
  const number = index => String(index + 1).padStart(2, '0');
  const notice = '本报告由 AI 生成，仅供民俗文化研究与娱乐参考。';
  const stamp = value => oneLine(value).replace(/^(\d{4}-\d\d-\d\d)T(\d\d:\d\d)(?::\d\d(?:\.\d+)?)?(Z|[+-]\d\d:\d\d)$/,
    (_, day, clock, zone) => day + ' ' + clock + ' UTC' + (zone === 'Z' ? '' : zone));

  // 转义 Markdown 行内、块级语法及常见自动链接。多行内容不继承输入缩进。
  const md = value => text(value).split('\n').map(line => line.trim()
    .replace(/[\\`*_{}\[\]()#+!.~|$:@=\-]/g, '\\$&')
    .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
  ).join('  \n');
  const literal = value => /^[\w./:+ -]+$/.test(oneLine(value)) ? '`' + oneLine(value) + '`' : md(oneLine(value));

  function markdown(r) {
    const out = [
      '# ' + md(oneLine(r.title)),
      '命理大师 · ' + md(oneLine(r.mode_label)) + ' · AI 深度解读',
      '生成时间　' + literal(stamp(r.created_at)) + '  \n生成服务　' + md(oneLine(r.provider)) +
        '  \n使用的 Skill　' + literal(r.skill),
    ];
    if (text(r.question)) out.push('## 关注的问题', md(r.question));
    out.push('## 核心结论', md(r.summary));
    r.sections.forEach((part, i) => {
      out.push('## ' + number(i) + '　' + md(oneLine(part.heading)),
        '**盘面依据**　' + md(part.evidence), md(part.analysis), '**行动建议**　' + md(part.advice));
    });
    if (text(r.limitations)) out.push('## 解读边界', md(r.limitations));
    if (r.sources.length) out.push('## 依据来源', r.sources.map(s => '- ' + literal(s)).join('\n'));
    out.push('---', notice);
    return out.join('\n\n') + '\n';
  }

  const css = `
    * { box-sizing:border-box }
    :root { color-scheme:dark; --ink:#f4f3ff; --body:#d1d7ed; --muted:#abb7d8;
      --line:#a4abfa38; --aqua:#90e4f6; --violet:#c5b2ff; --wash:#888bff0d }
    body { margin:0; overflow-wrap:anywhere; color:var(--body); background:
      radial-gradient(ellipse 90% 600px at 90% 0%,#282052,transparent),
      radial-gradient(ellipse 70% 620px at 0 270px,#102b49,transparent),#090d20;
      font:16px/1.92 "PingFang SC","Microsoft YaHei",system-ui,sans-serif }
    main { max-width:880px; margin:auto; padding:clamp(22px,5vw,56px) clamp(19px,6vw,68px) }
    h1,h2,p,ul { margin:0 }
    h1,h2 { color:var(--ink); line-height:1.45; text-wrap:pretty }
    header { position:relative; isolation:isolate; border-bottom:1px solid var(--line); padding-bottom:24px }
    .sky { position:absolute; right:0; top:0; width:min(260px,40%); z-index:-1; color:var(--aqua) }
    .kicker { color:var(--aqua); font-weight:550; letter-spacing:.1em; font-size:13px }
    h1 { font-size:clamp(27px,4.3vw,39px); letter-spacing:.035em; margin:23px 0 16px }
    .meta,footer { font-size:13px; color:var(--muted) }
    .meta { display:flex; flex-wrap:wrap; column-gap:20px }
    .question { border-left:2px solid var(--violet); padding:0 0 0 16px; margin-top:24px }
    h2 { font-size:clamp(19px,3vw,23px); margin:0 0 16px }
    .num { font:15px/1.4 ui-monospace,monospace; color:var(--aqua); padding-right:14px }
    section { padding:29px 0; border-bottom:1px solid var(--line) }
    p { white-space:pre-wrap; orphans:2; widows:2 }
    .summary p { color:var(--ink); font-size:1.07em }
    .basis { background:var(--wash); padding:13px 16px; color:var(--muted);
      font-size:.93em; margin-bottom:18px; border-radius:8px }
    strong { font-weight:600; font-size:.93em; color:var(--aqua); margin-right:1em }
    .advice { margin-top:16px }
    .advice strong,.question strong { color:var(--violet) }
    footer { padding-top:24px }
    footer h2 { margin:0 0 10px; font-size:16px }
    ul { font-family:ui-monospace,monospace; padding-left:1.5em; margin-bottom:20px; line-height:1.8 }
    @page { margin:18mm 17mm; size:A4 }
    @media print {
      :root { color-scheme:light; --ink:#0d1727; --body:#202734; --muted:#42485d;
        --aqua:#155665; --violet:#453d65; --line:#c8ccd5; --wash:#fff }
      body { background:white; font-size:11pt; line-height:1.68 }
      main { padding:0; max-width:none }
      header,section,footer { padding:14pt 0 }
      header { padding-top:0 }
      h1 { font-size:21pt; margin:11pt 0 }
      h2 { font-size:15pt; margin-bottom:8pt }
      .sky { display:none }
      .basis { padding:0 0 0 10pt; border-left:2px solid var(--line); margin-bottom:8pt }
      .question,.advice { margin-top:9pt }
      header,.question,.basis,.advice,.summary,.limits,li,footer { break-inside:avoid }
      h2,.basis { break-after:avoid }
    }`;

  function html(r) {
    const title = escape(oneLine(r.title));
    const parts = r.sections.map((s, i) => `
      <section>
        <h2><span class="num">${number(i)}</span>${escape(oneLine(s.heading))}</h2>
        <p class="basis"><strong>盘面依据</strong>${escape(s.evidence)}</p>
        <p>${escape(s.analysis)}</p>
        <p class="advice"><strong>行动建议</strong>${escape(s.advice)}</p>
      </section>`).join('');
    return `<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <title>${title} · 命理大师</title>
  <style>${css}</style>
</head>
<body><main>
  <header>
    <svg class="sky" aria-hidden="true" viewBox="0 0 260 140" fill="none" stroke="currentColor">
      <g opacity=".23" transform="rotate(-24 159 64)">
        <ellipse cx="159" cy="64" rx="99" ry="32"/><ellipse cx="159" cy="64" rx="80" ry="24"/>
        <circle cx="159" cy="64" r="47"/><circle cx="159" cy="64" r="55"/>
      </g>
      <path fill="currentColor" stroke="none" opacity=".66" d="M159 47l2 15 14 2-14 2-2 15-2-15-14-2 14-2zM238 10l1 7 7 1-7 1-1 7-1-7-7-1 7-1z"/>
      <circle cx="107" cy="43" r="2.1" fill="currentColor"/><circle cx="214" cy="66" r="2.8"/>
    </svg>
    <div class="kicker">命理大师　/　${escape(oneLine(r.mode_label))}　/　AI 深度解读</div>
    <h1>${title}</h1>
    <div class="meta"><span>生成时间　${escape(stamp(r.created_at))}</span>
      <span>生成服务　${escape(oneLine(r.provider))}</span><span>使用的 Skill　${escape(oneLine(r.skill))}</span></div>
  </header>
  ${text(r.question) ? '<p class="question"><strong>关注的问题</strong>' + escape(r.question) + '</p>' : ''}
  <section class="summary"><h2>核心结论</h2><p>${escape(r.summary)}</p></section>
  ${parts}
  ${text(r.limitations) ? '<section class="limits"><h2>解读边界</h2><p>' + escape(r.limitations) + '</p></section>' : ''}
  <footer>
    ${r.sources.length ? '<h2>依据来源</h2><ul>' + r.sources.map(s => '<li>' + escape(oneLine(s)) + '</li>').join('') + '</ul>' : ''}
    <p>${notice}</p>
  </footer>
</main></body></html>`;
  }

  window.readingExport = Object.freeze({ markdown, html });
})();
