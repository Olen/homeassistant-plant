"""Tests for plant integration config flow."""

from __future__ import annotations

from unittest.mock import patch

import pytest
from homeassistant import config_entries
from homeassistant.const import ATTR_ENTITY_PICTURE, ATTR_NAME
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import (
    device_registry as dr,
    entity_registry as er,
)

from custom_components.plant.const import (
    ATTR_CARE,
    ATTR_SEARCH_FOR,
    ATTR_SPECIES,
    CONF_MAX_CONDUCTIVITY,
    CONF_MAX_DLI,
    CONF_MAX_HUMIDITY,
    CONF_MAX_ILLUMINANCE,
    CONF_MAX_MOISTURE,
    CONF_MAX_TEMPERATURE,
    CONF_MAX_VPD,
    CONF_MIN_CONDUCTIVITY,
    CONF_MIN_DLI,
    CONF_MIN_HUMIDITY,
    CONF_MIN_ILLUMINANCE,
    CONF_MIN_MOISTURE,
    CONF_MIN_TEMPERATURE,
    CONF_MIN_VPD,
    DOMAIN,
    FLOW_FORCE_SPECIES_UPDATE,
    FLOW_LIMITS_TEMPERATURE_UNIT,
    FLOW_PLANT_INFO,
    FLOW_PLANT_LIMITS,
    FLOW_RIGHT_PLANT,
    FLOW_SENSOR_CO2,
    FLOW_SENSOR_CONDUCTIVITY,
    FLOW_SENSOR_HUMIDITY,
    FLOW_SENSOR_ILLUMINANCE,
    FLOW_SENSOR_MOISTURE,
    FLOW_SENSOR_SOIL_TEMPERATURE,
    FLOW_SENSOR_SOURCE_DEVICE,
    FLOW_SENSOR_TEMPERATURE,
    OPB_DISPLAY_PID,
)

from .conftest import create_plant_config_data
from .fixtures.openplantbook_responses import (
    CARE_MONSTERA_DELICIOSA,
    GET_RESULT_FICUS_LYRATA,
    GET_RESULT_MONSTERA_DELICIOSA,
    SEARCH_RESULT_FICUS,
)
from .ha_common import MockConfigEntry


def _suggested_values(data_schema) -> dict[str, object]:
    """Map each form field to the value the form is pre-filled with."""
    return {
        str(getattr(marker, "schema", marker)): (
            getattr(marker, "description", None) or {}
        ).get("suggested_value")
        for marker in data_schema.schema
    }


def _register_sensor_device(
    hass: HomeAssistant, name: str, device_classes: list[str]
) -> str:
    """Register a device exposing one sensor entity per given device class."""
    config_entry = MockConfigEntry(domain="mock_probe", title=name)
    config_entry.add_to_hass(hass)
    device = dr.async_get(hass).async_get_or_create(
        config_entry_id=config_entry.entry_id,
        identifiers={("mock_probe", name)},
        name=name,
    )
    registry = er.async_get(hass)
    for index, device_class in enumerate(device_classes):
        registry.async_get_or_create(
            "sensor",
            "mock_probe",
            f"{name}_{index}_{device_class}",
            device_id=device.id,
            original_device_class=device_class,
            suggested_object_id=f"{name}_{index}_{device_class}",
        )
    return device.id


class TestConfigFlowUserStep:
    """Tests for the user step of config flow."""

    async def test_user_step_shows_form(
        self,
        hass: HomeAssistant,
    ) -> None:
        """Test that user step shows the form."""
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )

        assert result["type"] == FlowResultType.FORM
        assert result["step_id"] == "user"
        assert result["errors"] == {}

    async def test_user_step_with_input_proceeds_to_select_species(
        self,
        hass: HomeAssistant,
        mock_openplantbook_services,
    ) -> None:
        """Test user step with valid input proceeds to species selection."""
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )

        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {
                ATTR_NAME: "My Plant",
                ATTR_SPECIES: "monstera",
            },
        )

        # Should proceed to select_species step when OPB is available
        assert result["type"] == FlowResultType.FORM
        assert result["step_id"] == "select_species"

    async def test_user_step_without_opb_skips_to_sensors(
        self,
        hass: HomeAssistant,
        mock_no_openplantbook,
    ) -> None:
        """Test user step without OpenPlantbook skips to sensors."""
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )

        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {
                ATTR_NAME: "My Plant",
                ATTR_SPECIES: "monstera",
            },
        )

        # Should skip to sensors step when OPB is not available
        assert result["type"] == FlowResultType.FORM
        assert result["step_id"] == "sensors"

    async def test_user_step_empty_species_skips_to_sensors(
        self,
        hass: HomeAssistant,
        mock_openplantbook_services,
    ) -> None:
        """Test user step with empty species skips OPB and goes to sensors."""
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )

        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {
                ATTR_NAME: "My Plant",
                ATTR_SPECIES: "",
            },
        )

        # Empty species means OPB search returns None, skip to sensors
        assert result["type"] == FlowResultType.FORM
        assert result["step_id"] == "sensors"


class TestConfigFlowSelectSpeciesStep:
    """Tests for the select_species step of config flow."""

    async def test_select_species_shows_dropdown(
        self,
        hass: HomeAssistant,
        mock_openplantbook_services,
    ) -> None:
        """Test that select_species shows dropdown from OPB search."""
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )

        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {
                ATTR_NAME: "My Monstera",
                ATTR_SPECIES: "monstera",
            },
        )

        assert result["type"] == FlowResultType.FORM
        assert result["step_id"] == "select_species"

    async def test_select_species_proceeds_to_sensors(
        self,
        hass: HomeAssistant,
        mock_openplantbook_services,
    ) -> None:
        """Test selecting a species proceeds to sensors step."""
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )

        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {
                ATTR_NAME: "My Monstera",
                ATTR_SPECIES: "monstera",
            },
        )

        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {
                ATTR_SEARCH_FOR: "monstera",
                ATTR_SPECIES: "monstera deliciosa",
            },
        )

        assert result["type"] == FlowResultType.FORM
        assert result["step_id"] == "sensors"

    async def test_select_species_re_search(
        self,
        hass: HomeAssistant,
        mock_openplantbook_services,
    ) -> None:
        """Test re-searching with a different species term.

        The mock OPB search only returns results for queries containing
        'monstera', so we re-search with 'monstera adansonii' which is
        different from the original 'monstera' and still returns results.
        """
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )

        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {
                ATTR_NAME: "My Monstera",
                ATTR_SPECIES: "monstera",
            },
        )

        assert result["step_id"] == "select_species"

        # Submit with a different search term to trigger re-search
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {
                ATTR_SEARCH_FOR: "monstera adansonii",
                ATTR_SPECIES: "monstera deliciosa",
            },
        )

        # Should re-show select_species with new results
        assert result["type"] == FlowResultType.FORM
        assert result["step_id"] == "select_species"


class TestConfigFlowSensorsStep:
    """Tests for the sensors step of config flow."""

    async def test_sensors_step_shows_form(
        self,
        hass: HomeAssistant,
        mock_no_openplantbook,
    ) -> None:
        """Test that sensors step shows the form."""
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )

        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {
                ATTR_NAME: "My Plant",
                ATTR_SPECIES: "some plant",
            },
        )

        assert result["type"] == FlowResultType.FORM
        assert result["step_id"] == "sensors"

    async def test_sensors_step_with_selections_proceeds_to_limits(
        self,
        hass: HomeAssistant,
        mock_no_openplantbook,
    ) -> None:
        """Test sensor step with selections proceeds to limits."""
        hass.states.async_set("sensor.temp", "22", {"device_class": "temperature"})
        hass.states.async_set("sensor.moisture", "45", {"device_class": "moisture"})

        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )

        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {
                ATTR_NAME: "My Plant",
                ATTR_SPECIES: "ficus",
            },
        )

        assert result["step_id"] == "sensors"

        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {
                FLOW_SENSOR_TEMPERATURE: "sensor.temp",
                FLOW_SENSOR_MOISTURE: "sensor.moisture",
            },
        )

        assert result["type"] == FlowResultType.FORM
        assert result["step_id"] == "limits"

    async def test_sensors_step_empty_proceeds_to_limits(
        self,
        hass: HomeAssistant,
        mock_no_openplantbook,
    ) -> None:
        """Test sensor step with no selections proceeds to limits."""
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )

        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {
                ATTR_NAME: "My Plant",
                ATTR_SPECIES: "ficus",
            },
        )

        assert result["step_id"] == "sensors"

        # Submit with no sensors selected
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {},
        )

        assert result["type"] == FlowResultType.FORM
        assert result["step_id"] == "limits"


class TestConfigFlowSourceDevice:
    """Tests for filling the sensor fields from a source device."""

    async def _goto_sensors(self, hass: HomeAssistant) -> dict:
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {ATTR_NAME: "My Plant", ATTR_SPECIES: "ficus"},
        )
        assert result["step_id"] == "sensors"
        return result

    async def test_source_device_prefills_matching_sensors(
        self,
        hass: HomeAssistant,
        mock_no_openplantbook,
    ) -> None:
        """Picking a device fills each field whose device class it provides."""
        device_id = _register_sensor_device(
            hass,
            "miflora",
            ["temperature", "moisture", "conductivity", "illuminance"],
        )
        result = await self._goto_sensors(hass)

        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {FLOW_SENSOR_SOURCE_DEVICE: device_id}
        )

        # Re-shows the same step so the user can confirm or adjust.
        assert result["type"] == FlowResultType.FORM
        assert result["step_id"] == "sensors"
        suggested = _suggested_values(result["data_schema"])
        assert suggested[FLOW_SENSOR_TEMPERATURE] == "sensor.miflora_0_temperature"
        assert suggested[FLOW_SENSOR_MOISTURE] == "sensor.miflora_1_moisture"
        assert suggested[FLOW_SENSOR_CONDUCTIVITY] == "sensor.miflora_2_conductivity"
        assert suggested[FLOW_SENSOR_ILLUMINANCE] == "sensor.miflora_3_illuminance"
        # The device stays selected in the re-shown form.
        assert suggested[FLOW_SENSOR_SOURCE_DEVICE] == device_id

    async def test_source_device_leaves_unprovided_classes_empty(
        self,
        hass: HomeAssistant,
        mock_no_openplantbook,
    ) -> None:
        """A single temperature sensor fills temperature, not soil temperature."""
        device_id = _register_sensor_device(hass, "probe", ["temperature"])
        result = await self._goto_sensors(hass)

        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {FLOW_SENSOR_SOURCE_DEVICE: device_id}
        )

        suggested = _suggested_values(result["data_schema"])
        assert suggested[FLOW_SENSOR_TEMPERATURE] == "sensor.probe_0_temperature"
        assert suggested[FLOW_SENSOR_SOIL_TEMPERATURE] is None
        assert suggested[FLOW_SENSOR_CO2] is None

    async def test_ambiguous_device_class_is_left_for_the_user(
        self,
        hass: HomeAssistant,
        mock_no_openplantbook,
    ) -> None:
        """Two sensors of one device class fill nothing rather than guess."""
        device_id = _register_sensor_device(
            hass, "probe", ["temperature", "temperature", "moisture"]
        )
        result = await self._goto_sensors(hass)

        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {FLOW_SENSOR_SOURCE_DEVICE: device_id}
        )

        suggested = _suggested_values(result["data_schema"])
        assert suggested[FLOW_SENSOR_TEMPERATURE] is None
        assert suggested[FLOW_SENSOR_SOIL_TEMPERATURE] is None
        # Unambiguous classes on the same device still fill.
        assert suggested[FLOW_SENSOR_MOISTURE] == "sensor.probe_2_moisture"

    async def test_source_device_keeps_manually_picked_sensors(
        self,
        hass: HomeAssistant,
        mock_no_openplantbook,
    ) -> None:
        """Fields the device cannot supply keep what the user already picked."""
        device_id = _register_sensor_device(hass, "probe", ["moisture"])
        result = await self._goto_sensors(hass)

        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {
                FLOW_SENSOR_SOURCE_DEVICE: device_id,
                FLOW_SENSOR_HUMIDITY: "sensor.room_humidity",
            },
        )

        suggested = _suggested_values(result["data_schema"])
        assert suggested[FLOW_SENSOR_MOISTURE] == "sensor.probe_0_moisture"
        assert suggested[FLOW_SENSOR_HUMIDITY] == "sensor.room_humidity"

    async def test_source_device_does_not_overwrite_user_choice(
        self,
        hass: HomeAssistant,
        mock_no_openplantbook,
    ) -> None:
        """A field the user filled in wins over the device's match."""
        device_id = _register_sensor_device(hass, "probe", ["temperature", "moisture"])
        result = await self._goto_sensors(hass)

        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {
                FLOW_SENSOR_SOURCE_DEVICE: device_id,
                FLOW_SENSOR_TEMPERATURE: "sensor.room_temperature",
            },
        )

        suggested = _suggested_values(result["data_schema"])
        assert suggested[FLOW_SENSOR_TEMPERATURE] == "sensor.room_temperature"
        assert suggested[FLOW_SENSOR_MOISTURE] == "sensor.probe_1_moisture"

    async def test_switching_device_replaces_its_own_fills(
        self,
        hass: HomeAssistant,
        mock_no_openplantbook,
    ) -> None:
        """Picking another device re-fills what the first one filled."""
        first = _register_sensor_device(hass, "first", ["moisture"])
        second = _register_sensor_device(hass, "second", ["moisture"])
        result = await self._goto_sensors(hass)

        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {FLOW_SENSOR_SOURCE_DEVICE: first}
        )
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {
                FLOW_SENSOR_SOURCE_DEVICE: second,
                FLOW_SENSOR_MOISTURE: "sensor.first_0_moisture",
            },
        )

        suggested = _suggested_values(result["data_schema"])
        assert suggested[FLOW_SENSOR_MOISTURE] == "sensor.second_0_moisture"

    async def test_switching_device_keeps_hand_picked_sensor_of_first(
        self,
        hass: HomeAssistant,
        mock_no_openplantbook,
    ) -> None:
        """A sensor picked by hand stays put even if the first device has it."""
        first = _register_sensor_device(hass, "first", ["moisture"])
        second = _register_sensor_device(hass, "second", ["moisture"])
        result = await self._goto_sensors(hass)

        # Moisture is picked by hand, so the first device leaves it alone.
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {
                FLOW_SENSOR_SOURCE_DEVICE: first,
                FLOW_SENSOR_MOISTURE: "sensor.first_0_moisture",
            },
        )
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {
                FLOW_SENSOR_SOURCE_DEVICE: second,
                FLOW_SENSOR_MOISTURE: "sensor.first_0_moisture",
            },
        )

        suggested = _suggested_values(result["data_schema"])
        assert suggested[FLOW_SENSOR_MOISTURE] == "sensor.first_0_moisture"

    async def test_soil_named_temperature_goes_to_soil_temperature(
        self,
        hass: HomeAssistant,
        mock_no_openplantbook,
    ) -> None:
        """Two temperatures are told apart when exactly one names soil."""
        device_id = _register_sensor_device(hass, "probe", ["temperature"])
        er.async_get(hass).async_get_or_create(
            "sensor",
            "mock_probe",
            "probe_soil",
            device_id=device_id,
            original_device_class="temperature",
            original_name="Soil temperature",
            suggested_object_id="probe_ground",
        )
        result = await self._goto_sensors(hass)

        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {FLOW_SENSOR_SOURCE_DEVICE: device_id}
        )

        suggested = _suggested_values(result["data_schema"])
        assert suggested[FLOW_SENSOR_TEMPERATURE] == "sensor.probe_0_temperature"
        assert suggested[FLOW_SENSOR_SOIL_TEMPERATURE] == "sensor.probe_ground"

    async def test_single_soil_temperature_is_not_air_temperature(
        self,
        hass: HomeAssistant,
        mock_no_openplantbook,
    ) -> None:
        """A device whose only temperature names soil fills soil temperature."""
        device_id = _register_sensor_device(hass, "soil_probe", ["temperature"])
        result = await self._goto_sensors(hass)

        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {FLOW_SENSOR_SOURCE_DEVICE: device_id}
        )

        suggested = _suggested_values(result["data_schema"])
        assert suggested[FLOW_SENSOR_TEMPERATURE] is None
        assert (
            suggested[FLOW_SENSOR_SOIL_TEMPERATURE] == "sensor.soil_probe_0_temperature"
        )

    async def test_confirming_the_same_device_proceeds_to_limits(
        self,
        hass: HomeAssistant,
        mock_no_openplantbook,
    ) -> None:
        """Submitting again with the device unchanged continues the flow."""
        device_id = _register_sensor_device(hass, "probe", ["moisture"])
        result = await self._goto_sensors(hass)

        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {FLOW_SENSOR_SOURCE_DEVICE: device_id}
        )
        assert result["step_id"] == "sensors"

        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {
                FLOW_SENSOR_SOURCE_DEVICE: device_id,
                FLOW_SENSOR_MOISTURE: "sensor.probe_0_moisture",
            },
        )

        assert result["step_id"] == "limits"

    async def test_source_device_is_not_stored_in_the_entry(
        self,
        hass: HomeAssistant,
        mock_no_openplantbook,
    ) -> None:
        """The picker is a form convenience and never lands in the config entry."""
        device_id = _register_sensor_device(hass, "probe", ["moisture"])
        result = await self._goto_sensors(hass)

        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {FLOW_SENSOR_SOURCE_DEVICE: device_id}
        )
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {
                FLOW_SENSOR_SOURCE_DEVICE: device_id,
                FLOW_SENSOR_MOISTURE: "sensor.probe_0_moisture",
            },
        )
        assert result["step_id"] == "limits"
        result = await hass.config_entries.flow.async_configure(result["flow_id"], {})

        assert result["type"] == FlowResultType.CREATE_ENTRY
        plant_info = result["data"][FLOW_PLANT_INFO]
        assert FLOW_SENSOR_SOURCE_DEVICE not in plant_info
        assert plant_info[FLOW_SENSOR_MOISTURE] == "sensor.probe_0_moisture"


class TestConfigFlowLimitsStep:
    """Tests for the limits step of config flow."""

    async def test_limits_step_shows_defaults(
        self,
        hass: HomeAssistant,
        mock_no_openplantbook,
    ) -> None:
        """Test limits step shows default threshold values."""
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )

        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {
                ATTR_NAME: "My Plant",
                ATTR_SPECIES: "",
            },
        )

        # Sensors step
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {},
        )

        assert result["type"] == FlowResultType.FORM
        assert result["step_id"] == "limits"

    async def test_limits_step_creates_entry(
        self,
        hass: HomeAssistant,
        mock_no_openplantbook,
    ) -> None:
        """Test completing limits step creates config entry."""
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )

        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {
                ATTR_NAME: "My Plant",
                ATTR_SPECIES: "some plant",
            },
        )

        # Sensors step - no sensors
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {},
        )

        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {
                OPB_DISPLAY_PID: "Some Plant",
                CONF_MAX_MOISTURE: 60,
                CONF_MIN_MOISTURE: 20,
                CONF_MAX_TEMPERATURE: 40,
                CONF_MIN_TEMPERATURE: 10,
                CONF_MAX_CONDUCTIVITY: 3000,
                CONF_MIN_CONDUCTIVITY: 500,
                CONF_MAX_ILLUMINANCE: 100000,
                CONF_MIN_ILLUMINANCE: 0,
                CONF_MAX_HUMIDITY: 60,
                CONF_MIN_HUMIDITY: 20,
                CONF_MAX_DLI: 30,
                CONF_MIN_DLI: 2,
                CONF_MAX_VPD: 1.6,
                CONF_MIN_VPD: 0.4,
                ATTR_ENTITY_PICTURE: "",
            },
        )

        assert result["type"] == FlowResultType.CREATE_ENTRY
        assert result["title"] == "My Plant"
        assert FLOW_PLANT_INFO in result["data"]

    async def test_limits_step_accepts_integer_vpd(
        self,
        hass: HomeAssistant,
        mock_no_openplantbook,
    ) -> None:
        """Integer-valued VPD must be accepted by the limits step.

        Regression for #435: the HA frontend has no int/float distinction,
        so a whole number entered for VPD (e.g. 3 or 3.0) is serialised to
        JSON as ``3`` and parsed back as a Python ``int``. A bare ``float``
        schema is an ``isinstance`` check, not a coercion, so integer VPD
        input was rejected with "expected float". ``vol.Coerce(float)``
        must convert it instead.
        """
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {ATTR_NAME: "My Plant", ATTR_SPECIES: "some plant"},
        )
        # Sensors step - no sensors
        result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {
                OPB_DISPLAY_PID: "Some Plant",
                CONF_MAX_MOISTURE: 60,
                CONF_MIN_MOISTURE: 20,
                CONF_MAX_TEMPERATURE: 40,
                CONF_MIN_TEMPERATURE: 10,
                CONF_MAX_CONDUCTIVITY: 3000,
                CONF_MIN_CONDUCTIVITY: 500,
                CONF_MAX_ILLUMINANCE: 100000,
                CONF_MIN_ILLUMINANCE: 0,
                CONF_MAX_HUMIDITY: 60,
                CONF_MIN_HUMIDITY: 20,
                CONF_MAX_DLI: 30,
                CONF_MIN_DLI: 2,
                CONF_MAX_VPD: 3,
                CONF_MIN_VPD: 1,
                ATTR_ENTITY_PICTURE: "",
            },
        )

        assert result["type"] == FlowResultType.CREATE_ENTRY
        limits = result["data"][FLOW_PLANT_INFO][FLOW_PLANT_LIMITS]
        assert limits[CONF_MAX_VPD] == 3.0
        assert limits[CONF_MIN_VPD] == 1.0

    async def test_limits_step_accepts_string_numeric_input(
        self,
        hass: HomeAssistant,
        mock_no_openplantbook,
    ) -> None:
        """Numeric limit fields submitted as strings must be coerced.

        Every numeric field in the limits step uses a bare Python type,
        which rejects anything that is not already that exact type. The
        schema must coerce string input (e.g. ``"40"``) to the proper
        numeric type so the flow does not error on otherwise valid values.
        """
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {ATTR_NAME: "My Plant", ATTR_SPECIES: "some plant"},
        )
        # Sensors step - no sensors
        result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {
                OPB_DISPLAY_PID: "Some Plant",
                CONF_MAX_MOISTURE: "60",
                CONF_MIN_MOISTURE: "20",
                CONF_MAX_TEMPERATURE: "40",
                CONF_MIN_TEMPERATURE: "10",
                CONF_MAX_CONDUCTIVITY: "3000",
                CONF_MIN_CONDUCTIVITY: "500",
                CONF_MAX_ILLUMINANCE: "100000",
                CONF_MIN_ILLUMINANCE: "0",
                CONF_MAX_HUMIDITY: "60",
                CONF_MIN_HUMIDITY: "20",
                CONF_MAX_DLI: "30",
                CONF_MIN_DLI: "2",
                CONF_MAX_VPD: "1.6",
                CONF_MIN_VPD: "0.4",
                ATTR_ENTITY_PICTURE: "",
            },
        )

        assert result["type"] == FlowResultType.CREATE_ENTRY
        limits = result["data"][FLOW_PLANT_INFO][FLOW_PLANT_LIMITS]
        # Integer fields coerced to int, VPD fields coerced to float.
        assert limits[CONF_MAX_TEMPERATURE] == 40
        assert isinstance(limits[CONF_MAX_TEMPERATURE], int)
        assert limits[CONF_MAX_VPD] == 1.6
        assert isinstance(limits[CONF_MAX_VPD], float)

    async def test_limits_step_with_opb_data(
        self,
        hass: HomeAssistant,
        mock_openplantbook_services,
    ) -> None:
        """Test limits step with OpenPlantbook data pre-filled."""
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )

        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {
                ATTR_NAME: "My Monstera",
                ATTR_SPECIES: "monstera",
            },
        )

        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {
                ATTR_SEARCH_FOR: "monstera",
                ATTR_SPECIES: "monstera deliciosa",
            },
        )

        # Sensors step
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {},
        )

        # The limits form should show OPB data
        assert result["type"] == FlowResultType.FORM
        assert result["step_id"] == "limits"

    async def test_limits_wrong_plant_goes_back(
        self,
        hass: HomeAssistant,
        mock_openplantbook_services,
    ) -> None:
        """Test clicking 'wrong plant' goes back to species selection."""
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )

        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {
                ATTR_NAME: "My Monstera",
                ATTR_SPECIES: "monstera",
            },
        )

        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {
                ATTR_SEARCH_FOR: "monstera",
                ATTR_SPECIES: "monstera deliciosa",
            },
        )

        # Sensors step
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {},
        )

        # Submit with FLOW_RIGHT_PLANT = False
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {
                FLOW_RIGHT_PLANT: False,
                OPB_DISPLAY_PID: "Monstera deliciosa",
                CONF_MAX_MOISTURE: 60,
                CONF_MIN_MOISTURE: 20,
                CONF_MAX_TEMPERATURE: 30,
                CONF_MIN_TEMPERATURE: 15,
                CONF_MAX_CONDUCTIVITY: 2000,
                CONF_MIN_CONDUCTIVITY: 350,
                CONF_MAX_ILLUMINANCE: 35000,
                CONF_MIN_ILLUMINANCE: 1500,
                CONF_MAX_HUMIDITY: 80,
                CONF_MIN_HUMIDITY: 50,
                CONF_MAX_DLI: 22,
                CONF_MIN_DLI: 5,
                CONF_MAX_VPD: 1.6,
                CONF_MIN_VPD: 0.4,
                ATTR_ENTITY_PICTURE: GET_RESULT_MONSTERA_DELICIOSA["image_url"],
            },
        )

        # Should go back to select_species
        assert result["type"] == FlowResultType.FORM
        assert result["step_id"] == "select_species"

    async def test_wrong_plant_then_same_device_prefills_again(
        self,
        hass: HomeAssistant,
        mock_openplantbook_services,
    ) -> None:
        """Back on an empty sensor form, the same device fills it again."""
        device_id = _register_sensor_device(hass, "probe", ["moisture"])
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {ATTR_NAME: "My Monstera", ATTR_SPECIES: "monstera"},
        )
        species = {ATTR_SEARCH_FOR: "monstera", ATTR_SPECIES: "monstera deliciosa"}
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], species
        )
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {FLOW_SENSOR_SOURCE_DEVICE: device_id}
        )
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {
                FLOW_SENSOR_SOURCE_DEVICE: device_id,
                FLOW_SENSOR_MOISTURE: "sensor.probe_0_moisture",
            },
        )
        assert result["step_id"] == "limits"
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {
                FLOW_RIGHT_PLANT: False,
                OPB_DISPLAY_PID: "Monstera deliciosa",
                ATTR_ENTITY_PICTURE: GET_RESULT_MONSTERA_DELICIOSA["image_url"],
            },
        )
        assert result["step_id"] == "select_species"
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], species
        )
        assert result["step_id"] == "sensors"

        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {FLOW_SENSOR_SOURCE_DEVICE: device_id}
        )

        assert result["step_id"] == "sensors"
        suggested = _suggested_values(result["data_schema"])
        assert suggested[FLOW_SENSOR_MOISTURE] == "sensor.probe_0_moisture"

    async def test_conditional_limits_only_selected_sensors(
        self,
        hass: HomeAssistant,
        mock_no_openplantbook,
    ) -> None:
        """Test that only thresholds for selected sensors are shown."""
        hass.states.async_set("sensor.moisture", "45", {"device_class": "moisture"})

        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )

        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {
                ATTR_NAME: "My Plant",
                ATTR_SPECIES: "ficus",
            },
        )

        # Select only moisture sensor
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {
                FLOW_SENSOR_MOISTURE: "sensor.moisture",
            },
        )

        assert result["step_id"] == "limits"

        # Check that the schema only contains moisture thresholds (not temperature, etc.)
        schema_keys = [str(k) for k in result["data_schema"].schema]
        assert CONF_MAX_MOISTURE in schema_keys
        assert CONF_MIN_MOISTURE in schema_keys
        # Temperature thresholds should NOT be present
        assert CONF_MAX_TEMPERATURE not in schema_keys
        assert CONF_MIN_TEMPERATURE not in schema_keys
        # Conductivity thresholds should NOT be present
        assert CONF_MAX_CONDUCTIVITY not in schema_keys

    async def test_conditional_limits_illuminance_includes_dli(
        self,
        hass: HomeAssistant,
        mock_no_openplantbook,
    ) -> None:
        """Test that selecting illuminance also shows DLI thresholds."""
        hass.states.async_set("sensor.lux", "5000", {"device_class": "illuminance"})

        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )

        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {
                ATTR_NAME: "My Plant",
                ATTR_SPECIES: "ficus",
            },
        )

        # Select only illuminance sensor
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {
                FLOW_SENSOR_ILLUMINANCE: "sensor.lux",
            },
        )

        assert result["step_id"] == "limits"

        schema_keys = [str(k) for k in result["data_schema"].schema]
        assert CONF_MAX_ILLUMINANCE in schema_keys
        assert CONF_MIN_ILLUMINANCE in schema_keys
        assert CONF_MAX_DLI in schema_keys
        assert CONF_MIN_DLI in schema_keys
        # Non-selected sensor thresholds should NOT be present
        assert CONF_MAX_MOISTURE not in schema_keys

    async def test_conditional_limits_no_sensors_shows_all(
        self,
        hass: HomeAssistant,
        mock_no_openplantbook,
    ) -> None:
        """Test that no sensors selected shows all thresholds."""
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )

        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {
                ATTR_NAME: "My Plant",
                ATTR_SPECIES: "ficus",
            },
        )

        # No sensors selected
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {},
        )

        assert result["step_id"] == "limits"

        schema_keys = [str(k) for k in result["data_schema"].schema]
        # All thresholds should be present
        assert CONF_MAX_MOISTURE in schema_keys
        assert CONF_MAX_TEMPERATURE in schema_keys
        assert CONF_MAX_CONDUCTIVITY in schema_keys
        assert CONF_MAX_ILLUMINANCE in schema_keys
        assert CONF_MAX_DLI in schema_keys
        assert CONF_MAX_HUMIDITY in schema_keys

    async def test_hidden_thresholds_get_defaults_in_entry(
        self,
        hass: HomeAssistant,
        mock_no_openplantbook,
    ) -> None:
        """Test that hidden thresholds get default values in the config entry."""
        hass.states.async_set("sensor.moisture", "45", {"device_class": "moisture"})

        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )

        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {
                ATTR_NAME: "My Plant",
                ATTR_SPECIES: "ficus",
            },
        )

        # Select only moisture sensor
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {
                FLOW_SENSOR_MOISTURE: "sensor.moisture",
            },
        )

        # Submit limits with only moisture thresholds visible
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {
                OPB_DISPLAY_PID: "Ficus",
                CONF_MAX_MOISTURE: 60,
                CONF_MIN_MOISTURE: 20,
                ATTR_ENTITY_PICTURE: "",
            },
        )

        assert result["type"] == FlowResultType.CREATE_ENTRY
        plant_info = result["data"][FLOW_PLANT_INFO]
        limits = plant_info[FLOW_PLANT_LIMITS]

        # Moisture thresholds should be from user input
        assert limits[CONF_MAX_MOISTURE] == 60
        assert limits[CONF_MIN_MOISTURE] == 20

        # Hidden thresholds should have default values
        assert CONF_MAX_TEMPERATURE in limits
        assert CONF_MIN_TEMPERATURE in limits
        assert CONF_MAX_CONDUCTIVITY in limits
        assert CONF_MIN_CONDUCTIVITY in limits
        assert CONF_MAX_ILLUMINANCE in limits
        assert CONF_MIN_ILLUMINANCE in limits
        assert CONF_MAX_DLI in limits
        assert CONF_MIN_DLI in limits
        assert CONF_MAX_HUMIDITY in limits
        assert CONF_MIN_HUMIDITY in limits


class TestConfigFlowFullFlow:
    """Tests for complete flow paths."""

    async def test_full_flow_without_opb(
        self,
        hass: HomeAssistant,
        mock_no_openplantbook,
    ) -> None:
        """Test complete flow: name → sensors → limits → done (no OPB)."""
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )
        assert result["step_id"] == "user"

        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {
                ATTR_NAME: "My Fern",
                ATTR_SPECIES: "nephrolepis",
            },
        )
        assert result["step_id"] == "sensors"

        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {},
        )
        assert result["step_id"] == "limits"

        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {
                OPB_DISPLAY_PID: "Nephrolepis",
                CONF_MAX_MOISTURE: 60,
                CONF_MIN_MOISTURE: 20,
                CONF_MAX_TEMPERATURE: 40,
                CONF_MIN_TEMPERATURE: 10,
                CONF_MAX_CONDUCTIVITY: 3000,
                CONF_MIN_CONDUCTIVITY: 500,
                CONF_MAX_ILLUMINANCE: 100000,
                CONF_MIN_ILLUMINANCE: 0,
                CONF_MAX_HUMIDITY: 60,
                CONF_MIN_HUMIDITY: 20,
                CONF_MAX_DLI: 30,
                CONF_MIN_DLI: 2,
                CONF_MAX_VPD: 1.6,
                CONF_MIN_VPD: 0.4,
                ATTR_ENTITY_PICTURE: "",
            },
        )

        assert result["type"] == FlowResultType.CREATE_ENTRY
        assert result["title"] == "My Fern"

    async def test_full_flow_with_opb(
        self,
        hass: HomeAssistant,
        mock_openplantbook_services,
    ) -> None:
        """Test complete flow: name+species → select_species → sensors → limits → done."""
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )
        assert result["step_id"] == "user"

        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {
                ATTR_NAME: "My Monstera",
                ATTR_SPECIES: "monstera",
            },
        )
        assert result["step_id"] == "select_species"

        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {
                ATTR_SEARCH_FOR: "monstera",
                ATTR_SPECIES: "monstera deliciosa",
            },
        )
        assert result["step_id"] == "sensors"

        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {},
        )
        assert result["step_id"] == "limits"

        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {
                FLOW_RIGHT_PLANT: True,
                OPB_DISPLAY_PID: "Monstera deliciosa",
                CONF_MAX_MOISTURE: 60,
                CONF_MIN_MOISTURE: 20,
                CONF_MAX_TEMPERATURE: 30,
                CONF_MIN_TEMPERATURE: 15,
                CONF_MAX_CONDUCTIVITY: 2000,
                CONF_MIN_CONDUCTIVITY: 350,
                CONF_MAX_ILLUMINANCE: 35000,
                CONF_MIN_ILLUMINANCE: 1500,
                CONF_MAX_HUMIDITY: 80,
                CONF_MIN_HUMIDITY: 50,
                CONF_MAX_DLI: 22,
                CONF_MIN_DLI: 5,
                CONF_MAX_VPD: 1.6,
                CONF_MIN_VPD: 0.4,
                ATTR_ENTITY_PICTURE: GET_RESULT_MONSTERA_DELICIOSA["image_url"],
            },
        )

        assert result["type"] == FlowResultType.CREATE_ENTRY
        assert result["title"] == "My Monstera"

    async def test_full_flow_with_opb_persists_care(
        self,
        hass: HomeAssistant,
        mock_openplantbook_services,
    ) -> None:
        """Test that care data from OPB is persisted in the created entry."""
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )
        assert result["step_id"] == "user"

        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {
                ATTR_NAME: "My Monstera",
                ATTR_SPECIES: "monstera",
            },
        )
        assert result["step_id"] == "select_species"

        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {
                ATTR_SEARCH_FOR: "monstera",
                ATTR_SPECIES: "monstera deliciosa",
            },
        )
        assert result["step_id"] == "sensors"

        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {},
        )
        assert result["step_id"] == "limits"

        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {
                FLOW_RIGHT_PLANT: True,
                OPB_DISPLAY_PID: "Monstera deliciosa",
                CONF_MAX_MOISTURE: 60,
                CONF_MIN_MOISTURE: 20,
                CONF_MAX_TEMPERATURE: 30,
                CONF_MIN_TEMPERATURE: 15,
                CONF_MAX_CONDUCTIVITY: 2000,
                CONF_MIN_CONDUCTIVITY: 350,
                CONF_MAX_ILLUMINANCE: 35000,
                CONF_MIN_ILLUMINANCE: 1500,
                CONF_MAX_HUMIDITY: 80,
                CONF_MIN_HUMIDITY: 50,
                CONF_MAX_DLI: 22,
                CONF_MIN_DLI: 5,
                CONF_MAX_VPD: 1.6,
                CONF_MIN_VPD: 0.4,
                ATTR_ENTITY_PICTURE: GET_RESULT_MONSTERA_DELICIOSA["image_url"],
            },
        )

        assert result["type"] == FlowResultType.CREATE_ENTRY
        assert result["title"] == "My Monstera"

        care = result["data"][FLOW_PLANT_INFO][ATTR_CARE]
        assert care["watering"] == CARE_MONSTERA_DELICIOSA["watering"]

    async def test_species_switch_via_wrong_plant_clears_stale_care(
        self,
        hass: HomeAssistant,
    ) -> None:
        """Stale care from a previous species is cleared when the user switches
        to a no-care species via the wrong-plant path.

        Regression test for: async_step_limits used ``if care:`` before writing
        to self.plant_info[ATTR_CARE], so switching to a no-OPB species left the
        previous species' care dict behind in the created entry.

        Uses a custom two-species mock:
          - "monstera deliciosa": has OPB data + care (watering etc.)
          - "ficus lyrata": has OPB threshold data but NO care fields
        """
        from custom_components.plant.const import DOMAIN_PLANTBOOK

        # Custom mock that supports monstera (with care) and ficus (no care).
        async def mock_service_call(
            domain,
            service,
            service_data=None,
            blocking=False,
            return_response=False,
        ):
            if domain != DOMAIN_PLANTBOOK:
                return None
            if service == "search":
                alias = (service_data or {}).get("alias", "").lower()
                if "monstera" in alias:
                    return {
                        "monstera deliciosa": "Monstera deliciosa",
                        "monstera adansonii": "Monstera adansonii",
                    }
                if "ficus" in alias:
                    return SEARCH_RESULT_FICUS
                return {}
            if service == "get":
                species = (service_data or {}).get("species", "").lower()
                if species == "monstera deliciosa":
                    result = dict(GET_RESULT_MONSTERA_DELICIOSA)
                    if service_data.get("include") == "care":
                        result.update(CARE_MONSTERA_DELICIOSA)
                    return result
                if species == "ficus lyrata":
                    # OPB data exists but the API returned NO care fields.
                    return dict(GET_RESULT_FICUS_LYRATA)
            return None

        async def mock_validate_image_url(self, url):
            return url is not None and url != ""

        with (
            patch(
                "homeassistant.core.ServiceRegistry.async_services",
                return_value={DOMAIN_PLANTBOOK: {"search": None, "get": None}},
            ),
            patch(
                "homeassistant.core.ServiceRegistry.async_call",
                side_effect=mock_service_call,
            ),
            patch(
                "custom_components.plant.plant_helpers.PlantHelper.validate_image_url",
                mock_validate_image_url,
            ),
        ):
            # --- Step 1: name + species (monstera, which HAS care) ---
            result = await hass.config_entries.flow.async_init(
                DOMAIN, context={"source": config_entries.SOURCE_USER}
            )
            assert result["step_id"] == "user"

            result = await hass.config_entries.flow.async_configure(
                result["flow_id"],
                {
                    ATTR_NAME: "My Monstera",
                    ATTR_SPECIES: "monstera",
                },
            )
            assert result["step_id"] == "select_species"

            # --- Step 2: select monstera deliciosa (has OPB care) ---
            result = await hass.config_entries.flow.async_configure(
                result["flow_id"],
                {
                    ATTR_SEARCH_FOR: "monstera",
                    ATTR_SPECIES: "monstera deliciosa",
                },
            )
            assert result["step_id"] == "sensors"

            # --- Step 3: sensors (no sensors selected) ---
            result = await hass.config_entries.flow.async_configure(
                result["flow_id"],
                {},
            )
            assert result["step_id"] == "limits"

            # --- Step 4a: limits (1st visit) — reject with FLOW_RIGHT_PLANT=False ---
            # This bounces the flow back to select_species.
            result = await hass.config_entries.flow.async_configure(
                result["flow_id"],
                {
                    FLOW_RIGHT_PLANT: False,
                    OPB_DISPLAY_PID: "Monstera deliciosa",
                    CONF_MAX_MOISTURE: 60,
                    CONF_MIN_MOISTURE: 20,
                    CONF_MAX_TEMPERATURE: 30,
                    CONF_MIN_TEMPERATURE: 15,
                    CONF_MAX_CONDUCTIVITY: 2000,
                    CONF_MIN_CONDUCTIVITY: 350,
                    CONF_MAX_ILLUMINANCE: 35000,
                    CONF_MIN_ILLUMINANCE: 1500,
                    CONF_MAX_HUMIDITY: 80,
                    CONF_MIN_HUMIDITY: 50,
                    CONF_MAX_DLI: 22,
                    CONF_MIN_DLI: 5,
                    CONF_MAX_VPD: 1.6,
                    CONF_MIN_VPD: 0.4,
                    ATTR_ENTITY_PICTURE: GET_RESULT_MONSTERA_DELICIOSA["image_url"],
                },
            )
            assert result["step_id"] == "select_species"

            # --- Step 4b: select_species — re-search for ficus ---
            # Submit ATTR_SEARCH_FOR="ficus" (different from "monstera").
            # The new-search branch fires, re-searches for "ficus", gets
            # SEARCH_RESULT_FICUS, and shows the ficus dropdown.
            result = await hass.config_entries.flow.async_configure(
                result["flow_id"],
                {
                    ATTR_SEARCH_FOR: "ficus",
                    ATTR_SPECIES: "monstera deliciosa",  # must pass schema; ignored
                },
            )
            # After re-searching "ficus", the dropdown shows ficus species.
            assert result["step_id"] == "select_species"

            # --- Step 4c: select ficus lyrata from the dropdown ---
            result = await hass.config_entries.flow.async_configure(
                result["flow_id"],
                {
                    ATTR_SEARCH_FOR: "ficus",
                    ATTR_SPECIES: "ficus lyrata",
                },
            )
            assert result["step_id"] == "sensors"

            # --- Step 5: sensors (2nd trip, no sensors selected) ---
            result = await hass.config_entries.flow.async_configure(
                result["flow_id"],
                {},
            )
            assert result["step_id"] == "limits"

            # --- Step 6: limits (2nd visit) — ficus lyrata has OPB data (no care)
            # so the form DOES show FLOW_RIGHT_PLANT.  Accept it.
            result = await hass.config_entries.flow.async_configure(
                result["flow_id"],
                {
                    FLOW_RIGHT_PLANT: True,
                    OPB_DISPLAY_PID: "Ficus lyrata",
                    CONF_MAX_MOISTURE: 55,
                    CONF_MIN_MOISTURE: 25,
                    CONF_MAX_TEMPERATURE: 28,
                    CONF_MIN_TEMPERATURE: 12,
                    CONF_MAX_CONDUCTIVITY: 1800,
                    CONF_MIN_CONDUCTIVITY: 400,
                    CONF_MAX_ILLUMINANCE: 50000,
                    CONF_MIN_ILLUMINANCE: 2500,
                    CONF_MAX_HUMIDITY: 70,
                    CONF_MIN_HUMIDITY: 40,
                    CONF_MAX_DLI: 28,
                    CONF_MIN_DLI: 7,
                    CONF_MAX_VPD: 1.6,
                    CONF_MIN_VPD: 0.4,
                    ATTR_ENTITY_PICTURE: GET_RESULT_FICUS_LYRATA["image_url"],
                },
            )

            assert result["type"] == FlowResultType.CREATE_ENTRY

        # The stale monstera care must NOT appear in the created entry.
        care = result["data"][FLOW_PLANT_INFO][ATTR_CARE]
        assert care == {}, (
            f"Expected empty care after species switch to ficus lyrata, got: {care!r}. "
            "Stale care from monstera deliciosa was not cleared."
        )


class TestConfigFlowImport:
    """Tests for config import from YAML."""

    async def test_import_creates_entry(
        self,
        hass: HomeAssistant,
    ) -> None:
        """Test importing config creates an entry."""
        import_data = {
            FLOW_PLANT_INFO: {
                ATTR_NAME: "Imported Plant",
                ATTR_SPECIES: "test species",
            },
        }

        result = await hass.config_entries.flow.async_init(
            DOMAIN,
            context={"source": config_entries.SOURCE_IMPORT},
            data=import_data,
        )

        assert result["type"] == FlowResultType.CREATE_ENTRY
        assert result["title"] == "Imported Plant"


class TestOptionsFlow:
    """Tests for the options flow."""

    async def test_options_flow_init(
        self,
        hass: HomeAssistant,
        init_integration: MockConfigEntry,
    ) -> None:
        """Test initializing the options flow shows menu."""
        result = await hass.config_entries.options.async_init(init_integration.entry_id)

        assert result["type"] == FlowResultType.MENU
        assert result["step_id"] == "init"
        assert "plant_properties" in result["menu_options"]
        assert "replace_sensor" in result["menu_options"]

    async def test_options_flow_update_species(
        self,
        hass: HomeAssistant,
        init_integration: MockConfigEntry,
        mock_no_openplantbook,
    ) -> None:
        """Test updating species through options flow."""
        result = await hass.config_entries.options.async_init(init_integration.entry_id)

        result = await hass.config_entries.options.async_configure(
            result["flow_id"],
            {"next_step_id": "plant_properties"},
        )
        assert result["step_id"] == "plant_properties"

        result = await hass.config_entries.options.async_configure(
            result["flow_id"],
            {
                ATTR_SPECIES: "new species",
                OPB_DISPLAY_PID: "New Species",
                ATTR_ENTITY_PICTURE: "https://example.com/new.jpg",
            },
        )

        assert result["type"] == FlowResultType.CREATE_ENTRY

    async def test_options_flow_toggle_triggers(
        self,
        hass: HomeAssistant,
        init_integration: MockConfigEntry,
    ) -> None:
        """Test toggling problem triggers through options flow."""
        result = await hass.config_entries.options.async_init(init_integration.entry_id)

        result = await hass.config_entries.options.async_configure(
            result["flow_id"],
            {"next_step_id": "plant_properties"},
        )
        assert result["step_id"] == "plant_properties"

        result = await hass.config_entries.options.async_configure(
            result["flow_id"],
            {
                "illuminance_trigger": False,
                "moisture_trigger": False,
                "temperature_trigger": True,
                "humidity_trigger": True,
                "conductivity_trigger": True,
                "dli_trigger": True,
            },
        )

        assert result["type"] == FlowResultType.CREATE_ENTRY

    async def test_options_flow_updates_plant_entity(
        self,
        hass: HomeAssistant,
        init_integration: MockConfigEntry,
        mock_no_openplantbook,
    ) -> None:
        """Test that options flow actually updates the plant entity."""
        # Get the plant entity before making changes
        plant = hass.data[DOMAIN][init_integration.entry_id]["plant"]
        original_display_species = plant.display_species
        original_entity_picture = plant.entity_picture

        # Run the options flow with new values
        new_display_species = "Updated Display Name"
        new_entity_picture = "https://example.com/updated.jpg"

        result = await hass.config_entries.options.async_init(init_integration.entry_id)
        result = await hass.config_entries.options.async_configure(
            result["flow_id"],
            {"next_step_id": "plant_properties"},
        )
        result = await hass.config_entries.options.async_configure(
            result["flow_id"],
            {
                ATTR_SPECIES: "updated species",
                OPB_DISPLAY_PID: new_display_species,
                ATTR_ENTITY_PICTURE: new_entity_picture,
            },
        )

        assert result["type"] == FlowResultType.CREATE_ENTRY
        await hass.async_block_till_done()

        # Verify the plant entity was actually updated
        assert plant.display_species == new_display_species
        assert plant.entity_picture == new_entity_picture
        assert plant.display_species != original_display_species
        assert plant.entity_picture != original_entity_picture

    async def test_options_flow_accepts_media_source_url(
        self,
        hass: HomeAssistant,
        init_integration: MockConfigEntry,
        mock_no_openplantbook,
    ) -> None:
        """Test that options flow accepts media-source:// URLs for images."""
        plant = hass.data[DOMAIN][init_integration.entry_id]["plant"]
        media_source_url = "media-source://media_source/local/plants/my_plant.jpg"

        result = await hass.config_entries.options.async_init(init_integration.entry_id)
        result = await hass.config_entries.options.async_configure(
            result["flow_id"],
            {"next_step_id": "plant_properties"},
        )
        result = await hass.config_entries.options.async_configure(
            result["flow_id"],
            {
                ATTR_SPECIES: "test species",
                OPB_DISPLAY_PID: "Test Species",
                ATTR_ENTITY_PICTURE: media_source_url,
            },
        )

        assert result["type"] == FlowResultType.CREATE_ENTRY
        await hass.async_block_till_done()

        # Verify the media-source URL was stored correctly
        assert plant.entity_picture == media_source_url

    async def test_options_flow_accepts_local_path(
        self,
        hass: HomeAssistant,
        init_integration: MockConfigEntry,
        mock_no_openplantbook,
    ) -> None:
        """Test that options flow accepts /local/ paths for images."""
        plant = hass.data[DOMAIN][init_integration.entry_id]["plant"]
        local_path = "/local/plants/my_plant.jpg"

        result = await hass.config_entries.options.async_init(init_integration.entry_id)
        result = await hass.config_entries.options.async_configure(
            result["flow_id"],
            {"next_step_id": "plant_properties"},
        )
        result = await hass.config_entries.options.async_configure(
            result["flow_id"],
            {
                ATTR_SPECIES: "test species",
                OPB_DISPLAY_PID: "Test Species",
                ATTR_ENTITY_PICTURE: local_path,
            },
        )

        assert result["type"] == FlowResultType.CREATE_ENTRY
        await hass.async_block_till_done()

        # Verify the /local/ path was stored correctly
        assert plant.entity_picture == local_path

    async def test_options_flow_replace_sensor(
        self,
        hass: HomeAssistant,
        init_integration: MockConfigEntry,
    ) -> None:
        """Test replacing a sensor through the options flow."""
        plant = hass.data[DOMAIN][init_integration.entry_id]["plant"]

        # Set up a new sensor entity
        hass.states.async_set(
            "sensor.new_temperature",
            "25",
            {"unit_of_measurement": "°C", "device_class": "temperature"},
        )

        result = await hass.config_entries.options.async_init(init_integration.entry_id)
        assert result["type"] == FlowResultType.MENU

        result = await hass.config_entries.options.async_configure(
            result["flow_id"],
            {"next_step_id": "replace_sensor"},
        )
        assert result["step_id"] == "replace_sensor"

        # Submit with a new temperature sensor
        result = await hass.config_entries.options.async_configure(
            result["flow_id"],
            {
                FLOW_SENSOR_TEMPERATURE: "sensor.new_temperature",
            },
        )

        assert result["type"] == FlowResultType.CREATE_ENTRY
        await hass.async_block_till_done()

        # Verify the sensor was replaced
        assert plant.sensor_temperature.external_sensor == "sensor.new_temperature"

    async def test_options_flow_replace_sensor_from_source_device(
        self,
        hass: HomeAssistant,
        init_integration: MockConfigEntry,
    ) -> None:
        """Picking a device re-points a plant's sensors in one step."""
        plant = hass.data[DOMAIN][init_integration.entry_id]["plant"]
        device_id = _register_sensor_device(
            hass, "spare_probe", ["temperature", "moisture"]
        )

        result = await hass.config_entries.options.async_init(init_integration.entry_id)
        result = await hass.config_entries.options.async_configure(
            result["flow_id"],
            {"next_step_id": "replace_sensor"},
        )
        assert result["step_id"] == "replace_sensor"

        # The user clears the current sensors, then picks the device; a
        # cleared selector is omitted from the submit.
        result = await hass.config_entries.options.async_configure(
            result["flow_id"],
            {FLOW_SENSOR_SOURCE_DEVICE: device_id},
        )

        # Re-shows the form pre-filled rather than saving straight away.
        assert result["type"] == FlowResultType.FORM
        assert result["step_id"] == "replace_sensor"
        suggested = _suggested_values(result["data_schema"])
        assert suggested[FLOW_SENSOR_TEMPERATURE] == "sensor.spare_probe_0_temperature"
        assert suggested[FLOW_SENSOR_MOISTURE] == "sensor.spare_probe_1_moisture"

        result = await hass.config_entries.options.async_configure(
            result["flow_id"],
            {
                FLOW_SENSOR_SOURCE_DEVICE: device_id,
                FLOW_SENSOR_TEMPERATURE: "sensor.spare_probe_0_temperature",
                FLOW_SENSOR_MOISTURE: "sensor.spare_probe_1_moisture",
            },
        )

        assert result["type"] == FlowResultType.CREATE_ENTRY
        await hass.async_block_till_done()
        assert (
            plant.sensor_temperature.external_sensor
            == "sensor.spare_probe_0_temperature"
        )
        assert plant.sensor_moisture.external_sensor == "sensor.spare_probe_1_moisture"

    async def test_options_flow_source_device_keeps_edited_sensor(
        self,
        hass: HomeAssistant,
        init_integration: MockConfigEntry,
    ) -> None:
        """A sensor changed by hand in the replace form is not re-pointed."""
        device_id = _register_sensor_device(
            hass, "spare_probe", ["temperature", "moisture"]
        )

        result = await hass.config_entries.options.async_init(init_integration.entry_id)
        result = await hass.config_entries.options.async_configure(
            result["flow_id"],
            {"next_step_id": "replace_sensor"},
        )
        # Moisture cleared, temperature changed by hand.
        result = await hass.config_entries.options.async_configure(
            result["flow_id"],
            {
                FLOW_SENSOR_SOURCE_DEVICE: device_id,
                FLOW_SENSOR_TEMPERATURE: "sensor.room_temperature",
            },
        )

        suggested = _suggested_values(result["data_schema"])
        assert suggested[FLOW_SENSOR_TEMPERATURE] == "sensor.room_temperature"
        assert suggested[FLOW_SENSOR_MOISTURE] == "sensor.spare_probe_1_moisture"

    async def test_options_flow_source_device_keeps_configured_sensors(
        self,
        hass: HomeAssistant,
        init_integration: MockConfigEntry,
    ) -> None:
        """Sensors left in place in the replace form are not re-pointed."""
        device_id = _register_sensor_device(
            hass, "spare_probe", ["temperature", "moisture"]
        )

        result = await hass.config_entries.options.async_init(init_integration.entry_id)
        result = await hass.config_entries.options.async_configure(
            result["flow_id"],
            {"next_step_id": "replace_sensor"},
        )
        current = {
            key: value
            for key, value in _suggested_values(result["data_schema"]).items()
            if value
        }
        # Only moisture cleared; temperature submitted as it was shown.
        current.pop(FLOW_SENSOR_MOISTURE)
        result = await hass.config_entries.options.async_configure(
            result["flow_id"],
            {**current, FLOW_SENSOR_SOURCE_DEVICE: device_id},
        )

        suggested = _suggested_values(result["data_schema"])
        assert suggested[FLOW_SENSOR_TEMPERATURE] == current[FLOW_SENSOR_TEMPERATURE]
        assert suggested[FLOW_SENSOR_MOISTURE] == "sensor.spare_probe_1_moisture"

    async def test_options_flow_replace_sensor_preserves_options(
        self,
        hass: HomeAssistant,
        init_integration: MockConfigEntry,
    ) -> None:
        """Test that replace_sensor preserves existing options (triggers etc)."""
        # First set some trigger options via plant_properties
        result = await hass.config_entries.options.async_init(init_integration.entry_id)
        result = await hass.config_entries.options.async_configure(
            result["flow_id"],
            {"next_step_id": "plant_properties"},
        )
        result = await hass.config_entries.options.async_configure(
            result["flow_id"],
            {
                "illuminance_trigger": False,
                "moisture_trigger": False,
            },
        )
        assert result["type"] == FlowResultType.CREATE_ENTRY
        await hass.async_block_till_done()

        # Verify triggers are set
        assert init_integration.options.get("illuminance_trigger") is False
        assert init_integration.options.get("moisture_trigger") is False

        # Now do a replace_sensor flow
        result = await hass.config_entries.options.async_init(init_integration.entry_id)
        result = await hass.config_entries.options.async_configure(
            result["flow_id"],
            {"next_step_id": "replace_sensor"},
        )
        # Submit with no changes
        result = await hass.config_entries.options.async_configure(
            result["flow_id"],
            {},
        )
        assert result["type"] == FlowResultType.CREATE_ENTRY
        await hass.async_block_till_done()

        # Verify triggers are still preserved
        assert init_integration.options.get("illuminance_trigger") is False
        assert init_integration.options.get("moisture_trigger") is False

    async def test_options_flow_replace_sensor_no_change(
        self,
        hass: HomeAssistant,
        init_integration: MockConfigEntry,
    ) -> None:
        """Test replace_sensor with same values makes no replacements."""
        plant = hass.data[DOMAIN][init_integration.entry_id]["plant"]
        original_sensor = plant.sensor_temperature.external_sensor

        # Navigate to replace_sensor and submit the same sensor value
        result = await hass.config_entries.options.async_init(init_integration.entry_id)
        result = await hass.config_entries.options.async_configure(
            result["flow_id"],
            {"next_step_id": "replace_sensor"},
        )
        result = await hass.config_entries.options.async_configure(
            result["flow_id"],
            {
                FLOW_SENSOR_TEMPERATURE: original_sensor,
            },
        )

        assert result["type"] == FlowResultType.CREATE_ENTRY
        await hass.async_block_till_done()

        # Sensor should remain the same
        assert plant.sensor_temperature.external_sensor == original_sensor

    async def test_options_flow_replace_sensor_disabled_entity(
        self,
        hass: HomeAssistant,
        init_integration: MockConfigEntry,
    ) -> None:
        """Test replacing a sensor when the entity is disabled (hass is None).

        Reproduces the crash from issue #359 where a disabled sensor entity
        (e.g. CO2 with no external sensor) has self.hass = None, causing
        replace_external_sensor() to crash with AttributeError.
        """
        entry = init_integration
        plant = hass.data[DOMAIN][entry.entry_id]["plant"]

        # Simulate a disabled entity by setting hass to None on the sensor.
        # In production, disabled entities never have async_added_to_hass
        # called, so self.hass remains None.
        saved_hass = plant.sensor_co2.hass
        plant.sensor_co2.hass = None

        # Set up a new sensor entity in HA
        hass.states.async_set(
            "sensor.new_co2",
            "800",
            {"unit_of_measurement": "ppm", "device_class": "carbon_dioxide"},
        )

        try:
            result = await hass.config_entries.options.async_init(entry.entry_id)
            assert result["type"] == FlowResultType.MENU

            result = await hass.config_entries.options.async_configure(
                result["flow_id"],
                {"next_step_id": "replace_sensor"},
            )
            assert result["step_id"] == "replace_sensor"

            # Submit with a new CO2 sensor — should NOT crash
            result = await hass.config_entries.options.async_configure(
                result["flow_id"],
                {
                    FLOW_SENSOR_CO2: "sensor.new_co2",
                },
            )

            assert result["type"] == FlowResultType.CREATE_ENTRY
            await hass.async_block_till_done()

            # Verify the config entry data was updated directly
            plant_info = entry.data.get(FLOW_PLANT_INFO, {})
            assert plant_info[FLOW_SENSOR_CO2] == "sensor.new_co2"
        finally:
            # Restore hass so teardown can clean up properly
            plant.sensor_co2.hass = saved_hass

    async def test_options_flow_set_moisture_grace_period(
        self,
        hass: HomeAssistant,
        init_integration: MockConfigEntry,
    ) -> None:
        """Test setting moisture grace period through options flow."""
        from custom_components.plant.const import (
            DEFAULT_MOISTURE_GRACE_PERIOD,
            FLOW_MOISTURE_GRACE_PERIOD,
        )

        plant = hass.data[DOMAIN][init_integration.entry_id]["plant"]

        # Default should be 0
        assert plant.moisture_grace_period == DEFAULT_MOISTURE_GRACE_PERIOD

        # Run the options flow to set grace period
        result = await hass.config_entries.options.async_init(init_integration.entry_id)

        result = await hass.config_entries.options.async_configure(
            result["flow_id"],
            {"next_step_id": "plant_properties"},
        )
        assert result["step_id"] == "plant_properties"

        # Set grace period to 1 hour (3600 seconds)
        result = await hass.config_entries.options.async_configure(
            result["flow_id"],
            {
                FLOW_MOISTURE_GRACE_PERIOD: 3600,
            },
        )

        assert result["type"] == FlowResultType.CREATE_ENTRY
        await hass.async_block_till_done()

        # Verify the option was saved
        assert init_integration.options.get(FLOW_MOISTURE_GRACE_PERIOD) == 3600

        # Verify the plant entity uses the new value
        assert plant.moisture_grace_period == 3600

    async def test_options_flow_moisture_grace_period_validation(
        self,
        hass: HomeAssistant,
        init_integration: MockConfigEntry,
    ) -> None:
        """Test moisture grace period validation in options flow."""
        from custom_components.plant.const import FLOW_MOISTURE_GRACE_PERIOD

        result = await hass.config_entries.options.async_init(init_integration.entry_id)

        result = await hass.config_entries.options.async_configure(
            result["flow_id"],
            {"next_step_id": "plant_properties"},
        )

        # Test that values are coerced to int and validated
        # Valid: 0 (disabled)
        result = await hass.config_entries.options.async_configure(
            result["flow_id"],
            {FLOW_MOISTURE_GRACE_PERIOD: 0},
        )
        assert result["type"] == FlowResultType.CREATE_ENTRY
        assert init_integration.options.get(FLOW_MOISTURE_GRACE_PERIOD) == 0

        # Valid: 86400 (24 hours, max allowed)
        result = await hass.config_entries.options.async_init(init_integration.entry_id)
        result = await hass.config_entries.options.async_configure(
            result["flow_id"],
            {"next_step_id": "plant_properties"},
        )
        result = await hass.config_entries.options.async_configure(
            result["flow_id"],
            {FLOW_MOISTURE_GRACE_PERIOD: 86400},
        )
        assert result["type"] == FlowResultType.CREATE_ENTRY
        assert init_integration.options.get(FLOW_MOISTURE_GRACE_PERIOD) == 86400

    async def test_force_refresh_works_when_options_unchanged(
        self,
        hass: HomeAssistant,
        init_integration: MockConfigEntry,
        mock_openplantbook_services,
    ) -> None:
        """Force refresh must trigger an OPB sync even when the resulting
        options dict is identical to the current options dict.

        Regression for the Mars2020-Github case in #392: a previous
        force-refresh attempt failed before it could reset force_update,
        leaving force_update=True permanently in entry.options. The next
        force-refresh attempt then submits the same options dict, HA's
        async_update_entry detects no change, the update_listener never
        fires, and OPB sync is silently skipped.
        """
        entry = init_integration
        plant = hass.data[DOMAIN][entry.entry_id]["plant"]

        # Simulate the stale state: every option the form would submit is
        # already in entry.options at the same value, including a stale
        # force_update=True from a prior failed attempt. We bypass update
        # listeners while seeding this state so the listener doesn't reset
        # force_update to False the way a successful run normally would.
        identical_options = {
            ATTR_SPECIES: "monstera deliciosa",
            FLOW_FORCE_SPECIES_UPDATE: True,
            OPB_DISPLAY_PID: "Monstera deliciosa",
            ATTR_ENTITY_PICTURE: "https://example.com/stale.jpg",
            "illuminance_trigger": True,
            "dli_trigger": True,
            "humidity_trigger": True,
            "temperature_trigger": True,
            "moisture_trigger": True,
            "moisture_grace_period": 0,
            "conductivity_trigger": True,
            "co2_trigger": True,
            "soil_temperature_trigger": True,
            "vpd_trigger": False,
        }
        saved_listeners = list(entry.update_listeners)
        entry.update_listeners.clear()
        try:
            hass.config_entries.async_update_entry(entry, options=identical_options)
            await hass.async_block_till_done()
        finally:
            entry.update_listeners.extend(saved_listeners)

        # Sanity check the precondition: stale force_update=True is in
        # entry.options now, with no listener invocation having reset it.
        assert entry.options.get(FLOW_FORCE_SPECIES_UPDATE) is True

        # User opens the options form and submits the form prefilled with
        # those same values — bit-identical to current entry.options.
        result = await hass.config_entries.options.async_init(entry.entry_id)
        result = await hass.config_entries.options.async_configure(
            result["flow_id"],
            {"next_step_id": "plant_properties"},
        )
        result = await hass.config_entries.options.async_configure(
            result["flow_id"], dict(identical_options)
        )

        assert result["type"] == FlowResultType.CREATE_ENTRY
        await hass.async_block_till_done()

        # OPB sync must have run: the plant should now show the OPB-fetched
        # image (not the stale form-prefilled value).
        assert plant.entity_picture == GET_RESULT_MONSTERA_DELICIOSA["image_url"]

    async def test_options_flow_publishes_state_immediately(
        self,
        hass: HomeAssistant,
        init_integration: MockConfigEntry,
        mock_no_openplantbook,
    ) -> None:
        """After a successful options-flow submission, the plant entity's
        published state must reflect the new attributes immediately, not
        after the next 30-second poll. Without an explicit
        async_write_ha_state call, mutating instance attributes
        (display_species, entity_picture) leaves hass.states stale until
        polling fires.
        """
        entry = init_integration
        plant = hass.data[DOMAIN][entry.entry_id]["plant"]

        result = await hass.config_entries.options.async_init(entry.entry_id)
        result = await hass.config_entries.options.async_configure(
            result["flow_id"], {"next_step_id": "plant_properties"}
        )
        result = await hass.config_entries.options.async_configure(
            result["flow_id"],
            {
                ATTR_SPECIES: "rebranded species",
                OPB_DISPLAY_PID: "Rebranded Display",
                ATTR_ENTITY_PICTURE: "https://example.com/rebranded.jpg",
            },
        )
        assert result["type"] == FlowResultType.CREATE_ENTRY
        await hass.async_block_till_done()

        # No sleep, no poll — read state immediately.
        state = hass.states.get(plant.entity_id)
        assert state is not None
        assert state.attributes.get(ATTR_SPECIES) == "Rebranded Display"
        assert (
            state.attributes.get("entity_picture")
            == "https://example.com/rebranded.jpg"
        )

    async def test_force_refresh_picks_up_opb_soil_temperature(
        self,
        hass: HomeAssistant,
        init_integration: MockConfigEntry,
        mock_openplantbook_services,
    ) -> None:
        """OPB-fetched soil temperature thresholds (max_soil_temp /
        min_soil_temp) must propagate to the plant. Without the
        CONF_PLANTBOOK_MAPPING entries, generate_configentry's
        if opb_plant: block silently skipped soil temp and the user
        always saw the un-converted default values.
        """
        entry = init_integration
        plant = hass.data[DOMAIN][entry.entry_id]["plant"]

        result = await hass.config_entries.options.async_init(entry.entry_id)
        result = await hass.config_entries.options.async_configure(
            result["flow_id"], {"next_step_id": "plant_properties"}
        )
        result = await hass.config_entries.options.async_configure(
            result["flow_id"],
            {
                ATTR_SPECIES: "monstera deliciosa",
                FLOW_FORCE_SPECIES_UPDATE: True,
                OPB_DISPLAY_PID: "Monstera deliciosa",
                ATTR_ENTITY_PICTURE: "https://example.com/monstera.jpg",
            },
        )
        assert result["type"] == FlowResultType.CREATE_ENTRY
        await hass.async_block_till_done()

        # HA test default unit system is metric (Celsius); display_temp
        # passes the OPB Celsius value through unchanged.
        assert (
            plant.max_soil_temperature.native_value
            == GET_RESULT_MONSTERA_DELICIOSA["max_soil_temp"]
        )
        assert (
            plant.min_soil_temperature.native_value
            == GET_RESULT_MONSTERA_DELICIOSA["min_soil_temp"]
        )

    async def test_force_refresh_skips_disabled_threshold_entities(
        self,
        hass: HomeAssistant,
        mock_openplantbook_services,
    ) -> None:
        """Force refresh must not crash when threshold entities are
        disabled (which happens when the user hasn't configured the
        corresponding sensor — e.g., no CO2 sensor → CO2 thresholds
        default-disabled).

        HA's EntityPlatform calls entity.add_to_platform_abort() for
        disabled entities, which sets entity.hass = None. The disabled
        entity is still referenced from plant.add_thresholds, so the
        OPB refresh loop hits it and previously crashed with
        "Attribute hass is None for <entity unknown.unknown=unknown>".
        """
        # Plant with no CO2 / soil_temperature / illuminance sensors —
        # those threshold entities will be default-disabled. moisture +
        # temperature + humidity remain enabled.
        config_data = create_plant_config_data(
            co2_sensor=None,
            soil_temperature_sensor=None,
            illuminance_sensor=None,
        )
        config_entry = MockConfigEntry(
            domain=DOMAIN,
            data=config_data,
            entry_id="test_disabled_thresholds",
        )
        config_entry.add_to_hass(hass)
        await hass.config_entries.async_setup(config_entry.entry_id)
        await hass.async_block_till_done()

        plant = hass.data[DOMAIN][config_entry.entry_id]["plant"]

        # Sanity-check the precondition: at least one threshold has
        # hass=None because the platform aborted the add for it.
        assert plant.max_co2 is not None
        assert plant.max_co2.hass is None

        # Force refresh on a species that's in the OPB mock.
        result = await hass.config_entries.options.async_init(config_entry.entry_id)
        result = await hass.config_entries.options.async_configure(
            result["flow_id"], {"next_step_id": "plant_properties"}
        )
        result = await hass.config_entries.options.async_configure(
            result["flow_id"],
            {
                ATTR_SPECIES: "monstera deliciosa",
                FLOW_FORCE_SPECIES_UPDATE: True,
                OPB_DISPLAY_PID: "Monstera deliciosa",
                ATTR_ENTITY_PICTURE: "https://example.com/test.jpg",
            },
        )

        # The form must complete cleanly even with disabled thresholds
        # in the loop. Before the fix this raised RuntimeError and the
        # form returned "Unknown error occurred".
        assert result["type"] == FlowResultType.CREATE_ENTRY
        await hass.async_block_till_done()

        # An enabled threshold (moisture) should pick up the OPB value.
        assert (
            plant.max_moisture.native_value
            == GET_RESULT_MONSTERA_DELICIOSA["max_soil_moist"]
        )

        await hass.config_entries.async_unload(config_entry.entry_id)
        await hass.async_block_till_done()

    async def test_force_refresh_skips_a_threshold_disabled_while_running(
        self,
        hass: HomeAssistant,
        mock_openplantbook_services,
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        """A threshold disabled after setup gets no new value and no state write."""
        config_entry = MockConfigEntry(
            domain=DOMAIN,
            data=create_plant_config_data(),
            entry_id="test_runtime_disabled_threshold",
        )
        config_entry.add_to_hass(hass)
        await hass.config_entries.async_setup(config_entry.entry_id)
        await hass.async_block_till_done()
        plant = hass.data[DOMAIN][config_entry.entry_id]["plant"]
        max_moisture_before = plant.max_moisture.native_value
        er.async_get(hass).async_update_entity(
            plant.max_moisture.entity_id,
            disabled_by=er.RegistryEntryDisabler.USER,
        )
        await hass.async_block_till_done()

        result = await hass.config_entries.options.async_init(config_entry.entry_id)
        result = await hass.config_entries.options.async_configure(
            result["flow_id"], {"next_step_id": "plant_properties"}
        )
        result = await hass.config_entries.options.async_configure(
            result["flow_id"],
            {
                ATTR_SPECIES: "monstera deliciosa",
                FLOW_FORCE_SPECIES_UPDATE: True,
                OPB_DISPLAY_PID: "Monstera deliciosa",
                ATTR_ENTITY_PICTURE: "https://example.com/test.jpg",
            },
        )
        await hass.async_block_till_done()

        assert result["type"] == FlowResultType.CREATE_ENTRY
        assert plant.max_moisture.native_value == max_moisture_before
        assert (
            plant.min_moisture.native_value
            == GET_RESULT_MONSTERA_DELICIOSA["min_soil_moist"]
        )
        assert "while it is disabled" not in caplog.text

        await hass.config_entries.async_unload(config_entry.entry_id)
        await hass.async_block_till_done()

    async def test_force_update_not_persisted_to_options(
        self,
        hass: HomeAssistant,
        init_integration: MockConfigEntry,
        mock_openplantbook_services,
    ) -> None:
        """force_update is an edge-triggered signal ('do this now'), not
        durable state. After processing, it must not remain in
        entry.options where it could collide with a future identical
        submission and silently break force-refresh.
        """
        entry = init_integration

        result = await hass.config_entries.options.async_init(entry.entry_id)
        result = await hass.config_entries.options.async_configure(
            result["flow_id"], {"next_step_id": "plant_properties"}
        )
        result = await hass.config_entries.options.async_configure(
            result["flow_id"],
            {
                ATTR_SPECIES: "monstera deliciosa",
                FLOW_FORCE_SPECIES_UPDATE: True,
                OPB_DISPLAY_PID: "Monstera deliciosa",
                ATTR_ENTITY_PICTURE: "https://example.com/whatever.jpg",
            },
        )
        assert result["type"] == FlowResultType.CREATE_ENTRY
        await hass.async_block_till_done()

        assert FLOW_FORCE_SPECIES_UPDATE not in entry.options

    async def test_force_refresh_updates_care_on_plant_and_in_entry(
        self,
        hass: HomeAssistant,
        init_integration: MockConfigEntry,
        mock_openplantbook_services,
    ) -> None:
        """Force refresh must populate care on the live plant object AND
        persist it in entry.data[FLOW_PLANT_INFO][ATTR_CARE].

        Before the fix, refresh_plant_from_openplantbook mutated limits and
        species but left plant.care untouched and never wrote ATTR_CARE to
        plant_info — so the attributes were stale until a full reload.
        """
        entry = init_integration
        plant = hass.data[DOMAIN][entry.entry_id]["plant"]

        # The plant was created with empty care (default from conftest).
        assert plant.care == {}

        result = await hass.config_entries.options.async_init(entry.entry_id)
        result = await hass.config_entries.options.async_configure(
            result["flow_id"], {"next_step_id": "plant_properties"}
        )
        result = await hass.config_entries.options.async_configure(
            result["flow_id"],
            {
                ATTR_SPECIES: "monstera deliciosa",
                FLOW_FORCE_SPECIES_UPDATE: True,
                OPB_DISPLAY_PID: "Monstera deliciosa",
                ATTR_ENTITY_PICTURE: "https://example.com/monstera.jpg",
            },
        )
        assert result["type"] == FlowResultType.CREATE_ENTRY
        await hass.async_block_till_done()

        # Live object must have care populated from OPB.
        assert plant.care == CARE_MONSTERA_DELICIOSA

        # Entry.data must also have care persisted so it survives a reload.
        stored = entry.data[FLOW_PLANT_INFO][ATTR_CARE]
        assert stored == CARE_MONSTERA_DELICIOSA

    async def test_force_refresh_updates_temperature_unit_marker(
        self,
        hass: HomeAssistant,
        init_integration: MockConfigEntry,
        mock_openplantbook_services,
    ) -> None:
        """Force refresh must keep the temperature-unit marker coupled to the
        refreshed limits.

        refresh_plant_from_openplantbook re-runs generate_configentry, which
        converts the OPB Celsius limits to the system unit and stamps
        FLOW_LIMITS_TEMPERATURE_UNIT. If the refresh persisted the limits but
        left a stale marker, a later read would re-convert already-converted
        values — the double conversion this fix prevents.

        Here the plant was created under metric (marker=°C, from conftest) but
        the system is switched to imperial before the refresh. The persisted
        marker must end up as the *current* system unit (°F).
        """
        from homeassistant.const import UnitOfTemperature
        from homeassistant.util.unit_system import US_CUSTOMARY_SYSTEM

        entry = init_integration

        # Plant was created on metric; marker is currently °C.
        assert (
            entry.data[FLOW_PLANT_INFO][FLOW_LIMITS_TEMPERATURE_UNIT]
            == UnitOfTemperature.CELSIUS
        )

        # User switches HA to imperial, then forces a species refresh.
        hass.config.units = US_CUSTOMARY_SYSTEM

        result = await hass.config_entries.options.async_init(entry.entry_id)
        result = await hass.config_entries.options.async_configure(
            result["flow_id"], {"next_step_id": "plant_properties"}
        )
        result = await hass.config_entries.options.async_configure(
            result["flow_id"],
            {
                ATTR_SPECIES: "monstera deliciosa",
                FLOW_FORCE_SPECIES_UPDATE: True,
                OPB_DISPLAY_PID: "Monstera deliciosa",
                ATTR_ENTITY_PICTURE: "https://example.com/monstera.jpg",
            },
        )
        assert result["type"] == FlowResultType.CREATE_ENTRY
        await hass.async_block_till_done()

        # The marker must now match the system unit the limits were converted to.
        assert (
            entry.data[FLOW_PLANT_INFO][FLOW_LIMITS_TEMPERATURE_UNIT]
            == UnitOfTemperature.FAHRENHEIT
        )
