"""Tests for the watering prediction."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from custom_components.plant.prediction import Prediction, predict_dry_time

NOW = datetime(2026, 11, 23, 12, 0, tzinfo=UTC)


def _hourly(
    start_value: float, step: float, count: int, last_time: datetime
) -> list[tuple[datetime, float]]:
    """`count` hourly readings ending at `last_time`, changing by `step` per hour."""
    return [
        (last_time - timedelta(hours=count - 1 - index), start_value + step * index)
        for index in range(count)
    ]


def test_steady_drydown() -> None:
    readings = _hourly(40.0, -0.5, 49, NOW)

    assert predict_dry_time(readings, 15.0, NOW).dry_time == NOW + timedelta(hours=2)


def test_watering_inside_window_uses_only_later_readings() -> None:
    before = _hourly(30.0, -0.5, 25, NOW - timedelta(hours=25))
    after = _hourly(45.0, -0.4, 25, NOW)

    result = predict_dry_time(before + after, 15.0, NOW)

    # The fit runs over the 24 readings after the jump: 44.6 down to 35.4
    assert result.dry_time == NOW + timedelta(hours=(35.4 - 15.0) / 0.4)
    assert result.readings == 24


def test_readings_older_than_the_window_are_ignored() -> None:
    old = _hourly(80.0, 0.0, 10, NOW - timedelta(hours=200))
    recent = _hourly(40.0, -0.5, 49, NOW)

    assert predict_dry_time(old + recent, 15.0, NOW).dry_time == NOW + timedelta(
        hours=2
    )


@pytest.mark.parametrize("step", [0.0, 0.3])
def test_rising_or_flat_returns_none(step: float) -> None:
    readings = _hourly(30.0, step, 30, NOW)

    assert predict_dry_time(readings, 15.0, NOW) is None


def test_too_few_readings_returns_none() -> None:
    readings = [
        (NOW - timedelta(hours=4 * (4 - index)), 40.0 - 2 * index) for index in range(5)
    ]

    assert predict_dry_time(readings, 15.0, NOW) is None


def test_too_short_span_returns_none() -> None:
    readings = [
        (NOW - timedelta(minutes=40 * (9 - index)), 40.0 - index) for index in range(10)
    ]

    assert predict_dry_time(readings, 15.0, NOW) is None


def test_already_below_minimum_returns_now() -> None:
    readings = _hourly(20.0, -0.5, 30, NOW)

    assert predict_dry_time(readings, 15.0, NOW).dry_time == NOW


def test_drying_continues_from_an_old_last_reading() -> None:
    """Two hours left at a reading taken one hour ago: dry in one hour."""
    readings = _hourly(40.0, -0.5, 49, NOW - timedelta(hours=1))

    assert predict_dry_time(readings, 15.0, NOW).dry_time == NOW + timedelta(hours=1)


def test_dry_time_already_past_is_now() -> None:
    """Two hours left at a reading taken six hours ago: dry already."""
    readings = _hourly(40.0, -0.5, 49, NOW - timedelta(hours=6))

    assert predict_dry_time(readings, 15.0, NOW).dry_time == NOW


def test_a_straight_dry_down_is_fully_confident() -> None:
    readings = _hourly(40.0, -0.5, 49, NOW)

    result = predict_dry_time(readings, 15.0, NOW)

    assert result == Prediction(
        dry_time=NOW + timedelta(hours=2),
        since=NOW - timedelta(hours=48),
        readings=49,
        fit_error=0.0,
        confidence=1.0,
    )
    assert result.confident


def test_flicker_within_an_hour_is_averaged_out() -> None:
    """Each hour reads the line value and +1 and -1 around it: the means are the line."""
    readings = []
    for hour, value in _hourly(40.0, -0.5, 49, NOW):
        readings.append((hour, value))
        readings.append((hour + timedelta(minutes=20), value + 1.0))
        readings.append((hour + timedelta(minutes=40), value - 1.0))

    result = predict_dry_time(readings, 15.0, NOW)

    assert result.readings == 49
    assert result.fit_error == pytest.approx(0.0)
    assert result.confidence == pytest.approx(1.0)


def test_a_watering_inside_one_hour_still_splits_the_readings() -> None:
    """Averaged first, 22 and 36 in one hour would hide the jump."""
    before = _hourly(34.0, -0.5, 25, NOW - timedelta(hours=25))
    jump = [(NOW - timedelta(hours=24, minutes=30), 36.0)]
    after = _hourly(35.6, -0.4, 25, NOW)

    result = predict_dry_time(before + jump + after, 15.0, NOW)

    assert result.readings == 25
    assert result.dry_time == NOW + timedelta(hours=(26.0 - 15.0) / 0.4)


def test_a_noisy_slow_dry_down_is_not_confident() -> None:
    """Two points of noise on a tenth of a point per hour: the line explains little."""
    readings = [
        (
            NOW - timedelta(hours=48 - index),
            30.0 - 0.1 * index + (2.0 if index % 2 else -2.0),
        )
        for index in range(49)
    ]

    result = predict_dry_time(readings, 15.0, NOW)

    assert result is not None
    assert result.fit_error == pytest.approx(2.0, abs=0.05)
    assert result.confidence < 0.8
    assert not result.confident
