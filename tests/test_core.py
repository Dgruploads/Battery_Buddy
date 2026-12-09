from battery_agent.core import AlertEngine, Reading
from battery_agent.main import step
from battery_agent.messages import FINAL, WARNING, MessagePicker
from battery_agent.notify import NotifyError


class Recorder:
    def __init__(self, fail=0):
        self.sent, self.fail = [], fail

    def send(self, text):
        if self.fail:
            self.fail -= 1
            raise NotifyError("boom")
        self.sent.append(text)


def drive(readings, notifier=None, engine=None):
    engine, notifier, picker = engine or AlertEngine(), notifier or Recorder(), MessagePicker()
    out = []
    for pct, plugged in readings:
        out.append(step(engine, Reading(pct, plugged), picker, notifier))
    return out, notifier, engine


def batt(*pcts):
    return [(p, False) for p in pcts]


def test_no_alert_above_30():
    out, n, _ = drive(batt(100, 80, 31))
    assert n.sent == []


def test_warning_at_30_once_and_final_at_10_once():
    out, n, _ = drive(batt(35, 30, 29, 28, 15, 10, 9, 8))
    assert len(n.sent) == 2
    assert out[1] and out[5]                       # 30% and 10% readings alert
    assert any(m.format(pct=30) == n.sent[0] for m in WARNING)
    assert any(m.format(pct=10) == n.sent[1] for m in FINAL)


def test_never_alerts_while_charging():
    _, n, _ = drive([(50, True), (25, True), (8, True)])
    assert n.sent == []


def test_jump_past_30_straight_to_10_sends_only_final():
    _, n, _ = drive(batt(45, 9, 8, 7))
    assert len(n.sent) == 1 and any(m.format(pct=9) == n.sent[0] for m in FINAL)


def test_start_below_threshold_on_battery_alerts_once():
    _, n, _ = drive(batt(25, 24, 23))
    assert len(n.sent) == 1 and any(m.format(pct=25) == n.sent[0] for m in WARNING)


def test_plugging_in_rearms_both_levels():
    _, n, _ = drive(batt(30, 10) + [(10, True), (60, True)] + batt(30, 10))
    assert len(n.sent) == 4


def test_small_wobble_does_not_repeat_but_real_recovery_does():
    _, n, _ = drive(batt(30, 31, 29, 30))              # wobble within hysteresis
    assert len(n.sent) == 1
    _, n, _ = drive(batt(30, 36, 30))                  # rose more than 5 points then fell again
    assert len(n.sent) == 2


def test_failed_send_is_retried_and_not_marked_sent():
    rec = Recorder(fail=2)
    out, n, engine = drive(batt(30, 29, 28, 27), notifier=rec)
    assert out[:2] == [None, None] and out[2] is not None   # fails twice, then succeeds
    assert len(n.sent) == 1


def test_custom_thresholds():
    _, n, _ = drive(batt(41, 40, 21, 20), engine=AlertEngine(warn_at=40, final_at=20))
    assert len(n.sent) == 2


def test_picker_does_not_repeat_back_to_back_and_formats_percent():
    p = MessagePicker()
    msgs = [p.pick("warning", 30.4) for _ in range(40)]
    assert all("30" in m and "{pct}" not in m for m in msgs)
    assert all(a != b for a, b in zip(msgs, msgs[1:]))
    assert len(WARNING) >= 8 and len(FINAL) >= 8


def test_monitor_loop_end_to_end_survives_read_errors_and_stops():
    from battery_agent.config import Config
    from battery_agent.main import monitor

    readings = iter([Reading(50, False), RuntimeError("driver hiccup"), Reading(30, False),
                     Reading(10, False), Reading(10, False)])

    def read():
        r = next(readings)
        if isinstance(r, Exception):
            raise r
        return r

    calls = {"n": 0}

    def should_stop():
        calls["n"] += 1
        return calls["n"] > 5          # the first read() is the startup probe, the next 5 are polls

    rec = Recorder()
    assert monitor(Config("t", "c", 30, 10, 5), rec, read=read, sleep=lambda s: None, should_stop=should_stop) == 0
    assert len(rec.sent) == 2


def test_monitor_exits_cleanly_when_no_battery():
    from battery_agent.config import Config
    from battery_agent.main import monitor

    slept = []
    assert monitor(Config("t", "c"), Recorder(), read=lambda: None, sleep=slept.append) == 0
    assert len(slept) == 6
