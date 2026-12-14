# -*- coding: utf-8 -*-
"""模型工厂：集中管理项目里的分类模型。

- cnn             ：项目自建的 4 层卷积网络（输入 128×128）
- resnet18        ：torchvision 的 ResNet18（输入 224×224，可用 ImageNet 预训练权重微调）
- alexnet         ：torchvision 的 AlexNet（输入 224×224，可用 ImageNet 预训练权重微调）
- resnet50        ：torchvision 的 ResNet50（输入 224×224）
                    · resnet50_pretrained ：加载 ImageNet 预训练权重后微调
                    · resnet50_scratch    ：参数随机初始化，从零训练

训练脚本、图片界面、摄像头界面、集成界面都通过 build_model() 构建模型，
保证「训练时的结构」和「加载权重时的结构」完全一致。
"""
import os

import torch.nn as nn
from torchvision import models

# 统一使用 ImageNet 的归一化参数
MEAN = [0.485, 0.456, 0.406]
STD = [0.229, 0.224, 0.225]

# 可选的网络结构名（--model 参数的取值）
MODEL_NAMES = ["cnn", "resnet18", "alexnet", "resnet50"]

MODEL_LABELS = {
    "cnn": "自建 CNN",
    "resnet18": "ResNet18",
    "alexnet": "AlexNet",
    "resnet50": "ResNet50",
}

# 不同模型的输入尺寸不同：自建 CNN 用 128 已经够用且更快，ImageNet 模型用 224
INPUT_SIZES = {
    "cnn": 128,
    "resnet18": 224,
    "alexnet": 224,
    "resnet50": 224,
}

# 每个模型一个权重文件，互不覆盖；ResNet50 的「预训练微调」与「从零训练」分开存
MODEL_PATHS = {
    "cnn": "./models/fruit_classification_model.pth",
    "resnet18": "./models/resnet18_fruit_model.pth",
    "alexnet": "./models/alexnet_fruit_model.pth",
    "resnet50_pretrained": "./models/resnet50_pretrained_fruit_model.pth",
    "resnet50_scratch": "./models/resnet50_scratch_fruit_model.pth",
}


def resnet50_path(pretrained):
    """ResNet50 两种训练方式对应的权重路径。"""
    return MODEL_PATHS["resnet50_pretrained" if pretrained else "resnet50_scratch"]


# 界面下拉框 / 对比脚本使用的完整模型条目：(key, 结构名, 显示标签, 权重路径)
# key 用于在 MODEL_PATHS 里取路径；结构名传给 build_model；label 给人看
MODEL_ENTRIES = [
    ("cnn", "cnn", "自建 CNN", MODEL_PATHS["cnn"]),
    ("resnet18", "resnet18", "ResNet18", MODEL_PATHS["resnet18"]),
    ("alexnet", "alexnet", "AlexNet", MODEL_PATHS["alexnet"]),
    ("resnet50_pretrained", "resnet50", "ResNet50 预训练微调", MODEL_PATHS["resnet50_pretrained"]),
    ("resnet50_scratch", "resnet50", "ResNet50 从零训练", MODEL_PATHS["resnet50_scratch"]),
]



class FruitCNN(nn.Module):
    """项目自建的卷积网络（与历史权重完全兼容，请勿改动结构）。"""

    def __init__(self, num_classes):
        super().__init__()
        self.features = nn.Sequential(
            nn.Conv2d(3, 32, 3, padding=1), nn.ReLU(), nn.MaxPool2d(2),
            nn.Conv2d(32, 64, 3, padding=1), nn.ReLU(), nn.MaxPool2d(2),
            nn.Conv2d(64, 128, 3, padding=1), nn.ReLU(), nn.MaxPool2d(2),
            nn.Conv2d(128, 128, 3, padding=1), nn.ReLU(), nn.MaxPool2d(2),
        )
        self.classifier = nn.Sequential(
            nn.Flatten(),
            nn.Dropout(0.5),
            nn.Linear(128 * 8 * 8, 256),
            nn.ReLU(),
            nn.Dropout(0.5),
            nn.Linear(256, num_classes),
        )

    def forward(self, x):
        return self.classifier(self.features(x))


def normalize_name(name):
    """把用户输入/旧 checkpoint 里的名字统一成「网络结构名」。

    注意返回的是 build_model 用的结构名（如 resnet50），不是路径 key
    （resnet50_pretrained / resnet50_scratch）——两者的网络结构相同。
    """
    key = (name or "cnn").strip().lower().replace("-", "").replace("_", "")
    if key in ("alexnet", "alexlet"):
        return "alexnet"
    if key in ("resnet50", "resnet50pretrained", "resnet50scratch"):
        return "resnet50"
    if key in ("resnet18", "resnet"):
        return "resnet18"
    return "cnn"


def input_size(name):
    return INPUT_SIZES[normalize_name(name)]


def model_path(name):
    """优先按 MODEL_PATHS 的 key 精确取值；否则按结构名取默认路径。"""
    raw = (name or "").strip().lower()
    if raw in MODEL_PATHS:
        return MODEL_PATHS[raw]
    arch = normalize_name(name)
    if arch == "resnet50":
        return resnet50_path(pretrained=True)  # 未指定时默认取预训练微调版本
    return MODEL_PATHS[arch]


def model_label(name):
    return MODEL_LABELS[normalize_name(name)]


def build_model(name, num_classes, pretrained=False):
    """按结构名构建模型；pretrained=True 时加载 ImageNet 预训练权重（需联网下载一次）。"""
    name = normalize_name(name)

    if name == "cnn":
        # 自建网络没有预训练权重，参数随机初始化
        return FruitCNN(num_classes)

    if name == "resnet18":
        weights = models.ResNet18_Weights.IMAGENET1K_V1 if pretrained else None
        model = models.resnet18(weights=weights)
        model.fc = nn.Linear(model.fc.in_features, num_classes)
        return model

    if name == "resnet50":
        weights = models.ResNet50_Weights.IMAGENET1K_V1 if pretrained else None
        model = models.resnet50(weights=weights)
        model.fc = nn.Linear(model.fc.in_features, num_classes)
        return model

    if name == "alexnet":
        weights = models.AlexNet_Weights.IMAGENET1K_V1 if pretrained else None
        model = models.alexnet(weights=weights)
        # AlexNet 的分类器是 Sequential，第 6 层才是最后的全连接
        model.classifier[6] = nn.Linear(model.classifier[6].in_features, num_classes)
        return model

    raise ValueError(f"不支持的模型：{name}，可选 {MODEL_NAMES}")


def available_models():
    """返回项目里已经训练好（权重文件存在）的模型条目 key 列表。"""
    return [key for key, _, _, path in MODEL_ENTRIES if os.path.exists(path)]


# 界面下拉框/对比脚本用的便捷映射：条目 key ↔ 显示标签 ↔ 权重路径
KEY_TO_LABEL = {key: label for key, _, label, _ in MODEL_ENTRIES}
KEY_TO_PATH = {key: path for key, _, _, path in MODEL_ENTRIES}
LABEL_TO_KEY = {label: key for key, _, label, _ in MODEL_ENTRIES}
UI_LABELS = [label for _, _, label, _ in MODEL_ENTRIES]

