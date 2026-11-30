# `plant/get_info`

The websocket command the cards use to read one plant.

```json
{"type": "plant/get_info", "entity_id": "plant.monstera"}
```

The answer is `{"result": {...}}`. It is `{}` while the plant is still being set up.

## Readings

One key per reading the plant has a working sensor for (`temperature`, `illuminance`,
`moisture`, `conductivity`, `humidity`, `co2`, `soil_temperature`, `dli`, `dli_24h`,
`vpd`), each `{max, min, current, icon, unit_of_measurement, sensor}`.

## `care`

| Key | Value |
|-----|-------|
| `todo_list` | The to-do list the care items are in, only while it answers; else `null` |
| `todo_list_configured` | The list chosen in the options, working or not; `null` without care tasks |
| `modes` | Per care type: `sensor`, `interval` or `none` |
| `intervals` | Per care type: days between care, `0` when not set |
| `events` | Per care type: the entity_id of its care event entity |
| `next_watering` | The entity_id of the next-watering sensor; `null` without a moisture sensor |
| `marker_separator` | The text between plant and care type in an item's description marker |
| `last_done` | Per care type: the local day (`YYYY-MM-DD`) the care was last given, or `null` |
| `open_items` | Per care type: this plant's open items, `[{uid, due}]`, or `null` |

The care types are `water`, `fertilize`, `repot` and `prune`; every per-type value has all four.

`last_done` is the later of the list's newest ticked-off item and the care event entity,
so it also covers care recorded without a list, on another list, or with an earlier
day through `plant.mark_cared`.

`open_items` is `null` when the plant has no working list to read (no list chosen,
the list is gone, or it does not answer). Otherwise it holds the items in list order:
`uid` is the to-do item's uid, `due` is the item's due date (`YYYY-MM-DD`) or due time
(ISO 8601) as the list gives it, or `null` when the item has none.

Fetch again when the to-do list changes state: the answer reads the list each time.
