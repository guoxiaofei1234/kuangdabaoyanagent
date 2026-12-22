# -*- coding: utf-8 -*-
"""补采 4 张重点截图（裁掉侧边栏，放大内容区），用于报告中的关键证据页。

    .venv\\Scripts\\python.exe report\\tools\\shoot_focus.py
原图先备份到 report/shots/full/，裁切版覆盖同名文件以便报告图号不变。
"""
import shutil
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:8080"
SHOTS = Path(__file__).resolve().parent.parent / "shots"
FULL = SHOTS / "full"
FULL.mkdir(exist_ok=True)

CLIP = {"x": 268, "y": 0, "width": 1168, "height": 900}


def backup(name: str) -> None:
    src = SHOTS / f"{name}.png"
    dst = FULL / f"{name}.png"
    if src.exists() and not dst.exists():
        shutil.copyfile(src, dst)


def shot(page, name: str, clip=None, wait: int = 700) -> None:
    page.wait_for_timeout(wait)
    page.screenshot(path=str(SHOTS / f"{name}.png"), clip=clip)
    print("[shot]", name)


def login(page, username: str) -> None:
    page.goto(f"{BASE}/index.html", wait_until="networkidle")
    page.evaluate("() => localStorage.clear()")
    page.reload(wait_until="networkidle")
    page.wait_for_timeout(600)
    page.click("#btnLogin")
    page.wait_for_selector(".modal-mask .modal")
    page.fill('input[name="username"]', username)
    page.fill('input[name="password"]', "123456")
    page.click("[data-submit]")
    page.wait_for_url("**/app.html*", timeout=15000)
    page.wait_for_selector("#view .view-head", timeout=15000)
    page.wait_for_timeout(1200)


def main() -> None:
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge", headless=True)
        ctx = browser.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=2)
        page = ctx.new_page()

        login(page, "student")
        page.goto(f"{BASE}/app.html#/student/agent", wait_until="networkidle")
        page.wait_for_timeout(1500)
        page.click("#newSession")
        page.wait_for_timeout(1000)
        page.click("[data-suggest]")
        page.wait_for_selector(".msg.agent .bubble table", timeout=60000)
        page.wait_for_timeout(1600)
        backup("06_agent_policy_qa")
        shot(page, "06_agent_policy_qa", CLIP, 400)

        page.click(".tool-chip")
        page.wait_for_selector(".modal-mask .snapshot", timeout=8000)
        backup("07_agent_tool_call")
        shot(page, "07_agent_tool_call", {"x": 190, "y": 0, "width": 1060, "height": 900}, 500)
        page.click(".modal-mask .close")

        page.goto(f"{BASE}/app.html#/student/materials", wait_until="networkidle")
        page.wait_for_timeout(1500)
        page.click('[data-agent="risk"]')
        page.wait_for_selector(".msg.agent .bubble h3, .msg.agent .bubble table", timeout=60000)
        page.wait_for_timeout(1800)
        backup("11_agent_risk_scan")
        shot(page, "11_agent_risk_scan", CLIP, 400)

        login(page, "teacher")
        page.goto(f"{BASE}/app.html#/teacher/reviews", wait_until="networkidle")
        page.wait_for_timeout(1600)
        if page.locator(".review-item").count() == 0:
            page.click('[data-status="all"]')
            page.wait_for_timeout(1500)
        page.locator(".review-item").first.click()
        page.wait_for_selector(".modal-mask .modal.wide", timeout=12000)
        backup("18_teacher_review_detail")
        shot(page, "18_teacher_review_detail", {"x": 120, "y": 0, "width": 1200, "height": 900}, 900)

        ctx.close()
        browser.close()


if __name__ == "__main__":
    main()
