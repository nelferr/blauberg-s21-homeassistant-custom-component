"""Fireplace mode, end to end through Home Assistant and Modbus."""
from datetime import timedelta

import pytest
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
    async_mock_service,
)

from custom_components.blauberg_s21_ext.const import DOMAIN

NORMAL = [45, 30, 71, 55, 100, 80]
FIRE = [45, 25, 71, 45, 100, 65]


async def setup(hass, unit, **options):
    entry = MockConfigEntry(
        domain=DOMAIN,
        unique_id="S21_test",
        title="Blauberg S21",
        data={"host": "127.0.0.1", "port": unit.port},
        options=options,
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


def eid(hass, platform, key):
    found = er.async_get(hass).async_get_entity_id(platform, DOMAIN, f"S21_test_{key}")
    assert found, key
    return found


async def switch(hass, on):
    await hass.services.async_call(
        "switch",
        "turn_on" if on else "turn_off",
        {"entity_id": eid(hass, "switch", "fireplace_mode")},
        blocking=True,
    )


async def slide(hass, key, value):
    await hass.services.async_call(
        "number",
        "set_value",
        {"entity_id": eid(hass, "number", key), "value": value},
        blocking=True,
    )


def number(hass, key):
    return float(hass.states.get(eid(hass, "number", key)).state)


def fireplace_state(hass):
    return hass.states.get(eid(hass, "switch", "fireplace_mode"))


async def poll(hass, entry):
    await hass.data[DOMAIN][entry.entry_id].coordinator.async_refresh()
    await hass.async_block_till_done()


async def test_setup_writes_nothing(hass, unit):
    await setup(hass, unit)
    assert unit.writes == []
    assert fireplace_state(hass).state == "off"
    for values, name in ((NORMAL, "normal"), (FIRE, "fireplace")):
        keys = [f"{name}_speed_{n}_{s}" for n in (1, 2, 3) for s in ("supply", "extract")]
        assert [number(hass, key) for key in keys] == values
    state = hass.states.get(eid(hass, "number", "fireplace_speed_2_extract"))
    assert state.name.endswith("Fireplace Medium speed extract")
    assert (state.attributes["min"], state.attributes["max"]) == (20, 100)


async def test_on_and_off_write_only_differences(hass, unit):
    await setup(hass, unit)
    await switch(hass, True)
    assert unit.presets() == FIRE
    assert unit.writes == [(8, 25), (10, 45), (12, 65)]
    assert fireplace_state(hass).state == "on"
    assert fireplace_state(hass).attributes["confirmed"] is True
    await switch(hass, False)
    assert unit.presets() == NORMAL
    assert len(unit.writes) == 6
    assert fireplace_state(hass).state == "off"


async def test_speed_changes_leave_presets_alone(hass, unit):
    await setup(hass, unit)
    await switch(hass, True)
    await hass.services.async_call(
        "climate",
        "set_fan_mode",
        {"entity_id": eid_climate(hass), "fan_mode": "high"},
        blocking=True,
    )
    assert unit.holding[2] == 3
    assert unit.presets() == FIRE


def eid_climate(hass):
    return er.async_get(hass).async_get_entity_id("climate", DOMAIN, "S21_test")


async def test_sliders_write_only_the_set_in_use(hass, unit):
    await setup(hass, unit)
    await slide(hass, "fireplace_speed_2_extract", 40)
    assert unit.writes == []
    await slide(hass, "normal_speed_2_extract", 60)
    assert unit.writes == [(10, 60)]
    await switch(hass, True)
    assert unit.presets() == [45, 25, 71, 40, 100, 65]
    await slide(hass, "normal_speed_1_extract", 35)
    assert unit.holding[8] == 25
    await slide(hass, "fireplace_speed_1_extract", 22)
    assert unit.holding[8] == 22
    await switch(hass, False)
    assert unit.presets() == [45, 35, 71, 60, 100, 80]


async def test_app_changes_are_kept(hass, unit):
    entry = await setup(hass, unit)
    unit.holding[10] = 58
    await switch(hass, True)  # no poll in between
    unit.holding[10] = 42
    await poll(hass, entry)
    assert number(hass, "fireplace_speed_2_extract") == 42
    await switch(hass, False)
    assert unit.holding[10] == 58


async def test_survives_restart(hass, unit):
    entry = await setup(hass, unit)
    await switch(hass, True)
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert fireplace_state(hass).state == "on"
    assert number(hass, "normal_speed_2_extract") == 55
    await switch(hass, False)
    assert unit.presets() == NORMAL


@pytest.mark.parametrize("restart", [False, True])
async def test_interrupted_swap_finishes_later(hass, unit, restart):
    entry = await setup(hass, unit)
    unit.fail_writes_after = 1
    with pytest.raises(HomeAssistantError):
        await switch(hass, True)
    assert unit.presets() == [45, 25, 71, 55, 100, 80]
    assert fireplace_state(hass).state == "on"
    assert fireplace_state(hass).attributes["confirmed"] is False
    # Still refusing writes: the other readings must stay available.
    await poll(hass, entry)
    assert hass.states.get(eid_climate(hass)).state == "heat"
    assert number(hass, "normal_speed_1_extract") == 30
    unit.fail_writes_after = None
    if restart:
        assert await hass.config_entries.async_reload(entry.entry_id)
        await hass.async_block_till_done()
    else:
        await poll(hass, entry)
    assert unit.presets() == FIRE
    assert fireplace_state(hass).attributes["confirmed"] is True
    await switch(hass, False)
    assert unit.presets() == NORMAL


async def test_failed_start_can_be_cancelled(hass, unit):
    await setup(hass, unit)
    unit.fail_writes_after = 1
    with pytest.raises(HomeAssistantError):
        await switch(hass, True)
    unit.fail_writes_after = None
    await switch(hass, False)
    assert unit.presets() == NORMAL


async def test_unreachable_unit_leaves_mode_off(hass, unit):
    await setup(hass, unit)
    unit.offline = True
    with pytest.raises(HomeAssistantError):
        await switch(hass, True)
    assert fireplace_state(hass).state == "off"
    assert unit.presets() == NORMAL


async def advance(hass, hours):
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(hours=hours))
    await hass.async_block_till_done(wait_background_tasks=True)


async def test_reminder(hass, unit):
    entry = await setup(hass, unit, reminder_targets=["notify.phone"], reminder_hours=6)
    calls = async_mock_service(hass, "notify", "send_message")
    await switch(hass, True)
    await advance(hass, 5.9)
    assert not calls
    await advance(hass, 6.1)
    assert len(calls) == 1
    assert calls[0].data["entity_id"] == ["notify.phone"]
    assert fireplace_state(hass).state == "on"
    assert await hass.config_entries.async_reload(entry.entry_id)
    await advance(hass, 20)
    assert len(calls) == 1


async def test_no_reminder_after_turning_off(hass, unit):
    await setup(hass, unit, reminder_targets=["notify.phone"], reminder_hours=6)
    calls = async_mock_service(hass, "notify", "send_message")
    await switch(hass, True)
    await switch(hass, False)
    await advance(hass, 7)
    assert not calls


async def test_reminder_without_phone(hass, unit):
    from homeassistant.components import persistent_notification

    await setup(hass, unit)
    await switch(hass, True)
    await advance(hass, 6.1)
    shown = persistent_notification._async_get_or_create_notifications(hass)
    assert f"{DOMAIN}_fireplace" in shown


async def test_options_flow(hass, unit):
    entry = await setup(hass, unit)
    calls = async_mock_service(hass, "notify", "send_message")
    await switch(hass, True)
    form = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        form["flow_id"], {"reminder_targets": ["notify.phone"], "reminder_hours": 2}
    )
    assert result["type"] == "create_entry"
    await hass.async_block_till_done()
    await advance(hass, 2.1)
    assert len(calls) == 1


async def test_removal_deletes_stored_presets(hass, unit, hass_storage):
    entry = await setup(hass, unit)
    assert f"{DOMAIN}.{entry.entry_id}" in hass_storage
    await hass.config_entries.async_remove(entry.entry_id)
    assert f"{DOMAIN}.{entry.entry_id}" not in hass_storage


async def test_climate_temperatures(hass, unit):
    from custom_components.blauberg_s21_ext.climate import BlS21ClimateEntity

    unit.inputs[2] = 211
    await setup(hass, unit)
    attributes = hass.states.get(eid_climate(hass)).attributes
    assert attributes["current_temperature"] == 21  # shown in whole degrees
    assert attributes["temperature"] == 24
    await hass.services.async_call(
        "climate",
        "set_temperature",
        {"entity_id": eid_climate(hass), "temperature": 22},
        blocking=True,
    )
    assert unit.holding[44] == 22
    assert hass.states.get(eid_climate(hass)).attributes["temperature"] == 22
    # Home Assistant drops these names in 2027.11.
    assert not vars(BlS21ClimateEntity).keys() & {
        "_attr_temperature_unit",
        "current_temperature",
        "target_temperature",
    }
