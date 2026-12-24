"""重要事项提醒系统 - 主窗口与对话框（美化版）

设计要点：
- 深色科技感主题（深蓝紫配色 + 渐变标题栏）
- 时间选择：自定义月历 + 时分下拉
- 列表高亮待办、已完成等不同状态
"""
from __future__ import annotations

import calendar
import tkinter as tk
from datetime import datetime, timedelta
from tkinter import messagebox, ttk
from typing import Callable, List, Optional

from models import (
    CATEGORY_NORMAL,
    REPEAT_CHOICES,
    REPEAT_LABELS,
    REPEAT_NONE,
    STATUS_ACTIVE,
    STATUS_DONE,
    STATUS_LABELS,
    ReminderEvent,
    find_by_id,
)


DATETIME_FMT = "%Y-%m-%d %H:%M"

# ---------- 配色（浅色清爽主题） ----------
COLOR_BG = "#f4f7fb"            # 主背景（浅雾蓝）
COLOR_BG_SECONDARY = "#ffffff"  # 卡片背景
COLOR_BG_TERTIARY = "#eef3fa"   # 输入框/次级底色
COLOR_ACCENT = "#2f7cf6"        # 主色调（清爽蓝）
COLOR_ACCENT_HOVER = "#5b9bff"  # 悬停
COLOR_WARN = "#e5484d"          # 警示（红）
COLOR_SUCCESS = "#2fa76b"       # 成功（绿）
COLOR_GOLD = "#d98324"          # 待办（琥珀）
COLOR_TEXT = "#22303f"          # 主文字
COLOR_TEXT_SECONDARY = "#5b6b80"# 次级文字
COLOR_TEXT_MUTED = "#96a3b5"    # 弱化文字
COLOR_BORDER = "#dde5f0"        # 边框


def apply_theme(root: tk.Tk) -> None:
    """统一应用深色科技感主题。"""
    try:
        style = ttk.Style(root)
        # 优先用 vista 主题作为基础再覆盖，不行就用默认
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

        # ---------- 通用 ----------
        style.configure(".", background=COLOR_BG, foreground=COLOR_TEXT,
                        fieldbackground=COLOR_BG_TERTIARY,
                        bordercolor=COLOR_BORDER,
                        lightcolor=COLOR_BORDER, darkcolor=COLOR_BORDER,
                        font=("Microsoft YaHei UI", 10))

        # ---------- TFrame ----------
        style.configure("TFrame", background=COLOR_BG)
        style.configure("Card.TFrame", background=COLOR_BG_SECONDARY,
                        relief="flat")

        # ---------- TLabel ----------
        style.configure("TLabel", background=COLOR_BG, foreground=COLOR_TEXT,
                        font=("Microsoft YaHei UI", 10))
        style.configure("Title.TLabel", background=COLOR_BG_SECONDARY,
                        foreground=COLOR_ACCENT,
                        font=("Microsoft YaHei UI", 14, "bold"))
        style.configure("Subtitle.TLabel", background=COLOR_BG,
                        foreground=COLOR_TEXT_SECONDARY,
                        font=("Microsoft YaHei UI", 9))
        style.configure("Muted.TLabel", background=COLOR_BG_SECONDARY,
                        foreground=COLOR_TEXT_MUTED,
                        font=("Microsoft YaHei UI", 9))

        # ---------- TButton ----------
        style.configure("TButton",
                        background="#e8eff9",
                        foreground=COLOR_TEXT,
                        borderwidth=0,
                        focusthickness=0,
                        padding=(12, 6),
                        font=("Microsoft YaHei UI", 10))
        style.map("TButton",
                  background=[("active", "#dbe7f6"),
                              ("pressed", "#dbe7f6"),
                              ("disabled", COLOR_BG)],
                  foreground=[("disabled", COLOR_TEXT_MUTED)])

        # ---------- TMenubutton ----------
        style.configure("TMenubutton",
                        background=COLOR_BG_TERTIARY,
                        foreground=COLOR_TEXT,
                        borderwidth=0,
                        padding=(12, 6),
                        font=("Microsoft YaHei UI", 10))
        style.map("TMenubutton",
                  background=[("active", COLOR_BORDER)],
                  foreground=[("active", COLOR_TEXT),
                              ("disabled", COLOR_TEXT_MUTED)])

        style.configure("Primary.TButton",
                        background=COLOR_ACCENT,
                        foreground="#ffffff",
                        borderwidth=0,
                        padding=(14, 7),
                        font=("Microsoft YaHei UI", 10, "bold"))
        style.map("Primary.TButton",
                  background=[("active", COLOR_ACCENT_HOVER),
                              ("pressed", COLOR_ACCENT_HOVER)],
                  foreground=[("disabled", "#e8eef7")])

        style.configure("Danger.TButton",
                        background=COLOR_WARN,
                        foreground="#ffffff",
                        borderwidth=0,
                        padding=(14, 7),
                        font=("Microsoft YaHei UI", 10, "bold"))
        style.map("Danger.TButton",
                  background=[("active", "#f26d72")])

        style.configure("Ghost.TButton",
                        background=COLOR_BG_SECONDARY,
                        foreground=COLOR_TEXT_SECONDARY,
                        borderwidth=1,
                        padding=(10, 5),
                        font=("Microsoft YaHei UI", 9))
        style.map("Ghost.TButton",
                  background=[("active", COLOR_BG_TERTIARY)])

        # ---------- TEntry ----------
        style.configure("TEntry",
                        fieldbackground=COLOR_BG_TERTIARY,
                        foreground=COLOR_TEXT,
                        bordercolor=COLOR_BORDER,
                        lightcolor=COLOR_BORDER,
                        darkcolor=COLOR_BORDER,
                        padding=6,
                        font=("Microsoft YaHei UI", 10))
        style.map("TEntry",
                  bordercolor=[("focus", COLOR_ACCENT)],
                  lightcolor=[("focus", COLOR_ACCENT)],
                  darkcolor=[("focus", COLOR_ACCENT)])

        # ---------- TCombobox ----------
        style.configure("TCombobox",
                        fieldbackground=COLOR_BG_TERTIARY,
                        background=COLOR_BG_TERTIARY,
                        foreground=COLOR_TEXT,
                        arrowcolor=COLOR_ACCENT,
                        bordercolor=COLOR_BORDER,
                        padding=4,
                        font=("Microsoft YaHei UI", 10))
        style.map("TCombobox",
                  fieldbackground=[("readonly", COLOR_BG_TERTIARY),
                                   ("focus", COLOR_BG_TERTIARY)],
                  foreground=[("readonly", COLOR_TEXT)])

        # 下拉列表的配色（通过 option_add 设置）
        root.option_add("*TCombobox*Listbox.background", COLOR_BG_SECONDARY)
        root.option_add("*TCombobox*Listbox.foreground", COLOR_TEXT)
        root.option_add("*TCombobox*Listbox.selectBackground", COLOR_ACCENT)
        root.option_add("*TCombobox*Listbox.selectForeground", "#ffffff")
        root.option_add("*TCombobox*Listbox.font", ("Microsoft YaHei UI", 10))

        # ---------- TSpinbox ----------
        style.configure("TSpinbox",
                        fieldbackground=COLOR_BG_TERTIARY,
                        foreground=COLOR_TEXT,
                        bordercolor=COLOR_BORDER,
                        padding=4,
                        arrowcolor=COLOR_ACCENT,
                        font=("Microsoft YaHei UI", 10))

        # ---------- TCheckbutton ----------
        style.configure("TCheckbutton",
                        background=COLOR_BG_SECONDARY,
                        foreground=COLOR_TEXT,
                        font=("Microsoft YaHei UI", 10),
                        indicatorbackground="#ffffff",
                        indicatorforeground=COLOR_ACCENT,
                        upperbordercolor=COLOR_BORDER,
                        lowerbordercolor=COLOR_BORDER,
                        indicatorsize=12,
                        indicatormargin=4)
        style.map("TCheckbutton",
                  background=[("active", COLOR_BG_SECONDARY)],
                  indicatorbackground=[("pressed", COLOR_BG_TERTIARY),
                                       ("selected", "#ffffff")])
        style.configure("Light.TCheckbutton",
                        background=COLOR_BG_SECONDARY,
                        indicatorbackground="#ffffff",
                        indicatorforeground=COLOR_ACCENT)

        # ---------- Treeview ----------
        style.configure("Treeview",
                        background=COLOR_BG_SECONDARY,
                        foreground=COLOR_TEXT,
                        fieldbackground=COLOR_BG_SECONDARY,
                        borderwidth=0,
                        rowheight=28,
                        font=("Microsoft YaHei UI", 10))
        style.configure("Treeview.Heading",
                        background=COLOR_BG_TERTIARY,
                        foreground=COLOR_ACCENT,
                        borderwidth=0,
                        font=("Microsoft YaHei UI", 10, "bold"),
                        padding=8)
        style.map("Treeview",
                  background=[("selected", "#dbeafe")],
                  foreground=[("selected", COLOR_TEXT)])
        style.map("Treeview.Heading",
                  background=[("active", "#e2ebf8")])

        # ---------- TNotebook ----------
        style.configure("TNotebook", background=COLOR_BG, borderwidth=0)
        style.configure("TNotebook.Tab",
                        background=COLOR_BG_SECONDARY,
                        foreground=COLOR_TEXT_SECONDARY,
                        padding=(16, 8),
                        font=("Microsoft YaHei UI", 10))
        style.map("TNotebook.Tab",
                  background=[("selected", COLOR_BG),
                              ("active", COLOR_BG_TERTIARY)],
                  foreground=[("selected", COLOR_ACCENT)])

        # ---------- TScrollbar ----------
        style.configure("Vertical.TScrollbar",
                        background=COLOR_BG_TERTIARY,
                        troughcolor=COLOR_BG_SECONDARY,
                        bordercolor=COLOR_BG_SECONDARY,
                        arrowcolor=COLOR_ACCENT,
                        width=10)
        style.map("Vertical.TScrollbar",
                  background=[("active", COLOR_BORDER)])

        # ---------- TSeparator ----------
        style.configure("TSeparator", background=COLOR_BORDER)

        # ---------- TLabelFrame ----------
        style.configure("TLabelframe",
                        background=COLOR_BG_SECONDARY,
                        foreground=COLOR_ACCENT,
                        bordercolor=COLOR_BORDER,
                        borderwidth=1)
        style.configure("TLabelframe.Label",
                        background=COLOR_BG_SECONDARY,
                        foreground=COLOR_ACCENT,
                        font=("Microsoft YaHei UI", 10, "bold"))

    except Exception:
        pass


# =========================================================
#  日历选择器控件
# =========================================================
class CalendarPicker(tk.Frame):
    """月历式日期选择器，返回 datetime.date。

    用法：
        picker = CalendarPicker(parent, date=initial_date, on_select=callback)
        picker.pack(...)
    """

    def __init__(self, master, date=None, on_select=None, **kwargs):
        super().__init__(master, bg=COLOR_BG_SECONDARY, **kwargs)
        self._on_select = on_select
        self._current = date or datetime.now().date()
        self._selected = self._current
        self._build_calendar()

    def _build_calendar(self):
        # 清空
        for w in self.winfo_children():
            w.destroy()

        # 顶部：月份切换
        header = tk.Frame(self, bg=COLOR_BG_SECONDARY)
        header.pack(fill="x", pady=(4, 8))

        prev_btn = tk.Button(header, text="◀", bg=COLOR_BG_SECONDARY,
                             fg=COLOR_ACCENT, relief="flat", bd=0,
                             font=("Microsoft YaHei UI", 10, "bold"),
                             cursor="hand2", activebackground=COLOR_BG_TERTIARY,
                             activeforeground=COLOR_ACCENT_HOVER,
                             command=self._prev_month)
        prev_btn.pack(side="left", padx=8)

        title_text = f"{self._current.year} 年 {self._current.month} 月"
        self._title_label = tk.Label(header, text=title_text,
                                     bg=COLOR_BG_SECONDARY, fg=COLOR_TEXT,
                                     font=("Microsoft YaHei UI", 11, "bold"))
        self._title_label.pack(side="left", expand=True)

        next_btn = tk.Button(header, text="▶", bg=COLOR_BG_SECONDARY,
                             fg=COLOR_ACCENT, relief="flat", bd=0,
                             font=("Microsoft YaHei UI", 10, "bold"),
                             cursor="hand2", activebackground=COLOR_BG_TERTIARY,
                             activeforeground=COLOR_ACCENT_HOVER,
                             command=self._next_month)
        next_btn.pack(side="right", padx=8)

        # 星期标题
        weekdays = ["一", "二", "三", "四", "五", "六", "日"]
        week_row = tk.Frame(self, bg=COLOR_BG_SECONDARY)
        week_row.pack(fill="x", padx=4)
        for wd in weekdays:
            lbl = tk.Label(week_row, text=wd, width=4,
                           bg=COLOR_BG_SECONDARY, fg=COLOR_TEXT_MUTED,
                           font=("Microsoft YaHei UI", 9))
            lbl.pack(side="left")

        # 日期网格
        self._grid_frame = tk.Frame(self, bg=COLOR_BG_SECONDARY)
        self._grid_frame.pack(padx=4, pady=(4, 4))

        self._render_days()

    def _render_days(self):
        for w in self._grid_frame.winfo_children():
            w.destroy()

        year, month = self._current.year, self._current.month
        first_day_weekday, days_in_month = calendar.monthrange(year, month)
        # 周一为 0
        first_weekday = (first_day_weekday) % 7  # Monday=0

        today = datetime.now().date()

        # 上月尾部
        prev_month = month - 1 if month > 1 else 12
        prev_year = year if month > 1 else year - 1
        _, prev_days = calendar.monthrange(prev_year, prev_month)
        for i in range(first_weekday):
            day_num = prev_days - first_weekday + 1 + i
            lbl = tk.Label(self._grid_frame, text=str(day_num), width=4, height=2,
                           bg=COLOR_BG_SECONDARY, fg=COLOR_TEXT_MUTED,
                           font=("Microsoft YaHei UI", 9))
            lbl.grid(row=0, column=i, padx=1, pady=1)

        # 本月
        day = 1
        row = 0
        for i in range(first_weekday, 42):  # 最多 6 行
            if day > days_in_month:
                break
            col = i % 7
            if col == 0 and i > first_weekday:
                row += 1
            date_obj = datetime(year, month, day).date()
            is_today = (date_obj == today)
            is_selected = (date_obj == self._selected)
            is_weekend = (col >= 5)

            fg = COLOR_TEXT
            if is_weekend:
                fg = COLOR_WARN
            if date_obj < today:
                fg = COLOR_TEXT_MUTED

            if is_selected:
                bg = COLOR_ACCENT
                fg = "#ffffff"
                font = ("Microsoft YaHei UI", 9, "bold")
            elif is_today:
                bg = COLOR_BG_TERTIARY
                fg = COLOR_GOLD
                font = ("Microsoft YaHei UI", 9, "bold")
            else:
                bg = COLOR_BG_SECONDARY
                font = ("Microsoft YaHei UI", 9)

            lbl = tk.Label(self._grid_frame, text=str(day), width=4, height=2,
                           bg=bg, fg=fg, font=font, cursor="hand2")
            lbl.grid(row=row, column=col, padx=1, pady=1)
            lbl.bind("<Button-1>", lambda e, d=date_obj: self._select_date(d))
            lbl.bind("<Enter>", lambda e, w=lbl, s=is_selected: (
                not s and w.config(bg=COLOR_BG_TERTIARY)))
            lbl.bind("<Leave>", lambda e, w=lbl, s=is_selected, o=bg: (
                not s and w.config(bg=o)))

            day += 1

    def _prev_month(self):
        if self._current.month == 1:
            self._current = self._current.replace(year=self._current.year - 1, month=12)
        else:
            self._current = self._current.replace(month=self._current.month - 1)
        self._build_calendar()

    def _next_month(self):
        if self._current.month == 12:
            self._current = self._current.replace(year=self._current.year + 1, month=1)
        else:
            self._current = self._current.replace(month=self._current.month + 1)
        self._build_calendar()

    def _select_date(self, date_obj):
        self._selected = date_obj
        self._current = date_obj
        self._render_days()
        if self._on_select:
            self._on_select(date_obj)

    def get_date(self):
        return self._selected

    def set_date(self, date_obj):
        self._selected = date_obj
        self._current = date_obj
        self._build_calendar()


# =========================================================
#  时间选择组合（日期 + 小时 + 分钟）
# =========================================================
class DateTimePicker(ttk.Frame):
    """日期时间选择组合控件：日历 + 时/分下拉。"""

    def __init__(self, master, dt=None, **kwargs):
        super().__init__(master, style="Card.TFrame", **kwargs)
        initial = dt or (datetime.now().replace(second=0, microsecond=0) + timedelta(hours=1))

        # 日历
        self._calendar = CalendarPicker(self, date=initial.date(),
                                        on_select=lambda d: None)
        self._calendar.pack(padx=8, pady=(8, 4))

        # 时分行
        time_row = tk.Frame(self, bg=COLOR_BG_SECONDARY)
        time_row.pack(fill="x", padx=8, pady=(4, 8))

        tk.Label(time_row, text="时间：", bg=COLOR_BG_SECONDARY,
                 fg=COLOR_TEXT_SECONDARY,
                 font=("Microsoft YaHei UI", 10)).pack(side="left", padx=(0, 6))

        self._hour_var = tk.StringVar(value=f"{initial.hour:02d}")
        hours = [f"{h:02d}" for h in range(24)]
        hour_combo = ttk.Combobox(time_row, textvariable=self._hour_var,
                                  values=hours, state="readonly", width=5,
                                  font=("Microsoft YaHei UI", 10))
        hour_combo.pack(side="left", padx=2)

        tk.Label(time_row, text=":", bg=COLOR_BG_SECONDARY, fg=COLOR_TEXT,
                 font=("Microsoft YaHei UI", 12, "bold")).pack(side="left")

        self._minute_var = tk.StringVar(value=f"{initial.minute:02d}")
        minutes = [f"{m:02d}" for m in range(60)]
        min_combo = ttk.Combobox(time_row, textvariable=self._minute_var,
                                 values=minutes, state="readonly", width=5,
                                 font=("Microsoft YaHei UI", 10))
        min_combo.pack(side="left", padx=2)

        tk.Label(time_row, text="（24小时制）", bg=COLOR_BG_SECONDARY,
                 fg=COLOR_TEXT_MUTED,
                 font=("Microsoft YaHei UI", 9)).pack(side="left", padx=8)

    def get_datetime(self) -> datetime:
        d = self._calendar.get_date()
        try:
            h = int(self._hour_var.get())
            m = int(self._minute_var.get())
        except ValueError:
            h, m = 9, 0
        return datetime(d.year, d.month, d.day, h, m)

    def set_datetime(self, dt: datetime):
        self._calendar.set_date(dt.date())
        self._hour_var.set(f"{dt.hour:02d}")
        self._minute_var.set(f"{dt.minute:02d}")


# =========================================================
#  渐变标题栏（用 Canvas 画）
# =========================================================
class GradientHeader(tk.Canvas):
    """顶部渐变标题栏。"""

    def __init__(self, master, text, subtitle="", height=80, **kwargs):
        super().__init__(master, height=height, bg=COLOR_BG,
                         highlightthickness=0, **kwargs)
        self._text = text
        self._subtitle = subtitle
        self._height = height
        self.bind("<Configure>", self._redraw)
        self._redraw()

    def _redraw(self, event=None):
        self.delete("all")
        w = self.winfo_width()
        h = self._height
        if w <= 1:
            return
        # 浅色渐变：#e8f2ff -> #e6f7f1（淡蓝到淡薄荷）
        steps = w
        c1 = (0xe8, 0xf2, 0xff)   # e8f2ff
        c2 = (0xe6, 0xf7, 0xf1)   # e6f7f1
        for i in range(steps):
            r = int(c1[0] + (c2[0] - c1[0]) * i / steps)
            g = int(c1[1] + (c2[1] - c1[1]) * i / steps)
            b = int(c1[2] + (c2[2] - c1[2]) * i / steps)
            color = f"#{r:02x}{g:02x}{b:02x}"
            self.create_line(i, 0, i, h, fill=color)

        # 底部细分隔线
        self.create_line(0, h - 1, w, h - 1, fill=COLOR_BORDER)

        # 标题文字
        self.create_text(20, h // 2 - 4, anchor="w",
                         text=self._text, fill="#17395f",
                         font=("Microsoft YaHei UI", 15, "bold"))
        if self._subtitle:
            self.create_text(20, h // 2 + 15, anchor="w",
                             text=self._subtitle, fill="#54708f",
                             font=("Microsoft YaHei UI", 9))


# =========================================================
#  事件编辑对话框
# =========================================================
class EventDialog(tk.Toplevel):
    """新增/编辑提醒事件对话框（美化版）。"""

    def __init__(
        self,
        parent: tk.Misc,
        default_advance: int,
        event: Optional[ReminderEvent] = None,
        on_save: Optional[Callable[[ReminderEvent], None]] = None,
    ):
        super().__init__(parent)
        self.title("编辑提醒" if event else "新建提醒")
        self.resizable(False, False)
        self.configure(bg=COLOR_BG_SECONDARY)
        self.transient(parent)
        self.grab_set()

        self._event = event
        self._on_save = on_save
        self._default_advance = default_advance

        self._build_ui()
        if event:
            self._load_event(event)

        # 居中
        self.update_idletasks()
        w = self.winfo_width()
        h = self.winfo_height()
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        self.geometry(f"+{(sw-w)//2}+{(sh-h)//3}")

    def _build_ui(self):
        # 顶部渐变条
        header = GradientHeader(self,
                                text="编辑提醒" if self._event else "新建提醒",
                                subtitle="设置重要事项与提醒时间",
                                height=54)
        header.pack(fill="x", side="top")

        # 主体
        body = tk.Frame(self, bg=COLOR_BG_SECONDARY, padx=16, pady=12)
        body.pack(fill="both", expand=True)

        # ---- 事项名称 ----
        tk.Label(body, text="事项名称", bg=COLOR_BG_SECONDARY,
                 fg=COLOR_ACCENT, font=("Microsoft YaHei UI", 10, "bold")
                 ).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 4))
        self._title_var = tk.StringVar()
        title_entry = ttk.Entry(body, textvariable=self._title_var,
                                font=("Microsoft YaHei UI", 11))
        title_entry.grid(row=1, column=0, columnspan=2, sticky="we", pady=(0, 14))

        # ---- 日期时间（左侧日历 + 右侧设置区） ----
        tk.Label(body, text="目标时间", bg=COLOR_BG_SECONDARY,
                 fg=COLOR_ACCENT, font=("Microsoft YaHei UI", 10, "bold")
                 ).grid(row=2, column=0, columnspan=2, sticky="w", pady=(0, 6))

        self._dt_picker = DateTimePicker(body)
        self._dt_picker.grid(row=3, column=0, rowspan=6, padx=(0, 16), sticky="n")

        # ---- 右侧设置区 ----
        right = tk.Frame(body, bg=COLOR_BG_SECONDARY)
        right.grid(row=3, column=1, sticky="nwe")

        # 重复
        tk.Label(right, text="重复方式", bg=COLOR_BG_SECONDARY,
                 fg=COLOR_TEXT_SECONDARY,
                 font=("Microsoft YaHei UI", 9)).pack(anchor="w")
        self._repeat_var = tk.StringVar()
        self._repeat_label_to_value = {REPEAT_LABELS[r]: r for r in REPEAT_CHOICES}
        repeat_combo = ttk.Combobox(
            right,
            textvariable=self._repeat_var,
            values=[REPEAT_LABELS[r] for r in REPEAT_CHOICES],
            state="readonly",
            width=14,
        )
        repeat_combo.pack(anchor="w", pady=(2, 12))
        repeat_combo.set(REPEAT_LABELS[REPEAT_NONE])

        # 提前分钟
        tk.Label(right, text="提前提醒（分钟）", bg=COLOR_BG_SECONDARY,
                 fg=COLOR_TEXT_SECONDARY,
                 font=("Microsoft YaHei UI", 9)).pack(anchor="w")
        self._advance_var = tk.IntVar(value=self._default_advance)
        adv_frame = tk.Frame(right, bg=COLOR_BG_SECONDARY)
        adv_frame.pack(anchor="w", pady=(2, 12))
        ttk.Spinbox(
            adv_frame,
            from_=0,
            to=1440,
            textvariable=self._advance_var,
            width=8,
        ).pack(side="left")
        tk.Label(adv_frame, text="分钟", bg=COLOR_BG_SECONDARY,
                 fg=COLOR_TEXT_MUTED,
                 font=("Microsoft YaHei UI", 9)).pack(side="left", padx=4)

        # 备注
        tk.Label(right, text="备注", bg=COLOR_BG_SECONDARY,
                 fg=COLOR_TEXT_SECONDARY,
                 font=("Microsoft YaHei UI", 9)).pack(anchor="w")
        self._desc_text = tk.Text(right, width=24, height=5,
                                  bg=COLOR_BG_TERTIARY, fg=COLOR_TEXT,
                                  relief="flat",
                                  insertbackground=COLOR_ACCENT,
                                  font=("Microsoft YaHei UI", 10),
                                  padx=8, pady=6)
        self._desc_text.pack(anchor="w", pady=(2, 0), fill="x", expand=True)

        # 底部按钮
        btn_frame = tk.Frame(body, bg=COLOR_BG_SECONDARY)
        btn_frame.grid(row=9, column=0, columnspan=2, pady=(16, 0), sticky="e")

        ttk.Button(btn_frame, text="取消", style="Ghost.TButton",
                   command=self.destroy).pack(side="right", padx=(8, 0))
        ttk.Button(btn_frame, text="保存", style="Primary.TButton",
                   command=self._on_save_click).pack(side="right")

        body.grid_columnconfigure(1, weight=1)

    def _load_event(self, event: ReminderEvent):
        self._title_var.set(event.title)
        self._dt_picker.set_datetime(event.remind_at)
        self._repeat_var.set(REPEAT_LABELS.get(event.repeat, REPEAT_LABELS[REPEAT_NONE]))
        self._advance_var.set(event.advance_minutes)
        self._desc_text.delete("1.0", "end")
        self._desc_text.insert("1.0", event.description or "")

    def _on_save_click(self):
        title = self._title_var.get().strip()
        if not title:
            messagebox.showerror("错误", "请输入事项名称", parent=self)
            return

        remind_at = self._dt_picker.get_datetime()

        repeat_label = self._repeat_var.get()
        repeat = self._repeat_label_to_value.get(repeat_label, REPEAT_NONE)

        try:
            advance = int(self._advance_var.get())
            if advance < 0:
                raise ValueError
        except (tk.TclError, ValueError):
            messagebox.showerror("错误", "提前分钟数应为非负整数", parent=self)
            return

        description = self._desc_text.get("1.0", "end").strip()

        if self._event:
            self._event.title = title
            self._event.remind_at = remind_at
            self._event.repeat = repeat
            self._event.advance_minutes = advance
            self._event.description = description
            if self._event.status == STATUS_DONE:
                self._event.status = STATUS_ACTIVE
            saved = self._event
        else:
            saved = ReminderEvent(
                title=title,
                remind_at=remind_at,
                repeat=repeat,
                advance_minutes=advance,
                description=description,
            )

        if self._on_save:
            self._on_save(saved)
        self.destroy()


# =========================================================
#  设置对话框
# =========================================================
class SettingsDialog(tk.Toplevel):
    """设置对话框（美化版）。"""

    def __init__(
        self,
        parent: tk.Misc,
        settings: dict,
        autostart_enabled: bool,
        on_save: Callable[[dict, bool], None],
    ):
        super().__init__(parent)
        self.title("设置")
        self.resizable(False, False)
        self.configure(bg=COLOR_BG_SECONDARY)
        self.transient(parent)
        self.grab_set()

        self._settings = dict(settings)
        self._autostart_var = tk.BooleanVar(value=autostart_enabled)
        self._on_save = on_save

        self._build_ui()

        self.update_idletasks()
        w = self.winfo_width()
        h = self.winfo_height()
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        self.geometry(f"+{(sw-w)//2}+{(sh-h)//3}")

    def _build_ui(self):
        header = GradientHeader(self, text="设置",
                                subtitle="调整提醒偏好与系统行为",
                                height=48)
        header.pack(fill="x", side="top")

        body = tk.Frame(self, bg=COLOR_BG_SECONDARY, padx=18, pady=12)
        body.pack(fill="both", expand=True)

        # 默认提前分钟
        row1 = tk.Frame(body, bg=COLOR_BG_SECONDARY)
        row1.pack(fill="x", pady=6)
        tk.Label(row1, text="默认提前提醒", bg=COLOR_BG_SECONDARY,
                 fg=COLOR_TEXT, font=("Microsoft YaHei UI", 10)
                 ).pack(side="left")
        self._default_advance_var = tk.IntVar(
            value=int(self._settings.get("default_advance_minutes", 20)))
        ttk.Spinbox(row1, from_=0, to=1440,
                    textvariable=self._default_advance_var, width=8
                    ).pack(side="right")
        tk.Label(row1, text="分钟", bg=COLOR_BG_SECONDARY,
                 fg=COLOR_TEXT_MUTED,
                 font=("Microsoft YaHei UI", 9)).pack(side="right", padx=4)

        # 贪睡时长
        row2 = tk.Frame(body, bg=COLOR_BG_SECONDARY)
        row2.pack(fill="x", pady=6)
        tk.Label(row2, text="贪睡时长", bg=COLOR_BG_SECONDARY,
                 fg=COLOR_TEXT, font=("Microsoft YaHei UI", 10)
                 ).pack(side="left")
        self._snooze_var = tk.IntVar(
            value=int(self._settings.get("snooze_minutes", 5)))
        ttk.Spinbox(row2, from_=1, to=120,
                    textvariable=self._snooze_var, width=8
                    ).pack(side="right")
        tk.Label(row2, text="分钟", bg=COLOR_BG_SECONDARY,
                 fg=COLOR_TEXT_MUTED,
                 font=("Microsoft YaHei UI", 9)).pack(side="right", padx=4)

        ttk.Separator(body).pack(fill="x", pady=8)

        # 声音开关
        self._sound_var = tk.BooleanVar(
            value=bool(self._settings.get("sound_on", True)))
        tk.Checkbutton(
            body,
            text="提醒时播放提示音",
            variable=self._sound_var,
            bg=COLOR_BG_SECONDARY, fg=COLOR_TEXT,
            selectcolor="#ffffff",
            activebackground=COLOR_BG_SECONDARY,
            activeforeground=COLOR_TEXT,
            font=("Microsoft YaHei UI", 10),
            bd=0, highlightthickness=0, anchor="w", cursor="hand2",
        ).pack(anchor="w", pady=4)

        # 开机自启动
        tk.Checkbutton(
            body,
            text="开机自动启动",
            variable=self._autostart_var,
            bg=COLOR_BG_SECONDARY, fg=COLOR_TEXT,
            selectcolor="#ffffff",
            activebackground=COLOR_BG_SECONDARY,
            activeforeground=COLOR_TEXT,
            font=("Microsoft YaHei UI", 10),
            bd=0, highlightthickness=0, anchor="w", cursor="hand2",
        ).pack(anchor="w", pady=4)

        # 退出密码（留空 = 退出时只弹确认框）
        pwd_row = tk.Frame(body, bg=COLOR_BG_SECONDARY)
        pwd_row.pack(fill="x", pady=(6, 2))
        tk.Label(pwd_row, text="退出密码", bg=COLOR_BG_SECONDARY,
                 fg=COLOR_TEXT, font=("Microsoft YaHei UI", 10)
                 ).pack(side="left")
        self._exit_password_var = tk.StringVar(
            value=str(self._settings.get("exit_password", "")))
        ttk.Entry(pwd_row, textvariable=self._exit_password_var,
                  width=18, show="*",
                  font=("Consolas", 10)).pack(side="right")
        tk.Label(body,
                 text="留空则退出时只弹确认框；设置后需输密码才能退出，防误关",
                 bg=COLOR_BG_SECONDARY, fg=COLOR_TEXT_MUTED,
                 font=("Microsoft YaHei UI", 8)
                 ).pack(anchor="w", padx=(2, 0), pady=(2, 0))

        ttk.Separator(body).pack(fill="x", pady=8)

        # ---- 截图快捷键 ----
        tk.Label(body, text="📷  截图",
                 bg=COLOR_BG_SECONDARY, fg=COLOR_ACCENT,
                 font=("Microsoft YaHei UI", 11, "bold")
                 ).pack(anchor="w", pady=(0, 6))

        hotkey_row = tk.Frame(body, bg=COLOR_BG_SECONDARY)
        hotkey_row.pack(fill="x", padx=(0, 0), pady=2)
        tk.Label(hotkey_row, text="截图快捷键", bg=COLOR_BG_SECONDARY,
                 fg=COLOR_TEXT_SECONDARY,
                 font=("Microsoft YaHei UI", 10)).pack(side="left")
        self._hotkey_var = tk.StringVar(
            value=str(self._settings.get("screenshot_hotkey", "Ctrl+Shift+A")))
        hotkey_entry = ttk.Entry(
            hotkey_row,
            textvariable=self._hotkey_var,
            width=18,
            font=("Consolas", 10),
        )
        hotkey_entry.pack(side="right")
        tk.Label(body,
                 text="格式：Ctrl+Shift+A / Alt+Print / Ctrl+Alt+S  （修改后保存生效）",
                 bg=COLOR_BG_SECONDARY, fg=COLOR_TEXT_MUTED,
                 font=("Microsoft YaHei UI", 8)
                 ).pack(anchor="w", padx=(2, 0), pady=(2, 0))

        ttk.Separator(body).pack(fill="x", pady=8)

        # ---- 健康提醒 ----
        tk.Label(body, text="💧  健康提醒",
                 bg=COLOR_BG_SECONDARY, fg=COLOR_ACCENT,
                 font=("Microsoft YaHei UI", 11, "bold")
                 ).pack(anchor="w", pady=(0, 6))

        # 喝水提醒 - 开关
        self._water_enabled_var = tk.BooleanVar(
            value=bool(self._settings.get("water_reminder_enabled", False)))
        tk.Checkbutton(
            body,
            text="开启喝水提醒",
            variable=self._water_enabled_var,
            bg=COLOR_BG_SECONDARY, fg=COLOR_TEXT,
            selectcolor="#ffffff",
            activebackground=COLOR_BG_SECONDARY,
            activeforeground=COLOR_TEXT,
            font=("Microsoft YaHei UI", 10),
            bd=0, highlightthickness=0, anchor="w", cursor="hand2",
        ).pack(anchor="w", pady=2)

        # 喝水提醒 - 间隔 + 时间段
        water_row = tk.Frame(body, bg=COLOR_BG_SECONDARY)
        water_row.pack(fill="x", padx=(20, 0), pady=2)
        tk.Label(water_row, text="间隔", bg=COLOR_BG_SECONDARY,
                 fg=COLOR_TEXT_SECONDARY,
                 font=("Microsoft YaHei UI", 9)).pack(side="left")
        self._water_interval_var = tk.IntVar(
            value=int(self._settings.get("water_interval_minutes", 45)))
        ttk.Spinbox(water_row, from_=5, to=240,
                    textvariable=self._water_interval_var, width=6
                    ).pack(side="left", padx=4)
        tk.Label(water_row, text="分钟  ·  时间段", bg=COLOR_BG_SECONDARY,
                 fg=COLOR_TEXT_SECONDARY,
                 font=("Microsoft YaHei UI", 9)).pack(side="left", padx=4)

        self._water_start_var = tk.StringVar(
            value=f"{int(self._settings.get('water_start_hour', 9)):02d}:00")
        ttk.Combobox(water_row, textvariable=self._water_start_var,
                     values=[f"{h:02d}:00" for h in range(24)],
                     state="readonly", width=6
                     ).pack(side="left", padx=2)
        tk.Label(water_row, text="—", bg=COLOR_BG_SECONDARY,
                 fg=COLOR_TEXT_MUTED).pack(side="left", padx=2)
        self._water_end_var = tk.StringVar(
            value=f"{int(self._settings.get('water_end_hour', 18)):02d}:00")
        ttk.Combobox(water_row, textvariable=self._water_end_var,
                     values=[f"{h:02d}:00" for h in range(24)],
                     state="readonly", width=6
                     ).pack(side="left", padx=2)

        # 活动提醒 - 开关
        self._activity_enabled_var = tk.BooleanVar(
            value=bool(self._settings.get("activity_reminder_enabled", False)))
        tk.Checkbutton(
            body,
            text="开启活动提醒",
            variable=self._activity_enabled_var,
            bg=COLOR_BG_SECONDARY, fg=COLOR_TEXT,
            selectcolor="#ffffff",
            activebackground=COLOR_BG_SECONDARY,
            activeforeground=COLOR_TEXT,
            font=("Microsoft YaHei UI", 10),
            bd=0, highlightthickness=0, anchor="w", cursor="hand2",
        ).pack(anchor="w", pady=(10, 2))

        # 活动提醒 - 间隔 + 时间段
        act_row = tk.Frame(body, bg=COLOR_BG_SECONDARY)
        act_row.pack(fill="x", padx=(20, 0), pady=2)
        tk.Label(act_row, text="间隔", bg=COLOR_BG_SECONDARY,
                 fg=COLOR_TEXT_SECONDARY,
                 font=("Microsoft YaHei UI", 9)).pack(side="left")
        self._activity_interval_var = tk.IntVar(
            value=int(self._settings.get("activity_interval_minutes", 90)))
        ttk.Spinbox(act_row, from_=10, to=480,
                    textvariable=self._activity_interval_var, width=6
                    ).pack(side="left", padx=4)
        tk.Label(act_row, text="分钟  ·  时间段", bg=COLOR_BG_SECONDARY,
                 fg=COLOR_TEXT_SECONDARY,
                 font=("Microsoft YaHei UI", 9)).pack(side="left", padx=4)

        self._activity_start_var = tk.StringVar(
            value=f"{int(self._settings.get('activity_start_hour', 9)):02d}:00")
        ttk.Combobox(act_row, textvariable=self._activity_start_var,
                     values=[f"{h:02d}:00" for h in range(24)],
                     state="readonly", width=6
                     ).pack(side="left", padx=2)
        tk.Label(act_row, text="—", bg=COLOR_BG_SECONDARY,
                 fg=COLOR_TEXT_MUTED).pack(side="left", padx=2)
        self._activity_end_var = tk.StringVar(
            value=f"{int(self._settings.get('activity_end_hour', 18)):02d}:00")
        ttk.Combobox(act_row, textvariable=self._activity_end_var,
                     values=[f"{h:02d}:00" for h in range(24)],
                     state="readonly", width=6
                     ).pack(side="left", padx=2)

        # 按钮
        btn_frame = tk.Frame(body, bg=COLOR_BG_SECONDARY)
        btn_frame.pack(fill="x", pady=(16, 0))

        ttk.Button(btn_frame, text="取消", style="Ghost.TButton",
                   command=self.destroy).pack(side="right", padx=(8, 0))
        ttk.Button(btn_frame, text="保存", style="Primary.TButton",
                   command=self._on_save_click).pack(side="right")

    def _on_save_click(self):
        try:
            default_advance = int(self._default_advance_var.get())
            snooze = int(self._snooze_var.get())
            water_interval = int(self._water_interval_var.get())
            activity_interval = int(self._activity_interval_var.get())
            if default_advance < 0 or snooze < 1 or water_interval < 1 or activity_interval < 1:
                raise ValueError
            water_start = int(self._water_start_var.get().split(":")[0])
            water_end = int(self._water_end_var.get().split(":")[0])
            activity_start = int(self._activity_start_var.get().split(":")[0])
            activity_end = int(self._activity_end_var.get().split(":")[0])

            # 验证截图快捷键格式
            hotkey_str = self._hotkey_var.get().strip()
            if hotkey_str:
                try:
                    from hotkey import parse_hotkey
                    parse_hotkey(hotkey_str)
                except ValueError as e:
                    messagebox.showerror(
                        "错误",
                        f"截图快捷键格式不正确：{e}\n\n示例：Ctrl+Shift+A",
                        parent=self,
                    )
                    return
        except (tk.TclError, ValueError):
            messagebox.showerror("错误", "请输入有效的数值", parent=self)
            return

        self._settings["default_advance_minutes"] = default_advance
        self._settings["snooze_minutes"] = snooze
        self._settings["sound_on"] = bool(self._sound_var.get())

        self._settings["water_reminder_enabled"] = bool(self._water_enabled_var.get())
        self._settings["water_interval_minutes"] = water_interval
        self._settings["water_start_hour"] = water_start
        self._settings["water_end_hour"] = water_end

        self._settings["activity_reminder_enabled"] = bool(self._activity_enabled_var.get())
        self._settings["activity_interval_minutes"] = activity_interval
        self._settings["activity_start_hour"] = activity_start
        self._settings["activity_end_hour"] = activity_end

        # 截图快捷键
        self._settings["screenshot_hotkey"] = self._hotkey_var.get().strip()

        # 退出密码（留空 = 只弹确认框）
        self._settings["exit_password"] = self._exit_password_var.get().strip()

        self._on_save(self._settings, bool(self._autostart_var.get()))
        self.destroy()


# =========================================================
#  主窗口
# =========================================================
class MainWindow(tk.Tk):
    """主窗口：事件列表 + 增删改 + 设置入口（美化版）。"""

    def __init__(
        self,
        events: List[ReminderEvent],
        settings: dict,
        on_events_changed: Callable[[List[ReminderEvent]], None],
        on_settings_changed: Callable[[dict, bool], None],
        is_autostart_enabled: Callable[[], bool],
        on_quit_request: Callable[[], None],
        on_open_countdown: Optional[Callable[[], None]] = None,
        on_open_stopwatch: Optional[Callable[[], None]] = None,
        on_open_ankle: Optional[Callable[[], None]] = None,
        on_open_kegel: Optional[Callable[[], None]] = None,
        on_open_eye: Optional[Callable[[], None]] = None,
    ):
        super().__init__()
        self.title("重要事项提醒系统")
        self.geometry("900x600")
        self.minsize(780, 500)
        self.configure(bg=COLOR_BG)

        # 应用主题
        apply_theme(self)

        self._events = events
        self._settings = dict(settings)
        self._on_events_changed = on_events_changed
        self._on_settings_changed = on_settings_changed
        self._is_autostart_enabled = is_autostart_enabled
        self._on_quit_request = on_quit_request
        self._on_open_countdown = on_open_countdown
        self._on_open_stopwatch = on_open_stopwatch
        self._on_open_ankle = on_open_ankle
        self._on_open_kegel = on_open_kegel
        self._on_open_eye = on_open_eye

        self._build_ui()
        self._refresh_list()

        self.protocol("WM_DELETE_WINDOW", self.hide_to_tray)

    def _build_ui(self):
        # 顶部渐变标题栏
        header = GradientHeader(self, text="重要事项提醒系统",
                                subtitle="⏰ 不错过每一个重要时刻",
                                height=60)
        header.pack(fill="x", side="top")

        # 工具栏
        toolbar = tk.Frame(self, bg=COLOR_BG, padx=10, pady=6)
        toolbar.pack(fill="x", side="top")

        ttk.Button(toolbar, text="＋ 新增提醒", style="Primary.TButton",
                   command=self.add_event).pack(side="left", padx=4)
        ttk.Button(toolbar, text="编辑", command=self.edit_event).pack(side="left", padx=4)
        ttk.Button(toolbar, text="删除", style="Danger.TButton",
                   command=self.delete_event).pack(side="left", padx=4)

        ttk.Separator(toolbar, orient="vertical").pack(side="left", fill="y", padx=6)

        # 小工具收进下拉菜单，保持工具栏一行紧凑
        tools_btn = ttk.Menubutton(toolbar, text="🛠 工具")
        tools_menu = tk.Menu(
            tools_btn, tearoff=0,
            bg=COLOR_BG_SECONDARY, fg=COLOR_TEXT,
            activebackground=COLOR_ACCENT, activeforeground="#ffffff",
            bd=0, font=("Microsoft YaHei UI", 9),
        )
        tools_menu.add_command(label="⏱  倒计时", command=self._open_countdown)
        tools_menu.add_command(label="⏱  秒表", command=self._open_stopwatch)
        tools_menu.add_separator()
        tools_menu.add_command(label="🦶  踝泵节律操", command=self._open_ankle)
        tools_menu.add_command(label="🧘  提肛训练", command=self._open_kegel)
        tools_menu.add_command(label="👀  眼球追随操", command=self._open_eye)
        tools_btn["menu"] = tools_menu
        tools_btn.pack(side="left", padx=4)

        ttk.Separator(toolbar, orient="vertical").pack(side="left", fill="y", padx=6)

        ttk.Button(toolbar, text="⚙ 设置", command=self.open_settings).pack(side="left", padx=4)
        ttk.Button(toolbar, text="退出", style="Ghost.TButton",
                   command=self._request_quit).pack(side="right", padx=4)

        # ---- 概览卡：统计 + 健康提醒（合并成一张卡，紧凑布局） ----
        overview = tk.Frame(self, bg=COLOR_BG_SECONDARY, padx=12, pady=8)
        overview.pack(fill="x", side="top", padx=10, pady=(0, 6))

        # 第一行：统计
        stats_row = tk.Frame(overview, bg=COLOR_BG_SECONDARY)
        stats_row.pack(fill="x")

        self._total_var = tk.StringVar(value="0")
        self._active_var = tk.StringVar(value="0")
        self._done_var = tk.StringVar(value="0")
        self._next_var = tk.StringVar(value="暂无待办")

        def stat_item(parent, label, var, color):
            box = tk.Frame(parent, bg=COLOR_BG_SECONDARY)
            tk.Label(box, text=label, bg=COLOR_BG_SECONDARY,
                     fg=COLOR_TEXT_MUTED,
                     font=("Microsoft YaHei UI", 9)).pack(side="left")
            tk.Label(box, textvariable=var, bg=COLOR_BG_SECONDARY,
                     fg=color,
                     font=("Microsoft YaHei UI", 12, "bold")
                     ).pack(side="left", padx=(5, 0))
            return box

        stat_item(stats_row, "全部", self._total_var,
                  COLOR_ACCENT).pack(side="left", padx=(0, 16))
        stat_item(stats_row, "待提醒", self._active_var,
                  COLOR_GOLD).pack(side="left", padx=(0, 16))
        stat_item(stats_row, "已完成", self._done_var,
                  COLOR_SUCCESS).pack(side="left")

        next_box = tk.Frame(stats_row, bg=COLOR_BG_SECONDARY)
        next_box.pack(side="right")
        tk.Label(next_box, text="下一次", bg=COLOR_BG_SECONDARY,
                 fg=COLOR_TEXT_MUTED,
                 font=("Microsoft YaHei UI", 9)).pack(side="left")
        tk.Label(next_box, textvariable=self._next_var,
                 bg=COLOR_BG_SECONDARY, fg=COLOR_WARN,
                 font=("Microsoft YaHei UI", 10, "bold")
                 ).pack(side="left", padx=(5, 0))

        # 细分隔线
        tk.Frame(overview, bg=COLOR_BORDER, height=1).pack(
            fill="x", pady=(6, 4))

        # 第二行：喝水提醒
        water_row = tk.Frame(overview, bg=COLOR_BG_SECONDARY)
        water_row.pack(fill="x", pady=1)
        self._water_enabled_var = tk.BooleanVar(
            value=bool(self._settings.get("water_reminder_enabled", False)))
        tk.Checkbutton(
            water_row,
            text="💧 喝水",
            variable=self._water_enabled_var,
            bg=COLOR_BG_SECONDARY, fg=COLOR_TEXT,
            selectcolor="#ffffff",
            activebackground=COLOR_BG_SECONDARY,
            activeforeground=COLOR_TEXT,
            font=("Microsoft YaHei UI", 10),
            bd=0, highlightthickness=0, cursor="hand2",
            command=self._on_water_toggled,
        ).pack(side="left")
        tk.Label(water_row, text="每",
                 bg=COLOR_BG_SECONDARY, fg=COLOR_TEXT_SECONDARY,
                 font=("Microsoft YaHei UI", 9)
                 ).pack(side="left", padx=(14, 2))
        self._water_interval_var = tk.IntVar(
            value=int(self._settings.get("water_interval_minutes", 45)))
        self._water_spin = ttk.Spinbox(
            water_row, from_=5, to=240,
            textvariable=self._water_interval_var, width=4,
            command=self._on_health_interval_changed)
        self._water_spin.pack(side="left")
        self._water_spin.bind("<FocusOut>", lambda e: self._on_health_interval_changed())
        self._water_spin.bind("<Return>", lambda e: self._on_health_interval_changed())
        tk.Label(water_row, text="分钟",
                 bg=COLOR_BG_SECONDARY, fg=COLOR_TEXT_MUTED,
                 font=("Microsoft YaHei UI", 9)
                 ).pack(side="left", padx=(2, 0))

        self._water_next_var = tk.StringVar(value="")
        tk.Label(water_row, textvariable=self._water_next_var,
                 bg=COLOR_BG_SECONDARY, fg=COLOR_ACCENT,
                 font=("Microsoft YaHei UI", 10, "bold"),
                 anchor="e"
                 ).pack(side="right")

        # 第三行：活动提醒
        act_row = tk.Frame(overview, bg=COLOR_BG_SECONDARY)
        act_row.pack(fill="x", pady=1)
        self._activity_enabled_var = tk.BooleanVar(
            value=bool(self._settings.get("activity_reminder_enabled", False)))
        tk.Checkbutton(
            act_row,
            text="🚶 活动",
            variable=self._activity_enabled_var,
            bg=COLOR_BG_SECONDARY, fg=COLOR_TEXT,
            selectcolor="#ffffff",
            activebackground=COLOR_BG_SECONDARY,
            activeforeground=COLOR_TEXT,
            font=("Microsoft YaHei UI", 10),
            bd=0, highlightthickness=0, cursor="hand2",
            command=self._on_activity_toggled,
        ).pack(side="left")
        tk.Label(act_row, text="每",
                 bg=COLOR_BG_SECONDARY, fg=COLOR_TEXT_SECONDARY,
                 font=("Microsoft YaHei UI", 9)
                 ).pack(side="left", padx=(14, 2))
        self._activity_interval_var = tk.IntVar(
            value=int(self._settings.get("activity_interval_minutes", 90)))
        self._activity_spin = ttk.Spinbox(
            act_row, from_=10, to=480,
            textvariable=self._activity_interval_var, width=4,
            command=self._on_health_interval_changed)
        self._activity_spin.pack(side="left")
        self._activity_spin.bind("<FocusOut>", lambda e: self._on_health_interval_changed())
        self._activity_spin.bind("<Return>", lambda e: self._on_health_interval_changed())
        tk.Label(act_row, text="分钟",
                 bg=COLOR_BG_SECONDARY, fg=COLOR_TEXT_MUTED,
                 font=("Microsoft YaHei UI", 9)
                 ).pack(side="left", padx=(2, 0))

        self._activity_next_var = tk.StringVar(value="")
        tk.Label(act_row, textvariable=self._activity_next_var,
                 bg=COLOR_BG_SECONDARY, fg=COLOR_SUCCESS,
                 font=("Microsoft YaHei UI", 10, "bold"),
                 anchor="e"
                 ).pack(side="right")

        # 列表区
        list_frame = tk.Frame(self, bg=COLOR_BG, padx=10, pady=0)
        list_frame.pack(fill="both", expand=True, pady=(0, 6))

        list_header = tk.Frame(list_frame, bg=COLOR_BG)
        list_header.pack(fill="x", pady=(0, 4))
        tk.Label(list_header, text="提醒列表", bg=COLOR_BG, fg=COLOR_ACCENT,
                 font=("Microsoft YaHei UI", 11, "bold")).pack(side="left")

        columns = ("status", "title", "remind_at", "advance", "repeat", "description")
        self._tree = ttk.Treeview(
            list_frame, columns=columns, show="headings", selectmode="browse"
        )
        self._tree.heading("status", text="状态")
        self._tree.heading("title", text="事项")
        self._tree.heading("remind_at", text="目标时间")
        self._tree.heading("advance", text="提前(分钟)")
        self._tree.heading("repeat", text="重复")
        self._tree.heading("description", text="备注")

        self._tree.column("status", width=90, anchor="center")
        self._tree.column("title", width=200, anchor="w")
        self._tree.column("remind_at", width=170, anchor="center")
        self._tree.column("advance", width=100, anchor="center")
        self._tree.column("repeat", width=90, anchor="center")
        self._tree.column("description", width=220, anchor="w")

        # 为不同状态配置 tag
        self._tree.tag_configure("active", foreground=COLOR_GOLD)
        self._tree.tag_configure("done", foreground=COLOR_TEXT_MUTED)

        vsb = ttk.Scrollbar(list_frame, orient="vertical", command=self._tree.yview)
        self._tree.configure(yscrollcommand=vsb.set)

        self._tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")

        self._tree.bind("<Double-1>", lambda e: self.edit_event())

        # 底部状态栏
        self._status_var = tk.StringVar(value="")
        status_bar = tk.Label(self, textvariable=self._status_var, anchor="w",
                              bg=COLOR_BG_TERTIARY, fg=COLOR_TEXT_SECONDARY,
                              font=("Microsoft YaHei UI", 9), padx=10, pady=3)
        status_bar.pack(fill="x", side="bottom")

    # ---------- 对外 API ----------
    def refresh(self, events: Optional[List[ReminderEvent]] = None):
        if events is not None:
            self._events = events
        self._refresh_list()

    def update_settings(self, settings: dict):
        self._settings = dict(settings)
        # 同步健康提醒卡片的控件值
        self._water_enabled_var.set(bool(settings.get("water_reminder_enabled", False)))
        self._water_interval_var.set(int(settings.get("water_interval_minutes", 45)))
        self._activity_enabled_var.set(bool(settings.get("activity_reminder_enabled", False)))
        self._activity_interval_var.set(int(settings.get("activity_interval_minutes", 90)))

    def show_window(self):
        self.deiconify()
        self.lift()
        self.focus_force()

    def hide_to_tray(self):
        self.withdraw()

    def set_status(self, text: str):
        self._status_var.set(text)

    # ---------- 健康提醒 ----------
    def _on_water_toggled(self):
        """仅喝水提醒开关被切换时，只同步喝水设置。"""
        try:
            water_interval = int(self._water_interval_var.get())
            if water_interval < 1:
                return
        except (tk.TclError, ValueError):
            return

        self._settings["water_reminder_enabled"] = bool(self._water_enabled_var.get())
        self._settings["water_interval_minutes"] = water_interval

        # 通知外部（main.py）只同步喝水提醒事件
        self._on_settings_changed(self._settings,
                                  bool(self._settings.get("autostart", False)),
                                  sync_target="water")

    def _on_activity_toggled(self):
        """仅活动提醒开关被切换时，只同步活动设置。"""
        try:
            activity_interval = int(self._activity_interval_var.get())
            if activity_interval < 1:
                return
        except (tk.TclError, ValueError):
            return

        self._settings["activity_reminder_enabled"] = bool(self._activity_enabled_var.get())
        self._settings["activity_interval_minutes"] = activity_interval

        # 通知外部（main.py）只同步活动提醒事件
        self._on_settings_changed(self._settings,
                                  bool(self._settings.get("autostart", False)),
                                  sync_target="activity")

    def _on_health_interval_changed(self):
        """间隔分钟变化时，只同步对应的提醒。"""
        water_on = bool(self._water_enabled_var.get())
        activity_on = bool(self._activity_enabled_var.get())
        if water_on:
            self._on_water_toggled()
        if activity_on:
            self._on_activity_toggled()

    def update_health_status(self, next_water_str: str = "",
                             next_activity_str: str = ""):
        """外部调用：更新下一次喝水/活动提醒的时间显示。"""
        self._water_next_var.set(next_water_str)
        self._activity_next_var.set(next_activity_str)

    # ---------- 内部：列表刷新 ----------
    def _refresh_list(self):
        for iid in self._tree.get_children():
            self._tree.delete(iid)

        # 只展示普通提醒（用户手动添加的重要事项），健康提醒不进入列表
        normal_events = [e for e in self._events if e.category == CATEGORY_NORMAL]
        # 倒序：提醒时间晚的（新的）排前面，旧的慢慢挤下去
        sorted_events = sorted(normal_events, key=lambda e: e.remind_at, reverse=True)
        for ev in sorted_events:
            tag = "active" if ev.status == STATUS_ACTIVE else "done"
            self._tree.insert(
                "",
                "end",
                iid=ev.id,
                values=(
                    ev.status_label,
                    ev.title,
                    ev.remind_at.strftime(DATETIME_FMT),
                    ev.advance_minutes,
                    ev.repeat_label,
                    (ev.description or "")[:50],
                ),
                tags=(tag,),
            )

        # 更新统计（仅统计普通提醒）
        total = len(normal_events)
        active = sum(1 for e in normal_events if e.status == STATUS_ACTIVE)
        done = total - active
        self._total_var.set(str(total))
        self._active_var.set(str(active))
        self._done_var.set(str(done))

        active_events = [e for e in normal_events if e.status == STATUS_ACTIVE]
        if active_events:
            nxt = min(active_events, key=lambda e: e.trigger_at)
            delta = nxt.trigger_at - datetime.now()
            total_min = int(delta.total_seconds() // 60)
            if total_min < 0:
                self._next_var.set("即将提醒")
            elif total_min < 60:
                self._next_var.set(f"{total_min} 分钟后")
            elif total_min < 1440:
                self._next_var.set(f"{total_min // 60} 小时后")
            else:
                self._next_var.set(f"{total_min // 1440} 天后")
        else:
            self._next_var.set("暂无待办")

        self.set_status(f"共 {total} 条提醒 · {active} 条待提醒 · {done} 条已完成")

    def _selected_event(self) -> Optional[ReminderEvent]:
        sel = self._tree.selection()
        if not sel:
            return None
        return find_by_id(self._events, sel[0])

    # ---------- 操作：增删改 ----------
    def add_event(self):
        self.show_window()
        dlg = EventDialog(
            self,
            default_advance=int(self._settings.get("default_advance_minutes", 20)),
            event=None,
            on_save=self._on_event_saved,
        )
        dlg.mainloop()

    def edit_event(self):
        ev = self._selected_event()
        if not ev:
            messagebox.showinfo("提示", "请先选择一条提醒")
            return
        self.show_window()
        dlg = EventDialog(
            self,
            default_advance=int(self._settings.get("default_advance_minutes", 20)),
            event=ev,
            on_save=self._on_event_saved,
        )
        dlg.mainloop()

    def delete_event(self):
        ev = self._selected_event()
        if not ev:
            messagebox.showinfo("提示", "请先选择一条提醒")
            return
        if not messagebox.askyesno("确认", f"确定删除「{ev.title}」吗？"):
            return
        self._events = [e for e in self._events if e.id != ev.id]
        self._refresh_list()
        self._on_events_changed(self._events)

    def _on_event_saved(self, event: ReminderEvent):
        existing = find_by_id(self._events, event.id)
        if existing is None:
            self._events.append(event)
        self._refresh_list()
        self._on_events_changed(self._events)

    # ---------- 设置 ----------
    def open_settings(self):
        self.show_window()
        dlg = SettingsDialog(
            self,
            settings=self._settings,
            autostart_enabled=self._is_autostart_enabled(),
            on_save=self._on_settings_saved,
        )
        dlg.mainloop()

    def _open_countdown(self):
        """打开倒计时窗口。"""
        self.show_window()
        if self._on_open_countdown:
            self._on_open_countdown()

    def _open_stopwatch(self):
        """打开秒表窗口。"""
        self.show_window()
        if self._on_open_stopwatch:
            self._on_open_stopwatch()

    def _open_ankle(self):
        """打开踝泵节律操窗口。"""
        self.show_window()
        if self._on_open_ankle:
            self._on_open_ankle()

    def _open_kegel(self):
        """打开提肛训练窗口。"""
        self.show_window()
        if self._on_open_kegel:
            self._on_open_kegel()

    def _open_eye(self):
        """打开眼球追随操窗口。"""
        self.show_window()
        if self._on_open_eye:
            self._on_open_eye()

    def _on_settings_saved(self, settings: dict, autostart: bool):
        self._settings = dict(settings)
        self._on_settings_changed(settings, autostart)

    # ---------- 退出 ----------
    def _request_quit(self):
        # 先确保主窗口可见，确认框才有可靠的父窗口（否则可能弹在后台）
        self.show_window()
        # 退出密码在「设置」里配置；留空则只弹确认框，防止误触关闭
        exit_password = str(self._settings.get("exit_password", "")).strip()
        if not exit_password:
            if messagebox.askyesno(
                "退出确认",
                "确定要退出吗？退出后提醒将不再触发。",
                parent=self,
            ):
                self._on_quit_request()
            return
        from tkinter import simpledialog
        pwd = simpledialog.askstring(
            "退出验证",
            "请输入退出密码：",
            show="*",
            parent=self,
        )
        if pwd is None:
            return  # 用户点取消
        if pwd == exit_password:
            self._on_quit_request()
        else:
            messagebox.showerror("密码错误", "密码不正确，已取消退出。")
