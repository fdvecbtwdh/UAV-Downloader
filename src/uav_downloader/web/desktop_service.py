"""Backend service used by the HTML desktop UI.

The desktop GUI is hosted in pywebview and talks to this service through a
small local HTTP server (``desktop_server``).  This module deliberately keeps
all Tk/CustomTkinter widget work out of the request path and reuses the
existing download manager, site adapters and localization helpers.
"""
from __future__ import annotations

import collections
import csv
import io
import json
import math
import os
import re
import socket
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import quote, unquote, urlsplit

from uav_downloader import sites as M3U8Sites
from uav_downloader.apps import browse as browse_module
from uav_downloader.apps.browse import (
    CSV_PATH,
    ERR_BLOCKED,
    SITES,
    DownloadManager,
    _download_row_action,
    _visible_window,
    fetch_page_data,
)
from uav_downloader.apps.downloads import (
    ACTIVE_STATES,
    DONE_STATES,
    FAILED_STATES,
    PAUSED_STATES,
    QUEUED_STATES,
    TERMINAL_STATES,
    export_items,
    extract_urls,
    load_url_file,
    next_schedule_epoch,
    site_name,
)
from uav_downloader.core import config
from uav_downloader.i18n import sites as site_i18n
from uav_downloader.i18n.locales import (
    LANGUAGES,
    T,
    get_lang,
    set_lang,
    state_label,
)
from uav_downloader.sites.base import MirrorsBlockedError
from uav_downloader.sites.hanime1 import Hanime1Browser
from uav_downloader.sites.huangguo import HuangguoBrowser
from uav_downloader.sites.supjav import SupJavBrowser
from uav_downloader.ui.preview import open_video_preview
from uav_downloader.web import browse as web_browse
from uav_downloader.web import clash as clash_module
from uav_downloader.web import history as history_module
from uav_downloader.web import library as library_module
from uav_downloader.web import watch as watch_module


_LANGUAGE_CODES = {code for code, _name in LANGUAGES}
_FEATURED_SITE_KEYS = ('JableTV', 'MissAV', 'SupJav', 'Hanime1', 'Huangguo')
_BASE_HOSTS = (
    'jable.tv', 'fs1.app', 'jablet.com', 'jablet.tv',
    'missav.ai', 'missav.ws', 'missav.live', 'missav123.com',
    'supjav.com', 'hanime1.me', 'huangguoai.com',
)
_ALLOWED_BASE_HOSTS = frozenset(
    {host for host in _BASE_HOSTS} |
    {'www.' + host for host in _BASE_HOSTS} |
    {'www.hanime1.me', 'www.huangguoai.com'}
)
_MAX_THUMB_ALLOW = 5000
_MAX_VIDEO_ITEMS = 500
_PREF_KEYS = frozenset({
    'dest', 'resolution', 'max_workers', 'concurrency', 'lang',
    'fast_engine', 'fast_connections',
    'theme', 'ui_mode', 'subtitle', 'recognition_quality', 'filename_mode',
    'filename_template', 'speed_limit_mbps', 'auto_retry_count',
    'minimum_free_gb', 'notify_on_complete', 'proxy_url', 'proxy_mode',
    'clash_mode', 'clash_controller', 'clash_secret', 'clash_pipe',
    'clash_group', 'clash_timeout_ms', 'clash_concurrency',
    'clash_auto_minutes', 'clash_enabled', 'clash_deep_check',
})
_VALID_THEMES = frozenset({'system', 'light', 'dark'})
_CONTROL_RE = re.compile(r'[\x00-\x1f\x7f]')
_DEFAULT_CSV_PATH = CSV_PATH
SPEEDTEST_TIMEOUT = 6.0
_SPEEDTEST_TARGETS = (
    ('JableTV', 'https://jable.tv/'),
    ('MissAV', 'https://missav.ai/'),
    ('SupJav', 'https://supjav.com/'),
    ('Hanime1', 'https://hanime1.me/'),
    ('Huangguo', 'https://huangguoai.com/'),
)


def _manager_count(manager, name: str) -> int:
    """Read active/pending counts from either a property or a method."""
    try:
        value = getattr(manager, name, 0)
    except Exception:
        return 0
    if callable(value):
        try:
            value = value()
        except Exception:
            return 0
    try:
        return max(0, int(value))
    except (TypeError, ValueError):
        return 0


def _error_text(item) -> str:
    """Localize a download error the same way the Tk download row does."""
    error = str(getattr(item, 'error', '') or '')
    state = str(getattr(item, 'state', '') or '')
    error_code = str(getattr(item, 'error_code', '') or '')
    text = ''
    if error and state in ('未完成', '封鎖/解析失敗', '已下載', '下載中'):
        if error == ERR_BLOCKED:
            text = T('blocked_vpn_hint')
        elif error_code:
            text = T(f'problem_{error_code}')
            if error and error not in text:
                text = f'{text} · {error}'
        else:
            text = error
    text = str(text).replace('\r\n', ' ').replace('\r', ' ').replace('\n', ' ').strip()
    if len(text) > 200:
        text = text[:197] + '...'
    return text


def _speedtest_session():
    """Create a browser-impersonated session when curl_cffi is available.

    Returns ``(session, uses_curl_cffi)``.  Kept module-level so tests can
    replace the transport without touching the network.
    """
    try:
        from curl_cffi import requests as cffi_requests
    except Exception:
        cffi_requests = None
    if cffi_requests is not None:
        try:
            return cffi_requests.Session(impersonate='chrome'), True
        except Exception:
            pass
    import requests
    session = requests.Session()
    try:
        session.trust_env = False
    except Exception:
        pass
    return session, False


def _is_speedtest_timeout(exc) -> bool:
    if isinstance(exc, (TimeoutError, socket.timeout)):
        return True
    try:
        import requests as _requests
        if isinstance(exc, _requests.exceptions.Timeout):
            return True
    except Exception:
        pass
    try:
        from curl_cffi.requests import exceptions as _cffi_exceptions
        if isinstance(exc, _cffi_exceptions.Timeout):
            return True
    except Exception:
        pass
    return False


def _probe_site_latency(url, timeout=SPEEDTEST_TIMEOUT) -> dict:
    """Measure how long the site's home page takes to answer headers."""
    session = None
    response = None
    try:
        session, uses_cffi = _speedtest_session()
        headers = dict(getattr(config, 'headers', {}) or {})
        if uses_cffi:
            headers = {
                key: value for key, value in headers.items()
                if str(key).lower() != 'user-agent'
            }
        started = time.perf_counter()
        try:
            response = session.get(
                url, headers=headers, timeout=timeout, stream=True,
                **config.proxy_request_kwargs())
            latency_ms = int(round((time.perf_counter() - started) * 1000))
        except Exception as exc:
            if _is_speedtest_timeout(exc):
                return {
                    'ok': False, 'latency_ms': None, 'status': None,
                    'error': 'timeout',
                }
            return {
                'ok': False, 'latency_ms': None, 'status': None,
                'error': 'unreachable',
            }
        try:
            raw_status = getattr(response, 'status_code', 0)
            if isinstance(raw_status, bool):
                status = None
            else:
                status = int(raw_status) or None
        except Exception:
            status = None
        return {
            'ok': True, 'latency_ms': latency_ms, 'status': status,
            'error': '',
        }
    except Exception:
        return {
            'ok': False, 'latency_ms': None, 'status': None,
            'error': 'unreachable',
        }
    finally:
        if response is not None:
            try:
                response.close()
            except Exception:
                pass
        if session is not None:
            try:
                session.close()
            except Exception:
                pass


class DesktopService:
    """Thread-safe-ish facade over the existing download manager and sites."""

    def __init__(self, dest: str = '', lang: str | None = None, *,
                 csv_path: str | None = None, manager=None):
        try:
            config.load_cf_overrides()
        except Exception:
            pass
        requested_lang = lang or config.get_ui_lang() or 'en'
        set_lang(requested_lang if requested_lang in _LANGUAGE_CODES else 'en')

        stored_dest = ''
        try:
            stored_dest = config.get_download_directory()
        except Exception:
            stored_dest = ''
        if dest in ('', 'download') and stored_dest:
            self.dest = stored_dest
        else:
            self.dest = dest or 'download'

        if csv_path:
            self._csv_path = csv_path
        elif CSV_PATH != _DEFAULT_CSV_PATH:
            # Tests sometimes replace the module-level default directly.
            self._csv_path = CSV_PATH
        else:
            self._csv_path = config.queue_csv_path()
        if manager is None:
            manager = DownloadManager(
                max_concurrent=config.get_download_concurrency())
            try:
                if os.path.exists(self._csv_path):
                    manager.load_csv(self._csv_path)
            except Exception:
                pass
        self._manager = manager
        self._save_error = ''
        self._thumb_lock = threading.Lock()
        self._thumb_allow: set[str] = set()
        self._thumb_order: collections.deque = collections.deque()
        self._clash_lock = threading.Lock()
        self._clash_job = None
        self._clash_info_cache = None
        self._watch = watch_module.WatchService()
        self._watcher = None
        self._update = None
        self._remote = None

        try:
            from uav_downloader.sites.base import set_resolution_pref, speed_limiter
            set_resolution_pref(config.get_resolution_pref())
            speed_limiter.set_limit(config.get_speed_limit_mbps())
        except Exception:
            pass

    # ── Persistence / lifecycle ─────────────────────────────────────
    def _save(self):
        try:
            self._manager.save_csv(self._csv_path)
            self._save_error = ''
        except (OSError, ValueError) as exc:
            self._save_error = str(exc)

    def shutdown(self):
        try:
            self._save()
        except Exception:
            pass
        try:
            if self._remote is not None:
                self._remote.shutdown()
        except Exception:
            pass
        try:
            if self._watcher is not None:
                self._watcher.shutdown()
        except Exception:
            pass
        try:
            if self._watch is not None:
                self._watch.close()
        except Exception:
            pass
        try:
            self._manager.cancel_all(cleanup=False)
        except Exception:
            pass

    # ── Preferences / bootstrap ─────────────────────────────────────
    @staticmethod
    def _pref(getter, default, cast=str):
        try:
            value = getter()
        except Exception:
            return default
        try:
            if cast is bool:
                return value if isinstance(value, bool) else default
            if cast is str:
                return value if isinstance(value, str) else default
            if cast is int:
                if isinstance(value, bool):
                    return default
                return int(value)
            if cast is float:
                if isinstance(value, bool):
                    return default
                converted = float(value)
                return converted if math.isfinite(converted) else default
            return cast(value)
        except Exception:
            return default

    def prefs(self) -> dict:
        proxy_mode = self._pref(config.get_proxy_mode, 'direct', str)
        if proxy_mode not in {'manual', 'system', 'direct'}:
            proxy_mode = 'direct'
        system_proxy_status = ''
        system_proxy_url = ''
        if proxy_mode == 'system':
            try:
                display_url, status = config.refresh_system_proxy()
            except Exception:
                display_url, status = '', 'disabled'
            system_proxy_url = display_url if isinstance(display_url, str) else ''
            system_proxy_status = status if isinstance(status, str) else 'disabled'
        return {
            'dest': self.dest,
            'resolution': self._pref(
                config.get_resolution_pref, 'highest', str),
            'max_workers': self._pref(
                config.get_max_workers_per_video,
                int(config.DEFAULT_MAX_WORKERS_PER_VIDEO), int),
            'concurrency': self._pref(
                config.get_download_concurrency,
                int(config.DEFAULT_DOWNLOAD_CONCURRENCY), int),
            'fast_engine': self._pref(
                config.get_fast_engine, True, bool),
            'fast_connections': self._pref(
                config.get_fast_connections,
                int(config.DEFAULT_FAST_CONNECTIONS), int),
            'filename_template': self._pref(
                config.get_filename_template,
                config.DEFAULT_FILENAME_TEMPLATE, str),
            'theme': self._pref(config.get_theme, 'system', str),
            'ui_mode': self._pref(config.get_ui_mode, 'video', str),
            'subtitle': self._pref(config.get_subtitle_pref, 'none', str),
            'recognition_quality': self._pref(
                config.get_recognition_quality, 'auto', str),
            'filename_mode': self._pref(
                config.get_filename_mode, 'full-title', str),
            'speed_limit_mbps': self._pref(
                config.get_speed_limit_mbps, 0.0, float),
            'auto_retry_count': self._pref(
                config.get_auto_retry_count,
                int(config.DEFAULT_AUTO_RETRY_COUNT), int),
            'minimum_free_gb': self._pref(
                config.get_minimum_free_gb,
                float(config.DEFAULT_MINIMUM_FREE_GB), float),
            'notify_on_complete': self._pref(
                config.get_notify_on_complete, True, bool),
            'proxy_url': self._pref(config.get_proxy_url, '', str),
            'proxy_mode': proxy_mode,
            'system_proxy_status': system_proxy_status,
            'system_proxy_url': system_proxy_url,
            'clash_mode': self._pref(config.get_clash_mode, 'auto', str),
            'clash_controller': self._pref(
                config.get_clash_controller,
                config.DEFAULT_CLASH_CONTROLLER, str),
            'clash_secret': self._pref(config.get_clash_secret, '', str),
            'clash_pipe': self._pref(config.get_clash_pipe, '', str),
            'clash_group': self._pref(config.get_clash_group, '', str),
            'clash_timeout_ms': self._pref(
                config.get_clash_timeout_ms,
                config.DEFAULT_CLASH_TIMEOUT_MS, int),
            'clash_concurrency': self._pref(
                config.get_clash_concurrency,
                config.DEFAULT_CLASH_CONCURRENCY, int),
            'clash_auto_minutes': self._pref(
                config.get_clash_auto_minutes,
                config.DEFAULT_CLASH_AUTO_MINUTES, int),
            'clash_enabled': self._pref(
                config.get_clash_enabled,
                config.DEFAULT_CLASH_ENABLED, bool),
            'clash_deep_check': self._pref(
                config.get_clash_deep_check,
                config.DEFAULT_CLASH_DEEP_CHECK, bool),
        }

    def bootstrap(self) -> dict:
        return {
            'lang': get_lang(),
            'languages': [[code, name] for code, name in LANGUAGES],
            'sites': [{'key': key, 'name': key} for key in _FEATURED_SITE_KEYS],
            'prefs': self.prefs(),
            'downloads': self.downloads(),
        }

    def open_url(self, url) -> dict:
        """Open a supported site's video page in the system browser (preview)."""
        if not isinstance(url, str) or not 1 <= len(url) <= 2048:
            raise ValueError('Unsupported preview URL')
        try:
            opened = open_video_preview(url)
        except ValueError:
            raise
        except Exception as exc:
            raise ValueError('Could not open the preview') from exc
        return {'opened': bool(opened)}

    # ── In-app watch page ───────────────────────────────────────────
    def watch_info(self, url) -> dict:
        if not isinstance(url, str):
            raise ValueError('Unsupported watch URL')
        result = self._watch.watch_info(url)
        cover = result.get('cover') or ''
        if isinstance(cover, str) and cover:
            self._allow_thumbnail(cover)
        for item in result.get('related') or []:
            if isinstance(item, dict):
                thumbnail = item.get('thumbnail') or ''
                if isinstance(thumbnail, str) and thumbnail:
                    self._allow_thumbnail(thumbnail)
        uploader_videos = result.get('uploader_videos')
        if isinstance(uploader_videos, dict):
            for item in uploader_videos.get('items') or []:
                if isinstance(item, dict):
                    thumbnail = item.get('thumbnail') or ''
                    if isinstance(thumbnail, str) and thumbnail:
                        self._allow_thumbnail(thumbnail)
        return result

    def media_get(self, sid, token, range_header=''):
        return self._watch.media_get(sid, token, range_header)

    # ── GitHub release auto-update ──────────────────────────────────
    def _update_service(self):
        if self._update is None:
            from uav_downloader.web import update as update_module
            self._update = update_module.UpdateService()
        return self._update

    def set_exit_callback(self, callback):
        """Register the shell hook used to close the app after an update."""
        self._update_service().set_exit_callback(callback)

    def update_state(self) -> dict:
        return self._update_service().state()

    def update_check(self) -> dict:
        return self._update_service().check()

    def update_install(self) -> dict:
        return self._update_service().install()

    def update_restart(self) -> dict:
        return self._update_service().restart()

    # ── Phone / remote access (LAN + Tailscale PWA) ────────────────
    def _remote_service(self):
        if self._remote is None:
            from uav_downloader.web import remote as remote_module
            self._remote = remote_module.RemoteAccessManager(self)
        return self._remote

    def remote_state(self) -> dict:
        return self._remote_service().state()

    def remote_config(self, patch: dict) -> dict:
        return self._remote_service().configure(patch)

    def remote_start_if_enabled(self) -> dict:
        return self._remote_service().start_if_enabled()

    # ── Watcher (merged scheduled auto-download) ────────────────────
    def _watcher_service(self):
        if self._watcher is None:
            from uav_downloader.web import watcher as watcher_module
            self._watcher = watcher_module.WatcherService()
        return self._watcher

    def watcher_catalog(self) -> dict:
        return self._watcher_service().catalog()

    def watcher_state(self, since=0) -> dict:
        if isinstance(since, bool) or not isinstance(since, int) or since < 0:
            raise ValueError('Invalid watcher log cursor')
        return self._watcher_service().state(since)

    def watcher_config(self, patch: dict) -> dict:
        return self._watcher_service().save_config(patch)

    def watcher_start(self) -> dict:
        return self._watcher_service().start()

    def watcher_stop(self) -> dict:
        return self._watcher_service().stop()

    def watcher_scan_now(self) -> dict:
        return self._watcher_service().scan_now()

    # ── Library ─────────────────────────────────────────────────────
    def library(self) -> dict:
        return library_module.scan_library(
            self.dest, self._manager.get_items(),
            library_module.index_path())

    def library_covers(self) -> dict:
        return library_module.fetch_missing_covers(
            self.dest, self._manager.get_items(),
            library_module.index_path())

    def library_cover(self, name):
        return library_module.cover_file(self.dest, name)

    def open_library_video(self, name) -> dict:
        return {'opened': bool(library_module.open_video(self.dest, name))}

    def _library_watch_payload(self, name) -> dict:
        info = library_module.video_details(
            self.dest, name, self._manager.get_items(),
            library_module.index_path())
        subtitle_entries = [
            {'lang': lang, 'path': path}
            for lang, path in info['subtitles'].items()
        ]
        try:
            media = self._watch.local_watch(info['path'], subtitle_entries)
        except watch_module.MediaNotFound:
            raise KeyError(name) from None
        resolution = str(info.get('resolution') or '')
        height = None
        match = re.match(r'(\d{3,4})', resolution)
        if match:
            height = int(match.group(1))
            if len(media.get('sources') or []) == 1:
                media['sources'][0]['height'] = height
        return {
            'local': True,
            'name': info['name'],
            'title': info['title'] or info['stem'],
            'site': info.get('site') or '',
            'resolution': resolution,
            'size': int(info.get('size') or 0),
            'url': info.get('url') or '',
            'date': '',
            'duration': '',
            'views': '',
            'uploader': '',
            'likes': '',
            'description': '',
            'genres': [],
            'tags': [],
            'related': [],
            'uploader_videos': {},
            'has_local_cover': bool(info.get('has_cover')),
            'sources': media['sources'],
            'subtitles': media['subtitles'],
        }

    def library_watch_info(self, name) -> dict:
        if not isinstance(name, str):
            raise ValueError('Invalid library name')
        return self._library_watch_payload(name)

    def library_watch_for_url(self, url) -> dict:
        if (not isinstance(url, str) or not url or len(url) > 2048
                or _CONTROL_RE.search(url)):
            raise ValueError('Invalid URL')
        name = library_module.find_video_for_url(
            self.dest, url, self._manager.get_items(),
            library_module.index_path())
        if not name:
            raise KeyError(url)
        return self._library_watch_payload(name)

    # ── Watch history ────────────────────────────────────────────────
    def _history_path(self) -> str:
        try:
            directory = os.path.dirname(os.path.abspath(self._csv_path))
        except Exception:
            directory = os.path.expanduser('~')
        return os.path.join(directory, history_module.HISTORY_FILENAME)

    def history(self) -> dict:
        items = history_module.load_history(self._history_path())
        for item in items:
            thumbnail = item.get('thumbnail') or ''
            if thumbnail:
                self._allow_thumbnail(thumbnail)
        return {'items': items}

    def history_add(self, data: dict) -> dict:
        if not isinstance(data, dict):
            raise ValueError('Invalid history entry')
        url = data.get('url')
        if not isinstance(url, str):
            raise ValueError('Invalid history URL')
        url = url.strip()
        if not 1 <= len(url) <= history_module.MAX_URL:
            raise ValueError('Invalid history URL')
        if _CONTROL_RE.search(url) or any(ch.isspace() for ch in url):
            raise ValueError('Invalid history URL')
        try:
            parsed = urlsplit(url)
        except ValueError:
            raise ValueError('Invalid history URL') from None
        if parsed.scheme.lower() not in {'http', 'https'} or not parsed.hostname:
            raise ValueError('Invalid history URL')
        values = {}
        for key, limit in (
                ('title', history_module.MAX_TITLE),
                ('site', history_module.MAX_SITE),
                ('thumbnail', history_module.MAX_THUMBNAIL),
                ('duration', history_module.MAX_DURATION)):
            value = data.get(key, '')
            if value is None:
                value = ''
            if not isinstance(value, str):
                raise ValueError(f'Invalid history {key}')
            if _CONTROL_RE.search(value):
                raise ValueError(f'Invalid history {key}')
            values[key] = value[:limit]
        thumbnail = values['thumbnail'].strip()
        if thumbnail and not thumbnail.startswith(('http://', 'https://')):
            thumbnail = ''
        items = history_module.record_history(
            self._history_path(),
            url=url,
            title=values['title'].strip(),
            site=values['site'].strip(),
            thumbnail=thumbnail,
            duration=values['duration'].strip(),
        )
        if thumbnail:
            self._allow_thumbnail(thumbnail)
        return {'items': items}

    def history_clear(self) -> dict:
        history_module.clear_history(self._history_path())
        return {'items': []}

    # ── Clash controller ─────────────────────────────────────────────
    def _clash_client(self):
        timeout_ms = self._pref(
            config.get_clash_timeout_ms, config.DEFAULT_CLASH_TIMEOUT_MS, int)
        return clash_module.ClashClient(
            mode=self._pref(config.get_clash_mode, 'auto', str),
            controller=self._pref(
                config.get_clash_controller,
                config.DEFAULT_CLASH_CONTROLLER, str),
            secret=self._pref(config.get_clash_secret, '', str),
            pipe=self._pref(config.get_clash_pipe, '', str),
            timeout=max(20.0, min(90.0, timeout_ms / 1000.0 * 2 + 15.0)),
        )

    def _clash_job_snapshot(self):
        with self._clash_lock:
            job = self._clash_job
            if not isinstance(job, dict):
                return None
            results = {}
            for node, cells in job['results'].items():
                results[node] = {
                    site: dict(cell) for site, cell in cells.items()
                }
            return {
                'state': job['state'],
                'started_at': job['started_at'],
                'finished_at': job.get('finished_at'),
                'total': job['total'],
                'done': job['done'],
                'group': job['group'],
                'nodes': list(job['nodes']),
                'sites': [
                    {'key': key, 'url': url} for key, url in job['sites']
                ],
                'results': results,
                'error': job.get('error', ''),
            }

    def _clash_info_context(self) -> tuple:
        enabled = self._pref(
            config.get_clash_enabled, config.DEFAULT_CLASH_ENABLED, bool)
        info = {
            'enabled': enabled,
            'available': False,
            'transport': '',
            'endpoint': '',
            'version': '',
            'groups': [],
            'group': '',
            'group_type': '',
            'group_now': '',
            'nodes': [],
            'sites': [
                {'key': key, 'url': url} for key, url in _SPEEDTEST_TARGETS
            ],
            'error': '',
        }
        proxies = {}
        rules = []
        if not enabled:
            return info, proxies, rules
        try:
            client = self._clash_client()
            version, proxies, rules = clash_module.probe(client)
            proxies = proxies if isinstance(proxies, dict) else {}
            rules = rules if isinstance(rules, list) else []
            groups, selected = clash_module.groups_summary(
                proxies, rules,
                self._pref(config.get_clash_group, '', str))
            nodes = clash_module.group_nodes(
                proxies, selected) if selected else []
            group_data = proxies.get(selected) if isinstance(proxies, dict) else None
            transport = client.transport
            info.update({
                'available': True,
                'transport': transport.kind if transport else '',
                'endpoint': transport.endpoint if transport else '',
                'version': version,
                'groups': groups,
                'group': selected,
                'group_type': str(group_data.get('type') or '')
                if isinstance(group_data, dict) else '',
                'group_now': str(group_data.get('now') or '')
                if isinstance(group_data, dict) else '',
                'nodes': nodes,
            })
        except Exception as exc:
            info['error'] = str(exc) or type(exc).__name__
            proxies, rules = {}, []
        return info, proxies, rules

    def _clash_info(self) -> dict:
        return self._clash_info_context()[0]

    def clash_status(self) -> dict:
        with self._clash_lock:
            job = self._clash_job
            running = isinstance(job, dict) and job.get('state') == 'running'
            cached = self._clash_info_cache if running else None
            if not running:
                self._clash_info_cache = None
        if cached is not None:
            info = cached
        else:
            info = self._clash_info()
        return {'info': info, 'job': self._clash_job_snapshot()}

    def clash_test(self) -> dict:
        with self._clash_lock:
            running = (
                isinstance(self._clash_job, dict) and
                self._clash_job.get('state') == 'running')
            cached = self._clash_info_cache if running else None
        if running:
            info = cached if cached is not None else self._clash_info()
            return {'info': info, 'job': self._clash_job_snapshot()}
        info, proxies, rules = self._clash_info_context()
        if not info['enabled'] or not info['available'] or not info['nodes']:
            return {'info': info, 'job': self._clash_job_snapshot()}
        timeout_ms = self._pref(
            config.get_clash_timeout_ms, config.DEFAULT_CLASH_TIMEOUT_MS, int)
        concurrency = self._pref(
            config.get_clash_concurrency,
            config.DEFAULT_CLASH_CONCURRENCY, int)
        deep_requested = self._pref(
            config.get_clash_deep_check,
            config.DEFAULT_CLASH_DEEP_CHECK, bool)
        client = self._clash_client()
        port = 0
        if deep_requested and info.get('group_type') == 'Selector':
            try:
                port = clash_module.proxy_port(
                    clash_module.controller_config(client))
            except Exception:
                port = 0
        sites = [(s['key'], s['url']) for s in info['sites']]
        site_groups = clash_module.resolve_site_groups(
            proxies, rules, sites, info.get('group') or '')
        job = {
            'state': 'running',
            'started_at': time.time(),
            'finished_at': None,
            'total': len(info['nodes']) * len(sites),
            'done': 0,
            'group': info['group'],
            'nodes': list(info['nodes']),
            'sites': sites,
            'results': {node: {} for node in info['nodes']},
            'error': '',
        }
        with self._clash_lock:
            self._clash_job = job
            self._clash_info_cache = info

        def on_cell(node, site, outcome):
            with self._clash_lock:
                job['results'].setdefault(node, {})[site] = dict(outcome)
                job['done'] = min(job['total'], job['done'] + 1)

        def runner():
            try:
                results = clash_module.run_matrix(
                    client, info['group'], info['nodes'], sites,
                    timeout_ms=timeout_ms, concurrency=concurrency,
                    on_cell=on_cell)
                if port > 0 and info.get('group_type') == 'Selector':
                    reachable = [
                        node for node in info['nodes']
                        if any(results.get(node, {}).get(site_key, {}).get('ok')
                               for site_key, _url in sites)
                    ]
                    planned = 0
                    for node in info['nodes']:
                        row = results.get(node, {})
                        if any(
                                isinstance(row.get(site_key), dict)
                                and row.get(site_key, {}).get('ok')
                                for site_key, _url in sites):
                            planned += sum(
                                1 for site_key, _url in sites
                                if isinstance(row.get(site_key), dict)
                                and row.get(site_key, {}).get('ok'))
                    with self._clash_lock:
                        job['total'] = job['done'] + planned
                    if reachable:
                        clash_module.deep_check_matrix(
                            client, info['group'], info['nodes'], sites,
                            results, port=port, timeout_ms=timeout_ms,
                            on_cell=on_cell,
                            original_now=info.get('group_now') or '',
                            site_groups=site_groups, proxies=proxies)
                with self._clash_lock:
                    job['state'] = 'done'
                    job['done'] = job['total']
                    job['finished_at'] = time.time()
            except Exception as exc:
                with self._clash_lock:
                    job['state'] = 'error'
                    job['error'] = str(exc)[:200]
                    job['finished_at'] = time.time()

        threading.Thread(
            target=runner, daemon=True, name='clash-matrix').start()
        return {'info': info, 'job': self._clash_job_snapshot()}

    def speedtest(self) -> dict:
        """Probe all featured sites in parallel and report latency per site."""

        def _safe_probe(url):
            try:
                result = _probe_site_latency(url)
            except Exception:
                return None
            return result if isinstance(result, dict) else None

        raw_results = []
        with ThreadPoolExecutor(
                max_workers=max(1, len(_SPEEDTEST_TARGETS))) as pool:
            futures = [
                pool.submit(_safe_probe, url)
                for _site, url in _SPEEDTEST_TARGETS
            ]
            for future in futures:
                try:
                    raw_results.append(future.result())
                except Exception:
                    raw_results.append(None)

        results = []
        for (site, _url), raw in zip(_SPEEDTEST_TARGETS, raw_results):
            if not isinstance(raw, dict):
                results.append({
                    'site': site, 'ok': False, 'latency_ms': None,
                    'status': None, 'error': 'unreachable',
                })
                continue
            raw_ok = raw.get('ok')
            ok = raw_ok if isinstance(raw_ok, bool) else bool(raw_ok)
            latency = raw.get('latency_ms')
            if (isinstance(latency, bool) or
                    not isinstance(latency, (int, float))):
                latency = None
            else:
                latency = int(latency)
            status = raw.get('status')
            if isinstance(status, bool) or not isinstance(status, int):
                status = None
            error = raw.get('error')
            error = error if isinstance(error, str) else ''
            results.append({
                'site': site,
                'ok': ok,
                'latency_ms': latency,
                'status': status,
                'error': error,
            })
        return {
            'checked_at': float(time.time()),
            'results': results,
        }

    # ── Browse helpers ───────────────────────────────────────────────
    def _allow_thumbnail(self, url: str):
        if not url:
            return
        with self._thumb_lock:
            if url in self._thumb_allow:
                return
            if len(self._thumb_allow) >= _MAX_THUMB_ALLOW:
                while self._thumb_order:
                    oldest = self._thumb_order.popleft()
                    if oldest in self._thumb_allow:
                        self._thumb_allow.discard(oldest)
                        break
            self._thumb_allow.add(url)
            self._thumb_order.append(url)

    def _is_thumbnail_allowed(self, url: str) -> bool:
        with self._thumb_lock:
            return url in self._thumb_allow

    @staticmethod
    def _validate_site(site) -> str:
        if not isinstance(site, str) or site not in SITES:
            raise ValueError('Unsupported site')
        return site

    @staticmethod
    def _validate_base(base) -> str:
        if not isinstance(base, str) or not base or len(base) > 2048:
            raise ValueError('Invalid base URL')
        if _CONTROL_RE.search(base) or any(ch.isspace() for ch in base):
            raise ValueError('Invalid base URL')
        if '#' in base:
            raise ValueError('Base URL must not contain a fragment')
        try:
            parsed = urlsplit(base)
            port = parsed.port
        except ValueError:
            raise ValueError('Invalid base URL') from None
        if parsed.scheme.lower() != 'https':
            raise ValueError('Base URL must use HTTPS')
        hostname = (parsed.hostname or '').lower()
        if not hostname or hostname not in _ALLOWED_BASE_HOSTS:
            raise ValueError('Base URL host is not allowed')
        if (parsed.username is not None or parsed.password is not None or
                '@' in parsed.netloc or port is not None or
                parsed.netloc.lower() != hostname):
            raise ValueError('Base URL must not contain credentials or a port')
        if parsed.fragment:
            raise ValueError('Base URL must not contain a fragment')
        for segment in parsed.path.split('/'):
            decoded = segment
            for _ in range(5):
                next_decoded = unquote(decoded)
                if next_decoded == decoded:
                    break
                decoded = next_decoded
            if (segment == '..' or decoded == '..' or '/' in decoded or
                    '\\' in segment or '\\' in decoded):
                raise ValueError('Base URL path is not allowed')
        return base

    def categories(self, site: str) -> dict:
        site = self._validate_site(site)
        browser = SITES[site]['browser']
        failed = False
        cats = []
        try:
            if site == 'MissAV':
                cats = browser.fetch_categories(lang=T('missav_lang'))
            elif site == 'SupJav':
                cats = browser.fetch_categories(lang=T('supjav_lang'))
            else:
                cats = browser.fetch_categories()
        except Exception:
            failed = True
            cats = []
        if not cats and hasattr(browser, 'HOMEPAGE_SECTIONS'):
            try:
                cats = [{
                    'name': site_i18n.loc(site_i18n.CATEGORY_I18N, url, name),
                    'url': url,
                    'count': 0,
                } for name, url in browser.HOMEPAGE_SECTIONS]
            except Exception:
                cats = []
        clean = []
        try:
            for cat in cats or []:
                if len(clean) >= _MAX_VIDEO_ITEMS:
                    break
                if not isinstance(cat, dict):
                    continue
                name = str(cat.get('name') or '')[:1024]
                url = str(cat.get('url') or '')[:2048]
                try:
                    count = max(0, int(cat.get('count') or 0))
                except (TypeError, ValueError):
                    count = 0
                clean.append({'name': name, 'url': url, 'count': count})
        except Exception:
            clean = []
        error = '' if clean and not failed else T('category_load_failed')
        return {'site': site, 'categories': clean, 'error': error}

    def search(self, site: str, query: str) -> dict:
        site = self._validate_site(site)
        if not isinstance(query, str):
            raise ValueError('Search query must be text')
        if _CONTROL_RE.search(query):
            raise ValueError('Search query contains control characters')
        query = query.strip()
        if not 1 <= len(query) <= 200:
            raise ValueError('Search query must be 1–200 characters')
        if site == 'JableTV':
            base = f'https://jable.tv/search/?q={quote(query, safe="")}'
        elif site == 'SupJav':
            base = SupJavBrowser.search_url(query, lang=T('supjav_lang'))
        elif site == 'Hanime1':
            base = Hanime1Browser.search_url(query)
        elif site == 'Huangguo':
            base = HuangguoBrowser.search_url(query)
        else:
            lang = T('missav_lang')
            eq = quote(query, safe='')
            if lang:
                base = f'https://missav.ai/{lang}/search/{eq}'
            else:
                base = f'https://missav.ai/search/{eq}'
        result = self.page(site, base, 1)
        return {**result, 'base': base}

    def filters(self, site: str) -> dict:
        site = self._validate_site(site)
        try:
            return web_browse.filter_catalog(site)
        except Exception as exc:
            return {
                'site': site, 'explore': False, 'facets': [], 'links': [],
                'error': str(exc)[:200],
            }

    def browse(self, site: str, data: dict) -> dict:
        site = self._validate_site(site)
        if not isinstance(data, dict):
            raise ValueError('Browse filters must be an object')
        base = web_browse.build_filtered_url(
            site,
            query=data.get('query', ''),
            genre=data.get('genre', ''),
            sort=data.get('sort', ''),
            date=data.get('date', ''),
            duration=data.get('duration', ''),
            tags=data.get('tags', []),
            filters=data.get('filters', ''),
            sort_by=data.get('sort_by', ''),
            hot_time=data.get('hot_time', ''),
        )
        result = self.page(site, base, 1)
        return {**result, 'base': base}

    def explore(self, site: str) -> dict:
        site = self._validate_site(site)
        try:
            data = web_browse.fetch_explore(site)
        except MirrorsBlockedError:
            return {'site': site, 'sections': [], 'blocked': True, 'error': ''}
        except Exception as exc:
            return {
                'site': site, 'sections': [], 'blocked': False,
                'error': str(exc)[:200],
            }
        sections = []
        try:
            for section in data.get('sections', []) or []:
                if not isinstance(section, dict):
                    continue
                videos = []
                for video in section.get('videos', []) or []:
                    if len(videos) >= _MAX_VIDEO_ITEMS:
                        break
                    if not isinstance(video, dict):
                        continue
                    raw_url = video.get('url')
                    if not isinstance(raw_url, str):
                        continue
                    raw_url = raw_url.strip()
                    if not raw_url:
                        continue
                    title = video.get('title')
                    thumbnail = video.get('thumbnail')
                    duration = video.get('duration')
                    title = '' if title is None else str(title)
                    thumbnail = '' if thumbnail is None else str(thumbnail)
                    duration = '' if duration is None else str(duration)
                    clean = {
                        'url': raw_url[:2048],
                        'title': title[:1024],
                        'thumbnail': thumbnail[:2048],
                        'duration': duration[:64],
                    }
                    if clean['thumbnail']:
                        self._allow_thumbnail(clean['thumbnail'])
                    videos.append(clean)
                if not videos:
                    continue
                sections.append({
                    'title': str(section.get('title') or '')[:200],
                    'url': str(section.get('url') or '')[:2048],
                    'videos': videos,
                })
        except Exception as exc:
            return {
                'site': site, 'sections': [], 'blocked': False,
                'error': str(exc)[:200],
            }
        return {'site': site, 'sections': sections, 'blocked': False, 'error': ''}

    def page(self, site: str, base: str, page: int) -> dict:
        site = self._validate_site(site)
        base = self._validate_base(base)
        if (isinstance(page, bool) or not isinstance(page, int) or
                not 1 <= page <= 10000):
            raise ValueError('Page must be an integer between 1 and 10000')
        browser = SITES[site]['browser']
        if site == 'JableTV':
            if '?' in base:
                url = f'{base}&from={page}'
            else:
                url = f'{base.rstrip("/")}/?from={page}'
        else:
            url = browser.page_url(base, page)

        blocked = False
        error = ''
        source_videos = []
        try:
            data = fetch_page_data(browser, url, cancel_check=lambda: False)
            if not isinstance(data, dict):
                raise ValueError('Invalid page response')
            source_videos = data.get('videos', [])
            if source_videos is None:
                source_videos = []
            error = str(data.get('error', '') or '')[:200]
        except MirrorsBlockedError:
            blocked = True
            source_videos = []
            error = ''
        except Exception as exc:
            source_videos = []
            error = str(exc)[:200]

        if blocked:
            return {
                'site': site, 'base': base, 'page': page, 'videos': [],
                'has_next': False, 'blocked': True, 'error': '',
            }
        if error:
            return {
                'site': site, 'base': base, 'page': page, 'videos': [],
                'has_next': False, 'blocked': False, 'error': error[:200],
            }

        videos = []
        try:
            for video in source_videos:
                if len(videos) >= _MAX_VIDEO_ITEMS:
                    break
                if not isinstance(video, dict):
                    continue
                raw_url = video.get('url')
                if not isinstance(raw_url, str):
                    continue
                raw_url = raw_url.strip()
                if not raw_url:
                    continue
                title = video.get('title')
                thumbnail = video.get('thumbnail')
                duration = video.get('duration')
                title = '' if title is None else str(title)
                thumbnail = '' if thumbnail is None else str(thumbnail)
                duration = '' if duration is None else str(duration)
                clean = {
                    'url': raw_url[:2048],
                    'title': title[:1024],
                    'thumbnail': thumbnail[:2048],
                    'duration': duration[:64],
                }
                if clean['thumbnail']:
                    self._allow_thumbnail(clean['thumbnail'])
                videos.append(clean)
        except Exception as exc:
            videos = []
            error = str(exc)[:200]
        has_next = (
            bool(videos) and bool(getattr(source_videos, 'has_next', True))
            and not blocked and not error)
        return {
            'site': site, 'base': base, 'page': page, 'videos': videos,
            'has_next': has_next, 'blocked': False, 'error': error[:200],
        }

    def thumbnail(self, url: str, site: str = '') -> bytes | None:
        if not isinstance(url, str) or not url or len(url) > 2048:
            raise ValueError('Invalid thumbnail URL')
        if _CONTROL_RE.search(url) or any(ch.isspace() for ch in url):
            raise ValueError('Invalid thumbnail URL')
        try:
            parsed = urlsplit(url)
        except ValueError:
            raise ValueError('Invalid thumbnail URL') from None
        if parsed.scheme.lower() not in {'http', 'https'}:
            raise ValueError('Thumbnail URL must use HTTP or HTTPS')
        if not parsed.hostname:
            raise ValueError('Invalid thumbnail URL')
        if parsed.username is not None or parsed.password is not None or '@' in parsed.netloc:
            raise ValueError('Thumbnail URL must not contain credentials')
        if not isinstance(site, str) or len(site) > 80 or _CONTROL_RE.search(site):
            raise ValueError('Invalid site')
        if not self._is_thumbnail_allowed(url):
            raise ValueError('Thumbnail URL is not allowlisted')
        try:
            image = browse_module._fetch_thumbnail(url, site, cache=False)
        except Exception:
            return None
        if image is None:
            return None
        try:
            buffer = io.BytesIO()
            image.convert('RGB').save(buffer, 'JPEG', quality=82)
            return buffer.getvalue()
        except Exception:
            return None

    # ── Download queue ───────────────────────────────────────────────
    def downloads(self) -> dict:
        all_items = list(self._manager.get_items())
        visible = _visible_window(all_items, 200)
        items = []
        for item in visible:
            url = str(getattr(item, 'url', '') or '')
            state = str(getattr(item, 'state', '') or '')
            if state in ACTIVE_STATES:
                category = 'active'
            elif state in QUEUED_STATES:
                category = 'queued'
            elif state in FAILED_STATES:
                category = 'failed'
            elif state in DONE_STATES:
                category = 'done'
            elif state in PAUSED_STATES:
                category = 'paused'
            else:
                category = 'other'
            thumbnail = str(getattr(item, 'thumbnail', '') or '')
            if thumbnail:
                self._allow_thumbnail(thumbnail)
            try:
                progress = float(getattr(item, 'progress', 0) or 0)
            except (TypeError, ValueError):
                progress = 0.0
            items.append({
                'url': url,
                'name': str(getattr(item, 'name', '') or ''),
                'state': state,
                'state_label': state_label(state),
                'category': category,
                'progress': progress,
                'speed': str(getattr(item, 'speed', '') or ''),
                'eta': str(getattr(item, 'eta', '') or ''),
                'error': str(getattr(item, 'error', '') or ''),
                'error_text': _error_text(item),
                'dest': str(getattr(item, 'dest', '') or ''),
                'resolution': str(getattr(item, 'resolution', '') or ''),
                'site': str(getattr(item, 'site', '') or ''),
                'site_name': site_name(url),
                'filename_template': str(getattr(item, 'filename_template', '') or ''),
                'thumbnail': thumbnail,
                'local': bool(getattr(item, 'local', False)),
                'active': state in ACTIVE_STATES or state in QUEUED_STATES,
                'completed': state in DONE_STATES,
                'primary_action': _download_row_action(item),
            })
        return {
            'items': items,
            'total': len(all_items),
            'dest': self.dest,
            'counts': {
                'active': _manager_count(self._manager, 'active_count'),
                'pending': _manager_count(self._manager, 'pending_count'),
            },
            'save_error': self._save_error,
        }

    def add(self, urls: list[str], resolution: str = '',
            filename_template: str = '', start: bool = True) -> dict:
        if not isinstance(urls, list) or not 1 <= len(urls) <= 100:
            raise ValueError('Provide between 1 and 100 URLs')
        clean_urls = []
        for raw in urls:
            if not isinstance(raw, str):
                raise ValueError('Every URL must be text')
            if _CONTROL_RE.search(raw):
                raise ValueError('URL contains control characters')
            url = raw.strip()
            if not url or len(url) > 2048:
                raise ValueError('Invalid URL length')
            clean_urls.append(url)
        if not isinstance(resolution, str):
            raise ValueError('Resolution must be text')
        resolution = resolution.strip().lower()
        if resolution and resolution not in config.VALID_RESOLUTION_PREFS:
            raise ValueError('Unsupported resolution')
        if not isinstance(filename_template, str):
            raise ValueError('Filename template must be text')
        if filename_template:
            try:
                filename_template = config.normalize_filename_template(
                    filename_template)
            except (ValueError, TypeError) as exc:
                raise ValueError(str(exc)) from exc
        if not isinstance(start, bool):
            raise ValueError('start must be a boolean')

        requested = added = duplicates = unsupported = started = 0
        contains = getattr(self._manager, 'contains', None)
        for url in clean_urls:
            requested += 1
            if not M3U8Sites.VaildateUrl(url):
                unsupported += 1
                continue
            existed = bool(contains(url)) if callable(contains) else False
            self._manager.add_item(
                url, state='等待中', dest=self.dest,
                resolution=resolution,
                filename_template=filename_template)
            if existed:
                duplicates += 1
            else:
                added += 1
            if start:
                try:
                    accepted = self._manager.enqueue(
                        url, self.dest, not_before=0)
                except TypeError:
                    accepted = self._manager.enqueue(url, self.dest)
                if accepted is not False:
                    started += 1
        self._save()
        key = 'queue_started_summary' if started else 'queue_summary'
        message = T(
            key, added=added, started=started, duplicates=duplicates,
            unsupported=unsupported)
        return {
            'summary': {
                'requested': requested, 'added': added,
                'duplicates': duplicates, 'unsupported': unsupported,
                'started': started,
            },
            'message': message,
            'downloads': self.downloads(),
        }

    def action(self, url: str, action: str) -> dict:
        if not isinstance(url, str) or len(url) > 2048 or _CONTROL_RE.search(url):
            raise ValueError('Invalid URL')
        if action not in {'pause', 'resume', 'retry', 'remove'}:
            raise ValueError('Unsupported action')
        item = next(
            (i for i in self._manager.get_items()
             if getattr(i, 'url', None) == url), None)
        if item is None:
            raise KeyError(url)
        if action == 'pause':
            self._manager.pause(url)
        elif action == 'resume':
            self._manager.resume(url, item.dest or self.dest)
        elif action == 'retry':
            if getattr(item, 'local', False):
                raise ValueError('Local subtitle jobs are not supported in this UI')
            dest = item.dest or self.dest
            restart = getattr(self._manager, 'restart', None)
            restarted = False
            if callable(restart):
                restarted = bool(restart(url, dest))
            if not restarted:
                item.progress = 0
                item.speed = ''
                item.error = ''
                item.auto_requeues = 0
                item.retry_count = 0
                self._manager.enqueue(url, dest)
        else:  # remove
            self._manager.remove_item(url)
        self._save()
        return {'downloads': self.downloads(), 'message': ''}

    def clear_finished(self) -> dict:
        for item in list(self._manager.get_items()):
            if getattr(item, 'state', '') in TERMINAL_STATES:
                self._manager.remove_item(getattr(item, 'url', ''))
        self._save()
        return {'downloads': self.downloads()}

    def start_all(self) -> dict:
        dest = self.dest
        try:
            due = next_schedule_epoch(config.get_download_schedule())
        except Exception:
            due = 0
        count = 0
        for item in list(self._manager.get_items()):
            if getattr(item, 'local', False):
                continue
            if item.state in (
                    '已下載', '未偵測到日語語音', '下載中', '準備中'):
                continue
            item_dest = item.dest or dest
            try:
                accepted = self._manager.enqueue(
                    item.url, item_dest, not_before=due)
            except TypeError:
                accepted = self._manager.enqueue(item.url, item_dest)
            if accepted:
                count += 1
        self._save()
        return {'downloads': self.downloads(), 'started': count}

    def retry_all(self) -> dict:
        """Requeue every item that is not running and still needs work.

        Unlike ``start_all`` this also retries finished downloads that carry
        an error note (for example a failed subtitle stage), while skipping
        cleanly completed rows and anything already queued or running.
        """
        dest = self.dest
        count = 0
        for item in list(self._manager.get_items()):
            if getattr(item, 'local', False):
                continue
            url = getattr(item, 'url', '') or ''
            if not isinstance(url, str) or not url:
                continue
            state = getattr(item, 'state', '') or ''
            if state in ACTIVE_STATES or state in QUEUED_STATES:
                continue
            if state in ('下載中', '準備中'):
                continue
            if state in DONE_STATES and not getattr(item, 'error', ''):
                continue
            item_dest = getattr(item, 'dest', '') or dest
            restart = getattr(self._manager, 'restart', None)
            restarted = False
            if callable(restart):
                try:
                    restarted = bool(restart(url, item_dest))
                except Exception:
                    restarted = False
            if not restarted:
                try:
                    item.progress = 0
                    item.speed = ''
                    item.error = ''
                    item.auto_requeues = 0
                    item.retry_count = 0
                except Exception:
                    pass
                try:
                    accepted = self._manager.enqueue(url, item_dest)
                except Exception:
                    accepted = False
                if not accepted:
                    continue
            count += 1
        self._save()
        return {'downloads': self.downloads(), 'retried': count}

    def pause_all(self) -> dict:
        count = self._manager.pause_all()
        self._save()
        return {'downloads': self.downloads(), 'count': int(count or 0)}

    def cancel_all(self) -> dict:
        self._manager.cancel_all()
        self._save()
        return {'downloads': self.downloads()}

    def clear_all(self) -> dict:
        self._manager.clear_all()
        self._save()
        return {'downloads': self.downloads()}

    def export_queue(self) -> dict:
        items = list(self._manager.get_items())
        fd, tmp_path = tempfile.mkstemp(suffix='.csv')
        try:
            os.close(fd)
            export_items(items, tmp_path)
            with open(tmp_path, 'r', encoding='utf-8-sig') as handle:
                text = handle.read()
        finally:
            try:
                os.unlink(tmp_path)
            except OSError:
                pass
        return {'filename': 'uav-downloads.csv', 'content': text}

    def _import_url_list(self, urls) -> dict:
        dest = self.dest
        resolution = config.get_resolution_pref()
        filename_template = config.get_filename_template()
        requested = added = duplicates = unsupported = 0
        for url in urls:
            requested += 1
            if not M3U8Sites.VaildateUrl(url):
                unsupported += 1
                continue
            if self._manager.contains(url):
                duplicates += 1
                continue
            self._manager.add_item(
                url, state='等待中', dest=dest, resolution=resolution,
                filename_template=filename_template, site=site_name(url))
            added += 1
        self._save()
        message = T(
            'import_complete', added=added, duplicates=duplicates,
            unsupported=unsupported)
        return {
            'summary': {
                'requested': requested, 'added': added,
                'duplicates': duplicates, 'unsupported': unsupported,
            },
            'message': message,
            'downloads': self.downloads(),
        }

    def import_urls_text(self, text) -> dict:
        if not isinstance(text, str) or len(text) > 16 * 1024 * 1024:
            raise ValueError('Invalid URL text')
        return self._import_url_list(extract_urls(text))

    def import_urls_file(self, path) -> dict:
        if not isinstance(path, str) or not 1 <= len(path) <= 4096:
            raise ValueError('Invalid path')
        if _CONTROL_RE.search(path):
            raise ValueError('Invalid path')
        if not os.path.isfile(path):
            raise ValueError('URL file does not exist')
        try:
            urls = load_url_file(path)
        except (OSError, UnicodeError, ValueError, csv.Error,
                json.JSONDecodeError) as exc:
            raise ValueError('Could not read the URL file') from exc
        return self._import_url_list(urls)

    def enqueue_local_subtitles(self, paths) -> dict:
        if not isinstance(paths, list) or not 1 <= len(paths) <= 100:
            raise ValueError('Provide between 1 and 100 files')
        for path in paths:
            if not isinstance(path, str) or not 1 <= len(path) <= 4096:
                raise ValueError('Invalid file path')
            if _CONTROL_RE.search(path):
                raise ValueError('Invalid file path')
        from uav_downloader.subtitles.engine import normalize_subtitle_mode
        mode = normalize_subtitle_mode(config.get_subtitle_pref())
        if mode == 'none':
            return {
                'added': 0,
                'message': T('subtitle_local_need_mode'),
                'downloads': self.downloads(),
            }
        count = sum(
            1 for path in paths
            if self._manager.enqueue_local_subtitles(path, mode))
        return {
            'added': count,
            'message': T('subtitle_local_added', n=count),
            'downloads': self.downloads(),
        }

    # ── Cloudflare overrides ────────────────────────────────────────
    @staticmethod
    def _validate_cf_host(host) -> str:
        if not isinstance(host, str) or _CONTROL_RE.search(host):
            raise ValueError('Invalid host')
        raw = host.strip()
        if not 1 <= len(raw) <= 253:
            raise ValueError('Invalid host')
        normalized = raw.lower().rstrip('.')
        if ':' in normalized:
            normalized = normalized.split(':', 1)[0].rstrip('.')
        if not normalized:
            raise ValueError('Invalid host')
        return normalized

    @staticmethod
    def _cf_host_list():
        try:
            hosts = config.cf_override_hosts()
            return sorted(str(host) for host in hosts
                          if isinstance(host, str))
        except Exception:
            return []

    def cf_hosts(self) -> dict:
        return {'hosts': self._cf_host_list()}

    def cf_get(self, host) -> dict:
        normalized = self._validate_cf_host(host)
        entry = config.get_cf_override(normalized) or {}
        if not isinstance(entry, dict):
            entry = {}
        raw_cookie = entry.get('cookie', '')
        raw_ua = entry.get('ua', '')
        return {
            'host': normalized,
            'cookie': '' if raw_cookie is None else str(raw_cookie),
            'ua': '' if raw_ua is None else str(raw_ua),
            'hosts': self._cf_host_list(),
        }

    def cf_save(self, host, cookie, ua) -> dict:
        normalized = self._validate_cf_host(host)
        if (not isinstance(cookie, str) or len(cookie) > 4096 or
                _CONTROL_RE.search(cookie)):
            raise ValueError('Invalid cookie')
        if (not isinstance(ua, str) or len(ua) > 1024 or
                _CONTROL_RE.search(ua)):
            raise ValueError('Invalid user agent')
        try:
            config.set_cf_override(normalized, cookie, ua)
        except ValueError:
            raise
        except Exception as exc:
            raise ValueError(str(exc)) from exc
        return {'hosts': self._cf_host_list()}

    def cf_clear(self, host) -> dict:
        normalized = self._validate_cf_host(host)
        try:
            config.clear_cf_override(normalized)
        except ValueError:
            raise
        except Exception as exc:
            raise ValueError(str(exc)) from exc
        return {'hosts': self._cf_host_list()}

    def set_prefs(self, patch: dict) -> dict:
        if not isinstance(patch, dict):
            raise ValueError('Preferences must be an object')
        keys = set(patch)
        if not keys:
            raise ValueError('At least one preference is required')
        if not keys <= _PREF_KEYS:
            raise ValueError('Unknown preference key')

        validated = {}
        if 'dest' in patch:
            value = patch['dest']
            if not isinstance(value, str) or _CONTROL_RE.search(value):
                raise ValueError('Invalid download directory')
            value = value.strip()
            if not 1 <= len(value) <= 2048:
                raise ValueError('Invalid download directory')
            validated['dest'] = value
        if 'resolution' in patch:
            value = patch['resolution']
            if not isinstance(value, str) or value not in config.VALID_RESOLUTION_PREFS:
                raise ValueError('Unsupported resolution')
            validated['resolution'] = value
        if 'max_workers' in patch:
            value = patch['max_workers']
            if isinstance(value, bool) or not isinstance(value, int):
                raise ValueError('max_workers must be an integer')
            if not (config.MIN_WORKERS_PER_VIDEO <= value <=
                    config.MAX_WORKERS_PER_VIDEO):
                raise ValueError('max_workers is out of range')
            if config.normalize_max_workers_per_video(value) != value:
                raise ValueError('max_workers is out of range')
            validated['max_workers'] = value
        if 'concurrency' in patch:
            value = patch['concurrency']
            if isinstance(value, bool) or not isinstance(value, int):
                raise ValueError('concurrency must be an integer')
            if not (config.MIN_DOWNLOAD_CONCURRENCY <= value <=
                    config.MAX_DOWNLOAD_CONCURRENCY):
                raise ValueError('concurrency is out of range')
            if config._normalize_download_concurrency(value) != value:
                raise ValueError('concurrency is out of range')
            validated['concurrency'] = value
        if 'fast_engine' in patch:
            value = patch['fast_engine']
            if not isinstance(value, bool):
                raise ValueError('fast_engine must be a boolean')
            validated['fast_engine'] = value
        if 'fast_connections' in patch:
            value = patch['fast_connections']
            if isinstance(value, bool) or not isinstance(value, int):
                raise ValueError('fast_connections must be an integer')
            if not (config.MIN_FAST_CONNECTIONS <= value <=
                    config.MAX_FAST_CONNECTIONS):
                raise ValueError('fast_connections is out of range')
            if config.normalize_fast_connections(value) != value:
                raise ValueError('fast_connections is out of range')
            validated['fast_connections'] = value
        if 'lang' in patch:
            value = patch['lang']
            if not isinstance(value, str) or value not in _LANGUAGE_CODES:
                raise ValueError('Unsupported language')
            validated['lang'] = value
        if 'theme' in patch:
            value = patch['theme']
            if not isinstance(value, str) or value not in _VALID_THEMES:
                raise ValueError('Invalid theme')
            validated['theme'] = value
        if 'ui_mode' in patch:
            value = patch['ui_mode']
            if (not isinstance(value, str) or
                    value not in config.VALID_UI_MODES):
                raise ValueError('Invalid UI mode')
            validated['ui_mode'] = value
        if 'subtitle' in patch:
            value = patch['subtitle']
            if not isinstance(value, str) or value not in config.VALID_SUBTITLE_PREFS:
                raise ValueError('Unsupported subtitle preference')
            validated['subtitle'] = value
        if 'recognition_quality' in patch:
            value = patch['recognition_quality']
            if (not isinstance(value, str) or
                    value not in config.VALID_RECOGNITION_QUALITIES):
                raise ValueError('Unsupported recognition quality')
            validated['recognition_quality'] = value
        if 'filename_mode' in patch:
            value = patch['filename_mode']
            if not isinstance(value, str):
                raise ValueError('Invalid filename mode')
            candidate = value.strip().lower().replace('_', '-')
            if candidate not in {'full-title', 'code-only'}:
                raise ValueError('Invalid filename mode')
            validated['filename_mode'] = value
        if 'filename_template' in patch:
            value = patch['filename_template']
            if not isinstance(value, str):
                raise ValueError('Invalid filename template')
            raw = value.strip()
            if len(raw) > 160:
                raise ValueError('Invalid filename template')
            if raw:
                try:
                    normalized = config.normalize_filename_template(raw)
                except (ValueError, TypeError) as exc:
                    raise ValueError('Invalid filename template') from exc
                if normalized != raw:
                    raise ValueError('Invalid filename template')
            validated['filename_template'] = raw
        if 'speed_limit_mbps' in patch:
            value = patch['speed_limit_mbps']
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise ValueError('speed_limit_mbps must be a number')
            if not math.isfinite(value):
                raise ValueError('speed_limit_mbps must be finite')
            number = float(value)
            if not 0 <= number <= config.MAX_SPEED_LIMIT_MBPS:
                raise ValueError('speed_limit_mbps is out of range')
            validated['speed_limit_mbps'] = number
        if 'auto_retry_count' in patch:
            value = patch['auto_retry_count']
            if isinstance(value, bool) or not isinstance(value, int):
                raise ValueError('auto_retry_count must be an integer')
            if not 0 <= value <= config.MAX_AUTO_RETRY_COUNT:
                raise ValueError('auto_retry_count is out of range')
            validated['auto_retry_count'] = value
        if 'minimum_free_gb' in patch:
            value = patch['minimum_free_gb']
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise ValueError('minimum_free_gb must be a number')
            if not math.isfinite(value):
                raise ValueError('minimum_free_gb must be finite')
            number = float(value)
            if not 0 <= number <= config.MAX_MINIMUM_FREE_GB:
                raise ValueError('minimum_free_gb is out of range')
            validated['minimum_free_gb'] = number
        if 'notify_on_complete' in patch:
            value = patch['notify_on_complete']
            if not isinstance(value, bool):
                raise ValueError('notify_on_complete must be a boolean')
            validated['notify_on_complete'] = value
        if 'proxy_url' in patch:
            value = patch['proxy_url']
            if not isinstance(value, str) or len(value) > 512:
                raise ValueError('Invalid proxy URL')
            if _CONTROL_RE.search(value):
                raise ValueError('Invalid proxy URL')
            raw = value.strip()
            if not raw:
                validated['proxy_url'] = ''
            else:
                if any(ch.isspace() for ch in raw):
                    raise ValueError(
                        'Proxy URL cannot contain whitespace')
                try:
                    config.normalize_proxy_url(raw)
                except (ValueError, TypeError) as exc:
                    raise ValueError(str(exc)) from exc
                validated['proxy_url'] = raw
        if 'proxy_mode' in patch:
            value = patch['proxy_mode']
            if not isinstance(value, str) or value not in config.VALID_PROXY_MODES:
                raise ValueError('Proxy mode must be manual, system, or direct')
            validated['proxy_mode'] = value
        if 'clash_mode' in patch:
            value = patch['clash_mode']
            if (not isinstance(value, str) or
                    value not in config.VALID_CLASH_MODES):
                raise ValueError('Clash mode must be auto, http, or pipe')
            validated['clash_mode'] = value
        for key, limit in (
                ('clash_controller', config.MAX_CLASH_TEXT_LENGTH),
                ('clash_secret', config.MAX_CLASH_TEXT_LENGTH),
                ('clash_pipe', config.MAX_CLASH_TEXT_LENGTH),
                ('clash_group', config.MAX_CLASH_TEXT_LENGTH)):
            if key in patch:
                value = patch[key]
                if not isinstance(value, str) or len(value) > limit:
                    raise ValueError(f'Invalid {key}')
                if _CONTROL_RE.search(value):
                    raise ValueError(f'Invalid {key}')
                validated[key] = value.strip()
        if 'clash_timeout_ms' in patch:
            value = patch['clash_timeout_ms']
            if isinstance(value, bool) or not isinstance(value, int):
                raise ValueError('clash_timeout_ms must be an integer')
            if not (config.MIN_CLASH_TIMEOUT_MS <= value <=
                    config.MAX_CLASH_TIMEOUT_MS):
                raise ValueError('clash_timeout_ms is out of range')
            validated['clash_timeout_ms'] = value
        if 'clash_concurrency' in patch:
            value = patch['clash_concurrency']
            if isinstance(value, bool) or not isinstance(value, int):
                raise ValueError('clash_concurrency must be an integer')
            if not (config.MIN_CLASH_CONCURRENCY <= value <=
                    config.MAX_CLASH_CONCURRENCY):
                raise ValueError('clash_concurrency is out of range')
            validated['clash_concurrency'] = value
        if 'clash_auto_minutes' in patch:
            value = patch['clash_auto_minutes']
            if isinstance(value, bool) or not isinstance(value, int):
                raise ValueError('clash_auto_minutes must be an integer')
            if not 0 <= value <= config.MAX_CLASH_AUTO_MINUTES:
                raise ValueError('clash_auto_minutes is out of range')
            validated['clash_auto_minutes'] = value
        if 'clash_enabled' in patch:
            value = patch['clash_enabled']
            if not isinstance(value, bool):
                raise ValueError('clash_enabled must be a boolean')
            validated['clash_enabled'] = value
        if 'clash_deep_check' in patch:
            value = patch['clash_deep_check']
            if not isinstance(value, bool):
                raise ValueError('clash_deep_check must be a boolean')
            validated['clash_deep_check'] = value

        def _apply(callback):
            try:
                callback()
            except Exception as exc:
                if isinstance(exc, ValueError):
                    raise
                raise ValueError(str(exc)) from exc

        if 'dest' in validated:
            value = validated['dest']
            _apply(lambda: config.set_download_directory(value))
            self.dest = value
        if 'resolution' in validated:
            value = validated['resolution']
            _apply(lambda: config.set_resolution_pref(value))
            try:
                from uav_downloader.sites.base import set_resolution_pref
                set_resolution_pref(value)
            except Exception as exc:
                raise ValueError(str(exc)) from exc
        if 'max_workers' in validated:
            value = validated['max_workers']
            _apply(lambda: config.set_max_workers_per_video(value))
        if 'concurrency' in validated:
            value = validated['concurrency']
            _apply(lambda: config.set_download_concurrency(value))
            try:
                self._manager.max_concurrent = value
            except Exception as exc:
                raise ValueError(str(exc)) from exc
        if 'fast_engine' in validated:
            value = validated['fast_engine']
            _apply(lambda: config.set_fast_engine(value))
        if 'fast_connections' in validated:
            value = validated['fast_connections']
            _apply(lambda: config.set_fast_connections(value))
        if 'lang' in validated:
            value = validated['lang']
            set_lang(value)
            _apply(lambda: config.set_ui_lang(value))
        if 'theme' in validated:
            value = validated['theme']
            _apply(lambda: config.set_theme(value))
        if 'ui_mode' in validated:
            value = validated['ui_mode']
            _apply(lambda: config.set_ui_mode(value))
        if 'subtitle' in validated:
            value = validated['subtitle']
            _apply(lambda: config.set_subtitle_pref(value))
        if 'recognition_quality' in validated:
            value = validated['recognition_quality']
            _apply(lambda: config.set_recognition_quality(value))
        if 'filename_mode' in validated:
            value = validated['filename_mode']
            _apply(lambda: config.set_filename_mode(value))
        if 'filename_template' in validated:
            value = validated['filename_template']
            _apply(lambda: config.set_filename_template(value))
        if 'speed_limit_mbps' in validated:
            value = validated['speed_limit_mbps']
            _apply(lambda: config.set_speed_limit_mbps(value))
            try:
                from uav_downloader.sites.base import speed_limiter
                speed_limiter.set_limit(value)
            except Exception as exc:
                raise ValueError(str(exc)) from exc
        if 'auto_retry_count' in validated:
            value = validated['auto_retry_count']
            _apply(lambda: config.set_auto_retry_count(value))
        if 'minimum_free_gb' in validated:
            value = validated['minimum_free_gb']
            _apply(lambda: config.set_minimum_free_gb(value))
        if 'notify_on_complete' in validated:
            value = validated['notify_on_complete']
            _apply(lambda: config.set_notify_on_complete(value))
        if 'proxy_url' in validated:
            value = validated['proxy_url']
            _apply(lambda: config.set_proxy_url(value))
        if 'proxy_mode' in validated:
            value = validated['proxy_mode']
            _apply(lambda: config.set_proxy_mode(value))
        for key, setter in (
                ('clash_mode', config.set_clash_mode),
                ('clash_controller', config.set_clash_controller),
                ('clash_secret', config.set_clash_secret),
                ('clash_pipe', config.set_clash_pipe),
                ('clash_group', config.set_clash_group),
                ('clash_timeout_ms', config.set_clash_timeout_ms),
                ('clash_concurrency', config.set_clash_concurrency),
                ('clash_auto_minutes', config.set_clash_auto_minutes),
                ('clash_enabled', config.set_clash_enabled),
                ('clash_deep_check', config.set_clash_deep_check)):
            if key in validated:
                value = validated[key]
                _apply(lambda setter=setter, value=value: setter(value))

        return {
            'prefs': self.prefs(),
            'lang': get_lang(),
            'downloads': self.downloads(),
        }


__all__ = ['DesktopService']
