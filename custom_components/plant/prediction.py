"""Predict when a plant's soil will have dried out, from its moisture readings."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from itertools import pairwise

from .const import (
    MOISTURE_INCREASE_THRESHOLD,
    PREDICTION_MARGIN_FLOOR,
    PREDICTION_MAX_MARGIN_POINTS,
    PREDICTION_MIN_DISTINCT_VALUES,
    PREDICTION_MIN_SPAN,
    PREDICTION_WINDOW,
)

SECONDS_PER_HOUR = 3600
# Two standard errors: the dry time lies inside the window about 95 % of the time
MARGIN_STANDARD_ERRORS = 2.0
# A line and the scatter around it need at least three points
MIN_POINTS = 3


@dataclass(frozen=True)
class Prediction:
    """A dry-down forecast and how sure it is."""

    dry_time: datetime
    # Time of the first reading the line was fitted through
    since: datetime
    # Points the line was fitted through (hourly means where a sensor reports more often)
    readings: int
    # RMS distance of the points from the line, in moisture points
    fit_error: float
    # The dry time is dry_time ± this many hours
    margin_hours: float
    confident: bool


@dataclass(frozen=True)
class _Line:
    slope_per_hour: float
    intercept: float
    # Hours from the first point for each point, and their mean
    hours: list[float]
    mean_hours: float
    # Sum of squared hour deviations
    spread: float
    residual_squares: float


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
    """One point per clock hour: the mean value at the mean time.

    A sensor that reports at most once an hour keeps its readings as they are;
    a chatty one does not outweigh a sparse one.
    """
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


def _readings_from_the_top_hour(
    readings: list[tuple[datetime, float]],
) -> list[tuple[datetime, float]]:
    """The readings from the clock hour with the highest mean on, where the dry-down starts.

    Hourly means keep a single high flicker from passing for the top.
    """
    means = _hourly_means(readings)
    top_time, top_value = means[0]
    for time, value in means:
        if value > top_value:
            top_time, top_value = time, value
    top_hour = top_time.replace(minute=0, second=0, microsecond=0)
    return [reading for reading in readings if reading[0] >= top_hour]


def _fit_line(points: list[tuple[datetime, float]]) -> _Line:
    """Least-squares line through the values over hours since the first point."""
    first_time = points[0][0]
    hours = [
        (time - first_time).total_seconds() / SECONDS_PER_HOUR for time, _ in points
    ]
    values = [value for _, value in points]
    mean_hours = sum(hours) / len(hours)
    mean_value = sum(values) / len(values)
    covariance = 0.0
    spread = 0.0
    for hour, value in zip(hours, values, strict=True):
        covariance += (hour - mean_hours) * (value - mean_value)
        spread += (hour - mean_hours) ** 2
    slope = covariance / spread
    intercept = mean_value - slope * mean_hours
    residual_squares = 0.0
    for hour, value in zip(hours, values, strict=True):
        residual_squares += (value - (intercept + slope * hour)) ** 2
    return _Line(slope, intercept, hours, mean_hours, spread, residual_squares)


def _resolution(values: list[float]) -> float:
    """The smallest step between two different readings: the sensor's resolution."""
    distinct = sorted(set(values))
    steps = [higher - lower for lower, higher in pairwise(distinct)]
    return min(steps)


def _margin_hours(line: _Line, resolution: float, dry_hour: float) -> float:
    """Half-width of the window around the dry time, from the line's uncertainty.

    The scatter around the line, plus the reading's own rounding (a step of q
    is ±q/2, variance q²/12), turned into hours through the slope. The drying
    is carried on from the last reading, so its own scatter counts once, and
    the slope's uncertainty grows the further the dry time lies.
    """
    count = len(line.hours)
    scatter = line.residual_squares / (count - 2) + resolution**2 / 12
    distance = (dry_hour - line.mean_hours) ** 2 / line.spread
    variance = scatter * (1 + 1 / count + distance)
    standard_error = variance**0.5 / -line.slope_per_hour
    return MARGIN_STANDARD_ERRORS * standard_error


def _is_confident(margin_hours: float, slope_per_hour: float) -> bool:
    """Sure enough when the window is no wider than the soil dries in a few points.

    Measured in moisture points rather than hours, so a slow drier may be
    off by more hours than a fast one; a floor keeps very fast driers usable.
    """
    allowed = PREDICTION_MAX_MARGIN_POINTS / -slope_per_hour
    floor = PREDICTION_MARGIN_FLOOR.total_seconds() / SECONDS_PER_HOUR
    return margin_hours <= max(allowed, floor)


def predict_dry_time(
    readings: list[tuple[datetime, float]], minimum: float, now: datetime
) -> Prediction | None:
    """When the moisture reaches `minimum`, or None without a clear dry-down."""
    recent = sorted(
        (reading for reading in readings if reading[0] >= now - PREDICTION_WINDOW),
        key=lambda reading: reading[0],
    )
    # The jump is looked for before averaging, or one inside an hour is smeared out
    since_watering = _readings_since_last_watering(recent)
    if not since_watering:
        return None
    # A slow fill can still be rising after the watering was found
    since_watering = _readings_from_the_top_hour(since_watering)
    if since_watering[-1][0] - since_watering[0][0] < PREDICTION_MIN_SPAN:
        return None
    values = [value for _, value in since_watering]
    if len(set(values)) < PREDICTION_MIN_DISTINCT_VALUES:
        return None
    points = _hourly_means(since_watering)
    if len(points) < MIN_POINTS:
        return None

    line = _fit_line(points)
    if line.slope_per_hour >= 0:
        return None

    latest_time, latest = points[-1]
    if latest <= minimum:
        dry_time = now
    else:
        # The drying continues from the last reading, which may be hours old
        hours_left = (latest - minimum) / -line.slope_per_hour
        dry_time = max(latest_time + timedelta(hours=hours_left), now)
    dry_hour = (dry_time - points[0][0]).total_seconds() / SECONDS_PER_HOUR
    margin_hours = _margin_hours(line, _resolution(values), dry_hour)
    return Prediction(
        dry_time=dry_time,
        since=points[0][0],
        readings=len(points),
        fit_error=(line.residual_squares / len(points)) ** 0.5,
        margin_hours=margin_hours,
        confident=_is_confident(margin_hours, line.slope_per_hour),
    )
