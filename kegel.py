"""重要事项提醒系统 - 提肛训练（凯格尔运动）

保持型盆底肌训练：
收紧（3/5/8 秒）→ 完全放松（同样时长），一个来回算 1 次；
每 10 次为一组，组间休息 30 秒，避免肌肉疲劳。

界面：竖向蓄力条随收紧上升、放松回落，配合倒计时与提示音，
适合在工位上不用一直盯着屏幕就能跟着做。
"""
from __future__ import annotations

import math
import threading
import time
import tkinter as tk
from tkinter import ttk
from typing import Tuple

# ---- 配色（与主界面一致） ----
BG_MAIN = "#1a1b26"
BG_CARD = "#24283b"
BG_INPUT = "#1f2335"
TEXT_PRIMARY = "#c0caf5"
TEXT_SECONDARY = "#a9b1d6"
TEXT_MUTED = "#565f89"
ACCENT = "#7aa2f7"
SUCCESS = "#9ece6a"
GOLD = "#e0af68"
DANGER = "#f7768e"

# ---- 画布布局 ----
CANVAS_W = 340
CANVAS_H = 260
BAR_X0, BAR_X1 = 50, 110        # 竖向蓄力条左右边界
BAR_TOP, BAR_BOTTOM = 30, 220   # 蓄力条上下边界
TEXT_CX = 225                   # 右侧文字中心

# ---- 训练方案 ----
PLAN_BASIC = "基础 3秒/3秒"
PLAN_STANDARD = "标准 5秒/5秒"
PLAN_ENDURANCE = "耐力 8秒/8秒"
PLAN_CHOICES = [PLAN_BASIC, PLAN_STANDARD, PLAN_ENDURANCE]
_PLAN_SECONDS = {
    PLAN_BASIC: 3,
    PLAN_STANDARD: 5,
    PLAN_ENDURANCE: 8,
}

REPS_PER_SET = 10       # 每组次数
REST_SECONDS = 30       # 组间休息

# 阶段
PHASE_CONTRACT = "contract"
PHASE_RELAX = "relax"
PHASE_REST = "rest"

# 可选练习时长（分钟）
DURATION_CHOICES = [1, 2, 3, 5, 10, 15]


class KegelWindow(tk.Toplevel):
    """提肛训练窗口：收紧/放松循环 + 组间休息 + 整体进度。"""

    def __init__(self, parent: tk.Misc):
        super().__init__(parent)
        self.title("🧘 提肛训练")
        self.configure(bg=BG_MAIN)
        self.resizable(False, False)
        self.transient(parent)

        # 运行状态
        self._after_id: str | None = None
        self._running = False
        self._finished = False
        self._phase = PHASE_CONTRACT
        self._phase_start = 0.0
        self._phase_elapsed = 0.0
        self._phase_duration = float(_PLAN_SECONDS[PLAN_BASIC])
        self._rep_in_set = 0
        self._total_reps = 0
        self._sets_done = 0
        self._start_time = 0.0
        self._elapsed_before_pause = 0.0

        self._build_ui()
        self._center()
        self._draw_scene()
        self._update_info()
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    # ---------- UI ----------
    def _build_ui(self):
        # 顶部信息条
        info = tk.Frame(self, bg=BG_CARD, padx=10, pady=6)
        info.pack(fill="x")

        self._count_var = tk.StringVar(value="完成 0 次 · 0 组")
        self._time_var = tk.StringVar(value="用时 00:00")

        tk.Label(info, textvariable=self._count_var, bg=BG_CARD,
                 fg=SUCCESS, font=("Microsoft YaHei UI", 9, "bold")
                 ).pack(side="left")
        tk.Label(info, textvariable=self._time_var, bg=BG_CARD, fg=TEXT_MUTED,
                 font=("Microsoft YaHei UI", 9)).pack(side="right")

        # 顶部整体进度条（带时长选择）
        prog_row = tk.Frame(self, bg=BG_MAIN, padx=10)
        prog_row.pack(fill="x", pady=(6, 0))

        self._progress_canvas = tk.Canvas(
            prog_row, width=120, height=18, bg=BG_MAIN, highlightthickness=0)
        self._progress_canvas.pack(side="left", fill="x", expand=True)
        self._progress_canvas.bind(
            "<Configure>", lambda e: self._draw_progress())

        self._duration_var = tk.StringVar(value="5")
        self._duration_combo = ttk.Combobox(
            prog_row, textvariable=self._duration_var,
            values=[str(m) for m in DURATION_CHOICES],
            state="readonly", width=3, font=("Microsoft YaHei UI", 9),
        )
        self._duration_combo.pack(side="left", padx=(8, 3))
        self._duration_combo.bind(
            "<<ComboboxSelected>>", lambda e: self._on_duration_changed())
        tk.Label(prog_row, text="分钟", bg=BG_MAIN, fg=TEXT_MUTED,
                 font=("Microsoft YaHei UI", 9)).pack(side="left")

        # 训练区域
        self._canvas = tk.Canvas(self, width=CANVAS_W, height=CANVAS_H,
                                 bg=BG_MAIN, highlightthickness=0)
        self._canvas.pack(padx=10, pady=(6, 4))

        # 控制行：训练方案
        ctrl = tk.Frame(self, bg=BG_MAIN, padx=10)
        ctrl.pack(fill="x")

        tk.Label(ctrl, text="方案", bg=BG_MAIN, fg=TEXT_SECONDARY,
                 font=("Microsoft YaHei UI", 9)).pack(side="left")

        self._plan_var = tk.StringVar(value=PLAN_BASIC)
        self._plan_combo = ttk.Combobox(
            ctrl, textvariable=self._plan_var, values=PLAN_CHOICES,
            state="readonly", width=12, font=("Microsoft YaHei UI", 9),
        )
        self._plan_combo.pack(side="left", padx=(3, 6))
        self._plan_combo.bind(
            "<<ComboboxSelected>>", lambda e: self._on_plan_changed())

        # 声音开关
        self._sound_var = tk.BooleanVar(value=True)
        tk.Checkbutton(
            ctrl, text="声音", variable=self._sound_var,
            bg=BG_MAIN, fg=TEXT_SECONDARY, selectcolor=BG_INPUT,
            activebackground=BG_MAIN, activeforeground=TEXT_PRIMARY,
            font=("Microsoft YaHei UI", 9), bd=0, highlightthickness=0,
        ).pack(side="right")

        # 按钮行
        btns = tk.Frame(self, bg=BG_MAIN, padx=10, pady=6)
        btns.pack(fill="x")

        self._start_btn = tk.Button(
            btns, text="▶  开始",
            font=("Microsoft YaHei UI", 10, "bold"),
            bg=SUCCESS, fg="#1a1b26", relief="flat", bd=0,
            padx=16, pady=7, cursor="hand2",
            activebackground="#b5e884", activeforeground="#1a1b26",
            command=self._toggle_start,
        )
        self._start_btn.pack(side="left", fill="x", expand=True, padx=(0, 6))

        self._reset_btn = tk.Button(
            btns, text="↺  重置",
            font=("Microsoft YaHei UI", 10),
            bg=BG_INPUT, fg=TEXT_PRIMARY, relief="flat", bd=0,
            padx=16, pady=7, cursor="hand2",
            activebackground="#2f334d", activeforeground="white",
            command=self._reset,
        )
        self._reset_btn.pack(side="right", fill="x", expand=True, padx=(6, 0))

        tk.Label(self, text="全程自然呼吸，不要憋气；腹部、臀部、大腿不要用力",
                 bg=BG_MAIN, fg=TEXT_MUTED,
                 font=("Microsoft YaHei UI", 9)).pack(pady=(0, 8))

    def _center(self):
        self.update_idletasks()
        w = self.winfo_width()
        h = self.winfo_height()
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        self.geometry(f"+{(sw - w) // 2}+{max(0, (sh - h) // 2 - 50)}")

    # ---------- 状态推导 ----------
    def _hold_seconds(self) -> int:
        return _PLAN_SECONDS.get(self._plan_var.get(), 3)

    def _total_seconds(self) -> int:
        try:
            return max(1, int(self._duration_var.get()) * 60)
        except Exception:
            return 300

    def _elapsed(self) -> float:
        if self._running:
            return self._elapsed_before_pause + (
                time.perf_counter() - self._start_time)
        return self._elapsed_before_pause

    @staticmethod
    def _fmt_time(seconds: int) -> str:
        return f"{seconds // 60:02d}:{seconds % 60:02d}"

    def _visual_state(self) -> Tuple[float, str, str, str, str]:
        """返回 (蓄力条填充比例, 颜色, 阶段文字, 倒计时, 副标题)。"""
        hold = self._hold_seconds()
        paused = (not self._running and not self._finished
                  and (self._elapsed_before_pause > 0 or self._total_reps > 0))
        started = paused or self._running or self._finished

        if self._finished:
            return (0.0, SUCCESS, "完成！", "✓",
                    f"共完成 {self._total_reps} 次 · {self._sets_done} 组")

        if not started:
            return (0.0, TEXT_MUTED, "准备开始", str(hold),
                    "点「开始」开始训练")

        progress = min(
            1.0, self._phase_elapsed / max(0.01, self._phase_duration))
        remaining = max(
            0, int(math.ceil(self._phase_duration - self._phase_elapsed)))

        if self._phase == PHASE_CONTRACT:
            ratio, color, label = progress, SUCCESS, "收紧"
        elif self._phase == PHASE_RELAX:
            ratio, color, label = 1.0 - progress, ACCENT, "放松"
        else:
            ratio, color, label = 0.0, GOLD, "组间休息"

        if paused:
            label = "已暂停"

        if self._phase == PHASE_REST:
            sub = f"已完成 {self._sets_done} 组 · 休息 {REST_SECONDS} 秒"
        else:
            sub = f"第 {self._rep_in_set + 1} / {REPS_PER_SET} 次"

        return (ratio, color, label, str(remaining), sub)

    # ---------- 绘制 ----------
    def _draw_scene(self):
        c = self._canvas
        c.delete("scene")

        ratio, color, label, countdown, sub = self._visual_state()

        # 蓄力条轨道
        c.create_rectangle(BAR_X0, BAR_TOP, BAR_X1, BAR_BOTTOM,
                           fill=BG_INPUT, outline="#2f334d", tags="scene")

        # 蓄力条填充（从底部向上）
        if ratio > 0:
            y_top = BAR_BOTTOM - (BAR_BOTTOM - BAR_TOP) * ratio
            c.create_rectangle(BAR_X0 + 2, y_top, BAR_X1 - 2, BAR_BOTTOM - 2,
                               fill=color, outline="", tags="scene")

        # 右侧文字
        c.create_text(TEXT_CX, 80, text=label, fill=color,
                      font=("Microsoft YaHei UI", 16, "bold"), tags="scene")
        c.create_text(TEXT_CX, 138, text=countdown, fill=TEXT_PRIMARY,
                      font=("Consolas", 40, "bold"), tags="scene")
        c.create_text(TEXT_CX, 188, text=sub, fill=TEXT_MUTED,
                      font=("Microsoft YaHei UI", 9), tags="scene")

        # 底部小提示
        c.create_text(CANVAS_W // 2, CANVAS_H - 14,
                      text="收紧 = 像憋住尿意 / 夹断排便那样向上提",
                      fill=TEXT_MUTED,
                      font=("Microsoft YaHei UI", 8), tags="scene")

    def _draw_progress(self):
        c = self._progress_canvas
        w = c.winfo_width()
        h = c.winfo_height()
        if w <= 1 or h <= 1:
            return
        c.delete("all")

        total = self._total_seconds()
        elapsed = min(int(self._elapsed()), total)
        ratio = elapsed / total if total > 0 else 0.0

        c.create_rectangle(0, 3, w, h - 3, fill=BG_INPUT, outline="")
        fill_w = int(w * ratio)
        if fill_w > 0:
            c.create_rectangle(0, 3, fill_w, h - 3,
                               fill=SUCCESS if ratio < 1 else ACCENT,
                               outline="")

        text = f"进度 {int(ratio * 100)}%    {self._fmt_time(elapsed)} / {self._fmt_time(total)}"
        cx, cy = w // 2, h // 2
        c.create_text(cx + 1, cy + 1, text=text, fill="#0b0c14",
                      font=("Microsoft YaHei UI", 9, "bold"))
        c.create_text(cx, cy, text=text, fill="#ffffff",
                      font=("Microsoft YaHei UI", 9, "bold"))

    def _update_info(self):
        self._count_var.set(
            f"完成 {self._total_reps} 次 · {self._sets_done} 组")
        elapsed = int(self._elapsed())
        self._time_var.set(f"用时 {elapsed // 60:02d}:{elapsed % 60:02d}")

    def _on_duration_changed(self):
        if not self._running:
            self._draw_progress()

    def _on_plan_changed(self):
        if not self._running and not self._finished and self._elapsed_before_pause == 0:
            # 还没开始：预览方案秒数
            self._phase_duration = float(self._hold_seconds())
            self._update_info()
            self._draw_scene()

    # ---------- 阶段推进 ----------
    def _advance_phase(self):
        if self._phase == PHASE_CONTRACT:
            # 收紧结束 -> 放松同样时长
            self._phase = PHASE_RELAX
            self._phase_duration = float(self._hold_seconds())
            self._beep(560)
            return

        if self._phase == PHASE_RELAX:
            # 放松结束：一个完整来回
            self._total_reps += 1
            self._rep_in_set += 1
            if self._rep_in_set >= REPS_PER_SET:
                self._phase = PHASE_REST
                self._phase_duration = float(REST_SECONDS)
                self._sets_done += 1
                self._rep_in_set = 0
                self._beep(420)
            else:
                self._phase = PHASE_CONTRACT
                self._phase_duration = float(self._hold_seconds())
                self._beep(880)
            return

        # 组间休息结束 -> 下一组
        self._phase = PHASE_CONTRACT
        self._phase_duration = float(self._hold_seconds())
        self._beep(988)

    def _beep(self, freq: int):
        if not self._sound_var.get():
            return
        try:
            import winsound
            threading.Thread(
                target=lambda: winsound.Beep(freq, 40), daemon=True
            ).start()
        except Exception:
            pass

    # ---------- 主循环 ----------
    def _tick(self):
        if not self._running:
            return
        try:
            if not self.winfo_exists():
                return
        except Exception:
            return

        now = time.perf_counter()
        self._phase_elapsed = now - self._phase_start

        # 到达设定时长 -> 自动结束
        if self._elapsed() >= self._total_seconds():
            self._finish()
            return

        guard = 0
        while self._phase_elapsed >= self._phase_duration and guard < 4:
            guard += 1
            self._advance_phase()
            self._phase_start = now
            self._phase_elapsed = 0.0

        self._draw_scene()
        self._update_info()
        self._draw_progress()

        try:
            self._after_id = self.after(40, self._tick)
        except Exception:
            pass

    # ---------- 操作 ----------
    def _toggle_start(self):
        if self._running:
            self._pause()
        else:
            self._start()

    def _start(self):
        # 上一轮已完成 -> 开启新一轮
        if self._finished or self._elapsed_before_pause >= self._total_seconds():
            self._elapsed_before_pause = 0.0
            self._total_reps = 0
            self._sets_done = 0
            self._rep_in_set = 0
            self._phase = PHASE_CONTRACT
            self._phase_duration = float(self._hold_seconds())
            self._phase_elapsed = 0.0
            self._finished = False

        self._running = True
        self._start_time = time.perf_counter()
        # 恢复时从暂停处继续本阶段剩余时间
        self._phase_start = self._start_time - self._phase_elapsed

        self._start_btn.configure(text="⏸  暂停", bg=GOLD,
                                  activebackground="#f0c27a")
        self._plan_combo.configure(state="disabled")
        self._duration_combo.configure(state="disabled")
        self._tick()

    def _pause(self):
        self._running = False
        self._elapsed_before_pause += time.perf_counter() - self._start_time
        if self._after_id:
            try:
                self.after_cancel(self._after_id)
            except Exception:
                pass
            self._after_id = None

        self._start_btn.configure(text="▶  继续", bg=SUCCESS,
                                  activebackground="#b5e884")
        self._plan_combo.configure(state="readonly")
        self._duration_combo.configure(state="readonly")
        self._draw_scene()
        self._update_info()
        self._draw_progress()

    def _finish(self):
        self._running = False
        if self._after_id:
            try:
                self.after_cancel(self._after_id)
            except Exception:
                pass
            self._after_id = None
        self._elapsed_before_pause = float(self._total_seconds())
        self._finished = True

        self._start_btn.configure(text="▶  开始", bg=SUCCESS,
                                  activebackground="#b5e884")
        self._plan_combo.configure(state="readonly")
        self._duration_combo.configure(state="readonly")
        self._draw_scene()
        self._update_info()
        self._draw_progress()
        self._beep(1318)

    def _reset(self):
        self._running = False
        self._finished = False
        if self._after_id:
            try:
                self.after_cancel(self._after_id)
            except Exception:
                pass
            self._after_id = None

        self._phase = PHASE_CONTRACT
        self._phase_start = 0.0
        self._phase_elapsed = 0.0
        self._phase_duration = float(self._hold_seconds())
        self._rep_in_set = 0
        self._total_reps = 0
        self._sets_done = 0
        self._start_time = 0.0
        self._elapsed_before_pause = 0.0

        self._start_btn.configure(text="▶  开始", bg=SUCCESS,
                                  activebackground="#b5e884")
        self._plan_combo.configure(state="readonly")
        self._duration_combo.configure(state="readonly")
        self._draw_scene()
        self._update_info()
        self._draw_progress()

    def _on_close(self):
        self._running = False
        if self._after_id:
            try:
                self.after_cancel(self._after_id)
            except Exception:
                pass
            self._after_id = None
        self.destroy()
