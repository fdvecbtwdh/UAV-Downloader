"""GitHub release auto-update service for the HTML desktop UI.

The heavy lifting (GitHub API lookup, asset selection, verified download,
safe extraction and replacing the onedir app folder via an external helper)
lives in :mod:`uav_downloader.core.updater`.  This module keeps the small
amount of state the single-page UI needs: the latest check result, download
progress, the staged update and the restart hand-off.

Flow: ``install`` downloads + verifies ``UAV_Browser.zip`` and extracts it
into a staging folder; the state then becomes ``restart_required`` and the UI
asks the user to restart.  ``restart`` launches the external swap script and
lets the app exit, so the user experience is: update → "restart required" →
restart → done.
"""
from __future__ import annotations

import os
import shutil
import threading

from uav_downloader import metadata
from uav_downloader.core import updater


def _asset_name_for_url(info, url):
    try:
        assets = (info or {}).get('assets') or {}
    except Exception:
        return ''
    if isinstance(assets, dict):
        for name, asset_url in assets.items():
            if (isinstance(name, str) and name and isinstance(asset_url, str)
                    and asset_url == url):
                return name
    return ''


def _discard_staged(path):
    try:
        updater.clear_pending_update()
    except Exception:
        pass
    if not path:
        return
    for target in (str(path), str(path) + '.part'):
        try:
            if os.path.isdir(target):
                shutil.rmtree(target, ignore_errors=True)
            elif os.path.exists(target):
                os.remove(target)
        except OSError:
            pass


def _text(value, limit):
    raw = str(value or '').strip()
    cleaned = ''.join(
        ch for ch in raw
        if ch in ('\n', '\t') or ord(ch) >= 32
    )
    return cleaned[:limit]


def _version_label(version, build=0):
    base = str(version or '').strip() or '0.0.0'
    if not base.lower().startswith('v'):
        base = 'v' + base
    if isinstance(build, int) and not isinstance(build, bool) and build > 0:
        return f'{base} (build {build})'
    return base


def _build_number():
    try:
        value = updater.current_build()
    except Exception:
        return 0
    if isinstance(value, bool):
        return 0
    try:
        value = int(value)
    except (TypeError, ValueError):
        return 0
    return value if value > 0 else 0


def _is_frozen():
    try:
        return bool(updater.is_frozen())
    except Exception:
        return False


def _staged_pending():
    try:
        pending = updater.pending_update()
    except Exception:
        return None
    return pending if isinstance(pending, dict) else None


class UpdateService:
    """Thread-safe update state machine used by ``DesktopService``."""

    def __init__(self):
        self._lock = threading.RLock()
        self._op_lock = threading.Lock()
        self._on_exit = None
        self._phase = 'idle'
        self._checked = False
        self._available = False
        self._info = None
        self._error = ''
        self._error_kind = ''
        self._downloaded = 0
        self._total = 0
        self._thread = None
        self._pending = _staged_pending() if _is_frozen() else None
        if self._pending:
            self._phase = 'restart_required'
            self._available = True

    # ── Wiring ──────────────────────────────────────────────────────
    def set_exit_callback(self, callback):
        self._on_exit = callback if callable(callback) else None

    def _request_exit(self):
        callback = self._on_exit
        if callback is None:
            return
        try:
            callback()
        except Exception:
            pass

    # ── State ───────────────────────────────────────────────────────
    @staticmethod
    def _latest_summary(info):
        if not isinstance(info, dict):
            return None
        build = info.get('build')
        if isinstance(build, bool) or not isinstance(build, int):
            try:
                build = updater.release_build(info)
            except Exception:
                build = None
        return {
            'tag': _text(info.get('tag'), 80),
            'version': _text(info.get('version'), 80),
            'build': build if isinstance(build, int) and not isinstance(build, bool) else None,
            'name': _text(info.get('name'), 300),
            'notes': _text(info.get('notes'), 2000),
            'published_at': _text(info.get('published_at'), 40),
        }

    def state(self):
        with self._lock:
            build = _build_number()
            frozen = _is_frozen()
            pending = self._pending if frozen else None
            phase = self._phase
            if pending and phase in ('idle', 'available', 'uptodate', 'checking'):
                phase = 'restart_required'
            if self._total > 0:
                progress = int(min(
                    100, max(0, self._downloaded) * 100 // self._total))
            elif phase in ('restarting', 'restart_required'):
                progress = 100
            else:
                progress = 0
            asset_name = ''
            if frozen:
                try:
                    asset_name = str(updater.update_archive_name() or '')
                except Exception:
                    asset_name = ''
            latest = self._latest_summary(self._info)
            if latest is None and isinstance(pending, dict):
                synthetic = {
                    key: pending.get(key)
                    for key in ('tag', 'version', 'build', 'name')
                    if pending.get(key) is not None
                }
                if synthetic:
                    latest = self._latest_summary(synthetic)
            return {
                'current_version': str(metadata.VERSION),
                'current_build': build,
                'current_label': _version_label(metadata.VERSION, build),
                'frozen': frozen,
                'can_install': frozen,
                'phase': phase,
                'checked': bool(self._checked),
                'available': bool(self._available or pending),
                'latest': latest,
                'asset_name': asset_name,
                'progress': progress,
                'downloaded': max(0, int(self._downloaded)),
                'total': max(0, int(self._total)),
                'restart_required': bool(pending),
                'can_restart': bool(frozen and pending),
                'error': str(self._error or ''),
                'error_kind': str(self._error_kind or ''),
            }

    # ── Check for updates ───────────────────────────────────────────
    def check(self):
        if not self._op_lock.acquire(blocking=False):
            return self.state()
        try:
            with self._lock:
                if self._phase in ('downloading', 'restarting', 'restart_required'):
                    return self.state()
                if not self._pending:
                    self._pending = _staged_pending() if _is_frozen() else None
                if self._pending:
                    self._phase = 'restart_required'
                    self._available = True
                    return self.state()
                self._phase = 'checking'
                self._error = ''
                self._error_kind = ''
            info = None
            try:
                info = updater.check_latest()
            except Exception:
                info = None
            with self._lock:
                if self._phase in ('downloading', 'restarting', 'restart_required'):
                    return self.state()
                self._checked = True
                if not isinstance(info, dict):
                    # Keep a previously discovered update usable when a
                    # later check fails transiently (offline / GitHub 5xx).
                    self._phase = 'failed'
                    self._error = 'check_failed'
                    self._error_kind = 'check'
                    return self.state()
                self._info = info
                try:
                    newer = bool(updater.release_is_newer(
                        info, metadata.VERSION, _build_number()))
                except Exception:
                    newer = False
                self._available = newer
                self._phase = 'available' if newer else 'uptodate'
            return self.state()
        finally:
            self._op_lock.release()

    # ── Download + stage (restart happens in restart()) ─────────────
    def install(self):
        if not self._op_lock.acquire(blocking=False):
            return {'ok': False, 'reason': 'busy', 'state': self.state()}
        try:
            with self._lock:
                if self._phase in ('downloading', 'restarting'):
                    return {'ok': True, 'state': self.state()}
                if self._pending:
                    self._phase = 'restart_required'
                    return {'ok': True, 'state': self.state()}
                if not _is_frozen():
                    return {
                        'ok': False, 'reason': 'not_frozen',
                        'state': self.state(),
                    }
                info = self._info
                if not self._available or not isinstance(info, dict):
                    return {
                        'ok': False, 'reason': 'no_update',
                        'state': self.state(),
                    }
                try:
                    url = updater.find_asset_url(info, 'browse')
                except Exception:
                    url = ''
                if not url:
                    self._phase = 'failed'
                    self._error = 'no_asset'
                    self._error_kind = 'install'
                    return {
                        'ok': False, 'reason': 'no_asset',
                        'state': self.state(),
                    }
                self._phase = 'downloading'
                self._error = ''
                self._error_kind = ''
                self._downloaded = 0
                self._total = 0
            thread = threading.Thread(
                target=self._install_worker, args=(info, url),
                daemon=True, name='uav-update-install')
            self._thread = thread
            thread.start()
            return {'ok': True, 'state': self.state()}
        finally:
            self._op_lock.release()

    def _fail_install(self, code, staged=''):
        if staged and code in ('download_failed', 'extract_failed', 'no_target'):
            _discard_staged(staged)
        with self._lock:
            self._phase = 'failed'
            self._error = str(code or 'install_failed')
            self._error_kind = 'install'

    def _install_worker(self, info, url):
        dest = ''
        try:
            # Verify the asset that was actually selected.
            name = _asset_name_for_url(info, url)
            if not name:
                try:
                    name = str(updater.update_archive_name() or '')
                except Exception:
                    name = ''
            expected = ''
            if name:
                try:
                    expected = str(
                        updater.fetch_expected_sha256(info, name) or '')
                except Exception:
                    expected = ''
            try:
                has_sums = bool(updater.checksum_asset_url(info))
            except Exception:
                has_sums = False
            if has_sums and not expected:
                # The release advertises a checksum file but we could not
                # obtain a digest for this asset: fail closed.
                self._fail_install('checksum_failed')
                return
            try:
                dest = updater.staged_update_path()
            except Exception:
                self._fail_install('no_target')
                return

            def _progress(downloaded, total):
                with self._lock:
                    try:
                        self._downloaded = max(0, int(downloaded or 0))
                    except (TypeError, ValueError):
                        pass
                    try:
                        self._total = max(0, int(total or 0))
                    except (TypeError, ValueError):
                        pass

            try:
                ok = updater.download_asset(
                    url, dest, progress_cb=_progress,
                    expected_sha256=expected or None)
            except Exception:
                ok = False
            if not ok:
                self._fail_install('download_failed', dest)
                return
            with self._lock:
                if self._total <= 0:
                    self._total = self._downloaded
            payload = ''
            try:
                payload = str(updater.extract_update_archive(dest, info=info) or '')
            except Exception:
                payload = ''
            if not payload:
                self._fail_install('extract_failed', dest)
                return
            with self._lock:
                self._pending = {'payload_dir': payload}
                if isinstance(info, dict):
                    for key in ('tag', 'version', 'build', 'name'):
                        value = info.get(key)
                        if isinstance(value, (str, int)) and not isinstance(value, bool):
                            self._pending[key] = value
                self._phase = 'restart_required'
                self._downloaded = self._total
        except Exception:
            self._fail_install('install_failed', dest)

    # ── Restart to finish installing the staged update ──────────────
    def restart(self):
        if not self._op_lock.acquire(blocking=False):
            return {'ok': False, 'reason': 'busy', 'state': self.state()}
        try:
            with self._lock:
                if self._phase == 'restarting':
                    return {'ok': True, 'state': self.state()}
                if not _is_frozen():
                    return {
                        'ok': False, 'reason': 'not_frozen',
                        'state': self.state(),
                    }
                pending = self._pending
                if not pending:
                    pending = _staged_pending()
                    if pending:
                        self._pending = pending
                if not isinstance(pending, dict):
                    return {'ok': False, 'reason': 'no_update',
                            'state': self.state()}
            payload = str(pending.get('payload_dir') or '')
            if not payload:
                try:
                    payload = str(updater.staged_payload_dir() or '')
                except Exception:
                    payload = ''
            try:
                applied = bool(updater.apply_update_and_restart(payload))
            except Exception:
                applied = False
            if not applied:
                with self._lock:
                    self._phase = 'failed'
                    self._error = 'apply_failed'
                    self._error_kind = 'install'
                return {'ok': False, 'reason': 'apply_failed', 'state': self.state()}
            with self._lock:
                self._phase = 'restarting'
                if self._total <= 0:
                    self._total = self._downloaded
                self._downloaded = self._total
            timer = threading.Timer(0.8, self._request_exit)
            timer.daemon = True
            timer.start()
            return {'ok': True, 'state': self.state()}
        finally:
            self._op_lock.release()


__all__ = ['UpdateService']
