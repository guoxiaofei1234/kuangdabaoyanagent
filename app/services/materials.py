# -*- coding: utf-8 -*-
"""材料清单初始化：与 MCP 服务使用同一份 CHECKLIST 数据源。"""
import sys

from sqlalchemy.orm import Session

from ..config import MCP_DIR
from ..models import MaterialItem


def default_materials() -> list[dict]:
    if str(MCP_DIR) not in sys.path:
        sys.path.insert(0, str(MCP_DIR))
    from data import CHECKLIST  # noqa: WPS433

    return CHECKLIST


def ensure_materials(db: Session, student_id: int) -> list[MaterialItem]:
    items = db.query(MaterialItem).filter(MaterialItem.student_id == student_id).all()
    if items:
        return items
    for row in default_materials():
        db.add(MaterialItem(
            student_id=student_id, name=row["name"], group=row["group"],
            priority=row["priority"], status="missing", note=row["note"],
        ))
    db.commit()
    return db.query(MaterialItem).filter(MaterialItem.student_id == student_id).all()
