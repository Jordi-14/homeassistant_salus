"""Support for Salus climate devices."""

from __future__ import annotations

import logging
from datetime import datetime
from typing import Any

try:
    import probatio as vol
except ImportError:  # Home Assistant before 2026.12
    import voluptuous as vol
from homeassistant.components.climate import ClimateEntity
from homeassistant.components.climate.const import (
    ClimateEntityFeature,
    HVACAction,
    HVACMode,
)
from homeassistant.const import ATTR_TEMPERATURE
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import entity_platform
from homeassistant.util import dt as dt_util
from salus_it600.const import HoldType
from salus_it600.device_models import (
    SQ610_HOLD_AUTO,
    SQ610_HOLD_AWAY,
    SQ610_HOLD_PERMANENT,
    SQ610_HOLD_STANDBY,
    SQ610_MODE_COOL,
    is_altech_model,
)
from salus_it600.models import running_state_is_cooling

from ._climate_state import (
    HA_TO_RAW_FAN_MODE,
    PRESET_AWAY,
    PRESET_ECO,
    PRESET_FOLLOW_SCHEDULE,
    PRESET_PERMANENT_HOLD,
    PRESET_SCHEDULE_OVERRIDE,
    PRESET_STANDBY,
    RAW_PRESET_AWAY,
    RAW_PRESET_ECO,
    RAW_PRESET_FOLLOW_SCHEDULE,
    RAW_PRESET_OFF,
    RAW_PRESET_PERMANENT_HOLD,
    RAW_PRESET_SCHEDULE_OVERRIDE,
    ClimateCapabilities,
    ClimateViewState,
    build_climate_capabilities,
    build_climate_view_state,
    is_fc600_device,
    is_sq610_device,
)
from .const import TARGET_TEMPERATURE_DEBOUNCE_SECONDS
from .coordinator import SalusConfigEntry, SalusDataUpdateCoordinator
from .entity import AddConfigEntryEntitiesCallback, SalusEntity, async_setup_salus_platform_entities

_LOGGER = logging.getLogger(__name__)

PARALLEL_UPDATES = 1
SERVICE_SET_HOLIDAY = "set_holiday"
SERVICE_CANCEL_HOLIDAY = "cancel_holiday"
TARGET_TEMPERATURE_CONFIRMATION_EPSILON = 0.01

# Home Assistant 2026.11 renamed the climate temperature properties to native_*.
_HA_HAS_NATIVE_CLIMATE_TEMPERATURES = hasattr(ClimateEntity, "native_temperature_unit")

SQ610_RESUME_PRESET_TO_RAW = {
    PRESET_FOLLOW_SCHEDULE: RAW_PRESET_FOLLOW_SCHEDULE,
    PRESET_PERMANENT_HOLD: RAW_PRESET_PERMANENT_HOLD,
    PRESET_AWAY: RAW_PRESET_AWAY,
}
FC600_RESUME_PRESET_TO_RAW = {
    PRESET_FOLLOW_SCHEDULE: RAW_PRESET_FOLLOW_SCHEDULE,
    PRESET_PERMANENT_HOLD: RAW_PRESET_PERMANENT_HOLD,
    PRESET_ECO: RAW_PRESET_ECO,
}
SQ610_HOLD_TO_PRESET = {
    SQ610_HOLD_AUTO: PRESET_FOLLOW_SCHEDULE,
    SQ610_HOLD_PERMANENT: PRESET_PERMANENT_HOLD,
    SQ610_HOLD_AWAY: PRESET_AWAY,
    HoldType.TEMPORARY_HOLD: PRESET_SCHEDULE_OVERRIDE,
    SQ610_HOLD_STANDBY: None,
}
SQ610_RAW_PRESET_TO_PRESET = {
    RAW_PRESET_FOLLOW_SCHEDULE: PRESET_FOLLOW_SCHEDULE,
    RAW_PRESET_PERMANENT_HOLD: PRESET_PERMANENT_HOLD,
    RAW_PRESET_AWAY: PRESET_AWAY,
    RAW_PRESET_SCHEDULE_OVERRIDE: PRESET_SCHEDULE_OVERRIDE,
}
FC600_RAW_PRESET_TO_PRESET = {
    RAW_PRESET_FOLLOW_SCHEDULE: PRESET_FOLLOW_SCHEDULE,
    RAW_PRESET_ECO: PRESET_ECO,
    RAW_PRESET_PERMANENT_HOLD: PRESET_PERMANENT_HOLD,
    RAW_PRESET_SCHEDULE_OVERRIDE: PRESET_SCHEDULE_OVERRIDE,
    # Altech holiday, only reported while active.
    RAW_PRESET_AWAY: PRESET_AWAY,
}
EXPOSED_PRESET_TO_RAW = {
    PRESET_STANDBY: RAW_PRESET_OFF,
    PRESET_PERMANENT_HOLD: RAW_PRESET_PERMANENT_HOLD,
    PRESET_FOLLOW_SCHEDULE: RAW_PRESET_FOLLOW_SCHEDULE,
    PRESET_ECO: RAW_PRESET_ECO,
    PRESET_AWAY: RAW_PRESET_AWAY,
}
RAW_TO_HA_PRESET = {
    RAW_PRESET_FOLLOW_SCHEDULE: PRESET_FOLLOW_SCHEDULE,
    RAW_PRESET_PERMANENT_HOLD: PRESET_PERMANENT_HOLD,
    RAW_PRESET_ECO: PRESET_ECO,
    RAW_PRESET_AWAY: PRESET_AWAY,
    RAW_PRESET_SCHEDULE_OVERRIDE: PRESET_SCHEDULE_OVERRIDE,
}


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: SalusConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up Salus thermostats from a config entry."""
    async_setup_salus_platform_entities(
        config_entry,
        async_add_entities,
        SalusThermostat,
        lambda data: data.climate_devices,
    )
    platform = entity_platform.async_get_current_platform()
    platform.async_register_entity_service(
        SERVICE_SET_HOLIDAY,
        {
            vol.Required("end"): cv.datetime,
            vol.Optional("hvac_mode"): vol.In([HVACMode.OFF, HVACMode.HEAT, HVACMode.COOL]),
            vol.Optional(ATTR_TEMPERATURE): vol.All(vol.Coerce(float), vol.Range(min=5, max=35)),
        },
        "async_set_holiday",
    )
    platform.async_register_entity_service(SERVICE_CANCEL_HOLIDAY, {}, "async_cancel_holiday")


class SalusThermostat(SalusEntity, ClimateEntity):
    """Representation of a Salus thermostat."""

    _enable_turn_on_off_backwards_compatibility = False
    _attr_name = None
    _attr_translation_key = "thermostat"
    _data_collection = "climate_devices"

    def __init__(self, coordinator: SalusDataUpdateCoordinator, device_id: str) -> None:
        """Initialize a Salus thermostat entity."""
        super().__init__(coordinator, device_id)
        self._sq610_resume_preset_mode: str | None = None
        self._sq610_supports_cooling = False
        self._sq610_logged_unknown_hold_types: set[str] = set()
        self._fc600_resume_preset_mode: str | None = None
        # Altech: last mode the zone was on in, to turn it back on from off.
        self._altech_resume_hvac_mode: HVACMode | None = None

    @property
    def _is_altech(self) -> bool:
        """Return whether the thermostat is an Altech SQ800 zone."""
        return is_altech_model(self._device_attr("model"))

    @property
    def _is_sq610(self) -> bool:
        """Return whether the thermostat is a Quantum model."""
        return is_sq610_device(self._device)

    @property
    def _is_fc600(self) -> bool:
        """Return whether the thermostat is an FC600-family fan coil."""
        return is_fc600_device(self._device)

    @property
    def _view(self) -> ClimateViewState:
        """Return the Home Assistant-facing climate view state."""
        resume_preset_mode = None
        known_supports_cooling = False
        fc600_resume_preset_mode = None
        if self._is_sq610:
            self._remember_sq610_cooling_support()
            self._remember_current_sq610_preset()
            resume_preset_mode = self._sq610_resume_preset_mode
            known_supports_cooling = self._sq610_supports_cooling
        if self._is_fc600:
            self._remember_current_fc600_preset()
            fc600_resume_preset_mode = self._fc600_resume_preset_mode
        if self._is_altech:
            self._remember_altech_hvac_mode(self._device_attr("hvac_mode"))
        return build_climate_view_state(
            self._device,
            sq610_resume_preset_mode=resume_preset_mode,
            sq610_known_supports_cooling=known_supports_cooling,
            fc600_resume_preset_mode=fc600_resume_preset_mode,
        )

    @property
    def _capabilities(self) -> ClimateCapabilities:
        """Return the current Salus control capabilities for this device."""
        return build_climate_capabilities(
            self._device,
            self._sq610_supports_cooling,
        )

    @property
    def _supports_cooling(self) -> bool:
        """Return whether the thermostat exposes a separate cooling mode."""
        return self._view.supports_cooling

    @property
    def _effective_hvac_mode(self) -> HVACMode:
        """Return the Salus system mode we want to expose in Home Assistant."""
        return self._view.hvac_mode

    @property
    def supported_features(self) -> ClimateEntityFeature:
        """Return the list of supported features."""
        return self._view.supported_features

    @property
    def native_temperature_unit(self) -> str | None:
        """Return the unit the thermostat reports temperatures in."""
        return self._device_attr("temperature_unit")

    @property
    def precision(self) -> float | None:
        """Return the precision of the system."""
        return self._device_attr("precision")

    @property
    def native_current_temperature(self) -> float | None:
        """Return the current temperature."""
        return self._view.current_temperature

    @property
    def current_humidity(self) -> float | None:
        """Return the current humidity."""
        return self._view.current_humidity

    @property
    def hvac_mode(self) -> HVACMode:
        """Return the current operation mode."""
        return self._pending_or_reported("hvac_mode", self._effective_hvac_mode)

    @property
    def hvac_modes(self) -> list[HVACMode]:
        """Return the supported operation modes."""
        return self._view.hvac_modes

    @property
    def hvac_action(self) -> HVACAction | None:
        """Return the current HVAC action if supported."""
        return self._view.hvac_action

    @property
    def native_target_temperature(self) -> float | None:
        """Return the temperature the thermostat tries to reach."""
        return self._pending_or_reported(
            "target_temperature",
            self._view.target_temperature,
            equivalent=self._temperatures_match,
        )

    if not _HA_HAS_NATIVE_CLIMATE_TEMPERATURES:
        # Home Assistant before 2026.11 only reads the old names. Newer versions
        # warn when a subclass defines them, so they are only added here.
        temperature_unit = native_temperature_unit
        current_temperature = native_current_temperature
        target_temperature = native_target_temperature

    @property
    def max_temp(self) -> float | None:
        """Return the maximum target temperature."""
        return self._device_attr("max_temp")

    @property
    def min_temp(self) -> float | None:
        """Return the minimum target temperature."""
        return self._device_attr("min_temp")

    @property
    def preset_mode(self) -> str | None:
        """Return the active preset mode."""
        return self._pending_or_reported("preset_mode", self._view.preset_mode)

    @property
    def preset_modes(self) -> list[str]:
        """Return supported preset modes."""
        return self._view.preset_modes

    @property
    def fan_mode(self) -> str | None:
        """Return the active fan mode."""
        return self._pending_or_reported("fan_mode", self._view.fan_mode)

    @property
    def fan_modes(self) -> list[str] | None:
        """Return supported fan modes."""
        return self._view.fan_modes

    @property
    def locked(self) -> bool | None:
        """Return if the thermostat is locked."""
        return self._pending_or_reported("locked", self._device_attr("locked"))

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Expose normalized Salus state while the HA controls stay simplified."""
        device = self._device
        if device is None:
            return {}

        attributes = {
            "salus_hvac_mode": device.hvac_mode,
            "salus_preset_mode": device.preset_mode,
            "salus_hold_type": getattr(device, "hold_type", None),
            "salus_system_mode": getattr(device, "system_mode", None),
            "salus_running_state": getattr(device, "running_state", None),
            "salus_heating_setpoint": getattr(device, "heating_setpoint", None),
            "salus_cooling_setpoint": getattr(device, "cooling_setpoint", None),
            "salus_cooling_capability_source": getattr(
                device,
                "cooling_capability_source",
                None,
            ),
        }
        for name in ("holiday_start", "holiday_end"):
            value = getattr(device, name, None)
            if isinstance(value, datetime):
                attributes[name] = value.isoformat()
        extra = getattr(device, "extra_state_attributes", None)
        if isinstance(extra, dict):
            attributes.update(extra)
        return attributes

    def _require_altech(self) -> None:
        """Raise when the thermostat has no Altech holiday mode."""
        if not is_altech_model(self._device_attr("model")):
            raise ServiceValidationError(
                f"Salus device {self._device_id} does not support holidays (Altech thermostats only)"
            )

    async def async_set_holiday(
        self,
        end: datetime,
        hvac_mode: str | None = None,
        temperature: float | None = None,
    ) -> None:
        """Start an Altech holiday now, until ``end``."""
        self._require_altech()
        if temperature is not None and hvac_mode is None:
            # The setpoint the temperature goes to depends on the mode.
            raise ServiceValidationError("A holiday temperature needs a holiday mode")
        # The thermostat keeps the gateway's local time, assumed to be Home Assistant's
        # time zone: send naive local dates.
        local_end = dt_util.as_local(end).replace(tzinfo=None) if end.tzinfo else end
        start = dt_util.now().replace(tzinfo=None, microsecond=0)
        await self._async_run_gateway_command(
            "set holiday",
            lambda: self.coordinator.gateway.set_climate_holiday(
                self._device_id,
                local_end,
                hvac_mode=None if hvac_mode is None else str(hvac_mode),
                temperature=temperature,
                start=start,
            ),
        )
        await self.coordinator.async_request_debounced_refresh()

    async def async_cancel_holiday(self) -> None:
        """End the Altech holiday: back to the schedule."""
        self._require_altech()
        await self._async_run_gateway_command(
            "cancel holiday",
            lambda: self.coordinator.gateway.cancel_climate_holiday(self._device_id),
        )
        await self.coordinator.async_request_debounced_refresh()

    def _current_sq610_preset_mode(self) -> str | None:
        """Return the active non-standby SQ610 preset from normalized state."""
        device = self._device
        if device is None:
            return None

        hold_type = getattr(device, "hold_type", None)
        if hold_type in SQ610_HOLD_TO_PRESET:
            return SQ610_HOLD_TO_PRESET[hold_type]
        if hold_type is not None:
            hold_type_key = repr(hold_type)
            if hold_type_key not in self._sq610_logged_unknown_hold_types:
                self._sq610_logged_unknown_hold_types.add(hold_type_key)
                _LOGGER.debug(
                    "Ignoring unknown SQ610 HoldType for %s: %s",
                    self._device_id,
                    hold_type,
                )
            return None

        return SQ610_RAW_PRESET_TO_PRESET.get(getattr(device, "preset_mode", None))

    def _remember_current_sq610_preset(self) -> None:
        """Remember the last active hold/schedule preset for standby resume."""
        preset_mode = self._current_sq610_preset_mode()
        if preset_mode is not None and preset_mode in SQ610_RESUME_PRESET_TO_RAW:
            self._sq610_resume_preset_mode = preset_mode

    def _current_fc600_preset_mode(self) -> str | None:
        """Return the active non-off FC600 preset from parsed state."""
        return FC600_RAW_PRESET_TO_PRESET.get(self._device_attr("preset_mode"))

    def _remember_current_fc600_preset(self) -> None:
        """Remember the last active FC600 preset for off-state resume."""
        preset_mode = self._current_fc600_preset_mode()
        if preset_mode is not None and preset_mode in FC600_RESUME_PRESET_TO_RAW:
            self._fc600_resume_preset_mode = preset_mode

    def _remember_current_family_preset(self) -> None:
        """Remember the active preset for device families with off/standby resume."""
        if self._is_sq610:
            self._remember_current_sq610_preset()
        elif self._is_fc600:
            self._remember_current_fc600_preset()

    def _remember_altech_hvac_mode(self, hvac_mode: Any) -> None:
        """Remember the mode an Altech zone is on in, to turn it back on in it."""
        if hvac_mode in (HVACMode.HEAT, HVACMode.COOL, HVACMode.FAN_ONLY, HVACMode.DRY):
            self._altech_resume_hvac_mode = HVACMode(hvac_mode)

    def _altech_turn_on_hvac_mode(self) -> HVACMode:
        """Return the mode to turn an Altech zone on in: never guessed.

        The last mode it was on in, else the only one offered (a follower zone offers off
        and the master's mode).
        """
        modes = [mode for mode in self.hvac_modes if mode != HVACMode.OFF]
        if self._altech_resume_hvac_mode in modes:
            return self._altech_resume_hvac_mode
        if len(modes) == 1:
            return modes[0]
        if not modes:
            raise ServiceValidationError(
                f"{self._device_attr("name") or self._device_id} cannot turn on while the master zone is off"
            )
        raise ServiceValidationError(f"Choose an HVAC mode to turn {self._device_attr("name") or self._device_id} on")

    def _remember_requested_resume_preset(self, preset_mode: str) -> None:
        """Remember an explicitly selected preset for later off/standby resume."""
        if self._is_sq610 and preset_mode in SQ610_RESUME_PRESET_TO_RAW:
            self._sq610_resume_preset_mode = preset_mode
        elif self._is_fc600 and preset_mode in FC600_RESUME_PRESET_TO_RAW:
            self._fc600_resume_preset_mode = preset_mode

    def _sq610_snapshot_supports_cooling(self) -> bool:
        """Return whether the current SQ610 snapshot proves cooling support."""
        device = self._device
        return bool(
            device is not None
            and (
                getattr(device, "supports_cooling", False)
                or HVACMode.COOL in (getattr(device, "hvac_modes", None) or [])
                or getattr(device, "system_mode", None) == SQ610_MODE_COOL
                or running_state_is_cooling(getattr(device, "running_state", None))
            )
        )

    def _remember_sq610_cooling_support(self) -> None:
        """Keep Cool exposed after an SQ610 has proved cooling support once."""
        if self._sq610_snapshot_supports_cooling():
            self._sq610_supports_cooling = True

    def _temperatures_match(self, pending_value: Any, reported_value: Any) -> bool:
        """Return whether a reported temperature confirms a pending temperature."""
        return (
            pending_value is not None
            and reported_value is not None
            and abs(float(reported_value) - float(pending_value))
            <= TARGET_TEMPERATURE_CONFIRMATION_EPSILON
        )

    @property
    def _sq610_resume_raw_preset_mode(self) -> str:
        """Return the raw Salus preset to restore when leaving SQ610 standby."""
        return SQ610_RESUME_PRESET_TO_RAW.get(
            self._sq610_resume_preset_mode,
            RAW_PRESET_PERMANENT_HOLD,
        )

    @property
    def _fc600_resume_raw_preset_mode(self) -> str:
        """Return the raw Salus preset to restore when leaving FC600 off."""
        return FC600_RESUME_PRESET_TO_RAW.get(
            self._fc600_resume_preset_mode,
            RAW_PRESET_PERMANENT_HOLD,
        )

    def _pending_state_for_raw_preset(self, raw_preset_mode: str) -> dict[str, Any]:
        """Return optimistic HA-facing state for a raw preset command."""
        if raw_preset_mode == RAW_PRESET_OFF:
            pending_state: dict[str, Any] = {"hvac_mode": HVACMode.OFF}
            if self._capabilities.uses_independent_preset_control:
                pending_state["preset_mode"] = None
            return pending_state

        pending_preset_mode = RAW_TO_HA_PRESET.get(raw_preset_mode)
        if self._capabilities.uses_independent_preset_control:
            pending_state = (
                {"preset_mode": pending_preset_mode}
                if pending_preset_mode is not None
                else {}
            )
            if pending_state and self.hvac_mode == HVACMode.OFF:
                pending_state["hvac_mode"] = HVACMode.HEAT
            return pending_state

        if raw_preset_mode == RAW_PRESET_FOLLOW_SCHEDULE:
            return {"hvac_mode": HVACMode.AUTO}
        if raw_preset_mode in {
            RAW_PRESET_PERMANENT_HOLD,
            RAW_PRESET_ECO,
            RAW_PRESET_AWAY,
        }:
            return {"hvac_mode": HVACMode.HEAT}
        return {}

    async def _async_set_raw_preset(
        self,
        raw_preset_mode: str,
        *,
        pending_state: dict[str, Any] | None = None,
    ) -> None:
        """Set a Salus hold/preset value and refresh state."""
        action = (
            "set SQ610 preset"
            if self._is_sq610
            else "set FC600 preset"
            if self._is_fc600
            else "set preset"
        )
        await self._async_run_pending_gateway_command(
            action,
            lambda: self.coordinator.gateway.set_climate_device_preset(
                self._device_id,
                raw_preset_mode,
            ),
            pending_state
            if pending_state is not None
            else self._pending_state_for_raw_preset(raw_preset_mode),
        )

    async def _async_set_hvac_mode_and_restore_preset(
        self,
        action: str,
        hvac_mode: HVACMode,
        *,
        restore_preset: bool,
        raw_resume_preset: str,
        pending_state: dict[str, Any],
    ) -> None:
        """Set HVAC mode and restore a remembered preset when leaving off state."""

        async def set_mode() -> None:
            await self.coordinator.gateway.set_climate_device_mode(
                self._device_id,
                hvac_mode,
            )
            if restore_preset:
                await self.coordinator.gateway.set_climate_device_preset(
                    self._device_id,
                    raw_resume_preset,
                )

        await self._async_run_pending_gateway_command(
            action,
            set_mode,
            pending_state,
        )

    async def _async_set_debounced_target_temperature(
        self,
        temperature: float,
        *,
        action: str,
    ) -> None:
        """Debounce target temperature writes while exposing the desired value."""
        await self._async_run_pending_gateway_command(
            action,
            lambda: self.coordinator.gateway.set_climate_device_temperature(
                self._device_id,
                temperature,
            ),
            {"target_temperature": temperature},
            debounce_seconds=TARGET_TEMPERATURE_DEBOUNCE_SECONDS,
        )

    async def async_set_temperature(self, **kwargs: Any) -> None:
        """Set new target temperature."""
        temperature = kwargs.get(ATTR_TEMPERATURE)
        if temperature is None:
            return
        temperature = float(temperature)

        if self._is_sq610:
            if getattr(self._device, "hold_type", None) == SQ610_HOLD_STANDBY:
                _LOGGER.debug(
                    "Ignoring SQ610 target temperature change while %s is in standby",
                    self._device_id,
                )
                return
            await self._async_set_debounced_target_temperature(
                temperature,
                action="set SQ610 target temperature",
            )
            return

        if self._is_fc600 and self._device_attr("preset_mode") in {
            RAW_PRESET_OFF,
            RAW_PRESET_ECO,
        }:
            _LOGGER.debug(
                "Ignoring FC600 target temperature change while %s is in %s",
                self._device_id,
                self._device_attr("preset_mode"),
            )
            return

        await self._async_set_debounced_target_temperature(
            temperature,
            action="set target temperature",
        )

    async def async_set_fan_mode(self, fan_mode: str) -> None:
        """Set fan speed."""
        if self._is_sq610:
            return

        mode = HA_TO_RAW_FAN_MODE.get(fan_mode)
        if mode is None:
            _LOGGER.warning(
                "Ignoring unsupported fan mode request for %s: %s",
                self._device_id,
                fan_mode,
            )
            return

        await self._async_run_pending_gateway_command(
            "set fan mode",
            lambda: self.coordinator.gateway.set_climate_device_fan_mode(
                self._device_id,
                mode,
            ),
            {"fan_mode": fan_mode},
        )

    async def async_set_hvac_mode(self, hvac_mode: HVACMode) -> None:
        """Set operation mode."""
        if hvac_mode not in self.hvac_modes:
            _LOGGER.warning(
                "Ignoring unsupported HVAC mode request for %s: %s",
                self._device_id,
                hvac_mode,
            )
            return
        if hvac_mode == HVACMode.OFF:
            self._remember_current_family_preset()
            await self._async_set_raw_preset(
                RAW_PRESET_OFF,
                pending_state={"hvac_mode": HVACMode.OFF, "preset_mode": None},
            )
            return
        if hvac_mode == HVACMode.AUTO:
            await self._async_set_raw_preset(
                RAW_PRESET_FOLLOW_SCHEDULE,
                pending_state={"hvac_mode": HVACMode.AUTO},
            )
            return

        if self._is_altech and self._device_attr("hold_type") != HoldType.STANDBY:
            # Off is SystemMode 0 and leaves the hold alone: no preset to restore. A zone
            # still in the standby hold (how 0.9.13b1 switched off) restores it as FC600 does below.
            self._remember_altech_hvac_mode(hvac_mode)
            await self._async_run_pending_gateway_command(
                "set Altech HVAC mode",
                lambda: self.coordinator.gateway.set_climate_device_mode(self._device_id, hvac_mode),
                {"hvac_mode": hvac_mode},
            )
            return

        if self._is_sq610:
            pending_state = {"hvac_mode": hvac_mode}
            if self._device_attr("hold_type") == SQ610_HOLD_STANDBY:
                pending_state["preset_mode"] = RAW_TO_HA_PRESET.get(
                    self._sq610_resume_raw_preset_mode
                )
            await self._async_set_hvac_mode_and_restore_preset(
                "set SQ610 HVAC mode",
                hvac_mode,
                restore_preset=self._device_attr("hold_type") == SQ610_HOLD_STANDBY,
                raw_resume_preset=self._sq610_resume_raw_preset_mode,
                pending_state=pending_state,
            )
            return

        if self._is_fc600:
            pending_state = {"hvac_mode": hvac_mode}
            if self._device_attr("preset_mode") == RAW_PRESET_OFF:
                pending_state["preset_mode"] = RAW_TO_HA_PRESET.get(
                    self._fc600_resume_raw_preset_mode
                )
            await self._async_set_hvac_mode_and_restore_preset(
                "set FC600 HVAC mode",
                hvac_mode,
                restore_preset=self._device_attr("preset_mode") == RAW_PRESET_OFF,
                raw_resume_preset=self._fc600_resume_raw_preset_mode,
                pending_state=pending_state,
            )
            return

        if not self._capabilities.uses_independent_preset_control:
            if hvac_mode == HVACMode.HEAT:
                await self._async_set_raw_preset(
                    RAW_PRESET_PERMANENT_HOLD,
                    pending_state={"hvac_mode": HVACMode.HEAT},
                )
                return
        if not self._supports_cooling:
            return

        await self._async_run_pending_gateway_command(
            "set HVAC mode",
            lambda: self.coordinator.gateway.set_climate_device_mode(
                self._device_id,
                hvac_mode,
            ),
            {"hvac_mode": hvac_mode},
        )

    async def async_set_preset_mode(self, preset_mode: str) -> None:
        """Set the exposed Salus hold mode."""
        if preset_mode != PRESET_STANDBY and preset_mode not in self.preset_modes:
            _LOGGER.warning(
                "Ignoring unsupported preset mode request for %s: %s",
                self._device_id,
                preset_mode,
            )
            return

        if preset_mode == PRESET_SCHEDULE_OVERRIDE:
            return
        if preset_mode == PRESET_AWAY and is_altech_model(self._device_attr("model")):
            raise ServiceValidationError(
                "The Altech holiday needs an end date: start it with the salus.set_holiday action"
            )

        raw_preset_mode = EXPOSED_PRESET_TO_RAW.get(preset_mode)
        if raw_preset_mode is None:
            _LOGGER.warning(
                "Ignoring unsupported preset mode request for %s: %s",
                self._device_id,
                preset_mode,
            )
            return

        if preset_mode == PRESET_STANDBY:
            self._remember_current_family_preset()
        else:
            self._remember_requested_resume_preset(preset_mode)
        pending_state = self._pending_state_for_raw_preset(raw_preset_mode)
        await self._async_set_raw_preset(
            raw_preset_mode,
            pending_state=pending_state,
        )

    async def async_turn_on(self) -> None:
        """Turn the thermostat on by resuming the previous active preset."""
        if self._is_altech:
            await self.async_set_hvac_mode(self._altech_turn_on_hvac_mode())
            return
        if self._is_sq610:
            self._remember_current_family_preset()
            await self._async_set_raw_preset(self._sq610_resume_raw_preset_mode)
            return
        if self._is_fc600:
            self._remember_current_family_preset()
            await self._async_set_raw_preset(self._fc600_resume_raw_preset_mode)
            return
        await self._async_set_raw_preset(RAW_PRESET_PERMANENT_HOLD)

    async def async_turn_off(self) -> None:
        """Turn the thermostat off by putting it in standby."""
        await self.async_set_preset_mode(PRESET_STANDBY)
