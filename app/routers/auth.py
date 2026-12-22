# -*- coding: utf-8 -*-
"""认证：登录、注册、当前用户、改密。"""
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import MaterialItem, StudentProfile, User
from ..security import client_ip, create_token, current_user, hash_password, verify_password
from ..serializers import profile_dict, user_dict
from ..services import audit

router = APIRouter(prefix="/api/auth", tags=["auth"])


class LoginIn(BaseModel):
    username: str = Field(min_length=2, max_length=64)
    password: str = Field(min_length=4, max_length=64)


class RegisterIn(BaseModel):
    username: str = Field(min_length=3, max_length=32)
    password: str = Field(min_length=6, max_length=64)
    name: str = Field(min_length=1, max_length=32)
    student_no: str = ""
    college: str = "安全工程学院"
    major: str = ""
    class_name: str = ""
    email: str = ""
    phone: str = ""


class PasswordIn(BaseModel):
    old_password: str
    new_password: str = Field(min_length=6, max_length=64)


@router.post("/login")
def login(payload: LoginIn, request: Request, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == payload.username.strip()).first()
    if not user or not verify_password(payload.password, user.password_hash):
        audit.log(db, None, "login_failed", payload.username, "用户名或密码错误", client_ip(request))
        raise HTTPException(status_code=401, detail="用户名或密码错误")
    if not user.active:
        raise HTTPException(status_code=403, detail="账号已被停用，请联系管理员")
    user.last_login_at = datetime.now()
    db.commit()
    audit.log(db, user, "login", user.username, f"角色 {user.role}", client_ip(request))
    return {"token": create_token(user), "user": user_dict(user)}


@router.post("/register")
def register(payload: RegisterIn, request: Request, db: Session = Depends(get_db)):
    username = payload.username.strip()
    if db.query(User).filter(User.username == username).first():
        raise HTTPException(status_code=400, detail="该用户名已被注册")
    user = User(
        username=username,
        password_hash=hash_password(payload.password),
        name=payload.name.strip(),
        role="student",
        student_no=payload.student_no.strip(),
        college=payload.college.strip() or "安全工程学院",
        major=payload.major.strip(),
        class_name=payload.class_name.strip(),
        email=payload.email.strip(),
        phone=payload.phone.strip(),
    )
    db.add(user)
    db.flush()
    db.add(StudentProfile(user_id=user.id))
    db.commit()
    audit.log(db, user, "register", username, "学生自助注册", client_ip(request))
    return {"token": create_token(user), "user": user_dict(user)}


@router.get("/me")
def me(user: User = Depends(current_user), db: Session = Depends(get_db)):
    profile = db.get(StudentProfile, user.id)
    return {
        "user": user_dict(user),
        "profile": profile_dict(profile) if user.role == "student" else None,
    }


@router.post("/password")
def change_password(payload: PasswordIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    if not verify_password(payload.old_password, user.password_hash):
        raise HTTPException(status_code=400, detail="原密码不正确")
    user.password_hash = hash_password(payload.new_password)
    db.commit()
    return {"ok": True}


@router.post("/logout")
def logout(request: Request, user: User = Depends(current_user), db: Session = Depends(get_db)):
    audit.log(db, user, "logout", user.username, "", client_ip(request))
    return {"ok": True}
