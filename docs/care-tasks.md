# Care tasks

Plant Monitor can remind you to water, fertilize, repot and prune your plants, and it can tell when you have watered or fertilized by itself. This page explains how that works, from the overview down to the details.

- [The building blocks](#the-building-blocks)
- [Setting it up](#setting-it-up)
- [Sensor, schedule or nothing](#sensor-schedule-or-nothing)
- [When a task is due](#when-a-task-is-due)
- [How the plant sees that you watered or fertilized](#how-the-plant-sees-that-you-watered-or-fertilized)
- [Next watering forecast](#next-watering-forecast)
- [Fertilizing on a watering day](#fertilizing-on-a-watering-day)
- [Recording care yourself: `plant.mark_cared`](#recording-care-yourself-plantmark_cared)
- [Care events and triggers](#care-events-and-triggers)
- [The tasks in your to-do list](#the-tasks-in-your-to-do-list)
- [Which to-do lists work](#which-to-do-lists-work)
- [When you change the settings](#when-you-change-the-settings)
- [When the to-do list is gone or does not answer](#when-the-to-do-list-is-gone-or-does-not-answer)
- [Plant summary](#plant-summary)
- [Care digest blueprint](#care-digest-blueprint)
- [For card and integration developers](#for-card-and-integration-developers)

---

## The building blocks

Care is made of a few separate parts. Each one is useful on its own, and you can use as many or as few as you like.

**Care events** (always there). Every plant has four event entities: `event.<plant>_watered`, `event.<plant>_fertilized`, `event.<plant>_repotted` and `event.<plant>_pruned`. Each one fires when that kind of care happens, and remembers when it last did. This is how the plant knows when it was last watered. You don't need to set anything up.

**Triggers** (always there). The automation triggers `plant.watered`, `plant.fertilized`, `plant.repotted` and `plant.pruned` fire together with the care events. Use them to do something when a plant gets care, for example log it or turn off a reminder light.

**The to-do list** (optional). Choose a to-do list for the plant, and it adds tasks such as "Water Aloe" to it when care is due. When you tick a task off, the matching care event fires. Without a to-do list there are no tasks, but everything else still works.

**Next watering forecast** (with a moisture sensor). A sensor that tells when the soil will be dry, worked out from how fast it has been drying. It works with or without a to-do list. With a to-do list, it can also add the watering task a day early.

**Plant summary** (always there). One device for the whole home that counts the plants and tasks that need attention.

**Flower care card and agenda** (optional). Two dashboard cards that come with the flower card. The [care card](https://github.com/Olen/lovelace-flower-card#-flower-care-card) shows one plant's tasks, with **Done** and snooze buttons; the [agenda](https://github.com/Olen/lovelace-flower-card#️-flower-care-agenda) lists the tasks of all your plants.

What works without what:

| | No to-do list | With a to-do list |
|---|---|---|
| Care events and triggers | ✅ Fire when the sensors show watering or fertilizing, and when you use `plant.mark_cared` | ✅ Also fire when you tick a task off |
| Tasks ("Water Aloe") | ❌ | ✅ |
| Next watering forecast | ✅ With a moisture sensor | ✅ Can also add the watering task early |
| Plant summary | ✅ Counts plants with a problem | ✅ Also counts tasks that are due |
| Flower care card | ✅ Shows the forecast, when care was last given, and the advice | ✅ Also due dates, **Done** and snooze |
| Flower care agenda, care digest blueprint | ❌ | ✅ |

---

## Setting it up

**Settings** → **Devices & Services** → **Plant Monitor** → *your plant* → **Configure** → **Care tasks**.

| Field | Default | What it does |
|-------|---------|--------------|
| Use this to-do list | empty | The list the plant adds its tasks to. Leave it empty to turn care tasks off. |
| Or create a new list named | empty | Creates a new Local To-do list with this name and uses it. If a Local To-do list with that name already exists, that one is used. Fill in this field *or* the one above, not both. |
| Water every (days, 0 = off) | 0 | How often to water, when watering is on a schedule. |
| Fertilize every (days, 0 = off) | 0 | How often to fertilize, when fertilizing is on a schedule. |
| Repot every (days, 0 = off) | 0 | How often to repot. |
| Prune every (days, 0 = off) | 0 | How often to prune. |
| Add watering ahead of the predicted dry day (days, 0 = off) | 1 | How many days before the [forecast](#next-watering-forecast) dry day the watering task is added. Only used when the moisture sensor decides when to water. |

The intervals and the lead days can be from 0 to 730 days. Plants that use the same list share it. The **Configure** menu shows which list the plant uses, and so does the plant's `care_todo_list` attribute.

The form refuses a list that does not exist, or one that cannot hold care tasks (see [Which to-do lists work](#which-to-do-lists-work)). The error says what the list is missing.

The checkboxes **Use soil moisture as problem trigger** and **Use conductivity as problem trigger** are under **Configure** → **Plant properties**. They decide whether watering and fertilizing follow the sensor, as explained next.

---

## Sensor, schedule or nothing

Each of the four kinds of care works in one of three ways:

| | **The sensor decides** | **On a schedule** | **Nothing** |
|---|---|---|---|
| **When** | The plant has the sensor, and "Use … as problem trigger" is checked | The checkbox is unchecked (or there is no sensor), and an interval is set | The checkbox is unchecked and the interval is 0 |
| **Who adds the task** | The plant, when the soil is too dry or the conductivity too low | The plant, so that there is always one task waiting, due one interval after the last time | Nobody |
| **Who ticks it off** | The plant, when the sensor shows that you watered or fertilized | You, on the card or in the to-do list. The plant also ticks it off when the sensor shows that you watered or fertilized | — |
| **What you do** | Water or fertilize. The task goes away by itself | Do the job and press **Done**. The next task is added straight away | Nothing. The card still shows the care advice |

Watering follows the moisture sensor, and fertilizing the conductivity sensor. No sensor can tell when a plant was repotted or pruned, so those are always on a schedule or nothing.

If the checkbox is checked *and* an interval is set, the sensor decides and the interval is not used.

If you tick off a task the sensor would have closed, the plant counts that as care given. A new task is added the next time the reading drops too low, or when Home Assistant restarts and the reading is still too low.

---

## When a task is due

**The sensor decides.** When the soil gets too dry, the plant adds "Water Aloe" to the list, due today. With a moisture sensor, the [forecast](#next-watering-forecast) can add it a day or so earlier, due on the day the soil is expected to be dry.

The plant adds one task at a time. While "Water Aloe" is in the list and not ticked off, the plant does not add another one, and it does not change the due date of the one that is there. That holds even if a newer forecast says a different day. You can change the date yourself, or snooze it on the card.

**On a schedule.** The next task is due one interval after the care was last given. To find out when that was, the plant looks at two things and uses the later one:

- the plant's care event (`event.aloe_watered` and so on). It fires for every watering or fertilizing the plant sees or that you tick off, so it also covers care you gave while the plant used another list, care from before you chose a list, and care you recorded for an earlier day with [`plant.mark_cared`](#recording-care-yourself-plantmark_cared);
- the last time a task of that kind was ticked off in the list. That matters if the event has been reset, or if you ticked a task off while Home Assistant was not running.

If the care has never been recorded before, the first task is due one interval from today. The plant was most likely just set up and seen to.

Example: water every 7 days. You tick off "Water Aloe" on Monday 3 March. The plant adds a new "Water Aloe", due Monday 10 March.

---

## How the plant sees that you watered or fertilized

The plant watches its moisture and conductivity sensors all the time, whichever way you set it up and whether you use a to-do list or not. When the readings show that you watered, it counts that as a watering: it ticks off the "Water …" task if there is one, and the `watered` event fires. Fertilizing works the same way, with the conductivity sensor.

### Watering

The plant counts a watering when either of these happens:

- **The soil gets wetter:** the moisture is at least **10 points** higher than the lowest reading in the last **6 hours**. For example from 25% to 38%. A slow fill from below or through a wick counts too, as long as it gets there within 6 hours.
- **Dry soil is moist again:** the soil was too dry, is now clearly above the minimum again, and is at least **5 points** higher than its lowest reading while it was dry. This catches a fill that is too slow for the first rule.

Readings that keep climbing for up to 6 hours after a watering belong to the same watering. If you water in two goes, from 30% to 42% and then to 55%, that is one watering, not two.

What it can miss: a fill slower than 10 points in 6 hours while the soil is not too dry, and a second watering within 6 hours of the first (that is counted once).

The moisture grace period, if you set one, starts when the soil gets wetter by 10 points.

### Fertilizing

The plant counts a fertilizing when either of these happens:

- **The conductivity jumps:** at least **200 µS/cm** higher than the reading just before. Only two readings in a row are compared: many conductivity sensors climb that much over a warm morning, so a longer window would see fertilizing that never happened.
- **Low conductivity is fine again:** it was too low, is now within the limits, and is at least **100 µS/cm** higher than its lowest reading while it was low.

### Watering can close the fertilize task

Water brings the fertilizer in the soil back into contact with the sensor, so the conductivity often rises when you water. The plant may then count a fertilizing that never happened, and tick off "Fertilize Aloe".

That is usually right. Conductivity reads low in dry soil even when there is plenty of fertilizer in it. If the conductivity is within the limits once the soil is wet again, the soil most likely has enough fertilizer. What was wrong was the earlier "needs fertilizing", which came from dry soil. This is how the sensors work, and not something the plant can fix. To make it less likely, the plant only compares the conductivity with its limits while the soil is moist (next section).

### Conductivity is only judged in moist soil

> [!NOTE]
> New in 2026.12. Before, the conductivity status followed the sensor on every reading.

Conductivity falls as the soil dries. For a plant with a moisture sensor, the conductivity is therefore only compared with its limits while the moisture is at least **10 points** above the plant's minimum. In drier soil the conductivity status stays what it was until the soil is moist again. Plants without a moisture sensor are judged on every reading.

### After a restart

If the soil was too dry (or the conductivity too low) when Home Assistant stopped, and the first reading after the start is fine, the plant counts that as care given. You watered while Home Assistant was down.

### Units

The conductivity limits are in µS/cm. Readings in mS/cm or S/cm are converted to µS/cm, and a reading without a unit is taken as µS/cm. A sensor in any other unit is logged as an error, and the plant does not judge its conductivity until you replace the sensor.

---

## Next watering forecast

Every plant with a moisture sensor has a **Next watering** sensor, for example `sensor.monstera_next_watering`. It shows the date and time the soil is expected to reach the plant's minimum moisture.

After each watering, the plant draws a straight line through the moisture readings as the soil dries, and looks at where that line crosses the minimum. It uses the sensor's history from the recorder, at most the last 4 days, and never anything from before the last watering. If the soil is already at or below the minimum, the forecast is now.

The sensor is empty until it has something to go on: at least 12 hours of readings since the watering, at least three different values, and a falling line. It is also emptied right after each watering. It is worked out when Home Assistant starts, and after that at most once an hour when the moisture changes.

### Examples

In the charts, the bars are the readings, the sloped line is the line the plant draws, and the flat line is the plant's minimum moisture (20%). There are no bars after "now": that is the future. All three examples start with a watering on Monday at 08:00.

**A steady dry-down.** The soil dries about half a point an hour, and the sensor reports every hour (every 6th reading is shown).

```mermaid
xychart-beta
    title "Steady dry-down: dry on Wednesday about 20:00"
    x-axis ["Mon 08", "Mon 14", "Mon 20", "Tue 02", "Tue 08", "Tue 14", "Tue 20", "Wed 02", "Wed 08", "Wed 14", "Wed 20"]
    y-axis "Soil moisture (%)" 0 --> 60
    bar [50, 47, 44, 41, 38, 35, 32, 0, 0, 0, 0]
    line [50, 47, 44, 41, 38, 35, 32, 29, 26, 23, 20]
    line [20, 20, 20, 20, 20, 20, 20, 20, 20, 20, 20]
```

On Tuesday at 20:00 the forecast says Wednesday about 20:00, ± 2 hours. That is a reliable forecast, and the soil will be dry within a day (the default lead time), so the plant adds "Water Monstera", due Wednesday.

**A slow fill.** The pot drinks from a saucer, and the moisture climbs from 18% to 44% over 8 hours before it starts to dry.

```mermaid
xychart-beta
    title "Slow fill: dry on Wednesday about 16:00"
    x-axis ["Mon 08", "Mon 12", "Mon 16", "Mon 20", "Tue 00", "Tue 04", "Tue 08", "Tue 12", "Tue 16", "Tue 20", "Wed 00", "Wed 04", "Wed 08", "Wed 12", "Wed 16"]
    y-axis "Soil moisture (%)" 0 --> 60
    bar [18, 31, 44, 42, 40, 38, 36, 34, 32, 30, 28, 0, 0, 0, 0]
    line [18, 31, 44, 42, 40, 38, 36, 34, 32, 30, 28, 26, 24, 22, 20]
    line [20, 20, 20, 20, 20, 20, 20, 20, 20, 20, 20, 20, 20, 20, 20]
```

The plant starts its line at the highest reading (Monday 16:00), not at the watering. The hours of filling would otherwise make the soil look as if it dries much more slowly. The forecast says Wednesday about 16:00, ± 2 hours.

**A jumpy sensor.** The sensor reports every 6 hours, and its readings jump up and down by a few points.

```mermaid
xychart-beta
    title "Jumpy readings: not reliable"
    x-axis ["Mon 08", "Mon 14", "Mon 20", "Tue 02", "Tue 08", "Tue 14", "Tue 20", "Wed 02"]
    y-axis "Soil moisture (%)" 0 --> 60
    bar [48, 47, 43, 46, 40, 44, 38, 42]
    line [47, 46, 45, 44, 43, 42, 41, 40]
    line [20, 20, 20, 20, 20, 20, 20, 20]
```

The line still falls, so the sensor shows a time: next Monday evening. But the readings are so far from the line that the time could be off by a week either way. The forecast is not reliable (`confident: false`), so the plant does not add a task from it. The task is added when the soil actually gets too dry.

### Attributes

| Attribute | Meaning |
|-----------|---------|
| `readings` | How many points the line was drawn through (one per hour when the sensor reports more often) |
| `fit_error` | How far the readings are from the line, on average, in moisture points |
| `margin_hours` | The soil is expected to be dry at the forecast time, give or take this many hours |
| `confident` | `true` when the forecast is reliable enough to add the task early |

The plant counts a forecast as reliable when the margin is no more than the time the soil takes to dry 2 moisture points, or 3 hours, whichever is more. For a plant that dries 0.5 points an hour, that is ± 4 hours. A plant that dries slowly may be off by more hours than one that dries fast, but by about the same amount of moisture.

### Adding the watering task early

When the moisture sensor decides when to water and the plant has a to-do list, a reliable forecast can add "Water …" before the soil is dry. That happens once the forecast dry time is less than the **lead days** away (default 1 day), and the task is due on the forecast day. Set the lead days to 0 to turn this off.

- If "Water …" is already in the list, the plant leaves it alone.
- If you watered after the readings the forecast is based on, the forecast is out of date, and no task is added.
- When the soil gets too dry, the task is still added straight away, and a watering still ticks it off.

---

## Fertilizing on a watering day

If you add fertilizer when you water, it is handy to have both on the same day. So when fertilizing is on a schedule, the plant moves the "Fertilize …" task to the day you are going to water, if that day is close.

**Example.** Fertilize every 28 days. You last fertilized on 1 March, so the next "Fertilize Aloe" would be due on 29 March. "Water Aloe" is due on 27 March. That is 2 days before, so the plant moves "Fertilize Aloe" to 27 March, and you can do both at once.

If "Water Aloe" were due on 24 March instead, that is 5 days before. Too far: "Fertilize Aloe" stays on 29 March.

The rules:

- The watering day may be up to **3 days** before or after the fertilizing day.
- The watering day is the due date of the "Water …" task in the list (from the sensor or on a schedule), or the forecast dry day when the [forecast](#next-watering-forecast) is reliable. A watering task that is overdue counts as today.
- The fertilize task is never moved earlier than half the interval after the last fertilizing. With 28 days and 1 March, that is 15 March.
- A fertilize task that is already due today or overdue is not moved.
- A fertilize task you have moved or snoozed yourself is not moved again. The plant only moves the task while it is still on the date the plant gave it.
- If the plant has never been fertilized before, it only does this when it adds the first fertilize task.

The plant checks this when it adds the fertilize task, and again every time something changes in the to-do list.

---

## Recording care yourself: `plant.mark_cared`

This action records that a plant was watered, fertilized, repotted or pruned, today or on an earlier day. The flower care card uses it when you pick an earlier **Done on** date.

| Field | Required | Values |
|-------|----------|--------|
| `care` | yes | `water`, `fertilize`, `repot` or `prune` |
| `date` | no | `YYYY-MM-DD`, not in the future. Leave it out for today. |

Target one or more plants, or a device, area, floor or label.

```yaml
action: plant.mark_cared
target:
  entity_id: plant.monstera
data:
  care: water
  date: "2026-11-29"
```

What happens:

- "Water Monstera" is ticked off in the to-do list, if it is there.
- On a schedule, the next "Water Monstera" is added, due 29 November + the interval.
- When the sensor decides, no new task is added. The sensor adds the next one when the soil gets dry.
- `event.monstera_watered` fires, with `done: 2026-11-29`. This also works without a to-do list.

The to-do list itself will show that the task was completed today, when it was ticked off. A to-do list only lets the plant mark a task as completed, not say when, so the list cannot show the earlier date. The plant knows better: when it works out the next due date, it uses the date you gave.

The action is refused, with a message that says why, if the date is in the future, if an entity is not a plant that is set up, if the target contains no plant, or if the plant has just started after a restart and is not ready yet.

---

## Care events and triggers

Each plant has four event entities:

| Entity | Fires when |
|--------|------------|
| `event.<plant>_watered` | the plant was watered |
| `event.<plant>_fertilized` | the plant was fertilized |
| `event.<plant>_repotted` | the plant was repotted |
| `event.<plant>_pruned` | the plant was pruned |

An event fires when:

- the sensors show that you watered or fertilized (see [above](#how-the-plant-sees-that-you-watered-or-fertilized)),
- you tick off a task of that kind, on the card or in the to-do list, or
- you use `plant.mark_cared`.

Each watering fires one event. When the sensor shows a watering and there is a "Water …" task, the plant ticks the task off, and that is the event.

The state of the event entity is the time it last fired. Its `done` attribute is the day the care was given (`YYYY-MM-DD`): today when the sensor saw it, the day the task was ticked off, or the date you gave `plant.mark_cared`.

The `plant.watered`, `plant.fertilized`, `plant.repotted` and `plant.pruned` triggers fire on the same events, with `trigger.entity_id` set to the plant. You can also use the **Event received** trigger on the event entities, and the events show in the logbook.

If you disable an event entity, it does not fire, and neither does its trigger.

The event entities also keep the date the care was last given across restarts and when you move the plant to another to-do list.

---

## The tasks in your to-do list

The plant adds tasks like "Water Monstera", with a due date. To find its own tasks again, it writes a line in each task's description:

```
plant.monstera · water
```

That is the plant's entity_id, a space, a middle dot (`·`), a space, and the kind of care: `water`, `fertilize`, `repot` or `prune`. The plant only touches tasks with its own line, so several plants can share one list, and the list can hold your own tasks too. Leave that line in place when you edit a task. You can change the rest of the description and the task's name.

The task names are in the language of your Home Assistant server ("Water Monstera" in English). Tasks that are already in the list keep their names.

When you rename a plant, the tasks that are not done yet get the new name. If the entity_id changes, the line is updated in all the plant's tasks, done or not, so the history stays with the plant.

### Your own tasks

You can add your own tasks for a plant, such as "Fill reservoir", with a line like this:

```
plant.monstera · task:fill_reservoir
```

The plant leaves these alone: it never adds, ticks off or reschedules them. The [flower care card and agenda](https://github.com/Olen/lovelace-flower-card#extra-tasks), the [plant summary](#plant-summary) and the [care digest](#care-digest-blueprint) show them. A task can belong to several plants, with one line per plant.

#### Adding your own tasks with an automation

An automation can add these tasks for you. Put the line in the task's description, exactly as above. Some ideas:

- **Frost:** "Cover the pots" when the outdoor temperature drops below 2 °C.
- **Water tank:** "Fill reservoir" when a level sensor in the reservoir drops below 20 %.
- **Heat:** "Move into shade" when the forecast for tomorrow is above 30 °C.
- **Routine:** "Wipe the leaves" on the first of every month, or "Turn the pot" every Sunday.

For example, the frost task for two veranda pots:

```yaml
automation:
  - alias: "Plant task: cover the pots"
    triggers:
      - trigger: numeric_state
        entity_id: sensor.outdoor_temperature
        below: 2
    actions:
      - action: todo.add_item
        target:
          entity_id: todo.plants
        data:
          item: "Cover the pots"
          due_date: "{{ now().date() }}"
          description: |-
            plant.chili · task:cover_the_pots
            plant.basil · task:cover_the_pots
```

The automation adds a new task every time it runs, so pick a trigger that fires once per occasion (a `numeric_state` trigger only fires when the value crosses the limit). Tick the task off on the card or in the to-do list when it is done.

---

## Which to-do lists work

The plant has to be able to add tasks to the list, change them and remove them, with a description and a due date. Local To-do can do all of that. If a list cannot, the **Care tasks** form tells you what it is missing.

To know *when* a task was ticked off, the list also has to remember that. Local To-do, CalDAV, Google Tasks and iCloud do. With other lists, the plant uses the moment it saw the task ticked off.

---

## When you change the settings

| You | What happens to the tasks |
|-----|---------------------------|
| Turn care tasks off (empty list) | The plant's tasks that are not done yet are removed. Done tasks stay as history. |
| Choose another list | The tasks that are not done yet are removed from the old list, and the plant adds new ones to the new list. It still knows when each kind of care was last given (from the care events), so the new due dates follow on from that. Only care that has never been recorded before starts from today. |
| Change an interval | The waiting task moves by the difference. Change "every 7 days" to "every 10 days", and a task due 10 March moves to 13 March. |
| Check or uncheck a problem trigger, or change an interval to or from 0 | If that changes how the care works (sensor, schedule or nothing), the waiting task of that kind is removed, and the plant adds one the new way. |
| Change the lead days | Nothing moves. The next forecast uses the new value. |
| Rename the plant | Tasks that are not done yet get the new name. |
| Delete the plant | The plant's tasks that are not done yet are removed. Done tasks stay. |

---

## When the to-do list is gone or does not answer

- **The list is gone, or cannot hold care tasks.** A repair under **Settings** → **System** → **Repairs** tells you, and points to **Configure** → **Care tasks**. Choose another list there, or turn care tasks off. The repair goes away by itself when the list is back.
- **The list does not answer for a while**, for example a cloud list. That is not a repair. The plant logs one warning, keeps going, and logs once more when the list answers again.
- **The list is not ready yet when Home Assistant starts.** The plant picks it up as soon as it appears.

---

## Plant summary

When you set up your first plant, Plant Monitor also adds a **Plant summary** device. It has four sensors:

| Sensor | Counts |
|--------|--------|
| `sensor.plant_summary_plants_needing_attention` | Plants with a task due today or earlier, or a problem |
| `sensor.plant_summary_tasks_needing_attention` | Tasks due today or earlier |
| `sensor.plant_summary_overdue_tasks` | Tasks due before today |
| `sensor.plant_summary_plants_with_a_problem` | Plants with a problem |

The tasks are the plants' care tasks and [your own tasks](#your-own-tasks) in the plants' to-do lists. A task without a due date counts as due today. A task that belongs to several plants counts once.

A problem is what the plant's `problems` attribute lists: a reading outside its limits, with "Use … as problem trigger" checked.

**Plants needing attention** has a `plants` attribute with the details, one entry for each plant that needs attention, sorted by name:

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

The sensors update when a plant changes, when a task in one of the lists changes (also when you snooze it), and at midnight.

To turn the summary off, disable the **Plant summary** entry under **Settings** → **Devices & Services** → **Plant Monitor**. Deleting it does not help for long: it is added again the next time a plant is set up, for example at the next restart.

---

## Care digest blueprint

[![Import blueprint](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FOlen%2Fhomeassistant-plant%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fplant%2Fplant_care_digest.yaml)

**Plant care digest** sends one notification at the times you choose, listing the care tasks that are due, for example "Water Aloe, Fertilize Monstera, Fill reservoir". Nothing is sent when nothing is due.

| Input | Default | |
|-------|---------|---|
| Care task list | — | The to-do list your plants use |
| Times of day | 09:00 | One or more. Pick from the list or type one, such as 07:30 |
| Days ahead | 0 | Also list tasks due within this many days. 0 lists only tasks due today or overdue |
| Leave out plants with this label | — | A label on the plant or on its device |
| Phones | — | Phones with the Home Assistant app. They get **Done** and **Snooze 1 day** buttons |
| Other notification targets | — | Notification entities, such as a Telegram chat or persistent notifications. They get the message without buttons |
| Open when tapped | `/todo` | The dashboard path the phone opens |
| Texts | | The title and the button texts |

- The message lists the names of the tasks: the plants' care tasks and your own tasks. Other tasks in the list are left out. A task that belongs to several plants is listed once.
- **Done** ticks off the tasks in the message. **Snooze 1 day** moves them to tomorrow. The buttons only touch the tasks that were in the message and are still not done.
- The blueprint sends to a phone with `notify.mobile_app_<name>`, using the device name the app registered.

---

## For card and integration developers

The cards read a plant's care through the `plant/get_info` websocket command. It is described in [get_info.md](get_info.md).
