import hashlib
import os
import random
import shutil
import sys

random.seed(42)

SOURCE_ROOT = "./fruit_images"
DEST_ROOT = "./fruit_images_split"
TRAIN_RATIO = 0.8

valid_exts = {".jpg", ".jpeg", ".png", ".bmp", ".webp", ".gif"}


def collect_images(src_dir):
    """收集图片，并按内容 MD5 去重，避免同一张图重复进入数据集。"""
    img_list = []
    seen = set()
    for name in sorted(os.listdir(src_dir)):
        full_path = os.path.join(src_dir, name)
        if not os.path.isfile(full_path):
            continue
        if os.path.splitext(name)[1].lower() not in valid_exts:
            continue
        try:
            with open(full_path, "rb") as f:
                digest = hashlib.md5(f.read()).hexdigest()
        except OSError as e:
            print(f"跳过无法读取的文件：{full_path}（{e}）")
            continue
        if digest in seen:
            continue
        seen.add(digest)
        img_list.append(full_path)
    return img_list


def split_one_class(class_name):
    src_dir = os.path.join(SOURCE_ROOT, class_name)
    train_dir = os.path.join(DEST_ROOT, "train", class_name)
    test_dir = os.path.join(DEST_ROOT, "test", class_name)
    os.makedirs(train_dir, exist_ok=True)
    os.makedirs(test_dir, exist_ok=True)

    img_list = collect_images(src_dir)
    random.shuffle(img_list)
    split_idx = int(len(img_list) * TRAIN_RATIO)
    train_imgs = img_list[:split_idx]
    test_imgs = img_list[split_idx:]

    for p in train_imgs:
        shutil.copy2(p, os.path.join(train_dir, os.path.basename(p)))
    for p in test_imgs:
        shutil.copy2(p, os.path.join(test_dir, os.path.basename(p)))
    return len(img_list), len(train_imgs), len(test_imgs)


if __name__ == "__main__":
    if not os.path.exists(SOURCE_ROOT):
        print(f"错误：找不到原始数据集目录 {SOURCE_ROOT}，请先运行爬虫脚本！")
        sys.exit(1)

    class_names = sorted(
        c for c in os.listdir(SOURCE_ROOT)
        if os.path.isdir(os.path.join(SOURCE_ROOT, c))
    )
    if not class_names:
        print(f"错误：{SOURCE_ROOT} 下没有任何类别文件夹，请先运行爬虫脚本！")
        sys.exit(1)

    # 关键：每次划分前清空旧结果，否则多次运行会累积文件，导致训练集/测试集出现重复图片
    if os.path.exists(DEST_ROOT):
        print(f"清理旧的划分目录：{DEST_ROOT}")
        shutil.rmtree(DEST_ROOT)

    print("==========开始划分训练集/测试集（8:2）==========")
    total_all = 0
    total_train = 0
    total_test = 0
    for cls in class_names:
        total, tr, te = split_one_class(cls)
        print(f"🍎「{cls}」：总{total}张 → 训练集{tr}张 | 测试集{te}张")
        total_all += total
        total_train += tr
        total_test += te

    if total_all == 0:
        print("错误：没有找到任何有效图片，请检查图片后缀与文件完整性")
        sys.exit(1)

    print("==========数据集划分完成==========")
    print(f"📊整体统计：共{total_all}张 | 训练集{total_train}张 | 测试集{total_test}张")
