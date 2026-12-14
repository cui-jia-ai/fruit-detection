# -*- coding: utf-8 -*-
"""步骤七：集成预测界面（教师模型 + 蒸馏学生模型）

运行：python ensemble_predictor.py
前置：models/fruit_classification_model.pth 与 models/distilled_fruit_model.pth 都存在

三种模式：
1. 集成模型：教师与学生 logits 取平均后再 softmax；
2. 教师模型：只用教师；
3. 学生模型：只用蒸馏学生。
"""
import os
import queue
import threading
import tkinter as tk
from tkinter import filedialog, messagebox

import cv2
import torch
import torch.nn.functional as F
from PIL import Image, ImageTk
from torchvision import transforms

from classifier_camera_ui import create_camera
from classifier_ui import ask_login
from model_zoo import MEAN, STD, build_model, input_size, normalize_name

TEACHER_PATH = "./models/fruit_classification_model.pth"
STUDENT_PATH = "./models/distilled_fruit_model.pth"

IMG_SIZE = 128
PREVIEW_W = 700
PREVIEW_H = 380
REFRESH_MS = 30


def build_transform(img_size=IMG_SIZE):
    """各模型的输入尺寸可能不同，预处理必须按各自的尺寸构建。"""
    return transforms.Compose([
        transforms.Resize((img_size, img_size)),
        transforms.ToTensor(),
        transforms.Normalize(mean=MEAN, std=STD),
    ])


MODE_ENSEMBLE = "集成模型"
MODE_TEACHER = "教师模型"
MODE_STUDENT = "学生模型"


def load_single_model(path, device):
    """返回 (model, class_names, accuracy, img_size, error_message)。"""
    if not os.path.exists(path):
        return None, [], None, IMG_SIZE, f"未找到模型文件：{path}"
    try:
        checkpoint = torch.load(path, map_location=device, weights_only=False)
    except Exception as e:
        return None, [], None, IMG_SIZE, f"模型文件损坏或无权限读取：{path}（{e}）"
    if not isinstance(checkpoint, dict) or "model_state_dict" not in checkpoint:
        return None, [], None, IMG_SIZE, f"{path} 不是有效 checkpoint（缺少 model_state_dict）"
    class_names = checkpoint.get("class_names")
    if not class_names:
        return None, [], None, IMG_SIZE, f"{path} 缺少 class_names，请重新训练"

    # 结构名与输入尺寸都从 checkpoint 读取，兼容自建 CNN / ResNet18 / AlexNet
    model_name = normalize_name(checkpoint.get("model_name"))
    img_size = checkpoint.get("img_size", input_size(model_name))
    try:
        model = build_model(model_name, len(class_names))
        model.load_state_dict(checkpoint["model_state_dict"])
        model.to(device)
        model.eval()
    except Exception as e:
        return None, [], None, img_size, f"{os.path.basename(path)} 加载失败（结构不匹配）：{e}"

    accuracy = checkpoint.get(
        "best_test_acc", checkpoint.get("best_accuracy", checkpoint.get("final_accuracy"))
    )
    return model, list(class_names), accuracy, img_size, ""


def load_ensemble_models(teacher_path=TEACHER_PATH, student_path=STUDENT_PATH):
    """返回 (teacher, student, class_names, info, error_message)。"""
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    teacher, teacher_classes, teacher_acc, teacher_size, teacher_err = load_single_model(teacher_path, device)
    student, student_classes, student_acc, student_size, student_err = load_single_model(student_path, device)
    info = {"device": device, "teacher_acc": teacher_acc, "student_acc": student_acc,
            "teacher_size": teacher_size, "student_size": student_size}

    errors = [e for e in (teacher_err, student_err) if e]
    if errors:
        return None, None, [], info, "\n".join(errors)
    # 类别顺序必须一致，否则同一索引在两边代表不同水果，集成结果必错
    if len(teacher_classes) != len(student_classes):
        return None, None, [], info, (
            f"类别数不一致：教师 {len(teacher_classes)} 类 / 学生 {len(student_classes)} 类"
        )
    if teacher_classes != student_classes:
        return None, None, [], info, (
            f"类别顺序不一致：\n教师：{teacher_classes}\n学生：{student_classes}"
        )
    return teacher, student, teacher_classes, info, ""


class EnsembleClassifierApp:
    def __init__(self, root, teacher, student, class_names, info, error_message):
        self.root = root
        self.teacher = teacher
        self.student = student
        self.class_names = class_names
        self.info = info or {}
        self.device = self.info.get("device", torch.device("cpu"))

        self.cap = None
        self.is_camera_open = False
        self.camera_thread = None
        self.frame_queue = queue.Queue(maxsize=1)
        self.current_frame = None
        self.current_image = None

        root.title("水果图像分类系统 · 集成预测")
        root.resizable(False, False)
        root.geometry(f"{PREVIEW_W + 60}x690")
        root.protocol("WM_DELETE_WINDOW", self.on_close)

        tk.Label(root, text="水果图像分类系统 · 集成预测",
                 font=("Microsoft YaHei", 18, "bold")).pack(pady=(12, 2))
        tk.Label(root, text="教师模型 + 蒸馏学生模型，可选单模型或集成推理",
                 fg="gray", font=("Microsoft YaHei", 10)).pack()

        self.preview_frame = tk.Frame(root, width=PREVIEW_W, height=PREVIEW_H, bg="black")
        self.preview_frame.pack(pady=8)
        self.preview_frame.pack_propagate(False)

        self.display_label = tk.Label(self.preview_frame,
                                      text="请选择本地图片或打开摄像头",
                                      bg="black", fg="#9aa0a6",
                                      font=("Microsoft YaHei", 12), justify=tk.CENTER)
        self.display_label.pack(expand=True, fill="both")

        mode_frame = tk.Frame(root)
        mode_frame.pack(pady=2)
        tk.Label(mode_frame, text="预测模式：", font=("Microsoft YaHei", 10)).pack(side=tk.LEFT)
        self.mode_var = tk.StringVar(value=MODE_ENSEMBLE)
        for mode in (MODE_ENSEMBLE, MODE_TEACHER, MODE_STUDENT):
            tk.Radiobutton(mode_frame, text=mode, variable=self.mode_var, value=mode,
                           font=("Microsoft YaHei", 10)).pack(side=tk.LEFT, padx=6)

        ctrl = tk.Frame(root)
        ctrl.pack(pady=4)
        self.open_btn = tk.Button(ctrl, text="打开摄像头", width=12,
                                  font=("Microsoft YaHei", 10), command=self.open_camera)
        self.open_btn.grid(row=0, column=0, padx=4)
        self.close_btn = tk.Button(ctrl, text="关闭摄像头", width=12,
                                   font=("Microsoft YaHei", 10), state=tk.DISABLED,
                                   command=self.close_camera)
        self.close_btn.grid(row=0, column=1, padx=4)
        self.local_btn = tk.Button(ctrl, text="选择本地图片", width=12,
                                   font=("Microsoft YaHei", 10), command=self.select_local_image)
        self.local_btn.grid(row=0, column=2, padx=4)
        self.predict_btn = tk.Button(ctrl, text="执行预测", width=12,
                                     font=("Microsoft YaHei", 10, "bold"),
                                     bg="#1a73e8", fg="white", command=self.predict_button_click)
        self.predict_btn.grid(row=0, column=3, padx=4)

        self.result_label = tk.Label(root, text="", font=("Microsoft YaHei", 15, "bold"),
                                     fg="#188038", wraplength=PREVIEW_W, justify=tk.CENTER)
        self.result_label.pack(pady=(8, 0))
        self.detail_label = tk.Label(root, text="", font=("Microsoft YaHei", 10),
                                     fg="#5f6368", wraplength=PREVIEW_W, justify=tk.CENTER)
        self.detail_label.pack(pady=4)

        self.info_label = tk.Label(root, text="", font=("Microsoft YaHei", 9), fg="gray",
                                   justify=tk.CENTER)
        self.info_label.pack(side=tk.BOTTOM, pady=8)

        if teacher is None or student is None:
            self.result_label.config(text=error_message, fg="#d93025",
                                     font=("Microsoft YaHei", 11))
            self.predict_btn.config(state=tk.DISABLED)
            self.info_label.config(text="需要先完成教师训练（步骤三）与蒸馏训练（步骤六）")
        else:
            status = [f"类别：{' / '.join(class_names)}"]
            if self.info.get("teacher_acc") is not None:
                status.append(f"教师准确率：{self.info['teacher_acc'] * 100:.2f}%")
            if self.info.get("student_acc") is not None:
                status.append(f"学生准确率：{self.info['student_acc'] * 100:.2f}%")
            self.info_label.config(text="　|　".join(status))

    # ---------- 摄像头 ----------
    def open_camera(self):
        if self.is_camera_open:
            return
        self.display_label.config(text="正在打开摄像头…")
        self.root.update_idletasks()
        cap = create_camera(0)
        if cap is None:
            self.display_label.config(text="摄像头打开失败\n请检查占用、隐私权限或换序号")
            messagebox.showerror(
                "摄像头打开失败",
                "无法打开摄像头：\n"
                "1. 关闭微信/钉钉/相机等占用摄像头的程序；\n"
                "2. Windows 设置 → 隐私 → 相机 → 允许桌面应用访问；\n"
                "3. 如果笔记本 0 号是红外摄像头，请在步骤五的界面里换序号测试；\n"
                "4. 更新摄像头驱动。",
            )
            return
        self.cap = cap
        self.is_camera_open = True
        self.open_btn.config(state=tk.DISABLED)
        self.close_btn.config(state=tk.NORMAL)
        self.camera_thread = threading.Thread(target=self.camera_loop, daemon=True)
        self.camera_thread.start()
        self.update_camera_display()

    def camera_loop(self):
        """子线程只读帧入队，不操作任何 Tk 控件。"""
        while self.is_camera_open and self.cap is not None:
            try:
                ret, frame = self.cap.read()
            except Exception:
                ret, frame = False, None
            if not ret:
                self.is_camera_open = False
                if self.cap is not None:
                    self.cap.release()
                    self.cap = None
                try:
                    self.root.after(0, self.reset_camera_ui)
                except tk.TclError:
                    pass
                break
            self.current_frame = frame
            try:
                resized = cv2.resize(frame, (PREVIEW_W, PREVIEW_H))
                self.frame_queue.put_nowait(resized)
            except queue.Full:
                try:
                    self.frame_queue.get_nowait()
                    self.frame_queue.put_nowait(resized)
                except (queue.Empty, queue.Full):
                    pass

    def update_camera_display(self):
        if not self.is_camera_open:
            return
        try:
            frame = self.frame_queue.get_nowait()
            img_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            photo = ImageTk.PhotoImage(image=Image.fromarray(img_rgb))
            self.display_label.config(image=photo, text="")
            self.display_label.photo = photo
        except queue.Empty:
            pass
        except Exception as e:
            self.result_label.config(text=f"画面显示异常：{e}", fg="#d93025")
        self.root.after(REFRESH_MS, self.update_camera_display)

    def close_camera(self):
        if not self.is_camera_open and self.cap is None:
            return
        self.is_camera_open = False
        if self.cap is not None:
            self.cap.release()
            self.cap = None
        self.current_frame = None
        self.reset_camera_ui()

    def reset_camera_ui(self):
        self.is_camera_open = False
        self.open_btn.config(state=tk.NORMAL)
        self.close_btn.config(state=tk.DISABLED)
        self.display_label.config(image="", text="请选择本地图片或打开摄像头")
        self.display_label.photo = None

    # ---------- 预测 ----------
    def select_local_image(self):
        path = filedialog.askopenfilename(
            title="选择水果图片",
            filetypes=[("图片文件", "*.jpg *.jpeg *.png *.bmp *.webp *.gif"), ("所有文件", "*.*")],
        )
        if not path:
            return
        try:
            image = Image.open(path).convert("RGB")
        except Exception as e:
            messagebox.showerror("打开失败", f"无法读取该图片：\n{e}")
            return
        self.current_image = image
        preview = image.copy()
        preview.thumbnail((PREVIEW_W, PREVIEW_H))
        photo = ImageTk.PhotoImage(preview)
        self.display_label.config(image=photo, text="")
        self.display_label.photo = photo
        if self.teacher is not None and self.student is not None:
            self._predict(image, "本地图片")

    def predict_button_click(self):
        if self.teacher is None or self.student is None:
            messagebox.showwarning("提示", "模型未加载，无法预测")
            return
        if self.is_camera_open and self.current_frame is not None:
            image = Image.fromarray(cv2.cvtColor(self.current_frame, cv2.COLOR_BGR2RGB))
            self._predict(image, "摄像头画面")
        elif self.current_image is not None:
            self._predict(self.current_image, "本地图片")
        else:
            messagebox.showwarning("提示", "请先选择本地图片或打开摄像头！")

    def _predict(self, image, source):
        mode = self.mode_var.get()
        rgb = image.convert("RGB")
        # 教师与学生可能不是同一种网络（输入尺寸不同），各按自己的尺寸预处理
        tensor_teacher = build_transform(self.info.get("teacher_size", IMG_SIZE))(rgb).unsqueeze(0).to(self.device)
        tensor_student = build_transform(self.info.get("student_size", IMG_SIZE))(rgb).unsqueeze(0).to(self.device)
        try:
            with torch.no_grad():
                if mode == MODE_TEACHER:
                    logits = self.teacher(tensor_teacher)
                elif mode == MODE_STUDENT:
                    logits = self.student(tensor_student)
                else:
                    # 先平均 logits，再 softmax（不是两个概率取平均）
                    logits = (self.teacher(tensor_teacher) + self.student(tensor_student)) / 2.0
                probs = F.softmax(logits, dim=1)[0]
        except Exception as e:
            self.result_label.config(text=f"预测失败：{e}", fg="#d93025")
            self.detail_label.config(text="")
            return

        values, indices = torch.topk(probs, min(3, len(self.class_names)))
        results = [(self.class_names[i.item()], v.item() * 100) for v, i in zip(values, indices)]
        name, confidence = results[0]
        self.result_label.config(
            text=f"预测结果：{name}（{confidence:.2f}%）　|　{mode}", fg="#188038"
        )
        lines = [f"{i + 1}. {cls}：{prob:.2f}%" for i, (cls, prob) in enumerate(results)]
        self.detail_label.config(text=f"来源：{source}　Top-3：\n" + "　".join(lines))

    # ---------- 退出 ----------
    def on_close(self):
        self.is_camera_open = False
        if self.cap is not None:
            self.cap.release()
            self.cap = None
        self.root.destroy()


def main():
    if not ask_login():
        print("未登录，程序退出")
        return
    teacher, student, class_names, info, error_message = load_ensemble_models()
    root = tk.Tk()
    EnsembleClassifierApp(root, teacher, student, class_names, info, error_message)
    root.mainloop()


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"集成界面启动失败：{type(e).__name__}: {e}")
        raise
