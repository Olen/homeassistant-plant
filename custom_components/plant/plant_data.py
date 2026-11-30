"""What each plant config entry holds while it is set up."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from .const import DOMAIN
from .summary import is_summary_entry

if TYPE_CHECKING:
    from . import PlantDevice
    from .number import PlantMinMax
    from .sensor import PlantCurrentStatus


@dataclass
class PlantData:
    """The plant device and the meter and threshold entities of one plant entry."""

    plant: PlantDevice
    sensors: list[PlantCurrentStatus] = field(default_factory=list)
    thresholds: list[PlantMinMax] = field(default_factory=list)


type PlantConfigEntry = ConfigEntry[PlantData]


def has_plant_data(entry: ConfigEntry) -> bool:
    """True for a plant entry from early in its setup until it is unloaded."""
    if is_summary_entry(entry):
        return False
    # Home Assistant deletes runtime_data when the entry unloads
    return hasattr(entry, "runtime_data")


def loaded_plants(hass: HomeAssistant) -> list[PlantData]:
    """The data of every plant entry that is set up or being set up."""
    plants = []
    for entry in hass.config_entries.async_entries(DOMAIN):
        if has_plant_data(entry):
            plants.append(entry.runtime_data)
    return plants
