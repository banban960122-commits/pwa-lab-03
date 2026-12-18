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
