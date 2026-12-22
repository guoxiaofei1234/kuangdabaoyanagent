# -*- coding: utf-8 -*-
"""学生工作台接口。"""
from datetime import date, datetime

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import (
    AgentTask, Application, GeneratedFile, MaterialItem, Notification, ReviewTask,
    StudentProfile, User,
)
from ..security import client_ip, current_user, require_student
from ..serializers import (
    application_dict, file_dict, material_dict, notification_dict, profile_dict, review_dict, task_dict,
)
from ..services import audit
from ..services.materials import ensure_materials
from ..services.mcp_adapter import MCPAdapter
from ..services.rules import missing_profile_fields, profile_to_tool_args
from ..services.notify import notify

router = APIRouter(prefix="/api/student", tags=["student"])


class ProfileIn(BaseModel):
    gpa: float | None = None
    min_course_gpa: float | None = None
    failed_courses: int | None = None
    general_credits: float | None = None
    math_gpa: float | None = None
    dev_rank_percent: float | None = None
    english_type: str | None = None
    english_score: float | None = None
    integrity_ok: bool | None = None
    health_ok: bool | None = None
    has_research_or_award: bool | None = None
    bonus_score: float | None = None
    rank_in_major: int | None = None
    major_total: int | None = None
    targets: list[dict] | None = None


class AccountIn(BaseModel):
    name: str | None = None
    major: str | None = None
    college: str | None = None
    class_name: str | None = None
    email: str | None = None
    phone: str | None = None
    student_no: str | None = None


class TranscriptIn(BaseModel):
    text: str


class MaterialIn(BaseModel):
    name: str
    group: str = "通用"
    priority: str = "P1"
    note: str = ""
    status: str = "missing"


class MaterialPatch(BaseModel):
    status: str | None = None
    note: str | None = None


class ApplicationIn(BaseModel):
    school: str
    major: str = ""
    level: str = "985"
    camp_status: str = "未报名"
    pre_status: str = "未报名"
    system_status: str = "未填报"
    material_status: str = "准备中"
    deadline: str = ""
    note: str = ""


def _profile(user: User, db: Session) -> StudentProfile:
    profile = db.get(StudentProfile, user.id)
    if not profile:
        profile = StudentProfile(user_id=user.id)
        db.add(profile)
        db.commit()
    return profile


@router.get("/overview")
def overview(user: User = Depends(require_student), db: Session = Depends(get_db)):
    profile = _profile(user, db)
    materials = ensure_materials(db, user.id)
    apps = db.query(Application).filter(Application.student_id == user.id).all()
    reviews = (
        db.query(ReviewTask).filter(ReviewTask.student_id == user.id)
        .order_by(ReviewTask.id.desc()).limit(5).all()
    )
    files = (
        db.query(GeneratedFile).filter(GeneratedFile.owner_id == user.id)
        .order_by(GeneratedFile.id.desc()).limit(5).all()
    )
    unread = db.query(Notification).filter(Notification.user_id == user.id, Notification.read.is_(False)).count()
    tasks = (
        db.query(AgentTask).filter(AgentTask.user_id == user.id)
        .order_by(AgentTask.id.desc()).limit(5).all()
    )
    ready = [m for m in materials if m.status == "ready"]
    missing = missing_profile_fields(profile)
    completeness = int(round((1 - len(missing) / 5) * 100)) if missing else 100

    today = date.today()
    deadlines = []
    for a in apps:
        if not a.deadline:
            continue
        try:
            d = datetime.strptime(a.deadline, "%Y-%m-%d").date()
        except ValueError:
            continue
        deadlines.append({"school": a.school, "major": a.major, "deadline": a.deadline,
                          "days_left": (d - today).days, "status": a.material_status})
    deadlines.sort(key=lambda x: x["days_left"])

    return {
        "user": {"name": user.name, "major": user.major, "class_name": user.class_name,
                 "student_no": user.student_no, "college": user.college},
        "profile": profile_dict(profile),
        "completeness": completeness,
        "missing_fields": missing,
        "stats": {
            "materials_ready": len(ready), "materials_total": len(materials),
            "applications": len(apps), "pending_reviews": sum(1 for r in reviews if r.status == "pending"),
            "unread": unread, "files": db.query(GeneratedFile).filter(GeneratedFile.owner_id == user.id).count(),
            "targets": len(profile.targets()),
        },
        "deadlines": deadlines[:5],
        "recent_reviews": [review_dict(r, user) for r in reviews[:3]],
        "recent_files": [file_dict(f) for f in files],
        "recent_tasks": [task_dict(t, user) for t in tasks],
    }


@router.get("/profile")
def get_profile(user: User = Depends(require_student), db: Session = Depends(get_db)):
    return {"user": {"name": user.name, "major": user.major, "college": user.college,
                     "class_name": user.class_name, "student_no": user.student_no,
                     "email": user.email, "phone": user.phone},
            "profile": profile_dict(_profile(user, db))}


@router.put("/profile")
def update_profile(payload: ProfileIn, user: User = Depends(require_student), db: Session = Depends(get_db)):
    import json as _json

    profile = _profile(user, db)
    data = payload.model_dump(exclude_none=True)
    targets = data.pop("targets", None)
    for key, value in data.items():
        setattr(profile, key, value)
    if targets is not None:
        profile.target_schools = _json.dumps(targets, ensure_ascii=False)
    profile.updated_at = datetime.now()
    db.commit()
    audit.log(db, user, "update_profile", f"student#{user.id}", "更新推免档案")
    return {"profile": profile_dict(profile)}


@router.put("/account")
def update_account(payload: AccountIn, user: User = Depends(require_student), db: Session = Depends(get_db)):
    for key, value in payload.model_dump(exclude_none=True).items():
        setattr(user, key, value)
    db.commit()
    return {"ok": True}


@router.post("/transcript")
def parse_transcript(payload: TranscriptIn, user: User = Depends(require_student), db: Session = Depends(get_db)):
    result = MCPAdapter(db).call("parse_transcript", {"text": payload.text}, user=user, db=db)
    if not result["ok"]:
        raise HTTPException(status_code=400, detail=result["error"])
    data = result["data"] or {}
    summary = data.get("summary_for_check_eligibility") or {}
    profile = _profile(user, db)
    if summary.get("avg_gpa"):
        profile.gpa = float(summary["avg_gpa"])
        profile.min_course_gpa = float(summary.get("min_course_gpa") or 0)
        profile.failed_courses = int(summary.get("failed_courses") or 0)
        profile.general_credits = float(summary.get("general_credits") or 0)
        if summary.get("math_gpa"):
            profile.math_gpa = float(summary["math_gpa"])
        profile.transcript_text = payload.text[:20000]
        db.commit()
        audit.log(db, user, "parse_transcript", f"student#{user.id}", f"识别 {data.get('course_count')} 门课程")
    return {"result": data, "profile": profile_dict(profile)}


@router.get("/eligibility")
def eligibility(user: User = Depends(require_student), db: Session = Depends(get_db)):
    profile = _profile(user, db)
    if not profile.gpa:
        raise HTTPException(status_code=400, detail="请先补全档案中的绩点信息")
    result = MCPAdapter(db).call("check_eligibility", profile_to_tool_args(profile), user=user, db=db)
    if not result["ok"]:
        raise HTTPException(status_code=400, detail=result["error"])
    return {"result": result["data"], "profile": profile_dict(profile)}


@router.get("/materials")
def list_materials(user: User = Depends(require_student), db: Session = Depends(get_db)):
    items = ensure_materials(db, user.id)
    return {"items": [material_dict(m) for m in items]}


@router.post("/materials")
def add_material(payload: MaterialIn, user: User = Depends(require_student), db: Session = Depends(get_db)):
    item = MaterialItem(student_id=user.id, **payload.model_dump())
    db.add(item)
    db.commit()
    return {"item": material_dict(item)}


@router.patch("/materials/{item_id}")
def patch_material(item_id: int, payload: MaterialPatch, user: User = Depends(require_student),
                   db: Session = Depends(get_db)):
    item = db.get(MaterialItem, item_id)
    if not item or item.student_id != user.id:
        raise HTTPException(status_code=404, detail="材料不存在")
    for key, value in payload.model_dump(exclude_none=True).items():
        setattr(item, key, value)
    item.updated_at = datetime.now()
    db.commit()
    return {"item": material_dict(item)}


@router.delete("/materials/{item_id}")
def delete_material(item_id: int, user: User = Depends(require_student), db: Session = Depends(get_db)):
    item = db.get(MaterialItem, item_id)
    if not item or item.student_id != user.id:
        raise HTTPException(status_code=404, detail="材料不存在")
    db.delete(item)
    db.commit()
    return {"ok": True}


@router.get("/applications")
def list_applications(user: User = Depends(require_student), db: Session = Depends(get_db)):
    items = db.query(Application).filter(Application.student_id == user.id).order_by(Application.id.desc()).all()
    return {"items": [application_dict(a) for a in items]}


@router.post("/applications")
def add_application(payload: ApplicationIn, user: User = Depends(require_student), db: Session = Depends(get_db)):
    item = Application(student_id=user.id, **payload.model_dump())
    db.add(item)
    db.commit()
    return {"item": application_dict(item)}


@router.patch("/applications/{app_id}")
def patch_application(app_id: int, payload: ApplicationIn, user: User = Depends(require_student),
                      db: Session = Depends(get_db)):
    item = db.get(Application, app_id)
    if not item or item.student_id != user.id:
        raise HTTPException(status_code=404, detail="申请记录不存在")
    for key, value in payload.model_dump().items():
        setattr(item, key, value)
    item.updated_at = datetime.now()
    db.commit()
    return {"item": application_dict(item)}


@router.delete("/applications/{app_id}")
def delete_application(app_id: int, user: User = Depends(require_student), db: Session = Depends(get_db)):
    item = db.get(Application, app_id)
    if not item or item.student_id != user.id:
        raise HTTPException(status_code=404, detail="申请记录不存在")
    db.delete(item)
    db.commit()
    return {"ok": True}


@router.get("/reviews")
def my_reviews(user: User = Depends(require_student), db: Session = Depends(get_db)):
    items = db.query(ReviewTask).filter(ReviewTask.student_id == user.id).order_by(ReviewTask.id.desc()).all()
    reviewers = {u.id: u for u in db.query(User).filter(User.role == "teacher").all()}
    return {"items": [review_dict(r, user, reviewers.get(r.reviewer_id)) for r in items]}


@router.post("/reviews/{review_id}/ack")
def ack_review(review_id: int, user: User = Depends(require_student), db: Session = Depends(get_db)):
    review = db.get(ReviewTask, review_id)
    if not review or review.student_id != user.id:
        raise HTTPException(status_code=404, detail="复核记录不存在")
    review.ack_at = datetime.now()
    db.commit()
    return {"ok": True}


@router.get("/notifications")
def notifications(user: User = Depends(current_user), db: Session = Depends(get_db)):
    items = db.query(Notification).filter(Notification.user_id == user.id).order_by(Notification.id.desc()).limit(50).all()
    return {"items": [notification_dict(n) for n in items],
            "unread": sum(1 for n in items if not n.read)}


@router.post("/notifications/read-all")
def read_all(user: User = Depends(current_user), db: Session = Depends(get_db)):
    db.query(Notification).filter(Notification.user_id == user.id, Notification.read.is_(False)).update({"read": True})
    db.commit()
    return {"ok": True}


@router.post("/notifications/{note_id}/read")
def read_one(note_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    item = db.get(Notification, note_id)
    if not item or item.user_id != user.id:
        raise HTTPException(status_code=404, detail="通知不存在")
    item.read = True
    db.commit()
    return {"ok": True}


@router.get("/files")
def my_files(user: User = Depends(current_user), db: Session = Depends(get_db)):
    items = db.query(GeneratedFile).filter(GeneratedFile.owner_id == user.id).order_by(GeneratedFile.id.desc()).all()
    return {"items": [file_dict(f) for f in items]}


@router.get("/tasks")
def my_tasks(user: User = Depends(require_student), db: Session = Depends(get_db)):
    items = db.query(AgentTask).filter(AgentTask.user_id == user.id).order_by(AgentTask.id.desc()).limit(50).all()
    return {"items": [task_dict(t, user) for t in items]}
