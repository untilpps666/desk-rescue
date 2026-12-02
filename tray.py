"""重要事项提醒系统 - 系统托盘图标（pystray）"""
from __future__ import annotations

import threading
from typing import Callable

from PIL import Image, ImageDraw


def _make_icon_image(size: int = 64) -> Image.Image:
    """用 Pillow 动态绘制一个提醒图标（红色圆角方块 + 白色感叹号）。"""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # 红色圆角矩形背景
    radius = size // 5
    draw.rounded_rectangle(
        [(2, 2), (size - 3, size - 3)],
        radius=radius,
        fill=(229, 62, 62, 255),
        outline=(197, 48, 48, 255),
        width=2,
    )

    # 白色感叹号
    cx = size // 2
    bar_w = max(3, size // 10)
    bar_h = size // 2
    bar_top = size // 5
    draw.rectangle(
        [cx - bar_w // 2, bar_top, cx + bar_w // 2, bar_top + bar_h],
        fill=(255, 255, 255, 255),
    )
    # 点
    dot_r = max(2, size // 12)
    dot_y = bar_top + bar_h + dot_r + size // 16
    draw.ellipse(
        [cx - dot_r, dot_y - dot_r, cx + dot_r, dot_y + dot_r],
        fill=(255, 255, 255, 255),
    )
    return img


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
        on_quit: Callable[[], None],
    ):
        self._on_show_main = on_show_main
        self._on_new_event = on_new_event
        self._on_toggle_autostart = on_toggle_autostart
        self._is_autostart_enabled = is_autostart_enabled
        self._on_screenshot = on_screenshot
        self._on_open_countdown = on_open_countdown
        self._on_open_stopwatch = on_open_stopwatch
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

        def quit_app(icon, item):
            self._on_quit()

        return pystray.Menu(
            pystray.MenuItem("打开", show_main, default=True),
            pystray.MenuItem("新建提醒", new_event),
            pystray.MenuItem("屏幕截图", take_screenshot),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("⏱ 倒计时", open_countdown),
            pystray.MenuItem("⏱ 秒表", open_stopwatch),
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
