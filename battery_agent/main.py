"""Entry point: monitor the battery and send Telegram alerts."""
from __future__ import annotations

import argparse
import logging
import logging.handlers
import os
import socket
import sys
import time

from . import __version__
from .config import ConfigError, data_dir, load
from .core import AlertEngine, Reading, read_battery
from .messages import MessagePicker
from .notify import DryRunNotifier, NotifyError, TelegramNotifier

log = logging.getLogger("battery_agent")


def setup_logging(verbose=False):
    log.setLevel(logging.DEBUG if verbose else logging.INFO)
    fmt = logging.Formatter("%(asctime)s %(levelname)s %(message)s")
    try:
        fh = logging.handlers.RotatingFileHandler(os.path.join(data_dir(), "agent.log"), maxBytes=500_000,
                                                  backupCount=2, encoding="utf-8")
        fh.setFormatter(fmt)
        log.addHandler(fh)
    except OSError:
        pass
    if sys.stdout is not None:  # a windowed (.exe, no console) build has no stdout
        sh = logging.StreamHandler(sys.stdout)
        sh.setFormatter(fmt)
        log.addHandler(sh)


def acquire_single_instance():
    """Return a handle to keep alive, or None if another copy is already running (Windows only)."""
    if os.name != "nt":
        return object()
    import ctypes

    handle = ctypes.windll.kernel32.CreateMutexW(None, False, "Local\\BatteryBuddySingleInstance")
    if ctypes.windll.kernel32.GetLastError() == 183:  # ERROR_ALREADY_EXISTS
        return None
    return handle


def step(engine, reading, picker, notifier, host=""):
    """Process one reading. Returns the text sent, or None."""
    level = engine.check(reading)
    if level is None:
        return None
    text = picker.pick(engine.kind(level), reading.percent)
    if host:
        text = f"[{host}] {text}"
    try:
        notifier.send(text)
    except NotifyError as e:
        log.error("could not send alert at %.0f%%: %s (will retry)", reading.percent, e)
        return None
    engine.mark_sent(reading)
    log.info("sent %s alert at %.0f%%", engine.kind(level), reading.percent)
    return text


def monitor(cfg, notifier, read=read_battery, sleep=time.sleep, should_stop=lambda: False):
    engine = AlertEngine(cfg.warn_at, cfg.final_at)
    picker, host = MessagePicker(), socket.gethostname()
    log.info("started: warn at %d%%, final at %d%%, every %ds", cfg.warn_at, cfg.final_at, cfg.poll_seconds)
    for _ in range(6):  # a battery can be briefly unavailable right after login
        if read() is not None:
            break
        sleep(10)
    else:
        log.warning("no battery found on this machine; nothing to monitor, exiting")
        return 0
    while not should_stop():
        try:
            reading = read()
            if reading is not None:
                log.debug("battery %.0f%% plugged=%s", reading.percent, reading.plugged)
                step(engine, reading, picker, notifier, host)
        except Exception:  # keep the agent alive whatever happens
            log.exception("unexpected error while checking the battery")
        sleep(cfg.poll_seconds)
    return 0


def simulate(spec, cfg, notifier):
    """Replay readings like '60,45,31,29,12,9' (add 'p' after a number for plugged in, e.g. '9p')."""
    engine, picker = AlertEngine(cfg.warn_at, cfg.final_at), MessagePicker()
    for item in spec.split(","):
        item = item.strip()
        plugged = item.endswith("p")
        reading = Reading(float(item.rstrip("p")), plugged)
        sent = step(engine, reading, picker, notifier, socket.gethostname())
        print(f"{item:>5} -> {'alert' if sent else '-'}")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(prog="BatteryBuddy", description="Cheeky low-battery alerts to your phone")
    ap.add_argument("--config", help="path to config.ini")
    ap.add_argument("--test", action="store_true", help="send one test message and exit")
    ap.add_argument("--status", action="store_true", help="print the current battery reading and exit")
    ap.add_argument("--simulate", metavar="LIST", help="replay readings, e.g. 60,31,29,9 (implies --dry-run)")
    ap.add_argument("--dry-run", action="store_true", help="print messages instead of sending them")
    ap.add_argument("-v", "--verbose", action="store_true")
    ap.add_argument("--version", action="version", version=__version__)
    a = ap.parse_args(argv)
    setup_logging(a.verbose)
    try:
        offline = a.dry_run or bool(a.simulate)
        cfg = load(a.config, need_telegram=not (offline or a.status))
    except ConfigError as e:
        log.error("%s", e)
        return 1
    if a.status:
        r = read_battery()
        print("no battery found" if r is None else f"{r.percent:.0f}% ({'plugged in' if r.plugged else 'on battery'})")
        return 0
    notifier = DryRunNotifier() if offline else TelegramNotifier(cfg.token, cfg.chat_id)
    if a.simulate:
        return simulate(a.simulate, cfg, notifier)
    if a.test:
        try:
            notifier.send(f"[{socket.gethostname()}] Battery Buddy is alive and ready to nag you. Test successful.")
        except NotifyError as e:
            log.error("test failed: %s", e)
            return 1
        log.info("test message sent")
        return 0
    lock = acquire_single_instance()
    if lock is None:
        log.info("another copy is already running; exiting")
        return 0
    return monitor(cfg, notifier)
