# -*- coding: utf-8 -*-
"""业务规则辅助：档案 → 工具参数、规则参数读取、风险分级。"""
from sqlalchemy.orm import Session

from ..models import RuleConfig, StudentProfile

DEFAULT_RULES = {
    "gpa_weight": ("85", "绩点权重（%）", "rank"),
    "bonus_weight": ("15", "综合加分权重（%）", "rank"),
    "slots": ("8", "本专业推免名额", "rank"),
    "gpa_threshold": ("3.00", "必修课平均绩点门槛", "eligibility"),
    "min_course_gpa": ("1.00", "单门课程最低绩点", "eligibility"),
    "english_threshold": ("425", "英语四级门槛分数", "eligibility"),
    "risk_review_level": ("high", "触发人工复核的最低风险等级", "review"),
    "material_priority": ("P0,P1,P2", "启用材料优先级", "material"),
}


def rule_value(db: Session, key: str) -> str:
    row = db.get(RuleConfig, key)
    if row and row.value:
        return row.value
    return DEFAULT_RULES.get(key, ("",))[0]


def rule_float(db: Session, key: str, fallback: float = 0.0) -> float:
    try:
        return float(rule_value(db, key))
    except (TypeError, ValueError):
        return fallback


def rule_int(db: Session, key: str, fallback: int = 0) -> int:
    try:
        return int(float(rule_value(db, key)))
    except (TypeError, ValueError):
        return fallback


def profile_complete(profile: StudentProfile | None) -> bool:
    return bool(profile and profile.gpa and profile.gpa > 0)


def profile_to_tool_args(profile: StudentProfile) -> dict:
    """把学生档案转换成 check_eligibility / generate_eligibility_report 的参数。"""
    return {
        "avg_gpa": float(profile.gpa or 0),
        "min_course_gpa": float(profile.min_course_gpa or 0),
        "failed_courses": int(profile.failed_courses or 0),
        "general_credits": float(profile.general_credits or 0),
        "math_gpa": float(profile.math_gpa or 0),
        "dev_rank_percent": float(profile.dev_rank_percent or 100),
        "integrity_ok": bool(profile.integrity_ok),
        "health_ok": bool(profile.health_ok),
        "english_type": profile.english_type or "none",
        "english_score": float(profile.english_score or 0),
        "has_research_or_award": bool(profile.has_research_or_award),
        "is_fresh_graduate": True,
        "is_ordinary_undergrad": True,
    }


def risk_level_of(eligibility: dict | None = None, risk_scan: dict | None = None) -> str:
    if risk_scan:
        counts = risk_scan.get("counts") or {}
        if counts.get("high"):
            return "high"
        if counts.get("medium"):
            return "medium"
        return "low"
    if eligibility:
        if eligibility.get("failed_critical"):
            return "high"
        if eligibility.get("failed_soft") or eligibility.get("warnings"):
            return "medium"
        return "low"
    return "low"


def missing_profile_fields(profile: StudentProfile | None) -> list[str]:
    if not profile:
        return ["平均学分绩点", "单门最低绩点", "通识公选学分", "发展素质排名", "英语成绩"]
    missing = []
    if not profile.gpa:
        missing.append("平均学分绩点")
    if not profile.min_course_gpa:
        missing.append("单门最低绩点")
    if not profile.general_credits:
        missing.append("通识公选学分")
    if not profile.dev_rank_percent or profile.dev_rank_percent >= 100:
        missing.append("发展素质测评排名")
    if not profile.english_score:
        missing.append("英语成绩")
    return missing
