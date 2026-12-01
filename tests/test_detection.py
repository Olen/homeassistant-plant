"""Tests for spotting care as a rise in a sensor's readings."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from custom_components.plant.const import MOISTURE_INCREASE_THRESHOLD
from custom_components.plant.detection import RiseDetector

START = datetime(2026, 11, 1, 8, 0, tzinfo=UTC)


def _waterings(readings: list[tuple[timedelta, float]]) -> list[float]:
    """The readings reported as watered, starting over after each as the plant does."""
    detector = RiseDetector(MOISTURE_INCREASE_THRESHOLD)
    watered_at = []
    for offset, value in readings:
        when = START + offset
        if detector.rise_from(when, value) is not None:
            detector.cared(when, value)
            watered_at.append(value)
    return watered_at


def _every(
    interval: timedelta, values: list[float], start: timedelta = timedelta(0)
) -> list[tuple[timedelta, float]]:
    return [(start + interval * index, value) for index, value in enumerate(values)]


@pytest.mark.parametrize(
    "interval", [timedelta(minutes=5), timedelta(minutes=30), timedelta(hours=1)]
)
def test_a_slow_fill_over_three_hours_counts_once(interval: timedelta) -> None:
    """A wick lifts moist soil from 30 to 45 in three hours, whole percent only."""
    steps = int(timedelta(hours=3) / interval)
    fill = [30 + round(15 * step / steps) for step in range(steps + 1)]

    assert len(_waterings(_every(interval, [30, 30, *fill, 45, 45]))) == 1


def test_a_jump_between_sparse_readings_counts_once() -> None:
    """A sensor that reports every three hours sees one big step."""
    readings = _every(timedelta(hours=3), [31, 30, 52, 51, 50])

    assert _waterings(readings) == [52]


def test_two_pours_count_once() -> None:
    readings = _every(timedelta(minutes=10), [30, 42, 55, 54])

    assert _waterings(readings) == [42]


def test_a_pour_that_settles_before_the_second_counts_once() -> None:
    """Water drains away from the probe between the pours."""
    readings = _every(timedelta(minutes=10), [30, 42, 39, 55])

    assert _waterings(readings) == [42]


@pytest.mark.parametrize("interval", [timedelta(minutes=5), timedelta(hours=3)])
def test_the_next_watering_after_drying_counts_again(interval: timedelta) -> None:
    """Watered, dried from 45 to 28 over three days, watered again."""
    first = _every(interval, [30, 45])
    days = timedelta(days=3)
    steps = int(days / interval)
    drying = [45 - round(17 * step / steps) for step in range(1, steps + 1)]
    after_first = first[-1][0] + interval
    second = _every(interval, [*drying, 46], start=after_first)

    assert _waterings(first + second) == [45, 46]


def test_a_watering_after_the_window_counts_though_the_soil_kept_rising() -> None:
    """A slow rise after care does not stretch the window past six hours from the care."""
    readings = [
        (timedelta(hours=0), 30),
        (timedelta(hours=1), 42),
        (timedelta(hours=5), 43),
        (timedelta(hours=8), 55),
    ]

    assert _waterings(readings) == [42, 55]


def test_noise_is_not_a_watering() -> None:
    """A day of readings flickering 2 points either side of 40."""
    flicker = [38, 40, 42, 41, 39, 42, 38]
    readings = _every(timedelta(minutes=5), flicker * 41)

    assert _waterings(readings) == []


def test_a_rise_slower_than_the_window_is_not_a_watering() -> None:
    """Twelve points over twelve hours."""
    readings = _every(timedelta(hours=1), list(range(30, 43)))

    assert _waterings(readings) == []


def test_an_unchanged_low_reading_stays_in_the_window() -> None:
    """A sensor that reports only on change sat at 30 all night."""
    readings = [(timedelta(0), 30), (timedelta(hours=10), 41)]

    assert _waterings(readings) == [41]
