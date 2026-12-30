"""Manual (custom) fan speed control for the Blauberg S21 integration.

Ported from jvitkauskas/homeassistant_blauberg_s21 (Zhevniak Dmytro).

The climate entity's fan modes only write the preset speed register
(HR_SPEED_MODE), so choosing "custom" put the unit into its manual speed mode
without any way to say what percentage that should be. This exposes
HR_ManualSPEED so the percentage can be set directly.
"""
from __future__ import annotations

from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import PERCENTAGE, EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import BlaubergS21Coordinator, get_data
from .climate import FAN_CUSTOM
from .entity import BlaubergS21Entity
from .fireplace import FIREPLACE, NORMAL
from .presets import SIDES, level_name


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the Blauberg S21 manual fan speed control."""
    coordinator = get_data(hass, config_entry).coordinator
    async_add_entities(
        [
            BlaubergS21ManualFanSpeedNumber(coordinator),
            *(
                BlaubergS21PresetNumber(coordinator, set_name, level, side)
                for set_name in (NORMAL, FIREPLACE)
                for level in range(1, coordinator.data.max_fan_level + 1)
                for side in SIDES
            ),
        ]
    )


class BlaubergS21PresetNumber(BlaubergS21Entity, NumberEntity):
    """Supply or extract percentage of one fan speed, normal or fireplace."""

    _attr_entity_category = EntityCategory.CONFIG
    _attr_native_step = 1
    _attr_native_unit_of_measurement = PERCENTAGE
    _attr_mode = NumberMode.SLIDER

    def __init__(
        self,
        coordinator: BlaubergS21Coordinator,
        set_name: str,
        level: int,
        side: str,
    ) -> None:
        super().__init__(coordinator, key=f"{set_name}_speed_{level}_{side}")
        device = coordinator.data
        self._set_name = set_name
        self._key = f"{level}_{side}"
        self._attr_translation_key = f"s21_{set_name}_{side}"
        self._attr_translation_placeholders = {
            "level": level_name(level, device.max_fan_level)
        }
        self._attr_icon = "mdi:fireplace" if set_name == FIREPLACE else "mdi:fan"
        self._attr_native_min_value = device.min_fan_percent
        self._attr_native_max_value = device.max_fan_percent

    @property
    def native_value(self) -> int | None:
        return self.coordinator.fireplace.value(self._set_name, self._key)

    async def async_set_native_value(self, value: float) -> None:
        await self._async_call(
            self.coordinator.fireplace.async_set_value,
            self._set_name,
            self._key,
            round(value),
        )


class BlaubergS21ManualFanSpeedNumber(BlaubergS21Entity, NumberEntity):
    """The percentage the unit runs at while its fan mode is "custom".

    The value is kept settable regardless of the current fan mode, so it can be
    dialled in before switching the climate entity over to "custom"; the unit
    stores it either way and simply ignores it while running a preset speed.
    """

    _attr_translation_key = "s21manualfanspeed"
    _attr_native_min_value = 0
    _attr_native_max_value = 100
    _attr_native_step = 1
    _attr_native_unit_of_measurement = PERCENTAGE
    _attr_mode = NumberMode.SLIDER
    # Not mdi:fan-speed-N: those denote the unit's discrete preset levels, which
    # is exactly what this control is not.
    _attr_icon = "mdi:speedometer"

    def __init__(self, coordinator: BlaubergS21Coordinator) -> None:
        super().__init__(coordinator, key="manual_fan_speed")

    @property
    def native_value(self) -> float | None:
        if (device := self.device) is None:
            return None
        return device.manual_fan_speed_percent

    @property
    def extra_state_attributes(self) -> dict[str, bool]:
        """Flag whether the unit is currently acting on this value."""
        device = self.device
        return {
            "active": bool(device is not None and device.fan_mode == 255),
            "fan_mode_required": FAN_CUSTOM,
        }

    async def async_set_native_value(self, value: float) -> None:
        await self._async_call(
            self.client.set_manual_fan_speed_percent, round(value)
        )
