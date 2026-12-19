"""Present the client's SPE600 readings under the existing plug in HA."""

import pytest
from homeassistant.components.sensor import SensorStateClass
from salus_it600.parsers import parse_switch_device, parse_switch_sensor_devices

from custom_components.salus.const import DOMAIN
from custom_components.salus.coordinator import SalusData
from custom_components.salus.sensor import SalusSensor
from tests.conftest import FakeCoordinator
from tests.ha_helpers import device_info_dict


def test_captured_metering_has_units_statistics_and_existing_device():
    payload = {
        "data": {"UniID": "test-plug", "Endpoint": 9},
        "DeviceL": {"ModelIdentifier_i": "SPE600"},
        "sZDOInfo": {"OnlineStatus_i": 1},
        "sOnOffS": {"OnOff": 1},
        "sMeterS": {"DemandDelivered_x10k": 590, "CurrentSummationDelivered": 3842705,
                    "Multiplier": 1, "Divisor": 10000},
        "sPowerS": {"MainsVoltage_x10": 2262},
    }
    plug = parse_switch_device(payload)
    assert plug is not None
    readings = {s.unique_id: s for s in parse_switch_sensor_devices(payload)}
    coordinator = FakeCoordinator(data=SalusData(
        climate_devices={}, binary_sensor_devices={}, cover_devices={},
        switch_devices={plug.unique_id: plug}, sensor_devices=readings,
    ))
    expected = [
        ("power", "power", 59, "W", SensorStateClass.MEASUREMENT),
        ("energy", "energy", 384.2705, "kWh", SensorStateClass.TOTAL_INCREASING),
        ("mains_voltage", "mains_voltage", 226.2, "V", SensorStateClass.MEASUREMENT),
    ]
    assert len(readings) == len(expected)
    for suffix, translation, value, unit, state_class in expected:
        entity = SalusSensor(coordinator, f"{plug.unique_id}_{suffix}")
        assert entity.native_value == pytest.approx(value)
        assert entity.native_unit_of_measurement == unit
        assert entity.translation_key == translation
        assert entity.state_class == state_class
        assert device_info_dict(entity.device_info)["identifiers"] == {(DOMAIN, plug.unique_id)}
