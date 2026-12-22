# -*- coding: utf-8 -*-
"""Agent 编排接口：会话、消息、快捷动作、工具目录。"""
import json

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import AgentMessage, AgentSession, User
from ..security import client_ip, current_user, require_student
from ..serializers import task_dict
from ..services import audit
from ..services.agent_orchestrator import handle_message, run_action
from ..services.mcp_adapter import MCPAdapter, tool_catalog
from ..services import llm

router = APIRouter(prefix="/api/agent", tags=["agent"])


class SessionIn(BaseModel):
    title: str = "新的对话"


class MessageIn(BaseModel):
    content: str


class ActionIn(BaseModel):
    action: str
    params: dict = {}


def _own_session(session_id: int, user: User, db: Session) -> AgentSession:
    session = db.get(AgentSession, session_id)
    if not session or session.user_id != user.id:
        raise HTTPException(status_code=404, detail="会话不存在")
    return session


@router.get("/tools")
def tools(db: Session = Depends(get_db)):
    return {"items": tool_catalog(), "health": MCPAdapter(db).health(), "llm": llm.status()}


@router.get("/sessions")
def sessions(user: User = Depends(require_student), db: Session = Depends(get_db)):
    items = db.query(AgentSession).filter(AgentSession.user_id == user.id).order_by(AgentSession.id.desc()).all()
    return {"items": [{"id": s.id, "title": s.title, "updated_at": s.updated_at.strftime("%Y-%m-%d %H:%M")} for s in items]}


@router.post("/sessions")
def create_session(payload: SessionIn, user: User = Depends(require_student), db: Session = Depends(get_db)):
    session = AgentSession(user_id=user.id, title=payload.title.strip() or "新的对话")
    db.add(session)
    db.commit()
    return {"session": {"id": session.id, "title": session.title}}


@router.delete("/sessions/{session_id}")
def delete_session(session_id: int, user: User = Depends(require_student), db: Session = Depends(get_db)):
    session = _own_session(session_id, user, db)
    db.delete(session)
    db.commit()
    return {"ok": True}


@router.get("/sessions/{session_id}")
def session_detail(session_id: int, user: User = Depends(require_student), db: Session = Depends(get_db)):
    session = _own_session(session_id, user, db)
    messages = (
        db.query(AgentMessage).filter(AgentMessage.session_id == session.id)
        .order_by(AgentMessage.id.asc()).all()
    )
    return {
        "session": {"id": session.id, "title": session.title},
        "messages": [{
            "id": m.id, "role": m.role, "content": m.content, "intent": m.intent,
            "tool_calls": json.loads(m.tool_calls or "[]"),
            "attachments": json.loads(m.attachments or "[]"),
            "created_at": m.created_at.strftime("%H:%M"),
        } for m in messages],
    }


@router.post("/sessions/{session_id}/messages")
def send_message(session_id: int, payload: MessageIn, user: User = Depends(require_student),
                 db: Session = Depends(get_db)):
    session = _own_session(session_id, user, db)
    content = payload.content.strip()
    if not content:
        raise HTTPException(status_code=400, detail="消息不能为空")
    db.add(AgentMessage(session_id=session.id, role="user", content=content))
    if session.title in ("新的对话", "", None):
        session.title = content[:20]
    db.commit()

    result = handle_message(db, user, session, content)
    audit.log(db, user, "agent_message", f"session#{session.id}", f"意图 {result.get('intent')}")
    return result


@router.post("/sessions/{session_id}/actions")
def trigger_action(session_id: int, payload: ActionIn, user: User = Depends(require_student),
                   db: Session = Depends(get_db)):
    session = _own_session(session_id, user, db)
    db.add(AgentMessage(session_id=session.id, role="user", content=f"[快捷动作] {payload.action}"))
    db.commit()
    try:
        result = run_action(db, user, payload.action, payload.params, session)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    audit.log(db, user, "agent_action", payload.action, f"session#{session.id}")
    return result


@router.post("/chat")
def chat(payload: MessageIn, user: User = Depends(require_student), db: Session = Depends(get_db)):
    """一次性对话：自动创建会话，方便前端快速提问。"""
    content = payload.content.strip()
    if not content:
        raise HTTPException(status_code=400, detail="消息不能为空")
    session = db.query(AgentSession).filter(AgentSession.user_id == user.id).order_by(AgentSession.id.desc()).first()
    if not session:
        session = AgentSession(user_id=user.id, title=content[:20])
        db.add(session)
        db.commit()
    db.add(AgentMessage(session_id=session.id, role="user", content=content))
    db.commit()
    result = handle_message(db, user, session, content)
    result["session_id"] = session.id
    return result


@router.get("/tasks")
def my_tasks(user: User = Depends(require_student), db: Session = Depends(get_db)):
    from ..models import AgentTask
    items = db.query(AgentTask).filter(AgentTask.user_id == user.id).order_by(AgentTask.id.desc()).limit(50).all()
    return {"items": [task_dict(t, user) for t in items]}
