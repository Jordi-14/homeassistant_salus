"""HA controls through the actual Altech client command handlers (#76)."""

from dataclasses import replace
from unittest.mock import AsyncMock

import pytest
from homeassistant.components.climate import ClimateEntityFeature, HVACAction, HVACMode
from homeassistant.exceptions import ServiceValidationError
from salus_it600.gateway import IT600Gateway
from salus_it600.parsers.climate import parse_climate_device

from custom_components.salus._climate_state import (
    PRESET_ECO,
    PRESET_FOLLOW_SCHEDULE,
    PRESET_PERMANENT_HOLD,
)
from custom_components.salus.climate import SalusThermostat
from custom_components.salus.coordinator import SalusData
from tests.conftest import FakeCoordinator


def thermostat(*, hold=2, mode=4, fan=None):
    """Use diagnostic values from #76 in a synthetic, anonymized payload."""
    status = {
        "data": {"UniID": "altech-1", "Endpoint": 1, "DeviceType": 100},
        "DeviceL": {"ModelIdentifier_i": "ALTHRSQ800WRF"},
        "sZDOInfo": {"OnlineStatus_i": 1},
        "sTherS": {
            "SystemMode": mode, "RunningState": 0,
            "LocalTemperature_x100": 1900,
            "HeatingSetpoint_x100": 450 if hold == 7 else 1900,
            "CoolingSetpoint_x100": 2400,
            "MinHeatSetpoint_x100": 1900, "MaxHeatSetpoint_x100": 3100,
            "MinCoolSetpoint_x100": 1900, "MaxCoolSetpoint_x100": 3100,
        },
        "sComm": {"HoldType": hold},
    }
    if fan is not None:
        status["sFanS"] = {"FanMode": fan}
    device = parse_climate_device(status)
    assert device is not None
    coordinator = FakeCoordinator(data=SalusData(
        climate_devices={device.unique_id: device}, binary_sensor_devices={},
        sensor_devices={}, switch_devices={}, cover_devices={},
    ))
    gateway = IT600Gateway(host="192.0.2.10", euid="001E5E0D32906128", session=object())
    gateway._climate_devices[device.unique_id] = device
    gateway._make_encrypted_request = AsyncMock(return_value={
        "status": "success", "id": [{"status": "success"}],
    })
    coordinator.gateway = gateway
    return SalusThermostat(coordinator, device.unique_id), coordinator, device


def writes(coordinator):
    items = []
    for call in coordinator.gateway._make_encrypted_request.call_args_list:
        item = dict(call.args[1]["id"][0])
        assert item.pop("data")["Endpoint"] == 1
        assert "sIT600TH" not in item
        items.append(item)
    return items


def test_separate_modes_and_presets_without_inventing_fan_controls():
    entity, _, _ = thermostat()
    assert entity.hvac_modes == [
        HVACMode.OFF, HVACMode.HEAT, HVACMode.COOL, HVACMode.FAN_ONLY, HVACMode.DRY,
    ]
    assert entity.preset_modes == [
        PRESET_PERMANENT_HOLD, PRESET_FOLLOW_SCHEDULE, PRESET_ECO,
    ]
    assert entity.fan_modes is None
    assert not entity.supported_features & ClimateEntityFeature.FAN_MODE


def test_standby_keeps_its_reported_target_and_normal_limits():
    entity, _, _ = thermostat(hold=7)
    assert entity.hvac_mode == HVACMode.OFF
    assert entity.preset_mode is None
    assert entity.native_target_temperature == 4.5
    assert (entity.min_temp, entity.max_temp) == (19.0, 31.0)


async def test_off_writes_system_mode_zero_like_the_altech_app():
    entity, coordinator, _ = thermostat()
    await entity.async_set_hvac_mode(HVACMode.OFF)
    assert writes(coordinator) == [{"sTherS": {"SetSystemMode": 0}}]


def test_zone_switched_off_from_the_altech_app_shows_off():
    entity, _, _ = thermostat(hold=0, mode=0)
    assert entity.hvac_mode == HVACMode.OFF


@pytest.mark.parametrize("mode,system_mode", [(HVACMode.HEAT, 4), (HVACMode.COOL, 3)])
async def test_leaving_off_sets_mode_and_restores_manual_hold(mode, system_mode):
    entity, coordinator, _ = thermostat(hold=7)
    await entity.async_set_hvac_mode(mode)
    assert writes(coordinator) == [
        {"sTherS": {"SetSystemMode": system_mode}, "sComm": {"SetHoldType": 2}},
        {"sComm": {"SetHoldType": 2}},
    ]


@pytest.mark.parametrize("hold", [0, 10])
async def test_off_then_on_restores_the_original_schedule_or_eco(hold):
    entity, coordinator, device = thermostat(hold=hold)
    await entity.async_set_hvac_mode(HVACMode.OFF)
    off = replace(device, hold_type=7, preset_mode="Off", hvac_mode="off", hvac_action="off")
    coordinator.data.climate_devices[device.unique_id] = off
    coordinator.gateway._climate_devices[device.unique_id] = off
    await entity.async_set_hvac_mode(HVACMode.HEAT)
    assert writes(coordinator)[-1] == {"sComm": {"SetHoldType": hold}}


async def test_active_mode_change_preserves_eco():
    entity, coordinator, _ = thermostat(hold=10)
    await entity.async_set_hvac_mode(HVACMode.COOL)
    assert writes(coordinator) == [{"sTherS": {"SetSystemMode": 3}}]


@pytest.mark.parametrize("mode,key", [(4, "SetHeatingSetpoint_x100"), (3, "SetCoolingSetpoint_x100")])
async def test_temperature_uses_the_correct_system_setpoint(mode, key):
    entity, coordinator, _ = thermostat(mode=mode)
    await entity.async_set_temperature(temperature=21.5)
    assert writes(coordinator) == [{"sTherS": {key: 2150}}]


@pytest.mark.parametrize("system_mode,hvac_mode", [(7, HVACMode.FAN_ONLY), (8, HVACMode.DRY)])
def test_fan_only_and_dry_are_reported(system_mode, hvac_mode):
    entity, _, _ = thermostat(hold=0, mode=system_mode)
    assert entity.hvac_mode == hvac_mode


@pytest.mark.parametrize("hvac_mode,system_mode", [(HVACMode.FAN_ONLY, 7), (HVACMode.DRY, 8)])
async def test_fan_only_and_dry_are_written(hvac_mode, system_mode):
    entity, coordinator, _ = thermostat(hold=0)
    await entity.async_set_hvac_mode(hvac_mode)
    assert writes(coordinator) == [{"sTherS": {"SetSystemMode": system_mode}}]


@pytest.mark.parametrize("system_mode,action", [(7, HVACAction.FAN), (8, HVACAction.DRYING)])
def test_fan_only_and_dry_actions(system_mode, action):
    entity, _, _ = thermostat(hold=0, mode=system_mode)
    assert entity.hvac_action == action


def _switch_off(coordinator, device):
    """What the next poll reports once the zone is off (SystemMode 0)."""
    off = replace(device, system_mode=0, hvac_mode="off", hvac_action="off", preset_mode="Off")
    coordinator.data.climate_devices[device.unique_id] = off
    coordinator.gateway._climate_devices[device.unique_id] = off
    return off


async def test_off_then_on_resumes_the_last_mode():
    entity, coordinator, device = thermostat(hold=0, mode=3)
    assert entity.hvac_mode == HVACMode.COOL
    await entity.async_turn_off()
    _switch_off(coordinator, device)
    assert entity.hvac_mode == HVACMode.OFF
    await entity.async_turn_on()
    assert writes(coordinator) == [{"sTherS": {"SetSystemMode": 0}}, {"sTherS": {"SetSystemMode": 3}}]


async def test_choosing_a_mode_on_an_off_zone_only_writes_the_mode():
    entity, coordinator, device = thermostat(hold=0, mode=4)
    _switch_off(coordinator, device)
    await entity.async_set_hvac_mode(HVACMode.COOL)
    assert writes(coordinator) == [{"sTherS": {"SetSystemMode": 3}}]


async def test_turn_on_without_a_known_mode_asks_for_one():
    entity, coordinator, _ = thermostat(hold=0, mode=0)
    with pytest.raises(ServiceValidationError, match="Choose an HVAC mode"):
        await entity.async_turn_on()
    assert writes(coordinator) == []


def _follower(coordinator, device, modes):
    """A follower zone, as the client lists it: off and the master's mode."""
    follower = replace(device, system_mode=0, hvac_mode="off", hvac_modes=modes)
    coordinator.data.climate_devices[device.unique_id] = follower
    coordinator.gateway._climate_devices[device.unique_id] = follower


async def test_follower_offers_and_turns_on_in_the_master_mode():
    entity, coordinator, device = thermostat(hold=0, mode=0)
    _follower(coordinator, device, ("off", "cool"))
    assert entity.hvac_modes == [HVACMode.OFF, HVACMode.COOL]
    await entity.async_turn_on()
    assert writes(coordinator) == [{"sTherS": {"SetSystemMode": 3}}]


async def test_follower_cannot_turn_on_while_the_master_is_off():
    entity, coordinator, device = thermostat(hold=0, mode=0)
    _follower(coordinator, device, ("off",))
    assert entity.hvac_modes == [HVACMode.OFF]
    with pytest.raises(ServiceValidationError, match="master zone is off"):
        await entity.async_turn_on()
    assert writes(coordinator) == []
