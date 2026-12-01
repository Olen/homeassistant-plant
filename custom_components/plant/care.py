"""Care tasks for a plant, kept in a Home Assistant to-do list.

The plant stores nothing itself: open items are reminders, completed items are
the history. Each item carries a marker line in its description so a plant can
find its own items in a shared list.
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import TYPE_CHECKING, Any

from homeassistant.components.todo.const import TodoListEntityFeature
from homeassistant.const import (
    ATTR_ENTITY_ID,
    ATTR_SUPPORTED_FEATURES,
    STATE_UNAVAILABLE,
    STATE_UNKNOWN,
)
from homeassistant.core import (
    Event,
    EventStateChangedData,
    HomeAssistant,
    State,
    callback,
)
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.event import async_track_state_change_event
from homeassistant.helpers.translation import async_get_translations
from homeassistant.util import dt as dt_util

from .const import (
    ATTR_CARE_DONE,
    CARE_FERTILIZE,
    CARE_MODE_INTERVAL,
    CARE_MODE_NONE,
    CARE_MODE_SENSOR,
    CARE_PRUNE,
    CARE_REPOT,
    CARE_TYPES,
    CARE_WATER,
    DATA_CARE_LISTS_FAILING,
    DEFAULT_WATER_LEAD_DAYS,
    DOMAIN,
    FERTILIZE_ON_WATERING_DAYS,
    FLOW_CARE_TODO,
    FLOW_FERTILIZE_INTERVAL,
    FLOW_PRUNE_INTERVAL,
    FLOW_REPOT_INTERVAL,
    FLOW_WATER_INTERVAL,
    FLOW_WATER_LEAD_DAYS,
    STATE_LOW,
)

if TYPE_CHECKING:
    from .event import PlantCareEvent

_LOGGER = logging.getLogger(__name__)

TODO_DOMAIN = "todo"
MARKER_SEPARATOR = " · "
STATUS_OPEN = "needs_action"
STATUS_COMPLETED = "completed"
# An event state may keep only milliseconds, so a report right after ticking
# an item off can read as slightly earlier
REPORT_TIME_SLACK = timedelta(seconds=1)


async def async_care_summaries(hass: HomeAssistant) -> dict[str, str]:
    """The item summary of each care type in the server language.

    Home Assistant fills in English for keys a language has not translated.
    """
    translations = await async_get_translations(
        hass, hass.config.language, "common", {DOMAIN}
    )
    summaries = {}
    for care in CARE_TYPES:
        summaries[care] = translations[f"component.{DOMAIN}.common.care_item_{care}"]
    return summaries


# What care tasks call on a list: add, tick off, rename and remove, with a
# marker in the description and a due date
REQUIRED_TODO_FEATURES = (
    TodoListEntityFeature.CREATE_TODO_ITEM,
    TodoListEntityFeature.UPDATE_TODO_ITEM,
    TodoListEntityFeature.DELETE_TODO_ITEM,
    TodoListEntityFeature.SET_DESCRIPTION_ON_ITEM,
    TodoListEntityFeature.SET_DUE_DATE_ON_ITEM,
)


def missing_todo_features(state: State) -> list[str]:
    """Names of the features care tasks need that this to-do list lacks."""
    supported = state.attributes.get(ATTR_SUPPORTED_FEATURES, 0)
    missing = []
    for feature in REQUIRED_TODO_FEATURES:
        if not supported & feature:
            missing.append(feature.name.lower())
    return missing


def _marker(plant_entity_id: str, care: str) -> str:
    """The description line that marks an item as one plant's care item."""
    return f"{plant_entity_id}{MARKER_SEPARATOR}{care}"


def care_of(item: dict[str, Any], plant_entity_id: str) -> str | None:
    """The care type of one of this plant's items, or None for anything else."""
    for line in item.get("description", "").splitlines():
        entity_id, separator, care = line.strip().partition(MARKER_SEPARATOR)
        if separator and entity_id == plant_entity_id and care in CARE_TYPES:
            return care
    return None


async def async_own_items(
    hass: HomeAssistant, todo_entity_id: str, plant_entity_id: str
) -> list[dict[str, Any]]:
    """One plant's items in a to-do list, each with its care type added."""
    response = await hass.services.async_call(
        TODO_DOMAIN,
        "get_items",
        {ATTR_ENTITY_ID: todo_entity_id},
        blocking=True,
        return_response=True,
    )
    own = []
    for item in response[todo_entity_id]["items"]:
        care = care_of(item, plant_entity_id)
        if care is not None:
            own.append({**item, "care": care})
    return own


async def async_remove_open_items(
    hass: HomeAssistant,
    todo_entity_id: str,
    plant_entity_id: str,
    cares: set[str] | None = None,
) -> None:
    """Remove one plant's open items, of all care types or just `cares`.

    Completed items stay as history.
    """
    items = await async_own_items(hass, todo_entity_id, plant_entity_id)
    uids = [
        item["uid"]
        for item in items
        if item["status"] == STATUS_OPEN and (cares is None or item["care"] in cares)
    ]
    if not uids:
        return
    await hass.services.async_call(
        TODO_DOMAIN,
        "remove_item",
        {ATTR_ENTITY_ID: todo_entity_id, "item": uids},
        blocking=True,
    )


INTERVAL_OPTIONS = {
    CARE_WATER: FLOW_WATER_INTERVAL,
    CARE_FERTILIZE: FLOW_FERTILIZE_INTERVAL,
    CARE_REPOT: FLOW_REPOT_INTERVAL,
    CARE_PRUNE: FLOW_PRUNE_INTERVAL,
}


@dataclass(frozen=True)
class CareSettings:
    """The options that care tasks are built from; a change needs a reload."""

    todo: str | None
    intervals: dict[str, int]
    # Days ahead of the predicted dry day the watering item is added; 0 = off
    water_lead_days: int = DEFAULT_WATER_LEAD_DAYS


def care_settings(options: Mapping[str, Any]) -> CareSettings:
    """Read the care options; an interval that is not set counts as 0."""
    intervals = {}
    for care, option in INTERVAL_OPTIONS.items():
        intervals[care] = int(options.get(option, 0))
    return CareSettings(
        todo=options.get(FLOW_CARE_TODO),
        intervals=intervals,
        water_lead_days=int(options.get(FLOW_WATER_LEAD_DAYS, DEFAULT_WATER_LEAD_DAYS)),
    )


def _care_mode(interval: int, has_sensor: bool, trigger: bool) -> str:
    if has_sensor and trigger:
        return CARE_MODE_SENSOR
    if interval > 0:
        return CARE_MODE_INTERVAL
    return CARE_MODE_NONE


def care_modes(
    settings: CareSettings,
    moisture_sensor: bool,
    conductivity_sensor: bool,
    moisture_trigger: bool,
    conductivity_trigger: bool,
) -> dict[str, str]:
    """How each care type is tracked: by its sensor, by interval, or not at all."""
    intervals = settings.intervals
    return {
        CARE_WATER: _care_mode(
            intervals[CARE_WATER], moisture_sensor, moisture_trigger
        ),
        CARE_FERTILIZE: _care_mode(
            intervals[CARE_FERTILIZE], conductivity_sensor, conductivity_trigger
        ),
        CARE_REPOT: _care_mode(intervals[CARE_REPOT], False, False),
        CARE_PRUNE: _care_mode(intervals[CARE_PRUNE], False, False),
    }


def _due_date(due: str) -> date:
    """The local date of a to-do item's due date or due time."""
    if len(due) == len("YYYY-MM-DD"):
        return date.fromisoformat(due)
    return dt_util.as_local(datetime.fromisoformat(due)).date()


def _completed_date(item: dict[str, Any]) -> date | None:
    """The local date a completed item was done, if the list records it."""
    if "completed" not in item:
        return None
    return dt_util.as_local(datetime.fromisoformat(item["completed"])).date()


def last_reported(
    hass: HomeAssistant, event_entity_id: str
) -> tuple[datetime, date] | None:
    """When a care event entity last reported, and the day the care was done."""
    state = hass.states.get(event_entity_id)
    if state is None or state.state in (STATE_UNKNOWN, STATE_UNAVAILABLE):
        return None
    reported_at = datetime.fromisoformat(state.state)
    done = state.attributes.get(ATTR_CARE_DONE)
    if done is None:
        # Reported before the event carried the date
        return reported_at, dt_util.as_local(reported_at).date()
    return reported_at, date.fromisoformat(done)


def is_new_care_event(old: State | None, new: State | None, event_type: str) -> bool:
    """True when the care entity just reported `event_type`.

    A restore at startup (no old state) or coming back from unavailable is not
    a new event.
    """
    if old is None or new is None:
        return False
    if old.state == STATE_UNAVAILABLE or new.state == old.state:
        return False
    return new.attributes.get("event_type") == event_type


class CareTasks:
    """Keep one plant's care items in a to-do list and report completed care."""

    def __init__(
        self,
        hass: HomeAssistant,
        plant_entity_id: str,
        plant_name: Callable[[], str],
        todo_entity_id: str,
        intervals: dict[str, int],
        modes: dict[str, str],
        care_events: dict[str, PlantCareEvent],
        moisture_status: Callable[[], str | None],
        conductivity_status: Callable[[], str | None],
        predicted_watering: Callable[[], date | None],
    ) -> None:
        self._hass = hass
        self._predicted_watering = predicted_watering
        self._moisture_status = moisture_status
        self._conductivity_status = conductivity_status
        self._plant_entity_id = plant_entity_id
        self._plant_name = plant_name
        self._todo_entity_id = todo_entity_id
        self._intervals = intervals
        self._modes = modes
        self._care_events = care_events
        # Item summary per care type, in the server language; set by async_start
        self._summaries: dict[str, str] = {}
        # uid -> care type of our items that were open at the last look
        self._open_items: dict[str, str] = {}
        # Open items whose care was reported while the list failed; ticking them
        # off on recovery is not new care
        self._reported_uids: set[str] = set()
        # Care reported before the first read, when the open items were not known
        self._reported_before_first_read: set[str] = set()
        self._lock = asyncio.Lock()
        self._unsubscribe: list[Callable[[], None]] = []
        # Set by async_stop; queued work checks it under the lock and does nothing
        self._stopped = False
        # True once the list has been read; until then every change retries the start
        self._started = False
        # True while the list fails; the first failure of an outage is a warning
        self._list_failing = False
        # Set before the sync task starts: it may run its first steps at once
        self._syncing = False
        # A list change during a sync asks for one more sync afterwards
        self._sync_again = False

    async def async_start(self) -> None:
        """Follow the list and the plant's name, then read the list.

        A list that cannot be read yet is read when it next changes state.
        """
        async with self._lock:
            # Sensor callbacks that come in meanwhile wait here for the summaries
            self._summaries = await async_care_summaries(self._hass)
        if self._stopped:
            return
        self._unsubscribe = [
            async_track_state_change_event(
                self._hass, [self._todo_entity_id], self._todo_changed
            ),
            async_track_state_change_event(
                self._hass, [self._plant_entity_id], self._plant_changed
            ),
        ]
        await self._async_sync_once()

    async def _async_match_sensors(self) -> None:
        """Bring the list up to date with what happened while we were not reading it.

        That is before the first read, or while the list was failing. Sensors
        that went low get an item. An item is ticked off only for care that was
        detected and reported meanwhile, never for an OK status alone: an item
        can be open while the soil is still fine. A status still restored from
        before a restart reads as None; the plant then catches up on its first
        live reading.
        """
        for care in self._reported_before_first_read:
            self._mark_open_as_reported(care)
        self._reported_before_first_read = set()
        for care in (CARE_WATER, CARE_FERTILIZE):
            if self._care_reported_for_an_open_item(care):
                await self._async_complete_open(care)
        if self._moisture_status() == STATE_LOW:
            await self.async_moisture_low()
        if self._conductivity_status() == STATE_LOW:
            await self.async_conductivity_low()

    def _care_reported_for_an_open_item(self, care: str) -> bool:
        """True when care was reported for an item the list could not tick off then."""
        return any(self._open_items.get(uid) == care for uid in self._reported_uids)

    @property
    def todo_entity_id(self) -> str:
        """The to-do list this plant's care items live in."""
        return self._todo_entity_id

    @property
    def working(self) -> bool:
        """True while the list answers; false before the first read and in an outage."""
        return self._started and not self._list_failing

    @property
    def modes(self) -> dict[str, str]:
        """How each care type is tracked."""
        return self._modes

    @property
    def intervals(self) -> dict[str, int]:
        """Days between care of each type, for the types tracked by interval."""
        return self._intervals

    async def async_remove_open_items(self, cares: set[str] | None = None) -> None:
        """Remove this plant's open items, of all care types or just `cares`.

        Completed items stay as history.
        """
        async with self._lock:
            await async_remove_open_items(
                self._hass, self._todo_entity_id, self._plant_entity_id, cares
            )

    async def async_shift_open_items(self, shift_days: dict[str, int]) -> None:
        """Move the due date of open items by a number of days per care type."""
        async with self._lock:
            items = await self._async_own_items()
            for item in items:
                days = shift_days.get(item["care"])
                if not days or item["status"] != STATUS_OPEN or not item.get("due"):
                    continue
                due = _due_date(item["due"]) + timedelta(days=days)
                await self._hass.services.async_call(
                    TODO_DOMAIN,
                    "update_item",
                    {
                        ATTR_ENTITY_ID: self._todo_entity_id,
                        "item": item["uid"],
                        "due_date": due,
                    },
                    blocking=True,
                )

    @callback
    def async_stop(self) -> None:
        """Stop following the list and the plant, and drop work still queued.

        async_remove_open_items and async_shift_open_items still work afterwards,
        for cleaning up.
        """
        self._stopped = True
        for unsubscribe in self._unsubscribe:
            unsubscribe()
        self._unsubscribe = []
        if self._list_failing:
            # Let the next outage be warned about by the plants still running
            self._warned_lists().discard(self._todo_entity_id)

    async def async_move_items(self, new_plant_entity_id: str) -> None:
        """Point all of this plant's items at its new entity_id."""
        async with self._lock:
            items = await self._async_own_items()
            for item in items:
                description = item["description"].replace(
                    self._marker(item["care"]),
                    _marker(new_plant_entity_id, item["care"]),
                )
                await self._hass.services.async_call(
                    TODO_DOMAIN,
                    "update_item",
                    {
                        ATTR_ENTITY_ID: self._todo_entity_id,
                        "item": item["uid"],
                        "description": description,
                    },
                    blocking=True,
                )
            self._plant_entity_id = new_plant_entity_id

    async def async_moisture_low(self) -> None:
        """Add a watering item unless one is already open; only in sensor mode."""
        await self._async_add_unless_open(CARE_WATER, dt_util.now().date())

    async def async_water_predicted(self, due: date, since: datetime) -> None:
        """Add a watering item due on the predicted day unless one is already open.

        Only in sensor mode. An open item keeps its date, whatever a later
        prediction says, and a watering at or after `since` (the forecast's
        first reading) means this dry-down was already taken care of.
        """
        await self._async_add_unless_open(CARE_WATER, due, watered_since=since)

    async def async_conductivity_low(self) -> None:
        """Add a fertilize item unless one is already open; only in sensor mode."""
        await self._async_add_unless_open(CARE_FERTILIZE, dt_util.now().date())

    async def _async_add_unless_open(
        self, care: str, due: date, watered_since: datetime | None = None
    ) -> None:
        """Add an item due on `due` unless one is open; only in sensor mode.

        With `watered_since`, a watering at or after it leaves nothing to add.
        """
        if self._modes[care] != CARE_MODE_SENSOR:
            return
        async with self._lock:
            if self._stopped:
                return
            try:
                items = await self._async_own_items()
                if self._open_of(items, care):
                    return
                if watered_since is not None:
                    last_watered = self._last_watered(items)
                    if last_watered is not None and last_watered >= watered_since:
                        return
                await self._async_add(care, due)
            except HomeAssistantError as err:
                self._note_list_error(f"add a {care} item", err)
                return
            self._note_list_ok()

    def _last_watered(self, items: list[dict[str, Any]]) -> datetime | None:
        """The newest watering: a ticked-off item, or the reported event.

        The event also covers lists that keep no completion time.
        """
        times = []
        for item in items:
            if item["care"] != CARE_WATER or item["status"] != STATUS_COMPLETED:
                continue
            if "completed" in item:
                times.append(datetime.fromisoformat(item["completed"]))
        reported = self._care_events[CARE_WATER].last_reported
        if reported is not None:
            times.append(reported)
        return max(times) if times else None

    async def async_fertilized(self) -> None:
        """Tick off the open fertilize item, or report the fertilizing directly."""
        await self._async_care_detected(CARE_FERTILIZE)

    async def async_watered(self) -> None:
        """Tick off the open watering item, or report the watering directly."""
        await self._async_care_detected(CARE_WATER)

    async def _async_care_detected(self, care: str) -> None:
        completed = await self._async_complete_open(care)
        if completed > 0 or self._stopped:
            return
        if self._list_failing:
            self._remember_reported(care)
        self._care_events[care].report()

    def _remember_reported(self, care: str) -> None:
        """Remember care reported while the list could not tick off its items."""
        if not self._started:
            self._reported_before_first_read.add(care)
        self._mark_open_as_reported(care)

    def _mark_open_as_reported(self, care: str) -> None:
        """Remember that the care of these open items is reported already."""
        for uid, open_care in self._open_items.items():
            if open_care == care:
                self._reported_uids.add(uid)

    async def async_mark_cared(self, care: str, done: date) -> None:
        """Record care given on `done`: tick off its open items and plan the next.

        The event carries `done`; the list's completion time stays when the
        item was ticked off, as lists do not take one.
        """
        async with self._lock:
            if not self._stopped:
                try:
                    await self._async_complete_and_plan(care, done)
                except HomeAssistantError as err:
                    self._note_list_error(f"mark {care} as done", err)
                    self._remember_reported(care)
                else:
                    self._note_list_ok()
            self._care_events[care].report(done)

    async def _async_complete_and_plan(self, care: str, done: date) -> None:
        """Tick off the open items of one care type and plan the next from `done`."""
        items = await self._async_own_items()
        for item in self._open_of(items, care):
            await self._hass.services.async_call(
                TODO_DOMAIN,
                "update_item",
                {
                    ATTR_ENTITY_ID: self._todo_entity_id,
                    "item": item["uid"],
                    "status": STATUS_COMPLETED,
                },
                blocking=True,
            )
            # Reported here with its date, so the sync that follows must not
            self._open_items.pop(item["uid"], None)
        if self._modes[care] == CARE_MODE_INTERVAL:
            await self._async_add(care, self._next_due(items, care, done))

    async def _async_complete_open(self, care: str) -> int:
        """Tick off this plant's open items of one care type; return how many."""
        completed = 0
        async with self._lock:
            if self._stopped:
                return 0
            try:
                items = await self._async_own_items()
                for item in self._open_of(items, care):
                    # The list change that follows reports the care event
                    await self._hass.services.async_call(
                        TODO_DOMAIN,
                        "update_item",
                        {
                            ATTR_ENTITY_ID: self._todo_entity_id,
                            "item": item["uid"],
                            "status": STATUS_COMPLETED,
                        },
                        blocking=True,
                    )
                    completed += 1
            except HomeAssistantError as err:
                self._note_list_error(f"tick off {care}", err)
                return completed
            self._note_list_ok()
        return completed

    @callback
    def _todo_changed(self, event: Event[EventStateChangedData]) -> None:
        if self._syncing:
            self._sync_again = True
            return
        self._syncing = True
        self._hass.async_create_task(self._async_sync_until_settled())

    async def _async_sync_until_settled(self) -> None:
        """Sync once per burst of list changes, and once more if it changed meanwhile."""
        try:
            self._sync_again = True
            while self._sync_again:
                self._sync_again = False
                await self._async_sync_once()
        finally:
            self._syncing = False

    async def _async_sync_once(self) -> None:
        """Read the list and plan interval items.

        The first read, and the first after a failure, also match sensor items
        to the sensors, which may have changed meanwhile.
        """
        catch_up = not self._started or self._list_failing
        try:
            await self._async_sync(report_completed=self._started)
        except HomeAssistantError as err:
            self._note_list_error("read", err)
            return
        if self._stopped:
            return
        self._started = True
        self._note_list_ok()
        if catch_up:
            # A failure here keeps the outage open, so the next read tries again
            await self._async_match_sensors()

    @callback
    def _plant_changed(self, event: Event[EventStateChangedData]) -> None:
        old_state = event.data["old_state"]
        new_state = event.data["new_state"]
        if old_state is None or new_state is None:
            return
        if old_state.name == new_state.name:
            return
        self._hass.async_create_task(self._async_rename_open_items())

    async def _async_rename_open_items(self) -> None:
        """Give open items the plant's current name; completed ones keep theirs."""
        async with self._lock:
            if self._stopped:
                return
            try:
                items = await self._async_own_items()
                for item in items:
                    if item["status"] != STATUS_OPEN:
                        continue
                    summary = self._summary(item["care"])
                    if item["summary"] == summary:
                        continue
                    await self._hass.services.async_call(
                        TODO_DOMAIN,
                        "update_item",
                        {
                            ATTR_ENTITY_ID: self._todo_entity_id,
                            "item": item["uid"],
                            "rename": summary,
                        },
                        blocking=True,
                    )
            except HomeAssistantError as err:
                self._note_list_error("rename items", err)
                return
            self._note_list_ok()

    def _note_list_error(self, what: str, err: HomeAssistantError) -> None:
        """Log a failing list once per outage, for all plants that share it."""
        warned_lists = self._warned_lists()
        if self._list_failing or self._todo_entity_id in warned_lists:
            self._list_failing = True
            _LOGGER.debug(
                "Still cannot %s for %s in %s: %s",
                what,
                self._plant_entity_id,
                self._todo_entity_id,
                err,
            )
            return
        self._list_failing = True
        warned_lists.add(self._todo_entity_id)
        if self._started:
            _LOGGER.warning(
                "Could not %s for %s in to-do list %s: %s",
                what,
                self._plant_entity_id,
                self._todo_entity_id,
                err,
            )
        else:
            _LOGGER.warning(
                "Care tasks for %s are waiting for to-do list %s: %s",
                self._plant_entity_id,
                self._todo_entity_id,
                err,
            )

    def _note_list_ok(self) -> None:
        """Close an outage: the list answered again."""
        if not self._list_failing:
            return
        self._list_failing = False
        warned_lists = self._warned_lists()
        if self._todo_entity_id not in warned_lists:
            return
        warned_lists.discard(self._todo_entity_id)
        _LOGGER.info("To-do list %s works again", self._todo_entity_id)

    def _warned_lists(self) -> set[str]:
        """The lists whose outage was logged, shared by all plants."""
        domain_data = self._hass.data.setdefault(DOMAIN, {})
        return domain_data.setdefault(DATA_CARE_LISTS_FAILING, set())

    async def async_wait_idle(self) -> None:
        """Wait for list work that is already running; call after async_stop."""
        async with self._lock:
            return

    async def _async_sync(self, report_completed: bool) -> None:
        """Report items completed since the last look, then plan interval items."""
        async with self._lock:
            if self._stopped:
                return
            items = await self._async_own_items()
            by_uid = {item["uid"]: item for item in items}
            just_completed = set()
            if report_completed:
                for uid, care in self._open_items.items():
                    item = by_uid.get(uid)
                    if item is None or item["status"] != STATUS_COMPLETED:
                        continue
                    just_completed.add(care)
                    if uid not in self._reported_uids:
                        self._care_events[care].report(_completed_date(item))
            self._open_items = {
                item["uid"]: item["care"]
                for item in items
                if item["status"] == STATUS_OPEN
            }
            self._reported_uids &= set(self._open_items)
            await self._async_plan_interval_items(items, just_completed)
            await self._async_align_fertilize(items)

    async def _async_plan_interval_items(
        self, items: list[dict[str, Any]], just_completed: set[str]
    ) -> None:
        """Make sure every care type tracked by interval has an open item.

        The next item is due one interval after the care was last done; a
        care never done counts from today, as the plant was most likely just
        set up and seen to. Fertilizing may move onto a nearby watering day.
        """
        today = dt_util.now().date()
        for care in self._intervals:
            if self._modes[care] != CARE_MODE_INTERVAL or self._open_of(items, care):
                continue
            last_done = self._last_done(items, care, just_completed)
            if last_done is None:
                last_done = today
            await self._async_add(care, self._next_due(items, care, last_done))

    def _next_due(
        self, items: list[dict[str, Any]], care: str, last_done: date
    ) -> date:
        """One interval after `last_done`; fertilizing may move onto a watering day."""
        due = last_done + timedelta(days=self._intervals[care])
        if care == CARE_FERTILIZE:
            return self._on_watering_day(items, last_done, due)
        return due

    def _on_watering_day(
        self, items: list[dict[str, Any]], last_fertilized: date, due: date
    ) -> date:
        """The next watering day if it is close to `due`, else `due`.

        The fertilizer usually goes in the water. The item never moves to
        before half the interval has passed, and not once it is due.
        """
        today = dt_util.now().date()
        water_day = self._next_water_day(items)
        if water_day is None or due <= today:
            return due
        if abs((water_day - due).days) > FERTILIZE_ON_WATERING_DAYS:
            return due
        half_interval = (self._intervals[CARE_FERTILIZE] + 1) // 2
        if water_day < last_fertilized + timedelta(days=half_interval):
            return due
        return water_day

    def _next_water_day(self, items: list[dict[str, Any]]) -> date | None:
        """The next day the plant gets water: an open item or a sure forecast."""
        days = []
        for item in self._open_of(items, CARE_WATER):
            if item.get("due"):
                days.append(_due_date(item["due"]))
        predicted = self._predicted_watering()
        if predicted is not None:
            days.append(predicted)
        if not days:
            return None
        # An overdue watering happens today at the earliest
        return max(min(days), dt_util.now().date())

    async def _async_align_fertilize(self, items: list[dict[str, Any]]) -> None:
        """Move a planned fertilize item onto a watering day that came up since.

        Only an item still on its planned day moves, so one moved by hand
        stays put. A plant never fertilized has no planned day to compare with.
        """
        if self._modes[CARE_FERTILIZE] != CARE_MODE_INTERVAL:
            return
        open_items = self._open_of(items, CARE_FERTILIZE)
        if len(open_items) != 1 or not open_items[0].get("due"):
            return
        item = open_items[0]
        last_fertilized = self._last_done(items, CARE_FERTILIZE, set())
        if last_fertilized is None:
            return
        planned = last_fertilized + timedelta(days=self._intervals[CARE_FERTILIZE])
        if _due_date(item["due"]) != planned:
            return
        due = self._on_watering_day(items, last_fertilized, planned)
        if due == planned:
            return
        await self._hass.services.async_call(
            TODO_DOMAIN,
            "update_item",
            {
                ATTR_ENTITY_ID: self._todo_entity_id,
                "item": item["uid"],
                "due_date": due,
            },
            blocking=True,
        )

    def _last_done(
        self, items: list[dict[str, Any]], care: str, just_completed: set[str]
    ) -> date | None:
        """When this care was last done, by the later of the list's newest tick-off
        and the care event, which carries backdated days and other lists' care."""
        completed = self._last_completed_time(items, care)
        if care in just_completed:
            # The event fired for this very item; its completion time is better
            if completed is None:
                # Lists without a completion time: we just saw it happen
                return dt_util.now().date()
            return dt_util.as_local(completed).date()
        reported = self._last_reported(care)
        if reported is None:
            if completed is None:
                return None
            return dt_util.as_local(completed).date()
        reported_at, done = reported
        if completed is None or reported_at + REPORT_TIME_SLACK >= completed:
            # The event is the latest word, also when it was given an earlier day
            return done
        return dt_util.as_local(completed).date()

    def _last_reported(self, care: str) -> tuple[datetime, date] | None:
        """When the event entity last reported this care, and the day it was done."""
        return last_reported(self._hass, self._care_events[care].entity_id)

    async def async_progress(self) -> dict[str, dict[str, Any]]:
        """Per care type, the day it was last done and this plant's open items."""
        items = await self._async_own_items()
        last_done = {}
        open_items = {}
        for care in CARE_TYPES:
            day = self._last_done(items, care, set())
            last_done[care] = day.isoformat() if day is not None else None
            open_items[care] = [
                {"uid": item["uid"], "due": item.get("due")}
                for item in self._open_of(items, care)
            ]
        return {"last_done": last_done, "open_items": open_items}

    def _summary(self, care: str) -> str:
        return self._summaries[care].format(name=self._plant_name())

    async def _async_add(self, care: str, due: date) -> None:
        summary = self._summary(care)
        _LOGGER.debug("Adding '%s' due %s to %s", summary, due, self._todo_entity_id)
        await self._hass.services.async_call(
            TODO_DOMAIN,
            "add_item",
            {
                ATTR_ENTITY_ID: self._todo_entity_id,
                "item": summary,
                "due_date": due,
                "description": self._marker(care),
            },
            blocking=True,
        )

    async def _async_own_items(self) -> list[dict[str, Any]]:
        """This plant's items in the list, each with its care type added."""
        return await async_own_items(
            self._hass, self._todo_entity_id, self._plant_entity_id
        )

    def _marker(self, care: str) -> str:
        return _marker(self._plant_entity_id, care)

    @staticmethod
    def _open_of(items: list[dict[str, Any]], care: str) -> list[dict[str, Any]]:
        return [
            item
            for item in items
            if item["care"] == care and item["status"] == STATUS_OPEN
        ]

    @staticmethod
    def _last_completed_time(items: list[dict[str, Any]], care: str) -> datetime | None:
        """When the newest completed item of this care type was ticked off."""
        times = []
        for item in items:
            if item["care"] != care or item["status"] != STATUS_COMPLETED:
                continue
            if "completed" in item:
                times.append(datetime.fromisoformat(item["completed"]))
        return max(times) if times else None
