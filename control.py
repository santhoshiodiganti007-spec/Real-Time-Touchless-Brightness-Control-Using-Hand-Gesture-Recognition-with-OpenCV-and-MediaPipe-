"""Hardware-independent gesture mapping and write throttling."""
from dataclasses import dataclass
from math import hypot


def gesture_ratio(points, width, height):
    def distance(a, b):
        return hypot((points[a].x - points[b].x) * width,
                     (points[a].y - points[b].y) * height)
    palm = distance(0, 9)
    if palm < 10:
        return None
    return distance(4, 8) / palm


@dataclass
class Controller:
    minimum: int = 10
    maximum: int = 100
    closed: float = 0.15
    opened: float = 1.5
    value: float | None = None
    last_time: float = float('-inf')
    last_sent: int | None = None

    def reset(self):
        self.value = None

    def update(self, ratio):
        fraction = max(0.0, min(1.0, (ratio - self.closed) / (self.opened - self.closed)))
        target = self.minimum + fraction * (self.maximum - self.minimum)
        self.value = target if self.value is None else self.value + 0.22 * (target - self.value)
        return round(self.value)

    def due(self, value, now):
        return now - self.last_time >= 0.15 and (
            self.last_sent is None or abs(value - self.last_sent) >= 2)

    def mark_sent(self, value, now):
        self.last_sent, self.last_time = value, now
