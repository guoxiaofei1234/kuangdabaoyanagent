# -*- coding: utf-8 -*-
"""系统管理后台接口：用户角色、政策库版本、规则参数、模板、MCP/模型配置、审计、备份。"""
import json
import os
import platform
import shutil
import sys
import time
import zipfile
from datetime import datetime
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel
from sqlalchemy import func
from sqlalchemy.orm import Session

from ..config import APP_VERSION, BACKUP_DIR, DATABASE_URL, FILES_DIR, MCP_GEN_DIR, MCP_MODE, MCP_URL
from ..db import get_db
from ..models import (
    AgentTask, AuditLog, GeneratedFile, PolicyClause, PolicyDoc, ReviewTask, RuleConfig,
    Setting, StudentProfile, ToolCallLog, User,
)
from ..security import client_ip, current_user, hash_password, require_admin
from ..serializers import policy_dict, user_dict
from ..services import audit, llm
from ..services.mcp_adapter import MCPAdapter, tool_catalog
from ..services.rules import DEFAULT_RULES

router = APIRouter(prefix="/api/admin", tags=["admin"])
START_TIME = time.time()

DEFAULT_TEMPLATES = [
    {"key": "eligibility", "name": "推免资格自评表", "type": "Excel", "tool": "generate_eligibility_report", "enabled": True},
    {"key": "material", "name": "推免材料准备清单", "type": "Excel", "tool": "generate_material_checklist_file", "enabled": True},
    {"key": "interview", "name": "推免面试题练习表", "type": "Excel", "tool": "generate_interview_sheet", "enabled": True},
    {"key": "tracker", "name": "推免院校申请追踪表", "type": "Excel", "tool": "generate_application_tracker", "enabled": True},
    {"key": "statement", "name": "推免个人陈述初稿", "type": "Word", "tool": "generate_personal_statement_docx", "enabled": True},
    {"key": "docx", "name": "通用文本导出 Word", "type": "Word", "tool": "export_docx", "enabled": True},
]


class UserIn(BaseModel):
    username: str
    password: str
    name: str
    role: str = "student"
    student_no: str = ""
    college: str = "安全工程学院"
    major: str = ""
    class_name: str = ""
    email: str = ""
    phone: str = ""


class UserPatch(BaseModel):
    name: str | None = None
    role: str | None = None
    active: bool | None = None
    major: str | None = None
    college: str | None = None
    class_name: str | None = None
    email: str | None = None
    phone: str | None = None


class ResetIn(BaseModel):
    password: str


class ClauseIn(BaseModel):
    clause_id: str = ""
    title: str = ""
    text: str = ""
    tags: list[str] = []


class PolicyIn(BaseModel):
    title: str
    doc_no: str = ""
    version: str = "v1.0"
    status: str = "published"
    effective_date: str = ""
    summary: str = ""
    content: str = ""
    clauses: list[ClauseIn] = []


class RulesIn(BaseModel):
    values: dict[str, str]


class MCPIn(BaseModel):
    mode: str = "local"
    url: str = "http://127.0.0.1:8000/mcp"


class ToolTestIn(BaseModel):
    tool: str
    args: dict = {}


class TemplatesIn(BaseModel):
    items: list[dict]


def _get_setting(db: Session, key: str, default: str = "") -> str:
    row = db.get(Setting, key)
    return row.value if row and row.value else default


def _set_setting(db: Session, key: str, value: str) -> None:
    row = db.get(Setting, key)
    if row:
        row.value = value
        row.updated_at = datetime.now()
    else:
        db.add(Setting(key=key, value=value))
    db.commit()


@router.get("/overview")
def overview(user: User = Depends(require_admin), db: Session = Depends(get_db)):
    roles = dict(db.query(User.role, func.count(User.id)).group_by(User.role).all())
    recent_audit = db.query(AuditLog).order_by(AuditLog.id.desc()).limit(8).all()
    tool_total = db.query(ToolCallLog).count()
    tool_ok = db.query(ToolCallLog).filter(ToolCallLog.ok.is_(True)).count()
    avg_ms = db.query(func.avg(ToolCallLog.duration_ms)).scalar() or 0
    return {
        "stats": {
            "users": db.query(User).count(), "students": roles.get("student", 0),
            "teachers": roles.get("teacher", 0), "admins": roles.get("admin", 0),
            "policies": db.query(PolicyDoc).count(), "reviews_pending": db.query(ReviewTask).filter(ReviewTask.status == "pending").count(),
            "tasks": db.query(AgentTask).count(), "files": db.query(GeneratedFile).count(),
            "tool_calls": tool_total, "tool_success_rate": round(tool_ok / tool_total * 100, 1) if tool_total else 100,
            "tool_avg_ms": int(avg_ms),
        },
        "health": MCPAdapter(db).health(),
        "llm": llm.status(),
        "recent_audit": [{"id": a.id, "username": a.username, "action": a.action, "target": a.target,
                          "detail": a.detail, "created_at": a.created_at.strftime("%m-%d %H:%M")} for a in recent_audit],
    }


@router.get("/users")
def users(q: str = "", role: str = "", user: User = Depends(require_admin), db: Session = Depends(get_db)):
    query = db.query(User)
    if q.strip():
        like = f"%{q.strip()}%"
        query = query.filter(User.name.like(like) | User.username.like(like) | User.student_no.like(like))
    if role:
        query = query.filter(User.role == role)
    items = query.order_by(User.id).all()
    return {"items": [user_dict(u) for u in items]}


@router.post("/users")
def create_user(payload: UserIn, user: User = Depends(require_admin), db: Session = Depends(get_db)):
    if payload.role not in ("student", "teacher", "admin"):
        raise HTTPException(status_code=400, detail="角色不合法")
    if db.query(User).filter(User.username == payload.username.strip()).first():
        raise HTTPException(status_code=400, detail="用户名已存在")
    item = User(
        username=payload.username.strip(), password_hash=hash_password(payload.password),
        name=payload.name.strip(), role=payload.role, student_no=payload.student_no,
        college=payload.college, major=payload.major, class_name=payload.class_name,
        email=payload.email, phone=payload.phone,
    )
    db.add(item)
    db.flush()
    if payload.role == "student":
        db.add(StudentProfile(user_id=item.id))
    db.commit()
    audit.log(db, user, "create_user", f"user#{item.id}", f"{item.username} ({item.role})")
    return {"user": user_dict(item)}


@router.patch("/users/{user_id}")
def patch_user(user_id: int, payload: UserPatch, user: User = Depends(require_admin), db: Session = Depends(get_db)):
    item = db.get(User, user_id)
    if not item:
        raise HTTPException(status_code=404, detail="用户不存在")
    data = payload.model_dump(exclude_none=True)
    if "role" in data and data["role"] not in ("student", "teacher", "admin"):
        raise HTTPException(status_code=400, detail="角色不合法")
    for key, value in data.items():
        setattr(item, key, value)
    db.commit()
    audit.log(db, user, "update_user", f"user#{item.id}", json.dumps(data, ensure_ascii=False))
    return {"user": user_dict(item)}


@router.post("/users/{user_id}/reset-password")
def reset_password(user_id: int, payload: ResetIn, user: User = Depends(require_admin), db: Session = Depends(get_db)):
    item = db.get(User, user_id)
    if not item:
        raise HTTPException(status_code=404, detail="用户不存在")
    item.password_hash = hash_password(payload.password)
    db.commit()
    audit.log(db, user, "reset_password", f"user#{item.id}", item.username)
    return {"ok": True}


@router.get("/policies")
def policies(user: User = Depends(require_admin), db: Session = Depends(get_db)):
    items = db.query(PolicyDoc).order_by(PolicyDoc.id.desc()).all()
    return {"items": [policy_dict(d) for d in items]}


@router.get("/policies/{doc_id}")
def policy_detail(doc_id: int, user: User = Depends(require_admin), db: Session = Depends(get_db)):
    doc = db.get(PolicyDoc, doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="政策不存在")
    return policy_dict(doc, with_clauses=True)


@router.post("/policies")
def create_policy(payload: PolicyIn, user: User = Depends(require_admin), db: Session = Depends(get_db)):
    doc = PolicyDoc(
        title=payload.title, doc_no=payload.doc_no, version=payload.version, status=payload.status,
        effective_date=payload.effective_date, summary=payload.summary, content=payload.content,
        created_by=user.id,
    )
    db.add(doc)
    db.flush()
    for c in payload.clauses:
        db.add(PolicyClause(doc_id=doc.id, clause_id=c.clause_id, title=c.title,
                            text=c.text, tags=json.dumps(c.tags, ensure_ascii=False)))
    db.commit()
    audit.log(db, user, "create_policy", f"policy#{doc.id}", doc.title)
    return {"policy": policy_dict(doc, with_clauses=True)}


@router.put("/policies/{doc_id}")
def update_policy(doc_id: int, payload: PolicyIn, user: User = Depends(require_admin), db: Session = Depends(get_db)):
    doc = db.get(PolicyDoc, doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="政策不存在")
    for key, value in payload.model_dump(exclude={"clauses"}).items():
        setattr(doc, key, value)
    db.query(PolicyClause).filter(PolicyClause.doc_id == doc.id).delete()
    for c in payload.clauses:
        db.add(PolicyClause(doc_id=doc.id, clause_id=c.clause_id, title=c.title,
                            text=c.text, tags=json.dumps(c.tags, ensure_ascii=False)))
    doc.updated_at = datetime.now()
    db.commit()
    audit.log(db, user, "update_policy", f"policy#{doc.id}", doc.title)
    return {"policy": policy_dict(doc, with_clauses=True)}


@router.post("/policies/{doc_id}/publish")
def publish_policy(doc_id: int, user: User = Depends(require_admin), db: Session = Depends(get_db)):
    doc = db.get(PolicyDoc, doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="政策不存在")
    doc.status = "published"
    db.commit()
    audit.log(db, user, "publish_policy", f"policy#{doc.id}", doc.title)
    return {"policy": policy_dict(doc)}


@router.post("/policies/{doc_id}/new-version")
def new_version(doc_id: int, version: str = "", user: User = Depends(require_admin), db: Session = Depends(get_db)):
    doc = db.get(PolicyDoc, doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="政策不存在")
    clone = PolicyDoc(
        title=doc.title, doc_no=doc.doc_no, version=version or f"{doc.version}-draft",
        status="draft", effective_date=doc.effective_date, summary=doc.summary,
        content=doc.content, created_by=user.id,
    )
    db.add(clone)
    db.flush()
    for c in doc.clauses:
        db.add(PolicyClause(doc_id=clone.id, clause_id=c.clause_id, title=c.title, text=c.text, tags=c.tags))
    db.commit()
    audit.log(db, user, "new_policy_version", f"policy#{clone.id}", f"来源 {doc.id}")
    return {"policy": policy_dict(clone, with_clauses=True)}


@router.get("/rules")
def rules(user: User = Depends(require_admin), db: Session = Depends(get_db)):
    stored = {r.key: r for r in db.query(RuleConfig).all()}
    items = []
    for key, (value, label, group) in DEFAULT_RULES.items():
        row = stored.get(key)
        items.append({
            "key": key, "value": row.value if row else value, "label": row.label if row else label,
            "group": row.group if row else group,
            "updated_at": row.updated_at.strftime("%Y-%m-%d %H:%M") if row else "",
        })
    return {"items": items}


@router.put("/rules")
def update_rules(payload: RulesIn, user: User = Depends(require_admin), db: Session = Depends(get_db)):
    for key, value in payload.values.items():
        if key not in DEFAULT_RULES:
            continue
        row = db.get(RuleConfig, key)
        if row:
            row.value = str(value)
            row.updated_by = user.username
            row.updated_at = datetime.now()
        else:
            label, group = DEFAULT_RULES[key][1], DEFAULT_RULES[key][2]
            db.add(RuleConfig(key=key, value=str(value), label=label, group=group, updated_by=user.username))
    db.commit()
    audit.log(db, user, "update_rules", "rule_config", json.dumps(payload.values, ensure_ascii=False))
    return {"ok": True}


@router.get("/templates")
def templates(user: User = Depends(require_admin), db: Session = Depends(get_db)):
    raw = _get_setting(db, "templates")
    items = json.loads(raw) if raw else DEFAULT_TEMPLATES
    return {"items": items}


@router.put("/templates")
def update_templates(payload: TemplatesIn, user: User = Depends(require_admin), db: Session = Depends(get_db)):
    _set_setting(db, "templates", json.dumps(payload.items, ensure_ascii=False))
    audit.log(db, user, "update_templates", "templates", f"{len(payload.items)} 项")
    return {"ok": True}


@router.get("/mcp")
def mcp_config(user: User = Depends(require_admin), db: Session = Depends(get_db)):
    adapter = MCPAdapter(db)
    return {
        "mode": _get_setting(db, "mcp_mode", MCP_MODE),
        "url": _get_setting(db, "mcp_url", MCP_URL),
        "health": adapter.health(),
        "tools": tool_catalog(),
        "llm": llm.status(),
        "gen_dir": str(MCP_GEN_DIR),
        "default_mode": MCP_MODE,
        "default_url": MCP_URL,
    }


@router.put("/mcp")
def save_mcp_config(payload: MCPIn, user: User = Depends(require_admin), db: Session = Depends(get_db)):
    if payload.mode not in ("local", "http"):
        raise HTTPException(status_code=400, detail="mode 只能是 local 或 http")
    _set_setting(db, "mcp_mode", payload.mode)
    _set_setting(db, "mcp_url", payload.url.strip())
    audit.log(db, user, "update_mcp", "mcp_config", f"{payload.mode} {payload.url}")
    return {"ok": True, "health": MCPAdapter(db).health()}


@router.post("/mcp/test")
def test_mcp(payload: ToolTestIn, user: User = Depends(require_admin), db: Session = Depends(get_db)):
    adapter = MCPAdapter(db)
    result = adapter.call(payload.tool, payload.args, user=user, db=db)
    audit.log(db, user, "test_mcp_tool", payload.tool, "成功" if result["ok"] else result["error"][:200])
    return result


@router.get("/audit")
def audit_logs(limit: int = 100, action: str = "", q: str = "", user: User = Depends(require_admin),
               db: Session = Depends(get_db)):
    query = db.query(AuditLog)
    if action:
        query = query.filter(AuditLog.action == action)
    if q.strip():
        like = f"%{q.strip()}%"
        query = query.filter(AuditLog.username.like(like) | AuditLog.target.like(like) | AuditLog.detail.like(like))
    items = query.order_by(AuditLog.id.desc()).limit(min(limit, 500)).all()
    actions = [row[0] for row in db.query(AuditLog.action).distinct().all()]
    return {
        "items": [{"id": a.id, "username": a.username, "action": a.action, "target": a.target,
                   "detail": a.detail, "ip": a.ip, "created_at": a.created_at.strftime("%Y-%m-%d %H:%M:%S")}
                  for a in items],
        "actions": sorted(actions),
    }


@router.get("/system")
def system_status(user: User = Depends(require_admin), db: Session = Depends(get_db)):
    logs = db.query(ToolCallLog).all()
    by_tool: dict[str, dict] = {}
    for row in logs:
        item = by_tool.setdefault(row.tool, {"count": 0, "ok": 0, "ms": 0})
        item["count"] += 1
        item["ok"] += 1 if row.ok else 0
        item["ms"] += row.duration_ms
    return {
        "app": {"name": "矿大升学指导与推免服务平台", "version": APP_VERSION,
                "python": sys.version.split()[0], "platform": platform.platform(),
                "uptime_seconds": int(time.time() - START_TIME)},
        "database": {"url": DATABASE_URL.split("@")[-1], "users": db.query(User).count(),
                     "tasks": db.query(AgentTask).count()},
        "mcp": MCPAdapter(db).health(),
        "llm": llm.status(),
        "tools": [{"tool": k, "count": v["count"], "success_rate": round(v["ok"] / v["count"] * 100, 1),
                   "avg_ms": int(v["ms"] / v["count"])} for k, v in sorted(by_tool.items())],
    }


@router.post("/backup")
def backup(user: User = Depends(require_admin), db: Session = Depends(get_db)):
    name = f"backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.zip"
    target = BACKUP_DIR / name
    db_file = Path(DATABASE_URL.replace("sqlite:///", "")) if DATABASE_URL.startswith("sqlite") else None
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as zf:
        if db_file and db_file.exists():
            zf.write(db_file, arcname="platform.db")
        files_dir = FILES_DIR
        if files_dir.exists():
            for f in files_dir.glob("*"):
                zf.write(f, arcname=f"files/{f.name}")
    audit.log(db, user, "backup", name, f"{target.stat().st_size} bytes")
    return {"name": name, "size": target.stat().st_size, "download_url": f"/api/admin/backups/{name}"}


@router.get("/backups")
def list_backups(user: User = Depends(require_admin)):
    items = sorted(BACKUP_DIR.glob("*.zip"), key=lambda p: p.stat().st_mtime, reverse=True)
    return {"items": [{"name": p.name, "size": p.stat().st_size,
                       "created_at": datetime.fromtimestamp(p.stat().st_mtime).strftime("%Y-%m-%d %H:%M"),
                       "download_url": f"/api/admin/backups/{p.name}"} for p in items]}


@router.get("/backups/{name}")
def download_backup(name: str, user: User = Depends(require_admin)):
    path = BACKUP_DIR / name
    if not path.exists() or path.suffix != ".zip":
        raise HTTPException(status_code=404, detail="备份不存在")
    return FileResponse(str(path), filename=name, media_type="application/zip")
