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
