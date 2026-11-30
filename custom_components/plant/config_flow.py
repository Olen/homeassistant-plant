"""Config flow for Custom Plant integration."""

from __future__ import annotations

import logging
import re
import urllib.parse
from typing import TYPE_CHECKING, Any

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.components.local_todo.const import CONF_STORAGE_KEY
from homeassistant.components.sensor import DOMAIN as SENSOR_DOMAIN, SensorDeviceClass
from homeassistant.config_entries import ConfigFlowResult
from homeassistant.const import (
    ATTR_DEVICE_CLASS,
    ATTR_DOMAIN,
    ATTR_ENTITY_PICTURE,
    ATTR_NAME,
    UnitOfTemperature,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.data_entry_flow import UnknownHandler
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import (
    config_validation as cv,
    entity_registry as er,
)
from homeassistant.helpers.network import NoURLAvailableError, get_url
from homeassistant.helpers.selector import selector
from homeassistant.util import slugify
from homeassistant.util.unit_conversion import TemperatureConverter

from .care import CareSettings, care_settings, missing_todo_features
from .const import (
    ATTR_CARE,
    ATTR_DEVICE,
    ATTR_ENTITY,
    ATTR_LIMITS,
    ATTR_OPTIONS,
    ATTR_SEARCH_FOR,
    ATTR_SELECT,
    ATTR_SENSORS,
    ATTR_SPECIES,
    CARE_MODE_INTERVAL,
    CONF_MAX_CONDUCTIVITY,
    CONF_MAX_DLI,
    CONF_MAX_HUMIDITY,
    CONF_MAX_ILLUMINANCE,
    CONF_MAX_MOISTURE,
    CONF_MAX_SOIL_TEMPERATURE,
    CONF_MAX_TEMPERATURE,
    CONF_MAX_VPD,
    CONF_MIN_CONDUCTIVITY,
    CONF_MIN_DLI,
    CONF_MIN_HUMIDITY,
    CONF_MIN_ILLUMINANCE,
    CONF_MIN_MOISTURE,
    CONF_MIN_SOIL_TEMPERATURE,
    CONF_MIN_TEMPERATURE,
    CONF_MIN_VPD,
    DATA_SOURCE,
    DATA_SOURCE_PLANTBOOK,
    DEFAULT_MAX_CONDUCTIVITY,
    DEFAULT_MAX_DLI,
    DEFAULT_MAX_HUMIDITY,
    DEFAULT_MAX_ILLUMINANCE,
    DEFAULT_MAX_MOISTURE,
    DEFAULT_MAX_SOIL_TEMPERATURE,
    DEFAULT_MAX_TEMPERATURE,
    DEFAULT_MAX_VPD,
    DEFAULT_MIN_CONDUCTIVITY,
    DEFAULT_MIN_DLI,
    DEFAULT_MIN_HUMIDITY,
    DEFAULT_MIN_ILLUMINANCE,
    DEFAULT_MIN_MOISTURE,
    DEFAULT_MIN_SOIL_TEMPERATURE,
    DEFAULT_MIN_TEMPERATURE,
    DEFAULT_MIN_VPD,
    DEFAULT_MOISTURE_GRACE_PERIOD,
    DEFAULT_WATER_LEAD_DAYS,
    DOMAIN,
    DOMAIN_PLANTBOOK,
    FLOW_CARE_TODO,
    FLOW_CARE_TODO_NEW,
    FLOW_CO2_TRIGGER,
    FLOW_CONDUCTIVITY_TRIGGER,
    FLOW_DLI_TRIGGER,
    FLOW_ERROR_NOTFOUND,
    FLOW_FERTILIZE_INTERVAL,
    FLOW_FORCE_SPECIES_UPDATE,
    FLOW_HUMIDITY_TRIGGER,
    FLOW_ILLUMINANCE_TRIGGER,
    FLOW_LIMITS_TEMPERATURE_UNIT,
    FLOW_MOISTURE_GRACE_PERIOD,
    FLOW_MOISTURE_TRIGGER,
    FLOW_PLANT_INFO,
    FLOW_PLANT_LIMITS,
    FLOW_PRUNE_INTERVAL,
    FLOW_REPOT_INTERVAL,
    FLOW_RIGHT_PLANT,
    FLOW_SENSOR_CO2,
    FLOW_SENSOR_CONDUCTIVITY,
    FLOW_SENSOR_HUMIDITY,
    FLOW_SENSOR_ILLUMINANCE,
    FLOW_SENSOR_MOISTURE,
    FLOW_SENSOR_SOIL_TEMPERATURE,
    FLOW_SENSOR_SOURCE_DEVICE,
    FLOW_SENSOR_TEMPERATURE,
    FLOW_SOIL_TEMPERATURE_TRIGGER,
    FLOW_STRING_DESCRIPTION,
    FLOW_TEMP_UNIT,
    FLOW_TEMPERATURE_TRIGGER,
    FLOW_VPD_TRIGGER,
    FLOW_WATER_INTERVAL,
    FLOW_WATER_LEAD_DAYS,
    OPB_DISPLAY_PID,
    URL_SCHEME_HTTP,
    URL_SCHEME_MEDIA_SOURCE,
)
from .plant_helpers import PlantHelper
from .summary import SUMMARY_TITLE, SUMMARY_UNIQUE_ID, is_summary_entry

if TYPE_CHECKING:
    from . import PlantDevice

_LOGGER = logging.getLogger(__name__)

SENSOR_SCHEMA_FIELDS = [
    (FLOW_SENSOR_TEMPERATURE, SensorDeviceClass.TEMPERATURE),
    (FLOW_SENSOR_MOISTURE, SensorDeviceClass.MOISTURE),
    (FLOW_SENSOR_CONDUCTIVITY, SensorDeviceClass.CONDUCTIVITY),
    (FLOW_SENSOR_ILLUMINANCE, SensorDeviceClass.ILLUMINANCE),
    (FLOW_SENSOR_HUMIDITY, SensorDeviceClass.HUMIDITY),
    (FLOW_SENSOR_CO2, SensorDeviceClass.CO2),
    (FLOW_SENSOR_SOIL_TEMPERATURE, SensorDeviceClass.TEMPERATURE),
]


def _is_soil_sensor(entry: er.RegistryEntry) -> bool:
    """Tell whether an entity's id, name or translation key mentions soil."""
    labels = (entry.entity_id, entry.name, entry.original_name, entry.translation_key)
    return any("soil" in label.lower() for label in labels if label)


def _sensors_from_device(hass: HomeAssistant, device_id: str) -> dict[str, str]:
    """Map a device's sensor entities onto the plant's sensor fields.

    Matched by device class, which is what the entity selectors on this form
    filter by too — so anything offered here is also pickable by hand. A device
    class with several candidates is left blank rather than guessed: binding
    the wrong probe silently is worse than one extra dropdown.

    Temperature is the exception, since two fields share that device class: a
    single temperature entity naming soil goes to soil temperature, and a
    single remaining one goes to (air) temperature.
    """
    registry = er.async_get(hass)
    candidates: dict[str, list[er.RegistryEntry]] = {}
    for entry in er.async_entries_for_device(registry, device_id):
        if entry.domain != SENSOR_DOMAIN:
            continue
        device_class = entry.device_class or entry.original_device_class
        if device_class is None:
            continue
        candidates.setdefault(str(device_class), []).append(entry)

    matched: dict[str, str] = {}
    soil = [
        entry
        for entry in candidates.get(str(SensorDeviceClass.TEMPERATURE), [])
        if _is_soil_sensor(entry)
    ]
    if len(soil) == 1:
        matched[FLOW_SENSOR_SOIL_TEMPERATURE] = soil[0].entity_id

    for key, device_class in SENSOR_SCHEMA_FIELDS:
        if key in matched:
            continue
        # Two fields share SensorDeviceClass.TEMPERATURE; whichever comes
        # first in SENSOR_SCHEMA_FIELDS claims a single candidate.
        unclaimed = [
            entry.entity_id
            for entry in candidates.get(str(device_class), [])
            if entry.entity_id not in matched.values()
        ]
        if len(unclaimed) == 1:
            matched[key] = unclaimed[0]
    return matched


def _merge_source_device(
    hass: HomeAssistant,
    user_input: dict[str, Any],
    shown: dict[str, Any],
    filled: dict[str, str],
) -> tuple[dict[str, Any], dict[str, str]] | None:
    """Pre-fill the sensor fields from a newly picked source device.

    Only empty fields are filled, plus fields still holding what an earlier
    device pick filled in, so switching devices swaps its own fills. Anything
    else (a sensor picked by hand, or one already configured on the plant) is
    left alone; clear a field to have the device fill it.

    ``shown`` holds the values the form was last displayed with, and
    ``filled`` the fields the picker itself has filled in so far.

    Returns the values to re-show the form with and the updated picker fills,
    or None when the submission carries no new device and should be processed
    as a normal submit.
    """
    device_id = user_input.get(FLOW_SENSOR_SOURCE_DEVICE)
    if not device_id or device_id == shown.get(FLOW_SENSOR_SOURCE_DEVICE):
        return None
    # Earlier fills the user left untouched are still the picker's to replace.
    fills = {
        key: entity_id
        for key, entity_id in filled.items()
        if user_input.get(key) == entity_id
    }
    merged = dict(user_input)
    for key, entity_id in _sensors_from_device(hass, device_id).items():
        submitted = user_input.get(key)
        if not submitted or submitted == fills.get(key):
            merged[key] = entity_id
            fills[key] = entity_id
    return merged, fills


def _build_sensor_schema(defaults: dict[str, Any] | None = None) -> dict:
    """Build sensor selection schema, optionally pre-filled with current values."""
    defaults = defaults or {}
    schema = {}

    source_device = defaults.get(FLOW_SENSOR_SOURCE_DEVICE)
    if source_device:
        device_key = vol.Optional(
            FLOW_SENSOR_SOURCE_DEVICE,
            description={"suggested_value": source_device},
        )
    else:
        device_key = vol.Optional(FLOW_SENSOR_SOURCE_DEVICE)
    schema[device_key] = selector(
        {
            ATTR_DEVICE: {
                ATTR_ENTITY: {
                    ATTR_DOMAIN: SENSOR_DOMAIN,
                    ATTR_DEVICE_CLASS: sorted(
                        {str(device_class) for _, device_class in SENSOR_SCHEMA_FIELDS}
                    ),
                }
            }
        }
    )

    for key, device_class in SENSOR_SCHEMA_FIELDS:
        current = defaults.get(key)
        if current:
            vol_key = vol.Optional(key, description={"suggested_value": current})
        else:
            vol_key = vol.Optional(key)
        schema[vol_key] = selector(
            {
                ATTR_ENTITY: {
                    ATTR_DEVICE_CLASS: device_class,
                    ATTR_DOMAIN: SENSOR_DOMAIN,
                }
            }
        )
    return schema


class PlantConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Plants."""

    VERSION = 1

    def __init__(self) -> None:
        """Initialize the config flow."""
        self.plant_info: dict[str, Any] = {}
        self.error: str | None = None
        self.sensor_form_values: dict[str, Any] = {}
        self.sensor_device_fills: dict[str, str] = {}

    @staticmethod
    @callback
    def async_get_options_flow(
        config_entry: config_entries.ConfigEntry,
    ) -> OptionsFlowHandler:
        """Create the options flow."""
        return OptionsFlowHandler()

    @classmethod
    @callback
    def async_supports_options_flow(
        cls, config_entry: config_entries.ConfigEntry
    ) -> bool:
        """Only plants have options."""
        return not is_summary_entry(config_entry)

    async def async_step_system(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Create the plant summary entry, which asks nothing."""
        await self.async_set_unique_id(SUMMARY_UNIQUE_ID)
        self._abort_if_unique_id_configured()
        return self.async_create_entry(title=SUMMARY_TITLE, data={})

    async def async_step_import(self, import_input: dict[str, Any]) -> ConfigFlowResult:
        """Import config from configuration.yaml."""
        _LOGGER.debug(import_input)
        return self.async_create_entry(
            title=import_input[FLOW_PLANT_INFO][ATTR_NAME],
            data=import_input,
        )

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle the initial step - name and species only."""
        errors = {}
        if user_input is not None:
            _LOGGER.debug("User Input %s", user_input)
            # Validate user input
            valid = await self.validate_step_1(user_input)
            if valid:
                # Store info to use in next step
                self.plant_info = user_input
                self.plant_info[ATTR_SEARCH_FOR] = user_input[ATTR_SPECIES]
                _LOGGER.debug("Plant_info: %s", self.plant_info)

                # Return the form of the next step
                return await self.async_step_select_species()

        # Specify items in the order they are to be displayed in the UI
        if self.error == FLOW_ERROR_NOTFOUND:
            errors[ATTR_SPECIES] = self.error
        data_schema = {
            vol.Required(ATTR_NAME, default=self.plant_info.get(ATTR_NAME)): cv.string,
            vol.Optional(
                ATTR_SPECIES, default=self.plant_info.get(ATTR_SPECIES, "")
            ): cv.string,
        }

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(data_schema),
            errors=errors,
            description_placeholders={"opb_search": self.plant_info.get(ATTR_SPECIES)},
        )

    async def async_step_select_species(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Search the OpenPlantbook."""
        errors = {}

        if user_input is not None:
            _LOGGER.debug("User Input %s", user_input)

            # Check if the user wants to re-search with a different term
            new_search = user_input.get(ATTR_SEARCH_FOR, "").strip()
            if new_search and new_search != self.plant_info.get(ATTR_SEARCH_FOR, ""):
                self.plant_info[ATTR_SEARCH_FOR] = new_search
                self.plant_info[ATTR_SPECIES] = new_search
                # Re-show this step with new search results
                return await self.async_step_select_species()

            # Validate user input
            valid = await self.validate_step_2(user_input)
            if valid:
                # Store info to use in next step
                self.plant_info[DATA_SOURCE] = DOMAIN_PLANTBOOK
                self.plant_info[ATTR_SPECIES] = user_input[ATTR_SPECIES]

                # Return the form of the next step
                _LOGGER.debug("Plant_info: %s", self.plant_info)
                return await self.async_step_sensors()
        plant_helper = PlantHelper(self.hass)
        search_result = await plant_helper.openplantbook_search(
            species=self.plant_info[ATTR_SEARCH_FOR]
        )
        if search_result is None:
            return await self.async_step_sensors()
        dropdown = []
        for pid, display_pid in search_result.items():
            dropdown.append({"label": display_pid, "value": pid})
        _LOGGER.debug("Dropdown: %s", dropdown)
        data_schema = {}
        data_schema[
            vol.Optional(
                ATTR_SEARCH_FOR,
                default=self.plant_info.get(ATTR_SEARCH_FOR, ""),
            )
        ] = cv.string
        data_schema[ATTR_SPECIES] = selector({ATTR_SELECT: {ATTR_OPTIONS: dropdown}})

        return self.async_show_form(
            step_id="select_species",
            data_schema=vol.Schema(data_schema),
            errors=errors,
            description_placeholders={
                "opb_search": self.plant_info[ATTR_SPECIES],
                FLOW_STRING_DESCRIPTION: "Results from OpenPlantbook",
            },
        )

    async def async_step_sensors(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle sensor selection step."""
        if user_input is not None:
            _LOGGER.debug("User Input (sensors) %s", user_input)
            prefilled = _merge_source_device(
                self.hass,
                user_input,
                self.sensor_form_values,
                self.sensor_device_fills,
            )
            if prefilled is not None:
                self.sensor_form_values, self.sensor_device_fills = prefilled
                return self.async_show_form(
                    step_id="sensors",
                    data_schema=vol.Schema(
                        _build_sensor_schema(self.sensor_form_values)
                    ),
                )
            # Store sensor selections in plant_info
            for key in (
                FLOW_SENSOR_TEMPERATURE,
                FLOW_SENSOR_MOISTURE,
                FLOW_SENSOR_CONDUCTIVITY,
                FLOW_SENSOR_ILLUMINANCE,
                FLOW_SENSOR_HUMIDITY,
                FLOW_SENSOR_CO2,
                FLOW_SENSOR_SOIL_TEMPERATURE,
            ):
                self.plant_info[key] = user_input.get(key)
            _LOGGER.debug("Plant_info: %s", self.plant_info)
            return await self.async_step_limits()

        # A fresh, empty form; also reached again via "wrong plant" on the
        # limits step, so forget any device picked on an earlier pass.
        self.sensor_form_values = {}
        self.sensor_device_fills = {}
        return self.async_show_form(
            step_id="sensors",
            data_schema=vol.Schema(_build_sensor_schema()),
        )

    async def async_step_limits(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle max/min values."""

        plant_helper = PlantHelper(self.hass)
        if user_input is not None:
            _LOGGER.debug("User Input %s", user_input)
            # Validate user input
            valid = await self.validate_step_3(user_input)
            if (
                plant_helper.has_openplantbook
                and self.plant_info.get(ATTR_SEARCH_FOR)
                and self.plant_info.get(DATA_SOURCE) == DOMAIN_PLANTBOOK
                and not user_input.get(FLOW_RIGHT_PLANT)
            ):
                return await self.async_step_select_species()
            if valid:
                self.plant_info[ATTR_ENTITY_PICTURE] = user_input.get(
                    ATTR_ENTITY_PICTURE
                )
                self.plant_info[OPB_DISPLAY_PID] = user_input.get(OPB_DISPLAY_PID)
                if not self.plant_info[ATTR_SPECIES]:
                    self.plant_info[ATTR_SPECIES] = self.plant_info[OPB_DISPLAY_PID]
                user_input.pop(ATTR_ENTITY_PICTURE)
                user_input.pop(OPB_DISPLAY_PID)
                if FLOW_RIGHT_PLANT in user_input:
                    user_input.pop(FLOW_RIGHT_PLANT)

                # Fill in default values for hidden thresholds to keep data structure complete
                limits = dict(user_input)

                # Temperature defaults are in Celsius - convert if system is imperial
                temp_unit = self.hass.config.units.temperature_unit

                def convert_temp_default(value_c: float) -> float:
                    """Convert Celsius default to system unit."""
                    if temp_unit == UnitOfTemperature.CELSIUS:
                        return value_c
                    return round(
                        TemperatureConverter.convert(
                            value_c, UnitOfTemperature.CELSIUS, temp_unit
                        )
                    )

                all_threshold_defaults = {
                    CONF_MAX_MOISTURE: DEFAULT_MAX_MOISTURE,
                    CONF_MIN_MOISTURE: DEFAULT_MIN_MOISTURE,
                    CONF_MAX_TEMPERATURE: convert_temp_default(DEFAULT_MAX_TEMPERATURE),
                    CONF_MIN_TEMPERATURE: convert_temp_default(DEFAULT_MIN_TEMPERATURE),
                    CONF_MAX_SOIL_TEMPERATURE: convert_temp_default(
                        DEFAULT_MAX_SOIL_TEMPERATURE
                    ),
                    CONF_MIN_SOIL_TEMPERATURE: convert_temp_default(
                        DEFAULT_MIN_SOIL_TEMPERATURE
                    ),
                    CONF_MAX_CONDUCTIVITY: DEFAULT_MAX_CONDUCTIVITY,
                    CONF_MIN_CONDUCTIVITY: DEFAULT_MIN_CONDUCTIVITY,
                    CONF_MAX_ILLUMINANCE: DEFAULT_MAX_ILLUMINANCE,
                    CONF_MIN_ILLUMINANCE: DEFAULT_MIN_ILLUMINANCE,
                    CONF_MAX_DLI: DEFAULT_MAX_DLI,
                    CONF_MIN_DLI: DEFAULT_MIN_DLI,
                    CONF_MAX_HUMIDITY: DEFAULT_MAX_HUMIDITY,
                    CONF_MIN_HUMIDITY: DEFAULT_MIN_HUMIDITY,
                    CONF_MAX_VPD: DEFAULT_MAX_VPD,
                    CONF_MIN_VPD: DEFAULT_MIN_VPD,
                }
                for key, default_val in all_threshold_defaults.items():
                    if key not in limits:
                        limits[key] = default_val

                self.plant_info[FLOW_PLANT_LIMITS] = limits
                # Record the unit that temperature limits are stored in
                self.plant_info[FLOW_LIMITS_TEMPERATURE_UNIT] = temp_unit
                _LOGGER.debug("Plant_info: %s", self.plant_info)
                # Return the form of the next step
                return await self.async_step_limits_done()

        data_schema = {}
        plant_config = await plant_helper.generate_configentry(
            config={
                ATTR_NAME: self.plant_info[ATTR_NAME],
                ATTR_SPECIES: self.plant_info[ATTR_SPECIES],
                ATTR_SENSORS: {},
            }
        )
        # Always overwrite (do not guard on truthiness): if the user switches to a
        # species with no care via the "wrong plant" path, stale care from the
        # previous species must be cleared, not left behind.
        self.plant_info[ATTR_CARE] = plant_config[FLOW_PLANT_INFO].get(ATTR_CARE, {})
        extra_desc = ""
        if plant_config[FLOW_PLANT_INFO].get(OPB_DISPLAY_PID):
            # We got data from OPB.  Display a "wrong plant" switch
            data_schema[vol.Optional(FLOW_RIGHT_PLANT, default=True)] = cv.boolean

            display_pid = plant_config[FLOW_PLANT_INFO].get(OPB_DISPLAY_PID)
        else:
            if plant_helper.has_openplantbook:
                # We did not get any data from OPB.  Show a warning
                if (
                    not self.plant_info[ATTR_SEARCH_FOR]
                    or self.plant_info[ATTR_SEARCH_FOR] == ""
                ):
                    extra_desc = "Skipping OpenPlantbook due to missing species. Using default values for thresholds.<br /><br />"
                else:
                    extra_desc = f"Did not find **«{self.plant_info[ATTR_SEARCH_FOR]}»** in OpenPlantbook. Using default values for thresholds.<br /><br />"
            display_pid = self.plant_info[ATTR_SEARCH_FOR].title() or ""
        data_schema[
            vol.Optional(
                OPB_DISPLAY_PID,
                default=display_pid,
            )
        ] = cv.string

        # Determine which sensors were selected to conditionally show thresholds
        selected_sensors = {
            "moisture": bool(self.plant_info.get(FLOW_SENSOR_MOISTURE)),
            "temperature": bool(self.plant_info.get(FLOW_SENSOR_TEMPERATURE)),
            "conductivity": bool(self.plant_info.get(FLOW_SENSOR_CONDUCTIVITY)),
            "illuminance": bool(self.plant_info.get(FLOW_SENSOR_ILLUMINANCE)),
            "humidity": bool(self.plant_info.get(FLOW_SENSOR_HUMIDITY)),
            "co2": bool(self.plant_info.get(FLOW_SENSOR_CO2)),
            "soil_temperature": bool(self.plant_info.get(FLOW_SENSOR_SOIL_TEMPERATURE)),
        }
        show_all = not any(selected_sensors.values())

        if show_all or selected_sensors["moisture"]:
            data_schema[
                vol.Required(
                    CONF_MAX_MOISTURE,
                    default=plant_config[FLOW_PLANT_INFO][ATTR_LIMITS].get(
                        CONF_MAX_MOISTURE
                    ),
                )
            ] = vol.Coerce(int)
            data_schema[
                vol.Required(
                    CONF_MIN_MOISTURE,
                    default=plant_config[FLOW_PLANT_INFO][ATTR_LIMITS].get(
                        CONF_MIN_MOISTURE
                    ),
                )
            ] = vol.Coerce(int)

        if show_all or selected_sensors["illuminance"]:
            data_schema[
                vol.Required(
                    CONF_MAX_ILLUMINANCE,
                    default=plant_config[FLOW_PLANT_INFO][ATTR_LIMITS].get(
                        CONF_MAX_ILLUMINANCE
                    ),
                )
            ] = vol.Coerce(int)
            data_schema[
                vol.Required(
                    CONF_MIN_ILLUMINANCE,
                    default=plant_config[FLOW_PLANT_INFO][ATTR_LIMITS].get(
                        CONF_MIN_ILLUMINANCE
                    ),
                )
            ] = vol.Coerce(int)
            # Always show DLI together with illuminance
            data_schema[
                vol.Required(
                    CONF_MAX_DLI,
                    default=plant_config[FLOW_PLANT_INFO][ATTR_LIMITS].get(
                        CONF_MAX_DLI
                    ),
                )
            ] = vol.Coerce(float)
            data_schema[
                vol.Required(
                    CONF_MIN_DLI,
                    default=plant_config[FLOW_PLANT_INFO][ATTR_LIMITS].get(
                        CONF_MIN_DLI
                    ),
                )
            ] = vol.Coerce(float)

        if show_all or selected_sensors["temperature"]:
            data_schema[
                vol.Required(
                    CONF_MAX_TEMPERATURE,
                    default=plant_config[FLOW_PLANT_INFO][ATTR_LIMITS].get(
                        CONF_MAX_TEMPERATURE
                    ),
                )
            ] = vol.Coerce(int)
            data_schema[
                vol.Required(
                    CONF_MIN_TEMPERATURE,
                    default=plant_config[FLOW_PLANT_INFO][ATTR_LIMITS].get(
                        CONF_MIN_TEMPERATURE
                    ),
                )
            ] = vol.Coerce(int)

        if show_all or selected_sensors["conductivity"]:
            data_schema[
                vol.Required(
                    CONF_MAX_CONDUCTIVITY,
                    default=plant_config[FLOW_PLANT_INFO][ATTR_LIMITS].get(
                        CONF_MAX_CONDUCTIVITY
                    ),
                )
            ] = vol.Coerce(int)
            data_schema[
                vol.Required(
                    CONF_MIN_CONDUCTIVITY,
                    default=plant_config[FLOW_PLANT_INFO][ATTR_LIMITS].get(
                        CONF_MIN_CONDUCTIVITY
                    ),
                )
            ] = vol.Coerce(int)

        if show_all or selected_sensors["humidity"]:
            data_schema[
                vol.Required(
                    CONF_MAX_HUMIDITY,
                    default=plant_config[FLOW_PLANT_INFO][ATTR_LIMITS].get(
                        CONF_MAX_HUMIDITY
                    ),
                )
            ] = vol.Coerce(int)
            data_schema[
                vol.Required(
                    CONF_MIN_HUMIDITY,
                    default=plant_config[FLOW_PLANT_INFO][ATTR_LIMITS].get(
                        CONF_MIN_HUMIDITY
                    ),
                )
            ] = vol.Coerce(int)

        # Show VPD thresholds when both temperature and humidity are selected
        if show_all or (
            selected_sensors["temperature"] and selected_sensors["humidity"]
        ):
            max_vpd = plant_config[FLOW_PLANT_INFO][ATTR_LIMITS].get(CONF_MAX_VPD)
            min_vpd = plant_config[FLOW_PLANT_INFO][ATTR_LIMITS].get(CONF_MIN_VPD)
            data_schema[
                vol.Required(
                    CONF_MAX_VPD,
                    default=max_vpd if max_vpd is not None else DEFAULT_MAX_VPD,
                )
            ] = vol.Coerce(float)
            data_schema[
                vol.Required(
                    CONF_MIN_VPD,
                    default=min_vpd if min_vpd is not None else DEFAULT_MIN_VPD,
                )
            ] = vol.Coerce(float)

        data_schema[
            vol.Optional(
                ATTR_ENTITY_PICTURE,
                default=plant_config[FLOW_PLANT_INFO].get(ATTR_ENTITY_PICTURE),
            )
        ] = str
        entity_picture = plant_config[FLOW_PLANT_INFO].get(ATTR_ENTITY_PICTURE)
        if not entity_picture.startswith(
            URL_SCHEME_HTTP
        ) and not entity_picture.startswith(URL_SCHEME_MEDIA_SOURCE):
            try:
                entity_picture = f"{get_url(self.hass, require_current_request=True)}{urllib.parse.quote(entity_picture)}"
            except NoURLAvailableError:
                _LOGGER.exception(
                    "No internal or external url found. Please configure these in HA General Settings"
                )
                entity_picture = ""
        return self.async_show_form(
            step_id="limits",
            data_schema=vol.Schema(data_schema),
            description_placeholders={
                ATTR_ENTITY_PICTURE: entity_picture,
                ATTR_NAME: plant_config[FLOW_PLANT_INFO].get(ATTR_NAME),
                FLOW_TEMP_UNIT: self.hass.config.units.temperature_unit,
                "br": "<br />",
                "extra_desc": extra_desc,
            },
        )

    async def async_step_limits_done(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Create entry after limits are set."""
        return self.async_create_entry(
            title=self.plant_info[ATTR_NAME],
            data={FLOW_PLANT_INFO: self.plant_info},
        )

    async def validate_step_1(self, user_input: dict[str, Any]) -> bool:
        """Validate step one."""
        _LOGGER.debug("Validating step 1: %s", user_input)
        return True

    async def validate_step_2(self, user_input: dict[str, Any]) -> bool:
        """Validate step two."""
        _LOGGER.debug("Validating step 2: %s", user_input)

        if ATTR_SPECIES not in user_input:
            return False
        if not isinstance(user_input[ATTR_SPECIES], str):
            return False
        if len(user_input[ATTR_SPECIES]) < 5:
            return False
        _LOGGER.debug("Valid")

        return True

    async def validate_step_3(self, user_input: dict[str, Any]) -> bool:
        """Validate step three."""
        _LOGGER.debug("Validating step 3: %s", user_input)

        return True

    async def validate_step_4(self, user_input: dict[str, Any]) -> bool:
        """Validate step four."""
        return True


_SENSOR_ATTR_MAP = {
    FLOW_SENSOR_TEMPERATURE: "sensor_temperature",
    FLOW_SENSOR_MOISTURE: "sensor_moisture",
    FLOW_SENSOR_CONDUCTIVITY: "sensor_conductivity",
    FLOW_SENSOR_ILLUMINANCE: "sensor_illuminance",
    FLOW_SENSOR_HUMIDITY: "sensor_humidity",
    FLOW_SENSOR_CO2: "sensor_co2",
    FLOW_SENSOR_SOIL_TEMPERATURE: "sensor_soil_temperature",
}


class OptionsFlowHandler(config_entries.OptionsFlow):
    """Handling options for plant."""

    def __init__(self) -> None:
        """Initialize options flow."""
        self.plant = None
        self.sensor_form_values: dict[str, Any] = {}
        self.sensor_device_fills: dict[str, str] = {}

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Show menu to choose between plant properties and sensor replacement."""
        self.plant = self.hass.data[DOMAIN][self.config_entry.entry_id]["plant"]
        return self.async_show_menu(
            step_id="init",
            menu_options=["plant_properties", "replace_sensor", "care_tasks"],
            description_placeholders={
                "plant_name": self.config_entry.title,
                "care_todo_list": self._care_todo_list_name(),
            },
        )

    def _care_todo_list_name(self) -> str:
        """Name of the to-do list care tasks use, or "off"."""
        if self.plant.care_tasks is None:
            return "off"
        state = self.hass.states.get(self.plant.care_tasks.todo_entity_id)
        if state is None:
            return self.plant.care_tasks.todo_entity_id
        return state.name

    async def async_step_plant_properties(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Manage the options."""
        if user_input is not None:
            _LOGGER.debug(
                "Options flow submitted for %s: %s",
                self.config_entry.entry_id,
                user_input,
            )
            if ATTR_SPECIES not in user_input or not re.match(
                r"\w+", user_input[ATTR_SPECIES]
            ):
                user_input[ATTR_SPECIES] = ""
            if ATTR_ENTITY_PICTURE not in user_input or not re.match(
                r"(\/)?\w+", user_input[ATTR_ENTITY_PICTURE]
            ):
                user_input[ATTR_ENTITY_PICTURE] = ""
            if OPB_DISPLAY_PID not in user_input or not re.match(
                r"\w+", user_input[OPB_DISPLAY_PID]
            ):
                user_input[OPB_DISPLAY_PID] = ""

            # FLOW_FORCE_SPECIES_UPDATE is an edge-triggered "do this now"
            # signal, not durable state. Pop it before storing so it never
            # persists to entry.options where a stale True from a prior
            # failed attempt would collide with a future identical
            # submission and silently break force-refresh.
            force_refresh = user_input.pop(FLOW_FORCE_SPECIES_UPDATE, False)
            new_species = user_input.get(ATTR_SPECIES, "")

            # Trigger OPB sync directly when species changed or the user
            # clicked "Force refresh". The update listener is unreliable
            # for this — HA short-circuits it when submitted options equal
            # current options, which is exactly the force-refresh case
            # when nothing else changed.
            if new_species and (force_refresh or new_species != self.plant.species):
                opb_succeeded = await refresh_plant_from_openplantbook(
                    self.hass, self.config_entry, self.plant, new_species
                )
                if opb_succeeded:
                    # Reflect OPB-fetched values in user_input so the
                    # framework's subsequent async_update_entry doesn't
                    # overwrite them with the form's prefilled values.
                    user_input[OPB_DISPLAY_PID] = self.plant.display_species
                    user_input[ATTR_ENTITY_PICTURE] = self.plant.entity_picture

            _LOGGER.debug(
                "Options flow creating entry with data: %s (previous options: %s)",
                user_input,
                dict(self.config_entry.options),
            )
            options = {**self.config_entry.options, **user_input}
            return self.async_create_entry(title="", data=options)

        plant_helper = PlantHelper(hass=self.hass)
        data_schema = {}
        data_schema[
            vol.Optional(
                ATTR_SPECIES, description={"suggested_value": self.plant.species}
            )
        ] = cv.string
        if plant_helper.has_openplantbook and self.plant.species:
            data_schema[vol.Optional(FLOW_FORCE_SPECIES_UPDATE, default=False)] = (
                cv.boolean
            )

        display_species = self.plant.display_species or ""
        data_schema[
            vol.Optional(
                OPB_DISPLAY_PID, description={"suggested_value": display_species}
            )
        ] = str
        entity_picture = self.plant.entity_picture or ""
        data_schema[
            vol.Optional(
                ATTR_ENTITY_PICTURE, description={"suggested_value": entity_picture}
            )
        ] = str

        data_schema[
            vol.Optional(
                FLOW_ILLUMINANCE_TRIGGER, default=self.plant.illuminance_trigger
            )
        ] = cv.boolean
        data_schema[vol.Optional(FLOW_DLI_TRIGGER, default=self.plant.dli_trigger)] = (
            cv.boolean
        )

        data_schema[
            vol.Optional(FLOW_HUMIDITY_TRIGGER, default=self.plant.humidity_trigger)
        ] = cv.boolean
        data_schema[
            vol.Optional(
                FLOW_TEMPERATURE_TRIGGER, default=self.plant.temperature_trigger
            )
        ] = cv.boolean
        data_schema[
            vol.Optional(FLOW_MOISTURE_TRIGGER, default=self.plant.moisture_trigger)
        ] = cv.boolean
        # Add moisture grace period setting (in seconds)
        current_grace_period = self.config_entry.options.get(
            FLOW_MOISTURE_GRACE_PERIOD, DEFAULT_MOISTURE_GRACE_PERIOD
        )
        data_schema[
            vol.Optional(
                FLOW_MOISTURE_GRACE_PERIOD,
                description={"suggested_value": current_grace_period},
            )
        ] = vol.All(vol.Coerce(int), vol.Range(min=0, max=86400))
        data_schema[
            vol.Optional(
                FLOW_CONDUCTIVITY_TRIGGER, default=self.plant.conductivity_trigger
            )
        ] = cv.boolean
        data_schema[vol.Optional(FLOW_CO2_TRIGGER, default=self.plant.co2_trigger)] = (
            cv.boolean
        )
        data_schema[
            vol.Optional(
                FLOW_SOIL_TEMPERATURE_TRIGGER,
                default=self.plant.soil_temperature_trigger,
            )
        ] = cv.boolean
        data_schema[vol.Optional(FLOW_VPD_TRIGGER, default=self.plant.vpd_trigger)] = (
            cv.boolean
        )

        return self.async_show_form(
            step_id="plant_properties",
            data_schema=vol.Schema(data_schema),
            description_placeholders={"plant_name": self.config_entry.title},
        )

    async def async_step_replace_sensor(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle sensor replacement."""
        if user_input is not None:
            prefilled = _merge_source_device(
                self.hass,
                user_input,
                self.sensor_form_values,
                self.sensor_device_fills,
            )
            if prefilled is not None:
                self.sensor_form_values, self.sensor_device_fills = prefilled
                return self.async_show_form(
                    step_id="replace_sensor",
                    data_schema=vol.Schema(
                        _build_sensor_schema(self.sensor_form_values)
                    ),
                    description_placeholders={"plant_name": self.config_entry.title},
                )
            plant_info = self.config_entry.data.get(FLOW_PLANT_INFO, {})
            for key, attr_name in _SENSOR_ATTR_MAP.items():
                new_val = user_input.get(key)
                old_val = plant_info.get(key)
                if new_val != old_val:
                    sensor = getattr(self.plant, attr_name, None)
                    if sensor and sensor.hass is not None:
                        sensor.replace_external_sensor(new_val)
                    else:
                        # Sensor entity is disabled (not added to HA).
                        # Update config_entry.data directly; the entity
                        # will pick up the new sensor when enabled.
                        new_data = dict(self.config_entry.data)
                        new_plant_info = dict(new_data.get(FLOW_PLANT_INFO, {}))
                        new_plant_info[key] = new_val
                        new_data[FLOW_PLANT_INFO] = new_plant_info
                        self.hass.config_entries.async_update_entry(
                            self.config_entry, data=new_data
                        )
            # Preserve existing options (triggers, image, species, etc.)
            return self.async_create_entry(
                title="", data=dict(self.config_entry.options)
            )

        plant_info = self.config_entry.data.get(FLOW_PLANT_INFO, {})
        self.sensor_form_values = dict(plant_info)
        self.sensor_device_fills = {}
        return self.async_show_form(
            step_id="replace_sensor",
            data_schema=vol.Schema(_build_sensor_schema(defaults=plant_info)),
            description_placeholders={"plant_name": self.config_entry.title},
        )

    async def async_step_care_tasks(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Choose the to-do list for care tasks and the care intervals."""
        errors: dict[str, str] = {}
        missing: list[str] = []
        if user_input is not None:
            todo_entity_id = user_input.get(FLOW_CARE_TODO)
            new_list_name = user_input.get(FLOW_CARE_TODO_NEW, "").strip()
            if todo_entity_id and new_list_name:
                errors[FLOW_CARE_TODO_NEW] = "todo_list_pick_or_create"
            elif new_list_name:
                todo_entity_id = await _async_create_todo_list(self.hass, new_list_name)
                if todo_entity_id is None:
                    errors[FLOW_CARE_TODO_NEW] = "todo_list_not_created"
                else:
                    # The name may match an existing list that is disabled or broken
                    missing = self._check_todo_list(
                        todo_entity_id, FLOW_CARE_TODO_NEW, errors
                    )
            elif todo_entity_id:
                missing = self._check_todo_list(todo_entity_id, FLOW_CARE_TODO, errors)
            if not errors:
                options = dict(self.config_entry.options)
                options[FLOW_CARE_TODO] = todo_entity_id
                for interval_option in (
                    FLOW_WATER_INTERVAL,
                    FLOW_FERTILIZE_INTERVAL,
                    FLOW_REPOT_INTERVAL,
                    FLOW_PRUNE_INTERVAL,
                ):
                    options[interval_option] = int(user_input.get(interval_option, 0))
                options[FLOW_WATER_LEAD_DAYS] = int(
                    user_input.get(FLOW_WATER_LEAD_DAYS, DEFAULT_WATER_LEAD_DAYS)
                )
                return self.async_create_entry(title="", data=options)

        # After an error the form shows what the user typed, not the saved options
        shown = self.config_entry.options if user_input is None else user_input
        days = {
            "number": {"min": 0, "max": 730, "mode": "box", "unit_of_measurement": "d"}
        }
        data_schema = {
            vol.Optional(
                FLOW_CARE_TODO,
                description={"suggested_value": shown.get(FLOW_CARE_TODO)},
            ): selector({"entity": {"domain": "todo"}}),
            vol.Optional(
                FLOW_CARE_TODO_NEW,
                description={"suggested_value": shown.get(FLOW_CARE_TODO_NEW, "")},
            ): str,
            vol.Optional(
                FLOW_WATER_INTERVAL,
                default=shown.get(FLOW_WATER_INTERVAL, 0),
            ): selector(days),
            vol.Optional(
                FLOW_FERTILIZE_INTERVAL,
                default=shown.get(FLOW_FERTILIZE_INTERVAL, 0),
            ): selector(days),
            vol.Optional(
                FLOW_REPOT_INTERVAL,
                default=shown.get(FLOW_REPOT_INTERVAL, 0),
            ): selector(days),
            vol.Optional(
                FLOW_PRUNE_INTERVAL,
                default=shown.get(FLOW_PRUNE_INTERVAL, 0),
            ): selector(days),
            vol.Optional(
                FLOW_WATER_LEAD_DAYS,
                default=shown.get(FLOW_WATER_LEAD_DAYS, DEFAULT_WATER_LEAD_DAYS),
            ): selector(days),
        }
        return self.async_show_form(
            step_id="care_tasks",
            data_schema=vol.Schema(data_schema),
            errors=errors,
            description_placeholders={
                "plant_name": self.config_entry.title,
                "missing": ", ".join(missing),
            },
        )

    def _check_todo_list(
        self, todo_entity_id: str, field: str, errors: dict[str, str]
    ) -> list[str]:
        """Put an error on `field` if the list is gone or lacks features; return those."""
        state = self.hass.states.get(todo_entity_id)
        if state is None:
            errors[field] = "todo_list_missing"
            return []
        missing = missing_todo_features(state)
        if missing:
            errors[field] = "todo_list_unsupported"
        return missing


async def _async_create_todo_list(hass: HomeAssistant, name: str) -> str | None:
    """Create a Local To-do list (or find the one with this name); return its entity_id."""
    try:
        result = await hass.config_entries.flow.async_init(
            "local_todo",
            context={"source": config_entries.SOURCE_USER},
            data={"todo_list_name": name},
        )
    except UnknownHandler:
        _LOGGER.warning(
            "Could not create to-do list %s: Local To-do is not available", name
        )
        return None
    if result["type"] == "create_entry":
        entry_id = result["result"].entry_id
    elif result.get("reason") == "already_configured":
        entry_id = _local_todo_entry_id(hass, name)
    else:
        _LOGGER.warning("Could not create to-do list %s: %s", name, result)
        return None
    if entry_id is None:
        return None
    for registry_entry in er.async_entries_for_config_entry(
        er.async_get(hass), entry_id
    ):
        if registry_entry.domain == "todo":
            return registry_entry.entity_id
    return None


def _local_todo_entry_id(hass: HomeAssistant, name: str) -> str | None:
    """The Local To-do entry for this name; Local To-do matches names by their slug."""
    key = slugify(name)
    for entry in hass.config_entries.async_entries("local_todo"):
        if entry.data.get(CONF_STORAGE_KEY) == key:
            return entry.entry_id
    return None


async def _async_update_care_items(
    plant: PlantDevice, new_settings: CareSettings
) -> None:
    """Fit the open care items to new care settings before the plant reloads.

    Items whose list or mode changed are removed; items on a changed interval
    move by the difference, so they keep the date they were planned from.
    """
    care_tasks = plant.care_tasks
    # Removing items would make it plan new ones under the old modes
    care_tasks.async_stop()
    plant.care_tasks = None
    shift_days = {}
    if care_tasks.todo_entity_id != new_settings.todo:
        # Switched off or moved: all open items go
        stale = None
    else:
        stale = set()
        for care, mode in plant.care_modes.items():
            old_mode = care_tasks.modes[care]
            if mode != old_mode:
                stale.add(care)
            elif mode == CARE_MODE_INTERVAL:
                shift = new_settings.intervals[care] - care_tasks.intervals[care]
                if shift != 0:
                    shift_days[care] = shift
    try:
        if stale is None or stale:
            await care_tasks.async_remove_open_items(stale)
        if shift_days:
            await care_tasks.async_shift_open_items(shift_days)
    except HomeAssistantError as err:
        _LOGGER.warning(
            "Could not update care items of %s in %s: %s",
            plant.entity_id,
            care_tasks.todo_entity_id,
            err,
        )


async def update_plant_options(
    hass: HomeAssistant, entry: config_entries.ConfigEntry
) -> None:
    """Apply non-OPB options changes to the plant entity.

    Fired by HA whenever entry.options changes. Note that HA short-circuits
    this when the new options dict equals the current one — so anything that
    must run on every form submission (e.g. force-refreshing OPB) is invoked
    directly from OptionsFlowHandler.async_step_plant_properties, not here.
    """
    _LOGGER.debug("update_plant_options CALLED for entry %s", entry.entry_id)
    if entry.entry_id not in hass.data.get(DOMAIN, {}):
        _LOGGER.debug("Ignoring update for unloaded entry %s", entry.entry_id)
        return

    plant = hass.data[DOMAIN][entry.entry_id]["plant"]
    new_settings = care_settings(entry.options)
    old_modes = None if plant.care_tasks is None else plant.care_tasks.modes
    modes_changed = old_modes is not None and old_modes != plant.care_modes
    if new_settings != plant.care_settings or modes_changed:
        if plant.care_tasks is not None:
            await _async_update_care_items(plant, new_settings)
        # Care tasks are set up when the plant loads
        hass.config_entries.async_schedule_reload(entry.entry_id)
        return
    _LOGGER.debug(
        "update_plant_options begin for %s Options: %s",
        entry.entry_id,
        dict(entry.options),
    )
    entity_picture = entry.options.get(ATTR_ENTITY_PICTURE)

    if entity_picture is not None:
        if entity_picture == "":
            plant.add_image(entity_picture)
        elif entity_picture.startswith(URL_SCHEME_MEDIA_SOURCE):
            _LOGGER.debug("Using media-source URL: %s", entity_picture)
            plant.add_image(entity_picture)
        elif entity_picture.startswith(("http://", "https://")):
            try:
                cv.url(entity_picture)
                _LOGGER.debug("Using HTTP URL: %s", entity_picture)
                plant.add_image(entity_picture)
            except vol.Invalid as exc:
                _LOGGER.warning("Not a valid URL: %s", entity_picture)
                raise vol.Invalid(f"Invalid URL: {entity_picture}") from exc
        elif entity_picture.startswith("/"):
            try:
                cv.path(entity_picture)
                _LOGGER.debug("Using local path: %s", entity_picture)
                plant.add_image(entity_picture)
            except vol.Invalid as exc:
                _LOGGER.warning("Not a valid path: %s", entity_picture)
                raise vol.Invalid(f"Invalid path: {entity_picture}") from exc
        else:
            _LOGGER.warning(
                "Unknown image format: %s. Use a full URL or /local/ path.",
                entity_picture,
            )
            raise vol.Invalid(
                f"Unknown image format: {entity_picture}. "
                "Use a full URL, media-source:// URL, or /local/ path."
            )

    new_display_species = entry.options.get(OPB_DISPLAY_PID)
    if new_display_species is not None:
        plant.display_species = (
            new_display_species[0].upper() + new_display_species[1:]
            if new_display_species
            else ""
        )

    new_species = entry.options.get(ATTR_SPECIES)
    if new_species is not None and new_species != plant.species:
        _LOGGER.debug(
            "Species changed from '%s' to '%s' (no OPB sync — that's "
            "handled by the form handler when applicable)",
            plant.species,
            new_species,
        )
        plant.species = new_species

    plant.update_registry()
    # Push attribute changes (display_species, entity_picture) into the
    # state machine immediately. Without this the UI would only see the
    # update on the next 30 s poll.
    #
    # Skip the write if the plant entity has not been added to a platform yet.
    # On a reload, a child sensor's state restoration re-persists its
    # external_sensor to the config entry, which fires this listener before the
    # plant has been re-added to the shared EntityComponent. Writing state
    # without a platform warns in HA 2026.7 and raises in 2026.8; the plant
    # writes its initial state when it is added (async_setup_entry).
    if plant.platform is not None:
        plant.async_write_ha_state()
    _LOGGER.debug("update_plant_options done for %s", entry.entry_id)


async def refresh_plant_from_openplantbook(
    hass: HomeAssistant,
    entry: config_entries.ConfigEntry,
    plant,
    new_species: str,
) -> bool:
    """Fetch fresh species data from OpenPlantbook and apply to the plant.

    Called directly from OptionsFlowHandler when the user changes species
    or clicks "Force refresh" — *not* from the update listener, because HA
    silently skips listener invocation when submitted options happen to
    equal current options. Returns True if OPB returned data and was
    applied, False if OPB had nothing for this species.
    """
    _LOGGER.debug(
        "refresh_plant_from_openplantbook CALLED for %s, species='%s'",
        entry.entry_id,
        new_species,
    )
    plant_helper = PlantHelper(hass=hass)
    if not plant_helper.has_openplantbook:
        _LOGGER.debug(
            "OpenPlantbook integration not available; recording species "
            "without sync for %s",
            entry.entry_id,
        )
        plant.species = new_species
        plant.async_write_ha_state()
        return False

    plant_config = await plant_helper.generate_configentry(
        config={
            ATTR_SPECIES: new_species,
            ATTR_ENTITY_PICTURE: plant.entity_picture,
            OPB_DISPLAY_PID: plant.display_species,
            # Always bypass any OPB-side cache for an explicit refresh.
            FLOW_FORCE_SPECIES_UPDATE: True,
        }
    )
    _LOGGER.debug(
        "generate_configentry returned: data_source=%s, limits=%s",
        plant_config[DATA_SOURCE],
        plant_config.get(FLOW_PLANT_INFO, {}).get(FLOW_PLANT_LIMITS),
    )

    if plant_config[DATA_SOURCE] != DATA_SOURCE_PLANTBOOK:
        _LOGGER.debug(
            "OpenPlantbook had no data for '%s'; recording species without " "sync",
            new_species,
        )
        plant.species = new_species
        plant.async_write_ha_state()
        return False

    # Apply all plant-side mutations *before* any operation that fires the
    # entry update listener, so the listener never sees a half-updated
    # plant. _attr_entity_picture is set directly (rather than via
    # add_image) so we can defer the entry write to a single atomic update
    # at the end of this function.
    plant.species = new_species
    plant._attr_entity_picture = plant_config[FLOW_PLANT_INFO][ATTR_ENTITY_PICTURE]
    opb_display_raw = plant_config[FLOW_PLANT_INFO][OPB_DISPLAY_PID]
    plant.display_species = (
        opb_display_raw[0].upper() + opb_display_raw[1:] if opb_display_raw else ""
    )
    plant.care = plant_config[FLOW_PLANT_INFO].get(ATTR_CARE, {})

    limits = plant_config[FLOW_PLANT_INFO][FLOW_PLANT_LIMITS]
    _LOGGER.debug("Updating %d threshold entities from OPB data", len(limits))
    for key, value in limits.items():
        set_entity = getattr(plant, key, None)
        if set_entity is None:
            _LOGGER.warning(
                "Threshold entity for '%s' is None on plant %s, skipping",
                key,
                plant.name,
            )
            continue
        # A disabled threshold (e.g. CO2 without a CO2 sensor) cannot publish
        # state; one disabled after setup still has its hass reference.
        if not set_entity.enabled:
            _LOGGER.debug(
                "Threshold entity for '%s' is disabled on plant %s, skipping",
                key,
                plant.name,
            )
            continue
        _LOGGER.debug(
            "Setting %s (entity_id=%s) from %s to %s",
            key,
            set_entity.entity_id,
            set_entity.native_value,
            value,
        )
        await set_entity.async_set_native_value(float(value))

    # Single atomic update of entry.data (limits) + entry.options
    # (display_pid, image). The resulting listener invocation, if any, sees
    # entry state that already matches the in-memory plant attrs.
    data = dict(entry.data)
    plant_info = dict(data.get(FLOW_PLANT_INFO, {}))
    plant_info[FLOW_PLANT_LIMITS] = dict(limits)
    plant_info[ATTR_CARE] = dict(plant.care)
    # Keep the temperature-unit marker coupled to the refreshed limits.
    # generate_configentry converts temps to the system unit and stamps the
    # marker; persisting the limits without the marker would let a later
    # unit switch re-convert already-converted values (double conversion).
    plant_info[FLOW_LIMITS_TEMPERATURE_UNIT] = plant_config[FLOW_PLANT_INFO].get(
        FLOW_LIMITS_TEMPERATURE_UNIT, hass.config.units.temperature_unit
    )
    data[FLOW_PLANT_INFO] = plant_info
    options = dict(entry.options)
    options[OPB_DISPLAY_PID] = plant.display_species
    options[ATTR_ENTITY_PICTURE] = plant.entity_picture
    _LOGGER.debug("Persisting refreshed limits and OPB metadata for %s", entry.entry_id)
    hass.config_entries.async_update_entry(entry, data=data, options=options)

    plant.update_registry()
    plant.async_write_ha_state()
    _LOGGER.debug("refresh_plant_from_openplantbook done for %s", entry.entry_id)
    return True
