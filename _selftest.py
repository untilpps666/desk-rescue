"""快速自测：models / storage / scheduler 核心逻辑（不启动 GUI）。
运行：python _selftest.py
"""
import os
import sys
import tempfile
from datetime import datetime, timedelta

# 临时把 APPDATA 指向临时目录来测 storage
tmpdir = tempfile.mkdtemp(prefix="reminder_test_")
os.environ["APPDATA"] = tmpdir
print(f"测试数据目录：{tmpdir}")

from models import (  # noqa: E402
    REPEAT_DAILY,
    REPEAT_MONTHLY,
    REPEAT_NONE,
    REPEAT_WEEKLY,
    STATUS_ACTIVE,
    STATUS_DONE,
    ReminderEvent,
    next_occurrence,
)
from scheduler import Scheduler  # noqa: E402
import storage  # noqa: E402


def test_models():
    print("\n=== test_models ===")
    # 基础字段
    dt = datetime(2026, 9, 11, 14, 30)
    ev = ReminderEvent(title="测试会议", remind_at=dt, advance_minutes=20)
    assert ev.trigger_at == dt - timedelta(minutes=20), "trigger_at 计算错误"
    assert ev.status == STATUS_ACTIVE
    assert ev.repeat == REPEAT_NONE

    # 序列化往返
    d = ev.to_dict()
    ev2 = ReminderEvent.from_dict(d)
    assert ev2.id == ev.id
    assert ev2.title == ev.title
    assert ev2.remind_at == ev.remind_at
    assert ev2.advance_minutes == ev.advance_minutes
    print("  序列化往返 OK")

    # 重复计算
    nxt = next_occurrence(dt, REPEAT_DAILY)
    assert nxt == datetime(2026, 9, 12, 14, 30), f"daily 错误: {nxt}"
    nxt = next_occurrence(dt, REPEAT_WEEKLY)
    assert nxt == datetime(2026, 9, 18, 14, 30), f"weekly 错误: {nxt}"
    nxt = next_occurrence(dt, REPEAT_MONTHLY)
    assert nxt == datetime(2026, 10, 11, 14, 30), f"monthly 错误: {nxt}"

    # 月末溢出
    dt_end = datetime(2026, 1, 31, 10, 0)
    nxt = next_occurrence(dt_end, REPEAT_MONTHLY)
    assert nxt.day == 28 and nxt.month == 2, f"月末溢出错误: {nxt}"
    print("  重复计算 OK（daily/weekly/monthly + 月末溢出）")


def test_storage():
    print("\n=== test_storage ===")
    ev = ReminderEvent(title="存盘测试", remind_at=datetime(2026, 12, 1, 9, 0))
    storage.save_events([ev])
    loaded = storage.load_events()
    assert len(loaded) == 1
    assert loaded[0].title == "存盘测试"
    assert loaded[0].remind_at == datetime(2026, 12, 1, 9, 0)
    print("  事件持久化 OK")

    s = storage.load_settings()
    assert s["default_advance_minutes"] == 20
    assert s["snooze_minutes"] == 5
    assert s["exit_password"] == ""  # 默认无退出密码，只弹确认框
    s["default_advance_minutes"] = 30
    storage.save_settings(s)
    s2 = storage.load_settings()
    assert s2["default_advance_minutes"] == 30
    print("  设置持久化 OK")


def test_scheduler():
    print("\n=== test_scheduler ===")
    now = datetime.now()

    # 事件 A：1 分钟后触发（一次性）
    ev_a = ReminderEvent(
        title="事件A-一次性",
        remind_at=now + timedelta(minutes=3),
        advance_minutes=2,  # 触发时间 = now + 1 分钟
        repeat=REPEAT_NONE,
    )
    # 事件 B：已经过了（daily），应推进到未来
    ev_b = ReminderEvent(
        title="事件B-每日",
        remind_at=now - timedelta(minutes=30),
        advance_minutes=5,
        repeat=REPEAT_DAILY,
    )
    events = [ev_a, ev_b]
    triggered = []

    sched = Scheduler(
        events_provider=lambda: events,
        on_trigger=lambda e: triggered.append(e.id),
        on_changed=lambda: None,
        snooze_minutes_provider=lambda: 5,
    )

    # 手动 tick 测试推进逻辑（不启动线程）
    # 先推进 B 到明天（当前已过）
    sched._advance_event(ev_b, now)
    assert ev_b.remind_at > now, f"B 未推进：{ev_b.remind_at}"
    assert ev_b.status == STATUS_ACTIVE
    print(f"  daily 事件已过 -> 推进至：{ev_b.remind_at}")

    # 推进 A（一次性）
    sched._advance_event(ev_a, now + timedelta(minutes=2))
    assert ev_a.status == STATUS_DONE, "一次性事件未标记 done"
    print("  一次性事件触发后 -> done")

    # 贪睡测试
    sched.request_snooze(ev_b.id)
    with sched._lock:
        snooze_time = sched._snooze_map.get(ev_b.id)
    assert snooze_time is not None
    assert snooze_time > now
    print(f"  贪睡设置 OK，触发时间：{snooze_time}")

    print("  调度器核心逻辑 OK")


def main():
    test_models()
    test_storage()
    test_scheduler()
    print("\n✅ 全部自测通过！")


if __name__ == "__main__":
    main()
