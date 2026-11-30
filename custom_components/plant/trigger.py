"""Trigger platform: the purpose-specific plant.* triggers."""

from __future__ import annotations

from homeassistant.const import STATE_OK, STATE_PROBLEM
from homeassistant.core import HomeAssistant
from homeassistant.helpers.automation import DomainSpec
from homeassistant.helpers.trigger import make_entity_target_state_trigger

from .automation_meta import EXTERNAL_MEASUREMENTS, STATUS_MEASUREMENTS
from .care_trigger import make_care_trigger
from .const import CARE_EVENT_TYPES, DOMAIN, STATE_HIGH, STATE_LOW
from .stale import make_stale_trigger

# transition-name suffix -> plant <m>_status value it maps to
_STATUS_TRANSITIONS = {
    "became_low": STATE_LOW,
    "became_high": STATE_HIGH,
    "became_ok": STATE_OK,
}


async def async_get_triggers(hass: HomeAssistant) -> dict[str, type]:
    """Return the plant.* triggers."""
    triggers: dict[str, type] = {
        # Aggregate plant health (entity state).
        "problem_detected": make_entity_target_state_trigger(DOMAIN, STATE_PROBLEM),
        "problem_cleared": make_entity_target_state_trigger(DOMAIN, STATE_OK),
    }
    # Per-measurement status, auto-thresholded off the plant's own <m>_status.
    for m in STATUS_MEASUREMENTS:
        for suffix, to_state in _STATUS_TRANSITIONS.items():
            triggers[f"{m.key}_{suffix}"] = make_entity_target_state_trigger(
                {DOMAIN: DomainSpec(value_source=m.status_attr)},
                to_state,
            )
    # Per-measurement source-sensor staleness (external measurements only).
    for m in EXTERNAL_MEASUREMENTS:
        triggers[f"{m.key}_sensor_became_stale"] = make_stale_trigger(m, fresh=False)
        triggers[f"{m.key}_sensor_became_fresh"] = make_stale_trigger(m, fresh=True)
    # Care reported on the plant's care event entities (watered, fertilized, ...)
    for event_type in CARE_EVENT_TYPES.values():
        triggers[event_type] = make_care_trigger(event_type)
    return triggers
