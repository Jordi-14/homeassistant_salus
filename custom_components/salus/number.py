"""Support for Salus number entities.

Currently:

- `SalusMiniTrvRefreshIntervalNumber`: gateway-wide it600MINITRV refresh
  interval, added once the gateway reports a MiniTRV.
- `SalusDamperAngleNumber`: Altech control box zone damper min / max angle,
  disabled by default.
- `SalusTemperatureOffsetNumber`: Altech thermostat temperature offset.

Add further number entities to `async_setup_entry`, each with its own discovery.
"""

from __future__ import annotations

import logging
from typing import Any

from homeassistant.components.number import NumberEntity, NumberMode, RestoreNumber
from homeassistant.const import DEGREE, EntityCategory, UnitOfTemperature, UnitOfTime
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.device_registry import DeviceInfo
from salus_it600.device_models import MODEL_MINI_TRV

from .const import (
    DOMAIN,
    MAX_MINI_TRV_REFRESH_INTERVAL_MINUTES,
    MIN_MINI_TRV_REFRESH_INTERVAL_MINUTES,
)
from .coordinator import SalusConfigEntry, SalusData, SalusDataUpdateCoordinator
from .entity import AddConfigEntryEntitiesCallback, SalusEntity, async_setup_salus_platform_entities

_LOGGER = logging.getLogger(__name__)

# The Altech numbers write to the gateway, one at a time.
PARALLEL_UPDATES = 1

DAMPER_SENSOR_SUFFIXES = ("_damper_min", "_damper_max")


def _has_mini_trv(data: SalusData | None) -> bool:
    """Return whether the gateway reports at least one it600MINITRV."""
    if data is None:
        return False
    return any(
        getattr(device, "model", None) == MODEL_MINI_TRV
        and not getattr(device, "parent_unique_id", None)
        for device in data.binary_sensor_devices.values()
    )


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: SalusConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up Salus number entities from a config entry."""
    coordinator = config_entry.runtime_data.coordinator

    # MiniTRV refresh interval: one per gateway, once it reports a MiniTRV.
    added = False

    @callback
    def _async_add_when_mini_trv_present() -> None:
        nonlocal added
        if added or not _has_mini_trv(coordinator.data):
            return
        added = True
        async_add_entities([SalusMiniTrvRefreshIntervalNumber(coordinator)])

    _async_add_when_mini_trv_present()
    config_entry.async_on_unload(
        coordinator.async_add_listener(_async_add_when_mini_trv_present)
    )

    # One setter per zone damper min / max sensor reported by the control box.
    async_setup_salus_platform_entities(
        config_entry,
        async_add_entities,
        SalusDamperAngleNumber,
        lambda data: {
            sensor_id: sensor
            for sensor_id, sensor in data.sensor_devices.items()
            if sensor_id.endswith(DAMPER_SENSOR_SUFFIXES)
        },
    )
    # The client reports temperature_offset on every Altech thermostat.
    async_setup_salus_platform_entities(
        config_entry,
        async_add_entities,
        SalusTemperatureOffsetNumber,
        lambda data: {
            device_id: device
            for device_id, device in data.climate_devices.items()
            if getattr(device, "temperature_offset", None) is not None
        },
    )


class SalusMiniTrvRefreshIntervalNumber(RestoreNumber):
    """Minutes a MiniTRV can go without a report before one is requested; 0 is off.

    Off by default: the Salus app never requests reports on a schedule, and the
    effect on TRV battery life has not been measured. The client sends requests
    during regular polls, so the effective resolution is the poll interval.
    """

    _attr_has_entity_name = True
    _attr_translation_key = "mini_trv_refresh_interval"
    _attr_entity_category = EntityCategory.CONFIG
    _attr_mode = NumberMode.BOX
    _attr_native_min_value = 0
    _attr_native_max_value = MAX_MINI_TRV_REFRESH_INTERVAL_MINUTES
    _attr_native_step = 1
    _attr_native_unit_of_measurement = UnitOfTime.MINUTES
    _attr_should_poll = False

    def __init__(self, coordinator: SalusDataUpdateCoordinator) -> None:
        """Initialize the entity on the gateway device from the client's value."""
        self._gateway = coordinator.gateway
        self._attr_unique_id = f"{coordinator.gateway_id}_mini_trv_refresh_interval"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, coordinator.gateway_id)}
        )
        # Read, not just assigned: on a client without this property, assigning
        # would silently create an unused attribute, but reading raises.
        seconds = self._gateway.mini_trv_request_report_after
        self._attr_native_value = 0 if seconds is None else seconds / 60

    async def async_added_to_hass(self) -> None:
        """Restore the last interval and pass it to the client."""
        await super().async_added_to_hass()
        last = await self.async_get_last_number_data()
        if last is None or last.native_value is None:
            return
        try:
            self._apply(last.native_value)
        except ServiceValidationError as ex:
            _LOGGER.warning("Not restoring MiniTRV refresh interval: %s", ex)

    async def async_set_native_value(self, value: float) -> None:
        """Change the interval; the next gateway poll uses it."""
        self._apply(value)
        self.async_write_ha_state()

    def _apply(self, minutes: Any) -> None:
        """Validate minutes and set the client's MiniTRV refresh interval."""
        if not isinstance(minutes, (int, float)) or not (
            minutes == 0
            or MIN_MINI_TRV_REFRESH_INTERVAL_MINUTES
            <= minutes
            <= MAX_MINI_TRV_REFRESH_INTERVAL_MINUTES
        ):
            raise ServiceValidationError(
                "MiniTRV refresh interval must be 0 (off) or "
                f"{MIN_MINI_TRV_REFRESH_INTERVAL_MINUTES}-"
                f"{MAX_MINI_TRV_REFRESH_INTERVAL_MINUTES} minutes, got {minutes}"
            )
        self._gateway.mini_trv_request_report_after = (
            minutes * 60 if minutes else None
        )
        self._attr_native_value = minutes


class SalusDamperAngleNumber(SalusEntity, NumberEntity):
    """Minimum or maximum opening angle of an Altech control box zone damper."""

    _attr_entity_category = EntityCategory.CONFIG
    # Changes the airflow of the installation: enable it on purpose.
    _attr_entity_registry_enabled_default = False
    _attr_native_min_value = 0
    _attr_native_max_value = 90
    _attr_native_step = 1
    _attr_native_unit_of_measurement = DEGREE
    _attr_mode = NumberMode.BOX
    _attr_icon = "mdi:valve"
    _data_collection = "sensor_devices"

    def __init__(self, coordinator: SalusDataUpdateCoordinator, device_id: str) -> None:
        """Initialize the damper angle setter from its damper sensor."""
        super().__init__(coordinator, device_id)
        self._attr_unique_id = f"{device_id}_setting"
        self._set_child_entity_name_metadata(self._device)
        base = getattr(self, "_attr_name", None) or device_id
        self._attr_translation_key = None
        self._attr_name = f"{base} setting"

    @property
    def native_value(self) -> float | None:
        """Return the angle reported by the damper sensor."""
        value = self._pending_or_reported("native_value", self._device_attr("state"))
        return float(value) if isinstance(value, int | float) and not isinstance(value, bool) else None

    async def async_set_native_value(self, value: float) -> None:
        """Write the new angle to the zone damper."""
        angle = round(value)
        await self._async_run_pending_gateway_command(
            "set damper angle",
            lambda: self.coordinator.gateway.set_control_box_zone_damper(self._device_id, angle),
            {"native_value": angle},
        )


class SalusTemperatureOffsetNumber(SalusEntity, NumberEntity):
    """Offset an Altech thermostat adds to the temperature it measures."""

    _attr_entity_category = EntityCategory.CONFIG
    _attr_translation_key = "temperature_offset"
    _attr_native_min_value = -3.0
    _attr_native_max_value = 3.0
    _attr_native_step = 0.1
    # No temperature device class: HA would convert an offset like an absolute temperature.
    _attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS
    _attr_mode = NumberMode.BOX
    _data_collection = "climate_devices"

    def __init__(self, coordinator: SalusDataUpdateCoordinator, device_id: str) -> None:
        """Initialize the temperature offset of one thermostat."""
        super().__init__(coordinator, device_id)
        self._attr_unique_id = f"{device_id}_temperature_offset"

    @property
    def native_value(self) -> float | None:
        """Return the current offset."""
        return self._pending_or_reported("native_value", self._device_attr("temperature_offset"))

    async def async_set_native_value(self, value: float) -> None:
        """Write the new offset."""
        offset = round(value, 1)
        await self._async_run_pending_gateway_command(
            "set temperature offset",
            lambda: self.coordinator.gateway.set_climate_temperature_offset(self._device_id, offset),
            {"native_value": offset},
        )
