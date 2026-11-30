"""Tests for the watering prediction."""

from __future__ import annotations

import random
from collections.abc import Callable
from datetime import UTC, datetime, timedelta

import pytest

from custom_components.plant.prediction import predict_dry_time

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


def test_two_values_are_too_few_for_a_slope() -> None:
    """A whole-percent sensor that has stepped once in a day: no slope yet."""
    readings = [(NOW - timedelta(hours=24), 40.0), (NOW - timedelta(hours=3), 39.0)]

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


def test_a_straight_dry_down_is_confident() -> None:
    readings = _hourly(40.0, -0.5, 49, NOW)

    result = predict_dry_time(readings, 15.0, NOW)

    assert result.readings == 49
    assert result.fit_error == pytest.approx(0.0)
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


def test_a_watering_inside_one_hour_still_splits_the_readings() -> None:
    """Averaged first, 22 and 36 in one hour would hide the jump."""
    before = _hourly(34.0, -0.5, 25, NOW - timedelta(hours=25))
    jump = [(NOW - timedelta(hours=24, minutes=30), 36.0)]
    after = _hourly(35.6, -0.4, 25, NOW)

    result = predict_dry_time(before + jump + after, 15.0, NOW)

    assert result.readings == 25
    assert result.dry_time == NOW + timedelta(hours=(26.0 - 15.0) / 0.4)


def _every(
    interval: timedelta, span: timedelta, value_at: Callable[[float], float]
) -> list[tuple[datetime, float]]:
    """Readings every `interval` over the `span` before NOW; value_at(hours ago)."""
    readings = []
    time = NOW - span
    while time <= NOW:
        hours_ago = (NOW - time).total_seconds() / 3600
        readings.append((time, value_at(hours_ago)))
        time += interval
    return readings


def test_a_high_resolution_fast_drier_is_confident() -> None:
    """0.5 %/h, a reading every 5 minutes to a tenth of a percent: dry in 10 h."""
    readings = _every(
        timedelta(minutes=5),
        timedelta(hours=24),
        lambda hours_ago: round(28.0 + 0.5 * hours_ago, 1),
    )

    result = predict_dry_time(readings, 23.0, NOW)

    assert result.confident
    assert abs(result.dry_time - (NOW + timedelta(hours=10))) < timedelta(hours=1)


def test_a_whole_percent_slow_drier_that_reports_on_change_is_confident() -> None:
    """1 %/day, one reading per step: four readings in three days, dry in a day.

    Each reading is ±0.5 % of rounding, about 12 h at this pace, and the
    window allows the 2 points the soil dries in 48 h.
    """
    readings = [
        (NOW - timedelta(hours=72), 40.0),
        (NOW - timedelta(hours=48), 39.0),
        (NOW - timedelta(hours=24), 38.0),
        (NOW, 37.0),
    ]

    result = predict_dry_time(readings, 36.0, NOW)

    assert result.readings == 4
    assert result.confident
    assert result.dry_time == NOW + timedelta(hours=24)
    assert 6 < result.margin_hours < 48


def test_a_sensor_that_reports_every_three_hours_is_confident() -> None:
    """0.4 %/h in whole percent, nine readings in a day: dry in about 12 h."""
    readings = _every(
        timedelta(hours=3),
        timedelta(hours=24),
        lambda hours_ago: float(round(25.0 + 0.4 * hours_ago)),
    )

    result = predict_dry_time(readings, 20.0, NOW)

    assert result.readings == 9
    assert result.confident
    assert abs(result.dry_time - (NOW + timedelta(hours=12))) < timedelta(hours=3)


def test_a_jittery_sensor_with_a_clear_trend_is_confident() -> None:
    """±2 % jitter every 10 minutes on 0.25 %/h over two days: dry in 24 h."""
    jitter = random.Random(581)
    readings = _every(
        timedelta(minutes=10),
        timedelta(hours=48),
        lambda hours_ago: 26.0 + 0.25 * hours_ago + jitter.uniform(-2.0, 2.0),
    )

    result = predict_dry_time(readings, 20.0, NOW)

    assert result.fit_error > 0.3
    assert result.confident
    # Within the 2 points (8 h) the rule allows at this pace
    assert abs(result.dry_time - (NOW + timedelta(hours=24))) < timedelta(hours=8)


def test_an_erratic_sensor_is_not_confident() -> None:
    """Swings of ±3 % around a barely falling level: the dry time is anyone's guess."""
    readings = _every(
        timedelta(hours=1),
        timedelta(hours=48),
        lambda hours_ago: 30.0
        + 0.05 * hours_ago
        + (3.0 if int(hours_ago) % 2 else -3.0),
    )

    result = predict_dry_time(readings, 20.0, NOW)

    assert result is not None
    assert not result.confident


def test_a_noisy_slow_dry_down_is_not_confident() -> None:
    """Two points of noise on a tenth of a point per hour, four days from dry."""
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
    assert not result.confident


def _fill_and_dry(
    fill: list[float], fill_interval: timedelta, dry_interval: timedelta
) -> list[tuple[datetime, float]]:
    """The `fill` readings, then a fall of 0.5 %/h from the last one until NOW."""
    top_time = NOW - timedelta(hours=30)
    readings = [
        (top_time - fill_interval * (len(fill) - 1 - index), value)
        for index, value in enumerate(fill)
    ]
    time = top_time + dry_interval
    while time <= NOW:
        hours = (time - top_time).total_seconds() / 3600
        readings.append((time, fill[-1] - 0.5 * hours))
        time += dry_interval
    return readings


def test_a_slow_fill_forecasts_like_an_instant_one() -> None:
    """The fill is found at 30 % and climbs on to 50 % in half-hour steps."""
    instant = _fill_and_dry([20.0, 50.0], timedelta(minutes=30), timedelta(hours=1))
    # As the sensor reads it: from the detected watering on
    slow = _fill_and_dry(
        [30.0, 35.0, 40.0, 45.0, 50.0], timedelta(minutes=30), timedelta(hours=1)
    )

    expected = predict_dry_time(instant, 15.0, NOW)
    result = predict_dry_time(slow, 15.0, NOW)

    # 50 % falling 0.5 %/h for 30 h is 35 %: 40 h left
    assert expected.dry_time == NOW + timedelta(hours=40)
    assert abs(result.dry_time - expected.dry_time) < timedelta(hours=1)
    assert result.confident


def test_a_sensor_every_three_hours_sees_a_slow_fill() -> None:
    """Two steps under the jump threshold up to 41 %, then 0.5 %/h for 30 h."""
    readings = _fill_and_dry([25.0, 33.0, 41.0], timedelta(hours=3), timedelta(hours=3))

    result = predict_dry_time(readings, 15.0, NOW)

    # 41 % falling 0.5 %/h for 30 h is 26 %: 22 h left
    assert result.readings == 11
    assert result.dry_time == NOW + timedelta(hours=22)
