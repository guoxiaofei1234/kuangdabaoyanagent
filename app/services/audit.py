# -*- coding: utf-8 -*-
"""审计日志：所有关键动作（登录、Agent 调用、复核、配置变更）统一落库。"""
from sqlalchemy.orm import Session

from ..models import AuditLog, User


def log(db: Session, user: User | None, action: str, target: str = "", detail: str = "", ip: str = "") -> None:
    db.add(AuditLog(
        user_id=user.id if user else None,
        username=user.username if user else "anonymous",
        action=action,
        target=target[:120],
        detail=detail[:2000],
        ip=ip,
    ))
    db.commit()
