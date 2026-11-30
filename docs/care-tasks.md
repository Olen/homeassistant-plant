# Care tasks: reference

This page has the details behind the [Care Tasks](../README.md#-care-tasks) and
[Plant Summary](../README.md#-plant-summary) sections of the README: every option,
the rules the plant uses to notice care, the forecast, and the entities and actions
you can use in automations.

- [Options](#options)
- [How each care type is tracked](#how-each-care-type-is-tracked)
- [Due dates](#due-dates)
- [Noticing care](#noticing-care)
- [Next watering forecast](#next-watering-forecast)
- [Fertilizing on a watering day](#fertilizing-on-a-watering-day)
- [Recording care: `plant.mark_cared`](#recording-care-plantmark_cared)
- [Care events and triggers](#care-events-and-triggers)
- [The items in the to-do list](#the-items-in-the-to-do-list)
- [Which to-do lists work](#which-to-do-lists-work)
- [When settings change](#when-settings-change)
- [Repairs and outages](#repairs-and-outages)
- [Plant summary](#plant-summary)
- [Care digest blueprint](#care-digest-blueprint)
- [For card and integration developers](#for-card-and-integration-developers)

---

## Options

**Settings** → **Devices & Services** → **Plant Monitor** → *your plant* → **Configure** → **Care tasks**.

| Field | Default | What it does |
|-------|---------|--------------|
| Use this to-do list | empty | The list the plant keeps its items in. Empty switches care tasks off. |
| Or create a new list named | empty | Creates a new Local To-do list with this name and uses it. If a Local To-do list with that name already exists, that one is used. Fill in this field *or* the one above, not both. |
| Water every (days, 0 = off) | 0 | Watering interval. |
| Fertilize every (days, 0 = off) | 0 | Fertilizing interval. |
| Repot every (days, 0 = off) | 0 | Repotting interval. |
| Prune every (days, 0 = off) | 0 | Pruning interval. |
| Add watering ahead of the predicted dry day (days, 0 = off) | 1 | With a moisture sensor in sensor mode: how many days ahead of the [forecast](#next-watering-forecast) dry day the watering item is added. |

Intervals and lead days go from 0 to 730 days. The **Configure** menu shows which list the plant uses, and so does the plant's `care_todo_list` attribute.

The form refuses a list that does not exist, or one that lacks something care items need (see [Which to-do lists work](#which-to-do-lists-work)); the error names what is missing.

The checkboxes **Use soil moisture as problem trigger** and **Use conductivity as problem trigger** are under **Configure** → **Plant properties**. They decide whether watering and fertilizing follow the sensor (see below).

## How each care type is tracked

Each care type is in one of three modes:

| Mode | When | What happens |
|------|------|--------------|
| `sensor` | The plant has the sensor **and** its "Use … as problem trigger" box is checked | The sensor opens an item when the soil is too dry (water) or the conductivity too low (fertilize), and closes it when it sees the care. |
| `interval` | Not in sensor mode, and the interval is more than 0 | There is always one open item, due one interval after the care was last done. |
| `none` | Neither | No items. Care the plant notices is still recorded on its [care event](#care-events-and-triggers). |

Watering uses the moisture sensor, fertilizing the conductivity sensor. Repotting and pruning have no sensor, so they are either `interval` or `none`.

If both apply (box checked *and* an interval set), sensor mode wins and the interval is not used.

Without a to-do list nothing is planned in any mode, but care is still noticed and recorded.

## Due dates

**Sensor mode.** An item opened because the soil is dry (or the conductivity low) is due today. A watering item opened from the forecast is due on the predicted dry day. An open item keeps its date: the plant does not add a second one, and it does not move the one that is there.

**Interval mode.** The next item is due one interval after the care was last done. "Last done" is the later of:

- the newest completed item of that care type in the list (by its completion time), and
- the plant's care event for that care type, which also covers care recorded without a list, on another list, or for an earlier day with [`plant.mark_cared`](#recording-care-plantmark_cared).

A care type that was never recorded counts from today, so the first item is due one interval from now: the plant was most likely just set up and seen to.

The plant plans the next item as soon as one is ticked off, when it starts, and whenever it reads the list again.

## Noticing care

The plant watches its sensors for signs of care in every mode, with or without a to-do list. What it notices is recorded on the care event entity, and ticks off the open item of that type if there is one.

### Watering

A watering is either of these:

- **A rise:** soil moisture at least **10 points** above the lowest reading in the last **6 hours**. A slow fill (wick, bottom watering) counts as long as it gets there within 6 hours.
- **A soak out of dry:** the soil was too dry, is no longer too dry (it has cleared the minimum by the hysteresis band), and is at least **5 points** above the lowest reading while it was dry. This catches a fill slower than 10 points in 6 hours, a reading or two later.

After a watering the 6-hour window starts over, and readings that keep climbing within 6 hours belong to the same watering. Two pours (30 → 42 → 55) give one watering, not two.

The plant keeps these readings in memory only. The newest reading from before the window always counts, so a sensor that reports rarely, or only on change, still compares with its previous value.

A rise also starts the moisture grace period, if one is set.

What is missed: a fill slower than 10 points in 6 hours while the soil is not too dry, and a second watering within 6 hours that only adds to the first (it is recorded once).

### Fertilizing

A fertilizing is either of these:

- **A rise:** conductivity at least **200 µS/cm** above the previous reading. Only consecutive readings are compared, because many conductivity sensors are not temperature-compensated and can climb that much over a warm morning.
- **A rise out of low:** the conductivity was too low, is no longer too low, and is at least **100 µS/cm** above the lowest reading while it was low.

Conductivity often rises together with moisture when you water, so a watering can also be recorded as a fertilizing.

### After a restart

If the plant was too dry (or too low on conductivity) when Home Assistant stopped, and the first reading after the start is no longer dry, that counts as care. The open item is ticked off.

### Conductivity is judged in moist soil only

Conductivity falls as the soil dries, so a drying pot can read "conductivity low" without needing fertilizer. The plant therefore only compares conductivity with its limits while the soil moisture is at least **10 points** above the plant's minimum moisture. In drier soil the conductivity status stays where it was. Plants without a moisture sensor are judged on every reading.

### Units

The conductivity limits are in µS/cm. Readings in mS/cm or S/cm are converted to µS/cm first, and a reading without a unit is taken as µS/cm. A source sensor in a unit that is not a conductivity unit is logged as an error, and the plant does not judge its conductivity until the sensor is replaced.

## Next watering forecast

Every plant with a moisture sensor has a **Next watering** sensor, for example `sensor.monstera_next_watering`. It is a timestamp: when the soil is expected to reach the plant's minimum moisture. It works with or without a to-do list.

How it is worked out:

- The plant reads the moisture sensor's history from the recorder, at most the last 4 days and never from before the last watering.
- It starts at the highest point after the watering (by hourly means, so a single high reading is not taken for it). A slow fill that is still rising when the watering is noticed does not flatten the line.
- It draws a straight line through the readings as the soil dries (hourly means where a sensor reports more often than once an hour), and extends it to the minimum moisture.
- If the soil is already at or below the minimum, the forecast is now.

The sensor has no value until there is a clear dry-down: at least 12 hours of readings since the watering, with at least three different values, and a falling line. Right after a watering it is cleared. It is worked out when Home Assistant starts, and then at most once an hour when the moisture changes. It needs the recorder.

### Attributes

| Attribute | Meaning |
|-----------|---------|
| `readings` | How many points the line was drawn through |
| `fit_error` | How far the readings scatter around the line, in moisture points |
| `margin_hours` | The dry time is the forecast ± this many hours |
| `confident` | `true` when the forecast is reliable enough to plan by |

The margin comes from the scatter around the line, the sensor's own rounding (whole percent, for example), and how far ahead the line is extended. A forecast is **confident** when the margin is no wider than the time the soil takes to dry 2 moisture points, or 3 hours, whichever is more. So a plant that dries slowly may be off by more hours than one that dries fast, but by about the same amount of moisture.

### Adding the watering ahead of time

In sensor mode, with a to-do list, a confident forecast that falls within the **lead days** (default 1) opens the watering item early, due on the predicted day. Set lead days to 0 to turn this off.

- An open watering item keeps its date, whatever a later forecast says.
- If the plant was watered after the forecast's first reading, the forecast is out of date and opens nothing.
- Dry soil still opens the item at once, and a watering still closes it.

## Fertilizing on a watering day

Fertilizer usually goes in the watering can. So when fertilizing is on an interval, the fertilize item moves onto the next watering day if that day is within **3 days** of it, before or after.

- The next watering day is the earliest open watering item (on an interval or from the sensor), or the confident forecast. An overdue watering counts as today.
- The item never moves to earlier than half the interval (rounded up) after the last fertilizing.
- An item that is already due does not move.
- Only an item still on its planned day (last fertilized + interval) moves. An item you moved or snoozed yourself stays where you put it.
- A plant that was never fertilized is lined up only when its first item is planned.

This is checked when the item is planned and whenever the plant reads its list. The 3-day window is fixed.

## Recording care: `plant.mark_cared`

Records that a plant was watered, fertilized, repotted or pruned, today or on an earlier day. The flower care card uses it when you pick an earlier **Done on** date.

| Field | Required | Values |
|-------|----------|--------|
| `care` | yes | `water`, `fertilize`, `repot` or `prune` |
| `date` | no | `YYYY-MM-DD`, not in the future. Empty means today. |

Target one or more plants directly, or a device, area, floor or label.

```yaml
action: plant.mark_cared
target:
  entity_id: plant.monstera
data:
  care: water
  date: "2026-11-29"
```

What it does:

- Ticks off the plant's open items of that care type.
- In interval mode, adds the next item, due `date` + interval.
- In sensor mode, adds nothing; the sensor opens the next one.
- Fires the care event (here `event.monstera_watered`) with `done: 2026-11-29`. This also works without a to-do list.

The to-do list's own completion time is the moment the item was ticked off, since a to-do list does not take another one. The plant counts from the event's day instead whenever the event came after the list's last tick-off.

The action is refused, with a message saying why, for a date in the future, an entity that is not a plant that is set up, a target that contains no plant, and a plant whose care tasks are still starting just after a restart.

## Care events and triggers

Each plant has four event entities:

| Entity | Event type |
|--------|------------|
| `event.<plant>_watered` | `watered` |
| `event.<plant>_fertilized` | `fertilized` |
| `event.<plant>_repotted` | `repotted` |
| `event.<plant>_pruned` | `pruned` |

The state is when the care was last recorded. The `done` attribute is the day it was given (`YYYY-MM-DD`): today for care the plant noticed, the item's completion day for an item ticked off in the list, or the day given to `plant.mark_cared`.

An event is recorded when:

- the plant notices the care from its sensors (watering and fertilizing),
- one of the plant's items of that type is ticked off, on the card or in the list, or
- `plant.mark_cared` is called.

Each care is recorded once: when the plant notices a watering, it ticks the open item off and that tick-off is the event.

The `plant.watered`, `plant.fertilized`, `plant.repotted` and `plant.pruned` triggers fire on the same events. `trigger.entity_id` is the plant. You can also use the **Event received** trigger on the event entities, and the events show in the logbook.

A disabled event entity records nothing, so its trigger does not fire either.

The care event is also how the plant remembers when care was last done. It survives a restart and a change of to-do list.

## The items in the to-do list

The plant adds items such as "Water Monstera", with a due date and a line in the description that says which plant and care type it is:

```
plant.monstera · water
```

The separator is a space, a middle dot (`·`) and a space. The care type is `water`, `fertilize`, `repot` or `prune`. The plant only looks at items with its own line, so plants can share a list with each other and with your own items. Leave that line in place when you edit an item; the rest of the description and the summary are yours to change.

The summary is in the language of your Home Assistant server ("Water {name}" in English). Items that already exist keep their summary.

When you rename a plant, its open items get the new name. If the entity_id changes, the line is rewritten in all of the plant's items, open and completed, so the history stays with the plant.

### Your own tasks

Lines with `task:` are your own tasks, for example a reservoir to fill:

```
plant.monstera · task:fill_reservoir
```

The plant ignores them: it never adds, ticks off or plans these. The [flower care card and agenda](https://github.com/Olen/lovelace-flower-card#extra-tasks), the [plant summary](#plant-summary) and the [care digest](#care-digest-blueprint) show them. An item can belong to several plants, with one line per plant.

## Which to-do lists work

The list must let the plant add, change and remove items, with a description and a due date. Local To-do does all of this. When a list cannot, the **Care tasks** form says what it lacks.

To know *when* an item was ticked off, the list also has to keep a completion time. Local To-do, CalDAV, Google Tasks and iCloud do. With other lists, the plant counts from the moment it saw the item ticked off.

## When settings change

| Change | What happens to the items |
|--------|---------------------------|
| Switch care tasks off (empty list) | The plant's open items are removed. Completed items stay. |
| Pick another list | The open items in the old list are removed; the new list gets new ones. When the care was last done is carried over by the care event entities, so the new items count from the newer of that and the new list's own history. Only a care never recorded counts from today. |
| Change an interval | The open item of that care type moves by the difference, so it keeps the day it was planned from. |
| Check or uncheck a problem trigger, or set an interval to or from 0 | That care type's open items are removed; the new mode plans its own. |
| Change the lead days | Nothing moves; the next forecast uses the new value. |
| Rename the plant | Open items get the new name; a new entity_id is written into all items. |
| Delete the plant | Its open items are removed. Completed items stay. |

## Repairs and outages

- **The list is gone or cannot hold care items.** A repair under **Settings** → **System** → **Repairs** says so and points to **Configure** → **Care tasks**, where you pick another list or switch care tasks off. It goes away by itself once the list is back.
- **The list is unavailable for a while** (a cloud list that does not answer, for example). That is an outage, not a repair: the plant logs one warning, keeps running, and logs once more when the list answers again.
- **The list is not there yet when Home Assistant starts.** The plant picks it up when it appears, without a reload.

## Plant summary

A **Plant summary** device is created by itself when the first plant is set up. It has four sensors:

| Sensor | Counts |
|--------|--------|
| `sensor.plant_summary_plants_needing_attention` | Plants with an open task due today or earlier, or an active problem |
| `sensor.plant_summary_tasks_needing_attention` | Open tasks due today or earlier |
| `sensor.plant_summary_overdue_tasks` | Open tasks due before today |
| `sensor.plant_summary_plants_with_a_problem` | Plants with an active problem |

Tasks are the plants' care items and [your own tasks](#your-own-tasks) in the plants' to-do lists. An item without a due date counts as due now. An item shared by several plants counts as one task.

An active problem is what the plant's `problems` attribute lists: a reading out of range with its problem trigger switched on.

The details are in the `plants` attribute of **Plants needing attention**, one entry per plant that needs attention, sorted by name:

```yaml
plants:
  - entity_id: plant.monstera
    name: Monstera
    tasks:
      - care: water
        summary: Water Monstera
        due: "2026-11-30"
      - care: task:fill_reservoir
        summary: Fill reservoir
        due: null
    problems:
      - sensor_type: moisture
        status: Low
```

This attribute is not stored in the history, as it can get long.

The sensors update when a plant changes, when an item in one of the lists changes (also a snooze), and at midnight.

To turn the summary off, disable the **Plant summary** entry under **Settings** → **Devices & Services** → **Plant Monitor**. Deleting it does not help for long: it is created again the next time a plant is set up, for example at the next restart.

## Care digest blueprint

[![Import blueprint](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FOlen%2Fhomeassistant-plant%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fplant%2Fplant_care_digest.yaml)

**Plant care digest** sends one notification at the times you choose, listing the care tasks that are due, for example "Water Aloe, Fertilize Monstera, Fill reservoir". Nothing is sent when nothing is due.

| Input | Default | |
|-------|---------|---|
| Care task list | — | The to-do list your plants use |
| Times of day | 09:00 | One or more; pick from the list or type one, such as 07:30 |
| Days ahead | 0 | Also list tasks due within this many days. 0 = due today or overdue |
| Leave out plants with this label | — | A label on the plant or on its device |
| Phones | — | Phones with the Home Assistant app. They get **Done** and **Snooze 1 day** buttons |
| Other notification targets | — | Notification entities, such as a Telegram chat or persistent notifications. They get the message without buttons |
| Open when tapped | `/todo` | The dashboard path the phone opens |
| Texts | | Title and button texts |

- The message lists the items' own summaries: the plant's care items and your own `task:` items. Other items in the list are left out. An item shared by several plants is listed once.
- **Done** ticks off the listed tasks; **Snooze 1 day** moves them to tomorrow. The buttons only act on the tasks that were in the notification and are still open.
- The phone's notify action is `notify.mobile_app_<name>`, from the device name the app registered.

## For card and integration developers

The cards read a plant's care state through the `plant/get_info` websocket command. Its contract is in [get_info.md](get_info.md).
