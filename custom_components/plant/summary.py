"""The plant summary: home-wide counts of the plants and tasks that need attention.

The summary keeps no state of its own. It reads the plant entities' states and
the open items in the to-do lists they use.
"""

from __future__ import annotations

import logging
from dataclasses import asdict, dataclass, field
from datetime import date, datetime
from typing import Any

from homeassistant.components.sensor import SensorEntity, SensorStateClass
from homeassistant.components.todo import TodoItem, TodoItemStatus, TodoListEntity
from homeassistant.components.todo.const import DATA_COMPONENT as TODO_COMPONENT
from homeassistant.config_entries import SOURCE_SYSTEM, ConfigEntry
from homeassistant.const import (
    EVENT_STATE_CHANGED,
    STATE_UNAVAILABLE,
    Platform,
)
from homeassistant.core import (
    CALLBACK_TYPE,
    Event,
    EventStateChangedData,
    HomeAssistant,
    State,
    callback,
)
from homeassistant.helpers import discovery_flow
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.event import async_track_time_change
from homeassistant.helpers.update_coordinator import (
    CoordinatorEntity,
    DataUpdateCoordinator,
)
from homeassistant.util import dt as dt_util

from .care import MARKER_SEPARATOR
from .const import ATTR_CARE_TODO_LIST, ATTR_PROBLEMS, CARE_TYPES, DOMAIN

_LOGGER = logging.getLogger(__name__)

SUMMARY_UNIQUE_ID = "plant_summary"
SUMMARY_TITLE = "Plant summary"
SUMMARY_PLATFORMS = [Platform.SENSOR]
# Marker prefix of the custom tasks the cards let users add for a plant
TASK_PREFIX = "task:"

type PlantSummaryConfigEntry = ConfigEntry[PlantSummaryCoordinator]


def is_summary_entry(entry: ConfigEntry) -> bool:
    """True for the plant summary entry, False for a plant."""
    return entry.unique_id == SUMMARY_UNIQUE_ID


@callback
def async_ensure_summary_entry(hass: HomeAssistant) -> None:
    """Create the summary entry without asking, unless there is one (also disabled)."""
    for entry in hass.config_entries.async_entries(DOMAIN):
        if is_summary_entry(entry):
            return
    discovery_flow.async_create_flow(
        hass, DOMAIN, context={"source": SOURCE_SYSTEM}, data={}
    )


async def async_setup_summary_entry(
    hass: HomeAssistant, entry: PlantSummaryConfigEntry
) -> bool:
    """Set up the summary sensors."""
    coordinator = PlantSummaryCoordinator(hass, entry)
    entry.runtime_data = coordinator
    coordinator.async_start()
    await hass.config_entries.async_forward_entry_setups(entry, SUMMARY_PLATFORMS)
    return True


async def async_unload_summary_entry(
    hass: HomeAssistant, entry: PlantSummaryConfigEntry
) -> bool:
    """Unload the summary sensors."""
    return await hass.config_entries.async_unload_platforms(entry, SUMMARY_PLATFORMS)


@dataclass(frozen=True)
class SummaryData:
    """What the summary sensors show."""

    plants: list[dict[str, Any]] = field(default_factory=list)
    tasks: int = 0
    overdue_tasks: int = 0
    plants_with_problem: int = 0

    def as_dict(self) -> dict[str, Any]:
        """The data as plain values, for diagnostics."""
        return asdict(self)


@dataclass
class _Task:
    """One due item in one plant's list, with the care it is for."""

    care: str
    summary: str
    due: date | None


def _local_due_date(item: TodoItem) -> date | None:
    """The local date an item is due, or None when it has no due date."""
    if item.due is None:
        return None
    if isinstance(item.due, datetime):
        return dt_util.as_local(item.due).date()
    return item.due


def _cares_by_plant(item: TodoItem) -> dict[str, str]:
    """The plants an item is marked for, each with its care type or custom task."""
    cares = {}
    for line in (item.description or "").splitlines():
        entity_id, separator, care = line.strip().partition(MARKER_SEPARATOR)
        if not separator:
            continue
        if care in CARE_TYPES or care.startswith(TASK_PREFIX):
            cares[entity_id] = care
    return cares


def _problems(state: State) -> list[dict[str, str]]:
    problems = []
    for problem in state.attributes.get(ATTR_PROBLEMS) or []:
        problems.append(
            {"sensor_type": problem["sensor_type"], "status": problem["status"]}
        )
    return problems


def summarize(
    plant_states: list[State],
    items_by_list: dict[str, list[TodoItem]],
    today: date,
) -> SummaryData:
    """Count what needs attention; an item without a due date is due now."""
    tasks_by_plant: dict[str, list[_Task]] = {}
    due_items: set[tuple[str, str]] = set()
    overdue_items: set[tuple[str, str]] = set()
    for plant in plant_states:
        tasks_by_plant[plant.entity_id] = []
        todo_entity_id = plant.attributes.get(ATTR_CARE_TODO_LIST)
        if todo_entity_id is None:
            continue
        for item in items_by_list.get(todo_entity_id, []):
            if item.status != TodoItemStatus.NEEDS_ACTION:
                continue
            due = _local_due_date(item)
            if due is not None and due > today:
                continue
            care = _cares_by_plant(item).get(plant.entity_id)
            if care is None:
                continue
            tasks_by_plant[plant.entity_id].append(_Task(care, item.summary or "", due))
            due_items.add((todo_entity_id, item.uid))
            if due is not None and due < today:
                overdue_items.add((todo_entity_id, item.uid))

    plants = []
    plants_with_problem = 0
    for plant in sorted(plant_states, key=lambda state: state.name):
        problems = _problems(plant)
        if problems:
            plants_with_problem += 1
        tasks = tasks_by_plant[plant.entity_id]
        if not tasks and not problems:
            continue
        tasks.sort(key=lambda task: task.due or today)
        plants.append(
            {
                "entity_id": plant.entity_id,
                "name": plant.name,
                "tasks": [
                    {
                        "care": task.care,
                        "summary": task.summary,
                        "due": task.due.isoformat() if task.due else None,
                    }
                    for task in tasks
                ],
                "problems": problems,
            }
        )
    return SummaryData(
        plants=plants,
        tasks=len(due_items),
        overdue_tasks=len(overdue_items),
        plants_with_problem=plants_with_problem,
    )


class PlantSummaryCoordinator(DataUpdateCoordinator[SummaryData]):
    """Recomputes the summary when a plant or one of their to-do lists changes."""

    def __init__(self, hass: HomeAssistant, entry: PlantSummaryConfigEntry) -> None:
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=SUMMARY_TITLE,
            update_interval=None,
        )
        self._entry = entry
        # The to-do lists the plants use, also those not loaded right now
        self._lists: set[str] = set()
        # Per loaded list: the entity subscribed to and its unsubscribe
        self._subscriptions: dict[str, tuple[TodoListEntity, CALLBACK_TYPE]] = {}
        self._items: dict[str, list[TodoItem]] = {}

    @callback
    def async_start(self) -> None:
        """Listen for changes and compute the first summary."""
        self._entry.async_on_unload(
            self.hass.bus.async_listen(
                EVENT_STATE_CHANGED, self._async_state_changed, self._is_relevant
            )
        )
        # Due tomorrow turns into due today at midnight
        self._entry.async_on_unload(
            async_track_time_change(
                self.hass, self._async_new_day, hour=0, minute=0, second=0
            )
        )
        self._entry.async_on_unload(self._async_unsubscribe_all)
        self.async_recompute()

    async def _async_update_data(self) -> SummaryData:
        return self._summarize()

    @callback
    def async_recompute(self) -> None:
        """Recompute the summary and tell the sensors when it changed."""
        data = self._summarize()
        if data != self.data:
            self.async_set_updated_data(data)

    @callback
    def _summarize(self) -> SummaryData:
        plant_states = self._plant_states()
        self._async_sync_subscriptions(plant_states)
        return summarize(plant_states, self._items, dt_util.now().date())

    def _plant_states(self) -> list[State]:
        states = []
        for state in self.hass.states.async_all(DOMAIN):
            # A plant without sensors is unknown, but can still have care due
            if state.state == STATE_UNAVAILABLE:
                continue
            states.append(state)
        return states

    @callback
    def _is_relevant(self, event_data: EventStateChangedData) -> bool:
        entity_id = event_data["entity_id"]
        return entity_id.startswith(f"{DOMAIN}.") or entity_id in self._lists

    @callback
    def _async_state_changed(self, event: Event[EventStateChangedData]) -> None:
        self.async_recompute()

    @callback
    def _async_new_day(self, now: datetime) -> None:
        self.async_recompute()

    @callback
    def _async_sync_subscriptions(self, plant_states: list[State]) -> None:
        """Follow the item updates of exactly the to-do lists the plants use.

        A list that is reloaded is a new entity, so it is subscribed to again.
        """
        wanted = set()
        for state in plant_states:
            todo_entity_id = state.attributes.get(ATTR_CARE_TODO_LIST)
            if todo_entity_id is not None:
                wanted.add(todo_entity_id)
        self._lists = wanted
        component = self.hass.data.get(TODO_COMPONENT)
        for todo_entity_id in list(self._subscriptions):
            entity = None
            if component is not None:
                entity = component.get_entity(todo_entity_id)
            subscribed_entity = self._subscriptions[todo_entity_id][0]
            if todo_entity_id not in wanted or entity is not subscribed_entity:
                self._async_unsubscribe(todo_entity_id)
        if component is None:
            return
        for todo_entity_id in wanted - set(self._subscriptions):
            entity = component.get_entity(todo_entity_id)
            if entity is None:
                continue
            self._async_subscribe(todo_entity_id, entity)

    @callback
    def _async_subscribe(self, todo_entity_id: str, entity: TodoListEntity) -> None:
        @callback
        def _items_changed(_items: Any) -> None:
            # Read the entity: what listeners get differs between HA versions
            self._items[todo_entity_id] = list(entity.todo_items or [])
            self.async_recompute()

        unsubscribe = entity.async_subscribe_updates(_items_changed)
        self._subscriptions[todo_entity_id] = (entity, unsubscribe)
        self._items[todo_entity_id] = list(entity.todo_items or [])

    @callback
    def _async_unsubscribe(self, todo_entity_id: str) -> None:
        _entity, unsubscribe = self._subscriptions.pop(todo_entity_id)
        unsubscribe()
        self._items.pop(todo_entity_id, None)

    @callback
    def _async_unsubscribe_all(self) -> None:
        for todo_entity_id in list(self._subscriptions):
            self._async_unsubscribe(todo_entity_id)


@dataclass(frozen=True)
class _SummarySensorDescription:
    key: str
    icon: str


SUMMARY_SENSORS = (
    _SummarySensorDescription("plants_needing_attention", "mdi:sprout"),
    _SummarySensorDescription("tasks_needing_attention", "mdi:clipboard-check-outline"),
    _SummarySensorDescription("overdue_tasks", "mdi:clipboard-alert-outline"),
    _SummarySensorDescription("plants_with_problem", "mdi:alert-circle-outline"),
)


@callback
def async_add_summary_sensors(
    entry: PlantSummaryConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the summary sensors to the summary entry's device."""
    sensors = []
    for description in SUMMARY_SENSORS:
        sensors.append(PlantSummarySensor(entry, description))
    async_add_entities(sensors)


class PlantSummarySensor(CoordinatorEntity[PlantSummaryCoordinator], SensorEntity):
    """One count from the plant summary."""

    _attr_has_entity_name = True
    _attr_state_class = SensorStateClass.MEASUREMENT
    # The list can outgrow what the recorder stores per state
    _unrecorded_attributes = frozenset({"plants"})

    def __init__(
        self,
        entry: PlantSummaryConfigEntry,
        description: _SummarySensorDescription,
    ) -> None:
        super().__init__(entry.runtime_data)
        self._key = description.key
        self._attr_translation_key = description.key
        self._attr_icon = description.icon
        self._attr_unique_id = f"{entry.entry_id}-{description.key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            translation_key="summary",
            entry_type=DeviceEntryType.SERVICE,
        )

    @property
    def native_value(self) -> int:
        data = self.coordinator.data
        if self._key == "plants_needing_attention":
            return len(data.plants)
        if self._key == "tasks_needing_attention":
            return data.tasks
        if self._key == "overdue_tasks":
            return data.overdue_tasks
        if self._key == "plants_with_problem":
            return data.plants_with_problem
        raise ValueError(f"Unknown plant summary sensor {self._key}")

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        if self._key != "plants_needing_attention":
            return None
        return {"plants": self.coordinator.data.plants}
