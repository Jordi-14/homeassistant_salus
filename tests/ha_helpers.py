"""Import test helpers from the package matching the installed HA version."""

from typing import Any

try:
    from pytest_homeassistant.common import MockConfigEntry
except ModuleNotFoundError as ex:
    if ex.name != "pytest_homeassistant":
        raise
    from pytest_homeassistant_custom_component.common import MockConfigEntry

__all__ = ["MockConfigEntry", "device_info_dict"]


def device_info_dict(info: Any) -> dict[str, Any]:
    """Return device info as a plain dict: a TypedDict before HA 2026.12, a dataclass after."""
    return info.as_dict() if hasattr(info, "as_dict") else dict(info)
