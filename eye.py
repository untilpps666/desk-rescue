"""重要事项提醒系统 - 光点追随眼球操

坐在工位上就能做的护眼训练：
屏幕上一个小光点按十字 / 圆圈 / 8 字路线缓慢移动，
窗口按屏幕尺寸铺满全屏，光点活动范围覆盖整块屏幕，
头部保持不动，只用眼睛跟随光点，达到活动眼外肌、缓解视疲劳的效果。

路线模式：
- 混合路线：十字 → 圆圈 → 8 字，自动循环（推荐）
- 十字 / 圆圈 / 8 字：固定单一路线

速度：慢 / 中 / 快，控制光点移动的快慢。
顶部进度条配合时长选择，练满自动结束。
"""
from __future__ import annotations

import ctypes
import math
import threading
import time
import tkinter as tk
from collections import deque
from tkinter import ttk

# ---- 配色（与主界面一致的浅色主题） ----
BG_MAIN = "#f4f7fb"
BG_CARD = "#ffffff"
BG_INPUT = "#eef3fa"
TEXT_PRIMARY = "#22303f"
TEXT_SECONDARY = "#5b6b80"
TEXT_MUTED = "#96a3b5"
ACCENT = "#2f7cf6"
ACCENT_HOVER = "#5b9bff"
SUCCESS = "#2fa76b"
GOLD = "#d98324"
BORDER = "#dde5f0"

# ---- 画布初始尺寸（打开后按屏幕尺寸铺满全屏，实际尺寸随窗口变化） ----
CANVAS_W = 900
CANVAS_H = 560

# ---- 动画 ----
TARGET_FPS = 60
_FRAME_INTERVAL = 1.0 / TARGET_FPS
TRAIL_LEN = 28            # 拖尾采样点数
TRAIL_SPACING = 4.5       # 拖尾点间距（像素），越小拖尾越连续
_HISTORY_LEN = 40         # 记录的历史位置帧数

# ---- 追随区域背景方案 ----
BG_DARK = "深色护眼"
BG_SOFT = "柔和浅色"
BG_CHOICES = [BG_DARK, BG_SOFT]

_BG_PALETTES = {
    BG_DARK: {
        "bg": "#1b242c",
        "guide": "#36485a",
        "center": "#42576b",
        "cue": "#9cc3ff",
        "hint": "#7f95a8",
        "dot": ("#2f4054", "#4d6a8c", "#ffd166"),
        "ring": "#6fa8ff",
        "hi": "#fff6d8",
    },
    BG_SOFT: {
        "bg": "#edf2ef",
        "guide": "#c5d4cc",
        "center": "#b9cabf",
        "cue": ACCENT,
        "hint": "#7d8f86",
        "dot": ("#dbe9ff", "#a9c9ff", ACCENT),
        "ring": ACCENT,
        "hi": "#ffffff",
    },
}

# ---- 路线 ----
ROUTE_MIX = "混合路线"
ROUTE_CROSS = "十字"
ROUTE_X = "对角 X"
ROUTE_CIRCLE = "圆圈"
ROUTE_EIGHT = "8 字"
ROUTE_SQUARE = "方形"
ROUTE_HSCAN = "横扫"
ROUTE_VSCAN = "竖扫"
ROUTE_SPIRAL = "螺旋"
ROUTE_CHOICES = [
    ROUTE_MIX, ROUTE_CROSS, ROUTE_X, ROUTE_CIRCLE,
    ROUTE_EIGHT, ROUTE_SQUARE, ROUTE_HSCAN, ROUTE_VSCAN, ROUTE_SPIRAL,
]

# 混合路线时依次循环的路线
_MIX_ORDER = [
    ROUTE_CROSS, ROUTE_X, ROUTE_CIRCLE, ROUTE_EIGHT,
    ROUTE_SQUARE, ROUTE_HSCAN, ROUTE_VSCAN, ROUTE_SPIRAL,
]

# 各路线一个完整周期的基础时长（秒）
_ROUTE_SECONDS = {
    ROUTE_CROSS: 12.0,
    ROUTE_X: 12.0,
    ROUTE_CIRCLE: 10.0,
    ROUTE_EIGHT: 12.0,
    ROUTE_SQUARE: 12.0,
    ROUTE_HSCAN: 8.0,
    ROUTE_VSCAN: 8.0,
    ROUTE_SPIRAL: 14.0,
}

# 速度倍率（数值越小，光点移动越快）
SPEED_SLOW = "慢"
SPEED_MID = "中"
SPEED_FAST = "快"
SPEED_CHOICES = [SPEED_SLOW, SPEED_MID, SPEED_FAST]
_SPEED_FACTOR = {SPEED_SLOW: 1.25, SPEED_MID: 1.0, SPEED_FAST: 0.7}

# 可选练习时长（分钟）
DURATION_CHOICES = [1, 2, 3, 5, 10]

# 十字路线的关键点（归一化坐标，-1..1）
_CROSS_POINTS = [
    (0, 0), (0, -1), (0, 0), (1, 0),
    (0, 0), (0, 1), (0, 0), (-1, 0), (0, 0),
]

# 对角 X 路线的关键点
_X_POINTS = [
    (0, 0), (-1, -1), (0, 0), (1, 1),
    (0, 0), (1, -1), (0, 0), (-1, 1), (0, 0),
]

# 方形路线的关键点（从左上角开始顺时针一周）
_SQUARE_POINTS = [
    (-1, -1), (1, -1), (1, 1), (-1, 1), (-1, -1),
]

# 关键点插值的路线
_KEYFRAMES = {
    ROUTE_CROSS: _CROSS_POINTS,
    ROUTE_X: _X_POINTS,
    ROUTE_SQUARE: _SQUARE_POINTS,
}


def _mix(c1: str, c2: str, k: float) -> str:
    """按比例混合两个 #rrggbb 颜色（k=0 取 c1，k=1 取 c2）。"""
    k = max(0.0, min(1.0, k))
    out = []
    for i in (1, 3, 5):
        a = int(c1[i:i + 2], 16)
        b = int(c2[i:i + 2], 16)
        out.append(int(round(a + (b - a) * k)))
    return "#%02x%02x%02x" % tuple(out)


def _ease(f: float) -> float:
    """缓入缓出：让光点在关键点附近速度连续变化，不再生硬折返。"""
    return 0.5 - 0.5 * math.cos(math.pi * f)


def _set_timer_resolution(high: bool):
    """Windows 默认定时器粒度约 15.6ms，会让 after() 的帧间隔忽长忽短；
    临时调到 1ms 让动画更顺滑，停止时恢复。"""
    try:
        winmm = ctypes.windll.winmm
        if high:
            winmm.timeBeginPeriod(1)
        else:
            winmm.timeEndPeriod(1)
    except Exception:
        pass


class EyeFollowWindow(tk.Toplevel):
    """光点追随眼球操窗口：光点按路线移动，眼睛跟随。"""

    def __init__(self, parent: tk.Misc):
        super().__init__(parent)
        self.title("👀 眼球追随操")
        self.configure(bg=BG_MAIN)
        self.resizable(False, False)
        self.transient(parent)

        self._after_id: str | None = None
        self._running = False
        self._finished = False
        self._route_index = 0
        self._route_elapsed = 0.0
        self._route_start = 0.0
        self._start_time = 0.0
        self._elapsed_before_pause = 0.0

        # 小球与动画状态
        self._ball_ready = False
        self._trail: deque[tuple[float, float]] = deque(maxlen=_HISTORY_LEN)
        self._phase = 0.0
        self._dot_pos = (0.0, 0.0)
        self._last_tick_at = 0.0
        self._next_frame_at = 0.0
        self._timer_high = False
        self._last_info_sec = -1
        self._last_progress_key: tuple | None = None

        # 画布实际尺寸与轨迹半径（随窗口大小动态更新）
        self._canvas_w = CANVAS_W
        self._canvas_h = CANVAS_H
        self._cx = CANVAS_W / 2
        self._cy = CANVAS_H / 2
        self._rx = (CANVAS_W - 160) / 2
        self._ry = (CANVAS_H - 200) / 2

        self._build_ui()
        self._go_fullscreen()
        self._build_ball()
        self._update_route_visuals()
        self._update_info()
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    # ---------- UI ----------
    def _build_ui(self):
        # 顶部信息条
        info = tk.Frame(self, bg=BG_CARD, padx=10, pady=6)
        info.pack(fill="x")

        self._route_var = tk.StringVar(value="十字")
        self._time_var = tk.StringVar(value="用时 00:00")

        tk.Label(info, textvariable=self._route_var, bg=BG_CARD, fg=ACCENT,
                 font=("Microsoft YaHei UI", 9, "bold")).pack(side="left")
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

        self._duration_var = tk.StringVar(value="3")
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

        # 追随区域（铺满剩余空间，默认深色护眼底色）
        self._canvas = tk.Canvas(self, width=CANVAS_W, height=CANVAS_H,
                                 bg=_BG_PALETTES[BG_DARK]["bg"],
                                 highlightthickness=1,
                                 highlightbackground=_BG_PALETTES[BG_DARK]["bg"])
        self._canvas.pack(fill="both", expand=True, padx=10, pady=(6, 4))
        self._canvas.bind("<Configure>", self._on_canvas_resize)

        # 控制行：路线 / 速度（居中，避免全屏时被拉散）
        ctrl = tk.Frame(self, bg=BG_MAIN, padx=10)
        ctrl.pack(pady=(2, 0))

        tk.Label(ctrl, text="路线", bg=BG_MAIN, fg=TEXT_SECONDARY,
                 font=("Microsoft YaHei UI", 9)).pack(side="left")

        self._mode_var = tk.StringVar(value=ROUTE_MIX)
        self._mode_combo = ttk.Combobox(
            ctrl, textvariable=self._mode_var, values=ROUTE_CHOICES,
            state="readonly", width=9, font=("Microsoft YaHei UI", 9),
        )
        self._mode_combo.pack(side="left", padx=(3, 8))
        self._mode_combo.bind(
            "<<ComboboxSelected>>", lambda e: self._on_mode_changed())

        tk.Label(ctrl, text="速度", bg=BG_MAIN, fg=TEXT_SECONDARY,
                 font=("Microsoft YaHei UI", 9)).pack(side="left")

        self._speed_var = tk.StringVar(value=SPEED_MID)
        self._speed_combo = ttk.Combobox(
            ctrl, textvariable=self._speed_var, values=SPEED_CHOICES,
            state="readonly", width=4, font=("Microsoft YaHei UI", 9),
        )
        self._speed_combo.pack(side="left", padx=(3, 6))
        self._speed_combo.bind(
            "<<ComboboxSelected>>", lambda e: self._on_mode_changed())

        tk.Label(ctrl, text="背景", bg=BG_MAIN, fg=TEXT_SECONDARY,
                 font=("Microsoft YaHei UI", 9)).pack(side="left")

        self._bg_var = tk.StringVar(value=BG_DARK)
        self._bg_combo = ttk.Combobox(
            ctrl, textvariable=self._bg_var, values=BG_CHOICES,
            state="readonly", width=8, font=("Microsoft YaHei UI", 9),
        )
        self._bg_combo.pack(side="left", padx=(3, 6))
        self._bg_combo.bind(
            "<<ComboboxSelected>>", lambda e: self._apply_palette())

        self._sound_var = tk.BooleanVar(value=True)
        tk.Checkbutton(
            ctrl, text="声音", variable=self._sound_var,
            bg=BG_MAIN, fg=TEXT_SECONDARY, selectcolor="#ffffff",
            activebackground=BG_MAIN, activeforeground=TEXT_PRIMARY,
            font=("Microsoft YaHei UI", 9), bd=0, highlightthickness=0,
            cursor="hand2",
        ).pack(side="left", padx=(16, 0))

        # 按钮行（居中，固定宽度）
        btns = tk.Frame(self, bg=BG_MAIN, pady=8)
        btns.pack()

        self._start_btn = tk.Button(
            btns, text="▶  开始",
            font=("Microsoft YaHei UI", 10, "bold"),
            bg=ACCENT, fg="#ffffff", relief="flat", bd=0,
            width=14, pady=8, cursor="hand2",
            activebackground=ACCENT_HOVER, activeforeground="#ffffff",
            command=self._toggle_start,
        )
        self._start_btn.pack(side="left", padx=(0, 8))

        self._reset_btn = tk.Button(
            btns, text="↺  重置",
            font=("Microsoft YaHei UI", 10),
            bg=BG_INPUT, fg=TEXT_PRIMARY, relief="flat", bd=0,
            width=10, pady=8, cursor="hand2",
            activebackground="#dfe9f7", activeforeground=TEXT_PRIMARY,
            command=self._reset,
        )
        self._reset_btn.pack(side="left")

        tk.Label(self, text="头不动，只转动眼睛跟随光点（不适请停止）",
                 bg=BG_MAIN, fg=TEXT_MUTED,
                 font=("Microsoft YaHei UI", 9)).pack(pady=(0, 8))

    def _go_fullscreen(self):
        """读取屏幕尺寸，把窗口铺满整个屏幕（保留标题栏，可随时还原）。"""
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        self.geometry(f"{sw}x{sh}+0+0")
        self.resizable(True, True)
        self.after(30, self._zoom)

    def _zoom(self):
        try:
            self.state("zoomed")
        except Exception:
            pass

    def _on_canvas_resize(self, event):
        """窗口/画布尺寸变化时，重新计算轨迹中心与半径。"""
        w = max(1, event.width)
        h = max(1, event.height)
        self._canvas_w = w
        self._canvas_h = h
        self._cx = w / 2
        self._cy = h / 2
        # 留出少量边距，让光点轨迹尽量铺开到屏幕边缘
        self._rx = max(80.0, (w - 160) / 2)
        self._ry = max(60.0, (h - 200) / 2)

        route = self._current_route()
        self._draw_guide(route)
        self._show_cue(route)
        duration = self._route_duration(route)
        t = (self._route_elapsed / duration) if duration > 0 else 0.0
        x, y = self._route_point(route, t)
        self._render_ball(x, y)

    # ---------- 状态 ----------
    def _total_seconds(self) -> int:
        try:
            return max(1, int(self._duration_var.get()) * 60)
        except Exception:
            return 180

    def _elapsed(self) -> float:
        if self._running:
            return self._elapsed_before_pause + (
                time.perf_counter() - self._start_time)
        return self._elapsed_before_pause

    @staticmethod
    def _fmt_time(seconds: int) -> str:
        return f"{seconds // 60:02d}:{seconds % 60:02d}"

    def _current_route(self) -> str:
        mode = self._mode_var.get()
        if mode == ROUTE_MIX:
            return _MIX_ORDER[self._route_index % len(_MIX_ORDER)]
        return mode

    def _route_duration(self, route: str) -> float:
        base = _ROUTE_SECONDS.get(route, 12.0)
        return base * _SPEED_FACTOR.get(self._speed_var.get(), 1.0)

    # ---------- 路线坐标 ----------
    @staticmethod
    def _keyframe_point(points, t: float):
        """在关键点之间插值（每段缓入缓出）。"""
        seg = t * (len(points) - 1)
        i = min(int(seg), len(points) - 2)
        f = _ease(seg - i)
        x0, y0 = points[i]
        x1, y1 = points[i + 1]
        return x0 + (x1 - x0) * f, y0 + (y1 - y0) * f

    def _route_point(self, route: str, t: float):
        """按周期进度 t(0~1) 计算光点坐标（随画布尺寸自适应）。"""
        t = t % 1.0
        cx, cy, rx, ry = self._cx, self._cy, self._rx, self._ry

        # 十字 / 对角 X / 方形：关键点插值
        points = _KEYFRAMES.get(route)
        if points:
            x, y = self._keyframe_point(points, t)
            return cx + x * rx, cy + y * ry

        if route == ROUTE_CIRCLE:
            ang = 2 * math.pi * t
            return cx + math.sin(ang) * rx, cy - math.cos(ang) * ry

        if route == ROUTE_HSCAN:
            # 左右扫视：两端稍慢、中间快，更自然
            return cx - math.cos(2 * math.pi * t) * rx, cy

        if route == ROUTE_VSCAN:
            return cx, cy - math.cos(2 * math.pi * t) * ry

        if route == ROUTE_SPIRAL:
            # 螺旋：从中心向外转两圈，再收回中心
            ang = 4 * math.pi * t
            r = math.sin(math.pi * t)
            return (cx + math.sin(ang) * rx * r,
                    cy - math.cos(ang) * ry * r)

        # 8 字（横着的无穷符号）
        ang = 2 * math.pi * t
        return (cx + math.sin(ang) * rx,
                cy + math.sin(2 * ang) * ry * 0.5)

    # ---------- 绘制 ----------
    def _palette(self) -> dict:
        return _BG_PALETTES.get(self._bg_var.get(),
                                _BG_PALETTES[BG_DARK])

    @staticmethod
    def _trail_colors(p: dict) -> list[str]:
        """拖尾颜色：从光环色渐变到底色，越靠后越淡。"""
        return [_mix(p["ring"], p["bg"], 0.2 + 0.77 * (i + 1) / TRAIL_LEN)
                for i in range(TRAIL_LEN)]

    def _build_ball(self):
        """创建小球图层：拖尾 / 双层光晕 / 旋转光环 / 核心 / 高光 / 卫星点。"""
        p = self._palette()
        c = self._canvas
        self._trail_ids = [
            c.create_oval(0, 0, 0, 0, fill=col, outline="", tags="ball")
            for col in self._trail_colors(p)
        ]
        self._halo_ids = [
            c.create_oval(0, 0, 0, 0, fill=p["dot"][0], outline="",
                          tags="ball"),
            c.create_oval(0, 0, 0, 0, fill=p["dot"][1], outline="",
                          tags="ball"),
        ]
        self._ring_ids = [
            c.create_arc(0, 0, 0, 0, start=0, extent=90, style="arc",
                         outline=p["ring"], width=2, tags="ball"),
            c.create_arc(0, 0, 0, 0, start=180, extent=60, style="arc",
                         outline=p["ring"], width=2, tags="ball"),
        ]
        self._core_id = c.create_oval(0, 0, 0, 0, fill=p["dot"][2],
                                     outline="", tags="ball")
        self._hi_id = c.create_oval(0, 0, 0, 0, fill=p["hi"], outline="",
                                    tags="ball")
        self._sat_id = c.create_oval(0, 0, 0, 0, fill=p["ring"], outline="",
                                     tags="ball")
        self._ball_ready = True

    def _apply_ball_colors(self):
        p = self._palette()
        c = self._canvas
        for item, color in zip(self._trail_ids, self._trail_colors(p)):
            c.itemconfigure(item, fill=color)
        c.itemconfigure(self._halo_ids[0], fill=p["dot"][0])
        c.itemconfigure(self._halo_ids[1], fill=p["dot"][1])
        for item in self._ring_ids:
            c.itemconfigure(item, outline=p["ring"])
        c.itemconfigure(self._core_id, fill=p["dot"][2])
        c.itemconfigure(self._hi_id, fill=p["hi"])
        c.itemconfigure(self._sat_id, fill=p["ring"])

    def _apply_palette(self):
        """切换底色方案：更新画布底色、小球、引导线与提示文字。"""
        p = self._palette()
        try:
            self._canvas.configure(bg=p["bg"],
                                   highlightbackground=p["bg"])
            self._apply_ball_colors()
            self._render_ball(*self._dot_pos)
        except Exception:
            pass
        route = self._current_route()
        self._draw_guide(route)
        self._show_cue(route)

    def _trail_points(self, x: float, y: float) -> list[tuple[float, float]]:
        """沿历史轨迹按固定间距取拖尾点（由近到远），保证拖尾连续不脱节。"""
        pts = [(x, y)] + list(reversed(self._trail))
        out: list[tuple[float, float]] = []
        cx, cy = pts[0]
        remaining = TRAIL_SPACING
        for nx, ny in pts[1:]:
            seg = math.hypot(nx - cx, ny - cy)
            while seg >= remaining and len(out) < TRAIL_LEN:
                k = remaining / seg
                cx += (nx - cx) * k
                cy += (ny - cy) * k
                out.append((cx, cy))
                seg = math.hypot(nx - cx, ny - cy)
                remaining = TRAIL_SPACING
            if len(out) >= TRAIL_LEN:
                break
            remaining -= seg
            cx, cy = nx, ny
        while len(out) < TRAIL_LEN:
            out.append((x, y))
        return out

    def _render_ball(self, x: float, y: float):
        """把小球画到 (x, y)：拖尾 + 呼吸光晕 + 反向旋转光环 + 核心 + 高光 + 卫星点。"""
        if not self._ball_ready:
            return
        c = self._canvas
        self._dot_pos = (x, y)

        pulse = 0.5 + 0.5 * math.sin(self._phase * 2 * math.pi * 0.8)
        r_far = 21.0 + 5.0 * pulse
        r_near = 13.0 + 2.0 * pulse
        r_core = 7.5
        r_ring = r_far + 4.0

        # 拖尾：越靠后越小越淡
        for i, (px, py) in enumerate(self._trail_points(x, y)):
            r = r_core * (1.0 - 0.8 * (i + 1) / TRAIL_LEN)
            c.coords(self._trail_ids[i], px - r, py - r, px + r, py + r)

        c.coords(self._halo_ids[0], x - r_far, y - r_far, x + r_far, y + r_far)
        c.coords(self._halo_ids[1], x - r_near, y - r_near, x + r_near, y + r_near)

        # 两段反向旋转的光环
        ang = (self._phase * 150.0) % 360.0
        for item, a in zip(self._ring_ids,
                           (ang, (180.0 - ang * 1.7) % 360.0)):
            c.coords(item, x - r_ring, y - r_ring, x + r_ring, y + r_ring)
            c.itemconfigure(item, start=a)

        c.coords(self._core_id, x - r_core, y - r_core, x + r_core, y + r_core)
        c.coords(self._hi_id, x - 5.5, y - 5.5, x - 1.5, y - 1.5)

        # 绕着小球转的卫星点
        a = self._phase * 2 * math.pi * 1.1
        sx = x + math.cos(a) * r_ring
        sy = y + math.sin(a) * r_ring
        c.coords(self._sat_id, sx - 3, sy - 3, sx + 3, sy + 3)

    def _draw_guide(self, route: str):
        """画出当前路线的淡色引导线，方便知道光点会往哪走。"""
        c = self._canvas
        c.delete("guide")
        p = self._palette()
        guide = p["guide"]
        center_color = p["center"]

        if route == ROUTE_CROSS:
            c.create_line(self._cx, self._cy - self._ry,
                          self._cx, self._cy + self._ry,
                          fill=guide, width=2, dash=(4, 6), tags="guide")
            c.create_line(self._cx - self._rx, self._cy,
                          self._cx + self._rx, self._cy,
                          fill=guide, width=2, dash=(4, 6), tags="guide")
        elif route == ROUTE_X:
            c.create_line(self._cx - self._rx, self._cy - self._ry,
                          self._cx + self._rx, self._cy + self._ry,
                          fill=guide, width=2, dash=(4, 6), tags="guide")
            c.create_line(self._cx + self._rx, self._cy - self._ry,
                          self._cx - self._rx, self._cy + self._ry,
                          fill=guide, width=2, dash=(4, 6), tags="guide")
        elif route == ROUTE_CIRCLE:
            c.create_oval(self._cx - self._rx, self._cy - self._ry,
                          self._cx + self._rx, self._cy + self._ry,
                          outline=guide, width=2, dash=(4, 6), tags="guide")
        elif route == ROUTE_SQUARE:
            c.create_rectangle(self._cx - self._rx, self._cy - self._ry,
                               self._cx + self._rx, self._cy + self._ry,
                               outline=guide, width=2, dash=(4, 6),
                               tags="guide")
        elif route == ROUTE_HSCAN:
            c.create_line(self._cx - self._rx, self._cy,
                          self._cx + self._rx, self._cy,
                          fill=guide, width=2, dash=(4, 6), tags="guide")
        elif route == ROUTE_VSCAN:
            c.create_line(self._cx, self._cy - self._ry,
                          self._cx, self._cy + self._ry,
                          fill=guide, width=2, dash=(4, 6), tags="guide")
        else:
            # 8 字 / 螺旋：按采样点画曲线
            pts = []
            for i in range(121):
                x, y = self._route_point(route, i / 120.0)
                pts.extend([x, y])
            c.create_line(*pts, fill=guide, width=2, dash=(4, 6),
                          smooth=True, tags="guide")

        # 中心小十字
        c.create_line(self._cx - 6, self._cy, self._cx + 6, self._cy,
                      fill=center_color, tags="guide")
        c.create_line(self._cx, self._cy - 6, self._cx, self._cy + 6,
                      fill=center_color, tags="guide")

        # 引导线压到小球下面，避免线条从小球上穿过
        c.tag_lower("guide")

    def _update_route_visuals(self):
        route = self._current_route()
        self._draw_guide(route)
        self._route_var.set(
            f"{route} · {self._speed_var.get()}速 · "
            f"练眼 {self._total_seconds() // 60} 分钟")
        self._show_cue(route)
        self._trail.clear()
        x, y = self._route_point(route, 0.0)
        self._render_ball(x, y)

    def _show_cue(self, text: str):
        p = self._palette()
        try:
            self._canvas.delete("cue")
            self._canvas.create_text(
                self._cx, 32, text=text, fill=p["cue"],
                font=("Microsoft YaHei UI", 15, "bold"), tags="cue")
            self._canvas.create_text(
                self._cx, max(60, self._canvas_h - 20),
                text="头不动 · 眼睛跟着光点走",
                fill=p["hint"], font=("Microsoft YaHei UI", 10), tags="cue")
        except Exception:
            pass

    def _draw_progress(self):
        c = self._progress_canvas
        w = c.winfo_width()
        h = c.winfo_height()
        if w <= 1 or h <= 1:
            return

        total = self._total_seconds()
        elapsed = min(int(self._elapsed()), total)
        key = (elapsed, total, w, h)
        if key == self._last_progress_key:
            return
        self._last_progress_key = key
        c.delete("all")

        ratio = elapsed / total if total > 0 else 0.0

        c.create_rectangle(0, 3, w, h - 3, fill=BG_INPUT, outline="")
        fill_w = int(w * ratio)
        if fill_w > 0:
            c.create_rectangle(0, 3, fill_w, h - 3,
                               fill="#a9c9ff" if ratio < 1 else "#a9dcc0",
                               outline="")

        text = f"进度 {int(ratio * 100)}%    {self._fmt_time(elapsed)} / {self._fmt_time(total)}"
        c.create_text(w // 2, h // 2, text=text, fill="#2a4463",
                      font=("Microsoft YaHei UI", 9, "bold"))

    def _update_info(self):
        elapsed = int(self._elapsed())
        if elapsed == self._last_info_sec:
            return
        self._last_info_sec = elapsed
        self._time_var.set(f"用时 {elapsed // 60:02d}:{elapsed % 60:02d}")

    def _on_duration_changed(self):
        if not self._running and not self._finished:
            self._update_route_visuals()
            self._draw_progress()

    def _on_mode_changed(self):
        if self._running:
            return
        self._route_index = 0
        self._route_elapsed = 0.0
        self._update_route_visuals()
        self._draw_progress()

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
        self._phase += now - self._last_tick_at
        self._last_tick_at = now

        if self._elapsed() >= self._total_seconds():
            self._finish()
            return

        route = self._current_route()
        duration = self._route_duration(route)
        self._route_elapsed = now - self._route_start

        if self._route_elapsed >= duration:
            # 一个完整周期结束，切换到下一段路线
            self._route_index += 1
            route = self._current_route()
            duration = self._route_duration(route)
            self._route_start = now
            self._route_elapsed = 0.0
            self._draw_guide(route)
            self._show_cue(route)
            self._beep(880)

        t = self._route_elapsed / duration if duration > 0 else 0.0
        x, y = self._route_point(route, t)
        self._trail.append((x, y))
        self._render_ball(x, y)

        self._update_info()
        self._draw_progress()
        self._schedule_next()

    def _schedule_next(self):
        """按目标帧率调度下一帧，并补偿已消耗的时间，避免帧间隔忽长忽短。"""
        now = time.perf_counter()
        self._next_frame_at += _FRAME_INTERVAL
        if self._next_frame_at <= now:
            self._next_frame_at = now + _FRAME_INTERVAL
        delay_ms = max(1, int((self._next_frame_at - now) * 1000))
        try:
            self._after_id = self.after(delay_ms, self._tick)
        except Exception:
            pass

    def _enable_hi_res(self):
        if not self._timer_high:
            _set_timer_resolution(True)
            self._timer_high = True

    def _disable_hi_res(self):
        if self._timer_high:
            _set_timer_resolution(False)
            self._timer_high = False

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

    # ---------- 操作 ----------
    def _toggle_start(self):
        if self._running:
            self._pause()
        else:
            self._start()

    def _start(self):
        if self._finished or self._elapsed_before_pause >= self._total_seconds():
            self._elapsed_before_pause = 0.0
            self._route_index = 0
            self._route_elapsed = 0.0
            self._finished = False
            self._update_route_visuals()

        self._running = True
        self._start_time = time.perf_counter()
        self._route_start = self._start_time - self._route_elapsed
        self._last_tick_at = self._start_time
        self._next_frame_at = self._start_time
        self._enable_hi_res()

        self._start_btn.configure(text="⏸  暂停", bg=GOLD,
                                  activebackground="#e6a24a")
        self._mode_combo.configure(state="disabled")
        self._speed_combo.configure(state="disabled")
        self._duration_combo.configure(state="disabled")
        self._tick()

    def _pause(self):
        self._running = False
        self._disable_hi_res()
        self._elapsed_before_pause += time.perf_counter() - self._start_time
        if self._after_id:
            try:
                self.after_cancel(self._after_id)
            except Exception:
                pass
            self._after_id = None
        self._start_btn.configure(text="▶  继续", bg=ACCENT,
                                  activebackground=ACCENT_HOVER)
        self._mode_combo.configure(state="readonly")
        self._speed_combo.configure(state="readonly")
        self._duration_combo.configure(state="readonly")
        self._update_info()
        self._draw_progress()

    def _finish(self):
        self._running = False
        self._disable_hi_res()
        if self._after_id:
            try:
                self.after_cancel(self._after_id)
            except Exception:
                pass
            self._after_id = None
        self._elapsed_before_pause = float(self._total_seconds())
        self._finished = True

        self._start_btn.configure(text="▶  开始", bg=ACCENT,
                                  activebackground=ACCENT_HOVER)
        self._mode_combo.configure(state="readonly")
        self._speed_combo.configure(state="readonly")
        self._duration_combo.configure(state="readonly")
        self._update_info()
        self._draw_progress()
        self._show_cue("完成！抬头远眺一会儿吧")
        self._beep(1318)

    def _reset(self):
        self._running = False
        self._disable_hi_res()
        self._finished = False
        if self._after_id:
            try:
                self.after_cancel(self._after_id)
            except Exception:
                pass
            self._after_id = None
        self._route_index = 0
        self._route_elapsed = 0.0
        self._route_start = 0.0
        self._start_time = 0.0
        self._elapsed_before_pause = 0.0
        self._start_btn.configure(text="▶  开始", bg=ACCENT,
                                  activebackground=ACCENT_HOVER)
        self._mode_combo.configure(state="readonly")
        self._speed_combo.configure(state="readonly")
        self._duration_combo.configure(state="readonly")
        self._update_route_visuals()
        self._update_info()
        self._draw_progress()

    def _on_close(self):
        self._running = False
        self._disable_hi_res()
        if self._after_id:
            try:
                self.after_cancel(self._after_id)
            except Exception:
                pass
            self._after_id = None
        self.destroy()
