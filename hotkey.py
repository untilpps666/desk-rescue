"""重要事项提醒系统 - 全局热键管理

使用 Windows 原生 API RegisterHotKey / UnregisterHotKey 实现全局热键。
优点：零额外依赖、不需要管理员权限、稳定可靠。
缺点：只能注册「修饰键(Ctrl/Alt/Shift/Win) + 单个按键」的组合。

与 tkinter 集成：通过消息钩子（polling 方式）定期检查热键消息，
投递到 tk 主线程执行回调。
"""
from __future__ import annotations

import ctypes
import threading
import time
from ctypes import wintypes
from typing import Callable, Optional

# Windows API 常量
MOD_ALT = 0x0001
MOD_CONTROL = 0x0002
MOD_SHIFT = 0x0004
MOD_WIN = 0x0008
WM_HOTKEY = 0x0312

# VK 码常用键
VK_A = 0x41
VK_B = 0x42
VK_C = 0x43
VK_D = 0x44
VK_E = 0x45
VK_F = 0x46
VK_G = 0x47
VK_H = 0x48
VK_I = 0x49
VK_J = 0x4A
VK_K = 0x4B
VK_L = 0x4C
VK_M = 0x4D
VK_N = 0x4E
VK_O = 0x4F
VK_P = 0x50
VK_Q = 0x51
VK_R = 0x52
VK_S = 0x53
VK_T = 0x54
VK_U = 0x55
VK_V = 0x56
VK_W = 0x57
VK_X = 0x58
VK_Y = 0x59
VK_Z = 0x5A

VK_F1 = 0x70
VK_F2 = 0x71
VK_F3 = 0x72
VK_F4 = 0x73
VK_F5 = 0x74
VK_F6 = 0x75
VK_F7 = 0x76
VK_F8 = 0x77
VK_F9 = 0x78
VK_F10 = 0x79
VK_F11 = 0x7A
VK_F12 = 0x7B

VK_SNAPSHOT = 0x2C  # Print Screen
VK_INSERT = 0x2D
VK_DELETE = 0x2E
VK_HOME = 0x24
VK_END = 0x23
VK_PRIOR = 0x21  # Page Up
VK_NEXT = 0x22  # Page Down
VK_SPACE = 0x20
VK_RETURN = 0x0D


# 字符 -> VK 码映射（字母大写）
_VK_MAP = {
    "A": VK_A, "B": VK_B, "C": VK_C, "D": VK_D, "E": VK_E,
    "F": VK_F, "G": VK_G, "H": VK_H, "I": VK_I, "J": VK_J,
    "K": VK_K, "L": VK_L, "M": VK_M, "N": VK_N, "O": VK_O,
    "P": VK_P, "Q": VK_Q, "R": VK_R, "S": VK_S, "T": VK_T,
    "U": VK_U, "V": VK_V, "W": VK_W, "X": VK_X, "Y": VK_Y,
    "Z": VK_Z,
    "F1": VK_F1, "F2": VK_F2, "F3": VK_F3, "F4": VK_F4,
    "F5": VK_F5, "F6": VK_F6, "F7": VK_F7, "F8": VK_F8,
    "F9": VK_F9, "F10": VK_F10, "F11": VK_F11, "F12": VK_F12,
    "PRTSC": VK_SNAPSHOT, "PRINT": VK_SNAPSHOT,
    "INSERT": VK_INSERT, "INS": VK_INSERT,
    "DELETE": VK_DELETE, "DEL": VK_DELETE,
    "HOME": VK_HOME, "END": VK_END,
    "PAGEUP": VK_PRIOR, "PAGEDOWN": VK_NEXT,
    "SPACE": VK_SPACE, "ENTER": VK_RETURN, "RETURN": VK_RETURN,
}


def parse_hotkey(hotkey_str: str) -> tuple[int, int]:
    """把热键字符串解析为 (modifiers, vk_code)。

    格式示例：
        "Ctrl+Shift+A"
        "Alt+Print"
        "Ctrl+Alt+S"
    不区分大小写。
    """
    if not hotkey_str:
        raise ValueError("热键不能为空")

    parts = [p.strip().upper() for p in hotkey_str.replace(" ", "").split("+")]
    parts = [p for p in parts if p]

    mods = 0
    vk = 0
    for part in parts:
        if part in ("CTRL", "CONTROL"):
            mods |= MOD_CONTROL
        elif part == "ALT":
            mods |= MOD_ALT
        elif part == "SHIFT":
            mods |= MOD_SHIFT
        elif part in ("WIN", "WINDOWS", "META"):
            mods |= MOD_WIN
        elif part in _VK_MAP:
            vk = _VK_MAP[part]
        else:
            # 尝试单字符
            if len(part) == 1 and part.isalpha():
                vk = _VK_MAP.get(part, 0)
            if vk == 0:
                raise ValueError(f"无法识别的按键: {part}")

    if mods == 0:
        raise ValueError("热键必须包含至少一个修饰键 (Ctrl/Alt/Shift/Win)")
    if vk == 0:
        raise ValueError("热键必须包含一个主按键 (字母/F键/Print等)")

    return mods, vk


class GlobalHotkeyManager:
    """全局热键管理器。

    后台线程轮询 PeekMessage 检查 WM_HOTKEY 消息，
    触发时调用回调（在后台线程，需要调用方自己调度到主线程）。

    用法：
        mgr = GlobalHotkeyManager()
        mgr.register("Ctrl+Shift+A", lambda: print("pressed"))
        mgr.start()
        ...
        mgr.stop()
    """

    def __init__(self):
        self._user32 = ctypes.windll.user32
        self._hotkeys: dict[int, Callable[[], None]] = {}  # id -> callback
        self._next_id = 1
        self._stop_event = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self._lock = threading.Lock()
        self._started = False

    def register(self, hotkey_str: str, callback: Callable[[], None]) -> int:
        """注册一个全局热键。返回热键 ID，失败抛异常。"""
        mods, vk = parse_hotkey(hotkey_str)
        with self._lock:
            hid = self._next_id
            self._next_id += 1
            # 注册热键（用 None 作为窗口句柄，热键消息会投递到调用线程的消息队列）
            # 注意：必须在监听线程里注册，否则消息队列不对应
            # 所以我们先存起来，start 时在线程里注册
            self._hotkeys[hid] = callback
            self._pending_registrations = getattr(self, "_pending_registrations", [])
            self._pending_registrations.append((hid, mods, vk, callback))
            return hid

    def unregister_all(self):
        """取消所有热键。"""
        with self._lock:
            for hid in list(self._hotkeys.keys()):
                try:
                    self._user32.UnregisterHotKey(None, hid)
                except Exception:
                    pass
            self._hotkeys.clear()

    def start(self):
        """启动后台监听线程。"""
        if self._started:
            return
        self._started = True
        self._stop_event.clear()
        self._thread = threading.Thread(
            target=self._run, daemon=True, name="hotkey-listener"
        )
        self._thread.start()

    def stop(self):
        """停止监听。"""
        self._stop_event.set()
        if self._thread:
            self._thread.join(timeout=2)
            self._thread = None
        self._started = False
        self.unregister_all()

    def _run(self):
        """后台线程：注册热键 + 轮询消息。"""
        # 在线程里注册热键（这样消息队列属于这个线程）
        pending = getattr(self, "_pending_registrations", [])
        registered = {}
        for hid, mods, vk, cb in pending:
            try:
                result = self._user32.RegisterHotKey(None, hid, mods, vk)
                if result:
                    registered[hid] = cb
            except Exception:
                pass
        self._hotkeys = registered

        # 消息循环（用 PeekMessage 轮询，方便响应 stop）
        msg = wintypes.MSG()
        while not self._stop_event.is_set():
            try:
                # PeekMessage：PM_REMOVE = 0x0001
                has_msg = self._user32.PeekMessageW(
                    ctypes.byref(msg), None, WM_HOTKEY, WM_HOTKEY, 0x0001
                )
                if has_msg:
                    if msg.message == WM_HOTKEY:
                        hid = msg.wParam
                        cb = self._hotkeys.get(hid)
                        if cb:
                            try:
                                cb()
                            except Exception:
                                pass
            except Exception:
                pass
            # 每 20ms 检查一次，兼顾响应速度和 CPU 占用
            time.sleep(0.02)

        # 清理：注销热键
        for hid in list(self._hotkeys.keys()):
            try:
                self._user32.UnregisterHotKey(None, hid)
            except Exception:
                pass


# ---- 便捷函数 ----

def format_hotkey_display(hotkey_str: str) -> str:
    """把热键字符串格式化为显示用的漂亮格式。

    "ctrl+shift+a" -> "Ctrl + Shift + A"
    """
    if not hotkey_str:
        return "未设置"
    parts = [p.strip().title() for p in hotkey_str.replace(" ", "").split("+")]
    return " + ".join(parts)
