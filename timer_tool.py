"""重要事项提醒系统 - 倒计时 & 秒表 工具

两个独立的 Toplevel 窗口：
- CountdownDialog：倒计时（0-60 分钟可选），到点回调通知
- StopwatchDialog：秒表（开始/暂停/重置/计次）
"""
from __future__ import annotations

import time
import tkinter as tk
from tkinter import ttk
from typing import Callable, Optional

# ---- 配色（与主界面协调） ----
BG_MAIN = "#1a1b26"
BG_CARD = "#24283b"
BG_INPUT = "#1f2335"
TEXT_PRIMARY = "#c0caf5"
TEXT_SECONDARY = "#a9b1d6"
TEXT_MUTED = "#565f89"
ACCENT = "#7aa2f7"
ACCENT_HOVER = "#98baff"
SUCCESS = "#9ece6a"
GOLD = "#e0af68"
DANGER = "#f7768e"


class _BaseTimerWindow(tk.Toplevel):
    """计时窗口基类。"""

    def __init__(self, parent: tk.Misc, title: str):
        super().__init__(parent)
        self.title(title)
        self.configure(bg=BG_MAIN)
        self.resizable(False, False)
        self.transient(parent)

        # 渐变标题栏
        header = tk.Frame(self, height=50, bg=BG_MAIN)
        header.pack(fill="x", side="top")
        self._header_canvas = tk.Canvas(
            header, height=50, bg=BG_MAIN, highlightthickness=0
        )
        self._header_canvas.pack(fill="both", expand=True)
        self._header_text = title
        self._header_canvas.bind(
            "<Configure>", lambda e: self._draw_header()
        )

        # 主体
        self.body = tk.Frame(self, bg=BG_MAIN, padx=20, pady=16)
        self.body.pack(fill="both", expand=True)

        # 居中
        self.update_idletasks()
        w = self.winfo_width()
        h = self.winfo_height()
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        self.geometry(f"+{(sw-w)//2}+{(sh-h)//3}")

    def _draw_header(self):
        c = self._header_canvas
        w = c.winfo_width()
        h = 50
        c.delete("all")
        # 渐变（蓝紫）
        for i in range(w):
            t = i / w
            r = int(122 + (187 - 122) * t)
            g = int(162 + (154 - 162) * t)
            b = int(247 + (247 - 247) * t)
            color = f"#{r:02x}{g:02x}{b:02x}"
            c.create_line(i, 0, i, h, fill=color)
        c.create_text(
            20, h // 2, anchor="w",
            text=self._header_text,
            fill="white",
            font=("Microsoft YaHei UI", 13, "bold"),
        )


# ============================================================
#  倒计时
# ============================================================
class CountdownDialog(_BaseTimerWindow):
    """倒计时窗口：选择分钟 → 开始 → 到点回调。

    on_finish: 回调，无参数，倒计时结束时调用
    """

    def __init__(self, parent: tk.Misc, on_finish: Callable[[], None],
                 max_minutes: int = 60):
        super().__init__(parent, "⏱  倒计时")

        self._on_finish = on_finish
        self._max_minutes = max_minutes
        self._running = False
        self._remaining_seconds = 0
        self._total_seconds = 0
        self._after_id: Optional[str] = None

        self._build_ui()

    def _build_ui(self):
        # 时间选择行
        select_row = tk.Frame(self.body, bg=BG_MAIN)
        select_row.pack(fill="x", pady=(0, 12))

        tk.Label(select_row, text="设置时长",
                 bg=BG_MAIN, fg=TEXT_SECONDARY,
                 font=("Microsoft YaHei UI", 10)).pack(side="left")

        # 分钟下拉选择
        self._minutes_var = tk.IntVar(value=5)
        minutes_frame = tk.Frame(select_row, bg=BG_MAIN)
        minutes_frame.pack(side="right")

        self._minutes_combo = ttk.Combobox(
            minutes_frame,
            textvariable=self._minutes_var,
            values=[str(i) for i in range(0, self._max_minutes + 1)],
            state="readonly",
            width=5,
            font=("Consolas", 12, "bold"),
        )
        self._minutes_combo.pack(side="left", padx=(4, 2))
        tk.Label(minutes_frame, text="分",
                 bg=BG_MAIN, fg=TEXT_SECONDARY,
                 font=("Microsoft YaHei UI", 10)).pack(side="left")

        # 大数字显示
        self._display_var = tk.StringVar(value="05:00")
        self._display_label = tk.Label(
            self.body,
            textvariable=self._display_var,
            font=("Consolas", 52, "bold"),
            fg=ACCENT,
            bg=BG_MAIN,
        )
        self._display_label.pack(pady=(8, 4))

        # 进度条（Canvas 画的环形进度）
        self._progress_canvas = tk.Canvas(
            self.body, width=200, height=12,
            bg=BG_MAIN, highlightthickness=0,
        )
        self._progress_canvas.pack(pady=(0, 12))
        self._progress_canvas.bind(
            "<Configure>", lambda e: self._draw_progress()
        )

        # 状态提示
        self._status_var = tk.StringVar(value="准备开始")
        tk.Label(
            self.body,
            textvariable=self._status_var,
            font=("Microsoft YaHei UI", 10),
            fg=TEXT_MUTED,
            bg=BG_MAIN,
        ).pack(pady=(0, 12))

        # 按钮行
        btn_row = tk.Frame(self.body, bg=BG_MAIN)
        btn_row.pack(fill="x", pady=(4, 0))

        self._start_btn = tk.Button(
            btn_row,
            text="▶  开始",
            font=("Microsoft YaHei UI", 11, "bold"),
            bg=ACCENT,
            fg="#1a1b26",
            relief="flat",
            bd=0,
            padx=20,
            pady=10,
            cursor="hand2",
            activebackground=ACCENT_HOVER,
            activeforeground="#1a1b26",
            command=self._toggle_start,
        )
        self._start_btn.pack(side="left", fill="x", expand=True, padx=(0, 6))

        self._reset_btn = tk.Button(
            btn_row,
            text="↺  重置",
            font=("Microsoft YaHei UI", 11),
            bg=BG_INPUT,
            fg=TEXT_PRIMARY,
            relief="flat",
            bd=0,
            padx=20,
            pady=10,
            cursor="hand2",
            activebackground="#2f334d",
            activeforeground="white",
            command=self._reset,
        )
        self._reset_btn.pack(side="right", fill="x", expand=True, padx=(6, 0))

        # 初始显示
        self._update_display()

    def _format_time(self, seconds: int) -> str:
        m = seconds // 60
        s = seconds % 60
        return f"{m:02d}:{s:02d}"

    def _update_display(self):
        self._display_var.set(self._format_time(self._remaining_seconds))
        self._draw_progress()

    def _draw_progress(self):
        c = self._progress_canvas
        w = c.winfo_width()
        h = c.winfo_height()
        if w <= 1 or h <= 1:
            return
        c.delete("all")
        # 背景轨道
        c.create_rectangle(0, h // 2 - 3, w, h // 2 + 3,
                           fill=BG_INPUT, outline="")
        # 进度条
        if self._total_seconds > 0:
            progress = 1.0 - (self._remaining_seconds / self._total_seconds)
            fill_w = int(w * progress)
            # 渐变色进度条（简单两段色）
            if fill_w > 0:
                c.create_rectangle(0, h // 2 - 3, fill_w, h // 2 + 3,
                                   fill=ACCENT, outline="")

    def _toggle_start(self):
        if self._running:
            self._pause()
        else:
            self._start()

    def _start(self):
        if not self._running and self._remaining_seconds <= 0:
            # 新开始
            mins = int(self._minutes_var.get())
            self._total_seconds = mins * 60
            self._remaining_seconds = self._total_seconds
            if self._total_seconds <= 0:
                return

        self._running = True
        self._start_btn.configure(text="⏸  暂停", bg=GOLD, activebackground="#f0c27a")
        self._status_var.set("倒计时进行中...")
        self._minutes_combo.configure(state="disabled")
        self._tick()

    def _pause(self):
        self._running = False
        if self._after_id:
            self.after_cancel(self._after_id)
            self._after_id = None
        self._start_btn.configure(text="▶  继续", bg=ACCENT, activebackground=ACCENT_HOVER)
        self._status_var.set("已暂停")

    def _reset(self):
        self._running = False
        if self._after_id:
            self.after_cancel(self._after_id)
            self._after_id = None
        self._minutes_combo.configure(state="readonly")
        mins = int(self._minutes_var.get())
        self._total_seconds = mins * 60
        self._remaining_seconds = self._total_seconds
        self._start_btn.configure(text="▶  开始", bg=ACCENT, activebackground=ACCENT_HOVER)
        self._status_var.set("准备开始")
        self._update_display()

    def _tick(self):
        if not self._running:
            return
        if self._remaining_seconds <= 0:
            self._finish()
            return
        self._remaining_seconds -= 1
        self._update_display()
        self._after_id = self.after(1000, self._tick)

    def _finish(self):
        self._running = False
        self._minutes_combo.configure(state="readonly")
        self._start_btn.configure(text="▶  开始", bg=ACCENT, activebackground=ACCENT_HOVER)
        self._status_var.set("⏰ 时间到！")
        self._display_label.configure(fg=DANGER)
        # 闪烁几下
        self._flash_count = 0
        self._flash()
        # 回调
        try:
            self._on_finish()
        except Exception:
            pass

    def _flash(self):
        self._flash_count += 1
        if self._flash_count > 10:
            self._display_label.configure(fg=DANGER)
            return
        current = self._display_label.cget("fg")
        new_color = BG_MAIN if current == DANGER else DANGER
        self._display_label.configure(fg=new_color)
        self.after(300, self._flash)


# ============================================================
#  秒表
# ============================================================
class StopwatchDialog(_BaseTimerWindow):
    """秒表窗口：开始/暂停/重置/计次。"""

    def __init__(self, parent: tk.Misc):
        super().__init__(parent, "⏱  秒表")

        self._running = False
        self._start_time = 0.0
        self._elapsed_before_pause = 0.0
        self._laps: list[float] = []
        self._after_id: Optional[str] = None

        self._build_ui()

    def _build_ui(self):
        # 大数字显示（时:分:秒.毫秒）
        self._display_var = tk.StringVar(value="00:00:00.00")
        self._display_label = tk.Label(
            self.body,
            textvariable=self._display_var,
            font=("Consolas", 40, "bold"),
            fg=SUCCESS,
            bg=BG_MAIN,
        )
        self._display_label.pack(pady=(4, 12))

        # 按钮行
        btn_row = tk.Frame(self.body, bg=BG_MAIN)
        btn_row.pack(fill="x", pady=(0, 10))

        self._start_btn = tk.Button(
            btn_row,
            text="▶  开始",
            font=("Microsoft YaHei UI", 11, "bold"),
            bg=SUCCESS,
            fg="#1a1b26",
            relief="flat",
            bd=0,
            padx=20,
            pady=10,
            cursor="hand2",
            activebackground="#b5e884",
            activeforeground="#1a1b26",
            command=self._toggle_start,
        )
        self._start_btn.pack(side="left", fill="x", expand=True, padx=(0, 6))

        self._lap_btn = tk.Button(
            btn_row,
            text="⏱  计次",
            font=("Microsoft YaHei UI", 11),
            bg=BG_INPUT,
            fg=TEXT_PRIMARY,
            relief="flat",
            bd=0,
            padx=20,
            pady=10,
            cursor="hand2",
            activebackground="#2f334d",
            activeforeground="white",
            command=self._lap,
            state="disabled",
        )
        self._lap_btn.pack(side="left", fill="x", expand=True, padx=3)

        self._reset_btn = tk.Button(
            btn_row,
            text="↺  重置",
            font=("Microsoft YaHei UI", 11),
            bg=BG_INPUT,
            fg=TEXT_PRIMARY,
            relief="flat",
            bd=0,
            padx=20,
            pady=10,
            cursor="hand2",
            activebackground="#2f334d",
            activeforeground="white",
            command=self._reset,
        )
        self._reset_btn.pack(side="right", fill="x", expand=True, padx=(6, 0))

        # 计次列表
        list_header = tk.Frame(self.body, bg=BG_MAIN)
        list_header.pack(fill="x", pady=(8, 2))
        tk.Label(list_header, text="序号", bg=BG_MAIN, fg=TEXT_MUTED,
                 font=("Microsoft YaHei UI", 9, "bold"),
                 width=6, anchor="w").pack(side="left")
        tk.Label(list_header, text="分段时间", bg=BG_MAIN, fg=TEXT_MUTED,
                 font=("Microsoft YaHei UI", 9, "bold"),
                 width=14, anchor="w").pack(side="left")
        tk.Label(list_header, text="总时间", bg=BG_MAIN, fg=TEXT_MUTED,
                 font=("Microsoft YaHei UI", 9, "bold"),
                 width=14, anchor="w").pack(side="left")

        # 计次列表（带滚动条）
        list_frame = tk.Frame(self.body, bg=BG_CARD, height=140)
        list_frame.pack(fill="both", expand=True)
        list_frame.pack_propagate(False)

        self._lap_listbox = tk.Listbox(
            list_frame,
            bg=BG_CARD,
            fg=TEXT_PRIMARY,
            font=("Consolas", 10),
            selectbackground=ACCENT,
            selectforeground="white",
            relief="flat",
            bd=0,
            highlightthickness=0,
            activestyle="none",
        )
        scrollbar = ttk.Scrollbar(list_frame, orient="vertical",
                                  command=self._lap_listbox.yview)
        self._lap_listbox.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        self._lap_listbox.pack(side="left", fill="both", expand=True, padx=6, pady=4)

    def _format_time(self, seconds: float) -> str:
        h = int(seconds // 3600)
        m = int((seconds % 3600) // 60)
        s = int(seconds % 60)
        ms = int((seconds * 100) % 100)
        return f"{h:02d}:{m:02d}:{s:02d}.{ms:02d}"

    def _elapsed(self) -> float:
        if self._running:
            return self._elapsed_before_pause + (time.perf_counter() - self._start_time)
        return self._elapsed_before_pause

    def _update_display(self):
        self._display_var.set(self._format_time(self._elapsed()))

    def _toggle_start(self):
        if self._running:
            self._pause()
        else:
            self._start()

    def _start(self):
        self._running = True
        self._start_time = time.perf_counter()
        self._start_btn.configure(
            text="⏸  暂停", bg=GOLD, activebackground="#f0c27a"
        )
        self._lap_btn.configure(state="normal")
        self._tick()

    def _pause(self):
        self._running = False
        self._elapsed_before_pause += time.perf_counter() - self._start_time
        if self._after_id:
            self.after_cancel(self._after_id)
            self._after_id = None
        self._start_btn.configure(
            text="▶  继续", bg=SUCCESS, activebackground="#b5e884"
        )
        self._update_display()

    def _reset(self):
        self._running = False
        if self._after_id:
            self.after_cancel(self._after_id)
            self._after_id = None
        self._elapsed_before_pause = 0.0
        self._start_time = 0.0
        self._laps.clear()
        self._lap_listbox.delete(0, tk.END)
        self._start_btn.configure(
            text="▶  开始", bg=SUCCESS, activebackground="#b5e884"
        )
        self._lap_btn.configure(state="disabled")
        self._update_display()

    def _lap(self):
        if not self._running:
            return
        elapsed = self._elapsed()
        prev_total = self._laps[-1] if self._laps else 0.0
        split = elapsed - prev_total
        self._laps.append(elapsed)
        idx = len(self._laps)
        line = (
            f"  #{idx:<3d}     "
            f"{self._format_time(split):<14s}"
            f"{self._format_time(elapsed):<14s}"
        )
        self._lap_listbox.insert(tk.END, line)
        self._lap_listbox.see(tk.END)

    def _tick(self):
        if not self._running:
            return
        self._update_display()
        self._after_id = self.after(10, self._tick)  # 10ms 刷新
