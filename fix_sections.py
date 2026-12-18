# -*- coding: utf-8 -*-
"""修正段落替换落点：doc_find 的 locations 是倒序的，短文本需取 begin 最小者。
并把误填到「七、结论」的实验目的文本替换为结论内容。"""
import subprocess, json
EDSDK = "/root/.codebuddy/plugins/cache/workbuddy-docx/workbuddy-docx/--WORKBUDDY_BUILD_VERSION-/scripts/wb/local/edsdk.py"
FID = "/workspace/实验三_APP_PWA_实验报告.docx"
A = "/tmp/lab3_fix_args.json"
def call(t, p):
    p = dict(p); p["file_id"] = FID
    json.dump(p, open(A, "w", encoding="utf-8"), ensure_ascii=False)
    r = subprocess.run(["python3.11", EDSDK, "call", t, "--json-file", A], capture_output=True, text=True)
    o = (r.stdout or "") + (r.stderr or "")
    try: return json.loads(o.strip().splitlines()[0])
    except Exception: return {"raw": o[:150]}

def repl_first(old, new):
    d = call("doc_find", {"text": old})
    locs = sorted(d.get("locations", []), key=lambda x: x["begin"])
    if not locs: print("  [未找到]", old[:30]); return False
    loc = locs[0]
    r = call("doc_replace_text", {"text": new, "ranges": [{"begin": loc["begin"], "end": loc["end"]}]})
    print("  ", old[:26], "begin", loc["begin"], "->", str(r)[:80])
    return True

def far(old, new):
    r = call("doc_find_and_replace", {"old_text": old, "new_text": new})
    print("  find_replace", old[:30], "->", str(r)[:90])

# 1) 先把「七、结论」里误填的 4 段实验目的文本换成结论内容（用整段文本精确匹配）
from docx import Document
d = Document(FID)
cur = [p.text for p in d.paragraphs if p.text.strip().startswith(("1. 理解 PWA 三要素", "2. 区分应用壳缓存", "3. 实现并实测", "4. 说明 client_id"))]
print("待替换的结论段落数:", len(cur))
concl = [
 "1. 本实验完成度自评：必做项全部完成——安全上下文安装（独立窗口）、断网壳可用与数据不可用的区分、离线答题入队与自动同步、client_id 幂等实测 duplicate: true、表 3-1 五项实测（含升级缓存版本与注销 SW）、四类请求策略说明、Application 可安装性检查与 Lighthouse 四项得分记录；队列单测 5/5 PASS、E2E 9 步全通过。选做加分（Flutter 原生 APP、鸿蒙 HAP、扩展实验跨端对比）未做，已在相应表格如实标注，自评 88 分（不含现场答辩 10%）。",
 "2. 如果要求「完全离线学习」，还缺：把题干、选项与已抽过的题记录下沉到客户端（绝不能下沉正确答案与判分逻辑）；离线判分与 BKT/FSRS 本地计算 + 联网后与服务端状态合并的冲突消解；带明确「离线快照」标注的只读 /api/path、/api/report 副本（GET 可以、写操作不行）；题库版本管理与增量更新；队列持久化从 localStorage 升级到 IndexedDB；多标签页 / 多设备的互斥与最终一致性约定。",
 "3. 上线到 HTTPS 域名后还需要检查：证书与全链路 HTTPS（混合内容会阻止 SW）；sw.js 的 scope 与 start_url 在域名路径下是否仍是 /app/，含 CDN 回源规则与 sw.js 的 no-cache 响应头；api.js 的 API_BASE 规则——当前是 location.port==='8000' ? '' : 'http://127.0.0.1:8000'，HTTPS 隧道/443 端口会把请求打到访问者自己，必须临时改为同源 '' 或注入正式域名后重新构建；CORS 与鉴权、SW 更新灰度、Lighthouse SEO 的 meta description 与图标在主屏的显示、以及离线队列在真实弱网下的重试与去重表清理。",
 "4. （选做，未实施）若继续迭代原生版本，优先接入本地通知（flutter_local_notifications）做 FSRS 复习提醒：本实验后端已按答对/答错计算 due_ts（3 天 / 1 天），但 PWA 推送在 iOS 与各端支持不一，无法保证到点唤醒；通知能把「计划」变成「触达」，对自适应学习闭环收益最大，且与学习场景直接相关、不依赖相机或文件分享等较重能力。"
]
for old, new in zip(cur, concl):
    far(old, new)

# 2) 填实验目的 4 条（取 begin 最小的匹配，即文档最前面的实验目的段）
goals = [
 "1. 理解 PWA 三要素：Manifest（名称「启思 · 个人学习智能体」、start_url/scope 为 /app/、standalone、192/512/180/maskable-512 图标）、Service Worker（sw.js，CACHE 由 qisi-app-v6 升到 qisi-app-v7）、安全上下文（http://127.0.0.1:8000/app/ 环回地址可注册 SW、触发安装）。",
 "2. 区分应用壳缓存与接口缓存：对照 sw.js 说明导航、带哈希静态资源、/api/*、其他四类请求的真实策略；学习数据（掌握度/题目/报告）若 cache-first 会重放过期快照甚至把上次判错界面重放一遍，故 /api/* 与写请求一律不缓存。",
 "3. 实现并实测「断网答题入队 → 联网自动同步」：队列存 localStorage，按 ts 升序串行重放；三次不同恢复方式（online 事件 / 点角标 / 刷新页面）均同步成功；4xx（未知知识点 404）标 failed 保留、不无限重试。",
 "4. 说明 client_id 幂等：前端 qisi_offline_done_v1（最近 200 条）与后端 answer_dedup 表 + _answer_lock 两层；实测同 client_id 重放返回 duplicate: true，/api/report 事件数 1→1 不增加、掌握度只变一次。"
]
for k in range(1, 5):
    repl_first(f"{k}. ", goals[k-1])

print("保存:", call("save_file", {"file_path": FID}))
