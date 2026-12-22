# -*- coding: utf-8 -*-
"""接口覆盖测试（第二个模块）：学生工作台其余接口、Agent 各意图、老师与管理端查询。

与 test_00_api 共用同一个临时数据库（模块导入顺序保证 DATABASE_URL 已指向临时库）。
"""
import unittest

from fastapi.testclient import TestClient

from app.main import app


class RoutesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ctx = TestClient(app)
        cls.client = cls.ctx.__enter__()

    @classmethod
    def tearDownClass(cls):
        cls.ctx.__exit__(None, None, None)

    def auth(self, username):
        res = self.client.post("/api/auth/login", json={"username": username, "password": "123456"})
        self.assertEqual(res.status_code, 200, res.text)
        return {"Authorization": f"Bearer {res.json()['token']}"}

    # ---------------- 学生档案与材料 ----------------
    def test_profile_update(self):
        h = self.auth("student")
        prof = self.client.get("/api/student/profile", headers=h).json()["profile"]
        body = {
            "gpa": prof["gpa"], "min_course_gpa": prof["min_course_gpa"],
            "failed_courses": prof["failed_courses"], "general_credits": prof["general_credits"],
            "math_gpa": prof["math_gpa"], "dev_rank_percent": prof["dev_rank_percent"],
            "english_type": prof["english_type"], "english_score": prof["english_score"],
            "bonus_score": prof["bonus_score"], "rank_in_major": prof["rank_in_major"],
            "major_total": prof["major_total"], "integrity_ok": True, "health_ok": True,
            "has_research_or_award": True, "targets": prof.get("targets") or [],
        }
        res = self.client.put("/api/student/profile", json=body, headers=h)
        self.assertEqual(res.status_code, 200, res.text)

    def test_materials_list_and_update(self):
        h = self.auth("student")
        data = self.client.get("/api/student/materials", headers=h).json()
        self.assertTrue(data["items"])
        mid = data["items"][0]["id"]
        res = self.client.patch(f"/api/student/materials/{mid}", json={"status": "ready"}, headers=h)
        self.assertEqual(res.status_code, 200, res.text)

    def test_applications_crud(self):
        h = self.auth("student")
        created = self.client.post("/api/student/applications", json={
            "school": "测试大学", "major": "安全工程", "level": "211",
            "deadline": "2026-09-20", "camp_status": "未报名", "pre_status": "未开始",
            "system_status": "未填报", "material_status": "准备中", "note": "接口测试",
        }, headers=h)
        self.assertEqual(created.status_code, 200, created.text)
        items = self.client.get("/api/student/applications", headers=h).json()["items"]
        target = [a for a in items if a["school"] == "测试大学"][0]
        patched = self.client.patch(f"/api/student/applications/{target['id']}",
                                    json={**target, "material_status": "已完成"}, headers=h)
        self.assertEqual(patched.status_code, 200, patched.text)
        deleted = self.client.delete(f"/api/student/applications/{target['id']}", headers=h)
        self.assertEqual(deleted.status_code, 200)

    def test_reviews_and_notifications(self):
        h = self.auth("student")
        reviews = self.client.get("/api/student/reviews", headers=h)
        self.assertEqual(reviews.status_code, 200)
        notes = self.client.get("/api/student/notifications", headers=h)
        self.assertEqual(notes.status_code, 200)
        read_all = self.client.post("/api/student/notifications/read-all", headers=h)
        self.assertEqual(read_all.status_code, 200)

    def test_files_and_download(self):
        h = self.auth("student")
        files = self.client.get("/api/student/files", headers=h)
        self.assertEqual(files.status_code, 200)
        items = files.json()["items"]
        if items:
            dl = self.client.get(items[0]["download_url"], headers=h)
            self.assertEqual(dl.status_code, 200)

    # ---------------- Agent 其余意图 ----------------
    def chat(self, text, expect_intent, expect_tool=None):
        h = self.auth("student")
        res = self.client.post("/api/agent/chat", json={"content": text}, headers=h)
        self.assertEqual(res.status_code, 200, res.text)
        data = res.json()
        self.assertEqual(data["intent"], expect_intent, text)
        tools = [t["tool"] for t in data["tool_calls"]]
        if expect_tool:
            self.assertIn(expect_tool, tools)
        return data

    def test_chat_rank(self):
        data = self.chat("按名额 8 测算一下我的综合排名", "rank", "calc_recommend_rank")
        self.assertIn("ranking", data["tool_calls"][0]["data"])

    def test_chat_material(self):
        self.chat("帮我核对材料，看看缺什么", "material", "material_checklist")

    def test_chat_risk(self):
        data = self.chat("我的申请材料和时间有风险吗？", "risk", "risk_scan_application")
        self.assertIn("risk_level", data["tool_calls"][0]["data"])

    def test_chat_statement(self):
        self.chat("帮我写一份个人陈述", "statement", "generate_personal_statement_docx")

    def test_chat_transcript(self):
        self.chat("粘贴成绩：高等数学 5 3.4 大学英语 3 3.6 通识导论 2 3.8", "transcript", "parse_transcript")

    def test_chat_tracker(self):
        self.chat("生成申请追踪表", "tracker", "generate_application_tracker")

    def test_chat_general(self):
        data = self.chat("你好", "general")
        self.assertEqual(data["tool_calls"], [])

    def test_sessions_crud(self):
        h = self.auth("student")
        created = self.client.post("/api/agent/sessions", json={"title": "接口测试会话"}, headers=h)
        sid = created.json()["session"]["id"]
        listed = self.client.get("/api/agent/sessions", headers=h)
        self.assertTrue(any(s["id"] == sid for s in listed.json()["items"]))
        detail = self.client.get(f"/api/agent/sessions/{sid}", headers=h)
        self.assertEqual(detail.status_code, 200)
        self.assertEqual(self.client.get(f"/api/agent/sessions/{sid + 999}", headers=h).status_code, 404)
        self.client.delete(f"/api/agent/sessions/{sid}", headers=h)

    # ---------------- 门户 ----------------
    def test_portal_policies_and_notes(self):
        policies = self.client.get("/api/portal/policies").json()["items"]
        self.assertTrue(policies)
        detail = self.client.get(f"/api/portal/policies/{policies[0]['id']}")
        self.assertEqual(detail.status_code, 200)
        self.assertTrue(detail.json()["clauses"])
        notes = self.client.get("/api/portal/notes").json()["items"]
        if notes:
            self.assertEqual(self.client.get(f"/api/portal/notes/{notes[0]['id']}").status_code, 200)
        self.assertEqual(self.client.get("/api/portal/schools").status_code, 200)

    # ---------------- 老师 ----------------
    def test_teacher_pages(self):
        h = self.auth("teacher")
        for path in ("/api/teacher/overview", "/api/teacher/students", "/api/teacher/notes",
                     "/api/teacher/qa"):
            res = self.client.get(path, headers=h)
            self.assertEqual(res.status_code, 200, path)
        students = self.client.get("/api/teacher/students", headers=h).json()["items"]
        self.assertTrue(students)
        detail = self.client.get(f"/api/teacher/students/{students[0]['id']}", headers=h)
        self.assertEqual(detail.status_code, 200)

    def test_teacher_export(self):
        h = self.auth("teacher")
        res = self.client.get("/api/teacher/export?type=students", headers=h)
        self.assertEqual(res.status_code, 200, res.text)
        self.assertTrue(res.json()["file"]["download_url"].startswith("/api/files/"))

    def test_teacher_note_crud(self):
        h = self.auth("teacher")
        created = self.client.post("/api/teacher/notes", json={
            "title": "接口测试解读", "category": "政策解读", "summary": "摘要",
            "content": "正文内容", "published": True,
        }, headers=h)
        self.assertEqual(created.status_code, 200, created.text)
        note_id = created.json()["note"]["id"]
        patched = self.client.patch(f"/api/teacher/notes/{note_id}", json={
            "title": "接口测试解读（更新）", "category": "政策解读", "summary": "摘要",
            "content": "正文内容", "published": False,
        }, headers=h)
        self.assertEqual(patched.status_code, 200)
        self.assertEqual(self.client.delete(f"/api/teacher/notes/{note_id}", headers=h).status_code, 200)

    # ---------------- 管理员 ----------------
    def test_admin_pages(self):
        h = self.auth("admin")
        for path in ("/api/admin/overview", "/api/admin/users", "/api/admin/policies",
                     "/api/admin/templates", "/api/admin/mcp", "/api/admin/audit", "/api/admin/system"):
            res = self.client.get(path, headers=h)
            self.assertEqual(res.status_code, 200, path)

    def test_admin_mcp_test(self):
        h = self.auth("admin")
        res = self.client.post("/api/admin/mcp/test", json={
            "tool": "search_policy", "args": {"query": "绩点", "top_k": 2},
        }, headers=h)
        self.assertEqual(res.status_code, 200, res.text)
        self.assertTrue(res.json()["ok"])

    def test_admin_user_disable(self):
        h = self.auth("admin")
        users = self.client.get("/api/admin/users", headers=h).json()["items"]
        target = [u for u in users if u["username"] == "student10"][0]
        res = self.client.post(f"/api/admin/users/{target['id']}/toggle", headers=h)
        self.assertIn(res.status_code, (200, 404))


if __name__ == "__main__":
    unittest.main()
