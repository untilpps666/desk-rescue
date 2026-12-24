"""重要事项提醒系统 - 数据持久化（JSON），存储在 %APPDATA%\\重要事项提醒系统"""
from __future__ import annotations

import json
import os
from typing import List

from models import ReminderEvent


APP_DIR_NAME = "重要事项提醒系统"
EVENTS_FILE = "events.json"
SETTINGS_FILE = "settings.json"


def data_dir() -> str:
    base = os.environ.get("APPDATA") or os.path.expanduser("~")
    path = os.path.join(base, APP_DIR_NAME)
    os.makedirs(path, exist_ok=True)
    return path


def events_path() -> str:
    return os.path.join(data_dir(), EVENTS_FILE)


def settings_path() -> str:
    return os.path.join(data_dir(), SETTINGS_FILE)


def load_events() -> List[ReminderEvent]:
    path = events_path()
    if not os.path.exists(path):
        return []
    try:
        with open(path, "r", encoding="utf-8") as f:
            raw = json.load(f)
        if not isinstance(raw, list):
            return []
        events = []
        for item in raw:
            try:
                events.append(ReminderEvent.from_dict(item))
            except Exception:
                continue
        return events
    except Exception:
        return []


def save_events(events: List[ReminderEvent]) -> None:
    path = events_path()
    data = [e.to_dict() for e in events]
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


DEFAULT_SETTINGS = {
    "default_advance_minutes": 20,
    "snooze_minutes": 5,
    "sound_on": True,
    "autostart": False,
    # 退出密码：留空表示退出时只弹确认框（可在「设置」里修改）
    "exit_password": "",
    # 喝水提醒
    "water_reminder_enabled": False,
    "water_interval_minutes": 45,
    "water_start_hour": 9,
    "water_end_hour": 18,
    # 活动提醒
    "activity_reminder_enabled": False,
    "activity_interval_minutes": 90,
    "activity_start_hour": 9,
    "activity_end_hour": 18,
}


def load_settings() -> dict:
    path = settings_path()
    settings = dict(DEFAULT_SETTINGS)
    if not os.path.exists(path):
        return settings
    try:
        with open(path, "r", encoding="utf-8") as f:
            raw = json.load(f)
        if isinstance(raw, dict):
            settings.update(raw)
        return settings
    except Exception:
        return settings


def save_settings(settings: dict) -> None:
    path = settings_path()
    with open(path, "w", encoding="utf-8") as f:
        json.dump(settings, f, ensure_ascii=False, indent=2)
