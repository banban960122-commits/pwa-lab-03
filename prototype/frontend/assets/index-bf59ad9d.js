/* 启思 · 实验三 PWA 构建产物 (npm run build) */

/* ===== src/api.js ===== */
/* 统一请求封装：API_BASE、网络重试、错误对象（err.network / err.status） */
(function (root, factory) {
  const mod = factory();
  if (typeof module !== 'undefined' && module.exports) module.exports = mod;
  root.Qisi = root.Qisi || {}; root.Qisi.api = mod.api; root.Qisi.API_BASE = mod.API_BASE;
})(typeof self !== 'undefined' ? self : this, function () {
  // 页面地址不是 8000 端口时，请求回落到 127.0.0.1:8000
  const API_BASE = (typeof location !== 'undefined' && location.port === '8000') ? '' : 'http://127.0.0.1:8000';

  async function api(path, method = 'GET', body = null, retries = 1) {
    const opts = {method, headers: {'Content-Type': 'application/json'}};
    if (body !== null) opts.body = JSON.stringify(body);
    let lastErr;
    for (let i = 0; i <= retries; i++) {
      try {
        const res = await fetch(API_BASE + path, opts);
        const data = await res.json().catch(() => ({}));
        if (!res.ok) {
          const err = new Error(data.detail || `HTTP ${res.status}`);
          err.status = res.status; err.network = false;
          throw err;
        }
        return data;
      } catch (err) {
        if (err.status === undefined) { err.network = true; err.status = null; }
        lastErr = err;
        if (i < retries && err.network) await new Promise((r) => setTimeout(r, 200 * (i + 1)));
      }
    }
    throw lastErr;
  }
  return {api, API_BASE};
});


/* ===== src/pwa.js ===== */
/* usePwa()：注册 SW、controllerchange 自动刷新、beforeinstallprompt、独立窗口检测、showAddHome 引导 */
(function (root, factory) { factory(); })(typeof self !== 'undefined' ? self : this, function () {
  const Q = (window.Qisi = window.Qisi || {});

  function standalone() {
    return window.matchMedia('(display-mode: standalone)').matches || window.navigator.standalone === true;
  }

  function usePwa(onInstallReady) {
    if ('serviceWorker' in navigator) {
      navigator.serviceWorker.register('sw.js', {scope: './'}).then((reg) => {
        Q.swReg = reg;
        console.log('[PWA] SW registered, scope =', reg.scope);
      }).catch((e) => console.warn('[PWA] register failed', e));
      // 新 SW 接管页面后自动刷新一次，用户无需 Ctrl+Shift+R
      navigator.serviceWorker.addEventListener('controllerchange', () => {
        if (Q.__reloaded) return;
        Q.__reloaded = true;
        console.log('[PWA] controllerchange → location.reload()');
        location.reload();
      });
    }
    window.addEventListener('beforeinstallprompt', (e) => {
      e.preventDefault();
      Q.deferredPrompt = e;
      if (onInstallReady) onInstallReady();
    });
    window.addEventListener('appinstalled', () => { Q.installed = true; });
    // 移动端 / 窄窗口 1.5 秒后显示「添加到桌面」引导
    const mobile = window.innerWidth <= 720 || /Android|iPhone|iPad/i.test(navigator.userAgent);
    if (mobile && !standalone()) setTimeout(() => { Q.showAddHome = true; }, 1500);
  }

  async function install() {
    const p = Q.deferredPrompt;
    if (!p) return false;
    p.prompt();
    const {outcome} = await p.userChoice;
    Q.deferredPrompt = null;
    return outcome === 'accepted';
  }

  Q.usePwa = usePwa; Q.installApp = install; Q.isStandalone = standalone;
});


/* ===== src/offlineQueue.js ===== */
/* 离线答题队列（实验三 5.1）
 * localStorage 键：qisi_offline_answers_v1（队列，按 ts 升序）/ qisi_offline_done_v1（已成功 client_id，最近 200 条）
 * 三项要求：不丢（本地队列）、不重（幂等键 client_id）、不错序（按 ts 升序串行重放）。
 * 同时可在 Node 下 require 做单测（scripts/test_offline_queue.mjs）。
 */
(function (root, factory) {
  const mod = factory();
  if (typeof module !== 'undefined' && module.exports) module.exports = mod;
  root.Qisi = root.Qisi || {};
  root.Qisi.OfflineQueue = mod;
})(typeof self !== 'undefined' ? self : this, function () {
  const QUEUE_KEY = 'qisi_offline_answers_v1';
  const DONE_KEY = 'qisi_offline_done_v1';
  const DONE_MAX = 200;
  const RETRYABLE_STATUS = [408, 429];

  function getStore(storage) {
    if (storage) return storage;
    if (typeof localStorage !== 'undefined') return localStorage;
    const mem = {};
    return {getItem: (k) => (k in mem ? mem[k] : null),
            setItem: (k, v) => { mem[k] = String(v); },
            removeItem: (k) => { delete mem[k]; }};
  }

  function read(store, key, fallback) {
    try { const v = store.getItem(key); return v ? JSON.parse(v) : fallback; }
    catch (e) { return fallback; }
  }
  function write(store, key, val) { store.setItem(key, JSON.stringify(val)); }

  function getQueue(store) { return read(getStore(store), QUEUE_KEY, []); }
  function getDone(store) { return read(getStore(store), DONE_KEY, []); }
  function pendingCount(store) { return getQueue(store).filter((q) => q.status === 'pending').length; }
  function failedCount(store) { return getQueue(store).filter((q) => q.status === 'failed').length; }

  /** 入队：client_id 已在 done 列表中则直接忽略（本地兜底去重，不再次提交）。 */
  function enqueueAnswer(body, store) {
    const s = getStore(store);
    const queue = getQueue(s);
    const done = getDone(s);
    const ts = body.ts || Date.now();
    const client_id = body.client_id || `${body.learner_id}_${ts}_${Math.random().toString(36).slice(2, 8)}`;
    if (done.includes(client_id)) return {queued: false, reason: 'duplicate-in-done', client_id};
    if (queue.some((q) => q.client_id === client_id)) return {queued: false, reason: 'duplicate-in-queue', client_id};
    const item = {
      client_id,
      learner_id: body.learner_id,
      node_id: body.node_id,
      index: body.index,          // quiz.index（题目下标），缺了重放会 422
      answer: body.answer,        // 选项下标（A=0, B=1, ...）
      ts,
      status: 'pending',          // pending | failed
      attempts: 0
    };
    queue.push(item);
    queue.sort((a, b) => a.ts - b.ts);   // 按 ts 升序，避免掌握度计算错序
    write(s, QUEUE_KEY, queue);
    return {queued: true, item};
  }

  function markDone(client_id, store) {
    const s = getStore(store);
    const done = getDone(s);
    if (!done.includes(client_id)) done.push(client_id);
    write(s, DONE_KEY, done.slice(-DONE_MAX));   // 最近 200 条
  }

  /** 4xx（业务失败）标 failed 保留待处理；5xx / 408 / 429 / 无 status（网络错误）保留重试。 */
  function isRetryable(err) {
    if (!err || err.network || err.status === undefined || err.status === null) return true;
    if (err.status >= 500 || RETRYABLE_STATUS.includes(err.status)) return true;
    return false;
  }

  /** 串行重放： successes 出队并记 done；4xx 标 failed 继续后面的项，不无限重试。 */
  async function flushQueue(post, store) {
    const s = getStore(store);
    const queue = getQueue(s).sort((a, b) => a.ts - b.ts);
    const stat = {ok: 0, kept: 0, failed: 0, duplicate: 0, errors: []};
    for (const item of queue) {
      if (item.status === 'failed') { stat.failed += 1; continue; }   // 不自动重试 4xx
      if (getDone(s).includes(item.client_id)) {                      // done 兜底去重
        write(s, QUEUE_KEY, getQueue(s).filter((q) => q.client_id !== item.client_id));
        continue;
      }
      let resp;
      try {
        resp = await post('/api/answer', {
          learner_id: item.learner_id, node_id: item.node_id,
          index: item.index, answer: item.answer, client_id: item.client_id
        });
      } catch (err) {
        item.attempts = (item.attempts || 0) + 1;
        item.error = err && (err.message || ('status ' + err.status));
        if (!isRetryable(err)) {                                      // 4xx → failed
          item.status = 'failed';
          stat.failed += 1;
        } else {                                                      // 网络 / 5xx → 保留重试
          stat.kept += 1;
        }
        stat.errors.push({client_id: item.client_id, error: item.error, retryable: isRetryable(err)});
        write(s, QUEUE_KEY, getQueue(s).map((q) => q.client_id === item.client_id ? item : q));
        continue;
      }
      if (resp && resp.duplicate === true) stat.duplicate += 1;
      markDone(item.client_id, s);
      write(s, QUEUE_KEY, getQueue(s).filter((q) => q.client_id !== item.client_id));
      stat.ok += 1;
    }
    return stat;
  }

  /** 选做：失败项手动重试 / 丢弃；角标点击时调用。 */
  function retryFailed(client_id, store) {
    const s = getStore(store);
    write(s, QUEUE_KEY, getQueue(s).map((q) => q.client_id === client_id
      ? Object.assign({}, q, {status: 'pending', attempts: 0, error: undefined}) : q));
  }
  function discard(client_id, store) {
    const s = getStore(store);
    write(s, QUEUE_KEY, getQueue(s).filter((q) => q.client_id !== client_id));
  }

  return {QUEUE_KEY, DONE_KEY, getQueue, getDone, pendingCount, failedCount,
          enqueueAnswer, markDone, isRetryable, flushQueue, retryFailed, discard,
          __internal: {read, write, getStore}};
});


/* ===== src/components/Header.jsx ===== */
/* Header.jsx：顶栏 + 「待同步 N 条」角标（.badge.sync）+ 安装按钮 */
(function (root, factory) { window.Qisi.Components = window.Qisi.Components || {}; window.Qisi.Components.Header = factory(); })(this, function () {
  return function Header(S, esc) {
    const badge = (S.badge + S.failedBadge) > 0
      ? `<button class="badge sync" id="badge" title="点击查看 / 重试队列">待同步 ${S.badge} 条${S.failedBadge ? ' · 失败 ' + S.failedBadge : ''}</button>` : '';
    return `
      <div class="brand"><div class="logo">启</div><div><div class="b1">启思</div><div class="b2">个人学习智能体 · PWA 实验三</div></div></div>
      <div class="hright">
        ${badge}
        ${S.showInstall ? '<button class="btn ghost" id="installBtn">安装 App</button>' : ''}
        ${S.installed || window.Qisi.isStandalone() ? '<span class="chip ok">独立窗口</span>' : ''}
        <span class="chip" title="Service Worker 状态">SW ${esc(S.swState)}</span>
        <select id="learnerSel" title="切换学习者">
          <option value="u_1001" ${S.learnerId === 'u_1001' ? 'selected' : ''}>学习者 u_1001</option>
          <option value="u_1002" ${S.learnerId === 'u_1002' ? 'selected' : ''}>学习者 u_1002</option>
          <option value="u_1003" ${S.learnerId === 'u_1003' ? 'selected' : ''}>学习者 u_1003</option>
        </select>
      </div>`;
  };
});


/* ===== src/components/PathPanel.jsx ===== */
/* PathPanel.jsx：学习路径（知识点 + 掌握度条），点击出题 */
(function (root, factory) { window.Qisi.Components = window.Qisi.Components || {}; window.Qisi.Components.PathPanel = factory(); })(this, function () {
  return function PathPanel(S, esc) {
    const rows = S.path.map((p) => `
      <div class="pathitem ${S.quiz && S.quiz.node_id === p.node_id ? 'active' : ''}" data-nid="${p.node_id}">
        <div class="pt"><span>${esc(p.name)}</span><span class="mv">${p.mastery.toFixed(2)}</span></div>
        <div class="bar"><i style="width:${(p.mastery * 100).toFixed(0)}%"></i></div>
        <div class="ps">${esc(p.state)} · ${esc(p.node_id)}</div>
      </div>`).join('');
    return `<h3>学习路径</h3><div class="hint">点击知识点出题</div>${rows || '<div class="empty">离线：路径数据不可用</div>'}`;
  };
});


/* ===== src/components/QuizPanel.jsx ===== */
/* QuizPanel.jsx：答题面板。提交用 retries=0；捕获 err.network → 入队并显示「⚠ 已离线保存，联网后自动同步」 */
(function (root, factory) { window.Qisi.Components = window.Qisi.Components || {}; window.Qisi.Components.QuizPanel = factory(); })(this, function () {
  return function QuizPanel(S, esc) {
    if (!S.quiz) return '<h3>自适应答题</h3><div class="empty">请先在左侧选择一个知识点</div>';
    const q = S.quiz;
    const opts = q.options.map((o, i) =>
      `<button class="opt ${S.selected === i ? 'sel' : ''}" data-i="${i}">${String.fromCharCode(65 + i)}. ${esc(o)}</button>`).join('');
    return `
      <h3>自适应答题</h3>
      <div class="hint">${esc(q.node_id)} · 第 ${q.index + 1} 题（quiz.index = ${q.index}）</div>
      <div class="stem">${esc(q.stem)}</div>
      <div class="opts">${opts}</div>
      <div class="feedback">${S.lastFeedback}</div>
      <div class="qfoot">掌握度 ${q.mastery.toFixed(2)} · 提交失败（网络）自动写入离线队列</div>`;
  };
});


/* ===== src/components/ReportPanel.jsx ===== */
/* ReportPanel.jsx：/api/report/{id} 事件数与掌握度、去重键、缓存版本可观测性 */
(function (root, factory) { window.Qisi.Components = window.Qisi.Components || {}; window.Qisi.Components.ReportPanel = factory(); })(this, function () {
  return function ReportPanel(S, esc) {
    const r = S.report || {};
    const ne = r.node_events || {};
    const rows = Object.keys(ne).map((k) => `<tr><td>${esc(k)}</td><td class="num">${ne[k]}</td></tr>`).join('');
    return `
      <h3>学习报告 / 可观测性</h3>
      <div class="kpi"><div><b>${r.total_events == null ? '—' : r.total_events}</b><span>总事件数</span></div>
      <div><b>${r.dedup_keys == null ? '—' : r.dedup_keys}</b><span>去重键</span></div>
      <div><b>${r.wrongbook == null ? '—' : r.wrongbook}</b><span>错题</span></div></div>
      <table class="mini"><thead><tr><th>知识点</th><th>事件数</th></tr></thead><tbody>${rows || '<tr><td colspan=2 class="empty">暂无事件</td></tr>'}</tbody></table>
      <div class="envbox">API_BASE = ${esc(S.apiBase || '(同源相对路径)')}<br>缓存 = ${esc(S.cacheName)}<br>SW = ${esc(S.swState)}</div>`;
  };
});


/* ===== src/App.jsx ===== */
/* App：三栏布局 + 离线队列接入（App.jsx syncOffline 对应指南 2.5）
 * syncOffline()：监听 online、页面加载时补发、同步成功后 refresh() 刷新掌握度与路径。
 */
(function (root, factory) { factory(); })(typeof self !== 'undefined' ? self : this, function () {
  const Q = (window.Qisi = window.Qisi || {});
  const C = (Q.Components = Q.Components || {});
  const OQ = Q.OfflineQueue;

  const BANNER = "v7 自动更新验证文案 · 新 SW 已接管";
  const S = {
    learnerId: 'u_1001', path: [], quiz: null, report: null,
    offline: false, toast: '', syncMsg: '', badge: 0, failedBadge: 0,
    showInstall: false, installed: false, cacheName: '—', swState: '—',
    apiBase: Q.API_BASE || '', selected: null, lastFeedback: '', queueView: false
  };

  function el(id) { return document.getElementById(id); }
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"]/g, (c) => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c])); }
  function toast(msg, kind) {
    S.toast = msg; S.toastKind = kind || 'info';
    renderToast();
    setTimeout(() => { if (S.toast === msg) { S.toast = ''; renderToast(); } }, 4200);
  }
  function renderToast() {
    el('toast').innerHTML = S.toast ? `<div class="toast ${S.toastKind}">${esc(S.toast)}</div>` : '';
  }

  function renderHeader() {
    el('header').innerHTML = C.Header(S, esc);
    if (S.showInstall) el('installBtn').onclick = async () => {
      const ok = await Q.installApp();
      if (ok) { S.installed = true; S.showInstall = false; toast('安装成功，已打开独立窗口', 'ok'); renderHeader(); }
    };
    const b = el('badge'); if (b) b.onclick = () => { S.queueView = !S.queueView; renderQueueView(); syncOffline('手动点击角标'); };
    el('learnerSel').onchange = (e) => { S.learnerId = e.target.value; S.quiz = null; S.selected = null; refresh(); };
  }

  function renderOfflineBar() {
    el('offlinebar').innerHTML = S.offline
      ? `<div class="offlinebar"><b>⚠ 无法连接后端服务</b>，请确认已启动 uvicorn（/api/* 不做缓存，断网时数据不可用；应用壳仍可用）
         <button class="btn small" id="retryConn">重试</button></div>` : '';
    if (S.offline) el('retryConn').onclick = () => refresh();
  }

  function renderPath() {
    el('pathPanel').innerHTML = C.PathPanel(S, esc);
    el('pathPanel').querySelectorAll('.pathitem').forEach((n) => n.onclick = () => loadQuiz(n.dataset.nid));
  }

  function renderQuiz() {
    el('quizPanel').innerHTML = C.QuizPanel(S, esc);
    el('quizPanel').querySelectorAll('.opt').forEach((b) => b.onclick = () => submitAnswer(Number(b.dataset.i)));
  }

  function renderReport() {
    el('reportPanel').innerHTML = C.ReportPanel(S, esc);
  }

  function renderQueueView() {
    if (!S.queueView) { el('queueView').innerHTML = ''; return; }
    const q = OQ.getQueue();
    el('queueView').innerHTML = `<div class="qview"><b>离线队列（qisi_offline_answers_v1）</b>
      <pre>${q.length ? esc(JSON.stringify(q, null, 2)) : '队列为空'}</pre>
      <div class="hint">failed 项可点「重试」或「丢弃」；4xx 不自动无限重试</div>
      ${q.filter(x => x.status === 'failed').map(x => `<button class="btn small" data-retry="${esc(x.client_id)}">重试 ${esc(x.client_id.slice(-8))}</button> <button class="btn small ghost" data-discard="${esc(x.client_id)}">丢弃</button>`).join(' ')}
      </div>`;
    el('queueView').querySelectorAll('[data-retry]').forEach(b => b.onclick = () => { OQ.retryFailed(b.dataset.retry); renderQueueView(); syncOffline('重试失败项'); });
    el('queueView').querySelectorAll('[data-discard]').forEach(b => b.onclick = () => { OQ.discard(b.dataset.discard); updateBadge(); renderQueueView(); });
  }

  function updateBadge() { S.badge = OQ.pendingCount(); S.failedBadge = OQ.failedCount(); renderHeader(); }

  async function refresh() {
    try {
      const [p, r] = await Promise.all([
        Q.api('/api/path?learner_id=' + S.learnerId, 'GET', null, 0),
        Q.api('/api/report/' + S.learnerId, 'GET', null, 0)
      ]);
      S.path = p.path; S.report = r; S.offline = false;
    } catch (e) {
      S.offline = true;
      toast('连接后端服务失败（/api/* 不缓存，属预期现象）', 'warn');
    }
    renderOfflineBar(); renderPath(); renderReport();
  }

  async function loadQuiz(nodeId) {
    try {
      S.quiz = await Q.api('/api/quiz?learner_id=' + S.learnerId + '&node_id=' + nodeId, 'GET', null, 0);
      S.selected = null; S.lastFeedback = ''; renderPath(); renderQuiz();
    } catch (e) { toast('出题失败：' + (e.message || '离线'), 'warn'); }
  }

  async function submitAnswer(ans) {
    if (!S.quiz) return;
    S.selected = ans; renderQuiz();
    const body = {learner_id: S.learnerId, node_id: S.quiz.node_id, index: S.quiz.index, answer: ans};
    try {
      // 在线提交 retries=0：一次失败就交给离线队列，不重试避免重复计分
      const r = await Q.api('/api/answer', 'POST', body, 0);
      S.lastFeedback = `<span class="${r.correct ? 'ok' : 'no'}">${r.correct ? '✔ 回答正确' : '✘ 回答错误'}</span> · 掌握度 ${r.mastery_before} → ${r.mastery_after} · 事件数 ${r.node_events}`;
      renderQuiz(); toast('提交成功，掌握度已更新', 'ok'); refresh();
    } catch (e) {
      if (e.network) {
        const res = OQ.enqueueAnswer(body);
        S.lastFeedback = '<span class="warn">⚠ 已离线保存，联网后自动同步</span>';
        updateBadge(); renderQuiz(); renderQueueView();
        toast('已离线保存，联网后自动同步（client_id ' + res.client_id.slice(-8) + '）', 'warn');
      } else {
        S.lastFeedback = '<span class="no">提交失败（' + e.status + '）：' + esc(e.message) + '</span>';
        renderQuiz(); toast('提交失败：' + e.message, 'warn');
      }
    }
  }

  /** 恢复网络（online 事件 / 页面加载 / 点击角标）→ 按 ts 升序串行 POST /api/answer（带 client_id） */
  async function syncOffline(trigger) {
    if (!navigator.onLine) return;
    const before = OQ.pendingCount();
    if (before === 0 && !trigger) return;
    const stat = await OQ.flushQueue((path, body) => Q.api(path, 'POST', body, 0));
    S.syncMsg = `离线答案同步：成功 ${stat.ok} 条${stat.failed ? '，失败 ' + stat.failed + ' 条（标 failed 保留）' : ''}${stat.kept ? '，保留重试 ' + stat.kept + ' 条' : ''}${stat.duplicate ? '，duplicate ' + stat.duplicate + ' 条' : ''}`;
    if (stat.ok) { toast(S.syncMsg + '（触发：' + (trigger || '自动') + '）', 'ok'); await refresh(); }
    updateBadge(); renderQueueView();
  }

  async function boot() {
    Q.usePwa(() => { S.showInstall = true; renderHeader(); });
    // SW 状态与缓存名（真实读 Cache Storage / registration）
    if ('serviceWorker' in navigator) {
      const reg = await navigator.serviceWorker.ready.catch(() => null);
      if (reg) {
        S.swState = reg.active ? 'activated' : 'installing';
        await new Promise((r) => setTimeout(r, 250));
        const keys = await caches.keys().catch(() => []);
        S.cacheName = keys.join(', ') || '—';
      }
    }
    renderHeader(); renderOfflineBar(); renderQuiz(); await refresh(); updateBadge();
    // 页面加载时补发 + 监听 online 事件
    window.addEventListener('online', () => { toast('网络已恢复', 'ok'); syncOffline('online 事件'); });
    window.addEventListener('storage', (e) => { if (e.key === OQ.QUEUE_KEY) updateBadge(); });
    await syncOffline('页面加载补发');
  }

  Q.App = {S, BANNER, boot, refresh, syncOffline, submitAnswer, loadQuiz, updateBadge, toast};
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot);
  else boot();
});

