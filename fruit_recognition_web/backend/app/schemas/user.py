# -*- coding: utf-8 -*-
"""用户相关的请求 / 响应模型。"""
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class UserCreate(BaseModel):
    username: str = Field(min_length=3, max_length=50, description="登录账号")
    password: str = Field(min_length=6, max_length=64, description="密码，至少 6 位")
    nickname: Optional[str] = Field(default="", max_length=50)


class LoginRequest(BaseModel):
    username: str
    password: str


class UserUpdate(BaseModel):
    nickname: Optional[str] = Field(default=None, max_length=50)
    old_password: Optional[str] = None
    new_password: Optional[str] = Field(default=None, min_length=6, max_length=64)


class UserOut(BaseModel):
    id: int
    username: str
    nickname: str = ""
    role: str
    is_active: bool
    created_at: Optional[datetime] = None
    last_login: Optional[datetime] = None

    class Config:
        from_attributes = True


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut
