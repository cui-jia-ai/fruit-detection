# -*- coding: utf-8 -*-
"""步骤五：摄像头版水果分类器

运行：python classifier_camera_ui.py
账号：admin / 123456（与图片版一致，读取 user_info.txt）

要点（来自开发文档 5.4）：
1. 子线程只读帧、只往容量为 1 的队列里放，绝不碰 Tk 控件；
2. PhotoImage 必须在主线程创建，否则画面全黑；
3. OpenCV 的 BGR 必须转成 RGB 再送 PIL / 模型；
4. 关闭窗口要 release 摄像头，否则下次打不开；
5. 摄像头后端 DSHOW 优先、MSMF 兜底，并预热丢帧解决 E_PENDING 报错。
"""
import os
import queue
import threading
import time
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import cv2
from PIL import Image, ImageTk

from classifier_ui import ask_login, load_model, predict_topk

PREVIEW_W = 700
PREVIEW_H = 400
REFRESH_MS = 30  # ≈33 FPS


def create_camera(index=0, width=PREVIEW_W, height=PREVIEW_H, warmup_reads=5):
    """DSHOW 优先、MSMF 兜底；预热丢帧，解决首帧未就绪的 E_PENDING。"""
    for backend in (cv2.CAP_DSHOW, cv2.CAP_MSMF):
        cap = cv2.VideoCapture(index, backend)
        if not cap.isOpened():
            cap.release()
            continue
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
        for _ in range(warmup_reads):
            ret, _ = cap.read()
            if ret:
                return cap
            time.sleep(0.1)
        cap.release()
    return None


class CameraClassifierApp:
    def __init__(self, root, model, device, class_names, info, error_message):
        self.root = root
        self.model = model
        self.device = device
        self.class_names = class_names
        self.info = info or {}

        self.cap = None
        self.is_camera_open = False
        self.camera_thread = None
        self.frame_queue = queue.Queue(maxsize=1)  # 只保留最新一帧
        self.current_frame = None  # 最新 BGR 原图，用于拍照预测

        root.title("水果图像分类系统 · 摄像头版")
        root.resizable(False, False)
        root.geometry(f"{PREVIEW_W + 60}x660")
        root.protocol("WM_DELETE_WINDOW", self.on_close)

        tk.Label(root, text="水果图像分类系统 · 摄像头版",
                 font=("Microsoft YaHei", 18, "bold")).pack(pady=(12, 2))
        tk.Label(root, text="打开摄像头后对准水果，点击「拍照预测」",
                 fg="gray", font=("Microsoft YaHei", 10)).pack()

        self.preview_frame = tk.Frame(root, width=PREVIEW_W, height=PREVIEW_H, bg="black")
        self.preview_frame.pack(pady=8)
        self.preview_frame.pack_propagate(False)  # 固定预览区域尺寸

        self.display_label = tk.Label(self.preview_frame, text="摄像头未打开\n点击下方「打开摄像头」",
                                      bg="black", fg="#9aa0a6",
                                      font=("Microsoft YaHei", 12),
                                      justify=tk.CENTER)
        self.display_label.pack(expand=True, fill="both")

        ctrl = tk.Frame(root)
        ctrl.pack(pady=4)

        tk.Label(ctrl, text="摄像头序号：", font=("Microsoft YaHei", 10)).grid(row=0, column=0)
        self.camera_index = ttk.Combobox(ctrl, values=["0", "1", "2"], width=4, state="readonly",
                                         font=("Microsoft YaHei", 10))
        self.camera_index.current(0)
        self.camera_index.grid(row=0, column=1, padx=(0, 12))

        self.open_btn = tk.Button(ctrl, text="打开摄像头", width=12,
                                  font=("Microsoft YaHei", 10), command=self.open_camera)
        self.open_btn.grid(row=0, column=2, padx=4)
        self.shoot_btn = tk.Button(ctrl, text="拍照预测", width=12,
                                   font=("Microsoft YaHei", 10, "bold"),
                                   bg="#1a73e8", fg="white",
                                   state=tk.DISABLED, command=self.capture_predict)
        self.shoot_btn.grid(row=0, column=3, padx=4)
        self.close_btn = tk.Button(ctrl, text="关闭摄像头", width=12,
                                   font=("Microsoft YaHei", 10),
                                   state=tk.DISABLED, command=self.close_camera)
        self.close_btn.grid(row=0, column=4, padx=4)
        self.local_btn = tk.Button(ctrl, text="选择本地图片", width=12,
                                   font=("Microsoft YaHei", 10), command=self.select_local_image)
        self.local_btn.grid(row=0, column=5, padx=4)

        self.result_label = tk.Label(root, text="", font=("Microsoft YaHei", 15, "bold"),
                                     fg="#188038", wraplength=PREVIEW_W, justify=tk.CENTER)
        self.result_label.pack(pady=(8, 0))
        self.detail_label = tk.Label(root, text="", font=("Microsoft YaHei", 10),
                                     fg="#5f6368", wraplength=PREVIEW_W, justify=tk.CENTER)
        self.detail_label.pack(pady=4)

        self.info_label = tk.Label(root, text="", font=("Microsoft YaHei", 9), fg="gray")
        self.info_label.pack(side=tk.BOTTOM, pady=8)

        if model is None:
            self.result_label.config(text=error_message, fg="#d93025",
                                     font=("Microsoft YaHei", 11))
            self.shoot_btn.config(state=tk.DISABLED)
            self.info_label.config(text="摄像头可以打开，但需要先训练模型才能预测")
        else:
            status = [f"类别：{' / '.join(class_names)}"]
            if self.info.get("accuracy") is not None:
                status.append(f"测试准确率：{self.info['accuracy'] * 100:.2f}%")
            status.append(f"模型：{os.path.basename(self.info.get('path', ''))}")
            self.info_label.config(text="　|　".join(status))

    # ---------- 摄像头 ----------
    def open_camera(self):
        if self.is_camera_open:
            return
        try:
            index = int(self.camera_index.get())
        except ValueError:
            index = 0
        self.display_label.config(text="正在打开摄像头…")
        self.root.update_idletasks()
        cap = create_camera(index)
        if cap is None:
            self.display_label.config(text="摄像头打开失败\n请检查占用、隐私权限或换一个序号")
            messagebox.showerror(
                "摄像头打开失败",
                "无法打开摄像头，排查顺序：\n"
                "1. 关闭微信/钉钉/相机等占用摄像头的程序；\n"
                "2. Windows 设置 → 隐私 → 相机 → 允许桌面应用访问；\n"
                f"3. 换一个「摄像头序号」（当前 {index}，笔记本 0 可能是红外摄像头）；\n"
                "4. 更新摄像头驱动。",
            )
            return
        self.cap = cap
        self.is_camera_open = True
        self.open_btn.config(state=tk.DISABLED)
        self.close_btn.config(state=tk.NORMAL)
        self.camera_index.config(state=tk.DISABLED)
        self.shoot_btn.config(state=tk.NORMAL if self.model else tk.DISABLED)

        self.camera_thread = threading.Thread(target=self.camera_loop, daemon=True)
        self.camera_thread.start()
        self.update_camera_display()

    def camera_loop(self):
        """子线程：只读帧并放入队列，不操作任何 Tk 控件。"""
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
                # 交回主线程复位界面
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
        """主线程：定时取帧、转 RGB、创建 PhotoImage 并刷新。"""
        if not self.is_camera_open:
            return
        try:
            frame = self.frame_queue.get_nowait()
            img_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)  # 必做，否则颜色错乱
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
        self.shoot_btn.config(state=tk.DISABLED)
        self.camera_index.config(state="readonly")
        self.display_label.config(image="", text="摄像头未打开\n点击下方「打开摄像头」")
        self.display_label.photo = None

    # ---------- 预测 ----------
    def capture_predict(self):
        if self.current_frame is None:
            messagebox.showwarning("提示", "还没有取到画面，请稍等片刻再拍照")
            return
        image = Image.fromarray(cv2.cvtColor(self.current_frame, cv2.COLOR_BGR2RGB))
        self.run_predict(image)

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
        preview = image.copy()
        preview.thumbnail((PREVIEW_W, PREVIEW_H))
        photo = ImageTk.PhotoImage(preview)
        self.display_label.config(image=photo, text="")
        self.display_label.photo = photo
        self.run_predict(image)

    def run_predict(self, image):
        if self.model is None:
            self.result_label.config(text="模型未加载，无法预测", fg="#d93025")
            return
        try:
            results = predict_topk(self.model, self.device, self.class_names, image, k=3)
        except Exception as e:
            self.result_label.config(text=f"预测失败：{e}", fg="#d93025")
            self.detail_label.config(text="")
            return
        name, confidence = results[0]
        self.result_label.config(text=f"预测结果：{name}（{confidence:.2f}%）", fg="#188038")
        lines = [f"{i + 1}. {cls}：{prob:.2f}%" for i, (cls, prob) in enumerate(results)]
        self.detail_label.config(text="Top-3 概率：" + "　".join(lines))

    # ---------- 退出 ----------
    def on_close(self):
        self.is_camera_open = False
        if self.cap is not None:
            self.cap.release()  # 不释放会导致下次打不开
            self.cap = None
        self.root.destroy()


def main():
    if not ask_login():
        print("未登录，程序退出")
        return
    model, device, class_names, info, error_message = load_model()
    root = tk.Tk()
    CameraClassifierApp(root, model, device, class_names, info, error_message)
    root.mainloop()


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"摄像头界面启动失败：{type(e).__name__}: {e}")
        raise
