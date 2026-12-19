# -*- coding: utf-8 -*-
"""模型信息接口：可用模型列表与对比数据（无需登录即可查看）。"""
from fastapi import APIRouter, HTTPException

from app.services.inference import inference_service

router = APIRouter(prefix="/api/models", tags=["模型"])

# 水果知识库：新增类别或补充内容时，只需要在这里加条目，前端会自动展示。
# 字段说明：nutrition 营养标签、benefits 优点、cautions 食用注意点、selection 挑选技巧
FRUIT_INFO = [
    {
        "name": "桃子", "alias": "peach", "emoji": "桃", "season": "6-8 月", "color": "#F3A5A5",
        "desc": "果皮带绒毛、色泽粉嫩，识别时主要看表面纹理与红黄渐变。",
        "nutrition": ["维生素C", "膳食纤维", "果胶", "铁"],
        "benefits": [
            "富含维生素 C 与膳食纤维，有助于抗氧化和促进肠道蠕动。",
            "含铁量在常见水果中偏高，适合日常补铁辅助。",
            "果胶丰富、水分充足，能生津解渴、增加饱腹感。",
        ],
        "cautions": [
            "桃毛容易引起皮肤瘙痒或过敏，建议搓洗干净或去皮后食用。",
            "糖分不低，糖尿病人应控制分量，不宜一次吃太多。",
            "性温偏热，过量容易口干上火、腹胀，建议一次 1-2 个。",
            "未成熟的桃子和桃仁不宜食用，桃仁含氰苷不可生吃。",
        ],
        "selection": [
            "选果形饱满、缝合线浅、闻起来有甜香的。",
            "轻按有弹性为佳，过软说明过熟、过硬则未熟透。",
        ],
    },
    {
        "name": "苹果", "alias": "apple", "emoji": "苹", "season": "9-11 月", "color": "#E4572E",
        "desc": "表皮光滑有光泽，红黄条纹明显，圆形轮廓规整。",
        "nutrition": ["果胶", "多酚", "膳食纤维", "钾"],
        "benefits": [
            "富含果胶，有助于调节肠道菌群、促进消化。",
            "含多酚类等抗氧化物质，有助于清除自由基。",
            "热量低、饱腹感强，适合作为加餐或控制体重时的零食。",
        ],
        "cautions": [
            "苹果核含微量氰苷，不要吞食果核。",
            "胃酸过多或空腹时，不宜吃太酸的苹果。",
            "果皮营养较高，但需洗净表面残留，也可用盐水浸泡后冲洗。",
            "偏甜品种（如红富士）糖分较高，糖尿病人注意控制量。",
        ],
        "selection": [
            "表皮有光泽、条纹清晰、无皱缩的更新鲜。",
            "同样大小选手感偏重的，水分更足；轻敲声音清脆。",
        ],
    },
    {
        "name": "荔枝", "alias": "lychee", "emoji": "荔", "season": "5-7 月", "color": "#C1440E",
        "desc": "外壳粗糙呈龟裂状，颜色由青转红，纹理是最强特征。",
        "nutrition": ["维生素C", "葡萄糖", "叶酸", "氨基酸"],
        "benefits": [
            "维生素 C 含量很高，有助于抗氧化和维持免疫力。",
            "含葡萄糖、蔗糖，能快速补充能量、缓解疲劳。",
            "含叶酸与多种氨基酸，营养价值较全面。",
        ],
        "cautions": [
            "性温热，吃多了容易上火（口干、长痘），建议一次不超过 10 颗。",
            "空腹大量食用未成熟荔枝可能引发低血糖反应（俗称荔枝病），儿童尤其注意。",
            "糖分很高，糖尿病人应慎食或遵医嘱。",
            "不要与过凉的食物大量同食，肠胃较弱者更要适量。",
        ],
        "selection": [
            "选果皮红中带青、龟裂片平坦、缝合线明显的。",
            "轻捏有弹性为佳，过软或有酒味说明已经不新鲜。",
        ],
    },
    {
        "name": "香蕉", "alias": "banana", "emoji": "蕉", "season": "全年", "color": "#E9C46A",
        "desc": "长条弯曲、成熟后通体明黄，形状特征远强于颜色。",
        "nutrition": ["钾", "色氨酸", "膳食纤维", "维生素B6"],
        "benefits": [
            "富含钾元素，有助于维持血压稳定与肌肉正常功能。",
            "含色氨酸，有助于放松情绪、改善睡眠。",
            "成熟香蕉的膳食纤维与果胶能促进排便。",
            "能量密度适中，适合运动前后快速补充体力。",
        ],
        "cautions": [
            "未熟透的香蕉鞣酸较多，反而可能加重便秘，应选熟透的吃。",
            "肾功能不全者需控制钾的摄入量，不宜多吃。",
            "空腹大量食用可能引起胃部不适，建议搭配其他食物。",
            "果皮发黑但果肉完好仍可食用，果肉变黑变软则不宜再吃。",
        ],
        "selection": [
            "表皮金黄、带少许褐色小点（芝麻点）的最香甜。",
            "想存放几天可选偏青的，避免表皮大面积发黑或破损。",
        ],
    },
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


@router.get("/fruits/{fruit_name}", summary="单个水果的营养优点、食用注意点与挑选技巧")
def fruit_detail(fruit_name: str):
    """识别成功后，前端按类别名拉取对应的知识卡片内容。"""
    for item in FRUIT_INFO:
        if item["name"] == fruit_name:
            return item
    raise HTTPException(status_code=404, detail=f"暂无「{fruit_name}」的知识库内容")
