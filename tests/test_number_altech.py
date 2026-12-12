"""Tests for the Altech number entities: control box zone damper angles and temperature offset."""

from __future__ import annotations

import pytest
from homeassistant.const import EntityCategory
from homeassistant.exceptions import ServiceValidationError

from custom_components.salus.const import DOMAIN
from custom_components.salus.coordinator import SalusData
from custom_components.salus.number import (
    SalusDamperAngleNumber,
    SalusTemperatureOffsetNumber,
    async_setup_entry,
)
from tests.conftest import FakeCoordinator, make_climate_device, make_sensor_device
from tests.ha_helpers import device_info_dict

BOX = "001e5e0900000001"
DAMPER_MAX = f"{BOX}_zone2_damper_max"


def _coordinator():
    box = make_sensor_device(
        BOX, "ALTHCU800 Control Box 1", model="ALTHRCU800", state=0, unit_of_measurement=None,
        device_class=None, data={"UniID": BOX, "Endpoint": 1},
    )
    damper = make_sensor_device(
        DAMPER_MAX, "ALTHCU800 Control Box 1 Zone 1 damper max", model="ALTHRCU800", state=90,
        unit_of_measurement="°", device_class=None, parent_unique_id=BOX,
        entity_category="diagnostic", data={"UniID": BOX, "Endpoint": 2},
    )
    data = SalusData(
        climate_devices={},
        binary_sensor_devices={},
        switch_devices={},
        cover_devices={},
        sensor_devices={BOX: box, DAMPER_MAX: damper},
    )
    return FakeCoordinator(data=data)


def test_entity_attributes():
    entity = SalusDamperAngleNumber(_coordinator(), DAMPER_MAX)
    assert entity.unique_id == f"{DAMPER_MAX}_setting"
    assert entity.name == "Zone 1 damper max setting"
    assert entity.entity_category == EntityCategory.CONFIG
    assert entity.entity_registry_enabled_default is False
    assert (entity.native_min_value, entity.native_max_value, entity.native_unit_of_measurement) == (0, 90, "°")
    assert entity.native_value == 90
    assert device_info_dict(entity.device_info)["identifiers"] == {(DOMAIN, BOX)}


async def test_set_value():
    coord = _coordinator()
    entity = SalusDamperAngleNumber(coord, DAMPER_MAX)
    await entity.async_set_native_value(60.0)
    assert ("set_control_box_zone_damper", DAMPER_MAX, 60) in coord.gateway.calls
    assert entity.native_value == 60
    assert coord.refresh_requests == 1


async def test_rejected_value_reverts():
    coord = _coordinator()
    coord.gateway.command_error = ValueError("The maximum angle cannot be below the minimum (5°)")
    entity = SalusDamperAngleNumber(coord, DAMPER_MAX)
    with pytest.raises(ServiceValidationError, match="minimum"):
        await entity.async_set_native_value(2)
    assert entity.native_value == 90


def _offset_entity(offset):
    device = make_climate_device(unique_id="zone_001", model="ALTHRSQ800WRF")
    device.temperature_offset = offset
    data = SalusData(
        climate_devices={"zone_001": device},
        binary_sensor_devices={},
        switch_devices={},
        cover_devices={},
        sensor_devices={},
    )
    coord = FakeCoordinator(data=data)
    return coord, SalusTemperatureOffsetNumber(coord, "zone_001")


def test_temperature_offset_attributes():
    _, entity = _offset_entity(-1.5)
    assert entity.unique_id == "zone_001_temperature_offset"
    assert entity.translation_key == "temperature_offset"
    assert entity.entity_category == EntityCategory.CONFIG
    assert (entity.native_min_value, entity.native_max_value, entity.native_step) == (-3.0, 3.0, 0.1)
    assert entity.native_value == -1.5
    assert entity.device_class is None


async def test_set_temperature_offset():
    coord, entity = _offset_entity(0.0)
    await entity.async_set_native_value(0.7000001)
    assert ("set_climate_temperature_offset", "zone_001", 0.7) in coord.gateway.calls
    assert entity.native_value == 0.7


async def test_numbers_for_dampers_and_altech_offsets_only():
    from types import SimpleNamespace
    from unittest.mock import Mock

    coord = _coordinator()
    zone = make_climate_device(unique_id="zone_001", model="ALTHRSQ800WRF")
    zone.temperature_offset = 0.0
    other = make_climate_device(unique_id="sq610", model="SQ610RF")
    coord.data.climate_devices.update({"zone_001": zone, "sq610": other})
    coord.async_add_listener = Mock(return_value=lambda: None)
    entry = SimpleNamespace(runtime_data=SimpleNamespace(coordinator=coord), async_on_unload=Mock())
    add_entities = Mock()

    await async_setup_entry(None, entry, add_entities)

    unique_ids = sorted(e.unique_id for call in add_entities.call_args_list for e in call.args[0])
    assert unique_ids == [f"{DAMPER_MAX}_setting", "zone_001_temperature_offset"]


def test_non_numeric_damper_state_is_unknown():
    coord = _coordinator()
    coord.data.sensor_devices[DAMPER_MAX].state = "n/a"
    assert SalusDamperAngleNumber(coord, DAMPER_MAX).native_value is None
