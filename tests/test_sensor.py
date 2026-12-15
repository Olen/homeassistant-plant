"""Tests for plant sensor entities."""

from __future__ import annotations

from datetime import timedelta
from unittest.mock import patch

import pytest
from homeassistant.const import (
    STATE_UNAVAILABLE,
    STATE_UNKNOWN,
)
from homeassistant.core import HomeAssistant, State, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.entity_registry import EVENT_ENTITY_REGISTRY_UPDATED
from homeassistant.helpers.event import async_track_state_change_event
from homeassistant.util import dt as dt_util

from custom_components.plant.const import (
    DATA_UPDATED,
    DEFAULT_LUX_TO_PPFD,
    DOMAIN,
    RESTORE_GRACE_PERIOD,
    UNIT_DLI,
    UNIT_PPFD,
    UNIT_TOTAL_LIGHT_INTEGRAL,
)
from custom_components.plant.sensor import PlantCurrentStatus, PlantCurrentVpd

from .common import set_sensor_state
from .conftest import create_plant_config_data, device_info_field
from .ha_common import (
    MockConfigEntry,
    async_fire_time_changed,
    mock_restore_cache_with_extra_data,
)


class TestPlantCurrentSensors:
    """Tests for PlantCurrentStatus sensor entities."""

    async def test_sensor_entities_created(
        self,
        hass: HomeAssistant,
        init_integration: MockConfigEntry,
    ) -> None:
        """Test that all sensor entities are created."""
        entity_registry = er.async_get(hass)
        entities = er.async_entries_for_config_entry(
            entity_registry, init_integration.entry_id
        )

        sensor_entities = [e for e in entities if e.domain == "sensor"]
        # Should have: moisture, temperature, conductivity, illuminance, humidity
        # + ppfd, total integral, dli = 8 sensors
        assert len(sensor_entities) >= 5

    async def test_temperature_sensor(
        self,
        hass: HomeAssistant,
        init_integration: MockConfigEntry,
    ) -> None:
        """Test temperature sensor entity."""
        plant = init_integration.runtime_data.plant
        sensor = plant.sensor_temperature

        assert sensor is not None
        assert "temperature" in sensor.name.lower()
        assert sensor.device_class == "temperature"

    async def test_moisture_sensor(
        self,
        hass: HomeAssistant,
        init_integration: MockConfigEntry,
    ) -> None:
        """Test moisture sensor entity."""
        plant = init_integration.runtime_data.plant
        sensor = plant.sensor_moisture

        assert sensor is not None
        assert "moisture" in sensor.name.lower()
        assert sensor.device_class == "moisture"

    async def test_conductivity_sensor(
        self,
        hass: HomeAssistant,
        init_integration: MockConfigEntry,
    ) -> None:
        """Test conductivity sensor entity."""
        plant = init_integration.runtime_data.plant
        sensor = plant.sensor_conductivity

        assert sensor is not None
        assert "conductivity" in sensor.name.lower()

    async def test_illuminance_sensor(
        self,
        hass: HomeAssistant,
        init_integration: MockConfigEntry,
    ) -> None:
        """Test illuminance sensor entity."""
        plant = init_integration.runtime_data.plant
        sensor = plant.sensor_illuminance

        assert sensor is not None
        assert "illuminance" in sensor.name.lower()
        assert sensor.device_class == "illuminance"

    async def test_humidity_sensor(
        self,
        hass: HomeAssistant,
        init_integration: MockConfigEntry,
    ) -> None:
        """Test humidity sensor entity."""
        plant = init_integration.runtime_data.plant
        sensor = plant.sensor_humidity

        assert sensor is not None
        assert "humidity" in sensor.name.lower()
        assert sensor.device_class == "humidity"

    async def test_co2_sensor(
        self,
        hass: HomeAssistant,
        init_integration: MockConfigEntry,
    ) -> None:
        """Test CO2 sensor entity."""
        plant = init_integration.runtime_data.plant
        sensor = plant.sensor_co2

        assert sensor is not None
        assert "co2" in sensor.name.lower()
        assert sensor.device_class == "carbon_dioxide"

    async def test_soil_temperature_sensor(
        self,
        hass: HomeAssistant,
        init_integration: MockConfigEntry,
    ) -> None:
        """Test soil temperature sensor entity."""
        plant = init_integration.runtime_data.plant
        sensor = plant.sensor_soil_temperature

        assert sensor is not None
        assert "soil" in sensor.name.lower() and "temperature" in sensor.name.lower()
        assert sensor.device_class == "temperature"

    async def test_sensor_tracks_external_sensor(
        self,
        hass: HomeAssistant,
        init_integration: MockConfigEntry,
    ) -> None:
        """Test that plant sensor tracks external sensor state."""
        plant = init_integration.runtime_data.plant
        sensor = plant.sensor_temperature

        # Set external sensor value
        await set_sensor_state(
            hass,
            "sensor.test_temperature",
            25.5,
            {"unit_of_measurement": "°C"},
        )
        await hass.async_block_till_done()

        # Update the sensor
        await sensor.async_update()
        assert sensor.native_value == 25.5

    async def test_sensor_handles_unavailable_external(
        self,
        hass: HomeAssistant,
        init_integration: MockConfigEntry,
    ) -> None:
        """Test sensor handles unavailable external sensor."""
        plant = init_integration.runtime_data.plant
        sensor = plant.sensor_temperature

        # Set external sensor to unavailable
        hass.states.async_set("sensor.test_temperature", STATE_UNAVAILABLE)
        await hass.async_block_till_done()

        await sensor.async_update()
        # Should have default state when external is unavailable
        assert (
            sensor.native_value is None or sensor.native_value == sensor._default_state
        )

    async def test_sensor_handles_unknown_external(
        self,
        hass: HomeAssistant,
        init_integration: MockConfigEntry,
    ) -> None:
        """Test sensor handles unknown external sensor state."""
        plant = init_integration.runtime_data.plant
        sensor = plant.sensor_temperature

        # Set external sensor to unknown
        hass.states.async_set("sensor.test_temperature", STATE_UNKNOWN)
        await hass.async_block_till_done()

        await sensor.async_update()
        assert (
            sensor.native_value is None or sensor.native_value == sensor._default_state
        )

    async def test_sensor_extra_state_attributes(
        self,
        hass: HomeAssistant,
        init_integration: MockConfigEntry,
    ) -> None:
        """Test sensor extra state attributes include external sensor."""
        plant = init_integration.runtime_data.plant
        sensor = plant.sensor_temperature

        attrs = sensor.extra_state_attributes
        assert attrs is not None
        assert "external_sensor" in attrs
        assert attrs["external_sensor"] == "sensor.test_temperature"

    async def test_replace_external_sensor(
        self,
        hass: HomeAssistant,
        init_integration: MockConfigEntry,
    ) -> None:
        """Test replacing the external sensor."""
        plant = init_integration.runtime_data.plant
        sensor = plant.sensor_temperature

        # Create a new sensor
        hass.states.async_set(
            "sensor.new_temperature",
            "30",
            {"unit_of_measurement": "°C"},
        )
        await hass.async_block_till_done()

        # Replace the external sensor
        sensor.replace_external_sensor("sensor.new_temperature")

        assert sensor.external_sensor == "sensor.new_temperature"

    async def test_replaced_external_sensor_no_longer_feeds_the_plant(
        self,
        hass: HomeAssistant,
        init_integration: MockConfigEntry,
    ) -> None:
        """After a replace, only the new sensor updates the reading (#551)."""
        plant = init_integration.runtime_data.plant
        meter = plant.sensor_moisture
        old_sensor = meter.external_sensor
        await set_sensor_state(hass, "sensor.new_moisture", "55")

        meter.replace_external_sensor("sensor.new_moisture")
        await set_sensor_state(hass, "sensor.new_moisture", "56")
        await set_sensor_state(hass, old_sensor, "12")

        assert float(hass.states.get(meter.entity_id).state) == 56

    async def test_reloaded_sensor_leaves_no_listeners_behind(
        self, hass: HomeAssistant, mock_config_entry: MockConfigEntry
    ) -> None:
        """After a reload only the new instance gets updates, each once (#551)."""
        calls: list[tuple[object, str]] = []
        on_state = PlantCurrentStatus._state_changed_event
        on_update = PlantCurrentStatus._schedule_immediate_update

        @callback
        def spy_state(self, event):
            calls.append((self, event.data["entity_id"]))
            on_state(self, event)

        @callback
        def spy_update(self):
            calls.append((self, DATA_UPDATED))
            on_update(self)

        with (
            patch.object(PlantCurrentStatus, "_state_changed_event", spy_state),
            patch.object(PlantCurrentStatus, "_schedule_immediate_update", spy_update),
        ):
            mock_config_entry.add_to_hass(hass)
            await hass.config_entries.async_setup(mock_config_entry.entry_id)
            await hass.async_block_till_done()
            plant = mock_config_entry.runtime_data.plant
            old_meter = plant.sensor_moisture
            source = old_meter.external_sensor

            await hass.config_entries.async_reload(mock_config_entry.entry_id)
            await hass.async_block_till_done()
            plant = mock_config_entry.runtime_data.plant
            new_meter = plant.sensor_moisture
            assert new_meter is not old_meter

            calls.clear()
            await set_sensor_state(hass, source, "42")
            async_dispatcher_send(hass, DATA_UPDATED)
            await hass.async_block_till_done()

        assert not [what for meter, what in calls if meter is old_meter]
        # The source change, the dispatch, and the meter's own resulting write
        # (it also tracks its own entity_id), each exactly once.
        assert sorted(what for meter, what in calls if meter is new_meter) == sorted(
            [source, DATA_UPDATED, new_meter.entity_id]
        )

    async def test_switching_back_to_the_original_sensor(
        self,
        hass: HomeAssistant,
        init_integration: MockConfigEntry,
    ) -> None:
        """Replacing A with B and back again makes A the only source again."""
        plant = init_integration.runtime_data.plant
        meter = plant.sensor_moisture
        original = meter.external_sensor
        await set_sensor_state(hass, "sensor.new_moisture", "55")

        meter.replace_external_sensor("sensor.new_moisture")
        meter.replace_external_sensor(original)
        await set_sensor_state(hass, original, "33")
        await set_sensor_state(hass, "sensor.new_moisture", "77")

        assert float(hass.states.get(meter.entity_id).state) == 33

    async def test_sensor_no_external_sensor(
        self,
        hass: HomeAssistant,
        init_integration_no_sensors: MockConfigEntry,
    ) -> None:
        """Test sensor behavior when no external sensor is configured."""
        plant = init_integration_no_sensors.runtime_data.plant
        sensor = plant.sensor_temperature

        await sensor.async_update()
        # Should have default/None value
        assert (
            sensor.native_value is None or sensor.native_value == sensor._default_state
        )

    async def test_sensor_handles_non_numeric_external(
        self,
        hass: HomeAssistant,
        init_integration: MockConfigEntry,
    ) -> None:
        """Test sensor handles non-numeric external sensor state."""
        plant = init_integration.runtime_data.plant
        sensor = plant.sensor_temperature

        # Set external sensor to non-numeric value
        hass.states.async_set(
            "sensor.test_temperature",
            "invalid",
            {"unit_of_measurement": "°C"},
        )
        await hass.async_block_till_done()

        await sensor.async_update()
        # Should have default state when external value is not a valid number
        assert (
            sensor.native_value is None or sensor.native_value == sensor._default_state
        )

    async def test_sensor_handles_missing_external_entity(
        self,
        hass: HomeAssistant,
        init_integration: MockConfigEntry,
    ) -> None:
        """Test sensor handles missing external sensor entity."""
        plant = init_integration.runtime_data.plant
        sensor = plant.sensor_temperature

        # Replace with a sensor that doesn't exist
        sensor.replace_external_sensor("sensor.nonexistent_sensor")
        await hass.async_block_till_done()

        await sensor.async_update()
        # Should have default state when external sensor doesn't exist
        assert (
            sensor.native_value is None or sensor.native_value == sensor._default_state
        )


class TestSensorRestoreState:
    """Tests for RestoreState behavior of current sensor entities."""

    async def _setup_with_restored_temperature(
        self,
        hass: HomeAssistant,
        plant_config_data: dict,
        restored_state: str,
        source_state: str,
    ) -> MockConfigEntry:
        """Set up an entry with restored temperature sensor state."""
        entry_id = "sensor_restore_entry"
        entity_id = "sensor.test_plant_temperature"

        mock_restore_cache_with_extra_data(
            hass,
            [
                (
                    State(
                        entity_id,
                        restored_state,
                        {
                            "external_sensor": "sensor.test_temperature",
                            "unit_of_measurement": "°C",
                        },
                    ),
                    {},
                ),
            ],
        )

        hass.states.async_set(
            "sensor.test_temperature",
            source_state,
            {"unit_of_measurement": "°C"},
        )

        config_entry = MockConfigEntry(
            domain=DOMAIN,
            data=plant_config_data,
            entry_id=entry_id,
            title="Test Plant",
        )
        config_entry.add_to_hass(hass)
        await hass.config_entries.async_setup(config_entry.entry_id)
        await hass.async_block_till_done()

        return config_entry

    async def test_restored_value_kept_until_source_available(
        self,
        hass: HomeAssistant,
        plant_config_data: dict,
        mock_external_sensors,
        mock_no_openplantbook,
    ) -> None:
        """Restored value is kept while source sensor is unavailable at startup."""
        config_entry = await self._setup_with_restored_temperature(
            hass,
            plant_config_data,
            restored_state="21.5",
            source_state=STATE_UNAVAILABLE,
        )

        plant = config_entry.runtime_data.plant
        sensor = plant.sensor_temperature

        assert sensor.native_value == 21.5

        await hass.config_entries.async_unload(config_entry.entry_id)
        await hass.async_block_till_done()

    async def test_restore_window_expires_after_grace(
        self,
        hass: HomeAssistant,
        plant_config_data: dict,
        mock_external_sensors,
        mock_no_openplantbook,
    ) -> None:
        """Restored value is dropped once the grace period elapses with no live data."""
        config_entry = await self._setup_with_restored_temperature(
            hass,
            plant_config_data,
            restored_state="21.5",
            source_state=STATE_UNAVAILABLE,
        )

        plant = config_entry.runtime_data.plant
        sensor = plant.sensor_temperature

        # Within the grace window, the restored value is held.
        assert sensor.native_value == 21.5

        # After the grace period elapses while the source is still unavailable,
        # the window closes and the restored value is dropped.
        async_fire_time_changed(
            hass, dt_util.utcnow() + RESTORE_GRACE_PERIOD + timedelta(seconds=1)
        )
        await hass.async_block_till_done()

        assert sensor.native_value is None

        await hass.config_entries.async_unload(config_entry.entry_id)
        await hass.async_block_till_done()

    async def test_valid_source_replaces_restored_value_on_startup(
        self,
        hass: HomeAssistant,
        plant_config_data: dict,
        mock_external_sensors,
        mock_no_openplantbook,
    ) -> None:
        """Valid source value replaces restored value during startup."""
        config_entry = await self._setup_with_restored_temperature(
            hass,
            plant_config_data,
            restored_state="21.5",
            source_state="25.5",
        )

        plant = config_entry.runtime_data.plant
        sensor = plant.sensor_temperature

        assert sensor.native_value == 25.5
        assert sensor._restored_value_active is False

        await hass.config_entries.async_unload(config_entry.entry_id)
        await hass.async_block_till_done()

    async def test_source_unavailable_clears_after_restore_recovery(
        self,
        hass: HomeAssistant,
        plant_config_data: dict,
        mock_external_sensors,
        mock_no_openplantbook,
    ) -> None:
        """Unavailable source clears after first valid live value is received."""
        config_entry = await self._setup_with_restored_temperature(
            hass,
            plant_config_data,
            restored_state="21.5",
            source_state="25.5",
        )

        plant = config_entry.runtime_data.plant
        sensor = plant.sensor_temperature

        assert sensor.native_value == 25.5
        assert sensor._restored_value_active is False

        hass.states.async_set("sensor.test_temperature", STATE_UNAVAILABLE)
        await hass.async_block_till_done()

        await sensor.async_update()

        assert (
            sensor.native_value is None or sensor.native_value == sensor._default_state
        )

        await hass.config_entries.async_unload(config_entry.entry_id)
        await hass.async_block_till_done()

    async def test_non_numeric_source_does_not_store_string(
        self,
        hass: HomeAssistant,
        init_integration: MockConfigEntry,
    ) -> None:
        """Non-numeric source values must not be stored as literal strings."""
        plant = init_integration.runtime_data.plant
        sensor = plant.sensor_temperature

        hass.states.async_set(
            "sensor.test_temperature",
            "invalid",
            {"unit_of_measurement": "°C"},
        )
        await hass.async_block_till_done()

        await sensor.async_update()

        assert sensor.native_value != "invalid"
        assert (
            sensor.native_value is None or sensor.native_value == sensor._default_state
        )

    async def test_vpd_restores_until_sources_recover(
        self,
        hass: HomeAssistant,
        plant_config_data: dict,
        mock_external_sensors,
        mock_no_openplantbook,
    ) -> None:
        """Restored VPD is kept until temperature and humidity recover."""
        entry_id = "vpd_restore_entry"

        mock_restore_cache_with_extra_data(
            hass,
            [(State("sensor.test_plant_vapour_pressure_deficit", "0.72"), {})],
        )

        hass.states.async_set("sensor.test_temperature", STATE_UNAVAILABLE)
        hass.states.async_set("sensor.test_humidity", STATE_UNAVAILABLE)

        config_entry = MockConfigEntry(
            domain=DOMAIN,
            data=plant_config_data,
            entry_id=entry_id,
            title="Test Plant",
        )
        config_entry.add_to_hass(hass)
        await hass.config_entries.async_setup(config_entry.entry_id)
        await hass.async_block_till_done()

        plant = config_entry.runtime_data.plant

        assert plant.vpd.native_value == 0.72

        hass.states.async_set(
            "sensor.test_temperature",
            "22.0",
            {"unit_of_measurement": "°C"},
        )
        hass.states.async_set(
            "sensor.test_humidity",
            "60.0",
            {"unit_of_measurement": "%"},
        )
        await hass.async_block_till_done()

        await plant.sensor_temperature.async_update()
        plant.sensor_temperature.async_write_ha_state()
        await plant.sensor_humidity.async_update()
        plant.sensor_humidity.async_write_ha_state()
        await hass.async_block_till_done()

        await plant.vpd.async_update()

        assert plant.vpd.native_value is not None
        assert plant.vpd.native_value != 0.72

        hass.states.async_set(plant.sensor_temperature.entity_id, STATE_UNAVAILABLE)
        await hass.async_block_till_done()

        await plant.vpd.async_update()

        assert plant.vpd.native_value is None

        await hass.config_entries.async_unload(config_entry.entry_id)
        await hass.async_block_till_done()

    async def test_ppfd_restores_until_source_recovers(
        self,
        hass: HomeAssistant,
        plant_config_data: dict,
        mock_external_sensors,
        mock_no_openplantbook,
    ) -> None:
        """Restored PPFD is kept until illuminance source recovers."""
        entry_id = "ppfd_restore_entry"

        mock_restore_cache_with_extra_data(
            hass,
            [(State("sensor.test_plant_ppfd", "0.0002"), {})],
        )

        hass.states.async_set("sensor.test_illuminance", STATE_UNAVAILABLE)

        config_entry = MockConfigEntry(
            domain=DOMAIN,
            data=plant_config_data,
            entry_id=entry_id,
            title="Test Plant",
        )
        config_entry.add_to_hass(hass)
        await hass.config_entries.async_setup(config_entry.entry_id)
        await hass.async_block_till_done()

        plant = config_entry.runtime_data.plant

        # Restored value is kept while the illuminance source is unavailable
        # during the startup restore window (not wiped to None).
        assert plant.ppfd.native_value == 0.0002

        hass.states.async_set(
            "sensor.test_illuminance",
            "10000",
            {"unit_of_measurement": "lx"},
        )
        await hass.async_block_till_done()

        await plant.sensor_illuminance.async_update()
        plant.sensor_illuminance.async_write_ha_state()
        await hass.async_block_till_done()

        await plant.ppfd.async_update()

        assert plant.ppfd.native_value is not None
        assert plant.ppfd.native_value != 0.0002

        hass.states.async_set(
            plant.sensor_illuminance.entity_id,
            STATE_UNAVAILABLE,
        )
        await hass.async_block_till_done()

        await plant.ppfd.async_update()

        assert plant.ppfd.native_value is None

        await hass.config_entries.async_unload(config_entry.entry_id)
        await hass.async_block_till_done()

    async def test_plant_entity_restores_state_and_status_attributes(
        self,
        hass: HomeAssistant,
        plant_config_data: dict,
        mock_no_openplantbook,
    ) -> None:
        """Main plant entity restores until live sensor data is available."""
        entry_id = "plant_restore_entry"

        mock_restore_cache_with_extra_data(
            hass,
            [
                (
                    State(
                        "plant.test_plant",
                        "problem",
                        {
                            "moisture_status": "Low",
                            "temperature_status": "ok",
                            "conductivity_status": None,
                            "illuminance_status": "ok",
                            "humidity_status": "ok",
                            "co2_status": None,
                            "soil_temperature_status": None,
                            "dli_status": "ok",
                            "vpd_status": "ok",
                        },
                    ),
                    {},
                ),
            ],
        )

        # Sources are unavailable during startup, so the plant entity should keep
        # its restored state/status attributes instead of recomputing to unknown.
        for source_entity_id in (
            "sensor.test_moisture",
            "sensor.test_temperature",
            "sensor.test_conductivity",
            "sensor.test_illuminance",
            "sensor.test_humidity",
            "sensor.test_co2",
            "sensor.test_soil_temperature",
        ):
            hass.states.async_set(source_entity_id, STATE_UNAVAILABLE)

        config_entry = MockConfigEntry(
            domain=DOMAIN,
            data=plant_config_data,
            entry_id=entry_id,
            title="Test Plant",
        )
        config_entry.add_to_hass(hass)
        await hass.config_entries.async_setup(config_entry.entry_id)
        await hass.async_block_till_done()

        plant = config_entry.runtime_data.plant

        assert plant.state == "problem"
        assert plant.moisture_status == "Low"
        assert plant.temperature_status == "ok"
        assert plant.illuminance_status == "ok"
        assert plant.humidity_status == "ok"
        assert plant.dli_status == "ok"
        assert plant.vpd_status == "ok"

        restored_state = hass.states.get(plant.entity_id)

        assert restored_state is not None
        assert restored_state.state == "problem"
        assert restored_state.attributes["moisture_status"] == "Low"
        assert restored_state.attributes["temperature_status"] == "ok"
        assert restored_state.attributes["illuminance_status"] == "ok"
        assert restored_state.attributes["humidity_status"] == "ok"
        assert restored_state.attributes["dli_status"] == "ok"
        assert restored_state.attributes["vpd_status"] == "ok"

        # Once valid live data arrives, normal recomputation should resume and
        # the restored problem state should be replaced by the live ok state.
        live_source_states = {
            "sensor.test_moisture": ("45", {"unit_of_measurement": "%"}),
            "sensor.test_temperature": ("22", {"unit_of_measurement": "°C"}),
            "sensor.test_conductivity": (
                "1000",
                {"unit_of_measurement": "µS/cm"},
            ),
            "sensor.test_illuminance": ("10000", {"unit_of_measurement": "lx"}),
            "sensor.test_humidity": ("50", {"unit_of_measurement": "%"}),
            "sensor.test_co2": ("400", {"unit_of_measurement": "ppm"}),
            "sensor.test_soil_temperature": ("22", {"unit_of_measurement": "°C"}),
        }

        for source_entity_id, (state, attrs) in live_source_states.items():
            hass.states.async_set(source_entity_id, state, attrs)
        await hass.async_block_till_done()

        for sensor in plant.meter_entities:
            await sensor.async_update()
            sensor.async_write_ha_state()
        await hass.async_block_till_done()

        await plant.vpd.async_update()
        plant.vpd.async_write_ha_state()
        await hass.async_block_till_done()

        plant.update()
        plant.async_write_ha_state()
        await hass.async_block_till_done()

        live_state = hass.states.get(plant.entity_id)

        assert plant.state == "ok"
        assert plant.moisture_status == "ok"
        assert plant.temperature_status == "ok"
        assert plant.conductivity_status == "ok"
        assert plant.illuminance_status == "ok"
        assert plant.humidity_status == "ok"
        assert plant.co2_status == "ok"
        assert plant.soil_temperature_status == "ok"
        assert live_state is not None
        assert live_state.state == "ok"

        await hass.config_entries.async_unload(config_entry.entry_id)
        await hass.async_block_till_done()


class TestPpfdSensor:
    """Tests for PPFD sensor entity."""

    async def test_ppfd_sensor_created(
        self,
        hass: HomeAssistant,
        init_integration: MockConfigEntry,
    ) -> None:
        """Test that PPFD sensor is created."""
        plant = init_integration.runtime_data.plant

        assert plant.ppfd is not None
        assert "ppfd" in plant.ppfd.name.lower()

    async def test_ppfd_calculation(
        self,
        hass: HomeAssistant,
        init_integration: MockConfigEntry,
    ) -> None:
        """Test PPFD calculation from illuminance."""
        plant = init_integration.runtime_data.plant
        ppfd_sensor = plant.ppfd
        illuminance_sensor = plant.sensor_illuminance

        # Set illuminance value
        lux_value = 10000
        await set_sensor_state(
            hass,
            "sensor.test_illuminance",
            lux_value,
            {"unit_of_measurement": "lx"},
        )

        # First update illuminance sensor to get external value
        await illuminance_sensor.async_update()
        illuminance_sensor.async_write_ha_state()
        await hass.async_block_till_done()

        # Then update PPFD sensor
        await ppfd_sensor.async_update()

        # Calculate expected PPFD
        expected_ppfd = lux_value * DEFAULT_LUX_TO_PPFD / 1000000
        assert ppfd_sensor.native_value == pytest.approx(expected_ppfd, rel=0.01)

    async def test_ppfd_with_unavailable_illuminance(
        self,
        hass: HomeAssistant,
        init_integration: MockConfigEntry,
    ) -> None:
        """Test PPFD calculation when illuminance is unavailable."""
        plant = init_integration.runtime_data.plant
        ppfd_sensor = plant.ppfd

        # Set illuminance to unavailable
        hass.states.async_set(
            plant.sensor_illuminance.entity_id,
            STATE_UNAVAILABLE,
        )
        await hass.async_block_till_done()

        await ppfd_sensor.async_update()
        assert ppfd_sensor.native_value is None

    async def test_ppfd_unit(
        self,
        hass: HomeAssistant,
        init_integration: MockConfigEntry,
    ) -> None:
        """Test PPFD sensor unit of measurement."""
        plant = init_integration.runtime_data.plant
        ppfd_sensor = plant.ppfd

        assert ppfd_sensor.native_unit_of_measurement == UNIT_PPFD

    @pytest.mark.parametrize(
        ("source_value", "source_unit", "expected_ppfd"),
        [
            (10000, "lx", 10000 * 0.0185 / 1000000),
            (500, "μmol/s⋅m²", 500 / 1000000),
        ],
        ids=["lux", "umol"],
    )
    async def test_ppfd_unit_kept_when_illuminance_sensor_is_renamed(
        self,
        hass: HomeAssistant,
        init_integration: MockConfigEntry,
        source_value: float,
        source_unit: str,
        expected_ppfd: float,
    ) -> None:
        """Renaming the illuminance sensor publishes only converted PPFD, in mol/s⋅m²."""
        await set_sensor_state(
            hass,
            "sensor.test_illuminance",
            source_value,
            {"unit_of_measurement": source_unit},
        )
        plant = init_integration.runtime_data.plant
        await plant.sensor_illuminance.async_update()
        plant.sensor_illuminance.async_write_ha_state()
        await plant.ppfd.async_update()
        plant.ppfd.async_write_ha_state()
        await hass.async_block_till_done()

        published: list[State] = []

        @callback
        def _record(event) -> None:
            published.append(event.data["new_state"])

        unsub = async_track_state_change_event(hass, [plant.ppfd.entity_id], _record)
        ent_reg = er.async_get(hass)
        ent_reg.async_update_entity(
            plant.sensor_illuminance.entity_id,
            new_entity_id="sensor.renamed_illuminance",
        )
        await hass.async_block_till_done()

        plant = init_integration.runtime_data.plant
        await plant.ppfd.async_update()
        plant.ppfd.async_write_ha_state()
        await hass.async_block_till_done()
        unsub()

        numeric = []
        for new_state in published:
            if new_state is None:
                continue
            try:
                numeric.append(float(new_state.state))
            except ValueError:
                continue
        assert numeric
        assert all(v == pytest.approx(expected_ppfd) for v in numeric), numeric
        assert all(
            s.attributes["unit_of_measurement"] == UNIT_PPFD
            for s in published
            if s is not None
        )
        assert plant.ppfd.external_sensor == "sensor.renamed_illuminance"
        assert plant.ppfd.native_unit_of_measurement == UNIT_PPFD
        state = hass.states.get(plant.ppfd.entity_id)
        assert state.attributes["unit_of_measurement"] == UNIT_PPFD

    async def test_ppfd_restored_with_lux_unit_reports_ppfd_unit(
        self,
        hass: HomeAssistant,
        plant_config_data: dict,
        mock_external_sensors,
        mock_no_openplantbook,
    ) -> None:
        """A PPFD state saved in lx (by an earlier rename) restores in mol/s⋅m²."""
        mock_restore_cache_with_extra_data(
            hass,
            [
                (
                    State(
                        "sensor.test_plant_ppfd",
                        "0.0002",
                        {"unit_of_measurement": "lx"},
                    ),
                    {},
                )
            ],
        )
        config_entry = MockConfigEntry(
            domain=DOMAIN,
            data=plant_config_data,
            entry_id="ppfd_restore_lux_unit",
            title="Test Plant",
        )
        config_entry.add_to_hass(hass)
        await hass.config_entries.async_setup(config_entry.entry_id)
        await hass.async_block_till_done()

        plant = config_entry.runtime_data.plant
        assert plant.ppfd.native_unit_of_measurement == UNIT_PPFD

        await hass.config_entries.async_unload(config_entry.entry_id)
        await hass.async_block_till_done()


class TestDliSensor:
    """Tests for DLI (Daily Light Integral) sensor entity."""

    async def test_dli_sensor_created(
        self,
        hass: HomeAssistant,
        init_integration: MockConfigEntry,
    ) -> None:
        """Test that DLI sensor is created."""
        plant = init_integration.runtime_data.plant

        assert plant.dli is not None
        assert plant.dli.name == "Daily light integral"

    async def test_dli_unit(
        self,
        hass: HomeAssistant,
        init_integration: MockConfigEntry,
    ) -> None:
        """Test DLI sensor unit of measurement.

        The UtilityMeterSensor parent class overwrites the unit from the source
        sensor on every state change. We override native_unit_of_measurement
        property to always return the correct DLI unit.
        """
        plant = init_integration.runtime_data.plant
        dli_sensor = plant.dli

        # Verify the property returns the correct unit
        assert dli_sensor.native_unit_of_measurement == UNIT_DLI


class TestTotalLightIntegralSensor:
    """Tests for Total Light Integral sensor entity."""

    async def test_total_integral_sensor_created(
        self,
        hass: HomeAssistant,
        init_integration: MockConfigEntry,
    ) -> None:
        """Test that total light integral sensor is created."""
        plant = init_integration.runtime_data.plant

        assert plant.total_integral is not None
        assert "integral" in plant.total_integral.name.lower()

    async def test_total_integral_has_unit_override(
        self,
        hass: HomeAssistant,
        init_integration: MockConfigEntry,
    ) -> None:
        """Test total integral sensor has unit calculation override.

        The IntegrationSensor parent class calculates units by appending time
        unit to source unit. We override _calculate_unit to return mol/m²
        (the seconds cancel out when integrating mol/s⋅m² over time).
        """
        plant = init_integration.runtime_data.plant

        # Verify the sensor exists and is properly set up
        assert plant.total_integral is not None
        assert plant.total_integral.name is not None
        # Verify the class has the _calculate_unit method override
        assert hasattr(plant.total_integral, "_calculate_unit")
        assert callable(plant.total_integral._calculate_unit)
        # Verify it returns the correct unit (mol/m², not mol/d⋅m² which is for DLI)
        assert (
            plant.total_integral._calculate_unit("mol/s⋅m²")
            == UNIT_TOTAL_LIGHT_INTEGRAL
        )


class TestLightIntegralNames:
    """The light integral sensors are named by their translation key."""

    async def test_new_install_uses_translated_names(
        self,
        hass: HomeAssistant,
        init_integration: MockConfigEntry,
    ) -> None:
        """A new plant gets translated names and entity_ids derived from them."""
        expected = {
            "sensor.test_plant_total_light_integral": "Test Plant Total light integral",
            "sensor.test_plant_daily_light_integral": "Test Plant Daily light integral",
            "sensor.test_plant_dli_24h_rolling": "Test Plant DLI (24h rolling)",
        }
        for entity_id, friendly_name in expected.items():
            state = hass.states.get(entity_id)
            assert state is not None, entity_id
            assert state.attributes["friendly_name"] == friendly_name

    async def test_existing_install_keeps_entity_ids(
        self,
        hass: HomeAssistant,
        mock_config_entry: MockConfigEntry,
        mock_external_sensors: None,
    ) -> None:
        """A plant registered with the old names keeps its entity_ids."""
        mock_config_entry.add_to_hass(hass)
        registry = er.async_get(hass)
        old_entities = {
            "ppfd-integral": (
                "test_plant_total_ppfd_mol_integral",
                "Total light integral",
            ),
            "dli": ("test_plant_dli", "Daily light integral"),
            "dli-24h": ("test_plant_dli_24h", "DLI (24h rolling)"),
        }
        for suffix, (object_id, _) in old_entities.items():
            registry.async_get_or_create(
                "sensor",
                DOMAIN,
                f"{mock_config_entry.entry_id}-{suffix}",
                suggested_object_id=object_id,
                config_entry=mock_config_entry,
            )

        await hass.config_entries.async_setup(mock_config_entry.entry_id)
        await hass.async_block_till_done()

        for suffix, (object_id, name) in old_entities.items():
            entity_id = f"sensor.{object_id}"
            entry = registry.async_get(entity_id)
            assert entry is not None, entity_id
            assert entry.unique_id == f"{mock_config_entry.entry_id}-{suffix}"
            assert entry.original_name == name
            state = hass.states.get(entity_id)
            assert state is not None, entity_id
            assert state.attributes["friendly_name"] == f"Test Plant {name}"

        await hass.config_entries.async_unload(mock_config_entry.entry_id)
        await hass.async_block_till_done()


class TestSensorDeviceInfo:
    """Tests for sensor device info."""

    async def test_sensor_device_info(
        self,
        hass: HomeAssistant,
        init_integration: MockConfigEntry,
    ) -> None:
        """Test that sensors have correct device info."""
        plant = init_integration.runtime_data.plant

        for sensor in plant.meter_entities:
            device_info = sensor.device_info
            assert (DOMAIN, plant.unique_id) in device_info_field(
                device_info, "identifiers"
            )

    async def test_integral_sensor_device_info(
        self,
        hass: HomeAssistant,
        init_integration: MockConfigEntry,
    ) -> None:
        """Test that integral sensors have correct device info."""
        plant = init_integration.runtime_data.plant

        for sensor in plant.integral_entities:
            device_info = sensor.device_info
            assert (DOMAIN, plant.unique_id) in device_info_field(
                device_info, "identifiers"
            )


class TestSensorEntityIdRename:
    """Tests for sensor handling when entity IDs are renamed."""

    async def test_external_sensor_rename_updates_tracking(
        self,
        hass: HomeAssistant,
        init_integration: MockConfigEntry,
    ) -> None:
        """Test that renaming an external sensor updates the tracking."""
        plant = init_integration.runtime_data.plant
        sensor = plant.sensor_temperature

        old_entity_id = "sensor.test_temperature"
        new_entity_id = "sensor.renamed_temperature"

        # Verify the sensor is tracking the original external sensor
        assert sensor.external_sensor == old_entity_id

        # Create the new sensor state
        hass.states.async_set(
            new_entity_id,
            "25.0",
            {"unit_of_measurement": "°C"},
        )
        await hass.async_block_till_done()

        # Fire entity registry update event (simulating a rename)
        hass.bus.async_fire(
            EVENT_ENTITY_REGISTRY_UPDATED,
            {
                "action": "update",
                "entity_id": new_entity_id,
                "old_entity_id": old_entity_id,
                "changes": {"entity_id": new_entity_id},
            },
        )
        await hass.async_block_till_done()

        # Verify the sensor updated its external sensor reference
        assert sensor.external_sensor == new_entity_id

    async def test_non_rename_update_does_not_change_tracking(
        self,
        hass: HomeAssistant,
        init_integration: MockConfigEntry,
    ) -> None:
        """Test that non-rename updates don't affect tracking."""
        plant = init_integration.runtime_data.plant
        sensor = plant.sensor_temperature

        original_external = sensor.external_sensor

        # Fire entity registry update event without old_entity_id (not a rename)
        hass.bus.async_fire(
            EVENT_ENTITY_REGISTRY_UPDATED,
            {
                "action": "update",
                "entity_id": "sensor.some_other_sensor",
                "changes": {"friendly_name": "New Name"},
            },
        )
        await hass.async_block_till_done()

        # Verify the external sensor reference is unchanged
        assert sensor.external_sensor == original_external

    async def test_unrelated_entity_rename_does_not_change_tracking(
        self,
        hass: HomeAssistant,
        init_integration: MockConfigEntry,
    ) -> None:
        """Test that renaming an unrelated entity doesn't affect tracking."""
        plant = init_integration.runtime_data.plant
        sensor = plant.sensor_temperature

        original_external = sensor.external_sensor

        # Fire entity registry update event for an unrelated entity
        hass.bus.async_fire(
            EVENT_ENTITY_REGISTRY_UPDATED,
            {
                "action": "update",
                "entity_id": "sensor.completely_unrelated",
                "old_entity_id": "sensor.old_unrelated",
                "changes": {"entity_id": "sensor.completely_unrelated"},
            },
        )
        await hass.async_block_till_done()

        # Verify the external sensor reference is unchanged
        assert sensor.external_sensor == original_external

    async def test_total_integral_source_rename_updates_tracking(
        self,
        hass: HomeAssistant,
        init_integration: MockConfigEntry,
    ) -> None:
        """Test that renaming the PPFD sensor updates the total integral tracking."""
        plant = init_integration.runtime_data.plant
        integral_sensor = plant.total_integral
        ppfd_sensor = plant.ppfd

        old_entity_id = ppfd_sensor.entity_id
        new_entity_id = "sensor.renamed_ppfd"

        # Verify the integral sensor is tracking the PPFD sensor
        assert integral_sensor._source_entity == old_entity_id

        # Rename the entity via the entity registry so HA's internal handlers
        # can find the registry entry (avoids AssertionError in teardown)
        ent_reg = er.async_get(hass)
        ent_reg.async_update_entity(old_entity_id, new_entity_id=new_entity_id)
        await hass.async_block_till_done()

        # The rename reloads the plant; the new integral is built on the new id
        plant = init_integration.runtime_data.plant
        integral_sensor = plant.total_integral
        assert integral_sensor._source_entity == new_entity_id
        assert integral_sensor._sensor_source_id == new_entity_id

    async def test_dli_source_rename_updates_tracking(
        self,
        hass: HomeAssistant,
        init_integration: MockConfigEntry,
    ) -> None:
        """Test that renaming the integral sensor updates the DLI tracking."""
        plant = init_integration.runtime_data.plant
        dli_sensor = plant.dli
        integral_sensor = plant.total_integral

        old_entity_id = integral_sensor.entity_id
        new_entity_id = "sensor.renamed_integral"

        # Verify the DLI sensor is tracking the integral sensor
        assert dli_sensor._sensor_source_id == old_entity_id

        # Rename the entity via the entity registry so HA's internal handlers
        # can find the registry entry (avoids AssertionError in teardown)
        ent_reg = er.async_get(hass)
        ent_reg.async_update_entity(old_entity_id, new_entity_id=new_entity_id)
        await hass.async_block_till_done()

        # The rename reloads the plant; the new DLI is built on the new id
        dli_sensor = init_integration.runtime_data.plant.dli
        assert dli_sensor._sensor_source_id == new_entity_id


class TestSensorRemovalAndConfigPersistence:
    """Tests for sensor removal handling and config entry persistence."""

    async def test_external_sensor_deletion_clears_reference(
        self,
        hass: HomeAssistant,
        init_integration: MockConfigEntry,
    ) -> None:
        """Test that deleting an external sensor clears the reference."""
        plant = init_integration.runtime_data.plant
        sensor = plant.sensor_temperature

        original_external = "sensor.test_temperature"
        assert sensor.external_sensor == original_external

        # Fire entity registry remove event (simulating deletion)
        hass.bus.async_fire(
            EVENT_ENTITY_REGISTRY_UPDATED,
            {
                "action": "remove",
                "entity_id": original_external,
            },
        )
        await hass.async_block_till_done()

        # Verify the external sensor reference was cleared
        assert sensor.external_sensor is None

    async def test_unrelated_sensor_deletion_does_not_clear_reference(
        self,
        hass: HomeAssistant,
        init_integration: MockConfigEntry,
    ) -> None:
        """Test that deleting an unrelated sensor doesn't affect tracking."""
        plant = init_integration.runtime_data.plant
        sensor = plant.sensor_temperature

        original_external = sensor.external_sensor

        # Fire entity registry remove event for an unrelated entity
        hass.bus.async_fire(
            EVENT_ENTITY_REGISTRY_UPDATED,
            {
                "action": "remove",
                "entity_id": "sensor.completely_unrelated",
            },
        )
        await hass.async_block_till_done()

        # Verify the external sensor reference is unchanged
        assert sensor.external_sensor == original_external

    async def test_replace_sensor_updates_config_entry(
        self,
        hass: HomeAssistant,
        init_integration: MockConfigEntry,
    ) -> None:
        """Test that replacing a sensor updates the config entry."""
        from custom_components.plant.const import (
            FLOW_PLANT_INFO,
            FLOW_SENSOR_TEMPERATURE,
        )

        plant = init_integration.runtime_data.plant
        sensor = plant.sensor_temperature

        original_external = "sensor.test_temperature"
        new_external = "sensor.new_temperature"
        assert sensor.external_sensor == original_external

        # Set up the new sensor state
        hass.states.async_set(
            new_external,
            "25.0",
            {"unit_of_measurement": "°C"},
        )
        await hass.async_block_till_done()

        # Replace the external sensor
        sensor.replace_external_sensor(new_external)
        await hass.async_block_till_done()

        # Verify the sensor reference was updated
        assert sensor.external_sensor == new_external

        # Verify the config entry was updated
        entry = hass.config_entries.async_get_entry(init_integration.entry_id)
        assert entry is not None
        assert entry.data[FLOW_PLANT_INFO][FLOW_SENSOR_TEMPERATURE] == new_external

    async def test_remove_sensor_updates_config_entry(
        self,
        hass: HomeAssistant,
        init_integration: MockConfigEntry,
    ) -> None:
        """Test that removing a sensor (setting to None) updates the config entry."""
        from custom_components.plant.const import (
            FLOW_PLANT_INFO,
            FLOW_SENSOR_MOISTURE,
        )

        plant = init_integration.runtime_data.plant
        sensor = plant.sensor_moisture

        original_external = "sensor.test_moisture"
        assert sensor.external_sensor == original_external

        # Remove the external sensor
        sensor.replace_external_sensor(None)
        await hass.async_block_till_done()

        # Verify the sensor reference was cleared
        assert sensor.external_sensor is None

        # Verify the config entry was updated
        entry = hass.config_entries.async_get_entry(init_integration.entry_id)
        assert entry is not None
        assert entry.data[FLOW_PLANT_INFO][FLOW_SENSOR_MOISTURE] is None

    async def test_external_sensor_deletion_updates_config_entry(
        self,
        hass: HomeAssistant,
        init_integration: MockConfigEntry,
    ) -> None:
        """Test that deleting an external sensor also updates the config entry."""
        from custom_components.plant.const import (
            FLOW_PLANT_INFO,
            FLOW_SENSOR_ILLUMINANCE,
        )

        plant = init_integration.runtime_data.plant
        sensor = plant.sensor_illuminance

        original_external = "sensor.test_illuminance"
        assert sensor.external_sensor == original_external

        # Fire entity registry remove event (simulating deletion)
        hass.bus.async_fire(
            EVENT_ENTITY_REGISTRY_UPDATED,
            {
                "action": "remove",
                "entity_id": original_external,
            },
        )
        await hass.async_block_till_done()

        # Verify the external sensor reference was cleared
        assert sensor.external_sensor is None

        # Verify the config entry was updated
        entry = hass.config_entries.async_get_entry(init_integration.entry_id)
        assert entry is not None
        assert entry.data[FLOW_PLANT_INFO][FLOW_SENSOR_ILLUMINANCE] is None

    async def test_all_sensors_have_config_keys(
        self,
        hass: HomeAssistant,
        init_integration: MockConfigEntry,
    ) -> None:
        """Test that all current status sensors have config keys defined."""
        from custom_components.plant.const import (
            FLOW_SENSOR_CO2,
            FLOW_SENSOR_CONDUCTIVITY,
            FLOW_SENSOR_HUMIDITY,
            FLOW_SENSOR_ILLUMINANCE,
            FLOW_SENSOR_MOISTURE,
            FLOW_SENSOR_SOIL_TEMPERATURE,
            FLOW_SENSOR_TEMPERATURE,
        )

        plant = init_integration.runtime_data.plant

        # Verify all sensors have the expected config keys
        assert plant.sensor_temperature._config_key == FLOW_SENSOR_TEMPERATURE
        assert plant.sensor_moisture._config_key == FLOW_SENSOR_MOISTURE
        assert plant.sensor_conductivity._config_key == FLOW_SENSOR_CONDUCTIVITY
        assert plant.sensor_illuminance._config_key == FLOW_SENSOR_ILLUMINANCE
        assert plant.sensor_humidity._config_key == FLOW_SENSOR_HUMIDITY
        assert plant.sensor_co2._config_key == FLOW_SENSOR_CO2
        assert plant.sensor_soil_temperature._config_key == FLOW_SENSOR_SOIL_TEMPERATURE


SOURCE_ENTITY_ID = "sensor.test_temperature"
SOURCE_UNIQUE_ID = "0x00158d0001a2b3c4_temperature_zigbee2mqtt"


def _register_source(hass: HomeAssistant, unique_id: str, object_id: str) -> str:
    """Register a source sensor the way MQTT discovery does; return its entity_id."""
    entry = er.async_get(hass).async_get_or_create(
        "sensor", "mqtt", unique_id, suggested_object_id=object_id
    )
    return entry.entity_id


def _register_existing_source(hass: HomeAssistant) -> None:
    """Put the plant's temperature source into the entity registry under its own id."""
    state = hass.states.get(SOURCE_ENTITY_ID)
    hass.states.async_remove(SOURCE_ENTITY_ID)
    entity_id = _register_source(hass, SOURCE_UNIQUE_ID, "test_temperature")
    assert entity_id == SOURCE_ENTITY_ID
    hass.states.async_set(SOURCE_ENTITY_ID, state.state, state.attributes)


class TestRemovedSourceComesBack:
    """A source that is removed and re-created (Zigbee2MQTT rename) is linked again."""

    async def test_recreated_under_new_entity_id_is_linked_again(
        self,
        hass: HomeAssistant,
        init_integration: MockConfigEntry,
    ) -> None:
        """The re-created source is followed to its new entity_id."""
        from custom_components.plant.const import (
            FLOW_PLANT_INFO,
            FLOW_SENSOR_TEMPERATURE,
        )

        plant = init_integration.runtime_data.plant
        meter = plant.sensor_temperature
        _register_existing_source(hass)

        er.async_get(hass).async_remove(SOURCE_ENTITY_ID)
        await hass.async_block_till_done()
        assert meter.external_sensor == SOURCE_ENTITY_ID

        # The old id is still taken by its state, so HA picks a new one
        new_entity_id = _register_source(
            hass, SOURCE_UNIQUE_ID, "kitchen_aloe_temperature"
        )
        await hass.async_block_till_done()
        assert new_entity_id == "sensor.kitchen_aloe_temperature"

        assert meter.external_sensor == new_entity_id
        entry = hass.config_entries.async_get_entry(init_integration.entry_id)
        assert entry.data[FLOW_PLANT_INFO][FLOW_SENSOR_TEMPERATURE] == new_entity_id
        meter_entry = er.async_get(hass).async_get(meter.entity_id)
        assert meter_entry.disabled_by is None

        # The window is closed: it must not clear the source later
        async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=61))
        await hass.async_block_till_done()
        assert meter.external_sensor == new_entity_id

    async def test_recreated_under_same_entity_id_stays_linked(
        self,
        hass: HomeAssistant,
        init_integration: MockConfigEntry,
    ) -> None:
        """A source that comes back under its old entity_id is kept."""
        plant = init_integration.runtime_data.plant
        meter = plant.sensor_temperature
        _register_existing_source(hass)

        er.async_get(hass).async_remove(SOURCE_ENTITY_ID)
        hass.states.async_remove(SOURCE_ENTITY_ID)
        await hass.async_block_till_done()

        entity_id = _register_source(hass, SOURCE_UNIQUE_ID, "something_else")
        await hass.async_block_till_done()
        assert entity_id == SOURCE_ENTITY_ID

        async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=61))
        await hass.async_block_till_done()
        assert meter.external_sensor == SOURCE_ENTITY_ID

    async def test_other_new_entity_is_not_linked(
        self,
        hass: HomeAssistant,
        init_integration: MockConfigEntry,
    ) -> None:
        """A different entity created in the window is not taken as the source."""
        plant = init_integration.runtime_data.plant
        meter = plant.sensor_temperature
        _register_existing_source(hass)

        er.async_get(hass).async_remove(SOURCE_ENTITY_ID)
        await hass.async_block_till_done()

        _register_source(hass, "0x00158d0009999999_temperature", "other_temperature")
        await hass.async_block_till_done()
        assert meter.external_sensor == SOURCE_ENTITY_ID

        async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=61))
        await hass.async_block_till_done()
        assert meter.external_sensor is None

    async def test_source_that_does_not_return_is_cleared_after_window(
        self,
        hass: HomeAssistant,
        init_integration: MockConfigEntry,
    ) -> None:
        """A removed source is kept for the window, then cleared and its meter disabled."""
        plant = init_integration.runtime_data.plant
        meter = plant.sensor_temperature
        _register_existing_source(hass)

        er.async_get(hass).async_remove(SOURCE_ENTITY_ID)
        await hass.async_block_till_done()

        async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=59))
        await hass.async_block_till_done()
        assert meter.external_sensor == SOURCE_ENTITY_ID

        async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=61))
        await hass.async_block_till_done()
        assert meter.external_sensor is None
        meter_entry = er.async_get(hass).async_get(meter.entity_id)
        assert meter_entry.disabled_by == er.RegistryEntryDisabler.INTEGRATION

    async def test_replacing_the_source_in_the_window_is_kept(
        self,
        hass: HomeAssistant,
        init_integration: MockConfigEntry,
    ) -> None:
        """A sensor chosen by the user during the window is not cleared by it."""
        plant = init_integration.runtime_data.plant
        meter = plant.sensor_temperature
        _register_existing_source(hass)

        er.async_get(hass).async_remove(SOURCE_ENTITY_ID)
        await hass.async_block_till_done()

        meter.replace_external_sensor("sensor.test_soil_temperature")
        async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=61))
        await hass.async_block_till_done()
        assert meter.external_sensor == "sensor.test_soil_temperature"


class TestDliSensorsWhenIlluminanceRemoved:
    """Tests for DLI-related sensors when illuminance sensor is removed."""

    async def test_ppfd_becomes_none_when_illuminance_external_removed(
        self,
        hass: HomeAssistant,
        init_integration: MockConfigEntry,
    ) -> None:
        """Test that PPFD is disabled when illuminance external sensor is removed."""
        plant = init_integration.runtime_data.plant
        illuminance_sensor = plant.sensor_illuminance
        ppfd_sensor = plant.ppfd

        # Update illuminance sensor to get value from external sensor
        illuminance_sensor.async_schedule_update_ha_state(True)
        await hass.async_block_till_done()

        # Verify illuminance has a value from the external sensor
        assert illuminance_sensor.native_value is not None

        # Update PPFD to get calculated value
        ppfd_sensor.async_schedule_update_ha_state(True)
        await hass.async_block_till_done()

        # PPFD should have a value when illuminance is available
        assert ppfd_sensor.native_value is not None

        # Remove the external sensor from the illuminance sensor
        illuminance_sensor.replace_external_sensor(None)
        await hass.async_block_till_done()

        # Illuminance and PPFD entities should be disabled by the integration
        ent_reg = er.async_get(hass)
        illuminance_entry = ent_reg.async_get(illuminance_sensor.entity_id)
        assert illuminance_entry.disabled_by == er.RegistryEntryDisabler.INTEGRATION
        ppfd_entry = ent_reg.async_get(ppfd_sensor.entity_id)
        assert ppfd_entry.disabled_by == er.RegistryEntryDisabler.INTEGRATION

    async def test_illuminance_sensor_deletion_affects_ppfd(
        self,
        hass: HomeAssistant,
        init_integration: MockConfigEntry,
    ) -> None:
        """Test that deleting the illuminance external sensor affects PPFD."""
        plant = init_integration.runtime_data.plant
        illuminance_sensor = plant.sensor_illuminance
        ppfd_sensor = plant.ppfd

        original_external = "sensor.test_illuminance"
        assert illuminance_sensor.external_sensor == original_external

        # Fire entity registry remove event (simulating deletion)
        hass.bus.async_fire(
            EVENT_ENTITY_REGISTRY_UPDATED,
            {
                "action": "remove",
                "entity_id": original_external,
            },
        )
        await hass.async_block_till_done()

        # Verify illuminance external sensor was cleared
        assert illuminance_sensor.external_sensor is None

        # The PPFD sensor is disabled now, so read it without writing state
        await ppfd_sensor.async_update()

        # PPFD should become None
        assert ppfd_sensor.native_value is None


class TestPpfdSensorWithPpfdSource:
    """Tests for PPFD sensor when source already provides PPFD (e.g., FYTA sensors)."""

    async def test_ppfd_converts_umol_source_to_mol(
        self, hass: HomeAssistant, init_integration: MockConfigEntry
    ) -> None:
        """A µmol/s⋅m² source is converted to the sensor's mol/s⋅m²."""
        plant = init_integration.runtime_data.plant
        ppfd_sensor = plant.ppfd
        illuminance_sensor = plant.sensor_illuminance

        # Set up a PPFD source sensor (like FYTA)
        ppfd_value = 500  # µmol/s⋅m²
        await set_sensor_state(
            hass,
            "sensor.fyta_light",
            ppfd_value,
            {"unit_of_measurement": "µmol/s⋅m²"},
        )

        # Replace external sensor with PPFD source
        illuminance_sensor.replace_external_sensor("sensor.fyta_light")
        await illuminance_sensor.async_update()
        illuminance_sensor.async_write_ha_state()
        await hass.async_block_till_done()

        await ppfd_sensor.async_update()

        assert ppfd_sensor.native_value == pytest.approx(ppfd_value / 1e6)

    async def test_illuminance_from_ppfd_source_has_no_illuminance_class(
        self,
        hass: HomeAssistant,
        init_integration: MockConfigEntry,
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        """A PPFD reading is not published under the lux-only illuminance class."""
        plant = init_integration.runtime_data.plant
        illuminance_sensor = plant.sensor_illuminance
        await set_sensor_state(
            hass, "sensor.fyta_light", 500, {"unit_of_measurement": "μmol/s⋅m²"}
        )

        illuminance_sensor.replace_external_sensor("sensor.fyta_light")
        await hass.async_block_till_done()

        state = hass.states.get(illuminance_sensor.entity_id)
        assert state.state == "500.0"
        assert state.attributes["unit_of_measurement"] == "μmol/s⋅m²"
        assert "device_class" not in state.attributes
        assert "is not a valid unit for the device class" not in caplog.text

    async def test_illuminance_from_lux_source_keeps_illuminance_class(
        self, hass: HomeAssistant, init_integration: MockConfigEntry
    ) -> None:
        """A lux reading keeps the illuminance device class."""
        plant = init_integration.runtime_data.plant
        illuminance_sensor = plant.sensor_illuminance
        await set_sensor_state(
            hass, "sensor.test_illuminance", 5000, {"unit_of_measurement": "lx"}
        )
        await hass.async_block_till_done()

        state = hass.states.get(illuminance_sensor.entity_id)
        assert state.state == "5000.0"
        assert state.attributes["unit_of_measurement"] == "lx"
        assert state.attributes["device_class"] == "illuminance"

    async def test_ppfd_still_converts_lux_source(
        self, hass: HomeAssistant, init_integration: MockConfigEntry
    ) -> None:
        """Test PPFD still converts from lux when source provides lux."""
        plant = init_integration.runtime_data.plant
        ppfd_sensor = plant.ppfd
        illuminance_sensor = plant.sensor_illuminance

        lux_value = 10000
        await set_sensor_state(
            hass,
            "sensor.test_illuminance",
            lux_value,
            {"unit_of_measurement": "lx"},
        )

        await illuminance_sensor.async_update()
        illuminance_sensor.async_write_ha_state()
        await hass.async_block_till_done()

        await ppfd_sensor.async_update()

        expected_ppfd = lux_value * DEFAULT_LUX_TO_PPFD / 1000000
        assert ppfd_sensor.native_value == pytest.approx(expected_ppfd, rel=0.01)

    async def test_ppfd_detects_various_mol_units(
        self, hass: HomeAssistant, init_integration: MockConfigEntry
    ) -> None:
        """Test PPFD detection works for various mol unit formats."""
        plant = init_integration.runtime_data.plant
        ppfd_sensor = plant.ppfd
        illuminance_sensor = plant.sensor_illuminance

        # U+00B5 micro sign, U+03BC Greek mu, plain mol
        expected_by_unit = {
            "\u00b5mol/s⋅m²": 100e-6,
            "\u03bcmol/s⋅m²": 100e-6,
            "mol/s⋅m²": 100,
        }

        for unit, expected in expected_by_unit.items():
            await set_sensor_state(
                hass, "sensor.ppfd_test", 100, {"unit_of_measurement": unit}
            )
            illuminance_sensor.replace_external_sensor("sensor.ppfd_test")
            await illuminance_sensor.async_update()
            illuminance_sensor.async_write_ha_state()
            await hass.async_block_till_done()
            await ppfd_sensor.async_update()

            assert ppfd_sensor.native_value == pytest.approx(
                expected
            ), f"Failed for unit: {unit}"

    async def test_ppfd_unknown_source_unit_gives_no_value(
        self,
        hass: HomeAssistant,
        init_integration: MockConfigEntry,
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        """An unknown PPFD unit is not guessed at, and is logged once."""
        plant = init_integration.runtime_data.plant
        illuminance_sensor = plant.sensor_illuminance
        await set_sensor_state(
            hass, "sensor.ppfd_test", 100, {"unit_of_measurement": "mmol/s⋅m²"}
        )
        illuminance_sensor.replace_external_sensor("sensor.ppfd_test")
        await hass.async_block_till_done()

        await set_sensor_state(
            hass, "sensor.ppfd_test", 200, {"unit_of_measurement": "mmol/s⋅m²"}
        )
        await hass.async_block_till_done()

        assert plant.ppfd.native_value is None
        assert caplog.text.count("Unknown PPFD unit 'mmol/s⋅m²'") == 1

    async def test_ppfd_source_detection_flag(
        self, hass: HomeAssistant, init_integration: MockConfigEntry
    ) -> None:
        """Test that _source_is_ppfd flag is correctly set."""
        plant = init_integration.runtime_data.plant
        ppfd_sensor = plant.ppfd
        illuminance_sensor = plant.sensor_illuminance

        # Initially with lux source
        await set_sensor_state(
            hass,
            "sensor.test_illuminance",
            10000,
            {"unit_of_measurement": "lx"},
        )
        await illuminance_sensor.async_update()
        illuminance_sensor.async_write_ha_state()
        await hass.async_block_till_done()
        await ppfd_sensor.async_update()
        assert ppfd_sensor._source_is_ppfd is False

        # Switch to PPFD source
        await set_sensor_state(
            hass, "sensor.fyta_light", 500, {"unit_of_measurement": "µmol/s⋅m²"}
        )
        illuminance_sensor.replace_external_sensor("sensor.fyta_light")
        await illuminance_sensor.async_update()
        illuminance_sensor.async_write_ha_state()
        await hass.async_block_till_done()
        await ppfd_sensor.async_update()
        assert ppfd_sensor._source_is_ppfd is True

    async def test_dli_from_umol_source_matches_lux(
        self, hass: HomeAssistant, mock_external_sensors: None, freezer
    ) -> None:
        """A µmol/s⋅m² source gives the same DLI as the equivalent lux source."""
        # Start at local noon so the 70 minutes below never cross the daily reset.
        freezer.move_to(dt_util.now().replace(hour=12, minute=0, second=0))
        lux = 10000
        await set_sensor_state(
            hass, "sensor.lux_light", lux, {"unit_of_measurement": "lx"}
        )
        await set_sensor_state(
            hass,
            "sensor.umol_light",
            lux * DEFAULT_LUX_TO_PPFD,
            {"unit_of_measurement": "\u03bcmol/s⋅m²"},
        )
        plants = []
        for source in ("sensor.lux_light", "sensor.umol_light"):
            entry = MockConfigEntry(
                domain=DOMAIN,
                data=create_plant_config_data(name=source, illuminance_sensor=source),
                entry_id=source,
            )
            entry.add_to_hass(hass)
            await hass.config_entries.async_setup(entry.entry_id)
            await hass.async_block_till_done()
            plants.append(entry.runtime_data.plant)

        for _ in range(7):
            freezer.tick(600)
            for source in ("sensor.lux_light", "sensor.umol_light"):
                state = hass.states.get(source)
                hass.states.async_set(source, state.state, state.attributes, True)
            await hass.async_block_till_done()
        await hass.async_block_till_done()

        lux_dli, umol_dli = (
            float(hass.states.get(plant.dli.entity_id).state) for plant in plants
        )
        assert lux_dli > 0.1
        assert umol_dli == pytest.approx(lux_dli, rel=0.01)


class TestProblemDetectionWithPpfdSource:
    """Tests for problem detection when using PPFD source."""

    async def test_illuminance_status_skipped_for_ppfd_source(
        self, hass: HomeAssistant, init_integration: MockConfigEntry
    ) -> None:
        """Test that illuminance_status is None when source is PPFD."""
        plant = init_integration.runtime_data.plant
        illuminance_sensor = plant.sensor_illuminance

        # Set up PPFD source with high value that would trigger alert with lux
        await set_sensor_state(
            hass, "sensor.fyta_light", 5000, {"unit_of_measurement": "µmol/s⋅m²"}
        )

        illuminance_sensor.replace_external_sensor("sensor.fyta_light")
        await illuminance_sensor.async_update()
        illuminance_sensor.async_write_ha_state()
        await hass.async_block_till_done()

        plant.update()
        await hass.async_block_till_done()

        # illuminance_status should be None (skipped) for PPFD source
        assert plant.illuminance_status is None

    async def test_illuminance_status_works_for_lux_source(
        self, hass: HomeAssistant, init_integration: MockConfigEntry
    ) -> None:
        """Test that illuminance_status works normally for lux sources."""
        plant = init_integration.runtime_data.plant
        illuminance_sensor = plant.sensor_illuminance

        # Set high lux value (above typical max threshold of 100000)
        await set_sensor_state(
            hass, "sensor.test_illuminance", 150000, {"unit_of_measurement": "lx"}
        )

        await illuminance_sensor.async_update()
        illuminance_sensor.async_write_ha_state()
        await hass.async_block_till_done()

        plant.update()
        await hass.async_block_till_done()

        # illuminance_status should be STATE_HIGH for excessive lux
        from custom_components.plant.const import STATE_HIGH

        assert plant.illuminance_status == STATE_HIGH

    async def test_plant_state_not_problem_for_ppfd_high_value(
        self, hass: HomeAssistant, init_integration: MockConfigEntry
    ) -> None:
        """Test that plant state is not 'problem' when PPFD value is high."""
        plant = init_integration.runtime_data.plant
        illuminance_sensor = plant.sensor_illuminance

        # Set up PPFD source with value that would be way over lux threshold
        # (5000 µmol/s⋅m² would be ~270,000 lux equivalent)
        await set_sensor_state(
            hass, "sensor.fyta_light", 5000, {"unit_of_measurement": "µmol/s⋅m²"}
        )

        illuminance_sensor.replace_external_sensor("sensor.fyta_light")
        await illuminance_sensor.async_update()
        illuminance_sensor.async_write_ha_state()
        await hass.async_block_till_done()

        plant.update()
        await hass.async_block_till_done()

        # Plant state should not be "problem" due to illuminance
        # (it may still be unknown if no other sensors have values)
        assert plant.illuminance_status is None


class TestVpdSensor:
    """Tests for the VPD sensor calculation.

    The Fahrenheit test mirrors the real bug condition for #440: when HA's
    system unit is °F, the plant-owned mirror temperature sensor (device
    class ``temperature``) publishes its state in °F to ``hass.states``,
    and ``_get_temperature_celsius`` reads it back without converting.

    The Kelvin test guards the generalised form of the fix: any unit in
    ``TemperatureConverter.VALID_UNITS`` other than Celsius should be
    converted before Tetens is applied. HA's system unit can only be °C
    or °F, but external sensors (thermocouples, etc.) may legitimately
    publish in Kelvin.
    """

    async def test_vpd_when_system_unit_is_celsius(
        self,
        hass: HomeAssistant,
        mock_config_entry: MockConfigEntry,
    ) -> None:
        """Baseline: HA system in °C, external sensor in °C → correct VPD."""
        from homeassistant.util.unit_system import METRIC_SYSTEM

        hass.config.units = METRIC_SYSTEM
        hass.states.async_set(
            "sensor.test_temperature",
            "16.67",
            {"unit_of_measurement": "°C", "device_class": "temperature"},
        )
        hass.states.async_set(
            "sensor.test_humidity",
            "74.4",
            {"unit_of_measurement": "%", "device_class": "humidity"},
        )
        mock_config_entry.add_to_hass(hass)
        await hass.config_entries.async_setup(mock_config_entry.entry_id)
        await hass.async_block_till_done()

        plant = mock_config_entry.runtime_data.plant
        await plant.sensor_temperature.async_update()
        plant.sensor_temperature.async_write_ha_state()
        await plant.sensor_humidity.async_update()
        plant.sensor_humidity.async_write_ha_state()
        await hass.async_block_till_done()
        await plant.vpd.async_update()

        # SVP(16.67°C) * (1 - 74.4/100) ≈ 1.897 * 0.256 ≈ 0.486 kPa
        assert plant.vpd.native_value == pytest.approx(0.49, abs=0.01)

    async def test_vpd_when_system_unit_is_fahrenheit(
        self,
        hass: HomeAssistant,
        mock_config_entry: MockConfigEntry,
    ) -> None:
        """Regression test for #440.

        HA system unit is °F; the external sensor reports 62 °F (= 16.67 °C).
        VPD must come out near 0.49 kPa. Before the fix, the mirror sensor
        published "62.0 °F" to hass.states, ``_get_temperature_celsius``
        returned 62 (treating °F as °C), and VPD landed near 5.6 kPa.
        """
        from homeassistant.util.unit_system import US_CUSTOMARY_SYSTEM

        hass.config.units = US_CUSTOMARY_SYSTEM
        hass.states.async_set(
            "sensor.test_temperature",
            "62.0",
            {"unit_of_measurement": "°F", "device_class": "temperature"},
        )
        hass.states.async_set(
            "sensor.test_humidity",
            "74.4",
            {"unit_of_measurement": "%", "device_class": "humidity"},
        )
        mock_config_entry.add_to_hass(hass)
        await hass.config_entries.async_setup(mock_config_entry.entry_id)
        await hass.async_block_till_done()

        plant = mock_config_entry.runtime_data.plant
        await plant.sensor_temperature.async_update()
        plant.sensor_temperature.async_write_ha_state()
        await plant.sensor_humidity.async_update()
        plant.sensor_humidity.async_write_ha_state()
        await hass.async_block_till_done()
        await plant.vpd.async_update()

        assert plant.vpd.native_value == pytest.approx(0.49, abs=0.01)

    async def test_vpd_when_source_sensor_reports_kelvin(
        self,
        hass: HomeAssistant,
        mock_config_entry: MockConfigEntry,
    ) -> None:
        """Source sensors reporting in Kelvin must also be converted.

        HA's system unit cannot be Kelvin (UnitSystem rejects it), but an
        external sensor with ``device_class=temperature`` and
        ``unit_of_measurement="K"`` can still propagate K through the
        mirror entity. 289.82 K = 16.67 °C, so with 74.4 % RH the VPD
        should still land near 0.49 kPa.
        """
        from homeassistant.util.unit_system import METRIC_SYSTEM

        hass.config.units = METRIC_SYSTEM
        hass.states.async_set(
            "sensor.test_temperature",
            "289.82",
            {"unit_of_measurement": "K", "device_class": "temperature"},
        )
        hass.states.async_set(
            "sensor.test_humidity",
            "74.4",
            {"unit_of_measurement": "%", "device_class": "humidity"},
        )
        mock_config_entry.add_to_hass(hass)
        await hass.config_entries.async_setup(mock_config_entry.entry_id)
        await hass.async_block_till_done()

        plant = mock_config_entry.runtime_data.plant
        await plant.sensor_temperature.async_update()
        plant.sensor_temperature.async_write_ha_state()
        await plant.sensor_humidity.async_update()
        plant.sensor_humidity.async_write_ha_state()
        await hass.async_block_till_done()
        await plant.vpd.async_update()

        assert plant.vpd.native_value == pytest.approx(0.49, abs=0.01)


async def _feed(hass: HomeAssistant, freezer, entity_id: str, values) -> None:
    """Write ``values`` to ``entity_id`` ten minutes apart."""
    for value in values:
        freezer.tick(600)
        state = hass.states.get(entity_id)
        hass.states.async_set(entity_id, str(value), state.attributes if state else {})
        await hass.async_block_till_done()


async def _rename(hass: HomeAssistant, entity_id: str) -> str:
    new_entity_id = f"{entity_id}_renamed"
    er.async_get(hass).async_update_entity(entity_id, new_entity_id=new_entity_id)
    await hass.async_block_till_done()
    return new_entity_id


class TestInternalSensorRename:
    """Computed sensors keep updating after their source is renamed (#553)."""

    async def test_vpd_follows_temperature_sensor_rename(
        self, hass: HomeAssistant, init_integration: MockConfigEntry
    ) -> None:
        plant = init_integration.runtime_data.plant
        source = plant.sensor_temperature.external_sensor
        await set_sensor_state(hass, source, "30")

        await _rename(hass, plant.sensor_temperature.entity_id)
        plant = init_integration.runtime_data.plant
        before = hass.states.get(plant.vpd.entity_id).state
        await set_sensor_state(hass, source, "20")
        # VPD is a second hop; HA 2026.3 delivers state changes one loop later
        await hass.async_block_till_done()

        assert hass.states.get(plant.vpd.entity_id).state != before

    @pytest.mark.parametrize(
        ("source_attr", "watcher_attr", "values"),
        [
            ("ppfd", "total_integral", [0.001, 0.002, 0.003]),
            ("total_integral", "dli", [1, 2, 3]),
            ("total_integral", "dli_24h", [1, 2, 3]),
        ],
    )
    async def test_light_sensors_follow_source_rename(
        self,
        hass: HomeAssistant,
        init_integration: MockConfigEntry,
        freezer,
        source_attr: str,
        watcher_attr: str,
        values: list[float],
    ) -> None:
        plant = init_integration.runtime_data.plant
        new_source = await _rename(hass, getattr(plant, source_attr).entity_id)
        plant = init_integration.runtime_data.plant
        watcher = getattr(plant, watcher_attr)
        await _feed(hass, freezer, new_source, values)
        before = hass.states.get(watcher.entity_id).state

        await _feed(hass, freezer, new_source, [v * 2 for v in values])

        assert hass.states.get(watcher.entity_id).state != before

    async def test_reloaded_vpd_leaves_no_listeners_behind(
        self, hass: HomeAssistant, mock_config_entry: MockConfigEntry
    ) -> None:
        """A reload (e.g. after a rename) must not leave the old VPD listening."""
        calls: list[object] = []
        on_state = PlantCurrentVpd._state_changed_event

        @callback
        def spy(self, event):
            calls.append(self)
            on_state(self, event)

        with patch.object(PlantCurrentVpd, "_state_changed_event", spy):
            mock_config_entry.add_to_hass(hass)
            await hass.config_entries.async_setup(mock_config_entry.entry_id)
            await hass.async_block_till_done()
            plant = mock_config_entry.runtime_data.plant
            old_vpd = plant.vpd
            source = plant.sensor_temperature.external_sensor

            await hass.config_entries.async_reload(mock_config_entry.entry_id)
            await hass.async_block_till_done()
            new_vpd = mock_config_entry.runtime_data.plant.vpd
            calls.clear()
            await set_sensor_state(hass, source, "25")
            # VPD is a second hop; HA 2026.3 delivers state changes one loop later
            await hass.async_block_till_done()

        assert old_vpd not in calls
        assert new_vpd in calls

    async def test_only_renames_of_own_entities_reload_the_plant(
        self, hass: HomeAssistant, init_integration: MockConfigEntry
    ) -> None:
        plant = init_integration.runtime_data.plant
        er.async_get(hass).async_get_or_create(
            "sensor", "other", "x1", suggested_object_id="unrelated"
        )
        with patch.object(
            hass.config_entries, "async_schedule_reload"
        ) as schedule_reload:
            await _rename(hass, "sensor.unrelated")
            schedule_reload.assert_not_called()

            await _rename(hass, plant.sensor_moisture.entity_id)
            schedule_reload.assert_called_once_with(init_integration.entry_id)
