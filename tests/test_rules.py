# -*- coding: utf-8 -*-
"""规则参数持久化单元测试：默认值、覆盖、非法值兜底。"""
import unittest

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db import Base
from app.models import RuleConfig
from app.services.rules import DEFAULT_RULES, rule_float, rule_int, rule_value


class RuleConfigTest(unittest.TestCase):
    def setUp(self):
        engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
        Base.metadata.create_all(engine)
        self.db = sessionmaker(bind=engine)()

    def tearDown(self):
        self.db.close()

    def test_default_value(self):
        self.assertEqual(rule_value(self.db, "gpa_threshold"), "3.00")
        self.assertEqual(rule_value(self.db, "slots"), "8")
        self.assertEqual(rule_value(self.db, "not_exist"), "")

    def test_float_and_int(self):
        self.assertAlmostEqual(rule_float(self.db, "gpa_weight"), 85.0)
        self.assertEqual(rule_int(self.db, "slots"), 8)
        self.assertEqual(rule_int(self.db, "not_exist", fallback=3), 3)

    def test_override(self):
        self.db.add(RuleConfig(key="slots", value="12", label="名额", group="rank"))
        self.db.commit()
        self.assertEqual(rule_value(self.db, "slots"), "12")
        self.assertEqual(rule_int(self.db, "slots"), 12)

    def test_invalid_value_fallback(self):
        self.db.add(RuleConfig(key="gpa_threshold", value="abc", label="门槛", group="eligibility"))
        self.db.commit()
        self.assertEqual(rule_value(self.db, "gpa_threshold"), "abc")
        self.assertAlmostEqual(rule_float(self.db, "gpa_threshold", fallback=3.0), 3.0)
        self.assertEqual(rule_int(self.db, "gpa_threshold", fallback=7), 7)

    def test_default_rules_groups(self):
        groups = {v[2] for v in DEFAULT_RULES.values()}
        self.assertTrue({"rank", "eligibility", "review", "material"} <= groups)


if __name__ == "__main__":
    unittest.main()
