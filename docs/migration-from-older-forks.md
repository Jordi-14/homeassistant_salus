# Installation and Migration Through Marketplace / HACS

Home Assistant 2026.11 and later include the **Marketplace** under **Settings > Marketplace**. It replaces HACS and carries over existing installations automatically. On older supported Home Assistant versions, continue using HACS. See the [Marketplace documentation](https://www.home-assistant.io/integrations/marketplace/).

`Jordi-14/homeassistant_salus` is now included in the Marketplace catalog (also used by older HACS installations).
The repository URL determines whether you need to migrate, even if the Marketplace or HACS shows
both repositories under the same **Salus iT600** name.

| Starting point | Path |
|---|---|
| No Salus integration installed | [New users](#new-users) |
| Old default listing: `epoplavskis/homeassistant_salus` | [Switch from the old default](#from-the-old-hacs-default-epoplavskis) |
| This repository added through Custom repositories | [Keep the existing installation](#from-this-repository-added-as-a-hacs-custom-repository) |

## New Users

Follow [Installation in the README](../README.md#installation), then configure
Salus iT600 in **Settings** > **Devices & Services**. No custom repository is
needed.

## Before Migrating

1. Back up your Home Assistant configuration.
2. Open the installed Salus repository in the Marketplace or HACS and check its GitHub URL.
3. Note the installed version.
4. Download diagnostics from **Settings** > **Devices & Services** >
   **Salus iT600**, if your installed version supports diagnostics.

The integration domain remains `salus`. Keep the existing entry in
**Settings** > **Devices & Services** so the gateway configuration and existing
entity registry records can be reused. Changing the download source is
separate from deleting that Home Assistant entry.

## From the Old HACS Default (epoplavskis)

### Home Assistant 2026.11 and later

The Marketplace migrates the existing HACS installation automatically, but that
does not itself switch an old Salus fork to this repository. Check the installed
repository URL first.

The Marketplace blocks uninstalling a configured integration unless its setup is
also removed. **Delete and uninstall** removes devices and entities too. Keep
the existing Salus integration entry when changing the download source.

#### Verified ownership transfer on Home Assistant 2026.12

Two users have confirmed the following procedure on Home Assistant OS:

- [HA 2026.12.0, issue #69](https://github.com/Jordi-14/homeassistant_salus/issues/69#issuecomment-7577922163): all 48 existing entity IDs were preserved; 20 additional MiniTRV entities appeared.
- [HA 2026.12.1, issue #71](https://github.com/Jordi-14/homeassistant_salus/issues/71#issuecomment-7581179365): all 91 entities retained their entity IDs, unique IDs and device IDs; all 26 devices retained their IDs. Heating automations continued working.

In both cases, the maintained Jordi-14 code was **already installed manually**,
but Marketplace still recorded the old epoplavskis repository as installed.
These reports verify correcting that repository ownership without deleting the
Salus setup. They do not establish that every device identity is preserved in
a direct upgrade from unmodified 0.5.3, or verify the procedure on HA 2026.11.
For those cases, open a Support / Bug issue with your exact HA version, installed
code version, device models and any local modifications before proceeding.

1. Take a full Home Assistant backup that you can restore. Note the entity IDs
   used by your automations and dashboards.
2. Temporarily **disable**, rather than delete, the existing Salus integration
   entry under **Settings > Devices & services**. Keep the gateway configuration.
3. Move the entire `custom_components/salus` folder outside `custom_components`,
   for example alongside `configuration.yaml` as `salus-before-migration`.
   Choose a new backup name if that name already exists. Keep the moved folder
   intact. The original path must be absent, not an empty folder or a symlink.
4. **Do not restart Home Assistant yet.** Open the Marketplace integration entry
   under **Settings > Devices & services** and choose **Reload** in its three-dot
   menu. If searching the integrations list does not find it, open
   `/config/integrations/integration/marketplace` on your Home Assistant instance.
5. Check Marketplace: the old `epoplavskis/homeassistant_salus` listing must no
   longer be installed. Search for **Salus iT600** and confirm the maintained
   listing links to **Jordi-14/homeassistant_salus**. If the old listing still
   owns the folder or installation is blocked, stop and restore the moved folder
   before any HA restart. Report the exact Marketplace error.
6. Install the maintained listing's **stable 0.9.12** through Marketplace. Let it
   recreate `custom_components/salus`; do not overwrite it with the backup.
   Check that `manifest.json` shows version `0.9.12`, the Jordi-14 repository and
   `salus-it600-client==0.8.0`. This is the stable version used in both reports;
   a beta is not required for the ownership transfer.
7. After installation finishes, restart Home Assistant and re-enable the
   existing Salus entry. Do not add a second gateway or re-pair devices.
8. Check existing entity IDs, device associations, dashboards and heating
   automations. Confirm Marketplace shows the Jordi-14 listing installed and
   can check for updates. Additional entities can appear. The old repository's
   Marketplace update entity may be replaced; it is separate from Salus devices.

Keep the moved folder outside `custom_components` until checks are complete.
If you stop before the new files are installed, restore the moved folder before
restarting HA. Restore the full backup if the completed migration has unexpected
results. Do not edit `.storage` to perform this procedure.

### Home Assistant 2026.10 and earlier: HACS

These legacy HACS steps also apply if you added `epoplavskis/homeassistant_salus` or another
older fork as a custom repository.

1. In HACS, open the installed Salus repository and confirm its URL is the old
   fork, rather than `Jordi-14/homeassistant_salus`.
2. Use that repository's menu to remove its HACS download. This can remove the
   installed integration files. Keep the Salus entry under **Settings** >
   **Devices & Services**, and do not restart Home Assistant yet.
3. If the old fork was added as a custom repository, remove its URL from
   HACS's **Custom repositories** list too.
4. Search HACS for **Salus iT600**, clearing any downloaded-only filter.
   Select the default listing for `Jordi-14/homeassistant_salus` and download
   the latest stable release. Do not add it as a custom repository.
5. Once the new download finishes successfully, restart Home Assistant.
6. Open **Settings** > **Devices & Services** and check the existing Salus
   integration. Do not add a second gateway entry.

Both repositories install to `custom_components/salus`. Finish removing the old
HACS download before downloading the new one; removing the old download
later could delete the newly installed files. Do not keep both forks installed.

The shared domain allows reuse of the existing configuration, but entity
coverage and unique IDs can differ between versions. Check the entities and
automations after restarting, as described below.

## From This Repository Added as a HACS Custom Repository

If the installed repository URL is already `Jordi-14/homeassistant_salus`, you
already have the correct integration. Inclusion in the default catalog does
not require a reinstall or a new gateway setup.

1. Keep the existing Marketplace or HACS download and Home Assistant integration entry.
2. Continue installing updates from the same repository in the Marketplace or HACS and restart
   Home Assistant after an integration update, as usual.
3. Allow the Marketplace or HACS to refresh its catalog. The repository can then be recognized as
   a default entry rather than a custom one.

You do not need to remove the custom repository registration manually. Do not
remove the installed download just to change its label. If your custom URL
points to a different fork, use the old-default migration steps above instead.

## After Restart

Check the integration before changing entity IDs:

- All expected devices are present.
- Climate, sensor, binary sensor, switch, cover, and lock entities become available after polling.
- Existing automations still reference the intended entities.
- Diagnostics download still works.
- Logs do not show repeated setup, polling, or duplicate unique ID errors.

For duplicate-looking entities:

1. Compare the old and new entity state, device class, unit, and attributes.
2. Check which entity your dashboards and automations currently use.
3. Disable the unused entity first if you are not sure.
4. Delete old registry entries only after confirming they are not used.
5. Rename the kept entity if you need to preserve the old dashboard or automation name.

## When To Open An Issue

Open a Support / Bug issue if migration leaves missing devices, unavailable
entities, duplicate unique ID warnings, or command failures. Attach diagnostics
and include:

- The old fork URL.
- The old and new `homeassistant_salus` versions if known.
- Home Assistant version.
- Gateway model, such as UGE600 or UG800.
- A list of affected entity IDs.

## Rollback

Restore the full Home Assistant backup to roll back a Marketplace migration.
For the legacy HACS procedure, you can reinstall the previous fork and restart
Home Assistant. Restore your Home Assistant backup if the migration changed
entity registry data in a way you cannot easily undo from the UI.
