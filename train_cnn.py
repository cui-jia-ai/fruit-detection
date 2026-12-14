# -*- coding: utf-8 -*-
"""步骤三：训练水果分类 CNN 模型

运行：python train_cnn.py
输出：models/fruit_classification_model.pth、training_history.png、prediction_<类别>.png
"""
import argparse
import copy
import os
import random
import sys

import matplotlib

matplotlib.use("Agg")  # 无界面环境只保存图片，不弹窗
import matplotlib.pyplot as plt
import torch
import torch.nn as nn
import torch.optim as optim
from PIL import Image
from torch.utils.data import DataLoader, Dataset
from torchvision import datasets, transforms
from tqdm import tqdm

from model_zoo import (
    INPUT_SIZES, MEAN, MODEL_LABELS, MODEL_NAMES, STD,
    FruitCNN, build_model, input_size, model_path, resnet50_path,
)

DATA_ROOT = "./fruit_images_split"
TRAIN_DIR = os.path.join(DATA_ROOT, "train")
TEST_DIR = os.path.join(DATA_ROOT, "test")
MODEL_DIR = "./models"

DEFAULT_MODEL = "cnn"
# 保留旧常量：步骤六的蒸馏脚本仍按自建 CNN 的权重路径导入
MODEL_PATH = model_path(DEFAULT_MODEL)
HISTORY_PATH = "training_history.png"

# 输入尺寸按模型决定（cnn 128 / resnet18、alexnet 224），main() 会按 --model 覆盖
IMG_SIZE = INPUT_SIZES[DEFAULT_MODEL]
BATCH_SIZE = 16
WEIGHT_DECAY = 1e-4
SEED = 42

# 预训练模型收敛快，轮次更少、学习率更低，避免把预训练特征冲掉
DEFAULT_EPOCHS = {"cnn": 30, "resnet18": 10, "alexnet": 10, "resnet50": 10}
DEFAULT_LR = {"cnn": 0.001, "resnet18": 0.0005, "alexnet": 0.0005, "resnet50": 0.0005}
# ResNet50 从零训练（无预训练）需要更多轮次、稍高学习率才能收敛
RESNET50_SCRATCH_EPOCHS = 20
RESNET50_SCRATCH_LR = 0.001
EPOCHS = DEFAULT_EPOCHS[DEFAULT_MODEL]
LR = DEFAULT_LR[DEFAULT_MODEL]


def custom_image_loader(path):
    """统一转 RGB，损坏图片返回 None 由后续过滤。"""
    try:
        with open(path, "rb") as f:
            img = Image.open(f)
            img.load()  # 真正解码，损坏文件在这里就会抛异常
            return img.convert("RGB")
    except Exception as e:
        print(f"跳过无法读取的图片：{path}（{e}）")
        return None


def is_valid_image(path):
    """只校验文件头，速度快，用于构建数据集时过滤损坏文件。"""
    try:
        with Image.open(path) as img:
            img.verify()
        return True
    except Exception:
        return False


class SafeImageFolder(Dataset):
    """用 ImageFolder 建立样本列表，但每次 __getitem__ 时才读取并做增强。

    这样数据增强在每个 epoch 都会重新随机，而不是只在初始化时做一次。
    """

    def __init__(self, root, transform):
        self.base = datasets.ImageFolder(
            root, loader=custom_image_loader, is_valid_file=is_valid_image,
        )
        self.samples = self.base.samples  # 构建时已过滤损坏文件
        self.classes = self.base.classes
        self.class_to_idx = self.base.class_to_idx
        self.transform = transform

    def __len__(self):
        return len(self.samples)

    def __getitem__(self, idx):
        path, target = self.samples[idx]
        image = custom_image_loader(path)
        if image is None:
            image = Image.new("RGB", (IMG_SIZE, IMG_SIZE))
        return self.transform(image), target


# 自建 CNN（FruitCNN）、ResNet18、AlexNet 三种模型统一放在 model_zoo.py 中构建，
# 这里直接复用，保证「训练时」与「界面加载权重时」的模型结构完全一致。


def build_loaders(batch_size=BATCH_SIZE):
    if not os.path.isdir(TRAIN_DIR) or not os.path.isdir(TEST_DIR):
        print(f"错误：未找到划分后的数据集目录 {DATA_ROOT}")
        print("请先运行 python split_data.py")
        sys.exit(1)

    train_transform = transforms.Compose([
        transforms.RandomResizedCrop(IMG_SIZE, scale=(0.7, 1.0)),
        transforms.RandomRotation(25),
        transforms.RandomHorizontalFlip(p=0.5),
        transforms.ColorJitter(brightness=0.2, contrast=0.2, saturation=0.2),
        transforms.ToTensor(),
        transforms.Normalize(mean=MEAN, std=STD),
        transforms.RandomErasing(p=0.2),
    ])
    test_transform = transforms.Compose([
        transforms.Resize((IMG_SIZE, IMG_SIZE)),
        transforms.ToTensor(),
        transforms.Normalize(mean=MEAN, std=STD),
    ])

    raw_train = datasets.ImageFolder(
        TRAIN_DIR, loader=custom_image_loader, is_valid_file=is_valid_image,
    )
    raw_test = datasets.ImageFolder(
        TEST_DIR, loader=custom_image_loader, is_valid_file=is_valid_image,
    )

    if raw_train.classes != raw_test.classes:
        print("错误：训练集与测试集的类别不一致")
        print("训练集：", raw_train.classes)
        print("测试集：", raw_test.classes)
        print("请重新运行 split_data.py 生成一致的目录结构")
        sys.exit(1)

    class_names = raw_train.classes
    train_dataset = SafeImageFolder(TRAIN_DIR, train_transform)
    test_dataset = SafeImageFolder(TEST_DIR, test_transform)
    if len(train_dataset) == 0 or len(test_dataset) == 0:
        print("错误：清洗后没有可用图片，请检查 fruit_images_split 目录")
        sys.exit(1)

    train_loader = DataLoader(train_dataset, batch_size=batch_size, shuffle=True, num_workers=0)
    test_loader = DataLoader(test_dataset, batch_size=batch_size, shuffle=False, num_workers=0)

    print(f"类别（{len(class_names)} 类）：{class_names}")
    print(f"训练集 {len(train_dataset)} 张 | 测试集 {len(test_dataset)} 张")
    return train_loader, test_loader, class_names, test_dataset


def run_epoch(model, loader, criterion, device, optimizer=None, desc=""):
    """训练与验证共用：optimizer 为 None 表示验证阶段。"""
    training = optimizer is not None
    if training:
        model.train()
    else:
        model.eval()

    total_loss, correct, total = 0.0, 0, 0
    with torch.set_grad_enabled(training):
        for images, labels in tqdm(loader, desc=desc, leave=False):
            images, labels = images.to(device), labels.to(device)
            outputs = model(images)
            loss = criterion(outputs, labels)
            if training:
                optimizer.zero_grad()
                loss.backward()
                optimizer.step()
            total_loss += loss.item() * images.size(0)
            correct += (outputs.argmax(dim=1) == labels).sum().item()
            total += labels.size(0)
    return total_loss / total, correct / total


def save_history_plot(history, path=HISTORY_PATH):
    try:
        plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
        plt.rcParams["axes.unicode_minus"] = False
        epochs = range(1, len(history["train_acc"]) + 1)
        fig, axes = plt.subplots(1, 2, figsize=(12, 4))
        axes[0].plot(epochs, history["train_acc"], "o-", label="训练准确率")
        axes[0].plot(epochs, history["test_acc"], "s-", label="测试准确率")
        axes[0].set_title("准确率曲线")
        axes[0].set_xlabel("Epoch")
        axes[0].set_ylabel("Accuracy")
        axes[0].legend()
        axes[0].grid(alpha=0.3)

        axes[1].plot(epochs, history["train_loss"], "o-", label="训练损失")
        axes[1].plot(epochs, history["test_loss"], "s-", label="测试损失")
        axes[1].set_title("损失曲线")
        axes[1].set_xlabel("Epoch")
        axes[1].set_ylabel("Loss")
        axes[1].legend()
        axes[1].grid(alpha=0.3)

        fig.tight_layout()
        fig.savefig(path, dpi=150, bbox_inches="tight")
        plt.close(fig)
        print(f"训练曲线已保存：{path}")
    except Exception as e:
        print(f"绘制训练曲线失败：{e}")
        print("Epoch | 训练准确率 | 测试准确率 | 训练损失 | 测试损失")
        for i in range(len(history["train_acc"])):
            print(f"{i + 1:5d} | {history['train_acc'][i]:.4f} | "
                  f"{history['test_acc'][i]:.4f} | {history['train_loss'][i]:.4f} | "
                  f"{history['test_loss'][i]:.4f}")


def save_prediction_example(model, device, class_names, test_dataset, tag=""):
    """从测试集取一张图做预测并保存可视化结果；tag 用于区分不同训练方式的输出文件名。"""
    if len(test_dataset) == 0:
        return
    image, label = test_dataset[0]
    transform = transforms.Compose([
        transforms.Resize((IMG_SIZE, IMG_SIZE)),
        transforms.ToTensor(),
        transforms.Normalize(mean=MEAN, std=STD),
    ])
    model.eval()
    with torch.no_grad():
        prob = torch.softmax(model(image.unsqueeze(0).to(device)), dim=1)
        confidence, pred_idx = torch.max(prob, 1)
    pred_name = class_names[pred_idx.item()]
    true_name = class_names[label]
    try:
        plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
        plt.rcParams["axes.unicode_minus"] = False
        # 反归一化后显示原图
        img_show = image.numpy().transpose(1, 2, 0) * STD + MEAN
        fig, ax = plt.subplots(figsize=(4, 4))
        ax.imshow(img_show.clip(0, 1))
        ax.set_title(f"预测：{pred_name} {confidence.item() * 100:.2f}%\n真实：{true_name}")
        ax.axis("off")
        fig.tight_layout()
        out_path = f"prediction_{pred_name}.png" if not tag else f"prediction_{tag}_{pred_name}.png"
        fig.savefig(out_path, dpi=150, bbox_inches="tight")
        plt.close(fig)
        print(f"示例预测：{pred_name}（{confidence.item() * 100:.2f}%），已保存 {out_path}")
    except Exception as e:
        print(f"保存示例预测图失败：{e}")


def parse_args():
    parser = argparse.ArgumentParser(description="训练水果分类模型（自建 CNN / ResNet18 / AlexNet / ResNet50）")
    parser.add_argument("--model", default=DEFAULT_MODEL, choices=MODEL_NAMES,
                        help="选择模型：cnn（默认）/ resnet18 / alexnet / resnet50")
    parser.add_argument("--epochs", type=int, default=None, help="训练轮次，不填则用该模型的默认值")
    parser.add_argument("--batch-size", type=int, default=BATCH_SIZE, help="批大小")
    parser.add_argument("--lr", type=float, default=None, help="学习率，不填则用该模型的默认值")
    parser.add_argument("--no-pretrained", action="store_true",
                        help="不使用 ImageNet 预训练权重（对 resnet50 即「从零训练」；对其它模型默认也无预训练）")
    return parser.parse_args()


def main():
    global IMG_SIZE, HISTORY_PATH

    args = parse_args()
    model_name = args.model
    IMG_SIZE = input_size(model_name)                      # 按模型切换输入尺寸
    # 只有 ImageNet 预训练模型才有预训练权重可加载；--no-pretrained 强制随机初始化
    pretrained = model_name != DEFAULT_MODEL and not args.no_pretrained

    # ResNet50 的「从零训练」与「预训练微调」存到不同文件，方便对比
    if model_name == "resnet50":
        default_epochs = RESNET50_SCRATCH_EPOCHS if not pretrained else DEFAULT_EPOCHS[model_name]
        default_lr = RESNET50_SCRATCH_LR if not pretrained else DEFAULT_LR[model_name]
        save_path = resnet50_path(pretrained)
        run_tag = f"resnet50_{'pretrained' if pretrained else 'scratch'}"
    else:
        default_epochs = DEFAULT_EPOCHS[model_name]
        default_lr = DEFAULT_LR[model_name]
        save_path = model_path(model_name)
        run_tag = "" if model_name == DEFAULT_MODEL else model_name

    epochs = args.epochs or default_epochs
    lr = args.lr or default_lr
    HISTORY_PATH = "training_history.png" if not run_tag else f"training_history_{run_tag}.png"

    random.seed(SEED)
    torch.manual_seed(SEED)

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"使用计算设备：{device}")
    print(f"模型：{MODEL_LABELS[model_name]}（{model_name}）　"
          f"训练方式：{'ImageNet 预训练微调' if pretrained else '随机初始化从零训练'}　"
          f"输入尺寸：{IMG_SIZE}×{IMG_SIZE}　轮次：{epochs}　学习率：{lr}")

    train_loader, test_loader, class_names, test_dataset = build_loaders(args.batch_size)

    if pretrained:
        try:
            model = build_model(model_name, len(class_names), pretrained=True)
            print("已加载 ImageNet 预训练权重（微调模式）")
        except Exception as e:
            print(f"预训练权重加载失败（{e}），改为随机初始化训练")
            pretrained = False
            model = build_model(model_name, len(class_names), pretrained=False)
    else:
        model = build_model(model_name, len(class_names), pretrained=False)
    model = model.to(device)
    print("模型结构：")
    print(model)

    criterion = nn.CrossEntropyLoss()
    optimizer = optim.Adam(model.parameters(), lr=lr, weight_decay=WEIGHT_DECAY)
    # 训练到中后期学习率减半，让收敛更稳定
    scheduler = optim.lr_scheduler.StepLR(optimizer, step_size=max(3, epochs // 3), gamma=0.5)

    history = {"train_loss": [], "train_acc": [], "test_loss": [], "test_acc": []}
    best_acc = 0.0
    best_state = copy.deepcopy(model.state_dict())
    print("开始训练模型...")
    for epoch in range(epochs):
        train_loss, train_acc = run_epoch(
            model, train_loader, criterion, device, optimizer,
            desc=f"Epoch {epoch + 1}/{epochs} [Train]",
        )
        test_loss, test_acc = run_epoch(
            model, test_loader, criterion, device,
            desc=f"Epoch {epoch + 1}/{epochs} [Test]",
        )
        scheduler.step()
        history["train_loss"].append(train_loss)
        history["train_acc"].append(train_acc)
        history["test_loss"].append(test_loss)
        history["test_acc"].append(test_acc)
        if test_acc > best_acc:
            best_acc = test_acc
            best_state = copy.deepcopy(model.state_dict())
        print(f"Epoch {epoch + 1} 总结：")
        print(f"训练损失: {train_loss:.4f} | 训练准确率: {train_acc:.4f}")
        print(f"测试损失: {test_loss:.4f} | 测试准确率: {test_acc:.4f}")

    final_acc = history["test_acc"][-1]
    print(f"最后一轮测试准确率：{final_acc:.4f} | 最高测试准确率：{best_acc:.4f}")

    # 保存测试集表现最好的权重，避免过拟合轮次影响推理效果
    model.load_state_dict(best_state)

    os.makedirs(MODEL_DIR, exist_ok=True)
    torch.save({
        "model_state_dict": best_state,
        "optimizer_state_dict": optimizer.state_dict(),
        "model_name": model_name,   # 界面据此选择正确的网络结构
        "class_names": class_names,
        "final_accuracy": final_acc,
        "best_accuracy": best_acc,
        "epochs": epochs,
        "img_size": IMG_SIZE,
        "pretrained": pretrained,
        "history": history,
    }, save_path)
    print(f"模型已保存为：{save_path}")

    save_history_plot(history, HISTORY_PATH)
    save_prediction_example(model, device, class_names, test_dataset, run_tag)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n训练已手动中断")
    except Exception as e:
        print(f"\n训练失败：{type(e).__name__}: {e}")
        raise
