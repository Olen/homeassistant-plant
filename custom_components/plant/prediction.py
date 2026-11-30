"""Predict when a plant's soil will have dried out, from its moisture readings."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta

from .const import (
    MOISTURE_INCREASE_THRESHOLD,
    PREDICTION_MIN_CONFIDENCE,
    PREDICTION_MIN_READINGS,
    PREDICTION_MIN_SPAN,
    PREDICTION_WINDOW,
)

SECONDS_PER_HOUR = 3600


@dataclass(frozen=True)
class Prediction:
    """A dry-down forecast and how well the line fitted the readings."""

    dry_time: datetime
    # Time of the first reading the line was fitted through
    since: datetime
    # Hourly means the line was fitted through
    readings: int
    # RMS distance of the readings from the line, in moisture points
    fit_error: float
    # Share of the readings' variance the line explains (R²)
    confidence: float

    @property
    def confident(self) -> bool:
        """At R² ≥ 0.8 the 4-year backtest was ~10 h off a day ahead; below it 30 h and worse."""
        return self.confidence >= PREDICTION_MIN_CONFIDENCE


@dataclass(frozen=True)
class _Line:
    slope_per_hour: float
    intercept: float
    fit_error: float
    confidence: float


def _readings_since_last_watering(
    readings: list[tuple[datetime, float]],
) -> list[tuple[datetime, float]]:
    """The readings after the last jump of MOISTURE_INCREASE_THRESHOLD or more."""
    start = 0
    for index in range(1, len(readings)):
        rise = readings[index][1] - readings[index - 1][1]
        if rise >= MOISTURE_INCREASE_THRESHOLD:
            start = index + 1
    return readings[start:]


def _hourly_means(
    readings: list[tuple[datetime, float]],
) -> list[tuple[datetime, float]]:
    """One reading per clock hour: the mean value at the mean time."""
    buckets: dict[datetime, list[tuple[datetime, float]]] = {}
    for time, value in readings:
        hour = time.replace(minute=0, second=0, microsecond=0)
        buckets.setdefault(hour, []).append((time, value))
    means = []
    for hour in sorted(buckets):
        bucket = buckets[hour]
        first_time = bucket[0][0]
        offsets = sum((time - first_time for time, _ in bucket), timedelta())
        mean_time = first_time + offsets / len(bucket)
        mean_value = sum(value for _, value in bucket) / len(bucket)
        means.append((mean_time, mean_value))
    return means


def _fit_line(readings: list[tuple[datetime, float]]) -> _Line:
    """Least-squares line through the values over hours since the first reading."""
    first_time = readings[0][0]
    hours = [
        (time - first_time).total_seconds() / SECONDS_PER_HOUR for time, _ in readings
    ]
    values = [value for _, value in readings]
    mean_hours = sum(hours) / len(hours)
    mean_value = sum(values) / len(values)
    covariance = 0.0
    variance = 0.0
    for hour, value in zip(hours, values, strict=True):
        covariance += (hour - mean_hours) * (value - mean_value)
        variance += (hour - mean_hours) ** 2
    slope = covariance / variance
    intercept = mean_value - slope * mean_hours
    residual_squares = 0.0
    total_squares = 0.0
    for hour, value in zip(hours, values, strict=True):
        residual_squares += (value - (intercept + slope * hour)) ** 2
        total_squares += (value - mean_value) ** 2
    fit_error = (residual_squares / len(values)) ** 0.5
    # Flat readings: the line explains nothing
    confidence = 0.0
    if total_squares > 0:
        confidence = 1 - residual_squares / total_squares
    return _Line(slope, intercept, fit_error, confidence)


def predict_dry_time(
    readings: list[tuple[datetime, float]], minimum: float, now: datetime
) -> Prediction | None:
    """When the moisture reaches `minimum`, or None without a clear dry-down."""
    recent = sorted(
        (reading for reading in readings if reading[0] >= now - PREDICTION_WINDOW),
        key=lambda reading: reading[0],
    )
    # The jump is looked for before averaging, or one inside an hour is smeared out
    since_watering = _hourly_means(_readings_since_last_watering(recent))
    if len(since_watering) < PREDICTION_MIN_READINGS:
        return None
    if since_watering[-1][0] - since_watering[0][0] < PREDICTION_MIN_SPAN:
        return None

    line = _fit_line(since_watering)
    if line.slope_per_hour >= 0:
        return None

    latest_time, latest = since_watering[-1]
    if latest <= minimum:
        dry_time = now
    else:
        # The drying continues from the last reading, which may be hours old
        hours_left = (latest - minimum) / -line.slope_per_hour
        dry_time = max(latest_time + timedelta(hours=hours_left), now)
    return Prediction(
        dry_time=dry_time,
        since=since_watering[0][0],
        readings=len(since_watering),
        fit_error=line.fit_error,
        confidence=line.confidence,
    )
