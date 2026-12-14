# -*- coding: utf-8 -*-
"""步骤五：摄像头版水果分类器（可视化增强版）

运行：D:\\Python\\python.exe classifier_camera_ui.py
账号：admin / 123456（与图片版一致，读取 user_info.txt）

功能：
1. 实时预览 + 实时识别（默认每 350 ms 推理一次，可一键开关）
2. 拍照预测 / 本地图片预测 / 保存带标注的快照到 predictions/
3. 画面内叠加识别结果（类别、置信度、FPS、推理耗时），右侧 Top-3 概率条
4. 识别历史、摄像头序号切换、镜像开关、快捷键（空格拍照、R 切实时、Esc 退出）

并发要点（来自开发文档 5.4）：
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
from datetime import datetime
from tkinter import filedialog, messagebox, ttk

import cv2
from PIL import Image, ImageDraw, ImageFont, ImageTk

from classifier_ui import ask_login, key_for_path, load_model, predict_topk
from model_zoo import KEY_TO_LABEL, KEY_TO_PATH, LABEL_TO_KEY, UI_LABELS, input_size

PREVIEW_W = 760
PREVIEW_H = 480
REFRESH_MS = 30          # 预览刷新间隔，≈33 FPS
AUTO_INTERVAL_MS = 350   # 实时识别间隔
RESULT_TTL = 2.0         # 结果在画面上的保留时长（秒）

# 深色主题配色
BG = "#151C16"
PANEL = "#1D261E"
PANEL_ALT = "#232E24"
BORDER = "#2E3B2F"
FG = "#E4ECDF"
MUTED = "#93A48F"
ACCENT = "#97BC62"
GREEN = "#6FD08C"
AMBER = "#F0B54A"
RED = "#E8735A"
TITLE_FONT = ("Microsoft YaHei", 17, "bold")
BODY_FONT = ("Microsoft YaHei", 10)
SMALL_FONT = ("Microsoft YaHei", 9)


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


def _load_font(size):
    for path in ("C:/Windows/Fonts/msyh.ttc", "C:/Windows/Fonts/simhei.ttf"):
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except OSError:
                continue
    return ImageFont.load_default()


def fit_letterbox(image, w, h):
    """等比缩放并居中裁剪，铺满预览区，避免黑边。"""
    image = image.convert("RGB")
    scale = max(w / image.width, h / image.height)
    resized = image.resize((max(1, int(image.width * scale)), max(1, int(image.height * scale))), Image.LANCZOS)
    left = (resized.width - w) // 2
    top = (resized.height - h) // 2
    return resized.crop((left, top, left + w, top + h))


def conf_color(value):
    if value >= 70:
        return GREEN
    if value >= 45:
        return AMBER
    return RED


class CameraClassifierApp:
    def __init__(self, root, model, device, class_names, info, error_message):
        self.root = root
        self.model = model
        self.device = device
        self.class_names = class_names or []
        self.info = info or {}
        self.error_message = error_message
        self.model_name = self.info.get("model_name", "cnn")
        self.model_key = key_for_path(self.info.get("path"))
        # 输入尺寸随模型变化：自建 CNN 128，ResNet / AlexNet 224
        self.img_size = self.info.get("img_size") or input_size(self.model_name)

        self.cap = None
        self.is_camera_open = False
        self.frame_queue = queue.Queue(maxsize=1)
        self.current_frame = None      # 最新 BGR 原图（拍照用）
        self.base_pil = None           # 当前展示的底图（RGB）
        self.source = "camera"         # camera / local
        self.last_result = None        # (results, timestamp)
        self.last_infer_ms = 0.0
        self.realtime_on = tk.BooleanVar(value=True)
        self.mirror_on = tk.BooleanVar(value=True)
        self.fps = 0.0
        self._fps_frames = 0
        self._fps_tick = time.time()
        self._toast_job = None
        self._auto_busy = False

        root.title("水果图像分类系统 · 实时摄像头识别")
        root.configure(bg=BG)
        # 按屏幕自适应，避免小屏（如 1024×768）下窗口被截断
        screen_w = root.winfo_screenwidth()
        screen_h = root.winfo_screenheight()
        panel_w = 372
        self.pw = min(PREVIEW_W, max(480, screen_w - panel_w - 110))
        self.ph = int(self.pw * 0.632)
        if self.ph + 250 > screen_h - 40:
            self.ph = max(300, screen_h - 300)
        win_w = self.pw + panel_w + 66
        root.geometry(f"{win_w}x{self.ph + 240}")
        root.resizable(False, False)
        root.protocol("WM_DELETE_WINDOW", self.on_close)
        root.bind("<space>", lambda e: self.capture_predict())
        root.bind("<Key-r>", lambda e: self.toggle_realtime())
        root.bind("<Key-R>", lambda e: self.toggle_realtime())
        root.bind("<Escape>", lambda e: self.on_close())

        self._build_ui()
        # 按实际内容尺寸收紧窗口，避免底部留白，并居中显示
        self.root.update_idletasks()
        win_w = self.root.winfo_reqwidth()
        win_h = self.root.winfo_reqheight()
        self.root.geometry(f"{win_w}x{win_h}+{max(0, (screen_w - win_w) // 2)}+{max(0, (screen_h - win_h) // 3)}")
        self.root.minsize(win_w, win_h)
        self._refresh_preview()
        self._auto_loop()

    # ------------------------------------------------------------------ UI
    def _build_ui(self):
        header = tk.Frame(self.root, bg=BG)
        header.pack(fill="x", padx=22, pady=(16, 6))
        left = tk.Frame(header, bg=BG)
        left.pack(side="left")
        tk.Label(left, text="水果图像分类 · 实时识别", bg=BG, fg=FG, font=TITLE_FONT).pack(anchor="w")
        tk.Label(left, text="对准水果即可自动识别；空格拍照、R 键切换实时识别",
                 bg=BG, fg=MUTED, font=SMALL_FONT).pack(anchor="w", pady=(2, 0))

        right = tk.Frame(header, bg=BG)
        right.pack(side="right")
        self.state_dot = tk.Canvas(right, width=12, height=12, bg=BG, highlightthickness=0)
        self.state_dot.pack(side="left", padx=(0, 6))
        self.state_dot_id = self.state_dot.create_oval(2, 2, 10, 10, fill=RED, outline="")
        self.state_label = tk.Label(right, text="摄像头未连接", bg=BG, fg=MUTED, font=BODY_FONT)
        self.state_label.pack(side="left")

        body = tk.Frame(self.root, bg=BG)
        body.pack(fill="both", expand=True, padx=22, pady=(4, 4))

        # ---------- 左：画面 ----------
        stage = tk.Frame(body, bg=PANEL, width=self.pw + 2, height=self.ph + 2,
                         highlightbackground=BORDER, highlightthickness=1)
        stage.pack(side="left", anchor="n")
        stage.pack_propagate(False)
        self.preview = tk.Label(stage, bg="#0A0D0A",
                               text="摄像头未打开\n点击右侧「打开摄像头」，或用「本地图片」验证模型",
                               fg="#7C8C78", font=("Microsoft YaHei", 12), justify=tk.CENTER,
                               compound="center")
        self.preview.pack(fill="both", expand=True)

        # ---------- 右：信息面板 ----------
        panel = tk.Frame(body, bg=BG, width=372)
        panel.pack(side="left", fill="y", padx=(16, 0))
        panel.pack_propagate(False)

        result_card = tk.Frame(panel, bg=PANEL, highlightbackground=BORDER, highlightthickness=1)
        result_card.pack(fill="x")
        tk.Label(result_card, text="识别结果", bg=PANEL, fg=MUTED, font=SMALL_FONT).pack(anchor="w", padx=16, pady=(12, 0))
        self.result_label = tk.Label(result_card, text="等待识别", bg=PANEL, fg=FG,
                                     font=("Microsoft YaHei", 26, "bold"))
        self.result_label.pack(anchor="w", padx=16)
        self.conf_label = tk.Label(result_card, text="—", bg=PANEL, fg=MUTED, font=BODY_FONT)
        self.conf_label.pack(anchor="w", padx=16, pady=(0, 8))

        tk.Label(result_card, text="Top-3 概率", bg=PANEL, fg=MUTED, font=SMALL_FONT).pack(anchor="w", padx=16)
        self.bars = []
        bar_box = tk.Frame(result_card, bg=PANEL)
        bar_box.pack(fill="x", padx=16, pady=(4, 14))
        for _ in range(3):
            row = tk.Frame(bar_box, bg=PANEL)
            row.pack(fill="x", pady=2)
            name = tk.Label(row, text="—", width=6, anchor="w", bg=PANEL, fg=FG, font=SMALL_FONT)
            name.pack(side="left")
            pct = tk.Label(row, text="—", width=6, anchor="e", bg=PANEL, fg=MUTED, font=SMALL_FONT)
            pct.pack(side="right")
            canvas = tk.Canvas(row, height=14, bg=PANEL_ALT, highlightthickness=0)
            canvas.pack(side="left", fill="x", expand=True, padx=6)
            self.bars.append((name, canvas, pct))

        # 控制区
        ctrl = tk.Frame(panel, bg=PANEL, highlightbackground=BORDER, highlightthickness=1)
        ctrl.pack(fill="x", pady=(12, 0))
        tk.Label(ctrl, text="控制", bg=PANEL, fg=MUTED, font=SMALL_FONT).grid(row=0, column=0, columnspan=4,
                                                                           sticky="w", padx=16, pady=(10, 4))
        tk.Label(ctrl, text="序号", bg=PANEL, fg=FG, font=SMALL_FONT).grid(row=1, column=0, padx=(16, 4), pady=4)
        self.camera_index = ttk.Combobox(ctrl, values=["0", "1", "2"], width=3, state="readonly",
                                         font=SMALL_FONT)
        self.camera_index.current(0)
        self.camera_index.grid(row=1, column=1, sticky="w")
        self.mirror_chk = tk.Checkbutton(ctrl, text="镜像", variable=self.mirror_on, bg=PANEL, fg=FG,
                                         activebackground=PANEL, activeforeground=FG, selectcolor=PANEL_ALT,
                                         font=SMALL_FONT, highlightthickness=0, bd=0)
        self.mirror_chk.grid(row=1, column=2, columnspan=2, padx=(12, 0), sticky="w")

        self.open_btn = self._button(ctrl, "打开摄像头", self.open_camera, PANEL_ALT)
        self.open_btn.grid(row=2, column=0, columnspan=2, sticky="ew", padx=(16, 4), pady=4)
        self.close_btn = self._button(ctrl, "关闭摄像头", self.close_camera, PANEL_ALT, fg="#F2C0B2",
                                      state=tk.DISABLED)
        self.close_btn.grid(row=2, column=2, columnspan=2, sticky="ew", padx=(4, 16), pady=4)

        self.shoot_btn = self._button(ctrl, "拍照预测", self.capture_predict, ACCENT, fg="#15200F",
                                      bold=True, state=tk.DISABLED)
        self.shoot_btn.grid(row=3, column=0, columnspan=2, sticky="ew", padx=(16, 4), pady=4)
        self.realtime_btn = self._button(ctrl, "实时识别：开", self.toggle_realtime, "#3E6B3E",
                                         state=tk.DISABLED)
        self.realtime_btn.grid(row=3, column=2, columnspan=2, sticky="ew", padx=(4, 16), pady=4)

        self.snapshot_btn = self._button(ctrl, "保存快照", self.save_snapshot, PANEL_ALT, state=tk.DISABLED)
        self.snapshot_btn.grid(row=4, column=0, columnspan=2, sticky="ew", padx=(16, 4), pady=(4, 12))
        self.local_btn = self._button(ctrl, "本地图片", self.select_local_image, PANEL_ALT)
        self.local_btn.grid(row=4, column=2, columnspan=2, sticky="ew", padx=(4, 16), pady=(4, 12))
        ctrl.grid_columnconfigure(0, weight=1)
        ctrl.grid_columnconfigure(1, weight=1)
        ctrl.grid_columnconfigure(2, weight=1)
        ctrl.grid_columnconfigure(3, weight=1)

        # 历史
        self.hist_rows = 6 if self.ph >= 440 else 3
        hist = tk.Frame(panel, bg=PANEL, highlightbackground=BORDER, highlightthickness=1)
        hist.pack(fill="both", expand=True, pady=(12, 0))
        tk.Label(hist, text=f"识别历史（最近 {self.hist_rows} 条）", bg=PANEL, fg=MUTED, font=SMALL_FONT).pack(anchor="w", padx=16, pady=(10, 4))
        self.history = tk.Listbox(hist, height=self.hist_rows, bg=PANEL, fg=FG, font=SMALL_FONT, bd=0,
                                  highlightthickness=0, activestyle="none", selectbackground="#3E6B3E")
        self.history.pack(fill="both", expand=True, padx=16, pady=(0, 12))
        self.history.insert(0, "暂无识别记录")
        self.history.itemconfig(0, fg="#6C7A69")
        self._has_history = False

        # 底部状态栏
        status = tk.Frame(self.root, bg=BG)
        status.pack(fill="x", padx=22, pady=(0, 12))
        self.status_label = tk.Label(status, text="就绪", bg=BG, fg=MUTED, font=SMALL_FONT, anchor="w")
        self.status_label.pack(side="left")
        self.model_box = ttk.Combobox(status, values=UI_LABELS,
                                      state="readonly", width=16, font=SMALL_FONT)
        self.model_box.set(KEY_TO_LABEL.get(self.model_key, KEY_TO_LABEL["cnn"]))
        self.model_box.pack(side="right")
        self.model_box.bind("<<ComboboxSelected>>", self.switch_model)
        self.meta_label = tk.Label(status, text=self._model_meta(), bg=BG, fg=MUTED,
                                   font=SMALL_FONT, anchor="e")
        self.meta_label.pack(side="right", padx=(8, 8))

        if self.model is None:
            self.result_label.config(text="模型未加载", fg=RED, font=("Microsoft YaHei", 16, "bold"))
            self.conf_label.config(text=self.error_message or "请先训练模型")
            self.set_status("摄像头可以打开，但需要先训练模型才能预测", "warn")

    def _button(self, parent, text, command, bg, fg=FG, bold=False, state=tk.NORMAL):
        return tk.Button(
            parent, text=text, command=command, state=state,
            bg=bg, fg=fg, activebackground=bg, activeforeground=fg,
            font=("Microsoft YaHei", 10, "bold") if bold else BODY_FONT,
            relief="flat", bd=0, cursor="hand2", padx=8, pady=6,
            disabledforeground="#6C7A69",
        )

    def _model_meta(self):
        parts = []
        if self.class_names:
            parts.append("类别：" + " / ".join(self.class_names))
        if self.info.get("accuracy") is not None:
            parts.append(f"测试准确率 {self.info['accuracy'] * 100:.2f}%")
        if self.info.get("path"):
            parts.append(os.path.basename(self.info["path"]))
        return "　|　".join(parts) if parts else "模型：未加载"

    def switch_model(self, event=None):
        """切换识别模型：加载对应权重并刷新面板，摄像头无需重开。"""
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
        self.last_result = None
        self.meta_label.config(text=self._model_meta())
        self.result_label.config(text="等待识别", fg=FG, font=("Microsoft YaHei", 26, "bold"))
        self.conf_label.config(text="—", fg=MUTED)
        self._clear_bars()
        self.set_status(f"已切换模型：{KEY_TO_LABEL[self.model_key]}"
                        f"（输入 {self.img_size}×{self.img_size}）", "ok")

    def set_status(self, text, kind="info", timeout=4.0):
        color = {"info": MUTED, "ok": GREEN, "warn": AMBER, "error": RED}.get(kind, MUTED)
        self.status_label.config(text=text, fg=color)
        if self._toast_job is not None:
            try:
                self.root.after_cancel(self._toast_job)
            except tk.TclError:
                pass
        if timeout:
            self._toast_job = self.root.after(int(timeout * 1000), lambda: self.status_label.config(text="就绪", fg=MUTED))

    # ------------------------------------------------------------- 摄像头
    def open_camera(self):
        if self.is_camera_open:
            return
        try:
            index = int(self.camera_index.get())
        except ValueError:
            index = 0
        self.set_status(f"正在打开摄像头 {index} …", "info", timeout=0)
        self.root.update_idletasks()
        cap = create_camera(index)
        if cap is None:
            self.set_status("摄像头打开失败", "error")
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
        self.source = "camera"
        self.last_result = None
        self.open_btn.config(state=tk.DISABLED)
        self.close_btn.config(state=tk.NORMAL)
        self.camera_index.config(state=tk.DISABLED)
        self.snapshot_btn.config(state=tk.NORMAL if self.model else tk.DISABLED)
        if self.model:
            self.shoot_btn.config(state=tk.NORMAL)
            self.realtime_btn.config(state=tk.NORMAL)
        self.state_dot.itemconfig(self.state_dot_id, fill=GREEN)
        self.state_label.config(text="摄像头运行中", fg=FG)
        self.set_status(f"摄像头 {index} 已打开", "ok")

        threading.Thread(target=self.camera_loop, args=(cap,), daemon=True).start()

    def camera_loop(self, cap):
        """子线程：只读帧并放入队列，不操作任何 Tk 控件。"""
        while self.is_camera_open and self.cap is cap:
            try:
                ret, frame = cap.read()
            except Exception:
                ret, frame = False, None
            if not ret:
                self.is_camera_open = False
                try:
                    self.root.after(0, self.reset_camera_ui)
                except tk.TclError:
                    pass
                break
            self.current_frame = frame
            self._fps_frames += 1
            try:
                self.frame_queue.put_nowait(frame)
            except queue.Full:
                try:
                    self.frame_queue.get_nowait()
                    self.frame_queue.put_nowait(frame)
                except (queue.Empty, queue.Full):
                    pass

    def _refresh_preview(self):
        """主线程：取最新帧 → RGB → 叠加信息 → PhotoImage。"""
        try:
            frame = self.frame_queue.get_nowait()
            self.base_pil = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
            self.source = "camera"
        except queue.Empty:
            pass
        except Exception as e:
            self.set_status(f"画面显示异常：{e}", "error")

        if self.base_pil is not None:
            try:
                base = self.base_pil
                if self.mirror_on.get() and self.source == "camera":
                    base = base.transpose(Image.FLIP_LEFT_RIGHT)
                self._show(self._compose(base))
            except Exception as e:
                self.set_status(f"渲染失败：{e}", "error")

        now = time.time()
        if now - self._fps_tick >= 1.0:
            self.fps = self._fps_frames / (now - self._fps_tick)
            self._fps_frames = 0
            self._fps_tick = now
        self.root.after(REFRESH_MS, self._refresh_preview)

    def _show(self, image):
        photo = ImageTk.PhotoImage(image=image)
        self.preview.config(image=photo, text="")
        self.preview.photo = photo

    def _compose(self, base):
        """等比缩放 + 叠加结果浮层，返回与预览区等大的 RGB 图。"""
        pw, ph = self.pw, self.ph
        canvas = fit_letterbox(base, pw, ph)
        overlay = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
        draw = ImageDraw.Draw(overlay)
        small = _load_font(15)
        tiny = _load_font(13)

        # 左上角：实时识别状态
        live = self.realtime_on.get() and self.is_camera_open
        chip_text = "● 实时识别" if live else "● 实时识别已关"
        chip_color = (111, 208, 140, 230) if live else (150, 158, 148, 210)
        draw.rounded_rectangle((14, 12, 14 + 112, 12 + 28), radius=8, fill=(12, 18, 12, 170))
        draw.text((26, 18), chip_text, font=tiny, fill=chip_color)

        # 右上角：FPS 与推理耗时
        info = f"{self.fps:4.1f} FPS   {self.last_infer_ms:.0f} ms"
        bbox = draw.textbbox((0, 0), info, font=tiny)
        tw = bbox[2] - bbox[0]
        draw.rounded_rectangle((pw - 14 - tw - 24, 12, pw - 14, 40), radius=8, fill=(12, 18, 12, 170))
        draw.text((pw - 14 - tw - 12, 18), info, font=tiny, fill=(214, 226, 210, 235))

        results = self.last_result
        if results and time.time() - results[1] <= RESULT_TTL:
            name, conf = results[0][0]
            hex_color = conf_color(conf)
            rgb = tuple(int(hex_color[i:i + 2], 16) for i in (1, 3, 5))
            panel_top = ph - 108
            draw.rounded_rectangle((14, panel_top, 340, ph - 14), radius=12, fill=(12, 18, 12, 200))
            draw.text((32, panel_top + 16), name, font=_load_font(34), fill=(255, 255, 255, 255))
            draw.text((32, panel_top + 62), f"置信度 {conf:.1f}%", font=small, fill=rgb + (255,))
            # 置信度进度条
            draw.rounded_rectangle((214, panel_top + 66, 322, panel_top + 74), radius=4, fill=(60, 70, 58, 220))
            draw.rounded_rectangle((214, panel_top + 66, 214 + int(108 * conf / 100), panel_top + 74),
                                   radius=4, fill=rgb + (255,))
            draw.text((214, panel_top + 30), "TOP1", font=tiny, fill=(160, 176, 156, 220))
        elif self.model is not None:
            tip = "按空格拍照识别，或开启实时识别"
            bbox = draw.textbbox((0, 0), tip, font=tiny)
            tw = bbox[2] - bbox[0]
            draw.rounded_rectangle(((pw - tw) // 2 - 14, ph - 52, (pw + tw) // 2 + 14, ph - 16),
                                   radius=8, fill=(12, 18, 12, 160))
            draw.text(((pw - tw) // 2, ph - 46), tip, font=tiny, fill=(196, 208, 192, 230))

        return Image.alpha_composite(canvas.convert("RGBA"), overlay).convert("RGB")

    def toggle_realtime(self):
        if self.model is None or not self.is_camera_open:
            return
        self.realtime_on.set(not self.realtime_on.get())
        if self.realtime_on.get():
            self.realtime_btn.config(text="实时识别：开", bg="#3E6B3E")
            self.set_status("实时识别已开启", "ok")
        else:
            self.realtime_btn.config(text="实时识别：关", bg=PANEL_ALT)
            self.set_status("实时识别已关闭，可手动拍照", "info")

    def close_camera(self):
        if not self.is_camera_open and self.cap is None:
            return
        self.is_camera_open = False
        if self.cap is not None:
            self.cap.release()
            self.cap = None
        self.current_frame = None
        self.frame_queue = queue.Queue(maxsize=1)
        self.reset_camera_ui()

    def reset_camera_ui(self):
        self.is_camera_open = False
        if self.cap is not None:
            self.cap.release()
            self.cap = None
        self.current_frame = None
        self.base_pil = None
        self.last_result = None
        self.open_btn.config(state=tk.NORMAL)
        self.close_btn.config(state=tk.DISABLED)
        self.shoot_btn.config(state=tk.DISABLED)
        self.realtime_btn.config(state=tk.DISABLED)
        self.snapshot_btn.config(state=tk.DISABLED)
        self.camera_index.config(state="readonly")
        self.preview.config(image="", text="摄像头已关闭\n点击「打开摄像头」重新连接")
        self.preview.photo = None
        self.state_dot.itemconfig(self.state_dot_id, fill=RED)
        self.state_label.config(text="摄像头未连接", fg=MUTED)
        self._clear_bars()
        self.result_label.config(text="等待识别", fg=FG, font=("Microsoft YaHei", 26, "bold"))
        self.conf_label.config(text="—", fg=MUTED)

    # ------------------------------------------------------------- 预测
    def _auto_loop(self):
        """主线程定时器：按间隔对最新帧做实时识别。"""
        if (self.realtime_on.get() and self.is_camera_open and self.current_frame is not None
                and self.model is not None and not self._auto_busy):
            self._auto_busy = True
            try:
                self._predict_frame(self.current_frame, add_history=False)
            finally:
                self._auto_busy = False
        self.root.after(AUTO_INTERVAL_MS if self.realtime_on.get() else 500, self._auto_loop)

    def capture_predict(self):
        if self.model is None:
            self.set_status("模型未加载，无法预测", "error")
            return
        if self.current_frame is None:
            messagebox.showwarning("提示", "还没有取到画面，请稍等片刻再拍照")
            return
        self._predict_frame(self.current_frame, add_history=True, announce=True)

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
        self.base_pil = image
        self.source = "local"
        self._predict_frame(image, add_history=True, announce=True, source_label=os.path.basename(path))

    def _predict_frame(self, image, add_history=False, announce=False, source_label=None):
        """image 可为 PIL 图或 OpenCV BGR 帧。"""
        if self.model is None:
            return
        try:
            if isinstance(image, Image.Image):
                pil = image
            else:
                pil = Image.fromarray(cv2.cvtColor(image, cv2.COLOR_BGR2RGB))
            start = time.perf_counter()
            results = predict_topk(self.model, self.device, self.class_names, pil, k=3,
                                   img_size=self.img_size)
            self.last_infer_ms = (time.perf_counter() - start) * 1000
        except Exception as e:
            self.set_status(f"预测失败：{e}", "error")
            return

        self.last_result = (results, time.time())
        self._update_result_panel(results)
        if announce:
            name, conf = results[0]
            label = f"（{source_label}）" if source_label else ""
            self.set_status(f"识别完成{label}：{name} {conf:.1f}%", "ok")
        if add_history:
            self._add_history(results[0])
        self._refresh_preview_once()

    def _refresh_preview_once(self):
        if self.base_pil is None:
            return
        base = self.base_pil
        if self.mirror_on.get() and self.source == "camera":
            base = base.transpose(Image.FLIP_LEFT_RIGHT)
        try:
            self._show(self._compose(base))
        except Exception as e:
            self.set_status(f"渲染失败：{e}", "error")

    def _update_result_panel(self, results):
        name, conf = results[0]
        self.result_label.config(text=name, fg=conf_color(conf))
        self.conf_label.config(text=f"置信度 {conf:.1f}%", fg=MUTED)
        for i, (cls, prob) in enumerate(results[:3]):
            name_lbl, canvas, pct_lbl = self.bars[i]
            name_lbl.config(text=cls)
            pct_lbl.config(text=f"{prob:.1f}%")
            canvas.update_idletasks()
            width = max(canvas.winfo_width(), 100)
            canvas.delete("all")
            track_h = 14
            canvas.create_rectangle(0, 3, width, track_h - 3, fill=PANEL_ALT, outline="")
            canvas.create_rectangle(0, 3, max(2, int(width * prob / 100)), track_h - 3,
                                    fill=ACCENT if i == 0 else "#5E7F4C", outline="")

    def _clear_bars(self):
        for name_lbl, canvas, pct_lbl in self.bars:
            name_lbl.config(text="—")
            pct_lbl.config(text="—")
            canvas.delete("all")

    def _add_history(self, top1):
        name, conf = top1
        stamp = datetime.now().strftime("%H:%M:%S")
        if not self._has_history:
            self.history.delete(0, tk.END)
            self._has_history = True
        self.history.insert(0, f"{stamp}   {name}   {conf:.1f}%")
        while self.history.size() > self.hist_rows:
            self.history.delete(self.hist_rows)

    def save_snapshot(self):
        if self.base_pil is None:
            self.set_status("当前没有可保存的画面", "warn")
            return
        try:
            os.makedirs("predictions", exist_ok=True)
            base = self.base_pil
            if self.mirror_on.get() and self.source == "camera":
                base = base.transpose(Image.FLIP_LEFT_RIGHT)
            path = os.path.join("predictions", f"fruit_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png")
            self._compose(base).save(path)
            self.set_status(f"快照已保存：{path}", "ok")
        except Exception as e:
            self.set_status(f"保存失败：{e}", "error")

    # ------------------------------------------------------------- 退出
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
    root.configure(bg=BG)
    CameraClassifierApp(root, model, device, class_names, info, error_message)
    root.mainloop()


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"摄像头界面启动失败：{type(e).__name__}: {e}")
        raise
