"""Altech holiday mode on the climate entity."""

from __future__ import annotations

from datetime import datetime
from types import SimpleNamespace
from unittest.mock import Mock, patch

import pytest

try:
    import probatio as vol
except ImportError:  # Home Assistant before 2026.12
    import voluptuous as vol
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv
from homeassistant.util import dt as dt_util

from custom_components.salus._climate_state import PRESET_AWAY, PRESET_FOLLOW_SCHEDULE
from custom_components.salus.climate import (
    SERVICE_CANCEL_HOLIDAY,
    SERVICE_SET_HOLIDAY,
    SalusThermostat,
    async_setup_entry,
)
from custom_components.salus.coordinator import SalusData
from tests.conftest import FakeCoordinator, make_climate_device, make_fc600_device


def _altech(holiday: bool):
    device = make_fc600_device(unique_id="zone-1", name="Zone 1")
    device.model = "ALTHRSQ800WRF"
    device.hvac_modes = ["off", "heat", "cool", "fan_only", "dry"]
    device.holiday_start = datetime(2030, 1, 1, 16, 31) if holiday else None
    device.holiday_end = datetime(2030, 1, 1, 16, 40) if holiday else None
    if holiday:
        device.preset_mode = "Away"
        device.preset_modes = [*device.preset_modes, "Away"]
        device.hold_type = 3
    return device


def _entity(device):
    data = SalusData(
        climate_devices={device.unique_id: device},
        binary_sensor_devices={},
        switch_devices={},
        cover_devices={},
        sensor_devices={},
    )
    coord = FakeCoordinator(data=data)
    return coord, SalusThermostat(coord, device.unique_id)


def test_holiday_shows_as_away_with_its_dates():
    _, entity = _entity(_altech(holiday=True))
    assert entity.preset_mode == PRESET_AWAY
    assert PRESET_AWAY in entity.preset_modes
    assert entity.extra_state_attributes["holiday_start"] == "2030-01-01T16:31:00"
    assert entity.extra_state_attributes["holiday_end"] == "2030-01-01T16:40:00"


def test_no_holiday():
    _, entity = _entity(_altech(holiday=False))
    assert entity.preset_mode == PRESET_FOLLOW_SCHEDULE
    assert PRESET_AWAY not in entity.preset_modes
    assert "holiday_end" not in entity.extra_state_attributes


async def test_selecting_away_points_to_the_holiday_action():
    coord, entity = _entity(_altech(holiday=True))
    with pytest.raises(ServiceValidationError, match="set_holiday"):
        await entity.async_set_preset_mode(PRESET_AWAY)
    assert coord.gateway.calls == []


async def test_set_holiday_sends_local_naive_dates():
    coord, entity = _entity(_altech(holiday=False))
    end = dt_util.as_utc(dt_util.as_local(datetime(2027, 1, 10, 18, 0)))
    await entity.async_set_holiday(end=end, hvac_mode="off", temperature=19)
    ((method, device_id, sent_end, kwargs),) = coord.gateway.calls
    assert (method, device_id) == ("set_climate_holiday", "zone-1")
    assert sent_end == datetime(2027, 1, 10, 18, 0)
    assert kwargs["hvac_mode"] == "off"
    assert kwargs["temperature"] == 19
    assert kwargs["start"].tzinfo is None
    assert coord.refresh_requests == 1


async def test_holiday_temperature_needs_a_mode():
    coord, entity = _entity(_altech(holiday=False))
    with pytest.raises(ServiceValidationError):
        await entity.async_set_holiday(end=datetime(2099, 1, 1), temperature=25)
    assert coord.gateway.calls == []


async def test_cancel_holiday():
    coord, entity = _entity(_altech(holiday=True))
    await entity.async_cancel_holiday()
    assert coord.gateway.calls == [("cancel_climate_holiday", "zone-1")]


@pytest.mark.parametrize("method", ["async_set_holiday", "async_cancel_holiday"])
async def test_holiday_services_reject_other_thermostats(method):
    coord, entity = _entity(make_climate_device())
    kwargs = {"end": datetime(2027, 1, 1)} if method == "async_set_holiday" else {}
    with pytest.raises(ServiceValidationError, match="Altech"):
        await getattr(entity, method)(**kwargs)
    assert coord.gateway.calls == []


async def test_holiday_actions_are_registered_with_a_validated_schema():
    coord, _ = _entity(_altech(holiday=False))
    coord.async_add_listener = Mock(return_value=lambda: None)
    entry = SimpleNamespace(runtime_data=SimpleNamespace(coordinator=coord), async_on_unload=Mock())
    platform = Mock()
    with patch(
        "custom_components.salus.climate.entity_platform.async_get_current_platform",
        return_value=platform,
    ):
        await async_setup_entry(None, entry, Mock())

    calls = {call.args[0]: call.args[1:] for call in platform.async_register_entity_service.call_args_list}
    assert calls[SERVICE_CANCEL_HOLIDAY] == ({}, "async_cancel_holiday")
    fields, method = calls[SERVICE_SET_HOLIDAY]
    assert method == "async_set_holiday"
    schema = cv.make_entity_service_schema(fields)
    data = schema({"entity_id": "climate.zone_1", "end": "2027-01-10 18:00", "hvac_mode": "off", "temperature": "19"})
    assert data["end"] == datetime(2027, 1, 10, 18, 0)
    assert data["temperature"] == 19.0
    for bad in ({"temperature": 80}, {"hvac_mode": "dry"}, {}):
        payload = {"entity_id": "climate.zone_1", "end": "2027-01-10 18:00", **bad}
        if not bad:
            payload.pop("end")
        with pytest.raises(vol.Invalid):
            schema(payload)
