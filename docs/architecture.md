# Architecture and source layout

UAV Downloader uses a `src` layout so runtime packages, build
files, documentation, and tests have explicit boundaries.

```text
src/uav_downloader/
  apps/          Tk-free download manager, watcher worker and workflow helpers
  cli/           UAV Downloader CLI and command-line argument handling
  core/          configuration, paths, migration, SSL, updater, crash logging
  entrypoints/   Windows and installed application entrypoints
  i18n/          application strings and site labels
  sites/         shared crawler contract and per-site implementations
  subtitles/     recognition, translation, LLM, settings, and provenance
  ui/            shared toolkit-free helpers (browser preview)
  web/           HTML desktop shell, local API server and media relay
packaging/windows/
  PyInstaller specifications and Windows version resources
scripts/
  deterministic build and repository-maintenance automation
tools/
  manual development and screenshot utilities
tests/
  unit, integration, regression, packaging, and migration contracts
docs/
  user and contributor documentation plus visual assets
```

## Public entrypoints

- `uav-browser` → `uav_downloader.entrypoints.browse:main`
- `uav-downloader-cli` → `uav_downloader.cli.headless:main`

The desktop entrypoint installs shared runtime guards before importing UI or
subtitle dependencies. This keeps SSL certificate setup, crash reporting, and
the frozen translation diagnostic consistent. The legacy Tk/CustomTkinter
window and the separate `uav-watcher` entry point were removed; scheduled
watching now lives in the HTML desktop app's Watcher tab.

## Site boundary

`uav_downloader.sites` owns the current registry and exposes canonical
`validate_url` and `create_site` functions. Misspelled v2 aliases remain only
as compatibility shims. Each supported site implementation shares the crawler
contract, quality preference, proxy settings, naming rules, and download
worker limits.

## Persistence boundary

New user data belongs under `UAV Downloader`; legacy locations are
read only as migration sources. Migration is copy-only, skips links, never
deletes old data, and never overwrites a file already present at the new
location.

Runtime state (download queue, watch history, Watcher config/seen) is stored
in SQLite databases in WAL mode, derived next to the legacy file names
(`download_queue.sqlite3`, `watch_history.sqlite3`, `config.sqlite3`,
`seen.sqlite3`). Legacy CSV/JSON files are read once as migration sources;
CSV remains an explicit export format. `apps/downloads.py` owns the
Tk-independent import/export, filtering, storage preflight, error taxonomy,
schedule calculation, site/code identity, and ETA formatting. The UI remains
responsible only for presentation and user confirmation. Queue rows have a
stable job ID for diagnostics and future migrations; duplicate URLs are merged
intentionally and reported to the user instead of silently disappearing.

## Release boundary

Windows release bytes are produced by pinned CI and then verified as the same
bytes through artifact download, release upload, checksums, and attestations.
The desktop app is a PyInstaller onedir build published as `UAV_Browser.zip`
(plus the NSIS installer `UAV_Browser_Setup.exe`); the auto-updater downloads
and verifies the zip, stages the extracted folder, asks for a restart, and an
external PowerShell helper swaps the application folder while the app is
closed (preserving portable `.uav-watcher` state and user files).
