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
