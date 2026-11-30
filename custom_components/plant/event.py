"""Care event entities: one per care type (watered, fertilized, repotted, pruned)."""

from __future__ import annotations

from datetime import date, datetime

from homeassistant.components.event import EventEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity import Entity
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from .const import (
    ATTR_CARE_DONE,
    ATTR_CARE_EVENTS,
    ATTR_PLANT,
    CARE_EVENT_TYPES,
    DOMAIN,
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add one care event entity per care type for this plant."""
    plant = hass.data[DOMAIN][entry.entry_id][ATTR_PLANT]
    care_events = {
        care: PlantCareEvent(entry, plant, care) for care in CARE_EVENT_TYPES
    }
    hass.data[DOMAIN][entry.entry_id][ATTR_CARE_EVENTS] = care_events
    plant.care_events = care_events
    async_add_entities(list(care_events.values()))


class PlantCareEvent(EventEntity):
    """Fires when one kind of care was given to the plant."""

    _attr_has_entity_name = True

    def __init__(self, entry: ConfigEntry, plant: Entity, care: str) -> None:
        self._plant = plant
        event_type = CARE_EVENT_TYPES[care]
        self._event_type = event_type
        self._attr_event_types = [event_type]
        self._attr_translation_key = event_type
        self._attr_unique_id = f"{entry.entry_id}-{event_type}"

    @property
    def device_info(self) -> DeviceInfo:
        """Device info for devices"""
        return DeviceInfo(
            identifiers={(DOMAIN, self._plant.unique_id)},
            name=self._plant.name,
        )

    @property
    def last_reported(self) -> datetime | None:
        """When this care was last reported; kept over a restart."""
        if self.state is None:
            return None
        return dt_util.parse_datetime(self.state)

    @callback
    def report(self, done: date | None = None) -> None:
        """Record one care event, given on `done` or today."""
        if self.hass is None:
            # The entity is disabled
            return
        if done is None:
            done = dt_util.now().date()
        self._trigger_event(self._event_type, {ATTR_CARE_DONE: done.isoformat()})
        self.async_write_ha_state()
