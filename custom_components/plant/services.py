"""Actions the plant integration registers once, for all plants."""

from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING

import voluptuous as vol
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.target import (
    TargetSelection,
    async_extract_referenced_entity_ids,
)
from homeassistant.util import dt as dt_util

from .const import ATTR_PLANT, CARE_TYPES, DOMAIN, SERVICE_MARK_CARED

if TYPE_CHECKING:
    from . import PlantDevice

ATTR_CARE_TYPE = "care"
ATTR_DATE = "date"

MARK_CARED_SCHEMA = cv.make_entity_service_schema(
    {
        vol.Required(ATTR_CARE_TYPE): vol.In(CARE_TYPES),
        vol.Optional(ATTR_DATE): cv.date,
    }
)


def async_setup_services(hass: HomeAssistant) -> None:
    """Register the plant actions."""
    hass.services.async_register(
        DOMAIN,
        SERVICE_MARK_CARED,
        _async_mark_cared,
        schema=MARK_CARED_SCHEMA,
    )


async def _async_mark_cared(call: ServiceCall) -> None:
    """Record care given to the targeted plants, today or on a past date."""
    hass = call.hass
    today = dt_util.now().date()
    done: date = call.data.get(ATTR_DATE, today)
    if done > today:
        raise ServiceValidationError(
            translation_domain=DOMAIN,
            translation_key="care_date_in_future",
            translation_placeholders={"date": done.isoformat()},
        )
    for plant in _targeted_plants(hass, call):
        await plant.async_mark_cared(call.data[ATTR_CARE_TYPE], done)


def _targeted_plants(hass: HomeAssistant, call: ServiceCall) -> list[PlantDevice]:
    """The loaded plants a call targets; a named entity that is not one is an error."""
    loaded = _loaded_plants(hass)
    selected = async_extract_referenced_entity_ids(hass, TargetSelection(call.data))
    for entity_id in selected.referenced:
        if entity_id not in loaded:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="plant_not_found",
                translation_placeholders={"entity_id": entity_id},
            )
    plants = []
    for entity_id in sorted(selected.referenced | selected.indirectly_referenced):
        if entity_id in loaded:
            plants.append(loaded[entity_id])
    if not plants:
        raise ServiceValidationError(
            translation_domain=DOMAIN, translation_key="no_plant_targeted"
        )
    return plants


def _loaded_plants(hass: HomeAssistant) -> dict[str, PlantDevice]:
    """The plants that are set up, by entity_id."""
    plants = {}
    for entry in hass.config_entries.async_loaded_entries(DOMAIN):
        entry_data = hass.data[DOMAIN].get(entry.entry_id, {})
        if ATTR_PLANT not in entry_data:
            # The plant summary, or an entry that holds only settings
            continue
        plant = entry_data[ATTR_PLANT]
        if plant.care_events is None:
            # Not fully set up yet
            continue
        plants[plant.entity_id] = plant
    return plants
