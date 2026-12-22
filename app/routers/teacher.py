# -*- coding: utf-8 -*-
"""升学指导老师工作台接口：复核、学生查看、政策解读维护、问答查看、汇总导出。"""
from datetime import date, datetime

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import (
    AgentSession, AgentTask, Application, GeneratedFile, MaterialItem, Notification,
    PolicyNote, ReviewTask, StudentProfile, ToolCallLog, User,
)
from ..security import client_ip, current_user, require_roles, require_teacher
from ..serializers import (
    application_dict, material_dict, note_dict, notification_dict, profile_dict, review_dict, task_dict,
)
from ..services import audit
from ..services.mcp_adapter import MCPAdapter
from ..services.notify import notify

router = APIRouter(prefix="/api/teacher", tags=["teacher"])


class DecisionIn(BaseModel):
    decision: str
    conclusion: str = ""
    comment: str = ""


class NoteIn(BaseModel):
    title: str
    category: str = "政策解读"
    summary: str = ""
    content: str = ""
    published: bool = True


@router.get("/overview")
def overview(user: User = Depends(require_teacher), db: Session = Depends(get_db)):
    pending = db.query(ReviewTask).filter(ReviewTask.status == "pending").all()
    today = date.today().isoformat()
    approved_today = [
        r for r in db.query(ReviewTask).filter(ReviewTask.status.in_(["approved", "rejected", "returned"])).all()
        if r.reviewed_at and r.reviewed_at.date().isoformat() == today
    ]
    students = db.query(User).filter(User.role == "student", User.active.is_(True)).all()
    high = [r for r in pending if r.priority == "P0"]
    unread = db.query(Notification).filter(Notification.user_id == user.id, Notification.read.is_(False)).count()
    recent = sorted(pending, key=lambda r: r.id, reverse=True)[:6]
    student_map = {s.id: s for s in students}
    return {
        "stats": {
            "pending": len(pending), "high_priority": len(high),
            "students": len(students), "approved_today": len(approved_today),
            "unread": unread,
            "tasks": db.query(AgentTask).count(),
        },
        "recent": [review_dict(r, student_map.get(r.student_id)) for r in recent],
        "by_type": {t: sum(1 for r in pending if r.type == t) for t in ("eligibility", "risk", "statement")},
    }


@router.get("/reviews")
def reviews(status: str = "pending", type: str = "", user: User = Depends(require_teacher),
            db: Session = Depends(get_db)):
    query = db.query(ReviewTask)
    if status and status != "all":
        query = query.filter(ReviewTask.status == status)
    if type:
        query = query.filter(ReviewTask.type == type)
    items = query.order_by(ReviewTask.priority.asc(), ReviewTask.id.desc()).all()
    students = {u.id: u for u in db.query(User).filter(User.role == "student").all()}
    reviewers = {u.id: u for u in db.query(User).filter(User.role == "teacher").all()}
    return {"items": [review_dict(r, students.get(r.student_id), reviewers.get(r.reviewer_id)) for r in items]}


@router.get("/reviews/{review_id}")
def review_detail(review_id: int, user: User = Depends(require_teacher), db: Session = Depends(get_db)):
    review = db.get(ReviewTask, review_id)
    if not review:
        raise HTTPException(status_code=404, detail="复核任务不存在")
    student = db.get(User, review.student_id)
    profile = db.get(StudentProfile, review.student_id)
    materials = db.query(MaterialItem).filter(MaterialItem.student_id == review.student_id).all()
    apps = db.query(Application).filter(Application.student_id == review.student_id).all()
    tools = (
        db.query(ToolCallLog).filter(ToolCallLog.user_id == review.student_id)
        .order_by(ToolCallLog.id.desc()).limit(10).all()
    )
    return {
        "review": review_dict(review, student),
        "student": {"id": student.id, "name": student.name, "major": student.major,
                    "college": student.college, "class_name": student.class_name,
                    "student_no": student.student_no} if student else {},
        "profile": profile_dict(profile),
        "materials": [material_dict(m) for m in materials],
        "applications": [application_dict(a) for a in apps],
        "tool_logs": [{"tool": t.tool, "ok": t.ok, "summary": t.summary,
                       "duration_ms": t.duration_ms,
                       "created_at": t.created_at.strftime("%Y-%m-%d %H:%M")} for t in tools],
    }


@router.post("/reviews/{review_id}/decision")
def decision(review_id: int, payload: DecisionIn, user: User = Depends(require_roles("teacher")),
             db: Session = Depends(get_db)):
    if payload.decision not in ("approved", "rejected", "returned"):
        raise HTTPException(status_code=400, detail="decision 只能是 approved / rejected / returned")
    review = db.get(ReviewTask, review_id)
    if not review:
        raise HTTPException(status_code=404, detail="复核任务不存在")
    if review.status != "pending":
        raise HTTPException(status_code=400, detail="该任务已处理，不能重复提交")

    review.status = payload.decision
    review.conclusion = payload.conclusion.strip()
    review.comment = payload.comment.strip()
    review.reviewer_id = user.id
    review.reviewed_at = datetime.now()
    if review.task_id:
        task = db.get(AgentTask, review.task_id)
        if task:
            task.status = "reviewed"
    db.commit()

    label = {"approved": "复核通过", "rejected": "复核不通过", "returned": "退回补充"}[payload.decision]
    notify(
        db, review.student_id, f"复核结果：{label}",
        f"{review.title}\n结论：{review.conclusion or '-'}\n意见：{review.comment or '-'}",
        kind="review", link="/app.html#/student/reviews",
    )
    audit.log(db, user, "review_decision", f"review#{review.id}", f"{label} {review.title}")
    return {"review": review_dict(review, db.get(User, review.student_id), user)}


@router.get("/students")
def students(q: str = "", major: str = "", user: User = Depends(require_teacher), db: Session = Depends(get_db)):
    query = db.query(User).filter(User.role == "student")
    if q.strip():
        like = f"%{q.strip()}%"
        query = query.filter(User.name.like(like) | User.student_no.like(like) | User.major.like(like))
    if major.strip():
        query = query.filter(User.major == major.strip())
    items = query.order_by(User.id).all()
    result = []
    for s in items:
        profile = db.get(StudentProfile, s.id)
        materials = db.query(MaterialItem).filter(MaterialItem.student_id == s.id).all()
        pending = db.query(ReviewTask).filter(ReviewTask.student_id == s.id, ReviewTask.status == "pending").count()
        result.append({
            "id": s.id, "name": s.name, "student_no": s.student_no, "major": s.major,
            "class_name": s.class_name, "college": s.college,
            "gpa": profile.gpa if profile else 0,
            "rank": f"{profile.rank_in_major}/{profile.major_total}" if profile and profile.rank_in_major else "-",
            "bonus": profile.bonus_score if profile else 0,
            "materials_ready": sum(1 for m in materials if m.status == "ready"),
            "materials_total": len(materials),
            "pending_reviews": pending,
        })
    return {"items": result, "majors": sorted({u.major for u in db.query(User).filter(User.role == "student").all() if u.major})}


@router.get("/students/{student_id}")
def student_detail(student_id: int, user: User = Depends(require_teacher), db: Session = Depends(get_db)):
    student = db.get(User, student_id)
    if not student or student.role != "student":
        raise HTTPException(status_code=404, detail="学生不存在")
    profile = db.get(StudentProfile, student_id)
    reviews = db.query(ReviewTask).filter(ReviewTask.student_id == student_id).order_by(ReviewTask.id.desc()).all()
    tasks = db.query(AgentTask).filter(AgentTask.user_id == student_id).order_by(AgentTask.id.desc()).limit(10).all()
    sessions = db.query(AgentSession).filter(AgentSession.user_id == student_id).order_by(AgentSession.id.desc()).limit(5).all()
    return {
        "student": {"id": student.id, "name": student.name, "student_no": student.student_no,
                    "major": student.major, "college": student.college, "class_name": student.class_name,
                    "email": student.email, "phone": student.phone},
        "profile": profile_dict(profile),
        "reviews": [review_dict(r, student) for r in reviews],
        "tasks": [task_dict(t, student) for t in tasks],
        "sessions": [{"id": s.id, "title": s.title, "updated_at": s.updated_at.strftime("%Y-%m-%d %H:%M")} for s in sessions],
        "materials": [material_dict(m) for m in db.query(MaterialItem).filter(MaterialItem.student_id == student_id).all()],
        "applications": [application_dict(a) for a in db.query(Application).filter(Application.student_id == student_id).all()],
    }


@router.get("/qa")
def qa(limit: int = 30, user: User = Depends(require_teacher), db: Session = Depends(get_db)):
    tasks = db.query(AgentTask).order_by(AgentTask.id.desc()).limit(limit).all()
    students = {u.id: u for u in db.query(User).filter(User.role == "student").all()}
    logs = db.query(ToolCallLog).order_by(ToolCallLog.id.desc()).limit(40).all()
    return {
        "tasks": [task_dict(t, students.get(t.user_id)) for t in tasks],
        "tool_logs": [{"id": t.id, "tool": t.tool, "ok": t.ok, "summary": t.summary,
                       "duration_ms": t.duration_ms, "user": students.get(t.user_id).name if students.get(t.user_id) else "",
                       "created_at": t.created_at.strftime("%m-%d %H:%M")} for t in logs],
    }


@router.get("/notes")
def list_notes(user: User = Depends(require_teacher), db: Session = Depends(get_db)):
    items = db.query(PolicyNote).order_by(PolicyNote.id.desc()).all()
    authors = {u.id: u for u in db.query(User).all()}
    return {"items": [note_dict(n, authors.get(n.author_id)) for n in items]}


@router.post("/notes")
def create_note(payload: NoteIn, user: User = Depends(require_roles("teacher")), db: Session = Depends(get_db)):
    note = PolicyNote(author_id=user.id, **payload.model_dump())
    db.add(note)
    db.commit()
    audit.log(db, user, "create_note", f"note#{note.id}", note.title)
    return {"note": note_dict(note, user)}


@router.patch("/notes/{note_id}")
def update_note(note_id: int, payload: NoteIn, user: User = Depends(require_roles("teacher")),
                db: Session = Depends(get_db)):
    note = db.get(PolicyNote, note_id)
    if not note:
        raise HTTPException(status_code=404, detail="内容不存在")
    for key, value in payload.model_dump().items():
        setattr(note, key, value)
    note.updated_at = datetime.now()
    db.commit()
    audit.log(db, user, "update_note", f"note#{note.id}", note.title)
    return {"note": note_dict(note, user)}


@router.delete("/notes/{note_id}")
def delete_note(note_id: int, user: User = Depends(require_roles("teacher")), db: Session = Depends(get_db)):
    note = db.get(PolicyNote, note_id)
    if not note:
        raise HTTPException(status_code=404, detail="内容不存在")
    db.delete(note)
    db.commit()
    return {"ok": True}


@router.get("/export")
def export_summary(type: str = "reviews", user: User = Depends(require_teacher), db: Session = Depends(get_db)):
    adapter = MCPAdapter(db)
    if type == "students":
        rows = []
        for s in db.query(User).filter(User.role == "student").all():
            p = db.get(StudentProfile, s.id)
            materials = db.query(MaterialItem).filter(MaterialItem.student_id == s.id).all()
            rows.append([
                s.name, s.student_no, s.major, s.class_name,
                p.gpa if p else 0, p.bonus_score if p else 0,
                f"{p.rank_in_major}/{p.major_total}" if p and p.rank_in_major else "-",
                sum(1 for m in materials if m.status == "ready"), len(materials),
                db.query(ReviewTask).filter(ReviewTask.student_id == s.id, ReviewTask.status == "pending").count(),
            ])
        title = "推免学生资格汇总"
        columns = ["姓名", "学号", "专业", "班级", "绩点", "加分", "排名", "已备材料", "材料总数", "待复核"]
    else:
        rows = []
        students = {u.id: u for u in db.query(User).filter(User.role == "student").all()}
        for r in db.query(ReviewTask).order_by(ReviewTask.id.desc()).all():
            s = students.get(r.student_id)
            rows.append([
                r.id, s.name if s else "", s.student_no if s else "", r.type, r.title, r.priority,
                {"pending": "待复核", "approved": "通过", "rejected": "不通过", "returned": "退回"}.get(r.status, r.status),
                r.conclusion, r.comment,
                r.reviewed_at.strftime("%Y-%m-%d %H:%M") if r.reviewed_at else "",
            ])
        title = "推免复核任务汇总"
        columns = ["编号", "学生", "学号", "类型", "标题", "优先级", "状态", "结论", "意见", "处理时间"]

    result = adapter.call("export_table", {"title": title, "columns": columns, "rows": rows, "fmt": "xlsx"},
                          user=user, db=db)
    if not result["ok"]:
        raise HTTPException(status_code=400, detail=result["error"])
    audit.log(db, user, "export_summary", type, f"{len(rows)} 行")
    return {"file": result["data"]}
