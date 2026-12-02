"""重要事项提醒系统 - 屏幕截图工具

功能：
- 按快捷键启动 -> 全屏半透明灰色蒙层
- 鼠标拖拽画矩形选区
- 实时显示选区尺寸（宽 x 高）
- 松开鼠标 -> 自动复制到剪贴板
- ESC / 右键 取消
- 支持多显示器（覆盖所有屏幕）

依赖：Pillow（ImageGrab / ImageTk）、win32clipboard（pywin32）
"""
from __future__ import annotations

import io
import tkinter as tk
from typing import Optional

from PIL import Image, ImageGrab, ImageTk

try:
    import win32clipboard  # type: ignore
    import win32con  # type: ignore
    _HAS_WIN32CLIPBOARD = True
except ImportError:
    _HAS_WIN32CLIPBOARD = False


# 确保 DPI 感知，避免高 DPI 下坐标错位
_dpi_set = False


def _ensure_dpi_awareness():
    """启用 DPI 感知（只调用一次）。"""
    global _dpi_set
    if _dpi_set:
        return
    _dpi_set = True
    try:
        import ctypes
        try:
            # Windows 10+：Per-Monitor DPI 感知 v2
            ctypes.windll.shcore.SetProcessDpiAwareness(2)
        except Exception:
            # 旧系统：普通 DPI 感知
            ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass


def _copy_image_to_clipboard(image: Image.Image) -> bool:
    """把 PIL Image 复制到 Windows 剪贴板（CF_DIB 格式）。

    返回 True 表示成功。
    """
    if not _HAS_WIN32CLIPBOARD:
        return False

    try:
        output = io.BytesIO()
        image.convert("RGB").save(output, format="BMP")
        # BMP 文件头 14 字节，剪贴板 CF_DIB 只需要 BITMAPINFO 部分
        data = output.getvalue()[14:]
        output.close()

        win32clipboard.OpenClipboard()
        win32clipboard.EmptyClipboard()
        win32clipboard.SetClipboardData(win32con.CF_DIB, data)
        win32clipboard.CloseClipboard()
        return True
    except Exception:
        try:
            win32clipboard.CloseClipboard()
        except Exception:
            pass
        return False


class ScreenshotOverlay:
    """全屏截图选区覆盖层。

    使用方法：
        overlay = ScreenshotOverlay(root, on_finish=lambda img: ...)
        overlay.start()
    """

    def __init__(self, root: tk.Tk, on_finish):
        """
        on_finish: 回调函数，参数为 PIL Image（选区内容）或 None（取消）
        """
        _ensure_dpi_awareness()
        self.root = root
        self.on_finish = on_finish

        # 全屏截图（用 ImageGrab 截所有屏幕）
        self.full_image: Optional[Image.Image] = None
        self.screenshot_photo: Optional[ImageTk.PhotoImage] = None

        # 选区坐标
        self.start_x = 0
        self.start_y = 0
        self.end_x = 0
        self.end_y = 0
        self.is_selecting = False

        # 创建全屏顶层窗口
        self.top = tk.Toplevel(root)
        self.top.withdraw()  # 先隐藏，准备好再显示
        self.top.attributes("-topmost", True)
        self.top.overrideredirect(True)  # 无边框
        self.top.configure(cursor="cross")

        # Canvas（显示截图 + 灰色蒙层 + 选框）
        self.canvas = tk.Canvas(
            self.top,
            bg="black",
            highlightthickness=0,
            bd=0,
            cursor="cross",
        )
        self.canvas.pack(fill="both", expand=True)

        # 绑定事件
        self.canvas.bind("<Button-1>", self._on_mouse_down)
        self.canvas.bind("<B1-Motion>", self._on_mouse_drag)
        self.canvas.bind("<ButtonRelease-1>", self._on_mouse_up)
        self.canvas.bind("<Button-3>", lambda e: self._cancel())  # 右键取消
        self.top.bind("<Escape>", lambda e: self._cancel())
        self.top.bind("<Control-w>", lambda e: self._cancel())

    def start(self):
        """启动截图流程：先截屏，再显示覆盖层。"""
        # 先把主窗口和所有 Toplevel 都隐藏一下？不用，
        # 因为 ImageGrab 截的是屏幕实际像素，我们的覆盖层还没 show，
        # 所以截出来是干净的屏幕。
        try:
            # 截全屏（all_screens=True 截所有显示器）
            self.full_image = ImageGrab.grab(all_screens=True)
        except Exception:
            # 失败回退：只截主显示器
            self.full_image = ImageGrab.grab()

        img_w, img_h = self.full_image.size

        # 把覆盖层窗口放到和截图一样大（左上角 0,0）
        self.top.geometry(f"{img_w}x{img_h}+0+0")
        self.top.deiconify()
        self.top.focus_force()
        self.top.grab_set()

        # 把截图画到 canvas 上
        self.screenshot_photo = ImageTk.PhotoImage(self.full_image)
        self.canvas.create_image(0, 0, anchor="nw", image=self.screenshot_photo)

        # 半透明灰色蒙层（用 -alpha 让整个窗口半透明效果更好）
        try:
            self.top.attributes("-alpha", 0.85)
        except Exception:
            pass

        # 提示文字
        self.tip_id = self.canvas.create_text(
            img_w // 2, 40,
            text="拖拽鼠标选择区域  |  ESC / 右键 取消",
            fill="white",
            font=("Microsoft YaHei UI", 14, "bold"),
        )

        # 选框矩形（初始隐藏）
        self.rect_id = self.canvas.create_rectangle(
            0, 0, 0, 0,
            outline="#7aa2f7",
            width=2,
        )
        # 尺寸提示标签（跟随鼠标）
        self.size_label = self.canvas.create_text(
            0, 0,
            text="",
            fill="white",
            font=("Consolas", 11, "bold"),
            anchor="nw",
        )
        # 尺寸提示背景
        self.size_bg = self.canvas.create_rectangle(
            0, 0, 0, 0,
            fill="#1a1b26",
            outline="",
        )
        self.canvas.tag_lower(self.size_bg, self.size_label)

    def _on_mouse_down(self, event):
        self.is_selecting = True
        self.start_x = event.x
        self.start_y = event.y
        self.end_x = event.x
        self.end_y = event.y
        # 隐藏提示文字
        self.canvas.itemconfig(self.tip_id, state="hidden")

    def _on_mouse_drag(self, event):
        if not self.is_selecting:
            return
        self.end_x = event.x
        self.end_y = event.y
        # 更新选框
        self.canvas.coords(
            self.rect_id,
            self.start_x, self.start_y,
            self.end_x, self.end_y,
        )
        # 计算尺寸
        w = abs(self.end_x - self.start_x)
        h = abs(self.end_y - self.start_y)
        text = f"  {w} × {h}  "
        # 尺寸标签放在选框右下角外侧
        label_x = max(self.start_x, self.end_x) + 6
        label_y = max(self.start_y, self.end_y) + 6
        # 如果太靠右，就放在选框上面
        if label_x + 120 > self.full_image.size[0]:
            label_x = min(self.start_x, self.end_x) - 6
            # 左边显示的话右对齐
            self.canvas.itemconfig(self.size_label, anchor="ne")
            label_x_text = label_x
        else:
            self.canvas.itemconfig(self.size_label, anchor="nw")
            label_x_text = label_x

        self.canvas.itemconfig(self.size_label, text=text, state="normal")
        self.canvas.coords(self.size_label, label_x_text, label_y)

        # 背景矩形（粗测文字宽度，够用就行）
        bg_pad = 6
        tw = len(f"{w} × {h}") * 7 + 16  # 估算文字宽度
        th = 18
        if self.canvas.itemcget(self.size_label, "anchor") == "ne":
            bx1 = label_x - tw - bg_pad * 2
            bx2 = label_x
        else:
            bx1 = label_x - bg_pad
            bx2 = label_x + tw + bg_pad
        by1 = label_y - bg_pad + 2
        by2 = label_y + th + bg_pad
        self.canvas.coords(self.size_bg, bx1, by1, bx2, by2)
        self.canvas.itemconfig(self.size_bg, state="normal")

    def _on_mouse_up(self, event):
        if not self.is_selecting:
            return
        self.is_selecting = False
        self.end_x = event.x
        self.end_y = event.y

        # 选区太小（小于 5x5）视为取消
        w = abs(self.end_x - self.start_x)
        h = abs(self.end_y - self.start_y)
        if w < 5 or h < 5:
            self._cancel()
            return

        # 规范化坐标
        x1 = min(self.start_x, self.end_x)
        y1 = min(self.start_y, self.end_y)
        x2 = max(self.start_x, self.end_x)
        y2 = max(self.start_y, self.end_y)

        # 裁剪图像
        if self.full_image:
            # 坐标直接用 canvas 坐标即可（因为 canvas 和截图一样大）
            region = self.full_image.crop((x1, y1, x2, y2))
        else:
            region = None

        # 关闭覆盖层
        self._close()

        # 回调
        self.on_finish(region)

    def _cancel(self):
        self._close()
        self.on_finish(None)

    def _close(self):
        try:
            self.top.grab_release()
        except Exception:
            pass
        try:
            self.top.destroy()
        except Exception:
            pass


def take_screenshot(root: tk.Tk, on_result=None) -> None:
    """启动截图流程（异步）。

    on_result: 可选回调，参数 (image, copied_to_clipboard)
    image 为 None 表示取消。
    """
    def _finish(image):
        copied = False
        if image is not None:
            copied = _copy_image_to_clipboard(image)
        if on_result:
            try:
                on_result(image, copied)
            except Exception:
                pass

    overlay = ScreenshotOverlay(root, on_finish=_finish)
    # 延迟一点点，让调用方的窗口先稳定
    root.after(50, overlay.start)


def has_clipboard_support() -> bool:
    """是否支持写入剪贴板（即是否安装了 pywin32）。"""
    return _HAS_WIN32CLIPBOARD
