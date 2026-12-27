'use strict';
// 与 py_iztro.astro.Astro.by_solar 的闰月处理和简体中文默认值一致。
const { astro } = require(process.argv[2]);
const [date, index, gender] = JSON.parse(require('node:fs').readFileSync(0, 'utf8'));
process.stdout.write(JSON.stringify(astro.bySolar(date, index, gender, true, 'zh-CN')));
