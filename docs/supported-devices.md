# Supported Devices

Device support depends on the model, gateway firmware, and the fields reported
by the UGE600 or UG800 local API. The integration exposes Home Assistant
entities from normalized `salus-it600-client` models whenever possible.

## Climate Devices

| Device | Gateway family | Home Assistant entities | Control support | Notes |
|---|---|---|---|---|
| HTRP-RF(50) | Standard iT600 thermostat | `climate`, sensors, diagnostic binary sensors, optional `lock` | Target temperature, HVAC mode, schedule/manual/off, child lock when reported | Heat-only behavior. Schedule is exposed as HVAC `Auto`. |
| TS600 | Standard iT600 thermostat | `climate`, sensors, diagnostic binary sensors, optional `lock` | Target temperature, HVAC mode, schedule/manual/off, child lock when reported | Heat-only behavior. |
| VS10WRF / VS10BRF | Standard iT600 thermostat | `climate`, sensors, diagnostic binary sensors, optional `lock` | Target temperature, HVAC mode, schedule/manual/off, child lock when reported | Heat-only behavior. |
| VS20WRF / VS20BRF | Standard iT600 thermostat | `climate`, sensors, diagnostic binary sensors, optional `lock` | Target temperature, HVAC mode, schedule/manual/off, child lock when reported | Heat-only behavior. |
| SQ610 / SQ610RF | Quantum thermostat | `climate`, humidity sensor, floor temperature sensor when reported, diagnostic binary sensors, optional `lock` | Target temperature, HVAC mode, preset mode, schedule/manual/away/off, cool mode when reported, child lock when reported | Schedule is exposed as preset `Follow Schedule`, not HVAC `Auto`. `Schedule Override` is shown only while the thermostat reports an active schedule override. |
| FC600 | Fan-coil controller | `climate`, humidity sensor, diagnostic binary sensors, optional `lock` | Target temperature, HVAC mode, preset mode, fan mode, schedule/manual/eco/off, child lock when reported | Supports fan modes and heat/cool operation when reported by the gateway. `Schedule Override` is shown only while active. |
| TRV3RF | Thermostatic radiator valve | `climate`, sensors, diagnostic binary sensors | Target temperature and heat/off behavior when reported | Exposed through the climate platform. |
| ALTHRSQ800WRF | Altech room controller using thermostat sections | `climate`, humidity and battery sensors, battery problem binary sensor, optimum start / stop `switch`, temperature offset `number`, mode schedule `switch` (master only), diagnostic entities | Heating/cooling/fan only/dry/off, separate setpoints, schedule/manual/Eco, holiday (`Away` preset, `salus.set_holiday` / `salus.cancel_holiday`); fan controls when reported | Added in 0.9.13b1 with client 0.9.0b1. Basic controls were confirmed on UG800/ALTHCU800 in [#76](https://github.com/Jordi-14/homeassistant_salus/issues/76). Follower zones offer only off and the master zone's mode; turning the master off turns every zone off. Holiday, optimum start / stop and temperature offset writes are beta, still being tested on hardware. |
| EL600T / Elypso thermostat | Zigbee 3.0 thermostat | `climate`, humidity, battery voltage, RSSI and LQI when reported by the client | Heating target verified in Permanent Hold on UG800 with the EL600T client patch | Supported from integration 0.9.13 with client 0.9.0. Battery voltage replaces the generic percentage estimate. Mode and schedule writes are unverified. |

## Sensors

| Device | Home Assistant entities | Notes |
|---|---|---|
| PS600 | Temperature sensor, battery sensor when reported | Standalone temperature sensor. |
| ALTHRCU800 (Altech control box) | Zone damper min / max setting `number` entities (disabled by default, beta), master mode, master fan, running status, error status, heat pump running time, master thermostat, signal strength; per zone: damper output (%), damper min / max angle (°) | Raw gateway values, not mapped to labels yet. Unused zones (no bound thermostat) are skipped. |
| Thermostat humidity fields | Humidity sensor | Exposed when the thermostat reports humidity through normalized client fields. |
| Thermostat floor probe fields | Floor temperature sensor | Exposed when the thermostat reports an external floor probe value. |
| Smart plug metering fields | Power and energy sensors | Exposed for supported plug and relay devices that report metering data. |
| TRV10RFM (reported by the gateway as `it600MINITRV`) | Temperature sensor, RSSI and LQI sensors | The temperature is a cached reading decoded from the last report the TRV sent (`CommandResponse_d`), kept until a new report arrives. Reports can be irregular, with gaps of several hours seen on real hardware, so Home Assistant polling does not guarantee a fresh value; sending a command (e.g. changing mode) usually triggers a new report. The gateway's **MiniTRV refresh interval** number can ask each TRV for a report when it has gone longer than the set number of minutes without one. Scheduled refreshes are off (0) by default because their effect on battery life has not been measured. After a gateway restart, a TRV the gateway has no status for is repeatedly polled (up to max. of 4 times), even at 0, to prevent its entities remaining unavailable until next report by TRV. |

## Binary Sensors

| Device | Home Assistant entities | Notes |
|---|---|---|
| SW600 | Window/door binary sensor, battery sensor when reported | Open/closed state. |
| OS600 | Window/door binary sensor, battery sensor when reported | Open/closed state. |
| WLS600 | Moisture binary sensor, battery sensor when reported | Water leak detection. |
| SD600 | Smoke binary sensor, battery sensor when reported | Smoke alarm state when exposed by the gateway. |
| SmokeSensor-EM | Smoke binary sensor, battery sensor when reported | Smoke alarm state when exposed by the gateway. |
| RX10RF | Diagnostic binary sensor | Receiver diagnostic state when reported by the gateway. |
| TRV10RFM (reported by the gateway as `it600MINITRV`) | Heat binary sensor, low battery and problem binary sensors | The TRV has no setpoint of its own: when it is paired to a thermostat, set the temperature on that thermostat's climate entity. The heat sensor's attributes name that thermostat. It also works unpaired. |
| Thermostat error fields | Problem and battery problem binary sensors | Aggregated thermostat error flags are exposed with readable attributes. |

## Switches, Covers, And Locks

| Device | Home Assistant entities | Control support | Notes |
|---|---|---|---|
| SP600 | `switch`, power sensor, energy sensor | On/off | Metering is exposed when the gateway reports it. |
| SPE600 | `switch`, power sensor, energy sensor | On/off | Metering is exposed when the gateway reports it. |
| SR600 | `switch` | On/off | Treated as a dry relay switch, not as a cover. |
| RS600 relay endpoints | `switch` | On/off | Relay endpoints may appear separately from cover behavior. |
| RS600 shutter/blind | `cover` | Open, close, set position | A shutter installation may expose a cover entity. Disable unused switch or cover entities if the gateway exposes both representations for one device. |
| Thermostat child lock fields | `lock` | Lock/unlock keypad | Exposed for thermostat models that report child-lock support. |

## Selects

| Device | Home Assistant entities | Control support | Notes |
|---|---|---|---|
| TRV10RFM (reported by the gateway as `it600MINITRV`) | Mode `select` | Auto, Manual on (valve open), Manual off (valve closed) | Shows as unknown while the TRV reports a mode it entered on its own. |

## Numbers

| Device | Home Assistant entities | Control support | Notes |
|---|---|---|---|
| Gateway, when it has at least one TRV10RFM (`it600MINITRV`) | MiniTRV refresh interval `number` (configuration) | 0 (no scheduled refresh, default) or 1-1440 minutes | Applies to every MiniTRV on the gateway. Each TRV that has gone longer than this without a report is asked for one during a regular poll, so the poll interval is the shortest effective value; the new reading appears a poll later. Kept across restarts and can be changed from automations. The effect on battery life has not been measured, so prefer longer intervals; very short ones also make it more likely that a request overwrites a command just sent from the Salus app. At any value, including 0, a TRV with no status after a gateway restart is asked straight away, with a few retries. |

## Known Unsupported Or Limited Devices

| Device | Status | Notes |
|---|---|---|
| SB600 | Not supported | Button actions only work through the Salus Smart Home app. |
| CSB600 | Not supported | Button actions only work through the Salus Smart Home app. |
| New or unlisted Zigbee 3.0 devices | Needs diagnostics | Open a Feature Request with diagnostics so the reported gateway fields can be mapped safely. |

## Requesting Support For Another Device

Open a Feature Request and include diagnostics from **Settings** -> **Devices &
Services** -> **Salus iT600** -> **Download diagnostics**. If the device can be
controlled from the Salus Smart Home app, mention that too; it helps separate
gateway support from integration support.

### SPE600 metering on UGE600

Beta 0.9.14b1 adds the captured `sMeterS` variant: `DemandDelivered_x10k` for power, cumulative energy scaled by the reported multiplier/divisor, and `MainsVoltage_x10` for voltage. Readings attach to the existing switch device. Power is interpreted as kW times 10000 (59 W for raw 590); confirmation against real loads is pending in #72. This provides current readings and future HA statistics, not an import of the Salus app's historical charts.
