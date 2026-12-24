"""重要事项提醒系统 - 主入口

负责：
1. 注入 _vendor 路径（若存在）
2. 单实例锁
3. 整合 storage / scheduler / ui / tray / autostart
4. 线程安全桥接（调度线程 -> tk 主线程）
"""
from __future__ import annotations

import os
import sys
from typing import List

# --- 注入本地 _vendor 依赖目录（开发期，打包后不需要） ---
_VENDOR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_vendor")
if os.path.isdir(_VENDOR) and _VENDOR not in sys.path:
    sys.path.insert(0, _VENDOR)

import tkinter as tk  # noqa: E402

import ankle  # noqa: E402
import autostart  # noqa: E402
import eye  # noqa: E402
import hotkey  # noqa: E402
import kegel  # noqa: E402
import reminder  # noqa: E402
import screenshot  # noqa: E402
import storage  # noqa: E402
import timer_tool  # noqa: E402
import tray  # noqa: E402
from datetime import datetime, timedelta  # noqa: E402
from models import (  # noqa: E402
    CATEGORY_ACTIVITY,
    CATEGORY_NORMAL,
    CATEGORY_WATER,
    REPEAT_INTERVAL,
    STATUS_ACTIVE,
    ReminderEvent,
)
from scheduler import Scheduler  # noqa: E402
from ui import MainWindow  # noqa: E402


# ---------- 单实例锁 ----------
_lock_file = None


def acquire_single_instance() -> bool:
    """使用 msvcrt 文件锁确保单实例。返回 True 表示获取成功。"""
    global _lock_file
    lock_path = os.path.join(storage.data_dir(), "app.lock")
    try:
        _lock_file = open(lock_path, "w")
        import msvcrt  # type: ignore

        msvcrt.locking(_lock_file.fileno(), msvcrt.LK_NBLCK, 1)
        return True
    except Exception:
        if _lock_file:
            try:
                _lock_file.close()
            except Exception:
                pass
            _lock_file = None
        return False


def release_single_instance() -> None:
    global _lock_file
    if _lock_file:
        try:
            import msvcrt  # type: ignore

            msvcrt.locking(_lock_file.fileno(), msvcrt.LK_UNLCK, 1)
        except Exception:
            pass
        try:
            _lock_file.close()
        except Exception:
            pass
        _lock_file = None


# ---------- 应用主体 ----------
class ReminderApp:
    def __init__(self):
        # 加载数据
        self.events: List[ReminderEvent] = storage.load_events()
        self.settings: dict = storage.load_settings()

        # 踝泵节律操 / 提肛训练 / 眼球操窗口（单例，重复点击时置顶）
        self._ankle_window = None
        self._kegel_window = None
        self._eye_window = None

        # 创建主窗口（但先不 mainloop）
        self.root = MainWindow(
            events=self.events,
            settings=self.settings,
            on_events_changed=self._on_events_changed,
            on_settings_changed=self._on_settings_changed,
            is_autostart_enabled=autostart.is_enabled,
            on_quit_request=self.quit,
            on_open_countdown=self.open_countdown,
            on_open_stopwatch=self.open_stopwatch,
            on_open_ankle=self.open_ankle,
            on_open_kegel=self.open_kegel,
            on_open_eye=self.open_eye,
        )

        # 调度器（后台线程）
        self.scheduler = Scheduler(
            events_provider=lambda: self.events,
            on_trigger=self._scheduler_on_trigger,
            on_changed=self._scheduler_on_changed,
            snooze_minutes_provider=lambda: int(self.settings.get("snooze_minutes", 5)),
        )

        # 托盘
        self.tray_icon = tray.TrayIcon(
            on_show_main=self._ui_call(self.root.show_window),
            on_new_event=self._ui_call(self.root.add_event),
            on_toggle_autostart=self._toggle_autostart,
            is_autostart_enabled=autostart.is_enabled,
            on_screenshot=self._ui_call(self.take_screenshot),
            on_open_countdown=self._ui_call(self.open_countdown),
            on_open_stopwatch=self._ui_call(self.open_stopwatch),
            on_open_ankle=self._ui_call(self.open_ankle),
            on_open_kegel=self._ui_call(self.open_kegel),
            on_open_eye=self._ui_call(self.open_eye),
            on_quit=self._ui_call(self.root._request_quit),
        )

        # 同步健康提醒事件
        self._sync_health_reminders()

        # 全局热键管理器（在 run() 里启动）
        self.hotkey_mgr = hotkey.GlobalHotkeyManager()
        self._register_screenshot_hotkey()

    # ---------- 线程安全桥接 ----------
    def _ui_call(self, func):
        """把任意调用包装为「投递到 tk 主线程执行」的函数。

        用于后台线程（调度器、托盘菜单回调）调用 UI 操作。
        """
        def wrapper(*args, **kwargs):
            try:
                self.root.after(0, lambda: func(*args, **kwargs))
            except Exception:
                pass
        return wrapper

    # ---------- 调度器回调（由后台线程调用，必须转主线程） ----------
    def _scheduler_on_trigger(self, event: ReminderEvent):
        """调度线程触发提醒 -> 投递到主线程弹窗口。

        健康提醒会先判断当前是否在生效时间段内，不在就不弹窗。
        """
        def show():
            try:
                # 健康提醒：判断时间段，不在就不弹窗（event 已经被 advance 了，下次继续）
                if event.category == CATEGORY_WATER:
                    start_h = int(self.settings.get("water_start_hour", 9))
                    end_h = int(self.settings.get("water_end_hour", 18))
                    if not (start_h <= datetime.now().hour < end_h):
                        return
                elif event.category == CATEGORY_ACTIVITY:
                    start_h = int(self.settings.get("activity_start_hour", 9))
                    end_h = int(self.settings.get("activity_end_hour", 18))
                    if not (start_h <= datetime.now().hour < end_h):
                        return

                reminder.show_reminder(
                    self.root,
                    event,
                    snooze_minutes=int(self.settings.get("snooze_minutes", 5)),
                    sound_on=bool(self.settings.get("sound_on", True)),
                    on_dismiss=lambda eid: None,
                    on_snooze=lambda eid: self.scheduler.request_snooze(eid),
                )
            except Exception:
                pass
        self.root.after(0, show)

    def _scheduler_on_changed(self):
        """事件状态变更（由调度线程调用）-> 持久化 + 刷新列表 + 更新健康显示。"""
        def update():
            storage.save_events(self.events)
            self.root.refresh(self.events)
            self._update_health_display()
        self.root.after(0, update)

    # ---------- UI 侧回调（事件/设置变更） ----------
    def _on_events_changed(self, events: List[ReminderEvent]):
        self.events = events
        storage.save_events(events)
        self.root.refresh(events)

    def _on_settings_changed(self, settings: dict, autostart_on: bool,
                             sync_target: str = "all"):
        self.settings = dict(settings)
        storage.save_settings(settings)
        self.root.update_settings(settings)

        # 仅在完整保存（设置对话框，sync_target="all"）时同步开机自启动；
        # 主界面健康提醒开关（water/activity）不应影响自启动状态
        if sync_target == "all":
            if autostart_on:
                autostart.enable()
            else:
                autostart.disable()

        # 按需同步健康提醒（只同步被改动的那个，避免重置另一个的倒计时）
        if sync_target in ("all", "water"):
            self._sync_water_reminder()
        if sync_target in ("all", "activity"):
            self._sync_activity_reminder()

        # 重新注册热键（快捷键可能变了）
        self.update_hotkey_from_settings()

    def _toggle_autostart(self) -> bool:
        """托盘菜单切换自启动。返回切换后的状态。"""
        if autostart.is_enabled():
            autostart.disable()
            return False
        else:
            autostart.enable()
            return True

    # ---------- 截图 & 热键 ----------
    def _register_screenshot_hotkey(self):
        """注册截图快捷键。"""
        hotkey_str = str(self.settings.get("screenshot_hotkey", "Ctrl+Shift+A"))
        if not hotkey_str:
            return
        try:
            # 先注销旧的（如果有）
            self.hotkey_mgr.unregister_all()
            # 注册新的
            self.hotkey_mgr.register(
                hotkey_str,
                self._ui_call(self.take_screenshot),
            )
        except Exception:
            # 热键注册失败（可能被其他程序占用），静默忽略
            pass

    def take_screenshot(self):
        """启动截图流程。"""
        try:
            # 先把主窗口最小化？不用，截图是 ImageGrab.grab 截当前屏幕像素，
            # 我们的覆盖层是后加的，不影响。
            screenshot.take_screenshot(
                self.root,
                on_result=self._on_screenshot_done,
            )
        except Exception:
            pass

    def _on_screenshot_done(self, image, copied):
        """截图完成回调。"""
        if image is None:
            return  # 用户取消了
        # 可以加个短暂的提示：已复制到剪贴板
        # 这里先简单处理，不弹窗打扰（截图工具一般不打扰）
        # 如果 copied=False（没装 pywin32），可以考虑存文件
        pass

    def update_hotkey_from_settings(self):
        """设置变更时重新注册热键。"""
        self._register_screenshot_hotkey()

    # ---------- 倒计时 & 秒表 ----------
    def open_countdown(self):
        """打开倒计时窗口。"""
        try:
            timer_tool.CountdownDialog(
                self.root,
                on_finish=self._on_countdown_finish,
            )
        except Exception:
            pass

    def _on_countdown_finish(self):
        """倒计时结束 -> 弹提醒窗口。"""
        try:
            from models import ReminderEvent, CATEGORY_NORMAL
            ev = ReminderEvent(
                title="倒计时结束",
                remind_at=datetime.now(),
                advance_minutes=0,
                description="你设置的倒计时已经到时间啦！",
                category=CATEGORY_NORMAL,
            )
            reminder.show_reminder(
                self.root,
                ev,
                snooze_minutes=int(self.settings.get("snooze_minutes", 5)),
                sound_on=bool(self.settings.get("sound_on", True)),
                on_dismiss=lambda eid: None,
                on_snooze=lambda eid: None,
            )
        except Exception:
            pass

    def open_stopwatch(self):
        """打开秒表窗口。"""
        try:
            timer_tool.StopwatchDialog(self.root)
        except Exception:
            pass

    def open_ankle(self):
        """打开踝泵节律操窗口（单例）。"""
        try:
            if (self._ankle_window is not None
                    and self._ankle_window.winfo_exists()):
                self._ankle_window.deiconify()
                self._ankle_window.lift()
                self._ankle_window.focus_force()
                return
            self._ankle_window = ankle.AnkleRhythmWindow(self.root)
        except Exception:
            pass

    def open_kegel(self):
        """打开提肛训练窗口（单例）。"""
        try:
            if (self._kegel_window is not None
                    and self._kegel_window.winfo_exists()):
                self._kegel_window.deiconify()
                self._kegel_window.lift()
                self._kegel_window.focus_force()
                return
            self._kegel_window = kegel.KegelWindow(self.root)
        except Exception:
            pass

    def open_eye(self):
        """打开眼球追随操窗口（单例）。"""
        try:
            if (self._eye_window is not None
                    and self._eye_window.winfo_exists()):
                self._eye_window.deiconify()
                self._eye_window.lift()
                self._eye_window.focus_force()
                return
            self._eye_window = eye.EyeFollowWindow(self.root)
        except Exception:
            pass

    # ---------- 健康提醒 ----------
    def _sync_water_reminder(self):
        """只同步喝水提醒事件，不影响活动提醒。"""
        water_events = [e for e in self.events if e.category == CATEGORY_WATER]
        water_on = bool(self.settings.get("water_reminder_enabled", False))

        if water_on:
            interval = int(self.settings.get("water_interval_minutes", 45))
            start_h = int(self.settings.get("water_start_hour", 9))
            end_h = int(self.settings.get("water_end_hour", 18))
            if water_events:
                ev = water_events[0]
                ev.interval_minutes = interval
                ev.remind_at = self._next_valid_health_time(
                    datetime.now(), interval, start_h, end_h
                )
                ev.title = "喝水时间到啦"
                ev.description = "喝杯水，休息一下眼睛吧 💧"
                ev.status = STATUS_ACTIVE
                for old in water_events[1:]:
                    self.events.remove(old)
            else:
                first = self._next_valid_health_time(
                    datetime.now(), interval, start_h, end_h
                )
                ev = ReminderEvent(
                    title="喝水时间到啦",
                    remind_at=first,
                    advance_minutes=0,
                    repeat=REPEAT_INTERVAL,
                    category=CATEGORY_WATER,
                    interval_minutes=interval,
                    description="喝杯水，休息一下眼睛吧 💧",
                )
                self.events.append(ev)
        else:
            for ev in water_events:
                self.events.remove(ev)

        storage.save_events(self.events)
        self.root.refresh(self.events)
        self._update_health_display()

    def _sync_activity_reminder(self):
        """只同步活动提醒事件，不影响喝水提醒。"""
        activity_events = [e for e in self.events if e.category == CATEGORY_ACTIVITY]
        activity_on = bool(self.settings.get("activity_reminder_enabled", False))

        if activity_on:
            interval = int(self.settings.get("activity_interval_minutes", 90))
            start_h = int(self.settings.get("activity_start_hour", 9))
            end_h = int(self.settings.get("activity_end_hour", 18))
            if activity_events:
                ev = activity_events[0]
                ev.interval_minutes = interval
                ev.remind_at = self._next_valid_health_time(
                    datetime.now(), interval, start_h, end_h
                )
                ev.title = "起身活动一下"
                ev.description = "站起来走一走，舒展身体吧 🚶"
                ev.status = STATUS_ACTIVE
                for old in activity_events[1:]:
                    self.events.remove(old)
            else:
                first = self._next_valid_health_time(
                    datetime.now(), interval, start_h, end_h
                )
                ev = ReminderEvent(
                    title="起身活动一下",
                    remind_at=first,
                    advance_minutes=0,
                    repeat=REPEAT_INTERVAL,
                    category=CATEGORY_ACTIVITY,
                    interval_minutes=interval,
                    description="站起来走一走，舒展身体吧 🚶",
                )
                self.events.append(ev)
        else:
            for ev in activity_events:
                self.events.remove(ev)

        storage.save_events(self.events)
        self.root.refresh(self.events)
        self._update_health_display()

    def _sync_health_reminders(self):
        """同步所有健康提醒（启动时用）。"""
        self._sync_water_reminder()
        self._sync_activity_reminder()

    def _next_valid_health_time(self, now: datetime, interval: int,
                                start_h: int, end_h: int) -> datetime:
        """计算下一个健康提醒时间点。

        策略（从「现在」往后推 interval 分钟，而不是对齐到 start_h 整点，
        这样用户设置 20 分钟，下一次就是 20 分钟后，直觉上更直观。
        时间段过滤保留：只在 [start_h, end_h) 时间段内提醒，非工作时间不打扰。
        过了 end_h 之后，第二天从 start_h 重新开始。
        """
        if interval <= 0:
            interval = 45

        today = now.date()
        start_dt = datetime(today.year, today.month, today.day, start_h, 0)
        end_dt = datetime(today.year, today.month, today.day, end_h, 0)

        # 情况 1：现在还没到开始时间 -> 今天 start_h 开始第一次
        if now < start_dt:
            return start_dt

        # 情况 2：现在已经过了结束时间 -> 明天 start_h 开始
        if now >= end_dt:
            return start_dt + timedelta(days=1)

        # 情况 3：在时间段内 -> 现在 + interval 分钟
        candidate = now + timedelta(minutes=interval)
        # 如果这次的结果还在时间段内就用它，否则明天 start_h
        if candidate < end_dt:
            return candidate
        else:
            return start_dt + timedelta(days=1)

    def _update_health_display(self):
        """更新主窗口健康提醒卡片的「下一次」显示（每分钟:秒数 格式，实时刷新）。"""
        try:
            water_text = "💧 未开启"
            act_text = "🚶 未开启"

            water_ev = next(
                (e for e in self.events if e.category == CATEGORY_WATER
                 and e.status == STATUS_ACTIVE), None
            )
            if water_ev:
                delta = water_ev.remind_at - datetime.now()
                total_secs = int(delta.total_seconds())
                if total_secs <= 0:
                    water_text = "💧 即将提醒"
                else:
                    if total_secs >= 3600:
                        h = total_secs // 3600
                        m = (total_secs % 3600) // 60
                        s = total_secs % 60
                        water_text = f"💧 {h}小时{m:02d}分{s:02d}秒"
                    else:
                        m = total_secs // 60
                        s = total_secs % 60
                        water_text = f"💧 {m:02d}:{s:02d}"

            act_ev = next(
                (e for e in self.events if e.category == CATEGORY_ACTIVITY
                 and e.status == STATUS_ACTIVE), None
            )
            if act_ev:
                delta = act_ev.remind_at - datetime.now()
                total_secs = int(delta.total_seconds())
                if total_secs <= 0:
                    act_text = "🚶 即将提醒"
                else:
                    if total_secs >= 3600:
                        h = total_secs // 3600
                        m = (total_secs % 3600) // 60
                        s = total_secs % 60
                        act_text = f"🚶 {h}小时{m:02d}分{s:02d}秒"
                    else:
                        m = total_secs // 60
                        s = total_secs % 60
                        act_text = f"🚶 {m:02d}:{s:02d}"

            # 一次性传两个参数，避免第二次调用把第一个覆盖成空
            self.root.update_health_status(
                next_water_str=water_text,
                next_activity_str=act_text,
            )
        except Exception:
            pass

    def _tick_health_display(self):
        """每 500ms 刷新健康提醒倒计时显示。"""
        try:
            self._update_health_display()
        finally:
            try:
                self.root.after(500, self._tick_health_display)
            except Exception:
                pass

    # ---------- 生命周期 ----------
    def run(self):
        self.scheduler.start()
        self.tray_icon.start()
        self.hotkey_mgr.start()

        # 启动健康提醒倒计时实时刷新
        self.root.after(500, self._tick_health_display)

        # 设置窗口图标（用 PIL 生成的图标，转成 tk 可用的 PhotoImage）
        try:
            from PIL import ImageTk

            img = tray.TrayIcon.get_icon_image(64)
            self._tk_icon = ImageTk.PhotoImage(img)
            self.root.iconphoto(True, self._tk_icon)
        except Exception:
            pass

        try:
            self.root.mainloop()
        finally:
            self._cleanup()

    def quit(self):
        """退出应用（从托盘菜单或主窗口退出按钮调用）。"""
        try:
            self.root.destroy()
        except Exception:
            pass

    def _cleanup(self):
        try:
            self.scheduler.stop()
        except Exception:
            pass
        try:
            self.tray_icon.stop()
        except Exception:
            pass
        try:
            self.hotkey_mgr.stop()
        except Exception:
            pass
        release_single_instance()


def main():
    if not acquire_single_instance():
        # 已有实例在运行，静默退出
        try:
            import tkinter as tk
            from tkinter import messagebox

            root = tk.Tk()
            root.withdraw()
            messagebox.showinfo("重要事项提醒系统", "程序已经在运行中。")
            root.destroy()
        except Exception:
            pass
        sys.exit(0)

    app = ReminderApp()
    app.run()


if __name__ == "__main__":
    main()
