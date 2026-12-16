# -*- coding: utf-8 -*-
"""管理端接口：数据概览、用户管理、全站记录管理。"""
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.deps import require_admin
from app.core.database import get_db
from app.crud import record as record_crud
from app.crud import stats as stats_crud
from app.crud import user as user_crud
from app.models.user import User
from app.schemas.record import RecordList, RecordOut
from app.schemas.user import UserOut

router = APIRouter(prefix="/api/admin", tags=["管理端"], dependencies=[Depends(require_admin)])


class StatusPayload(BaseModel):
    is_active: bool


@router.get("/overview", summary="全站数据概览")
def overview(db: Session = Depends(get_db)):
    return stats_crud.admin_overview(db)


@router.get("/users", summary="用户列表")
def list_users(page: int = Query(1, ge=1), size: int = Query(10, ge=1, le=100),
               keyword: str = "", db: Session = Depends(get_db)):
    total, items = user_crud.list_users(db, page, size, keyword)
    return {
        "total": total, "page": page, "size": size,
        "items": [UserOut.model_validate(item) for item in items],
    }


@router.put("/users/{user_id}/status", response_model=UserOut, summary="启用 / 停用用户")
def update_status(user_id: int, payload: StatusPayload,
                  admin: User = Depends(require_admin),
                  db: Session = Depends(get_db)):
    target = user_crud.get_by_id(db, user_id)
    if target is None:
        raise HTTPException(status_code=404, detail="用户不存在")
    if target.id == admin.id:
        raise HTTPException(status_code=400, detail="不能停用自己的账号")
    if target.role == "admin":
        raise HTTPException(status_code=400, detail="不能停用管理员账号")
    return UserOut.model_validate(user_crud.set_active(db, target, payload.is_active))


@router.delete("/users/{user_id}", summary="删除用户（连同其识别记录）")
def delete_user(user_id: int, admin: User = Depends(require_admin),
                db: Session = Depends(get_db)):
    target = user_crud.get_by_id(db, user_id)
    if target is None:
        raise HTTPException(status_code=404, detail="用户不存在")
    if target.id == admin.id:
        raise HTTPException(status_code=400, detail="不能删除自己的账号")
    if target.role == "admin":
        raise HTTPException(status_code=400, detail="不能删除管理员账号")
    user_crud.delete(db, target)
    return {"message": "删除成功"}


@router.get("/records", response_model=RecordList, summary="全站识别记录")
def list_records(page: int = Query(1, ge=1), size: int = Query(10, ge=1, le=100),
                 keyword: str = "", fruit: str = "", model_key: str = "",
                 db: Session = Depends(get_db)):
    total, items = record_crud.list_records(db, page, size, user_id=None,
                                            keyword=keyword, fruit=fruit, model_key=model_key)
    names = record_crud.username_map(db)
    return RecordList(
        total=total, page=page, size=size,
        items=[RecordOut.from_orm_record(item, names.get(item.user_id)) for item in items],
    )


@router.delete("/records/{record_id}", summary="删除任意识别记录")
def delete_record(record_id: int, db: Session = Depends(get_db)):
    record = record_crud.get(db, record_id)
    if record is None:
        raise HTTPException(status_code=404, detail="记录不存在")
    record_crud.delete(db, record)
    return {"message": "删除成功"}
