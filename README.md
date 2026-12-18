> **在线仓库**：https://github.com/banban960122-commits/pwa-lab-03

# 启思 · 实验三 APP（PWA）：安装、离线与同步

可运行的 PWA 原型：Manifest + Service Worker + 离线答题队列 + `client_id` 幂等同步。所有报告数据均由本仓库脚本真实跑出（非手写数字）。

## 运行

```bash
# 终端 1：构建前端（产物写入 prototype/frontend，public/ 原样复制）
cd prototype/frontend-react
npm run build            # node scripts/build.mjs（无外部依赖）

# 终端 2：启动后端（/app 静态托管已挂载）
cd prototype/backend
python3.11 -m uvicorn main:app --host 127.0.0.1 --port 8000

# 浏览器打开（安全上下文，SW 可注册、可安装）
http://127.0.0.1:8000/app/
```

## 验证脚本

```bash
cd prototype/frontend-react
node scripts/test_offline_queue.mjs       # 队列单测 5 项（排序/出队/网络失败保留/4xx跳过/done去重）
node scripts/e2e_lab3_pwa.mjs            # 包装器 → scripts/e2e_pwa.py（Playwright 无头 Chromium 全链路）

cd /workspace/pwa-lab
python3.11 scripts/upgrade_test.py        # v6→v7 版本升级与注销 SW 补测
python3.11 scripts/shot_offline.py        # 重截 图3-2
python3.11 scripts/make_panels.py         # 由真实 JSON 渲染 图3-4 / 图3-6
/tmp/node_modules/.bin/lighthouse http://127.0.0.1:8000/app/ \
  --only-categories=performance,accessibility,best-practices,seo \
  --chrome-flags="--headless --no-sandbox" --output=json --output-path=results/lighthouse.json
```

结果文件：`results/e2e_result.json`、`results/lighthouse.json`、`results/build_info.json`、`results/sync_runs.csv`、`results/key_locations.json`，并同步到 `prototype/backend/lab3_results/pwa_e2e_result.json`。

## 目录

| 路径 | 说明 |
|---|---|
| `prototype/frontend-react/public/manifest.webmanifest` | 名称「启思 · 个人学习智能体」、start_url/scope `/app/`、standalone、4 个图标 |
| `prototype/frontend-react/public/sw.js` | `CACHE = qisi-app-v7`；预缓存 SHELL 5 项；fetch 四类请求分流；activate 清旧缓存 |
| `prototype/frontend-react/src/offlineQueue.js` | 队列键 `qisi_offline_answers_v1`、done 键 `qisi_offline_done_v1`；按 ts 升序串行重放 |
| `prototype/frontend-react/src/App.jsx` | `syncOffline()`（online / 加载 / 角标）、`submitAnswer()` 捕获 `err.network` 入队 |
| `prototype/frontend-react/src/api.js` | `API_BASE = location.port === '8000' ? '' : 'http://127.0.0.1:8000'` |
| `prototype/frontend-react/src/pwa.js` | `usePwa()`：注册 SW、controllerchange 自动 reload、beforeinstallprompt |
| `prototype/backend/main.py` / `orchestrator.py` / `storage.py` | `/api/answer` 带 `client_id`；`answer_dedup` 表 + `_answer_lock` 幂等 |
| `prototype/frontend/` | `npm run build` 产物（index.html、sw.js、manifest、icons、带哈希的 assets） |
| `screenshots/` | 图 3-1 / 3-2 / 3-3 / 3-4 / 3-6 共 5 张真实截图 |

## 实测结论摘要

- SW `activated and is running`，`qisi-app-v6` 缓存 7 项（预缓存 5 + 运行时 JS/CSS 2）；升到 `qisi-app-v7` 后旧缓存被清理、controllerchange 自动 reload（约 3.5 s，无需 Ctrl+Shift+R）。
- 断网刷新：壳可用（顶栏 + 三栏），红色「无法连接后端服务」提示条 + 面板为空 → 壳可用 / 数据不可用。
- 断网答题入队 1 条（含 `client_id`、`index`、`answer`、`ts`），「已离线保存」+ 角标「待同步 1 条」；恢复网络 406 ms 自动同步，队列清空，事件 0→1、掌握度 0.30→0.454。
- 同 `client_id` 重放返回 `duplicate: true`，事件数 1→1 不增加；3 次不同恢复方式（online 事件 / 点角标 / 刷新页面）均成功且 duplicate 为 true。
- 4xx 策略 A：`node_id=no_such_node` 返回 404「未知知识点」，前端标 `failed` 保留、不无限重试。
- Lighthouse v13.9.0：Performance 100 / Accessibility 92 / Best Practices 100 / SEO 90；主要未满分项 color-contrast、meta-description、FCP 1.1 s。
- 队列单测 5/5 PASS；未选做 Flutter 原生 APP 与鸿蒙 HAP（报告表 3-2 / 4.5 如实标注）。
