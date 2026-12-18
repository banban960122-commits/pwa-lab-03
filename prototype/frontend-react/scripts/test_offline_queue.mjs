/* 离线队列模块单测（5 项，Node 直接运行）：
 * 排序 / 出队 / 网络失败保留 / 4xx 跳过 / done 去重
 */
import fs from 'node:fs';
import assert from 'node:assert/strict';

// src/offlineQueue.js 是 UMD 风格（浏览器 bundle 直接拼接）；在 Node ESM 下用 Function 模拟 CJS 载入
const code = fs.readFileSync(new URL('../src/offlineQueue.js', import.meta.url), 'utf8');
const mod = {exports: {}};
new Function('module', 'exports', code)(mod, mod.exports);
const OQ = mod.exports;

function memStore() {
  const m = {};
  return {getItem: (k) => (k in m ? m[k] : null), setItem: (k, v) => { m[k] = String(v); }, removeItem: (k) => { delete m[k]; }};
}
const body = (ts, over = {}) => Object.assign({
  learner_id: 'u_1001', node_id: 'convergence_test', index: 0, answer: 1, ts
}, over);
let pass = 0;
const results = [];
async function test(name, fn) {
  try { await fn(); pass++; results.push({name, result: 'PASS'}); console.log('  PASS', name); }
  catch (e) { results.push({name, result: 'FAIL', error: e.message}); console.log('  FAIL', name, e.message); }
}

// 1) 按 ts 升序排序
await test('按 ts 升序入队（不错序）', () => {
  const s = memStore();
  OQ.enqueueAnswer(body(3000), s); OQ.enqueueAnswer(body(1000), s); OQ.enqueueAnswer(body(2000), s);
  assert.deepEqual(OQ.getQueue(s).map(q => q.ts), [1000, 2000, 3000]);
});

// 2) 2xx 出队并写入 done
await test('2xx 成功后出队并记入 done 列表', async () => {
  const s = memStore(); OQ.enqueueAnswer(body(1000), s);
  const stat = await OQ.flushQueue(async () => ({ok: true, duplicate: false}), s);
  assert.equal(stat.ok, 1); assert.equal(OQ.pendingCount(s), 0);
  assert.equal(OQ.getDone(s).length, 1);
});

// 3) 网络失败（无 status）保留队列，attempts +1
await test('网络失败保留重试（不丢）', async () => {
  const s = memStore(); OQ.enqueueAnswer(body(1000), s);
  const stat = await OQ.flushQueue(async () => { const e = new Error('Failed to fetch'); e.network = true; throw e; }, s);
  assert.equal(stat.kept, 1); assert.equal(OQ.pendingCount(s), 1);
  assert.equal(OQ.getQueue(s)[0].attempts, 1);
});

// 4) 4xx 标 failed 保留、不无限重试，并继续后面的项
await test('4xx 标 failed 保留待处理、继续后续项', async () => {
  const s = memStore(); OQ.enqueueAnswer(body(1000), s); OQ.enqueueAnswer(body(2000), s);
  let calls = 0;
  const stat = await OQ.flushQueue(async () => {
    calls++;
    if (calls === 1) { const e = new Error('未知知识点'); e.status = 404; throw e; }
    return {ok: true};
  }, s);
  assert.equal(stat.failed, 1); assert.equal(stat.ok, 1); assert.equal(OQ.failedCount(s), 1);
  assert.equal(OQ.pendingCount(s), 0);
  const failed = OQ.getQueue(s).find(q => q.status === 'failed');
  assert.ok(failed && failed.error);
  // 再次 flush：failed 项不再自动重试
  const stat2 = await OQ.flushQueue(async () => ({ok: true}), s);
  assert.equal(stat2.failed, 1); assert.equal(stat2.ok, 0);
});

// 5) done 去重：同 client_id 再次入队被忽略；重放响应 duplicate:true
await test('client_id done 去重 + duplicate 响应计数', async () => {
  const s = memStore();
  const r = OQ.enqueueAnswer(body(1000, {client_id: 'u_1001_1000_fixed'}), s);
  assert.equal(r.queued, true);
  await OQ.flushQueue(async () => ({ok: true, duplicate: false}), s);
  const r2 = OQ.enqueueAnswer(body(1000, {client_id: 'u_1001_1000_fixed'}), s);
  assert.equal(r2.queued, false); assert.equal(r2.reason, 'duplicate-in-done');
  OQ.enqueueAnswer(body(2000, {client_id: 'u_1001_2000_fixed'}), s);
  const stat = await OQ.flushQueue(async () => ({ok: true, duplicate: true}), s);
  assert.equal(stat.duplicate, 1);
});

console.log(`\n队列单测：${pass}/5 PASS`);
process.exitCode = pass === 5 ? 0 : 1;
