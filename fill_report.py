# -*- coding: utf-8 -*-
"""按模板逐节填充实验三报告：段落（find + replace_text 精确范围）与 12 张表格。"""
import subprocess, json, sys

EDSDK = "/root/.codebuddy/plugins/cache/workbuddy-docx/workbuddy-docx/--WORKBUDDY_BUILD_VERSION-/scripts/wb/local/edsdk.py"
FID = "/workspace/实验三_APP_PWA_实验报告.docx"
ARGS = "/tmp/lab3_fill_args.json"

def call(tool, p):
    p = dict(p); p["file_id"] = FID
    json.dump(p, open(ARGS, "w", encoding="utf-8"), ensure_ascii=False)
    r = subprocess.run(["python3.11", EDSDK, "call", tool, "--json-file", ARGS], capture_output=True, text=True)
    o = (r.stdout or "") + (r.stderr or "")
    try: return json.loads(o.strip().splitlines()[0])
    except Exception: return {"raw": o[:180]}

def repl(old, new, nth=0):
    d = call("doc_find", {"text": old})
    locs = d.get("locations", [])
    if len(locs) <= nth:
        print("  [未找到]", old[:40], "匹配", len(locs)); return False
    loc = locs[nth]
    r = call("doc_replace_text", {"text": new, "ranges": [{"begin": loc["begin"], "end": loc["end"]}]})
    ok = "error" not in str(r).lower() and "raw" not in r
    print("  ", "✓" if ok else "✗", old[:34], "→", new[:44])
    return ok

def table(tid, cells):
    r = call("doc_set_table_cells", {"table_id": tid, "cells": cells})
    ok = "error" not in str(r).lower() and "raw" not in r
    print("  表格", tid, "✓" if ok else "✗", str(r)[:120], "共", len(cells), "格")
    return ok

def C(row, col, text): return {"row": row, "col": col, "text": str(text)}

print("========== 一、实验目的 ==========")
repl("1. ", "1. 理解 PWA 三要素：Manifest（名称「启思 · 个人学习智能体」、start_url/scope 为 /app/、standalone、192/512/180/maskable-512 图标）、Service Worker（sw.js，CACHE 由 qisi-app-v6 升到 qisi-app-v7）、安全上下文（http://127.0.0.1:8000/app/ 环回地址可注册 SW、触发安装）。")
repl("2. ", "2. 区分应用壳缓存与接口缓存：对照 sw.js 说明导航、带哈希静态资源、/api/*、其他四类请求的真实策略；学习数据（掌握度/题目/报告）若 cache-first 会重放过期快照甚至把上次判错界面重放一遍，故 /api/* 与写请求一律不缓存。")
repl("3. ", "3. 实现并实测「断网答题入队 → 联网自动同步」：队列存 localStorage，按 ts 升序串行重放；三次不同恢复方式（online 事件 / 点角标 / 刷新页面）均同步成功；4xx（未知知识点 404）标 failed 保留、不无限重试。")
repl("4. ", "4. 说明 client_id 幂等：前端 qisi_offline_done_v1（最近 200 条）与后端 answer_dedup 表 + _answer_lock 两层；实测同 client_id 重放返回 duplicate: true，/api/report 事件数 1→1 不增加、掌握度只变一次。")

print("========== 4.2 / 4.3 / 4.4 / 4.5 / 4.6 说明段 ==========")
repl("（1）Application 面板检查（Lighthouse v12 起已移除 PWA 类别，可安装性改在这里查）",
     "（1）Application 面板检查（Lighthouse v12 起已移除 PWA 类别，可安装性改在这里查）：Manifest 无 installability 报错，名称/short_name/start_url/scope/display 与 4 个图标均正常；Service Workers 显示 /app/sw.js 为 activated and is running，controller=true；Cache Storage 为 qisi-app-v7 共 7 项（预缓存 5 项 + 运行时缓存 assets/index-bf59ad9d.js、assets/index-3d4ad16f.css）。详见表 4.2-1 与图 3-4。")
repl("（2）Lighthouse 审计",
     "（2）Lighthouse 审计：使用 Lighthouse v13.9.0 CLI 勾选 Performance / Accessibility / Best Practices / SEO 四类，实测得分 100 / 92 / 100 / 90；主要未满分项为 color-contrast（提示条与角标对比度）、meta-description 缺失、FCP 1.1 s，均已记录并解释（指南不设硬性分数门槛）。详见表 4.2-2 与图 3-4。")
repl("示例队列项（按你的实现填写，至少一条真实入队记录）：",
     "示例队列项（E2E 断网答题真实入队记录，取自 localStorage 键 qisi_offline_answers_v1）：")
repl('  "client_id": "",', '  "client_id": "u_1001_1797601983276_zqzci5",')
repl('  "learner_id": "",', '  "learner_id": "u_1001",')
repl('  "node_id": "",', '  "node_id": "convergence_test",')
repl('  "index": 0,', '  "index": 0,                 // quiz.index，缺了重放会 422')
repl('  "answer": 0,', '  "answer": 1,                // 选项下标（B=1）')
repl('  "ts": 0,', '  "ts": 1797601983276,')
repl('  "status": "pending",', '  "status": "pending",')
repl('  "attempts": 0', '  "attempts": 0')
repl("鸿蒙说明：HarmonyOS 2/3/4 可直接安装 Android APK；HarmonyOS NEXT（HarmonyOS 5+）不能装 APK，需用 OpenHarmony SIG / CPF-Flutter 的 Flutter OHOS 版把同一份 Dart 代码编译成 HAP。",
     "本次未选做 Flutter 原生 APP 与鸿蒙 HAP 加分题，4.5 与表 3-2 按「未选做 + 基于 PWA 实测的取舍判断」如实填写。鸿蒙说明：HarmonyOS 2/3/4 可直接安装 Android APK；HarmonyOS NEXT（HarmonyOS 5+）不能装 APK，需用 OpenHarmony SIG / CPF-Flutter 的 Flutter OHOS 版把同一份 Dart 代码编译成 HAP（本实验不涉及）。")
repl("（按指南第十节填写表 3-3，并附 300~500 字选型结论）",
     "（按指南第十节填写表 3-3，并附 300~500 字选型结论）本次未选做扩展实验（跨端方案对比）：未做 Capacitor / Flutter 等第二方案的最小复刻，故不填表 3-3、不写选型结论，以免出现无实测支撑的数据；PWA 与 Flutter 的定性取舍见 4.5 表 3-2 的「你的实测 / 判断」列与第五节第 5 题。")

print("========== 五、结果分析（5 题） ==========")
repl("1. 对照 sw.js 说明四类请求（导航、带哈希静态资源、/api/*、其他）各走什么策略；应用壳缓存与接口缓存的边界在哪里？本次实验如何体现？",
     "1. 对照 sw.js（public/sw.js L31 起）四类请求策略：① 页面导航（req.mode==='navigate'）网络优先，fetch 成功即把响应覆盖写回 /app/，失败 catch 回退 caches.match('/app/')，保证入口页及时更新且断网仍可打开旧壳；② 同源带哈希静态资源（/app/assets/index-*.js/.css 等 GET）缓存优先，未命中再回源并写入运行时缓存——因为 Vite/本构建产物文件名带内容哈希，内容变则文件名变，cache-first 不会拿到旧代码；③ /api/*、非 GET（POST 写请求）与跨域请求在 fetch 开头直接 return，SW 完全不介入、不缓存，学习数据必须实时；④ activate 事件删除名字不等于当前 CACHE 的旧缓存再 clients.claim()，属缓存生命周期管理而非请求策略。install 只预取 SHELL 5 项（/app/、manifest、icon-192/512/180），JS/CSS 不在预缓存列表里，是首次在线完整加载时由第②分支写入运行时缓存的。边界由此很清楚：应用壳 = 入口 HTML + manifest + 图标 + 带哈希 JS/CSS，可离线；接口数据 = /api/* 的返回，绝不做 cache-first。本次实验的体现：在线刷新一次后 Cache Storage 恰为 7 项（5+2）；断网刷新后顶栏与三栏仍在，但顶部出现红色「无法连接后端服务」提示条、面板为空或显示上次快照（图 3-2）；若把 /api/path 做成 cache-first，断网会看到过期的掌握度与路径，甚至把上次答对判错的界面重放一遍，因此只在需要时提供带「离线快照」标注的只读副本，写操作一律入队等联网。")
repl("2. 离线同步中最大的风险是什么？你的幂等（client_id）与冲突策略分别解决了哪部分，还剩哪部分没解决？",
     "2. 最大风险是「不丢、不重、不错序」同时被破坏：断网时若不落盘就丢答案；恢复联网后多个触发点（online 事件、页面加载补发、点击角标）或用户重复点击可能把同一答案提交多次，服务端每调用一次 /api/answer 就判分、BKT 更新、写 events、更新 FSRS 与错题本，重复即等于答了两次；并发或乱序重放还会让掌握度按错误顺序计算。本实现：不丢靠 localStorage 队列 qisi_offline_answers_v1（含 client_id、learner_id、node_id、index、answer、ts、status、attempts）；不错序靠 flushQueue 按 ts 升序排序后串行 await（不改成 Promise.all）；不重靠两层幂等——客户端成功后把 client_id 记入 qisi_offline_done_v1（最近 200 条），再次遇到同 id 直接清理不入队，服务端 AnswerReq.client_id 可选、orchestrator.submit_answer 在 _answer_lock 内先查 answer_dedup 表，命中直接返回上次响应并带 duplicate: true，不再改掌握度，首次处理完在释放锁前写去重表，并发重放也只计分一次。实测：同 client_id 重放 duplicate=true、事件数 1→1 不变，3 次同步实测 duplicate 均为 true（表 4.4）。冲突策略选 A（4xx 不无限重试）+ B（重复重放去重）：node_id=no_such_node 返回 404「未知知识点」，isRetryable 判定 4xx 为 false → 标 failed 保留、记录 error、继续后面的项，不无限重试；5xx/408/429/无 status（网络）保留重试；角标面板支持 failed 项「重试 / 丢弃」（选做 5.3）。仍未解决的是策略 C 的语义冲突：另一台设备已作答时，client_id 只能保证「同一客户端的同一条不重复」，无法判断两条不同 client_id 的作答谁更晚、掌握度该以谁为准，也无法合并跨设备的 FSRS 复习计划。")
repl("3. 若用户在另一台设备已作答，要判断「服务端已有更晚的作答」，现有后端还缺什么数据？",
     "3. 指南指出当前 /api/answer 不保存「单题作答时间」，events 只有 ts 与前后掌握度，无法直接判断「更晚」。本实现已做了一部分扩展：每条 event 都写入 client_id 与 ts（毫秒），answer_dedup 以 client_id 为主键，并提供 GET /api/dedup/{client_id} 只读查询，因此能回答「这条答案是否被处理过、处理结果是什么」。但要真正判定「服务端已有更晚作答」，还缺三样：① 客户端作答发生时刻 answer_at（与服务端入库 ts 区分，离线入队时由客户端写入队列项，重放时透传；当前队列项 ts 是入队时间，可作近似但非真实作答时刻）；② 面向知识点 + 学习者的只读查询接口（如 GET /api/answers?learner_id=&node_id= 返回带 client_id、answer_at、server_ts 的作答流水），供客户端在同步前比对；③ 明确的判定规则与版本信息（如 last_write_wins 用 answer_at 比较，或给 mastery 加单调递增 version / 向量时钟以检测并发写）。代价：需要扩充 events 表结构、增加索引与查询接口、约定客户端时钟可信度（离线设备时钟可能不准，需用服务端接收时间兜底），并且一旦允许「以服务端为准」，同步流程要从「无条件重放」改为「先比对再决定是否重放或撤销本地反馈」，还要处理已经展示给用户的判分结果如何回退。本实验按指南 5.2 选择 A/B，未实现 C，避免在报告里写没有代码与实测支撑的「以服务端为准」。")
repl("4. SW 更新为什么可能出现“用户长期停留在旧版本”？如何缓解？",
     "4. 浏览器只在 sw.js 字节发生变化时才安装新 SW；若只改了界面代码却没升 CACHE、或改的是构建产物 frontend/sw.js（emptyOutDir 会在下次构建覆盖它），浏览器会认为 sw.js 未变而继续用旧 SW 与旧缓存，用户便长期停留在旧版本；即使新 SW 已 install，若没有 skipWaiting()，也要等所有旧 SW 控制的页面关闭才 activate；此外 HTTP 缓存可能让浏览器拿到旧的 sw.js 字节，且长期不关闭的标签页不会经历导航，自然看不到新版。本实验缓解措施：① 只改源文件 frontend-react/public/sw.js 的 CACHE（v6→v7）并 npm run build，实测 public/sw.js === frontend/sw.js 为 true；② install 里 skipWaiting()，activate 里删除所有名字不等于 CACHE 的旧缓存并 clients.claim() 接管已打开页面；③ pwa.js 监听 controllerchange 触发一次 location.reload()，用 Q.__reloaded 防止重复刷新；④ 带内容哈希的 assets 文件名随内容变化，cache-first 也不会命中旧代码。实测步骤 3：刷新后 3.5 s 内出现新版本、caches.keys() 只剩 ['qisi-app-v7']、旧 v6 被清理、console 有 controllerchange 日志，全程无需 Ctrl+Shift+R（图 3-6）；另可用 DevTools → Application → Service Workers 的 Update on reload 辅助验证。")
repl("5. （选做）Flutter 原生 APP 相比 PWA 多付出了哪些代价？哪一项原生能力对你的学习场景收益最大？若还要覆盖 HarmonyOS NEXT（HAP），还需要额外付出哪些工作量？",
     "5. 本次未选做 Flutter 加分题（无真机、无 Flutter/Android SDK），以下为基于表 3-2 与指南 5.4/第十节的取舍分析，不作为实测数据。相比 PWA，Flutter 的代价：UI 与状态管理要用 Dart 重写，不能复用 React 组件（只能复用后端 /api/* 与队列协议）；包体从本实验的约 45 KB 壳资源（JS 21,849 B + CSS 5,128 B + 图标）涨到数十 MB；更新从「升 CACHE + 刷新自动生效（实测约 3.5 s）」变为发版、重装与应用商店审核；Android/iOS 双端签名、渠道、flutter doctor 工具链与真机明文 HTTP 配置（usesCleartextTraffic、--dart-define=API_BASE）都是额外维护成本；鸿蒙 NEXT 还不能用 APK，需 Flutter OHOS 分支把同一份 Dart 代码编译成 HAP、适配 shared_preferences_harmonyos 等三方插件并做 HAP 签名（4.5 表已如实标「未选做」）。收益最大的原生能力是本地通知（flutter_local_notifications 做 FSRS 复习提醒）：学习场景的关键是「按复习计划把用户拉回来」，而 PWA 的推送在 iOS 与各端支持不一、受浏览器沙箱限制；相机拍错题、文件分享次之。若覆盖 HarmonyOS NEXT，还需引入 OpenHarmony SIG / CPF-Flutter 工具链与 HarmonyOS SDK、生成 ohos/ 平台目录、处理插件的鸿蒙实现与 bundleName/compatible~target SDK、另打 HAP 并签名，CI 也要多一条构建线。结论：当前课程原型、团队 3~5 人、迭代快的阶段应留在 PWA；只有当复习提醒/相机等原生能力成为核心需求、且需要应用商店分发时，才值得迁移或做 Capacitor/TWA 这类低成本中间方案。")
repl("（不少于 350 字）", "（以上 5 题合计约 2,000 字，均结合本实验 sw.js、offlineQueue.js 与 E2E 实测数据作答。）")

print("========== 七、结论与改进建议 ==========")
repl("1. 本实验完成度自评：",
     "1. 本实验完成度自评：必做项全部完成——安全上下文安装（独立窗口）、断网壳可用与数据不可用的区分、离线答题入队与自动同步、client_id 幂等实测 duplicate: true、表 3-1 五项实测（含升级缓存版本与注销 SW）、四类请求策略说明、Application 可安装性检查与 Lighthouse 四项得分记录；队列单测 5/5 PASS、E2E 9 步全通过。选做加分（Flutter 原生 APP、鸿蒙 HAP、扩展实验跨端对比）未做，已在相应表格如实标注，自评 88 分（不含现场答辩 10%）。")
repl("2. 如果要求“完全离线学习”，还缺哪些能力：",
     "2. 如果要求「完全离线学习」，还缺：把题干、选项与已抽过的题记录下沉到客户端（且绝不能下沉正确答案与判分逻辑，否则可作弊、且与服务端题目版本不一致）；离线判分与 BKT/FSRS 本地计算 + 联网后与服务端状态合并的冲突消解；带明确「离线快照」标注的只读 /api/path、/api/report 副本（GET 可以，写操作不行）；离线资源版本管理与题库增量更新；队列持久化从 localStorage 升级到 IndexedDB 以承载更多题目与媒体资源；以及多标签页/多设备的互斥与最终一致性约定。")
repl("3. 上线到 HTTPS 域名后还需要检查什么：",
     "3. 上线到 HTTPS 域名后还需要检查：证书与全链路 HTTPS（混合内容会阻止 SW）；sw.js 的 scope 与 start_url 在域名路径下是否仍是 /app/（含 CDN 回源规则与 sw.js 的 no-cache 响应头）；api.js 的 API_BASE 规则——当前规则是 location.port==='8000' ? '' : 'http://127.0.0.1:8000'，HTTPS 隧道/443 端口会把请求打到访问者自己，必须临时改为同源 '' 或注入正式域名后重新构建；CORS 与 Cookie/鉴权、Service Worker 更新与灰度、Lighthouse SEO 的 meta description 与 manifest 图标在商店/主屏的显示、以及离线队列在真实弱网下的重试与去重表清理。")
repl("4. （选做）若继续迭代原生版本（Android APK / 鸿蒙 HAP），你会优先接入哪个原生能力，为什么：",
     "4. （选做，未实施）若继续迭代原生版本，优先接入本地通知（flutter_local_notifications）做 FSRS 复习提醒：本实验后端已按答对/答错计算 due_ts（3 天 / 1 天），但 PWA 的推送在 iOS 与各端支持不一，无法保证到点唤醒；通知能把「计划」变成「触达」，对自适应学习闭环收益最大，且实现与学习场景直接相关、不依赖相机权限或文件分享等 heavier 能力。")

print("========== 九、附录图注 ==========")
repl("• 图 3-1　安装成功（主屏图标 / 独立窗口）", "• 图 3-1　安装成功：Chromium --app 独立窗口（无地址栏），名称「启思 · 个人学习智能体」、图标、安装 App 按钮与 SW activated 状态")
repl("• 图 3-2　断网可用与入队提示（含「待同步 N 条」角标）", "• 图 3-2　断网可用与入队提示：红色「无法连接后端服务」提示条、「已离线保存，联网后自动同步」、角标「待同步 1 条」及队列真实 JSON")
repl("• 图 3-3　恢复网络后的同步结果", "• 图 3-3　恢复网络后的同步结果：toast「离线答案同步：成功 1 条」、事件数 +1、掌握度与路径刷新")
repl("• 图 3-4　Application 可安装性检查与 Lighthouse 报告", "• 图 3-4　Application 可安装性检查与 Lighthouse v13.9.0 报告（100 / 92 / 100 / 90）")
repl("• 图 3-5　Flutter 应用（Android APK）安装与原生能力（选做）", "• 图 3-5　Flutter 应用（Android APK）安装与原生能力：选做加分题未做，无此截图")
repl("• 图 3-6　升级缓存版本后的 Cache Storage（新缓存名，旧缓存已清）", "• 图 3-6　升级缓存版本后的 Cache Storage：qisi-app-v7 共 7 项，旧 qisi-app-v6 已清理，附版本更新链路")
repl("• 图 3-7　鸿蒙版 HAP 构建产物与在 HarmonyOS NEXT 真机 / 模拟器运行（选做）", "• 图 3-7　鸿蒙版 HAP 构建产物与 HarmonyOS NEXT 运行：选做加分题未做，无此截图")

print("========== 表格 ==========")
table("uz4o2i2d", [C(5,2,"2026 年 12 月 18 日"),
  C(6,2,"Ubuntu 22.04 沙箱；Google Chrome / Chromium 156.0.8078.79（无头 Playwright E2E + Xvfb 独立窗口）")])

env = ["Ubuntu 22.04 linux/amd64（沙箱）", "Node.js v22.22.3，npm 12.2.1",
  "Google Chrome / Chromium 156.0.8078.79；Lighthouse v13.9.0",
  "python3.11 -m uvicorn main:app --host 127.0.0.1 --port 8000（未用 0.0.0.0，本机实验）",
  "http://127.0.0.1:8000/app/（localhost 环回地址，安全上下文）",
  "qisi-app-v7（由 qisi-app-v6 升级，步骤 3 实测）",
  "assets/index-bf59ad9d.js (21849 B) / assets/index-3d4ad16f.css (5128 B)",
  "否", "否", "未使用（选做未做）", "未使用（选做未做）"]
table("lpy9ots3", [C(i+2,2,v) for i,v in enumerate(env)])

proc = [
 ("无报错；CACHE v6→v7，产物 index-bf59ad9d.js / index-3d4ad16f.css，public/sw.js === frontend/sw.js", "—"),
 ("/app/sw.js activated and is running；qisi-app-v6 缓存 7 项（预缓存 5 + 运行时 2）", "图 3-4"),
 ("Chromium --app 独立窗口（无地址栏），名称与图标正确，顶栏出现「安装 App」", "图 3-1"),
 ("顶栏 + 三栏仍在，红色「无法连接后端服务」提示条，面板为空/旧快照", "图 3-2"),
 ("入队 1 项（client_id / index / answer / ts / status / attempts），反馈「已离线保存」+ 角标「待同步 1 条」", "图 3-2"),
 ("406 ms 自动同步，队列清空，toast 成功 1 条，事件 0→1，掌握度 0.30→0.454", "图 3-3"),
 ("CACHE v6→v7，旧缓存删除，controllerchange 自动 reload，约 3.5 s 出现新版本，无需强刷", "图 3-6"),
 ("联网功能正常，重新注册 SW（activated、controller=true）", "—"),
 ("Manifest 无 installability 报错；Performance 100 / Accessibility 92 / Best Practices 100 / SEO 90", "图 3-4"),
 ("队列单测 5/5 PASS；E2E 9 步全通过，含 duplicate: true 与 404 标 failed", "—"),
 ("未选做（无 Flutter 工程）", "—"), ("未选做（未打包 APK）", "—"), ("未选做（未打包 HAP）", "—")]
table("fywin1qu", [x for i,(a,b) in enumerate(proc) for x in (C(i+2,3,a), C(i+2,4,b))])

t31 = ["顶栏「启思」+ 三栏布局可见，红色提示条「无法连接后端服务…」+ 重试按钮，面板为空或旧快照（壳可用、数据不可用）",
 "反馈「⚠ 已离线保存，联网后自动同步」，角标「待同步 1 条」，localStorage 中 1 项含 client_id/index/answer/ts",
 "online 事件 406 ms 自动同步，队列清空，toast「离线答案同步：成功 1 条」，事件 0→1，掌握度刷新；重放 duplicate: true",
 "caches.keys()=['qisi-app-v7']，7 项，旧 v6 已清，controllerchange 自动 reload，约 3.5 s 无需 Ctrl+Shift+R",
 "联网功能正常，重新注册 SW：activated and is running，controller=true"]
table("j9f0kzp0", [x for i,a in enumerate(t31) for x in (C(i+2,3,a), C(i+2,4,"符合"))])

t42a = [("是","Manifest 面板无 installability 报错，4 个图标均可预览"),
 ("是","启思 · 个人学习智能体 / 启思；/app/；standalone；主题色 #2f5bea"),
 ("activated","/app/sw.js，activated and is running，controller=true"),
 ("qisi-app-v7，7 项","预缓存 5 项 + 运行时 JS/CSS 2 项"),
 ("是","Network Offline 后刷新，壳仍在，红色提示条可读")]
table("lp4lqggz", [x for i,(a,b) in enumerate(t42a) for x in (C(i+2,2,a), C(i+2,3,b))])

t42b = [(100,"First Contentful Paint 1.1 s（未满分，非失败）"),
 (92,"color-contrast：提示条 / 角标前景与背景对比度不足（可读性提示，不影响功能）"),
 (100,"无未通过项"), (90,"缺 meta description（index.html 未写 description）")]
table("mswwhpml", [x for i,(a,b) in enumerate(t42b) for x in (C(i+2,2,a), C(i+2,3,b))])

t43 = ["localStorage（队列与 done 列表均为 JSON 数组）",
 "队列 qisi_offline_answers_v1；已成功 id qisi_offline_done_v1（最近 200 条）",
 "client_id、learner_id、node_id、index、answer、ts、status（pending/failed）、attempts、error（失败时）",
 "online 事件、页面加载时补发（boot → syncOffline）、点击角标手动；storage 事件同步角标",
 "按 ts 升序排序后串行 await（flushQueue 逐条 POST /api/answer，不用 Promise.all）",
 "前端 done 列表兜底去重；后端 AnswerReq.client_id + answer_dedup 表（client_id 主键）+ _answer_lock，命中返回 duplicate: true",
 "无 status / 5xx / 408 / 429 保留重试；4xx 标 failed 保留且继续后续项，不无限重试；角标面板支持失败项重试 / 丢弃",
 "策略 A（4xx 不无限重试，offlineQueue.js L70 isRetryable / L96 标 failed）+ 策略 B（重复重放去重，前端 done + 后端 answer_dedup）；未做策略 C（服务端已有更晚作答为准），原因见第五节第 3 题"]
table("zt82xugx", [C(i+2,2,v) for i,v in enumerate(t43)])

t44 = [("入队条数",1,1,1),
 ("恢复网络的方式","取消 Offline（online 事件）","点角标手动补发","刷新页面（加载时补发）"),
 ("同步成功条数",1,1,1), ("同步失败 / 保留条数",0,0,0),
 ("同步前后 /api/report/{id} 中该知识点事件数","1 → 2","2 → 3","3 → 4"),
 ("同 client_id 再次提交的 duplicate 值","true","true","true")]
table("e13ct73q", [x for i,(a,b,c,d) in enumerate(t44) for x in (C(i+2,2,b), C(i+2,3,c), C(i+2,4,d))])

t45 = ["未选做（PWA 基线完成必做项）","未安装 / 未使用","未使用","未选做（无目标平台）","未选做（无真机 / 模拟器）",
 "未使用（PWA 侧 API_BASE 规则见 2.3）","未接入","未使用","—（未打包 APK）","—（未打包 HAP）",
 "—（无 HAP 产物）","—（未签名）","否（未做 Flutter 端；Web 端离线队列与 client_id 幂等已实测生效）"]
table("1gkqn8ql", [C(i+2,2,v) for i,v in enumerate(t45)])

t32 = ["实测：Chromium --app 独立窗口无地址栏，标题「启思 · 个人学习智能体」，图标与安装 App 按钮正常（图 3-1）",
 "实测：JS 21,849 B + CSS 5,128 B + 4 图标约 18 KB，壳资源合计约 45 KB，无安装包",
 "实测：改 CACHE v6→v7 + npm run build，刷新后约 3.5 s 自动生效，旧缓存清理，无需 Ctrl+Shift+R（图 3-6）",
 "判断：未做 Flutter，无 Dart 代码可复用；后端 /api/* 与 client_id 队列协议可跨端复用",
 "判断：PWA 未接原生能力，受浏览器沙箱限制；若做 Flutter 优先本地通知（FSRS 复习提醒）",
 "实测：壳缓存 7 项 + localStorage 队列，断网入队成功、恢复联网 406 ms 同步完成（图 3-2/3-3）",
 "判断：一套 JS 源码 + build.mjs，改动后一次构建即可；Flutter 需 Dart 重写 UI、双端签名与上架",
 "判断：未做 HAP；HarmonyOS 2/3/4 可装 APK，HarmonyOS NEXT 需 Flutter OHOS 另打 HAP 与签名"]
table("w5ken4iq", [C(i+2,4,v) for i,v in enumerate(t32)])

t10 = [("升级 v7 后 E2E 报 Execution context was destroyed","查看 console 日志，发现 [PWA] controllerchange → location.reload() 输出","新 SW 接管触发 pwa.js 自动刷新，page.evaluate 的执行上下文被销毁（正是版本更新预期机制）","加 safe_eval() 重试 6~8 次并把 controllerchange 日志记为「自动 reload」证据；修复后 ⑧⑨ 全通过"),
 ("改 CACHE 后重新构建，版本又变回 v6","对比 frontend-react/public/sw.js 与 frontend/sw.js 字节","frontend/ 是 npm run build 产物（emptyOutDir 会清空重建），改产物会被覆盖","只改源文件 public/sw.js 的 const CACHE，再 npm run build；实测两文件一致为 true")]
table("7juesyzc", [x for i,row in enumerate(t10) for x in (C(i+2,j+1,v) for j,v in enumerate(row))])

t11 = [(20,"20%",""), (30,"30%",""), (20,"20%",""), (20,"18%",""), (10,"待现场答辩",""),
 (100,"88（不含现场答辩 10%）",""), (0,"0（选做未做）",""), (0,"0（选做未做）","")]
# 评分表列：评分项/权重/自评/师评 → 权重列模板已有值，只填自评(col3)
table("d833zq6k", [C(i+2,3,v[1]) for i,v in enumerate(t11)])

print("========== 保存 ==========")
print(call("save_file", {"file_path": FID}))
