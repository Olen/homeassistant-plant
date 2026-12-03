# 🌱 Plant Monitor for Home Assistant

[![HACS Custom](https://img.shields.io/badge/HACS-Custom-41BDF5.svg?style=for-the-badge)](https://github.com/hacs/integration)
[![GitHub Release](https://img.shields.io/github/v/release/Olen/homeassistant-plant?style=for-the-badge)](https://github.com/Olen/homeassistant-plant/releases)

A comprehensive plant monitoring integration for Home Assistant that treats each plant as a **device** with its own sensors, thresholds, and health tracking. Automatically fetches species data from [OpenPlantbook](https://open.plantbook.io/docs.html) to configure optimal growing conditions.

> [!WARNING]
> This integration is **not** compatible with the original built-in plant integration in Home Assistant.

> [!NOTE]
> **Plant Monitor requires Home Assistant 2026.8 or newer.** On older Home Assistant versions, use Plant Monitor 2026.11.2, the last release that supports them.

---

## 📑 Table of Contents

- [🌱 Plant Monitor for Home Assistant](#-plant-monitor-for-home-assistant)
  - [🌿 Overview](#-overview)
  - [📦 Installation](#-installation)
  - [🔧 Setup \& Configuration](#-setup--configuration)
  - [🌡️ Sensors \& Thresholds](#️-sensors--thresholds)
  - [☀️ Daily Light Integral (DLI)](#️-daily-light-integral-dli)
  - [💧 Vapour Pressure Deficit (VPD)](#-vapour-pressure-deficit-vpd)
  - [🖼️ Plant Images](#️-plant-images)
  - [⚠️ Problem Reports](#️-problem-reports)
  - [🔔 Automations: Triggers \& Conditions](#-automations-triggers--conditions)
  - [🔄 Replacing Sensors](#-replacing-sensors)
  - [✅ Care Tasks (preview)](#-care-tasks-preview)
  - [🌻 OpenPlantbook Integration](#-openplantbook-integration)
  - [🃏 Lovelace Card](#-lovelace-card)
  - [💡 Tips & Tricks](TIPS.md)
  - [🔍 Missing Sensor in Dropdown?](MISSING_SENSORS.md)
  - [❓ FAQ](#-faq)
  - [☕ Support](#-support)

---

## 🌿 Overview

Each plant is a **device** in Home Assistant, grouping all its related entities together:

![Plant device overview](https://user-images.githubusercontent.com/203184/184302443-9d9fb1f2-4b2a-48bb-a479-1cd3a6e634af.png)

**Key features:**

- 🖥️ **UI-based setup** — guided multi-step config flow with optional OpenPlantbook search
- 📊 **Per-plant thresholds** — each threshold is its own entity, adjustable from the UI or via automations
- 🌤️ **Daily Light Integral** — automatic DLI calculation from illuminance sensors
- 💧 **Vapour Pressure Deficit** — automatic VPD calculation from temperature + humidity
- 🔄 **Live updates** — change sensors, thresholds, species, or images without restarting HA
- 🚨 **Problem detection** — configurable per-sensor problem triggers
- 🔌 **Auto-disable** — sensors without a source entity are automatically disabled

---

## 📦 Installation

### 1. Install OpenPlantbook *(optional but recommended)*

The [OpenPlantbook integration](https://github.com/Olen/home-assistant-openplantbook) automatically fetches species data, thresholds, and images. Without it, you must set all thresholds manually.

- Install from HACS or manually
- Register at [open.plantbook.io](https://open.plantbook.io/) (free)
- Add your `client_id` and `secret` in the integration config
- Test with the `openplantbook.search` action

### 2. Install Plant Monitor

#### Via the Marketplace (HACS before Home Assistant 2026.11)

[![Open your Home Assistant instance and open this repository in the Marketplace.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=Olen&repository=homeassistant-plant&category=integration)

1. Select the button above, or add [this repo](https://github.com/Olen/homeassistant-plant) as a custom repository with type **Integration**
2. Click **Install** in the "Home Assistant Plant" repository. From Home Assistant 2026.11, the Marketplace asks you to confirm that it replaces the built-in `plant` integration
3. Restart Home Assistant

#### Manual Installation

1. Copy `custom_components/plant/` to your `<config>/custom_components/` directory
2. Restart Home Assistant

After restart, add plants via **Settings** → **Devices & Services** → **Add Integration** → **Plant Monitor**.

The [Flower Card](https://github.com/Olen/lovelace-flower-card/) comes with Plant Monitor. If you installed it separately before, Home Assistant shows a repair asking you to remove that copy.

---

## 🔧 Setup & Configuration

The config flow guides you through plant setup in four steps:

### Step 1: Name & Species

Enter a name for your plant. Optionally enter a species to search OpenPlantbook.

- If OpenPlantbook is installed and a species is entered, the flow proceeds to species selection
- If no species is entered (or OpenPlantbook is not installed), the flow skips to sensor selection

### Step 2: Select Species *(OpenPlantbook only)*

If OpenPlantbook found matches, select the correct species from a dropdown list. You can also re-search with a different term if the initial results aren't right.

If the wrong species was selected, you can go back and search again.

### Step 3: Select Sensors

Choose which physical sensors to associate with your plant. All sensors are optional and can be added or changed later. Available sensor types:

| Sensor | Device Class | Description |
|--------|-------------|-------------|
| 🌡️ Temperature | `temperature` | Air temperature |
| 💧 Soil moisture | `moisture` | Soil water content |
| ⚡ Conductivity | `conductivity` | Soil nutrient level |
| ☀️ Illuminance | `illuminance` | Light level |
| 💨 Air humidity | `humidity` | Air moisture |
| 🫧 CO2 | `carbon_dioxide` | CO2 concentration |
| 🌡️ Soil temperature | `temperature` | Soil temperature |

**Fill sensors from device** — if one device reports several of these measurements (a soil probe, a multi-sensor), pick it in the top field. The form reloads with every matching empty field filled in, and you can still change any of them by hand. Fields you already filled in yourself are left alone.

Matching is by device class, so the device must report the correct one. A device class with more than one candidate entity is left blank rather than guessed. Temperature is the exception: a temperature entity whose name or id mentions "soil" goes to soil temperature, and a single remaining one goes to (air) temperature.

> [!TIP]
> Sensors without a source entity are automatically disabled. You can add or replace sensors at any time after setup.

### Step 4: Set Limits

Configure min/max thresholds for each sensor type. If OpenPlantbook data is available, thresholds are pre-filled automatically. Only thresholds for sensor types selected in the previous step are shown (if no sensors were selected, all thresholds are displayed).

You can also set a custom image URL and display species name on this page.

---

## 🌡️ Sensors & Thresholds

All thresholds are their own entities and can be changed from the UI or by automations and scripts. Changes take effect immediately — no restart needed.

![Threshold entities](https://user-images.githubusercontent.com/203184/184302654-dd1f46ec-d645-4d95-b25d-7202faa944cc.png) ![Threshold config](https://user-images.githubusercontent.com/203184/184302847-8e593300-2c68-49f3-803c-8a3f5323f7f8.png)

- 🌡️ Max/min temperature adapts to your HA unit of measurement (°C or °F)
- Threshold values update automatically if you change your HA temperature units

---

## ☀️ Daily Light Integral (DLI)

A **Daily Light Integral** sensor is automatically created for each plant, measuring the total photosynthetically active light received per day.

![DLI sensor](https://user-images.githubusercontent.com/203184/183286314-91382bf5-7767-4f50-bf58-673c63282c1c.png)

See [Wikipedia: Daily Light Integral](https://en.wikipedia.org/wiki/Daily_light_integral) for background.

### Configurable Lux-to-PPFD Conversion

The DLI calculation converts illuminance (lux) to PPFD. The default factor (`0.0185`) is optimized for sunlight, but different light sources need different factors. Adjust it per plant using the **Lux to PPFD factor** entity.

For technical details on the DLI calculation pipeline, conversion factors, troubleshooting low readings, and the optional rolling 24-hour sensor, see **[DLI.md](DLI.md)**.

---

## 💧 Vapour Pressure Deficit (VPD)

A **VPD sensor** is automatically created when a plant has both a **temperature** and **humidity** sensor configured. VPD measures the "drying power" of the air — how aggressively it pulls moisture from leaf surfaces. It is calculated using the [Tetens formula](https://en.wikipedia.org/wiki/Vapour-pressure_deficit):

```
SVP = 0.6108 × e^((17.27 × T) / (T + 237.3))
VPD = SVP × (1 - RH / 100)
```

### Default Thresholds

| Threshold | Default | Meaning |
|-----------|---------|---------|
| Minimum | 0.4 kPa | Below this the air is too humid — risk of fungal disease |
| Maximum | 1.6 kPa | Above this plants may close stomata and stop growing |

### Practical Considerations

> [!NOTE]
> **VPD is primarily useful for greenhouses and controlled growing environments.** The default thresholds come from agricultural science where humidity is actively managed (typically 50–80% RH).
>
> A typical heated indoor environment — especially in winter — often has humidity around 20–35%, which produces VPD values of 1.5–2.5 kPa. This *is* genuinely stressful for most plants (it's why greenhouses exist), but it is also completely normal for a living room. Most houseplants tolerate it, even if it's not optimal.
>
> For this reason, **the VPD problem trigger is disabled by default**. You can enable it in the plant's options if you want VPD to affect the plant's ok/problem state — this is most useful if you are actively managing humidity (e.g. in a greenhouse, grow tent, or terrarium).

### Enabling VPD Problem Trigger

1. Go to **Settings → Devices & Services → Plant Monitor**
2. Select your plant
3. Click **Configure → Plant properties**
4. Enable **"Use VPD as problem trigger"**

---

## 🖼️ Plant Images

The plant image can be set in several ways:

### From OpenPlantbook *(automatic)*

If the species is found in OpenPlantbook, the image URL is fetched automatically. The integration validates that the URL is accessible before using it. If the OpenPlantbook integration is configured to download images, the downloaded files are stored in `config/www/images/plants/` by default and referenced as `/local/images/plants/`.

### Custom Images

You can override the image with your own. Supported formats:

| Format | Example |
|--------|---------|
| **HTTP/HTTPS URL** | `https://example.com/my-plant.jpg` |
| **Local `/www/` folder** | `/local/images/plants/my-plant.jpg` (file at `config/www/images/plants/my-plant.jpg`) |
| **Media Source** | `media-source://media_source/local/plants/my-plant.jpg` |

> [!NOTE]
> - Paths are **case-sensitive** — the filename must match exactly
> - Only `media_source/local/` is supported for media source URLs
> - Media source URLs require a compatible Lovelace card (like the [Flower Card](https://github.com/Olen/lovelace-flower-card/))

---

## ⚠️ Problem Reports

By default, any sensor reading outside its configured threshold triggers a **"problem"** state on the plant. You can enable or disable problem triggers per sensor type.

Configure via **Settings** → **Devices & Services** → **Plant Monitor** → *Your Plant* → **Configure** → **Plant properties**.

Four of the checkboxes also steer [care tasks](#-care-tasks-preview) and the plant-care card:

| Checkbox | Checked | Unchecked |
|----------|---------|-----------|
| Use soil moisture as problem trigger | Moisture problems are raised. Water items are opened and closed by the moisture sensor (the sensor closing an item records `watered`). No «Done» button on the plant-care card. | No moisture problems are raised. Watering follows the watering interval (if set). A watering is either detected by the moisture sensor (if there is one) or recorded when you press «Done» on the plant-care card. |
| Use conductivity as problem trigger | Conductivity problems are raised. Fertilize items are opened and closed by the conductivity sensor (the sensor closing an item records `fertilized`). No «Done» button on the plant-care card. | No conductivity problems are raised. Fertilizing follows the fertilize interval (if set). A fertilizing is either detected by the conductivity sensor (if there is one) or recorded when you press «Done» on the plant-care card. |
| Use illuminance as problem trigger | Light problems, which turn the card's Light & soil row red. No care items. | No light problem from illuminance, so the card shows no warning. |
| Use daily light integral (DLI) as problem trigger | Light problems, which turn the card's Light & soil row red. No care items. | No light problem from DLI, so the card shows no warning. |

- A checked trigger wins over an interval for the same care type.
- Changing a checkbox removes that care type's open items; the new mode plans its own.
- Uncheck a trigger when you don't trust that sensor.

> [!NOTE]
> Disabling a trigger only removes that sensor from the plant's ok/problem calculation — it does **not** stop the sensor being evaluated. Each `*_status` attribute (e.g. `illuminance_status: Low`) always reflects the latest reading against the plant's thresholds regardless of its trigger, and is `null` only when no value is available (sensor missing or unavailable). Use the **`problems`** attribute — which lists only sensors that are out of range *and* have their trigger enabled — as the source of truth for active problems.

<!-- TODO: screenshot of the plant_properties form showing trigger toggles -->

### Hysteresis

All threshold checks include a **hysteresis band** equal to 5% of the threshold being crossed (capped so it never exceeds 5% of the min–max range). This prevents rapid flapping between OK and PROBLEM when a sensor value hovers near a threshold.

A plant enters PROBLEM when a value crosses a threshold, but does not return to OK until the value clears that threshold by the band amount. For example, with moisture min=20 (band = 20 × 5% = 1.0):

- Moisture drops below 20% — enters PROBLEM
- Moisture rises to 20.5% — **stays in PROBLEM** (not yet past min + band = 21%)
- Moisture rises to 22% — clears to OK

The band is relative to each threshold, so the margin stays proportional whether a value is near the min or the max. No configuration is needed — hysteresis is always active.

> [!NOTE]
> When a sensor becomes unavailable, the hysteresis state resets. The next valid reading is evaluated fresh against the thresholds.

---

## 🔔 Automations: Triggers & Conditions

**Home Assistant 2026.7+.** That release introduced purpose-specific triggers and conditions — reusable automation building blocks that an integration registers under its own domain. Plant Monitor teaches Home Assistant a set of `plant.*` triggers and conditions built directly on the status and problem detection described above. They appear automatically once you're on HA 2026.7 or later; on older supported versions (2025.8+) nothing changes and nothing is registered.

Core Home Assistant ships generic purpose triggers too, like `temperature.crossed_threshold` — but you have to type in the number yourself. The `plant.*` per-measurement triggers instead fire off the plant's *own* status, which this integration already computes from the species-configured min/max **with hysteresis** (see above). There's no threshold to enter, and nothing to keep in sync with the plant's dashboard.

### The trigger & condition families

- **Whole-plant:** `plant.problem_detected` / `plant.problem_cleared` — the plant entered / left a problem state. Condition: `plant.has_problem`.
- **Per-measurement status:** `plant.<measurement>_became_low` / `_became_high` / `_became_ok`, for `moisture`, `conductivity`, `temperature`, `soil_temperature`, `humidity`, `illuminance`, `co2`, `dli`, `vpd`. Conditions: `plant.<measurement>_is_low` / `_is_high` / `_is_ok`.
- **Stale source sensor:** `plant.<measurement>_sensor_became_stale` / `_became_fresh`, for the externally-sourced measurements only — `moisture`, `conductivity`, `temperature`, `soil_temperature`, `humidity`, `illuminance`, `co2` (not `dli`/`vpd`, which are derived rather than sensor-backed). Condition: `plant.<measurement>_sensor_is_stale`. The trigger tells your actions which sensor it is (`trigger.entity_id`), the measurement (`trigger.measurement`), the plants it feeds (`trigger.plant_entity_ids`) and why (`trigger.reason`: `unavailable` or `no_update`).

  "Stale" means the source sensor is `unavailable`/`unknown`, or simply hasn't reported within a window (`for`, default **24 hours**). A sensor that keeps reporting the same value counts as reporting. A grace period means it does **not** false-alarm at restart, when a sensor briefly reads `unknown` before its own integration populates it — staleness only fires once the source is genuinely still dead after the full window elapses.

- **Care:** `plant.watered` / `plant.fertilized` / `plant.repotted` / `plant.pruned`. `watered` fires when soil moisture rises at least 10 points between two updates, or when it is no longer low (above the minimum by the same margin that clears a "low" problem), with or without a to-do list. `fertilized` works the same way for conductivity: it fires when conductivity rises at least 200 µS/cm between two updates, or when it is no longer low. Conductivity often rises together with moisture when you water, so a watering can also fire `fertilized`. With [care tasks](#-care-tasks-preview), all four also fire when the matching item is ticked off. `trigger.entity_id` is the plant.

### Targeting

Every trigger and condition targets the **plant** entity — you pick which plant, nothing else. For the stale family, the integration resolves that measurement's configured external source sensor itself; you never reference the sensor directly.

### Examples

```yaml
# Notify when a plant's moisture drops below its configured minimum
triggers:
  - trigger: plant.moisture_became_low
    target:
      entity_id: plant.my_fern
actions:
  - action: notify.mobile_app_phone
    data:
      message: "My Fern needs water"
```

```yaml
# Do something whenever a plant enters a problem state
triggers:
  - trigger: plant.problem_detected
    target:
      entity_id: plant.my_fern
actions:
  - action: light.turn_on
    target:
      entity_id: light.plant_shelf
    data:
      color_name: red
```

```yaml
# Alert if the source sensor feeding a plant's temperature has gone stale for 6 hours
triggers:
  - trigger: plant.temperature_sensor_became_stale
    target:
      entity_id: plant.my_fern
    options:
      for:
        hours: 6
actions:
  - action: notify.mobile_app_phone
    data:
      message: "{{ trigger.entity_id }} hasn't reported in 6 hours"
```

### Blueprints

Ready-made automations built on these triggers. Import one, pick your plants, and choose what should happen - a notification, a light, anything. Each needs Home Assistant 2026.7 or later.

| Blueprint | Runs when | Variables for your actions | |
|---|---|---|---|
| **Plant needs attention** | a plant gets a problem, and optionally when it is fine again | `plant_name`, `problems` (e.g. "moisture low, illuminance high") | [![Import blueprint](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FOlen%2Fhomeassistant-plant%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fplant%2Fplant_problem.yaml) |
| **Plant sensor stopped reporting** | a sensor feeding a plant goes unavailable or silent for a while (default 24 h), and optionally when it reports again | `sensor_name`, `measurement`, `plant_names`, `reason` | [![Import blueprint](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FOlen%2Fhomeassistant-plant%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fplant%2Fplant_sensor_stale.yaml) |
| **Plant needs water** | soil moisture drops below the plant's own minimum | `plant_name`, `moisture` | [![Import blueprint](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FOlen%2Fhomeassistant-plant%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fplant%2Fplant_needs_water.yaml) |

For example, the action for **Plant sensor stopped reporting**:

```yaml
action: notify.mobile_app_phone
data:
  message: "{{ sensor_name }} ({{ measurement }} for {{ plant_names }}) has stopped reporting"
```

> [!NOTE]
> For measurements whose **source sensor** carries a standard Home Assistant device class (temperature, humidity, illuminance, soil temperature), Home Assistant's own generic `temperature.*` / `humidity.*` / `illuminance.*` purpose triggers also apply to that sensor — and their `crossed_threshold` form can optionally read the limit from the plant's published `number.<plant>_min_*` / `_max_*` entities. The `plant.*` triggers above need no such wiring.

---

## 🔄 Replacing Sensors

You can replace the physical sensor backing a plant measurement at any time — no restart needed.

### From the Configuration menu *(recommended)*

1. Go to **Settings** → **Devices & Services** → **Plant Monitor** → *Your Plant* → **Configure**
2. Select **Replace sensors**
3. Change the sensor entity for any sensor type, or clear a field to remove it

The **Fill sensors from device** field works here too — handy when you move a probe to a different plant. Sensors already set are kept, so clear the ones you want replaced, then pick the device to fill them all at once.

<img width="413" height="257" alt="image" src="https://github.com/user-attachments/assets/3f8cd00e-25aa-4ab2-af15-18eaf3d499a4" />

<img width="583" height="944" alt="image" src="https://github.com/user-attachments/assets/d18dca7c-18b2-4fe0-ab5f-b9f804376dc9" />


### Using the `plant.replace_sensor` action

You can also use the `plant.replace_sensor` action directly via **Developer Tools** → **Actions**:

![Replace sensor](https://user-images.githubusercontent.com/203184/183286188-174dc709-173f-42fb-9d66-678d0c1f62e4.png)

```yaml
action: plant.replace_sensor
data:
  meter_entity: sensor.rose_illumination
  new_sensor: sensor.ble_sensor_12_illumination
```

To remove a sensor, call the action with an empty `new_sensor`.

> [!TIP]
> Use generic entity IDs for physical sensors (e.g. `sensor.ble_sensor_1_moisture`) and descriptive IDs for plant sensors (e.g. `sensor.rose_moisture`). This makes it easy to swap hardware without confusion.

### Renamed or removed source sensors

Renaming a source sensor's entity ID in Home Assistant is followed automatically.

Some integrations rename a device by removing its entities and creating them again, for example Zigbee2MQTT with **Update Home Assistant entity ID** ticked. The plant waits 60 seconds for a removed sensor to come back, and links it again under its new entity ID.

> [!NOTE]
> Because of this, removing a device or a sensor entity is only reflected in the plant after 60 seconds. Until then the plant's sensor has no value; after that the source is cleared and the plant's sensor is disabled.

### Adding a sensor to an existing plant

If you set up a plant without a particular sensor (e.g. you didn't have a CO2 or humidity sensor at the time), that plant sensor entity is **automatically disabled**. To add the sensor later:

1. Go to your plant's device page
2. Find the disabled sensor entity (e.g. "CO2") and **enable** it
3. Use **Configure** → **Replace sensors** to assign your physical sensor, or use the `plant.replace_sensor` action

> [!IMPORTANT]
> You must enable the plant sensor entity **before** replacing it — Home Assistant hides disabled entities from the entity picker in the UI.

---

## ✅ Care Tasks (preview)

> [!NOTE]
> This is an early version. Feedback is welcome in [#581](https://github.com/Olen/homeassistant-plant/issues/581).

A plant can keep its care tasks in a Home Assistant to-do list. The plant stores nothing itself: open items are your reminders, and completed items are the history.

1. Go to **Settings** → **Devices & Services** → **Plant Monitor** → *Your Plant* → **Configure** → **Care tasks**
2. Pick an existing to-do list, or type a name to create a new Local To-do list ("Plants" is suggested). Plants that use the same list share it.
3. Optionally set how often to water, fertilize, repot and prune, in days (0 = off).

There are four care tasks: watering, fertilizing, repotting and pruning. Each one works in one of three ways. You choose by checking or unchecking "Use … as problem trigger" for the sensor (see [Problem Reports](#️-problem-reports)), and by setting an interval under **Care tasks**. You need a to-do list for any tasks to appear.

**The sensor decides** (checkbox checked, and the plant has that sensor). When the soil gets too dry, or the conductivity too low, the plant shows a problem and adds a task to your to-do list, due today. You don't tick it off on the card: it goes away by itself when the sensor sees that the plant was watered or fertilized. If you tick it off in the to-do list instead, a new task appears the next time the reading drops too low, or when Home Assistant restarts.

**A fixed schedule** (checkbox unchecked, interval set). The sensor never raises a problem or adds a task. Instead there is always one task waiting, due the set number of days after the last time it was done (due today if it has never been recorded). Tick it off on the card or in the to-do list, and the next one is planned straight away. Repotting and pruning always work this way, because no sensor can tell.

**Nothing** (checkbox unchecked, interval 0). No problems and no tasks. The card still shows the care advice from OpenPlantbook.

**How the plant notices on its own.** Whatever you choose, the plant watches for signs that you have done the job. A watering is a quick rise in soil moisture (at least 10 points), or the soil being wet enough again after it was too dry. A fertilizing is the same for conductivity: a quick rise (at least 200 µS/cm), or the conductivity being high enough again after it was too low. Conductivity often rises together with moisture when you water, so a watering can also be recorded as a fertilizing. When the plant sees either, it records it ("watered", "fertilized"), ticks off the open task, and on a schedule plans the next one.

**On the card.** A task that is due today or overdue turns its row red, and so does an active problem. The **Done** button only appears on a schedule, since in sensor mode the sensor does the ticking.

Also:

- **Due dates** exist only with a to-do list. Without one, intervals plan nothing.
- **Next watering:** a plant with a moisture sensor gets a *Next watering* sensor, a timestamp predicted from how fast the soil has been drying.
- **Automations:** the `plant.watered`, `plant.fertilized`, `plant.repotted` and `plant.pruned` triggers fire when the care is done. Each plant has one care event entity per care type (watered, fertilized, repotted, pruned) that reports the same, for the **Event received** trigger and the logbook.

Each item has a line such as `plant.aloe_vera · fertilize` in its description. The plant uses it to find its own items, so leave that line in place when you edit an item.

To know *when* an item was completed, the list has to report it. Local To-do, CalDAV, Google Tasks and iCloud do. With other lists, the next item is counted from when the plant saw the item ticked off.

---

## 🌻 OpenPlantbook Integration

*Requires the [OpenPlantbook integration](https://github.com/Olen/home-assistant-openplantbook) to be installed.*

### During Setup

When adding a new plant, the config flow searches OpenPlantbook for the species you enter. Matching species are displayed in a dropdown. The selected species' thresholds and image are pre-filled in the limits step.

> [!NOTE]
> The OpenPlantbook API does not include your private user-defined species in search results. See "Force Refresh" below for how to fetch data for private species.

### Changing Species / Refreshing Data

Go to **Settings** → **Devices & Services** → **Plant Monitor** → *Your Plant* → **Configure** → **Plant properties**.

<!-- TODO: screenshot of the options menu showing "Plant properties" and "Replace sensors" -->

- **Change species:** Enter the new species exactly as the `pid` in OpenPlantbook (including punctuation). New thresholds and image are fetched automatically.
- **Force refresh:** Check this box to re-fetch data from OpenPlantbook without changing the species. Useful for private species not found during initial search. When checked, both the image and display species name are updated.

> [!NOTE]
> If the current image points to a local file or non-OpenPlantbook URL, it is **not** replaced unless "Force refresh" is checked.

### 🪴 Care Guidance *(OpenPlantbook)*

When OpenPlantbook has care information for a species, the plant device exposes it as free-text **attributes** you can show on a dashboard or use in automations and templates. Only the fields OpenPlantbook provides for a given species appear:

- `care_watering`
- `care_sunlight`
- `care_soil`
- `care_pruning`
- `care_fertilization`

> [!NOTE]
> Care guidance is fetched together with the species data, so **existing plants only get it after a refresh** — use **Force refresh** (above) or change the species. Newly added plants get it automatically.

---

## 🃏 Lovelace Card

The [Lovelace Flower Card](https://github.com/Olen/lovelace-flower-card/) comes with this integration, so there is nothing extra to install. Its options and documentation are in the [flower card repository](https://github.com/Olen/lovelace-flower-card/).

![Flower card light](https://user-images.githubusercontent.com/203184/183286657-824a0e7f-a140-4d8e-8d6a-387070419dfd.png)
![Flower card dark](https://user-images.githubusercontent.com/203184/183286691-02294d6b-84cf-46e6-9070-845d00f24a14.png)

The card supports both °C and °F:

![Temperature units](https://user-images.githubusercontent.com/203184/181259071-58622446-3e24-4f93-8334-293748958bd2.png)

---

## 💡 Tips & Tricks

> [!IMPORTANT]
> **A sensor doesn't show up in a dropdown?** This is the most common problem, and it's almost always a missing `device_class` on the *source* integration (often Zigbee2MQTT or BLE) — not a Plant Monitor bug. **Please report it to that integration** (the only permanent fix); local workarounds are in **[MISSING_SENSORS.md](MISSING_SENSORS.md)**.

For other practical tips, template examples, and workarounds — auto-watering, problem notifications, battery/stuck sensor monitoring — see **[TIPS.md](TIPS.md)**.

---

## ❓ FAQ

<details>
<summary><strong>I added the wrong sensors — after removing and re-adding the plant, old values still show</strong></summary>

Home Assistant remembers old entity configurations. Instead of removing and re-adding a plant, use **Configure** → **Replace sensors** (or the `plant.replace_sensor` action) to swap sensors. See [Replacing Sensors](#-replacing-sensors).
</details>

<details>
<summary><strong>A sensor is missing from the dropdown (e.g. conductivity, moisture, humidity)</strong></summary>

The dropdowns filter by `device_class`, and some integrations (often Zigbee2MQTT or BLE sensors) create the entity without one — so it isn't listed.

**The permanent fix is upstream:** report the missing `device_class`/`state_class` to the integration that owns the sensor (e.g. Zigbee2MQTT). Once fixed there, the sensor appears automatically — for you and everyone else with that device. Plant Monitor deliberately does not work around missing device classes.

Local workarounds (Zigbee2MQTT `devices.yaml` override, `customize.yaml`, a template sensor, or `plant.replace_sensor`) are documented in **[MISSING_SENSORS.md](MISSING_SENSORS.md)**.
</details>

<details>
<summary><strong>My local image path doesn't work</strong></summary>

Local images must be in your HA `www` folder, referenced with the `/local/` prefix. The path is **case-sensitive**.

| Path | Works? |
|------|--------|
| `/local/images/plants/my-plant.jpg` | ✅ (file at `config/www/images/plants/my-plant.jpg`) |
| `/local/images/plants/My-Plant.jpg` (wrong case) | ❌ |
| `/mnt/nas/photos/plant.jpg` (filesystem path) | ❌ |
| `file:///config/www/images/plants/my-plant.jpg` (file URI) | ❌ |

You can also use `media-source://` URLs. See [Plant Images](#️-plant-images).
</details>

<details>
<summary><strong>Can the integration monitor sensor battery levels or detect dead sensors?</strong></summary>

The integration monitors plant *readings*, not sensor hardware. For battery monitoring, see Home Assistant's official tutorial: [Get notified when a device needs a new battery](https://www.home-assistant.io/docs/templating/tutorial-battery-alerts/). For detecting stuck sensors (no value change in 24+ hours), see the [Battery Monitoring & Stuck Sensors](TIPS.md#-battery-monitoring--stuck-sensors) section in TIPS.md.
</details>

<details>
<summary><strong>I removed a sensor but it comes back after restart</strong></summary>

When you remove a sensor using **Configure** → **Replace sensors** (or `plant.replace_sensor` with an empty `new_sensor`), the change is persisted to the configuration. If sensors reappear, update to the latest release.
</details>

---

## ☕ Support

If you find this integration useful, consider buying me a coffee:

<a href="https://www.buymeacoffee.com/olatho" target="_blank">
<img src="https://user-images.githubusercontent.com/203184/184674974-db7b9e53-8c5a-40a0-bf71-c01311b36b0a.png" style="height: 50px !important;">
</a>
