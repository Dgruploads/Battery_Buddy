"""Load config.ini from next to the program (or %APPDATA%\\BatteryBuddy, or --config)."""
from __future__ import annotations

import configparser
import os
import sys
from dataclasses import dataclass

APP_DIR_NAME = "BatteryBuddy"


class ConfigError(Exception):
    pass


@dataclass
class Config:
    token: str
    chat_id: str
    warn_at: int = 30
    final_at: int = 10
    poll_seconds: int = 30


def program_dir():
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def data_dir():
    base = os.environ.get("LOCALAPPDATA") or os.path.join(os.path.expanduser("~"), ".local", "share")
    path = os.path.join(base, APP_DIR_NAME)
    os.makedirs(path, exist_ok=True)
    return path


def candidate_paths(explicit=None):
    if explicit:
        return [explicit]
    paths = [os.path.join(program_dir(), "config.ini")]
    if os.environ.get("APPDATA"):
        paths.append(os.path.join(os.environ["APPDATA"], APP_DIR_NAME, "config.ini"))
    return paths


def load(explicit=None, need_telegram=True) -> Config:
    path = next((p for p in candidate_paths(explicit) if os.path.isfile(p)), None)
    cp = configparser.ConfigParser()
    if path:
        cp.read(path, encoding="utf-8-sig")  # tolerate the BOM PowerShell 5.1 adds
    elif need_telegram:
        raise ConfigError("config.ini not found. Looked in: " + ", ".join(candidate_paths(explicit)))
    try:
        token = cp.get("telegram", "bot_token", fallback="").strip()
        chat_id = cp.get("telegram", "chat_id", fallback="").strip()
        cfg = Config(token=token, chat_id=chat_id,
                     warn_at=cp.getint("agent", "warn_percent", fallback=30),
                     final_at=cp.getint("agent", "final_percent", fallback=10),
                     poll_seconds=cp.getint("agent", "poll_seconds", fallback=30))
    except ValueError as e:
        raise ConfigError(f"invalid number in config.ini: {e}")
    if need_telegram and (not cfg.token or not cfg.chat_id):
        raise ConfigError("config.ini needs bot_token and chat_id under [telegram]")
    if not (0 < cfg.final_at < cfg.warn_at <= 100):
        raise ConfigError("need 0 < final_percent < warn_percent <= 100")
    if cfg.poll_seconds < 5:
        raise ConfigError("poll_seconds must be at least 5")
    return cfg
