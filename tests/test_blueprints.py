"""Tests for the shipped automation blueprints (HA 2026.7+)."""

from __future__ import annotations

import shutil
from datetime import timedelta
from pathlib import Path

import pytest

from custom_components.plant.trigger import _has_purpose_trigger_api

if not _has_purpose_trigger_api():
    pytest.skip(
        "plant purpose-trigger API not available on this HA",
        allow_module_level=True,
    )


from freezegun.api import FrozenDateTimeFactory
from homeassistant.components.todo import TodoItem, TodoItemStatus
from homeassistant.core import HomeAssistant
from homeassistant.helpers import (
    device_registry as dr,
    entity_registry as er,
    label_registry as lr,
)
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util

from custom_components.plant.const import ATTR_PLANT, DOMAIN as PLANT_DOMAIN

from .common import set_external_sensor_states, update_plant_sensors
from .ha_common import (
    MockConfigEntry,
    async_capture_events,
    async_fire_time_changed,
    async_mock_service,
)
from .test_care import FakeTodoList, _setup_todo_list, test_domain_flow  # noqa: F401

BLUEPRINTS = Path(__file__).parent.parent / "blueprints" / "automation" / "plant"


@pytest.fixture
def installed_blueprints(hass: HomeAssistant):
    """Copy the blueprints to where Home Assistant looks for them."""
    target = Path(hass.config.path("blueprints", "automation", "plant"))
    shutil.copytree(BLUEPRINTS, target, dirs_exist_ok=True)
    yield
    shutil.rmtree(target)


def _event_action(event_type: str, data: dict[str, str]) -> list[dict]:
    return [{"event": event_type, "event_data": data}]


async def _use_blueprint(hass: HomeAssistant, path: str, inputs: dict) -> None:
    assert await async_setup_component(
        hass,
        "automation",
        {"automation": {"use_blueprint": {"path": f"plant/{path}", "input": inputs}}},
    )
    await hass.async_block_till_done()


async def _set_moisture(hass: HomeAssistant, entry, moisture: float) -> None:
    """Feed a moisture reading through the plant and publish the plant's state."""
    await set_external_sensor_states(hass, moisture=moisture)
    await update_plant_sensors(hass, entry.entry_id)
    hass.data[PLANT_DOMAIN][entry.entry_id][ATTR_PLANT].async_write_ha_state()
    await hass.async_block_till_done()


async def _turn_off_automations(hass: HomeAssistant) -> None:
    """Detach the triggers, so their freshness timers do not outlive the test."""
    await hass.services.async_call(
        "automation", "turn_off", {"entity_id": "all"}, blocking=True
    )
    await hass.async_block_till_done()


def _plant_entity_id(hass: HomeAssistant, entry) -> str:
    return hass.data[PLANT_DOMAIN][entry.entry_id][ATTR_PLANT].entity_id


async def test_plant_problem_names_the_problems(
    hass: HomeAssistant, installed_blueprints
) -> None:
    hass.states.async_set("plant.fern", "ok", {"friendly_name": "Fern"})
    await hass.async_block_till_done()
    problems = async_capture_events(hass, "problem")
    cleared = async_capture_events(hass, "cleared")
    await _use_blueprint(
        hass,
        "plant_problem.yaml",
        {
            "plants": {"entity_id": "plant.fern"},
            "problem_actions": _event_action(
                "problem", {"name": "{{ plant_name }}", "problems": "{{ problems }}"}
            ),
            "cleared_actions": _event_action("cleared", {"name": "{{ plant_name }}"}),
        },
    )
    hass.states.async_set(
        "plant.fern",
        "problem",
        {
            "friendly_name": "Fern",
            "problems": [
                {"sensor_type": "moisture", "status": "Low"},
                {"sensor_type": "illuminance", "status": "High"},
            ],
        },
    )
    await hass.async_block_till_done()
    assert len(problems) == 1
    assert problems[0].data == {
        "name": "Fern",
        "problems": "moisture low, illuminance high",
    }

    hass.states.async_set("plant.fern", "ok", {"friendly_name": "Fern"})
    await hass.async_block_till_done()
    assert [e.data for e in cleared] == [{"name": "Fern"}]


async def test_plant_sensor_stale_names_sensor_and_plants(
    hass: HomeAssistant, init_integration, installed_blueprints
) -> None:
    plant_id = _plant_entity_id(hass, init_integration)
    stale = async_capture_events(hass, "stale")
    fresh = async_capture_events(hass, "fresh")
    await _use_blueprint(
        hass,
        "plant_sensor_stale.yaml",
        {
            "plants": {"entity_id": plant_id},
            "stale_actions": _event_action(
                "stale",
                {
                    "sensor": "{{ sensor }}",
                    "measurement": "{{ measurement }}",
                    "plants": "{{ plant_names }}",
                    "reason": "{{ reason }}",
                },
            ),
            "fresh_actions": _event_action("fresh", {"sensor": "{{ sensor }}"}),
        },
    )
    hass.states.async_set("sensor.test_soil_temperature", "unavailable")
    await hass.async_block_till_done()
    assert len(stale) == 1
    assert stale[0].data == {
        "sensor": "sensor.test_soil_temperature",
        "measurement": "soil temperature",
        "plants": hass.states.get(plant_id).attributes["friendly_name"],
        "reason": "unavailable",
    }

    hass.states.async_set("sensor.test_soil_temperature", "18")
    await hass.async_block_till_done()
    assert [e.data for e in fresh] == [{"sensor": "sensor.test_soil_temperature"}]
    await _turn_off_automations(hass)


async def test_plant_needs_water_reports_the_reading(
    hass: HomeAssistant, init_integration, installed_blueprints
) -> None:
    plant_id = _plant_entity_id(hass, init_integration)
    await _set_moisture(hass, init_integration, 40.0)
    events = async_capture_events(hass, "water")
    await _use_blueprint(
        hass,
        "plant_needs_water.yaml",
        {
            "plants": {"entity_id": plant_id},
            "water_actions": _event_action(
                "water", {"name": "{{ plant_name }}", "moisture": "{{ moisture }}"}
            ),
        },
    )
    await _set_moisture(hass, init_integration, 5.0)
    assert len(events) == 1
    assert (
        events[0].data["name"] == hass.states.get(plant_id).attributes["friendly_name"]
    )
    assert float(events[0].data["moisture"]) == 5


async def _digest_setup(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> tuple[FakeTodoList, dict]:
    """A care list, two plants and a phone, just before the digest's time."""
    freezer.move_to(dt_util.now().replace(hour=8, minute=59, second=0))
    todo_list = await _setup_todo_list(hass)
    hass.states.async_set("plant.aloe", "ok", {"friendly_name": "Aloe"})
    hass.states.async_set("plant.monstera", "ok", {"friendly_name": "Monstera"})
    phone_entry = MockConfigEntry(domain="mobile_app")
    phone_entry.add_to_hass(hass)
    phone = dr.async_get(hass).async_get_or_create(
        config_entry_id=phone_entry.entry_id,
        identifiers={("mobile_app", "pixel")},
        name="Pixel 8",
    )
    inputs = {
        "todo_list": "todo.plants",
        "times": ["09:00"],
        "phones": [phone.id],
        "notify_entities": ["notify.chat"],
    }
    return todo_list, inputs


def _add_open(todo_list: FakeTodoList, **fields) -> TodoItem:
    return todo_list.add_existing(status=TodoItemStatus.NEEDS_ACTION, **fields)


async def _run_digest(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    freezer.tick(timedelta(minutes=1))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()


async def test_care_digest_lists_due_items_once(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, installed_blueprints
) -> None:
    todo_list, inputs = await _digest_setup(hass, freezer)
    today = dt_util.now().date()
    water = _add_open(
        todo_list, summary="Water Aloe", due=today, description="plant.aloe · water"
    )
    fertilize = _add_open(
        todo_list,
        summary="Fertilize Aloe",
        due=today - timedelta(days=2),
        description="plant.aloe · fertilize",
    )
    prune = _add_open(
        todo_list,
        summary="Prune Monstera",
        due=today,
        description="plant.monstera · prune",
    )
    _add_open(
        todo_list,
        summary="Repot Monstera",
        due=today + timedelta(days=1),
        description="plant.monstera · repot",
    )
    _add_open(
        todo_list, summary="Water Fern", due=today, description="plant.fern · water"
    )
    er.async_get(hass).async_get_or_create(
        "plant", "test", "fern", suggested_object_id="fern"
    )
    label = lr.async_get(hass).async_create("No digest")
    er.async_get(hass).async_update_entity("plant.fern", labels={label.label_id})
    reservoir = _add_open(
        todo_list,
        summary="Fill reservoir",
        due=today,
        description="plant.fern · task:fill-reservoir\nplant.aloe · task:fill-reservoir",
    )
    _add_open(
        todo_list,
        summary="Mist Fern",
        due=today,
        description="plant.fern · task:mist",
    )
    _add_open(todo_list, summary="Buy soil", due=today)
    todo_list.add_existing(
        summary="Water Aloe",
        due=today,
        description="plant.aloe · water",
        status=TodoItemStatus.COMPLETED,
    )
    phone_calls = async_mock_service(hass, "notify", "mobile_app_pixel_8")
    entity_calls = async_mock_service(hass, "notify", "send_message")
    await _use_blueprint(
        hass,
        "plant_care_digest.yaml",
        {**inputs, "exclude_label": label.label_id},
    )

    await _run_digest(hass, freezer)

    message = "Water Aloe, Fertilize Aloe, Prune Monstera, Fill reservoir"
    uids = f"{water.uid},{fertilize.uid},{prune.uid},{reservoir.uid}"
    assert len(phone_calls) == 1
    assert phone_calls[0].data["message"] == message
    assert phone_calls[0].data["data"]["clickAction"] == "/todo"
    assert [a["action"] for a in phone_calls[0].data["data"]["actions"]] == [
        f"PLANT_CARE_DONE:{uids}",
        f"PLANT_CARE_SNOOZE:{uids}",
    ]
    assert [c.data["message"] for c in entity_calls] == [message]
    await _turn_off_automations(hass)


async def test_care_digest_sends_nothing_when_nothing_is_due(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, installed_blueprints
) -> None:
    todo_list, inputs = await _digest_setup(hass, freezer)
    _add_open(
        todo_list,
        summary="Water Aloe",
        due=dt_util.now().date() + timedelta(days=1),
        description="plant.aloe · water",
    )
    phone_calls = async_mock_service(hass, "notify", "mobile_app_pixel_8")
    entity_calls = async_mock_service(hass, "notify", "send_message")
    await _use_blueprint(hass, "plant_care_digest.yaml", inputs)

    await _run_digest(hass, freezer)

    assert phone_calls == []
    assert entity_calls == []
    await _turn_off_automations(hass)


async def test_care_digest_buttons_tick_off_and_snooze_open_tasks(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, installed_blueprints
) -> None:
    todo_list, inputs = await _digest_setup(hass, freezer)
    today = dt_util.now().date()
    water = _add_open(
        todo_list, summary="Water Aloe", due=today, description="plant.aloe · water"
    )
    prune = _add_open(
        todo_list,
        summary="Prune Monstera",
        due=today,
        description="plant.monstera · prune",
    )
    await _use_blueprint(hass, "plant_care_digest.yaml", inputs)

    hass.bus.async_fire(
        "mobile_app_notification_action",
        {"action": f"PLANT_CARE_SNOOZE:{prune.uid},gone-uid"},
    )
    await hass.async_block_till_done()
    hass.bus.async_fire(
        "mobile_app_notification_action", {"action": f"PLANT_CARE_DONE:{water.uid}"}
    )
    await hass.async_block_till_done()

    items = {item.uid: item for item in todo_list.todo_items}
    assert items[water.uid].status == TodoItemStatus.COMPLETED
    assert items[prune.uid].status == TodoItemStatus.NEEDS_ACTION
    assert items[prune.uid].due == today + timedelta(days=1)
    await _turn_off_automations(hass)
