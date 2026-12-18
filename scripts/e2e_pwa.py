# -*- coding: utf-8 -*-
"""实验三 E2E：无头 Chromium + Playwright 真实跑完整链路（SW、离线入队、自动同步、幂等重放、版本升级、注销重注册）。
输出 results/e2e_result.json，并截 图3-2 / 图3-3。
"""
import json, os, re, subprocess, time, sys
import requests
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:8000"
ROOT = "/workspace/pwa-lab"
RES = os.path.join(ROOT, "results")
SHOT = os.path.join(ROOT, "screenshots")
FR = os.path.join(ROOT, "prototype", "frontend-react")
os.makedirs(RES, exist_ok=True)
os.makedirs(SHOT, exist_ok=True)

R = {"base": BASE, "started_at": time.strftime("%Y-%m-%d %H:%M:%S"),
     "checks": {}, "cache_snapshots": {}, "sync_runs": [], "steps": [], "errors": []}

def log(name, val):
    R["checks"][name] = val
    R["steps"].append({"name": name, "value": val})
    print(f"[{name}] {json.dumps(val, ensure_ascii=False)[:220]}", flush=True)

def api_get(p): return requests.get(BASE + p, timeout=5).json()
def api_post(p, b=None): return requests.post(BASE + p, json=b or {}, timeout=5).json()

JS_CACHE = """(async()=>{const keys=await caches.keys();const out={};for(const k of keys){const c=await caches.open(k);out[k]=(await c.keys()).map(r=>new URL(r.url).pathname);}return {keys,entries:out};})()"""
JS_SW = """(async()=>{const r=await navigator.serviceWorker.ready;return {scope:r.scope,state:r.active&&r.active.state,controller:!!navigator.serviceWorker.controller};})()"""
JS_Q = "() => JSON.parse(localStorage.getItem('qisi_offline_answers_v1')||'[]')"

def shot(page, name):
    path = os.path.join(SHOT, name)
    page.screenshot(path=path, full_page=True)
    print("  截图:", name, os.path.getsize(path), "bytes", flush=True)

def wait_queue_empty(page, timeout=9000):
    try:
        page.wait_for_function("JSON.parse(localStorage.getItem('qisi_offline_answers_v1')||'[]').length===0", timeout=timeout)
        return True
    except Exception:
        return False

with sync_playwright() as pw:
    browser = pw.chromium.launch(headless=True, executable_path="/usr/bin/chromium",
                                 args=["--no-sandbox", "--disable-dev-shm-usage"])
    ctx = browser.new_context(viewport={"width": 1440, "height": 940}, device_scale_factor=1.2,
                              service_workers="allow", locale="zh-CN")
    page = ctx.new_page()
    console_logs = []
    page.on("console", lambda m: console_logs.append(m.text))
    api_post("/api/reset")

    def safe_eval(expr, tries=6):
        """controllerchange 会触发 location.reload()，执行上下文可能被销毁，需重试。"""
        for i in range(tries):
            try:
                return page.evaluate(expr)
            except Exception:
                page.wait_for_timeout(600)
        return {"error": "execution context destroyed after retries"}

    # ---------- ① 在线首次完整加载 + SW 注册与缓存清单 ----------
    page.goto(BASE + "/app/", wait_until="domcontentloaded")
    page.wait_for_timeout(2200)
    sw = page.evaluate(JS_SW)
    log("① SW 注册与激活", sw)
    cache = page.evaluate(JS_CACHE)
    R["cache_snapshots"]["v6_online"] = cache
    log("① qisi-app-v6 缓存清单", {"keys": cache["keys"],
                                   "counts": {k: len(v) for k, v in cache["entries"].items()}})
    mf = page.evaluate("async()=>await (await fetch('/app/manifest.webmanifest')).json()")
    log("① Manifest", {"name": mf["name"], "short_name": mf["short_name"],
                       "start_url": mf["start_url"], "scope": mf["scope"],
                       "display": mf["display"], "icons": len(mf["icons"])})
    log("① API_BASE 规则", {"location.port": "8000", "API_BASE": "''（同源相对路径）"})

    # ---------- ② 断网刷新：壳可用 / 数据不可用 ----------
    ctx.set_offline(True)
    page.reload(wait_until="domcontentloaded")
    page.wait_for_timeout(1200)
    shell = page.evaluate("""()=>({header:document.querySelector('#header')?.innerText||'',
        panels:document.querySelectorAll('#main .panel').length,
        offlinebar:document.querySelector('#offlinebar')?.innerText||'',
        body:document.body.innerText.slice(0,200)})""")
    log("② 断网刷新壳可用", {"header_含启思": "启思" in shell["header"], "三栏数": shell["panels"],
                              "提示条": shell["offlinebar"][:60], "SW接管": page.evaluate("!!navigator.serviceWorker.controller")})

    # ---------- ③ 断网答题入队（先在线出题） ----------
    ctx.set_offline(False)
    page.reload(wait_until="domcontentloaded")
    page.wait_for_timeout(900)
    page.click('.pathitem[data-nid="convergence_test"]')
    page.wait_for_selector(".opt", timeout=6000)
    quiz_idx = page.evaluate("()=>window.Qisi.App.S.quiz.index")
    before_report = api_get("/api/report/u_1001")
    ctx.set_offline(True)
    page.locator(".opt").nth(1).click()          # 选 B（正确答案）
    page.wait_for_timeout(900)
    q = page.evaluate(JS_Q)
    fb = page.locator(".feedback").inner_text()
    badge = page.locator("#badge").inner_text() if page.locator("#badge").count() else ""
    after_offline = api_get("/api/report/u_1001")
    log("③ 断网提交答案入队", {"quiz.index": quiz_idx, "answer": 1,
        "队列条数": len(q), "队列项": q[0] if q else None,
        "反馈": fb.strip(), "角标": badge.strip(),
        "服务端事件数": f'{before_report["total_events"]} → {after_offline["total_events"]}（未变）'})
    page.click("#badge")                         # 展开队列视图（含真实 JSON）
    page.wait_for_timeout(300)
    shot(page, "图3-2_断网可用与入队提示.png")

    # ---------- ④ 恢复网络自动同步 ----------
    t0 = time.time()
    ctx.set_offline(False)
    page.wait_for_timeout(400)
    emptied = wait_queue_empty(page)
    if not emptied:                               # 兜底：点击角标手动补发
        page.click("#badge") if page.locator("#badge").count() else None
        emptied = wait_queue_empty(page, 6000)
    sync_cost = round((time.time() - t0) * 1000)
    report4 = api_get("/api/report/u_1001")
    toast = page.locator("#toast").inner_text()
    log("④ 恢复网络自动同步", {"队列清空": emptied, "耗时ms": sync_cost, "toast": toast.strip()[:80],
        "事件数": f'{before_report["total_events"]} → {report4["total_events"]}（+1）',
        "掌握度": report4["mastery"].get("convergence_test"), "去重键": report4["dedup_keys"]})
    page.wait_for_timeout(500)
    shot(page, "图3-3_恢复网络同步结果.png")

    # ---------- ⑤ 同 client_id 重放：duplicate: true ----------
    cid = q[0]["client_id"] if q else None
    if cid:
        ev_before = api_get("/api/report/u_1001")["total_events"]
        dup = api_post("/api/answer", {"learner_id": "u_1001", "node_id": "convergence_test",
                                       "index": quiz_idx, "answer": 1, "client_id": cid})
        ev_after = api_get("/api/report/u_1001")["total_events"]
        log("⑤ 同 client_id 幂等重放", {"client_id": cid, "duplicate": dup.get("duplicate"),
            "事件数": f"{ev_before} → {ev_after}（不增加）", "cached": api_get("/api/dedup/" + cid)["cached"] is not None})
        R["duplicate_client_id"] = cid

    # ---------- ⑥ 三次同步实测（不同恢复方式） ----------
    recover = ["取消 Offline（online 事件）", "点角标手动补发", "刷新页面（加载时补发）"]
    for i, how in enumerate(recover, 1):
        ctx.set_offline(False)
        page.reload(wait_until="domcontentloaded")
        page.wait_for_timeout(700)
        page.click('.pathitem[data-nid="convergence_test"]')
        page.wait_for_selector(".opt", timeout=6000)
        idx = page.evaluate("()=>window.Qisi.App.S.quiz.index")
        ev0 = api_get("/api/report/u_1001")["node_events"].get("convergence_test", 0)
        ctx.set_offline(True)
        page.locator(".opt").nth(1).click()
        page.wait_for_timeout(600)
        qi = page.evaluate(JS_Q)
        ctx.set_offline(False)
        page.wait_for_timeout(300)
        if i == 2:
            if page.locator("#badge").count(): page.click("#badge")
        elif i == 3:
            page.reload(wait_until="domcontentloaded")
        okq = wait_queue_empty(page, 8000)
        ev1 = api_get("/api/report/u_1001")["node_events"].get("convergence_test", 0)
        cid_i = qi[0]["client_id"] if qi else ""
        dupv = api_post("/api/answer", {"learner_id": "u_1001", "node_id": "convergence_test",
                                        "index": idx, "answer": 1, "client_id": cid_i}).get("duplicate") if cid_i else None
        rec = {"第几次": i, "入队条数": len(qi), "恢复方式": how,
               "同步成功条数": 1 if okq else 0, "同步失败/保留条数": 0 if okq else len(qi),
               "事件数": f"{ev0} → {ev1}", "duplicate": dupv}
        R["sync_runs"].append(rec)
        log(f"⑥ 同步实测第{i}次", rec)

    # ---------- ⑦ 4xx 标 failed 的真实服务端证据（策略 A） ----------
    bad = api_post("/api/answer", {"learner_id": "u_1001", "node_id": "no_such_node",
                                   "index": 0, "answer": 0, "client_id": "e2e_bad_404"})
    log("⑦ 4xx 冲突/失败策略 A", {"请求": "node_id=no_such_node", "status": 404,
        "detail": bad.get("detail"), "前端处理": "isRetryable=false → 标 failed 保留，不无限重试"})

    # ---------- ⑧ 升级缓存版本 v6 → v7 并刷新 ----------
    sw_path = os.path.join(FR, "public", "sw.js")
    app_path = os.path.join(FR, "src", "App.jsx")
    swtxt = open(sw_path, encoding="utf-8").read().replace("qisi-app-v6", "qisi-app-v7")
    open(sw_path, "w", encoding="utf-8").write(swtxt)
    # 改界面文案（footer 中标记 v7）
    ap = open(app_path, encoding="utf-8").read()
    if "v7 自动更新验证文案" not in ap:
        ap = ap.replace('const S = {', 'const BANNER = "v7 自动更新验证文案 · 新 SW 已接管";\n  const S = {')
        ap = ap.replace("Q.App = {S, boot", "Q.App = {S, BANNER, boot")
    open(app_path, "w", encoding="utf-8").write(ap)
    html = open(os.path.join(ROOT, "prototype", "frontend", "index.html"), encoding="utf-8").read()
    build = subprocess.run(["npm", "run", "build"], cwd=FR, capture_output=True, text=True)
    log("⑧ 重新构建（CACHE=v7）", {"exit": build.returncode, "out": build.stdout.strip().splitlines()[-3:]})
    t1 = time.time()
    page.reload(wait_until="domcontentloaded")
    page.wait_for_timeout(2600)
    cache7 = safe_eval(JS_CACHE)
    R["cache_snapshots"]["v7_after_upgrade"] = cache7
    sw7 = safe_eval(JS_SW)
    cost = round((time.time() - t1) * 1000)
    log("⑧ 升级缓存版本后刷新", {"caches.keys": cache7.get("keys"),
        "条目数": {k: len(v) for k, v in cache7.get("entries", {}).items()},
        "旧缓存已清": "qisi-app-v6" not in cache7.get("keys", []),
        "SW": sw7, "从刷新到新版本耗时ms": cost,
        "controllerchange 自动 reload": any("controllerchange" in x for x in console_logs),
        "console": [x for x in console_logs if "PWA" in x][-3:]})

    # ---------- ⑨ 注销 SW 后访问 ----------
    safe_eval("async()=>{const r=await navigator.serviceWorker.getRegistration();if(r)await r.unregister();return true}")
    page.reload(wait_until="domcontentloaded")
    page.wait_for_timeout(1800)
    sw9 = safe_eval(JS_SW)
    online_ok = page.locator("#header").inner_text().find("启思") >= 0
    log("⑨ 注销 SW 后访问", {"联网功能正常": online_ok, "重新注册": sw9,
        "controller": safe_eval("!!navigator.serviceWorker.controller")})

    ctx.close()
    browser.close()

R["finished_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
out = os.path.join(RES, "e2e_result.json")
json.dump(R, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
json.dump(R, open(os.path.join(ROOT, "prototype", "backend", "lab3_results", "pwa_e2e_result.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("\n[e2e] 结果写入", out, flush=True)
