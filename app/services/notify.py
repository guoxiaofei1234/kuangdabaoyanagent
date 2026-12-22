# -*- coding: utf-8 -*-
"""站内通知。"""
from sqlalchemy.orm import Session

from ..models import Notification, User


def notify(db: Session, user_id: int, title: str, body: str = "", kind: str = "system", link: str = "") -> Notification:
    item = Notification(user_id=user_id, title=title, body=body, kind=kind, link=link)
    db.add(item)
    db.commit()
    return item


def notify_teachers(db: Session, title: str, body: str = "", kind: str = "review", link: str = "") -> int:
    teachers = db.query(User).filter(User.role == "teacher", User.active.is_(True)).all()
    for t in teachers:
        db.add(Notification(user_id=t.id, title=title, body=body, kind=kind, link=link))
    db.commit()
    return len(teachers)
