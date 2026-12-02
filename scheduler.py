"""重要事项提醒系统 - 后台调度线程（轮询触发 + 贪睡）"""
from __future__ import annotations

import threading
from datetime import datetime, timedelta
from typing import Callable, List

from models import ReminderEvent, STATUS_ACTIVE, STATUS_DONE, next_occurrence


class Scheduler:
    """每 1 秒轮询一次事件列表，到点触发提醒回调。

    events_provider: 返回当前事件列表的函数（由 UI 层持有并维护）
    on_trigger: 触发提醒时的回调，参数为 event
    on_changed: 事件变更时的回调（持久化 & 刷新 UI）
    snooze_minutes_provider: 返回当前贪睡分钟数的函数
    """

    def __init__(
        self,
        events_provider: Callable[[], List[ReminderEvent]],
        on_trigger: Callable[[ReminderEvent], None],
        on_changed: Callable[[], None],
        snooze_minutes_provider: Callable[[], int],
    ):
        self._events_provider = events_provider
        self._on_trigger = on_trigger
        self._on_changed = on_changed
        self._snooze_minutes_provider = snooze_minutes_provider

        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None
        self._lock = threading.Lock()
        # event_id -> 贪睡触发时间（datetime）
        self._snooze_map: dict[str, datetime] = {}

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._run, daemon=True, name="scheduler")
        self._thread.start()

    def stop(self) -> None:
        self._stop_event.set()
        if self._thread:
            self._thread.join(timeout=2)

    def request_snooze(self, event_id: str) -> None:
        """设置贪睡，到点后再弹一次提醒。贪睡只追加一次。"""
        snooze_minutes = max(1, int(self._snooze_minutes_provider()))
        target = datetime.now() + timedelta(minutes=snooze_minutes)
        with self._lock:
            self._snooze_map[event_id] = target

    def _run(self) -> None:
        while not self._stop_event.is_set():
            try:
                self._tick()
            except Exception:
                # 单轮异常不终止线程
                pass
            # 每 1 秒检查一次，退出信号最多延迟 1 秒响应
            self._stop_event.wait(timeout=1.0)

    def _tick(self) -> None:
        now = datetime.now()
        events = self._events_provider()
        changed = False

        for event in events:
            if event.status != STATUS_ACTIVE:
                continue

            # 正常触发：到达 trigger_at
            if now >= event.trigger_at:
                self._on_trigger(event)
                self._advance_event(event, now)
                changed = True
                continue

            # 贪睡触发
            with self._lock:
                snooze_time = self._snooze_map.get(event.id)
            if snooze_time and now >= snooze_time:
                self._on_trigger(event)
                with self._lock:
                    self._snooze_map.pop(event.id, None)

        if changed:
            self._on_changed()

    def _advance_event(self, event: ReminderEvent, now: datetime) -> None:
        """触发后推进事件状态/时间，避免同一时刻反复触发。"""
        nxt = event.next_time()
        if nxt is None:
            # 一次性：标记为已提醒
            event.status = STATUS_DONE
            return

        # 重复日程：持续推进到未来最近的一次
        # 如果软件关闭了很久，中间已过的周期全部跳过
        current = nxt
        safety = 10000
        while (current - timedelta(minutes=event.advance_minutes)) <= now and safety > 0:
            nxt2 = event.next_time(current)
            if nxt2 is None:
                break
            current = nxt2
            safety -= 1
        event.remind_at = current
