# -*- coding: utf-8 -*-
"""附录末尾追加：关键代码位置（文件+行号）+ 5 张真实截图与图注。"""
import subprocess, json, os
from PIL import Image

EDSDK = "/root/.codebuddy/plugins/cache/workbuddy-docx/workbuddy-docx/--WORKBUDDY_BUILD_VERSION-/scripts/wb/local/edsdk.py"
FID = "/workspace/实验三_APP_PWA_实验报告.docx"
A = "/tmp/lab3_append_args.json"
SHOTS = "/workspace/pwa-lab/screenshots"

def call(t, p):
    p = dict(p); p["file_id"] = FID
    json.dump(p, open(A, "w", encoding="utf-8"), ensure_ascii=False)
    r = subprocess.run(["python3.11", EDSDK, "call", t, "--json-file", A], capture_output=True, text=True)
    o = (r.stdout or "") + (r.stderr or "")
    try: return json.loads(o.strip().splitlines()[0])
    except Exception: return {"raw": o[:160]}

def idx():
    return call("doc_get_last_operable_pos", {})["position"]

def para(text):
    r = call("doc_insert_paragraph_with_text", {"idx": idx(), "text": text})
    return r

def image(path, w=560):
    im = Image.open(path)
    h = round(w * im.size[1] / im.size[0])
    r = call("doc_insert_image", {"idx": idx(), "image_path": path, "w": w, "h": h})
    print("  图片", os.path.basename(path), f"{im.size[0]}x{im.size[1]} → {w}x{h}", str(r)[:90])
    return r

LOC = [
 "关键代码位置（文件 + 行号）：",
 "prototype/frontend-react/public/sw.js  L6 const CACHE = 'qisi-app-v7'；L7 SHELL 预缓存 5 项；L15 install( skipWaiting )；L23 activate( 删旧缓存 + clients.claim )；L31 fetch 四类请求分流",
 "prototype/frontend-react/src/offlineQueue.js  L38 enqueueAnswer（client_id、按 ts 升序）；L70 isRetryable（4xx 不重试）；L77 flushQueue（串行 await、done 出队、failed 标记）",
 "prototype/frontend-react/src/App.jsx  L94 submitAnswer（retries=0，err.network → 入队 + 已离线保存）；L117 syncOffline（online / 加载 / 角标）；L141 online 监听；L142 storage 事件同步角标",
 "prototype/frontend-react/src/api.js  L8 API_BASE = location.port === '8000' ? '' : 'http://127.0.0.1:8000'；L16 fetch 与 err.network / err.status",
 "prototype/frontend-react/src/pwa.js  L9 usePwa（register('sw.js',{scope:'./'})）；L16 controllerchange → location.reload()；L23 beforeinstallprompt",
 "prototype/backend/main.py  L17 AnswerReq.client_id；L43 POST /api/answer；L56 GET /api/dedup/{client_id}",
 "prototype/backend/orchestrator.py  L71 submit_answer（_answer_lock 内查 answer_dedup → duplicate: true）；L83 set_dedup",
 "构建与验证：frontend-react/scripts/build.mjs、test_offline_queue.mjs、e2e_lab3_pwa.mjs；scripts/e2e_pwa.py、upgrade_test.py、make_panels.py；results/e2e_result.json、lighthouse.json",
]
for line in LOC:
    para(line)

SHOT_LIST = [
 ("图 3-1　安装成功：Chromium --app 独立窗口（无地址栏），名称与图标正确", "图3-1_安装成功独立窗口.png"),
 ("图 3-2　断网可用与入队提示：红色提示条 +「已离线保存」+ 角标「待同步 1 条」+ 队列 JSON", "图3-2_断网可用与入队提示.png"),
 ("图 3-3　恢复网络后的同步结果：toast「离线答案同步：成功 1 条」、事件 +1、掌握度刷新", "图3-3_恢复网络同步结果.png"),
 ("图 3-4　Application 可安装性检查与 Lighthouse v13.9.0 四项得分", "图3-4_可安装性检查与Lighthouse.png"),
 ("图 3-6　升级缓存版本后的 Cache Storage（qisi-app-v7，旧 v6 已清）", "图3-6_升级缓存版本后的CacheStorage.png"),
]
for cap, fn in SHOT_LIST:
    para(cap)
    image(os.path.join(SHOTS, fn))

para("说明：图 3-5（Flutter APK）与图 3-7（鸿蒙 HAP）为选做加分题，本次未做，无截图；以上 5 张均由无头 Chromium / Xvfb 真实界面截取。")
print("保存:", call("save_file", {"file_path": FID}))
