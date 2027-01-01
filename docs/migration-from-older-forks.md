# Installation and Migration Through Marketplace / HACS

Use this guide to change the repository that supplies `custom_components/salus` while keeping the existing Salus gateway configuration.

Home Assistant 2026.11 and later use **Settings > Marketplace**. Earlier supported releases use HACS. You do not need to open an issue before a normal migration: follow the checkpoints below and ask for help if one fails.

## Choose Your Starting Point

Check the **GitHub repository URL** on the installed Marketplace/HACS listing. A displayed name, author or code owner is not enough to identify the installed fork.

| Starting point | What to do |
|---|---|
| No Salus integration installed | [New users](#new-users). |
| Installed URL is already `Jordi-14/homeassistant_salus`, including a custom-repository installation | [Keep the existing installation](#from-this-repository-added-as-a-hacs-custom-repository). No reinstall is needed. |
| Installed URL is `epoplavskis/homeassistant_salus` or another fork, including one added as a custom repository | [Switch repositories](#switch-from-another-salus-repository). Record the actual old URL. |
| Jordi-14 files were copied manually but Marketplace still tracks an old fork | Use the same [repository-switch procedure](#switch-from-another-salus-repository) to correct ownership. |

## New Users

Follow [Installation in the README](../README.md#installation), then add Salus iT600 under **Settings > Devices & services**. No custom repository is needed.

<a id="from-the-old-hacs-default-epoplavskis"></a>

## Switch From Another Salus Repository

### Before You Start

1. Make a **full Home Assistant backup**, download it, and make sure you can restore it.
2. Record the old repository URL, installed integration version and HA version. Note the entity IDs your dashboards and heating automations use.
3. If you have local code modifications, save them separately and check whether they are already covered by this integration. Do not copy an old `climate.py` over the maintained version. Ask for help first if you need changes carried over and cannot compare them.
4. Check the old files are in `custom_components/salus` and the old manifest's domain is `salus`. If either differs, stop and ask for help before using this procedure.
5. Download Salus diagnostics if the old version offers them. Allow a short maintenance window: entities will temporarily become unavailable.

Keep the existing **Salus integration entry** throughout. **Delete and uninstall** also removes configured devices and entities, so do not use it to switch repositories. Do not add a second gateway or re-pair devices.

### Home Assistant 2026.11 and Later: Marketplace

**Prepare the reload action before moving any files.** Sign in as an HA administrator and open **Developer tools > Template**. Paste this into the template editor:

```jinja
{% set entities = integration_entities('marketplace') | list %}
{% set entry = config_entry_id(entities[0]) if entities else none %}
{% if entry and config_entry_attr(entry, 'domain') == 'marketplace' %}
action: homeassistant.reload_config_entry
data:
  entry_id: {{ entry | to_json }}
{% else %}
STOP: No Marketplace config entry was found. Keep the existing files in place and ask for help.
{% endif %}
```

The template only reads registry information and prints text; it does not reload anything. Its **result** should be a three-line action beginning `action: homeassistant.reload_config_entry`, with your Marketplace entry ID filled in. Copy that result and keep it for step 4. Do not copy the Jinja template into the Actions editor. If the result starts with `STOP`, leave the working installation alone and use [the help checklist](#when-to-open-an-issue).

Why this route? **Settings > Marketplace** is the repository browser. The integration-entry Reload item is hidden for system-created entries, and the normal config-entry picker also filters out system integrations. Marketplace is a system integration. Not seeing that button or finding Marketplace in that picker is expected on the checked HA versions; opening `/config/integrations/integration/marketplace` does not fix those filters. The generated YAML uses the supported reload action with an explicit, domain-checked entry ID.

![Navigation diagram for generating and running the Marketplace reload action; not a screenshot](images/marketplace-reload-navigation.svg)

1. **Disable Salus, keep its entry.** Under **Settings > Devices & services**, open the menu for the existing Salus gateway entry and choose **Disable**. Do not delete it.
2. **Move the old files.** Move the entire `custom_components/salus` folder outside `custom_components`, for example alongside `configuration.yaml` as `salus-before-migration`. Use a new backup name if that name already exists. Keep it intact. The original path must be absent, not an empty folder or a symlink.
3. **Do not restart Home Assistant yet.** Leave the Salus entry disabled while Marketplace releases the old folder ownership.
4. **Reload Marketplace through the action.** Open **Developer tools > Actions**, switch to **YAML mode** (the **Go to YAML mode** button), and paste the three-line result you prepared in Template. Check the first line is `action: homeassistant.reload_config_entry` and the `entry_id` is the generated value. Click **Perform action** and wait for it to finish. Do not select Salus, use `homeassistant.reload_all`, or substitute a guessed ID.
5. **Ownership checkpoint.** Return to **Settings > Marketplace**. The old repository you recorded must no longer show as installed. Find **Salus iT600** and follow its repository link to confirm **`Jordi-14/homeassistant_salus`**. If the old listing still owns the folder or installation is blocked, stop: put the moved folder back at `custom_components/salus` before any HA restart. Report the exact error using [the help checklist](#when-to-open-an-issue).
6. **Install the maintained listing's latest stable release.** A beta is not needed for migration. Let Marketplace recreate `custom_components/salus`; do not overwrite it with the old files. Check that the selected version matches `manifest.json`, whose domain remains `salus` and documentation/issue links point to Jordi-14. For example, stable 0.9.13 requires `salus-it600-client==0.9.0`; HA installs that client automatically. See the [latest stable release](https://github.com/Jordi-14/homeassistant_salus/releases/latest) for the current version.
7. **Restart and re-enable.** Once installation finishes successfully, restart Home Assistant and re-enable the existing Salus entry. Keep the existing gateway and pairings.
8. **Identity and update checkpoint.** Check existing entity IDs, device associations, dashboards and heating automations. Confirm Marketplace shows the Jordi-14 repository installed and can check for updates. Additional sensors and controls can appear. The old repository's Marketplace update entity may be replaced; it is separate from your Salus devices.

#### If the Reload Action Cannot Be Generated or Fails

Check you are using **Developer tools > Template** to generate the action and **Developer tools > Actions in YAML mode** to run its result. Selecting the action in the visual editor and then searching its picker for Marketplace is not the documented route: that picker can omit Marketplace.

If the template result starts with `STOP`, you are not signed in as an administrator, or the action reports an error, stop and [ask for help](#when-to-open-an-issue). Include the exact HA version, installed repository URL and the visible error or `STOP` result. Do not post the entry ID, access tokens or `.storage` files. Do not delete entries or change storage data to work around the problem.

If you already moved the folder, restore it before stopping or restarting HA. If the old files have already been restored, restarting HA will load them again; it does not by itself transfer their repository ownership.

### Home Assistant 2026.10 and Earlier: HACS

These steps also cover older forks added through HACS Custom repositories.

1. Back up HA and record the old repository URL and existing entity IDs as above.
2. In HACS, open the old Salus repository and remove its HACS download. Keep the configured Salus entry under **Settings > Devices & services**. **Do not restart HA yet.**
3. If the old fork was a custom repository, remove its URL from HACS's **Custom repositories** list too.
4. Search HACS for **Salus iT600**, clearing any downloaded-only filter. Confirm the repository is **`Jordi-14/homeassistant_salus`** and download the latest stable release.
5. After the new download finishes, restart HA and check the existing Salus entry and entity IDs. Do not add another gateway.

Both forks use `custom_components/salus`. Finish removing the old HACS download before downloading the new files. Removing the old download afterwards could delete the new files. If you stop before the new download completes, restore the original files before restarting.

## From This Repository Added as a HACS Custom Repository

If the installed listing's URL is already **`Jordi-14/homeassistant_salus`**, keep the existing download and configured Salus entry. Continue updating from that repository and restart HA after updates as usual. Inclusion in the default catalog does not require a reinstall, removal of the download or a second gateway setup.

A custom listing for a different fork is a different starting point: use [Switch repositories](#switch-from-another-salus-repository).

## Confirmed Results and Their Scope

| Report | What was confirmed |
|---|---|
| [#69, HA 2026.12.0](https://github.com/Jordi-14/homeassistant_salus/issues/69#issuecomment-7577922163) | Corrected Marketplace ownership after maintained code had already been copied in. All 48 old entity IDs preserved; 20 additional MiniTRV entities appeared. |
| [#71, HA 2026.12.1](https://github.com/Jordi-14/homeassistant_salus/issues/71#issuecomment-7581179365) | Corrected ownership after a manual code replacement. All 91 entities and 26 devices kept their IDs, and heating automations worked. |
| [#70, migration from the old installation](https://github.com/Jordi-14/homeassistant_salus/issues/70#issuecomment-7669371928) | Migrated after confirming that the only local changes were old HA compatibility changes already covered here. Existing entity IDs were preserved and a wiring-controller device appeared. The reporter initially listed HA 2026.11.1 but did not restate the version in the success report. |

| [#85, HA 2026.12.2, Template → Actions YAML route](https://github.com/Jordi-14/homeassistant_salus/issues/85#issuecomment-7994125324) | Live migration from epoplavskis 0.5.3 to 0.9.13 using the documented reload route. SG888ZBWH with five SQ610(WB) and four SQ610 thermostats: all nine climate entity IDs preserved, with no log errors. |
| [#85, restart-based result](https://github.com/Jordi-14/homeassistant_salus/issues/85#issuecomment-7981814689) | The other participant reported that the old listing cleared after a restart and the migration was working. The reply did not document the exact reload sequence or an entity-ID inventory. |

The first two reports verify ownership repair, #70 adds a confirmed upgrade from the old installation, and #85 confirms the documented Template → Actions YAML route on a live installation. They support following this guide without opening an issue first. They do not prove that every device identity is preserved for every fork or device family. Other forks can change identifiers, and the maintained integration exposes additional entities.

The reload-action instructions above are checked against the HA 2026.11.3 and 2026.12.2 service schemas, the 2026.12.2 template registry helpers and the pinned frontend. The YAML action avoids the menu and picker filters. Template generation and the actual reload handler were rehearsed with simulated registry entries, including a system-created Marketplace entry and missing/wrong-domain cases. The Template → Actions YAML route has now also been confirmed on a live HA 2026.12.2 installation in #85, preserving all nine climate entity IDs.

## After Restart

Check the installation before renaming or deleting entities:

- All expected devices and the existing entity IDs are present.
- Readings become available after polling and ordinary controls work.
- Existing dashboards and automations still reference the intended entities.
- Diagnostics download works and logs show no repeated setup or duplicate-ID errors.
- Marketplace/HACS tracks the Jordi-14 repository and can check for updates.

If extra entities look duplicated, compare their unique IDs, device class and actual readings before removing anything. Keep the old references until you understand which entity each automation needs.

EL600T battery voltage deliberately uses a separate entity from the old estimated battery percentage from integration 0.9.13 onward. Check any automation using the old percentage; voltage thresholds are different. This is separate from the repository ownership transfer.

## When To Open An Issue

Open a [Support / Bug issue](https://github.com/Jordi-14/homeassistant_salus/issues/new?template=support.yml) when a checkpoint fails, the reload action cannot be generated or run, or the completed migration leaves missing devices, changed identifiers, unavailable entities or command failures. Include:

- Exact HA version and the old repository's GitHub URL, not just its displayed name.
- Old and new integration versions and whether files were locally modified.
- The numbered step or checkpoint that failed and the exact message.
- Gateway/device models, plus sanitized diagnostics or logs when available.

For screenshots, show the relevant menu or selector and crop out unrelated personal information. Remove credentials and full identifiers from logs. A normal migration does not require posting `.storage` files or gateway credentials.

## Rollback

Before the new files are installed, restore the moved folder to `custom_components/salus` before any HA restart. Keep the backup folder outside `custom_components` after a successful migration until you finish checking it.

Restore the full HA backup if the completed migration changes registry data unexpectedly or cannot be recovered with the old files. Do not delete or rename entities as a first attempt at fixing a failed migration.

<details>
<summary>Source references for the reload and ownership checks</summary>

- [HA 2026.12.2 reload action's config-entry selector](https://github.com/home-assistant/core/blob/2026.12.2/homeassistant/components/homeassistant/services.yaml#L52).
- [HA 2026.11.3 reload action schema](https://github.com/home-assistant/core/blob/2026.11.3/homeassistant/components/homeassistant/services.yaml).
- [Pinned frontend hides menu Reload for system-created entries](https://github.com/home-assistant/frontend/blob/20261125.5/src/panels/config/integrations/ha-config-entry-row.ts#L349).
- [The config-entry picker restricts entries to device/hub/service types](https://github.com/home-assistant/frontend/blob/20261125.5/src/components/ha-config-entry-picker.ts#L97).
- [Marketplace is a system integration](https://github.com/home-assistant/core/blob/2026.12.2/homeassistant/components/marketplace/manifest.json).
- [Registry lookup functions used by the template](https://github.com/home-assistant/core/blob/2026.12.2/homeassistant/helpers/template/extensions/config_entries.py).
- [Marketplace can be initialized with system source](https://github.com/home-assistant/core/blob/2026.12.2/homeassistant/components/marketplace/__init__.py#L118).
- [Missing-folder ownership reconciliation](https://github.com/home-assistant/core/blob/2026.12.2/homeassistant/components/marketplace/utils/data.py).

</details>
