# -*- coding: utf-8 -*-
"""注册 / 登录 / 当前用户信息。"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.core.security import create_access_token
from app.crud import user as user_crud
from app.models.user import User
from app.schemas.user import LoginRequest, TokenResponse, UserCreate, UserOut, UserUpdate

router = APIRouter(prefix="/api/auth", tags=["认证"])


@router.post("/register", response_model=TokenResponse, summary="注册新用户")
def register(payload: UserCreate, db: Session = Depends(get_db)):
    if user_crud.get_by_username(db, payload.username):
        raise HTTPException(status_code=400, detail="该用户名已被注册")
    user = user_crud.create(db, payload, role="user")
    token = create_access_token(user.id, user.role)
    return TokenResponse(access_token=token, user=UserOut.model_validate(user))


@router.post("/login", response_model=TokenResponse, summary="登录")
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = user_crud.authenticate(db, payload.username, payload.password)
    if user is None:
        raise HTTPException(status_code=401, detail="用户名或密码错误")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="账号已被停用，请联系管理员")
    user_crud.touch_login(db, user)
    token = create_access_token(user.id, user.role)
    return TokenResponse(access_token=token, user=UserOut.model_validate(user))


@router.get("/me", response_model=UserOut, summary="获取当前登录用户")
def me(current: User = Depends(get_current_user)):
    return UserOut.model_validate(current)


@router.put("/me", response_model=UserOut, summary="修改昵称或密码")
def update_me(payload: UserUpdate, current: User = Depends(get_current_user),
              db: Session = Depends(get_db)):
    if payload.new_password:
        from app.core.security import verify_password
        if not payload.old_password or not verify_password(payload.old_password, current.password_hash):
            raise HTTPException(status_code=400, detail="原密码不正确")
    user = user_crud.update_profile(db, current, payload.nickname, payload.new_password)
    return UserOut.model_validate(user)
