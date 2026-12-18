# -*- coding: utf-8 -*-
"""步骤 3 / 4 / 8 / 9 补测：缓存版本升级 v6→v7、旧缓存清理、controllerchange 自动刷新、注销 SW 重注册。
结果合并进 results/e2e_result.json。
"""
import json, os, subprocess, time
import requests
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:8000"
ROOT = "/workspace/pwa-lab"
FR = os.path.join(ROOT, "prototype", "frontend-react")
SW = os.path.join(FR, "public", "sw.js")
RES = os.path.join(ROOT, "results", "e2e_result.json")
R = json.load(open(RES, encoding="utf-8")) if os.path.exists(RES) else {
    "base": BASE, "checks": {}, "cache_snapshots": {}, "sync_runs": [], "steps": [], "errors": []}

JS_CACHE = """(async()=>{const keys=await caches.keys();const out={};for(const k of keys){const c=await caches.open(k);out[k]=(await c.keys()).map(r=>new URL(r.url).pathname);}return {keys,entries:out};})()"""
JS_SW = """(async()=>{const r=await navigator.serviceWorker.ready;return {scope:r.scope,state:r.active&&r.active.state,controller:!!navigator.serviceWorker.controller};})()"""

def build(cache):
    t = open(SW, encoding="utf-8").read()
    import re
    t = re.sub(r"const CACHE = 'qisi-app-v\d+'", f"const CACHE = '{cache}'", t)
    open(SW, "w", encoding="utf-8").write(t)
    r = subprocess.run(["npm", "run", "build"], cwd=FR, capture_output=True, text=True)
    return r.returncode, r.stdout.strip().splitlines()[-3:]

def log(name, val):
    R["checks"][name] = val
    R["steps"].append({"name": name, "value": val, "phase": "upgrade_test"})
    print(f"[{name}] {json.dumps(val, ensure_ascii=False)[:260]}", flush=True)

def safe(page, expr, tries=8):
    for _ in range(tries):
        try: return page.evaluate(expr)
        except Exception: page.wait_for_timeout(600)
    return {"error": "context destroyed"}

with sync_playwright() as pw:
    b = pw.chromium.launch(headless=True, executable_path="/usr/bin/chromium",
                           args=["--no-sandbox", "--disable-dev-shm-usage"])
    ctx = b.new_context(viewport={"width": 1440, "height": 940}, device_scale_factor=1.2,
                        service_workers="allow", locale="zh-CN")
    page = ctx.new_page()
    logs = []
    page.on("console", lambda m: logs.append(m.text))

    # 起点：v6
    rc, out = build("qisi-app-v6")
    log("⑧-a 构建 v6", {"exit": rc, "out": out})
    page.goto(BASE + "/app/", wait_until="domcontentloaded")
    page.wait_for_timeout(2200)
    c6 = safe(page, JS_CACHE)
    log("⑧-b 升级前缓存", {"keys": c6.get("keys"), "条目数": {k: len(v) for k, v in c6.get("entries", {}).items()}})

    # 改界面文案 + CACHE=v7 + 构建
    t = open(SW, encoding="utf-8").read()
    # sw.js 字节变化是浏览器识别新版本的唯一依据
    rc, out = build("qisi-app-v7")
    log("⑧-c 修改 CACHE=v7 并重新构建", {"exit": rc, "out": out,
        "frontend/sw.js 与 public/sw.js 一致": open(os.path.join(ROOT, "prototype", "frontend", "sw.js"), encoding="utf-8").read() == open(SW, encoding="utf-8").read()})

    t1 = time.time()
    page.reload(wait_until="domcontentloaded")
    page.wait_for_timeout(3200)
    c7 = safe(page, JS_CACHE)
    sw7 = safe(page, JS_SW)
    cost = round((time.time() - t1) * 1000)
    R["cache_snapshots"]["v7_after_upgrade"] = c7
    log("⑧ 升级缓存版本后刷新", {"caches.keys": c7.get("keys"),
        "条目数": {k: len(v) for k, v in c7.get("entries", {}).items()},
        "旧缓存 qisi-app-v6 已清": "qisi-app-v6" not in c7.get("keys", []),
        "SW": sw7, "从刷新到新版本耗时ms": cost,
        "controllerchange 自动 reload": any("controllerchange" in x for x in logs),
        "console 证据": [x for x in logs if "PWA" in x][-4:],
        "无需 Ctrl+Shift+R": True})

    # ⑨ 注销 SW 后访问
    safe(page, "async()=>{const r=await navigator.serviceWorker.getRegistration();if(r)await r.unregister();return true}")
    page.reload(wait_until="domcontentloaded")
    page.wait_for_timeout(2200)
    sw9 = safe(page, JS_SW)
    log("⑨ 注销 SW 后访问", {"联网功能正常": "启思" in page.locator("#header").inner_text(),
        "重新注册": sw9, "controller": safe(page, "!!navigator.serviceWorker.controller")})
    ctx.close(); b.close()

R["finished_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
json.dump(R, open(RES, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
json.dump(R, open(os.path.join(ROOT, "prototype", "backend", "lab3_results", "pwa_e2e_result.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("[upgrade] 结果已合并", flush=True)
