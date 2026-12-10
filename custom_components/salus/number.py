"""Support for Salus number entities: Altech control box zone damper angles."""

from __future__ import annotations

from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.const import DEGREE, EntityCategory, UnitOfTemperature
from homeassistant.core import HomeAssistant

from .coordinator import SalusConfigEntry, SalusDataUpdateCoordinator
from .entity import AddConfigEntryEntitiesCallback, SalusEntity, async_setup_salus_platform_entities

PARALLEL_UPDATES = 1

DAMPER_SENSOR_SUFFIXES = ("_damper_min", "_damper_max")


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: SalusConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up Salus number entities from a config entry."""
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
