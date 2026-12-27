#!/usr/bin/env python
# coding: utf-8
"""Updater logic for the frozen Windows GUI app.

The packaged app is a PyInstaller ``onedir`` folder (``UAV_Browser.exe`` +
``_internal/``) distributed as ``UAV_Browser.zip``.  Updating therefore cannot
overwrite files in place while the app is running: the updater downloads and
verifies the zip, extracts it into a staging folder, and (after the user
confirms a restart) launches an external PowerShell helper that waits for this
process to exit, swaps the application folder, and starts the new build.
"""

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

import requests
from uav_downloader.core import config
from uav_downloader import metadata


REPO = metadata.RELEASE_REPOSITORY
API_LATEST = f"https://api.github.com/repos/{REPO}/releases/latest"
API_CANDIDATES = (
    API_LATEST,
    f"https://api.github.com/repos/{metadata.GITHUB_REPOSITORY}/releases/latest",
) + tuple(
    f"https://api.github.com/repos/{repo}/releases/latest"
    for repo in metadata.LEGACY_GITHUB_REPOSITORIES
)

APP_EXE_NAME = 'UAV_Browser.exe'
PAYLOAD_DIR_NAME = 'payload'
PENDING_MARKER_NAME = 'pending_update.json'
MIN_EXE_UPDATE_BYTES = 3_000_000
MIN_ZIP_UPDATE_BYTES = 1_000_000
_MAX_ARCHIVE_ENTRIES = 20_000
_MAX_ARCHIVE_UNCOMPRESSED = 2 * 1024 * 1024 * 1024


def _session():
    """requests session that reuses the ONE shared SSLContext (ssl_util) so the
    updater's background HTTPS can't race a fresh SSLContext construction with the
    site scrapers — that race is the concurrent-SSLContext native crash (issue #25)."""
    s = requests.Session()
    try:
        from uav_downloader.core import ssl as ssl_util
        s.mount('https://', ssl_util.SharedSSLAdapter())
    except Exception:
        pass
    return s


def parse_version(s):
    text = str(s or '').strip()
    if text.lower().startswith('v'):
        text = text[1:]
    parts = re.split(r'[.\-_\s+]+', text)
    nums = []
    for part in parts:
        if not part:
            continue
        m = re.match(r'\d+', part)
        nums.append(int(m.group(0)) if m else 0)
        if len(nums) >= 3:
            break
    while len(nums) < 3:
        nums.append(0)
    return tuple(nums[:3])


def is_newer(latest, current):
    return parse_version(latest) > parse_version(current)


def current_build():
    """Return the packaged build number, or 0 for unstamped source runs."""
    try:
        from uav_downloader import build_info
        value = getattr(build_info, 'BUILD_NUMBER', 0)
    except Exception:
        return 0
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        return 0
    return value


def release_build(release_info):
    """Return the integer run number from an ``auto-<N>`` release tag."""
    try:
        tag = str((release_info or {}).get('tag') or '').strip()
    except Exception:
        return None
    match = re.fullmatch(r'auto[._-]?(\d+)', tag, re.IGNORECASE)
    if not match:
        return None
    try:
        return int(match.group(1))
    except Exception:
        return None


def release_is_newer(release_info, current_version=None, running_build=None):
    if current_version is None:
        current_version = metadata.VERSION
    if running_build is None:
        running_build = current_build()
    if isinstance(running_build, bool):
        running_build = 0
    try:
        running_build = int(running_build)
    except Exception:
        running_build = 0
    build = release_build(release_info)
    if build is not None:
        return build > max(0, running_build)
    try:
        version = (release_info or {}).get('version', '')
    except Exception:
        version = ''
    return is_newer(version, current_version)


def check_latest(timeout=10):
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "UAV-Downloader-Updater",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    try:
        with _session() as s:
            response = None
            for api_url in API_CANDIDATES:
                try:
                    candidate = s.get(
                        api_url,
                        headers=headers,
                        timeout=timeout,
                        **config.proxy_request_kwargs(),
                    )
                except (requests.ConnectionError, requests.Timeout):
                    continue
                if candidate.status_code == 200:
                    response = candidate
                    break
        if response is None:
            return None
        data = response.json()
        tag = str(data.get('tag_name') or '').strip()
        if not tag:
            return None
        version = tag[1:] if tag.lower().startswith('v') else tag
        assets = {}
        for asset in data.get('assets') or []:
            name = asset.get('name')
            url = asset.get('browser_download_url')
            if name and url:
                assets[str(name)] = str(url)
        return {
            "tag": tag,
            "version": version,
            "html_url": data.get('html_url') or '',
            "notes": str(data.get('body') or '')[:4000],
            "assets": assets,
            "name": str(data.get('name') or '').strip()[:300],
            "published_at": str(data.get('published_at') or '')[:40],
            "build": release_build({'tag': tag}),
        }
    except Exception:
        return None


def current_exe_name():
    if is_frozen():
        return os.path.basename(sys.executable)
    return APP_EXE_NAME


def update_archive_name():
    """Return the canonical release asset name for the onedir update zip."""
    try:
        candidates = metadata.release_asset_candidates('browse')
    except Exception:
        candidates = ()
    for candidate in candidates:
        if str(candidate).lower().endswith('.zip'):
            return str(candidate)
    return 'UAV_Browser.zip'


def find_asset_url(release_info, channel='browse'):
    """Find a canonical or v2-compatible asset for a logical application."""
    assets = (release_info or {}).get('assets') or {}
    for name in metadata.release_asset_candidates(channel):
        url = assets.get(name)
        if url:
            return str(url)
    return ''


def is_frozen():
    return bool(getattr(sys, 'frozen', False))


def current_app_dir():
    """Return the folder that contains the running exe and ``_internal``."""
    try:
        if is_frozen() and sys.executable:
            return os.path.dirname(os.path.abspath(sys.executable))
    except Exception:
        pass
    return ''


def _valid_asset_filename(name):
    if not isinstance(name, str) or not name or len(name) > 255:
        return False
    for ch in name:
        code = ord(ch)
        if code < 32 or code == 127:
            return False
        if ch in '/\\':
            return False
    return True


def checksum_asset_url(release_info):
    try:
        assets = (release_info or {}).get('assets') or {}
        url = assets.get('UAV_SHA256SUMS.txt')
    except Exception:
        return ''
    return str(url) if url else ''


def _parse_sha256sums(text, asset_name):
    for raw_line in str(text or '').splitlines():
        line = raw_line.strip()
        if not line:
            continue
        match = re.match(r'^([0-9a-fA-F]{64})\s+\*?(.+?)\s*$', line)
        if not match:
            continue
        if match.group(2) == asset_name:
            return match.group(1).lower()
    return ''


def fetch_expected_sha256(release_info, asset_name, timeout=15):
    """Return the published SHA-256 for ``asset_name`` from the release sums."""
    if not _valid_asset_filename(asset_name):
        return ''
    url = checksum_asset_url(release_info)
    if not url:
        return ''
    try:
        with _session() as s, s.get(
                url, timeout=timeout, headers={'Accept-Encoding': 'identity'},
                **config.proxy_request_kwargs()) as r:
            if getattr(r, 'status_code', None) != 200:
                return ''
            content = getattr(r, 'content', None)
            if content is not None:
                if isinstance(content, (bytes, bytearray)):
                    if len(content) > 200 * 1024:
                        return ''
                    text = bytes(content).decode('utf-8', errors='replace')
                else:
                    text = str(content)
                    if len(text) > 200 * 1024:
                        return ''
            else:
                text = str(getattr(r, 'text', '') or '')
                if len(text) > 200 * 1024:
                    return ''
    except Exception:
        return ''
    try:
        return _parse_sha256sums(text, asset_name)
    except Exception:
        return ''


def _staging_roots():
    """Candidate staging folders for a downloaded/extracted update, in order."""
    roots = []
    try:
        if is_frozen() and sys.executable:
            app_dir = os.path.dirname(os.path.abspath(sys.executable))
            parent = os.path.dirname(app_dir)
            if parent:
                roots.append(os.path.join(
                    parent, '.uav-update-' + os.path.basename(app_dir)))
    except Exception:
        pass
    try:
        tmp_dir = tempfile.gettempdir()
        if tmp_dir:
            root = os.path.join(tmp_dir, 'uav-update-staging')
            if root not in roots:
                roots.append(root)
    except Exception:
        pass
    return roots


def staging_dir():
    """Return a writable staging root for the onedir update archive."""
    for root in _staging_roots():
        try:
            os.makedirs(root, exist_ok=True)
            probe = os.path.join(root, '.write-probe')
            with open(probe, 'ab'):
                pass
            _remove_quiet(probe)
            return root
        except Exception:
            continue
    try:
        fallback = os.path.join(tempfile.gettempdir(), 'uav-update-staging')
    except Exception:
        fallback = 'uav-update-staging'
    return fallback


def staged_update_path():
    """Return the download path for the onedir update archive (zip)."""
    return os.path.join(staging_dir(), update_archive_name())


def staged_payload_dir():
    """Return the folder where the extracted onedir payload is staged."""
    return os.path.join(staging_dir(), PAYLOAD_DIR_NAME)


def _pending_marker_path(stage_root=None):
    return os.path.join(stage_root or staging_dir(), PENDING_MARKER_NAME)


def _remove_quiet(path):
    try:
        if path and os.path.exists(path):
            os.remove(path)
    except Exception:
        pass


def _remove_tree_quiet(path):
    try:
        if path and os.path.isdir(path):
            shutil.rmtree(path, ignore_errors=True)
    except Exception:
        pass


def clear_pending_update():
    """Remove any staged update (archive, payload and marker)."""
    try:
        root = _existing_staging_root() or staging_dir()
    except Exception:
        return
    _remove_tree_quiet(root)


def download_asset(url, dest_path, progress_cb=None, timeout=60, expected_sha256=None):
    part_path = dest_path + '.part'
    verify_sha = None
    if expected_sha256:
        candidate = str(expected_sha256).strip().lower()
        if not re.fullmatch(r'[0-9a-f]{64}', candidate):
            _remove_quiet(part_path)
            return False
        verify_sha = candidate
    is_zip = str(dest_path).lower().endswith('.zip')
    min_bytes = MIN_ZIP_UPDATE_BYTES if is_zip else MIN_EXE_UPDATE_BYTES
    _remove_quiet(part_path)
    try:
        with _session() as s, s.get(
                url, stream=True, timeout=timeout, headers={'Accept-Encoding': 'identity'},
                **config.proxy_request_kwargs()) as r:
            if r.status_code != 200:
                return False
            length_header = r.headers.get('content-length')
            expected = int(length_header) if length_header is not None else None
            if expected is not None and expected <= 0:
                return False
            # requests.iter_content yields decoded bytes; Content-Length is on
            # the wire. Do not compare compressed length to the archive size.
            encoded = r.headers.get('content-encoding', '').strip().lower() not in ('', 'identity')
            total = (expected or 0) if not encoded else 0
            downloaded = 0
            with open(part_path, 'wb') as f:
                for chunk in r.iter_content(chunk_size=1024 * 256):
                    if not chunk:
                        continue
                    f.write(chunk)
                    downloaded += len(chunk)
                    if progress_cb:
                        try:
                            progress_cb(downloaded, total)
                        except Exception:
                            pass
            if expected is not None:
                measured = r.raw.tell() if encoded else downloaded
                if measured != expected:
                    _remove_quiet(part_path)
                    return False

        if os.path.getsize(part_path) < min_bytes:
            _remove_quiet(part_path)
            return False
        with open(part_path, 'rb') as f:
            header = f.read(4)
        if is_zip:
            if header not in (b'PK\x03\x04', b'PK\x05\x06', b'PK\x07\x08'):
                _remove_quiet(part_path)
                return False
        elif header[:2] != b'MZ':
            _remove_quiet(part_path)
            return False
        if verify_sha is not None:
            digest = hashlib.sha256()
            with open(part_path, 'rb') as f:
                while True:
                    chunk = f.read(1024 * 256)
                    if not chunk:
                        break
                    digest.update(chunk)
            if digest.hexdigest() != verify_sha:
                _remove_quiet(part_path)
                return False
        os.replace(part_path, dest_path)
        return True
    except Exception:
        _remove_quiet(part_path)
        return False


def validate_payload_dir(payload_dir):
    """Return True when ``payload_dir`` looks like an extracted onedir app."""
    if not payload_dir or not os.path.isdir(payload_dir):
        return False
    exe = os.path.join(payload_dir, APP_EXE_NAME)
    internal = os.path.join(payload_dir, '_internal')
    return os.path.isfile(exe) and os.path.isdir(internal)


def _payload_root_in(directory):
    """Locate the folder containing the exe, allowing one top-level wrapper."""
    if os.path.isfile(os.path.join(directory, APP_EXE_NAME)):
        return directory
    try:
        entries = [name for name in os.listdir(directory)
                   if name not in ('__MACOSX',)]
    except OSError:
        return ''
    dirs = [name for name in entries
            if os.path.isdir(os.path.join(directory, name))]
    if len(dirs) == 1:
        candidate = os.path.join(directory, dirs[0])
        if os.path.isfile(os.path.join(candidate, APP_EXE_NAME)):
            return candidate
    return ''


def extract_update_archive(archive_path, info=None):
    """Extract the verified update zip into the staging payload folder.

    Returns the payload directory (containing ``UAV_Browser.exe`` and
    ``_internal``) or ``''`` when the archive is invalid/unsafe.
    """
    payload_dir = staged_payload_dir()
    staging = staging_dir()
    temp_extract = os.path.join(staging, 'extract.tmp')
    try:
        with zipfile.ZipFile(archive_path) as zf:
            members = zf.infolist()
            if not members or len(members) > _MAX_ARCHIVE_ENTRIES:
                return ''
            total = 0
            for member in members:
                name = member.filename.replace('\\', '/')
                if not name or name.startswith('/'):
                    return ''
                parts = [part for part in name.split('/')
                         if part not in ('', '.')]
                if any(part == '..' for part in parts):
                    return ''
                if parts and ':' in parts[0]:
                    return ''
                if (member.external_attr >> 16) & 0o170000 == 0o120000:
                    return ''
                total += max(0, int(member.file_size or 0))
                if total > _MAX_ARCHIVE_UNCOMPRESSED:
                    return ''
            _remove_tree_quiet(temp_extract)
            os.makedirs(temp_extract, exist_ok=True)
            zf.extractall(temp_extract)
        root = _payload_root_in(temp_extract)
        if not root or not validate_payload_dir(root):
            _remove_tree_quiet(temp_extract)
            return ''
        _remove_tree_quiet(payload_dir)
        os.replace(root, payload_dir)
        _remove_tree_quiet(temp_extract)
        _write_pending_marker(info, staging)
        return payload_dir
    except Exception:
        _remove_tree_quiet(temp_extract)
        return ''


def _write_pending_marker(info=None, stage_root=None):
    try:
        data = {}
        if isinstance(info, dict):
            for key in ('tag', 'version', 'build', 'name'):
                value = info.get(key)
                if isinstance(value, (str, int)) and not isinstance(value, bool):
                    data[key] = value
        data['archive'] = update_archive_name()
        with open(_pending_marker_path(stage_root), 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False)
    except Exception:
        pass


def _existing_staging_root():
    for root in _staging_roots():
        try:
            payload = os.path.join(root, PAYLOAD_DIR_NAME)
            if validate_payload_dir(payload):
                return root
        except Exception:
            continue
    return ''


def pending_update():
    """Return metadata for a fully staged update awaiting a restart, or None."""
    try:
        root = _existing_staging_root()
        if not root:
            return None
        payload = os.path.join(root, PAYLOAD_DIR_NAME)
        if not validate_payload_dir(payload):
            return None
        data = {}
        try:
            with open(_pending_marker_path(root), 'r', encoding='utf-8') as f:
                loaded = json.load(f)
            if isinstance(loaded, dict):
                data = loaded
        except Exception:
            pass
        data = {key: value for key, value in data.items()
                if key in ('tag', 'version', 'build', 'name', 'archive')}
        data['payload_dir'] = payload
        return data
    except Exception:
        return None


def _bat_quote(path):
    return '"' + str(path).replace('"', '""').replace('%', '%%') + '"'


def _ps_quote(value):
    return "'" + str(value).replace("'", "''") + "'"


def _restart_environment():
    """Environment for launching the replacement app as a fresh top-level app.

    A frozen PyInstaller app inherits private ``_PYI_*`` variables; passing
    them to the restarted exe can make it reuse the old runtime folder.  Clear
    them and ask PyInstaller to reset its environment instead.
    """
    env = dict(os.environ)
    for key in list(env):
        if str(key).upper().startswith('_PYI_'):
            env.pop(key, None)
    env['PYINSTALLER_RESET_ENVIRONMENT'] = '1'
    return env


def _update_script(app_dir, payload_dir, pid, args=None):
    stage_root = os.path.dirname(os.path.abspath(payload_dir))
    log_path = os.path.join(stage_root, 'apply_update.log')
    ps_args = '@(' + ', '.join(_ps_quote(arg) for arg in (args or [])) + ')'
    return f"""$ErrorActionPreference = 'SilentlyContinue'
$pidToWait = {int(pid)}
$appDir = {_ps_quote(app_dir)}
$stagedDir = {_ps_quote(payload_dir)}
$exeName = {_ps_quote(APP_EXE_NAME)}
$logPath = {_ps_quote(log_path)}
function Write-UpdateLog([string]$message) {{
  try {{
    Add-Content -LiteralPath $logPath -Value ("{{0}} {{1}}" -f (Get-Date -Format o), $message)
  }} catch {{}}
}}
Write-UpdateLog 'start'
for ($i = 0; $i -lt 180; $i++) {{
  if (-not (Get-Process -Id $pidToWait -ErrorAction SilentlyContinue)) {{ break }}
  Start-Sleep -Milliseconds 500
}}
Start-Sleep -Milliseconds 500
$token = Get-Random
$backup = "$appDir.old-$token"
$movedOld = $false
for ($i = 0; $i -lt 120; $i++) {{
  try {{
    [System.IO.Directory]::Move($appDir, $backup)
    $movedOld = $true
    break
  }} catch {{ Start-Sleep -Milliseconds 500 }}
}}
if (-not $movedOld) {{
  Write-UpdateLog 'app-dir-locked'
  Start-Process -FilePath (Join-Path $appDir $exeName) -WorkingDirectory $appDir
  Remove-Item -LiteralPath $PSCommandPath -Force -ErrorAction SilentlyContinue
  exit 1
}}
$movedNew = $false
for ($i = 0; $i -lt 60; $i++) {{
  try {{
    [System.IO.Directory]::Move($stagedDir, $appDir)
    $movedNew = $true
    break
  }} catch {{ Start-Sleep -Milliseconds 500 }}
}}
if (-not $movedNew) {{
  Write-UpdateLog 'payload-move-failed'
  try {{ [System.IO.Directory]::Move($backup, $appDir) }} catch {{}}
  Start-Process -FilePath (Join-Path $appDir $exeName) -WorkingDirectory $appDir
  Remove-Item -LiteralPath $PSCommandPath -Force -ErrorAction SilentlyContinue
  exit 1
}}
foreach ($name in @('.uav-watcher', '.alos-watch', '.Jable_smalltool')) {{
  $oldItem = Join-Path $backup $name
  $newItem = Join-Path $appDir $name
  if (Test-Path -LiteralPath $oldItem) {{
    if (-not (Test-Path -LiteralPath $newItem)) {{
      Move-Item -LiteralPath $oldItem -Destination $newItem -Force -ErrorAction SilentlyContinue
    }}
  }}
}}
Get-ChildItem -LiteralPath $backup -Force -ErrorAction SilentlyContinue | ForEach-Object {{
  $dest = Join-Path $appDir $_.Name
  if (-not (Test-Path -LiteralPath $dest)) {{
    Move-Item -LiteralPath $_.FullName -Destination $dest -Force -ErrorAction SilentlyContinue
  }}
}}
Remove-Item -LiteralPath $backup -Recurse -Force -ErrorAction SilentlyContinue
Write-UpdateLog 'swapped'
$exePath = Join-Path $appDir $exeName
$launchArgs = {ps_args}
if ($launchArgs.Count -gt 0) {{
  Start-Process -FilePath $exePath -WorkingDirectory $appDir -ArgumentList $launchArgs
}} else {{
  Start-Process -FilePath $exePath -WorkingDirectory $appDir
}}
Start-Sleep -Milliseconds 400
# Remove the staging folder (archive, marker, log and this helper script).
Remove-Item -LiteralPath (Split-Path -Parent $PSCommandPath) -Recurse -Force -ErrorAction SilentlyContinue
"""


def apply_update_and_restart(payload_dir=None):
    """Launch the external replacement helper that swaps the app folder.

    The helper waits for this process to exit, renames the current app folder
    to a backup, moves the staged payload into place, preserves portable state
    and user files, deletes the backup and starts the new exe.  Returns True
    when the helper was started.
    """
    if not is_frozen():
        return False
    payload = payload_dir or staged_payload_dir()
    if not validate_payload_dir(payload):
        return False
    app_dir = current_app_dir()
    if not app_dir:
        return False
    try:
        pid = os.getpid()
        stage_root = os.path.dirname(os.path.abspath(payload))
        script_path = os.path.join(stage_root, f'apply_update_{pid}.ps1')
        args = list(sys.argv[1:]) if getattr(sys, 'argv', None) else []
        body = _update_script(app_dir, os.path.abspath(payload), pid, args)
        with open(script_path, 'w', encoding='utf-8-sig') as f:
            f.write(body)
        flags = (
            getattr(subprocess, 'CREATE_NO_WINDOW', 0) |
            getattr(subprocess, 'CREATE_NEW_PROCESS_GROUP', 0)
        )
        subprocess.Popen(
            ['powershell.exe', '-NoProfile', '-NonInteractive',
             '-ExecutionPolicy', 'Bypass', '-WindowStyle', 'Hidden',
             '-File', script_path],
            creationflags=flags, close_fds=True, env=_restart_environment())
        return True
    except Exception:
        return False
