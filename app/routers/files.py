# -*- coding: utf-8 -*-
"""文件下载：学生只能下载自己的文件，老师与管理员可查看全部。"""
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import GeneratedFile, User
from ..security import current_user

router = APIRouter(prefix="/api/files", tags=["files"])


@router.get("/{file_id}")
def download(file_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    record = db.get(GeneratedFile, file_id)
    if not record:
        raise HTTPException(status_code=404, detail="文件不存在或已过期")
    if user.role == "student" and record.owner_id != user.id:
        raise HTTPException(status_code=403, detail="无权下载该文件")
    path = Path(record.path)
    if not path.exists():
        raise HTTPException(status_code=404, detail="文件已被清理，请重新生成")
    return FileResponse(str(path), filename=record.filename, media_type=record.content_type)
