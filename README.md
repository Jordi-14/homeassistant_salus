# Salus iT600 for Home Assistant

[![CI](https://github.com/Jordi-14/homeassistant_salus/actions/workflows/ci.yml/badge.svg?branch=master)](https://github.com/Jordi-14/homeassistant_salus/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/Jordi-14/homeassistant_salus?display_name=tag)](https://github.com/Jordi-14/homeassistant_salus/releases)
[![Marketplace Catalog](https://img.shields.io/badge/Marketplace-Catalog-41BDF5.svg)](https://github.com/hacs/default/pull/9741)
[![Home Assistant](https://img.shields.io/badge/Home%20Assistant-2024.11%2B-41BDF5?logo=homeassistant&logoColor=white)](https://www.home-assistant.io/)
[![License](https://img.shields.io/github/license/Jordi-14/homeassistant_salus)](#license)

A custom [Home Assistant](https://www.home-assistant.io/) integration that lets you control and monitor your [Salus iT600](https://salus-controls.com/) smart home devices **locally** through the UGE600 or UG800 gateway — thermostats, smart plugs, roller shutters, sensors, and more, all without cloud dependency.

## Features

### Climate

One climate entity per thermostat connected to the gateway. The Home Assistant
controls are adapted to the way each Salus device family models heating,
cooling, schedules, and hold states:

- **Standard heat-only iT600 thermostats and TRVs** — one HVAC mode menu with
  `Off`, `Heat`, and `Auto`. `Heat` maps to manual/permanent hold, `Auto` maps
  to Follow Schedule, and `Off` maps to the Salus off/standby state. These
  devices do not expose a separate preset menu.
- **SQ610 / SQ610RF Quantum thermostats** — separate HVAC and preset controls.
  HVAC modes are `Off` and `Heat`, with `Cool` added only when the gateway shows
  the thermostat supports cooling. Presets are `Permanent Hold`,
  `Follow Schedule`, and `Away`; `Schedule Override` is shown only while the
  thermostat is actively overriding the Salus schedule. Schedule is not exposed
  as HVAC `Auto` for SQ610, and standby is represented by HVAC `Off`, not by a
  separate preset.
- **FC600 fan-coil controllers** — separate HVAC, preset, and fan controls.
  HVAC modes are `Off`, `Heat`, and `Cool`; schedule is handled through presets,
  not HVAC `Auto`. Presets are `Follow Schedule`, `Permanent Hold`, and `Eco`
  when the device reports Eco support; `Schedule Override` is shown only while
  active. Fan modes are `auto`, `high`, `medium`, `low`, and `off`.
- **Altech ALTHRSQ800WRF zone thermostats** (air-to-air heat pump) — like
  FC600, with `Fan only` and `Dry` modes as well. Changing the mode of the
  master zone makes the other zones follow, as in the Altech app, and the
  other zones offer only `Off` and the master's mode. Turning a zone on
  resumes its last mode. During a holiday the preset shows `Away`, with
  `holiday_start` / `holiday_end` attributes. See [Altech notes](#altech-notes).

### Sensors

| Sensor | Description |
|---|---|
| **Temperature** | Current temperature reading (°C), including a separate sensor for each thermostat and TRV |
| **Humidity** | Relative humidity (%) |
| **Battery** | Battery level for wireless thermostats and standalone sensors (%) |
| **Power** | Instantaneous power draw from smart plugs (W) |
| **Energy** | Cumulative energy consumption from smart plugs (kWh) |
| **Signal strength** | Last reported RSSI for supported thermostats, TRVs, and wiring centres (dBm, diagnostic) |
| **Link quality** | Last reported LQI for supported thermostats, TRVs, and wiring centres (0-255, diagnostic) |
| **Temperature calibration** | SQ610 temperature offset from the thermostat's Advanced Settings (°C, diagnostic, read-only) |
| **Altech control box** | ALTHRCU800 master mode, master fan, running status, error status, heat pump running time, master thermostat, signal strength (raw gateway values) |
| **Altech zone dampers** | Per zone: damper output (%), damper min and max opening angles (°, diagnostic) |

> [!NOTE]
> The TRV10RFM (`it600MINITRV`) temperature is a cached reading: the integration keeps the last value the TRV reported until it sends a new one. The TRV reports irregularly, and gaps of 4 to 8 hours have been seen on real hardware, so the regular Home Assistant poll does not guarantee a fresh TRV temperature. Sending a command to the TRV (for example changing its mode) usually triggers a new report. The gateway's **MiniTRV refresh interval** setting can also ask for reports regularly (see [Numbers](#numbers)). See [supported devices](docs/supported-devices.md) for details.

### Binary sensors

| Binary sensor | Description |
|---|---|
| **Window / Door** | Open/closed state (SW600, OS600) |
| **Water leak** | Moisture detection (WLS600) |
| **Smoke** | Smoke alarm (SmokeSensor-EM) |
| **TRV heat** | Whether an it600MINITRV is asked to heat, with the paired thermostat as attributes |
| **Low battery** | Battery warning for wireless sensors and TRVs (it600MINITRV via TRVError22) |
| **TRV problem** | it600MINITRV fault flags (hardware, gear, adaptation, unpaired TRV) with descriptions as attributes (diagnostic) |
| **Thermostat problem** | Aggregated thermostat error flags with human-readable descriptions as attributes |
| **Battery problem** | Battery-specific thermostat error indicator |
| **Wiring centre connectivity** | Online state reported for it600WC (diagnostic) |
| **Wiring centre problem** | it600WC fault-register summary (diagnostic) |

### Covers

One cover entity per RS600 roller shutter or blind. Supports **open**, **close**, and **set position** (0-100 %).

### Switches

One switch entity per smart plug or relay (SP600, SPE600, SR600, and RS600 relay endpoints). Supports **on/off** control. Double-switch devices are exposed as separate entities.

Altech thermostats also get configuration switches:

| Switch | Description |
|---|---|
| **Mode schedule** | Master zone only: turns the Altech mode schedule on or off |
| **Optimum start** (beta) | Starts early so the room reaches the setpoint when the schedule starts |
| **Optimum stop** (beta) | Stops early before the schedule ends, to save energy |

### Locks

One lock entity per thermostat that supports child lock. Allows **locking/unlocking** the thermostat keypad.

### Selects

| Select | Description |
|---|---|
| **Mode** | it600MINITRV mode: **Auto** (follow the paired thermostat), **Manual on (open)**, or **Manual off (closed)**. Shows as unknown while the TRV reports a mode it entered on its own |

### Numbers

| Number | Description |
|---|---|
| **MiniTRV refresh interval** | Gateway setting: ask each it600MINITRV for a fresh report after this many minutes without one (1-1440). **0** (default) turns off scheduled refreshes, because the effect on TRV battery life has not been measured; longer intervals are gentler. TRVs left without a status after a gateway restart are always asked |
| **Temperature offset** (beta) | Altech thermostats: offset added to the measured temperature (-3.0 to 3.0 °C) |
| **Zone damper min / max setting** (beta) | Altech control box: each zone damper's minimum and maximum opening angle (0-90°). **Disabled by default**: it changes the airflow of the installation |

### Services

| Service | Description |
|---|---|
| `salus.set_holiday` (beta) | Altech thermostats: start a holiday now until an end date, with an optional holiday mode (off / heat / cool) and temperature (which needs the mode). Target every zone for the whole house, as the Altech app does |
| `salus.cancel_holiday` | Altech thermostats: end the holiday (selecting **Follow Schedule** does the same) |

## Installation

Minimum supported Home Assistant version: `2024.11.0`.

### Marketplace / HACS (recommended)

Home Assistant 2026.11 and later include the **Marketplace** under **Settings > Marketplace**. It replaces HACS and carries over existing installations automatically. On older supported Home Assistant versions, continue using HACS. See the [Marketplace documentation](https://www.home-assistant.io/integrations/marketplace/).

Salus iT600 is included in the Marketplace catalog. Choose the path that
matches your installation:

| Your starting point | What to do |
|---|---|
| New installation | Follow the steps below. No custom repository is needed. |
| Installed `epoplavskis/homeassistant_salus` or another fork, including a custom repository | Follow the [repository-switch guide](docs/migration-from-older-forks.md#switch-from-another-salus-repository). Check the actual GitHub URL, not the displayed author/name. |
| Installed `Jordi-14/homeassistant_salus` as a custom repository | Follow [existing custom repository installations](docs/migration-from-older-forks.md#from-this-repository-added-as-a-hacs-custom-repository). No reinstall is needed. |

For an existing installation, use the [migration guide](docs/migration-from-older-forks.md). Normal migrations do not need an issue first; ask for help if a checkpoint fails. On HA 2026.11+, it generates a Marketplace-specific reload action in **Developer tools > Template**, then runs it in **Actions > YAML mode**, even when the normal Reload menu and entry picker omit Marketplace.

#### New installation

1. On HA 2026.11+, open **Settings > Marketplace** and search for **Salus iT600**.
   On older HA versions, open HACS instead. Clear any downloaded-only filter
   if it is active.
2. Open the result and confirm its repository is
   `Jordi-14/homeassistant_salus`.
3. Select **Install** to install the latest stable release (**Download** in older HACS).
4. Restart Home Assistant.
5. Follow [Configuration](#configuration) to add your gateway.

If the listing does not appear, allow the Marketplace or HACS to refresh its catalog and try again.
You do not need to add a custom repository.

### Manual

1. Copy the `custom_components/salus` folder into your Home Assistant `config/custom_components/` directory.
2. Restart Home Assistant.

## Configuration

1. Go to **Settings** → **Devices & Services** → **Add Integration**.
2. Search for **Salus iT600**.
3. Enter your gateway's **IP address** and **EUID**.
4. The integration will discover all devices on the gateway and create entities automatically.

### Finding the EUID

The EUID is a 16-character hexadecimal string printed on the bottom of the gateway, under the micro-USB port. For example: `001E5E0D32906128`.

If the printed EUID does not work, try `0000000000000000` — some gateways accept a zeroed EUID instead of the physical one.

### Data updates

This is a local polling integration. Gateway data is refreshed every 20 seconds by default through one shared coordinator, then reused by all entity platforms. The regular poll interval is configurable in integration options.

After a Home Assistant command (e.g. changing a thermostat target temperature or turning on a switch), the integration requests one verification refresh after 5 s by default. This delay is configurable in integration options.

## Supported devices

For detailed support status, entity coverage, and known limitations, see
[docs/supported-devices.md](docs/supported-devices.md).

| Category | Devices |
|---|---|
| **Climate** | HTRP-RF(50), TS600, VS10WRF/VS10BRF, VS20WRF/VS20BRF, SQ610, SQ610RF, FC600, TRV3RF, ALTHRSQ800WRF (0.9.13b1) |
| **Heat pump zoning** | Altech ALTHRCU800 control box (sensors, zone dampers) |
| **Binary sensors** | SW600, WLS600, OS600, SD600, RX10RF, SmokeSensor-EM, TRV10RFM (reported as it600MINITRV) |
| **Temperature sensors** | PS600, TRV10RFM (cached reading, see [Sensors](#sensors)) |
| **Switches** | SP600, SPE600, SR600, RS600 relay endpoints |
| **Covers** | RS600 |
| **Locks** | Any thermostat with child-lock support |
| **Selects** | TRV10RFM / it600MINITRV (mode) |
| **Numbers** | Gateway with a TRV10RFM / it600MINITRV (refresh interval) |

Known unsupported: SB600, CSB600 (button actions only work through the Salus Smart Home app).

### RS600 and SR600 notes

RS600 is a multifunction device. A shutter installation may expose one `cover`
entity, while relay endpoint payloads may also expose one or two `switch`
entities. These entities are grouped under the same Home Assistant device when
the gateway reports the same Salus `UniID`.

Use the `cover` entity for shutters or blinds. Use the `switch` entities for
independent relay channels. Disable the unused representation in Home Assistant
to avoid confusing automations, and do not assume the cover and switch entities
control independent hardware outputs.

SR600 is treated as a dry relay switch, not as a cover device.

### SQ610 notes

The SQ610 Quantum thermostat has additional handling:

- Separate HVAC and preset controls instead of collapsing schedule into HVAC `Auto`
- `Cool` mode exposure only when the gateway reports cooling support
- Direct standby handling via `HoldType`, exposed as HVAC `Off`
- Simplified preset controls: `Permanent Hold`, `Follow Schedule`, and `Away`
- `Schedule Override` exposed only as a reported active state
- Humidity exposed through the normalized client model
- Floor temperature from external probe (`OUTSensorProbe`)

Selecting **Follow Schedule** returns the thermostat to the schedule configured in the Salus Smart Home app.

### Altech notes

> [!WARNING]
> Turning the **master** zone off (HVAC mode `Off`, the `Off` preset, or
> `climate.turn_off`) switches **every zone** off, as in the Altech app. To
> switch off one room, turn off that zone, not the master.

- One zone thermostat is the **master** (`sComm.HVACMaster`): its mode drives
  the other zones, and only it carries the mode schedule switch. The other
  zones can only be off or in the master's mode, and cannot turn on while the
  master is off.
- Turning a zone on resumes the last mode Home Assistant saw it in. After a
  restart, turn the master on by choosing a mode.
- **Beta:** holiday, optimum start / stop, temperature offset and damper
  writes follow captures of the Altech app but are still being tested on
  hardware.
- Each zone reports humidity, battery level and a battery alarm.
- The control box sensors are raw gateway values, not mapped to labels yet.
- Protocol details: the client's `docs/altech-sq800.md`.

## Gateway-free alternative

Zigbee2MQTT includes direct support for the [SQ610RFNH thermostat](https://www.zigbee2mqtt.io/devices/SQ610RFNH.html) and [KL08RF wiring centre](https://www.zigbee2mqtt.io/devices/KL08RF.html), allowing those devices to work without the Salus gateway through a Zigbee coordinator and MQTT. See the [merged support contribution](https://github.com/Koenkk/zigbee-herdsman-converters/pull/13554) and the device pages for supported controls and pairing instructions.

This is a separate setup from this gateway-based integration. Moving devices requires pairing them to the new Zigbee network; existing Salus config entries and entity IDs are not automatically transferred. Check support for your exact model and plan dashboard and automation changes before migrating. The repository-switch instructions above apply to Salus integration forks, not a move to Zigbee2MQTT.

## Troubleshooting

- If the gateway IP or EUID changes, use **Reconfigure** from the integration entry menu — no need to delete and recreate.
- Make sure **Local WiFi Mode** is enabled on your gateway:
  1. Open the Salus Smart Home app on your phone and sign in.
  2. Double-tap your gateway to open the info screen.
  3. Press the gear icon to enter configuration.
  4. Scroll down and check that **Disable Local WiFi Mode** is set to **No**.
  5. Scroll to the bottom, save settings, and restart the gateway by unplugging/plugging USB power.
- If polling fails repeatedly, Home Assistant creates a **Repairs** issue linking back to this section. The repair clears automatically after the gateway responds successfully again.

### Debugging

If you're having issues with the integration, there are two ways to enable debug logging.

**Option 1 — YAML configuration**

Add the following to your `configuration.yaml` and restart Home Assistant:

```yaml
logger:
  default: info
  logs:
    custom_components.salus: debug
```

**Option 2 — Home Assistant UI**

1. Go to **Settings** → **Devices & Services**.
2. Find the **Salus iT600** integration and click the **⋮** menu.
3. Select **Enable debug logging**.
4. Reproduce the issue.
5. Click **Disable debug logging** — the browser will download a log file you can inspect or attach to a bug report.

This method is useful for one-off troubleshooting since it automatically reverts to the normal log level once you stop it.

### Diagnostics

1. Open **Settings** → **Devices & Services**.
2. Select the **Salus iT600** integration.
3. Open the three-dot menu → **Download diagnostics**.

Diagnostics include integration version, gateway health counters, device counts,
availability history, and shared climate diagnostics with normalized fields,
whitelisted support fields, and decoded SQ610 Advanced Settings for each
thermostat. The gateway IP address and EUID are redacted automatically.

Review the file before posting publicly. It still contains device IDs, the
gateway MAC address, and the names you gave your devices.

For support requests, include:

- Home Assistant version
- `homeassistant_salus` version
- `salus-it600-client` version (from `custom_components/salus/manifest.json`)
- Gateway model (UGE600 or UG800) if known
- Whether the gateway uses legacy or newer firmware if known
- Diagnostics file or the relevant redacted snippets
- Home Assistant logs around startup, reload, polling, or the failed command

## Encryption & protocol support

Salus gateways encrypt all local API traffic. Different gateway models and firmware versions use different encryption protocols. The integration **auto-detects** the correct protocol by trying each one in order during connection.

| | Legacy AES-CBC | AES-CCM (newer firmware) |
|---|---|---|
| **Gateways** | UGE600, older UG800 firmware | UG800 with newer firmware |
| **Cipher** | AES-256-CBC (fallback: AES-128-CBC) | AES-256-CCM (authenticated encryption) |
| **Key derivation** | `MD5("Salus-{euid}")` — static, derived from the gateway EUID | EUID bytes + hardcoded suffix — 32-byte key derived from the gateway EUID |
| **IV / nonce** | Fixed 16-byte IV | 8-byte random nonce (3 random + 2-byte counter + 3-byte timestamp) |
| **Authentication** | None | 8-byte MAC tag (CBC-MAC) |
| **Padding** | PKCS7 | None (CCM handles arbitrary lengths) |
| **Wire format** | Block-aligned encrypted HTTP body | `[ciphertext + 8-byte MAC][8-byte nonce]` |

Protocol auto-detection order:
1. **AES-256-CBC** — legacy iT600 / UGE600 gateways
2. **AES-128-CBC** — intermediate firmware variant
3. **AES-CCM** — newer UG800 firmware

A rejected attempt is identified by a characteristic 33-byte reject frame (trailer byte `0xAE`).

For full protocol implementation details, see the [`salus-it600-client`](https://github.com/Jordi-14/salus-it600-client) library documentation.

## Development and testing

See [CONTRIBUTING.md](CONTRIBUTING.md) for architecture, testing, and platform development details.

Release publishing is documented in [RELEASE.md](RELEASE.md).

## Migration from `pyit600`

This integration uses `salus-it600-client`, a maintained successor of the original `pyit600` library. Existing Home Assistant config entries keep the same `salus` integration domain, so normal Marketplace or HACS updates only require a restart.

The exact client version is pinned in `custom_components/salus/manifest.json`.

If you are moving from another fork or an older custom repository entry, see
[docs/migration-from-older-forks.md](docs/migration-from-older-forks.md).

## Project origin

This repository is a fork of [`epoplavskis/homeassistant_salus`](https://github.com/epoplavskis/homeassistant_salus), which is a fork of [`konradb3/homeassistant_salus`](https://github.com/konradb3/homeassistant_salus).

It incorporates and reworks feature ideas from Leonard Pitzu's [`leonardpitzu/homeassistant_salus`](https://github.com/leonardpitzu/homeassistant_salus) fork, including broader device coverage, UG800/new-firmware support, TRV-related entities, SQ610 improvements, smart-plug metering, and thermostat lock support. Leonard Pitzu has since joined development here, and his fork has been retired.

Protocol and parsing logic lives in the reusable [`salus-it600-client`](https://github.com/Jordi-14/salus-it600-client) library. This repository exposes those capabilities through Home Assistant entities, diagnostics, options, repairs, and translations.

## License

Licensed under the [MIT License](LICENSE). See [NOTICE](NOTICE) for
attribution details.
