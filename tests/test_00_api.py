# -*- coding: utf-8 -*-
"""黑盒接口测试：认证、门户、学生工作台、Agent、权限控制、文件下载。

本模块必须最先导入，以便在导入 app 之前把 DATABASE_URL 指向临时库，
避免污染演示数据库（data/platform.db）。
"""
import os
import tempfile
import unittest
from pathlib import Path

TMP = Path(tempfile.mkdtemp(prefix="cumt_test_"))
os.environ["DATABASE_URL"] = f"sqlite:///{TMP / 'test.db'}"
os.environ["LLM_ENABLED"] = "false"
os.environ["LLM_API_KEY"] = ""
os.environ["MCP_MODE"] = "local"

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402


class ApiTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ctx = TestClient(app)
        cls.client = cls.ctx.__enter__()

    @classmethod
    def tearDownClass(cls):
        cls.ctx.__exit__(None, None, None)

    # ---------------- 辅助 ----------------
    def login(self, username, password="123456"):
        res = self.client.post("/api/auth/login", json={"username": username, "password": password})
        self.assertEqual(res.status_code, 200, res.text)
        return res.json()

    def auth(self, username):
        data = self.login(username)
        return {"Authorization": f"Bearer {data['token']}"}, data["user"]

    # ---------------- 认证 ----------------
    def test_health(self):
        res = self.client.get("/api/health")
        self.assertEqual(res.status_code, 200)
        self.assertTrue(res.json()["ok"])

    def test_login_wrong_password(self):
        res = self.client.post("/api/auth/login", json={"username": "student", "password": "wrongpass"})
        self.assertEqual(res.status_code, 401)

    def test_login_and_me(self):
        headers, user = self.auth("student")
        self.assertEqual(user["role"], "student")
        me = self.client.get("/api/auth/me", headers=headers)
        self.assertEqual(me.status_code, 200)
        self.assertEqual(me.json()["user"]["username"], "student")

    def test_me_without_token(self):
        self.assertEqual(self.client.get("/api/auth/me").status_code, 401)

    # ---------------- 门户 ----------------
    def test_portal_overview(self):
        res = self.client.get("/api/portal/overview")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertIn("announcements", data)
        self.assertGreaterEqual(data["stats"]["clauses"], 8)
        self.assertEqual(data["stats"]["tools"], 15)

    # ---------------- 学生 ----------------
    def test_student_overview_and_profile(self):
        headers, _ = self.auth("student")
        res = self.client.get("/api/student/overview", headers=headers)
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertIn("completeness", data)
        self.assertGreater(data["completeness"], 0)

        prof = self.client.get("/api/student/profile", headers=headers).json()
        self.assertIn("gpa", prof["profile"])

    def test_eligibility(self):
        headers, _ = self.auth("student")
        res = self.client.get("/api/student/eligibility", headers=headers)
        self.assertEqual(res.status_code, 200)
        items = res.json()["result"]["items"]
        self.assertGreaterEqual(len(items), 10)
        self.assertIn("status", items[0])

    def test_transcript_parse(self):
        headers, _ = self.auth("student")
        text = "高等数学 5 3.4\n大学英语 3 3.6\n通识导论 2 3.8\n线性代数 3 0.9"
        res = self.client.post("/api/student/transcript", json={"text": text}, headers=headers)
        self.assertEqual(res.status_code, 200, res.text)
        result = res.json()["result"]
        self.assertEqual(result["course_count"], 4)
        self.assertEqual(result["summary_for_check_eligibility"]["failed_courses"], 1)

    def test_transcript_empty(self):
        headers, _ = self.auth("student")
        res = self.client.post("/api/student/transcript", json={"text": "   "}, headers=headers)
        self.assertEqual(res.status_code, 400)

    # ---------------- Agent ----------------
    def test_agent_tools(self):
        data = self.client.get("/api/agent/tools").json()
        self.assertEqual(len(data["items"]), 15)
        self.assertTrue(data["health"]["ok"])
        self.assertFalse(data["llm"]["enabled"])

    def test_agent_chat_eligibility(self):
        headers, _ = self.auth("student")
        res = self.client.post("/api/agent/chat", json={"content": "我的绩点 3.42，符合推免资格吗？"},
                               headers=headers)
        self.assertEqual(res.status_code, 200, res.text)
        data = res.json()
        self.assertEqual(data["intent"], "eligibility")
        tools = [t["tool"] for t in data["tool_calls"]]
        self.assertIn("check_eligibility", tools)
        self.assertTrue(data["needs_review"])
        self.assertIn("review_id", data)

    def test_agent_chat_policy(self):
        headers, _ = self.auth("student")
        res = self.client.post("/api/agent/chat", json={"content": "推免对英语四级有什么要求？"}, headers=headers)
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["intent"], "policy_qa")
        self.assertIn("search_policy", [t["tool"] for t in data["tool_calls"]])

    def test_agent_file_action(self):
        headers, _ = self.auth("student")
        session = self.client.post("/api/agent/sessions", json={"title": "测试会话"}, headers=headers).json()
        sid = session["session"]["id"]
        res = self.client.post(f"/api/agent/sessions/{sid}/actions",
                               json={"action": "eligibility_file", "params": {}}, headers=headers)
        self.assertEqual(res.status_code, 200, res.text)
        self.assertTrue(res.json()["attachments"])
        url = res.json()["attachments"][0]["url"]
        self.assertTrue(url.startswith("/api/files/"), url)

        dl = self.client.get(url, headers=headers)
        self.assertEqual(dl.status_code, 200)
        self.assertGreater(len(dl.content), 1000)

        self.client.delete(f"/api/agent/sessions/{sid}", headers=headers)

    def test_agent_unknown_action(self):
        headers, _ = self.auth("student")
        sid = self.client.post("/api/agent/sessions", json={}, headers=headers).json()["session"]["id"]
        res = self.client.post(f"/api/agent/sessions/{sid}/actions",
                               json={"action": "not_exist", "params": {}}, headers=headers)
        self.assertEqual(res.status_code, 400)

    # ---------------- 权限控制 ----------------
    def test_student_cannot_access_admin(self):
        headers, _ = self.auth("student")
        self.assertEqual(self.client.get("/api/admin/overview", headers=headers).status_code, 403)

    def test_teacher_reviews(self):
        headers, _ = self.auth("teacher")
        res = self.client.get("/api/teacher/reviews?status=pending", headers=headers)
        self.assertEqual(res.status_code, 200)
        items = res.json()["items"]
        self.assertTrue(items)
        rid = items[0]["id"]
        detail = self.client.get(f"/api/teacher/reviews/{rid}", headers=headers)
        self.assertEqual(detail.status_code, 200)
        self.assertIn("snapshot", detail.json()["review"])

        decision = self.client.post(f"/api/teacher/reviews/{rid}/decision",
                                    json={"decision": "approved", "conclusion": "符合基本条件", "comment": "材料齐全"},
                                    headers=headers)
        self.assertEqual(decision.status_code, 200, decision.text)

    def test_admin_rules_update(self):
        headers, _ = self.auth("admin")
        rules = self.client.get("/api/admin/rules", headers=headers)
        self.assertEqual(rules.status_code, 200)
        items = rules.json()["items"]
        self.assertTrue(items)
        key = items[0]["key"]
        value = items[0]["value"]
        res = self.client.put("/api/admin/rules", json={"values": {key: value}}, headers=headers)
        self.assertEqual(res.status_code, 200, res.text)

    def test_admin_audit_and_backup(self):
        headers, _ = self.auth("admin")
        audit = self.client.get("/api/admin/audit", headers=headers)
        self.assertEqual(audit.status_code, 200)
        self.assertTrue(audit.json()["items"])
        backup = self.client.post("/api/admin/backup", headers=headers)
        self.assertEqual(backup.status_code, 200)
        self.assertIn("download_url", backup.json())

    def test_admin_system_status(self):
        headers, _ = self.auth("admin")
        res = self.client.get("/api/admin/system", headers=headers)
        self.assertEqual(res.status_code, 200)
        self.assertIn("tools", res.json())

    def test_file_forbidden_without_token(self):
        self.assertIn(self.client.get("/api/files/1").status_code, (401, 403, 404))


if __name__ == "__main__":
    unittest.main()
