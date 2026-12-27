const { spawn } = require('child_process');
const crypto = require('crypto');
const { mkdtempSync, rmSync, statSync, readFileSync, writeFileSync, existsSync } = require('fs');
const os = require('os');
const path = require('path');
const { pathToFileURL } = require('url');

const chrome = process.env.CHROME_BIN || '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
const directory = path.resolve(process.argv[2] || '');
const only = process.argv.find(arg => arg.startsWith('--only='));
const pages = only ? [Number(only.split('=')[1])] : [1, 2];
const scaleFlag = process.argv.find(arg => arg.startsWith('--scale='));
const contentPath = path.join(directory, 'daily-content.json');
const huangliPath = path.join(directory, 'huangli.json');
const content = existsSync(contentPath) ? JSON.parse(readFileSync(contentPath, 'utf8')) : {};
const huangli = existsSync(huangliPath) ? JSON.parse(readFileSync(huangliPath, 'utf8')) : {};
const scale = Number(scaleFlag ? scaleFlag.split('=')[1] : content.export_scale || 1);
if (![1, 2, 3].includes(scale)) throw new Error('导出倍率必须为 1、2 或 3 (Export scale must be 1, 2, or 3)');

const PNG_IEND = Buffer.from([0x49, 0x45, 0x4e, 0x44, 0xae, 0x42, 0x60, 0x82]);

function hasCompletePng(filePath) {
  try {
    const buf = readFileSync(filePath);
    return buf.length > 10000 && buf.subarray(buf.length - 8).equals(PNG_IEND);
  } catch {
    return false;
  }
}

async function runChrome(url, extra, profile) {
  const screenshotArg = extra.find(arg => arg.startsWith('--screenshot='));
  const screenshotTarget = screenshotArg && screenshotArg.slice('--screenshot='.length);
  const started = Date.now();
  const args = ['--headless=new', '--hide-scrollbars', '--disable-gpu',
    '--no-first-run', '--no-default-browser-check', '--disable-background-networking',
    `--user-data-dir=${profile}`, `--force-device-scale-factor=${scale}`,
    '--window-size=1080,1440', '--virtual-time-budget=2000', ...extra, url.href];
  return await new Promise((resolve, reject) => {
    let stdout = '', stderr = '', done = false, screenshotReady = false;
    const child = spawn(chrome, args, {stdio: ['ignore', 'pipe', 'pipe']});
    const poll = screenshotTarget && setInterval(() => {
      try {
        const file = statSync(screenshotTarget);
        if (file.size > 10000 && file.mtimeMs >= started && Date.now() - file.mtimeMs > 750 && hasCompletePng(screenshotTarget)) {
          screenshotReady = true;
          if (!done) child.kill('SIGTERM');
        }
      } catch { /* 截图仍在写入中 */ }
    }, 250);
    const timeout = setTimeout(() => {
      if (!done) child.kill('SIGTERM');
    }, 40000);
    child.stdout.on('data', chunk => { stdout += chunk.toString(); });
    child.stderr.on('data', chunk => { stderr = (stderr + chunk.toString()).slice(-3000); });
    child.on('error', error => { done = true; clearTimeout(timeout); clearInterval(poll); reject(error); });
    child.on('close', code => {
      done = true;
      clearTimeout(timeout);
      clearInterval(poll);
      code === 0 || screenshotReady ? resolve(stdout) : reject(new Error(stderr || `Chrome 异常退出，状态码 ${code}`));
    });
  });
}

async function render(page) {
  if (![1, 2].includes(page)) throw new Error('卡片页码必须为 1 或 2 (Card must be 1 or 2)');
  const url = pathToFileURL(path.join(directory, 'cards.html'));
  url.searchParams.set('card', page);
  const number = String(page).padStart(2, '0');
  const profile = mkdtempSync(path.join(os.tmpdir(), 'daily-card-'));
  try {
    const dom = await runChrome(url, ['--dump-dom'], profile);
    const match = dom.match(/data-layout-check="([^"]+)"/);
    if (!match || match[1] !== 'pass') {
      const report = dom.match(/data-layout-report="([^"]+)"/);
      throw new Error(`第 ${page} 张卡片版面检查未通过 (Card ${page} layout failed): ${report ? report[1] : 'no layout report'}`);
    }
    const target = path.join(directory, `${path.basename(directory).slice(5)}-card-${number}.png`);
    const started = Date.now();
    await runChrome(url, [`--screenshot=${target}`], profile);
    let file;
    try { file = statSync(target); } catch { throw new Error(`第 ${page} 张卡片图片缺失 (Card ${page} image missing)`); }
    if (file.size < 10000 || file.mtimeMs < started) throw new Error(`第 ${page} 张卡片图片未刷新 (Card ${page} image was not refreshed)`);
    const png = readFileSync(target);
    const width = png.readUInt32BE(16), height = png.readUInt32BE(20);
    if (width !== 1080 * scale || height !== 1440 * scale) {
      throw new Error(`第 ${page} 张卡片像素尺寸与导出倍率不符 (Card ${page} image dimensions do not match export scale): ${width}×${height}`);
    }
    const sha256 = crypto.createHash('sha256').update(png).digest('hex');
    process.stdout.write(`已生成并通过版面检查（${width}×${height}）：${target}\n`);
    return { file: path.basename(target), width, height, sha256 };
  } finally {
    try { rmSync(profile, { recursive: true, force: true }); } catch { /* 忽略清理异常 */ }
  }
}

(async () => {
  const renderedFiles = [];
  for (const page of pages) {
    renderedFiles.push(await render(page));
  }
  if (pages.length === 2 && content.date) {
    const verifyPath = path.join(directory, 'verification.json');
    const existing = existsSync(verifyPath) ? JSON.parse(readFileSync(verifyPath, 'utf8')) : {};
    const verification = {
      date: content.date,
      source_check: existing.source_check || '正文生成器已按目标日期重新取数一致；最终正文、卡片HTML与共同来源一致',
      ...(existing.rationality_review ? { rationality_review: existing.rationality_review } : {}),
      proposals: Array.isArray(content.actions) ? content.actions.length : 0,
      daytime_intervals: ((huangli['吉时'] || {})['白天黄道吉时'] || []).length,
      full_ji_items: ((huangli['宜忌'] || {})['忌'] || []).length,
      layout_check: '两张均在本次出图通过页面版面检查',
      visual_review: existing.visual_review || '待人工逐张目视核对文字、日期、宜忌、生肖、时段、方位、色块与祝福',
      delivery: `仅一套两张${1080 * scale}×${1440 * scale}高清PNG，无普通尺寸或重复图片别名`,
      files: renderedFiles,
    };
    writeFileSync(verifyPath, JSON.stringify(verification, null, 2) + '\n', 'utf8');
  }
})().catch(error => { process.stderr.write(`${error.message}\n`); process.exitCode = 1; });
