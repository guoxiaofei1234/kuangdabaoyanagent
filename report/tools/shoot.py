# -*- coding: utf-8 -*-
"""采集平台真实运行截图（Playwright + Edge，1440x900，2x）。

用法：先启动平台（python run.py），再运行
    .venv\\Scripts\\python.exe report\\tools\\shoot.py
输出：report/shots/*.png
"""
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:8080"
SHOTS = Path(__file__).resolve().parent.parent / "shots"
SHOTS.mkdir(parents=True, exist_ok=True)

TRANSCRIPT = """高等数学 5 3.4
大学英语 3 3.6
线性代数 3 3.1
工程力学 3 3.2
通识导论 2 3.8
C 语言程序设计 3 3.5
大学物理 4 2.9"""

taken: list[str] = []


def shot(page, name: str, wait: int = 900) -> None:
    page.wait_for_timeout(wait)
    path = SHOTS / f"{name}.png"
    page.screenshot(path=str(path))
    taken.append(name)
    print(f"[shot] {name}.png")


def goto(page, url: str, wait: int = 1200) -> None:
    page.goto(url, wait_until="networkidle")
    page.wait_for_timeout(wait)


def login(page, username: str, password: str = "123456") -> None:
    page.evaluate("() => { localStorage.clear(); }")
    goto(page, f"{BASE}/index.html", 800)
    page.click("#btnLogin")
    page.wait_for_selector(".modal-mask .modal", timeout=8000)
    page.fill('input[name="username"]', username)
    page.fill('input[name="password"]', password)
    page.click("[data-submit]")
    page.wait_for_url("**/app.html*", timeout=15000)
    page.wait_for_selector("#view .view-head", timeout=15000)
    page.wait_for_timeout(1500)


def open_view(page, role: str, view: str, wait: int = 1600) -> None:
    page.goto(f"{BASE}/app.html#/{role}/{view}", wait_until="networkidle")
    page.wait_for_timeout(wait)


def run() -> None:
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge", headless=True)
        ctx = browser.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=2)
        page = ctx.new_page()

        # ---------------- 公共门户 ----------------
        goto(page, f"{BASE}/", 2000)
        shot(page, "01_portal_home", 300)
        page.evaluate("() => window.scrollTo(0, 760)")
        shot(page, "02_portal_content", 400)
        page.evaluate("() => window.scrollTo(0, 0)")
        page.click("#btnLogin")
        page.wait_for_selector(".modal-mask .modal")
        shot(page, "03_login_modal", 400)
        page.click(".modal-mask .close")

        # ---------------- 学生端 ----------------
        login(page, "student")
        shot(page, "04_student_dashboard", 800)

        open_view(page, "student", "profile")
        shot(page, "05_student_profile", 500)

        open_view(page, "student", "agent")
        page.click("#newSession")
        page.wait_for_timeout(1200)
        page.click("[data-suggest]")
        page.wait_for_selector(".msg.agent .bubble table", timeout=60000)
        page.wait_for_timeout(1500)
        shot(page, "06_agent_policy_qa", 500)
        page.click(".tool-chip")
        page.wait_for_selector(".modal-mask .snapshot", timeout=8000)
        shot(page, "07_agent_tool_call", 500)
        page.click(".modal-mask .close")

        open_view(page, "student", "eligibility")
        shot(page, "08_student_eligibility", 700)

        open_view(page, "student", "rank")
        page.fill("#rSlots", "8")
        page.click("#runRank")
        page.wait_for_selector("#rankResult table.data", timeout=60000)
        page.wait_for_timeout(1200)
        shot(page, "09_student_rank", 500)

        open_view(page, "student", "materials")
        shot(page, "10_student_materials", 700)
        page.click('[data-agent="risk"]')
        page.wait_for_selector(".msg.agent .bubble table, .msg.agent .bubble h3", timeout=60000)
        page.wait_for_timeout(1500)
        shot(page, "11_agent_risk_scan", 400)

        open_view(page, "student", "transcript")
        token = page.evaluate("() => Object.values(localStorage).find(v => v && !String(v).startsWith('{')) || ''")
        headers = {"Authorization": f"Bearer {token}"}
        original = page.request.get(f"{BASE}/api/student/profile", headers=headers).json()["profile"]
        page.fill("#tsText", TRANSCRIPT)
        page.click("#parseBtn")
        page.wait_for_selector("#tsResult table.data", timeout=60000)
        page.wait_for_timeout(1200)
        shot(page, "12_student_transcript", 500)
        # 解析接口会写回档案，截图后恢复原始档案，保证前后截图数据一致
        body = {
            "gpa": original["gpa"], "min_course_gpa": original["min_course_gpa"],
            "failed_courses": original["failed_courses"], "general_credits": original["general_credits"],
            "math_gpa": original["math_gpa"], "dev_rank_percent": original["dev_rank_percent"],
            "english_type": original["english_type"], "english_score": original["english_score"],
            "bonus_score": original["bonus_score"], "rank_in_major": original["rank_in_major"],
            "major_total": original["major_total"], "integrity_ok": True, "health_ok": True,
            "has_research_or_award": True, "targets": original.get("targets") or [],
        }
        page.request.put(f"{BASE}/api/student/profile", headers=headers, data=body)

        open_view(page, "student", "applications")
        shot(page, "13_student_applications", 600)

        open_view(page, "student", "files")
        shot(page, "14_student_files", 600)

        open_view(page, "student", "reviews")
        shot(page, "15_student_reviews", 600)

        # ---------------- 老师端 ----------------
        login(page, "teacher")
        shot(page, "16_teacher_dashboard", 800)
        open_view(page, "teacher", "reviews")
        if page.locator(".review-item").count() == 0:
            page.click('[data-status="all"]')
            page.wait_for_timeout(1500)
        shot(page, "17_teacher_reviews", 500)
        page.locator(".review-item").first.click()
        page.wait_for_selector(".modal-mask .modal.wide", timeout=12000)
        shot(page, "18_teacher_review_detail", 900)
        page.click(".modal-mask .close")
        open_view(page, "teacher", "qa")
        shot(page, "19_teacher_qa", 600)

        # ---------------- 管理端 ----------------
        login(page, "admin")
        shot(page, "20_admin_dashboard", 800)
        open_view(page, "admin", "rules")
        shot(page, "21_admin_rules", 600)
        open_view(page, "admin", "mcp")
        page.click("#runTest")
        page.wait_for_selector("#testResult .snapshot, #testResult .badge", timeout=30000)
        shot(page, "22_admin_mcp_test", 800)
        open_view(page, "admin", "audit")
        shot(page, "23_admin_audit", 600)
        open_view(page, "admin", "system")
        shot(page, "24_admin_system", 600)

        ctx.close()
        browser.close()

    print(f"\n共 {len(taken)} 张：")
    for n in taken:
        print(" ", n)


if __name__ == "__main__":
    t0 = time.time()
    try:
        run()
    except Exception as exc:  # noqa: BLE001
        print("截图失败：", exc)
        raise
    print(f"耗时 {time.time() - t0:.1f}s")
