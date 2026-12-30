"""Fireplace mode: swaps the unit's fan presets for a second, stored set.

The unit's own fireplace mode can only be started from a wired input, so this
rewrites the supply/extract percentage of each fan speed instead. Whichever
speed the unit is on, or is switched to, then uses the fireplace balance.
"""
from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timedelta
from typing import Any

from homeassistant.components import persistent_notification
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import CALLBACK_TYPE, HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.event import async_track_point_in_time
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import (
    CONF_REMINDER_HOURS,
    CONF_REMINDER_TARGETS,
    DEFAULT_REMINDER_HOURS,
    DOMAIN,
)
from .presets import initial_fireplace
from .pybls21.client import S21Client
from .pybls21.exceptions import ModbusCommunicationException
from .pybls21.models import ClimateDevice

_LOGGER = logging.getLogger(__name__)

NORMAL = "normal"
FIREPLACE = "fireplace"


def get_store(hass: HomeAssistant, entry_id: str) -> Store[dict[str, Any]]:
    """Return the store holding a config entry's preset sets."""
    return Store(hass, 1, f"{DOMAIN}.{entry_id}")


class FireplaceManager:
    """Owns both preset sets and decides which one is on the unit.

    The set in use mirrors the unit's registers, so changes made in the vendor
    app are kept. The other set exists only here. ``pending`` means the unit has
    not confirmed the set in use yet; until it does, its registers may be a mix
    and must not be mirrored. State is saved before the unit is written to, so
    a restart halfway through never loses the normal set.
    """

    def __init__(
        self, hass: HomeAssistant, entry: ConfigEntry, client: S21Client
    ) -> None:
        self._hass = hass
        self._entry = entry
        self._client = client
        self._store = get_store(hass, entry.entry_id)
        # Serialises polls with changes: a poll read before a swap must not be
        # mirrored into the other set after it.
        self._lock = asyncio.Lock()
        self._cancel_reminder: CALLBACK_TYPE | None = None
        self.active = False
        self.pending = False
        self.since: datetime | None = None
        self._reminded = False
        self._sets: dict[str, dict[str, int]] = {NORMAL: {}, FIREPLACE: {}}

    @property
    def set_in_use(self) -> str:
        return FIREPLACE if self.active else NORMAL

    def value(self, set_name: str, key: str) -> int | None:
        return self._sets[set_name].get(key)

    async def async_load(self) -> None:
        if (data := await self._store.async_load()) is None:
            return
        self.active = data["active"]
        self.pending = data["pending"]
        self.since = dt_util.parse_datetime(data["since"]) if data["since"] else None
        self._reminded = data["reminded"]
        self._sets = {NORMAL: data[NORMAL], FIREPLACE: data[FIREPLACE]}

    async def _async_save(self) -> None:
        await self._store.async_save(
            {
                "active": self.active,
                "pending": self.pending,
                "since": self.since.isoformat() if self.since else None,
                "reminded": self._reminded,
                **self._sets,
            }
        )

    async def async_poll(self) -> ClimateDevice:
        """Poll the unit, finishing an interrupted swap if there is one."""
        async with self._lock:
            device = await self._async_poll()
            if self.pending:
                try:
                    await self._async_apply()
                    device = await self._async_poll()
                except ModbusCommunicationException as err:
                    _LOGGER.warning("Fan presets still not confirmed: %s", err)
            return device

    async def _async_poll(self) -> ClimateDevice:
        device = await self._client.poll()
        if self.pending:
            return device
        changed = self._sets[self.set_in_use] != device.speed_presets
        self._sets[self.set_in_use] = dict(device.speed_presets)
        if not self._sets[FIREPLACE]:
            self._sets[FIREPLACE] = initial_fireplace(
                device.speed_presets, device.min_fan_percent, device.max_fan_percent
            )
            changed = True
        if changed:
            await self._async_save()
        return device

    async def _async_apply(self) -> None:
        """Write the set in use to the unit; raises if it is not confirmed."""
        await self._client.set_speed_presets(self._sets[self.set_in_use])
        self.pending = False
        await self._async_save()

    async def async_set_active(self, active: bool) -> None:
        """Turn fireplace mode on or off."""
        async with self._lock:
            if active == self.active and not self.pending:
                return
            # Pick up changes made in the app since the last poll.
            await self._async_poll()
            if active != self.active:
                self.active = active
                self.since = dt_util.utcnow() if active else None
                self._reminded = False
            self.pending = True
            await self._async_save()
            self.async_schedule_reminder()
            await self._async_apply()

    async def async_set_value(self, set_name: str, key: str, value: int) -> None:
        """Change one percentage, on the unit too if its set is in use."""
        async with self._lock:
            if set_name == self.set_in_use and not self.pending:
                await self._client.set_speed_presets({key: value})
            self._sets[set_name][key] = value
            await self._async_save()

    @callback
    def async_cancel_reminder(self) -> None:
        if self._cancel_reminder is not None:
            self._cancel_reminder()
            self._cancel_reminder = None

    @callback
    def async_schedule_reminder(self) -> None:
        """(Re)schedule the reminder from the current state and options."""
        self.async_cancel_reminder()
        hours = self._entry.options.get(CONF_REMINDER_HOURS, DEFAULT_REMINDER_HOURS)
        if not self.active or self.since is None or self._reminded or not hours:
            return
        self._cancel_reminder = async_track_point_in_time(
            self._hass, self._async_remind, self.since + timedelta(hours=hours)
        )

    async def _async_remind(self, _now: datetime) -> None:
        self._cancel_reminder = None
        if not self.active or self.since is None:
            return
        title = "Ventilation: fireplace mode is still on"
        started = dt_util.as_local(self.since).strftime("%H:%M")
        message = (
            f"Fireplace mode has been on since {started}. "
            "Turn it off once the fire is completely out."
        )
        targets = self._entry.options.get(CONF_REMINDER_TARGETS)
        sent = False
        if targets:
            try:
                await self._hass.services.async_call(
                    "notify",
                    "send_message",
                    {"title": title, "message": message},
                    target={"entity_id": targets},
                    blocking=True,
                )
                sent = True
            except HomeAssistantError as err:
                _LOGGER.warning("Could not send the fireplace reminder: %s", err)
        if not sent:
            persistent_notification.async_create(
                self._hass, message, title, f"{DOMAIN}_fireplace"
            )
        self._reminded = True
        await self._async_save()
