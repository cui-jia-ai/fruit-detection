# -*- coding: utf-8 -*-
"""步骤六：知识蒸馏训练

运行：python distillation_cnn.py
前置：models/fruit_classification_model.pth（教师）与 fruit_images_split/ 必须存在
输出：models/distilled_fruit_model.pth（学生，只保存测试集最优）

说明：文档里的示例实现把硬损失权重固定为 1.0、alpha 取 2.0，这不是标准写法。
这里按标准蒸馏公式实现：alpha 取 [0,1]，软损失乘 T² 补偿，硬损失权重为 (1-alpha)。
"""
import os
import random
import sys

import torch
import torch.nn as nn
import torch.nn.functional as F
import torch.optim as optim
from tqdm import tqdm

from train_cnn import IMG_SIZE, MODEL_PATH, FruitCNN, build_loaders

STUDENT_PATH = os.path.join("./models", "distilled_fruit_model.pth")
TEMPERATURE = 4.0
ALPHA = 0.7
EPOCHS = 50
LR = 0.001
WEIGHT_DECAY = 1e-4
SEED = 42


class DistillationLoss(nn.Module):
    """软损失（KL）+ 硬损失（交叉熵），alpha 为软损失权重。"""

    def __init__(self, temperature=4.0, alpha=0.7):
        super().__init__()
        if not 0.0 <= alpha <= 1.0:
            raise ValueError("alpha 应取 0~1 之间（软损失权重）")
        self.temperature = temperature
        self.alpha = alpha
        self.kl_div = nn.KLDivLoss(reduction="batchmean")
        self.ce_loss = nn.CrossEntropyLoss()

    def forward(self, student_logits, teacher_logits, labels):
        student_soft = F.log_softmax(student_logits / self.temperature, dim=1)
        teacher_soft = F.softmax(teacher_logits / self.temperature, dim=1)
        soft_loss = self.kl_div(student_soft, teacher_soft) * (self.temperature ** 2)
        hard_loss = self.ce_loss(student_logits, labels)
        total_loss = self.alpha * soft_loss + (1.0 - self.alpha) * hard_loss
        return total_loss, soft_loss, hard_loss


def load_teacher(path, device):
    if not os.path.exists(path):
        print(f"错误：未找到教师模型 {path}")
        print("请先运行 python train_cnn.py 训练教师模型")
        sys.exit(1)
    checkpoint = torch.load(path, map_location=device, weights_only=False)
    if not isinstance(checkpoint, dict) or "model_state_dict" not in checkpoint:
        print(f"错误：{path} 不是有效 checkpoint（缺少 model_state_dict）")
        sys.exit(1)
    class_names = checkpoint.get("class_names")
    if not class_names:
        print(f"错误：{path} 缺少 class_names，请用 train_cnn.py 重新训练")
        sys.exit(1)
    model_img_size = checkpoint.get("img_size", IMG_SIZE)
    if model_img_size != IMG_SIZE:
        print(f"错误：教师模型输入尺寸为 {model_img_size}，与当前 IMG_SIZE={IMG_SIZE} 不一致")
        sys.exit(1)

    model = FruitCNN(num_classes=len(class_names))
    model.load_state_dict(checkpoint["model_state_dict"])
    model.to(device)
    model.eval()
    for param in model.parameters():
        param.requires_grad = False  # 冻结教师，只做推理
    print(f"教师模型已加载：{path}")
    print(f"类别：{class_names}")
    if checkpoint.get("best_accuracy") is not None:
        print(f"教师训练时记录的最好测试准确率：{checkpoint['best_accuracy'] * 100:.2f}%")
    return model, list(class_names)


def evaluate(model, loader, device, desc="Eval"):
    model.eval()
    correct, total = 0, 0
    with torch.no_grad():
        for images, labels in tqdm(loader, desc=desc, leave=False):
            images, labels = images.to(device), labels.to(device)
            preds = model(images).argmax(dim=1)
            correct += (preds == labels).sum().item()
            total += labels.size(0)
    return correct / total if total else 0.0


def train_one_epoch(student, teacher, loader, criterion, optimizer, device, desc):
    student.train()
    teacher.eval()
    total_loss, correct, total = 0.0, 0, 0
    for images, labels in tqdm(loader, desc=desc, leave=False):
        images, labels = images.to(device), labels.to(device)
        with torch.no_grad():
            teacher_logits = teacher(images)  # 教师前向不建计算图
        student_logits = student(images)
        loss, _, _ = criterion(student_logits, teacher_logits, labels)
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()

        total_loss += loss.item() * images.size(0)
        correct += (student_logits.argmax(dim=1) == labels).sum().item()
        total += labels.size(0)
    return total_loss / total, correct / total


def main():
    random.seed(SEED)
    torch.manual_seed(SEED)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"使用计算设备：{device}")

    teacher, teacher_classes = load_teacher(MODEL_PATH, device)
    train_loader, test_loader, data_classes, _ = build_loaders()
    if list(data_classes) != teacher_classes:
        print("错误：数据集类别与教师模型的 class_names 不一致")
        print("数据集：", list(data_classes))
        print("教师  ：", teacher_classes)
        print("请重新运行 split_data.py 或重新训练教师模型")
        sys.exit(1)

    teacher_acc = evaluate(teacher, test_loader, device, desc="教师基线评估")
    print(f"教师模型在测试集上的准确率：{teacher_acc:.4f} ({teacher_acc * 100:.2f}%)")

    student = FruitCNN(num_classes=len(teacher_classes)).to(device)
    criterion = DistillationLoss(temperature=TEMPERATURE, alpha=ALPHA)
    optimizer = optim.Adam(student.parameters(), lr=LR, weight_decay=WEIGHT_DECAY)
    scheduler = optim.lr_scheduler.StepLR(optimizer, step_size=5, gamma=0.8)

    os.makedirs(os.path.dirname(STUDENT_PATH), exist_ok=True)
    best_acc, best_epoch = 0.0, 0
    history = {"train_loss": [], "train_acc": [], "test_acc": []}

    print(f"开始蒸馏训练：T={TEMPERATURE}，alpha={ALPHA}，epochs={EPOCHS}")
    for epoch in range(EPOCHS):
        train_loss, train_acc = train_one_epoch(
            student, teacher, train_loader, criterion, optimizer, device,
            desc=f"Epoch {epoch + 1}/{EPOCHS} [Distill]",
        )
        test_acc = evaluate(student, test_loader, device,
                            desc=f"Epoch {epoch + 1}/{EPOCHS} [Test]")
        scheduler.step()

        history["train_loss"].append(train_loss)
        history["train_acc"].append(train_acc)
        history["test_acc"].append(test_acc)
        print(f"Epoch {epoch + 1} 总结：")
        print(f"平均训练损失：{train_loss:.4f}")
        print(f"学生模型训练准确率：{train_acc:.4f} ({train_acc * 100:.2f}%)")
        print(f"学生模型测试准确率：{test_acc:.4f} ({test_acc * 100:.2f}%)")
        print(f"教师模型基准准确率：{teacher_acc:.4f} ({teacher_acc * 100:.2f}%)")

        if test_acc > best_acc:
            best_acc, best_epoch = test_acc, epoch + 1
            torch.save({
                "epoch": best_epoch,
                "model_state_dict": student.state_dict(),
                "best_test_acc": best_acc,
                "class_names": teacher_classes,
                "temperature": TEMPERATURE,
                "alpha": ALPHA,
                "teacher_acc": teacher_acc,
                "img_size": IMG_SIZE,
                "epochs": EPOCHS,
                "history": history,
            }, STUDENT_PATH)
            print(f"✅ 最优模型已保存（第 {best_epoch} 轮，测试准确率：{best_acc:.4f}）")

    if best_acc == 0.0:
        print("警告：训练过程中没有保存任何模型，请检查数据与损失函数")
        return
    print(f"蒸馏完成：最优第 {best_epoch} 轮，学生 {best_acc * 100:.2f}% | 教师 {teacher_acc * 100:.2f}%")
    print(f"蒸馏模型保存路径：{STUDENT_PATH}")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n训练已手动中断")
    except Exception as e:
        print(f"\n蒸馏训练失败：{type(e).__name__}: {e}")
        raise
