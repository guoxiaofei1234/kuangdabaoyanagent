# -*- coding: utf-8 -*-
"""公共门户：访客可见的政策公告、升学指南、院校信息、公开问答。"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import Announcement, PolicyDoc, PolicyNote, SchoolInfo, User
from ..serializers import announcement_dict, note_dict, policy_dict
from ..services.mcp_adapter import tool_catalog

router = APIRouter(prefix="/api/portal", tags=["portal"])

FAQS = [
    {
        "q": "推免看的是平均绩点还是综合排名？",
        "a": "基本条件先卡平均学分绩点（必修课 ≥ 3.00、单门 ≥ 1.00），符合后再按学院综合成绩计算办法排序。"
             "平台资格自评负责前者，排名测算负责后者，两者都给出政策依据。",
    },
    {
        "q": "成绩单上有挂科还能保研吗？",
        "a": "办法规定首次考核不及格课程不超过 2 门。平台解析成绩单后会统计门数，若超过会直接标红并转老师复核。",
    },
    {
        "q": "平台算出来的结论可以直接当成最终结果吗？",
        "a": "不能。平台所有判定都是初筛：资格结论、风险等级、个人陈述定稿都会生成复核任务，由政策老师人工确认后才生效。",
    },
    {
        "q": "Agent 会不会自己编造政策条款？",
        "a": "不会。数字判定、条款检索、文件生成全部由 MCP 工具执行，Agent 只负责理解问题、串联工具、解释结果。",
    },
    {
        "q": "生成的 Excel / Word 在哪里下载？",
        "a": "生成后可在对话中直接点下载，也会归档到「文件中心」，48 小时内有效。",
    },
]


@router.get("/overview")
def overview(db: Session = Depends(get_db)):
    announcements = (
        db.query(Announcement).filter(Announcement.published.is_(True))
        .order_by(Announcement.pinned.desc(), Announcement.id.desc()).limit(6).all()
    )
    guides = (
        db.query(PolicyNote).filter(PolicyNote.published.is_(True), PolicyNote.category == "升学指南")
        .order_by(PolicyNote.id.desc()).limit(4).all()
    )
    notes = (
        db.query(PolicyNote).filter(PolicyNote.published.is_(True), PolicyNote.category == "政策解读")
        .order_by(PolicyNote.id.desc()).limit(4).all()
    )
    schools = db.query(SchoolInfo).order_by(SchoolInfo.id).limit(8).all()
    stats = {
        "clauses": sum(len(d.clauses) for d in db.query(PolicyDoc).filter(PolicyDoc.status == "published").all()),
        "tools": len(tool_catalog()),
        "students": db.query(User).filter(User.role == "student", User.active.is_(True)).count(),
        "notes": db.query(PolicyNote).filter(PolicyNote.published.is_(True)).count(),
    }
    return {
        "announcements": [announcement_dict(a) for a in announcements],
        "guides": [note_dict(n) for n in guides],
        "notes": [note_dict(n) for n in notes],
        "schools": [
            {"id": s.id, "name": s.name, "level": s.level, "major": s.major,
             "deadline": s.deadline, "note": s.note}
            for s in schools
        ],
        "faqs": FAQS,
        "stats": stats,
    }


@router.get("/policies")
def policies(q: str = "", db: Session = Depends(get_db)):
    query = db.query(PolicyDoc).filter(PolicyDoc.status == "published")
    if q.strip():
        like = f"%{q.strip()}%"
        query = query.filter(PolicyDoc.title.like(like) | PolicyDoc.content.like(like))
    docs = query.order_by(PolicyDoc.id.desc()).all()
    return {"items": [policy_dict(d) for d in docs]}


@router.get("/policies/{doc_id}")
def policy_detail(doc_id: int, db: Session = Depends(get_db)):
    doc = db.get(PolicyDoc, doc_id)
    if not doc or doc.status != "published":
        raise HTTPException(status_code=404, detail="政策文件不存在或未发布")
    return policy_dict(doc, with_clauses=True)


@router.get("/notes")
def notes(category: str = "", db: Session = Depends(get_db)):
    query = db.query(PolicyNote).filter(PolicyNote.published.is_(True))
    if category:
        query = query.filter(PolicyNote.category == category)
    items = query.order_by(PolicyNote.id.desc()).all()
    return {"items": [note_dict(n) for n in items]}


@router.get("/notes/{note_id}")
def note_detail(note_id: int, db: Session = Depends(get_db)):
    note = db.get(PolicyNote, note_id)
    if not note or not note.published:
        raise HTTPException(status_code=404, detail="内容不存在")
    note.views += 1
    db.commit()
    return note_dict(note)


@router.get("/schools")
def schools(db: Session = Depends(get_db)):
    items = db.query(SchoolInfo).order_by(SchoolInfo.id).all()
    return {"items": [
        {"id": s.id, "name": s.name, "level": s.level, "major": s.major,
         "deadline": s.deadline, "note": s.note} for s in items
    ]}


@router.get("/announcements")
def announcements(db: Session = Depends(get_db)):
    items = (
        db.query(Announcement).filter(Announcement.published.is_(True))
        .order_by(Announcement.pinned.desc(), Announcement.id.desc()).all()
    )
    return {"items": [announcement_dict(a) for a in items]}
