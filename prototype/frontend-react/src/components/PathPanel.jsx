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
