"""重要事项提醒系统 - 数据模型与重复规则"""
from __future__ import annotations

import calendar
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import List, Optional


REPEAT_NONE = "none"
REPEAT_DAILY = "daily"
REPEAT_WEEKLY = "weekly"
REPEAT_MONTHLY = "monthly"
REPEAT_INTERVAL = "interval"

REPEAT_CHOICES = [REPEAT_NONE, REPEAT_DAILY, REPEAT_WEEKLY, REPEAT_MONTHLY, REPEAT_INTERVAL]
REPEAT_LABELS = {
    REPEAT_NONE: "一次性",
    REPEAT_DAILY: "每天",
    REPEAT_WEEKLY: "每周",
    REPEAT_MONTHLY: "每月",
    REPEAT_INTERVAL: "间隔",
}

STATUS_ACTIVE = "active"
STATUS_DONE = "done"
STATUS_LABELS = {
    STATUS_ACTIVE: "待提醒",
    STATUS_DONE: "已提醒",
}

# 事项分类：normal 用户手动添加；water 喝水提醒；activity 活动提醒
CATEGORY_NORMAL = "normal"
CATEGORY_WATER = "water"
CATEGORY_ACTIVITY = "activity"
CATEGORY_LABELS = {
    CATEGORY_NORMAL: "普通",
    CATEGORY_WATER: "喝水提醒",
    CATEGORY_ACTIVITY: "活动提醒",
}


@dataclass
class ReminderEvent:
    title: str
    remind_at: datetime
    id: str = field(default_factory=lambda: uuid.uuid4().hex)
    description: str = ""
    advance_minutes: int = 20
    repeat: str = REPEAT_NONE
    status: str = STATUS_ACTIVE
    category: str = CATEGORY_NORMAL
    interval_minutes: int = 60  # 仅 repeat=interval 时生效

    @property
    def trigger_at(self) -> datetime:
        """实际触发提醒的时间 = 目标时间 - 提前分钟"""
        return self.remind_at - timedelta(minutes=self.advance_minutes)

    @property
    def repeat_label(self) -> str:
        return REPEAT_LABELS.get(self.repeat, self.repeat)

    @property
    def status_label(self) -> str:
        return STATUS_LABELS.get(self.status, self.status)

    @property
    def category_label(self) -> str:
        return CATEGORY_LABELS.get(self.category, self.category)

    def next_time(self, from_dt: Optional[datetime] = None) -> Optional[datetime]:
        """计算从 from_dt 开始的下一次目标时间。None 表示不重复。"""
        base = from_dt if from_dt is not None else self.remind_at
        return next_occurrence(base, self.repeat, self.interval_minutes)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "remind_at": self.remind_at.isoformat(),
            "advance_minutes": self.advance_minutes,
            "repeat": self.repeat,
            "status": self.status,
            "category": self.category,
            "interval_minutes": self.interval_minutes,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "ReminderEvent":
        return cls(
            id=d.get("id", uuid.uuid4().hex),
            title=d.get("title", ""),
            description=d.get("description", ""),
            remind_at=datetime.fromisoformat(d["remind_at"]),
            advance_minutes=int(d.get("advance_minutes", 20)),
            repeat=d.get("repeat", REPEAT_NONE),
            status=d.get("status", STATUS_ACTIVE),
            category=d.get("category", CATEGORY_NORMAL),
            interval_minutes=int(d.get("interval_minutes", 60)),
        )


def next_occurrence(dt: datetime, repeat: str, interval_minutes: int = 60) -> Optional[datetime]:
    """根据重复类型计算下一次的目标时间点。返回 None 表示不重复。"""
    if repeat == REPEAT_NONE:
        return None
    if repeat == REPEAT_INTERVAL:
        if interval_minutes <= 0:
            return None
        return dt + timedelta(minutes=interval_minutes)
    if repeat == REPEAT_DAILY:
        return dt + timedelta(days=1)
    if repeat == REPEAT_WEEKLY:
        return dt + timedelta(weeks=1)
    if repeat == REPEAT_MONTHLY:
        # 处理月末溢出：若下月没有该日，则落到月末最后一天
        year = dt.year
        month = dt.month + 1
        if month > 12:
            month = 1
            year += 1
        last_day = calendar.monthrange(year, month)[1]
        day = min(dt.day, last_day)
        try:
            return dt.replace(year=year, month=month, day=day)
        except ValueError:
            return dt.replace(year=year, month=month, day=last_day)
    return None


def find_by_id(events: List[ReminderEvent], event_id: str) -> Optional[ReminderEvent]:
    for e in events:
        if e.id == event_id:
            return e
    return None
