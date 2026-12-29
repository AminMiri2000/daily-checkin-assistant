"""Sleep arithmetic, kept out of the AI so the result is always exact."""

from datetime import time

_MINUTES_PER_DAY = 24 * 60


def hours_asleep(asleep_at: str, awake_at: str, minutes_awake: int = 0) -> float:
    """Return the hours slept between two 24-hour "HH:MM" times.

    A wake-up time earlier than the bedtime means the night passed midnight.
    Raises ValueError if the times are malformed or leave no sleep.
    """
    start, end = _minute_of_day(asleep_at), _minute_of_day(awake_at)
    asleep = (end - start) % _MINUTES_PER_DAY - minutes_awake
    if minutes_awake < 0 or asleep <= 0:
        raise ValueError("These times do not describe a night of sleep")
    return round(asleep / 60, 2)


def _minute_of_day(clock: str) -> int:
    parsed = time.fromisoformat(clock)
    return parsed.hour * 60 + parsed.minute
