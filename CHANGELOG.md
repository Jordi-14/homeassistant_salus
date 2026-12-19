# Changelog

## 0.9.14b1 - 2026-12-19

- Require client 0.9.1b1 for SPE600 plugs reporting power and energy through sMeterS.
- Add translated mains-voltage diagnostics, keeping all readings grouped under the existing plug.
- Test the proposed power scaling against actual loads before promoting this beta.

## 0.9.13 - 2026-12-13

- Release all changes from 0.9.13b1–b4 as stable, including Altech controls, MiniTRV recovery and optional refresh intervals, and HA compatibility updates.
- Require stable client 0.9.0 with the EL600T heating-target fix and improved humidity, voltage and signal diagnostics.
- Give EL600T battery voltage its own translated diagnostic measurement and history. The old estimated battery-percentage entity may become unavailable; check dependent automations.
- Advanced Altech writes still await hardware testing; damper controls remain disabled by default. EL600T mode, schedule and lock writes remain unverified.

## 0.9.13b4 - 2026-12-13

- it600MINITRV: add a **MiniTRV refresh interval** number on the gateway
  device (configuration; 0 = no scheduled refresh, the default, or 1-1440
  minutes). When set, the integration asks each online TRV for a status report
  when it has gone longer than that without sending one, which keeps the cached
  TRV temperature fresher at an unmeasured cost to TRV battery life. The value is
  kept across restarts and can be changed at runtime, including from
  automations, without reloading the integration.
- it600MINITRV: fix TRVs staying unavailable, sometimes for hours, after a
  gateway restart. The client now asks a TRV the gateway has no status for to
  report straight away, retrying a few times, whatever the refresh interval
  (including 0).
- Diagnostics include the current MiniTRV refresh interval.
- Require published client `salus-it600-client==0.9.0b3`.
- **Altech air-to-air heat pump**: fan only
  and dry modes, with the fan and drying actions; off is SystemMode 0, as the
  Altech app writes it; follower zones offer only off and the master zone's
  mode, and turning a zone on resumes its last mode; the master zone's mode
  change makes the other zones follow; mode schedule switch on the master;
  humidity, battery level and battery problem; optimum start / stop switches;
  temperature offset number; holiday as the `Away` preset with
  `salus.set_holiday` / `salus.cancel_holiday`; ALTHRCU800 control box sensors,
  zone damper sensors and min / max setters (disabled by default). Holiday,
  optimum start / stop, temperature offset and damper writes are beta: they
  follow the captures but are still being tested on hardware.

## 0.9.13b3 - 2026-12-10

- Keep Home Assistant 2024.11.0 as the minimum. Test the latest release
  (2026.12.0) through Home Assistant core's `pytest-homeassistant` plugin and
  the minimum through the pinned `pytest-homeassistant-custom-component`; CI
  retains all five Home Assistant versions.
- Build the device info as a `DeviceInfo` in one call. Home Assistant 2026.12
  turns device infos into dataclasses and deprecates dict-style use; older
  versions keep their `TypedDict` and the `via_device` fallback.
- Type platform setups with `AddConfigEntryEntitiesCallback`, falling back to
  `AddEntitiesCallback` before Home Assistant 2025.2.
- Import probatio, Home Assistant's validation library since 2026.11, falling
  back to voluptuous on older versions.

## 0.9.13b2 - 2026-12-09

- Require client 0.9.0b2 for automatic recovery of online MiniTRVs whose status
  is missing after a gateway restart. Recovery makes an initial status request
  and up to four retries with increasing delays, stopping when status returns.
- Periodic MiniTRV report scheduling remains disabled by default; this release
  does not add a Home Assistant option for the client's optional interval.

## 0.9.13b1 - 2026-12-06

- Require client 0.9.0b1 for ALTHRSQ800WRF command support (#76).
- Give Altech controllers separate heating/cooling/off and schedule/manual/Eco
  controls, preserving the previous preset when leaving standby. Fan controls
  follow the client's reported capabilities.
- Test Home Assistant 2026.12.0 with its matching official test plugin, keeping
  the existing compatibility matrix and minimum HA 2024.11.0.


## 0.9.12 - 2026-11-08

- Promote 0.9.12b1 to stable and require stable client 0.8.0.
- Includes MiniTRV mode, temperature and diagnostic support, gateway startup
  recovery and Home Assistant 2026.11 climate compatibility.
- No integration runtime changes from the beta.

## 0.9.12b1 - 2026-11-08

- Require `salus-it600-client` 0.8.0b3, which adds MiniTRV temperature,
  signal, problem and mode support. This is a beta client for real gateway
  testing.
- Keep slow gateway startup and reconnection failures retryable instead of
  reporting an invalid EUID when the web server answers before the device API
  is ready (#66).
- it600MINITRV: document the new temperature, signal strength, link quality
  and problem entities and the paired-thermostat attributes on the heat sensor.
  The README and docs state that the TRV temperature is a cached reading that
  can be several hours old.
- it600MINITRV: add a **Mode** select to switch the TRV between Auto,
  Manual on (valve open) and Manual off (valve closed).
- Correct the README: the it600MINITRV is a binary sensor device (a slave TRV
  controlled through its paired thermostat), not a climate device.
- Provide the thermostat temperatures through the `native_*` climate
  properties, which removes the deprecation warnings logged by Home Assistant
  2026.11. Older Home Assistant versions keep working through the previous
  property names.
- Run the test suite against Home Assistant 2026.11.0 in CI, and make each CI
  job install the exact Home Assistant version it is named after.

## 0.9.11 - 2026-10-26

- Promote the tested 0.9.11b1 beta to stable and require client 0.7.0.
- No runtime changes beyond the stable client version pin.

## 0.9.11b1 - 2026-10-22

- Test client 0.7.0b1 with combined detail requests, read retries, and preserved
  multi-channel endpoints. This is a beta for real gateway testing.

- Declare Home Assistant 2024.11.0 as the minimum version, as requested in the
  HACS review, and run the test suite against it in CI.
- Add a diagnostic **Temperature calibration** sensor for SQ610 thermostats and
  include the decoded SQ610 Advanced Settings in diagnostics.
- Retry setup instead of failing when the gateway poll does not include the
  gateway's own device record.
- Report values the device does not accept (for example a setpoint outside the
  active range) as service validation errors instead of unexpected errors.
- Time out a gateway command after 15 seconds instead of waiting indefinitely.
- Give connects up to 30 seconds and polls up to 60 seconds before treating
  them as failed. The previous 10-second cap could cut off a slow but working
  gateway partway through a poll or during protocol detection. Time spent
  waiting for a running command no longer counts toward the poll limit.
- Show in diagnostics whether the client fetches all device details in one
  request per poll (needs a client release that supports it).
- Correct the README: diagnostics redact the gateway IP address as well as the
  EUID.
- Remove duplicate helpers and pass-through refresh code, and type the platform
  setup callbacks.
- Add @leonardpitzu as a code owner.

## 0.9.10 - 2026-10-19

- Run HACS validation with all checks enabled, including brands.

## 0.9.9 - 2026-10-19

- Expose each thermostat's current room temperature as a separate sensor, using
  the existing coordinator data without additional gateway requests (#49).

## 0.9.8 - 2026-10-19

- Use the MIT license consistently in the root license file, project metadata,
  and documentation, retaining the upstream copyright notices.
- Include `LICENSE` and `NOTICE` in the HACS release archive.

## 0.9.7 - 2026-10-07

- Require `salus-it600-client 0.6.2` for thermostat signal diagnostics, it600WC
  wiring centre data, and the read-only SQ610 advanced-settings model.
- Give RSSI and LQI sensors measurement state classes and translated names.
- Retain the older Home Assistant device registration fix from 0.9.6.

## 0.9.6 - 2026-10-07

Bug fixes:

- Restore climate, lock, and other primary entity registration on Home Assistant
  versions whose device registry does not support `via_device_id`. Use the
  supported gateway relationship field for the installed Home Assistant version.
- Test device registration against both Home Assistant 2026.5.4 and 2026.9.4.

## 0.9.5 - 2026-09-28

Maintenance:

- Use the gateway device registry ID for `via_device_id`, replacing the deprecated
  `via_device` field.
- Allow stale Salus devices to be removed from the Home Assistant device registry
  while keeping devices present in the current gateway snapshot protected.

## 0.9.4 - 2026-07-01

Bug fixes:

- Fix RS600 cover percentage positioning from the Home Assistant slider. A
  pending-state debounce guard could treat a valid position command as stale
  when Home Assistant read an already-matching pending cover state during the
  300 ms debounce window, so the gateway write was never sent.

## 0.9.3 - 2026-06-28

Bug fixes:

- Require `salus-it600-client 0.6.1` so FC600 fan-stage running-state values
  report active heating/cooling instead of idle.
- Treat SQ610 `running_state` values as bitmasks in the integration fallback
  state mapper.

## 0.9.1 - 2026-06-12

Command feedback:

- Move pending command state into a shared entity helper so command feedback is
  handled consistently across platforms.
- Apply optimistic pending state to climate target temperature, preset mode,
  HVAC mode, fan mode, switch on/off, keypad lock/unlock, and cover
  open/close/position commands.
- Keep 300 ms debounce for slider-style commands: climate target temperature
  and cover target position.
- Keep discrete commands immediate while still showing the requested state in
  Home Assistant until the gateway confirms it, fails, or times out.
- Debounce climate target-temperature writes for 300 ms so rapid UI changes
  collapse into the latest requested target.
- Keep the latest requested target temperature visible in Home Assistant while
  waiting for gateway confirmation, instead of letting stale polls briefly
  redraw the previous target.
- Clear the pending target once the gateway reports it, or fall back to the
  reported gateway value after a timeout or command failure.
- Clear stale pending off state when resuming SQ610/FC600 presets.

Maintenance:

- Rely on config-entry runtime data instead of also storing runtime data under
  `hass.data`.
- Simplify diagnostics runtime-data lookup and keep the gateway EUID redacted.
- Declare Home Assistant quality scale `silver`.

## 0.9.0 - 2026-05-23

Device support:

- Require `salus-it600-client 0.6.0`.
- Add SQ610 Away preset support.
- Show SQ610 and FC600 `Schedule Override` only while the device reports an
  active schedule override.
- Keep `Schedule Override` as a reported state instead of a normal selectable
  preset.

## 0.8.2 - 2026-05-22

Polish:

- Improve generated entity names so Home Assistant can use device-level naming
  consistently across Salus entities.
- Add localized entity-name strings for English and Catalan.
- Add migration guidance, supported-device documentation, and GitHub issue/PR
  templates.

## 0.8.1 - 2026-05-08

Best-practice hardening:

- Require `salus-it600-client 0.5.1`.
- Reuse Home Assistant's shared aiohttp client session for gateway setup and
  config-flow validation so gateway HTTP connections follow Home Assistant's
  session lifecycle.
- Modernize options-flow and runtime-data typing by using
  `ConfigEntry[SalusRuntimeData]` and Home Assistant's `self.config_entry`
  options-flow property.
- Set the Salus data coordinator to `always_update=False` and add regression
  coverage so unchanged snapshots do not dispatch redundant entity updates.

## 0.8.0 - 2026-05-04

Normalized climate model:

- Require `salus-it600-client 0.5.0`.
- Consume normalized climate fields from `salus-it600-client` for SQ610, FC600,
  TRV, and standard thermostat state instead of doing a second raw SQ610 detail
  fetch during normal polling.
- Keep heat/cool target temperature and active range selection aligned with the
  normalized client model, including cooling states proven by running state.
- Report climate diagnostics through one shared climate-device diagnostics
  shape, with normalized fields and whitelisted support fields for every
  thermostat family.

## 0.7.22 - 2026-05-03

Bug fixes:

- Require `salus-it600-client 0.4.9` so SQ610/SQ610NH thermostats expose
  keypad lock entities and use the SQ610 lock write path.
- Include SQ610 `LockKey` and `LockKey_a` values in diagnostics support fields.

## 0.7.21 - 2026-05-03

Device support:

- Require `salus-it600-client 0.4.8` for RS600/SR600 multifunction mapping.
- Group RS600/SR600 switch endpoint entities under the base Home Assistant
  device identifier so relay switches and the RS600 cover appear on one device.
- Treat SR600 as a dry relay switch rather than a cover and document how users
  should disable unused RS600 cover or switch representations.

## 0.7.20 - 2026-05-03

Device support:

- Require `salus-it600-client 0.4.7` for ECM600 energy meter support, exposing
  per-endpoint power, energy, and diagnostic battery sensors.
- Pick up the client-side FC600 variant handling so models such as `FC600NH`
  use the same fan-coil parsing and write-command paths as `FC600`.

## 0.7.17 - 2026-05-02

Bug fixes:

- Require `salus-it600-client 0.4.6` so FC600 fan mode writes use the local
  gateway payload accepted by the official Salus app.

## 0.7.11 - 2026-04-29

Polish:

- Require `salus-it600-client 0.4.4`.
- Mark RS600/SR600 covers as shutters for better Home Assistant UI display.
- Add state classes for battery, humidity, power, temperature, and energy
  sensors so they can participate in Home Assistant long-term statistics.
- Refresh README examples that still referenced older client versions.

## 0.7.9 - 2026-04-29

Translations:

- Add Catalan translations for the Home Assistant configuration, options,
  Repairs UI, and SQ610 preset labels.

## 0.7.8 - 2026-04-29

Options UI polish:

- Render polling options as Home Assistant number input selectors instead of
  awkward raw numeric controls.
- Change the default post-command settle refresh delay from 3 seconds to
  4 seconds.

## 0.7.7 - 2026-04-29

User experience:

- Increase normal gateway polling to 20 seconds.
- Keep a fast post-command refresh at 0.5 seconds and add a configurable settle
  refresh, defaulting to 3 seconds, so command changes are rechecked after the
  gateway has had time to update.

## 0.7.6 - 2026-04-29

P3 command reliability:

- Require `salus-it600-client 0.4.3`, which retries a transient gateway server
  disconnect once for encrypted write requests.

## 0.7.5 - 2026-04-29

Bug fixes:

- Convert Salus gateway command connection failures into Home Assistant service
  errors instead of raw websocket tracebacks.

## 0.7.4 - 2026-04-29

Bug fixes:

- Fix the Home Assistant options/reconfigure flow crashing with
  `Config flow could not be loaded` on newer Home Assistant versions.
- Move EUID validation out of the displayed form schema so Home Assistant can
  serialize the config flow form.
- Store the options config entry privately because Home Assistant now exposes
  `config_entry` as a read-only property on options flows.

## 0.7.3 - 2026-04-29

P3 product quality:

- Add reconfigure and reauthentication flows for updating gateway IP/EUID
  without deleting the integration.
- Add a Home Assistant Repairs issue for persistent gateway poll failures, with
  troubleshooting guidance and automatic cleanup after recovery.
- Improve troubleshooting documentation around reconfigure, Local WiFi Mode, and
  the all-zero EUID fallback.

## 0.7.2 - 2026-04-29

P2 maintainability:

- Use semantic SQ610 client write methods from the Home Assistant climate entity
  instead of passing raw gateway property names from the integration layer.
- Add command tests for the SQ610 setpoint, HVAC mode, preset, and turn-off
  paths.
- Add a release checklist step for Home Assistant API deprecation review.
- Require `salus-it600-client 0.4.2`.

## 0.7.1 - 2026-04-29

P1 near-term hardening:

- Document Home Assistant diagnostics download and what to include in support
  requests.
- Add a GitHub issue form for Home Assistant support reports.

P0 release hardening for the current tested pair:

- `homeassistant_salus 0.7.0`
- `salus-it600-client 0.4.0`

Changes:

- Close the Salus gateway client when a config entry unloads successfully.
- Close the Salus gateway client if setup fails after the gateway object has
  been created.
- Add unit tests for gateway lifecycle cleanup during setup failure and unload.
- Run the fast unit test suite in the validation workflow before compile,
  Hassfest, and HACS checks.

Manual release verification still required before tagging:

- Install or update the integration through HACS on a real Home Assistant
  instance.
- Reload the config entry and confirm the gateway session is recreated cleanly.
- Run one read-only gateway poll and one safe command against a real gateway.
