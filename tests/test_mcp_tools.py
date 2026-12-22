# -*- coding: utf-8 -*-
"""MCP 工具白盒测试：绩点计算、资格判定、排名测算、风险扫描、成绩单解析、政策检索。

覆盖正常输入、边界值（绩点 3.00 / 挂科 2 与 3 / 公选 9 与 10）与异常输入（空数据、非法值）。
"""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "mcp_service"))

import server as mcp  # noqa: E402


class WeightedGpaTest(unittest.TestCase):
    def test_normal(self):
        res = mcp._weighted_gpa_result([
            {"name": "高等数学", "credits": 5, "gpa": 3.3},
            {"name": "大学英语", "credits": 3, "gpa": 3.5},
        ])
        self.assertAlmostEqual(res["weighted_gpa"], 3.375, places=4)
        self.assertAlmostEqual(res["total_credits"], 8)
        self.assertAlmostEqual(res["min_course_gpa"], 3.3)
        self.assertTrue(res["meets_avg_3_00"])

    def test_boundary_gpa_300(self):
        res = mcp._weighted_gpa_result([{"name": "A", "credits": 4, "gpa": 3.0}])
        self.assertTrue(res["meets_avg_3_00"])
        self.assertAlmostEqual(res["gap_to_3_00"], 0.0)

    def test_below_threshold(self):
        res = mcp._weighted_gpa_result([{"name": "A", "credits": 4, "gpa": 2.99}])
        self.assertFalse(res["meets_avg_3_00"])
        self.assertAlmostEqual(res["gap_to_3_00"], 0.01, places=4)

    def test_invalid_rows_skipped(self):
        res = mcp._weighted_gpa_result([
            {"name": "A", "credits": 3, "gpa": 3.2},
            {"name": "B", "credits": 0, "gpa": 3.0},
            {"name": "C", "credits": 2, "gpa": 9},
        ])
        self.assertEqual(len(res["invalid"]), 2)
        self.assertAlmostEqual(res["weighted_gpa"], 3.2)

    def test_empty(self):
        self.assertIn("error", mcp._weighted_gpa_result([]))
        self.assertIn("error", mcp._weighted_gpa_result([{"name": "A", "credits": 0, "gpa": 0}]))


class EligibilityTest(unittest.TestCase):
    def base(self, **kw):
        args = dict(avg_gpa=3.42, min_course_gpa=1.6, failed_courses=1, general_credits=12,
                    math_gpa=3.2, dev_rank_percent=28, integrity_ok=True, health_ok=True,
                    english_type="cet4", english_score=480, has_research_or_award=True)
        args.update(kw)
        return mcp._eligibility_result(**args)

    def test_all_pass(self):
        res = self.base()
        self.assertTrue(res["eligible_basic"])
        self.assertEqual(len(res["items"]), 11)
        self.assertEqual(res["failed_critical"], [])
        self.assertEqual(res["conclusion"], "符合推免基本条件")

    def test_gpa_boundary_fail(self):
        res = self.base(avg_gpa=2.99)
        self.assertFalse(res["eligible_basic"])
        self.assertIn("平均学分绩点", res["failed_critical"])

    def test_failed_courses_boundary(self):
        self.assertTrue(self.base(failed_courses=2)["eligible_basic"])
        self.assertFalse(self.base(failed_courses=3)["eligible_basic"])

    def test_general_credits_boundary(self):
        self.assertTrue(self.base(general_credits=10)["eligible_basic"])
        self.assertFalse(self.base(general_credits=9)["eligible_basic"])

    def test_english_fail_is_soft(self):
        res = self.base(english_score=420)
        self.assertTrue(res["eligible_basic"])
        self.assertIn("外语水平", res["failed_soft"])

    def test_math_missing_is_unknown(self):
        res = self.base(math_gpa=0)
        self.assertIn("高等数学绩点", res["warnings"])

    def test_dev_rank_and_integrity(self):
        self.assertFalse(self.base(dev_rank_percent=65)["eligible_basic"])
        self.assertFalse(self.base(integrity_ok=False)["eligible_basic"])

    def test_research_missing_is_warning(self):
        res = self.base(has_research_or_award=False)
        self.assertTrue(res["eligible_basic"])
        self.assertIn("学术与创新能力", res["warnings"])

    def test_tool_returns_json(self):
        raw = mcp.check_eligibility(3.42, 1.6, 1, 12, 3.2, 28, True, True)
        self.assertIn("eligible_basic", json.loads(raw))


class RankTest(unittest.TestCase):
    def students(self):
        return [
            {"name": "李思远", "gpa": 3.86, "bonus": 2.1},
            {"name": "张明", "gpa": 3.54, "bonus": 1.2},
            {"name": "王雨桐", "gpa": 3.30, "bonus": 0.4},
        ]

    def test_ranking_order_and_cutoff(self):
        res = mcp._recommend_rank_result(self.students(), slots=2)
        self.assertEqual([r["name"] for r in res["ranking"]], ["李思远", "张明", "王雨桐"])
        self.assertEqual(res["ranking"][0]["status"], "预计入围")
        self.assertEqual(res["ranking"][2]["status"], "擦边候补")
        self.assertAlmostEqual(res["model"]["cutoff_score"], res["ranking"][1]["composite_score"])
        self.assertTrue(res["borderline_analysis"])

    def test_weight_normalization(self):
        res = mcp._recommend_rank_result(self.students(), slots=1, gpa_weight=85, bonus_weight=15)
        self.assertAlmostEqual(res["model"]["gpa_weight"], 0.85, places=4)
        self.assertAlmostEqual(res["model"]["bonus_weight"], 0.15, places=4)

    def test_bonus_needed_feasible(self):
        res = mcp._recommend_rank_result(self.students(), slots=2)
        row = [b for b in res["borderline_analysis"] if b["name"] == "王雨桐"][0]
        self.assertTrue(row["feasible"])
        self.assertGreater(row["bonus_needed_0_5"], 0.4)

    def test_invalid_students(self):
        res = mcp._recommend_rank_result([{"name": "A", "gpa": 6, "bonus": 0},
                                          {"name": "B", "gpa": 3.2, "bonus": 9}], slots=1)
        self.assertIn("error", res)

    def test_invalid_weights(self):
        self.assertIn("error", mcp._recommend_rank_result(self.students(), slots=2,
                                                          gpa_weight=0, bonus_weight=0))
        self.assertIn("error", mcp._recommend_rank_result(self.students(), slots=2,
                                                          gpa_weight=-1, bonus_weight=1))

    def test_no_slots_only_ranking(self):
        res = mcp._recommend_rank_result(self.students(), slots=0)
        self.assertEqual(res["ranking"][0]["status"], "已排名")
        self.assertIsNone(res["ranking"][0]["gap_to_cutoff"])


class RiskScanTest(unittest.TestCase):
    def test_expired_deadline_high(self):
        res = mcp._risk_scan_result(
            deadlines=[{"name": "东南大学预推免", "deadline": "2025-12-01"}],
            current_date="2026-01-01",
        )
        self.assertEqual(res["risk_counts"]["高"], 1)
        self.assertIn(res["risk_level"], ("高", "中"))
        self.assertIn("已截止", res["risks"][0]["item"])

    def test_deadline_boundaries(self):
        for days, expect in ((3, "高"), (7, "中"), (14, "低")):
            res = mcp._risk_scan_result(
                deadlines=[{"name": f"节点{days}", "deadline": f"2026-01-{1 + days:02d}"}],
                current_date="2026-01-01",
            )
            self.assertEqual(res["risk_counts"][expect], 1, days)

    def test_material_gap_and_conflict(self):
        res = mcp._risk_scan_result(
            materials=["成绩单"],
            schools=[{"school": "A大学", "start": "2026-07-01", "end": "2026-07-05"},
                     {"school": "B大学", "start": "2026-07-04", "end": "2026-07-08"}],
            current_date="2026-06-20",
        )
        self.assertTrue(res["material_check"]["missing_p0"])
        self.assertTrue(res["schedule_conflicts"])
        self.assertIn("summary", res)

    def test_eligibility_gate(self):
        res = mcp._risk_scan_result(avg_gpa=2.5, min_course_gpa=1.2, failed_courses=3,
                                    general_credits=12, dev_rank_percent=30,
                                    english_type="cet4", english_score=480,
                                    current_date="2026-01-01")
        self.assertFalse(res["eligibility_check"]["eligible_basic"])
        self.assertEqual(res["risk_level"], "高")

    def test_no_input_error(self):
        self.assertIn("error", mcp._risk_scan_result())


class TranscriptTest(unittest.TestCase):
    def test_parse_mixed_formats(self):
        text = ("高等数学 5 3.4\n"
                "大学英语 3学分 绩点3.6\n"
                "线性代数|3|2.9\n"
                "通识导论 2 3.8\n"
                "大学物理 4 0.8\n"
                "合计 17 3.2")
        res = mcp._parse_transcript_result(text)
        self.assertEqual(res["course_count"], 5)
        self.assertEqual(res["summary_for_check_eligibility"]["failed_courses"], 1)
        self.assertAlmostEqual(res["summary_for_check_eligibility"]["general_credits"], 2.0)
        self.assertAlmostEqual(res["summary_for_check_eligibility"]["math_gpa"], 3.4, places=4)
        self.assertTrue(res["unrecognized_lines"])

    def test_empty_text(self):
        self.assertIn("error", mcp._parse_transcript_result(""))

    def test_unparsable_text(self):
        res = mcp._parse_transcript_result("这里没有课程数据")
        self.assertIn("error", res)


class PolicyAndOtherToolsTest(unittest.TestCase):
    def test_search_policy_hit(self):
        data = json.loads(mcp.search_policy("绩点要求", 2))
        self.assertTrue(data["results"])
        self.assertLessEqual(len(data["results"]), 2)

    def test_search_policy_miss(self):
        data = json.loads(mcp.search_policy("zzzz不存在的关键词"))
        self.assertEqual(data["results"], [])

    def test_search_policy_empty_query(self):
        self.assertIn("error", json.loads(mcp.search_policy("")))

    def test_interview_questions(self):
        data = json.loads(mcp.interview_questions("全部", 5))
        self.assertEqual(data["count"], 5)
        self.assertTrue(json.loads(mcp.interview_questions("未知类别", 2)).get("error"))

    def test_material_checklist(self):
        data = json.loads(mcp.material_checklist(["成绩单", "身份证"]))
        self.assertEqual(data["total"] > 0, True)
        self.assertGreaterEqual(data["have_count"], 1)
        self.assertTrue(data["missing"]["P0"] is not None)

    def test_export_table_xlsx(self):
        data = json.loads(mcp.export_table("测试表", ["列1", "列2"], [["a", 1], ["b", 2]]))
        self.assertTrue(data["download_url"].endswith(".xlsx"))
        self.assertEqual(data["row_count"], 2)
        self.assertIn("preview_markdown", data)

    def test_export_table_requires_columns(self):
        self.assertIn("error", json.loads(mcp.export_table("空表", [], [])))

    def test_generate_eligibility_report(self):
        data = json.loads(mcp.generate_eligibility_report(3.42, 1.6, 1, 12, 3.2, 28, True, True))
        self.assertTrue(data["download_url"].endswith(".xlsx"))
        self.assertTrue(data["eligible_basic"])

    def test_generate_docx(self):
        data = json.loads(mcp.export_docx("测试文档", ["# 一、标题", "正文段落", "- 列表项"], "张明"))
        self.assertTrue(data["download_url"].endswith(".docx"))
        self.assertIn("error", json.loads(mcp.export_docx("空", [])))

    def test_parse_flexible_date(self):
        self.assertEqual(mcp._parse_flexible_date("2026年7月5日").isoformat(), "2026-07-05")
        self.assertEqual(mcp._parse_flexible_date("20260705").isoformat(), "2026-07-05")
        self.assertIsNone(mcp._parse_flexible_date(""))


if __name__ == "__main__":
    unittest.main()
