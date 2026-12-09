"""Tests for the Salus switch entity."""

from __future__ import annotations

import asyncio

import pytest
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from salus_it600.exceptions import IT600ConnectionError

import custom_components.salus.entity as salus_entity
from custom_components.salus.const import DOMAIN
from custom_components.salus.coordinator import SalusData
from custom_components.salus.switch import SalusSwitch
from tests.conftest import FakeCoordinator, make_cover_device, make_switch_device
from tests.ha_helpers import device_info_dict


def _coordinator_with_switches(*devices, cover_devices=()):
    """Create a FakeCoordinator with switch devices."""
    data = SalusData(
        climate_devices={},
        binary_sensor_devices={},
        switch_devices={d.unique_id: d for d in devices},
        cover_devices={d.unique_id: d for d in cover_devices},
        sensor_devices={},
    )
    return FakeCoordinator(data=data)


class TestSalusSwitchProperties:
    """Test switch entity property delegation."""

    def test_unique_id(self):
        device = make_switch_device(unique_id="switch_001_1")
        coord = _coordinator_with_switches(device)
        entity = SalusSwitch(coord, "switch_001_1")
        assert entity.unique_id == "switch_001_1"

    def test_is_on_true(self):
        device = make_switch_device(is_on=True)
        coord = _coordinator_with_switches(device)
        entity = SalusSwitch(coord, device.unique_id)
        assert entity.is_on is True

    def test_is_on_false(self):
        device = make_switch_device(is_on=False)
        coord = _coordinator_with_switches(device)
        entity = SalusSwitch(coord, device.unique_id)
        assert entity.is_on is False

    def test_device_class_outlet(self):
        device = make_switch_device(device_class="outlet")
        coord = _coordinator_with_switches(device)
        entity = SalusSwitch(coord, device.unique_id)
        assert entity.device_class == "outlet"

    def test_device_info(self):
        device = make_switch_device(unique_id="switch_001", model="SP600")
        coord = _coordinator_with_switches(device)
        entity = SalusSwitch(coord, "switch_001")
        info = device_info_dict(entity.device_info)
        assert info["manufacturer"] == "SALUS"
        assert info["model"] == "SP600"
        assert (DOMAIN, "switch_001") in info["identifiers"]

    def test_rs600_device_info_uses_base_uni_id(self):
        device = make_switch_device(
            unique_id="rs600_001_1",
            model="RS600",
            data={"UniID": "rs600_001", "Endpoint": 1},
        )
        coord = _coordinator_with_switches(device)
        entity = SalusSwitch(coord, "rs600_001_1")
        info = device_info_dict(entity.device_info)
        assert (DOMAIN, "rs600_001") in info["identifiers"]

    def test_switch_endpoint_with_matching_cover_uses_base_uni_id(self):
        cover = make_cover_device(unique_id="rs600_001", model="RS600")
        device = make_switch_device(
            unique_id="rs600_001_1",
            model=None,
            data={"UniID": "rs600_001", "Endpoint": 1},
        )
        coord = _coordinator_with_switches(device, cover_devices=(cover,))
        entity = SalusSwitch(coord, "rs600_001_1")
        info = device_info_dict(entity.device_info)
        assert (DOMAIN, "rs600_001") in info["identifiers"]

    def test_sr600_device_info_uses_base_uni_id(self):
        device = make_switch_device(
            unique_id="sr600_001_1",
            model="SR600",
            data={"UniID": "sr600_001", "Endpoint": 1},
        )
        coord = _coordinator_with_switches(device)
        entity = SalusSwitch(coord, "sr600_001_1")
        info = device_info_dict(entity.device_info)
        assert (DOMAIN, "sr600_001") in info["identifiers"]

    def test_available_true(self):
        device = make_switch_device(available=True)
        coord = _coordinator_with_switches(device)
        entity = SalusSwitch(coord, device.unique_id)
        assert entity.available is True

    def test_available_false(self):
        device = make_switch_device(available=False)
        coord = _coordinator_with_switches(device)
        entity = SalusSwitch(coord, device.unique_id)
        assert entity.available is False


class TestSalusSwitchCommands:
    """Test switch command forwarding."""

    async def test_turn_on(self):
        device = make_switch_device(unique_id="switch_001_1")
        coord = _coordinator_with_switches(device)
        entity = SalusSwitch(coord, device.unique_id)
        await entity.async_turn_on()
        assert ("turn_on_switch", "switch_001_1") in coord.gateway.calls

    async def test_turn_off(self):
        device = make_switch_device(unique_id="switch_001_1")
        coord = _coordinator_with_switches(device)
        entity = SalusSwitch(coord, device.unique_id)
        await entity.async_turn_off()
        assert ("turn_off_switch", "switch_001_1") in coord.gateway.calls

    async def test_turn_on_triggers_refresh(self):
        device = make_switch_device()
        coord = _coordinator_with_switches(device)
        entity = SalusSwitch(coord, device.unique_id)
        await entity.async_turn_on()
        assert coord.refresh_requests == 1

    async def test_turn_on_exposes_pending_state_until_confirmation(self):
        device = make_switch_device(is_on=False)
        coord = _coordinator_with_switches(device)
        entity = SalusSwitch(coord, device.unique_id)

        await entity.async_turn_on()

        assert entity.is_on is True

        device.is_on = True
        assert entity.is_on is True

        device.is_on = False
        assert entity.is_on is False

    async def test_turn_off_triggers_refresh(self):
        device = make_switch_device()
        coord = _coordinator_with_switches(device)
        entity = SalusSwitch(coord, device.unique_id)
        await entity.async_turn_off()
        assert coord.refresh_requests == 1

    async def test_turn_off_exposes_pending_state_until_confirmation(self):
        device = make_switch_device(is_on=True)
        coord = _coordinator_with_switches(device)
        entity = SalusSwitch(coord, device.unique_id)

        await entity.async_turn_off()

        assert entity.is_on is False

        device.is_on = False
        assert entity.is_on is False

        device.is_on = True
        assert entity.is_on is True

    async def test_gateway_error_raises(self):
        device = make_switch_device()
        coord = _coordinator_with_switches(device)
        coord.gateway.command_error = IT600ConnectionError("timeout")
        entity = SalusSwitch(coord, device.unique_id)
        with pytest.raises(HomeAssistantError, match="Failed to"):
            await entity.async_turn_on()

    @pytest.mark.parametrize(
        "error",
        [
            ValueError("setpoint out of range"),
            KeyError("switch device not found with id: switch_001_1"),
        ],
    )
    async def test_client_validation_error_raises_service_validation_error(
        self, error
    ):
        device = make_switch_device()
        coord = _coordinator_with_switches(device)
        coord.gateway.command_error = error
        entity = SalusSwitch(coord, device.unique_id)
        with pytest.raises(ServiceValidationError, match="Cannot turn on switch"):
            await entity.async_turn_on()
        assert entity.is_on is False

    async def test_command_timeout_raises_home_assistant_error(self, monkeypatch):
        device = make_switch_device(is_on=False)
        coord = _coordinator_with_switches(device)
        monkeypatch.setattr(salus_entity, "GATEWAY_COMMAND_TIMEOUT_SECONDS", 0.01)

        async def hang(device_id: str) -> None:
            await asyncio.sleep(1)

        coord.gateway.turn_on_switch_device = hang
        entity = SalusSwitch(coord, device.unique_id)
        with pytest.raises(
            HomeAssistantError, match="did not respond in time"
        ) as exc_info:
            await entity.async_turn_on()
        assert not isinstance(exc_info.value, ServiceValidationError)
        assert entity.is_on is False
        assert coord.refresh_requests == 0
