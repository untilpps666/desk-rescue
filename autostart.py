"""重要事项提醒系统 - 开机自启动（注册表 HKCU Run）"""
from __future__ import annotations

import os
import sys

APP_KEY = "重要事项提醒系统"
RUN_PATH = r"Software\Microsoft\Windows\CurrentVersion\Run"


def executable_path() -> str:
    """返回当前可执行文件路径（exe 或 pythonw + 脚本）。

    开发期使用 pythonw.exe 而非 python.exe，避免启动时弹出 CMD 黑框。
    """
    if getattr(sys, "frozen", False):
        # PyInstaller 打包的 exe（已用 --windowed，本身无黑框）
        return sys.executable
    # 开发期：用 pythonw.exe 静默启动，不弹控制台
    python_dir = os.path.dirname(sys.executable)
    pythonw = os.path.join(python_dir, "pythonw.exe")
    if not os.path.isfile(pythonw):
        # 极端情况 pythonw 不存在，退回到 python.exe
        pythonw = sys.executable
    return f'"{pythonw}" "{os.path.abspath(sys.argv[0])}"'


def is_enabled() -> bool:
    try:
        import winreg  # type: ignore
    except ImportError:
        return False
    try:
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_PATH, 0, winreg.KEY_READ)
        try:
            value, _ = winreg.QueryValueEx(key, APP_KEY)
            return bool(value)
        except FileNotFoundError:
            return False
        finally:
            winreg.CloseKey(key)
    except Exception:
        return False


def enable() -> bool:
    try:
        import winreg  # type: ignore
    except ImportError:
        return False
    try:
        key = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER, RUN_PATH, 0, winreg.KEY_SET_VALUE
        )
        try:
            winreg.SetValueEx(key, APP_KEY, 0, winreg.REG_SZ, executable_path())
            return True
        finally:
            winreg.CloseKey(key)
    except Exception:
        return False


def disable() -> bool:
    try:
        import winreg  # type: ignore
    except ImportError:
        return False
    try:
        key = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER, RUN_PATH, 0, winreg.KEY_SET_VALUE
        )
        try:
            winreg.DeleteValue(key, APP_KEY)
            return True
        except FileNotFoundError:
            return True
        finally:
            winreg.CloseKey(key)
    except Exception:
        return False
