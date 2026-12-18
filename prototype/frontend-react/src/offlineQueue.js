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
