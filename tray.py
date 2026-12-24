"""重要事项提醒系统 - 系统托盘图标（pystray）"""
from __future__ import annotations

import os
import threading
from typing import Callable

from PIL import Image, ImageDraw, ImageFilter, ImageFont

# 高清图标：先按 1024 绘制母版，再等比缩小到各尺寸，避免小图放大发糊
ICON_MASTER = 1024
ICON_SIZES = (16, 20, 24, 32, 40, 48, 64, 96, 128, 256)

_GRAD_TOP = "#4a8cff"
_GRAD_BOTTOM = "#17a398"
_BADGE = (255, 190, 56, 255)
_BELL_GLYPH = "\uea8f"  # Segoe MDL2 Assets：铃铛
_MASTER_CACHE: dict[bool, Image.Image] = {}


def _font_path(name: str) -> str:
    windir = os.environ.get("WINDIR", r"C:\Windows")
    return os.path.join(windir, "Fonts", name)


def _vertical_gradient(size: int, top: str, bottom: str) -> Image.Image:
    """竖向线性渐变。"""
    a = Image.new("RGB", (size, size), top)
    b = Image.new("RGB", (size, size), bottom)
    mask = Image.linear_gradient("L").resize((size, size), Image.BICUBIC)
    return Image.composite(b, a, mask)


def _rounded_mask(size: int, radius: int, ss: int = 4) -> Image.Image:
    """带超采样的圆角矩形蒙版（边缘抗锯齿）。"""
    big = Image.new("L", (size * ss, size * ss), 0)
    ImageDraw.Draw(big).rounded_rectangle(
        [(0, 0), (size * ss - 1, size * ss - 1)], radius=radius * ss, fill=255)
    return big.resize((size, size), Image.LANCZOS)


def _build_master(with_badge: bool) -> Image.Image:
    """绘制 1024 母版图标：渐变圆角底 + 高光 + 白铃铛 + 金色提醒点。"""
    s = ICON_MASTER
    bg = _vertical_gradient(s, _GRAD_TOP, _GRAD_BOTTOM).convert("RGBA")

    # 左上柔和高光，增加立体感
    hl = Image.new("RGBA", (s, s), (255, 255, 255, 0))
    ImageDraw.Draw(hl).ellipse(
        [-s * 0.35, -s * 0.78, s * 0.98, s * 0.40], fill=(255, 255, 255, 40))
    bg = Image.alpha_composite(bg, hl)

    icon = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    icon.paste(bg, (0, 0), _rounded_mask(s, int(s * 0.225)))

    # 铃铛（矢量化字形，任意尺寸都清晰）
    bell = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    font = ImageFont.truetype(_font_path("segmdl2.ttf"), int(s * 0.58))
    ImageDraw.Draw(bell).text(
        (s / 2, s / 2 - s * 0.02), _BELL_GLYPH, font=font,
        fill=(255, 255, 255, 255), anchor="mm")

    # 铃铛内阴影
    shadow = Image.new("RGBA", (s, s), (10, 40, 70, 255))
    shadow.putalpha(bell.split()[3].point(lambda v: int(v * 0.55)))
    shadow = shadow.filter(ImageFilter.GaussianBlur(s * 0.012))
    icon.alpha_composite(shadow, (0, int(s * 0.010)))
    icon.alpha_composite(bell)

    if with_badge:
        draw = ImageDraw.Draw(icon)
        r = s * 0.085
        cx = cy = s * 0.735
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=_BADGE,
                     outline=(255, 255, 255, 255), width=int(s * 0.022))
    return icon


def _make_icon_image(size: int = 64) -> Image.Image:
    """取指定尺寸的图标（从母版等比缩小，16/24 等小尺寸省略金色点避免糊成一团）。"""
    with_badge = size >= 32
    master = _MASTER_CACHE.get(with_badge)
    if master is None:
        master = _build_master(with_badge)
        _MASTER_CACHE[with_badge] = master
    if size == ICON_MASTER:
        return master.copy()
    return master.resize((size, size), Image.LANCZOS)


class TrayIcon:
    """系统托盘图标管理。菜单操作通过回调通知主线程（tkinter 需在主线程更新 UI）。"""

    def __init__(
        self,
        on_show_main: Callable[[], None],
        on_new_event: Callable[[], None],
        on_toggle_autostart: Callable[[], bool],
        is_autostart_enabled: Callable[[], bool],
        on_screenshot: Callable[[], None],
        on_open_countdown: Callable[[], None],
        on_open_stopwatch: Callable[[], None],
        on_open_ankle: Callable[[], None],
        on_open_kegel: Callable[[], None],
        on_open_eye: Callable[[], None],
        on_quit: Callable[[], None],
    ):
        self._on_show_main = on_show_main
        self._on_new_event = on_new_event
        self._on_toggle_autostart = on_toggle_autostart
        self._is_autostart_enabled = is_autostart_enabled
        self._on_screenshot = on_screenshot
        self._on_open_countdown = on_open_countdown
        self._on_open_stopwatch = on_open_stopwatch
        self._on_open_ankle = on_open_ankle
        self._on_open_kegel = on_open_kegel
        self._on_open_eye = on_open_eye
        self._on_quit = on_quit

        self._icon = None
        self._thread: threading.Thread | None = None

    def _build_menu(self):
        import pystray

        def show_main(icon, item):
            self._on_show_main()

        def new_event(icon, item):
            self._on_new_event()

        def toggle_autostart(icon, item):
            self._on_toggle_autostart()
            # 刷新菜单勾选状态
            if self._icon:
                self._icon.update_menu()

        def take_screenshot(icon, item):
            self._on_screenshot()

        def open_countdown(icon, item):
            self._on_open_countdown()

        def open_stopwatch(icon, item):
            self._on_open_stopwatch()

        def open_ankle(icon, item):
            self._on_open_ankle()

        def open_kegel(icon, item):
            self._on_open_kegel()

        def open_eye(icon, item):
            self._on_open_eye()

        def quit_app(icon, item):
            # 退出密码验证统一交给主线程 UI 处理
            # （托盘回调在子线程里，直接创建 Tk 窗口会弹不出来甚至卡死）
            self._on_quit()

        return pystray.Menu(
            pystray.MenuItem("打开", show_main, default=True),
            pystray.MenuItem("新建提醒", new_event),
            pystray.MenuItem("屏幕截图", take_screenshot),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("⏱ 倒计时", open_countdown),
            pystray.MenuItem("⏱ 秒表", open_stopwatch),
            pystray.MenuItem("🦶 踝泵节律操", open_ankle),
            pystray.MenuItem("🧘 提肛训练", open_kegel),
            pystray.MenuItem("👀 眼球追随操", open_eye),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem(
                "开机自启动",
                toggle_autostart,
                checked=lambda item: self._is_autostart_enabled(),
            ),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("退出", quit_app),
        )

    def start(self) -> None:
        import pystray

        if self._thread and self._thread.is_alive():
            return

        image = _make_icon_image(64)
        self._icon = pystray.Icon(
            "重要事项提醒系统",
            image,
            "重要事项提醒系统",
            menu=self._build_menu(),
        )

        self._thread = threading.Thread(
            target=self._icon.run, daemon=True, name="tray"
        )
        self._thread.start()

    def stop(self) -> None:
        if self._icon:
            try:
                self._icon.stop()
            except Exception:
                pass
        if self._thread:
            self._thread.join(timeout=2)
        self._icon = None
        self._thread = None

    @staticmethod
    def get_icon_image(size: int = 64) -> Image.Image:
        """暴露给打包脚本/其他地方使用。"""
        return _make_icon_image(size)
