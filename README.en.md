<p align="center">
  <strong>English</strong> · <a href="./README.md">简体中文</a> · <a href="./README.zh-TW.md">繁體中文</a> · <a href="./README.ja.md">日本語</a> · <a href="./MANUAL.th.md">คู่มือภาษาไทย</a>
</p>

<h1 align="center">UAV Downloader <sub>personal fork</sub></h1>

<p align="center">
  <a href="https://github.com/fdvecbtwdh/UAV-Downloader/releases/latest"><img alt="Latest release" src="https://img.shields.io/github/v/release/fdvecbtwdh/UAV-Downloader?style=flat-square&label=release&color=ff5263" /></a>
  <a href="https://github.com/fdvecbtwdh/UAV-Downloader/releases"><img alt="Total downloads" src="https://img.shields.io/github/downloads/fdvecbtwdh/UAV-Downloader/total?style=flat-square&label=downloads&color=2ea44f" /></a>
  <a href="https://github.com/fdvecbtwdh/UAV-Downloader"><img alt="GitHub Stars" src="https://img.shields.io/github/stars/fdvecbtwdh/UAV-Downloader?style=flat-square&logo=github&color=f5b942" /></a>
  <a href="./LICENSE"><img alt="Apache 2.0 license" src="https://img.shields.io/github/license/fdvecbtwdh/UAV-Downloader?style=flat-square" /></a>
  <a href="https://github.com/fdvecbtwdh/UAV-Downloader/pkgs/container/uav-downloader"><img alt="Docker amd64 and arm64" src="https://img.shields.io/badge/Docker-amd64%20%7C%20arm64-2496ed?style=flat-square&logo=docker&logoColor=white" /></a>
</p>

<p align="center">
  <strong><a href="https://github.com/fdvecbtwdh/UAV-Downloader/releases/latest/download/UAV_Browser_Setup.exe">Download installer (NSIS setup)</a></strong>
  ·
  <strong><a href="https://github.com/fdvecbtwdh/UAV-Downloader/releases/latest/download/UAV_Browser.zip">Download portable build (zip, with Watcher; extract and run UAV_Browser.exe)</a></strong>
  ·
  <a href="https://github.com/fdvecbtwdh/UAV-Downloader/releases/latest">Latest release</a>
</p>

## About

This repository is a personal fork of [Alos21750/UAV-Downloader](https://github.com/Alos21750/UAV-Downloader). It only changes the desktop UI and the download transport; site scraping, subtitles, CLI and Docker stay as upstream, while upstream Watcher's scheduled tracking is merged into the same HTML desktop application.

Main upstream features:

- Scrape and download videos from JableTV, MissAV, SupJav, Hanime1 and Huangguo.
- UAV Watcher tracks new videos by category on a schedule.
- Generates AI subtitles after each download (`.ja.srt` / `.en.srt` / `.zh-TW.srt`), locally by default with no API key.
- Headless CLI and Docker (amd64 / arm64).

This page only describes the fork's changes; `docs/` and `MANUAL.th.md` keep the upstream documents.

## What this fork changes

- **New desktop UI (default)**: replaces the CustomTkinter GUI with an embedded HTML/CSS/JS single page hosted in pywebview, with five tabs: Browse, Downloads, Library, History and Settings. The old Tk/CustomTkinter UI and the legacy `uav-watcher` command were removed.
- **Video mode / low-traffic mode**: Browse defaults to large cover cards; clicking a cover or title opens the in-app watch page (see below), and selecting items reveals a floating batch bar. The "Low-traffic mode" toggle in the header switches back to the compact layout (`ui_mode` pref, persisted).
- **In-app watch page**: the Watch button on Browse cards and History entries no longer sends you to the system browser; it opens a hanime1.me-style detail page inside the app: embedded ArtPlayer 5.4.0 player (MIT; Hanime1 multi-quality MP4 with a quality menu; JableTV, MissAV, SupJav and Huangguo HLS played through a same-origin media relay using bundled hls.js; playback speed, PiP/web-fullscreen/fullscreen and seeking) with title, views/likes/uploader/date/duration, clickable genre and tag chips that run a site search, expandable description and related videos, plus Back, Preview ? (open on the source site) and an in-app Download button (the source site's download link is not used). The media relay only proxies the playback and segment URLs resolved for the current page (with the site's Referer/Origin/CDN auth headers) and rewrites HLS playlists to same-origin random-token paths; backend in `src/uav_downloader/web/watch.py`, bundled ArtPlayer 5.4.0 (MIT) and hls.js 1.7.4 (Apache-2.0, see `THIRD_PARTY_NOTICES.md`).
- **Browse home exploration and filters**: selecting a site first shows its homepage feed (horizontal rows for Hanime1, JableTV and MissAV with horizontal scrolling and More buttons; Huangguo/SupJav fall back to categories) and mirrors the source site's filters: Hanime1 type/genre, searchable multi-select tags, sort order, release date and duration; JableTV hot time and grouped tag links; MissAV search category and sort order ? alongside the existing search box, categories and pagination.
- **Watcher merged into the desktop app**: the formerly separate `UAV_Watcher.exe` is no longer released as its own program; scheduled tracking now lives in the HTML UI's "Watcher" tab with site/category selection, default and per-site folders/baseline dates, MissAV version preference, automatic subtitles, Huangguo collections, scan schedule (interval hours or daily time), Start/Stop monitoring, Check now, live status/progress and logs. It keeps using the existing Watcher state directory (writable `.uav-watcher` beside the app or `%APPDATA%\UAV Downloader\watch`, with its `config.sqlite3` / `seen.sqlite3` (SQLite/WAL; legacy `config.json` / `seen.json` are imported automatically)), so existing selections and history carry over. Resolution, filename mode, workers, speed limit, recognition quality, proxy, theme and language are shared with the browser and configured in Settings. The monitoring thread is stopped safely on exit. Releases no longer include a separate `UAV_Watcher.exe`; the desktop app is always `UAV_Browser.exe` (shipped as the portable single file or the NSIS installer).
- **Windows installer**: every release ships an NSIS installer, `UAV_Browser_Setup.exe`, alongside the portable `UAV_Browser.zip` (onedir; extract and run `UAV_Browser.exe`). It installs for the current user under `%LOCALAPPDATA%\Programs\UAV Downloader` (no admin rights needed; the folder stays writable so the built-in auto-updater can replace the app folder after a restart), creates Start Menu and optional Desktop shortcuts and registers an uninstaller in Apps & features. It installs the same onedir build (`UAV_Browser.exe` and the `_internal` folder); settings and the queue remain in `%APPDATA%\UAV Downloader`. When launched from the Start Menu shortcut or the finish page, the default relative `download` folder is placed under the user's Downloads folder (change it in Settings); Watcher state stays in `.uav-watcher` beside the app, and uninstalling keeps personal settings, downloads and Watcher state. The portable build runs after extracting the zip — use either one.
- **Auto-update**: on startup the app checks this repository's [GitHub Releases](https://github.com/fdvecbtwdh/UAV-Downloader/releases) in the background for the latest build (tags are `auto-<N>`, and the run number is stamped into the packaged exe); when a newer build exists a banner appears at the top of the page, and Settings → Updates also has a manual Check for updates button. Clicking Update now downloads the latest `UAV_Browser.zip` (verifying its SHA-256 against the release's `UAV_SHA256SUMS.txt` when present) and extracts it to a staging folder; the page then prompts that the update is ready and a restart is required. Clicking Restart now launches an external helper that waits for the app to exit, swaps the application folder (keeping portable `.uav-watcher` state and user files) and starts the new version; on failure the old folder is restored. Installing only works in the packaged onedir build; source runs only report that a newer build exists, and an old single-file installation needs one manual switch to the `UAV_Browser.zip` / installer build.
- **Phone access and PWA**: Settings → Phone / remote access can enable a second LAN/Tailscale listener (default port 8787); every API still requires a pairing bearer token, the remote listener rejects cross-origin requests, and the local window listener keeps its loopback-only Host allowlist. The settings panel shows pairing links with the token and accepts an optional public HTTPS address (for example a Cloudflare Tunnel hostname) so the pairing links use it. Failed authentication is rate-limited per client with `Retry-After`, responses carry HSTS, and the access token can be regenerated from the same panel; for public access expose the port only through an HTTPS tunnel/reverse proxy such as Cloudflare Tunnel rather than a raw port forward. Opening a link in a phone browser uses the same Browse, Watch, Downloads, Library, History, Watcher and Settings UI (parsing, media relay, downloads, subtitles and scheduled tracking still run on the computer; nothing works when it is off). The app now ships a PWA manifest, Service Worker, icons and responsive/touch mobile layout (two-column covers, scrollable tab bar, larger touch targets and safe-area handling), supports exporting the queue as a download and importing a URL file from the phone browser, and plays remote HLS through the same-origin relay with a native HLS fallback on iOS.
- **Library**: scans videos in the download folder, fills title/site/resolution from the queue and a local index, fetches missing covers, and lets you play a video or open its folder.
- **History**: records the videos you open from Browse (title, site, cover, watch time), newest first; search, re-open, download directly, or clear it. Stored in `%APPDATA%\UAV Downloader\watch_history.sqlite3` (SQLite/WAL, up to 300 entries, de-duplicated by URL; a legacy `watch_history.json` is imported automatically).
- **Retry all**: requeues unfinished, failed, paused and cancelled rows plus finished rows that carry a subtitle error.
- **Network error hints**: common network errors get a one-line suggestion underneath, e.g. "Timed out — try checking your proxy (e.g. Clash) or switching node, then retry."
- **Clash node availability test** (Settings → Clash node test; on by default, can be turned off): through the local Clash / mihomo controller, tests every node of the active group against the five sites and shows the result as a table; click any column header (node name or a site) to sort by delay ascending ▲ / descending ▼. Besides latency it runs a real connectivity check (`clash_deep_check`, on by default): the delay API counts any HTTP response (403/404) as success, so only nodes/sites that pass the delay pass are checked further — after switching the active node, the remaining sites are probed in parallel (up to 5 concurrent browser-like GETs with a Chrome TLS fingerprint, any saved cf_clearance override, and mirror fallback when a site homepage is challenged) with a short timeout adapted from the delay (1.5–3s). Delay-failed cells are kept as-is instead of being probed again. Cloudflare blocks are marked as an amber "blocked" cell (hover for HTTP status/delay); when a site's rules route through another Selector group that contains the node, that group is switched too and restored afterwards, while non-selectable routes are marked "not tested". Status polling uses cached node/group info while the job runs, so it no longer queries the controller every second. The active node (and any matching site group) changes briefly while testing, so avoid running it during downloads. Auto-discovers the Clash Party named pipe on Windows, or uses an HTTP controller with a secret; timeout, concurrency, auto-test interval and group are all in Settings.
- **Fast multi-connection download engine** (on by default): per-segment Range probe, parallel chunk downloads and automatic fallback; can be disabled in Settings or tuned with peak connections (4–64, default 24).
- **Other**: site latency speed test, deep link (`uav-browser --url`), light/dark themes, English/Chinese UI, fix for occasional connection resets.

## Run

Requires Python 3.12+; the Windows window needs WebView2 Runtime (usually present on Windows 11).

```powershell
pip install -e ".[web]"                              # or pip install -r requirements.txt
uav-browser                                          # default: new UI (pywebview)
uav-browser --url "https://jable.tv/videos/xxxx/"    # deep link: prefill the Downloads tab
uav-browser --nogui --url "..." -o D:\videos         # headless download (same as upstream)
```

- Settings stay in `%APPDATA%\UAV Downloader\ui_prefs.json`; the download queue lives in `download_queue.sqlite3` (SQLite/WAL, a legacy `download_queue.csv` is imported on first run; CSV is an export format only).
- On Windows you can save the launch command as `UAV-Browser.cmd` and double-click it (local file, not committed).
- Proxy: Settings → Proxy → "Use Windows proxy" (e.g. Clash) or enter a manual address; `direct` bypasses proxies.
- Common prefs: `ui_mode` (`video`/`lite`), `fast_engine` / `fast_connections`, `clash_mode` (`auto`/`http`/`pipe`), `clash_controller`, `clash_timeout_ms`, `clash_auto_minutes`.

## Phone / PWA usage

1. Start `UAV_Browser.exe` (or `uav-browser`) on the computer and open Settings → Phone / remote access.
2. Tick "Enable phone/remote access", adjust the port if needed (default 8787) and save; the panel lists pairing links for the LAN addresses (like `http://192.168.x.x:8787/#t=<token>`). Windows Firewall may ask the first time the port is opened — allow private networks only.
3. With the phone on the same Wi-Fi/LAN, or both devices joined to Tailscale, open a pairing link in the phone browser. The access token is stored in `%APPDATA%\UAV Downloader\remote_access.json` and stays the same across restarts; the browser remembers the token for that origin, so later launches can open the address directly (clear site data to forget it; don't keep tokens on shared devices).
4. To install it like an app: HTTPS is required (browsers only register Service Workers/PWAs in a secure context). Publish the local port over HTTPS, e.g. with `tailscale serve`, open `https://<your-tailnet-host>/#t=<token from Settings>` and choose Add to Home Screen in Chrome. When the settings panel itself is opened over HTTPS it also lists an HTTPS pairing link for the current origin. Reverse proxies must preserve the original Host header, otherwise POSTs whose Origin and Host differ are rejected.
5. Public HTTPS (e.g. Cloudflare Tunnel): point the tunnel at `http://127.0.0.1:8787` (or the port in Settings), then enter the tunnel hostname (for example `https://uav.example.com`) in Settings → Phone / remote access → "Public HTTPS address" and save. The pairing links then show that public URL and can be installed to the home screen. Do not port-forward 8787 directly to the internet; use an HTTPS tunnel such as Cloudflare Tunnel and add Cloudflare Access if desired. If a token may have leaked, click "Regenerate token" to invalidate every old link.
6. Security: the remote listener uses a bearer token, no cookies and no CORS, rejects cross-origin Origin headers, rate-limits failed authentication per client (returning `Retry-After`) and sends HSTS on HTTPS responses. Desktop-bridge buttons (choose folder, open folder, pick local files) hide themselves on phones; use text input, URL file import and queue export download instead.
7. Desktop behaviour is unchanged: the pywebview window keeps its random loopback token and existing layout; mobile styles only apply on narrow or touch screens.

## Tests

```powershell
pip install -e ".[dev,web]"
python -m pytest -q --timeout=30
```

- Added tests: `tests/test_web_desktop_{app,server,ui}.py` (new UI), `tests/test_watch.py` (watch page and media relay), `tests/test_web_watcher.py` (HTML Watcher backend), `tests/test_library.py` (library), `tests/test_history.py` (watch history), `tests/test_clash.py` (Clash), `tests/test_config_prefs_cache.py` (prefs cache), `tests/test_web_update.py` (auto-update), `tests/test_web_remote.py` (phone access and PWA), `tests/test_windows_installer.py` (NSIS installer and release assets).
- The rest of `tests/` are upstream's existing tests.

## Stars and activity

<p align="center">
  <img src="./docs/assets/star-history.svg" width="100%" alt="UAV Downloader GitHub star history" />
</p>

The chart is generated by this repository's GitHub Actions (`.github/workflows/star-history.yml`) from star timestamps; it records only dates, not usernames, and updates daily.

## License

Code follows upstream [Apache-2.0](./LICENSE). Use it only for lawful personal or research purposes, follow local laws and site terms, and only download content you have the right to save.

Upstream: [Alos21750/UAV-Downloader](https://github.com/Alos21750/UAV-Downloader) · builds and downloads: [Releases](https://github.com/fdvecbtwdh/UAV-Downloader/releases).
