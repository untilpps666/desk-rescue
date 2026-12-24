"""重要事项提醒系统 - 踝泵节律操

坐在工位上就能做的踝泵运动节律练习：
左右两条轨道上不断落下薄薄的节拍条，节拍条落到横线时，
对应那只脚做一次「勾脚 → 绷脚」，促进下肢血液循环，缓解久坐不适。

节奏模式：
- 左右交替：左右脚轮流
- 双脚同步：两只脚一起
- 混合节奏：每一拍在单脚/双脚之间混合
- 三种节奏轮换：交替 → 同步 → 混合，每 8 拍切换一种，一整节里全部练到

速度模式：
- 自动变速：每 8 拍自动升降一档
- 固定速度：手动设置 BPM

顶部进度条显示本次练习的完成情况（配合时长选择）。
"""
from __future__ import annotations

import threading
import time
import tkinter as tk
from tkinter import ttk
from typing import Dict, List, Tuple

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
CANVAS_W = 360
CANVAS_H = 340
LANE_LEFT_X0, LANE_LEFT_X1 = 24, 164      # 左脚轨道左右边界
LANE_RIGHT_X0, LANE_RIGHT_X1 = 196, 336   # 右脚轨道左右边界
LANE_LEFT_CX = (LANE_LEFT_X0 + LANE_LEFT_X1) // 2
LANE_RIGHT_CX = (LANE_RIGHT_X0 + LANE_RIGHT_X1) // 2
HIT_Y = 290            # 命中线纵坐标
BLOCK_W = 116          # 节拍条宽度（比车道窄一点，留出边距）
BLOCK_H = 12           # 节拍条厚度（比命中线粗，视觉更扎实）
LEAD_BEATS = 2.0       # 节拍条从顶部落到横线需要的拍数

# ---- 节奏模式 ----
MODE_ALTERNATE = "左右交替"
MODE_SYNC = "双脚同步"
MODE_MIXED = "混合节奏"
MODE_MIX_ALL = "三种节奏轮换"
MODE_CHOICES = [MODE_ALTERNATE, MODE_SYNC, MODE_MIXED, MODE_MIX_ALL]

# 混合节奏的 8 拍循环：B=双脚  L=左脚  R=右脚
_MIXED_PATTERN = ["B", "L", "R", "L", "B", "R", "L", "R"]

# 三种节奏轮换时，每种节奏持续多少拍
_SEGMENT_BEATS = 8
_SEGMENT_NAMES = [MODE_ALTERNATE, MODE_SYNC, MODE_MIXED]

# 自动变速的档位（BPM），每 8 拍切换一档
_AUTO_BPMS = [60, 72, 84, 96, 108, 96, 84, 72]

SPEED_AUTO = "自动变速"
SPEED_FIXED = "固定速度"

# 可选练习时长（分钟）
DURATION_CHOICES = [1, 2, 3, 4, 5, 10, 15, 20, 30]


class AnkleRhythmWindow(tk.Toplevel):
    """踝泵节律操窗口：下落节拍条 + 左右脚提示 + 整体进度。"""

    def __init__(self, parent: tk.Misc):
        super().__init__(parent)
        self.title("🦶 踝泵节律操")
        self.configure(bg=BG_MAIN)
        self.resizable(False, False)
        self.transient(parent)

        # 运行状态
        self._after_id: str | None = None
        self._running = False
        self._blocks: List[Dict] = []     # 正在下落的节拍条
        self._next_hit_time = 0.0         # 下一个节拍的命中时刻
        self._beat_index = 0              # 已排的拍数
        self._speed_index = 0             # 自动变速档位
        self._left_count = 0
        self._right_count = 0
        self._start_time = 0.0
        self._elapsed_before_pause = 0.0
        self._cue_token = 0
        self._both_pending = False        # 双脚拍中第二个节拍条是否已处理

        self._build_ui()
        self._draw_static()
        self._center()
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    # ---------- UI ----------
    def _build_ui(self):
        # 顶部信息条
        info = tk.Frame(self, bg=BG_CARD, padx=10, pady=6)
        info.pack(fill="x")

        self._bpm_var = tk.StringVar(value="60 BPM")
        self._count_var = tk.StringVar(value="左脚 0 · 右脚 0")
        self._time_var = tk.StringVar(value="用时 00:00")

        tk.Label(info, textvariable=self._bpm_var, bg=BG_CARD, fg=ACCENT,
                 font=("Microsoft YaHei UI", 9, "bold")).pack(side="left")
        tk.Label(info, textvariable=self._count_var, bg=BG_CARD,
                 fg=TEXT_SECONDARY,
                 font=("Microsoft YaHei UI", 9)).pack(side="left", padx=(12, 0))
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

        self._duration_var = tk.StringVar(value="10")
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

        # 下落区域
        self._canvas = tk.Canvas(self, width=CANVAS_W, height=CANVAS_H,
                                 bg=BG_MAIN, highlightthickness=0)
        self._canvas.pack(padx=10, pady=(6, 4))

        # 控制行：节奏 / 速度
        ctrl = tk.Frame(self, bg=BG_MAIN, padx=10)
        ctrl.pack(fill="x")

        tk.Label(ctrl, text="节奏", bg=BG_MAIN, fg=TEXT_SECONDARY,
                 font=("Microsoft YaHei UI", 9)).pack(side="left")

        self._mode_var = tk.StringVar(value=MODE_ALTERNATE)
        self._mode_combo = ttk.Combobox(
            ctrl, textvariable=self._mode_var, values=MODE_CHOICES,
            state="readonly", width=9, font=("Microsoft YaHei UI", 9),
        )
        self._mode_combo.pack(side="left", padx=(3, 6))

        tk.Label(ctrl, text="速度", bg=BG_MAIN, fg=TEXT_SECONDARY,
                 font=("Microsoft YaHei UI", 9)).pack(side="left")

        self._speed_var = tk.StringVar(value=SPEED_AUTO)
        self._speed_combo = ttk.Combobox(
            ctrl, textvariable=self._speed_var,
            values=[SPEED_AUTO, SPEED_FIXED],
            state="readonly", width=6, font=("Microsoft YaHei UI", 9),
        )
        self._speed_combo.pack(side="left", padx=(3, 5))
        self._speed_combo.bind(
            "<<ComboboxSelected>>", lambda e: self._on_speed_mode_changed())

        self._fixed_bpm_var = tk.IntVar(value=72)
        self._bpm_spin = ttk.Spinbox(
            ctrl, from_=40, to=140, increment=4,
            textvariable=self._fixed_bpm_var, width=4, state="disabled",
            command=self._on_speed_mode_changed,
        )
        self._bpm_spin.pack(side="left")
        tk.Label(ctrl, text="BPM", bg=BG_MAIN, fg=TEXT_MUTED,
                 font=("Microsoft YaHei UI", 9)).pack(side="left", padx=(3, 0))

        # 提示音开关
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
            bg=ACCENT, fg="#1a1b26", relief="flat", bd=0,
            padx=16, pady=7, cursor="hand2",
            activebackground="#9ab5f5", activeforeground="#1a1b26",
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

        tk.Label(self, text="节拍条落到横线时，对应那只脚做一次：勾脚 → 绷脚",
                 bg=BG_MAIN, fg=TEXT_MUTED,
                 font=("Microsoft YaHei UI", 9)).pack(pady=(0, 8))

    def _draw_static(self):
        """绘制车道、命中线和底部脚位标签。"""
        c = self._canvas
        c.delete("all")

        # 两条车道背景
        c.create_rectangle(LANE_LEFT_X0, 0, LANE_LEFT_X1, HIT_Y,
                           fill="#20233a", outline="")
        c.create_rectangle(LANE_RIGHT_X0, 0, LANE_RIGHT_X1, HIT_Y,
                           fill="#20233a", outline="")

        # 车道分隔虚线
        c.create_line(CANVAS_W // 2, 0, CANVAS_W // 2, HIT_Y,
                      fill="#2f334d", dash=(4, 6))

        # 命中线附近的感应带（半透明效果用点阵模拟）
        c.create_rectangle(12, HIT_Y - 14, CANVAS_W - 12, HIT_Y + 2,
                           fill=ACCENT, outline="", stipple="gray12")

        # 命中线
        c.create_line(12, HIT_Y, CANVAS_W - 12, HIT_Y,
                      fill=ACCENT, width=3)

        # 底部脚位标签
        c.create_text(LANE_LEFT_CX, HIT_Y + 28, text="左脚", fill=ACCENT,
                      font=("Microsoft YaHei UI", 12, "bold"))
        c.create_text(LANE_RIGHT_CX, HIT_Y + 28, text="右脚", fill=SUCCESS,
                      font=("Microsoft YaHei UI", 12, "bold"))
        c.create_text(CANVAS_W // 2, HIT_Y + 28, text="|", fill=TEXT_MUTED,
                      font=("Microsoft YaHei UI", 10))

        # 初始提示
        self._show_cue("点「开始」开始练习", TEXT_SECONDARY, duration=999999)

    def _center(self):
        self.update_idletasks()
        w = self.winfo_width()
        h = self.winfo_height()
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        self.geometry(f"+{(sw - w) // 2}+{max(0, (sh - h) // 2 - 50)}")

    # ---------- 进度 ----------
    def _total_seconds(self) -> int:
        try:
            return max(1, int(self._duration_var.get()) * 60)
        except Exception:
            return 600

    @staticmethod
    def _fmt_time(seconds: int) -> str:
        return f"{seconds // 60:02d}:{seconds % 60:02d}"

    def _draw_progress(self):
        """绘制顶部整体进度条（含百分比与时长的文字）。"""
        c = self._progress_canvas
        w = c.winfo_width()
        h = c.winfo_height()
        if w <= 1 or h <= 1:
            return
        c.delete("all")

        total = self._total_seconds()
        elapsed = min(int(self._elapsed()), total)
        ratio = elapsed / total if total > 0 else 0.0

        # 轨道
        c.create_rectangle(0, 3, w, h - 3, fill=BG_INPUT, outline="")
        # 已完成部分
        fill_w = int(w * ratio)
        if fill_w > 0:
            c.create_rectangle(0, 3, fill_w, h - 3,
                               fill=ACCENT if ratio < 1 else SUCCESS,
                               outline="")
        # 文字（深色描边 + 白字，保证在填充区和轨道上都看得清）
        text = f"进度 {int(ratio * 100)}%    {self._fmt_time(elapsed)} / {self._fmt_time(total)}"
        cx, cy = w // 2, h // 2
        c.create_text(cx + 1, cy + 1, text=text, fill="#0b0c14",
                      font=("Microsoft YaHei UI", 9, "bold"))
        c.create_text(cx, cy, text=text, fill="#ffffff",
                      font=("Microsoft YaHei UI", 9, "bold"))

    def _on_duration_changed(self):
        if not self._running:
            self._draw_progress()

    # ---------- 节拍逻辑 ----------
    def _current_bpm(self) -> int:
        if self._speed_var.get() == SPEED_AUTO:
            return _AUTO_BPMS[self._speed_index % len(_AUTO_BPMS)]
        try:
            return max(30, min(180, int(self._fixed_bpm_var.get())))
        except Exception:
            return 72

    def _next_pattern(self) -> Tuple[str, ...]:
        """返回本拍要做动作的脚：("L",) / ("R",) / ("L", "R")。"""
        idx = self._beat_index
        self._beat_index += 1

        # 自动变速：每 8 拍换一档
        if self._speed_var.get() == SPEED_AUTO and idx > 0 and idx % _SEGMENT_BEATS == 0:
            self._speed_index += 1

        mode = self._mode_var.get()

        if mode == MODE_MIX_ALL:
            # 三种节奏轮换：每 8 拍切换一次（交替 → 同步 → 混合）
            seg = (idx // _SEGMENT_BEATS) % len(_SEGMENT_NAMES)
            if idx % _SEGMENT_BEATS == 0:
                self._show_cue(f"切换节奏：{_SEGMENT_NAMES[seg]}",
                               GOLD, duration=1400)
            if seg == 0:
                return ("L",) if idx % 2 == 0 else ("R",)
            if seg == 1:
                return ("L", "R")
            sym = _MIXED_PATTERN[idx % len(_MIXED_PATTERN)]
            return ("L", "R") if sym == "B" else (sym,)

        if mode == MODE_SYNC:
            return ("L", "R")
        if mode == MODE_ALTERNATE:
            return ("L",) if idx % 2 == 0 else ("R",)

        sym = _MIXED_PATTERN[idx % len(_MIXED_PATTERN)]
        return ("L", "R") if sym == "B" else (sym,)

    def _spawn_beat(self, hit_time: float, interval: float):
        """在指定命中时刻生成节拍条（提前 LEAD_BEATS 拍出现在顶部）。"""
        pattern = self._next_pattern()
        both = len(pattern) == 2
        spawn_time = hit_time - interval * LEAD_BEATS

        for lane in pattern:
            cx = LANE_LEFT_CX if lane == "L" else LANE_RIGHT_CX
            color = ACCENT if lane == "L" else SUCCESS
            try:
                item = self._canvas.create_rectangle(
                    cx - BLOCK_W / 2, -BLOCK_H,
                    cx + BLOCK_W / 2, 0,
                    fill=color, outline="", tags="block",
                )
            except Exception:
                return
            self._blocks.append({
                "id": item,
                "lane": lane,
                "spawn": spawn_time,
                "hit": hit_time,
                "both": both,
            })

    def _hit(self, lane: str, both: bool):
        """节拍条到达横线：计数、闪灯、弹提示、响一声。"""
        if both:
            if self._both_pending:
                # 双脚拍：第二个节拍条只做消除，不重复计数/提示
                self._both_pending = False
                return
            self._both_pending = True
            self._left_count += 1
            self._right_count += 1
            self._flash(LANE_LEFT_X0, LANE_LEFT_X1, ACCENT)
            self._flash(LANE_RIGHT_X0, LANE_RIGHT_X1, SUCCESS)
            self._show_cue("双脚 · 一起勾脚", GOLD)
            self._beep(988)
            return

        if lane == "L":
            self._left_count += 1
            self._flash(LANE_LEFT_X0, LANE_LEFT_X1, ACCENT)
            self._show_cue("左脚 · 勾脚", ACCENT)
            self._beep(880)
        else:
            self._right_count += 1
            self._flash(LANE_RIGHT_X0, LANE_RIGHT_X1, SUCCESS)
            self._show_cue("右脚 · 勾脚", SUCCESS)
            self._beep(1175)

    def _flash(self, x0: float, x1: float, color: str):
        """轨道整条闪一下。"""
        try:
            rid = self._canvas.create_rectangle(
                x0, 0, x1, HIT_Y,
                fill=color, outline="", stipple="gray50", tags="flash",
            )
            self.after(140, lambda: self._safe_delete(rid))
        except Exception:
            pass

    def _show_cue(self, text: str, color: str, duration: int = 380):
        """在画布顶部显示节拍提示。"""
        self._cue_token += 1
        token = self._cue_token
        try:
            self._canvas.delete("cue")
            self._canvas.create_text(
                CANVAS_W // 2, 32, text=text, fill=color,
                font=("Microsoft YaHei UI", 16, "bold"), tags="cue",
            )
        except Exception:
            return
        self.after(duration, lambda: self._clear_cue(token))

    def _clear_cue(self, token: int):
        if token != self._cue_token:
            return
        try:
            self._canvas.delete("cue")
        except Exception:
            pass

    def _beep(self, freq: int):
        """提示音（独立线程播放，避免阻塞界面）。左脚音低、右脚音高。"""
        if not self._sound_var.get():
            return
        try:
            import winsound
            threading.Thread(
                target=lambda: winsound.Beep(freq, 35), daemon=True
            ).start()
        except Exception:
            pass

    def _safe_delete(self, item):
        try:
            self._canvas.delete(item)
        except Exception:
            pass

    # ---------- 时间 ----------
    def _elapsed(self) -> float:
        if self._running:
            return self._elapsed_before_pause + (
                time.perf_counter() - self._start_time)
        return self._elapsed_before_pause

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

        # 到达设定时长 -> 自动结束
        if self._elapsed() >= self._total_seconds():
            self._finish()
            return

        # 生成节拍条（最多补 8 拍，防止长时间卡顿后一次涌出）
        for _ in range(8):
            interval = 60.0 / self._current_bpm()
            spawn_time = self._next_hit_time - interval * LEAD_BEATS
            if spawn_time > now:
                break
            self._spawn_beat(self._next_hit_time, interval)
            self._next_hit_time += interval

        # 移动节拍条
        for b in list(self._blocks):
            span = b["hit"] - b["spawn"]
            progress = 1.0 if span <= 0 else (now - b["spawn"]) / span
            if progress >= 1.0:
                self._safe_delete(b["id"])
                self._blocks.remove(b)
                self._hit(b["lane"], b.get("both", False))
                continue
            y_top = progress * HIT_Y - BLOCK_H
            cx = LANE_LEFT_CX if b["lane"] == "L" else LANE_RIGHT_CX
            try:
                self._canvas.coords(
                    b["id"],
                    cx - BLOCK_W / 2, y_top,
                    cx + BLOCK_W / 2, y_top + BLOCK_H,
                )
            except Exception:
                pass

        # 刷新顶部信息与进度
        bpm_text = f"{self._current_bpm()} BPM"
        if self._speed_var.get() == SPEED_AUTO:
            bpm_text += "（自动）"
        self._bpm_var.set(bpm_text)
        self._count_var.set(
            f"左脚 {self._left_count} · 右脚 {self._right_count}")
        elapsed = int(self._elapsed())
        self._time_var.set(f"用时 {elapsed // 60:02d}:{elapsed % 60:02d}")
        self._draw_progress()

        try:
            self._after_id = self.after(16, self._tick)
        except Exception:
            pass

    # ---------- 操作 ----------
    def _toggle_start(self):
        if self._running:
            self._pause()
        else:
            self._start()

    def _start(self):
        # 上一轮已经练满时长 -> 视为新一轮
        if self._elapsed_before_pause >= self._total_seconds():
            self._elapsed_before_pause = 0.0
            self._beat_index = 0
            self._speed_index = 0
            self._left_count = 0
            self._right_count = 0

        self._running = True
        self._start_time = time.perf_counter()

        # 清掉残留节拍条，重新排节拍
        self._blocks.clear()
        self._canvas.delete("block")
        self._both_pending = False

        interval = 60.0 / self._current_bpm()
        self._next_hit_time = self._start_time + interval * LEAD_BEATS

        self._start_btn.configure(text="⏸  暂停", bg=GOLD,
                                  activebackground="#f0c27a")
        self._mode_combo.configure(state="disabled")
        self._speed_combo.configure(state="disabled")
        self._bpm_spin.configure(state="disabled")
        self._duration_combo.configure(state="disabled")
        self._show_cue("准备…", TEXT_SECONDARY, duration=1200)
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
        self._blocks.clear()
        self._canvas.delete("block")
        self._start_btn.configure(text="▶  继续", bg=ACCENT,
                                  activebackground="#9ab5f5")
        self._mode_combo.configure(state="readonly")
        self._speed_combo.configure(state="readonly")
        self._duration_combo.configure(state="readonly")
        self._on_speed_mode_changed()
        self._draw_progress()
        self._show_cue("已暂停", TEXT_SECONDARY, duration=999999)

    def _finish(self):
        """练满设定时长：自动结束并给出完成提示。"""
        self._running = False
        if self._after_id:
            try:
                self.after_cancel(self._after_id)
            except Exception:
                pass
            self._after_id = None
        self._blocks.clear()
        self._canvas.delete("block")
        self._elapsed_before_pause = float(self._total_seconds())

        self._start_btn.configure(text="▶  开始", bg=ACCENT,
                                  activebackground="#9ab5f5")
        self._mode_combo.configure(state="readonly")
        self._speed_combo.configure(state="readonly")
        self._duration_combo.configure(state="readonly")
        self._on_speed_mode_changed()
        self._draw_progress()

        self._count_var.set(
            f"左脚 {self._left_count} · 右脚 {self._right_count}")
        elapsed = int(self._elapsed())
        self._time_var.set(f"用时 {elapsed // 60:02d}:{elapsed % 60:02d}")
        self._show_cue("完成！脚踝舒服多了 🎉", SUCCESS, duration=999999)
        self._beep(1318)

    def _reset(self):
        self._running = False
        if self._after_id:
            try:
                self.after_cancel(self._after_id)
            except Exception:
                pass
            self._after_id = None
        self._blocks.clear()
        self._canvas.delete("block")
        self._canvas.delete("flash")
        self._beat_index = 0
        self._speed_index = 0
        self._left_count = 0
        self._right_count = 0
        self._elapsed_before_pause = 0.0
        self._start_time = 0.0
        self._both_pending = False
        self._start_btn.configure(text="▶  开始", bg=ACCENT,
                                  activebackground="#9ab5f5")
        self._mode_combo.configure(state="readonly")
        self._speed_combo.configure(state="readonly")
        self._duration_combo.configure(state="readonly")
        self._on_speed_mode_changed()
        self._bpm_var.set(f"{self._current_bpm()} BPM")
        self._count_var.set("左脚 0 · 右脚 0")
        self._time_var.set("用时 00:00")
        self._draw_progress()
        self._show_cue("点「开始」开始练习", TEXT_SECONDARY, duration=999999)

    def _on_speed_mode_changed(self):
        fixed = self._speed_var.get() == SPEED_FIXED
        try:
            self._bpm_spin.configure(state="normal" if fixed else "disabled")
        except Exception:
            pass
        if not self._running:
            bpm_text = f"{self._current_bpm()} BPM"
            if not fixed:
                bpm_text += "（自动）"
            self._bpm_var.set(bpm_text)

    def _on_close(self):
        self._running = False
        if self._after_id:
            try:
                self.after_cancel(self._after_id)
            except Exception:
                pass
            self._after_id = None
        self.destroy()
