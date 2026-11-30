# 🌱 Plant Monitor for Home Assistant

[![HACS Custom](https://img.shields.io/badge/HACS-Custom-41BDF5.svg?style=for-the-badge)](https://github.com/hacs/integration)
[![GitHub Release](https://img.shields.io/github/v/release/Olen/homeassistant-plant?style=for-the-badge)](https://github.com/Olen/homeassistant-plant/releases)

A comprehensive plant monitoring integration for Home Assistant that treats each plant as a **device** with its own sensors, thresholds, and health tracking. Automatically fetches species data from [OpenPlantbook](https://open.plantbook.io/docs.html) to configure optimal growing conditions.

> [!WARNING]
> This integration is **not** compatible with the original built-in plant integration in Home Assistant.

> [!CAUTION]
> **From version 2026.12, Plant Monitor requires Home Assistant 2026.8 or newer.** Version 2026.11.2 is the last release for older Home Assistant versions.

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
  - [✅ Care Tasks](#-care-tasks)
  - [📋 Plant Summary](#-plant-summary)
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
- ✅ **Care tasks** — watering, fertilizing, repotting and pruning in a to-do list, opened by the sensors or on a schedule, and ticked off when the plant sees the job done
- 🔮 **Next watering** — a forecast of when the soil will be dry
- 📋 **Plant summary** — how many plants and tasks need attention, for the whole home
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

The conductivity sensor must report in µS/cm, mS/cm or S/cm (no unit is read as µS/cm). mS/cm and S/cm are converted to µS/cm, the unit of the plant's limits. A sensor in any other unit is logged as an error and its conductivity is not checked.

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

Some light sensors (FYTA, for example) report PPFD instead of lux, in μmol/s⋅m² or mol/s⋅m². Such a sensor can be used as the illuminance sensor: its reading goes straight to the PPFD and DLI sensors, converted by its unit, and the lux limits are not checked for it.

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

Four of the checkboxes also steer [care tasks](#-care-tasks) and the plant-care card:

| Checkbox | Checked | Unchecked |
|----------|---------|-----------|
| Use soil moisture as problem trigger | Moisture problems are raised. Water items are opened and closed by the moisture sensor (the sensor closing an item records `watered`). On the plant-care card, «Done» asks first, for the times the sensor missed a watering. | No moisture problems are raised. Watering follows the watering interval (if set). A watering is either detected by the moisture sensor (if there is one) or recorded when you press «Done» on the plant-care card. |
| Use conductivity as problem trigger | Conductivity problems are raised. Fertilize items are opened and closed by the conductivity sensor (the sensor closing an item records `fertilized`). On the plant-care card, «Done» asks first, for the times the sensor missed a fertilizing. | No conductivity problems are raised. Fertilizing follows the fertilize interval (if set). A fertilizing is either detected by the conductivity sensor (if there is one) or recorded when you press «Done» on the plant-care card. |
| Use illuminance as problem trigger | Light problems, which turn the card's Light & soil row red. No care items. | No light problem from illuminance, so the card shows no warning. |
| Use daily light integral (DLI) as problem trigger | Light problems, which turn the card's Light & soil row red. No care items. | No light problem from DLI, so the card shows no warning. |

- A checked trigger wins over an interval for the same care type.
- Changing a checkbox removes that care type's open items; the new mode plans its own.
- Uncheck a trigger when you don't trust that sensor.

> [!NOTE]
> Disabling a trigger only removes that sensor from the plant's ok/problem calculation — it does **not** stop the sensor being evaluated. Each `*_status` attribute (e.g. `illuminance_status: Low`) always reflects the latest reading against the plant's thresholds regardless of its trigger, and is `null` only when no value is available (sensor missing or unavailable). Use the **`problems`** attribute — which lists only sensors that are out of range *and* have their trigger enabled — as the source of truth for active problems.

### Conductivity in dry soil

Conductivity falls as the soil dries, so a drying pot would read "conductivity low" without needing fertilizer. For a plant with a moisture sensor, conductivity is therefore only checked against its limits while the soil moisture is at least 10 points above the plant's minimum. In drier soil the conductivity status stays where it was until the soil is moist again.

<!-- TODO: screenshot of the plant_properties form showing trigger toggles -->

### Hysteresis

All threshold checks include a **hysteresis band** equal to 5% of the threshold being crossed (capped so it never exceeds 5% of the min–max range). This prevents rapid flapping between OK and PROBLEM when a sensor value hovers near a threshold.

A plant enters PROBLEM when a value crosses a threshold, but does not return to OK until the value clears that threshold by the band amount. For example, with moisture min=20 (band = 20 × 5% = 1.0):

- Moisture drops below 20% — enters PROBLEM
- Moisture rises to 20.5% — **stays in PROBLEM** (not yet past min + band = 21%)
- Moisture rises to 22% — clears to OK

The band is relative to each threshold, so the margin stays proportional whether a value is near the min or the max. No configuration is needed — hysteresis is always active.

Soil moisture is the exception: its band is at least **2 points** (but never more than half the min–max range). Moisture sensors report whole percent and often flicker by a point or two, so with a low minimum a 5% band would be too narrow to stop the flapping.

> [!NOTE]
> When a sensor becomes unavailable, the hysteresis state resets. The next valid reading is evaluated fresh against the thresholds.

---

## 🔔 Automations: Triggers & Conditions

Home Assistant 2026.7 introduced purpose-specific triggers and conditions — reusable automation building blocks that an integration registers under its own domain. Plant Monitor teaches Home Assistant a set of `plant.*` triggers and conditions built directly on the status and problem detection described above. They show up in the automation editor like any other trigger or condition.

Core Home Assistant ships generic purpose triggers too, like `temperature.crossed_threshold` — but you have to type in the number yourself. The `plant.*` per-measurement triggers instead fire off the plant's *own* status, which this integration already computes from the species-configured min/max **with hysteresis** (see above). There's no threshold to enter, and nothing to keep in sync with the plant's dashboard.

### The trigger & condition families

- **Whole-plant:** `plant.problem_detected` / `plant.problem_cleared` — the plant entered / left a problem state. Condition: `plant.has_problem`.
- **Per-measurement status:** `plant.<measurement>_became_low` / `_became_high` / `_became_ok`, for `moisture`, `conductivity`, `temperature`, `soil_temperature`, `humidity`, `illuminance`, `co2`, `dli`, `vpd`. Conditions: `plant.<measurement>_is_low` / `_is_high` / `_is_ok`.
- **Stale source sensor:** `plant.<measurement>_sensor_became_stale` / `_became_fresh`, for the externally-sourced measurements only — `moisture`, `conductivity`, `temperature`, `soil_temperature`, `humidity`, `illuminance`, `co2` (not `dli`/`vpd`, which are derived rather than sensor-backed). Condition: `plant.<measurement>_sensor_is_stale`. The trigger tells your actions which sensor it is (`trigger.entity_id`), the measurement (`trigger.measurement`), the plants it feeds (`trigger.plant_entity_ids`) and why (`trigger.reason`: `unavailable` or `no_update`).

  "Stale" means the source sensor is `unavailable`/`unknown`, or simply hasn't reported within a window (`for`, default **24 hours**). A sensor that keeps reporting the same value counts as reporting. A grace period means it does **not** false-alarm at restart, when a sensor briefly reads `unknown` before its own integration populates it — staleness only fires once the source is genuinely still dead after the full window elapses.

- **Care:** `plant.watered` / `plant.fertilized` / `plant.repotted` / `plant.pruned`. `watered` fires when soil moisture rises at least 10 points within 6 hours, or when soil that was too dry is moist enough again, with or without a to-do list. `fertilized` works much the same way for conductivity: it fires when conductivity rises at least 200 µS/cm from one reading to the next, or when it is no longer low. Conductivity often rises together with moisture when you water, so a watering can also fire `fertilized`. All four also fire when the matching [care task](#-care-tasks) is ticked off, and when care is recorded with [`plant.mark_cared`](#recording-care-with-plantmark_cared). `trigger.entity_id` is the plant. See [How the plant notices care](#how-the-plant-notices-care).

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

Ready-made automations. Import one, pick your plants, and choose what should happen - a notification, a light, anything.

| Blueprint | Runs when | Variables for your actions | |
|---|---|---|---|
| **Plant needs attention** | a plant gets a problem, and optionally when it is fine again | `plant_name`, `problems` (e.g. "moisture low, illuminance high") | [![Import blueprint](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FOlen%2Fhomeassistant-plant%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fplant%2Fplant_problem.yaml) |
| **Plant sensor stopped reporting** | a sensor feeding a plant goes unavailable or silent for a while (default 24 h), and optionally when it reports again | `sensor_name`, `measurement`, `plant_names`, `reason` | [![Import blueprint](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FOlen%2Fhomeassistant-plant%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fplant%2Fplant_sensor_stale.yaml) |
| **Plant needs water** | soil moisture drops below the plant's own minimum | `plant_name`, `moisture` | [![Import blueprint](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FOlen%2Fhomeassistant-plant%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fplant%2Fplant_needs_water.yaml) |
| **Plant care digest** | at the times of day you choose, when [care tasks](#-care-tasks) are due | sends the notification itself | [![Import blueprint](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FOlen%2Fhomeassistant-plant%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fplant%2Fplant_care_digest.yaml) |

For example, the action for **Plant sensor stopped reporting**:

```yaml
action: notify.mobile_app_phone
data:
  message: "{{ sensor_name }} ({{ measurement }} for {{ plant_names }}) has stopped reporting"
```

**Plant care digest** works differently: it reads your care to-do list and sends one message listing what is due, such as "Water Aloe, Fertilize Monstera, Fill reservoir". Nothing is sent when nothing is due. Phones with the Home Assistant app get **Done** and **Snooze 1 day** buttons; other notification targets (Telegram, persistent notifications, …) get the same message without buttons. You can also list tasks a few days ahead, and leave out plants with a label. All inputs are in [docs/care-tasks.md](docs/care-tasks.md#care-digest-blueprint).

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

## ✅ Care Tasks

A plant can keep its care tasks in a Home Assistant to-do list: "Water Monstera", "Fertilize Aloe", "Repot Ficus". The plant adds a task when it is time, and ticks it off when it sees that the job is done. You can tick tasks off yourself too, on the [flower care card](https://github.com/Olen/lovelace-flower-card#-flower-care-card) or in the **To-do lists** panel.

The plant stores nothing itself: open items are your reminders, and completed items are the history.

> [!NOTE]
> Feedback is welcome in [#581](https://github.com/Olen/homeassistant-plant/issues/581). All options, rules and attributes are described in **[docs/care-tasks.md](docs/care-tasks.md)**.

### Turning it on

1. Go to **Settings** → **Devices & Services** → **Plant Monitor** → *Your Plant* → **Configure** → **Care tasks**
2. Pick an existing to-do list, or type a name to create a new Local To-do list ("Plants" is suggested). Plants that use the same list share it.
3. Optionally set how often to water, fertilize, repot and prune, in days (0 = off).
4. Optionally change how many days ahead of the [predicted dry day](#-next-watering-forecast) a watering is added (default 1, 0 = off).

To switch care tasks off, clear the list. The plant's open items are removed; completed ones stay as history.

### Sensor, schedule or nothing

There are four care tasks: watering, fertilizing, repotting and pruning. Each one works in one of three ways. You choose by checking or unchecking "Use … as problem trigger" for the sensor (see [Problem Reports](#️-problem-reports)), and by setting an interval under **Care tasks**. You need a to-do list for any tasks to appear.

**The sensor decides** (checkbox checked, and the plant has that sensor). When the soil gets too dry, or the conductivity too low, the plant shows a problem and adds a task to your to-do list, due today. With a moisture sensor, the watering task can also come a day or so early, from the [forecast](#-next-watering-forecast). The task goes away by itself when the sensor sees that the plant was watered or fertilized. If you tick it off yourself instead, a new task appears the next time the reading drops too low, or when Home Assistant restarts.

**A fixed schedule** (checkbox unchecked, interval set). The sensor never raises a problem or adds a task. Instead there is always one task waiting, due the set number of days after the last time it was done. The very first one is due one interval from today. Tick it off, and the next one is planned straight away. Repotting and pruning always work this way, because no sensor can tell.

**Nothing** (checkbox unchecked, interval 0). No problems and no tasks. The card still shows the care advice from OpenPlantbook.

If both apply (checkbox checked *and* an interval set), the sensor wins.

### Ticking tasks off

- **On the flower care card:** press **Done**. A task that is not due yet, or one the sensor closes by itself, asks first. The question has a **Done on** date, so you can record a job you did yesterday.
- **In the To-do lists panel:** tick the item off like any other. When the list keeps a completion time, the next task counts from that.
- **By itself:** a watering or fertilizing the plant notices ticks the task off, whichever way you set it up.
- **From an automation or script:** use the [`plant.mark_cared`](#recording-care-with-plantmark_cared) action.

### How the plant notices care

Whatever you choose, the plant watches for signs that you have done the job, also without a to-do list.

- **Watering:** soil moisture rises at least 10 points within 6 hours, or soil that was too dry is moist enough again. A slow fill (a wick, bottom watering) counts too, and two pours within a few hours count as one watering.
- **Fertilizing:** conductivity rises at least 200 µS/cm from one reading to the next, or conductivity that was too low is high enough again. Conductivity often rises together with moisture when you water, so a watering can also be recorded as a fertilizing.

When the plant sees either, it records it ("watered", "fertilized"), ticks off the open task, and on a schedule plans the next one. The exact rules are in [docs/care-tasks.md](docs/care-tasks.md#noticing-care).

### 🔮 Next watering forecast

A plant with a moisture sensor gets a **Next watering** sensor (for example `sensor.monstera_next_watering`): the time the soil is expected to reach the plant's minimum moisture. After each watering, the plant draws a straight line through the moisture readings as the soil dries, and sees where it crosses the minimum. It works with or without a to-do list, and needs the recorder.

The sensor stays empty until there is something to go on: at least 12 hours of readings since the last watering. Its attributes say how good the forecast is:

| Attribute | Meaning |
|-----------|---------|
| `readings` | How many points the line was drawn through |
| `fit_error` | How far the readings scatter around the line, in moisture points |
| `margin_hours` | The dry time is the forecast ± this many hours |
| `confident` | `true` when the forecast is reliable enough to plan by |

When the forecast is confident and the soil will be dry within the **lead days** (default 1), the plant adds the watering task ahead of time, due on the predicted day. This only happens when the moisture sensor decides watering (see above). Dry soil still adds the task right away.

### Fertilizing on a watering day

Fertilizer usually goes in the watering can. With fertilizing on a schedule, the fertilize task moves onto the watering day when the next watering is within 3 days of it. It never comes before half the interval has passed since the last fertilizing, and a task you moved yourself stays where you put it.

The watering day comes from the open watering task, or from the next-watering forecast once it is confident.

### Recording care with `plant.mark_cared`

Records that a plant was watered, fertilized, repotted or pruned, today or on an earlier day. It ticks off the open task, and on a schedule plans the next one from that day.

```yaml
action: plant.mark_cared
target:
  entity_id: plant.monstera
data:
  care: water          # water, fertilize, repot or prune
  date: "2026-11-29"   # optional, today if left out; not in the future
```

You can also target a device, an area, a floor or a label. It works without a to-do list too: then it only records the care.

### Care events

Each plant has one event entity per care type: `event.<plant>_watered`, `_fertilized`, `_repotted` and `_pruned`. Each one reports when that care was given, for the **Event received** trigger and the logbook. The `done` attribute is the day the care was given. The [`plant.watered`, `plant.fertilized`, `plant.repotted` and `plant.pruned` triggers](#the-trigger--condition-families) fire on the same events.

### The to-do list

Each item has a line such as `plant.aloe_vera · fertilize` in its description. The plant uses it to find its own items, so leave that line in place when you edit an item. Everything else in the list is left alone, so the plants can share a list with your own items. The item names ("Water Aloe vera") are in your Home Assistant language.

You can add your own tasks for a plant, such as "Fill reservoir", with a line like `plant.aloe_vera · task:fill_reservoir`. The plant does not touch these, but the [flower care card](https://github.com/Olen/lovelace-flower-card#extra-tasks), the [plant summary](#-plant-summary) and the [care digest blueprint](#blueprints) show them.

To know *when* an item was completed, the list has to report it. Local To-do, CalDAV, Google Tasks and iCloud do. With other lists, the next item is counted from when the plant saw the item ticked off.

Good to know:

- **Moving to another list** removes the open items from the old list. The plant remembers when each care was last done, so the new tasks are not reset to today.
- **Changing an interval** moves the open task by the difference.
- **Checking or unchecking a problem trigger** removes that care type's open tasks; the new mode plans its own.
- **Renaming a plant** renames its open tasks too.
- **A list that is gone, or cannot hold care items,** shows up under **Settings** → **System** → **Repairs**. Pick another list under **Care tasks**. A list that is only unavailable for a while (a cloud list that does not answer) is not a repair: the plant keeps going and catches up when it is back.

### On a dashboard

The [flower care card](https://github.com/Olen/lovelace-flower-card#-flower-care-card) shows one plant's tasks with **Done** and snooze buttons, and the [flower care agenda](https://github.com/Olen/lovelace-flower-card#️-flower-care-agenda) lists the tasks of all your plants in one card. Both come with the flower card.

---

## 📋 Plant Summary

When you set up your first plant, Plant Monitor also adds a **Plant summary** device. It counts, for the whole home:

| Sensor | Counts |
|--------|--------|
| **Plants needing attention** (`sensor.plant_summary_plants_needing_attention`) | Plants with a task due today or earlier, or an active problem |
| **Tasks needing attention** (`sensor.plant_summary_tasks_needing_attention`) | Tasks due today or earlier |
| **Overdue tasks** (`sensor.plant_summary_overdue_tasks`) | Tasks due before today |
| **Plants with a problem** (`sensor.plant_summary_plants_with_a_problem`) | Plants with an active problem |

Tasks are the care tasks and your own `task:` items in the plants' to-do lists. A task without a due date counts as due now, and a task shared by several plants is counted once.

**Plants needing attention** has a `plants` attribute with the details: each plant's name, its due tasks and its problems. Use it for a dashboard or a notification:

```jinja
{% for plant in state_attr('sensor.plant_summary_plants_needing_attention', 'plants') %}
  {{ plant.name }}: {{ plant.tasks | map(attribute='summary') | join(', ') }}
{% endfor %}
```

The summary is created without asking. If you don't want it, disable the **Plant summary** entry under **Settings** → **Devices & Services** → **Plant Monitor**. Deleting it is not enough: it comes back the next time a plant is set up, for example at the next restart.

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

The flower card also comes with a **flower care card** and a **flower care agenda** for [care tasks](#-care-tasks). See [On a dashboard](#on-a-dashboard).

> [!TIP]
> Writing your own card? The cards read a plant through the `plant/get_info` websocket command, described in **[docs/get_info.md](docs/get_info.md)**.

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
