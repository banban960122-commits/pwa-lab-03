/* 启思 · 实验三 Service Worker
 * 缓存版本：只有本文件字节变化，浏览器才会当作新 SW 安装；
 * activate 时删除名字不等于 CACHE 的全部旧缓存。
 * 改版本一律改 frontend-react/public/sw.js（源文件），再 npm run build。
 */
const CACHE = 'qisi-app-v7';
const SHELL = [
  '/app/',
  '/app/manifest.webmanifest',
  '/app/icons/icon-192.png',
  '/app/icons/icon-512.png',
  '/app/icons/icon-180.png'
];

self.addEventListener('install', (event) => {
  event.waitUntil(
    caches.open(CACHE)
      .then((c) => c.addAll(SHELL))
      .then(() => self.skipWaiting())
  );
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', (event) => {
  const req = event.request;
  const url = new URL(req.url);

  // 第 0 分支：/api/*、非 GET、跨域请求 —— SW 完全不介入，走浏览器默认网络，不缓存。
  // 学习数据必须实时；写请求（POST）永不缓存。
  if (url.pathname.startsWith('/api/') || req.method !== 'GET' || url.origin !== self.location.origin) {
    return;
  }

  // 第 1 分支：页面导航 —— 网络优先，成功覆盖 /app/，失败回退缓存的入口页。
  if (req.mode === 'navigate') {
    event.respondWith(
      fetch(req)
        .then((res) => {
          const copy = res.clone();
          caches.open(CACHE).then((c) => c.put('/app/', copy));
          return res;
        })
        .catch(() => caches.match('/app/'))
    );
    return;
  }

  // 第 2 分支：同源静态资源（Vite 产物带内容哈希）—— 缓存优先，未命中再回源并写入运行时缓存。
  if (url.pathname.startsWith('/app/')) {
    event.respondWith(
      caches.match(req).then((hit) => hit || fetch(req).then((res) => {
        const copy = res.clone();
        caches.open(CACHE).then((c) => c.put(req, copy));
        return res;
      }))
    );
  }
});
