"""重要事项提醒系统 - 置顶提醒弹窗（超醒目版）

特点：
- 大尺寸（600x460），可调整大小
- 从屏幕底部滑入的动画
- 四周彩色闪烁边框 + 顶部脉冲条
- 弹跳 emoji 小球（持续上下跳动）
- 根据 category 切换配色（普通红紫 / 喝水蓝青 / 活动绿）
- 大字标题 + 图标
- 自动关闭倒计时（默认 60 秒，到点自动贪睡）
- 5 声连续提示音
"""
from __future__ import annotations

import math
import tkinter as tk
from typing import Callable

from models import CATEGORY_ACTIVITY, CATEGORY_WATER, ReminderEvent

try:
    import winsound  # type: ignore
except ImportError:
    winsound = None


# 基础配色（与主界面深色主题协调）
BG_MAIN = "#1a1b26"
BG_CARD = "#24283b"
BG_INFO = "#1f2335"
TEXT_PRIMARY = "#c0caf5"
TEXT_SECONDARY = "#a9b1d6"
SUCCESS = "#9ece6a"
GOLD = "#e0af68"
CYAN = "#7dcfff"

AUTO_CLOSE_SECONDS = 60  # 自动关闭秒数（到点自动贪睡）


def _get_theme(category: str) -> dict:
    """根据分类返回主题配色。"""
    if category == CATEGORY_WATER:
        return {
            "header_start": (0x7d, 0xcf, 0xff),
            "header_end":   (0x7a, 0xa2, 0xf7),
            "accent":       "#7dcfff",
            "accent_hover": "#a6ddff",
            "title_icon":   "💧",
            "title_text":   "喝水时间到啦",
            "subtitle":     "喝杯水，休息一下眼睛吧",
            "flash_color":  "#7dcfff",
            "glow_colors":  ["#7dcfff", "#bb9af7", "#ffffff", "#7dcfff"],
        }
    if category == CATEGORY_ACTIVITY:
        return {
            "header_start": (0x9e, 0xce, 0x6a),
            "header_end":   (0x73, 0xda, 0xca),
            "accent":       "#9ece6a",
            "accent_hover": "#b5e884",
            "title_icon":   "🚶",
            "title_text":   "起身活动一下",
            "subtitle":     "站起来走一走，舒展身体吧",
            "flash_color":  "#9ece6a",
            "glow_colors":  ["#9ece6a", "#e0af68", "#ffffff", "#9ece6a"],
        }
    # 默认：重要事项（红紫）
    return {
        "header_start": (0xf7, 0x76, 0x8e),
        "header_end":   (0xbb, 0x9a, 0xf7),
        "accent":       "#f7768e",
        "accent_hover": "#ff94a6",
        "title_icon":   "⏰",
        "title_text":   "重要事项提醒",
        "subtitle":     "请尽快处理以下事项",
        "flash_color":  "#f7768e",
        "glow_colors":  ["#f7768e", "#e0af68", "#ffffff", "#f7768e"],
    }


def _rgb_tuple(color_str: str) -> tuple:
    """#rrggbb -> (r, g, b)"""
    color_str = color_str.lstrip("#")
    return tuple(int(color_str[i:i+2], 16) for i in (0, 2, 4))


def show_reminder(
    root: tk.Tk,
    event: ReminderEvent,
    snooze_minutes: int,
    sound_on: bool,
    on_dismiss: Callable[[str], None],
    on_snooze: Callable[[str], None],
) -> None:
    """在主线程中创建大号醒目置顶提醒窗口。"""
    theme = _get_theme(event.category)
    accent = theme["accent"]
    accent_hover = theme["accent_hover"]
    glow_colors = theme["glow_colors"]

    top = tk.Toplevel(root)
    top.title(f"{theme['title_icon']}  {theme['title_text']}")
    top.attributes("-topmost", True)
    top.resizable(True, True)
    top.minsize(560, 420)
    top.configure(bg=BG_CARD)
    top.overrideredirect(False)

    # 窗口尺寸（加大 20%，确保按钮完整可见）
    w, h = 620, 580
    sw = top.winfo_screenwidth()
    sh = top.winfo_screenheight()
    x = (sw - w) // 2
    y_target = int(sh * 0.18)
    # 初始位置：屏幕底部外
    y_start = sh + 20
    top.geometry(f"{w}x{h}+{x}+{y_start}")

    # ---- 外层发光边框容器（用一个大 Frame 作背景，内层留 padding 做边距） ----
    # 策略：用 4 个 Frame 围在四周做发光边，颜色循环变化
    border_thickness = 4
    outer = tk.Frame(top, bg=glow_colors[0])
    outer.pack(fill="both", expand=True)

    inner = tk.Frame(outer, bg=BG_CARD)
    inner.pack(fill="both", expand=True, padx=border_thickness, pady=border_thickness)

    # ---- 顶部渐变标题栏 ----
    header_h = 76
    header = tk.Canvas(inner, height=header_h, bg=BG_CARD, highlightthickness=0)
    header.pack(fill="x", side="top")

    def draw_gradient(canvas, width, height, c1, c2):
        for i in range(width):
            r = int(c1[0] + (c2[0] - c1[0]) * i / width)
            g = int(c1[1] + (c2[1] - c1[1]) * i / width)
            b = int(c1[2] + (c2[2] - c1[2]) * i / width)
            color = f"#{r:02x}{g:02x}{b:02x}"
            canvas.create_line(i, 0, i, height, fill=color)

    header.bind("<Configure>", lambda e: (
        draw_gradient(header, header.winfo_width(), header_h,
                      theme["header_start"], theme["header_end"]),
        header.create_text(24, header_h // 2 - 6, anchor="w",
                           text=f"{theme['title_icon']}  {theme['title_text']}",
                           fill="white",
                           font=("Microsoft YaHei UI", 18, "bold")),
        header.create_text(24, header_h // 2 + 18, anchor="w",
                           text=theme["subtitle"], fill="#f0f0ff",
                           font=("Microsoft YaHei UI", 10)),
    ))

    # ---- 闪烁效果：脉冲条（渐变下方一条彩色线） ----
    flash_bar = tk.Frame(inner, height=3, bg=theme["flash_color"])
    flash_bar.pack(fill="x", side="top")

    flash_state = {"on": True}

    def pulse_bar():
        flash_state["on"] = not flash_state["on"]
        color = theme["flash_color"] if flash_state["on"] else BG_CARD
        flash_bar.configure(bg=color)
        top.after(300, pulse_bar)

    top.after(200, pulse_bar)

    # ---- 边框颜色循环闪烁 ----
    glow_idx = {"i": 0}

    def glow_border():
        glow_idx["i"] = (glow_idx["i"] + 1) % len(glow_colors)
        outer.configure(bg=glow_colors[glow_idx["i"]])
        top.after(250, glow_border)

    top.after(300, glow_border)

    # ---- 主体内容 ----
    body = tk.Frame(inner, bg=BG_CARD, padx=28, pady=16)
    body.pack(fill="both", expand=True)

    # 上半部分：左侧弹跳小球 + 右侧标题
    top_row = tk.Frame(body, bg=BG_CARD)
    top_row.pack(fill="x", pady=(0, 12))

    # 弹跳小球（Canvas 画的 emoji，用 after 控制上下移动）
    ball_canvas = tk.Canvas(top_row, width=72, height=72,
                            bg=BG_CARD, highlightthickness=0)
    ball_canvas.pack(side="left", padx=(0, 16))
    ball_item = ball_canvas.create_text(
        36, 36, text=theme["title_icon"],
        font=("Segoe UI Emoji", 40),
    )

    ball_state = {"t": 0}

    def bounce_ball():
        ball_state["t"] += 0.15
        # 正弦波动，y 方向上下移动 ±10 px
        offset_y = math.sin(ball_state["t"]) * 10
        ball_canvas.coords(ball_item, 36, 36 + offset_y)
        # 稍微缩放一下大小
        scale = 1.0 + math.sin(ball_state["t"] * 2) * 0.1
        ball_canvas.itemconfig(
            ball_item,
            font=("Segoe UI Emoji", int(40 * scale))
        )
        top.after(40, bounce_ball)

    top.after(100, bounce_ball)

    # 标题文字区
    title_box = tk.Frame(top_row, bg=BG_CARD)
    title_box.pack(side="left", fill="both", expand=True)

    tk.Label(
        title_box,
        text=event.title,
        font=("Microsoft YaHei UI", 22, "bold"),
        fg="white",
        bg=BG_CARD,
        wraplength=w - 180,
        justify="left",
        anchor="w",
    ).pack(anchor="w", pady=(4, 4))

    tk.Label(
        title_box,
        text=theme["subtitle"],
        font=("Microsoft YaHei UI", 10),
        fg=TEXT_SECONDARY,
        bg=BG_CARD,
        anchor="w",
    ).pack(anchor="w")

    # 信息卡片
    info_card = tk.Frame(body, bg=BG_INFO, padx=16, pady=12)
    info_card.pack(fill="x", pady=(0, 12))

    # 目标时间
    row1 = tk.Frame(info_card, bg=BG_INFO)
    row1.pack(fill="x", pady=3)
    tk.Label(row1, text="🎯 目标时间", bg=BG_INFO, fg=TEXT_SECONDARY,
             font=("Microsoft YaHei UI", 10)).pack(side="left")
    tk.Label(row1,
             text=event.remind_at.strftime("%Y-%m-%d  %H:%M"),
             bg=BG_INFO, fg=GOLD,
             font=("Microsoft YaHei UI", 12, "bold")).pack(side="right")

    # 提前提醒
    row2 = tk.Frame(info_card, bg=BG_INFO)
    row2.pack(fill="x", pady=3)
    tk.Label(row2, text="⏱  提前提醒", bg=BG_INFO, fg=TEXT_SECONDARY,
             font=("Microsoft YaHei UI", 10)).pack(side="left")
    tk.Label(row2, text=f"{event.advance_minutes} 分钟前",
             bg=BG_INFO, fg=SUCCESS,
             font=("Microsoft YaHei UI", 12, "bold")).pack(side="right")

    # 重复方式
    if event.repeat != "none":
        row3 = tk.Frame(info_card, bg=BG_INFO)
        row3.pack(fill="x", pady=3)
        tk.Label(row3, text="🔄 重复方式", bg=BG_INFO, fg=TEXT_SECONDARY,
                 font=("Microsoft YaHei UI", 10)).pack(side="left")
        tk.Label(row3, text=event.repeat_label,
                 bg=BG_INFO, fg=CYAN,
                 font=("Microsoft YaHei UI", 12, "bold")).pack(side="right")

    # 备注
    if event.description:
        tk.Label(body, text="📝 备注", bg=BG_CARD, fg=TEXT_SECONDARY,
                 font=("Microsoft YaHei UI", 10)).pack(anchor="w")
        desc_frame = tk.Frame(body, bg=BG_INFO, padx=12, pady=8)
        desc_frame.pack(fill="x", pady=(4, 0))
        tk.Label(desc_frame, text=event.description,
                 bg=BG_INFO, fg=TEXT_PRIMARY,
                 font=("Microsoft YaHei UI", 10),
                 wraplength=w - 100,
                 justify="left").pack(anchor="w")

    # ---- 按钮区 ----
    btn_frame = tk.Frame(inner, bg=BG_CARD, padx=28, pady=14)
    btn_frame.pack(fill="x", side="bottom")

    # 倒计时标签
    countdown_var = tk.StringVar(value=f"{AUTO_CLOSE_SECONDS} 秒后自动贪睡")
    countdown_label = tk.Label(
        btn_frame, textvariable=countdown_var,
        bg=BG_CARD, fg=TEXT_SECONDARY,
        font=("Microsoft YaHei UI", 9),
    )
    countdown_label.pack(anchor="w", pady=(0, 8))

    def dismiss():
        top.destroy()
        on_dismiss(event.id)

    def snooze():
        top.destroy()
        on_snooze(event.id)

    # 贪睡按钮（左）
    snooze_btn = tk.Button(
        btn_frame,
        text=f"💤  再提醒（{snooze_minutes} 分钟）",
        font=("Microsoft YaHei UI", 11),
        bg="#2f334d",
        fg=TEXT_PRIMARY,
        relief="flat",
        bd=0,
        padx=24,
        pady=14,
        cursor="hand2",
        activebackground="#414868",
        activeforeground="white",
        command=snooze,
    )
    snooze_btn.pack(side="left", ipadx=4)

    # 知道了按钮（右，主按钮，更大更醒目）
    ok_btn = tk.Button(
        btn_frame,
        text="✓  知道了",
        font=("Microsoft YaHei UI", 13, "bold"),
        bg=accent,
        fg="#1a1b26",
        relief="flat",
        bd=0,
        padx=36,
        pady=14,
        cursor="hand2",
        activebackground=accent_hover,
        activeforeground="#1a1b26",
        command=dismiss,
    )
    ok_btn.pack(side="right", ipadx=4)

    # ---- 自动关闭倒计时 ----
    countdown_state = {"seconds": AUTO_CLOSE_SECONDS}

    def tick_countdown():
        countdown_state["seconds"] -= 1
        s = countdown_state["seconds"]
        if s <= 0:
            # 时间到，自动贪睡
            try:
                top.destroy()
            except Exception:
                pass
            on_snooze(event.id)
            return
        countdown_var.set(f"{s} 秒后自动贪睡")
        top.after(1000, tick_countdown)

    top.after(1000, tick_countdown)

    # ---- 播放提示音（5 声更醒目） ----
    if sound_on and winsound:
        def play_beeps():
            try:
                for _ in range(5):
                    winsound.MessageBeep(winsound.MB_ICONEXCLAMATION)
                    import time
                    time.sleep(0.25)
            except Exception:
                pass
        import threading
        threading.Thread(target=play_beeps, daemon=True).start()

    # ---- 前置并获取焦点 ----
    top.focus_force()
    top.grab_set()

    # ---- 滑入动画：从屏幕底部向上滑到目标位置 ----
    def slide_in(step=0):
        try:
            total_steps = 20
            if step > total_steps:
                top.geometry(f"{w}x{h}+{x}+{y_target}")
                return
            # ease-out 缓动
            progress = step / total_steps
            # 缓动函数：1 - (1-t)^3
            eased = 1 - (1 - progress) ** 3
            current_y = y_start + (y_target - y_start) * eased
            top.geometry(f"{w}x{h}+{x}+{int(current_y)}")
            top.after(16, lambda: slide_in(step + 1))
        except Exception:
            pass

    top.after(10, lambda: slide_in(1))
