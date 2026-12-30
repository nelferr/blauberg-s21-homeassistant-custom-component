from dataclasses import dataclass, field
from enum import Enum
from typing import List, Optional

TEMP_CELSIUS: str = "°C"

#: Meaning of IR_ALARM. Keys are the raw register values.
ALARM_STATES: dict[int, str] = {
    0: "none",
    1: "alarm",
    2: "warning",
}

#: Meaning of IR_StateFILTER. Keys are the raw register values.
FILTER_STATES: dict[int, str] = {
    0: "clean",
    1: "supply_clogged",
    2: "extract_clogged",
    3: "both_clogged",
}


class ClimateEntityFeature(int, Enum):
    TARGET_TEMPERATURE = 1
    FAN_MODE = 8


class HVACMode(str, Enum):
    OFF =       "off"
    HEAT =      "heat"
    COOL =      "cool"
    AUTO =      "auto"
    FAN_ONLY =  "fan_only"


class HVACAction(str, Enum):
    COOLING =   "cooling"
    FAN =       "fan"
    HEATING =   "heating"
    IDLE =      "idle"
    OFF =       "off"


@dataclass
class ClimateDevice:
    available:                  bool
    name:                       str
    unique_id:                  str
    temperature_unit:           str
    precision:                  float
    current_temperature:        float
    target_temperature:         float
    target_temperature_step:    float
    max_temp:                   float
    min_temp:                   float
    hvac_mode:                  str
    hvac_action:                str
    hvac_modes:                 List[str]
    supported_features:         int
    manufacturer:               str
    is_boosting:                bool
    current_intake_temperature: float
    manual_fan_speed_percent:   int
    max_fan_level:              int
    filter_state:               int
    alarm_state:                int
    supply_fan_speed:           int
    extract_fan_speed:          int

    current_intake_temperature_out: float
    current_outlet_temperature_in:  float
    current_outlet_temperature_out: float
    is_timer:                       bool
    is_schedule_mode:               bool
    alarm_codes:                    list[int] = field(default_factory=list)

    current_humidity: Optional[float] = None
    fan_mode:         Optional[int] = None
    fan_modes:        Optional[List[int]] = None
    model:            Optional[str] = None
    sw_version:       Optional[str] = None

    filter_countdown:        Optional[int] = None
    timer_countdown:         Optional[str] = None
    pressure_air_incoming:   Optional[int] = None
    pressure_air_outgoing:   Optional[int] = None
    fan_level_schedule_mode: Optional[int] = None
    fan_level_manual_mode:   Optional[int] = None
    bypass_type:             Optional[int] = None
    bypass_mode:             Optional[int] = None

    supply_airflow:          Optional[int] = None
    extract_airflow:         Optional[int] = None
    supply_fan_percent:      Optional[int] = None
    extract_fan_percent:     Optional[int] = None
    total_working_minutes:   Optional[int] = None
    bypass_status:           Optional[int] = None
    alarm_description:       Optional[str] = None
    filter_description:      Optional[str] = None

    #: Fan percentage per speed and side, e.g. {"1_supply": 45, "1_extract": 30}
    speed_presets:           dict[str, int] = field(default_factory=dict)
    min_fan_percent:         int = 0
    max_fan_percent:         int = 100
