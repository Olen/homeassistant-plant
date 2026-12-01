"""Tests for care tasks kept in a to-do list."""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime, time, timedelta
from typing import Any
from unittest.mock import AsyncMock, patch
from uuid import uuid4

import pytest
import voluptuous as vol
from awesomeversion import AwesomeVersion
from freezegun.api import FrozenDateTimeFactory
from homeassistant.components.todo import (
    TodoItem,
    TodoItemStatus,
    TodoListEntity,
    TodoListEntityFeature,
)
from homeassistant.config_entries import ConfigEntry, ConfigFlow
from homeassistant.const import (
    ATTR_NAME,
    STATE_UNKNOWN,
    Platform,
    UnitOfConductivity,
    __version__ as HA_VERSION,
)
from homeassistant.core import HomeAssistant, State
from homeassistant.data_entry_flow import UnknownHandler
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import entity_registry as er, issue_registry as ir
from homeassistant.helpers.entity_platform import (
    AddEntitiesCallback,
    async_get_platforms,
)
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util, slugify

from custom_components.plant import _async_start_care_tasks, care as care_module
from custom_components.plant.care import (
    CareSettings,
    CareTasks,
    care_modes,
    is_new_care_event,
)
from custom_components.plant.const import (
    CARE_EVENT_TYPES,
    CARE_FERTILIZE,
    CARE_MODE_INTERVAL,
    CARE_MODE_NONE,
    CARE_MODE_SENSOR,
    CARE_PRUNE,
    CARE_REPOT,
    CARE_WATER,
    DOMAIN,
    FLOW_CARE_TODO,
    FLOW_CARE_TODO_NEW,
    FLOW_CONDUCTIVITY_TRIGGER,
    FLOW_FERTILIZE_INTERVAL,
    FLOW_MOISTURE_TRIGGER,
    FLOW_PLANT_INFO,
    FLOW_PRUNE_INTERVAL,
    FLOW_REPOT_INTERVAL,
    FLOW_SENSOR_MOISTURE,
    FLOW_WATER_INTERVAL,
    FLOW_WATER_LEAD_DAYS,
    SERVICE_MARK_CARED,
    SERVICE_REPLACE_SENSOR,
    STATE_LOW,
)
from custom_components.plant.prediction import Prediction
from custom_components.plant.sensor import _moisture_history

from .common import set_sensor_state, update_plant_sensors
from .conftest import TEST_ENTRY_ID, TEST_PLANT_NAME, create_plant_config_data
from .ha_common import (
    MockConfigEntry,
    MockModule,
    MockPlatform,
    async_capture_events,
    async_fire_time_changed,
    mock_config_flow,
    mock_integration,
    mock_platform,
    mock_restore_cache_with_extra_data,
)

# HA 2026.11 wants None from async_setup_entry; older versions want True
SETUP_ENTRY_RETURNS_NONE = AwesomeVersion(HA_VERSION) >= AwesomeVersion("2026.11.0")

TODO_ENTITY_ID = "todo.plants"
PLANT_ENTITY_ID = "plant.test_plant"
MOISTURE = "sensor.test_moisture"
CONDUCTIVITY = "sensor.test_conductivity"


ALL_FEATURES = (
    TodoListEntityFeature.CREATE_TODO_ITEM
    | TodoListEntityFeature.UPDATE_TODO_ITEM
    | TodoListEntityFeature.DELETE_TODO_ITEM
    | TodoListEntityFeature.SET_DUE_DATE_ON_ITEM
    | TodoListEntityFeature.SET_DESCRIPTION_ON_ITEM
)


class FakeTodoList(TodoListEntity):
    """A to-do list kept in memory, like Local To-do."""

    def __init__(
        self,
        records_completed_time: bool,
        supported_features: TodoListEntityFeature = ALL_FEATURES,
        name: str = "Plants",
    ) -> None:
        self._attr_name = name
        self._attr_unique_id = slugify(name)
        self._attr_todo_items = []
        self._attr_supported_features = supported_features
        self._records_completed_time = records_completed_time

    async def async_create_todo_item(self, item: TodoItem) -> None:
        item.uid = uuid4().hex
        item.status = item.status or TodoItemStatus.NEEDS_ACTION
        self._attr_todo_items.append(item)
        self.async_write_ha_state()

    async def async_update_todo_item(self, item: TodoItem) -> None:
        for index, existing in enumerate(self._attr_todo_items):
            if existing.uid != item.uid:
                continue
            if (
                self._records_completed_time
                and item.status == TodoItemStatus.COMPLETED
                and item.completed is None
            ):
                item.completed = dt_util.now()
            self._attr_todo_items[index] = item
        self.async_write_ha_state()

    async def async_delete_todo_items(self, uids: list[str]) -> None:
        self._attr_todo_items = [i for i in self._attr_todo_items if i.uid not in uids]
        self.async_write_ha_state()

    def add_existing(self, **fields: Any) -> TodoItem:
        """Put an item in the list as if it had been there already."""
        item = TodoItem(uid=uuid4().hex, **fields)
        self._attr_todo_items.append(item)
        self.async_write_ha_state()
        return item


async def _setup_todo_list(
    hass: HomeAssistant,
    records_completed_time: bool = True,
    supported_features: TodoListEntityFeature = ALL_FEATURES,
    name: str = "Plants",
) -> FakeTodoList:
    """Add a to-do list as its own config entry of the mock "test" integration."""
    todo_list = FakeTodoList(records_completed_time, supported_features, name)
    lists: dict[str, FakeTodoList] = hass.data.setdefault("fake_todo_lists", {})

    async def async_setup_entry_init(
        hass: HomeAssistant, entry: ConfigEntry
    ) -> bool | None:
        await hass.config_entries.async_forward_entry_setups(entry, [Platform.TODO])
        if SETUP_ENTRY_RETURNS_NONE:
            return None
        return True

    async def async_setup_entry_platform(
        hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
    ) -> None:
        async_add_entities([lists[entry.entry_id]])

    if not lists:
        mock_integration(
            hass, MockModule("test", async_setup_entry=async_setup_entry_init)
        )
        mock_platform(hass, "test.config_flow")
        mock_platform(
            hass,
            "test.todo",
            MockPlatform(async_setup_entry=async_setup_entry_platform),
        )
        assert await async_setup_component(hass, "todo", {})
    entry = MockConfigEntry(domain="test")
    lists[entry.entry_id] = todo_list
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert hass.states.get(f"todo.{slugify(name)}") is not None
    return todo_list


async def _setup_plant(
    hass: HomeAssistant,
    plant_config_data: dict[str, Any],
    options: dict[str, Any],
    entry_id: str = TEST_ENTRY_ID,
) -> MockConfigEntry:
    entry = MockConfigEntry(
        domain=DOMAIN,
        title=plant_config_data[FLOW_PLANT_INFO][ATTR_NAME],
        data=plant_config_data,
        options=options,
        entry_id=entry_id,
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def _start_care_tasks_late(
    hass: HomeAssistant, plant, sensor_cares: set[str]
) -> None:
    """Start care tasks for a plant that was set up without them, then stop them."""
    modes = {}
    for care in (CARE_WATER, CARE_FERTILIZE, CARE_REPOT, CARE_PRUNE):
        modes[care] = CARE_MODE_SENSOR if care in sensor_cares else CARE_MODE_NONE
    care_tasks = CareTasks(
        hass,
        plant_entity_id=PLANT_ENTITY_ID,
        plant_name=lambda: plant.name,
        todo_entity_id=TODO_ENTITY_ID,
        intervals={},
        modes=modes,
        care_events=plant.care_events,
        moisture_status=lambda: plant.moisture_status,
        conductivity_status=lambda: plant.conductivity_status,
        predicted_watering=lambda: None,
    )
    await care_tasks.async_start()
    await hass.async_block_till_done()
    care_tasks.async_stop()


def _as_while_care_tasks_start(plant) -> None:
    """Put the plant back in the window between setup and the care tasks being up."""
    plant.care_tasks.async_stop()
    plant.care_tasks = None
    plant.care_tasks_starting = True


def _as_right_after_a_restart(plant) -> None:
    """Make the plant's statuses the restored ones, with no reading seen yet."""
    plant._restored_state_active = True
    plant._last_moisture_value = None
    plant._last_conductivity_value = None


def _care_events(hass: HomeAssistant, event_type: str) -> list[str]:
    """Event types recorded on the plant's entity for `event_type`, oldest first."""
    entity_id = er.async_get(hass).async_get_entity_id(
        "event", DOMAIN, f"{TEST_ENTRY_ID}-{event_type}"
    )
    return hass.data["care_events_seen"].get(entity_id, [])


class _TestFlow(ConfigFlow):
    """Config flow handler for the mock domain that holds the to-do list."""


@pytest.fixture(autouse=True)
def test_domain_flow():
    """Let the mock "test" domain have config entries."""
    with mock_config_flow("test", _TestFlow):
        yield


@pytest.fixture
def record_care_events(hass: HomeAssistant) -> None:
    """Collect every event type the care entity reports."""
    seen: dict[str, list[str]] = {}
    hass.data["care_events_seen"] = seen

    def _listener(event) -> None:
        new_state = event.data["new_state"]
        if new_state is None or not event.data["entity_id"].startswith("event."):
            return
        if new_state.attributes.get("event_type") is None:
            return
        seen.setdefault(event.data["entity_id"], []).append(
            new_state.attributes["event_type"]
        )

    hass.bus.async_listen("state_changed", _listener)


async def _set_moisture(hass: HomeAssistant, value: float) -> None:
    await set_sensor_state(hass, MOISTURE, value)
    await update_plant_sensors(hass, TEST_ENTRY_ID)
    # The plant hands its reaction to the loop with add_job, which is not a
    # task; let it run before waiting for what it starts.
    await asyncio.sleep(0)
    await hass.async_block_till_done()


async def _set_conductivity(hass: HomeAssistant, value: float) -> None:
    await set_sensor_state(hass, CONDUCTIVITY, value)
    await update_plant_sensors(hass, TEST_ENTRY_ID)
    await asyncio.sleep(0)
    await hass.async_block_till_done()


async def _set_conductivity_in(hass: HomeAssistant, value: float, unit: str) -> None:
    await set_sensor_state(hass, CONDUCTIVITY, value, {"unit_of_measurement": unit})
    await update_plant_sensors(hass, TEST_ENTRY_ID)
    await asyncio.sleep(0)
    await hass.async_block_till_done()


async def _replace_source(
    hass: HomeAssistant, meter_entity_id: str, new_source: str, value: float
) -> None:
    """Point a plant meter at another sensor, as the replace_sensor service does."""
    hass.states.async_set(new_source, value)
    await hass.services.async_call(
        DOMAIN,
        SERVICE_REPLACE_SENSOR,
        {"meter_entity": meter_entity_id, "new_sensor": new_source},
        blocking=True,
    )
    await update_plant_sensors(hass, TEST_ENTRY_ID)
    await asyncio.sleep(0)
    await hass.async_block_till_done()


def _current(todo_list: FakeTodoList, item: TodoItem) -> TodoItem:
    """The item as it is in the list now (updates replace the object)."""
    return next(i for i in todo_list.todo_items if i.uid == item.uid)


def _own(todo_list: FakeTodoList) -> list[TodoItem]:
    return [
        item
        for item in todo_list.todo_items
        if PLANT_ENTITY_ID in (item.description or "")
    ]


@pytest.mark.usefixtures("mock_external_sensors", "record_care_events")
class TestWatering:
    """Watering items come and go with the soil moisture."""

    async def test_dry_soil_adds_one_watering_item(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        todo_list = await _setup_todo_list(hass)
        await _setup_plant(hass, plant_config_data, {FLOW_CARE_TODO: TODO_ENTITY_ID})

        await _set_moisture(hass, 10)
        await _set_moisture(hass, 9)

        items = _own(todo_list)
        assert len(items) == 1
        assert items[0].summary == f"Water {TEST_PLANT_NAME}"
        assert items[0].status == TodoItemStatus.NEEDS_ACTION
        assert items[0].due == dt_util.now().date()
        assert items[0].description == f"{PLANT_ENTITY_ID} · water"

    async def test_plant_already_dry_gets_an_item_when_care_tasks_start(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        """The change to low happened before care tasks were listening."""
        todo_list = await _setup_todo_list(hass)
        entry = await _setup_plant(hass, plant_config_data, {})
        await _set_moisture(hass, 10)
        plant = entry.runtime_data.plant
        assert plant.moisture_status == STATE_LOW

        await _start_care_tasks_late(hass, plant, {CARE_WATER})

        assert [i.summary for i in _own(todo_list)] == [f"Water {TEST_PLANT_NAME}"]

    async def test_watering_seen_before_care_tasks_start_is_reported_once(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        """Dry at a restart with an item open; the soil reads OK before the list is up."""
        todo_list = await _setup_todo_list(hass)
        left_open = todo_list.add_existing(
            summary=f"Water {TEST_PLANT_NAME}",
            status=TodoItemStatus.NEEDS_ACTION,
            description=f"{PLANT_ENTITY_ID} · water",
        )
        entry = await _setup_plant(
            hass, plant_config_data, {FLOW_CARE_TODO: TODO_ENTITY_ID}
        )
        await _set_moisture(hass, 10)
        plant = entry.runtime_data.plant
        _as_while_care_tasks_start(plant)
        _as_right_after_a_restart(plant)
        await _set_moisture(hass, 45)
        assert _care_events(hass, "watered") == []

        await _async_start_care_tasks(hass, entry, plant)
        await hass.async_block_till_done()

        assert _current(todo_list, left_open).status == TodoItemStatus.COMPLETED
        assert _care_events(hass, "watered") == ["watered"]

    async def test_watering_seen_while_the_list_fails_to_start_is_still_reported(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        entry = await _setup_plant(
            hass, plant_config_data, {FLOW_CARE_TODO: "todo.gone"}
        )
        await _set_moisture(hass, 10)
        plant = entry.runtime_data.plant
        _as_while_care_tasks_start(plant)
        _as_right_after_a_restart(plant)
        await _set_moisture(hass, 45)

        await _async_start_care_tasks(hass, entry, plant)
        await hass.async_block_till_done()

        assert _care_events(hass, "watered") == ["watered"]

    async def test_fertilizing_seen_before_care_tasks_start_is_reported_once(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        todo_list = await _setup_todo_list(hass)
        left_open = todo_list.add_existing(
            summary=f"Fertilize {TEST_PLANT_NAME}",
            status=TodoItemStatus.NEEDS_ACTION,
            description=f"{PLANT_ENTITY_ID} · fertilize",
        )
        entry = await _setup_plant(
            hass, plant_config_data, {FLOW_CARE_TODO: TODO_ENTITY_ID}
        )
        await _set_conductivity(hass, 300)
        plant = entry.runtime_data.plant
        _as_while_care_tasks_start(plant)
        _as_right_after_a_restart(plant)
        await _set_conductivity(hass, 900)
        assert _care_events(hass, "fertilized") == []

        await _async_start_care_tasks(hass, entry, plant)
        await hass.async_block_till_done()

        assert _current(todo_list, left_open).status == TodoItemStatus.COMPLETED
        assert _care_events(hass, "fertilized") == ["fertilized"]

    async def test_an_item_open_in_moist_soil_survives_a_restart(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        """Moist soil with no restored dry status is not evidence of a watering."""
        todo_list = await _setup_todo_list(hass)
        left_open = todo_list.add_existing(
            summary=f"Water {TEST_PLANT_NAME}",
            status=TodoItemStatus.NEEDS_ACTION,
            description=f"{PLANT_ENTITY_ID} · water",
        )
        entry = await _setup_plant(hass, plant_config_data, {})
        await _set_moisture(hass, 45)
        plant = entry.runtime_data.plant
        _as_right_after_a_restart(plant)
        await _set_moisture(hass, 44)

        await _start_care_tasks_late(hass, plant, {CARE_WATER})

        assert _current(todo_list, left_open).status == TodoItemStatus.NEEDS_ACTION
        assert _care_events(hass, "watered") == []

    async def test_detected_watering_ticks_the_item_off(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        todo_list = await _setup_todo_list(hass)
        await _setup_plant(hass, plant_config_data, {FLOW_CARE_TODO: TODO_ENTITY_ID})
        await _set_moisture(hass, 10)

        await _set_moisture(hass, 45)

        items = _own(todo_list)
        assert [item.status for item in items] == [TodoItemStatus.COMPLETED]
        assert _care_events(hass, "watered") == ["watered"]

    async def test_slow_rise_out_of_dry_ticks_the_item_off(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        """Dry soil soaks water up slowly: no 10-point jump, but no longer dry."""
        todo_list = await _setup_todo_list(hass)
        await _setup_plant(hass, plant_config_data, {FLOW_CARE_TODO: TODO_ENTITY_ID})
        await _set_moisture(hass, 15)

        await _set_moisture(hass, 23)

        assert [i.status for i in _own(todo_list)] == [TodoItemStatus.COMPLETED]
        assert _care_events(hass, "watered") == ["watered"]

    async def test_lowering_the_minimum_is_not_a_watering(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        """The same reading re-checked against a lower minimum is not care."""
        todo_list = await _setup_todo_list(hass)
        entry = await _setup_plant(
            hass, plant_config_data, {FLOW_CARE_TODO: TODO_ENTITY_ID}
        )
        await _set_moisture(hass, 15)
        plant = entry.runtime_data.plant

        await plant.min_moisture.async_set_native_value(10)
        await _set_moisture(hass, 15)

        assert plant.moisture_status != STATE_LOW
        assert [i.status for i in _own(todo_list)] == [TodoItemStatus.NEEDS_ACTION]
        assert _care_events(hass, "watered") == []

    async def test_restored_status_does_not_tick_the_item_off_at_start(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        """Until the plant has a live reading, its restored status is not evidence."""
        todo_list = await _setup_todo_list(hass)
        left_open = todo_list.add_existing(
            summary=f"Water {TEST_PLANT_NAME}",
            status=TodoItemStatus.NEEDS_ACTION,
            description=f"{PLANT_ENTITY_ID} · water",
        )
        entry = await _setup_plant(hass, plant_config_data, {})
        await _set_moisture(hass, 45)
        plant = entry.runtime_data.plant
        plant._restored_state_active = True  # as right after a restart

        hass.config_entries.async_update_entry(
            entry, options={FLOW_CARE_TODO: TODO_ENTITY_ID}
        )
        await hass.async_block_till_done()

        assert _current(todo_list, left_open).status == TodoItemStatus.NEEDS_ACTION
        assert _care_events(hass, "watered") == []

    async def test_item_left_open_over_a_reload_is_ticked_off_by_a_live_reading(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        """Dry before a reload, watered meanwhile: the first live reading ticks it off."""
        todo_list = await _setup_todo_list(hass)
        left_open = todo_list.add_existing(
            summary=f"Water {TEST_PLANT_NAME}",
            status=TodoItemStatus.NEEDS_ACTION,
            description=f"{PLANT_ENTITY_ID} · water",
        )
        entry = await _setup_plant(hass, plant_config_data, {})
        await _set_moisture(hass, 10)

        hass.config_entries.async_update_entry(
            entry, options={FLOW_CARE_TODO: TODO_ENTITY_ID}
        )
        await hass.async_block_till_done()
        await _set_moisture(hass, 45)

        assert _current(todo_list, left_open).status == TodoItemStatus.COMPLETED
        assert _care_events(hass, "watered") == ["watered"]

    async def test_fertilize_item_left_open_over_a_reload_is_ticked_off_by_a_live_reading(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        """Low before a reload, fertilized meanwhile: the first live reading ticks it off."""
        todo_list = await _setup_todo_list(hass)
        left_open = todo_list.add_existing(
            summary=f"Fertilize {TEST_PLANT_NAME}",
            status=TodoItemStatus.NEEDS_ACTION,
            description=f"{PLANT_ENTITY_ID} · fertilize",
        )
        entry = await _setup_plant(hass, plant_config_data, {})
        await _set_conductivity(hass, 300)

        hass.config_entries.async_update_entry(
            entry, options={FLOW_CARE_TODO: TODO_ENTITY_ID}
        )
        await hass.async_block_till_done()
        await _set_conductivity(hass, 900)

        assert _current(todo_list, left_open).status == TodoItemStatus.COMPLETED
        assert _care_events(hass, "fertilized") == ["fertilized"]
        assert _care_events(hass, "fertilized") == ["fertilized"]

    async def test_watering_without_an_open_item_is_still_reported(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        todo_list = await _setup_todo_list(hass)
        await _setup_plant(hass, plant_config_data, {FLOW_CARE_TODO: TODO_ENTITY_ID})
        await _set_moisture(hass, 30)

        await _set_moisture(hass, 45)

        assert _own(todo_list) == []
        assert _care_events(hass, "watered") == ["watered"]

    async def test_a_wetter_replacement_sensor_is_not_a_watering(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        todo_list = await _setup_todo_list(hass)
        entry = await _setup_plant(
            hass, plant_config_data, {FLOW_CARE_TODO: TODO_ENTITY_ID}
        )
        plant = entry.runtime_data.plant
        await _set_moisture(hass, 15)

        await _replace_source(
            hass, plant.sensor_moisture.entity_id, "sensor.new_moisture", 45
        )

        assert hass.states.get(plant.sensor_moisture.entity_id).state == "45.0"
        assert [i.status for i in _own(todo_list)] == [TodoItemStatus.NEEDS_ACTION]
        assert _care_events(hass, "watered") == []

    async def test_watering_is_reported_when_the_list_fails(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        todo_list = await _setup_todo_list(hass)
        await _setup_plant(hass, plant_config_data, {FLOW_CARE_TODO: TODO_ENTITY_ID})
        await _set_moisture(hass, 10)

        with patch.object(
            FakeTodoList,
            "async_update_todo_item",
            side_effect=HomeAssistantError("Nextcloud is down"),
        ):
            await _set_moisture(hass, 45)

        assert [i.status for i in _own(todo_list)] == [TodoItemStatus.NEEDS_ACTION]
        assert _care_events(hass, "watered") == ["watered"]

    async def test_ticking_off_by_hand_reports_watering(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        todo_list = await _setup_todo_list(hass)
        await _setup_plant(hass, plant_config_data, {FLOW_CARE_TODO: TODO_ENTITY_ID})
        await _set_moisture(hass, 10)
        item = _own(todo_list)[0]

        await hass.services.async_call(
            "todo",
            "update_item",
            {"entity_id": TODO_ENTITY_ID, "item": item.uid, "status": "completed"},
            blocking=True,
        )
        await hass.async_block_till_done()

        assert _care_events(hass, "watered") == ["watered"]


@pytest.mark.usefixtures("mock_external_sensors", "record_care_events")
class TestWateredRule:
    """Watered = a 10-point rise, or the soil leaving "low"; list or not."""

    async def test_slow_rise_out_of_dry_counts_without_a_list(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        await _setup_plant(hass, plant_config_data, {})
        await _set_moisture(hass, 15)

        await _set_moisture(hass, 23)

        assert _care_events(hass, "watered") == ["watered"]

    async def test_rise_inside_the_hysteresis_band_is_not_watered(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        """Min 20 with the 2-point moisture band: still low at 22, not at 23."""
        await _setup_plant(hass, plant_config_data, {})
        await _set_moisture(hass, 15)

        await _set_moisture(hass, 22)
        assert _care_events(hass, "watered") == []

        await _set_moisture(hass, 23)
        assert _care_events(hass, "watered") == ["watered"]

    async def test_slow_fill_in_moist_soil_counts_once(
        self,
        hass: HomeAssistant,
        plant_config_data: dict[str, Any],
        freezer: FrozenDateTimeFactory,
    ) -> None:
        """Bottom watering lifts 30 to 42, a point every quarter of an hour."""
        await _setup_plant(hass, plant_config_data, {})

        for value in range(30, 43):
            freezer.tick(timedelta(minutes=15))
            await _set_moisture(hass, value)

        assert _care_events(hass, "watered") == ["watered"]

    async def test_small_rise_in_moist_soil_is_not_watered(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        await _setup_plant(hass, plant_config_data, {})
        await _set_moisture(hass, 30)

        await _set_moisture(hass, 38)

        assert _care_events(hass, "watered") == []

    async def test_jump_out_of_dry_counts_once(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        await _setup_plant(hass, plant_config_data, {})
        await _set_moisture(hass, 15)

        await _set_moisture(hass, 45)

        assert _care_events(hass, "watered") == ["watered"]

    async def test_noise_after_lowering_the_minimum_is_not_watered(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        """A minimum of 10 makes 15 "ok"; a one-point flicker after that is not water."""
        entry = await _setup_plant(hass, plant_config_data, {})
        await _set_moisture(hass, 15)
        plant = entry.runtime_data.plant

        await plant.min_moisture.async_set_native_value(10)
        await _set_moisture(hass, 16)

        assert plant.moisture_status != STATE_LOW
        assert _care_events(hass, "watered") == []

    async def test_a_jump_still_inside_the_band_then_a_soak_counts_once(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        """Min 20: 10 → 22 is a jump but still low; 27 leaves low on the same water."""
        await _setup_plant(hass, plant_config_data, {})
        await _set_moisture(hass, 10)

        for value in (22, 22, 27):
            await _set_moisture(hass, value)

        assert _care_events(hass, "watered") == ["watered"]

    async def test_a_new_dry_spell_after_a_watering_counts_again(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        await _setup_plant(hass, plant_config_data, {})
        for value in (10, 22, 22, 27):
            await _set_moisture(hass, value)

        for value in (15, 21, 23):
            await _set_moisture(hass, value)

        assert _care_events(hass, "watered") == ["watered", "watered"]

    async def test_a_new_sensor_starts_its_own_low_spell(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        """Watered while still low, then a new sensor: its slow soak counts."""
        entry = await _setup_plant(hass, plant_config_data, {})
        plant = entry.runtime_data.plant
        await _set_moisture(hass, 10)
        await _set_moisture(hass, 22)
        await _replace_source(
            hass, plant.sensor_moisture.entity_id, "sensor.new_moisture", 15
        )

        for value in (21, 23):
            await set_sensor_state(hass, "sensor.new_moisture", value)
            await update_plant_sensors(hass, TEST_ENTRY_ID)
            await asyncio.sleep(0)
            await hass.async_block_till_done()

        assert _care_events(hass, "watered") == ["watered", "watered"]

    async def test_a_sensor_that_drops_out_starts_a_new_low_spell(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        """Watered while still low, then unavailable: the next soak counts."""
        await _setup_plant(hass, plant_config_data, {})
        await _set_moisture(hass, 10)
        await _set_moisture(hass, 22)
        await set_sensor_state(hass, MOISTURE, "unavailable")
        await update_plant_sensors(hass, TEST_ENTRY_ID)

        for value in (15, 21, 23):
            await _set_moisture(hass, value)

        assert _care_events(hass, "watered") == ["watered", "watered"]

    async def test_a_lowered_minimum_restarts_the_soak(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        """Dry readings 10 and 19 under min 20; min 10 makes 19 "ok" but not watered."""
        entry = await _setup_plant(hass, plant_config_data, {})
        await _set_moisture(hass, 10)
        await _set_moisture(hass, 19)
        plant = entry.runtime_data.plant

        await plant.min_moisture.async_set_native_value(10)
        await _set_moisture(hass, 19)
        assert plant.moisture_status != STATE_LOW
        assert _care_events(hass, "watered") == []

        await _set_moisture(hass, 25)
        assert _care_events(hass, "watered") == ["watered"]

    async def test_slow_soak_counts_once_the_rise_is_clearly_water(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        """Min 20, one point per reading from 19: "ok" at 23, watered at +5, once."""
        await _setup_plant(hass, plant_config_data, {})
        for value in (19, 21, 23):
            await _set_moisture(hass, value)
        assert _care_events(hass, "watered") == []

        await _set_moisture(hass, 24)
        assert _care_events(hass, "watered") == ["watered"]

        await _set_moisture(hass, 25)
        assert _care_events(hass, "watered") == ["watered"]


@pytest.mark.usefixtures("mock_external_sensors", "record_care_events")
class TestEventEntities:
    """Every care type has its own event entity."""

    async def test_one_event_entity_per_care_type(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        await _setup_plant(hass, plant_config_data, {})

        registry = er.async_get(hass)
        for event_type in ("watered", "fertilized", "repotted", "pruned"):
            assert registry.async_get_entity_id(
                "event", DOMAIN, f"{TEST_ENTRY_ID}-{event_type}"
            )
        assert (
            registry.async_get_entity_id("event", DOMAIN, f"{TEST_ENTRY_ID}-care")
            is None
        )

    async def test_watering_reports_only_the_watered_entity(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        await _setup_plant(hass, plant_config_data, {})
        await _set_moisture(hass, 20)

        await _set_moisture(hass, 35)

        assert _care_events(hass, "watered") == ["watered"]
        assert _care_events(hass, "fertilized") == []

    async def test_watering_skips_an_event_entity_disabled_while_running(
        self,
        hass: HomeAssistant,
        plant_config_data: dict[str, Any],
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        await _setup_plant(hass, plant_config_data, {})
        await _set_moisture(hass, 20)
        registry = er.async_get(hass)
        watered = registry.async_get_entity_id(
            "event", DOMAIN, f"{TEST_ENTRY_ID}-watered"
        )
        registry.async_update_entity(watered, disabled_by=er.RegistryEntryDisabler.USER)
        await hass.async_block_till_done()

        await _set_moisture(hass, 35)

        assert _care_events(hass, "watered") == []
        assert "while it is disabled" not in caplog.text


@pytest.mark.usefixtures("mock_external_sensors", "record_care_events")
class TestIntervals:
    """Fertilizing follows the interval, counted from when it was done."""

    async def test_first_item_is_due_one_interval_from_today(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        """A plant that was just set up was most likely just seen to."""
        todo_list = await _setup_todo_list(hass)
        await _setup_plant(
            hass,
            plant_config_data,
            {
                FLOW_CARE_TODO: TODO_ENTITY_ID,
                FLOW_CONDUCTIVITY_TRIGGER: False,
                FLOW_FERTILIZE_INTERVAL: 30,
            },
        )

        items = _own(todo_list)
        assert [(i.summary, i.due) for i in items] == [
            (f"Fertilize {TEST_PLANT_NAME}", dt_util.now().date() + timedelta(days=30))
        ]

    async def test_changed_interval_moves_an_item_never_done(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        """30 to 7 days with nothing done yet: today + 30 becomes today + 7."""
        todo_list = await _setup_todo_list(hass)
        options = {FLOW_CARE_TODO: TODO_ENTITY_ID, FLOW_REPOT_INTERVAL: 30}
        entry = await _setup_plant(hass, plant_config_data, options)
        today = dt_util.now().date()
        assert [i.due for i in _open(todo_list, CARE_REPOT)] == [
            today + timedelta(days=30)
        ]

        hass.config_entries.async_update_entry(
            entry, options={**options, FLOW_REPOT_INTERVAL: 7}
        )
        await hass.async_block_till_done()

        assert [i.due for i in _open(todo_list, CARE_REPOT)] == [
            today + timedelta(days=7)
        ]

    async def test_next_item_counts_from_the_last_time_it_was_done(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        todo_list = await _setup_todo_list(hass)
        done = dt_util.now() - timedelta(days=10)
        todo_list.add_existing(
            summary="Fertilize",
            status=TodoItemStatus.COMPLETED,
            description=f"{PLANT_ENTITY_ID} · fertilize",
            completed=done,
        )

        await _setup_plant(
            hass,
            plant_config_data,
            {
                FLOW_CARE_TODO: TODO_ENTITY_ID,
                FLOW_CONDUCTIVITY_TRIGGER: False,
                FLOW_FERTILIZE_INTERVAL: 30,
            },
        )

        open_items = [
            i for i in _own(todo_list) if i.status == TodoItemStatus.NEEDS_ACTION
        ]
        assert [i.due for i in open_items] == [done.date() + timedelta(days=30)]

    async def test_completion_time_counts_in_local_time(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        """Done at 02:00 UTC is the evening before in New York."""
        await hass.config.async_set_time_zone("America/New_York")
        todo_list = await _setup_todo_list(hass)
        done = datetime.combine(
            dt_util.now().date() - timedelta(days=10), time(2, 0), tzinfo=UTC
        )
        todo_list.add_existing(
            summary="Fertilize",
            status=TodoItemStatus.COMPLETED,
            description=f"{PLANT_ENTITY_ID} · fertilize",
            completed=done,
        )

        await _setup_plant(
            hass,
            plant_config_data,
            {
                FLOW_CARE_TODO: TODO_ENTITY_ID,
                FLOW_CONDUCTIVITY_TRIGGER: False,
                FLOW_FERTILIZE_INTERVAL: 30,
            },
        )

        evening_before = done.date() - timedelta(days=1)
        assert [i.due for i in _open(todo_list, CARE_FERTILIZE)] == [
            evening_before + timedelta(days=30)
        ]

    async def test_changed_interval_moves_the_open_item(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        """30 to 7 days: the open item moves 23 days earlier."""
        todo_list = await _setup_todo_list(hass)
        done = dt_util.now() - timedelta(days=10)
        todo_list.add_existing(
            summary="Repot",
            status=TodoItemStatus.COMPLETED,
            description=f"{PLANT_ENTITY_ID} · repot",
            completed=done,
        )
        options = {FLOW_CARE_TODO: TODO_ENTITY_ID, FLOW_REPOT_INTERVAL: 30}
        entry = await _setup_plant(hass, plant_config_data, options)
        assert [i.due for i in _open(todo_list, CARE_REPOT)] == [
            done.date() + timedelta(days=30)
        ]

        hass.config_entries.async_update_entry(
            entry, options={**options, FLOW_REPOT_INTERVAL: 7}
        )
        await hass.async_block_till_done()

        assert [i.due for i in _open(todo_list, CARE_REPOT)] == [
            done.date() + timedelta(days=7)
        ]

    async def test_completing_plans_the_next_one(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        todo_list = await _setup_todo_list(hass)
        await _setup_plant(
            hass,
            plant_config_data,
            {
                FLOW_CARE_TODO: TODO_ENTITY_ID,
                FLOW_CONDUCTIVITY_TRIGGER: False,
                FLOW_FERTILIZE_INTERVAL: 30,
            },
        )
        first = _own(todo_list)[0]

        await hass.services.async_call(
            "todo",
            "update_item",
            {"entity_id": TODO_ENTITY_ID, "item": first.uid, "status": "completed"},
            blocking=True,
        )
        await hass.async_block_till_done()

        open_items = [
            i for i in _own(todo_list) if i.status == TodoItemStatus.NEEDS_ACTION
        ]
        assert [i.due for i in open_items] == [
            dt_util.now().date() + timedelta(days=30)
        ]
        assert _care_events(hass, "fertilized") == ["fertilized"]

    async def test_list_without_completion_time_counts_from_today(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        todo_list = await _setup_todo_list(hass, records_completed_time=False)
        await _setup_plant(
            hass,
            plant_config_data,
            {
                FLOW_CARE_TODO: TODO_ENTITY_ID,
                FLOW_CONDUCTIVITY_TRIGGER: False,
                FLOW_FERTILIZE_INTERVAL: 30,
            },
        )
        first = _own(todo_list)[0]

        await hass.services.async_call(
            "todo",
            "update_item",
            {"entity_id": TODO_ENTITY_ID, "item": first.uid, "status": "completed"},
            blocking=True,
        )
        await hass.async_block_till_done()

        open_items = [
            i for i in _own(todo_list) if i.status == TodoItemStatus.NEEDS_ACTION
        ]
        assert [i.due for i in open_items] == [
            dt_util.now().date() + timedelta(days=30)
        ]


@pytest.mark.usefixtures("mock_external_sensors", "record_care_events")
class TestFertilizeOnWateringDay:
    """An interval fertilize item close to the next watering moves onto that day."""

    async def _setup(
        self,
        hass: HomeAssistant,
        plant_config_data: dict[str, Any],
        fertilize_interval: int,
        fertilized_days_ago: int,
    ) -> FakeTodoList:
        """Water every 7 days, last watered 6 days ago: the next watering is tomorrow."""
        todo_list = await _setup_todo_list(hass)
        now = dt_util.now()
        todo_list.add_existing(
            summary="Water",
            status=TodoItemStatus.COMPLETED,
            description=f"{PLANT_ENTITY_ID} · water",
            completed=now - timedelta(days=6),
        )
        todo_list.add_existing(
            summary="Fertilize",
            status=TodoItemStatus.COMPLETED,
            description=f"{PLANT_ENTITY_ID} · fertilize",
            completed=now - timedelta(days=fertilized_days_ago),
        )
        await _setup_plant(
            hass,
            plant_config_data,
            {
                FLOW_CARE_TODO: TODO_ENTITY_ID,
                FLOW_MOISTURE_TRIGGER: False,
                FLOW_CONDUCTIVITY_TRIGGER: False,
                FLOW_WATER_INTERVAL: 7,
                FLOW_FERTILIZE_INTERVAL: fertilize_interval,
            },
        )
        return todo_list

    async def test_fertilizing_due_in_two_days_moves_to_tomorrows_watering(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        todo_list = await self._setup(
            hass, plant_config_data, fertilize_interval=30, fertilized_days_ago=28
        )

        tomorrow = dt_util.now().date() + timedelta(days=1)
        assert [i.due for i in _open(todo_list, CARE_WATER)] == [tomorrow]
        assert [i.due for i in _open(todo_list, CARE_FERTILIZE)] == [tomorrow]

    async def test_never_before_half_the_interval(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        """Fertilized today every 4 days: tomorrow is too soon, so it stays."""
        todo_list = await self._setup(
            hass, plant_config_data, fertilize_interval=4, fertilized_days_ago=0
        )

        today = dt_util.now().date()
        assert [i.due for i in _open(todo_list, CARE_FERTILIZE)] == [
            today + timedelta(days=4)
        ]


async def _mark_cared(hass: HomeAssistant, care: str, **data: Any) -> None:
    await hass.services.async_call(
        DOMAIN,
        SERVICE_MARK_CARED,
        {"entity_id": PLANT_ENTITY_ID, "care": care, **data},
        blocking=True,
    )
    await hass.async_block_till_done()


def _care_done(hass: HomeAssistant, event_type: str) -> str | None:
    """The day the plant's care entity for `event_type` says the care was given."""
    entity_id = er.async_get(hass).async_get_entity_id(
        "event", DOMAIN, f"{TEST_ENTRY_ID}-{event_type}"
    )
    return hass.states.get(entity_id).attributes.get("done")


@pytest.mark.usefixtures("mock_external_sensors", "record_care_events")
class TestMarkCared:
    """The plant.mark_cared action records care, also on an earlier day."""

    async def test_backdated_care_ticks_off_the_item_and_plans_from_that_day(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        todo_list = await _setup_todo_list(hass)
        await _setup_plant(
            hass,
            plant_config_data,
            {
                FLOW_CARE_TODO: TODO_ENTITY_ID,
                FLOW_CONDUCTIVITY_TRIGGER: False,
                FLOW_FERTILIZE_INTERVAL: 30,
            },
        )
        first = _open(todo_list, CARE_FERTILIZE)[0]
        three_days_ago = dt_util.now().date() - timedelta(days=3)

        await _mark_cared(hass, CARE_FERTILIZE, date=three_days_ago.isoformat())

        assert _current(todo_list, first).status == TodoItemStatus.COMPLETED
        assert [i.due for i in _open(todo_list, CARE_FERTILIZE)] == [
            three_days_ago + timedelta(days=30)
        ]
        assert _care_events(hass, "fertilized") == ["fertilized"]
        assert _care_done(hass, "fertilized") == three_days_ago.isoformat()

    async def test_a_later_replan_still_counts_from_the_backdated_day(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        """The list says ticked off today; the event says three days ago."""
        todo_list = await _setup_todo_list(hass)
        await _setup_plant(
            hass,
            plant_config_data,
            {FLOW_CARE_TODO: TODO_ENTITY_ID, FLOW_REPOT_INTERVAL: 30},
        )
        three_days_ago = dt_util.now().date() - timedelta(days=3)
        await _mark_cared(hass, CARE_REPOT, date=three_days_ago.isoformat())

        planned = _open(todo_list, CARE_REPOT)[0]
        await hass.services.async_call(
            "todo",
            "remove_item",
            {"entity_id": TODO_ENTITY_ID, "item": planned.uid},
            blocking=True,
        )
        await hass.async_block_till_done()

        assert [i.due for i in _open(todo_list, CARE_REPOT)] == [
            three_days_ago + timedelta(days=30)
        ]

    async def test_without_a_list_it_records_the_event(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        await _setup_plant(hass, plant_config_data, {})

        await _mark_cared(hass, CARE_REPOT)

        assert _care_events(hass, "repotted") == ["repotted"]
        assert _care_done(hass, "repotted") == dt_util.now().date().isoformat()

    async def test_a_future_date_is_refused(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        await _setup_plant(hass, plant_config_data, {})
        tomorrow = dt_util.now().date() + timedelta(days=1)

        with pytest.raises(ServiceValidationError):
            await _mark_cared(hass, CARE_WATER, date=tomorrow.isoformat())

        assert _care_events(hass, "watered") == []

    async def test_an_entity_that_is_not_a_plant_is_refused(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        await _setup_plant(hass, plant_config_data, {})

        with pytest.raises(ServiceValidationError):
            await hass.services.async_call(
                DOMAIN,
                SERVICE_MARK_CARED,
                {"entity_id": "plant.no_such_plant", "care": CARE_WATER},
                blocking=True,
            )


@pytest.mark.usefixtures("mock_external_sensors", "record_care_events")
class TestSharedList:
    """A shared list holds other plants' items and the user's own."""

    async def test_other_items_are_left_alone(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        todo_list = await _setup_todo_list(hass)
        other_plant = todo_list.add_existing(
            summary="Water the fern",
            status=TodoItemStatus.NEEDS_ACTION,
            description="plant.fern · water",
        )
        own_note = todo_list.add_existing(
            summary="Buy soil", status=TodoItemStatus.NEEDS_ACTION
        )
        await _setup_plant(hass, plant_config_data, {FLOW_CARE_TODO: TODO_ENTITY_ID})

        # The fern's watering item must not stop ours from being added
        await _set_moisture(hass, 10)
        await _set_moisture(hass, 45)

        assert _current(todo_list, other_plant).status == TodoItemStatus.NEEDS_ACTION
        assert _current(todo_list, own_note).status == TodoItemStatus.NEEDS_ACTION
        assert [i.status for i in _own(todo_list)] == [TodoItemStatus.COMPLETED]


@pytest.mark.usefixtures("mock_external_sensors")
async def test_missing_list_leaves_the_plant_working(
    hass: HomeAssistant, plant_config_data: dict[str, Any]
) -> None:
    """A to-do list that does not exist leaves care tasks waiting, nothing else."""
    assert await async_setup_component(hass, "todo", {})
    entry = await _setup_plant(
        hass, plant_config_data, {FLOW_CARE_TODO: "todo.does_not_exist"}
    )

    plant = entry.runtime_data.plant
    assert plant.care_tasks.working is False
    assert hass.states.get(PLANT_ENTITY_ID) is not None


@pytest.mark.usefixtures("mock_external_sensors")
async def test_options_step_saves_the_chosen_list(
    hass: HomeAssistant, plant_config_data: dict[str, Any]
) -> None:
    """Choosing an existing list and intervals stores them and starts care tasks."""
    todo_list = await _setup_todo_list(hass)
    entry = await _setup_plant(
        hass, plant_config_data, {FLOW_CONDUCTIVITY_TRIGGER: False}
    )

    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"next_step_id": "care_tasks"}
    )
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {
            FLOW_CARE_TODO: TODO_ENTITY_ID,
            FLOW_FERTILIZE_INTERVAL: 30,
            FLOW_REPOT_INTERVAL: 0,
            FLOW_WATER_LEAD_DAYS: 2,
        },
    )
    await hass.async_block_till_done()

    assert entry.options[FLOW_CARE_TODO] == TODO_ENTITY_ID
    assert entry.options[FLOW_FERTILIZE_INTERVAL] == 30
    assert entry.options[FLOW_WATER_LEAD_DAYS] == 2
    # The reload started care tasks, which planned the first fertilizing
    assert [i.summary for i in _own(todo_list)] == [f"Fertilize {TEST_PLANT_NAME}"]


async def _automation_on(hass: HomeAssistant, trigger: str, event: str) -> list:
    """An automation firing `event` on plant.<trigger> for the test plant."""
    events = async_capture_events(hass, event)
    assert await async_setup_component(
        hass,
        "automation",
        {
            "automation": {
                "trigger": {
                    "trigger": f"plant.{trigger}",
                    "target": {"entity_id": PLANT_ENTITY_ID},
                },
                "action": {"event": event},
            }
        },
    )
    await hass.async_block_till_done()
    return events


@pytest.mark.usefixtures("mock_external_sensors")
class TestCareTriggers:
    """plant.watered / fertilized fire from the care event entity."""

    async def test_watered_fires_without_a_todo_list(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        await _setup_plant(hass, plant_config_data, {})
        watered = await _automation_on(hass, "watered", "was_watered")
        await _set_moisture(hass, 20)

        await _set_moisture(hass, 45)

        assert len(watered) == 1

    async def test_fertilized_fires_when_the_item_is_ticked_off(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        todo_list = await _setup_todo_list(hass)
        await _setup_plant(
            hass,
            plant_config_data,
            {
                FLOW_CARE_TODO: TODO_ENTITY_ID,
                FLOW_CONDUCTIVITY_TRIGGER: False,
                FLOW_FERTILIZE_INTERVAL: 30,
            },
        )
        fertilized = await _automation_on(hass, "fertilized", "was_fertilized")
        watered = await _automation_on(hass, "watered", "was_watered")

        await hass.services.async_call(
            "todo",
            "update_item",
            {
                "entity_id": TODO_ENTITY_ID,
                "item": _own(todo_list)[0].uid,
                "status": "completed",
            },
            blocking=True,
        )
        await hass.async_block_till_done()

        assert len(fertilized) == 1
        assert watered == []


@pytest.mark.usefixtures("mock_external_sensors")
async def test_stopped_care_tasks_drop_queued_work_but_still_clean_up(
    hass: HomeAssistant, plant_config_data: dict[str, Any]
) -> None:
    """Work queued before a stop must not write to the list it left."""
    todo_list = await _setup_todo_list(hass)
    left_open = todo_list.add_existing(
        summary=f"Fertilize {TEST_PLANT_NAME}",
        status=TodoItemStatus.NEEDS_ACTION,
        description=f"{PLANT_ENTITY_ID} · fertilize",
    )
    entry = await _setup_plant(hass, plant_config_data, {})
    plant = entry.runtime_data.plant
    care_tasks = CareTasks(
        hass,
        plant_entity_id=PLANT_ENTITY_ID,
        plant_name=lambda: plant.name,
        todo_entity_id=TODO_ENTITY_ID,
        intervals={},
        modes={
            CARE_WATER: CARE_MODE_SENSOR,
            CARE_FERTILIZE: CARE_MODE_SENSOR,
            CARE_REPOT: CARE_MODE_NONE,
            CARE_PRUNE: CARE_MODE_NONE,
        },
        care_events=plant.care_events,
        moisture_status=lambda: None,
        conductivity_status=lambda: None,
        predicted_watering=lambda: None,
    )
    await care_tasks.async_start()
    care_tasks.async_stop()

    await care_tasks.async_moisture_low()
    await care_tasks.async_fertilized()
    assert [i.summary for i in _own(todo_list)] == [f"Fertilize {TEST_PLANT_NAME}"]
    assert _current(todo_list, left_open).status == TodoItemStatus.NEEDS_ACTION

    await care_tasks.async_remove_open_items()
    assert _own(todo_list) == []


def test_restored_care_event_is_not_a_new_one() -> None:
    """Restoring the last event at startup, or recovering, must not fire."""
    watered = {"event_type": "watered"}
    earlier = State("event.care", "2026-11-18T10:00:00.000+00:00", watered)
    later = State("event.care", "2026-11-19T10:00:00.000+00:00", watered)

    assert is_new_care_event(earlier, later, "watered")
    assert not is_new_care_event(None, later, "watered")
    assert not is_new_care_event(State("event.care", "unavailable"), later, "watered")
    assert not is_new_care_event(later, later, "watered")
    assert not is_new_care_event(earlier, later, "fertilized")
    # The very first event ever goes from unknown to a timestamp
    assert is_new_care_event(State("event.care", "unknown"), later, "watered")


async def _configure_care(
    hass: HomeAssistant, entry: MockConfigEntry, todo_entity_id: str | None
) -> None:
    """Submit the Care tasks options step, the way the UI does."""
    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"next_step_id": "care_tasks"}
    )
    user_input: dict[str, Any] = {FLOW_FERTILIZE_INTERVAL: 0, FLOW_REPOT_INTERVAL: 0}
    if todo_entity_id is not None:
        user_input[FLOW_CARE_TODO] = todo_entity_id
    await hass.config_entries.options.async_configure(result["flow_id"], user_input)
    await hass.async_block_till_done()


@pytest.mark.usefixtures("mock_external_sensors")
class TestSwitchingOff:
    """Switching care tasks off cleans up and is visible on the plant."""

    async def test_open_items_are_removed_history_stays(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        todo_list = await _setup_todo_list(hass)
        done = todo_list.add_existing(
            summary="Water",
            status=TodoItemStatus.COMPLETED,
            description=f"{PLANT_ENTITY_ID} · water",
            completed=dt_util.now() - timedelta(days=3),
        )
        other_plant = todo_list.add_existing(
            summary="Water the fern",
            status=TodoItemStatus.NEEDS_ACTION,
            description="plant.fern · water",
        )
        entry = await _setup_plant(
            hass, plant_config_data, {FLOW_CARE_TODO: TODO_ENTITY_ID}
        )
        await _set_moisture(hass, 10)
        assert len(_own(todo_list)) == 2

        await _configure_care(hass, entry, None)

        assert _own(todo_list) == [done]
        assert other_plant in todo_list.todo_items

    async def test_plant_shows_which_list_it_uses(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        await _setup_todo_list(hass)
        entry = await _setup_plant(hass, plant_config_data, {})
        assert hass.states.get(PLANT_ENTITY_ID).attributes["care_todo_list"] is None

        await _configure_care(hass, entry, TODO_ENTITY_ID)
        assert (
            hass.states.get(PLANT_ENTITY_ID).attributes["care_todo_list"]
            == TODO_ENTITY_ID
        )

        await _configure_care(hass, entry, None)
        assert hass.states.get(PLANT_ENTITY_ID).attributes["care_todo_list"] is None


@pytest.mark.usefixtures("mock_external_sensors")
async def test_items_use_the_plant_name_and_menu_the_entry_title(
    hass: HomeAssistant, plant_config_data: dict[str, Any]
) -> None:
    """Care items use the plant's displayed name; the options flow the entry title."""
    todo_list = await _setup_todo_list(hass)
    entry = await _setup_plant(
        hass, plant_config_data, {FLOW_CARE_TODO: TODO_ENTITY_ID}
    )
    er.async_get(hass).async_update_entity(PLANT_ENTITY_ID, name="Monstéra")
    await hass.async_block_till_done()

    await _set_moisture(hass, 10)
    menu = await hass.config_entries.options.async_init(entry.entry_id)

    # HA 2026.11+ shows "<device> <entity>", older versions the entity name
    shown = hass.states.get(PLANT_ENTITY_ID).name
    assert "Monstéra" in shown
    assert [i.summary for i in _own(todo_list)] == [f"Water {shown}"]
    assert menu["description_placeholders"]["plant_name"] == entry.title


async def _tick_off(hass: HomeAssistant, item: TodoItem) -> None:
    await hass.services.async_call(
        "todo",
        "update_item",
        {"entity_id": TODO_ENTITY_ID, "item": item.uid, "status": "completed"},
        blocking=True,
    )
    await hass.async_block_till_done()


@pytest.mark.usefixtures("mock_external_sensors")
class TestRenamingThePlant:
    """Renaming a plant in Home Assistant carries over to its care items."""

    async def test_new_name_goes_to_open_items_not_history(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        todo_list = await _setup_todo_list(hass)
        await _setup_plant(hass, plant_config_data, {FLOW_CARE_TODO: TODO_ENTITY_ID})
        await _set_moisture(hass, 10)
        await _tick_off(hass, _own(todo_list)[0])
        await _set_moisture(hass, 45)
        await _set_moisture(hass, 10)
        shown_before = hass.states.get(PLANT_ENTITY_ID).name

        er.async_get(hass).async_update_entity(PLANT_ENTITY_ID, name="Monstéra")
        await hass.async_block_till_done()

        shown_after = hass.states.get(PLANT_ENTITY_ID).name
        assert "Monstéra" in shown_after
        by_status = {i.status: i.summary for i in _own(todo_list)}
        assert by_status == {
            TodoItemStatus.COMPLETED: f"Water {shown_before}",
            TodoItemStatus.NEEDS_ACTION: f"Water {shown_after}",
        }

    async def test_logbook_uses_the_new_name(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        await _setup_plant(hass, plant_config_data, {})
        er.async_get(hass).async_update_entity(PLANT_ENTITY_ID, name="Monstéra")
        await hass.async_block_till_done()
        with patch("custom_components.plant.log_entry") as log_entry:
            await _set_moisture(hass, 10)

        names = [call.args[1] for call in log_entry.call_args_list]
        assert names == [hass.states.get(PLANT_ENTITY_ID).name]
        assert "Monstéra" in names[0]

    async def test_new_entity_id_keeps_items_and_history(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        todo_list = await _setup_todo_list(hass)
        fertilized = dt_util.now() - timedelta(days=10)
        todo_list.add_existing(
            summary=f"Fertilize {TEST_PLANT_NAME}",
            status=TodoItemStatus.COMPLETED,
            description=f"{PLANT_ENTITY_ID} · fertilize",
            completed=fertilized,
        )
        await _setup_plant(
            hass,
            plant_config_data,
            {
                FLOW_CARE_TODO: TODO_ENTITY_ID,
                FLOW_CONDUCTIVITY_TRIGGER: False,
                FLOW_FERTILIZE_INTERVAL: 30,
            },
        )
        await _set_moisture(hass, 10)
        before = {(i.summary, i.status, i.due) for i in todo_list.todo_items}

        er.async_get(hass).async_update_entity(
            PLANT_ENTITY_ID, new_entity_id="plant.monstera"
        )
        await hass.async_block_till_done()
        await _set_moisture(hass, 9)

        # Same items, nothing added twice, all pointing at the new entity_id
        assert {(i.summary, i.status, i.due) for i in todo_list.todo_items} == before
        assert sorted(i.description for i in todo_list.todo_items) == [
            "plant.monstera · fertilize",
            "plant.monstera · fertilize",
            "plant.monstera · water",
        ]


def _settings(**intervals: int) -> CareSettings:
    all_intervals = {
        CARE_WATER: 0,
        CARE_FERTILIZE: 0,
        CARE_REPOT: 0,
        CARE_PRUNE: 0,
    }
    all_intervals.update(intervals)
    return CareSettings(todo=TODO_ENTITY_ID, intervals=all_intervals)


@pytest.mark.parametrize(
    "care, interval, sensor, trigger, expected",
    [
        (CARE_WATER, 0, True, True, CARE_MODE_SENSOR),
        (CARE_WATER, 3, True, False, CARE_MODE_INTERVAL),
        (CARE_WATER, 3, False, True, CARE_MODE_INTERVAL),
        (CARE_WATER, 0, False, True, CARE_MODE_NONE),
        (CARE_WATER, 0, True, False, CARE_MODE_NONE),
        (CARE_WATER, 3, True, True, CARE_MODE_SENSOR),
        (CARE_FERTILIZE, 0, True, True, CARE_MODE_SENSOR),
        (CARE_FERTILIZE, 3, True, False, CARE_MODE_INTERVAL),
        (CARE_FERTILIZE, 3, False, True, CARE_MODE_INTERVAL),
        (CARE_FERTILIZE, 0, False, True, CARE_MODE_NONE),
        (CARE_FERTILIZE, 3, True, True, CARE_MODE_SENSOR),
        (CARE_REPOT, 365, True, True, CARE_MODE_INTERVAL),
        (CARE_REPOT, 0, True, True, CARE_MODE_NONE),
        (CARE_PRUNE, 30, True, True, CARE_MODE_INTERVAL),
        (CARE_PRUNE, 0, True, True, CARE_MODE_NONE),
    ],
)
def test_care_modes(
    care: str, interval: int, sensor: bool, trigger: bool, expected: str
) -> None:
    """A checked trigger with its sensor wins; otherwise the interval decides."""
    modes = care_modes(
        _settings(**{care: interval}),
        moisture_sensor=sensor if care == CARE_WATER else False,
        conductivity_sensor=sensor if care == CARE_FERTILIZE else False,
        moisture_trigger=trigger if care == CARE_WATER else False,
        conductivity_trigger=trigger if care == CARE_FERTILIZE else False,
    )
    assert modes[care] == expected


def _open(todo_list: FakeTodoList, care: str) -> list[TodoItem]:
    return [
        i
        for i in _own(todo_list)
        if i.status == TodoItemStatus.NEEDS_ACTION
        and i.description.endswith(f" · {care}")
    ]


async def _submit_plant_properties(
    hass: HomeAssistant, entry: MockConfigEntry, changes: dict[str, Any]
) -> None:
    """Submit the plant properties step with the form's defaults plus `changes`."""
    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"next_step_id": "plant_properties"}
    )
    defaults = {
        str(key): key.default()
        for key in result["data_schema"].schema
        if key.default is not vol.UNDEFINED
    }
    await hass.config_entries.options.async_configure(
        result["flow_id"], {**defaults, **changes}
    )
    await hass.async_block_till_done()


async def _replace_sensor(hass: HomeAssistant, meter_entity: str, sensor: str) -> None:
    await hass.services.async_call(
        DOMAIN,
        "replace_sensor",
        {"meter_entity": meter_entity, "new_sensor": sensor},
        blocking=True,
    )
    await hass.async_block_till_done()


@pytest.mark.usefixtures("record_care_events")
class TestCareModes:
    """The trigger checkboxes and intervals decide how each care is tracked."""

    async def test_water_interval_mode_plans_items(
        self,
        hass: HomeAssistant,
        plant_config_data_no_sensors: dict[str, Any],
    ) -> None:
        todo_list = await _setup_todo_list(hass)
        await _setup_plant(
            hass,
            plant_config_data_no_sensors,
            {FLOW_CARE_TODO: TODO_ENTITY_ID, FLOW_WATER_INTERVAL: 7},
        )

        first = _open(todo_list, CARE_WATER)
        assert [(i.summary, i.due) for i in first] == [
            (f"Water {TEST_PLANT_NAME}", dt_util.now().date() + timedelta(days=7))
        ]

        await _tick_off(hass, first[0])

        assert [i.due for i in _open(todo_list, CARE_WATER)] == [
            dt_util.now().date() + timedelta(days=7)
        ]

    @pytest.mark.usefixtures("mock_external_sensors")
    async def test_water_interval_mode_ignores_dry_soil(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        todo_list = await _setup_todo_list(hass)
        await _setup_plant(
            hass,
            plant_config_data,
            {
                FLOW_CARE_TODO: TODO_ENTITY_ID,
                FLOW_MOISTURE_TRIGGER: False,
                FLOW_WATER_INTERVAL: 7,
            },
        )

        await _set_moisture(hass, 10)

        assert len(_open(todo_list, CARE_WATER)) == 1

    @pytest.mark.usefixtures("mock_external_sensors")
    async def test_water_interval_mode_detected_watering_completes_item(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        todo_list = await _setup_todo_list(hass)
        await _setup_plant(
            hass,
            plant_config_data,
            {
                FLOW_CARE_TODO: TODO_ENTITY_ID,
                FLOW_MOISTURE_TRIGGER: False,
                FLOW_WATER_INTERVAL: 7,
            },
        )
        await _set_moisture(hass, 10)
        interval_item = _open(todo_list, CARE_WATER)[0]

        await _set_moisture(hass, 45)

        assert _current(todo_list, interval_item).status == TodoItemStatus.COMPLETED
        assert _care_events(hass, "watered") == ["watered"]

    @pytest.mark.usefixtures("mock_external_sensors")
    async def test_mode_change_removes_open_items_of_that_type(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        todo_list = await _setup_todo_list(hass)
        entry = await _setup_plant(
            hass,
            plant_config_data,
            {
                FLOW_CARE_TODO: TODO_ENTITY_ID,
                FLOW_CONDUCTIVITY_TRIGGER: False,
                FLOW_FERTILIZE_INTERVAL: 15,
                FLOW_REPOT_INTERVAL: 365,
            },
        )
        fertilize_item = _open(todo_list, CARE_FERTILIZE)[0]
        repot_item = _open(todo_list, CARE_REPOT)[0]

        await _submit_plant_properties(hass, entry, {FLOW_CONDUCTIVITY_TRIGGER: True})

        assert fertilize_item not in todo_list.todo_items
        assert repot_item in todo_list.todo_items

    async def test_adding_a_moisture_sensor_switches_water_to_sensor_mode(
        self,
        hass: HomeAssistant,
        plant_config_data_no_sensors: dict[str, Any],
    ) -> None:
        todo_list = await _setup_todo_list(hass)
        entry = await _setup_plant(
            hass,
            plant_config_data_no_sensors,
            {FLOW_CARE_TODO: TODO_ENTITY_ID, FLOW_WATER_INTERVAL: 7},
        )
        interval_item = _open(todo_list, CARE_WATER)[0]
        plant = entry.runtime_data.plant

        await set_sensor_state(hass, MOISTURE, 45)
        await _replace_sensor(hass, plant.sensor_moisture.entity_id, MOISTURE)

        assert interval_item not in todo_list.todo_items
        assert _open(todo_list, CARE_WATER) == []

        # The moisture entity starts disabled; enabling it reloads the plant later
        er.async_get(hass).async_update_entity(
            plant.sensor_moisture.entity_id, disabled_by=None
        )
        async_fire_time_changed(hass, dt_util.utcnow() + timedelta(minutes=2))
        await hass.async_block_till_done()
        await _set_moisture(hass, 10)

        assert len(_open(todo_list, CARE_WATER)) == 1

    @pytest.mark.usefixtures("mock_external_sensors")
    async def test_removing_the_moisture_sensor_removes_next_watering(
        self,
        hass: HomeAssistant,
        plant_config_data: dict[str, Any],
        hass_ws_client,
    ) -> None:
        entry = await _setup_plant(hass, plant_config_data, {})
        plant = entry.runtime_data.plant
        registry = er.async_get(hass)
        unique_id = f"{entry.entry_id}-next-watering"
        assert registry.async_get_entity_id("sensor", DOMAIN, unique_id)

        await _replace_sensor(hass, plant.sensor_moisture.entity_id, "")

        # The card sees no next watering at once; the entity goes at the next load
        client = await hass_ws_client(hass)
        await client.send_json(
            {"id": 1, "type": "plant/get_info", "entity_id": plant.entity_id}
        )
        response = await client.receive_json()
        assert response["result"]["result"]["care"]["next_watering"] is None

        await hass.config_entries.async_reload(entry.entry_id)
        await hass.async_block_till_done()

        assert registry.async_get_entity_id("sensor", DOMAIN, unique_id) is None

    async def test_get_info_while_care_events_are_not_set_up_is_empty(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        entry = await _setup_plant(hass, plant_config_data, {})
        plant = entry.runtime_data.plant
        plant.plant_complete = True
        plant.care_events = None

        assert plant.websocket_info == {}

    @pytest.mark.usefixtures("mock_external_sensors")
    async def test_options_change_detaches_the_stopped_care_tasks(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        await _setup_todo_list(hass)
        entry = await _setup_plant(
            hass, plant_config_data, {FLOW_CARE_TODO: TODO_ENTITY_ID}
        )
        plant = entry.runtime_data.plant
        assert plant.care_tasks is not None

        with patch.object(hass.config_entries, "async_schedule_reload"):
            hass.config_entries.async_update_entry(
                entry,
                options={FLOW_CARE_TODO: TODO_ENTITY_ID, FLOW_WATER_INTERVAL: 3},
            )
            await hass.async_block_till_done()

        assert plant.care_tasks is None

    @pytest.mark.usefixtures("mock_external_sensors")
    async def test_replace_sensor_step_adding_a_sensor_removes_interval_item(
        self,
        hass: HomeAssistant,
        plant_config_data_no_sensors: dict[str, Any],
    ) -> None:
        todo_list = await _setup_todo_list(hass)
        entry = await _setup_plant(
            hass,
            plant_config_data_no_sensors,
            {FLOW_CARE_TODO: TODO_ENTITY_ID, FLOW_WATER_INTERVAL: 7},
        )
        interval_item = _open(todo_list, CARE_WATER)[0]
        await set_sensor_state(hass, MOISTURE, 45)

        result = await hass.config_entries.options.async_init(entry.entry_id)
        result = await hass.config_entries.options.async_configure(
            result["flow_id"], {"next_step_id": "replace_sensor"}
        )
        defaults = {
            str(key): key.default()
            for key in result["data_schema"].schema
            if key.default is not vol.UNDEFINED
        }
        await hass.config_entries.options.async_configure(
            result["flow_id"], {**defaults, "moisture_sensor": MOISTURE}
        )
        await hass.async_block_till_done()

        assert interval_item not in todo_list.todo_items
        assert _open(todo_list, CARE_WATER) == []

    @pytest.mark.usefixtures("mock_external_sensors")
    async def test_removing_the_moisture_sensor_switches_water_to_interval_mode(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        todo_list = await _setup_todo_list(hass)
        entry = await _setup_plant(
            hass,
            plant_config_data,
            {FLOW_CARE_TODO: TODO_ENTITY_ID, FLOW_WATER_INTERVAL: 7},
        )
        await _set_moisture(hass, 10)
        sensor_item = _open(todo_list, CARE_WATER)[0]
        plant = entry.runtime_data.plant

        await _replace_sensor(hass, plant.sensor_moisture.entity_id, "")

        plant = entry.runtime_data.plant
        assert entry.data[FLOW_PLANT_INFO][FLOW_SENSOR_MOISTURE] is None
        assert plant.care_modes[CARE_WATER] == CARE_MODE_INTERVAL
        assert sensor_item not in todo_list.todo_items
        assert [i.due for i in _open(todo_list, CARE_WATER)] == [
            dt_util.now().date() + timedelta(days=7)
        ]

    @pytest.mark.usefixtures("mock_external_sensors")
    async def test_plant_properties_step_keeps_the_care_options(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        await _setup_todo_list(hass)
        entry = await _setup_plant(
            hass,
            plant_config_data,
            {
                FLOW_CARE_TODO: TODO_ENTITY_ID,
                FLOW_WATER_INTERVAL: 7,
                FLOW_PRUNE_INTERVAL: 30,
            },
        )

        await _submit_plant_properties(hass, entry, {FLOW_MOISTURE_TRIGGER: False})

        assert entry.options[FLOW_MOISTURE_TRIGGER] is False
        assert entry.options[FLOW_CARE_TODO] == TODO_ENTITY_ID
        assert entry.options[FLOW_WATER_INTERVAL] == 7
        assert entry.options[FLOW_PRUNE_INTERVAL] == 30

    @pytest.mark.usefixtures("mock_external_sensors")
    async def test_ticking_off_prune_item_reports_pruned(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        todo_list = await _setup_todo_list(hass)
        await _setup_plant(
            hass,
            plant_config_data,
            {FLOW_CARE_TODO: TODO_ENTITY_ID, FLOW_PRUNE_INTERVAL: 30},
        )
        first = _open(todo_list, CARE_PRUNE)
        assert [i.summary for i in first] == [f"Prune {TEST_PLANT_NAME}"]

        await _tick_off(hass, first[0])

        assert _care_events(hass, "pruned") == ["pruned"]
        assert [i.due for i in _open(todo_list, CARE_PRUNE)] == [
            dt_util.now().date() + timedelta(days=30)
        ]

    @pytest.mark.usefixtures("mock_external_sensors")
    async def test_rename_moves_prune_items(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        todo_list = await _setup_todo_list(hass)
        await _setup_plant(
            hass,
            plant_config_data,
            {FLOW_CARE_TODO: TODO_ENTITY_ID, FLOW_PRUNE_INTERVAL: 30},
        )

        er.async_get(hass).async_update_entity(PLANT_ENTITY_ID, name="Monstéra")
        await hass.async_block_till_done()

        shown = hass.states.get(PLANT_ENTITY_ID).name
        assert [i.summary for i in _open(todo_list, CARE_PRUNE)] == [f"Prune {shown}"]

    @pytest.mark.usefixtures("mock_external_sensors")
    async def test_options_step_saves_water_and_prune_intervals(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        await _setup_todo_list(hass)
        entry = await _setup_plant(hass, plant_config_data, {})

        result = await hass.config_entries.options.async_init(entry.entry_id)
        result = await hass.config_entries.options.async_configure(
            result["flow_id"], {"next_step_id": "care_tasks"}
        )
        await hass.config_entries.options.async_configure(
            result["flow_id"],
            {
                FLOW_CARE_TODO: TODO_ENTITY_ID,
                FLOW_WATER_INTERVAL: 7,
                FLOW_PRUNE_INTERVAL: 730,
            },
        )
        await hass.async_block_till_done()

        assert entry.options[FLOW_WATER_INTERVAL] == 7
        assert entry.options[FLOW_PRUNE_INTERVAL] == 730


@pytest.mark.usefixtures("mock_external_sensors", "record_care_events")
class TestFertilizeSensor:
    """With a conductivity sensor and its trigger on, fertilize items follow it."""

    async def test_conductivity_low_opens_fertilize_item(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        todo_list = await _setup_todo_list(hass)
        await _setup_plant(hass, plant_config_data, {FLOW_CARE_TODO: TODO_ENTITY_ID})

        await _set_conductivity(hass, 300)
        await _set_conductivity(hass, 250)

        items = _own(todo_list)
        assert [(i.summary, i.status, i.due) for i in items] == [
            (
                f"Fertilize {TEST_PLANT_NAME}",
                TodoItemStatus.NEEDS_ACTION,
                dt_util.now().date(),
            )
        ]

    async def test_conductivity_back_above_min_completes_item(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        todo_list = await _setup_todo_list(hass)
        await _setup_plant(hass, plant_config_data, {FLOW_CARE_TODO: TODO_ENTITY_ID})
        await _set_conductivity(hass, 300)

        await _set_conductivity(hass, 900)

        assert [i.status for i in _own(todo_list)] == [TodoItemStatus.COMPLETED]
        assert _care_events(hass, "fertilized") == ["fertilized"]

    async def test_a_higher_replacement_sensor_is_not_a_fertilizing(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        todo_list = await _setup_todo_list(hass)
        entry = await _setup_plant(
            hass, plant_config_data, {FLOW_CARE_TODO: TODO_ENTITY_ID}
        )
        plant = entry.runtime_data.plant
        await _set_conductivity(hass, 300)

        await _replace_source(
            hass,
            plant.sensor_conductivity.entity_id,
            "sensor.new_conductivity",
            900,
        )

        assert [i.status for i in _own(todo_list)] == [TodoItemStatus.NEEDS_ACTION]
        assert _care_events(hass, "fertilized") == []

    async def test_a_jump_still_inside_the_band_then_a_rise_counts_once(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        """Min 500 (band 25): 200 → 510 is a jump but still low; 620 leaves low."""
        await _setup_plant(hass, plant_config_data, {})
        await _set_conductivity(hass, 200)

        for value in (510, 515, 620):
            await _set_conductivity(hass, value)

        assert _care_events(hass, "fertilized") == ["fertilized"]

    async def test_lowering_the_minimum_is_not_a_fertilizing(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        todo_list = await _setup_todo_list(hass)
        entry = await _setup_plant(
            hass, plant_config_data, {FLOW_CARE_TODO: TODO_ENTITY_ID}
        )
        await _set_conductivity(hass, 300)
        plant = entry.runtime_data.plant

        await plant.min_conductivity.async_set_native_value(100)
        await _set_conductivity(hass, 300)

        assert plant.conductivity_status != STATE_LOW
        assert [i.status for i in _own(todo_list)] == [TodoItemStatus.NEEDS_ACTION]
        assert _care_events(hass, "fertilized") == []

    async def test_conductivity_flapping_keeps_one_item(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        todo_list = await _setup_todo_list(hass)
        await _setup_plant(hass, plant_config_data, {FLOW_CARE_TODO: TODO_ENTITY_ID})

        for value in (300, 900, 300, 900):
            await _set_conductivity(hass, value)
            open_items = [
                i for i in _own(todo_list) if i.status == TodoItemStatus.NEEDS_ACTION
            ]
            assert len(open_items) <= 1

        assert _care_events(hass, "fertilized") == ["fertilized", "fertilized"]

    async def test_trigger_off_low_conductivity_adds_no_item(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        todo_list = await _setup_todo_list(hass)
        await _setup_plant(
            hass,
            plant_config_data,
            {
                FLOW_CARE_TODO: TODO_ENTITY_ID,
                FLOW_CONDUCTIVITY_TRIGGER: False,
                FLOW_FERTILIZE_INTERVAL: 15,
            },
        )

        await _set_conductivity(hass, 300)

        assert [i.summary for i in _own(todo_list)] == [f"Fertilize {TEST_PLANT_NAME}"]

    async def test_trigger_off_recovered_conductivity_completes_interval_item(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        todo_list = await _setup_todo_list(hass)
        await _setup_plant(
            hass,
            plant_config_data,
            {
                FLOW_CARE_TODO: TODO_ENTITY_ID,
                FLOW_CONDUCTIVITY_TRIGGER: False,
                FLOW_FERTILIZE_INTERVAL: 15,
            },
        )
        await _set_conductivity(hass, 300)
        interval_item = _open(todo_list, CARE_FERTILIZE)[0]

        await _set_conductivity(hass, 900)

        assert _current(todo_list, interval_item).status == TodoItemStatus.COMPLETED
        assert _care_events(hass, "fertilized") == ["fertilized"]
        next_item = _open(todo_list, CARE_FERTILIZE)[0]
        assert next_item.due == dt_util.now().date() + timedelta(days=15)

    async def test_conductivity_jump_completes_interval_item(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        todo_list = await _setup_todo_list(hass)
        await _setup_plant(
            hass,
            plant_config_data,
            {
                FLOW_CARE_TODO: TODO_ENTITY_ID,
                FLOW_CONDUCTIVITY_TRIGGER: False,
                FLOW_FERTILIZE_INTERVAL: 15,
            },
        )
        await _set_conductivity(hass, 900)
        interval_item = _open(todo_list, CARE_FERTILIZE)[0]

        await _set_conductivity(hass, 1100)

        assert _current(todo_list, interval_item).status == TodoItemStatus.COMPLETED
        assert _care_events(hass, "fertilized") == ["fertilized"]

    async def test_small_conductivity_rise_is_not_fertilized(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        todo_list = await _setup_todo_list(hass)
        await _setup_plant(
            hass,
            plant_config_data,
            {
                FLOW_CARE_TODO: TODO_ENTITY_ID,
                FLOW_CONDUCTIVITY_TRIGGER: False,
                FLOW_FERTILIZE_INTERVAL: 15,
            },
        )
        await _set_conductivity(hass, 900)

        await _set_conductivity(hass, 1099)

        assert [i.status for i in _own(todo_list)] == [TodoItemStatus.NEEDS_ACTION]
        assert _care_events(hass, "fertilized") == []

    async def test_a_conductivity_rise_spread_over_readings_is_not_fertilized(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        """A pot warming up raises the reading of a sensor without compensation."""
        await _setup_plant(hass, plant_config_data, {})

        for value in (900, 1050, 1200):
            await _set_conductivity(hass, value)

        assert _care_events(hass, "fertilized") == []

    async def test_conductivity_jump_records_fertilized_without_a_list(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        await _setup_plant(hass, plant_config_data, {})
        await _set_conductivity(hass, 900)

        await _set_conductivity(hass, 1200)

        assert _care_events(hass, "fertilized") == ["fertilized"]

    async def test_recovered_conductivity_records_fertilized_without_a_list(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        await _setup_plant(hass, plant_config_data, {})
        await _set_conductivity(hass, 300)

        await _set_conductivity(hass, 900)

        assert _care_events(hass, "fertilized") == ["fertilized"]

    async def test_a_meter_in_millisiemens_scales_the_fertilized_jump(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        """200 µS/cm is 0.2 mS/cm: +0.1 is not fertilizing, +0.3 is."""
        await _setup_plant(hass, plant_config_data, {})
        await _set_conductivity_in(hass, 0.9, "mS/cm")

        await _set_conductivity_in(hass, 1.0, "mS/cm")
        assert _care_events(hass, "fertilized") == []

        await _set_conductivity_in(hass, 1.3, "mS/cm")
        assert _care_events(hass, "fertilized") == ["fertilized"]

    @pytest.mark.parametrize(
        ("unit", "scale"), [("µS/cm", 1.0), ("mS/cm", 0.001), ("S/cm", 0.000001)]
    )
    async def test_a_slow_rise_out_of_low_counts_in_any_unit(
        self,
        hass: HomeAssistant,
        plant_config_data: dict[str, Any],
        unit: str,
        scale: float,
    ) -> None:
        """Min 500 µS/cm: 490 is low, 550 is ok but only +60, 600 is +110."""
        entry = await _setup_plant(hass, plant_config_data, {})
        plant = entry.runtime_data.plant
        await _set_conductivity_in(hass, 490 * scale, unit)
        assert plant.conductivity_status == STATE_LOW

        await _set_conductivity_in(hass, 550 * scale, unit)
        assert plant.conductivity_status == "ok"
        assert _care_events(hass, "fertilized") == []

        await _set_conductivity_in(hass, 600 * scale, unit)
        assert _care_events(hass, "fertilized") == ["fertilized"]

    async def test_a_meter_in_millisiemens_is_judged_against_the_limits(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        """1.2 mS/cm is 1200 µS/cm: well inside 500-3000."""
        entry = await _setup_plant(hass, plant_config_data, {})
        plant = entry.runtime_data.plant

        await _set_conductivity_in(hass, 1.2, "mS/cm")

        assert plant.conductivity_status == "ok"

    async def test_a_unit_change_with_the_same_reading_is_not_a_fertilizing(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        await _setup_plant(hass, plant_config_data, {})
        await _set_conductivity_in(hass, 0.0009, "S/cm")

        await _set_conductivity_in(hass, 0.9, "mS/cm")
        await _set_conductivity_in(hass, 900, "µS/cm")

        assert _care_events(hass, "fertilized") == []

    async def test_a_restored_low_status_does_not_bypass_the_unit_check(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        entry = await _setup_plant(hass, plant_config_data, {})
        await _set_conductivity(hass, 300)
        plant = entry.runtime_data.plant
        _as_right_after_a_restart(plant)

        await _set_conductivity_in(hass, 900, "ppm")

        assert _care_events(hass, "fertilized") == []

    async def test_a_replacement_without_a_unit_reads_in_microsiemens(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        """900 from a unitless sensor is 900 µS/cm, not 900 in the old sensor's mS/cm."""
        entry = await _setup_plant(hass, plant_config_data, {})
        plant = entry.runtime_data.plant
        await _set_conductivity_in(hass, 1.2, "mS/cm")

        await _replace_source(
            hass, plant.sensor_conductivity.entity_id, "sensor.new_conductivity", 900
        )

        meter = hass.states.get(plant.sensor_conductivity.entity_id)
        assert (
            meter.attributes["unit_of_measurement"]
            == UnitOfConductivity.MICROSIEMENS_PER_CM
        )
        assert plant.conductivity_status == "ok"

    async def test_correcting_a_wrong_unit_is_not_a_fertilizing(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        """An unchanged 0.9 first labelled ppm, then mS/cm: no reading rose."""
        await _setup_plant(hass, plant_config_data, {})
        await _set_conductivity_in(hass, 0.9, "ppm")

        await _set_conductivity_in(hass, 0.9, "mS/cm")

        assert _care_events(hass, "fertilized") == []

    async def test_a_unit_that_is_not_a_conductivity_is_not_judged(
        self,
        hass: HomeAssistant,
        plant_config_data: dict[str, Any],
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        entry = await _setup_plant(hass, plant_config_data, {})
        plant = entry.runtime_data.plant

        await _set_conductivity_in(hass, 300, "ppm")
        await _set_conductivity_in(hass, 900, "ppm")

        assert plant.conductivity_status is None
        assert _care_events(hass, "fertilized") == []
        errors = [
            r
            for r in caplog.records
            if r.levelname == "ERROR" and r.name == "custom_components.plant"
        ]
        assert [r.getMessage() for r in errors] == [
            f"{plant.sensor_conductivity.entity_id} reads conductivity from "
            f"{CONDUCTIVITY} in 'ppm', which is not a conductivity unit; "
            "conductivity is not judged until the sensor is replaced"
        ]


@pytest.mark.usefixtures("mock_external_sensors")
async def test_next_watering_entity_with_moisture_sensor(
    hass: HomeAssistant, plant_config_data: dict[str, Any]
) -> None:
    await _setup_plant(hass, plant_config_data, {})

    assert er.async_get(hass).async_get_entity_id(
        "sensor", DOMAIN, f"{TEST_ENTRY_ID}-next-watering"
    )


NEXT_WATERING_ID = "sensor.test_plant_next_watering"
WATERED_EVENT_ID = "event.test_plant_watered"


def _next_watering_entity(hass: HomeAssistant):
    for platform in async_get_platforms(hass, DOMAIN):
        if NEXT_WATERING_ID in platform.entities:
            return platform.entities[NEXT_WATERING_ID]
    raise AssertionError("next watering entity not found")


PREDICTED = Prediction(
    dry_time=dt_util.utcnow() + timedelta(days=2),
    since=dt_util.utcnow() - timedelta(days=2),
    readings=49,
    fit_error=0.3,
    margin_hours=2.0,
    confident=True,
)


@pytest.mark.usefixtures("mock_external_sensors")
async def test_detected_watering_clears_next_watering_without_a_history_fetch(
    hass: HomeAssistant, plant_config_data: dict[str, Any]
) -> None:
    with patch(
        "custom_components.plant.sensor.PlantNextWatering._async_predict",
        new=AsyncMock(return_value=PREDICTED),
    ) as predict:
        await _setup_plant(hass, plant_config_data, {})
        await _set_moisture(hass, 40)
        assert hass.states.get(NEXT_WATERING_ID).state != STATE_UNKNOWN
        calls = predict.await_count

        await _set_moisture(hass, 60)

        assert hass.states.get(NEXT_WATERING_ID).state == STATE_UNKNOWN
        assert predict.await_count == calls


@pytest.mark.usefixtures("mock_external_sensors")
async def test_a_replaced_moisture_sensor_keeps_the_prediction(
    hass: HomeAssistant, plant_config_data: dict[str, Any]
) -> None:
    with patch(
        "custom_components.plant.sensor.PlantNextWatering._async_predict",
        new=AsyncMock(return_value=PREDICTED),
    ):
        entry = await _setup_plant(hass, plant_config_data, {})
        await _set_moisture(hass, 40)
        plant = entry.runtime_data.plant

        await _replace_source(
            hass, plant.sensor_moisture.entity_id, "sensor.new_moisture", 55
        )

    assert hass.states.get(NEXT_WATERING_ID).state != STATE_UNKNOWN


@pytest.mark.usefixtures("mock_external_sensors")
async def test_history_before_a_detected_soak_is_left_out(
    hass: HomeAssistant, plant_config_data: dict[str, Any]
) -> None:
    """A slow soak leaves no 10-point jump in the history to split it at."""
    await _setup_plant(hass, plant_config_data, {})
    await _set_moisture(hass, 15)
    before = dt_util.utcnow()
    await _set_moisture(hass, 23)
    hass.config.components.add("recorder")
    recorder = AsyncMock()
    recorder.async_add_executor_job.return_value = []

    with patch("custom_components.plant.sensor.get_instance", return_value=recorder):
        await _next_watering_entity(hass)._async_predict()

    history_start = recorder.async_add_executor_job.await_args.args[3]
    assert history_start >= before


@pytest.mark.usefixtures("mock_external_sensors")
async def test_history_before_the_watering_restored_at_start_is_left_out(
    hass: HomeAssistant, plant_config_data: dict[str, Any]
) -> None:
    """After a restart the last watering comes from the restored event entity."""
    watered = (dt_util.utcnow() - timedelta(hours=30)).replace(microsecond=0)
    mock_restore_cache_with_extra_data(
        hass,
        [
            (
                State(WATERED_EVENT_ID, watered.isoformat()),
                {"last_event_type": "watered", "last_event_attributes": None},
            )
        ],
    )
    await _setup_plant(hass, plant_config_data, {})
    hass.config.components.add("recorder")
    recorder = AsyncMock()
    recorder.async_add_executor_job.return_value = []

    with patch("custom_components.plant.sensor.get_instance", return_value=recorder):
        await _next_watering_entity(hass)._async_predict()

    history_start = recorder.async_add_executor_job.await_args.args[3]
    assert history_start == watered


@pytest.mark.usefixtures("mock_external_sensors")
async def test_a_slow_soak_out_of_dry_clears_next_watering(
    hass: HomeAssistant, plant_config_data: dict[str, Any]
) -> None:
    with patch(
        "custom_components.plant.sensor.PlantNextWatering._async_predict",
        new=AsyncMock(return_value=PREDICTED),
    ):
        await _setup_plant(hass, plant_config_data, {})
        await _set_moisture(hass, 15)
        assert hass.states.get(NEXT_WATERING_ID).state != STATE_UNKNOWN

        await _set_moisture(hass, 23)

    assert hass.states.get(NEXT_WATERING_ID).state == STATE_UNKNOWN


@pytest.mark.usefixtures("mock_external_sensors")
async def test_compute_in_flight_during_a_watering_does_not_overwrite_it(
    hass: HomeAssistant, plant_config_data: dict[str, Any]
) -> None:
    watering_during_compute = False

    async def predict_while_watered(self):
        if watering_during_compute:
            await _set_moisture(hass, 30)
            await _set_moisture(hass, 60)
        return PREDICTED

    with patch(
        "custom_components.plant.sensor.PlantNextWatering._async_predict",
        new=predict_while_watered,
    ):
        await _setup_plant(hass, plant_config_data, {})
        sensor = _next_watering_entity(hass)
        watering_during_compute = True

        await sensor._async_recompute()

        assert hass.states.get(NEXT_WATERING_ID).state == STATE_UNKNOWN


@pytest.mark.usefixtures("mock_external_sensors")
async def test_next_watering_reads_the_source_history(
    hass: HomeAssistant, plant_config_data: dict[str, Any]
) -> None:
    """The plant meter's history would mix in a sensor it no longer reads."""
    await _setup_plant(hass, plant_config_data, {})
    await _set_moisture(hass, 40)
    hass.config.components.add("recorder")
    recorder = AsyncMock()
    recorder.async_add_executor_job.return_value = []

    with patch("custom_components.plant.sensor.get_instance", return_value=recorder):
        await _next_watering_entity(hass)._async_predict()

    history_entity_id = recorder.async_add_executor_job.await_args.args[2]
    assert history_entity_id == MOISTURE


def test_moisture_history_starts_at_the_first_real_reading(
    hass: HomeAssistant,
) -> None:
    """A reading from before the cut-off is not reported as one taken at it."""
    cutoff = dt_util.utcnow()
    real = cutoff + timedelta(hours=2)

    def recorder(_hass, start, end, entity_id, **kwargs):
        # Like the recorder: by default the state at `start` comes first
        states = []
        if kwargs.get("include_start_time_state", True):
            states.append(State(entity_id, "20", last_updated=start))
        states.append(State(entity_id, "45", last_updated=real))
        return {entity_id: states}

    with patch(
        "custom_components.plant.sensor.state_changes_during_period", new=recorder
    ):
        readings = _moisture_history(hass, MOISTURE, cutoff, real)

    assert readings == [(real, 45.0)]


def test_moisture_history_skips_readings_that_are_not_numbers(
    hass: HomeAssistant,
) -> None:
    start = dt_util.utcnow()
    first = start + timedelta(hours=1)
    last = start + timedelta(hours=5)
    states = [
        State(MOISTURE, "40", last_updated=first),
        State(MOISTURE, "unknown", last_updated=start + timedelta(hours=2)),
        State(MOISTURE, "", last_updated=start + timedelta(hours=3)),
        State(MOISTURE, "nan", last_updated=start + timedelta(hours=4)),
        State(MOISTURE, "38.5", last_updated=last),
        State(MOISTURE, "unavailable", last_updated=start + timedelta(hours=6)),
    ]
    with patch(
        "custom_components.plant.sensor.state_changes_during_period",
        return_value={MOISTURE: states},
    ):
        readings = _moisture_history(hass, MOISTURE, start, last)

    assert readings == [(first, 40.0), (last, 38.5)]


def _forecast(
    hours_ahead: float, margin_hours: float = 2.0, confident: bool = True
) -> Prediction:
    return Prediction(
        dry_time=dt_util.utcnow() + timedelta(hours=hours_ahead),
        since=dt_util.utcnow() - timedelta(days=2),
        readings=40,
        fit_error=0.4,
        margin_hours=margin_hours,
        confident=confident,
    )


async def _recompute_with(hass: HomeAssistant, forecast: Prediction | None) -> None:
    with patch(
        "custom_components.plant.sensor.PlantNextWatering._async_predict",
        new=AsyncMock(return_value=forecast),
    ):
        await _next_watering_entity(hass)._async_recompute()
    await hass.async_block_till_done()


@pytest.mark.usefixtures("mock_external_sensors", "record_care_events")
class TestLeadDays:
    """A confident forecast within the lead days puts the watering on the list early."""

    async def test_a_forecast_within_a_day_opens_the_item_for_that_day(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        todo_list = await _setup_todo_list(hass)
        await _setup_plant(hass, plant_config_data, {FLOW_CARE_TODO: TODO_ENTITY_ID})
        forecast = _forecast(hours_ahead=12)

        await _recompute_with(hass, forecast)

        items = _own(todo_list)
        assert [(i.summary, i.status, i.due) for i in items] == [
            (
                f"Water {TEST_PLANT_NAME}",
                TodoItemStatus.NEEDS_ACTION,
                dt_util.as_local(forecast.dry_time).date(),
            )
        ]
        assert _care_events(hass, "watered") == []

    async def test_a_forecast_beyond_the_lead_days_opens_nothing(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        todo_list = await _setup_todo_list(hass)
        await _setup_plant(hass, plant_config_data, {FLOW_CARE_TODO: TODO_ENTITY_ID})

        await _recompute_with(hass, _forecast(hours_ahead=3 * 24))

        assert _own(todo_list) == []

    async def test_more_lead_days_reach_further_ahead(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        todo_list = await _setup_todo_list(hass)
        await _setup_plant(
            hass,
            plant_config_data,
            {FLOW_CARE_TODO: TODO_ENTITY_ID, FLOW_WATER_LEAD_DAYS: 3},
        )

        await _recompute_with(hass, _forecast(hours_ahead=60))

        assert [i.summary for i in _own(todo_list)] == [f"Water {TEST_PLANT_NAME}"]

    async def test_an_unconfident_forecast_opens_nothing(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        todo_list = await _setup_todo_list(hass)
        await _setup_plant(hass, plant_config_data, {FLOW_CARE_TODO: TODO_ENTITY_ID})

        await _recompute_with(
            hass, _forecast(hours_ahead=12, margin_hours=30.0, confident=False)
        )

        assert _own(todo_list) == []
        assert hass.states.get(NEXT_WATERING_ID).state != STATE_UNKNOWN

    async def test_zero_lead_days_switches_it_off(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        todo_list = await _setup_todo_list(hass)
        await _setup_plant(
            hass,
            plant_config_data,
            {FLOW_CARE_TODO: TODO_ENTITY_ID, FLOW_WATER_LEAD_DAYS: 0},
        )

        await _recompute_with(hass, _forecast(hours_ahead=12))

        assert _own(todo_list) == []

    async def test_the_due_date_never_moves_once_the_item_is_open(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        todo_list = await _setup_todo_list(hass)
        await _setup_plant(
            hass,
            plant_config_data,
            {FLOW_CARE_TODO: TODO_ENTITY_ID, FLOW_WATER_LEAD_DAYS: 3},
        )
        first = _forecast(hours_ahead=60)
        await _recompute_with(hass, first)
        due = dt_util.as_local(first.dry_time).date()

        await _recompute_with(hass, _forecast(hours_ahead=6))
        assert [i.due for i in _own(todo_list)] == [due]

        await _set_moisture(hass, 10)
        assert [i.due for i in _own(todo_list)] == [due]

    async def test_a_forecast_item_survives_a_restart_in_moist_soil(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        """The soil reads fine before the list is up; that is not a watering."""
        todo_list = await _setup_todo_list(hass)
        forecast_item = todo_list.add_existing(
            summary=f"Water {TEST_PLANT_NAME}",
            status=TodoItemStatus.NEEDS_ACTION,
            due=dt_util.now().date() + timedelta(days=1),
            description=f"{PLANT_ENTITY_ID} · water",
        )
        entry = await _setup_plant(hass, plant_config_data, {})
        await _set_moisture(hass, 45)
        plant = entry.runtime_data.plant

        await _start_care_tasks_late(hass, plant, {CARE_WATER})

        assert _current(todo_list, forecast_item).status == TodoItemStatus.NEEDS_ACTION
        assert _care_events(hass, "watered") == []

    async def test_an_item_ticked_off_by_hand_is_not_opened_again(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        todo_list = await _setup_todo_list(hass)
        await _setup_plant(hass, plant_config_data, {FLOW_CARE_TODO: TODO_ENTITY_ID})
        forecast = _forecast(hours_ahead=12)
        await _recompute_with(hass, forecast)
        await _tick_off(hass, _own(todo_list)[0])

        await _recompute_with(hass, forecast)

        assert [i.status for i in _own(todo_list)] == [TodoItemStatus.COMPLETED]

    async def test_a_list_without_completion_times_does_not_reopen_either(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        """The watered event stands in for the missing completion time."""
        todo_list = await _setup_todo_list(hass, records_completed_time=False)
        await _setup_plant(hass, plant_config_data, {FLOW_CARE_TODO: TODO_ENTITY_ID})
        forecast = _forecast(hours_ahead=12)
        await _recompute_with(hass, forecast)
        await _tick_off(hass, _own(todo_list)[0])

        await _recompute_with(hass, forecast)

        assert [i.status for i in _own(todo_list)] == [TodoItemStatus.COMPLETED]

    async def test_a_watering_earlier_the_same_day_does_not_block_the_next_cycle(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        """Watered at 08:00, forecast from readings since 09:00: a new dry-down."""
        todo_list = await _setup_todo_list(hass)
        await _setup_plant(hass, plant_config_data, {FLOW_CARE_TODO: TODO_ENTITY_ID})
        await _recompute_with(hass, _forecast(hours_ahead=12))
        await _tick_off(hass, _own(todo_list)[0])
        watered = dt_util.utcnow()
        next_cycle = Prediction(
            dry_time=watered + timedelta(hours=12),
            since=watered + timedelta(hours=1),
            readings=12,
            fit_error=0.2,
            margin_hours=1.0,
            confident=True,
        )

        await _recompute_with(hass, next_cycle)

        assert [i.status for i in _own(todo_list)] == [
            TodoItemStatus.COMPLETED,
            TodoItemStatus.NEEDS_ACTION,
        ]

    async def test_a_forecast_from_before_the_list_was_up_is_offered_when_it_is(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        todo_list = await _setup_todo_list(hass)
        entry = await _setup_plant(
            hass, plant_config_data, {FLOW_CARE_TODO: TODO_ENTITY_ID}
        )
        plant = entry.runtime_data.plant
        plant.care_tasks.async_stop()
        plant.care_tasks = None
        await _recompute_with(hass, _forecast(hours_ahead=12))
        assert _own(todo_list) == []

        await _async_start_care_tasks(hass, entry, plant)
        await hass.async_block_till_done()

        assert [i.summary for i in _own(todo_list)] == [f"Water {TEST_PLANT_NAME}"]

    async def test_interval_mode_ignores_the_forecast(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        todo_list = await _setup_todo_list(hass)
        await _setup_plant(
            hass,
            plant_config_data,
            {
                FLOW_CARE_TODO: TODO_ENTITY_ID,
                FLOW_MOISTURE_TRIGGER: False,
                FLOW_WATER_INTERVAL: 7,
            },
        )
        interval_item = _open(todo_list, CARE_WATER)[0]

        await _recompute_with(hass, _forecast(hours_ahead=12))

        assert [i.uid for i in _open(todo_list, CARE_WATER)] == [interval_item.uid]

    async def test_next_watering_shows_how_well_the_line_fitted(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        await _setup_plant(hass, plant_config_data, {})

        await _recompute_with(hass, _forecast(hours_ahead=12, margin_hours=4.26))

        attributes = hass.states.get(NEXT_WATERING_ID).attributes
        assert attributes["readings"] == 40
        assert attributes["fit_error"] == 0.4
        assert attributes["margin_hours"] == 4.3
        assert attributes["confident"] is True

        await _recompute_with(hass, None)

        assert hass.states.get(NEXT_WATERING_ID).state == STATE_UNKNOWN
        assert "margin_hours" not in hass.states.get(NEXT_WATERING_ID).attributes


@pytest.mark.usefixtures("mock_external_sensors", "record_care_events")
class TestConductivityInDrySoil:
    """Conductivity is only judged while the soil is moist (min 20 + 10 here)."""

    async def test_a_low_reading_in_drying_soil_keeps_the_last_status(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        todo_list = await _setup_todo_list(hass)
        entry = await _setup_plant(
            hass, plant_config_data, {FLOW_CARE_TODO: TODO_ENTITY_ID}
        )
        plant = entry.runtime_data.plant
        await _set_moisture(hass, 45)
        await _set_conductivity(hass, 900)

        await _set_moisture(hass, 25)
        await _set_conductivity(hass, 300)

        assert plant.conductivity_status == "ok"
        assert _own(todo_list) == []

    async def test_watering_does_not_judge_the_sample_taken_in_dry_soil(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        """300 was read at 25 % moisture; it is only judged once read again at 45."""
        todo_list = await _setup_todo_list(hass)
        entry = await _setup_plant(
            hass, plant_config_data, {FLOW_CARE_TODO: TODO_ENTITY_ID}
        )
        plant = entry.runtime_data.plant
        await _set_moisture(hass, 45)
        await _set_conductivity(hass, 900)
        await _set_moisture(hass, 25)
        await _set_conductivity(hass, 300)

        await _set_moisture(hass, 45)
        assert plant.conductivity_status == "ok"
        assert _own(todo_list) == []

        await _set_conductivity(hass, 310)
        assert plant.conductivity_status == STATE_LOW

    async def test_a_low_status_stays_until_moist_soil_says_otherwise(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        todo_list = await _setup_todo_list(hass)
        entry = await _setup_plant(
            hass, plant_config_data, {FLOW_CARE_TODO: TODO_ENTITY_ID}
        )
        plant = entry.runtime_data.plant
        await _set_moisture(hass, 45)
        await _set_conductivity(hass, 300)
        assert plant.conductivity_status == STATE_LOW

        await _set_moisture(hass, 25)
        await _set_conductivity(hass, 450)
        assert plant.conductivity_status == STATE_LOW
        assert [i.status for i in _own(todo_list)] == [TodoItemStatus.NEEDS_ACTION]
        assert _care_events(hass, "fertilized") == []

        await _set_moisture(hass, 45)
        await _set_conductivity(hass, 450)
        assert plant.conductivity_status == STATE_LOW

        await _set_conductivity(hass, 700)
        assert plant.conductivity_status == "ok"
        assert [i.status for i in _own(todo_list)] == [TodoItemStatus.COMPLETED]
        assert _care_events(hass, "fertilized") == ["fertilized"]

    async def test_without_a_moisture_sensor_every_reading_is_judged(
        self, hass: HomeAssistant
    ) -> None:
        todo_list = await _setup_todo_list(hass)
        entry = await _setup_plant(
            hass,
            create_plant_config_data(moisture_sensor=None),
            {FLOW_CARE_TODO: TODO_ENTITY_ID},
        )
        plant = entry.runtime_data.plant

        await _set_conductivity(hass, 300)

        assert plant.conductivity_status == STATE_LOW
        assert [i.summary for i in _own(todo_list)] == [f"Fertilize {TEST_PLANT_NAME}"]


@pytest.mark.usefixtures("mock_external_sensors")
async def test_no_next_watering_entity_without_moisture_sensor(
    hass: HomeAssistant, plant_config_data_no_sensors: dict[str, Any]
) -> None:
    await _setup_plant(hass, plant_config_data_no_sensors, {})

    assert (
        er.async_get(hass).async_get_entity_id(
            "sensor", DOMAIN, f"{TEST_ENTRY_ID}-next-watering"
        )
        is None
    )


class TestWebsocketCareBlock:
    """The care block is what the plant-care card reads."""

    async def _get_care(self, hass: HomeAssistant, hass_ws_client, plant) -> dict:
        plant.plant_complete = True
        client = await hass_ws_client(hass)
        await client.send_json(
            {"id": 1, "type": "plant/get_info", "entity_id": plant.entity_id}
        )
        response = await client.receive_json()
        assert response["success"] is True
        return response["result"]["result"]["care"]

    async def test_get_info_care_block(
        self,
        hass: HomeAssistant,
        plant_config_data: dict,
        hass_ws_client,
    ) -> None:
        """Modes, intervals, entity ids and separator come from the plant."""
        todo_list = await _setup_todo_list(hass)
        entry = await _setup_plant(
            hass,
            plant_config_data,
            {
                FLOW_CARE_TODO: TODO_ENTITY_ID,
                FLOW_FERTILIZE_INTERVAL: 15,
                FLOW_CONDUCTIVITY_TRIGGER: False,
            },
        )
        plant = entry.runtime_data.plant
        registry = er.async_get(hass)

        care = await self._get_care(hass, hass_ws_client, plant)

        events = {}
        for care_type, event_type in CARE_EVENT_TYPES.items():
            events[care_type] = registry.async_get_entity_id(
                "event", DOMAIN, f"{entry.entry_id}-{event_type}"
            )
        assert all(events.values())
        fertilize = _open(todo_list, CARE_FERTILIZE)[0]
        assert care == {
            "todo_list": TODO_ENTITY_ID,
            "todo_list_configured": TODO_ENTITY_ID,
            "modes": {
                "water": "sensor",
                "fertilize": "interval",
                "repot": "none",
                "prune": "none",
            },
            "intervals": {"water": 0, "fertilize": 15, "repot": 0, "prune": 0},
            "events": events,
            "next_watering": registry.async_get_entity_id(
                "sensor", DOMAIN, f"{entry.entry_id}-next-watering"
            ),
            "marker_separator": " · ",
            "last_done": {
                "water": None,
                "fertilize": None,
                "repot": None,
                "prune": None,
            },
            "open_items": {
                "water": [],
                "fertilize": [{"uid": fertilize.uid, "due": fertilize.due.isoformat()}],
                "repot": [],
                "prune": [],
            },
        }
        assert care["next_watering"] is not None

    async def test_get_info_last_done_is_the_day_the_care_was_given(
        self,
        hass: HomeAssistant,
        plant_config_data: dict,
        hass_ws_client,
    ) -> None:
        """A backdated repotting shows its own day, not the day it was ticked off."""
        await _setup_todo_list(hass)
        entry = await _setup_plant(
            hass,
            plant_config_data,
            {FLOW_CARE_TODO: TODO_ENTITY_ID, FLOW_REPOT_INTERVAL: 30},
        )
        plant = entry.runtime_data.plant
        three_days_ago = dt_util.now().date() - timedelta(days=3)
        await _mark_cared(hass, CARE_REPOT, date=three_days_ago.isoformat())

        care = await self._get_care(hass, hass_ws_client, plant)

        assert care["last_done"]["repot"] == three_days_ago.isoformat()
        assert [i["due"] for i in care["open_items"]["repot"]] == [
            (three_days_ago + timedelta(days=30)).isoformat()
        ]

    async def test_get_info_care_block_without_list(
        self,
        hass: HomeAssistant,
        plant_config_data: dict,
        hass_ws_client,
    ) -> None:
        """Without a to-do list the block still carries modes and entities."""
        entry = await _setup_plant(hass, plant_config_data, {})
        plant = entry.runtime_data.plant

        care = await self._get_care(hass, hass_ws_client, plant)

        assert care["todo_list"] is None
        assert care["todo_list_configured"] is None
        assert care["modes"]["water"] == "sensor"
        assert care["open_items"]["water"] is None

        await _mark_cared(hass, CARE_WATER)
        care = await self._get_care(hass, hass_ws_client, plant)

        assert care["last_done"]["water"] == dt_util.now().date().isoformat()

    async def test_get_info_tells_a_configured_list_from_a_working_one(
        self,
        hass: HomeAssistant,
        plant_config_data: dict,
        hass_ws_client,
    ) -> None:
        """A list that is configured but not there is not offered to the card."""
        assert await async_setup_component(hass, "todo", {})
        entry = await _setup_plant(
            hass, plant_config_data, {FLOW_CARE_TODO: TODO_ENTITY_ID}
        )
        plant = entry.runtime_data.plant

        care = await self._get_care(hass, hass_ws_client, plant)
        assert care["todo_list"] is None
        assert care["todo_list_configured"] == TODO_ENTITY_ID

        await _setup_todo_list(hass)
        care = await self._get_care(hass, hass_ws_client, plant)
        assert care["todo_list"] == TODO_ENTITY_ID


def _care_warnings(caplog: pytest.LogCaptureFixture) -> list[str]:
    return [
        record.getMessage()
        for record in caplog.records
        if record.name == "custom_components.plant.care"
        and record.levelname == "WARNING"
    ]


def _care_list_issue(
    hass: HomeAssistant, entry: MockConfigEntry
) -> ir.IssueEntry | None:
    return ir.async_get(hass).async_get_issue(
        DOMAIN, f"care_todo_list_{entry.entry_id}"
    )


async def _two_plants_on_one_list(hass: HomeAssistant) -> None:
    """Two plants without sensors, watered every 7 days from the same list."""
    for name, entry_id in ((TEST_PLANT_NAME, TEST_ENTRY_ID), ("Fern", "fern")):
        config = create_plant_config_data(
            name=name,
            temperature_sensor=None,
            moisture_sensor=None,
            conductivity_sensor=None,
            illuminance_sensor=None,
            humidity_sensor=None,
            co2_sensor=None,
            soil_temperature_sensor=None,
        )
        await _setup_plant(
            hass,
            config,
            {FLOW_CARE_TODO: TODO_ENTITY_ID, FLOW_WATER_INTERVAL: 7},
            entry_id=entry_id,
        )


def _set_available(hass: HomeAssistant, todo_list: FakeTodoList, available: bool):
    todo_list._attr_available = available
    todo_list.async_write_ha_state()


@pytest.mark.usefixtures("mock_external_sensors", "record_care_events")
class TestListOutage:
    """A list that stops answering is one warning, and care goes on when it is back."""

    async def test_unavailable_list_warns_once_and_recovers(
        self,
        hass: HomeAssistant,
        plant_config_data: dict[str, Any],
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        todo_list = await _setup_todo_list(hass)
        await _setup_plant(hass, plant_config_data, {FLOW_CARE_TODO: TODO_ENTITY_ID})
        await _set_moisture(hass, 45)

        todo_list._attr_available = False
        todo_list.async_write_ha_state()
        await hass.async_block_till_done()
        # Dry soil while the list is down: another failure, but no second warning
        await _set_moisture(hass, 10)
        await _set_moisture(hass, 9)

        assert _own(todo_list) == []
        assert len(_care_warnings(caplog)) == 1
        assert "todo.plants" in _care_warnings(caplog)[0]

        todo_list._attr_available = True
        todo_list.async_write_ha_state()
        await hass.async_block_till_done()

        # Still dry: the item missed during the outage is added on recovery
        assert [i.summary for i in _own(todo_list)] == [f"Water {TEST_PLANT_NAME}"]
        assert len(_care_warnings(caplog)) == 1
        assert "works again" in caplog.text

    async def test_list_is_not_working_during_an_outage(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        todo_list = await _setup_todo_list(hass)
        entry = await _setup_plant(
            hass, plant_config_data, {FLOW_CARE_TODO: TODO_ENTITY_ID}
        )
        care_tasks = entry.runtime_data.plant.care_tasks

        _set_available(hass, todo_list, False)
        await hass.async_block_till_done()
        assert care_tasks.working is False

        _set_available(hass, todo_list, True)
        await hass.async_block_till_done()
        assert care_tasks.working is True

    async def test_a_failed_add_at_start_is_retried_on_the_next_read(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        """The list reads fine but will not take the item for soil already dry."""
        todo_list = await _setup_todo_list(hass)
        entry = await _setup_plant(hass, plant_config_data, {})
        plant = entry.runtime_data.plant
        care_tasks = CareTasks(
            hass,
            plant_entity_id=PLANT_ENTITY_ID,
            plant_name=lambda: plant.name,
            todo_entity_id=TODO_ENTITY_ID,
            intervals={},
            modes={
                CARE_WATER: CARE_MODE_SENSOR,
                CARE_FERTILIZE: CARE_MODE_NONE,
                CARE_REPOT: CARE_MODE_NONE,
                CARE_PRUNE: CARE_MODE_NONE,
            },
            care_events=plant.care_events,
            moisture_status=lambda: STATE_LOW,
            conductivity_status=lambda: None,
            predicted_watering=lambda: None,
        )
        with patch.object(
            FakeTodoList,
            "async_create_todo_item",
            side_effect=HomeAssistantError("Nextcloud is down"),
        ):
            await care_tasks.async_start()
        assert _own(todo_list) == []

        todo_list.add_existing(summary="Buy soil", status=TodoItemStatus.NEEDS_ACTION)
        await hass.async_block_till_done()
        care_tasks.async_stop()

        assert [i.summary for i in _own(todo_list)] == [f"Water {TEST_PLANT_NAME}"]

    async def test_watering_during_an_outage_ticks_the_item_off_on_recovery(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        todo_list = await _setup_todo_list(hass)
        await _setup_plant(hass, plant_config_data, {FLOW_CARE_TODO: TODO_ENTITY_ID})
        await _set_moisture(hass, 10)
        item = _own(todo_list)[0]

        todo_list._attr_available = False
        todo_list.async_write_ha_state()
        await hass.async_block_till_done()
        await _set_moisture(hass, 45)
        todo_list._attr_available = True
        todo_list.async_write_ha_state()
        await hass.async_block_till_done()

        assert _current(todo_list, item).status == TodoItemStatus.COMPLETED
        assert _care_events(hass, "watered") == ["watered"]

    async def test_watering_before_the_list_first_answers_ticks_the_item_off(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        """Watered while the list was down since startup: reported once, item done."""
        todo_list = await _setup_todo_list(hass)
        item = todo_list.add_existing(
            summary=f"Water {TEST_PLANT_NAME}",
            status=TodoItemStatus.NEEDS_ACTION,
            description=f"{PLANT_ENTITY_ID} · water",
        )
        _set_available(hass, todo_list, False)
        await _setup_plant(hass, plant_config_data, {FLOW_CARE_TODO: TODO_ENTITY_ID})
        await _set_moisture(hass, 10)
        await _set_moisture(hass, 45)
        assert _care_events(hass, "watered") == ["watered"]

        _set_available(hass, todo_list, True)
        await hass.async_block_till_done()

        assert _current(todo_list, item).status == TodoItemStatus.COMPLETED
        assert _care_events(hass, "watered") == ["watered"]

    async def test_repotting_before_the_list_first_answers_ticks_the_item_off(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        """Marked as repotted while the list was down since startup: one event, item done."""
        todo_list = await _setup_todo_list(hass)
        item = todo_list.add_existing(
            summary=f"Repot {TEST_PLANT_NAME}",
            status=TodoItemStatus.NEEDS_ACTION,
            description=f"{PLANT_ENTITY_ID} · repot",
        )
        _set_available(hass, todo_list, False)
        await _setup_plant(hass, plant_config_data, {FLOW_CARE_TODO: TODO_ENTITY_ID})
        await _mark_cared(hass, CARE_REPOT)
        assert _care_events(hass, "repotted") == ["repotted"]

        _set_available(hass, todo_list, True)
        await hass.async_block_till_done()

        assert _current(todo_list, item).status == TodoItemStatus.COMPLETED
        assert _care_events(hass, "repotted") == ["repotted"]

    async def test_a_change_during_a_failed_read_is_read_again(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        """The list answers again while a read is failing: that change is not lost."""
        todo_list = await _setup_todo_list(hass)
        await _setup_plant(
            hass,
            plant_config_data,
            {
                FLOW_CARE_TODO: TODO_ENTITY_ID,
                FLOW_CONDUCTIVITY_TRIGGER: False,
                FLOW_FERTILIZE_INTERVAL: 30,
            },
        )
        item = _open(todo_list, CARE_FERTILIZE)[0]
        real_own_items = CareTasks._async_own_items
        reads = []

        async def fail_once_while_the_list_changes(care_tasks: CareTasks) -> list:
            reads.append(care_tasks)
            if len(reads) == 1:
                await asyncio.sleep(0)
                todo_list.add_existing(
                    summary="Note", status=TodoItemStatus.NEEDS_ACTION
                )
                raise HomeAssistantError("Nextcloud is down")
            return await real_own_items(care_tasks)

        with patch.object(
            CareTasks, "_async_own_items", fail_once_while_the_list_changes
        ):
            await hass.services.async_call(
                "todo",
                "update_item",
                {"entity_id": TODO_ENTITY_ID, "item": item.uid, "status": "completed"},
                blocking=True,
            )
            await hass.async_block_till_done()

        assert [i.due for i in _open(todo_list, CARE_FERTILIZE)] == [
            dt_util.now().date() + timedelta(days=30)
        ]

    async def test_reloaded_list_integration_keeps_care_tasks(
        self,
        hass: HomeAssistant,
        plant_config_data: dict[str, Any],
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        """The list entity is removed and added again; the plant follows the new one."""
        todo_list = await _setup_todo_list(hass)
        entry = await _setup_plant(
            hass, plant_config_data, {FLOW_CARE_TODO: TODO_ENTITY_ID}
        )
        await _set_moisture(hass, 45)

        list_entry = hass.config_entries.async_entries("test")[0]
        await hass.config_entries.async_reload(list_entry.entry_id)
        await hass.async_block_till_done()
        await _set_moisture(hass, 10)

        plant = entry.runtime_data.plant
        assert plant.care_tasks.working is True
        assert [i.summary for i in _own(todo_list)] == [f"Water {TEST_PLANT_NAME}"]
        # No traceback through care tasks (HA 2026.3's DLI meter logs its own)
        assert "plant/care.py" not in caplog.text


@pytest.mark.usefixtures("mock_external_sensors")
class TestLateList:
    """A list that comes up after the plant is picked up when it appears."""

    async def test_list_that_appears_later_starts_care_tasks(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        assert await async_setup_component(hass, "todo", {})
        entry = await _setup_plant(
            hass,
            plant_config_data,
            {
                FLOW_CARE_TODO: TODO_ENTITY_ID,
                FLOW_CONDUCTIVITY_TRIGGER: False,
                FLOW_FERTILIZE_INTERVAL: 30,
            },
        )
        plant = entry.runtime_data.plant
        assert plant.care_tasks.working is False

        todo_list = await _setup_todo_list(hass)

        assert plant.care_tasks.working is True
        assert [i.summary for i in _own(todo_list)] == [f"Fertilize {TEST_PLANT_NAME}"]

    async def test_plant_already_dry_when_the_list_appears_gets_its_item(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        assert await async_setup_component(hass, "todo", {})
        await _setup_plant(hass, plant_config_data, {FLOW_CARE_TODO: TODO_ENTITY_ID})
        await _set_moisture(hass, 45)
        await _set_moisture(hass, 10)

        todo_list = await _setup_todo_list(hass)

        assert [i.summary for i in _own(todo_list)] == [f"Water {TEST_PLANT_NAME}"]


@pytest.mark.usefixtures("mock_external_sensors")
class TestListValidation:
    """The chosen list must be there and able to hold care items."""

    @pytest.mark.parametrize(
        "lacking",
        [
            TodoListEntityFeature.SET_DUE_DATE_ON_ITEM,
            TodoListEntityFeature.DELETE_TODO_ITEM,
        ],
    )
    async def test_options_step_rejects_a_list_lacking_a_feature(
        self,
        hass: HomeAssistant,
        plant_config_data: dict[str, Any],
        lacking: TodoListEntityFeature,
    ) -> None:
        await _setup_todo_list(hass, supported_features=ALL_FEATURES & ~lacking)
        entry = await _setup_plant(hass, plant_config_data, {})

        result = await hass.config_entries.options.async_init(entry.entry_id)
        result = await hass.config_entries.options.async_configure(
            result["flow_id"], {"next_step_id": "care_tasks"}
        )
        result = await hass.config_entries.options.async_configure(
            result["flow_id"], {FLOW_CARE_TODO: TODO_ENTITY_ID}
        )

        assert result["errors"] == {FLOW_CARE_TODO: "todo_list_unsupported"}
        assert result["description_placeholders"]["missing"] == lacking.name.lower()
        assert FLOW_CARE_TODO not in entry.options

    async def test_options_step_rejects_a_list_that_is_gone(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        assert await async_setup_component(hass, "todo", {})
        entry = await _setup_plant(hass, plant_config_data, {})

        result = await hass.config_entries.options.async_init(entry.entry_id)
        result = await hass.config_entries.options.async_configure(
            result["flow_id"], {"next_step_id": "care_tasks"}
        )
        result = await hass.config_entries.options.async_configure(
            result["flow_id"], {FLOW_CARE_TODO: "todo.gone"}
        )

        assert result["errors"] == {FLOW_CARE_TODO: "todo_list_missing"}

    async def test_missing_list_raises_a_repair_until_it_is_back(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        assert await async_setup_component(hass, "todo", {})
        entry = await _setup_plant(
            hass, plant_config_data, {FLOW_CARE_TODO: TODO_ENTITY_ID}
        )

        issue = _care_list_issue(hass, entry)
        assert issue is not None
        assert issue.translation_key == "care_todo_list_missing"
        assert issue.translation_placeholders["todo_list"] == TODO_ENTITY_ID
        assert issue.translation_placeholders["plant_name"] == TEST_PLANT_NAME

        await _setup_todo_list(hass)

        assert _care_list_issue(hass, entry) is None

    async def test_unsupported_list_raises_a_repair_naming_the_feature(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        await _setup_todo_list(
            hass,
            supported_features=ALL_FEATURES
            & ~TodoListEntityFeature.SET_DESCRIPTION_ON_ITEM,
        )
        entry = await _setup_plant(
            hass, plant_config_data, {FLOW_CARE_TODO: TODO_ENTITY_ID}
        )

        issue = _care_list_issue(hass, entry)
        assert issue is not None
        assert issue.translation_key == "care_todo_list_unsupported"
        assert issue.translation_placeholders["missing"] == "set_description_on_item"

    async def test_an_unavailable_list_is_an_outage_not_a_repair(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        todo_list = await _setup_todo_list(hass)
        entry = await _setup_plant(
            hass, plant_config_data, {FLOW_CARE_TODO: TODO_ENTITY_ID}
        )

        todo_list._attr_available = False
        todo_list.async_write_ha_state()
        await hass.async_block_till_done()

        assert _care_list_issue(hass, entry) is None

    async def test_repair_goes_when_care_tasks_are_switched_off(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        assert await async_setup_component(hass, "todo", {})
        entry = await _setup_plant(
            hass, plant_config_data, {FLOW_CARE_TODO: TODO_ENTITY_ID}
        )
        assert _care_list_issue(hass, entry) is not None

        await _configure_care(hass, entry, None)

        assert _care_list_issue(hass, entry) is None

    async def test_repair_goes_with_the_plant(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        assert await async_setup_component(hass, "todo", {})
        entry = await _setup_plant(
            hass, plant_config_data, {FLOW_CARE_TODO: TODO_ENTITY_ID}
        )
        assert _care_list_issue(hass, entry) is not None

        await hass.config_entries.async_remove(entry.entry_id)
        await hass.async_block_till_done()

        assert _care_list_issue(hass, entry) is None


async def _submit_care_tasks(
    hass: HomeAssistant, entry: MockConfigEntry, user_input: dict[str, Any]
) -> dict[str, Any]:
    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"next_step_id": "care_tasks"}
    )
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], user_input
    )
    await hass.async_block_till_done()
    return result


def _suggested(result: dict[str, Any], field: str) -> Any:
    for key in result["data_schema"].schema:
        if str(key) == field:
            return key.description["suggested_value"]
    raise KeyError(field)


@pytest.mark.usefixtures("mock_external_sensors")
class TestNewListField:
    """Picking a list and naming a new one are two ways, never both at once."""

    async def test_new_list_name_is_empty_until_typed(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        await _setup_todo_list(hass)
        entry = await _setup_plant(hass, plant_config_data, {})

        result = await hass.config_entries.options.async_init(entry.entry_id)
        result = await hass.config_entries.options.async_configure(
            result["flow_id"], {"next_step_id": "care_tasks"}
        )

        assert _suggested(result, FLOW_CARE_TODO_NEW) == ""

    async def test_picked_list_is_used_without_creating_one(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        await _setup_todo_list(hass)
        entry = await _setup_plant(hass, plant_config_data, {})

        with patch.object(hass.config_entries.flow, "async_init") as create:
            await _submit_care_tasks(
                hass, entry, {FLOW_CARE_TODO: TODO_ENTITY_ID, FLOW_CARE_TODO_NEW: ""}
            )

        create.assert_not_called()
        assert entry.options[FLOW_CARE_TODO] == TODO_ENTITY_ID

    async def test_both_a_picked_list_and_a_new_name_is_an_error(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        await _setup_todo_list(hass)
        entry = await _setup_plant(hass, plant_config_data, {})

        result = await _submit_care_tasks(
            hass,
            entry,
            {FLOW_CARE_TODO: TODO_ENTITY_ID, FLOW_CARE_TODO_NEW: "Balcony"},
        )

        assert result["errors"] == {FLOW_CARE_TODO_NEW: "todo_list_pick_or_create"}
        assert _suggested(result, FLOW_CARE_TODO_NEW) == "Balcony"
        assert FLOW_CARE_TODO not in entry.options

    async def test_new_list_is_created_and_matched_again_by_slug(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        """Local To-do tells lists apart by the slug of their name, not the name."""
        await _setup_todo_list(hass)
        entry = await _setup_plant(hass, plant_config_data, {})
        registry = er.async_get(hass)

        async def local_todo_flow(domain: str, *, context: dict, data: dict) -> dict:
            assert domain == "local_todo"
            key = slugify(data["todo_list_name"])
            for existing in hass.config_entries.async_entries("local_todo"):
                if existing.data["storage_key"] == key:
                    return {"type": "abort", "reason": "already_configured"}
            created = MockConfigEntry(
                domain="local_todo",
                title=data["todo_list_name"],
                data={"todo_list_name": data["todo_list_name"], "storage_key": key},
            )
            created.add_to_hass(hass)
            todo_entry = registry.async_get_or_create(
                "todo", "local_todo", key, config_entry=created
            )
            hass.states.async_set(
                todo_entry.entity_id, "0", {"supported_features": ALL_FEATURES}
            )
            return {"type": "create_entry", "result": created}

        with patch.object(hass.config_entries.flow, "async_init", local_todo_flow):
            await _submit_care_tasks(
                hass, entry, {FLOW_CARE_TODO_NEW: "Balcony plants"}
            )
            created = entry.options[FLOW_CARE_TODO]
            await _submit_care_tasks(
                hass, entry, {FLOW_CARE_TODO_NEW: "balcony PLANTS"}
            )

        assert created == "todo.local_todo_balcony_plants"
        assert entry.options[FLOW_CARE_TODO] == created
        assert len(hass.config_entries.async_entries("local_todo")) == 1

    async def test_a_new_name_matching_a_broken_list_is_an_error(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        """The name matches a Local To-do list whose entity is not there."""
        await _setup_todo_list(hass)
        entry = await _setup_plant(hass, plant_config_data, {})
        broken = MockConfigEntry(
            domain="local_todo",
            title="Balcony",
            data={"todo_list_name": "Balcony", "storage_key": "balcony"},
        )
        broken.add_to_hass(hass)
        er.async_get(hass).async_get_or_create(
            "todo", "local_todo", "balcony", config_entry=broken
        )

        with patch.object(
            hass.config_entries.flow,
            "async_init",
            AsyncMock(return_value={"type": "abort", "reason": "already_configured"}),
        ):
            result = await _submit_care_tasks(
                hass, entry, {FLOW_CARE_TODO_NEW: "Balcony"}
            )

        assert result["errors"] == {FLOW_CARE_TODO_NEW: "todo_list_missing"}
        assert FLOW_CARE_TODO not in entry.options

    async def test_unavailable_local_todo_is_an_error(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        await _setup_todo_list(hass)
        entry = await _setup_plant(hass, plant_config_data, {})

        with patch.object(
            hass.config_entries.flow, "async_init", side_effect=UnknownHandler
        ):
            result = await _submit_care_tasks(
                hass, entry, {FLOW_CARE_TODO_NEW: "Balcony"}
            )

        assert result["errors"] == {FLOW_CARE_TODO_NEW: "todo_list_not_created"}


@pytest.mark.usefixtures("mock_external_sensors")
async def test_removing_the_plant_removes_its_open_items(
    hass: HomeAssistant, plant_config_data: dict[str, Any]
) -> None:
    """Nobody would tick the reminders off; the history and other items stay."""
    todo_list = await _setup_todo_list(hass)
    done = todo_list.add_existing(
        summary=f"Water {TEST_PLANT_NAME}",
        status=TodoItemStatus.COMPLETED,
        description=f"{PLANT_ENTITY_ID} · water",
        completed=dt_util.now() - timedelta(days=3),
    )
    other_plant = todo_list.add_existing(
        summary="Water the fern",
        status=TodoItemStatus.NEEDS_ACTION,
        description="plant.fern · water",
    )
    entry = await _setup_plant(
        hass, plant_config_data, {FLOW_CARE_TODO: TODO_ENTITY_ID}
    )
    await _set_moisture(hass, 10)
    assert len(_own(todo_list)) == 2

    await hass.config_entries.async_remove(entry.entry_id)
    await hass.async_block_till_done()

    assert _own(todo_list) == [done]
    assert other_plant in todo_list.todo_items


FERTILIZE_BY_INTERVAL = {
    FLOW_CARE_TODO: TODO_ENTITY_ID,
    FLOW_CONDUCTIVITY_TRIGGER: False,
    FLOW_FERTILIZE_INTERVAL: 30,
}


async def _move_to_balcony(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    hass.config_entries.async_update_entry(
        entry, options={**FERTILIZE_BY_INTERVAL, FLOW_CARE_TODO: "todo.balcony"}
    )
    await hass.async_block_till_done()


@pytest.mark.usefixtures("mock_external_sensors")
class TestMovingToAnotherList:
    """The new list counts from when the care was last done, wherever that was."""

    async def test_last_done_carries_over(
        self,
        hass: HomeAssistant,
        plant_config_data: dict[str, Any],
        freezer: FrozenDateTimeFactory,
    ) -> None:
        done = dt_util.now() - timedelta(days=10)
        freezer.move_to(done)
        old_list = await _setup_todo_list(hass)
        new_list = await _setup_todo_list(hass, name="Balcony")
        entry = await _setup_plant(hass, plant_config_data, FERTILIZE_BY_INTERVAL)
        await _tick_off(hass, _open(old_list, CARE_FERTILIZE)[0])
        freezer.move_to(done + timedelta(days=10))

        await _move_to_balcony(hass, entry)

        assert [i.due for i in _open(new_list, CARE_FERTILIZE)] == [
            done.date() + timedelta(days=30)
        ]
        assert _open(old_list, CARE_FERTILIZE) == []

    async def test_back_to_an_old_list_counts_from_the_newest_care(
        self,
        hass: HomeAssistant,
        plant_config_data: dict[str, Any],
        freezer: FrozenDateTimeFactory,
    ) -> None:
        """The old list's history is older than the care given in the other list."""
        now = dt_util.now()
        old_list = await _setup_todo_list(hass)
        old_list.add_existing(
            summary=f"Fertilize {TEST_PLANT_NAME}",
            status=TodoItemStatus.COMPLETED,
            description=f"{PLANT_ENTITY_ID} · fertilize",
            completed=now - timedelta(days=40),
        )
        balcony = await _setup_todo_list(hass, name="Balcony")
        freezer.move_to(now - timedelta(days=10))
        entry = await _setup_plant(
            hass,
            plant_config_data,
            {**FERTILIZE_BY_INTERVAL, FLOW_CARE_TODO: "todo.balcony"},
        )
        await hass.services.async_call(
            "todo",
            "update_item",
            {
                "entity_id": "todo.balcony",
                "item": _open(balcony, CARE_FERTILIZE)[0].uid,
                "status": "completed",
            },
            blocking=True,
        )
        await hass.async_block_till_done()
        freezer.move_to(now)

        hass.config_entries.async_update_entry(entry, options=FERTILIZE_BY_INTERVAL)
        await hass.async_block_till_done()

        assert [i.due for i in _open(old_list, CARE_FERTILIZE)] == [
            (now - timedelta(days=10)).date() + timedelta(days=30)
        ]

    async def test_a_late_reported_completion_counts_from_when_it_was_done(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        """The list reports the item done three days after it was ticked off."""
        old_list = await _setup_todo_list(hass)
        new_list = await _setup_todo_list(hass, name="Balcony")
        entry = await _setup_plant(hass, plant_config_data, FERTILIZE_BY_INTERVAL)
        item = _open(old_list, CARE_FERTILIZE)[0]
        done = dt_util.now() - timedelta(days=3)
        item.status = TodoItemStatus.COMPLETED
        item.completed = done
        old_list.async_write_ha_state()
        await hass.async_block_till_done()

        await _move_to_balcony(hass, entry)

        assert [i.due for i in _open(new_list, CARE_FERTILIZE)] == [
            done.date() + timedelta(days=30)
        ]

    async def test_without_history_the_new_list_counts_from_today(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        await _setup_todo_list(hass)
        new_list = await _setup_todo_list(hass, name="Balcony")
        entry = await _setup_plant(hass, plant_config_data, FERTILIZE_BY_INTERVAL)

        await _move_to_balcony(hass, entry)

        assert [i.due for i in _open(new_list, CARE_FERTILIZE)] == [
            dt_util.now().date() + timedelta(days=30)
        ]


FERTILIZE_AND_REPOT_BY_INTERVAL = {**FERTILIZE_BY_INTERVAL, FLOW_REPOT_INTERVAL: 365}


@pytest.mark.usefixtures("mock_external_sensors")
async def test_stopped_while_reading_translations_does_not_follow_the_list(
    hass: HomeAssistant, plant_config_data: dict[str, Any]
) -> None:
    """A reload during start-up must not leave listeners behind."""
    await _setup_todo_list(hass)
    entry = await _setup_plant(hass, plant_config_data, {})
    plant = entry.runtime_data.plant
    care_tasks = CareTasks(
        hass,
        plant_entity_id=PLANT_ENTITY_ID,
        plant_name=lambda: plant.name,
        todo_entity_id=TODO_ENTITY_ID,
        intervals={},
        modes={
            CARE_WATER: CARE_MODE_SENSOR,
            CARE_FERTILIZE: CARE_MODE_NONE,
            CARE_REPOT: CARE_MODE_NONE,
            CARE_PRUNE: CARE_MODE_NONE,
        },
        care_events=plant.care_events,
        moisture_status=lambda: None,
        conductivity_status=lambda: None,
        predicted_watering=lambda: None,
    )
    real_summaries = care_module.async_care_summaries

    async def summaries_then_stopped(hass: HomeAssistant) -> dict[str, str]:
        summaries = await real_summaries(hass)
        care_tasks.async_stop()
        return summaries

    with (
        patch.object(care_module, "async_care_summaries", summaries_then_stopped),
        patch.object(care_module, "async_track_state_change_event") as subscribe,
    ):
        await care_tasks.async_start()

    subscribe.assert_not_called()


@pytest.mark.usefixtures("mock_external_sensors")
async def test_dry_soil_while_translations_load_waits_for_them(
    hass: HomeAssistant, plant_config_data: dict[str, Any]
) -> None:
    todo_list = await _setup_todo_list(hass)
    entry = await _setup_plant(hass, plant_config_data, {})
    plant = entry.runtime_data.plant
    care_tasks = CareTasks(
        hass,
        plant_entity_id=PLANT_ENTITY_ID,
        plant_name=lambda: plant.name,
        todo_entity_id=TODO_ENTITY_ID,
        intervals={},
        modes={
            CARE_WATER: CARE_MODE_SENSOR,
            CARE_FERTILIZE: CARE_MODE_NONE,
            CARE_REPOT: CARE_MODE_NONE,
            CARE_PRUNE: CARE_MODE_NONE,
        },
        care_events=plant.care_events,
        moisture_status=lambda: None,
        conductivity_status=lambda: None,
        predicted_watering=lambda: None,
    )
    loading = asyncio.Event()
    finish_loading = asyncio.Event()
    real_summaries = care_module.async_care_summaries

    async def slow_summaries(hass: HomeAssistant) -> dict[str, str]:
        loading.set()
        await finish_loading.wait()
        return await real_summaries(hass)

    with patch.object(care_module, "async_care_summaries", slow_summaries):
        start = hass.async_create_task(care_tasks.async_start())
        await loading.wait()
        dry = hass.async_create_task(care_tasks.async_moisture_low())
        await asyncio.sleep(0)
        finish_loading.set()
        await start
        await dry
    care_tasks.async_stop()

    assert [i.summary for i in _own(todo_list)] == [f"Water {TEST_PLANT_NAME}"]


@pytest.mark.usefixtures("mock_external_sensors")
class TestItemLanguage:
    """Item summaries follow the server language, with English as the fallback."""

    async def test_items_are_named_in_the_server_language(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        await hass.config.async_update(language="de")
        todo_list = await _setup_todo_list(hass)
        german = {
            f"component.{DOMAIN}.common.care_item_{care}": text
            for care, text in {
                CARE_WATER: "{name} gießen",
                CARE_FERTILIZE: "{name} düngen",
                CARE_REPOT: "{name} umtopfen",
                CARE_PRUNE: "{name} beschneiden",
            }.items()
        }

        with patch(
            "custom_components.plant.care.async_get_translations",
            AsyncMock(return_value=german),
        ) as get_translations:
            await _setup_plant(hass, plant_config_data, FERTILIZE_AND_REPOT_BY_INTERVAL)

        get_translations.assert_called_once_with(hass, "de", "common", {DOMAIN})
        assert sorted(i.summary for i in _own(todo_list)) == [
            f"{TEST_PLANT_NAME} düngen",
            f"{TEST_PLANT_NAME} umtopfen",
        ]

    async def test_a_language_without_the_strings_gets_english(
        self, hass: HomeAssistant, plant_config_data: dict[str, Any]
    ) -> None:
        await hass.config.async_update(language="sv")
        todo_list = await _setup_todo_list(hass)

        await _setup_plant(hass, plant_config_data, FERTILIZE_AND_REPOT_BY_INTERVAL)

        assert sorted(i.summary for i in _own(todo_list)) == [
            f"Fertilize {TEST_PLANT_NAME}",
            f"Repot {TEST_PLANT_NAME}",
        ]


async def test_a_shared_list_outage_is_one_warning(
    hass: HomeAssistant, caplog: pytest.LogCaptureFixture
) -> None:
    todo_list = await _setup_todo_list(hass)
    await _two_plants_on_one_list(hass)

    _set_available(hass, todo_list, False)
    await hass.async_block_till_done()
    _set_available(hass, todo_list, True)
    await hass.async_block_till_done()

    assert len(_care_warnings(caplog)) == 1
    assert caplog.text.count("works again") == 1


@pytest.mark.usefixtures("mock_external_sensors")
async def test_removing_the_plant_waits_for_an_item_being_added(
    hass: HomeAssistant, plant_config_data: dict[str, Any]
) -> None:
    """A slow list is still adding the watering item when the plant is removed."""
    todo_list = await _setup_todo_list(hass)
    entry = await _setup_plant(
        hass, plant_config_data, {FLOW_CARE_TODO: TODO_ENTITY_ID}
    )
    care_tasks = entry.runtime_data.plant.care_tasks
    adding = asyncio.Event()
    finish_adding = asyncio.Event()
    real_create = FakeTodoList.async_create_todo_item

    async def slow_create(todo: FakeTodoList, item: TodoItem) -> None:
        adding.set()
        await finish_adding.wait()
        await real_create(todo, item)

    with patch.object(FakeTodoList, "async_create_todo_item", slow_create):
        add = hass.async_create_task(care_tasks.async_moisture_low())
        await adding.wait()
        remove = hass.async_create_task(
            hass.config_entries.async_remove(entry.entry_id)
        )
        for _ in range(10):
            await asyncio.sleep(0)
        finish_adding.set()
        await add
        await remove
    await hass.async_block_till_done()

    assert _own(todo_list) == []


class _SlowList:
    """Holds every plant's first read of the list until `answer` is set."""

    def __init__(self, plants: int = 2) -> None:
        self._plants = plants
        self._real_own_items = CareTasks._async_own_items
        self.reads: dict[int, int] = {}
        self.both_plants_reading = asyncio.Event()
        self.answer = asyncio.Event()

    async def own_items(self, care_tasks: CareTasks) -> list:
        reads = self.reads.get(id(care_tasks), 0) + 1
        self.reads[id(care_tasks)] = reads
        if reads == 1:
            if len(self.reads) == self._plants:
                self.both_plants_reading.set()
            await self.answer.wait()
        return await self._real_own_items(care_tasks)


class TestSharedListSyncs:
    """Each plant reads a shared list once per burst of changes."""

    async def test_a_burst_of_changes_is_one_read_per_plant(
        self, hass: HomeAssistant
    ) -> None:
        """Five changes while a slow list answers: the read in flight, then one more."""
        todo_list = await _setup_todo_list(hass)
        await _two_plants_on_one_list(hass)
        slow_list = _SlowList()

        with patch.object(
            CareTasks,
            "_async_own_items",
            autospec=True,
            side_effect=slow_list.own_items,
        ):
            todo_list.add_existing(summary="First", status=TodoItemStatus.NEEDS_ACTION)
            await slow_list.both_plants_reading.wait()
            for number in range(4):
                todo_list.add_existing(
                    summary=f"Note {number}", status=TodoItemStatus.NEEDS_ACTION
                )
            slow_list.answer.set()
            await hass.async_block_till_done()

        assert sorted(slow_list.reads.values()) == [2, 2]

    async def test_a_change_during_a_sync_runs_one_more(
        self, hass: HomeAssistant
    ) -> None:
        todo_list = await _setup_todo_list(hass)
        await _two_plants_on_one_list(hass)
        await hass.config_entries.async_remove("fern")
        await hass.async_block_till_done()
        slow_list = _SlowList(plants=1)

        with patch.object(
            CareTasks,
            "_async_own_items",
            autospec=True,
            side_effect=slow_list.own_items,
        ):
            todo_list.add_existing(summary="First", status=TodoItemStatus.NEEDS_ACTION)
            await slow_list.both_plants_reading.wait()
            todo_list.add_existing(summary="Second", status=TodoItemStatus.NEEDS_ACTION)
            slow_list.answer.set()
            await hass.async_block_till_done()

        # One read for "First", during which "Second" came in: one more read
        assert list(slow_list.reads.values()) == [2]
