# -*- coding: utf-8 -*-
"""模型信息接口：可用模型列表与对比数据（无需登录即可查看）。"""
from fastapi import APIRouter

from app.services.inference import inference_service

router = APIRouter(prefix="/api/models", tags=["模型"])

FRUIT_INFO = [
    {"name": "桃子", "alias": "peach", "emoji": "桃", "season": "6-8 月", "color": "#F3A5A5",
     "desc": "果皮带绒毛、色泽粉嫩，识别时主要看表面纹理与红黄渐变。"},
    {"name": "苹果", "alias": "apple", "emoji": "苹", "season": "9-11 月", "color": "#E4572E",
     "desc": "表皮光滑有光泽，红黄条纹明显，圆形轮廓规整。"},
    {"name": "荔枝", "alias": "lychee", "emoji": "荔", "season": "5-7 月", "color": "#C1440E",
     "desc": "外壳粗糙呈龟裂状，颜色由青转红，纹理是最强特征。"},
    {"name": "香蕉", "alias": "banana", "emoji": "蕉", "season": "全年", "color": "#E9C46A",
     "desc": "长条弯曲、成熟后通体明黄，形状特征远强于颜色。"},
]


@router.get("", summary="所有模型及指标")
def list_models():
    return {
        "default": "resnet18",
        "items": inference_service.list_models(),
    }


@router.get("/comparison", summary="模型对比原始数据（来自 models_comparison.csv）")
def comparison():
    return {"rows": inference_service.comparison_rows()}


@router.get("/fruits", summary="支持识别的水果类别")
def fruits():
    return {"items": FRUIT_INFO}
