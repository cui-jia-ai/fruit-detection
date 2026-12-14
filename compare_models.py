# -*- coding: utf-8 -*-
"""步骤八：三种模型对比（自建 CNN / ResNet18 / AlexNet）

运行：python compare_models.py
输出：控制台对比表、models_comparison.png（对比图）、models_comparison.csv（数据表）

指标：测试集准确率、逐类准确率、参数量、权重体积、单张图片推理耗时。
只对比已经训练出权重文件的模型，缺哪个就跳过哪个。
"""
import csv
import os
import time

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import torch
from torch.utils.data import DataLoader
from torchvision import transforms

from model_zoo import (
    MEAN, STD, build_model, input_size, normalize_name, MODEL_ENTRIES,
)
from train_cnn import TEST_DIR, SafeImageFolder

BATCH_SIZE = 16
WARMUP_RUNS = 3      # 预热次数，避免第一次推理把耗时算高
BENCH_RUNS = 20      # 正式计时的平均次数
CHART_PATH = "models_comparison.png"
CSV_PATH = "models_comparison.csv"

# 与答辩 PPT 一致的配色，5 个模型各一种
COLORS = {"primary": "#2C5F2D", "secondary": "#97BC62", "accent": "#C1440E",
          "text": "#2C5F2D", "grid": "#D9D9D9"}
PALETTE = ["#2C5F2D", "#97BC62", "#C1440E", "#3D5A80", "#7B4B94"]


def count_params(model):
    return sum(p.numel() for p in model.parameters())


def file_size_mb(path):
    return os.path.getsize(path) / (1024 ** 2)


def build_test_loader(img_size):
    transform = transforms.Compose([
        transforms.Resize((img_size, img_size)),
        transforms.ToTensor(),
        transforms.Normalize(mean=MEAN, std=STD),
    ])
    dataset = SafeImageFolder(TEST_DIR, transform)
    loader = DataLoader(dataset, batch_size=BATCH_SIZE, shuffle=False, num_workers=0)
    return dataset, loader


def evaluate(model, loader, class_names, device):
    """返回 (总体准确率, 逐类准确率字典, 样本数)。"""
    model.eval()
    correct, total = 0, 0
    class_correct = {name: 0 for name in class_names}
    class_total = {name: 0 for name in class_names}
    with torch.no_grad():
        for images, labels in loader:
            preds = model(images.to(device)).argmax(dim=1)
            correct += (preds == labels.to(device)).sum().item()
            total += labels.size(0)
            for pred, label in zip(preds.tolist(), labels.tolist()):
                name = class_names[label]
                class_total[name] += 1
                if pred == label:
                    class_correct[name] += 1
    overall = correct / total if total else 0.0
    per_class = {
        name: (class_correct[name] / class_total[name] if class_total[name] else 0.0)
        for name in class_names
    }
    return overall, per_class, total


def benchmark(model, img_size, device):
    """单张图片平均推理耗时（毫秒）。"""
    model.eval()
    dummy = torch.randn(1, 3, img_size, img_size).to(device)
    with torch.no_grad():
        for _ in range(WARMUP_RUNS):
            model(dummy)
        start = time.perf_counter()
        for _ in range(BENCH_RUNS):
            model(dummy)
        return (time.perf_counter() - start) / BENCH_RUNS * 1000


def load_and_eval(arch, label, path, device):
    if not os.path.exists(path):
        print(f"跳过 {label}：未找到权重 {path}")
        return None
    checkpoint = torch.load(path, map_location=device, weights_only=False)
    class_names = checkpoint.get("class_names")
    if not class_names:
        print(f"跳过 {label}：checkpoint 缺少 class_names")
        return None

    real_name = normalize_name(checkpoint.get("model_name", arch))
    img_size = checkpoint.get("img_size", input_size(real_name))
    model = build_model(real_name, len(class_names)).to(device)
    model.load_state_dict(checkpoint["model_state_dict"])
    model.eval()

    dataset, loader = build_test_loader(img_size)
    overall, per_class, total = evaluate(model, loader, class_names, device)
    return {
        "name": real_name,
        "label": label,
        "params": count_params(model),
        "size_mb": file_size_mb(path),
        "accuracy": overall,
        "per_class": per_class,
        "infer_ms": benchmark(model, img_size, device),
        "img_size": img_size,
        "epochs": checkpoint.get("epochs"),
        "pretrained": checkpoint.get("pretrained", False),
        "samples": total,
    }


def print_table(results):
    print()
    print(f"测试集样本数：{results[0]['samples']} 张（各模型一致）")
    print("-" * 92)
    print(f"{'模型':<12}{'输入':<8}{'参数量':>12}{'权重':>10}{'测试准确率':>12}{'单张推理':>12}")
    print("-" * 92)
    for r in results:
        print(f"{r['label']:<12}{r['img_size']:<8}{r['params']:>12,}"
              f"{r['size_mb']:>9.1f}M{r['accuracy'] * 100:>11.2f}%{r['infer_ms']:>10.1f}ms")
    print("-" * 92)

    classes = list(results[0]["per_class"].keys())
    print("逐类准确率：")
    print(f"{'模型':<12}" + "".join(f"{c:>9}" for c in classes))
    for r in results:
        print(f"{r['label']:<12}" + "".join(f"{r['per_class'][c] * 100:>8.1f}%" for c in classes))
    print()


def save_csv(results):
    classes = list(results[0]["per_class"].keys())
    with open(CSV_PATH, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["模型", "输入尺寸", "参数量", "权重体积(MB)", "测试准确率(%)",
                         "单张推理耗时(ms)", "训练轮次", "预训练"]
                        + [f"{c}准确率(%)" for c in classes])
        for r in results:
            writer.writerow([r["label"], r["img_size"], r["params"], f"{r['size_mb']:.2f}",
                             f"{r['accuracy'] * 100:.2f}", f"{r['infer_ms']:.2f}",
                             r["epochs"], "是" if r["pretrained"] else "否"]
                            + [f"{r['per_class'][c] * 100:.2f}" for c in classes])
    print(f"对比数据已保存：{CSV_PATH}")


def save_chart(results):
    try:
        plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
        plt.rcParams["axes.unicode_minus"] = False

        labels = [r["label"] for r in results]
        palette = PALETTE[:len(results)]

        fig, axes = plt.subplots(1, 3, figsize=(16, 4.4))

        # 左：测试准确率
        accs = [r["accuracy"] * 100 for r in results]
        bars = axes[0].bar(labels, accs, color=palette, width=0.55)
        axes[0].set_title("测试集准确率（%）", fontsize=12, fontweight="bold")
        axes[0].set_ylim(0, 100)
        for bar, value in zip(bars, accs):
            axes[0].text(bar.get_x() + bar.get_width() / 2, value + 1.5,
                         f"{value:.2f}%", ha="center", fontsize=10)

        # 中：单张推理耗时
        times = [r["infer_ms"] for r in results]
        bars = axes[1].bar(labels, times, color=palette, width=0.55)
        axes[1].set_title("单张图片推理耗时（ms，CPU）", fontsize=12, fontweight="bold")
        for bar, value in zip(bars, times):
            axes[1].text(bar.get_x() + bar.get_width() / 2, value + max(times) * 0.02,
                         f"{value:.1f}", ha="center", fontsize=10)

        # 右：参数量
        params = [r["params"] / 1e6 for r in results]
        bars = axes[2].bar(labels, params, color=palette, width=0.55)
        axes[2].set_title("模型参数量（百万）", fontsize=12, fontweight="bold")
        for bar, value in zip(bars, params):
            axes[2].text(bar.get_x() + bar.get_width() / 2, value + max(params) * 0.02,
                         f"{value:.2f}M", ha="center", fontsize=10)

        for ax in axes:
            ax.spines["top"].set_visible(False)
            ax.spines["right"].set_visible(False)
            ax.grid(axis="y", color=COLORS["grid"], alpha=0.6, linestyle="--")
            ax.set_axisbelow(True)
            ax.tick_params(axis="x", labelsize=10)
            plt.setp(ax.get_xticklabels(), rotation=18, ha="right")

        fig.suptitle("水果图像分类模型对比", fontsize=14, fontweight="bold", color=COLORS["text"])
        fig.tight_layout()
        fig.savefig(CHART_PATH, dpi=150, bbox_inches="tight")
        plt.close(fig)
        print(f"对比图已保存：{CHART_PATH}")
    except Exception as e:
        print(f"绘制对比图失败：{e}")


def main():
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"使用计算设备：{device}")

    results = []
    for key, arch, label, path in MODEL_ENTRIES:
        result = load_and_eval(arch, label, path, device)
        if result:
            print(f"{result['label']} 评估完成：准确率 {result['accuracy'] * 100:.2f}%")
            results.append(result)

    if not results:
        print("没有任何可用的模型权重，请先运行 python train_cnn.py 训练模型")
        return

    print_table(results)
    save_csv(results)
    save_chart(results)


if __name__ == "__main__":
    main()
