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
