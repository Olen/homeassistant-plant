"""Spot watering as a rise in the moisture readings."""

from __future__ import annotations

from datetime import datetime, timedelta

from .const import CARE_DETECTION_WINDOW


class RiseDetector:
    """Finds a rise of at least `threshold` from the lowest reading in a sliding window.

    After care the window starts over, and readings that keep climbing within
    the window belong to the same care, so a slow fill or a second pour is
    reported once.
    """

    def __init__(
        self, threshold: float, window: timedelta = CARE_DETECTION_WINDOW
    ) -> None:
        self._threshold = threshold
        self._window = window
        # Each value with the time it was first read, oldest first
        self._readings: list[tuple[datetime, float]] = []
        self._high_since_care: tuple[datetime, float] | None = None

    def clear(self) -> None:
        """Forget all readings, as for a new sensor or one that dropped out."""
        self._readings = []
        self._high_since_care = None

    def rise_from(self, when: datetime, value: float) -> float | None:
        """The lowest reading in the window if `value` rose `threshold` above it, else None."""
        if self._still_climbing_after_care(when, value):
            # A new high keeps the care's own time, so the window still ends with it
            care_time, _ = self._high_since_care
            self._readings = [(when, value)]
            self._high_since_care = (care_time, value)
            return None

        self._add(when, value)
        lowest = min(reading for _, reading in self._readings)
        if value - lowest >= self._threshold:
            return lowest
        return None

    def cared(self, when: datetime, value: float) -> None:
        """Start the window over at a reading that came with care."""
        self._readings = [(when, value)]
        self._high_since_care = (when, value)

    def _still_climbing_after_care(self, when: datetime, value: float) -> bool:
        if self._high_since_care is None:
            return False
        high_time, high_value = self._high_since_care
        return value > high_value and when - high_time <= self._window

    def _add(self, when: datetime, value: float) -> None:
        if self._readings and self._readings[-1][1] == value:
            return
        self._readings.append((when, value))
        # The newest reading from before the window was still the value at its start
        cutoff = when - self._window
        while len(self._readings) > 1 and self._readings[1][0] <= cutoff:
            self._readings.pop(0)
