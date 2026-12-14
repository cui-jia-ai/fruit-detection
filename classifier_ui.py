# -*- coding: utf-8 -*-
"""步骤四：图形界面版水果分类器（本地图片）

运行：python classifier_ui.py
账号：admin / 123456（可在 user_info.txt 中修改）
"""
import os
import re
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import torch
from PIL import Image, ImageTk
from torchvision import transforms

from model_zoo import (
    MEAN, STD, build_model, input_size, normalize_name,
    KEY_TO_LABEL, KEY_TO_PATH, LABEL_TO_KEY, UI_LABELS,
)

MODEL_PATH = KEY_TO_PATH["cnn"]
USER_FILE = "user_info.txt"
IMG_SIZE = input_size("cnn")
DEFAULT_USERS = {"admin": "123456", "user": "123456"}
FALLBACK_CLASSES = ["桃子", "苹果", "荔枝", "香蕉"]


def key_for_path(path):
    """根据权重文件路径反查模型条目 key（区分 ResNet50 的两种训练方式）。"""
    norm = os.path.normpath(path or "")
    for key, p in KEY_TO_PATH.items():
        if os.path.normpath(p) == norm:
            return key
    return "cnn"


def center_window(window, width, height):
    """把窗口放到屏幕中间偏上，避免出现在屏幕外。"""
    window.update_idletasks()
    screen_w = window.winfo_screenwidth()
    screen_h = window.winfo_screenheight()
    x = max((screen_w - width) // 2, 0)
    y = max((screen_h - height) // 3, 0)
    window.geometry(f"{width}x{height}+{x}+{y}")

# 推理预处理必须与训练时的测试集预处理完全一致，输入尺寸随模型变化
def build_transform(img_size=IMG_SIZE):
    return transforms.Compose([
        transforms.Resize((img_size, img_size)),
        transforms.ToTensor(),
        transforms.Normalize(mean=MEAN, std=STD),
    ])


PREDICT_TRANSFORM = build_transform(IMG_SIZE)  # 兼容旧调用，实际推理按模型尺寸现取


# 自建 CNN / ResNet18 / AlexNet 的结构统一由 model_zoo.build_model 构建


def load_users(path=USER_FILE):
    """读取账号文件，兼容 admin:123456 / admin / 123456 / admin 123456 三种写法。"""
    users = {}
    if not os.path.exists(path):
        return dict(DEFAULT_USERS)
    try:
        with open(path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                parts = re.split(r"[:/\s]+", line, maxsplit=1)
                if len(parts) == 2 and parts[0] and parts[1]:
                    users[parts[0]] = parts[1]
    except Exception as e:
        print(f"读取账号文件失败（{e}），使用默认账号")
        return dict(DEFAULT_USERS)
    # 账号文件里一条有效记录都没有时，退回默认账号，保证界面可用
    return users or dict(DEFAULT_USERS)


def load_model(model_path=None, model_name=None):
    """返回 (model, device, class_names, info, error_message)。

    model_name 不传时读取 checkpoint 里记录的网络结构名；
    旧权重没有这个字段，按自建 CNN 处理。
    """
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model_path = model_path or MODEL_PATH
    info = {"path": model_path, "accuracy": None, "epochs": None,
            "img_size": IMG_SIZE, "model_name": normalize_name(model_name)}

    def fail(message):
        return None, device, list(FALLBACK_CLASSES), info, message

    if not os.path.exists(model_path):
        return fail(f"未找到模型文件：{model_path}\n请先运行 python train_cnn.py 训练模型")
    try:
        checkpoint = torch.load(model_path, map_location=device, weights_only=False)
    except Exception as e:
        return fail(f"模型文件损坏或无权限读取：{e}")

    if not isinstance(checkpoint, dict) or "model_state_dict" not in checkpoint:
        return fail(
            "模型文件格式不支持（缺少 model_state_dict / class_names）\n"
            "请重新运行 python train_cnn.py 生成新模型"
        )

    class_names = checkpoint.get("class_names")
    if not class_names:
        return fail("模型文件缺少类别信息 class_names，请重新训练")

    # 网络结构与输入尺寸都从 checkpoint 读取，界面不必写死某一种模型
    info["model_name"] = normalize_name(checkpoint.get("model_name", model_name))
    info["img_size"] = checkpoint.get("img_size", input_size(info["model_name"]))
    info["accuracy"] = checkpoint.get("best_accuracy", checkpoint.get("final_accuracy"))
    info["epochs"] = checkpoint.get("epochs")
    info["pretrained"] = checkpoint.get("pretrained", False)

    try:
        model = build_model(info["model_name"], len(class_names))
        model.load_state_dict(checkpoint["model_state_dict"])
        model.to(device)
        model.eval()
        return model, device, class_names, info, ""
    except Exception as e:
        return fail(f"模型加载失败（结构不匹配）：{e}")


def predict_topk(model, device, class_names, image, k=3, img_size=IMG_SIZE):
    """返回按概率从高到低排序的 [(类别名, 置信度百分比), ...]。"""
    if model is None:
        raise RuntimeError("模型未加载，无法预测")
    tensor = build_transform(img_size)(image.convert("RGB")).unsqueeze(0).to(device)
    with torch.no_grad():
        probs = torch.softmax(model(tensor), dim=1)[0]
    top_k = min(k, len(class_names))
    values, indices = torch.topk(probs, top_k)
    results = []
    for value, index in zip(values.tolist(), indices.tolist()):
        if index >= len(class_names):
            raise RuntimeError(f"模型输出类别索引 {index} 超出类别列表长度 {len(class_names)}")
        results.append((class_names[index], round(value * 100, 2)))
    return results


def predict_image(model, device, class_names, image, img_size=IMG_SIZE):
    """输入 PIL 图片，返回 (类别名, 置信度百分比)。"""
    return predict_topk(model, device, class_names, image, k=1, img_size=img_size)[0]


def ask_login():
    """登录窗口，返回是否登录成功。"""
    users = load_users()
    result = {"ok": False}

    root = tk.Tk()
    root.title("水果图像分类系统 - 登录")
    root.resizable(False, False)
    center_window(root, 380, 240)

    tk.Label(root, text="水果图像分类系统", font=("Microsoft YaHei", 16, "bold")).pack(pady=15)
    form = tk.Frame(root)
    form.pack()

    tk.Label(form, text="用户名：", font=("Microsoft YaHei", 11)).grid(row=0, column=0, pady=6, sticky="e")
    entry_user = tk.Entry(form, font=("Microsoft YaHei", 11), width=18)
    entry_user.grid(row=0, column=1, pady=6)
    entry_user.insert(0, "admin")

    tk.Label(form, text="密　码：", font=("Microsoft YaHei", 11)).grid(row=1, column=0, pady=6, sticky="e")
    entry_pwd = tk.Entry(form, font=("Microsoft YaHei", 11), width=18, show="*")
    entry_pwd.grid(row=1, column=1, pady=6)

    tip = tk.Label(root, text="默认账号 admin / 123456", fg="gray", font=("Microsoft YaHei", 9))
    tip.pack(pady=4)

    def do_login():
        username = entry_user.get().strip().lower()
        password = entry_pwd.get().strip()
        # 用户名忽略大小写，密码区分大小写
        if any(username == u.lower() and password == p for u, p in users.items()):
            result["ok"] = True
            root.destroy()
        else:
            messagebox.showerror("登录失败", "用户名或密码错误，请重新输入", parent=root)
            entry_pwd.delete(0, tk.END)
            entry_pwd.focus_set()

    tk.Button(root, text="登 录", width=14, bg="#4CAF50", fg="white",
              font=("Microsoft YaHei", 11, "bold"), command=do_login).pack(pady=8)
    root.bind("<Return>", lambda event: do_login())
    root.bind("<Escape>", lambda event: root.destroy())
    entry_pwd.focus_set()
    root.mainloop()
    return result["ok"]


class FruitClassifierApp:
    def __init__(self, root, model, device, class_names, info, error_message):
        self.root = root
        self.model = model
        self.device = device
        self.class_names = class_names
        self.info = info or {}
        self.model_name = self.info.get("model_name", "cnn")
        self.model_key = key_for_path(self.info.get("path", MODEL_PATH))
        self.img_size = self.info.get("img_size", IMG_SIZE)
        self.current_image = None
        self.current_path = ""

        self.root.title("水果图像分类系统")
        self.root.resizable(False, False)
        center_window(self.root, 680, 760)
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

        tk.Label(root, text="水果图像分类系统", font=("Microsoft YaHei", 20, "bold")).pack(pady=(16, 2))
        tk.Label(root, text="选择一张水果图片，模型会自动判断类别", fg="gray",
                 font=("Microsoft YaHei", 10)).pack()

        # 模型切换：各模型权重各自独立，选哪个就用哪个（含 ResNet50 两种训练方式）
        switch_row = tk.Frame(root)
        switch_row.pack(pady=(8, 0))
        tk.Label(switch_row, text="识别模型：", font=("Microsoft YaHei", 10)).pack(side=tk.LEFT)
        self.model_box = ttk.Combobox(switch_row, values=UI_LABELS,
                                      state="readonly", width=20, font=("Microsoft YaHei", 10))
        self.model_box.set(KEY_TO_LABEL.get(self.model_key, KEY_TO_LABEL["cnn"]))
        self.model_box.pack(side=tk.LEFT)
        self.model_box.bind("<<ComboboxSelected>>", self.switch_model)

        self.image_frame = tk.Frame(root, width=560, height=320, bg="#f5f5f5",
                                    relief="groove", bd=2)
        self.image_frame.pack(pady=10, padx=60)
        self.image_frame.pack_propagate(False)  # 固定图片显示区域大小

        self.image_label = tk.Label(self.image_frame, text="尚未选择图片\n点击下方按钮选择本地图片",
                                    bg="#f5f5f5", fg="#9aa0a6",
                                    font=("Microsoft YaHei", 11), justify=tk.CENTER)
        self.image_label.pack(expand=True, fill="both")

        btn_frame = tk.Frame(root)
        btn_frame.pack(pady=4)
        self.select_btn = tk.Button(btn_frame, text="选择水果图片", width=14,
                                    font=("Microsoft YaHei", 11), command=self.select_image)
        self.select_btn.grid(row=0, column=0, padx=10)
        self.predict_btn = tk.Button(btn_frame, text="开始预测", width=14,
                                     font=("Microsoft YaHei", 11, "bold"), bg="#1a73e8", fg="white",
                                     state=tk.DISABLED, command=self.predict)
        self.predict_btn.grid(row=0, column=1, padx=10)
        self.reset_btn = tk.Button(btn_frame, text="清 空", width=10,
                                   font=("Microsoft YaHei", 11), command=self.reset)
        self.reset_btn.grid(row=0, column=2, padx=10)

        result_frame = tk.Frame(root)
        result_frame.pack(pady=10)
        self.result_label = tk.Label(result_frame, text="", font=("Microsoft YaHei", 15, "bold"),
                                     fg="#188038", wraplength=560, justify=tk.CENTER)
        self.result_label.pack()
        self.detail_label = tk.Label(result_frame, text="", font=("Microsoft YaHei", 10),
                                     fg="#5f6368", wraplength=560, justify=tk.CENTER)
        self.detail_label.pack(pady=6)

        self.info_label = tk.Label(root, text="", font=("Microsoft YaHei", 9), fg="gray",
                                   justify=tk.CENTER)
        self.info_label.pack(side=tk.BOTTOM, pady=10)

        if model is None:
            self.result_label.config(text=error_message, fg="#d93025",
                                     font=("Microsoft YaHei", 11))
            self.info_label.config(text="界面可正常操作，但需要先训练出模型才能预测")
        else:
            self.info_label.config(text=self._status_text())

    def _status_text(self):
        status = [f"模型：{KEY_TO_LABEL.get(self.model_key, self.model_name)}"]
        if self.class_names:
            status.append(f"类别：{' / '.join(self.class_names)}")
        if self.info.get("accuracy") is not None:
            status.append(f"测试准确率：{self.info['accuracy'] * 100:.2f}%")
        if self.info.get("epochs"):
            status.append(f"训练轮次：{self.info['epochs']}")
        status.append(f"输入尺寸：{self.img_size}")
        return "　|　".join(status)

    def switch_model(self, event=None):
        """切换识别模型：重新加载对应权重，保持当前图片可再次预测。"""
        label = self.model_box.get()
        key = LABEL_TO_KEY.get(label, "cnn")
        model, device, class_names, info, error_message = load_model(KEY_TO_PATH[key], key)
        if model is None:
            messagebox.showerror("切换失败", error_message)
            self.model_box.set(KEY_TO_LABEL.get(self.model_key, KEY_TO_LABEL["cnn"]))
            return
        self.model, self.device, self.class_names = model, device, class_names
        self.info = info
        self.model_name = info["model_name"]
        self.model_key = key
        self.img_size = info["img_size"]
        self.result_label.config(text="")
        self.detail_label.config(text="")
        self.predict_btn.config(state=tk.NORMAL if self.current_image else tk.DISABLED)
        self.info_label.config(text=self._status_text())

    def select_image(self):
        path = filedialog.askopenfilename(
            title="选择水果图片",
            filetypes=[("图片文件", "*.jpg *.jpeg *.png *.bmp *.webp *.gif"), ("所有文件", "*.*")],
        )
        if not path:
            return
        try:
            image = Image.open(path).convert("RGB")
        except Exception as e:
            self.reset()
            messagebox.showerror("打开失败", f"无法读取该图片：\n{e}")
            return

        self.current_image = image
        self.current_path = path
        preview = image.copy()
        preview.thumbnail((540, 300))  # 等比缩放，避免撑爆显示区域
        try:
            photo = ImageTk.PhotoImage(preview)
        except Exception as e:
            self.reset()
            messagebox.showerror("显示失败", f"图片无法在界面中显示：\n{e}")
            return
        self.image_label.config(image=photo, text="")
        self.image_label.photo = photo  # 必须持有引用，否则图片会变空白
        self.predict_btn.config(state=tk.NORMAL if self.model else tk.DISABLED)
        self.result_label.config(text="")
        self.detail_label.config(text="")
        self.info_label.config(
            text=f"已选择：{os.path.basename(path)}　|　尺寸：{image.width}×{image.height}"
        )

    def predict(self):
        if self.model is None:
            self.result_label.config(text="模型未加载，无法预测", fg="#d93025")
            return
        if self.current_image is None:
            messagebox.showwarning("提示", "请先选择一张图片")
            return
        self.predict_btn.config(state=tk.DISABLED)
        self.root.update_idletasks()
        try:
            results = predict_topk(self.model, self.device, self.class_names,
                                   self.current_image, k=3, img_size=self.img_size)
        except Exception as e:
            self.result_label.config(text=f"预测失败：{e}", fg="#d93025")
            self.detail_label.config(text="")
            self.predict_btn.config(state=tk.NORMAL)
            return

        name, confidence = results[0]
        self.result_label.config(text=f"预测结果：{name}（{confidence:.2f}%）", fg="#188038")
        lines = [f"{i + 1}. {cls}：{prob:.2f}%" for i, (cls, prob) in enumerate(results)]
        self.detail_label.config(text="Top-3 概率：\n" + "\n".join(lines))
        self.predict_btn.config(state=tk.NORMAL)

    def reset(self):
        self.current_image = None
        self.current_path = ""
        self.image_label.config(image="", text="尚未选择图片\n点击下方按钮选择本地图片")
        self.image_label.photo = None
        self.predict_btn.config(state=tk.DISABLED)
        self.result_label.config(text="")
        self.detail_label.config(text="")
        if self.model is not None:
            self.info_label.config(text=self._status_text())

    def on_close(self):
        self.root.destroy()


def main():
    if not ask_login():
        print("未登录，程序退出")
        return
    model, device, class_names, info, error_message = load_model()
    root = tk.Tk()
    FruitClassifierApp(root, model, device, class_names, info, error_message)
    root.mainloop()


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"界面启动失败：{type(e).__name__}: {e}")
        raise
