"""Battery reading and the alert decision logic (no network, no sleeping: easy to test)."""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Reading:
    percent: float
    plugged: bool


def read_battery():
    """Return the current Reading, or None if this machine has no battery."""
    import psutil

    b = psutil.sensors_battery()
    if b is None:
        return None
    # power_plugged can be None (unknown); only treat an explicit True as plugged in.
    return Reading(percent=float(b.percent), plugged=b.power_plugged is True)


@dataclass
class AlertEngine:
    """Decides when to alert.

    - Alerts only while running on battery.
    - Each level fires once per discharge. It re-arms when the charger is
      plugged in, or if the percentage rises more than `hysteresis` above it.
    - If the charge jumps past a level (e.g. after sleep), only the most
      severe pending level is sent, and the milder ones are marked as handled.
    - A level counts as sent only after mark_sent(), so a failed send is retried.
    """

    warn_at: int = 30
    final_at: int = 10
    hysteresis: int = 5
    sent: set = field(default_factory=set)

    @property
    def levels(self):
        return (self.final_at, self.warn_at)  # most severe first

    def kind(self, level):
        return "final" if level == self.final_at else "warning"

    def check(self, reading: Reading):
        """Return the level to alert about now, or None."""
        if reading.plugged:
            self.sent.clear()
            return None
        for lvl in list(self.sent):
            if reading.percent > lvl + self.hysteresis:
                self.sent.discard(lvl)
        for lvl in self.levels:
            if reading.percent <= lvl and lvl not in self.sent:
                return lvl
        return None

    def mark_sent(self, reading: Reading):
        for lvl in self.levels:
            if reading.percent <= lvl:
                self.sent.add(lvl)
