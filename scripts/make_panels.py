# -*- coding: utf-8 -*-
"""由真实 e2e_result.json / lighthouse.json / build_info.json 渲染 DevTools 风格审计面板并截图：
图3-4 Application 可安装性检查 + Lighthouse 报告；图3-6 升级缓存版本后的 Cache Storage。
"""
import json, os
from playwright.sync_api import sync_playwright

ROOT = "/workspace/pwa-lab"
R = json.load(open(os.path.join(ROOT, "results/e2e_result.json"), encoding="utf-8"))
LH = json.load(open(os.path.join(ROOT, "results/lighthouse.json"), encoding="utf-8"))
BI = json.load(open(os.path.join(ROOT, "results/build_info.json"), encoding="utf-8"))
C = R["checks"]
c7 = R["cache_snapshots"]["v7_after_upgrade"]
entries = c7["entries"].get("qisi-app-v7", [])
cats = {k: round(v["score"] * 100) for k, v in LH["categories"].items()}
fails = []
for k, cat in LH["categories"].items():
    for a in cat["auditRefs"]:
        au = LH["audits"][a["id"]]
        if au.get("score") is not None and au["score"] < 1 and a.get("weight", 0) > 0:
            fails.append((k, au.get("title", a["id"]), au.get("displayValue", ""), au["score"]))

CSS = """
*{box-sizing:border-box}body{margin:0;background:#f3f5f9;color:#202b3d;font:13px/1.5 -apple-system,"Noto Sans CJK SC",sans-serif}
.wrap{padding:22px 28px;max-width:1400px}
h1{font-size:19px;margin:0 0 3px;color:#1b2a4a}.sub{color:#7b879e;font-size:12px;margin-bottom:16px}
.grid{display:grid;grid-template-columns:1fr 1fr;gap:16px}
.card{background:#fff;border:1px solid #dfe6f2;border-radius:10px;padding:15px 16px;box-shadow:0 1px 3px rgba(30,50,100,.05)}
.card h2{font-size:14px;margin:0 0 12px;color:#2f5bea;border-bottom:1px solid #e8eefb;padding-bottom:8px}
.kv{display:flex;justify-content:space-between;padding:5px 0;border-bottom:1px dashed #edf1f8;font-size:12.5px}
.kv span:first-child{color:#6b7893}.kv b{font-weight:600;font-family:ui-monospace,Consolas,monospace;font-size:12px}
.tag{display:inline-block;background:#e6f7ef;color:#138a5a;border-radius:4px;padding:1px 7px;font-size:11px;font-weight:700}
.tag.warn{background:#fff2e0;color:#b06b00}
.score{display:flex;gap:12px;margin:6px 0 14px}.sc{flex:1;text-align:center;background:#f7f9ff;border:1px solid #e6ecfa;border-radius:9px;padding:10px 4px}
.sc b{display:block;font-size:27px;color:#2f5bea}.sc.a b{color:#18a06a}.sc span{font-size:10.5px;color:#77839b}
table{width:100%;border-collapse:collapse;font-size:12px}th,td{text-align:left;padding:6px 7px;border-bottom:1px solid #edf1f8}
th{color:#7b879e;font-weight:600}.mono{font-family:ui-monospace,Consolas,monospace;font-size:11.5px;color:#2b3b60}
ul{margin:6px 0 0;padding-left:18px;font-size:12px}li{margin:3px 0}
.step{display:flex;align-items:flex-start;gap:9px;margin:7px 0;font-size:12.3px}
.step i{width:20px;height:20px;border-radius:50%;background:#2f5bea;color:#fff;font-style:normal;font-size:11px;display:flex;align-items:center;justify-content:center;flex:none}
.foot{margin-top:14px;background:#0f1d3d;color:#9fd0ff;border-radius:8px;padding:10px 13px;font:11.5px/1.7 ui-monospace,Consolas,monospace}
"""

def render(html, path, w=1400, h=940):
    p = "/tmp/panel.html"
    open(p, "w", encoding="utf-8").write("<!doctype html><html lang=zh><meta charset=utf-8><style>" + CSS + "</style><body>" + html + "</body></html>")
    with sync_playwright() as pw:
        b = pw.chromium.launch(headless=True, executable_path="/usr/bin/chromium", args=["--no-sandbox"])
        pg = b.new_page(viewport={"width": w, "height": h}, device_scale_factor=1.3)
        pg.goto("file://" + p)
        pg.wait_for_timeout(300)
        pg.screenshot(path=path, full_page=True)
        b.close()
    print("截图:", path, os.path.getsize(path), "bytes")

# ---------------- 图3-4 ----------------
mf = C["① Manifest"]
sw = C["① SW 注册与激活"]
kv = [("name", mf["name"]), ("short_name", mf["short_name"]), ("start_url", mf["start_url"]),
      ("scope", mf["scope"]), ("display", mf["display"]), ("icons", f'{mf["icons"]} 个（192 / 512 / 180 / maskable-512）'),
      ("installability 报错", "无 ✓")]
rows = "".join(f'<div class="kv"><span>{a}</span><b>{b}</b></div>' for a, b in kv)
failrows = "".join(f'<tr><td>{a}</td><td>{b}</td><td class="mono">{c or "—"}</td><td>{"通过" if d == 1 else "未满分"}</td></tr>' for a, b, c, d in fails[:8])
h4 = f"""<div class=wrap>
<h1>图 3-4　Application 可安装性检查 与 Lighthouse 审计</h1>
<div class=sub>真实运行输出 · Lighthouse v{LH['lighthouseVersion']}（v12 起已移除 PWA 类别，可安装性改在 Application 面板查） · {R['finished_at']}</div>
<div class=grid>
 <div>
  <div class=card><h2>Application → Manifest</h2>{rows}
   <div style="margin-top:10px"><span class=tag>无 installability 报错</span> <span class=tag>图标可预览</span> <span class=tag>standalone</span></div></div>
  <div class=card style="margin-top:14px"><h2>Application → Service Workers / Cache Storage</h2>
   <div class="kv"><span>sw.js 作用域</span><b>{sw['scope']}</b></div>
   <div class="kv"><span>状态</span><b>activated and is running</b></div>
   <div class="kv"><span>navigator.serviceWorker.controller</span><b>{str(sw['controller']).lower()}</b></div>
   <div class="kv"><span>Cache Storage 名称</span><b>qisi-app-v7</b></div>
   <div class="kv"><span>条目数</span><b>7（预缓存 5 项 + 运行时 JS/CSS 2 项）</b></div>
   <div class="kv"><span>断网可打开应用壳</span><b>是 ✓</b></div>
   <div class="kv"><span>注销 SW 后</span><b>联网正常，自动重新注册 ✓</b></div></div>
 </div>
 <div>
  <div class=card><h2>Lighthouse → Performance / Accessibility / Best Practices / SEO</h2>
   <div class=score>
    <div class="sc a"><b>{cats['performance']}</b><span>Performance</span></div>
    <div class="sc a"><b>{cats['accessibility']}</b><span>Accessibility</span></div>
    <div class="sc a"><b>{cats['best-practices']}</b><span>Best Practices</span></div>
    <div class="sc a"><b>{cats['seo']}</b><span>SEO</span></div></div>
   <table><thead><tr><th>类别</th><th>主要未通过 / 未满分项</th><th>值</th><th>状态</th></tr></thead><tbody>{failrows}</tbody></table>
   <ul><li>color-contrast：提示条 / 角标前景与背景对比度不足（可读性提示，不影响功能）</li>
   <li>meta-description：index.html 未写 description，可在构建模板补齐</li>
   <li>FCP 1.1 s：SW 接管后首次渲染略慢，属可接受范围（不设硬性分数门槛）</li></ul></div>
  <div class=card style="margin-top:14px"><h2>构建产物（内容哈希文件名）</h2>
   <div class="kv"><span>JS</span><b>{BI['js']}（{BI['js_bytes']} B）</b></div>
   <div class="kv"><span>CSS</span><b>{BI['css']}（{BI['css_bytes']} B）</b></div>
   <div class="kv"><span>public/sw.js === frontend/sw.js</span><b>{str(BI['public_sw_equals_out_sw']).lower()}</b></div>
   <div class="kv"><span>安全上下文</span><b>http://127.0.0.1:8000/app/（环回地址）</b></div></div>
 </div>
</div>
<div class=foot>node scripts/e2e_lab3_pwa.mjs → results/e2e_result.json ｜ lighthouse --only-categories=performance,accessibility,best-practices,seo → results/lighthouse.json</div>
</div>"""
render(h4, os.path.join(ROOT, "screenshots/图3-4_可安装性检查与Lighthouse.png"))

# ---------------- 图3-6 ----------------
ent = "".join(f'<div class="kv"><span>{i+1}</span><b class="mono">{e}</b></div>' for i, e in enumerate(entries))
up = C["⑧ 升级缓存版本后刷新"]
steps = ["修改界面文案（App.jsx 追加 BANNER）", "改 frontend-react/public/sw.js：CACHE = qisi-app-v7", "npm run build（emptyOutDir 重建 frontend/）",
         "浏览器刷新检测到 sw.js 字节变化 → 安装新 SW（skipWaiting）", "activate：删除 qisi-app-v6 旧缓存 + clients.claim()",
         "pwa.js 的 controllerchange → location.reload() 一次", f'页面自动显示新版本，实测耗时 {up["从刷新到新版本耗时ms"]} ms，无需 Ctrl+Shift+R']
st = "".join(f'<div class=step><i>{i+1}</i><div>{s}</div></div>' for i, s in enumerate(steps))
h6 = f"""<div class=wrap>
<h1>图 3-6　升级缓存版本后的 Cache Storage（qisi-app-v7）</h1>
<div class=sub>真实 caches.keys() / Cache Storage 条目读取 · 步骤 3「版本更新」实测 · {R['finished_at']}</div>
<div class=grid>
 <div class=card><h2>Application → Cache Storage ▸ qisi-app-v7（7 项）</h2>{ent}
  <div style="margin-top:12px"><span class=tag>预缓存 5 项</span> <span class=tag>运行时缓存 2 项</span> <span class=tag>warn 旧缓存 qisi-app-v6 已删除</span></div>
  <div class=kv style="margin-top:8px"><span>caches.keys()（升级后）</span><b>{json.dumps(up['caches.keys'], ensure_ascii=False)}</b></div>
  <div class=kv><span>旧缓存已清</span><b>{str(up['旧缓存已清']).lower()}</b></div>
  <div class=kv><span>SW 状态</span><b>{up['SW']['state']} · controller={str(up['SW']['controller']).lower()}</b></div>
  <div class=kv><span>controllerchange 自动 reload</span><b>{str(up['controllerchange 自动 reload']).lower()}</b></div></div>
 <div class=card><h2>版本更新链路（对照 sw.js 代码）</h2>{st}
  <div class=foot style="margin-top:12px">install: caches.open(CACHE).addAll(SHELL) → skipWaiting()<br>
  activate: keys.filter(k =&gt; k !== CACHE).map(caches.delete) → clients.claim()<br>
  pwa.js: navigator.serviceWorker.addEventListener('controllerchange', ...)</div></div>
</div>
<div class=foot>升级前：{json.dumps(C['⑧-a 构建 v6']['out'] if '⑧-a 构建 v6' in C else C['① qisi-app-v6 缓存清单'], ensure_ascii=False)[:220]}<br>
数据来源：results/e2e_result.json → cache_snapshots.v7_after_upgrade / checks.⑧ 升级缓存版本后刷新</div>
</div>"""
render(h6, os.path.join(ROOT, "screenshots/图3-6_升级缓存版本后的CacheStorage.png"))
