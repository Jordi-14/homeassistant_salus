"""Support for Salus switch devices."""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant

from .coordinator import SalusConfigEntry, SalusData, SalusDataUpdateCoordinator
from .entity import AddConfigEntryEntitiesCallback, SalusEntity, async_setup_salus_platform_entities

PARALLEL_UPDATES = 1

MULTIFUNCTION_SWITCH_MODELS = {"RS600", "SR600"}


def switch_device_registry_unique_id(
    device: Any,
    data: SalusData | None,
) -> str | None:
    """Return the physical-device UniID a grouped switch endpoint uses.

    Returns None when the switch keeps its own unique_id as the
    device-registry identifier. Shared with async_remove_config_entry_device
    so the removal guard uses the same device identity as
    SalusSwitch.device_info.
    """
    device_data = getattr(device, "data", None)
    if not isinstance(device_data, dict):
        return None

    unique_id = device_data.get("UniID")
    if not isinstance(unique_id, str):
        return None

    if getattr(device, "model", None) in MULTIFUNCTION_SWITCH_MODELS:
        return unique_id

    if data is not None and unique_id in data.cover_devices:
        return unique_id

    return None


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: SalusConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up Salus switches from a config entry."""
    async_setup_salus_platform_entities(
        config_entry,
        async_add_entities,
        SalusSwitch,
        lambda data: data.switch_devices,
    )
    # Altech settings: the client reports schedule_enabled on the master zone only,
    # optimum_start / optimum_stop on every zone, and None when unsupported.
    for entity_class in (SalusModeScheduleSwitch, SalusOptimumStartSwitch, SalusOptimumStopSwitch):
        async_setup_salus_platform_entities(
            config_entry,
            async_add_entities,
            entity_class,
            lambda data, attribute=entity_class.device_attribute: {
                device_id: device
                for device_id, device in data.climate_devices.items()
                if getattr(device, attribute, None) is not None
            },
        )


class SalusSwitch(SalusEntity, SwitchEntity):
    """Representation of a Salus switch."""

    _attr_name = None
    _data_collection = "switch_devices"

    def _device_info_unique_id(self, device: Any) -> str:
        """Group RS600/SR600 relay endpoints under their physical device."""
        unique_id = switch_device_registry_unique_id(device, self.coordinator.data)
        if unique_id is not None:
            return unique_id
        return super()._device_info_unique_id(device)

    @property
    def device_class(self) -> str | None:
        """Return the device class of the switch."""
        return self._device_attr("device_class")

    @property
    def is_on(self) -> bool | None:
        """Return true if the switch is on."""
        return self._pending_or_reported("is_on", self._device_attr("is_on"))

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Turn the switch on."""
        await self._async_run_pending_gateway_command(
            "turn on switch",
            lambda: self.coordinator.gateway.turn_on_switch_device(self._device_id),
            {"is_on": True},
        )

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn the switch off."""
        await self._async_run_pending_gateway_command(
            "turn off switch",
            lambda: self.coordinator.gateway.turn_off_switch_device(self._device_id),
            {"is_on": False},
        )


class _SalusAltechFlagSwitch(SalusEntity, SwitchEntity):
    """A 0/1 setting of an Altech thermostat."""

    _attr_entity_category = EntityCategory.CONFIG
    _data_collection = "climate_devices"
    device_attribute: str
    gateway_method: str
    unique_id_suffix: str

    def __init__(self, coordinator: SalusDataUpdateCoordinator, device_id: str) -> None:
        """Initialize the setting switch."""
        super().__init__(coordinator, device_id)
        self._attr_unique_id = f"{device_id}_{self.unique_id_suffix}"

    @property
    def is_on(self) -> bool | None:
        """Return whether the setting is enabled."""
        return self._pending_or_reported("is_on", self._device_attr(self.device_attribute))

    async def _async_set(self, enabled: bool) -> None:
        """Write the setting through the gateway method of the subclass."""
        method = getattr(self.coordinator.gateway, self.gateway_method)
        label = self.device_attribute.replace("_", " ")
        await self._async_run_pending_gateway_command(
            f"{'enable' if enabled else 'disable'} {label}",
            lambda: method(self._device_id, enabled),
            {"is_on": enabled},
        )

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Enable the setting."""
        await self._async_set(True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Disable the setting."""
        await self._async_set(False)


class SalusModeScheduleSwitch(_SalusAltechFlagSwitch):
    """Mode schedule of the Altech master zone (only the master reports it)."""

    _attr_translation_key = "mode_schedule"
    device_attribute = "schedule_enabled"
    gateway_method = "set_climate_schedule_enabled"
    unique_id_suffix = "mode_schedule"


class SalusOptimumStartSwitch(_SalusAltechFlagSwitch):
    """Optimum start of an Altech thermostat: start early to reach the setpoint on time."""

    _attr_translation_key = "optimum_start"
    device_attribute = "optimum_start"
    gateway_method = "set_climate_optimum_start"
    unique_id_suffix = "optimum_start"


class SalusOptimumStopSwitch(_SalusAltechFlagSwitch):
    """Optimum stop of an Altech thermostat: stop early before the schedule ends."""

    _attr_translation_key = "optimum_stop"
    device_attribute = "optimum_stop"
    gateway_method = "set_climate_optimum_stop"
    unique_id_suffix = "optimum_stop"
