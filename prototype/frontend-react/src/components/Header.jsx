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
