# -*- coding: utf-8 -*-
"""当前用户的识别记录：列表、详情、删除。"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.crud import record as record_crud
from app.models.user import User
from app.schemas.record import RecordDetail, RecordList, RecordOut

router = APIRouter(prefix="/api/records", tags=["识别记录"])


@router.get("", response_model=RecordList, summary="我的识别记录")
def list_my_records(
    page: int = Query(1, ge=1),
    size: int = Query(10, ge=1, le=100),
    keyword: str = "",
    fruit: str = "",
    model_key: str = "",
    current: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    total, items = record_crud.list_records(db, page, size, user_id=current.id,
                                            keyword=keyword, fruit=fruit, model_key=model_key)
    return RecordList(
        total=total, page=page, size=size,
        items=[RecordOut.from_orm_record(item) for item in items],
    )


@router.get("/{record_id}", response_model=RecordDetail, summary="识别记录详情")
def get_record(record_id: int, current: User = Depends(get_current_user),
               db: Session = Depends(get_db)):
    record = record_crud.get(db, record_id)
    if record is None:
        raise HTTPException(status_code=404, detail="记录不存在")
    if record.user_id != current.id and current.role != "admin":
        raise HTTPException(status_code=403, detail="无权查看他人的记录")
    return RecordDetail.from_orm_record(record)


@router.delete("/{record_id}", summary="删除识别记录")
def delete_record(record_id: int, current: User = Depends(get_current_user),
                  db: Session = Depends(get_db)):
    record = record_crud.get(db, record_id)
    if record is None:
        raise HTTPException(status_code=404, detail="记录不存在")
    if record.user_id != current.id and current.role != "admin":
        raise HTTPException(status_code=403, detail="无权删除他人的记录")
    record_crud.delete(db, record)
    return {"message": "删除成功"}
