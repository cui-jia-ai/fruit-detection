# -*- coding: utf-8 -*-
"""推理服务：复用 fruit-detection 根目录下已训练好的权重与 model_zoo 工厂。

设计要点：
1. 权重路径、模型结构全部交给 model_zoo，不在这里重复定义，避免「训练」与「Web 推理」结构不一致；
2. 模型按需加载并缓存（ResNet50 / AlexNet 权重较大，全部常驻内存会超过 2GB）；
3. 每个模型有自己的输入尺寸与预处理，必须按模型分别构建 transform。
"""
import csv
import sys
import time
from collections import OrderedDict
from pathlib import Path
from typing import Optional

import torch
from PIL import Image
from torchvision import transforms

from app.core.config import PROJECT_ROOT, settings

# 让 Python 能找到根目录的 model_zoo.py
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from model_zoo import (  # noqa: E402
    KEY_TO_PATH, MEAN, MODEL_ENTRIES, STD, build_model, input_size, normalize_name,
)

CACHE_SIZE = 2  # 最多同时缓存 2 个模型，避免内存爆掉


class _Bundle:
    def __init__(self, key: str, model, class_names, img_size: int, label: str):
        self.key = key
        self.model = model
        self.class_names = class_names
        self.img_size = img_size
        self.label = label
        self.transform = transforms.Compose([
            transforms.Resize((img_size, img_size)),
            transforms.ToTensor(),
            transforms.Normalize(mean=MEAN, std=STD),
        ])


class InferenceService:
    def __init__(self) -> None:
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self._cache: "OrderedDict[str, _Bundle]" = OrderedDict()
        self._comparison: Optional[list] = None

    # ---------------------------------------------------------------- 元数据
    def _load_comparison(self) -> list:
        """读取 models_comparison.csv（对比脚本产物），用于展示参数量/准确率等。"""
        if self._comparison is not None:
            return self._comparison
        rows = []
        path = settings.comparison_csv
        if path.exists():
            with path.open("r", encoding="utf-8-sig", newline="") as handle:
                for row in csv.DictReader(handle):
                    rows.append(row)
        self._comparison = rows
        return rows

    def _meta_by_label(self, label: str) -> dict:
        for row in self._load_comparison():
            if row.get("模型") == label:
                return row
        return {}

    def list_models(self) -> list:
        """返回所有模型条目，含权重是否可用、准确率、体积等。"""
        result = []
        for key, arch, label, path in MODEL_ENTRIES:
            weight_path = PROJECT_ROOT / path.replace("./", "")
            meta = self._meta_by_label(label)
            available = weight_path.exists()
            result.append({
                "key": key,
                "arch": arch,
                "label": label,
                "available": available,
                "input_size": input_size(arch),
                "size_mb": round(weight_path.stat().st_size / 1024 / 1024, 2) if available else 0,
                "accuracy": float(meta.get("测试准确率(%)", 0)) if meta else None,
                "params": int(meta.get("参数量", 0)) if meta else None,
                "infer_ms": float(meta.get("单张推理耗时(ms)", 0)) if meta else None,
                "epochs": int(meta.get("训练轮次", 0)) if meta else None,
                "pretrained": (meta.get("预训练") == "是") if meta else False,
                "per_class": {
                    name: float(meta.get(f"{name}准确率(%)", 0))
                    for name in ("桃子", "苹果", "荔枝", "香蕉")
                } if meta else {},
            })
        return result

    def comparison_rows(self) -> list:
        return self._load_comparison()

    # ---------------------------------------------------------------- 模型加载
    def _build(self, key: str) -> _Bundle:
        if key not in KEY_TO_PATH:
            raise ValueError(f"未知模型：{key}")
        weight_path = PROJECT_ROOT / KEY_TO_PATH[key].replace("./", "")
        if not weight_path.exists():
            raise FileNotFoundError(f"权重文件不存在：{weight_path}")

        checkpoint = torch.load(weight_path, map_location=self.device, weights_only=False)
        class_names = checkpoint.get("class_names")
        if not class_names:
            raise ValueError(f"{key} 的权重缺少 class_names，无法推理")

        arch = normalize_name(checkpoint.get("model_name", key))
        img_size = checkpoint.get("img_size") or input_size(arch)
        label = next(label for k, _, label, _ in MODEL_ENTRIES if k == key)

        model = build_model(arch, len(class_names))
        model.load_state_dict(checkpoint["model_state_dict"])
        model.to(self.device)
        model.eval()
        return _Bundle(key, model, class_names, int(img_size), label)

    def get_bundle(self, key: str) -> _Bundle:
        if key in self._cache:
            self._cache.move_to_end(key)
            return self._cache[key]
        bundle = self._build(key)
        self._cache[key] = bundle
        while len(self._cache) > CACHE_SIZE:
            self._cache.popitem(last=False)
        return bundle

    # ---------------------------------------------------------------- 推理
    def predict(self, key: str, image: Image.Image, top_k: int = 3) -> dict:
        bundle = self.get_bundle(key)
        tensor = bundle.transform(image.convert("RGB")).unsqueeze(0).to(self.device)
        start = time.perf_counter()
        with torch.no_grad():
            logits = bundle.model(tensor)
        elapsed = (time.perf_counter() - start) * 1000
        probs = torch.softmax(logits, dim=1)[0]
        k = min(top_k, len(bundle.class_names))
        values, indices = torch.topk(probs, k)
        topk = [
            {"label": bundle.class_names[int(index)], "probability": round(float(value) * 100, 2)}
            for value, index in zip(values.tolist(), indices.tolist())
        ]
        return {
            "predicted": topk[0]["label"],
            "confidence": topk[0]["probability"],
            "topk": topk,
            "top_k": topk,
            "elapsed_ms": round(elapsed, 2),
            "model_key": key,
            "model_label": bundle.label,
            "class_names": bundle.class_names,
        }

    def warmup(self, key: str) -> bool:
        """预加载指定模型，失败不抛异常（接口仍可返回可用列表）。"""
        try:
            self.get_bundle(key)
            return True
        except Exception as exc:  # noqa: BLE001
            print(f"[inference] 预加载 {key} 失败：{exc}")
            return False


inference_service = InferenceService()
