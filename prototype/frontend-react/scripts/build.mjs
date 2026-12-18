/* 极简构建脚本（等价于 vite build 的产物形态）：
 * public/ 原样复制到 ../frontend；src/ 按序合并为带内容哈希的 assets/index-<hash>.js / .css。
 * emptyOutDir 语义：每次构建清空 ../frontend 后重建。
 */
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import {fileURLToPath} from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const OUT = path.resolve(ROOT, '..', 'frontend');
const SRC = path.join(ROOT, 'src');
const PUB = path.join(ROOT, 'public');
const md5 = (s) => crypto.createHash('md5').update(s).digest('hex').slice(0, 8);

// 1) emptyOutDir
fs.rmSync(OUT, {recursive: true, force: true});
fs.mkdirSync(path.join(OUT, 'assets'), {recursive: true});

// 2) 复制 public/
fs.cpSync(PUB, OUT, {recursive: true});

// 3) 按依赖顺序合并源码
const order = ['api.js', 'pwa.js', 'offlineQueue.js',
  'components/Header.jsx', 'components/PathPanel.jsx', 'components/QuizPanel.jsx',
  'components/ReportPanel.jsx', 'App.jsx'];
let bundle = '/* 启思 · 实验三 PWA 构建产物 (npm run build) */\n';
for (const f of order) {
  bundle += `\n/* ===== src/${f} ===== */\n` + fs.readFileSync(path.join(SRC, f), 'utf8') + '\n';
}
const jsHash = md5(bundle);
fs.writeFileSync(path.join(OUT, 'assets', `index-${jsHash}.js`), bundle);

const css = fs.readFileSync(path.join(SRC, 'style.css'), 'utf8');
const cssHash = md5(css);
fs.writeFileSync(path.join(OUT, 'assets', `index-${cssHash}.css`), css);

// 4) index.html
const html = `<!doctype html>
<html lang="zh-CN"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>启思 · 个人学习智能体</title>
<link rel="manifest" href="manifest.webmanifest">
<meta name="theme-color" content="#2f5bea">
<link rel="icon" href="icons/icon-192.png">
<link rel="apple-touch-icon" href="icons/icon-180.png">
<link rel="stylesheet" href="assets/index-${cssHash}.css">
</head><body>
<header id="header"></header>
<div id="offlinebar"></div>
<div id="queueView"></div>
<main id="main">
  <section class="panel" id="pathPanel"></section>
  <section class="panel" id="quizPanel"></section>
  <section class="panel" id="reportPanel"></section>
</main>
<div id="toast"></div>
<div id="footer">启思 · PWA 实验三 | Service Worker + 离线答题队列 + client_id 幂等同步 | 构建 ${new Date().toISOString()}</div>
<script src="assets/index-${jsHash}.js"></script>
</body></html>`;
fs.writeFileSync(path.join(OUT, 'index.html'), html);

// 5) 构建信息（报告环境表用）
const sw = fs.readFileSync(path.join(PUB, 'sw.js'), 'utf8');
const cache = (sw.match(/const CACHE = '([^']+)'/) || [])[1];
const info = {built_at: new Date().toISOString(), cache,
  js: `assets/index-${jsHash}.js`, css: `assets/index-${cssHash}.css`,
  js_bytes: Buffer.byteLength(bundle), css_bytes: Buffer.byteLength(css),
  public_sw_equals_out_sw: fs.readFileSync(path.join(OUT, 'sw.js'), 'utf8') === sw,
  files: order};
const resDir = path.resolve(ROOT, '..', '..', 'results');
fs.mkdirSync(resDir, {recursive: true});
fs.writeFileSync(path.join(resDir, 'build_info.json'), JSON.stringify(info, null, 2));
console.log('[build] CACHE =', cache);
console.log('[build] js  =', info.js, info.js_bytes, 'bytes');
console.log('[build] css =', info.css, info.css_bytes, 'bytes');
console.log('[build] public/sw.js === frontend/sw.js :', info.public_sw_equals_out_sw);
