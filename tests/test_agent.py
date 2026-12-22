# -*- coding: utf-8 -*-
"""Agent 决策层单元测试：意图识别、规则参数映射、风险分级、缺字段判定（白盒）。"""
import unittest

from app.services.agent_orchestrator import INTENT_LABELS, classify
from app.services.rules import (
    DEFAULT_RULES, missing_profile_fields, profile_to_tool_args, risk_level_of,
)


class FakeProfile:
    def __init__(self, **kw):
        self.gpa = kw.get("gpa", 0)
        self.min_course_gpa = kw.get("min_course_gpa", 0)
        self.failed_courses = kw.get("failed_courses", 0)
        self.general_credits = kw.get("general_credits", 0)
        self.math_gpa = kw.get("math_gpa", 0)
        self.dev_rank_percent = kw.get("dev_rank_percent", 100)
        self.english_type = kw.get("english_type", "cet4")
        self.english_score = kw.get("english_score", 0)
        self.integrity_ok = kw.get("integrity_ok", True)
        self.health_ok = kw.get("health_ok", True)
        self.has_research_or_award = kw.get("has_research_or_award", True)


class ClassifyTest(unittest.TestCase):
    def test_intents(self):
        cases = {
            "我的绩点 3.42，符合推免资格吗？": "eligibility",
            "推免对英语四级有什么要求？": "policy_qa",
            "帮我按名额 8 人测算综合排名": "rank",
            "我只有成绩单和身份证，帮我生成材料准备清单": "transcript",
            "帮我生成材料准备清单": "material_file",
            "帮我扫描一下材料风险，截止时间快到了": "risk",
            "粘贴成绩：高等数学 5 3.3 大学英语 3 3.5": "transcript",
            "帮我写一份个人陈述": "statement",
            "给一份推免面试题练习表": "interview_file",
            "生成申请追踪表": "tracker",
            "导出一份 word 文档": "docx",
            "推免有哪些硬性条件？": "policy_qa",
            "你好": "general",
            "": "general",
        }
        for text, expected in cases.items():
            with self.subTest(text=text):
                self.assertEqual(classify(text), expected)

    def test_intent_labels_complete(self):
        for key in ("policy_qa", "eligibility", "rank", "material", "risk", "transcript"):
            self.assertIn(key, INTENT_LABELS)


class RulesTest(unittest.TestCase):
    def test_default_rules_present(self):
        for key in ("gpa_weight", "bonus_weight", "slots", "gpa_threshold", "risk_review_level"):
            self.assertIn(key, DEFAULT_RULES)

    def test_profile_to_tool_args(self):
        p = FakeProfile(gpa=3.42, min_course_gpa=1.6, failed_courses=1, general_credits=12,
                        math_gpa=3.2, dev_rank_percent=28, english_type="cet4", english_score=480)
        args = profile_to_tool_args(p)
        self.assertAlmostEqual(args["avg_gpa"], 3.42)
        self.assertEqual(args["failed_courses"], 1)
        self.assertTrue(args["integrity_ok"])
        self.assertTrue(args["is_fresh_graduate"])

    def test_missing_profile_fields(self):
        self.assertEqual(len(missing_profile_fields(None)), 5)
        full = FakeProfile(gpa=3.4, min_course_gpa=1.5, general_credits=12,
                           dev_rank_percent=30, english_score=450)
        self.assertEqual(missing_profile_fields(full), [])
        partial = FakeProfile(gpa=3.4)
        self.assertIn("单门最低绩点", missing_profile_fields(partial))
        self.assertIn("英语成绩", missing_profile_fields(partial))

    def test_risk_level_from_eligibility(self):
        self.assertEqual(risk_level_of(eligibility={"failed_critical": ["x"]}), "high")
        self.assertEqual(risk_level_of(eligibility={"failed_soft": ["x"]}), "medium")
        self.assertEqual(risk_level_of(eligibility={"warnings": ["x"]}), "medium")
        self.assertEqual(risk_level_of(eligibility={}), "low")
        self.assertEqual(risk_level_of(), "low")

    def test_risk_level_from_scan(self):
        self.assertEqual(risk_level_of(risk_scan={"counts": {"high": 2, "medium": 1, "low": 0}}), "high")
        self.assertEqual(risk_level_of(risk_scan={"counts": {"high": 0, "medium": 3, "low": 1}}), "medium")
        self.assertEqual(risk_level_of(risk_scan={"counts": {"high": 0, "medium": 0, "low": 2}}), "low")


if __name__ == "__main__":
    unittest.main()
