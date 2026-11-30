"""Constants"""

from datetime import timedelta

DOMAIN = "plant"
DOMAIN_PLANTBOOK = "openplantbook"

# Bundled flower card
CARD_FILENAME = "flower-card.js"
CARD_VERSION_FILENAME = "flower-card.version"
CARD_URL_PATH = "/plant/flower-card.js"
ISSUE_OTHER_FLOWER_CARD = "other_flower_card"
ISSUE_MISSING_FLOWER_CARD = "missing_flower_card"
ISSUE_CARE_TODO_LIST_MISSING = "care_todo_list_missing"
ISSUE_CARE_TODO_LIST_UNSUPPORTED = "care_todo_list_unsupported"
# hass.data[DOMAIN] key: to-do lists whose outage has been warned about
DATA_CARE_LISTS_FAILING = "_care_lists_failing"

# URL patterns
URL_SCHEME_HTTP = "http"
URL_SCHEME_MEDIA_SOURCE = "media-source://"
PLANTBOOK_DOMAIN = "plantbook.io"

REQUEST_TIMEOUT = 30

# How long, after startup, restored entity values are held while the source
# sensor has not yet delivered a live reading. Bounds the restore window so a
# source that never recovers (e.g. a dead sensor) stops masking a stale value.
# Sized well above the observed worst-case BLE broadcast gap (~3 min across the
# plant sensors): 10 min gives ample margin while still failing over to the
# real (unavailable) state promptly for a genuinely dead sensor.
RESTORE_GRACE_PERIOD = timedelta(minutes=10)

# How long a removed source sensor may take to come back (e.g. a Zigbee2MQTT
# rename re-creates its entities) before the plant lets go of it.
SOURCE_RETURN_WINDOW = timedelta(seconds=60)

# ATTRs are used by machines
ATTR_BATTERY = "battery"
ATTR_BRIGHTNESS = "brightness"
ATTR_MOISTURE = "moisture"
ATTR_CONDUCTIVITY = "conductivity"
ATTR_ILLUMINANCE = "illuminance"
ATTR_HUMIDITY = "humidity"
ATTR_CO2 = "co2"
ATTR_SOIL_TEMPERATURE = "soil_temperature"
ATTR_PPFD = "ppfd"
ATTR_MMOL = "mmol"
ATTR_MOL = "mol"
ATTR_DLI = "dli"
ATTR_DLI_24H = "dli_24h"
ATTR_VPD = "vpd"

ATTR_TEMPERATURE = "temperature"
ATTR_PROBLEM = "problem"
ATTR_SENSORS = "sensors"
ATTR_SENSOR = "sensor"
# Which source entity a plant meter currently reads
ATTR_EXTERNAL_SENSOR = "external_sensor"
ATTR_METERS = "meters"
ATTR_THRESHOLDS = "thresholds"
ATTR_ENTITY = "entity"
ATTR_DEVICE = "device"
ATTR_SELECT = "select"
ATTR_OPTIONS = "options"
ATTR_PLANT = "plant"
ATTR_PROBLEMS = "problems"
ATTR_SPECIES = "species"
ATTR_IMAGE = "image"
ATTR_SEARCH_FOR = "search_for"
ATTR_CARE = "care"
# Public state-attribute prefix for per-field care guidance (e.g. care_watering).
# Kept separate from ATTR_CARE (the internal storage key) so the public attribute
# names stay stable even if the storage key is ever renamed.
ATTR_CARE_PREFIX = "care_"

# Readings are used by humans
READING_BATTERY = "battery"
READING_TEMPERATURE = "temperature"
READING_MOISTURE = "soil moisture"
READING_CONDUCTIVITY = "conductivity"
READING_ILLUMINANCE = "illuminance"
READING_HUMIDITY = "air humidity"
READING_CO2 = "co2"
READING_SOIL_TEMPERATURE = "soil temperature"
READING_PPFD = "ppfd (mol)"
READING_MMOL = "mmol"
READING_MOL = "mol"
READING_DLI = "dli"
READING_VPD = "vpd"

# Translation keys for entity names
TRANSLATION_KEY_MOISTURE = "moisture"
TRANSLATION_KEY_TEMPERATURE = "temperature"
TRANSLATION_KEY_CONDUCTIVITY = "conductivity"
TRANSLATION_KEY_ILLUMINANCE = "illuminance"
TRANSLATION_KEY_HUMIDITY = "humidity"
TRANSLATION_KEY_PPFD = "ppfd"
TRANSLATION_KEY_TOTAL_LIGHT_INTEGRAL = "total_light_integral"
# The data vocabulary calls this reading "dli" (ATTR_DLI/READING_DLI, the
# min_dli/max_dli options, the entity ids); the translation key follows it,
# so consumers can look a name up by the key they already have.
TRANSLATION_KEY_DLI = "dli"
TRANSLATION_KEY_DLI_24H = "dli_24h"
TRANSLATION_KEY_MAX_MOISTURE = "max_moisture"
TRANSLATION_KEY_MIN_MOISTURE = "min_moisture"
TRANSLATION_KEY_MAX_TEMPERATURE = "max_temperature"
TRANSLATION_KEY_MIN_TEMPERATURE = "min_temperature"
TRANSLATION_KEY_MAX_ILLUMINANCE = "max_illuminance"
TRANSLATION_KEY_MIN_ILLUMINANCE = "min_illuminance"
TRANSLATION_KEY_MAX_DLI = "max_dli"
TRANSLATION_KEY_MIN_DLI = "min_dli"
TRANSLATION_KEY_MAX_CONDUCTIVITY = "max_conductivity"
TRANSLATION_KEY_MIN_CONDUCTIVITY = "min_conductivity"
TRANSLATION_KEY_MAX_HUMIDITY = "max_humidity"
TRANSLATION_KEY_MIN_HUMIDITY = "min_humidity"
TRANSLATION_KEY_CO2 = "co2"
TRANSLATION_KEY_MAX_CO2 = "max_co2"
TRANSLATION_KEY_MIN_CO2 = "min_co2"
TRANSLATION_KEY_SOIL_TEMPERATURE = "soil_temperature"
TRANSLATION_KEY_MAX_SOIL_TEMPERATURE = "max_soil_temperature"
TRANSLATION_KEY_MIN_SOIL_TEMPERATURE = "min_soil_temperature"
TRANSLATION_KEY_VPD = "vpd"
TRANSLATION_KEY_NEXT_WATERING = "next_watering"
TRANSLATION_KEY_MAX_VPD = "max_vpd"
TRANSLATION_KEY_MIN_VPD = "min_vpd"
TRANSLATION_KEY_LUX_TO_PPFD = "lux_to_ppfd"


ATTR_MAX_ILLUMINANCE_HISTORY = "max_illuminance"
ATTR_LIMITS = "limits"
ATTR_MIN = "min"
ATTR_MAX = "max"
ATTR_CURRENT = "current"


DEFAULT_MIN_BATTERY_LEVEL = 20
DEFAULT_MIN_TEMPERATURE = 10
DEFAULT_MAX_TEMPERATURE = 40
# Absolute minimum/maximum allowed temperature values for thresholds, in °C.
TEMPERATURE_MIN_VALUE = -50
TEMPERATURE_MAX_VALUE = 100
# Imperial counterparts. Chosen as round numbers in °F rather than literal
# conversions of the °C bounds, so the slider extremes don't look like
# "obviously converted from Celsius" (212, -58).
TEMPERATURE_MIN_VALUE_FAHRENHEIT = -50
TEMPERATURE_MAX_VALUE_FAHRENHEIT = 200
DEFAULT_MIN_MOISTURE = 20
DEFAULT_MAX_MOISTURE = 60
DEFAULT_MIN_CONDUCTIVITY = 500
DEFAULT_MAX_CONDUCTIVITY = 3000
DEFAULT_MIN_ILLUMINANCE = 0
DEFAULT_MAX_ILLUMINANCE = 100000
DEFAULT_MIN_HUMIDITY = 20
DEFAULT_MAX_HUMIDITY = 60
DEFAULT_MIN_CO2 = 400
DEFAULT_MAX_CO2 = 2000
DEFAULT_MIN_SOIL_TEMPERATURE = 10
DEFAULT_MAX_SOIL_TEMPERATURE = 40
DEFAULT_MIN_MMOL = 2000
DEFAULT_MAX_MMOL = 20000
DEFAULT_MIN_MOL = 2
DEFAULT_MAX_MOL = 30
DEFAULT_MIN_DLI = 2
DEFAULT_MAX_DLI = 30
# Physical ceiling for DLI (mol/d⋅m²): ~65 is the maximum daily light integral
# attainable at Earth's surface. A converted OpenPlantbook value above this is
# biologically impossible and signals suspect source data, so it is clamped.
# No lower guard: legitimate deep-shade minimums round toward 0.
DLI_SANITY_MAX = 65.0
DEFAULT_MIN_VPD = 0.4
DEFAULT_MAX_VPD = 1.6

DEFAULT_IMAGE_PATH = "/config/www/images/plants/"
DEFAULT_IMAGE_LOCAL_URL = "/local/images/plants/"


DATA_SOURCE = "data_source"
DATA_SOURCE_PLANTBOOK = "OpenPlantbook"
DATA_SOURCE_MANUAL = "Manual"
DATA_SOURCE_DEFAULT = "Default values"
DATA_UPDATED = "plant_data_updated"


UNIT_PPFD = "mol/s⋅m²"
# A PPFD source's unit (micro sign as U+03BC) and its factor to UNIT_PPFD
PPFD_SOURCE_UNIT_FACTORS = {
    "μmol/s⋅m²": 1e-6,
    UNIT_PPFD: 1.0,
}
UNIT_TOTAL_LIGHT_INTEGRAL = "mol/m²"
UNIT_DLI = "mol/d⋅m²"
UNIT_VPD = "kPa"
# Note: For conductivity, use UnitOfConductivity.MICROSIEMENS_PER_CM from homeassistant.const
# Note: For CO2, use UnitOfRatio.PARTS_PER_MILLION from homeassistant.const

FLOW_WRONG_PLANT = "wrong_plant"
FLOW_RIGHT_PLANT = "right_plant"
FLOW_ERROR_NOTFOUND = "opb_notfound"
FLOW_STRING_DESCRIPTION = "desc"

FLOW_PLANT_INFO = "plant_info"
FLOW_PLANT_SPECIES = "plant_species"
FLOW_PLANT_NAME = "plant_name"
FLOW_PLANT_IMAGE = "image_url"
FLOW_PLANT_LIMITS = "limits"
FLOW_LIMITS_TEMPERATURE_UNIT = "limits_temperature_unit"

FLOW_SENSOR_TEMPERATURE = "temperature_sensor"
FLOW_SENSOR_MOISTURE = "moisture_sensor"
FLOW_SENSOR_CONDUCTIVITY = "conductivity_sensor"
FLOW_SENSOR_ILLUMINANCE = "illuminance_sensor"
FLOW_SENSOR_HUMIDITY = "humidity_sensor"
FLOW_SENSOR_CO2 = "co2_sensor"
FLOW_SENSOR_SOIL_TEMPERATURE = "soil_temperature_sensor"
FLOW_SENSOR_SOURCE_DEVICE = "source_device"

FLOW_TEMP_UNIT = "temperature_unit"
FLOW_ILLUMINANCE_TRIGGER = "illuminance_trigger"
FLOW_HUMIDITY_TRIGGER = "humidity_trigger"
FLOW_CO2_TRIGGER = "co2_trigger"
FLOW_TEMPERATURE_TRIGGER = "temperature_trigger"
FLOW_SOIL_TEMPERATURE_TRIGGER = "soil_temperature_trigger"
FLOW_DLI_TRIGGER = "dli_trigger"
FLOW_VPD_TRIGGER = "vpd_trigger"
FLOW_MOISTURE_TRIGGER = "moisture_trigger"
FLOW_CONDUCTIVITY_TRIGGER = "conductivity_trigger"

FLOW_FORCE_SPECIES_UPDATE = "force_update"

ICON_CONDUCTIVITY = "mdi:spa-outline"
ICON_DLI = "mdi:counter"
ICON_HUMIDITY = "mdi:water-percent"
ICON_CO2 = "mdi:molecule-co2"
ICON_ILLUMINANCE = "mdi:brightness-6"
ICON_MOISTURE = "mdi:water"
ICON_PPFD = "mdi:white-balance-sunny"
ICON_TEMPERATURE = "mdi:thermometer"
ICON_SOIL_TEMPERATURE = "mdi:thermometer-probe"
ICON_VPD = "mdi:water-thermometer-outline"

OPB_GET = "get"
OPB_SEARCH = "search"
OPB_SEARCH_RESULT = "search_result"
OPB_PID = "pid"
OPB_DISPLAY_PID = "display_pid"
OPB_ATTR_INCLUDE = "include"
OPB_INCLUDE_CARE = "care"

# Hysteresis: fraction of the crossed threshold (min or max) that the value
# must clear by before a problem state is removed. Prevents flapping when a
# sensor value oscillates near a threshold. Relative to the threshold itself
# (not the max-min span) so wide-range sensors with a small minimum don't get
# an over-inflated low-side margin (see issue #465).
HYSTERESIS_FRACTION = 0.05
# Moisture sensors report whole percent and flicker by up to 2 points near a
# threshold; a narrower band lets a low/ok status flap on noise alone.
MOISTURE_HYSTERESIS_MIN_BAND = 2.0

# Grace period after watering: delay before reporting moisture "high" problem
# This prevents false alarms immediately after watering when moisture spikes
# temporarily before stabilizing as water distributes through soil.
DEFAULT_MOISTURE_GRACE_PERIOD = 0
FLOW_MOISTURE_GRACE_PERIOD = "moisture_grace_period"
# A moisture rise of at least this many percentage points (e.g. 40% → 50%)
# counts as watered and starts the grace period.
MOISTURE_INCREASE_THRESHOLD = 10.0
# A conductivity rise of at least this much (µS/cm) between two readings counts
# as fertilized; well above normal reading-to-reading noise. Readings in mS/cm
# or S/cm are converted to µS/cm first.
CONDUCTIVITY_INCREASE_THRESHOLD = 200.0
# Watering is a moisture rise from the lowest reading in this window, so a slow
# fill spread over several readings still counts
CARE_DETECTION_WINDOW = timedelta(hours=6)
# A slow soak out of low counts as care once the reading is this fraction of
# the jump threshold above the lowest reading seen while low; smaller rises are
# sensor noise or a lowered minimum.
SOAK_RISE_FRACTION = 0.5

# Watering prediction: linear dry-down over the last 96 h, after the last watering
PREDICTION_WINDOW = timedelta(hours=96)
PREDICTION_MIN_SPAN = timedelta(hours=12)
# A slope needs more than one step of a sensor that reports whole percent
PREDICTION_MIN_DISTINCT_VALUES = 3
# Trusted when the dry time is known to within what the soil dries in this many
# points: about the reading-to-reading noise of a moisture sensor
PREDICTION_MAX_MARGIN_POINTS = 2.0
# Below this the window hardly moves the due date, however fast the soil dries
PREDICTION_MARGIN_FLOOR = timedelta(hours=3)

# Conductivity falls as the soil dries, so it is only judged while the moisture
# is at least this many points above the plant's minimum; drier soil keeps the
# last status.
CONDUCTIVITY_JUDGE_MOISTURE_MARGIN = 10.0

# PPFD to DLI: /1000000 * 3600 to get from microseconds to hours
PPFD_DLI_FACTOR = 0.0036
# See https://www.apogeeinstruments.com/conversion-ppfd-to-lux/
# This equals normal sunlight. Grow lights may need different values.
DEFAULT_LUX_TO_PPFD = 0.0185
CONF_LUX_TO_PPFD = "lux_to_ppfd"


SERVICE_REPLACE_SENSOR = "replace_sensor"
SERVICE_MARK_CARED = "mark_cared"
ATTR_METER_ENTITY = "meter_entity"
ATTR_NEW_SENSOR = "new_sensor"

STATE_LOW = "Low"
STATE_HIGH = "High"
STATE_DLI_LOW = "Previous DLI Low"
STATE_DLI_HIGH = "Previous DLI High"


CONF_MIN_BATTERY_LEVEL = f"min_{ATTR_BATTERY}"
CONF_MIN_TEMPERATURE = f"min_{ATTR_TEMPERATURE}"
CONF_MAX_TEMPERATURE = f"max_{ATTR_TEMPERATURE}"
CONF_MIN_MOISTURE = f"min_{ATTR_MOISTURE}"
CONF_MAX_MOISTURE = f"max_{ATTR_MOISTURE}"
CONF_MIN_CONDUCTIVITY = f"min_{ATTR_CONDUCTIVITY}"
CONF_MAX_CONDUCTIVITY = f"max_{ATTR_CONDUCTIVITY}"
CONF_MIN_ILLUMINANCE = f"min_{ATTR_ILLUMINANCE}"
CONF_MAX_ILLUMINANCE = f"max_{ATTR_ILLUMINANCE}"
CONF_MIN_HUMIDITY = f"min_{ATTR_HUMIDITY}"
CONF_MAX_HUMIDITY = f"max_{ATTR_HUMIDITY}"
CONF_MIN_CO2 = f"min_{ATTR_CO2}"
CONF_MAX_CO2 = f"max_{ATTR_CO2}"
CONF_MIN_SOIL_TEMPERATURE = f"min_{ATTR_SOIL_TEMPERATURE}"
CONF_MAX_SOIL_TEMPERATURE = f"max_{ATTR_SOIL_TEMPERATURE}"
CONF_MIN_MMOL = f"min_{ATTR_MMOL}"
CONF_MAX_MMOL = f"max_{ATTR_MMOL}"
CONF_MIN_MOL = f"min_{ATTR_MOL}"
CONF_MAX_MOL = f"max_{ATTR_MOL}"
CONF_MIN_DLI = f"min_{ATTR_DLI}"
CONF_MAX_DLI = f"max_{ATTR_DLI}"
CONF_MIN_VPD = f"min_{ATTR_VPD}"
CONF_MAX_VPD = f"max_{ATTR_VPD}"
CONF_MIN_BRIGHTNESS = "min_brightness"  # DEPRECATED. Only used for config migration
CONF_MAX_BRIGHTNESS = "max_brightness"  # DEPRECATED. Only used for config migration


CONF_CHECK_DAYS = "check_days"
CONF_SPECIES = "species"
CONF_IMAGE = "entity_picture"

CONF_PLANTBOOK = "openplantbook"
CONF_PLANTBOOK_MAPPING = {
    CONF_MIN_TEMPERATURE: "min_temp",
    CONF_MAX_TEMPERATURE: "max_temp",
    CONF_MIN_MOISTURE: "min_soil_moist",
    CONF_MAX_MOISTURE: "max_soil_moist",
    CONF_MIN_ILLUMINANCE: "min_light_lux",
    CONF_MAX_ILLUMINANCE: "max_light_lux",
    CONF_MIN_CONDUCTIVITY: "min_soil_ec",
    CONF_MAX_CONDUCTIVITY: "max_soil_ec",
    CONF_MIN_HUMIDITY: "min_env_humid",
    CONF_MAX_HUMIDITY: "max_env_humid",
    CONF_MIN_MMOL: "min_light_mmol",
    CONF_MAX_MMOL: "max_light_mmol",
    CONF_MIN_DLI: "min_dli",
    CONF_MAX_DLI: "max_dli",
    CONF_MIN_SOIL_TEMPERATURE: "min_soil_temp",
    CONF_MAX_SOIL_TEMPERATURE: "max_soil_temp",
}

# OpenPlantbook `include: care` returns these free-text fields per species.
# Order is the canonical attribute order used when exposing them.
CARE_FIELDS = ["watering", "sunlight", "soil", "pruning", "fertilization"]

# Care tasks kept in a to-do list (see care.py)
FLOW_CARE_TODO = "care_todo"
# Plant attribute: the to-do list care tasks use, or None when they are off
ATTR_CARE_TODO_LIST = "care_todo_list"
FLOW_CARE_TODO_NEW = "care_todo_new"
FLOW_FERTILIZE_INTERVAL = "fertilize_interval"
FLOW_REPOT_INTERVAL = "repot_interval"
FLOW_WATER_INTERVAL = "water_interval"
FLOW_PRUNE_INTERVAL = "prune_interval"
# Days ahead of the predicted dry day the watering item is added; 0 = off
FLOW_WATER_LEAD_DAYS = "water_lead_days"
DEFAULT_WATER_LEAD_DAYS = 1
# A fertilize item this close to the next watering moves onto the watering day
FERTILIZE_ON_WATERING_DAYS = 3

CARE_WATER = "water"
CARE_FERTILIZE = "fertilize"
CARE_REPOT = "repot"
CARE_PRUNE = "prune"
CARE_TYPES = (CARE_WATER, CARE_FERTILIZE, CARE_REPOT, CARE_PRUNE)

CARE_MODE_SENSOR = "sensor"
CARE_MODE_INTERVAL = "interval"
CARE_MODE_NONE = "none"
# Event type reported by the plant's event entity for each care type
CARE_EVENT_TYPES = {
    CARE_WATER: "watered",
    CARE_FERTILIZE: "fertilized",
    CARE_REPOT: "repotted",
    CARE_PRUNE: "pruned",
}
# Care event attribute: the local date the care was given (ISO), which can be
# earlier than the event when a list reports a completion late
ATTR_CARE_DONE = "done"
# Plant attribute and hass.data key: the care event entities by care type
ATTR_CARE_EVENTS = "care_events"
