# -*- coding: utf-8 -*-
"""重截 图3-2：在线出题 → 断网提交入队 → refresh() 触发红色「无法连接后端服务」提示条
   + 「已离线保存」+「待同步 N 条」角标 + 队列真实 JSON 视图。"""
import time
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:8000"
OUT = "/workspace/pwa-lab/screenshots/图3-2_断网可用与入队提示.png"
with sync_playwright() as pw:
    b = pw.chromium.launch(headless=True, executable_path="/usr/bin/chromium",
                           args=["--no-sandbox", "--disable-dev-shm-usage"])
    ctx = b.new_context(viewport={"width": 1440, "height": 940}, device_scale_factor=1.2,
                        service_workers="allow", locale="zh-CN")
    page = ctx.new_page()
    page.goto(BASE + "/app/", wait_until="domcontentloaded")
    page.wait_for_timeout(2000)
    page.click('.pathitem[data-nid="convergence_test"]')
    page.wait_for_selector(".opt", timeout=6000)
    ctx.set_offline(True)
    page.locator(".opt").nth(1).click()
    page.wait_for_timeout(700)
    page.evaluate("window.Qisi.App.refresh()")     # 离线刷新数据 → 红色提示条
    page.wait_for_timeout(900)
    page.click("#badge")                            # 展开队列 JSON 视图
    page.wait_for_timeout(400)
    print("红色提示条:", page.locator("#offlinebar").inner_text()[:50].replace("\n", " "))
    print("角标:", page.locator("#badge").inner_text() if page.locator("#badge").count() else "无")
    print("反馈:", page.locator(".feedback").inner_text())
    page.screenshot(path=OUT, full_page=True)
    ctx.close(); b.close()
print("已保存", OUT)
