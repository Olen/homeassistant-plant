"""Support for monitoring plants."""

from __future__ import annotations

import contextlib
import logging
from datetime import date, datetime, timedelta

import voluptuous as vol
from homeassistant.components import websocket_api
from homeassistant.components.logbook import log_entry
from homeassistant.components.sensor import DOMAIN as SENSOR_DOMAIN
from homeassistant.components.utility_meter.const import (
    DATA_TARIFF_SENSORS,
    DATA_UTILITY,
)
from homeassistant.config_entries import SOURCE_IMPORT, ConfigEntry
from homeassistant.const import (
    ATTR_ENTITY_PICTURE,
    ATTR_ICON,
    ATTR_NAME,
    ATTR_UNIT_OF_MEASUREMENT,
    STATE_OK,
    STATE_PROBLEM,
    STATE_UNAVAILABLE,
    STATE_UNKNOWN,
    Platform,
    UnitOfConductivity,
)
from homeassistant.core import (
    Event,
    EventStateChangedData,
    HomeAssistant,
    ServiceCall,
    callback,
)
from homeassistant.exceptions import ConfigEntryError, HomeAssistantError
from homeassistant.helpers import (
    config_validation as cv,
    device_registry as dr,
    entity_registry as er,
    issue_registry as ir,
)
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity import Entity, async_generate_entity_id
from homeassistant.helpers.entity_component import EntityComponent
from homeassistant.helpers.event import async_call_later, async_track_state_change_event
from homeassistant.helpers.restore_state import RestoreEntity
from homeassistant.helpers.start import async_at_started
from homeassistant.util import dt as dt_util
from homeassistant.util.unit_conversion import ConductivityConverter

from . import group as group
from .care import (
    MARKER_SEPARATOR,
    CareSettings,
    CareTasks,
    async_remove_open_items,
    care_modes,
    care_settings,
    last_reported,
    missing_todo_features,
)
from .config_flow import update_plant_options
from .const import (
    ATTR_BRIGHTNESS,
    ATTR_CARE,
    ATTR_CARE_EVENTS,
    ATTR_CARE_PREFIX,
    ATTR_CARE_TODO_LIST,
    ATTR_CO2,
    ATTR_CONDUCTIVITY,
    ATTR_CURRENT,
    ATTR_DLI,
    ATTR_DLI_24H,
    ATTR_EXTERNAL_SENSOR,
    ATTR_HUMIDITY,
    ATTR_ILLUMINANCE,
    ATTR_MAX,
    ATTR_METER_ENTITY,
    ATTR_MIN,
    ATTR_MOISTURE,
    ATTR_NEW_SENSOR,
    ATTR_PLANT,
    ATTR_PROBLEMS,
    ATTR_SENSOR,
    ATTR_SENSORS,
    ATTR_SOIL_TEMPERATURE,
    ATTR_SPECIES,
    ATTR_TEMPERATURE,
    ATTR_VPD,
    CARE_FERTILIZE,
    CARE_WATER,
    CONDUCTIVITY_INCREASE_THRESHOLD,
    CONDUCTIVITY_JUDGE_MOISTURE_MARGIN,
    CONF_MAX_BRIGHTNESS,
    CONF_MAX_CONDUCTIVITY,
    CONF_MAX_MOISTURE,
    CONF_MAX_TEMPERATURE,
    CONF_MIN_BRIGHTNESS,
    CONF_MIN_CONDUCTIVITY,
    CONF_MIN_MOISTURE,
    CONF_MIN_TEMPERATURE,
    DATA_SOURCE,
    DEFAULT_MOISTURE_GRACE_PERIOD,
    DOMAIN,
    DOMAIN_PLANTBOOK,
    FLOW_CARE_TODO,
    FLOW_CO2_TRIGGER,
    FLOW_CONDUCTIVITY_TRIGGER,
    FLOW_DLI_TRIGGER,
    FLOW_HUMIDITY_TRIGGER,
    FLOW_ILLUMINANCE_TRIGGER,
    FLOW_MOISTURE_GRACE_PERIOD,
    FLOW_MOISTURE_TRIGGER,
    FLOW_PLANT_INFO,
    FLOW_SENSOR_CONDUCTIVITY,
    FLOW_SENSOR_MOISTURE,
    FLOW_SOIL_TEMPERATURE_TRIGGER,
    FLOW_TEMPERATURE_TRIGGER,
    FLOW_VPD_TRIGGER,
    HYSTERESIS_FRACTION,
    ISSUE_CARE_TODO_LIST_MISSING,
    ISSUE_CARE_TODO_LIST_UNSUPPORTED,
    MOISTURE_HYSTERESIS_MIN_BAND,
    MOISTURE_INCREASE_THRESHOLD,
    OPB_DISPLAY_PID,
    RESTORE_GRACE_PERIOD,
    SERVICE_REPLACE_SENSOR,
    SOAK_RISE_FRACTION,
    STATE_HIGH,
    STATE_LOW,
)
from .event import PlantCareEvent
from .frontend import async_setup_card
from .plant_helpers import PlantHelper, display_name
from .services import async_setup_services

_LOGGER = logging.getLogger(__name__)
PLATFORMS = [Platform.EVENT, Platform.NUMBER, Platform.SENSOR]

# Key under hass.data[DOMAIN] holding the single shared EntityComponent that
# owns the plant.<name> entities. The leading underscore keeps it out of the
# per-entry bookkeeping in async_unload_entry (which skips "_"-prefixed keys).
DATA_COMPONENT = "_component"

# Schema for native HA plant YAML configuration import
# Matches format from https://www.home-assistant.io/integrations/plant/
PLANT_SENSOR_SCHEMA = vol.Schema(
    {
        vol.Optional(ATTR_MOISTURE): cv.entity_id,
        vol.Optional(ATTR_TEMPERATURE): cv.entity_id,
        vol.Optional(ATTR_CONDUCTIVITY): cv.entity_id,
        vol.Optional(ATTR_BRIGHTNESS): cv.entity_id,
        vol.Optional(ATTR_HUMIDITY): cv.entity_id,
        vol.Optional("battery"): cv.entity_id,  # Native HA has battery, we ignore it
    }
)

PLANT_CONFIG_SCHEMA = vol.Schema(
    {
        vol.Optional(ATTR_SENSORS): PLANT_SENSOR_SCHEMA,
        vol.Optional(CONF_MIN_MOISTURE): cv.positive_int,
        vol.Optional(CONF_MAX_MOISTURE): cv.positive_int,
        vol.Optional(CONF_MIN_TEMPERATURE): vol.Coerce(float),
        vol.Optional(CONF_MAX_TEMPERATURE): vol.Coerce(float),
        vol.Optional(CONF_MIN_CONDUCTIVITY): cv.positive_int,
        vol.Optional(CONF_MAX_CONDUCTIVITY): cv.positive_int,
        vol.Optional(CONF_MIN_BRIGHTNESS): cv.positive_int,
        vol.Optional(CONF_MAX_BRIGHTNESS): cv.positive_int,
        vol.Optional("check_days"): cv.positive_int,  # Native HA option, we ignore it
    }
)

CONFIG_SCHEMA = vol.Schema(
    {
        DOMAIN: vol.Schema(
            {cv.slug: vol.Any(PLANT_CONFIG_SCHEMA, None)},
        )
    },
    extra=vol.ALLOW_EXTRA,
)

# Any sensor is accepted: this is how a sensor reporting the wrong device class is used
SERVICE_REPLACE_SENSOR_SCHEMA = vol.Schema(
    {
        vol.Required(ATTR_METER_ENTITY): cv.entity_id,
        vol.Optional(ATTR_NEW_SENSOR): vol.Any(cv.entity_id, None, ""),
    }
)

# Use this during testing to generate some dummy-sensors
# to provide random readings for temperature, moisture etc.
#
SETUP_DUMMY_SENSORS = False
USE_DUMMY_SENSORS = False


@callback
def _async_find_matching_config_entry(hass: HomeAssistant) -> ConfigEntry | None:
    """Check if there are migrated entities"""
    for entry in hass.config_entries.async_entries(DOMAIN):
        if entry.source == SOURCE_IMPORT:
            return entry
    return None


async def async_migrate_plant(hass: HomeAssistant, plant_id: str, config: dict) -> None:
    """Try to migrate the config from yaml"""

    if ATTR_NAME not in config:
        config[ATTR_NAME] = plant_id.replace("_", " ").capitalize()
    plant_helper = PlantHelper(hass)
    plant_config = await plant_helper.generate_configentry(config=config)
    hass.async_create_task(
        hass.config_entries.flow.async_init(
            DOMAIN, context={"source": SOURCE_IMPORT}, data=plant_config
        )
    )


def _get_plant_component(hass: HomeAssistant) -> EntityComponent:
    """Return the single shared EntityComponent for the plant domain.

    The plant.<name> entities live on the ``plant`` domain, which this
    integration owns because it shadows Home Assistant's built-in plant
    component. Those entities must be added through one domain-level
    EntityComponent so each gets a valid ``platform`` reference: HA Core
    2026.7 warns for platform-less entities and removes the compatibility
    guard in 2026.8. Previously a throwaway EntityComponent was created per
    config entry, which left the entity without a stable platform on the
    reload/teardown paths.

    Created once and reused across all config entries. Recreated lazily if
    the domain data was torn down after the last plant was removed.
    """
    domain_data = hass.data.setdefault(DOMAIN, {})
    component = domain_data.get(DATA_COMPONENT)
    if component is None:
        component = EntityComponent(_LOGGER, DOMAIN, hass)
        domain_data[DATA_COMPONENT] = component
    return component


async def async_setup(hass: HomeAssistant, config: dict) -> bool:
    """Set up the plant integration from YAML configuration.

    This function handles importing plants from the native Home Assistant
    plant integration's YAML configuration format.
    """
    # Create the shared domain-level EntityComponent up front, mirroring how
    # HA's built-in plant component registers its domain in async_setup.
    _get_plant_component(hass)
    async_setup_services(hass)

    if config.get(DOMAIN):
        # Only import if we haven't already imported
        config_entry = _async_find_matching_config_entry(hass)
        if not config_entry:
            _LOGGER.debug("Found YAML config: %s", config[DOMAIN])
            for plant_id in config[DOMAIN]:
                if plant_id != DOMAIN_PLANTBOOK:
                    _LOGGER.info("Importing plant from YAML: %s", plant_id)
                    await async_migrate_plant(hass, plant_id, config[DOMAIN][plant_id])
        else:
            _LOGGER.warning(
                "Plants have already been imported. "
                "Please remove the '%s:' section from configuration.yaml",
                DOMAIN,
            )

    await async_setup_card(hass)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up Plant from a config entry."""
    hass.data.setdefault(DOMAIN, {})
    if FLOW_PLANT_INFO not in entry.data:
        return True

    hass.data[DOMAIN].setdefault(entry.entry_id, {})
    _LOGGER.debug("Setting up config entry %s: %s", entry.entry_id, entry)

    plant = PlantDevice(hass, entry)
    plant.care_settings = care_settings(entry.options)
    hass.data[DOMAIN][entry.entry_id][ATTR_PLANT] = plant

    # Register update listener for options flow
    entry.async_on_unload(entry.add_update_listener(update_plant_options))

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    # Add the plant.<name> entity through the shared domain component's
    # config-entry platform (plant/plant.py). Binding the config entry to the
    # platform lets Home Assistant attach the device and register the entity
    # natively (entity_platform links both to the config entry) - which replaces
    # the old manual device-registry patch and avoids the HA 2026.8 warning
    # about attaching a device to an entity without a config entry. The per-entry
    # EntityPlatform lives inside the single shared component, so the entity
    # still always has a valid platform (issue #487), and async_unload_entry
    # resets it cleanly on unload/reload.
    component = _get_plant_component(hass)
    if not await component.async_setup_entry(entry):
        raise ConfigEntryError(
            translation_domain=DOMAIN, translation_key="platform_setup_failed"
        )

    # Set up utility sensor
    hass.data.setdefault(DATA_UTILITY, {})
    hass.data[DATA_UTILITY].setdefault(entry.entry_id, {})
    hass.data[DATA_UTILITY][entry.entry_id].setdefault(DATA_TARIFF_SENSORS, [])
    hass.data[DATA_UTILITY][entry.entry_id][DATA_TARIFF_SENSORS].append(plant.dli)

    # Wait for startup so OpenPlantbook is loaded before we ask it.
    async def _restore_missing_image(hass: HomeAssistant) -> None:
        entry.async_create_background_task(
            hass,
            PlantHelper(hass).restore_missing_image(
                plant.species, plant.entity_picture
            ),
            f"plant restore image {entry.entry_id}",
        )

    entry.async_on_unload(async_at_started(hass, _restore_missing_image))

    if entry.options.get(FLOW_CARE_TODO):
        # Wait for startup so the to-do list is loaded before we read it.
        plant.care_tasks_starting = True

        async def _start_care_tasks(hass: HomeAssistant) -> None:
            await _async_start_care_tasks(hass, entry, plant)

        entry.async_on_unload(async_at_started(hass, _start_care_tasks))
    else:
        ir.async_delete_issue(hass, DOMAIN, _care_list_issue_id(entry))

    #
    # Service call to replace sensors
    async def replace_sensor(call: ServiceCall) -> None:
        """Replace a sensor entity within a plant device."""
        meter_entity = call.data[ATTR_METER_ENTITY]
        new_sensor = call.data.get(ATTR_NEW_SENSOR)

        # Find the meter entity across all plant config entries
        matched_meter = None
        for entry_id in hass.data[DOMAIN]:
            # Skip internal settings keys
            if entry_id.startswith("_") or entry_id.endswith("_store"):
                continue
            if ATTR_SENSORS in hass.data[DOMAIN][entry_id]:
                for sensor in hass.data[DOMAIN][entry_id][ATTR_SENSORS]:
                    if sensor.entity_id == meter_entity:
                        matched_meter = sensor
                        break
            if matched_meter:
                break
        if matched_meter is None:
            _LOGGER.warning(
                "Refuse to update non-%s entities: %s", DOMAIN, meter_entity
            )
            return
        if (
            new_sensor
            and new_sensor != ""
            and not new_sensor.startswith(f"{SENSOR_DOMAIN}.")
        ):
            _LOGGER.warning("%s is not a sensor", new_sensor)
            return

        if new_sensor and new_sensor != "":
            try:
                test = hass.states.get(new_sensor)
            except AttributeError:
                _LOGGER.exception("New sensor entity %s not found", new_sensor)
                return
            if test is None:
                _LOGGER.error("New sensor entity %s not found", new_sensor)
                return
        else:
            new_sensor = None

        _LOGGER.info(
            "Going to replace the external sensor for %s with %s",
            meter_entity,
            new_sensor,
        )
        matched_meter.replace_external_sensor(new_sensor)
        return

    hass.services.async_register(
        DOMAIN,
        SERVICE_REPLACE_SENSOR,
        replace_sensor,
        schema=SERVICE_REPLACE_SENSOR_SCHEMA,
    )
    websocket_api.async_register_command(hass, ws_get_info)

    if plant.hass is None:
        raise ConfigEntryError(
            translation_domain=DOMAIN,
            translation_key="plant_entity_not_added",
            translation_placeholders={"entity_id": plant.entity_id},
        )

    @callback
    def _reload_on_rename(event: Event[er.EventEntityRegistryUpdatedData]) -> None:
        """Reload when one of this plant's entities gets a new entity_id.

        VPD and the light integrals subscribe to their sources by entity_id;
        a reload resubscribes them under the new ids.
        """
        if event.data["action"] != "update" or "old_entity_id" not in event.data:
            return
        reg_entry = er.async_get(hass).async_get(event.data["entity_id"])
        if reg_entry is None or reg_entry.config_entry_id != entry.entry_id:
            return
        if reg_entry.domain == DOMAIN and plant.care_tasks is not None:
            # Move the care items first, or the reloaded plant will not know them
            entry.async_create_task(
                hass,
                _async_move_care_items_then_reload(
                    hass, entry, plant.care_tasks, event.data["entity_id"]
                ),
                f"plant move care items {entry.entry_id}",
            )
            return
        hass.config_entries.async_schedule_reload(entry.entry_id)

    entry.async_on_unload(
        hass.bus.async_listen(er.EVENT_ENTITY_REGISTRY_UPDATED, _reload_on_rename)
    )

    plant.async_schedule_update_ha_state(True)

    # Lets add the dummy sensors automatically if we are testing stuff
    if USE_DUMMY_SENSORS is True:
        for sensor in plant.meter_entities:
            if sensor.external_sensor is None:
                await hass.services.async_call(
                    domain=DOMAIN,
                    service=SERVICE_REPLACE_SENSOR,
                    service_data={
                        "meter_entity": sensor.entity_id,
                        "new_sensor": sensor.entity_id.replace(
                            "sensor.", "sensor.dummy_"
                        ),
                    },
                    blocking=False,
                    limit=30,
                )

    return True


async def _async_move_care_items_then_reload(
    hass: HomeAssistant,
    entry: ConfigEntry,
    care_tasks: CareTasks,
    new_plant_entity_id: str,
) -> None:
    """Point the care items at the plant's new entity_id, then reload it."""
    try:
        await care_tasks.async_move_items(new_plant_entity_id)
    except HomeAssistantError as err:
        _LOGGER.warning(
            "Could not move care items to %s in %s: %s",
            new_plant_entity_id,
            care_tasks.todo_entity_id,
            err,
        )
    hass.config_entries.async_schedule_reload(entry.entry_id)


async def _async_start_care_tasks(
    hass: HomeAssistant, entry: ConfigEntry, plant: PlantDevice
) -> None:
    """Keep this plant's care items in the to-do list chosen in its options."""
    settings = plant.care_settings
    care_tasks = CareTasks(
        hass,
        plant_entity_id=plant.entity_id,
        plant_name=lambda: display_name(hass, plant),
        todo_entity_id=settings.todo,
        intervals=settings.intervals,
        modes=plant.care_modes,
        care_events=hass.data[DOMAIN][entry.entry_id][ATTR_CARE_EVENTS],
        moisture_status=lambda: plant.live_moisture_status,
        conductivity_status=lambda: plant.live_conductivity_status,
        predicted_watering=plant.predicted_watering_day,
    )
    entry.async_on_unload(care_tasks.async_stop)

    @callback
    def _list_changed(event: Event[EventStateChangedData]) -> None:
        _update_care_list_issue(hass, entry, settings.todo)

    entry.async_on_unload(
        async_track_state_change_event(hass, [settings.todo], _list_changed)
    )
    _update_care_list_issue(hass, entry, settings.todo)
    await care_tasks.async_start()
    # Care seen while starting goes to the care tasks now that they have read the list
    await plant.async_care_tasks_started(care_tasks)
    plant.async_write_ha_state()
    if plant.next_watering is not None:
        # The forecast at startup may have run before the list was ready
        await plant.next_watering.async_care_tasks_started()


def _care_list_issue_id(entry: ConfigEntry) -> str:
    return f"care_todo_list_{entry.entry_id}"


@callback
def _update_care_list_issue(
    hass: HomeAssistant, entry: ConfigEntry, todo_entity_id: str
) -> None:
    """Raise a repair while the plant's to-do list is gone or cannot hold care items.

    A list that is only unavailable is an outage, not something to repair.
    """
    state = hass.states.get(todo_entity_id)
    if state is None:
        translation_key = ISSUE_CARE_TODO_LIST_MISSING
        missing = []
    else:
        translation_key = ISSUE_CARE_TODO_LIST_UNSUPPORTED
        missing = missing_todo_features(state)
        if not missing:
            ir.async_delete_issue(hass, DOMAIN, _care_list_issue_id(entry))
            return
    ir.async_create_issue(
        hass,
        DOMAIN,
        _care_list_issue_id(entry),
        is_fixable=False,
        severity=ir.IssueSeverity.WARNING,
        translation_key=translation_key,
        translation_placeholders={
            "plant_name": entry.title,
            "todo_list": todo_entity_id,
            "missing": ", ".join(missing),
        },
    )


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    # Prevent auto-disable from firing during unload teardown
    plant_data = hass.data.get(DOMAIN, {}).get(entry.entry_id, {})
    if ATTR_PLANT in plant_data:
        plant = plant_data[ATTR_PLANT]
        plant.plant_complete = False
        if plant.care_tasks is not None:
            # A removal that follows must not miss an item still being added
            plant.care_tasks.async_stop()
            await plant.care_tasks.async_wait_idle()

    # Reset this entry's platform on the shared component so the plant.<name>
    # entity is removed cleanly (mirror of component.async_setup_entry in
    # async_setup_entry). This frees the entity_id so a reload can re-add it
    # without a duplicate unique_id. Entries without plant info were never set
    # up on the component, so async_unload_entry raises ValueError - ignore it.
    component = hass.data.get(DOMAIN, {}).get(DATA_COMPONENT)
    if component is not None:
        # Entries without plant info were never set up on the component, so
        # async_unload_entry raises ValueError - ignore it.
        with contextlib.suppress(ValueError):
            await component.async_unload_entry(entry)

    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)

    if unload_ok:
        hass.data[DOMAIN].pop(entry.entry_id, None)
        hass.data[DATA_UTILITY].pop(entry.entry_id, None)
        _LOGGER.debug("Remaining domain data: %s", list(hass.data[DOMAIN].keys()))

        # Check for empty plant entries (skip settings keys)
        for entry_id in list(hass.data[DOMAIN].keys()):
            # Skip internal settings keys
            if entry_id.startswith("_") or entry_id.endswith("_store"):
                continue
            if (
                isinstance(hass.data[DOMAIN][entry_id], dict)
                and len(hass.data[DOMAIN][entry_id]) == 0
            ):
                _LOGGER.debug("Removing empty entry %s", entry_id)
                del hass.data[DOMAIN][entry_id]

        # Check if only settings keys remain (no actual plant entries)
        remaining_plant_entries = [
            k
            for k in hass.data[DOMAIN]
            if not k.startswith("_") and not k.endswith("_store")
        ]
        if len(remaining_plant_entries) == 0:
            _LOGGER.debug("Removing domain %s (no more plants)", DOMAIN)
            hass.services.async_remove(DOMAIN, SERVICE_REPLACE_SENSOR)
            # Preserve the shared EntityComponent: it is domain-level
            # infrastructure created in async_setup (which does not re-run on a
            # reload or a later re-add). Tearing it down here would orphan its
            # EntityPlatform and make the next add hit a duplicate unique_id.
            component = hass.data[DOMAIN].get(DATA_COMPONENT)
            if component is not None:
                hass.data[DOMAIN] = {DATA_COMPONENT: component}
            else:
                del hass.data[DOMAIN]
    return unload_ok


async def async_remove_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Handle removal of a config entry (permanent deletion).

    This is called when a config entry is permanently removed, not just unloaded.
    It ensures all entity and device registry entries are cleaned up properly.
    """
    _LOGGER.debug("Removing config entry %s permanently", entry.entry_id)
    ent_reg = er.async_get(hass)
    ir.async_delete_issue(hass, DOMAIN, _care_list_issue_id(entry))
    todo_entity_id = entry.options.get(FLOW_CARE_TODO)
    plant_entity_id = ent_reg.async_get_entity_id(DOMAIN, DOMAIN, entry.entry_id)
    if todo_entity_id and plant_entity_id:
        # Nobody would tick the plant's reminders off; its history stays
        try:
            await async_remove_open_items(hass, todo_entity_id, plant_entity_id)
        except HomeAssistantError as err:
            _LOGGER.warning(
                "Could not remove the care items of %s from %s: %s",
                plant_entity_id,
                todo_entity_id,
                err,
            )

    # Remove all entity registry entries associated with this config entry
    entities_to_remove = er.async_entries_for_config_entry(ent_reg, entry.entry_id)
    for entity_entry in entities_to_remove:
        _LOGGER.debug("Removing entity registry entry: %s", entity_entry.entity_id)
        ent_reg.async_remove(entity_entry.entity_id)

    # Remove device registry entries
    dev_reg = dr.async_get(hass)
    for device in dr.async_entries_for_config_entry(dev_reg, entry.entry_id):
        _LOGGER.debug("Removing device registry entry: %s", device.id)
        dev_reg.async_remove_device(device.id)


@websocket_api.websocket_command(
    {
        vol.Required("type"): "plant/get_info",
        vol.Required("entity_id"): str,
    }
)
@websocket_api.async_response
async def ws_get_info(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict
) -> None:
    """Send the plant's readings, thresholds and care; see docs/get_info.md."""
    if DOMAIN not in hass.data:
        connection.send_error(
            msg["id"], "domain_not_found", f"Domain {DOMAIN} not found"
        )
        return

    for key in hass.data[DOMAIN]:
        # Skip internal settings keys
        if key.startswith("_") or key.endswith("_store"):
            continue
        if ATTR_PLANT not in hass.data[DOMAIN][key]:
            continue
        plant_entity = hass.data[DOMAIN][key][ATTR_PLANT]
        if plant_entity.entity_id == msg["entity_id"]:
            try:
                info = plant_entity.websocket_info
                if "care" in info:
                    info["care"].update(await plant_entity.async_care_progress())
                connection.send_result(msg["id"], {"result": info})
            except Exception as e:
                _LOGGER.warning(
                    "Error getting plant info for %s: %s",
                    msg["entity_id"],
                    e,
                    exc_info=True,
                )
                connection.send_error(msg["id"], "plant_info_error", str(e))
            return
    connection.send_error(
        msg["id"], "entity_not_found", f"Entity {msg['entity_id']} not found"
    )
    return


def _lowest(low_floor: float | None, value: float) -> float:
    return value if low_floor is None else min(low_floor, value)


def _rose_out_of_low(
    low_floor: float | None, value: float, minimum_rise: float
) -> bool:
    """True once a reading is `minimum_rise` above the lowest one seen while low."""
    return low_floor is not None and value - low_floor >= minimum_rise


def _conductivity_unit(unit: str | None) -> str:
    """HA's spelling of a conductivity unit; no unit reads as µS/cm."""
    if unit is None:
        return UnitOfConductivity.MICROSIEMENS_PER_CM
    # The micro sign (U+00B5) and the Greek mu in HA's constant (U+03BC) are one unit
    return unit.replace("\u00b5", "\u03bc")


class PlantDevice(RestoreEntity):
    """Base device for plants"""

    def __init__(self, hass: HomeAssistant, config: ConfigEntry) -> None:
        """Initialize the Plant component."""
        self._config = config
        self.hass = hass
        self._attr_name = config.data[FLOW_PLANT_INFO][ATTR_NAME]
        self._config_entries = []
        self._data_source = config.data[FLOW_PLANT_INFO].get(DATA_SOURCE)

        # Get entity_picture from options or from initial config
        self._attr_entity_picture = self._config.options.get(
            ATTR_ENTITY_PICTURE,
            self._config.data[FLOW_PLANT_INFO].get(ATTR_ENTITY_PICTURE),
        )
        # Get species from options or from initial config
        self.species = self._config.options.get(
            ATTR_SPECIES, self._config.data[FLOW_PLANT_INFO].get(ATTR_SPECIES)
        )
        # Static per-species care text from OpenPlantbook (include: care).
        # Stored at config/refresh time; only fields OPB returned are present.
        # Copy on read: ConfigEntry.data is treated as immutable, so avoid sharing
        # a reference to the entry's internal care dict.
        self.care = dict(self._config.data[FLOW_PLANT_INFO].get(ATTR_CARE, {}))
        # Get display_species from options or from initial config
        # Capitalize first letter for proper binomial nomenclature (genus capitalized)
        raw_display_species = (
            self._config.options.get(
                OPB_DISPLAY_PID, self._config.data[FLOW_PLANT_INFO].get(OPB_DISPLAY_PID)
            )
            or self.species
        )
        self.display_species = (
            raw_display_species[0].upper() + raw_display_species[1:]
            if raw_display_species
            else ""
        )
        self._attr_unique_id = self._config.entry_id

        self.entity_id = async_generate_entity_id(
            f"{DOMAIN}.{{}}", self.name, current_ids={}
        )

        self._restored_state_active = (
            False  # True while showing restored startup values
        )
        self.plant_complete = False
        self._device_id = None
        self._problems = []
        # Problem sensor_types already written to the logbook, used to
        # de-duplicate onset/recovery entries. Restored in async_added_to_hass
        # from the persisted `problems` attribute so active problems are not
        # re-logged as new onsets after a restart / reload.
        self._logged_problem_types: set[str] = set()

        self._check_days = None

        self.max_moisture = None
        self.min_moisture = None
        self.max_temperature = None
        self.min_temperature = None
        self.max_conductivity = None
        self.min_conductivity = None
        self.max_illuminance = None
        self.min_illuminance = None
        self.max_humidity = None
        self.min_humidity = None
        self.max_co2 = None
        self.min_co2 = None
        self.max_soil_temperature = None
        self.min_soil_temperature = None
        self.max_dli = None
        self.min_dli = None
        self.max_vpd = None
        self.min_vpd = None

        self.sensor_moisture = None
        self.sensor_temperature = None
        self.sensor_conductivity = None
        self.sensor_illuminance = None
        self.sensor_humidity = None
        self.sensor_co2 = None
        self.sensor_soil_temperature = None

        self.dli = None
        self.dli_24h = None
        self.vpd = None
        self.micro_dli = None
        self.ppfd = None
        self.total_integral = None
        self.lux_to_ppfd = None

        self.conductivity_status = None
        self.illuminance_status = None
        self.moisture_status = None
        self.care_tasks: CareTasks | None = None
        # True from setup until the care tasks are up (or failed to start)
        self.care_tasks_starting = False
        # Care detected while the care tasks were starting, handed over to them
        self._care_seen_while_starting: set[str] = set()
        self.care_events: dict[str, PlantCareEvent] | None = None
        self.next_watering: Entity | None = None
        self.care_settings: CareSettings = care_settings({})
        self.temperature_status = None
        self.humidity_status = None
        self.co2_status = None
        self.soil_temperature_status = None
        self.dli_status = None
        self.vpd_status = None

        # Moisture grace period tracking
        self._moisture_grace_end_time: datetime | None = None
        self._last_moisture_value: float | None = None
        self._last_conductivity_value: float | None = None
        # The lowest reading since the status went low; None once care was seen
        self._moisture_low_floor: float | None = None
        self._conductivity_low_floor: float | None = None
        # Care seen while the status stayed low: that low spell is taken care of
        self._moisture_cared_for_while_low = False
        self._conductivity_cared_for_while_low = False
        # The minimum the floor was collected under; a new minimum restarts it
        self._moisture_floor_minimum: float | None = None
        self._conductivity_floor_minimum: float | None = None
        # The source each last value came from; None until the first reading
        self._moisture_source: str | None = None
        self._conductivity_source: str | None = None
        self._conductivity_unit_warned: str | None = None
        # When the last conductivity sample taken in too dry soil arrived
        self._dry_conductivity_sample: datetime | None = None

    def _is_ppfd_source(self) -> bool:
        """Check if illuminance source provides PPFD instead of lux.

        FYTA sensors and similar devices report light in PPFD (μmol/s⋅m²)
        instead of lux. When the source provides PPFD, the illuminance
        threshold comparison is meaningless (thresholds are in lux).
        """
        if not self.sensor_illuminance or not self.sensor_illuminance.external_sensor:
            return False
        ext_state = self.hass.states.get(self.sensor_illuminance.external_sensor)
        if not ext_state:
            return False
        unit = ext_state.attributes.get(ATTR_UNIT_OF_MEASUREMENT, "")
        return "mol" in unit.lower() if unit else False

    @property
    def entity_category(self) -> None:
        """The plant device itself does not have a category"""
        return None

    @property
    def device_class(self) -> str:
        """Return the device class for the plant entity."""
        return DOMAIN

    @property
    def device_id(self) -> str:
        """The device ID used for all the entities"""
        return self._device_id

    @property
    def device_info(self) -> DeviceInfo:
        """Device info for devices"""
        return DeviceInfo(
            identifiers={(DOMAIN, self.unique_id)},
            name=self.name,
            model=self.display_species,
            manufacturer=self.data_source,
        )

    @property
    def illuminance_trigger(self) -> bool:
        """Whether we will generate alarms based on illuminance"""
        return self._config.options.get(FLOW_ILLUMINANCE_TRIGGER, True)

    @property
    def humidity_trigger(self) -> bool:
        """Whether we will generate alarms based on humidity"""
        return self._config.options.get(FLOW_HUMIDITY_TRIGGER, True)

    @property
    def co2_trigger(self) -> bool:
        """Whether we will generate alarms based on CO2"""
        return self._config.options.get(FLOW_CO2_TRIGGER, True)

    @property
    def soil_temperature_trigger(self) -> bool:
        """Whether we will generate alarms based on soil temperature"""
        return self._config.options.get(FLOW_SOIL_TEMPERATURE_TRIGGER, True)

    @property
    def temperature_trigger(self) -> bool:
        """Whether we will generate alarms based on temperature"""
        return self._config.options.get(FLOW_TEMPERATURE_TRIGGER, True)

    @property
    def vpd_trigger(self) -> bool:
        """Whether we will generate alarms based on VPD"""
        return self._config.options.get(FLOW_VPD_TRIGGER, False)

    @property
    def dli_trigger(self) -> bool:
        """Whether we will generate alarms based on dli"""
        return self._config.options.get(FLOW_DLI_TRIGGER, True)

    @property
    def moisture_trigger(self) -> bool:
        """Whether we will generate alarms based on moisture"""
        return self._config.options.get(FLOW_MOISTURE_TRIGGER, True)

    @property
    def conductivity_trigger(self) -> bool:
        """Whether we will generate alarms based on conductivity"""
        return self._config.options.get(FLOW_CONDUCTIVITY_TRIGGER, True)

    @property
    def live_moisture_status(self) -> str | None:
        """The moisture status, or None while it is still the one restored at startup."""
        if self._restored_state_active:
            return None
        return self.moisture_status

    @property
    def live_conductivity_status(self) -> str | None:
        """The conductivity status, or None while it is still the one restored at startup."""
        if self._restored_state_active:
            return None
        return self.conductivity_status

    @property
    def care_modes(self) -> dict[str, str]:
        """How each care type is tracked, from the options and the plant's sensors."""
        plant_info = self._config.data[FLOW_PLANT_INFO]
        return care_modes(
            care_settings(self._config.options),
            moisture_sensor=bool(plant_info.get(FLOW_SENSOR_MOISTURE)),
            conductivity_sensor=bool(plant_info.get(FLOW_SENSOR_CONDUCTIVITY)),
            moisture_trigger=self.moisture_trigger,
            conductivity_trigger=self.conductivity_trigger,
        )

    @property
    def moisture_grace_period(self) -> int:
        """Grace period in seconds after watering before reporting high moisture"""
        return self._config.options.get(
            FLOW_MOISTURE_GRACE_PERIOD, DEFAULT_MOISTURE_GRACE_PERIOD
        )

    @property
    def extra_state_attributes(self) -> dict:
        """Return the device specific state attributes."""
        if not self.plant_complete:
            # We are not fully set up, so we just return an empty dict for now
            return {}
        attributes = {
            ATTR_SPECIES: self.display_species,
            f"{ATTR_MOISTURE}_status": self.moisture_status,
            f"{ATTR_TEMPERATURE}_status": self.temperature_status,
            f"{ATTR_CONDUCTIVITY}_status": self.conductivity_status,
            f"{ATTR_ILLUMINANCE}_status": self.illuminance_status,
            f"{ATTR_HUMIDITY}_status": self.humidity_status,
            f"{ATTR_CO2}_status": self.co2_status,
            f"{ATTR_SOIL_TEMPERATURE}_status": self.soil_temperature_status,
            f"{ATTR_DLI}_status": self.dli_status,
            f"{ATTR_VPD}_status": self.vpd_status,
            f"{ATTR_SPECIES}_original": self.species,
            ATTR_PROBLEMS: self._problems,
            ATTR_CARE_TODO_LIST: (
                self.care_tasks.todo_entity_id if self.care_tasks is not None else None
            ),
        }
        for field, value in self.care.items():
            attributes[f"{ATTR_CARE_PREFIX}{field}"] = value
        return attributes

    def _get_entity_icon(self, entity: Entity) -> str | None:
        """Get icon for entity, preferring user customization from entity registry."""
        entity_registry = er.async_get(self.hass)
        entry = entity_registry.async_get(entity.entity_id)
        if entry and entry.icon:
            return entry.icon
        return entity.icon

    def _sensor_available(self, sensor) -> bool:
        """Check if a sensor entity is available for websocket reporting."""
        if sensor is None:
            _LOGGER.debug("Sensor is None, skipping")
            return False
        try:
            has_state = self.hass.states.get(sensor.entity_id) is not None
        except (AttributeError, TypeError) as e:
            _LOGGER.debug("Error checking sensor availability for %s: %s", sensor, e)
            return False
        else:
            if not has_state:
                _LOGGER.debug(
                    "Sensor %s has no hass state (disabled or not loaded), skipping",
                    sensor.entity_id,
                )
            return has_state

    def _sensor_info(self, attr_name, sensor, max_entity, min_entity) -> dict | None:
        """Build websocket info dict for a single sensor, or None if unavailable."""
        if not self._sensor_available(sensor):
            _LOGGER.debug("Skipping %s: sensor %s not available", attr_name, sensor)
            return None
        try:
            max_val = self._safe_float(
                self._entity_state(max_entity), max_entity.entity_id
            )
            min_val = self._safe_float(
                self._entity_state(min_entity), min_entity.entity_id
            )
            return {
                ATTR_MAX: max_val if max_val is not None else max_entity._default_value,
                ATTR_MIN: min_val if min_val is not None else min_entity._default_value,
                ATTR_CURRENT: (
                    sensor.state if sensor.state is not None else STATE_UNAVAILABLE
                ),
                ATTR_ICON: self._get_entity_icon(sensor),
                ATTR_UNIT_OF_MEASUREMENT: sensor.unit_of_measurement,
                ATTR_SENSOR: sensor.entity_id,
            }
        except (AttributeError, TypeError) as e:
            _LOGGER.warning(
                "Error building websocket info for %s (sensor=%s, max=%s, min=%s): %s",
                attr_name,
                sensor,
                max_entity,
                min_entity,
                e,
            )
            return None

    @property
    def websocket_info(self) -> dict:
        """Websocket response"""
        if not self.plant_complete or self.care_events is None:
            # We are not fully set up, so we just return an empty dict for now
            return {}

        sensor_map = [
            (
                ATTR_TEMPERATURE,
                self.sensor_temperature,
                self.max_temperature,
                self.min_temperature,
            ),
            (
                ATTR_ILLUMINANCE,
                self.sensor_illuminance,
                self.max_illuminance,
                self.min_illuminance,
            ),
            (ATTR_MOISTURE, self.sensor_moisture, self.max_moisture, self.min_moisture),
            (
                ATTR_CONDUCTIVITY,
                self.sensor_conductivity,
                self.max_conductivity,
                self.min_conductivity,
            ),
            (ATTR_HUMIDITY, self.sensor_humidity, self.max_humidity, self.min_humidity),
            (ATTR_CO2, self.sensor_co2, self.max_co2, self.min_co2),
            (
                ATTR_SOIL_TEMPERATURE,
                self.sensor_soil_temperature,
                self.max_soil_temperature,
                self.min_soil_temperature,
            ),
        ]

        response = {}
        for attr_name, sensor, max_entity, min_entity in sensor_map:
            info = self._sensor_info(attr_name, sensor, max_entity, min_entity)
            if info is not None:
                response[attr_name] = info

        # DLI uses its own entity (not a meter sensor)
        if self._sensor_available(self.dli):
            response[ATTR_DLI] = {
                ATTR_MAX: self._entity_state(self.max_dli),
                ATTR_MIN: self._entity_state(self.min_dli),
                ATTR_CURRENT: STATE_UNAVAILABLE,
                ATTR_ICON: self._get_entity_icon(self.dli),
                ATTR_UNIT_OF_MEASUREMENT: self.dli.unit_of_measurement,
                ATTR_SENSOR: self.dli.entity_id,
            }
            dli_val = self._safe_float(self.dli.native_value, self.dli.entity_id)
            if dli_val is not None:
                response[ATTR_DLI][ATTR_CURRENT] = dli_val

        # Add rolling 24h DLI if available
        if self.dli_24h is not None and self._sensor_available(self.dli_24h):
            # Same thresholds as regular DLI
            response[ATTR_DLI_24H] = {
                ATTR_MAX: self._entity_state(self.max_dli),
                ATTR_MIN: self._entity_state(self.min_dli),
                ATTR_CURRENT: STATE_UNAVAILABLE,
                ATTR_ICON: self._get_entity_icon(self.dli_24h),
                ATTR_UNIT_OF_MEASUREMENT: self.dli_24h.unit_of_measurement,
                ATTR_SENSOR: self.dli_24h.entity_id,
            }
            dli_24h_val = self._safe_float(
                self.dli_24h.native_value, self.dli_24h.entity_id
            )
            if dli_24h_val is not None:
                response[ATTR_DLI_24H][ATTR_CURRENT] = dli_24h_val

        # Add VPD if available
        if self._sensor_available(self.vpd):
            info = self._sensor_info(ATTR_VPD, self.vpd, self.max_vpd, self.min_vpd)
            if info is not None:
                response[ATTR_VPD] = info

        response["care"] = self._care_info()

        return response

    def _care_info(self) -> dict:
        """The care data the plant-care card reads."""
        events = {}
        for care, event in self.care_events.items():
            events[care] = event.entity_id
        # The card reads items from todo_list, so it is only set once the list answers
        todo_list = None
        if self.care_tasks is not None and self.care_tasks.working:
            todo_list = self.care_tasks.todo_entity_id
        next_watering = None
        if self._config.data[FLOW_PLANT_INFO].get(FLOW_SENSOR_MOISTURE):
            next_watering = er.async_get(self.hass).async_get_entity_id(
                "sensor", DOMAIN, f"{self._config.entry_id}-next-watering"
            )
        return {
            "todo_list": todo_list,
            "todo_list_configured": self.care_settings.todo,
            "modes": self.care_modes,
            "intervals": self.care_settings.intervals,
            "events": events,
            "next_watering": next_watering,
            "marker_separator": MARKER_SEPARATOR,
        }

    @property
    def threshold_entities(self) -> list[Entity]:
        """List all threshold entities"""
        return [
            self.max_co2,
            self.max_conductivity,
            self.max_dli,
            self.max_humidity,
            self.max_illuminance,
            self.max_moisture,
            self.max_soil_temperature,
            self.max_temperature,
            self.min_co2,
            self.min_conductivity,
            self.min_dli,
            self.min_humidity,
            self.min_illuminance,
            self.min_moisture,
            self.min_soil_temperature,
            self.min_temperature,
            self.max_vpd,
            self.min_vpd,
        ]

    @property
    def meter_entities(self) -> list[Entity]:
        """List all meter (sensor) entities"""
        return [
            self.sensor_co2,
            self.sensor_conductivity,
            self.sensor_humidity,
            self.sensor_illuminance,
            self.sensor_moisture,
            self.sensor_soil_temperature,
            self.sensor_temperature,
        ]

    @property
    def integral_entities(self) -> list[Entity]:
        """List all integral entities"""
        return [
            self.dli,
            self.ppfd,
            self.total_integral,
        ]

    def add_image(self, image_url: str | None) -> None:
        """Set new entity_picture."""
        self._attr_entity_picture = image_url
        options = self._config.options.copy()
        options[ATTR_ENTITY_PICTURE] = image_url
        self.hass.config_entries.async_update_entry(self._config, options=options)

    def add_species(self, species: Entity | None) -> None:
        """Set new species"""
        self.species = species

    def add_thresholds(
        self,
        max_moisture: Entity | None,
        min_moisture: Entity | None,
        max_temperature: Entity | None,
        min_temperature: Entity | None,
        max_conductivity: Entity | None,
        min_conductivity: Entity | None,
        max_illuminance: Entity | None,
        min_illuminance: Entity | None,
        max_humidity: Entity | None,
        min_humidity: Entity | None,
        max_co2: Entity | None,
        min_co2: Entity | None,
        max_soil_temperature: Entity | None,
        min_soil_temperature: Entity | None,
        max_dli: Entity | None,
        min_dli: Entity | None,
        max_vpd: Entity | None = None,
        min_vpd: Entity | None = None,
    ) -> None:
        """Add the threshold entities"""
        self.max_moisture = max_moisture
        self.min_moisture = min_moisture
        self.max_temperature = max_temperature
        self.min_temperature = min_temperature
        self.max_conductivity = max_conductivity
        self.min_conductivity = min_conductivity
        self.max_illuminance = max_illuminance
        self.min_illuminance = min_illuminance
        self.max_humidity = max_humidity
        self.min_humidity = min_humidity
        self.max_co2 = max_co2
        self.min_co2 = min_co2
        self.max_soil_temperature = max_soil_temperature
        self.min_soil_temperature = min_soil_temperature
        self.max_dli = max_dli
        self.min_dli = min_dli
        self.max_vpd = max_vpd
        self.min_vpd = min_vpd

    def add_sensors(
        self,
        moisture: Entity | None,
        temperature: Entity | None,
        conductivity: Entity | None,
        illuminance: Entity | None,
        humidity: Entity | None,
        co2: Entity | None,
        soil_temperature: Entity | None,
    ) -> None:
        """Add the sensor entities"""
        self.sensor_moisture = moisture
        self.sensor_temperature = temperature
        self.sensor_conductivity = conductivity
        self.sensor_illuminance = illuminance
        self.sensor_humidity = humidity
        self.sensor_co2 = co2
        self.sensor_soil_temperature = soil_temperature

    def add_dli(
        self,
        dli: Entity | None,
        dli_24h: Entity | None = None,
    ) -> None:
        """Add the DLI-utility sensors"""
        self.dli = dli
        self.dli_24h = dli_24h
        self.plant_complete = True

    def add_vpd(self, vpd: Entity | None) -> None:
        """Add the VPD sensor"""
        self.vpd = vpd

    def add_calculations(self, ppfd: Entity, total_integral: Entity) -> None:
        """Add the intermediate calculation entities"""
        self.ppfd = ppfd
        self.total_integral = total_integral

    def add_lux_to_ppfd(self, lux_to_ppfd: Entity) -> None:
        """Add the lux to PPFD conversion factor entity"""
        self.lux_to_ppfd = lux_to_ppfd

    def _get_related_entities_for_sensor(self, meter_sensor) -> list:
        """Return the meter sensor and its related threshold/derived entities."""
        if meter_sensor is self.sensor_moisture:
            return [self.sensor_moisture, self.max_moisture, self.min_moisture]
        if meter_sensor is self.sensor_temperature:
            return [self.sensor_temperature, self.max_temperature, self.min_temperature]
        if meter_sensor is self.sensor_conductivity:
            return [
                self.sensor_conductivity,
                self.max_conductivity,
                self.min_conductivity,
            ]
        if meter_sensor is self.sensor_humidity:
            return [self.sensor_humidity, self.max_humidity, self.min_humidity]
        if meter_sensor is self.sensor_co2:
            return [self.sensor_co2, self.max_co2, self.min_co2]
        if meter_sensor is self.sensor_soil_temperature:
            return [
                self.sensor_soil_temperature,
                self.max_soil_temperature,
                self.min_soil_temperature,
            ]
        if meter_sensor is self.sensor_illuminance:
            return [
                self.sensor_illuminance,
                self.max_illuminance,
                self.min_illuminance,
                self.max_dli,
                self.min_dli,
                self.lux_to_ppfd,
                self.ppfd,
                self.total_integral,
                self.dli,
                self.dli_24h,
            ]
        return []

    def update_entity_disabled_state(self, meter_sensor) -> None:
        """Disable or enable entities based on whether an external sensor is configured."""
        ent_reg = er.async_get(self.hass)
        has_sensor = meter_sensor.external_sensor is not None
        _LOGGER.debug(
            "update_entity_disabled_state: meter=%s, has_sensor=%s, external=%s",
            meter_sensor.entity_id,
            has_sensor,
            meter_sensor.external_sensor,
        )
        for entity in self._get_related_entities_for_sensor(meter_sensor):
            if entity is None:
                continue
            entry = ent_reg.async_get(entity.entity_id)
            if entry is None:
                _LOGGER.warning(
                    "Entity %s not found in registry, skipping disable/enable",
                    entity.entity_id,
                )
                continue
            if has_sensor:
                if entry.disabled_by == er.RegistryEntryDisabler.INTEGRATION:
                    _LOGGER.debug(
                        "Enabling %s (was disabled by integration)",
                        entry.entity_id,
                    )
                    ent_reg.async_update_entity(entry.entity_id, disabled_by=None)
                elif entry.disabled_by is not None:
                    _LOGGER.warning(
                        "Entity %s is disabled by %s (not by integration), "
                        "cannot auto-enable — please enable manually via the UI",
                        entry.entity_id,
                        entry.disabled_by,
                    )
            else:
                if entry.disabled_by is None:
                    ent_reg.async_update_entity(
                        entry.entity_id,
                        disabled_by=er.RegistryEntryDisabler.INTEGRATION,
                    )

    @staticmethod
    def _safe_float(value, entity_id: str) -> float | None:
        """Convert a sensor value to float, returning None on failure."""
        try:
            return float(value)
        except (ValueError, TypeError):
            _LOGGER.debug("Sensor %s has non-numeric value: %s", entity_id, value)
            return None

    def _entity_state(self, entity) -> str | None:
        """Safely read an entity's current state string.

        Prefers the state machine (hass.states) over the entity's own
        `.state` property: that property requires the entity to be fully
        added to hass (self.hass set, entity_id assigned) and can raise
        AttributeError while the entity is still being set up or is being
        torn down (see issue #485). Falls back to the property directly,
        guarded against that AttributeError, for entities not (yet) tracked
        by the state machine.
        """
        entity_id = getattr(entity, "entity_id", None)
        if entity_id is not None:
            state = self.hass.states.get(entity_id)
            if state is not None:
                return state.state
        try:
            return entity.state
        except AttributeError:
            return None

    def _check_threshold(
        self, value, min_entity, max_entity, current_status, min_band: float = 0.0
    ):
        """Check a value against min/max thresholds with hysteresis.

        Returns STATE_LOW, STATE_HIGH, or STATE_OK.
        When already in a problem state, require the value to cross back
        by a margin (hysteresis band) before clearing.
        """
        min_state = self._entity_state(min_entity)
        max_state = self._entity_state(max_entity)
        try:
            min_val = float(min_state)
            max_val = float(max_state)
        except (ValueError, TypeError):
            _LOGGER.warning(
                "Threshold entity has non-numeric state "
                "(min=%s [%s], max=%s [%s]) — skipping check",
                getattr(min_entity, "entity_id", None),
                min_state,
                getattr(max_entity, "entity_id", None),
                max_state,
            )
            return current_status
        # Band is relative to the threshold being crossed, not the full
        # (max - min) span. A span-based band over-inflates the LOW margin for
        # wide-range sensors with a small minimum (e.g. conductivity 500-3000:
        # span band = 125, so a LOW would only clear above 625 -- far above the
        # 500 minimum, trapping clearly-recovered readings as a problem; see
        # issue #465). A threshold-relative band keeps a consistent ~5% margin
        # around each edge regardless of where the other bound sits.
        # Use the magnitude of the threshold so a negative threshold (e.g. a
        # sub-zero temperature minimum) still yields a positive band rather than
        # removing/reversing the hysteresis.
        # Cap each band at a span-based value so a wide threshold-relative band
        # can't exceed a narrow OK range (e.g. min=98, max=100): otherwise a
        # clear point would fall outside [min, max] and the state could never
        # return to OK (it would stick or flip straight to the opposite state).
        span = max_val - min_val
        span_band = span * HYSTERESIS_FRACTION
        band_low = min(abs(min_val) * HYSTERESIS_FRACTION, span_band)
        band_high = min(abs(max_val) * HYSTERESIS_FRACTION, span_band)
        # Never narrower than the sensor's noise (min_band), but at most half the
        # OK range so both clear points stay inside it.
        floor = min(min_band, span / 2)
        band_low = max(band_low, floor)
        band_high = max(band_high, floor)

        if value < min_val:
            new_status = STATE_LOW
        elif value > max_val:
            new_status = STATE_HIGH
        elif current_status == STATE_LOW and value <= min_val + band_low:
            new_status = STATE_LOW
        elif current_status == STATE_HIGH and value >= max_val - band_high:
            new_status = STATE_HIGH
        else:
            new_status = STATE_OK

        if new_status != current_status:
            _LOGGER.debug(
                "Threshold %s/%s: value=%.1f, range=[%.1f, %.1f], " "status %s -> %s",
                min_entity.entity_id,
                max_entity.entity_id,
                value,
                min_val,
                max_val,
                current_status,
                new_status,
            )
        return new_status

    def _log_problem_changes(self, problem_sensors: dict[str, tuple]) -> None:
        """Build self._problems from triggered sensors and log new/resolved problems to the HA logbook.

        Writes to the activity feed when a problem first appears or clears, but stays
        silent when the same problems persist across updates (avoids repeated entries).
        problem_sensors maps sensor_type -> (current_val, status, min_entity, max_entity).
        """

        def _threshold_str(threshold_entity) -> str:
            """Stringify a min/max threshold value, or 'unknown' if not numeric.

            A threshold entity can momentarily be unavailable/unknown; avoid
            writing a raw 'unavailable' into the problem entry or logbook.
            """
            raw = self._entity_state(threshold_entity)
            try:
                float(raw)
            except (ValueError, TypeError):
                return "unknown"
            return str(raw)

        self._problems = [
            {
                "sensor_type": st,
                "status": info[1],
                "current": str(info[0]),
                "min": _threshold_str(info[2]),
                "max": _threshold_str(info[3]),
            }
            for st, info in problem_sensors.items()
        ]

        new_problem_types = {p["sensor_type"] for p in self._problems}
        appeared = new_problem_types - self._logged_problem_types

        # A previously-logged problem is only "resolved" if its sensor now has a
        # reading (status not None) and is back in range. A sensor that dropped
        # out (unavailable -> status None) is *held*: not reported "back in
        # range" (we don't know if it recovered) and kept tracked so it isn't
        # re-logged as a new onset when it returns.
        cleared = self._logged_problem_types - new_problem_types
        resolved = {
            sensor_type
            for sensor_type in cleared
            if getattr(self, f"{sensor_type}_status", None) is not None
        }
        held = cleared - resolved

        # Log each newly appeared problem — result: one logbook entry per sensor per onset,
        # e.g. "moisture low — current: 15, min: 20"
        for p in self._problems:
            if p["sensor_type"] in appeared:
                threshold_label = "min" if p["status"] == STATE_LOW else "max"
                threshold_value = p["min"] if p["status"] == STATE_LOW else p["max"]
                log_entry(
                    self.hass,
                    display_name(self.hass, self),
                    f"{p['sensor_type'].replace('_', ' ')} {p['status'].lower()}"
                    f" — current: {p['current']}, {threshold_label}: {threshold_value}",
                    domain=DOMAIN,
                    entity_id=self.entity_id,
                )

        # Log each resolved problem — result: one logbook entry per sensor per recovery,
        # e.g. "moisture back in range"
        for sensor_type in resolved:
            log_entry(
                self.hass,
                display_name(self.hass, self),
                f"{sensor_type.replace('_', ' ')} back in range",
                domain=DOMAIN,
                entity_id=self.entity_id,
            )

        self._logged_problem_types = new_problem_types | held

    def _has_live_source_data(self) -> bool:
        """True once at least one upstream source sensor reports a numeric value."""
        for sensor in (
            self.sensor_moisture,
            self.sensor_conductivity,
            self.sensor_temperature,
            self.sensor_humidity,
            self.sensor_co2,
            self.sensor_soil_temperature,
            self.sensor_illuminance,
        ):
            if sensor is None:
                continue

            external_sensor = getattr(sensor, "external_sensor", None)
            if not external_sensor:
                continue

            state = self.hass.states.get(external_sensor)
            if (
                state is not None
                and self._safe_float(state.state, external_sensor) is not None
            ):
                return True

        return False

    # update() runs in a worker thread; add_job hands the work to the event loop

    def _watered(self) -> None:
        """Report a watering; with care tasks it ticks off the watering item."""
        if self.next_watering is not None:
            self.hass.add_job(self.next_watering.async_watered)
        self.hass.add_job(self._care_detected, CARE_WATER)

    @callback
    def _care_detected(self, care: str) -> None:
        """Hand a detected care to the care tasks, or report it on the event entity.

        While the care tasks are starting it waits for them, so that one
        watering is reported exactly once, by them.
        """
        if self.care_tasks is not None:
            if care == CARE_WATER:
                self.hass.async_create_task(self.care_tasks.async_watered())
            else:
                self.hass.async_create_task(self.care_tasks.async_fertilized())
        elif self.care_tasks_starting:
            self._care_seen_while_starting.add(care)
        elif self.care_events is not None:
            self.care_events[care].report()

    def predicted_watering_day(self) -> date | None:
        """The day the soil is confidently predicted to dry, if there is a forecast."""
        if self.next_watering is None:
            return None
        return self.next_watering.confident_dry_day

    async def async_care_progress(self) -> dict[str, dict]:
        """Per care type, the day it was last done and the open items, if known.

        Open items are None while there is no working list to read them from.
        """
        if self.care_tasks is not None and self.care_tasks.working:
            try:
                return await self.care_tasks.async_progress()
            except HomeAssistantError as err:
                _LOGGER.debug(
                    "Could not read %s for %s: %s",
                    self.care_tasks.todo_entity_id,
                    self.entity_id,
                    err,
                )
        last_done = {}
        open_items = {}
        for care, event in self.care_events.items():
            reported = last_reported(self.hass, event.entity_id)
            last_done[care] = reported[1].isoformat() if reported is not None else None
            open_items[care] = None
        return {"last_done": last_done, "open_items": open_items}

    async def async_mark_cared(self, care: str, done: date) -> None:
        """Record care given on `done`, as the plant.mark_cared action asks."""
        if self.care_tasks is not None:
            await self.care_tasks.async_mark_cared(care, done)
            return
        if self.care_tasks_starting:
            # The open item could not be ticked off yet
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key="care_tasks_starting",
                translation_placeholders={"entity_id": self.entity_id},
            )
        self.care_events[care].report(done)

    async def async_care_tasks_started(self, care_tasks: CareTasks) -> None:
        """Take the care tasks and hand over the care seen meanwhile."""
        self.care_tasks = care_tasks
        self.care_tasks_starting = False
        seen = self._care_seen_while_starting
        self._care_seen_while_starting = set()
        for care in sorted(seen):
            if care == CARE_WATER:
                await care_tasks.async_watered()
            else:
                await care_tasks.async_fertilized()

    def _soil_became_dry(self) -> None:
        """With care tasks, add a watering item."""
        if self.care_tasks is not None:
            self.hass.add_job(self.care_tasks.async_moisture_low)

    def _conductivity_became_low(self) -> None:
        """With care tasks, add a fertilize item."""
        if self.care_tasks is not None:
            self.hass.add_job(self.care_tasks.async_conductivity_low)

    def _fertilized(self) -> None:
        """Report a fertilizing; with care tasks it ticks off the fertilize item."""
        self.hass.add_job(self._care_detected, CARE_FERTILIZE)

    def _threshold_value(self, entity: Entity | None) -> float | None:
        """The threshold's number, or None while it is not numeric (warned elsewhere)."""
        try:
            return float(self._entity_state(entity))
        except (ValueError, TypeError):
            return None

    def _start_moisture_grace_period(self, previous: float, value: float) -> None:
        """Hold back "moisture high" for a while after a watering, if configured."""
        if self.moisture_grace_period <= 0:
            return
        self._moisture_grace_end_time = dt_util.now() + timedelta(
            seconds=self.moisture_grace_period
        )
        _LOGGER.debug(
            "Watering detected for %s: moisture rose from %.1f%% to %.1f%%. "
            "Grace period active until %s",
            self.entity_id,
            previous,
            value,
            self._moisture_grace_end_time,
        )

    def _soil_moist_enough_to_judge_conductivity(self, moisture: float | None) -> bool:
        """Conductivity falls with the moisture, so drying soil keeps its last status.

        Without a moisture reading every reading is judged.
        """
        if moisture is None:
            return True
        try:
            min_moisture = float(self._entity_state(self.min_moisture))
        except (ValueError, TypeError):
            # The moisture check has already warned about the threshold
            return True
        return moisture >= min_moisture + CONDUCTIVITY_JUDGE_MOISTURE_MARGIN

    def _conductivity_in_microsiemens(
        self, value: float, unit: str | None
    ) -> float | None:
        """The reading in µS/cm, the unit of the limits; None for a unit that is not a conductivity."""
        conductivity_unit = _conductivity_unit(unit)
        if conductivity_unit in ConductivityConverter.VALID_UNITS:
            return ConductivityConverter.convert(
                value, conductivity_unit, UnitOfConductivity.MICROSIEMENS_PER_CM
            )
        if unit != self._conductivity_unit_warned:
            _LOGGER.error(
                "%s reads conductivity from %s in %r, which is not a conductivity "
                "unit; conductivity is not judged until the sensor is replaced",
                self.sensor_conductivity.entity_id,
                self.sensor_conductivity.external_sensor,
                unit,
            )
            self._conductivity_unit_warned = unit
        return None

    def update(self) -> None:
        """Run on every update of the entities"""

        # Startup restore window: until a source delivers live data, keep the values
        # restored in async_added_to_hass instead of recomputing them to UNKNOWN/None.
        # Must sit ABOVE the per-sensor logic below -- that loop overwrites each
        # *_status to None as it runs, so a guard at the bottom would be too late.
        restore_ended = False
        if self._restored_state_active:
            if not self._has_live_source_data():
                return
            self._restored_state_active = False  # first live reading -> resume normal
            restore_ended = True

        new_state = STATE_OK
        known_state = False
        # Collects one compact tuple per triggered sensor: (current_val, status, min_entity, max_entity).
        # Converted to self._problems at the end of update() — adding a new sensor type
        # only requires one extra line at the trigger site.
        # TODO: document "how to add a new sensor type" in DEVELOPMENT.md and reference it here.
        _problem_sensors: dict[str, tuple] = {}

        moisture_val = None
        if self.sensor_moisture is not None:
            moisture_state = self.hass.states.get(self.sensor_moisture.entity_id)
            moisture = getattr(moisture_state, "state", None)
            moisture_val = self._safe_float(moisture, self.sensor_moisture.entity_id)
            if moisture_val is not None:
                known_state = True
                # A replaced sensor's first reading is a new baseline, not care
                moisture_source = moisture_state.attributes.get(ATTR_EXTERNAL_SENSOR)
                moisture_source_changed = self._moisture_source not in (
                    None,
                    moisture_source,
                )
                self._moisture_source = moisture_source
                if moisture_source_changed:
                    self._last_moisture_value = None
                    self._moisture_low_floor = None
                    self._moisture_cared_for_while_low = False

                # Detect watering event (rapid moisture increase)
                moisture_jumped = (
                    self._last_moisture_value is not None
                    and moisture_val - self._last_moisture_value
                    >= MOISTURE_INCREASE_THRESHOLD
                )
                if moisture_jumped:
                    self._start_moisture_grace_period(
                        self._last_moisture_value, moisture_val
                    )

                previous_moisture_value = self._last_moisture_value
                self._last_moisture_value = moisture_val

                previous_moisture_status = self.moisture_status
                self.moisture_status = self._check_threshold(
                    moisture_val,
                    self.min_moisture,
                    self.max_moisture,
                    self.moisture_status,
                    min_band=MOISTURE_HYSTERESIS_MIN_BAND,
                )
                # A changed minimum re-judges old readings: a soak in progress
                # counts from here on
                minimum = self._threshold_value(self.min_moisture)
                if minimum != self._moisture_floor_minimum:
                    self._moisture_floor_minimum = minimum
                    if self._moisture_low_floor is not None:
                        self._moisture_low_floor = moisture_val
                if self.moisture_status != STATE_LOW:
                    self._moisture_cared_for_while_low = False
                if (
                    self.moisture_status == STATE_LOW
                    and not self._moisture_cared_for_while_low
                ):
                    self._moisture_low_floor = _lowest(
                        self._moisture_low_floor, moisture_val
                    )
                no_longer_dry = self.moisture_status in (STATE_OK, STATE_HIGH)
                # Watered: a quick rise, a soak that lifted the soil clear of dry,
                # or the first reading after a restart when the restored status was dry
                soaked = no_longer_dry and _rose_out_of_low(
                    self._moisture_low_floor,
                    moisture_val,
                    MOISTURE_INCREASE_THRESHOLD * SOAK_RISE_FRACTION,
                )
                restored_dry_but_not_now = (
                    no_longer_dry
                    and previous_moisture_status == STATE_LOW
                    and previous_moisture_value is None
                    and not moisture_source_changed
                )
                if moisture_jumped or soaked or restored_dry_but_not_now:
                    self._moisture_low_floor = None
                    self._moisture_cared_for_while_low = (
                        self.moisture_status == STATE_LOW
                    )
                    self._watered()
                # The restored status may already be Low: the first live reading counts
                if self.moisture_status == STATE_LOW and (
                    previous_moisture_status != STATE_LOW or restore_ended
                ):
                    self._soil_became_dry()

                # Apply grace period logic: only suppress "high" problems during grace period
                # Allow "low" problems (needs water) to trigger immediately
                if self.moisture_trigger:
                    if self.moisture_status == STATE_LOW:
                        new_state = STATE_PROBLEM
                        _problem_sensors[ATTR_MOISTURE] = (
                            moisture_val,
                            self.moisture_status,
                            self.min_moisture,
                            self.max_moisture,
                        )
                    elif self.moisture_status == STATE_HIGH:
                        now = dt_util.now()
                        if (
                            self._moisture_grace_end_time is not None
                            and now < self._moisture_grace_end_time
                        ):
                            # Grace period active - suppress high moisture problem
                            remaining = (
                                self._moisture_grace_end_time - now
                            ).total_seconds()
                            _LOGGER.debug(
                                "Moisture high for %s but grace period active "
                                "(%.0f seconds remaining) - not reporting problem",
                                self.entity_id,
                                remaining,
                            )
                        else:
                            # Grace period expired or not active - report problem
                            new_state = STATE_PROBLEM
                            _problem_sensors[ATTR_MOISTURE] = (
                                moisture_val,
                                self.moisture_status,
                                self.min_moisture,
                                self.max_moisture,
                            )
                            if self._moisture_grace_end_time is not None:
                                _LOGGER.debug(
                                    "Moisture grace period expired for %s - "
                                    "reporting high moisture problem",
                                    self.entity_id,
                                )
                                self._moisture_grace_end_time = None
            else:
                # Reset status and tracking when sensor is unavailable or non-numeric
                self.moisture_status = None
                self._last_moisture_value = None
                self._moisture_low_floor = None
                self._moisture_cared_for_while_low = False
                self._moisture_grace_end_time = None
        else:
            # Reset status and tracking when sensor is removed
            self.moisture_status = None
            self._last_moisture_value = None
            self._moisture_low_floor = None
            self._moisture_cared_for_while_low = False
            self._moisture_grace_end_time = None

        if self.sensor_conductivity is not None:
            conductivity_state = self.hass.states.get(
                self.sensor_conductivity.entity_id
            )
            conductivity = getattr(conductivity_state, "state", None)
            conductivity_val = self._safe_float(
                conductivity, self.sensor_conductivity.entity_id
            )
            # Readings, limits and baselines are all compared in µS/cm
            if conductivity_val is not None:
                conductivity_val = self._conductivity_in_microsiemens(
                    conductivity_val,
                    conductivity_state.attributes.get(ATTR_UNIT_OF_MEASUREMENT),
                )
            if conductivity_val is not None:
                known_state = True
                conductivity_source = conductivity_state.attributes.get(
                    ATTR_EXTERNAL_SENSOR
                )
                conductivity_source_changed = self._conductivity_source not in (
                    None,
                    conductivity_source,
                )
                self._conductivity_source = conductivity_source
                if conductivity_source_changed:
                    self._last_conductivity_value = None
                    self._conductivity_low_floor = None
                    self._conductivity_cared_for_while_low = False
                conductivity_jumped = (
                    self._last_conductivity_value is not None
                    and conductivity_val - self._last_conductivity_value
                    >= CONDUCTIVITY_INCREASE_THRESHOLD
                )
                previous_conductivity_value = self._last_conductivity_value
                self._last_conductivity_value = conductivity_val
                previous_conductivity_status = self.conductivity_status
                # A sample taken in dry soil stays unjudged when only the moisture
                # rises; the meter is rewritten on every update, so its last change
                # marks the sample
                sample_time = conductivity_state.last_updated
                if not self._soil_moist_enough_to_judge_conductivity(moisture_val):
                    self._dry_conductivity_sample = sample_time
                elif sample_time != self._dry_conductivity_sample:
                    self.conductivity_status = self._check_threshold(
                        conductivity_val,
                        self.min_conductivity,
                        self.max_conductivity,
                        self.conductivity_status,
                    )
                if self.conductivity_status == STATE_LOW and (
                    previous_conductivity_status != STATE_LOW or restore_ended
                ):
                    self._conductivity_became_low()
                minimum = self._threshold_value(self.min_conductivity)
                if minimum != self._conductivity_floor_minimum:
                    self._conductivity_floor_minimum = minimum
                    if self._conductivity_low_floor is not None:
                        self._conductivity_low_floor = conductivity_val
                if self.conductivity_status != STATE_LOW:
                    self._conductivity_cared_for_while_low = False
                if (
                    self.conductivity_status == STATE_LOW
                    and not self._conductivity_cared_for_while_low
                ):
                    self._conductivity_low_floor = _lowest(
                        self._conductivity_low_floor, conductivity_val
                    )
                no_longer_low = self.conductivity_status in (STATE_OK, STATE_HIGH)
                # Fertilized: a quick rise, a slow rise that lifted the reading
                # clear of low, or the first reading after a restart when the
                # restored status was low
                rose_clear_of_low = no_longer_low and _rose_out_of_low(
                    self._conductivity_low_floor,
                    conductivity_val,
                    CONDUCTIVITY_INCREASE_THRESHOLD * SOAK_RISE_FRACTION,
                )
                restored_low_but_not_now = (
                    no_longer_low
                    and previous_conductivity_status == STATE_LOW
                    and previous_conductivity_value is None
                    and not conductivity_source_changed
                )
                if conductivity_jumped or rose_clear_of_low or restored_low_but_not_now:
                    self._conductivity_low_floor = None
                    self._conductivity_cared_for_while_low = (
                        self.conductivity_status == STATE_LOW
                    )
                    self._fertilized()
                if (
                    self.conductivity_status in (STATE_LOW, STATE_HIGH)
                    and self.conductivity_trigger
                ):
                    new_state = STATE_PROBLEM
                    _problem_sensors[ATTR_CONDUCTIVITY] = (
                        conductivity_val,
                        self.conductivity_status,
                        self.min_conductivity,
                        self.max_conductivity,
                    )
            else:
                # Reset status and tracking when the sensor is unavailable,
                # non-numeric or not in a conductivity unit
                self.conductivity_status = None
                self._last_conductivity_value = None
                self._conductivity_low_floor = None
                self._conductivity_cared_for_while_low = False
        else:
            # Reset status and tracking when sensor is removed
            self.conductivity_status = None
            self._last_conductivity_value = None
            self._conductivity_low_floor = None
            self._conductivity_cared_for_while_low = False

        if self.sensor_temperature is not None:
            temperature = getattr(
                self.hass.states.get(self.sensor_temperature.entity_id), "state", None
            )
            temperature_val = self._safe_float(
                temperature, self.sensor_temperature.entity_id
            )
            if temperature_val is not None:
                known_state = True
                self.temperature_status = self._check_threshold(
                    temperature_val,
                    self.min_temperature,
                    self.max_temperature,
                    self.temperature_status,
                )
                if (
                    self.temperature_status in (STATE_LOW, STATE_HIGH)
                    and self.temperature_trigger
                ):
                    new_state = STATE_PROBLEM
                    _problem_sensors[ATTR_TEMPERATURE] = (
                        temperature_val,
                        self.temperature_status,
                        self.min_temperature,
                        self.max_temperature,
                    )
            else:
                # Reset status when sensor is unavailable or non-numeric
                self.temperature_status = None
        else:
            # Reset status when sensor is removed
            self.temperature_status = None

        if self.sensor_humidity is not None:
            humidity = getattr(
                self.hass.states.get(self.sensor_humidity.entity_id), "state", None
            )
            humidity_val = self._safe_float(humidity, self.sensor_humidity.entity_id)
            if humidity_val is not None:
                known_state = True
                self.humidity_status = self._check_threshold(
                    humidity_val,
                    self.min_humidity,
                    self.max_humidity,
                    self.humidity_status,
                )
                if (
                    self.humidity_status in (STATE_LOW, STATE_HIGH)
                    and self.humidity_trigger
                ):
                    new_state = STATE_PROBLEM
                    _problem_sensors[ATTR_HUMIDITY] = (
                        humidity_val,
                        self.humidity_status,
                        self.min_humidity,
                        self.max_humidity,
                    )
            else:
                # Reset status when sensor is unavailable or non-numeric
                self.humidity_status = None
        else:
            # Reset status when sensor is removed
            self.humidity_status = None

        if self.sensor_co2 is not None:
            co2 = getattr(
                self.hass.states.get(self.sensor_co2.entity_id), "state", None
            )
            co2_val = self._safe_float(co2, self.sensor_co2.entity_id)
            if co2_val is not None:
                known_state = True
                self.co2_status = self._check_threshold(
                    co2_val, self.min_co2, self.max_co2, self.co2_status
                )
                if self.co2_status in (STATE_LOW, STATE_HIGH) and self.co2_trigger:
                    new_state = STATE_PROBLEM
                    _problem_sensors[ATTR_CO2] = (
                        co2_val,
                        self.co2_status,
                        self.min_co2,
                        self.max_co2,
                    )
            else:
                # Reset status when sensor is unavailable or non-numeric
                self.co2_status = None
        else:
            # Reset status when sensor is removed
            self.co2_status = None

        if self.sensor_soil_temperature is not None:
            soil_temp = getattr(
                self.hass.states.get(self.sensor_soil_temperature.entity_id),
                "state",
                None,
            )
            soil_temp_val = self._safe_float(
                soil_temp, self.sensor_soil_temperature.entity_id
            )
            if soil_temp_val is not None:
                known_state = True
                self.soil_temperature_status = self._check_threshold(
                    soil_temp_val,
                    self.min_soil_temperature,
                    self.max_soil_temperature,
                    self.soil_temperature_status,
                )
                if (
                    self.soil_temperature_status in (STATE_LOW, STATE_HIGH)
                    and self.soil_temperature_trigger
                ):
                    new_state = STATE_PROBLEM
                    _problem_sensors[ATTR_SOIL_TEMPERATURE] = (
                        soil_temp_val,
                        self.soil_temperature_status,
                        self.min_soil_temperature,
                        self.max_soil_temperature,
                    )
            else:
                # Reset status when sensor is unavailable or non-numeric
                self.soil_temperature_status = None
        else:
            # Reset status when sensor is removed
            self.soil_temperature_status = None

        # Check the instant values for illuminance against "max"
        # Ignoring "min" value for illuminance as it would probably trigger every night
        # Skip if source provides PPFD (thresholds are in lux, not PPFD)
        if self.sensor_illuminance is not None:
            # Check if source is PPFD - skip threshold check if so
            if self._is_ppfd_source():
                # PPFD source - skip threshold check (thresholds are in lux)
                # DLI problem detection still works
                self.illuminance_status = None
            else:
                illuminance = getattr(
                    self.hass.states.get(self.sensor_illuminance.entity_id),
                    "state",
                    None,
                )
                illuminance_val = self._safe_float(
                    illuminance, self.sensor_illuminance.entity_id
                )
                if illuminance_val is not None:
                    known_state = True
                    self.illuminance_status = self._check_threshold(
                        illuminance_val,
                        self.min_illuminance,
                        self.max_illuminance,
                        self.illuminance_status,
                    )
                    if (
                        self.illuminance_status == STATE_HIGH
                        and self.illuminance_trigger
                    ):
                        new_state = STATE_PROBLEM
                        _problem_sensors[ATTR_ILLUMINANCE] = (
                            illuminance_val,
                            self.illuminance_status,
                            self.min_illuminance,
                            self.max_illuminance,
                        )
                else:
                    # Reset status when sensor is unavailable or non-numeric
                    self.illuminance_status = None
        else:
            # Reset status when sensor is removed
            self.illuminance_status = None

        # - Checking Low values would create "problem" every night...
        # Check DLI from the previous day against max/min DLI
        if (
            self.dli is not None
            and self.dli.native_value is not None
            and self.dli.native_value != STATE_UNKNOWN
            and self.dli.native_value != STATE_UNAVAILABLE
        ):
            known_state = True
            try:
                dli_value = float(self.dli.extra_state_attributes.get("last_period", 0))
            except (ValueError, TypeError):
                _LOGGER.debug(
                    "DLI last_period has non-numeric value: %s",
                    self.dli.extra_state_attributes.get("last_period"),
                )
                dli_value = 0
            if dli_value > 0:
                self.dli_status = self._check_threshold(
                    dli_value, self.min_dli, self.max_dli, self.dli_status
                )
            else:
                self.dli_status = STATE_OK
            if self.dli_status in (STATE_LOW, STATE_HIGH) and self.dli_trigger:
                new_state = STATE_PROBLEM
                _problem_sensors[ATTR_DLI] = (
                    dli_value,
                    self.dli_status,
                    self.min_dli,
                    self.max_dli,
                )
        else:
            # Reset DLI status when sensor is unavailable or removed
            self.dli_status = None

        # Check VPD (computed from temperature + humidity)
        if self.vpd is not None and self.vpd.native_value is not None:
            vpd_val = self._safe_float(self.vpd.native_value, self.vpd.entity_id)
            if vpd_val is not None:
                known_state = True
                self.vpd_status = self._check_threshold(
                    vpd_val, self.min_vpd, self.max_vpd, self.vpd_status
                )
                if self.vpd_status in (STATE_LOW, STATE_HIGH) and self.vpd_trigger:
                    new_state = STATE_PROBLEM
                    _problem_sensors[ATTR_VPD] = (
                        vpd_val,
                        self.vpd_status,
                        self.min_vpd,
                        self.max_vpd,
                    )
            else:
                self.vpd_status = None
        else:
            self.vpd_status = None

        if not known_state:
            new_state = STATE_UNKNOWN

        if new_state != self._attr_state:
            _LOGGER.debug(
                "Plant %s state changed: %s -> %s",
                self.entity_id,
                self._attr_state,
                new_state,
            )
        self._attr_state = new_state

        # Reconcile problems / write logbook entries only when we have live data.
        # When known_state is False (a sensor dropout, or the restore window
        # ending with no live reading), _problem_sensors is empty and running the
        # diff would treat every active problem as resolved and emit false
        # "back in range" entries. Skipping leaves _problems and
        # _logged_problem_types untouched (last known state held). Placed after
        # self._attr_state is set so the computed state is already stored for the
        # next cycle even if a logbook write were to raise (which would otherwise
        # make HA skip this cycle's state write).
        if known_state:
            self._log_problem_changes(_problem_sensors)
        # Note: do NOT call self.update_registry() here. update() runs in
        # an executor thread (HA's polling), and device_registry.async_get_or_create
        # raises in HA 2026.5+ when called off the event loop. Device-registry
        # updates are handled by the async paths (async_added_to_hass,
        # update_plant_options, refresh_plant_from_openplantbook), which fire
        # whenever model/manufacturer can actually change.

    @property
    def data_source(self) -> str | None:
        """Currently unused. For future use"""
        return None

    def update_registry(self) -> None:
        """Update registry with correct data"""
        # Is there a better way to add an entity to the device registry?

        device_registry = dr.async_get(self.hass)
        device = device_registry.async_get_or_create(
            config_entry_id=self._config.entry_id,
            identifiers={(DOMAIN, self.unique_id)},
            name=self.name,
            model=self.display_species,
            manufacturer=self.data_source,
        )
        if self._device_id is None:
            self._device_id = device.id

    async def async_added_to_hass(self) -> None:
        """Restore plant state and status attributes on startup."""
        await super().async_added_to_hass()
        self.update_registry()

        if last_state := await self.async_get_last_state():
            if last_state.state not in (STATE_UNKNOWN, STATE_UNAVAILABLE):
                self._attr_state = last_state.state
                self._restored_state_active = True  # only latch on a real restore

            attrs = last_state.attributes
            for attr in (
                ATTR_MOISTURE,
                ATTR_TEMPERATURE,
                ATTR_CONDUCTIVITY,
                ATTR_ILLUMINANCE,
                ATTR_HUMIDITY,
                ATTR_CO2,
                ATTR_SOIL_TEMPERATURE,
                ATTR_DLI,
                ATTR_VPD,
            ):
                setattr(self, f"{attr}_status", attrs.get(f"{attr}_status"))

            # Restore the active problems and which problem types were already
            # logged, so they survive the restore window and active problems are
            # not re-logged as new onsets after a restart / reload.
            restored_problems = attrs.get(ATTR_PROBLEMS)
            if isinstance(restored_problems, list) and restored_problems:
                self._problems = list(restored_problems)
                self._logged_problem_types = {
                    problem["sensor_type"]
                    for problem in restored_problems
                    if isinstance(problem, dict) and problem.get("sensor_type")
                }

        # Bound the startup restore window: if no source ever delivers live
        # data, end the window after the grace period so the restored plant
        # state is not held indefinitely.
        if self._restored_state_active:
            self.async_on_remove(
                async_call_later(
                    self.hass, RESTORE_GRACE_PERIOD, self._end_restore_window
                )
            )

    @callback
    def async_entity_id_changed(self, old_entity_id: str) -> None:
        """Take entity_id changes in place (HA 2026.11+).

        A rename of a plant entity reloads the plant, which resubscribes
        everything under the new entity_id (see async_setup_entry).
        """
        if (parent := getattr(super(), "async_entity_id_changed", None)) is not None:
            parent(old_entity_id)

    @callback
    def _end_restore_window(self, _now: datetime | None = None) -> None:
        """End the startup restore window once the grace period elapses."""
        if not self._restored_state_active:
            return
        _LOGGER.debug(
            "Restore grace period elapsed for %s; resuming live state",
            self.entity_id,
        )
        self._restored_state_active = False
        self.async_schedule_update_ha_state(True)
