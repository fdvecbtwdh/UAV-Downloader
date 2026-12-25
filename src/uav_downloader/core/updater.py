#!/usr/bin/env python
# coding: utf-8
"""Updater logic for the frozen Windows GUI app."""

import hashlib
import os
import re
import subprocess
import sys
import tempfile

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
    return metadata.release_asset_candidates('browse')[0]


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


def staged_update_path():
    """Return a writable path for the downloaded replacement executable."""
    name = 'UAV_Browser.exe'
    try:
        base = str(current_exe_name() or '').strip()
        if base:
            name = base
    except Exception:
        pass
    filename = name + '.new'
    candidates = []
    try:
        if is_frozen():
            exe_dir = os.path.dirname(sys.executable or '')
            if exe_dir:
                candidates.append(exe_dir)
    except Exception:
        pass
    try:
        tmp_dir = tempfile.gettempdir()
        if tmp_dir and tmp_dir not in candidates:
            candidates.append(tmp_dir)
    except Exception:
        pass
    for directory in candidates:
        probe = os.path.join(directory, filename)
        try:
            with open(probe, 'ab'):
                pass
            _remove_quiet(probe)
            return probe
        except OSError:
            continue
        except Exception:
            continue
    try:
        return os.path.join(tempfile.gettempdir(), filename)
    except Exception:
        return filename


def _remove_quiet(path):
    try:
        if path and os.path.exists(path):
            os.remove(path)
    except Exception:
        pass


def download_asset(url, dest_path, progress_cb=None, timeout=60, expected_sha256=None):
    part_path = dest_path + '.part'
    verify_sha = None
    if expected_sha256:
        candidate = str(expected_sha256).strip().lower()
        if not re.fullmatch(r'[0-9a-f]{64}', candidate):
            _remove_quiet(part_path)
            return False
        verify_sha = candidate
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
            # the wire. Do not compare compressed length to the executable size.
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

        if os.path.getsize(part_path) <= 3_000_000:
            _remove_quiet(part_path)
            return False
        with open(part_path, 'rb') as f:
            valid_header = f.read(2) == b'MZ'
        if not valid_header:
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


def _bat_quote(path):
    return '"' + str(path).replace('"', '""').replace('%', '%%') + '"'


def _restart_environment():
    """Environment for launching the replacement exe as a fresh top-level app.

    A frozen PyInstaller 6.10+ onefile app keeps private ``_PYI_*`` variables
    that tell its bootloader to reuse the already-extracted ``_MEI*`` folder.
    Passing them to the restarted exe makes it skip extraction and try to load
    ``python312.dll`` from the old (already deleted) temp folder.  Clear them
    and ask PyInstaller to reset its environment instead.
    """
    env = dict(os.environ)
    for key in list(env):
        if str(key).upper().startswith('_PYI_'):
            env.pop(key, None)
    env['PYINSTALLER_RESET_ENVIRONMENT'] = '1'
    return env


def apply_update_and_restart(new_exe_path):
    if not is_frozen():
        return False
    try:
        cur = sys.executable
        pid = os.getpid()
        bat = os.path.join(tempfile.gettempdir(), f'uav_update_{pid}.bat')
        body = f"""@echo off
setlocal
set /a n=0
:retry
move /Y {_bat_quote(new_exe_path)} {_bat_quote(cur)} >nul 2>&1
if not errorlevel 1 goto done
set /a n+=1
if %n% GEQ 120 goto giveup
ping -n 2 127.0.0.1 >nul
goto retry
:giveup
del {_bat_quote(new_exe_path)} >nul 2>&1
:done
start "" {_bat_quote(cur)}
del "%~f0" >nul 2>&1
"""
        encoding = 'mbcs' if os.name == 'nt' else 'utf-8'
        with open(bat, 'w', encoding=encoding, errors='replace') as f:
            f.write(body)
        flags = (
            getattr(subprocess, 'CREATE_NO_WINDOW', 0) |
            getattr(subprocess, 'CREATE_NEW_PROCESS_GROUP', 0)
        )
        subprocess.Popen(['cmd', '/c', bat], creationflags=flags,
                         close_fds=True, env=_restart_environment())
        return True
    except Exception:
        return False
