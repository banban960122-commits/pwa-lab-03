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
