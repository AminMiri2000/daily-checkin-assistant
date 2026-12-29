import pytest

from app.domain.sleep import hours_asleep


@pytest.mark.parametrize(
    ("asleep_at", "awake_at", "minutes_awake", "expected"),
    [
        ("23:00", "06:30", 0, 7.5),  # sample patient T3
        ("22:00", "06:00", 60, 7.0),  # T7
        ("01:15", "08:00", 0, 6.75),
        ("23:00", "06:20", 0, 7.33),
    ],
)
def test_hours_asleep(asleep_at: str, awake_at: str, minutes_awake: int, expected: float) -> None:
    assert hours_asleep(asleep_at, awake_at, minutes_awake) == expected


@pytest.mark.parametrize(
    ("asleep_at", "awake_at", "minutes_awake"),
    [
        ("22:00", "22:00", 0),
        ("22:00", "23:00", 60),
        ("22:00", "06:00", -5),
        ("25:00", "06:00", 0),
        ("late", "06:00", 0),
    ],
)
def test_rejects_impossible_nights(asleep_at: str, awake_at: str, minutes_awake: int) -> None:
    with pytest.raises(ValueError):
        hours_asleep(asleep_at, awake_at, minutes_awake)
