# -*- coding: utf-8 -*-
"""用户相关的数据库操作。"""
from datetime import datetime
from typing import Optional, Tuple

from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.core.security import hash_password, verify_password
from app.models.user import User
from app.schemas.user import UserCreate


def get_by_id(db: Session, user_id: int) -> Optional[User]:
    return db.get(User, user_id)


def get_by_username(db: Session, username: str) -> Optional[User]:
    return db.query(User).filter(User.username == username).first()


def create(db: Session, payload: UserCreate, role: str = "user") -> User:
    user = User(
        username=payload.username.strip(),
        password_hash=hash_password(payload.password),
        nickname=(payload.nickname or payload.username).strip(),
        role=role,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def authenticate(db: Session, username: str, password: str) -> Optional[User]:
    user = get_by_username(db, username.strip())
    if user and verify_password(password, user.password_hash):
        return user
    return None


def update_profile(db: Session, user: User, nickname: Optional[str],
                   new_password: Optional[str]) -> User:
    if nickname is not None:
        user.nickname = nickname.strip()
    if new_password:
        user.password_hash = hash_password(new_password)
    db.commit()
    db.refresh(user)
    return user


def touch_login(db: Session, user: User) -> None:
    user.last_login = datetime.now()
    db.commit()


def list_users(db: Session, page: int, size: int, keyword: str = "") -> Tuple[int, list]:
    query = db.query(User)
    if keyword:
        like = f"%{keyword.strip()}%"
        query = query.filter(or_(User.username.like(like), User.nickname.like(like)))
    total = query.count()
    items = query.order_by(User.id.desc()).offset((page - 1) * size).limit(size).all()
    return total, items


def set_active(db: Session, user: User, is_active: bool) -> User:
    user.is_active = is_active
    db.commit()
    db.refresh(user)
    return user


def delete(db: Session, user: User) -> None:
    db.delete(user)
    db.commit()


def count(db: Session, role: Optional[str] = None) -> int:
    query = db.query(User)
    if role:
        query = query.filter(User.role == role)
    return query.count()
