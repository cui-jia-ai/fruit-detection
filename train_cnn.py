# -*- coding: utf-8 -*-
"""步骤三：训练水果分类 CNN 模型

运行：python train_cnn.py
输出：models/fruit_classification_model.pth、training_history.png、prediction_<类别>.png
"""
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

DATA_ROOT = "./fruit_images_split"
TRAIN_DIR = os.path.join(DATA_ROOT, "train")
TEST_DIR = os.path.join(DATA_ROOT, "test")
MODEL_DIR = "./models"
MODEL_PATH = os.path.join(MODEL_DIR, "fruit_classification_model.pth")
HISTORY_PATH = "training_history.png"

IMG_SIZE = 128
BATCH_SIZE = 16
EPOCHS = 30
LR = 0.001
WEIGHT_DECAY = 1e-4
SEED = 42

# 训练/推理必须使用完全一致的归一化参数
MEAN = [0.485, 0.456, 0.406]
STD = [0.229, 0.224, 0.225]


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


class FruitCNN(nn.Module):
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


def build_loaders():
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

    train_loader = DataLoader(train_dataset, batch_size=BATCH_SIZE, shuffle=True, num_workers=0)
    test_loader = DataLoader(test_dataset, batch_size=BATCH_SIZE, shuffle=False, num_workers=0)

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


def save_history_plot(history):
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
        fig.savefig(HISTORY_PATH, dpi=150, bbox_inches="tight")
        plt.close(fig)
        print(f"训练曲线已保存：{HISTORY_PATH}")
    except Exception as e:
        print(f"绘制训练曲线失败：{e}")
        print("Epoch | 训练准确率 | 测试准确率 | 训练损失 | 测试损失")
        for i in range(len(history["train_acc"])):
            print(f"{i + 1:5d} | {history['train_acc'][i]:.4f} | "
                  f"{history['test_acc'][i]:.4f} | {history['train_loss'][i]:.4f} | "
                  f"{history['test_loss'][i]:.4f}")


def save_prediction_example(model, device, class_names, test_dataset):
    """从测试集取一张图做预测并保存可视化结果。"""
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
        fig.savefig(f"prediction_{pred_name}.png", dpi=150, bbox_inches="tight")
        plt.close(fig)
        print(f"示例预测：{pred_name}（{confidence.item() * 100:.2f}%），已保存 prediction_{pred_name}.png")
    except Exception as e:
        print(f"保存示例预测图失败：{e}")


def main():
    random.seed(SEED)
    torch.manual_seed(SEED)

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"使用计算设备：{device}")

    train_loader, test_loader, class_names, test_dataset = build_loaders()

    model = FruitCNN(num_classes=len(class_names)).to(device)
    print("模型结构：")
    print(model)

    criterion = nn.CrossEntropyLoss()
    optimizer = optim.Adam(model.parameters(), lr=LR, weight_decay=WEIGHT_DECAY)
    # 后期学习率减半，让训练更稳定
    scheduler = optim.lr_scheduler.StepLR(optimizer, step_size=10, gamma=0.5)

    history = {"train_loss": [], "train_acc": [], "test_loss": [], "test_acc": []}
    best_acc = 0.0
    best_state = copy.deepcopy(model.state_dict())
    print("开始训练模型...")
    for epoch in range(EPOCHS):
        train_loss, train_acc = run_epoch(
            model, train_loader, criterion, device, optimizer,
            desc=f"Epoch {epoch + 1}/{EPOCHS} [Train]",
        )
        test_loss, test_acc = run_epoch(
            model, test_loader, criterion, device,
            desc=f"Epoch {epoch + 1}/{EPOCHS} [Test]",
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
        "class_names": class_names,
        "final_accuracy": final_acc,
        "best_accuracy": best_acc,
        "epochs": EPOCHS,
        "img_size": IMG_SIZE,
        "history": history,
    }, MODEL_PATH)
    print(f"模型已保存为：{MODEL_PATH}")

    save_history_plot(history)
    save_prediction_example(model, device, class_names, test_dataset)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n训练已手动中断")
    except Exception as e:
        print(f"\n训练失败：{type(e).__name__}: {e}")
        raise
