"""Offline tests for opt-in phone/remote access and PWA assets."""
from __future__ import annotations

import json
import shutil
import socket
import subprocess
import threading
from http.client import HTTPConnection
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import pytest

from uav_downloader.core import config
from uav_downloader.web import desktop as shell
from uav_downloader.web import desktop_server
from uav_downloader.web import pwa
from uav_downloader.web import remote as remote_module
from uav_downloader.web.desktop_service import DesktopService
from uav_downloader.web.remote import RemoteAccessManager


TOKEN = 'test-only-Z9k2W5m8P3r6D1v4J7x0N2c5'


class _FakeServer:
    def __init__(self):
        self.shutdown_calls = 0
        self.closed = False
        self._stop = threading.Event()
        self.started = threading.Event()

    def serve_forever(self, poll_interval=0.25):
        self.started.set()
        self._stop.wait(5)

    def shutdown(self):
        self.shutdown_calls += 1
        self._stop.set()

    def server_close(self):
        self.closed = True


class _FakeFactory:
    def __init__(self):
        self.calls = []
        self.fail = False
        self.servers = []

    def __call__(self, service, token, host, port):
        self.calls.append({'service': service, 'token': token,
                           'host': host, 'port': port})
        if self.fail:
            raise OSError('address in use')
        server = _FakeServer()
        self.servers.append(server)
        return server


@pytest.fixture
def isolated_ips(monkeypatch):
    monkeypatch.setattr(
        remote_module, 'local_ipv4_addresses',
        lambda: ['100.64.0.8', '192.168.1.20'])


def test_local_ipv4_addresses_filters_loopback_and_reads_default_route(monkeypatch):
    monkeypatch.setattr(
        remote_module.socket, 'getaddrinfo',
        lambda *_a, **_k: [
            (socket.AF_INET, socket.SOCK_STREAM, 6, '', ('127.0.0.1', 0)),
            (socket.AF_INET, socket.SOCK_STREAM, 6, '', ('192.168.1.20', 0)),
            (socket.AF_INET, socket.SOCK_STREAM, 6, '', ('169.254.1.2', 0)),
        ])

    class _Sock:
        def settimeout(self, _value):
            pass

        def connect(self, _addr):
            pass

        def getsockname(self):
            return ('10.0.0.7', 54321)

        def close(self):
            pass

    monkeypatch.setattr(remote_module.socket, 'socket',
                        lambda *a, **k: _Sock())
    assert remote_module.local_ipv4_addresses() == ['10.0.0.7', '192.168.1.20']


def test_manager_defaults_and_config_validation(tmp_path, isolated_ips):
    service = object()
    factory = _FakeFactory()
    manager = RemoteAccessManager(
        service, config_path=tmp_path / 'remote.json',
        server_factory=factory)
    state = manager.state()
    assert state['enabled'] is False and state['running'] is False
    assert state['port'] == remote_module.DEFAULT_REMOTE_PORT
    assert state['host'] == '0.0.0.0'
    assert len(state['token']) >= 32 and state['links'] == []
    assert state['addresses'] == ['100.64.0.8', '192.168.1.20']
    assert state['error'] == ''

    for bad in (
        [], {}, {'other': 1}, {'enabled': 1}, {'port': True},
        {'port': '8787'}, {'port': 80}, {'port': 70000}, {'port': 8787.5},
    ):
        with pytest.raises(ValueError):
            manager.configure(bad)
    assert not (tmp_path / 'remote.json').exists()
    assert factory.calls == []
    assert manager.state()['enabled'] is False


def test_manager_enable_persist_port_change_and_disable(
        tmp_path, isolated_ips):
    factory = _FakeFactory()
    cfg = tmp_path / 'remote.json'
    manager = RemoteAccessManager(
        object(), config_path=cfg, server_factory=factory)
    state = manager.configure({'enabled': True})
    assert state['enabled'] is True and state['running'] is True
    assert state['port'] == 8787 and state['error'] == ''
    assert factory.calls[0]['token'] == state['token']
    assert factory.calls[0]['host'] == '0.0.0.0'
    assert factory.calls[0]['port'] == 8787
    token = state['token']
    assert state['links'] == [
        f'http://100.64.0.8:8787/#t={token}',
        f'http://192.168.1.20:8787/#t={token}',
    ]
    saved = json.loads(cfg.read_text(encoding='utf-8'))
    assert saved == {
        'enabled': True, 'port': 8787, 'public_url': '', 'token': token,
    }

    state = manager.configure({'port': 9000})
    assert state['running'] is True and state['port'] == 9000
    assert factory.servers[0].shutdown_calls == 1
    assert factory.servers[0].closed is True
    assert factory.calls[-1]['port'] == 9000
    assert state['links'][0].startswith('http://100.64.0.8:9000/#t=')

    state = manager.configure({'enabled': False})
    assert state['enabled'] is False and state['running'] is False
    assert state['links'] == []
    assert factory.servers[1].shutdown_calls == 1
    assert factory.servers[1].closed is True
    saved = json.loads(cfg.read_text(encoding='utf-8'))
    assert saved['enabled'] is False and saved['port'] == 9000

    # Re-enabling keeps the paired token.
    state = manager.configure({'enabled': True})
    assert state['running'] is True and state['token'] == token


def test_manager_public_url_validation_and_links(tmp_path, isolated_ips):
    factory = _FakeFactory()
    cfg = tmp_path / 'remote.json'
    manager = RemoteAccessManager(
        object(), config_path=cfg, server_factory=factory)
    for bad in (
            123, 'http://uav.1914.fun', 'https://uav.1914.fun/path',
            'https://uav.1914.fun/?q=1', 'https://uav.1914.fun/#frag',
            'https://user:pass@uav.1914.fun', 'https://uav 1914.fun',
            'https:///missing-host', 'https://uav.1914.fun:70000'):
        with pytest.raises(ValueError):
            manager.configure({'public_url': bad})
    assert manager.state()['public_url'] == ''
    assert not cfg.exists()

    state = manager.configure({
        'enabled': True, 'public_url': ' https://UAV.1914.FUN:443/ ',
    })
    assert state['public_url'] == 'https://uav.1914.fun'
    token = state['token']
    assert state['links'] == [
        f'http://100.64.0.8:8787/#t={token}',
        f'http://192.168.1.20:8787/#t={token}',
    ]
    saved = json.loads(cfg.read_text(encoding='utf-8'))
    assert saved['public_url'] == 'https://uav.1914.fun'

    state = manager.configure({'public_url': 'https://uav.1914.fun:8443'})
    assert state['public_url'] == 'https://uav.1914.fun:8443'
    state = manager.configure({'public_url': ''})
    assert state['public_url'] == ''
    assert json.loads(cfg.read_text(encoding='utf-8'))['public_url'] == ''


def test_manager_rotate_token_restarts_listener_and_persists(
        tmp_path, isolated_ips):
    factory = _FakeFactory()
    cfg = tmp_path / 'remote.json'
    manager = RemoteAccessManager(
        object(), config_path=cfg, server_factory=factory)
    state = manager.configure({'enabled': True})
    old_token = state['token']
    assert len(factory.calls) == 1
    with pytest.raises(ValueError):
        manager.configure({'rotate_token': 1})
    state = manager.configure({'rotate_token': True})
    assert state['token'] != old_token
    assert state['running'] is True
    assert len(factory.calls) == 2
    assert factory.calls[-1]['token'] == state['token']
    assert factory.servers[0].shutdown_calls == 1
    assert f'#t={state["token"]}' in state['links'][0]
    assert json.loads(cfg.read_text(encoding='utf-8'))['token'] == state['token']


def test_manager_start_if_enabled_restores_saved_listener(
        tmp_path, isolated_ips):
    factory = _FakeFactory()
    cfg = tmp_path / 'remote.json'
    cfg.write_text(json.dumps({
        'enabled': True, 'port': 8899, 'token': TOKEN,
    }), encoding='utf-8')
    manager = RemoteAccessManager(
        object(), config_path=cfg, server_factory=factory)
    assert manager.state()['enabled'] is True
    assert manager.state()['running'] is False
    state = manager.start_if_enabled()
    assert state['running'] is True and state['port'] == 8899
    assert factory.calls[-1]['token'] == TOKEN
    assert state['links'][0].endswith(f':8899/#t={TOKEN}')
    # A second call is a no-op.
    manager.start_if_enabled()
    assert len(factory.calls) == 1
    manager.shutdown()
    assert manager.state()['running'] is False
    assert json.loads(cfg.read_text(encoding='utf-8'))['enabled'] is True


def test_manager_reports_config_save_failure(tmp_path, isolated_ips, monkeypatch):
    manager = RemoteAccessManager(
        object(), config_path=tmp_path / 'remote.json',
        server_factory=_FakeFactory())
    monkeypatch.setattr(manager, '_save', lambda: False)
    state = manager.configure({'enabled': True})
    assert state['enabled'] is True and state['running'] is True
    assert state['save_error'] == 'save_failed'
    monkeypatch.setattr(manager, '_save', lambda: True)
    state = manager.configure({'port': 8790})
    assert state['save_error'] == ''


def test_manager_corrupt_config_and_bind_failure(tmp_path, isolated_ips):
    cfg = tmp_path / 'remote.json'
    cfg.write_text('{broken', encoding='utf-8')
    factory = _FakeFactory()
    manager = RemoteAccessManager(
        object(), config_path=cfg, server_factory=factory)
    state = manager.state()
    assert state['enabled'] is False and state['port'] == 8787
    assert len(state['token']) >= 32

    factory.fail = True
    state = manager.configure({'enabled': True, 'port': 8788})
    assert state['enabled'] is True and state['running'] is False
    assert state['error'] == 'bind_failed' and state['links'] == []
    factory.fail = False
    state = manager.configure({'port': 8789})
    assert state['running'] is True and state['error'] == ''
    assert state['port'] == 8789


class _RemoteOnlyService:
    def __init__(self):
        self.calls = []

    def remote_state(self):
        return {
            'enabled': False, 'running': False, 'host': '0.0.0.0',
            'port': 8787, 'token': 'x' * 40, 'addresses': [],
            'links': [], 'error': '',
        }

    def remote_config(self, patch):
        if 'enabled' in patch and not isinstance(patch['enabled'], bool):
            raise ValueError('Invalid enabled')
        if 'port' in patch:
            port = patch['port']
            if isinstance(port, bool) or not isinstance(port, int) \
                    or not 1024 <= port <= 65535:
                raise ValueError('Invalid port')
        if 'public_url' in patch and not isinstance(patch['public_url'], str):
            raise ValueError('Invalid public_url')
        if 'rotate_token' in patch and not isinstance(patch['rotate_token'], bool):
            raise ValueError('Invalid rotate_token')
        self.calls.append(patch)
        state = self.remote_state()
        state.update({
            'enabled': bool(patch.get('enabled', state['enabled'])),
            'port': int(patch.get('port', state['port'])),
        })
        return state


def _post(base, path, data, token=TOKEN):
    headers = {'Content-Type': 'application/json'}
    if token:
        headers['Authorization'] = 'Bearer ' + token
    request = Request(base + path, data=json.dumps(data).encode('utf-8'),
                      headers=headers, method='POST')
    try:
        response = urlopen(request, timeout=4)
    except HTTPError as exc:
        response = exc
    with response:
        return response.status, json.loads(response.read().decode('utf-8'))


def _raw_get(port, path, host):
    conn = HTTPConnection('127.0.0.1', port, timeout=4)
    try:
        conn.putrequest('GET', path, skip_host=True)
        conn.putheader('Host', host)
        conn.endheaders()
        response = conn.getresponse()
        return response.status, dict(response.getheaders()), response.read()
    finally:
        conn.close()


@pytest.fixture
def remote_server():
    service = _RemoteOnlyService()
    server = desktop_server.make_server(
        service, TOKEN, port=0, allowed_hosts={'*'})
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield server.server_port, service
    finally:
        server.shutdown()
        server.server_close()


def test_remote_routes_contract_and_security(remote_server):
    port, service = remote_server
    base = f'http://127.0.0.1:{port}'
    status, body = _post(base, '/api/remote/state', {})
    assert status == 200 and body['port'] == 8787
    status, body = _post(base, '/api/remote/config',
                         {'enabled': True, 'port': 9000})
    assert status == 200 and body['enabled'] is True and body['port'] == 9000
    assert service.calls == [{'enabled': True, 'port': 9000}]
    assert _post(base, '/api/remote/state', {}, token='')[0] == 401
    assert _post(base, '/api/remote/config', {'extra': 1})[0] == 400
    assert _post(base, '/api/remote/config', {})[0] == 400
    assert _post(base, '/api/remote/config', {'port': True})[0] == 400
    status, _body = _post(
        base, '/api/remote/config', {'public_url': 'https://uav.1914.fun'})
    assert status == 200
    assert service.calls[-1] == {'public_url': 'https://uav.1914.fun'}
    status, _body = _post(base, '/api/remote/config', {'rotate_token': True})
    assert status == 200 and service.calls[-1] == {'rotate_token': True}
    assert _post(
        base, '/api/remote/config', {'rotate_token': 'yes'})[0] == 400
    assert _post(
        base, '/api/remote/config', {'public_url': 5})[0] == 400


def test_pwa_assets_and_manifest_contract(remote_server):
    port, _service = remote_server
    base = f'http://127.0.0.1:{port}'

    with urlopen(base + '/manifest.webmanifest', timeout=4) as response:
        assert response.status == 200
        assert response.headers['Content-Type'].startswith(
            'application/manifest+json')
        manifest = json.loads(response.read().decode('utf-8'))
    assert manifest['name'] == 'UAV Downloader'
    assert manifest['short_name'] == 'UAV'
    assert manifest['start_url'] == '/'
    assert manifest['display'] == 'standalone'
    assert {icon['src'] for icon in manifest['icons']} == {
        '/pwa/icon-192.png', '/pwa/icon-512.png',
    }
    assert {icon['sizes'] for icon in manifest['icons']} == {
        '192x192', '512x512',
    }

    with urlopen(base + '/sw.js', timeout=4) as response:
        assert response.status == 200
        assert response.headers['Content-Type'].startswith('text/javascript')
        script = response.read().decode('utf-8')
    assert 'self.addEventListener("fetch"' in script
    assert 'CACHE_NAME' in script
    assert 'if (request.method !== "GET") return;' in script
    assert 'request.mode === "navigate"' in script
    assert 'url.pathname.startsWith("/api/")' in script
    assert 'url.pathname.startsWith("/media/")' in script
    assert 'url.pathname === "/sw.js"' in script
    assert 'url.pathname === "/hls.js"' in script
    assert 'url.pathname === "/artplayer.js"' in script
    assert 'caches.match("/")' in script
    # Network-first: fetch appears before the cache fallback.
    assert script.index('fetch(request)') < script.index('caches.match(request)')

    for path, payload in (
        ('/pwa/icon-192.png', pwa.PWA_ICON_192_PNG),
        ('/pwa/icon-512.png', pwa.PWA_ICON_512_PNG),
    ):
        with urlopen(base + path, timeout=4) as response:
            assert response.status == 200
            assert response.headers['Content-Type'] == 'image/png'
            body = response.read()
        assert body == payload
        assert body.startswith(b'\x89PNG\r\n\x1a\n')

    with urlopen(base + '/', timeout=4) as response:
        html = response.read().decode('utf-8')
        csp = response.headers['Content-Security-Policy']
    assert 'rel="manifest" href="/manifest.webmanifest"' in html
    assert 'rel="apple-touch-icon" href="/pwa/icon-192.png"' in html
    assert 'viewport-fit=cover' in html
    assert "manifest-src 'self'" in csp
    assert "worker-src 'self'" in csp


def test_remote_listener_accepts_lan_and_tunnel_hosts_but_strict_local_does_not(
        remote_server):
    port, _service = remote_server
    for host in ('192.168.1.20:8787', 'uav.tailnet.ts.net',
                 'pc.tailnet.ts.net:443', '[fd7a:115c::1]:8787'):
        status, _headers, body = _raw_get(port, '/manifest.webmanifest', host)
        assert status == 200, host
        assert json.loads(body.decode('utf-8'))['name'] == 'UAV Downloader'
    for host in ('evil host', 'evil/path', 'user@evil', ''):
        status, _headers, _body = _raw_get(
            port, '/manifest.webmanifest', host)
        assert status == 403, host


def test_local_loopback_server_still_rejects_foreign_hosts():
    service = _RemoteOnlyService()
    server = desktop_server.make_server(service, TOKEN, port=0)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        status, _headers, _body = _raw_get(
            server.server_port, '/manifest.webmanifest', 'evil.invalid')
        assert status == 403
    finally:
        server.shutdown()
        server.server_close()


def test_desktop_service_remote_delegation_and_shutdown(monkeypatch, tmp_path):
    calls = []

    class FakeManager:
        def __init__(self, service):
            calls.append(('init', service))

        def state(self):
            return {'enabled': False, 'running': False}

        def configure(self, patch):
            calls.append(('config', patch))
            return {'enabled': True, 'running': True, 'port': 9000}

        def start_if_enabled(self):
            calls.append(('start_if_enabled',))
            return {'enabled': True, 'running': True}

        def shutdown(self):
            calls.append(('shutdown',))

    monkeypatch.setattr(remote_module, 'RemoteAccessManager', FakeManager)
    service = DesktopService(
        dest=str(tmp_path / 'dl'), csv_path=str(tmp_path / 'q.csv'))
    try:
        assert service.remote_state() == {'enabled': False, 'running': False}
        assert service.remote_config({'enabled': True}) == {
            'enabled': True, 'running': True, 'port': 9000}
        assert service.remote_start_if_enabled() == {
            'enabled': True, 'running': True}
        assert calls[0][0] == 'init' and calls[0][1] is service
        assert ('config', {'enabled': True}) in calls
        assert ('start_if_enabled',) in calls
    finally:
        service.shutdown()
    assert ('shutdown',) in calls


def test_desktop_run_starts_saved_remote_listener(monkeypatch):
    calls = []

    class FakeServer:
        server_port = 54321

        def serve_forever(self, poll_interval=0.5):
            pass

        def shutdown(self):
            pass

        def server_close(self):
            pass

    class FakeService:
        dest = 'download'

        def remote_start_if_enabled(self):
            calls.append('remote')
            return {'enabled': True, 'running': True}

        def set_exit_callback(self, callback):
            calls.append('exit_callback')

        def shutdown(self):
            calls.append('shutdown')

    service = FakeService()
    monkeypatch.setattr(desktop_server, 'make_server',
                        lambda svc, token: FakeServer())
    monkeypatch.setattr(
        'uav_downloader.web.desktop_service.DesktopService',
        lambda dest='download', *a, **k: service)
    stop = threading.Event()
    stop.set()
    code = shell.run(
        '', 'D:\\out', mode='browser', stop=stop,
        opener=lambda url, new=2: True)
    assert code == 0
    assert calls[0] == 'remote'
    assert 'shutdown' in calls


def test_remote_server_factory_uses_exclusive_binding(monkeypatch):
    captured = {}

    def fake_make_server(service, token, **kwargs):
        captured.update(kwargs)
        return object()

    monkeypatch.setattr(desktop_server, 'make_server', fake_make_server)
    remote_module._default_server_factory(object(), TOKEN, '0.0.0.0', 8787)
    assert captured['host'] == '0.0.0.0' and captured['port'] == 8787
    assert captured['allowed_hosts'] == {'*'}
    assert captured['exclusive_address'] is True


def test_auth_failure_rate_limit_is_per_client_ip_and_returns_retry_after(
        remote_server):
    port, _service = remote_server
    body = json.dumps({}).encode('utf-8')

    def _post_token(token, cf_ip):
        conn = HTTPConnection('127.0.0.1', port, timeout=4)
        try:
            conn.putrequest('POST', '/api/remote/state', skip_host=True)
            conn.putheader('Host', 'uav.1914.fun')
            if cf_ip:
                conn.putheader('CF-Connecting-IP', cf_ip)
            conn.putheader('Authorization', 'Bearer ' + token)
            conn.putheader('Content-Type', 'application/json')
            conn.putheader('Content-Length', str(len(body)))
            conn.endheaders(body)
            response = conn.getresponse()
            return response.status, dict(response.getheaders()), response.read()
        finally:
            conn.close()

    for _ in range(desktop_server.AUTH_FAILURE_LIMIT):
        status, _headers, _payload = _post_token('wrong-token', '203.0.113.9')
        assert status == 401
    status, headers, payload = _post_token('wrong-token', '203.0.113.9')
    assert status == 429
    assert int(headers['Retry-After']) >= 1
    assert json.loads(payload.decode('utf-8'))['error'] == 'Too many failed attempts'
    # Even the valid token is blocked for that client while throttled.
    assert _post_token(TOKEN, '203.0.113.9')[0] == 429
    # Another public client is unaffected.
    status, _headers, _payload = _post_token(TOKEN, '203.0.113.10')
    assert status == 200


def test_security_headers_cover_https_hsts_and_permissions(remote_server):
    port, _service = remote_server
    _status, headers, _body = _raw_get(
        port, '/manifest.webmanifest', 'uav.1914.fun')
    assert headers['Strict-Transport-Security'] == 'max-age=31536000'
    assert 'camera=()' in headers['Permissions-Policy']
    assert 'microphone=()' in headers['Permissions-Policy']
    assert headers['Referrer-Policy'] == 'no-referrer'
    assert headers['X-Content-Type-Options'] == 'nosniff'
    assert headers['Cache-Control'] == 'no-store'


def test_wildcard_listener_origin_gate_rejects_cross_origin_and_accepts_match(
        remote_server):
    port, _service = remote_server
    body = json.dumps({}).encode('utf-8')

    def _raw_post(host, origin, auth=True):
        conn = HTTPConnection('127.0.0.1', port, timeout=4)
        try:
            conn.putrequest('POST', '/api/remote/state', skip_host=True)
            conn.putheader('Host', host)
            if origin is not None:
                conn.putheader('Origin', origin)
            if auth:
                conn.putheader('Authorization', 'Bearer ' + TOKEN)
            conn.putheader('Content-Type', 'application/json')
            conn.putheader('Content-Length', str(len(body)))
            conn.endheaders(body)
            response = conn.getresponse()
            return response.status, response.read()
        finally:
            conn.close()

    status, _payload = _raw_post(
        '192.168.1.20:8787', 'http://192.168.1.20:8787')
    assert status == 200
    status, _payload = _raw_post(
        'uav.tailnet.ts.net', 'https://uav.tailnet.ts.net')
    assert status == 200
    status, payload = _raw_post(
        '192.168.1.20:8787', 'http://evil.example')
    assert status == 403
    assert json.loads(payload.decode('utf-8')) == {
        'error': 'Cross-origin request denied'}
    status, _payload = _raw_post(
        '192.168.1.20:8787', 'http://192.168.1.20:8787', auth=False)
    assert status == 401


@pytest.mark.timeout(120)
def test_service_worker_js_syntax_with_node(tmp_path):
    node = shutil.which('node')
    if not node:
        pytest.skip('Node.js is not available')
    path = tmp_path / 'sw.js'
    path.write_text(pwa.PWA_SERVICE_WORKER_JS, encoding='utf-8')
    result = subprocess.run(
        [node, '--check', str(path)], capture_output=True, text=True,
        encoding='utf-8', timeout=45)
    assert result.returncode == 0, result.stderr


def test_pwa_manifest_json_is_ascii_and_icons_are_small():
    assert pwa.PWA_MANIFEST_JSON.isascii()
    assert json.loads(pwa.PWA_MANIFEST_JSON)['display'] == 'standalone'
    assert 2000 < len(pwa.PWA_ICON_192_PNG) < 100_000
    assert 2000 < len(pwa.PWA_ICON_512_PNG) < 100_000
