# -*- coding: utf-8 -*-
"""图片识别接口：上传图片 → 推理 → 落库 → 返回 Top-3。"""
import io
import time
import uuid

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from PIL import Image, UnidentifiedImageError
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import settings
from app.core.database import get_db
from app.crud import record as record_crud
from app.models.user import User
from app.schemas.record import PredictResponse
from app.services.inference import inference_service

router = APIRouter(prefix="/api", tags=["识别"])

ALLOWED_SUFFIX = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}


@router.post("/predict", response_model=PredictResponse, summary="上传图片进行识别")
async def predict(
    file: UploadFile = File(..., description="水果图片"),
    model_key: str = Form("resnet18", description="使用的模型条目 key"),
    source: str = Form("upload", description="来源：upload / camera"),
    current: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    suffix = "." + (file.filename or "").rsplit(".", 1)[-1].lower() if "." in (file.filename or "") else ""
    if suffix not in ALLOWED_SUFFIX:
        raise HTTPException(status_code=400, detail="仅支持 jpg / jpeg / png / bmp / webp 格式的图片")

    raw = await file.read()
    if not raw:
        raise HTTPException(status_code=400, detail="上传的图片为空")
    if len(raw) > settings.max_upload_mb * 1024 * 1024:
        raise HTTPException(status_code=400, detail=f"图片不能超过 {settings.max_upload_mb} MB")

    try:
        image = Image.open(io.BytesIO(raw))
        image.load()
    except (UnidentifiedImageError, OSError):
        raise HTTPException(status_code=400, detail="图片已损坏或格式不受支持")

    # 保存原图，供历史记录展示
    filename = f"{uuid.uuid4().hex}{suffix}"
    (settings.upload_dir / filename).write_bytes(raw)
    image_url = f"{settings.media_url}/uploads/{filename}"

    start = time.perf_counter()
    try:
        result = inference_service.predict(model_key, image)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    total_ms = round((time.perf_counter() - start) * 1000, 2)

    record = record_crud.create(
        db,
        user_id=current.id,
        predicted=result["predicted"],
        confidence=result["confidence"],
        topk=result["topk"],
        model_key=result["model_key"],
        model_label=result["model_label"],
        elapsed_ms=total_ms,
        image_url=image_url,
        filename=file.filename or filename,
        source="camera" if source == "camera" else "upload",
    )

    return PredictResponse(
        record_id=record.id,
        predicted=result["predicted"],
        confidence=result["confidence"],
        topk=result["topk"],
        model_key=result["model_key"],
        model_label=result["model_label"],
        elapsed_ms=total_ms,
        image_url=image_url,
        saved=True,
    )
