"""Offline contract/security tests for the HTML desktop backend and server."""
from __future__ import annotations

import csv
import io
import json
import threading
import time
from http.client import HTTPConnection
from types import SimpleNamespace
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import pytest
from PIL import Image

from uav_downloader.core import config
from uav_downloader.i18n import locales
from uav_downloader.sites import base as sites_base
from uav_downloader.web import desktop_server, desktop_service
from uav_downloader.web.desktop_server import MAX_BODY, make_server
from uav_downloader.web.desktop_service import DesktopService


TOKEN = 'test-only-Z9k2W5m8P3r6D1v4J7x0N2c5'
URL = 'https://jable.tv/videos/test-123/'
URL2 = 'https://jable.tv/videos/test-456/'
URL3 = 'https://jable.tv/videos/test-789/'
THUMB = 'https://img.example.com/thumb.jpg'
SNAPSHOT_KEYS = {
    'url', 'name', 'state', 'state_label', 'category', 'progress', 'speed',
    'eta', 'error', 'error_text', 'dest', 'resolution', 'site', 'site_name',
    'filename_template', 'thumbnail', 'local', 'active', 'completed',
    'primary_action',
}
PREF_KEYS = {
    'dest', 'resolution', 'max_workers', 'concurrency',
    'fast_engine', 'fast_connections', 'filename_template',
    'theme', 'ui_mode', 'subtitle', 'recognition_quality', 'filename_mode',
    'speed_limit_mbps', 'auto_retry_count', 'minimum_free_gb',
    'notify_on_complete', 'proxy_url', 'proxy_mode',
    'system_proxy_status', 'system_proxy_url',
    'clash_mode', 'clash_controller', 'clash_secret', 'clash_pipe',
    'clash_group', 'clash_timeout_ms', 'clash_concurrency',
    'clash_auto_minutes', 'clash_enabled', 'clash_deep_check',
}


def expected_prefs(dest, **overrides):
    prefs = {
        'dest': dest,
        'resolution': 'highest',
        'max_workers': 4,
        'concurrency': 2,
        'fast_engine': True,
        'fast_connections': 24,
        'filename_template': '{title}',
        'theme': 'system',
        'ui_mode': 'video',
        'subtitle': 'none',
        'recognition_quality': 'auto',
        'filename_mode': 'full-title',
        'speed_limit_mbps': 0.0,
        'auto_retry_count': 2,
        'minimum_free_gb': 0.5,
        'notify_on_complete': True,
        'proxy_url': '',
        'proxy_mode': 'direct',
        'system_proxy_status': '',
        'system_proxy_url': '',
        'clash_mode': 'auto',
        'clash_controller': '127.0.0.1:9090',
        'clash_secret': '',
        'clash_pipe': '',
        'clash_group': '',
        'clash_timeout_ms': 5000,
        'clash_concurrency': 12,
        'clash_auto_minutes': 0,
        'clash_enabled': True,
        'clash_deep_check': True,
    }
    prefs.update(overrides)
    return prefs


def assert_pref_types(prefs):
    assert set(prefs) == PREF_KEYS
    for key in (
            'dest', 'resolution', 'filename_template', 'theme', 'ui_mode', 'subtitle',
            'recognition_quality', 'filename_mode', 'proxy_url', 'proxy_mode',
            'system_proxy_status', 'system_proxy_url',
            'clash_mode', 'clash_controller', 'clash_secret', 'clash_pipe',
            'clash_group'):
        assert isinstance(prefs[key], str), (key, prefs[key])
    for key in ('max_workers', 'concurrency', 'fast_connections',
                'auto_retry_count', 'clash_timeout_ms',
                'clash_concurrency', 'clash_auto_minutes'):
        assert isinstance(prefs[key], int) and not isinstance(prefs[key], bool)
    for key in ('speed_limit_mbps', 'minimum_free_gb'):
        assert isinstance(prefs[key], float)
    assert isinstance(prefs['notify_on_complete'], bool)
    assert isinstance(prefs['fast_engine'], bool)
    assert isinstance(prefs['clash_enabled'], bool)
    assert isinstance(prefs['clash_deep_check'], bool)


@pytest.fixture(autouse=True)
def isolate_prefs(monkeypatch, tmp_path):
    """Keep every preference read/write in memory, never the user's profile."""
    state = {
        'ui_lang': None,
        'dest': '',
        'resolution': 'highest',
        'max_workers': 4,
        'concurrency': 2,
        'fast_engine': True,
        'fast_connections': 24,
        'filename_template': '{title}',
        'speed_limit': 0.0,
        'theme': 'system',
        'ui_mode': 'video',
        'subtitle': 'none',
        'recognition_quality': 'auto',
        'filename_mode': 'full-title',
        'auto_retry_count': 2,
        'minimum_free_gb': 0.5,
        'notify_on_complete': True,
        'proxy_url': '',
        'proxy_mode': 'direct',
        'system_proxy_url': '',
        'system_proxy_status': 'disabled',
        'clash_mode': 'auto',
        'clash_controller': '127.0.0.1:9090',
        'clash_secret': '',
        'clash_pipe': '',
        'clash_group': '',
        'clash_timeout_ms': 5000,
        'clash_concurrency': 12,
        'clash_auto_minutes': 0,
        'clash_enabled': True,
        'clash_deep_check': True,
        'cf_overrides': {},
        'download_schedule': '',
    }
    calls = []
    sites_calls = []

    def get_ui_lang():
        return state['ui_lang']

    def set_ui_lang(value):
        calls.append(('ui_lang', value))
        state['ui_lang'] = value

    def get_download_directory():
        return state['dest']

    def set_download_directory(value):
        calls.append(('dest', value))
        state['dest'] = value
        return value

    def get_resolution_pref():
        return state['resolution']

    def set_resolution_pref(value):
        calls.append(('resolution', value))
        state['resolution'] = value

    def get_max_workers_per_video():
        return state['max_workers']

    def set_max_workers_per_video(value):
        calls.append(('max_workers', value))
        state['max_workers'] = value

    def get_download_concurrency():
        return state['concurrency']

    def set_download_concurrency(value):
        calls.append(('concurrency', value))
        state['concurrency'] = value

    def get_fast_engine():
        return state['fast_engine']

    def set_fast_engine(value):
        calls.append(('fast_engine', value))
        state['fast_engine'] = bool(value)
        return state['fast_engine']

    def get_fast_connections():
        return state['fast_connections']

    def set_fast_connections(value):
        calls.append(('fast_connections', value))
        normalized = config.normalize_fast_connections(value)
        state['fast_connections'] = normalized
        return normalized

    def get_filename_template():
        return state['filename_template']

    def set_filename_template(value):
        calls.append(('filename_template', value))
        template = config.normalize_filename_template(value)
        state['filename_template'] = template
        return template

    def get_speed_limit_mbps():
        return state['speed_limit']

    def set_speed_limit_mbps(value):
        calls.append(('speed_limit_mbps', value))
        state['speed_limit'] = float(value)
        return float(value)

    def get_theme():
        return state['theme']

    def set_theme(value):
        calls.append(('theme', value))
        state['theme'] = value
        return value

    def get_ui_mode():
        return state['ui_mode']

    def set_ui_mode(value):
        calls.append(('ui_mode', value))
        if value not in config.VALID_UI_MODES:
            raise ValueError('Invalid UI mode')
        state['ui_mode'] = value
        return value

    def get_subtitle_pref():
        return state['subtitle']

    def set_subtitle_pref(value):
        calls.append(('subtitle', value))
        state['subtitle'] = value
        return value

    def get_recognition_quality():
        return state['recognition_quality']

    def set_recognition_quality(value):
        calls.append(('recognition_quality', value))
        normalized = config._normalize_recognition_quality(value)
        state['recognition_quality'] = normalized
        return normalized

    def get_filename_mode():
        return state['filename_mode']

    def set_filename_mode(value):
        calls.append(('filename_mode', value))
        mode = config.normalize_filename_mode(value)
        state['filename_mode'] = mode
        return mode

    def get_auto_retry_count():
        return state['auto_retry_count']

    def set_auto_retry_count(value):
        calls.append(('auto_retry_count', value))
        state['auto_retry_count'] = int(value)
        return int(value)

    def get_minimum_free_gb():
        return state['minimum_free_gb']

    def set_minimum_free_gb(value):
        calls.append(('minimum_free_gb', value))
        state['minimum_free_gb'] = float(value)
        return float(value)

    def get_notify_on_complete():
        return state['notify_on_complete']

    def set_notify_on_complete(value):
        calls.append(('notify_on_complete', value))
        state['notify_on_complete'] = bool(value)
        return bool(value)

    def get_proxy_url():
        return state['proxy_url']

    def set_proxy_url(raw):
        calls.append(('proxy_url', raw))
        value = config.normalize_proxy_url(raw)
        if value:
            state['proxy_url'] = value
            state['proxy_mode'] = 'manual'
        else:
            state['proxy_url'] = ''
            state['proxy_mode'] = 'direct'
        return value

    def get_proxy_mode():
        return state['proxy_mode']

    def set_proxy_mode(mode):
        calls.append(('proxy_mode', mode))
        value = str(mode or '').strip().lower()
        if value not in config.VALID_PROXY_MODES:
            raise ValueError('Proxy mode must be manual, system, or direct')
        state['proxy_mode'] = value
        return value

    def refresh_system_proxy():
        calls.append(('refresh_system_proxy',))
        return state['system_proxy_url'], state['system_proxy_status']

    def get_clash_mode():
        return state['clash_mode']

    def set_clash_mode(value):
        calls.append(('clash_mode', value))
        mode = str(value or '').strip().lower()
        if mode not in config.VALID_CLASH_MODES:
            mode = 'auto'
        state['clash_mode'] = mode
        return mode

    def get_clash_controller():
        return state['clash_controller']

    def set_clash_controller(value):
        calls.append(('clash_controller', value))
        state['clash_controller'] = value
        return value

    def get_clash_secret():
        return state['clash_secret']

    def set_clash_secret(value):
        calls.append(('clash_secret', value))
        state['clash_secret'] = value
        return value

    def get_clash_pipe():
        return state['clash_pipe']

    def set_clash_pipe(value):
        calls.append(('clash_pipe', value))
        state['clash_pipe'] = value
        return value

    def get_clash_group():
        return state['clash_group']

    def set_clash_group(value):
        calls.append(('clash_group', value))
        state['clash_group'] = value
        return value

    def get_clash_timeout_ms():
        return state['clash_timeout_ms']

    def set_clash_timeout_ms(value):
        calls.append(('clash_timeout_ms', value))
        state['clash_timeout_ms'] = int(value)
        return int(value)

    def get_clash_concurrency():
        return state['clash_concurrency']

    def set_clash_concurrency(value):
        calls.append(('clash_concurrency', value))
        state['clash_concurrency'] = int(value)
        return int(value)

    def get_clash_auto_minutes():
        return state['clash_auto_minutes']

    def set_clash_auto_minutes(value):
        calls.append(('clash_auto_minutes', value))
        state['clash_auto_minutes'] = int(value)
        return int(value)

    def get_clash_enabled():
        return state['clash_enabled']

    def set_clash_enabled(value):
        calls.append(('clash_enabled', value))
        state['clash_enabled'] = bool(value)
        return bool(value)

    def get_clash_deep_check():
        return state['clash_deep_check']

    def set_clash_deep_check(value):
        calls.append(('clash_deep_check', value))
        state['clash_deep_check'] = bool(value)
        return bool(value)

    def _norm_cf_host(host):
        h = str(host or '').strip().lower().rstrip('.')
        if ':' in h:
            h = h.split(':', 1)[0].rstrip('.')
        return h

    def cf_override_hosts():
        return sorted(state['cf_overrides'].keys())

    def get_cf_override(host):
        entry = state['cf_overrides'].get(_norm_cf_host(host))
        return dict(entry) if entry else None

    def set_cf_override(host, cookie, ua):
        calls.append(('cf_save', host, cookie, ua))
        h = _norm_cf_host(host)
        entry = {}
        ck = config._parse_cf_clearance(cookie)
        if ck:
            entry['cookie'] = ck
        ua = (ua or '').strip()
        if ua:
            entry['ua'] = ua
        if entry:
            state['cf_overrides'][h] = entry
        else:
            state['cf_overrides'].pop(h, None)

    def clear_cf_override(host):
        calls.append(('cf_clear', host))
        state['cf_overrides'].pop(_norm_cf_host(host), None)

    def get_download_schedule():
        return state['download_schedule']

    monkeypatch.setattr(config, 'get_ui_lang', get_ui_lang)
    monkeypatch.setattr(config, 'set_ui_lang', set_ui_lang)
    monkeypatch.setattr(config, 'get_download_directory', get_download_directory)
    monkeypatch.setattr(config, 'set_download_directory', set_download_directory)
    monkeypatch.setattr(config, 'get_resolution_pref', get_resolution_pref)
    monkeypatch.setattr(config, 'set_resolution_pref', set_resolution_pref)
    monkeypatch.setattr(config, 'get_max_workers_per_video', get_max_workers_per_video)
    monkeypatch.setattr(config, 'set_max_workers_per_video', set_max_workers_per_video)
    monkeypatch.setattr(config, 'get_download_concurrency', get_download_concurrency)
    monkeypatch.setattr(config, 'set_download_concurrency', set_download_concurrency)
    monkeypatch.setattr(config, 'get_fast_engine', get_fast_engine)
    monkeypatch.setattr(config, 'set_fast_engine', set_fast_engine)
    monkeypatch.setattr(config, 'get_fast_connections', get_fast_connections)
    monkeypatch.setattr(config, 'set_fast_connections', set_fast_connections)
    monkeypatch.setattr(config, 'get_filename_template', get_filename_template)
    monkeypatch.setattr(config, 'set_filename_template', set_filename_template)
    monkeypatch.setattr(config, 'get_speed_limit_mbps', get_speed_limit_mbps)
    monkeypatch.setattr(config, 'set_speed_limit_mbps', set_speed_limit_mbps)
    monkeypatch.setattr(config, 'get_theme', get_theme)
    monkeypatch.setattr(config, 'set_theme', set_theme)
    monkeypatch.setattr(config, 'get_ui_mode', get_ui_mode)
    monkeypatch.setattr(config, 'set_ui_mode', set_ui_mode)
    monkeypatch.setattr(config, 'get_subtitle_pref', get_subtitle_pref)
    monkeypatch.setattr(config, 'set_subtitle_pref', set_subtitle_pref)
    monkeypatch.setattr(config, 'get_recognition_quality', get_recognition_quality)
    monkeypatch.setattr(config, 'set_recognition_quality', set_recognition_quality)
    monkeypatch.setattr(config, 'get_filename_mode', get_filename_mode)
    monkeypatch.setattr(config, 'set_filename_mode', set_filename_mode)
    monkeypatch.setattr(config, 'get_auto_retry_count', get_auto_retry_count)
    monkeypatch.setattr(config, 'set_auto_retry_count', set_auto_retry_count)
    monkeypatch.setattr(config, 'get_minimum_free_gb', get_minimum_free_gb)
    monkeypatch.setattr(config, 'set_minimum_free_gb', set_minimum_free_gb)
    monkeypatch.setattr(config, 'get_notify_on_complete', get_notify_on_complete)
    monkeypatch.setattr(config, 'set_notify_on_complete', set_notify_on_complete)
    monkeypatch.setattr(config, 'get_proxy_url', get_proxy_url)
    monkeypatch.setattr(config, 'set_proxy_url', set_proxy_url)
    monkeypatch.setattr(config, 'get_proxy_mode', get_proxy_mode)
    monkeypatch.setattr(config, 'set_proxy_mode', set_proxy_mode)
    monkeypatch.setattr(config, 'get_clash_mode', get_clash_mode)
    monkeypatch.setattr(config, 'set_clash_mode', set_clash_mode)
    monkeypatch.setattr(config, 'get_clash_controller', get_clash_controller)
    monkeypatch.setattr(config, 'set_clash_controller', set_clash_controller)
    monkeypatch.setattr(config, 'get_clash_secret', get_clash_secret)
    monkeypatch.setattr(config, 'set_clash_secret', set_clash_secret)
    monkeypatch.setattr(config, 'get_clash_pipe', get_clash_pipe)
    monkeypatch.setattr(config, 'set_clash_pipe', set_clash_pipe)
    monkeypatch.setattr(config, 'get_clash_group', get_clash_group)
    monkeypatch.setattr(config, 'set_clash_group', set_clash_group)
    monkeypatch.setattr(config, 'get_clash_timeout_ms', get_clash_timeout_ms)
    monkeypatch.setattr(config, 'set_clash_timeout_ms', set_clash_timeout_ms)
    monkeypatch.setattr(config, 'get_clash_concurrency', get_clash_concurrency)
    monkeypatch.setattr(config, 'set_clash_concurrency', set_clash_concurrency)
    monkeypatch.setattr(config, 'get_clash_auto_minutes', get_clash_auto_minutes)
    monkeypatch.setattr(config, 'set_clash_auto_minutes', set_clash_auto_minutes)
    monkeypatch.setattr(config, 'get_clash_enabled', get_clash_enabled)
    monkeypatch.setattr(config, 'set_clash_enabled', set_clash_enabled)
    monkeypatch.setattr(config, 'get_clash_deep_check', get_clash_deep_check)
    monkeypatch.setattr(config, 'set_clash_deep_check', set_clash_deep_check)
    monkeypatch.setattr(config, 'refresh_system_proxy', refresh_system_proxy)
    monkeypatch.setattr(config, 'cf_override_hosts', cf_override_hosts)
    monkeypatch.setattr(config, 'get_cf_override', get_cf_override)
    monkeypatch.setattr(config, 'set_cf_override', set_cf_override)
    monkeypatch.setattr(config, 'clear_cf_override', clear_cf_override)
    monkeypatch.setattr(config, 'get_download_schedule', get_download_schedule)
    monkeypatch.setattr(config, 'queue_csv_path',
                        lambda: str(tmp_path / 'default_queue.csv'))
    monkeypatch.setattr(config, '_ui_prefs_path',
                        lambda: str(tmp_path / 'ui_prefs.json'))
    monkeypatch.setattr(config, '_cf_store_path',
                        lambda: str(tmp_path / 'cf_overrides.json'))

    monkeypatch.setattr(
        sites_base, 'set_resolution_pref',
        lambda value: sites_calls.append(value))
    monkeypatch.setattr(
        sites_base.speed_limiter, 'set_limit',
        lambda value: sites_calls.append(('limit', value)))

    original_lang = locales.get_lang()
    try:
        yield SimpleNamespace(state=state, calls=calls, sites_calls=sites_calls)
    finally:
        locales.set_lang(original_lang)


class FakeItem:
    def __init__(self, url, state='等待中', dest='', resolution='',
                 filename_template='', site='', thumbnail='', local=False):
        self.url = url
        self.name = url.rstrip('/').rsplit('/', 1)[-1] or url
        self.state = state
        self.progress = 0
        self.speed = ''
        self.eta = ''
        self.error = ''
        self.error_code = ''
        self.dest = dest
        self.resolution = resolution or 'highest'
        self.filename_template = filename_template or '{title}'
        self.site = site
        self.thumbnail = thumbnail
        self.local = local
        self.auto_requeues = 0
        self.retry_count = 0


class FakeManager:
    def __init__(self, items=None):
        self.items = {item.url: item for item in (items or [])}
        self.max_concurrent = 2
        self.calls = []
        self.saved = []
        self.enqueue_result = True
        self.restart_result = False
        self.pause_all_result = 2
        self.enqueue_local_result = True
        self.save_error = None
        self.active = 0
        self.pending = 0

    def contains(self, url):
        return url in self.items

    def add_item(self, url, name='', state='', dest='',
                 source_subtitle_evidence=(), **kwargs):
        self.calls.append(('add_item', url, state, dest, kwargs))
        if url not in self.items:
            self.items[url] = FakeItem(
                url, state=state, dest=dest,
                resolution=kwargs.get('resolution', ''),
                filename_template=kwargs.get('filename_template', ''),
                site=kwargs.get('site', ''),
                thumbnail=kwargs.get('thumbnail', ''))
        else:
            item = self.items[url]
            if state:
                item.state = state
            if dest:
                item.dest = dest
        return self.items[url]

    def enqueue(self, url, dest, not_before=None):
        self.calls.append(('enqueue', url, dest, not_before))
        if self.enqueue_result is False:
            return False
        if url in self.items and not_before in (None, 0):
            self.items[url].state = '等待中'
        return True

    def pause(self, url):
        self.calls.append(('pause', url))
        return True

    def resume(self, url, dest=''):
        self.calls.append(('resume', url, dest))
        return True

    def restart(self, url, dest):
        self.calls.append(('restart', url, dest))
        return self.restart_result

    def remove_item(self, url):
        self.calls.append(('remove_item', url))
        self.items.pop(url, None)

    def save_csv(self, path):
        self.calls.append(('save_csv', path))
        if self.save_error:
            raise self.save_error
        self.saved.append(path)

    def load_csv(self, path):
        self.calls.append(('load_csv', path))

    def get_items(self):
        return list(self.items.values())

    @property
    def active_count(self):
        return self.active

    @property
    def pending_count(self):
        return self.pending

    def cancel_all(self, cleanup=True):
        self.calls.append(('cancel_all', cleanup))

    def pause_all(self):
        self.calls.append(('pause_all',))
        return self.pause_all_result

    def clear_all(self):
        self.calls.append(('clear_all',))
        self.items.clear()

    def enqueue_local_subtitles(self, path, mode):
        self.calls.append(('enqueue_local_subtitles', path, mode))
        return bool(self.enqueue_local_result)


@pytest.fixture
def service_factory(tmp_path):
    def factory(manager=None, **kwargs):
        mgr = manager if manager is not None else FakeManager()
        dest = kwargs.pop('dest', str(tmp_path / 'dl'))
        svc = DesktopService(
            manager=mgr,
            dest=dest,
            csv_path=str(tmp_path / 'q.csv'),
            **kwargs)
        return svc, mgr
    return factory


@pytest.fixture
def server_factory():
    servers = []

    def start(service, **kwargs):
        srv = make_server(service, TOKEN, port=0, **kwargs)
        thread = threading.Thread(target=srv.serve_forever, daemon=True)
        thread.start()
        servers.append(srv)
        return f'http://127.0.0.1:{srv.server_port}', srv

    yield start
    for srv in servers:
        srv.shutdown()
        srv.server_close()


def http_request(base, path, data=None, *, method=None, headers=None,
                 auth=True, raw_body=None, content_type='application/json'):
    if method is None:
        method = 'GET' if data is None and raw_body is None else 'POST'
    body = raw_body
    if body is None and data is not None:
        body = json.dumps(data).encode('utf-8')
    merged = {}
    if auth:
        merged['Authorization'] = 'Bearer ' + TOKEN
    if content_type is not None and method != 'GET':
        merged['Content-Type'] = content_type
    if headers:
        merged.update(headers)
    req = Request(base + path, data=body, headers=merged, method=method)
    try:
        response = urlopen(req, timeout=4)
    except HTTPError as exc:
        response = exc
    with response:
        return response.status, response.headers, response.read()


def manual_post(base, path, headers, body=b''):
    host = base.removeprefix('http://')
    conn = HTTPConnection(host, timeout=4)
    conn.putrequest('POST', path, skip_accept_encoding=True)
    for name, value in headers.items():
        conn.putheader(name, value)
    conn.endheaders()
    if body:
        conn.send(body)
    try:
        response = conn.getresponse()
        return response.status, dict(response.getheaders()), response.read()
    finally:
        conn.close()


def json_payload(body):
    return json.loads(body.decode('utf-8'))


def start_api(service_factory, server_factory, manager=None, **kwargs):
    svc, mgr = service_factory(manager=manager, **kwargs)
    base, srv = server_factory(svc)
    return base, srv, svc, mgr


def test_static_assets_and_security_headers(service_factory, server_factory,
                                            monkeypatch):
    monkeypatch.setattr(desktop_server, 'HTML', '<!doctype html>DESKTOP_HTML')
    monkeypatch.setattr(desktop_server, 'CSS', 'body{DESKTOP_CSS}')
    monkeypatch.setattr(desktop_server, 'JS', '"use strict";DESKTOP_JS')
    base, srv, _svc, _mgr = start_api(service_factory, server_factory)

    status, headers, body = http_request(base, '/', auth=False)
    assert status == 200
    assert body == b'<!doctype html>DESKTOP_HTML'
    assert headers['Content-Type'].startswith('text/html')
    assert 'img-src \'self\' blob:' in headers['Content-Security-Policy']
    assert 'media-src \'self\' blob:' in headers['Content-Security-Policy']
    assert headers['Content-Security-Policy'].startswith("default-src 'none'")
    assert headers['X-Content-Type-Options'] == 'nosniff'
    assert headers['Cache-Control'] == 'no-store'
    assert headers['Referrer-Policy'] == 'no-referrer'
    assert headers['X-Frame-Options'] == 'DENY'
    assert 'Access-Control-Allow-Origin' not in headers

    status_css, headers_css, css_body = http_request(base, '/app.css', auth=False)
    assert status_css == 200 and css_body == b'body{DESKTOP_CSS}'
    assert headers_css['Content-Type'].startswith('text/css')
    status_js, headers_js, js_body = http_request(base, '/app.js', auth=False)
    assert status_js == 200 and js_body == b'"use strict";DESKTOP_JS'
    assert headers_js['Content-Type'].startswith('text/javascript')

    for path in ('/missing', '/../../etc/passwd'):
        status_bad, bad_headers, bad_body = http_request(base, path, auth=False)
        assert status_bad == 404
        assert json_payload(bad_body) == {'error': 'Not found'}
        assert 'default-src \'none\'' in bad_headers['Content-Security-Policy']


def test_http_security_rejections(service_factory, server_factory):
    base, srv, _svc, _mgr = start_api(service_factory, server_factory)

    # All /api/* routes require a bearer token.
    assert http_request(base, '/api/bootstrap', {}, auth=False)[0] == 401
    assert http_request(
        base, '/api/bootstrap', {}, auth=False,
        headers={'Authorization': 'Bearer wrong-token'})[0] == 401
    assert http_request(base, '/api/downloads', auth=False)[0] == 401
    assert http_request(
        base, '/api/downloads', auth=False,
        headers={'Authorization': 'Bearer ' + TOKEN})[0] == 404

    # Host and Origin checks, and query-string rejection.
    assert http_request(
        base, '/api/bootstrap', {}, headers={'Host': 'evil.invalid'})[0] == 403
    assert http_request(
        base, '/api/bootstrap', {},
        headers={'Origin': 'https://evil.invalid'})[0] == 403
    status_origin, _, _ = http_request(
        base, '/api/bootstrap', {},
        headers={'Origin': f'http://127.0.0.1:{srv.server_port}'})
    assert status_origin == 200
    assert http_request(base, '/api/bootstrap?x=1', {})[0] == 400
    assert http_request(base, '/?x=1', auth=False)[0] == 400

    # Successful JSON POST has correct security headers and no CORS grant.
    status, headers, body = http_request(base, '/api/bootstrap', {})
    assert status == 200
    assert headers['Content-Type'].startswith('application/json')
    assert headers['X-Content-Type-Options'] == 'nosniff'
    assert headers['Cache-Control'] == 'no-store'
    assert 'Access-Control-Allow-Origin' not in headers
    assert TOKEN.encode() not in body

    # Body framing and JSON validation.
    assert http_request(
        base, '/api/bootstrap', {}, content_type='text/plain')[0] == 400
    assert http_request(
        base, '/api/bootstrap', raw_body=b'{broken')[0] == 400
    assert http_request(base, '/api/bootstrap', raw_body=b'[]')[0] == 400
    assert http_request(
        base, '/api/bootstrap', raw_body=b'[' * 1100 + b'0' + b']' * 1100)[0] == 400
    assert http_request(base, '/api/bootstrap', {'extra': 1})[0] == 400
    assert http_request(base, '/api/categories', {})[0] == 400
    assert http_request(base, '/api/prefs', {})[0] == 400
    assert http_request(base, '/api/unknown-route', {})[0] == 404

    auth_headers = {
        'Authorization': 'Bearer ' + TOKEN,
        'Content-Type': 'application/json',
    }
    status_missing, _, _ = manual_post(
        base, '/api/bootstrap', auth_headers, body=b'')
    assert status_missing == 400
    status_chunked, _, _ = manual_post(
        base, '/api/bootstrap',
        {**auth_headers, 'Transfer-Encoding': 'chunked'},
        body=b'0\r\n\r\n')
    assert status_chunked == 400
    status_big, _, _ = manual_post(
        base, '/api/bootstrap',
        {**auth_headers, 'Content-Length': str(MAX_BODY + 1)},
        body=b'')
    assert status_big == 413


def test_bootstrap_contract_and_site_order(tmp_path, server_factory):
    service = DesktopService(
        dest=str(tmp_path / 'dl'), csv_path=str(tmp_path / 'q.csv'))
    try:
        base, _srv = server_factory(service)
        status, _headers, body = http_request(base, '/api/bootstrap', {})
        assert status == 200
        body.decode('ascii')  # JSON is ASCII-safe.
        data = json_payload(body)
        assert set(data) == {'lang', 'languages', 'sites', 'prefs', 'downloads'}
        assert data['lang'] in {code for code, _name in locales.LANGUAGES}
        assert data['languages'] == [
            [code, name] for code, name in locales.LANGUAGES]
        assert [site['key'] for site in data['sites']] == [
            'JableTV', 'MissAV', 'SupJav', 'Hanime1', 'Huangguo']
        assert all(isinstance(site['name'], str) and site['name']
                   for site in data['sites'])
        assert data['prefs'] == expected_prefs(str(tmp_path / 'dl'))
        assert_pref_types(data['prefs'])
        assert set(data['downloads']) == {
            'items', 'total', 'dest', 'counts', 'save_error'}
        assert data['downloads']['items'] == []
        assert data['downloads']['counts'] == {'active': 0, 'pending': 0}
    finally:
        service.shutdown()


def test_downloads_snapshot_schema_and_error_text(service_factory,
                                                   server_factory, monkeypatch):
    items = [
        FakeItem(URL, state='下載中', dest='C:/out', site='JableTV'),
        FakeItem(URL2, state='等待中'),
        FakeItem('https://jable.tv/videos/paused/', state='已暫停'),
        FakeItem('https://jable.tv/videos/failed/', state='未完成'),
        FakeItem('https://jable.tv/videos/blocked/', state='封鎖/解析失敗'),
        FakeItem('https://jable.tv/videos/done/', state='已下載', local=True),
        FakeItem('https://jable.tv/videos/model/', state='未完成'),
        FakeItem('https://jable.tv/videos/long/', state='未完成'),
    ]
    items[0].progress = 42
    items[0].speed = '1.2 MB/s'
    items[0].eta = '10s'
    items[3].error = 'line1\nline2'
    items[4].error = desktop_service.ERR_BLOCKED
    items[4].error_code = 'blocked'
    items[6].error = 'network reset'
    items[6].error_code = 'network'
    items[7].error = 'x' * 500
    manager = FakeManager(items)
    manager.active = 2
    manager.pending = 1
    base, _srv, _svc, _mgr = start_api(
        service_factory, server_factory, manager=manager)

    status, _headers, body = http_request(base, '/api/downloads', {})
    assert status == 200
    data = json_payload(body)
    assert set(data) == {'items', 'total', 'dest', 'counts', 'save_error'}
    assert data['total'] == len(items)
    assert isinstance(data['dest'], str) and data['dest']
    assert data['counts'] == {'active': 2, 'pending': 1}
    assert data['save_error'] == ''
    assert len(data['items']) == len(items)
    by_url = {item['url']: item for item in data['items']}
    assert set(by_url) == {item.url for item in items}
    category_by_state = {
        '下載中': 'active', '等待中': 'queued', '已暫停': 'paused',
        '未完成': 'failed', '封鎖/解析失敗': 'failed', '已下載': 'done',
    }
    for row in data['items']:
        assert set(row) == SNAPSHOT_KEYS
        for key in (
                'url', 'name', 'state', 'state_label', 'category', 'speed',
                'eta', 'error', 'error_text', 'dest', 'resolution', 'site',
                'site_name', 'filename_template', 'thumbnail',
                'primary_action'):
            assert isinstance(row[key], str), (key, row)
        assert row['category'] in {
            'active', 'queued', 'failed', 'done', 'paused', 'other'}
        assert row['category'] == category_by_state[row['state']], row
        assert isinstance(row['progress'], float)
        assert isinstance(row['local'], bool)
        assert isinstance(row['active'], bool)
        assert isinstance(row['completed'], bool)
        assert row['completed'] == (row['state'] in {'已下載', '未偵測到日語語音'})
        assert row['primary_action'] in {'', 'pause', 'resume', 'retry'}
        assert row['state_label'] == locales.state_label(row['state'])

    first = by_url[URL]
    assert first['progress'] == 42.0
    assert first['active'] is True
    assert first['primary_action'] == 'pause'
    assert first['site_name'] == 'JableTV'
    assert by_url[URL2]['primary_action'] == 'pause'
    assert by_url['https://jable.tv/videos/paused/']['primary_action'] == 'resume'
    assert by_url['https://jable.tv/videos/failed/']['primary_action'] == 'retry'
    assert by_url['https://jable.tv/videos/done/']['primary_action'] == ''
    assert by_url['https://jable.tv/videos/done/']['local'] is True
    assert by_url['https://jable.tv/videos/failed/']['error_text'] == 'line1 line2'
    blocked = by_url['https://jable.tv/videos/blocked/']
    assert blocked['error_text'] == locales.T('blocked_vpn_hint')[:200]
    assert len(blocked['error_text']) <= 200
    model = by_url['https://jable.tv/videos/model/']
    assert model['error_text'].startswith(locales.T('problem_network'))
    assert 'network reset' in model['error_text']
    long_error = by_url['https://jable.tv/videos/long/']['error_text']
    assert len(long_error) <= 200 and long_error.endswith('...')


def test_search_base_urls_and_video_sanitization(service_factory,
                                                 server_factory, monkeypatch):
    calls = []

    class VideoList(list):
        pass

    def fake_fetch(browser, url, *, cancel_check=None):
        calls.append((browser, url))
        videos = VideoList([
            {
                'url': ' https://jable.tv/videos/v1/ ',
                'title': {'nested': 1},
                'thumbnail': THUMB,
                'duration': 123,
                'extra': 'drop',
            },
            {'url': 123, 'title': 'skip'},
            {
                'url': 'https://jable.tv/videos/v2/',
                'title': 't' * 1100,
                'thumbnail': 'h' * 2100,
                'duration': 'd' * 80,
            },
        ])
        videos.has_next = True
        return {'videos': videos}

    monkeypatch.setattr(desktop_service, 'fetch_page_data', fake_fetch)
    base, _srv, svc, _mgr = start_api(service_factory, server_factory)

    status, _headers, body = http_request(
        base, '/api/search', {'site': 'JableTV', 'query': 'abc'})
    assert status == 200
    data = json_payload(body)
    assert data['site'] == 'JableTV'
    assert data['page'] == 1
    assert data['base'] == 'https://jable.tv/search/?q=abc'
    assert data['has_next'] is True
    assert data['blocked'] is False and data['error'] == ''
    assert calls[-1][1] == 'https://jable.tv/search/?q=abc&from=1'
    assert len(data['videos']) == 2
    first, second = data['videos']
    assert set(first) == {'url', 'title', 'thumbnail', 'duration'}
    assert first['url'] == 'https://jable.tv/videos/v1/'
    assert isinstance(first['title'], str) and 'nested' in first['title']
    assert first['thumbnail'] == THUMB
    assert first['duration'] == '123'
    assert second['title'] == 't' * 1024
    assert second['thumbnail'] == 'h' * 2048
    assert second['duration'] == 'd' * 64
    assert THUMB in svc._thumb_allow

    status, _headers, body = http_request(
        base, '/api/search', {'site': 'JableTV', 'query': 'hello world'})
    assert status == 200
    assert json_payload(body)['base'] == 'https://jable.tv/search/?q=hello%20world'

    status, _headers, body = http_request(
        base, '/api/search', {'site': 'MissAV', 'query': 'abc'})
    assert status == 200
    missav_data = json_payload(body)
    assert missav_data['base'].startswith('https://missav.ai/')
    assert '/search/abc' in missav_data['base']
    assert calls[-1][1] == missav_data['base']

    for site, expected_part in (
            ('SupJav', '?s=abc'),
            ('Hanime1', 'query=abc'),
            ('Huangguo', '/search/video/abc/')):
        status, _headers, body = http_request(
            base, '/api/search', {'site': site, 'query': 'abc'})
        assert status == 200, site
        expected = json_payload(body)
        assert expected_part in expected['base']
        assert calls[-1][1] == expected['base']

    for query in ('', '   ', 'x' * 201, 'bad\nquery', 123, None):
        status_bad, _, _ = http_request(
            base, '/api/search', {'site': 'JableTV', 'query': query})
        assert status_bad == 400
    assert http_request(
        base, '/api/search', {'site': 'Nope', 'query': 'abc'})[0] == 400


def test_page_validation_jable_paging_and_blocked(service_factory,
                                                  server_factory, monkeypatch):
    recorded = []

    class VideoList(list):
        has_next = False

    def fake_fetch(browser, url, *, cancel_check=None):
        recorded.append(url)
        return {'videos': VideoList([
            {'url': 'https://jable.tv/videos/v1/', 'title': 'One',
             'thumbnail': '', 'duration': '2m'},
        ])}

    monkeypatch.setattr(desktop_service, 'fetch_page_data', fake_fetch)
    base, _srv, _svc, _mgr = start_api(service_factory, server_factory)

    bad_bases = [
        'http://jable.tv/videos/x/', 'https://evil.example/videos/x/',
        'https://jable.tv/../escape/', 'https://jable.tv/a/%2e%2e/escape/',
        'https://jable.tv:8443/videos/x/', 'https://user:pass@jable.tv/videos/x/',
        'https://jable.tv/videos/x/#frag', 'https://jable.tv/a%2fb/',
        '', 'x' * 2049, 123, None,
    ]
    for bad_base in bad_bases:
        status, _, _ = http_request(
            base, '/api/page',
            {'site': 'JableTV', 'base': bad_base, 'page': 1})
        assert status == 400, bad_base
    for bad_page in (0, 10001, True, '1', 1.5, None):
        status, _, _ = http_request(
            base, '/api/page',
            {'site': 'JableTV', 'base': 'https://jable.tv/latest-updates/',
             'page': bad_page})
        assert status == 400, bad_page
    assert http_request(
        base, '/api/page',
        {'site': 'Nope', 'base': 'https://jable.tv/latest-updates/', 'page': 1})[0] == 400

    status, _headers, body = http_request(
        base, '/api/page',
        {'site': 'JableTV', 'base': 'https://jable.tv/latest-updates/',
         'page': 2})
    assert status == 200
    data = json_payload(body)
    assert recorded[-1] == 'https://jable.tv/latest-updates/?from=2'
    assert data['base'] == 'https://jable.tv/latest-updates/'
    assert data['page'] == 2
    assert len(data['videos']) == 1
    assert data['videos'][0]['url'] == 'https://jable.tv/videos/v1/'
    assert data['has_next'] is False  # Source list exposes has_next=False.
    assert data['blocked'] is False and data['error'] == ''

    status, _headers, body = http_request(
        base, '/api/page',
        {'site': 'JableTV', 'base': 'https://jable.tv/search/?q=abc',
         'page': 2})
    assert status == 200
    assert recorded[-1] == 'https://jable.tv/search/?q=abc&from=2'

    status, _headers, body = http_request(
        base, '/api/page',
        {'site': 'JableTV', 'base': 'https://www.jable.tv/latest-updates/',
         'page': 1})
    assert status == 200
    assert "https://www.jable.tv/latest-updates/?from=1" == recorded[-1]

    def blocked_fetch(browser, url, *, cancel_check=None):
        raise desktop_service.MirrorsBlockedError(url)

    monkeypatch.setattr(desktop_service, 'fetch_page_data', blocked_fetch)
    status, _headers, body = http_request(
        base, '/api/page',
        {'site': 'JableTV', 'base': 'https://jable.tv/latest-updates/', 'page': 1})
    assert status == 200
    data = json_payload(body)
    assert data['blocked'] is True
    assert data['videos'] == [] and data['has_next'] is False and data['error'] == ''

    def error_fetch(browser, url, *, cancel_check=None):
        raise RuntimeError('x' * 500)

    monkeypatch.setattr(desktop_service, 'fetch_page_data', error_fetch)
    status, _headers, body = http_request(
        base, '/api/page',
        {'site': 'JableTV', 'base': 'https://jable.tv/latest-updates/', 'page': 1})
    assert status == 200
    data = json_payload(body)
    assert data['blocked'] is False
    assert data['videos'] == [] and data['has_next'] is False
    assert len(data['error']) == 200

    def data_error_fetch(browser, url, *, cancel_check=None):
        return {'videos': [], 'error': 'boom' * 100}

    monkeypatch.setattr(desktop_service, 'fetch_page_data', data_error_fetch)
    status, _headers, body = http_request(
        base, '/api/page',
        {'site': 'JableTV', 'base': 'https://jable.tv/latest-updates/', 'page': 1})
    assert status == 200
    data = json_payload(body)
    assert len(data['error']) == 200 and data['videos'] == []


def test_categories_route_fallback_and_failure(service_factory, server_factory,
                                               monkeypatch):
    calls = []

    class SuccessBrowser:
        @classmethod
        def fetch_categories(cls, **kwargs):
            calls.append(kwargs)
            return [{
                'name': 'Category', 'url': 'https://jable.tv/cat/',
                'count': 5, 'section': True, 'extra': 'drop',
            }]

    class FallbackBrowser:
        HOMEPAGE_SECTIONS = [('Fallback', 'https://jable.tv/fallback/')]

        @classmethod
        def fetch_categories(cls, **kwargs):
            calls.append(kwargs)
            return []

    class FailingBrowser:
        @classmethod
        def fetch_categories(cls, **kwargs):
            calls.append(kwargs)
            raise RuntimeError('network down')

    fake_sites = {
        'JableTV': {'browser': SuccessBrowser},
        'MissAV': {'browser': SuccessBrowser},
        'SupJav': {'browser': SuccessBrowser},
        'Hanime1': {'browser': FallbackBrowser},
        'Huangguo': {'browser': FailingBrowser},
    }
    monkeypatch.setattr(desktop_service, 'SITES', fake_sites)
    base, _srv, _svc, _mgr = start_api(service_factory, server_factory)

    status, _headers, body = http_request(
        base, '/api/categories', {'site': 'JableTV'})
    assert status == 200
    data = json_payload(body)
    assert data == {
        'site': 'JableTV',
        'categories': [{
            'name': 'Category', 'url': 'https://jable.tv/cat/', 'count': 5,
        }],
        'error': '',
    }
    assert calls[-1] == {}

    for site in ('MissAV', 'SupJav'):
        status, _headers, body = http_request(
            base, '/api/categories', {'site': site})
        assert status == 200
        assert json_payload(body)['error'] == ''
        assert 'lang' in calls[-1]

    status, _headers, body = http_request(
        base, '/api/categories', {'site': 'Hanime1'})
    assert status == 200
    data = json_payload(body)
    assert data['error'] == ''
    assert len(data['categories']) == 1
    assert data['categories'][0]['url'] == 'https://jable.tv/fallback/'
    assert data['categories'][0]['count'] == 0

    status, _headers, body = http_request(
        base, '/api/categories', {'site': 'Huangguo'})
    assert status == 200
    data = json_payload(body)
    assert data['categories'] == []
    assert data['error'] == locales.T('category_load_failed')

    assert http_request(
        base, '/api/categories', {'site': 'Unknown'})[0] == 400
    assert http_request(base, '/api/categories', {})[0] == 400


def test_thumbnail_route_allowlist_jpeg_and_not_found(service_factory,
                                                      server_factory,
                                                      monkeypatch):
    def page_fetch(browser, url, *, cancel_check=None):
        return {'videos': [{
            'url': 'https://jable.tv/videos/v1/',
            'title': 'One',
            'thumbnail': THUMB,
            'duration': '',
        }]}

    monkeypatch.setattr(desktop_service, 'fetch_page_data', page_fetch)
    base, _srv, svc, _mgr = start_api(service_factory, server_factory)
    thumb_calls = []

    cache_flags = []

    def fake_thumbnail(url, site_key='', **kwargs):
        thumb_calls.append((url, site_key))
        cache_flags.append(kwargs.get('cache', True))
        return Image.new('RGB', (8, 6), (255, 0, 0))

    monkeypatch.setattr(
        'uav_downloader.apps.browse._fetch_thumbnail', fake_thumbnail)

    assert http_request(
        base, '/api/thumb', {'url': 'https://not-allowed.example/x.jpg'})[0] == 400
    status, _headers, body = http_request(
        base, '/api/page',
        {'site': 'JableTV', 'base': 'https://jable.tv/latest-updates/', 'page': 1})
    assert status == 200 and THUMB in svc._thumb_allow

    status, headers, body = http_request(
        base, '/api/thumb', {'url': THUMB, 'site': 'JableTV'})
    assert status == 200
    assert headers['Content-Type'] == 'image/jpeg'
    assert headers['Content-Length'] == str(len(body))
    assert headers['X-Content-Type-Options'] == 'nosniff'
    assert "img-src 'self' blob:" in headers['Content-Security-Policy']
    assert "media-src 'self' blob:" in headers['Content-Security-Policy']
    assert body[:2] == b'\xff\xd8'
    with Image.open(io.BytesIO(body)) as image:
        assert image.format == 'JPEG'
        assert image.size == (8, 6)
    assert thumb_calls[-1] == (THUMB, 'JableTV')
    # The desktop UI keeps its own blob cache; the backend PIL cache stays off.
    assert cache_flags == [False]

    missing = 'https://img.example.com/missing.jpg'
    svc._thumb_allow.add(missing)
    monkeypatch.setattr(
        'uav_downloader.apps.browse._fetch_thumbnail',
        lambda url, site_key='', **kwargs: None)
    status, _headers, body = http_request(
        base, '/api/thumb', {'url': missing})
    assert status == 404
    assert json_payload(body) == {'error': 'Thumbnail unavailable'}

    svc._thumb_allow.add('http://user@example.com/x.jpg')
    assert http_request(
        base, '/api/thumb', {'url': 'http://user@example.com/x.jpg'})[0] == 400
    svc._thumb_allow.add('ftp://example.com/x.jpg')
    assert http_request(
        base, '/api/thumb', {'url': 'ftp://example.com/x.jpg'})[0] == 400
    assert http_request(base, '/api/thumb', {})[0] == 400


def test_downloads_add_fake_manager_and_validation(service_factory,
                                                   server_factory):
    base, _srv, _svc, mgr = start_api(service_factory, server_factory)
    status, _headers, body = http_request(
        base, '/api/downloads/add', {
            'urls': [URL, URL, 'https://example.com/nope'],
            'resolution': '720',
            'filename_template': '{code}',
            'start': True,
        })
    assert status == 200
    data = json_payload(body)
    assert data['summary'] == {
        'requested': 3, 'added': 1, 'duplicates': 1,
        'unsupported': 1, 'started': 2,
    }
    assert data['message'] == locales.T(
        'queue_started_summary', added=1, started=2, duplicates=1, unsupported=1)
    add_calls = [call for call in mgr.calls if call[0] == 'add_item']
    assert len(add_calls) == 2
    assert all(call[2] == '等待中' and call[3] == _svc.dest for call in add_calls)
    assert add_calls[0][4]['resolution'] == '720'
    assert add_calls[0][4]['filename_template'] == '{code}'
    enqueue_calls = [call for call in mgr.calls if call[0] == 'enqueue']
    assert enqueue_calls == [
        ('enqueue', URL, _svc.dest, 0),
        ('enqueue', URL, _svc.dest, 0),
    ]
    assert mgr.saved == [str(_svc._csv_path)]
    assert data['downloads']['items'][0]['url'] == URL
    assert data['downloads']['items'][0]['state'] == '等待中'
    assert data['downloads']['save_error'] == ''

    mgr.calls.clear()
    mgr.saved.clear()
    status, _headers, body = http_request(
        base, '/api/downloads/add', {'urls': [URL2], 'start': False})
    assert status == 200
    data = json_payload(body)
    assert data['summary'] == {
        'requested': 1, 'added': 1, 'duplicates': 0,
        'unsupported': 0, 'started': 0,
    }
    assert data['message'] == locales.T(
        'queue_summary', added=1, started=0, duplicates=0, unsupported=0)
    assert not [call for call in mgr.calls if call[0] == 'enqueue']
    assert mgr.saved == [str(_svc._csv_path)]
    assert {item['url'] for item in data['downloads']['items']} == {URL, URL2}

    mgr.save_error = OSError('disk full')
    status, _headers, body = http_request(
        base, '/api/downloads/add', {'urls': [URL3], 'start': False})
    assert status == 200
    assert json_payload(body)['downloads']['save_error'] == 'disk full'
    mgr.save_error = None
    status, _headers, body = http_request(
        base, '/api/downloads/add', {'urls': [URL], 'start': False})
    assert status == 200
    data = json_payload(body)
    assert data['summary']['duplicates'] == 1
    assert data['downloads']['save_error'] == ''

    invalid_payloads = [
        {}, {'urls': []}, {'urls': 'https://jable.tv/videos/x/'},
        {'urls': [123]}, {'urls': ['   ']}, {'urls': ['https://jable.tv/x\n']},
        {'urls': ['x' * 2049]}, {'urls': [URL] * 101},
        {'urls': [URL], 'resolution': '4k'},
        {'urls': [URL], 'resolution': 720},
        {'urls': [URL], 'filename_template': 123},
        {'urls': [URL], 'start': 1},
        {'urls': [URL], 'start': 'yes'},
        {'urls': [URL], 'extra': True},
    ]
    for payload in invalid_payloads:
        status_bad, _, _ = http_request(base, '/api/downloads/add', payload)
        assert status_bad == 400, payload


def test_downloads_add_real_manager_persists_queue_store(tmp_path, server_factory):
    from uav_downloader.apps.browse import DownloadManager
    service = DesktopService(
        dest=str(tmp_path / 'dl'), csv_path=str(tmp_path / 'q.csv'))
    try:
        base, _srv = server_factory(service)
        status, _headers, body = http_request(
            base, '/api/downloads/add', {'urls': [URL], 'start': False})
        assert status == 200
        data = json_payload(body)
        assert data['summary']['added'] == 1
        assert len(data['downloads']['items']) == 1
        item = data['downloads']['items'][0]
        assert item['url'] == URL
        assert item['state'] == '等待中'
        csv_path = tmp_path / 'q.csv'
        assert (tmp_path / 'q.sqlite3').exists()
        restored = DownloadManager()
        restored.load_csv(str(csv_path))
        assert [entry.url for entry in restored.get_items()] == [URL]
    finally:
        service.shutdown()


def test_downloads_action_route(service_factory, server_factory, tmp_path):
    pause_item = FakeItem(URL, state='下載中')
    resume_item = FakeItem(URL2, state='已暫停',
                           dest=str(tmp_path / 'custom'))
    retry_item = FakeItem(URL3, state='未完成')
    retry_item.progress = 55
    retry_item.speed = '1 MB/s'
    retry_item.error = 'boom'
    retry_item.auto_requeues = 2
    retry_item.retry_count = 3
    restart_item = FakeItem(
        'https://jable.tv/videos/restart/', state='下載中')
    restart_item.progress = 50
    local_item = FakeItem(
        'https://jable.tv/videos/local/', state='未完成', local=True)
    remove_item = FakeItem(
        'https://jable.tv/videos/remove/', state='已下載')
    manager = FakeManager([
        pause_item, resume_item, retry_item, restart_item, local_item,
        remove_item,
    ])
    base, _srv, _svc, mgr = start_api(
        service_factory, server_factory, manager=manager)

    for url, action, expected in (
            (URL, 'pause', ('pause', URL)),
            (URL2, 'resume', ('resume', URL2, str(tmp_path / 'custom')))):
        mgr.calls.clear()
        status, _headers, body = http_request(
            base, '/api/downloads/action', {'url': url, 'action': action})
        assert status == 200
        assert json_payload(body)['message'] == ''
        assert expected in mgr.calls
        assert ('save_csv', str(_svc._csv_path)) in mgr.calls

    mgr.calls.clear()
    mgr.restart_result = False
    status, _headers, body = http_request(
        base, '/api/downloads/action', {'url': URL3, 'action': 'retry'})
    assert status == 200
    assert ('restart', URL3, _svc.dest) in mgr.calls
    assert ('enqueue', URL3, _svc.dest, None) in mgr.calls
    assert retry_item.progress == 0
    assert retry_item.speed == ''
    assert retry_item.error == ''
    assert retry_item.auto_requeues == 0
    assert retry_item.retry_count == 0

    mgr.calls.clear()
    mgr.restart_result = True
    status, _headers, body = http_request(
        base, '/api/downloads/action',
        {'url': 'https://jable.tv/videos/restart/', 'action': 'retry'})
    assert status == 200
    assert ('restart', 'https://jable.tv/videos/restart/', _svc.dest) in mgr.calls
    assert not [call for call in mgr.calls if call[0] == 'enqueue']
    assert restart_item.progress == 50

    mgr.calls.clear()
    status, _, _ = http_request(
        base, '/api/downloads/action',
        {'url': 'https://jable.tv/videos/local/', 'action': 'retry'})
    assert status == 400
    assert not [call for call in mgr.calls
                if call[0] in {'restart', 'enqueue'}]

    mgr.calls.clear()
    status, _headers, body = http_request(
        base, '/api/downloads/action',
        {'url': 'https://jable.tv/videos/remove/', 'action': 'remove'})
    assert status == 200
    assert ('remove_item', 'https://jable.tv/videos/remove/') in mgr.calls
    urls = {item['url'] for item in json_payload(body)['downloads']['items']}
    assert 'https://jable.tv/videos/remove/' not in urls

    assert http_request(
        base, '/api/downloads/action',
        {'url': 'https://jable.tv/videos/missing/', 'action': 'pause'})[0] == 404
    assert http_request(
        base, '/api/downloads/action', {'url': URL, 'action': 'explode'})[0] == 400
    assert http_request(
        base, '/api/downloads/action', {'url': 123, 'action': 'pause'})[0] == 400
    assert http_request(
        base, '/api/downloads/action', {'url': URL})[0] == 400


def test_clear_finished_removes_only_terminal(service_factory, server_factory):
    terminal_states = ['已下載', '未偵測到日語語音', '已取消', '網址錯誤']
    active_states = ['下載中', '已暫停', '未完成', '等待中']
    items = []
    for index, state in enumerate(terminal_states + active_states):
        items.append(FakeItem(f'https://jable.tv/videos/item-{index}/',
                              state=state))
    manager = FakeManager(items)
    base, _srv, svc, mgr = start_api(
        service_factory, server_factory, manager=manager)

    status, _headers, body = http_request(
        base, '/api/downloads/clear', {})
    assert status == 200
    data = json_payload(body)
    assert set(data) == {'downloads'}
    remaining = {item['url'] for item in data['downloads']['items']}
    expected_remaining = {
        f'https://jable.tv/videos/item-{len(terminal_states) + i}/'
        for i in range(len(active_states))
    }
    assert remaining == expected_remaining
    removed = {call[1] for call in mgr.calls if call[0] == 'remove_item'}
    assert removed == {
        f'https://jable.tv/videos/item-{i}/'
        for i in range(len(terminal_states))
    }
    assert ('save_csv', str(svc._csv_path)) in mgr.calls


def test_prefs_route_updates_persists_and_rejects_invalid(
        service_factory, server_factory, isolate_prefs, monkeypatch, tmp_path):
    base, _srv, svc, mgr = start_api(service_factory, server_factory)
    new_dest = str(tmp_path / 'newdl')
    status, _headers, body = http_request(
        base, '/api/prefs', {
            'dest': new_dest,
            'lang': 'ja',
            'resolution': '720',
            'max_workers': 8,
            'concurrency': 4,
        })
    assert status == 200
    data = json_payload(body)
    assert set(data) == {'prefs', 'lang', 'downloads'}
    assert data['lang'] == 'ja'
    assert locales.get_lang() == 'ja'
    assert data['prefs'] == expected_prefs(
        new_dest, resolution='720', max_workers=8, concurrency=4)
    assert_pref_types(data['prefs'])
    assert svc.dest == new_dest
    assert mgr.max_concurrent == 4
    assert data['downloads']['dest'] == new_dest
    calls = isolate_prefs.calls
    assert ('dest', new_dest) in calls
    assert ('resolution', '720') in calls
    assert ('max_workers', 8) in calls
    assert ('concurrency', 4) in calls
    assert ('ui_lang', 'ja') in calls
    assert '720' in isolate_prefs.sites_calls

    status, _headers, body = http_request(
        base, '/api/prefs', {'resolution': '360'})
    assert status == 200
    data = json_payload(body)
    assert data['prefs']['resolution'] == '360'
    assert data['prefs']['dest'] == new_dest
    assert data['prefs']['max_workers'] == 8
    assert data['prefs']['concurrency'] == 4
    assert data['lang'] == 'ja'

    snapshot_state = dict(isolate_prefs.state)
    snapshot_lang = locales.get_lang()
    snapshot_concurrency = mgr.max_concurrent
    invalid_patches = [
        {},
        {'extra': 1},
        {'dest': ''},
        {'dest': '   '},
        {'dest': 123},
        {'dest': 'a' * 2049},
        {'dest': 'bad\npath'},
        {'resolution': '4k'},
        {'resolution': 720},
        {'max_workers': True},
        {'max_workers': '4'},
        {'max_workers': 0},
        {'max_workers': 17},
        {'concurrency': True},
        {'concurrency': 0},
        {'concurrency': 33},
        {'concurrency': '2'},
        {'fast_engine': 1},
        {'fast_engine': 'yes'},
        {'fast_engine': None},
        {'fast_connections': True},
        {'fast_connections': 3},
        {'fast_connections': 65},
        {'fast_connections': '24'},
        {'dest': str(tmp_path / 'never'), 'fast_engine': 1},
        {'lang': 'fr'},
        {'lang': 123},
        {'dest': str(tmp_path / 'never'), 'lang': 'fr'},
        {'dest': 'new', 'extra': 2},
    ]
    for patch in invalid_patches:
        status_bad, _, _ = http_request(base, '/api/prefs', patch)
        assert status_bad == 400, patch
        assert isolate_prefs.state == snapshot_state
        assert locales.get_lang() == snapshot_lang
        assert mgr.max_concurrent == snapshot_concurrency

    def failing_setter(value):
        raise TypeError('cannot persist')

    monkeypatch.setattr(config, 'set_download_directory', failing_setter)
    status_bad, _, _ = http_request(
        base, '/api/prefs', {'dest': str(tmp_path / 'failing')})
    assert status_bad == 400
    assert svc.dest == new_dest


def test_service_constructor_prefs_language_and_shutdown(service_factory,
                                                         isolate_prefs,
                                                         monkeypatch, tmp_path):
    isolate_prefs.state.update({
        'ui_lang': 'invalid-code',
        'dest': str(tmp_path / 'stored-dl'),
        'resolution': '480',
        'max_workers': 6,
        'concurrency': 3,
        'filename_template': '{code}',
        'speed_limit': 2.5,
        'theme': 'dark',
        'subtitle': 'ja',
        'recognition_quality': 'fast',
        'filename_mode': 'code-only',
        'auto_retry_count': 5,
        'minimum_free_gb': 12.5,
        'notify_on_complete': False,
        'proxy_url': 'socks5://127.0.0.1:1080',
        'proxy_mode': 'manual',
    })
    calls = isolate_prefs.calls
    calls.clear()
    isolate_prefs.sites_calls.clear()
    svc, mgr = service_factory(manager=FakeManager(), dest='')
    assert svc.dest == str(tmp_path / 'stored-dl')
    assert locales.get_lang() == 'en'
    assert svc.prefs() == expected_prefs(
        str(tmp_path / 'stored-dl'),
        resolution='480',
        max_workers=6,
        concurrency=3,
        filename_template='{code}',
        speed_limit_mbps=2.5,
        theme='dark',
        subtitle='ja',
        recognition_quality='fast',
        filename_mode='code-only',
        auto_retry_count=5,
        minimum_free_gb=12.5,
        notify_on_complete=False,
        proxy_url='socks5://127.0.0.1:1080',
        proxy_mode='manual',
    )
    assert_pref_types(svc.prefs())
    assert '480' in isolate_prefs.sites_calls
    assert ('limit', 2.5) in isolate_prefs.sites_calls
    assert svc._csv_path == str(tmp_path / 'q.csv')

    svc.shutdown()
    assert ('save_csv', str(tmp_path / 'q.csv')) in mgr.calls
    assert ('cancel_all', False) in mgr.calls

    mgr.calls.clear()
    mgr.save_error = OSError('readonly')
    svc.shutdown()
    assert ('cancel_all', False) in mgr.calls

    explicit, _mgr2 = service_factory(manager=FakeManager(),
                                      dest=str(tmp_path / 'explicit'))
    assert explicit.dest == str(tmp_path / 'explicit')

def test_prefs_new_keys_accept_persist_and_types(
        service_factory, server_factory, isolate_prefs):
    base, _srv, _svc, _mgr = start_api(service_factory, server_factory)
    calls = isolate_prefs.calls
    isolate_prefs.sites_calls.clear()
    state = isolate_prefs.state

    status, _headers, body = http_request(
        base, '/api/prefs', {
            'theme': 'dark',
            'subtitle': 'ja',
            'recognition_quality': 'fast',
            'filename_mode': 'code-only',
            'filename_template': '{code} - {site}',
            'speed_limit_mbps': 4.5,
            'auto_retry_count': 5,
            'minimum_free_gb': 12.5,
            'notify_on_complete': False,
        })
    assert status == 200
    prefs = json_payload(body)['prefs']
    assert_pref_types(prefs)
    assert prefs == expected_prefs(
        prefs['dest'],
        theme='dark',
        subtitle='ja',
        recognition_quality='fast',
        filename_mode='code-only',
        filename_template='{code} - {site}',
        speed_limit_mbps=4.5,
        auto_retry_count=5,
        minimum_free_gb=12.5,
        notify_on_complete=False,
    )
    assert ('theme', 'dark') in calls
    assert ('subtitle', 'ja') in calls
    assert ('recognition_quality', 'fast') in calls
    assert ('filename_mode', 'code-only') in calls
    assert ('filename_template', '{code} - {site}') in calls
    assert ('speed_limit_mbps', 4.5) in calls
    assert ('auto_retry_count', 5) in calls
    assert ('minimum_free_gb', 12.5) in calls
    assert ('notify_on_complete', False) in calls
    assert ('limit', 4.5) in isolate_prefs.sites_calls

    status, _headers, body = http_request(
        base, '/api/prefs', {'filename_template': ''})
    assert status == 200
    assert json_payload(body)['prefs']['filename_template'] == '{title}'
    assert ('filename_template', '') in calls

    status, _headers, body = http_request(
        base, '/api/prefs', {'speed_limit_mbps': 0})
    assert status == 200
    data = json_payload(body)
    assert data['prefs']['speed_limit_mbps'] == 0.0
    assert isinstance(data['prefs']['speed_limit_mbps'], float)
    assert ('limit', 0.0) in isolate_prefs.sites_calls

    status, _headers, body = http_request(
        base, '/api/prefs', {'proxy_url': 'socks5://127.0.0.1:1080'})
    assert status == 200
    prefs = json_payload(body)['prefs']
    assert prefs['proxy_url'] == 'socks5://127.0.0.1:1080'
    assert prefs['proxy_mode'] == 'manual'
    assert prefs['system_proxy_status'] == ''
    assert prefs['system_proxy_url'] == ''
    assert ('proxy_url', 'socks5://127.0.0.1:1080') in calls

    state['system_proxy_url'] = 'http://127.0.0.1:7890'
    state['system_proxy_status'] = 'detected'
    status, _headers, body = http_request(
        base, '/api/prefs', {'proxy_mode': 'system'})
    assert status == 200
    prefs = json_payload(body)['prefs']
    assert prefs['proxy_mode'] == 'system'
    assert prefs['system_proxy_url'] == 'http://127.0.0.1:7890'
    assert prefs['system_proxy_status'] == 'detected'
    assert ('proxy_mode', 'system') in calls

    status, _headers, body = http_request(
        base, '/api/prefs', {'proxy_url': ''})
    assert status == 200
    prefs = json_payload(body)['prefs']
    assert prefs['proxy_url'] == ''
    assert prefs['proxy_mode'] == 'direct'
    assert prefs['system_proxy_status'] == ''
    assert prefs['system_proxy_url'] == ''
    assert ('proxy_url', '') in calls

    status, _headers, body = http_request(
        base, '/api/prefs', {'notify_on_complete': True})
    assert status == 200
    prefs = json_payload(body)['prefs']
    assert prefs['notify_on_complete'] is True
    assert isinstance(prefs['notify_on_complete'], bool)


def test_prefs_fast_engine_accepts_updates_and_types(
        service_factory, server_factory, isolate_prefs):
    base, _srv, _svc, _mgr = start_api(service_factory, server_factory)
    calls = isolate_prefs.calls
    state = isolate_prefs.state

    status, _headers, body = http_request(
        base, '/api/prefs', {'fast_engine': False, 'fast_connections': 64})
    assert status == 200
    prefs = json_payload(body)['prefs']
    assert_pref_types(prefs)
    assert prefs['fast_engine'] is False
    assert prefs['fast_connections'] == 64
    assert prefs == expected_prefs(
        prefs['dest'], fast_engine=False, fast_connections=64)
    assert state['fast_engine'] is False
    assert state['fast_connections'] == 64
    assert ('fast_engine', False) in calls
    assert ('fast_connections', 64) in calls

    status, _headers, body = http_request(
        base, '/api/prefs', {'fast_connections': 4})
    assert status == 200
    prefs = json_payload(body)['prefs']
    assert prefs['fast_connections'] == 4
    assert isinstance(prefs['fast_connections'], int)
    assert not isinstance(prefs['fast_connections'], bool)
    assert prefs['fast_engine'] is False
    assert state['fast_connections'] == 4
    assert ('fast_connections', 4) in calls

    status, _headers, body = http_request(
        base, '/api/prefs', {'fast_engine': True})
    assert status == 200
    prefs = json_payload(body)['prefs']
    assert prefs['fast_engine'] is True
    assert isinstance(prefs['fast_engine'], bool)
    assert ('fast_engine', True) in calls


def test_prefs_new_keys_reject_invalid_without_partial_apply(
        service_factory, server_factory, isolate_prefs, tmp_path):
    base, _srv, svc, _mgr = start_api(service_factory, server_factory)
    state = isolate_prefs.state
    snapshot_state = dict(state)
    snapshot_dest = svc.dest
    snapshot_lang = locales.get_lang()
    invalid_patches = [
        {'theme': 'blue'},
        {'theme': 1},
        {'subtitle': 'xx'},
        {'subtitle': None},
        {'recognition_quality': 'ultra'},
        {'filename_mode': 'weird'},
        {'filename_mode': 1},
        {'filename_template': 'bad/tpl{title}'},
        {'filename_template': 'a\\\\b'},
        {'filename_template': 'x' * 161},
        {'filename_template': 123},
        {'speed_limit_mbps': -1},
        {'speed_limit_mbps': 1e9},
        {'speed_limit_mbps': True},
        {'speed_limit_mbps': 'fast'},
        {'speed_limit_mbps': float('nan')},
        {'speed_limit_mbps': float('inf')},
        {'auto_retry_count': 11},
        {'auto_retry_count': -1},
        {'auto_retry_count': True},
        {'auto_retry_count': 2.5},
        {'minimum_free_gb': -0.5},
        {'minimum_free_gb': 2000},
        {'minimum_free_gb': 'x'},
        {'minimum_free_gb': False},
        {'minimum_free_gb': float('nan')},
        {'notify_on_complete': 'yes'},
        {'notify_on_complete': 1},
        {'notify_on_complete': None},
        {'proxy_url': 'http://bad host:1'},
        {'proxy_url': 'socks5://'},
        {'proxy_url': 123},
        {'proxy_url': 'x' * 513},
        {'proxy_url': 'http://example.com\n'},
        {'proxy_mode': 'weird'},
        {'proxy_mode': 1},
        {'fast_engine': 1},
        {'fast_engine': 'yes'},
        {'fast_engine': None},
        {'fast_connections': True},
        {'fast_connections': 3},
        {'fast_connections': 65},
        {'fast_connections': '24'},
        {'dest': str(tmp_path / 'never'), 'fast_engine': 1},
        {'dest': str(tmp_path / 'never'), 'theme': 'blue'},
        {'proxy_mode': 'system', 'proxy_url': 'bad url'},
        {'proxy_url': 'bad url', 'dest': str(tmp_path / 'never')},
        {'theme': 'dark', 'speed_limit_mbps': -1},
        {'dest': str(tmp_path / 'never'), 'extra': 1},
    ]
    for patch in invalid_patches:
        status_bad, _, _ = http_request(base, '/api/prefs', patch)
        assert status_bad == 400, patch
        assert state == snapshot_state, patch
        assert svc.dest == snapshot_dest, patch
        assert locales.get_lang() == snapshot_lang, patch


def test_prefs_and_cf_fallback_on_getter_errors(service_factory, monkeypatch):
    svc, _mgr = service_factory()

    def boom(*_args, **_kwargs):
        raise RuntimeError('broken prefs')

    for name in (
            'get_resolution_pref', 'get_max_workers_per_video',
            'get_download_concurrency', 'get_filename_template', 'get_theme',
            'get_subtitle_pref', 'get_recognition_quality', 'get_filename_mode',
            'get_speed_limit_mbps', 'get_auto_retry_count',
            'get_minimum_free_gb', 'get_notify_on_complete', 'get_proxy_url',
            'get_proxy_mode', 'get_fast_engine', 'get_fast_connections',
            'cf_override_hosts'):
        monkeypatch.setattr(config, name, boom)
    prefs = svc.prefs()
    assert_pref_types(prefs)
    assert prefs == expected_prefs(
        svc.dest,
        max_workers=int(config.DEFAULT_MAX_WORKERS_PER_VIDEO))
    assert svc.cf_hosts() == {'hosts': []}


def test_cf_routes_contract_and_validation(
        service_factory, server_factory, isolate_prefs):
    base, _srv, _svc, _mgr = start_api(service_factory, server_factory)
    calls = isolate_prefs.calls
    cf_overrides = isolate_prefs.state['cf_overrides']

    assert http_request(base, '/api/cf', {}, auth=False)[0] == 401
    status, _headers, body = http_request(base, '/api/cf', {})
    assert status == 200
    assert json_payload(body) == {'hosts': []}

    status, _headers, body = http_request(
        base, '/api/cf/save', {
            'host': ' Example.COM:443 ',
            'cookie': 'cf_clearance=abc123',
            'ua': 'Mozilla/5.0',
        })
    assert status == 200
    assert json_payload(body) == {'hosts': ['example.com']}
    assert ('cf_save', 'example.com', 'cf_clearance=abc123',
            'Mozilla/5.0') in calls
    assert cf_overrides == {
        'example.com': {'cookie': 'abc123', 'ua': 'Mozilla/5.0'},
    }

    status, _headers, body = http_request(base, '/api/cf', {})
    assert status == 200
    assert json_payload(body) == {'hosts': ['example.com']}

    status, _headers, body = http_request(
        base, '/api/cf/get', {'host': 'EXAMPLE.COM:443'})
    assert status == 200
    assert json_payload(body) == {
        'host': 'example.com',
        'cookie': 'abc123',
        'ua': 'Mozilla/5.0',
        'hosts': ['example.com'],
    }

    status, _headers, body = http_request(
        base, '/api/cf/get', {'host': 'unknown.example.'})
    assert status == 200
    assert json_payload(body) == {
        'host': 'unknown.example',
        'cookie': '',
        'ua': '',
        'hosts': ['example.com'],
    }

    for bad_host in ('', '   ', 123, None, 'bad\nhost', 'x' * 254):
        status, _, _ = http_request(
            base, '/api/cf/get', {'host': bad_host})
        assert status == 400, bad_host
        status, _, _ = http_request(
            base, '/api/cf/clear', {'host': bad_host})
        assert status == 400, bad_host

    status, _headers, body = http_request(
        base, '/api/cf/clear', {'host': 'EXAMPLE.COM'})
    assert status == 200
    assert json_payload(body) == {'hosts': []}
    assert ('cf_clear', 'example.com') in calls
    assert cf_overrides == {}

    status, _headers, body = http_request(
        base, '/api/cf/get', {'host': 'example.com'})
    assert status == 200
    assert json_payload(body)['cookie'] == ''
    assert json_payload(body)['ua'] == ''

    invalid_requests = [
        ('/api/cf', {'extra': 1}),
        ('/api/cf/get', {}),
        ('/api/cf/get', {'host': 'a.com', 'extra': 1}),
        ('/api/cf/save', {'host': 'a.com', 'cookie': 'x'}),
        ('/api/cf/save', {'host': 'a.com', 'ua': 'x'}),
        ('/api/cf/save', {
            'host': 'a.com', 'cookie': 'x', 'ua': 'y', 'extra': 1}),
        ('/api/cf/save', {'host': '   ', 'cookie': 'x', 'ua': 'y'}),
        ('/api/cf/save', {'host': 'a.com', 'cookie': 123, 'ua': 'y'}),
        ('/api/cf/save', {'host': 'a.com', 'cookie': 'x', 'ua': 123}),
        ('/api/cf/save', {
            'host': 'a.com', 'cookie': 'x' * 4097, 'ua': 'y'}),
        ('/api/cf/save', {
            'host': 'a.com', 'cookie': 'x', 'ua': 'y' * 1025}),
        ('/api/cf/save', {
            'host': 'a.com', 'cookie': 'bad\ncookie', 'ua': 'y'}),
        ('/api/cf/save', {
            'host': 'a.com', 'cookie': 'x', 'ua': 'bad\nua'}),
        ('/api/cf/clear', {}),
        ('/api/cf/clear', {'host': ''}),
    ]
    for path, payload in invalid_requests:
        status, _, _ = http_request(base, path, payload)
        assert status == 400, (path, payload)
    assert cf_overrides == {}


def test_downloads_snapshot_registers_thumbnail_allowlist(
        service_factory, server_factory, monkeypatch):
    manager = FakeManager([
        FakeItem(URL, state='等待中', thumbnail=THUMB),
        FakeItem(URL2, state='已下載', thumbnail=''),
    ])
    svc, _mgr = service_factory(manager=manager)
    assert THUMB not in svc._thumb_allow
    base, _srv = server_factory(svc)

    status, _headers, body = http_request(base, '/api/downloads', {})
    assert status == 200
    assert THUMB in svc._thumb_allow
    rows = {row['url']: row for row in json_payload(body)['items']}
    assert rows[URL]['thumbnail'] == THUMB
    assert rows[URL2]['thumbnail'] == ''

    calls = []

    def fake_thumbnail(url, site_key='', **kwargs):
        calls.append((url, site_key))
        return Image.new('RGB', (4, 4), (0, 255, 0))

    monkeypatch.setattr(
        'uav_downloader.apps.browse._fetch_thumbnail', fake_thumbnail)
    status, headers, body = http_request(
        base, '/api/thumb', {'url': THUMB, 'site': 'JableTV'})
    assert status == 200
    assert headers['Content-Type'] == 'image/jpeg'
    assert body[:2] == b'\xff\xd8'
    assert calls == [(THUMB, 'JableTV')]


def test_downloads_start_all_route(service_factory, server_factory, tmp_path):
    custom_dest = str(tmp_path / 'custom')
    items = [
        FakeItem('https://jable.tv/videos/done/', state='已下載'),
        FakeItem('https://jable.tv/videos/noja/', state='未偵測到日語語音'),
        FakeItem('https://jable.tv/videos/active/', state='下載中'),
        FakeItem('https://jable.tv/videos/prep/', state='準備中'),
        FakeItem('https://jable.tv/videos/queued/', state='等待中'),
        FakeItem('https://jable.tv/videos/failed/', state='未完成',
                 dest=custom_dest),
        FakeItem('https://jable.tv/videos/blocked/', state='封鎖/解析失敗'),
        FakeItem('https://jable.tv/videos/paused/', state='已暫停'),
        FakeItem('https://jable.tv/videos/local/', state='未完成', local=True),
    ]
    manager = FakeManager(items)
    base, _srv, svc, mgr = start_api(
        service_factory, server_factory, manager=manager)

    status, _headers, body = http_request(
        base, '/api/downloads/start_all', {})
    assert status == 200
    data = json_payload(body)
    assert set(data) == {'downloads', 'started'}
    assert data['started'] == 4
    assert [call for call in mgr.calls if call[0] == 'enqueue'] == [
        ('enqueue', 'https://jable.tv/videos/queued/', svc.dest, 0.0),
        ('enqueue', 'https://jable.tv/videos/failed/', custom_dest, 0.0),
        ('enqueue', 'https://jable.tv/videos/blocked/', svc.dest, 0.0),
        ('enqueue', 'https://jable.tv/videos/paused/', svc.dest, 0.0),
    ]
    assert ('save_csv', str(svc._csv_path)) in mgr.calls
    assert any(row['url'] == 'https://jable.tv/videos/paused/'
               for row in data['downloads']['items'])
    assert http_request(
        base, '/api/downloads/start_all', {'extra': 1})[0] == 400


def test_downloads_pause_all_route(service_factory, server_factory):
    manager = FakeManager([FakeItem(URL, state='下載中')])
    base, _srv, svc, mgr = start_api(
        service_factory, server_factory, manager=manager)
    status, _headers, body = http_request(
        base, '/api/downloads/pause_all', {})
    assert status == 200
    data = json_payload(body)
    assert set(data) == {'downloads', 'count'}
    assert data['count'] == 2
    assert ('pause_all',) in mgr.calls
    assert ('save_csv', str(svc._csv_path)) in mgr.calls

    mgr.pause_all_result = 0
    status, _headers, body = http_request(
        base, '/api/downloads/pause_all', {})
    assert status == 200
    assert json_payload(body)['count'] == 0


def test_downloads_cancel_all_route(service_factory, server_factory):
    base, _srv, svc, mgr = start_api(service_factory, server_factory)
    status, _headers, body = http_request(
        base, '/api/downloads/cancel_all', {})
    assert status == 200
    data = json_payload(body)
    assert set(data) == {'downloads'}
    assert ('cancel_all', True) in mgr.calls
    assert ('save_csv', str(svc._csv_path)) in mgr.calls


def test_downloads_clear_all_route(service_factory, server_factory):
    manager = FakeManager([
        FakeItem(URL, state='下載中'),
        FakeItem(URL2, state='已下載'),
    ])
    base, _srv, svc, mgr = start_api(
        service_factory, server_factory, manager=manager)
    status, _headers, body = http_request(
        base, '/api/downloads/clear_all', {})
    assert status == 200
    data = json_payload(body)
    assert set(data) == {'downloads'}
    assert data['downloads']['items'] == []
    assert data['downloads']['total'] == 0
    assert ('clear_all',) in mgr.calls
    assert ('save_csv', str(svc._csv_path)) in mgr.calls


def test_downloads_export_route(service_factory, server_factory):
    item = FakeItem(URL, state='等待中')
    manager = FakeManager([item])
    base, _srv, _svc, _mgr = start_api(
        service_factory, server_factory, manager=manager)
    status, _headers, body = http_request(
        base, '/api/downloads/export', {})
    assert status == 200
    data = json_payload(body)
    assert set(data) == {'filename', 'content'}
    assert data['filename'] == 'uav-downloads.csv'
    rows = list(csv.DictReader(io.StringIO(data['content'])))
    assert len(rows) == 1
    assert rows[0]['url'] == URL
    assert rows[0]['name'] == item.name
    assert rows[0]['state'] == '等待中'
    for field in ('job_id', 'url', 'name', 'site', 'destination'):
        assert field in rows[0]


def test_downloads_export_route_real_manager(tmp_path, server_factory):
    service = DesktopService(
        dest=str(tmp_path / 'dl'), csv_path=str(tmp_path / 'q.csv'))
    try:
        base, _srv = server_factory(service)
        status, _headers, _body = http_request(
            base, '/api/downloads/add', {'urls': [URL], 'start': False})
        assert status == 200
        status, _headers, body = http_request(
            base, '/api/downloads/export', {})
        assert status == 200
        data = json_payload(body)
        assert data['filename'] == 'uav-downloads.csv'
        rows = list(csv.DictReader(io.StringIO(data['content'])))
        assert len(rows) == 1
        assert rows[0]['url'] == URL
    finally:
        service.shutdown()


def test_downloads_import_text_route(service_factory, server_factory):
    manager = FakeManager([FakeItem(URL, state='等待中')])
    base, _srv, svc, mgr = start_api(
        service_factory, server_factory, manager=manager)
    text = f'{URL2}\n{URL3}\nhttps://example.com/nope\n{URL}'
    status, _headers, body = http_request(
        base, '/api/downloads/import_text', {'text': text})
    assert status == 200
    data = json_payload(body)
    assert set(data) == {'summary', 'message', 'downloads'}
    assert data['summary'] == {
        'requested': 4, 'added': 2, 'duplicates': 1, 'unsupported': 1,
    }
    assert data['message'] == locales.T(
        'import_complete', added=2, duplicates=1, unsupported=1)
    add_calls = [call for call in mgr.calls if call[0] == 'add_item']
    assert [call[1] for call in add_calls] == [URL2, URL3]
    for call in add_calls:
        assert call[2] == '等待中'
        assert call[3] == svc.dest
        assert call[4]['resolution'] == 'highest'
        assert call[4]['filename_template'] == '{title}'
        assert call[4]['site'] == 'JableTV'
    assert not [call for call in mgr.calls if call[0] == 'enqueue']
    assert ('save_csv', str(svc._csv_path)) in mgr.calls
    assert {row['url'] for row in data['downloads']['items']} == {
        URL, URL2, URL3}

    mgr.calls.clear()
    status, _headers, body = http_request(
        base, '/api/downloads/import_text',
        {'text': 'https://example.com/nope'})
    assert status == 200
    assert json_payload(body)['summary'] == {
        'requested': 1, 'added': 0, 'duplicates': 0, 'unsupported': 1,
    }
    status, _headers, body = http_request(
        base, '/api/downloads/import_text', {'text': ''})
    assert status == 200
    assert json_payload(body)['summary'] == {
        'requested': 0, 'added': 0, 'duplicates': 0, 'unsupported': 0,
    }

    for payload in ({'text': 123}, {'text': None}, {}):
        status_bad, _, _ = http_request(
            base, '/api/downloads/import_text', payload)
        assert status_bad == 400, payload
    assert http_request(
        base, '/api/downloads/import_text',
        {'text': 'x', 'extra': 1})[0] == 400


def test_downloads_import_file_route(service_factory, server_factory,
                                      tmp_path):
    file_path = tmp_path / 'urls.txt'
    file_path.write_text(
        f'{URL2}\n{URL3}\nhttps://example.com/nope\n{URL}\n',
        encoding='utf-8')
    manager = FakeManager([FakeItem(URL, state='等待中')])
    base, _srv, svc, mgr = start_api(
        service_factory, server_factory, manager=manager)
    status, _headers, body = http_request(
        base, '/api/downloads/import_file', {'path': str(file_path)})
    assert status == 200
    data = json_payload(body)
    assert data['summary'] == {
        'requested': 4, 'added': 2, 'duplicates': 1, 'unsupported': 1,
    }
    assert data['message'] == locales.T(
        'import_complete', added=2, duplicates=1, unsupported=1)
    add_calls = [call for call in mgr.calls if call[0] == 'add_item']
    assert [call[1] for call in add_calls] == [URL2, URL3]
    assert not [call for call in mgr.calls if call[0] == 'enqueue']
    assert ('save_csv', str(svc._csv_path)) in mgr.calls

    missing = str(tmp_path / 'missing.txt')
    for path in (missing, str(tmp_path), '', 123, None, 'bad\npath',
                 'x' * 4097):
        status_bad, _, _ = http_request(
            base, '/api/downloads/import_file', {'path': path})
        assert status_bad == 400, path
    assert http_request(base, '/api/downloads/import_file', {})[0] == 400
    assert http_request(
        base, '/api/downloads/import_file',
        {'path': str(file_path), 'extra': 1})[0] == 400

    bad_file = tmp_path / 'bad.txt'
    bad_file.write_bytes(b'\xff\xfe\xff')
    assert http_request(
        base, '/api/downloads/import_file',
        {'path': str(bad_file)})[0] == 400


def test_downloads_local_subtitles_route(service_factory, server_factory,
                                          monkeypatch, tmp_path):
    base, _srv, _svc, mgr = start_api(service_factory, server_factory)
    path_a = str(tmp_path / 'a.mp4')
    path_b = str(tmp_path / 'b.mkv')

    monkeypatch.setattr(config, 'get_subtitle_pref', lambda: 'none')
    status, _headers, body = http_request(
        base, '/api/downloads/local_subtitles', {'paths': [path_a]})
    assert status == 200
    data = json_payload(body)
    assert set(data) == {'added', 'message', 'downloads'}
    assert data['added'] == 0
    assert data['message'] == locales.T('subtitle_local_need_mode')
    assert not [call for call in mgr.calls
                if call[0] == 'enqueue_local_subtitles']

    monkeypatch.setattr(config, 'get_subtitle_pref', lambda: 'ja')
    mgr.calls.clear()
    status, _headers, body = http_request(
        base, '/api/downloads/local_subtitles',
        {'paths': [path_a, path_b]})
    assert status == 200
    data = json_payload(body)
    assert data['added'] == 2
    assert data['message'] == locales.T('subtitle_local_added', n=2)
    local_calls = [call for call in mgr.calls
                   if call[0] == 'enqueue_local_subtitles']
    assert local_calls == [
        ('enqueue_local_subtitles', path_a, 'ja'),
        ('enqueue_local_subtitles', path_b, 'ja'),
    ]

    mgr.calls.clear()
    mgr.enqueue_local_result = False
    status, _headers, body = http_request(
        base, '/api/downloads/local_subtitles', {'paths': [path_a]})
    assert status == 200
    data = json_payload(body)
    assert data['added'] == 0
    assert data['message'] == locales.T('subtitle_local_added', n=0)

    invalid_payloads = [
        {},
        {'paths': []},
        {'paths': path_a},
        {'paths': [123]},
        {'paths': [None]},
        {'paths': ['']},
        {'paths': ['bad\npath']},
        {'paths': ['x' * 4097]},
        {'paths': [path_a] * 101},
        {'paths': [path_a], 'extra': 1},
    ]
    for payload in invalid_payloads:
        status_bad, _, _ = http_request(
            base, '/api/downloads/local_subtitles', payload)
        assert status_bad == 400, payload


SPEEDTEST_ORDER = ['JableTV', 'MissAV', 'SupJav', 'Hanime1', 'Huangguo']
SPEEDTEST_TARGET_URLS = {
    'https://jable.tv/': 'JableTV',
    'https://missav.ai/': 'MissAV',
    'https://supjav.com/': 'SupJav',
    'https://hanime1.me/': 'Hanime1',
    'https://huangguoai.com/': 'Huangguo',
}


def test_speedtest_route_contract_and_order(
        service_factory, server_factory, monkeypatch):
    fake_by_site = {
        'JableTV': {'ok': True, 'latency_ms': 123, 'status': 200, 'error': ''},
        'MissAV': {'ok': True, 'latency_ms': 456, 'status': 403, 'error': ''},
        'SupJav': {'ok': False, 'latency_ms': None, 'status': None,
                   'error': 'timeout'},
        'Hanime1': {'ok': True, 'latency_ms': 0, 'status': 502, 'error': ''},
        'Huangguo': {'ok': False, 'latency_ms': None, 'status': None,
                     'error': 'unreachable'},
    }
    probed = []

    def fake_probe(url, timeout=desktop_service.SPEEDTEST_TIMEOUT):
        probed.append(url)
        site = SPEEDTEST_TARGET_URLS[url]
        return dict(fake_by_site[site])

    monkeypatch.setattr(
        desktop_service, '_probe_site_latency', fake_probe)
    base, _srv, _svc, _mgr = start_api(service_factory, server_factory)

    status, _headers, body = http_request(base, '/api/speedtest', {})
    assert status == 200
    data = json_payload(body)
    assert set(data) == {'results', 'checked_at'}
    assert isinstance(data['checked_at'], float) and data['checked_at'] > 0
    assert len(data['results']) == 5
    assert [row['site'] for row in data['results']] == SPEEDTEST_ORDER
    assert sorted(probed) == sorted(SPEEDTEST_TARGET_URLS)
    for row in data['results']:
        assert set(row) == {'site', 'ok', 'latency_ms', 'status', 'error'}
        assert isinstance(row['site'], str)
        assert isinstance(row['ok'], bool)
        assert row['latency_ms'] is None or (
            isinstance(row['latency_ms'], int) and
            not isinstance(row['latency_ms'], bool))
        assert row['status'] is None or (
            isinstance(row['status'], int) and
            not isinstance(row['status'], bool))
        assert isinstance(row['error'], str)
        expected = fake_by_site[row['site']]
        assert row['ok'] is expected['ok']
        assert row['latency_ms'] == expected['latency_ms']
        assert row['status'] == expected['status']
        assert row['error'] == expected['error']


def test_speedtest_route_validation(service_factory, server_factory,
                                    monkeypatch):
    monkeypatch.setattr(
        desktop_service, '_probe_site_latency',
        lambda url, timeout=desktop_service.SPEEDTEST_TIMEOUT: {
            'ok': True, 'latency_ms': 1, 'status': 200, 'error': ''})
    base, _srv, _svc, _mgr = start_api(service_factory, server_factory)

    assert http_request(base, '/api/speedtest', {}, auth=False)[0] == 401
    assert http_request(base, '/api/speedtest', {'extra': 1})[0] == 400
    status_get, _headers, _body = http_request(
        base, '/api/speedtest', auth=True)
    assert status_get != 200
    assert status_get in {401, 404}


def test_speedtest_runs_probes_in_parallel(service_factory, monkeypatch):
    probed = []
    probed_lock = threading.Lock()

    def slow_probe(url, timeout=desktop_service.SPEEDTEST_TIMEOUT):
        time.sleep(0.25)
        with probed_lock:
            probed.append(url)
        return {'ok': True, 'latency_ms': 250, 'status': 200, 'error': ''}

    monkeypatch.setattr(
        desktop_service, '_probe_site_latency', slow_probe)
    svc, _mgr = service_factory()
    started = time.perf_counter()
    data = svc.speedtest()
    elapsed = time.perf_counter() - started
    assert elapsed < 1.0, elapsed
    assert sorted(probed) == sorted(SPEEDTEST_TARGET_URLS)
    assert [row['site'] for row in data['results']] == SPEEDTEST_ORDER
    assert all(row['ok'] is True for row in data['results'])


def test_speedtest_isolates_unexpected_probe_exception(
        service_factory, monkeypatch):
    def flaky_probe(url, timeout=desktop_service.SPEEDTEST_TIMEOUT):
        if url == 'https://missav.ai/':
            raise RuntimeError('boom')
        return {'ok': True, 'latency_ms': 42, 'status': 200, 'error': ''}

    monkeypatch.setattr(
        desktop_service, '_probe_site_latency', flaky_probe)
    svc, _mgr = service_factory()
    data = svc.speedtest()
    by_site = {row['site']: row for row in data['results']}
    assert by_site['MissAV'] == {
        'site': 'MissAV', 'ok': False, 'latency_ms': None,
        'status': None, 'error': 'unreachable',
    }
    for site in ('JableTV', 'SupJav', 'Hanime1', 'Huangguo'):
        assert by_site[site]['ok'] is True
        assert by_site[site]['latency_ms'] == 42
        assert by_site[site]['error'] == ''


def test_probe_site_latency_success_headers_proxy_and_close(monkeypatch):
    calls = []

    class FakeResponse:
        def __init__(self, status_code=200):
            self.status_code = status_code
            self.closed = False

        def close(self):
            self.closed = True

    class FakeSession:
        def __init__(self, response):
            self.response = response
            self.closed = False

        def get(self, url, **kwargs):
            calls.append((url, kwargs))
            return self.response

        def close(self):
            self.closed = True

    proxy_kwargs = {'proxies': {'http': 'http://127.0.0.1:7890',
                                'https': 'http://127.0.0.1:7890'}}
    monkeypatch.setattr(
        config, 'proxy_request_kwargs', lambda: dict(proxy_kwargs))

    response = FakeResponse(403)
    session = FakeSession(response)
    monkeypatch.setattr(
        desktop_service, '_speedtest_session', lambda: (session, False))
    result = desktop_service._probe_site_latency('https://jable.tv/')
    assert result['ok'] is True
    assert isinstance(result['latency_ms'], int) and result['latency_ms'] >= 0
    assert result['status'] == 403
    assert result['error'] == ''
    assert calls[0][0] == 'https://jable.tv/'
    kwargs = calls[0][1]
    assert kwargs['timeout'] == desktop_service.SPEEDTEST_TIMEOUT
    assert kwargs['stream'] is True
    assert kwargs['proxies'] == proxy_kwargs['proxies']
    assert kwargs['headers'] == dict(config.headers)
    assert response.closed is True
    assert session.closed is True

    # curl_cffi mode drops the User-Agent header so impersonation wins.
    calls.clear()
    response2 = FakeResponse(200)
    session2 = FakeSession(response2)
    monkeypatch.setattr(
        desktop_service, '_speedtest_session', lambda: (session2, True))
    result = desktop_service._probe_site_latency(
        'https://missav.ai/', timeout=2.5)
    assert result['ok'] is True and result['status'] == 200
    headers = calls[0][1]['headers']
    assert all(str(key).lower() != 'user-agent' for key in headers)
    assert calls[0][1]['timeout'] == 2.5
    assert response2.closed is True
    assert session2.closed is True


def test_probe_site_latency_failure_classification(monkeypatch):
    import requests

    class FakeResponse:
        status_code = 200

        def close(self):
            pass

    class RaisingSession:
        def __init__(self, exc):
            self.exc = exc
            self.closed = False

        def get(self, url, **kwargs):
            raise self.exc

        def close(self):
            self.closed = True

    monkeypatch.setattr(
        config, 'proxy_request_kwargs',
        lambda: {'proxies': {'http': '', 'https': '', 'all': ''}})

    for exc, expected_error in (
            (requests.exceptions.Timeout('slow'), 'timeout'),
            (TimeoutError('slow'), 'timeout'),
            (RuntimeError('secret http://x'), 'unreachable'),
            (ConnectionError('down'), 'unreachable')):
        session = RaisingSession(exc)
        monkeypatch.setattr(
            desktop_service, '_speedtest_session',
            lambda session=session: (session, False))
        result = desktop_service._probe_site_latency(
            'https://supjav.com/')
        assert result == {
            'ok': False, 'latency_ms': None, 'status': None,
            'error': expected_error,
        }
        assert 'secret' not in result['error']
        assert 'http' not in result['error']
        assert session.closed is True

    # Even a session factory failure yields an unreachable result.
    def broken_factory():
        raise RuntimeError('cannot create session')

    monkeypatch.setattr(desktop_service, '_speedtest_session', broken_factory)
    result = desktop_service._probe_site_latency('https://hanime1.me/')
    assert result == {
        'ok': False, 'latency_ms': None, 'status': None,
        'error': 'unreachable',
    }


# ── /api/open_url (card preview in the system browser) ─────────────────────
def test_open_url_route_uses_preview_helper(service_factory, server_factory,
                                            monkeypatch):
    opened = []

    def fake_preview(url, *, opener=None):
        opened.append(url)
        return True

    monkeypatch.setattr(desktop_service, 'open_video_preview', fake_preview)
    base, _srv, _svc, _mgr = start_api(service_factory, server_factory)
    url = 'https://jable.tv/videos/abc-123/'
    status, _headers, body = http_request(base, '/api/open_url', {'url': url})
    assert status == 200
    assert json_payload(body) == {'opened': True}
    assert opened == [url]
    assert http_request(base, '/api/open_url', {'url': url}, auth=False)[0] == 401
    assert http_request(base, '/api/open_url', {}, auth=True)[0] == 400
    assert http_request(base, '/api/open_url',
                        {'url': url, 'extra': 1})[0] == 400
    assert http_request(base, '/api/open_url', {'url': 123})[0] == 400
    assert http_request(base, '/api/open_url', auth=True)[0] != 200

    def broken(url, *, opener=None):
        raise RuntimeError('browser missing')

    monkeypatch.setattr(desktop_service, 'open_video_preview', broken)
    assert http_request(base, '/api/open_url', {'url': url})[0] == 400


def test_open_url_route_rejects_unsupported_urls_without_launching_browser(
        service_factory, server_factory, monkeypatch):
    from uav_downloader.ui import preview as preview_module
    browser_calls = []

    def fake_open(url, new=0):
        browser_calls.append((url, new))
        return True

    monkeypatch.setattr(preview_module.webbrowser, 'open', fake_open)
    base, _srv, _svc, _mgr = start_api(service_factory, server_factory)
    good = 'https://jable.tv/videos/abc-123/'
    status, _headers, body = http_request(base, '/api/open_url', {'url': good})
    assert status == 200 and json_payload(body) == {'opened': True}
    assert browser_calls == [(good, 2)]

    bad_urls = (
        'http://jable.tv/videos/x/', 'https://evil.example/videos/x/',
        'javascript:alert(1)', 'file:///C:/x', '',
        'https://user:pass@jable.tv/videos/x/', 'https://jable.tv:8443/videos/x/',
        'x' * 2049,
    )
    for bad in bad_urls:
        status_bad, _, _ = http_request(base, '/api/open_url', {'url': bad})
        assert status_bad == 400, bad
    assert browser_calls == [(good, 2)]


# ── /api/downloads/retry_all ───────────────────────────────────────────────
def test_downloads_retry_all_requeues_unfinished_and_subtitle_failed(
        service_factory, server_factory):
    unfinished = FakeItem('https://jable.tv/videos/retry-wait/', state='未完成')
    unfinished.error = 'old error'
    unfinished.progress = 37
    unfinished.auto_requeues = 2
    unfinished.retry_count = 3
    blocked = FakeItem('https://jable.tv/videos/retry-blocked/',
                       state='封鎖/解析失敗')
    paused = FakeItem('https://jable.tv/videos/retry-paused/', state='已暫停')
    cancelled = FakeItem('https://jable.tv/videos/retry-cancelled/', state='已取消')
    sub_failed = FakeItem('https://jable.tv/videos/retry-subtitle/', state='已下載')
    sub_failed.error = '字幕失敗：Unable to download subtitle component: ReadTimeout（視頻已保留）'
    sub_failed.progress = 100
    clean_done = FakeItem('https://jable.tv/videos/clean-done/', state='已下載')
    no_speech = FakeItem('https://jable.tv/videos/no-speech/', state='未偵測到日語語音')
    running = FakeItem('https://jable.tv/videos/running/', state='下載中')
    preparing = FakeItem('https://jable.tv/videos/preparing/', state='準備中')
    waiting = FakeItem('https://jable.tv/videos/waiting/', state='等待中')
    scheduled = FakeItem('https://jable.tv/videos/scheduled/', state='已排程')
    local = FakeItem('C:/videos/local.mp4', state='未完成')
    local.local = True
    items = [unfinished, blocked, paused, cancelled, sub_failed, clean_done,
             no_speech, running, preparing, waiting, scheduled, local]
    manager = FakeManager(items)
    base, _srv, svc, _mgr = start_api(
        service_factory, server_factory, manager=manager)

    status, _headers, body = http_request(base, '/api/downloads/retry_all', {})
    assert status == 200
    data = json_payload(body)
    assert set(data) == {'downloads', 'retried'}
    expected = {
        'https://jable.tv/videos/retry-wait/',
        'https://jable.tv/videos/retry-blocked/',
        'https://jable.tv/videos/retry-paused/',
        'https://jable.tv/videos/retry-cancelled/',
        'https://jable.tv/videos/retry-subtitle/',
    }
    assert data['retried'] == len(expected)
    touched = {call[1] for call in manager.calls
               if call[0] in ('enqueue', 'restart')}
    assert touched == expected
    assert ('save_csv', str(svc._csv_path)) in manager.calls
    # Retried rows are reset like a single-item retry (error note cleared).
    assert unfinished.progress == 0 and unfinished.error == ''
    assert unfinished.auto_requeues == 0 and unfinished.retry_count == 0
    assert sub_failed.error == '' and sub_failed.progress == 0
    # Cleanly completed, active, queued and local rows are left alone.
    untouched = {
        'https://jable.tv/videos/clean-done/',
        'https://jable.tv/videos/no-speech/',
        'https://jable.tv/videos/running/',
        'https://jable.tv/videos/preparing/',
        'https://jable.tv/videos/waiting/',
        'https://jable.tv/videos/scheduled/',
        'C:/videos/local.mp4',
    }
    assert not (touched & untouched)
    assert clean_done.error == ''
    urls = {row['url'] for row in data['downloads']['items']}
    assert expected <= urls


def test_downloads_retry_all_counts_only_accepted_enqueues(
        service_factory, server_factory):
    item = FakeItem('https://jable.tv/videos/rejected/', state='未完成')
    manager = FakeManager([item])
    manager.enqueue_result = False
    base, _srv, _svc, _mgr = start_api(
        service_factory, server_factory, manager=manager)
    status, _headers, body = http_request(base, '/api/downloads/retry_all', {})
    assert status == 200
    assert json_payload(body)['retried'] == 0
    assert http_request(base, '/api/downloads/retry_all',
                        {'extra': 1})[0] == 400
    assert http_request(base, '/api/downloads/retry_all',
                        {}, auth=False)[0] == 401


def test_ui_mode_pref_default_video_and_lite_round_trip(
        service_factory, server_factory, isolate_prefs):
    base, _srv, _svc, _mgr = start_api(service_factory, server_factory)
    calls = isolate_prefs.calls
    assert http_request(base, '/api/prefs', {})[0] == 400
    status, _headers, body = http_request(base, '/api/prefs', {'theme': 'dark'})
    assert status == 200
    assert json_payload(body)['prefs']['ui_mode'] == 'video'

    status, _headers, body = http_request(
        base, '/api/prefs', {'ui_mode': 'lite'})
    assert status == 200
    assert json_payload(body)['prefs']['ui_mode'] == 'lite'
    assert ('ui_mode', 'lite') in calls
    assert isolate_prefs.state['ui_mode'] == 'lite'

    status, _headers, body = http_request(
        base, '/api/prefs', {'ui_mode': 'video'})
    assert status == 200
    assert json_payload(body)['prefs']['ui_mode'] == 'video'

    for bad in ('bogus', '', 1, None, True, ['lite']):
        assert http_request(base, '/api/prefs', {'ui_mode': bad})[0] == 400
    assert isolate_prefs.state['ui_mode'] == 'video'


# ── Clash controller integration ───────────────────────────────────────────
def test_clash_prefs_validation_and_round_trip(
        service_factory, server_factory, isolate_prefs):
    base, _srv, _svc, _mgr = start_api(service_factory, server_factory)
    calls = isolate_prefs.calls
    status, _headers, body = http_request(base, '/api/prefs', {
        'clash_mode': 'pipe',
        'clash_controller': '127.0.0.1:9090',
        'clash_secret': 's3cret',
        'clash_pipe': 'MihomoParty/mihomo-admin-test-1',
        'clash_group': '🚀 节点选择',
        'clash_timeout_ms': 8000,
        'clash_concurrency': 6,
        'clash_auto_minutes': 30,
        'clash_enabled': False,
        'clash_deep_check': False,
    })
    assert status == 200
    prefs = json_payload(body)['prefs']
    assert prefs['clash_mode'] == 'pipe'
    assert prefs['clash_controller'] == '127.0.0.1:9090'
    assert prefs['clash_secret'] == 's3cret'
    assert prefs['clash_pipe'] == 'MihomoParty/mihomo-admin-test-1'
    assert prefs['clash_group'] == '🚀 节点选择'
    assert prefs['clash_timeout_ms'] == 8000
    assert prefs['clash_concurrency'] == 6
    assert prefs['clash_auto_minutes'] == 30
    assert prefs['clash_enabled'] is False
    assert prefs['clash_deep_check'] is False
    assert ('clash_enabled', False) in calls
    assert ('clash_deep_check', False) in calls
    assert ('clash_mode', 'pipe') in calls
    assert ('clash_timeout_ms', 8000) in calls
    assert isolate_prefs.state['clash_timeout_ms'] == 8000

    for key, bad in (
            ('clash_mode', 'bogus'), ('clash_mode', 1),
            ('clash_controller', 5), ('clash_controller', 'a\x01b'),
            ('clash_controller', 'x' * 301),
            ('clash_secret', 7), ('clash_secret', 'a\nb'),
            ('clash_pipe', 7), ('clash_group', 7),
            ('clash_timeout_ms', 100), ('clash_timeout_ms', 30001),
            ('clash_timeout_ms', True), ('clash_timeout_ms', '5000'),
            ('clash_concurrency', 0), ('clash_concurrency', 33),
            ('clash_concurrency', False),
            ('clash_auto_minutes', -1), ('clash_auto_minutes', 1441),
            ('clash_auto_minutes', '30'),
            ('clash_enabled', 1), ('clash_enabled', 'true'),
            ('clash_enabled', None),
            ('clash_deep_check', 0), ('clash_deep_check', 'false'),
            ('clash_deep_check', [])):
        assert http_request(base, '/api/prefs', {key: bad})[0] == 400, (key, bad)
    assert isolate_prefs.state['clash_timeout_ms'] == 8000
    assert isolate_prefs.state['clash_enabled'] is False
    assert isolate_prefs.state['clash_deep_check'] is False


class FakeClashTransport:
    kind = 'pipe'
    endpoint = '\\\\.\\pipe\\MihomoParty\\mihomo-admin-test'


class FakeClashClient:
    instances = []

    def __init__(self, **kwargs):
        self.kwargs = kwargs
        self.transport = FakeClashTransport()
        FakeClashClient.instances.append(self)

    def version(self):
        return {'version': 'v1.19.34'}

    def proxies(self):
        return {
            'GLOBAL': {'type': 'Selector', 'now': 'DIRECT', 'all': ['DIRECT']},
            '♻️ 自动选择': {'type': 'URLTest', 'now': 'Node A', 'all': ['Node A', 'Node B']},
            '🚀 节点选择': {
                'type': 'Selector', 'now': 'Node A',
                'all': ['♻️ 自动选择', 'Node A', 'Node B', 'DIRECT'],
            },
            'Node A': {'type': 'Vless'},
            'Node B': {'type': 'Tuic'},
            'DIRECT': {'type': 'Direct'},
        }

    def rules(self):
        return [
            {'proxy': '🚀 节点选择'},
            {'proxy': '🚀 节点选择'},
            {'proxy': 'DIRECT'},
        ]

    def get_json(self, path):
        if '/group/' in path and '/delay' in path:
            if 'jable' in path:
                return {'Node A': 123}
            raise desktop_service.clash_module.ClashError('Timeout', status=504)
        raise desktop_service.clash_module.ClashError('unexpected ' + path)


def test_clash_status_and_test_routes(
        service_factory, server_factory, monkeypatch):
    FakeClashClient.instances = []
    monkeypatch.setattr(
        desktop_service.clash_module, 'ClashClient', FakeClashClient)
    base, _srv, svc, _mgr = start_api(service_factory, server_factory)

    status, _headers, body = http_request(base, '/api/clash/status', {})
    assert status == 200
    data = json_payload(body)
    assert data['job'] is None
    info = data['info']
    assert info['available'] is True
    assert info['transport'] == 'pipe'
    assert info['version'] == 'v1.19.34'
    assert info['group'] == '🚀 节点选择'
    assert info['nodes'] == ['Node A', 'Node B']
    assert [site['key'] for site in info['sites']] == [
        'JableTV', 'MissAV', 'SupJav', 'Hanime1', 'Huangguo']
    assert {g['name'] for g in info['groups']} >= {'🚀 节点选择'}
    assert http_request(base, '/api/clash/status', {}, auth=False)[0] == 401
    assert http_request(base, '/api/clash/status', {'extra': 1})[0] == 400

    status, _headers, body = http_request(base, '/api/clash/test', {})
    assert status == 200
    assert {'info', 'job'} == set(json_payload(body))
    assert http_request(base, '/api/clash/test', {'extra': 1})[0] == 400

    job = None
    for _ in range(100):
        status, _headers, body = http_request(base, '/api/clash/status', {})
        job = json_payload(body)['job']
        if job and job['state'] != 'running':
            break
        time.sleep(0.05)
    assert job is not None
    assert job['state'] == 'done', job
    assert job['group'] == '🚀 节点选择'
    assert job['nodes'] == ['Node A', 'Node B']
    assert job['total'] == 10 and job['done'] == 10
    cell = job['results']['Node A']['JableTV']
    assert cell == {'ok': True, 'delay_ms': 123, 'error': '',
                    'state': 'ok', 'status': None}
    failed = job['results']['Node B']['JableTV']
    assert failed['ok'] is False and failed['delay_ms'] is None
    assert failed['state'] == 'unreachable' and failed['status'] is None
    timeout_cell = job['results']['Node A']['MissAV']
    assert timeout_cell['ok'] is False and timeout_cell['error'] == 'Timeout'
    assert timeout_cell['state'] == 'unreachable'
    assert timeout_cell['status'] is None


class FakeDeepClashClient(FakeClashClient):
    put_calls = []

    def get_json(self, path):
        if path == '/configs':
            return {'mixed-port': 7890, 'port': 7891}
        if '/group/' in path and '/delay' in path:
            if 'jable' in path:
                return {'Node A': 120, 'Node B': 340}
            raise desktop_service.clash_module.ClashError('Timeout', status=504)
        raise desktop_service.clash_module.ClashError('unexpected ' + path)

    def put_json(self, path, body):
        FakeDeepClashClient.put_calls.append((path, body))
        return {}


def test_clash_deep_check_route_switches_and_restores_node(
        service_factory, server_factory, monkeypatch):
    FakeDeepClashClient.instances = []
    FakeDeepClashClient.put_calls = []
    monkeypatch.setattr(
        desktop_service.clash_module, 'ClashClient', FakeDeepClashClient)
    probed = []

    def fake_probe(url, port, timeout_s):
        probed.append((url, port, timeout_s))
        if 'jable' in url:
            return {'state': 'ok', 'status': 200, 'error': ''}
        return {'state': 'blocked', 'status': 403, 'error': 'Cloudflare'}

    monkeypatch.setattr(desktop_service.clash_module, 'probe_site', fake_probe)
    base, _srv, _svc, _mgr = start_api(service_factory, server_factory)

    status, _headers, body = http_request(base, '/api/clash/status', {})
    assert status == 200
    info = json_payload(body)['info']
    assert info['enabled'] is True
    assert info['group_type'] == 'Selector'
    assert info['group_now'] == 'Node A'

    status, _headers, _body = http_request(base, '/api/clash/test', {})
    assert status == 200
    job = None
    for _ in range(100):
        status, _headers, body = http_request(base, '/api/clash/status', {})
        job = json_payload(body)['job']
        if job and job['state'] != 'running':
            break
        time.sleep(0.05)
    assert job is not None and job['state'] == 'done', job
    assert job['total'] == 12 and job['done'] == 12
    ok_cell = job['results']['Node A']['JableTV']
    assert ok_cell == {'ok': True, 'delay_ms': 120, 'error': '',
                       'state': 'ok', 'status': 200}
    # Only JableTV passed the delay pass for these nodes, so the other sites
    # keep their phase-A timeout cell and are not probed again.
    blocked = job['results']['Node A']['MissAV']
    assert blocked == {'ok': False, 'delay_ms': None, 'error': 'Timeout',
                       'state': 'unreachable', 'status': None}
    assert job['results']['Node B']['JableTV']['ok'] is True
    assert job['results']['Node B']['JableTV']['delay_ms'] == 340

    names = [body['name'] for _path, body in FakeDeepClashClient.put_calls]
    assert names == ['Node A', 'Node B', 'Node A']
    assert all(path.startswith('/proxies/') and '%F0%9F%9A%80' in path
               for path, _body in FakeDeepClashClient.put_calls)
    assert len(probed) == 2
    assert all(url == 'https://jable.tv/' for url, _port, _timeout in probed)
    assert all(port == 7890 for _url, port, _timeout in probed)
    assert all(1.5 <= timeout_s <= 3.0
               for _url, _port, timeout_s in probed)


def test_clash_status_uses_cached_info_while_job_runs(
        service_factory, server_factory, monkeypatch):
    FakeDeepClashClient.instances = []
    FakeDeepClashClient.put_calls = []
    release = threading.Event()
    probe_started = threading.Event()
    info_calls = []

    class CountingClashClient(FakeDeepClashClient):
        def version(self):
            info_calls.append('version')
            return {'version': 'v1.19.34'}

        def proxies(self):
            info_calls.append('proxies')
            return super().proxies()

        def rules(self):
            info_calls.append('rules')
            return super().rules()

    monkeypatch.setattr(
        desktop_service.clash_module, 'ClashClient', CountingClashClient)

    def slow_probe(url, port, timeout_s):
        probe_started.set()
        release.wait(5.0)
        return {'state': 'ok', 'status': 200, 'error': ''}

    monkeypatch.setattr(desktop_service.clash_module, 'probe_site', slow_probe)
    base, _srv, _svc, _mgr = start_api(service_factory, server_factory)

    status, _headers, body = http_request(base, '/api/clash/status', {})
    assert status == 200
    base_calls = len(info_calls)
    assert base_calls >= 3

    status, _headers, _body = http_request(base, '/api/clash/test', {})
    assert status == 200
    assert probe_started.wait(3.0)
    after_start = len(info_calls)

    for _ in range(5):
        status, _headers, body = http_request(base, '/api/clash/status', {})
        assert status == 200
        job = json_payload(body)['job']
        assert job['state'] == 'running'
        assert len(info_calls) == after_start
    # A second click while running also returns the cached info.
    status, _headers, body = http_request(base, '/api/clash/test', {})
    assert status == 200
    assert json_payload(body)['info']['available'] is True
    assert len(info_calls) == after_start

    release.set()
    job = None
    for _ in range(100):
        status, _headers, body = http_request(base, '/api/clash/status', {})
        job = json_payload(body)['job']
        if job and job['state'] != 'running':
            break
        time.sleep(0.05)
    assert job is not None and job['state'] == 'done', job
    assert len(info_calls) >= after_start


def test_clash_disabled_pref_hides_and_blocks_tests(
        service_factory, server_factory, monkeypatch, isolate_prefs):
    FakeClashClient.instances = []
    monkeypatch.setattr(
        desktop_service.clash_module, 'ClashClient', FakeClashClient)
    isolate_prefs.state['clash_enabled'] = False
    base, _srv, _svc, _mgr = start_api(service_factory, server_factory)

    status, _headers, body = http_request(base, '/api/clash/status', {})
    assert status == 200
    data = json_payload(body)
    assert data['job'] is None
    info = data['info']
    assert info['enabled'] is False
    assert info['available'] is False
    assert info['groups'] == [] and info['nodes'] == []
    assert FakeClashClient.instances == []

    status, _headers, body = http_request(base, '/api/clash/test', {})
    assert status == 200
    data = json_payload(body)
    assert data['job'] is None
    assert data['info']['enabled'] is False
    assert FakeClashClient.instances == []


def test_clash_status_reports_unavailable_controller(
        service_factory, server_factory, monkeypatch):
    class BrokenClient:
        def __init__(self, **kwargs):
            raise desktop_service.clash_module.ClashError(
                'Clash controller pipe unavailable: OSError')

    monkeypatch.setattr(
        desktop_service.clash_module, 'ClashClient', BrokenClient)
    base, _srv, _svc, _mgr = start_api(service_factory, server_factory)
    status, _headers, body = http_request(base, '/api/clash/status', {})
    assert status == 200
    data = json_payload(body)
    assert data['job'] is None
    assert data['info']['available'] is False
    assert 'pipe unavailable' in data['info']['error']
    # Starting a test against an unavailable controller is a no-op.
    status, _headers, body = http_request(base, '/api/clash/test', {})
    assert status == 200
    data = json_payload(body)
    assert data['job'] is None and data['info']['available'] is False

def test_watch_info_allows_uploader_video_thumbnails(service_factory, monkeypatch):
    svc, _mgr = service_factory()
    monkeypatch.setattr(svc._watch, 'watch_info', lambda url: {
        'cover': 'https://img.example/cover.jpg',
        'related': [],
        'uploader_videos': {
            'name': 'RD',
            'total': 1,
            'items': [
                {'url': 'https://hanime1.me/watch?v=2',
                 'thumbnail': 'https://img.example/uploader.jpg'},
                {'url': 'https://hanime1.me/watch?v=3', 'thumbnail': ''},
            ],
        },
    })
    result = svc.watch_info('https://hanime1.me/watch?v=1')
    assert result['uploader_videos']['items'][0]['thumbnail'] in svc._thumb_allow
