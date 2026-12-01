"""Tests for the plant summary entry and its sensors."""

from __future__ import annotations

from datetime import timedelta

from freezegun.api import FrozenDateTimeFactory
from homeassistant.components.todo import TodoItem, TodoItemStatus
from homeassistant.config_entries import (
    SOURCE_SYSTEM,
    ConfigEntryDisabler,
    ConfigEntryState,
)
from homeassistant.const import ATTR_NAME
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util

from custom_components.plant.const import (
    CARE_WATER,
    DOMAIN,
    FLOW_PLANT_INFO,
    SERVICE_MARK_CARED,
)
from custom_components.plant.summary import SUMMARY_UNIQUE_ID

from .conftest import create_plant_config_data
from .ha_common import MockConfigEntry, async_fire_time_changed
from .test_care import FakeTodoList, _setup_todo_list, test_domain_flow  # noqa: F401

PLANTS = "sensor.plant_summary_plants_needing_attention"
TASKS = "sensor.plant_summary_tasks_needing_attention"
OVERDUE = "sensor.plant_summary_overdue_tasks"
PROBLEMS = "sensor.plant_summary_plants_with_a_problem"


def _summary_entries(hass: HomeAssistant) -> list:
    return [
        entry
        for entry in hass.config_entries.async_entries(DOMAIN)
        if entry.unique_id == SUMMARY_UNIQUE_ID
    ]


async def _add_plant(hass: HomeAssistant, name: str) -> MockConfigEntry:
    data = create_plant_config_data(name=name)
    entry = MockConfigEntry(
        domain=DOMAIN, title=data[FLOW_PLANT_INFO][ATTR_NAME], data=data
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)
    return entry


async def _setup_summary(hass: HomeAssistant) -> MockConfigEntry:
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Plant summary",
        data={},
        unique_id=SUMMARY_UNIQUE_ID,
        source=SOURCE_SYSTEM,
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


def _add_open(todo_list: FakeTodoList, **fields) -> TodoItem:
    return todo_list.add_existing(status=TodoItemStatus.NEEDS_ACTION, **fields)


def _counts(hass: HomeAssistant) -> list[str]:
    return [
        hass.states.get(entity_id).state
        for entity_id in (PLANTS, TASKS, OVERDUE, PROBLEMS)
    ]


async def test_summary_entry_created_once(
    hass: HomeAssistant, mock_external_sensors: None
) -> None:
    """The first plant creates the summary; more plants and reloads do not add one."""
    first = await _add_plant(hass, "Monstera")

    summaries = _summary_entries(hass)
    assert len(summaries) == 1
    assert summaries[0].title == "Plant summary"
    assert summaries[0].source == SOURCE_SYSTEM
    assert hass.states.get(PLANTS).state == "0"
    assert not summaries[0].supports_options

    await _add_plant(hass, "Fern")
    assert await hass.config_entries.async_reload(first.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)

    assert len(_summary_entries(hass)) == 1


async def test_disabled_summary_stays_off_and_deleted_comes_back(
    hass: HomeAssistant, mock_external_sensors: None
) -> None:
    """Disabling turns the summary off for good; a deleted one is created again."""
    plant = await _add_plant(hass, "Monstera")
    summary = _summary_entries(hass)[0]

    await hass.config_entries.async_set_disabled_by(
        summary.entry_id, ConfigEntryDisabler.USER
    )
    assert await hass.config_entries.async_reload(plant.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert _summary_entries(hass) == [summary]
    assert summary.state is ConfigEntryState.NOT_LOADED

    await hass.config_entries.async_remove(summary.entry_id)
    assert await hass.config_entries.async_reload(plant.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)
    summaries = _summary_entries(hass)
    assert len(summaries) == 1
    assert summaries[0].entry_id != summary.entry_id


async def test_counts_and_attributes(hass: HomeAssistant) -> None:
    """Due care items, custom tasks and problems are counted per plant and per task."""
    today = dt_util.now().date()
    todo_list = await _setup_todo_list(hass)
    care = {"care_todo_list": "todo.plants", "problems": []}
    hass.states.async_set("plant.monstera", "ok", {"friendly_name": "Monstera", **care})
    hass.states.async_set(
        "plant.fern",
        "problem",
        {
            "friendly_name": "Fern",
            "care_todo_list": "todo.plants",
            "problems": [{"sensor_type": "moisture", "status": "Low", "current": "5"}],
        },
    )
    hass.states.async_set("plant.aloe", "ok", {"friendly_name": "Aloe", **care})
    hass.states.async_set("plant.cactus", "ok", {"friendly_name": "Cactus", **care})
    _add_open(
        todo_list,
        summary="Water Monstera",
        due=today - timedelta(days=1),
        description="plant.monstera · water",
    )
    _add_open(
        todo_list,
        summary="Repot Monstera",
        due=today + timedelta(days=1),
        description="plant.monstera · repot",
    )
    _add_open(
        todo_list, summary="Mist Monstera", description="plant.monstera · task:mist"
    )
    _add_open(
        todo_list,
        summary="Fill reservoir",
        due=today,
        description="plant.fern · task:fill-reservoir\nplant.aloe · task:fill-reservoir",
    )
    _add_open(todo_list, summary="Buy soil", due=today)
    todo_list.add_existing(
        summary="Water Cactus",
        due=today - timedelta(days=3),
        description="plant.cactus · water",
        status=TodoItemStatus.COMPLETED,
    )

    await _setup_summary(hass)

    # Aloe, Fern, Monstera; water, mist and the shared reservoir; water is late; Fern
    assert _counts(hass) == ["3", "3", "1", "1"]
    plants = hass.states.get(PLANTS).attributes["plants"]
    assert plants == [
        {
            "entity_id": "plant.aloe",
            "name": "Aloe",
            "tasks": [
                {
                    "care": "task:fill-reservoir",
                    "summary": "Fill reservoir",
                    "due": today.isoformat(),
                }
            ],
            "problems": [],
        },
        {
            "entity_id": "plant.fern",
            "name": "Fern",
            "tasks": [
                {
                    "care": "task:fill-reservoir",
                    "summary": "Fill reservoir",
                    "due": today.isoformat(),
                }
            ],
            "problems": [{"sensor_type": "moisture", "status": "Low"}],
        },
        {
            "entity_id": "plant.monstera",
            "name": "Monstera",
            "tasks": [
                {
                    "care": "water",
                    "summary": "Water Monstera",
                    "due": (today - timedelta(days=1)).isoformat(),
                },
                {"care": "task:mist", "summary": "Mist Monstera", "due": None},
            ],
            "problems": [],
        },
    ]
    assert hass.states.get(PLANTS).attributes["state_class"] == "measurement"
    assert "plants" not in hass.states.get(TASKS).attributes


async def test_counts_a_plant_without_sensors(hass: HomeAssistant) -> None:
    """A plant without sensors is unknown but its due care counts; an unavailable one does not."""
    today = dt_util.now().date()
    todo_list = await _setup_todo_list(hass)
    care = {"care_todo_list": "todo.plants", "problems": []}
    hass.states.async_set("plant.ivy", "unknown", {"friendly_name": "Ivy", **care})
    hass.states.async_set(
        "plant.palm", "unavailable", {"friendly_name": "Palm", **care}
    )
    _add_open(
        todo_list,
        summary="Water Ivy",
        due=today - timedelta(days=1),
        description="plant.ivy · water",
    )
    _add_open(
        todo_list,
        summary="Water Palm",
        due=today - timedelta(days=1),
        description="plant.palm · water",
    )

    await _setup_summary(hass)

    assert _counts(hass) == ["1", "1", "1", "0"]
    plants = hass.states.get(PLANTS).attributes["plants"]
    assert [plant["entity_id"] for plant in plants] == ["plant.ivy"]


async def test_follows_list_plant_and_day_changes(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Ticking off, snoozing, a solved problem and midnight update the counts."""
    freezer.move_to(dt_util.now().replace(hour=12, minute=0, second=0))
    today = dt_util.now().date()
    todo_list = await _setup_todo_list(hass)
    hass.states.async_set(
        "plant.monstera",
        "problem",
        {
            "friendly_name": "Monstera",
            "care_todo_list": "todo.plants",
            "problems": [{"sensor_type": "moisture", "status": "Low"}],
        },
    )
    water = _add_open(
        todo_list, summary="Water", due=today, description="plant.monstera · water"
    )
    prune = _add_open(
        todo_list, summary="Prune", due=today, description="plant.monstera · prune"
    )
    _add_open(
        todo_list,
        summary="Repot",
        due=today + timedelta(days=1),
        description="plant.monstera · repot",
    )
    await _setup_summary(hass)
    assert _counts(hass) == ["1", "2", "0", "1"]

    await hass.services.async_call(
        "todo",
        "update_item",
        {"entity_id": "todo.plants", "item": water.uid, "status": "completed"},
        blocking=True,
    )
    # Snoozing keeps the number of open items, so only the item updates show it
    await hass.services.async_call(
        "todo",
        "update_item",
        {
            "entity_id": "todo.plants",
            "item": prune.uid,
            "due_date": today + timedelta(days=1),
        },
        blocking=True,
    )
    hass.states.async_set(
        "plant.monstera",
        "ok",
        {"friendly_name": "Monstera", "care_todo_list": "todo.plants", "problems": []},
    )
    await hass.async_block_till_done()
    assert _counts(hass) == ["0", "0", "0", "0"]

    freezer.move_to(dt_util.start_of_local_day() + timedelta(days=1))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert _counts(hass) == ["1", "2", "0", "0"]


async def test_summary_reloads_apart_from_the_plants(
    hass: HomeAssistant, mock_external_sensors: None
) -> None:
    """The summary entry unloads and reloads on its own, and plant actions skip it."""
    plant = await _add_plant(hass, "Monstera")
    summary = _summary_entries(hass)[0]

    assert await hass.config_entries.async_reload(summary.entry_id)
    await hass.async_block_till_done()
    assert hass.states.get(PLANTS).state == "0"

    await hass.services.async_call(
        DOMAIN,
        SERVICE_MARK_CARED,
        {"entity_id": "plant.monstera", "care": CARE_WATER},
        blocking=True,
    )
    assert await hass.config_entries.async_unload(plant.entry_id)
    await hass.async_block_till_done()
    assert hass.states.get(PLANTS).state == "0"
