# -*- coding: utf-8 -*-
"""统一的序列化输出，保证前后端字段一致。"""
import json
from datetime import datetime

from .config import ROLE_LABELS
from .models import (
    AgentTask, Announcement, Application, GeneratedFile, MaterialItem, Notification,
    PolicyDoc, PolicyNote, ReviewTask, StudentProfile, User,
)


def _dt(value: datetime | None) -> str:
    return value.strftime("%Y-%m-%d %H:%M") if value else ""


def user_dict(u: User) -> dict:
    return {
        "id": u.id, "username": u.username, "name": u.name, "role": u.role,
        "role_label": ROLE_LABELS.get(u.role, u.role), "email": u.email, "phone": u.phone,
        "student_no": u.student_no, "college": u.college, "major": u.major,
        "class_name": u.class_name, "active": u.active,
        "created_at": _dt(u.created_at), "last_login_at": _dt(u.last_login_at),
    }


def profile_dict(p: StudentProfile | None) -> dict:
    if not p:
        return {
            "gpa": 0, "min_course_gpa": 0, "failed_courses": 0, "general_credits": 0,
            "math_gpa": 0, "dev_rank_percent": 100, "english_type": "cet4", "english_score": 0,
            "integrity_ok": True, "health_ok": True, "has_research_or_award": False,
            "bonus_score": 0, "rank_in_major": 0, "major_total": 0, "targets": [],
            "updated_at": "",
        }
    return {
        "gpa": p.gpa, "min_course_gpa": p.min_course_gpa, "failed_courses": p.failed_courses,
        "general_credits": p.general_credits, "math_gpa": p.math_gpa,
        "dev_rank_percent": p.dev_rank_percent, "english_type": p.english_type,
        "english_score": p.english_score, "integrity_ok": p.integrity_ok, "health_ok": p.health_ok,
        "has_research_or_award": p.has_research_or_award, "bonus_score": p.bonus_score,
        "rank_in_major": p.rank_in_major, "major_total": p.major_total,
        "targets": p.targets(), "transcript_text": p.transcript_text,
        "updated_at": _dt(p.updated_at),
    }


def material_dict(m: MaterialItem) -> dict:
    return {
        "id": m.id, "name": m.name, "group": m.group, "priority": m.priority,
        "status": m.status, "note": m.note, "updated_at": _dt(m.updated_at),
    }


def application_dict(a: Application) -> dict:
    return {
        "id": a.id, "school": a.school, "major": a.major, "level": a.level,
        "camp_status": a.camp_status, "pre_status": a.pre_status, "system_status": a.system_status,
        "material_status": a.material_status, "deadline": a.deadline, "note": a.note,
        "updated_at": _dt(a.updated_at),
    }


def review_dict(r: ReviewTask, student: User | None = None, reviewer: User | None = None) -> dict:
    try:
        snapshot = json.loads(r.snapshot or "{}")
    except Exception:
        snapshot = {}
    return {
        "id": r.id, "type": r.type, "title": r.title, "status": r.status, "priority": r.priority,
        "student_id": r.student_id, "student_name": student.name if student else "",
        "student_major": student.major if student else "",
        "student_no": student.student_no if student else "",
        "conclusion": r.conclusion, "comment": r.comment, "snapshot": snapshot,
        "reviewer_name": reviewer.name if reviewer else "",
        "created_at": _dt(r.created_at), "reviewed_at": _dt(r.reviewed_at),
        "ack_at": _dt(r.ack_at), "task_id": r.task_id,
    }


def task_dict(t: AgentTask, student: User | None = None) -> dict:
    try:
        output = json.loads(t.output_json or "{}")
    except Exception:
        output = {}
    return {
        "id": t.id, "type": t.type, "title": t.title, "status": t.status,
        "risk_level": t.risk_level, "needs_review": t.needs_review,
        "student_name": student.name if student else "", "student_id": t.user_id,
        "created_at": _dt(t.created_at), "updated_at": _dt(t.updated_at),
        "summary": (output.get("reply") or "")[:300], "error": t.error,
    }


def file_dict(f: GeneratedFile) -> dict:
    return {
        "id": f.id, "filename": f.filename, "size": f.size, "tool": f.tool,
        "content_type": f.content_type, "created_at": _dt(f.created_at),
        "download_url": f"/api/files/{f.id}",
    }


def notification_dict(n: Notification) -> dict:
    return {
        "id": n.id, "title": n.title, "body": n.body, "kind": n.kind,
        "link": n.link, "read": n.read, "created_at": _dt(n.created_at),
    }


def policy_dict(d: PolicyDoc, with_clauses: bool = False) -> dict:
    data = {
        "id": d.id, "title": d.title, "doc_no": d.doc_no, "version": d.version,
        "status": d.status, "effective_date": d.effective_date, "summary": d.summary,
        "content": d.content, "clause_count": len(d.clauses),
        "created_at": _dt(d.created_at), "updated_at": _dt(d.updated_at),
    }
    if with_clauses:
        data["clauses"] = [
            {"id": c.id, "clause_id": c.clause_id, "title": c.title, "text": c.text,
             "tags": json.loads(c.tags or "[]")}
            for c in d.clauses
        ]
    return data


def note_dict(n: PolicyNote, author: User | None = None) -> dict:
    return {
        "id": n.id, "title": n.title, "category": n.category, "summary": n.summary,
        "content": n.content, "published": n.published, "views": n.views,
        "author": author.name if author else "", "created_at": _dt(n.created_at),
        "updated_at": _dt(n.updated_at),
    }


def announcement_dict(a: Announcement) -> dict:
    return {
        "id": a.id, "title": a.title, "body": a.body, "category": a.category,
        "pinned": a.pinned, "created_at": _dt(a.created_at),
    }
