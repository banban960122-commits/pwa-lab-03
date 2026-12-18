/* E2E 包装器：调用 Python/Playwright 无头 Chromium 完整链路验证（真实 CDP 浏览器）。
 * 用法：node scripts/e2e_lab3_pwa.mjs
 * 输出：../../results/e2e_result.json（同时写 backend/lab3_results/pwa_e2e_result.json）
 */
import {execFileSync} from 'node:child_process';
import path from 'node:path';
import {fileURLToPath} from 'node:url';

const script = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..', '..', 'scripts', 'e2e_pwa.py');
console.log('[e2e] running', script);
try {
  const out = execFileSync('python3.11', [script], {encoding: 'utf8', stdio: 'pipe'});
  process.stdout.write(out);
} catch (e) {
  process.stdout.write(e.stdout || '');
  process.stderr.write(e.stderr || String(e));
  process.exitCode = e.status || 1;
}
