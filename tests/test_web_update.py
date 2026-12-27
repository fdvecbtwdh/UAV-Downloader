"""Offline tests for the GitHub release auto-update service and routes."""
from __future__ import annotations

import json
import threading
import time
from types import SimpleNamespace
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import pytest

from uav_downloader import metadata
from uav_downloader.core import updater
from uav_downloader.web import desktop as shell
from uav_downloader.web import desktop_server
from uav_downloader.web import update as update_module
from uav_downloader.web.desktop_service import DesktopService
from uav_downloader.web.update import UpdateService


TOKEN = 'test-only-Z9k2W5m8P3r6D1v4J7x0N2c5'
RELEASE = {
    'tag': 'auto-23',
    'version': 'auto-23',
    'build': 23,
    'name': 'UAV Downloader auto build #23 (abcdef0)',
    'notes': 'Automated Windows build.\n\n## Assets',
    'published_at': '2026-12-21T00:00:00Z',
    'html_url': 'https://github.com/fdvecbtwdh/UAV-Downloader/releases/tag/auto-23',
    'assets': {'UAV_Browser.zip': 'https://example.invalid/UAV_Browser.zip'},
}


def _wait_for(predicate, timeout=3.0):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if predicate():
            return True
        time.sleep(0.02)
    return bool(predicate())


@pytest.fixture
def fake_updater(monkeypatch, tmp_path):
    state = {
        'frozen': True,
        'build': 22,
        'latest': RELEASE,
        'newer': True,
        'asset_url': 'https://example.invalid/UAV_Browser.zip',
        'expected_sha': 'a' * 64,
        'checksum_url': '',
        'checksum_calls': [],
        'download_ok': True,
        'download_error': None,
        'download_gate': None,
        'download_started': threading.Event(),
        'download_calls': [],
        'extract_ok': True,
        'extract_calls': [],
        'apply_ok': True,
        'apply_calls': [],
        'pending': None,
        'clear_calls': 0,
        'exe_name': 'UAV_Browser.exe',
        'archive_name': 'UAV_Browser.zip',
        'staged': str(tmp_path / 'UAV_Browser.zip'),
        'payload': str(tmp_path / 'payload'),
    }
    monkeypatch.setattr(update_module.updater, 'current_build',
                        lambda: state['build'])
    monkeypatch.setattr(update_module.updater, 'is_frozen',
                        lambda: state['frozen'])
    monkeypatch.setattr(update_module.updater, 'check_latest',
                        lambda timeout=10: state['latest'])
    monkeypatch.setattr(
        update_module.updater, 'release_is_newer',
        lambda info, current_version=None, running_build=None: state['newer'])
    monkeypatch.setattr(
        update_module.updater, 'find_asset_url',
        lambda info, channel='browse': state['asset_url'])
    monkeypatch.setattr(update_module.updater, 'current_exe_name',
                        lambda: state['exe_name'])
    monkeypatch.setattr(update_module.updater, 'update_archive_name',
                        lambda: state['archive_name'])
    monkeypatch.setattr(update_module.updater, 'checksum_asset_url',
                        lambda info: state['checksum_url'])
    monkeypatch.setattr(update_module.updater, 'pending_update',
                        lambda: state['pending'])
    monkeypatch.setattr(update_module.updater, 'staged_payload_dir',
                        lambda: state['payload'])

    def _expected(info, name, timeout=15):
        state['checksum_calls'].append({'info': info, 'name': name})
        return state['expected_sha']

    monkeypatch.setattr(
        update_module.updater, 'fetch_expected_sha256', _expected)
    monkeypatch.setattr(update_module.updater, 'staged_update_path',
                        lambda: state['staged'])

    def _download(url, dest, progress_cb=None, timeout=60,
                  expected_sha256=None):
        state['download_calls'].append({
            'url': url, 'dest': dest, 'expected': expected_sha256,
        })
        state['download_started'].set()
        gate = state['download_gate']
        if gate is not None:
            gate.wait(3)
        if state['download_error'] is not None:
            raise state['download_error']
        if progress_cb:
            progress_cb(5, 10)
            progress_cb(10, 10)
        return state['download_ok']

    def _extract(archive_path, info=None):
        state['extract_calls'].append({
            'archive': archive_path, 'info': info,
        })
        return state['payload'] if state['extract_ok'] else ''

    def _apply(payload):
        state['apply_calls'].append(payload)
        return state['apply_ok']

    def _clear():
        state['clear_calls'] += 1

    monkeypatch.setattr(update_module.updater, 'download_asset', _download)
    monkeypatch.setattr(update_module.updater, 'extract_update_archive', _extract)
    monkeypatch.setattr(update_module.updater, 'apply_update_and_restart',
                        _apply)
    monkeypatch.setattr(update_module.updater, 'clear_pending_update', _clear)
    return state


def test_state_reports_current_build_and_install_support(fake_updater):
    service = UpdateService()
    state = service.state()
    assert state['current_version'] == metadata.VERSION
    assert state['current_build'] == 22
    assert state['current_label'] == f'v{metadata.VERSION} (build 22)'
    assert state['frozen'] is True and state['can_install'] is True
    assert state['phase'] == 'idle'
    assert state['checked'] is False and state['available'] is False
    assert state['latest'] is None
    assert state['progress'] == 0 and state['downloaded'] == 0
    assert state['error'] == '' and state['error_kind'] == ''
    assert state['asset_name'] == 'UAV_Browser.zip'
    assert state['restart_required'] is False
    assert state['can_restart'] is False

    fake_updater['build'] = 0
    fake_updater['frozen'] = False
    state = service.state()
    assert state['current_build'] == 0
    assert state['current_label'] == f'v{metadata.VERSION}'
    assert state['frozen'] is False and state['can_install'] is False
    assert state['asset_name'] == ''


def test_check_reports_available_uptodate_and_failures(monkeypatch, fake_updater):
    service = UpdateService()
    state = service.check()
    assert state['phase'] == 'available'
    assert state['checked'] is True and state['available'] is True
    latest = state['latest']
    assert latest['tag'] == 'auto-23'
    assert latest['build'] == 23
    assert latest['name'] == RELEASE['name']
    assert latest['notes'] == RELEASE['notes']
    assert latest['published_at'] == RELEASE['published_at']
    assert 'assets' not in json.dumps(state)
    assert 'example.invalid' not in json.dumps(state)

    fake_updater['newer'] = False
    state = service.check()
    assert state['phase'] == 'uptodate'
    assert state['available'] is False

    fake_updater['latest'] = None
    state = service.check()
    assert state['phase'] == 'failed'
    assert state['error_kind'] == 'check'
    assert state['error'] == 'check_failed'
    assert state['available'] is False

    def _boom(*_args, **_kwargs):
        raise RuntimeError('offline')

    monkeypatch.setattr(update_module.updater, 'check_latest', _boom)
    state = service.check()
    assert state['phase'] == 'failed' and state['error_kind'] == 'check'


def test_install_rejects_source_mode_and_missing_update(fake_updater):
    service = UpdateService()
    fake_updater['frozen'] = False
    result = service.install()
    assert result['ok'] is False and result['reason'] == 'not_frozen'
    assert fake_updater['download_calls'] == []

    fake_updater['frozen'] = True
    result = service.install()
    assert result['ok'] is False and result['reason'] == 'no_update'

    service.check()
    fake_updater['asset_url'] = ''
    result = service.install()
    assert result['ok'] is False and result['reason'] == 'no_asset'
    state = result['state']
    assert state['phase'] == 'failed'
    assert state['error_kind'] == 'install' and state['error'] == 'no_asset'
    assert fake_updater['download_calls'] == []


def test_install_downloads_extracts_and_restart_swaps(fake_updater):
    exited = threading.Event()
    service = UpdateService()
    service.set_exit_callback(exited.set)
    assert service.check()['phase'] == 'available'

    result = service.install()
    assert result['ok'] is True
    assert _wait_for(
        lambda: service.state()['phase'] == 'restart_required')
    # Installing now only stages the update; the user confirms the restart.
    assert not exited.wait(0.2)
    assert fake_updater['download_calls'] == [{
        'url': 'https://example.invalid/UAV_Browser.zip',
        'dest': fake_updater['staged'],
        'expected': 'a' * 64,
    }]
    assert fake_updater['checksum_calls'][-1]['name'] == 'UAV_Browser.zip'
    assert len(fake_updater['extract_calls']) == 1
    assert fake_updater['extract_calls'][0]['archive'] == fake_updater['staged']
    assert fake_updater['apply_calls'] == []
    state = service.state()
    assert state['phase'] == 'restart_required'
    assert state['restart_required'] is True
    assert state['can_restart'] is True
    assert state['progress'] == 100
    assert state['downloaded'] == 10 and state['total'] == 10
    assert state['available'] is True
    assert 'assets' not in json.dumps(state)
    assert 'example.invalid' not in json.dumps(state)

    # A manual check while restart is pending must keep the restart state.
    assert service.check()['phase'] == 'restart_required'
    assert service.install()['state']['phase'] == 'restart_required'

    result = service.restart()
    assert result['ok'] is True
    assert _wait_for(exited.is_set), 'exit callback was not invoked'
    assert fake_updater['apply_calls'] == [fake_updater['payload']]
    assert service.state()['phase'] == 'restarting'


def test_update_service_reports_staged_update_on_startup(fake_updater):
    fake_updater['pending'] = {
        'payload_dir': fake_updater['payload'],
        'tag': 'auto-23', 'version': 'auto-23', 'build': 23,
    }
    service = UpdateService()
    state = service.state()
    assert state['phase'] == 'restart_required'
    assert state['restart_required'] is True
    assert state['can_restart'] is True
    assert state['available'] is True
    assert state['latest']['tag'] == 'auto-23'
    assert service.check()['phase'] == 'restart_required'
    assert service.install()['ok'] is True
    assert service.install()['state']['phase'] == 'restart_required'
    assert fake_updater['download_calls'] == []


def test_install_without_checksum_passes_none(fake_updater):
    fake_updater['expected_sha'] = ''
    service = UpdateService()
    service.check()
    service.install()
    assert _wait_for(lambda: service.state()['phase'] == 'restart_required')
    assert fake_updater['download_calls'][0]['expected'] is None


@pytest.mark.parametrize('scenario', [
    'download_false', 'download_raises', 'extract_false',
])
def test_install_failures_are_reported_without_restart(fake_updater, scenario):
    exited = threading.Event()
    service = UpdateService()
    service.set_exit_callback(exited.set)
    service.check()
    if scenario == 'download_false':
        fake_updater['download_ok'] = False
    elif scenario == 'download_raises':
        fake_updater['download_error'] = OSError('disk full')
    else:
        fake_updater['extract_ok'] = False
    result = service.install()
    assert result['ok'] is True
    assert _wait_for(lambda: service.state()['phase'] == 'failed')
    state = service.state()
    assert state['error_kind'] == 'install'
    assert state['error'] in {'download_failed', 'extract_failed'}
    assert not exited.wait(0.3)
    assert fake_updater['clear_calls'] >= 1
    if scenario == 'extract_false':
        assert state['error'] == 'extract_failed'
    else:
        assert state['error'] == 'download_failed'


def test_restart_failure_keeps_pending_update_and_reports_error(fake_updater):
    exited = threading.Event()
    service = UpdateService()
    service.set_exit_callback(exited.set)
    service.check()
    service.install()
    assert _wait_for(lambda: service.state()['phase'] == 'restart_required')
    fake_updater['apply_ok'] = False
    result = service.restart()
    assert result['ok'] is False and result['reason'] == 'apply_failed'
    state = service.state()
    assert state['phase'] == 'failed'
    assert state['error'] == 'apply_failed' and state['error_kind'] == 'install'
    assert state['restart_required'] is True and state['can_restart'] is True
    assert not exited.wait(0.2)
    # Retry succeeds once the helper can be launched.
    fake_updater['apply_ok'] = True
    assert service.restart()['ok'] is True
    assert _wait_for(exited.is_set)


def test_install_is_idempotent_while_downloading(fake_updater):
    gate = threading.Event()
    fake_updater['download_gate'] = gate
    service = UpdateService()
    service.check()
    first = service.install()
    assert first['ok'] is True
    assert fake_updater['download_started'].wait(2)
    second = service.install()
    assert second['ok'] is True
    assert second['state']['phase'] == 'downloading'
    gate.set()
    assert _wait_for(lambda: service.state()['phase'] == 'restart_required')
    assert len(fake_updater['download_calls']) == 1


class _UpdateOnlyService:
    def __init__(self):
        self.downloaded = 0
        self.calls = []

    def update_state(self):
        return {
            'current_version': metadata.VERSION,
            'phase': 'idle',
            'downloaded': self.downloaded,
        }

    def update_check(self):
        self.calls.append('check')
        return {'phase': 'available', 'available': True}

    def update_install(self):
        self.calls.append('install')
        self.downloaded += 1
        return {'ok': True, 'state': {'phase': 'downloading'}}

    def update_restart(self):
        self.calls.append('restart')
        return {'ok': True, 'state': {'phase': 'restarting'}}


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


@pytest.fixture
def update_server():
    service = _UpdateOnlyService()
    server = desktop_server.make_server(service, TOKEN, port=0)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f'http://127.0.0.1:{server.server_port}', service
    finally:
        server.shutdown()
        server.server_close()


def test_update_routes_contract_and_security(update_server):
    base, service = update_server
    assert _post(base, '/api/update/state', {}) == (
        200, {'current_version': metadata.VERSION, 'phase': 'idle',
              'downloaded': 0})
    assert _post(base, '/api/update/check', {}) == (
        200, {'phase': 'available', 'available': True})
    assert _post(base, '/api/update/install', {}) == (
        200, {'ok': True, 'state': {'phase': 'downloading'}})
    assert _post(base, '/api/update/restart', {}) == (
        200, {'ok': True, 'state': {'phase': 'restarting'}})
    assert service.calls == ['check', 'install', 'restart']
    assert _post(base, '/api/update/state', {}, token='') [0] == 401
    assert _post(base, '/api/update/check', {'extra': 1})[0] == 400
    assert _post(base, '/api/update/install', {'extra': 1})[0] == 400
    assert _post(base, '/api/update/restart', {'extra': 1})[0] == 400


def test_desktop_service_update_delegation_and_exit_callback(monkeypatch, tmp_path):
    service = DesktopService(
        dest=str(tmp_path / 'dl'), csv_path=str(tmp_path / 'q.csv'))
    try:
        fake = SimpleNamespace(
            state=lambda: {'phase': 'idle'},
            check=lambda: {'phase': 'uptodate'},
            install=lambda: {'ok': False, 'reason': 'no_update'},
            restart=lambda: {'ok': True, 'reason': ''},
            set_exit_callback=lambda cb: seen.append(cb),
        )
        seen = []
        service._update = fake
        assert service.update_state() == {'phase': 'idle'}
        assert service.update_check() == {'phase': 'uptodate'}
        assert service.update_install() == {'ok': False, 'reason': 'no_update'}
        assert service.update_restart() == {'ok': True, 'reason': ''}
        callback = lambda: None
        service.set_exit_callback(callback)
        assert seen == [callback]
        # The default service starts with update routes available.
        service._update = None
        state = service.update_state()
        assert state['phase'] == 'idle'
        assert state['current_version'] == metadata.VERSION
    finally:
        service.shutdown()


def test_run_window_registers_update_exit_callback(monkeypatch):
    import sys as _sys
    import types

    destroyed = []

    class _Window:
        def destroy(self):
            destroyed.append(True)

    fake_webview = types.ModuleType('webview')
    fake_webview.create_window = lambda *a, **k: _Window()
    started = []
    fake_webview.start = lambda *a, **k: started.append(True)
    monkeypatch.setitem(_sys.modules, 'webview', fake_webview)

    callbacks = []

    class _Service:
        dest = ''

        def set_exit_callback(self, cb):
            callbacks.append(cb)

    shell._run_window('http://127.0.0.1:1/#t=x', _Service())
    assert started == [True]
    assert len(callbacks) == 1 and callable(callbacks[0])
    callbacks[0]()
    assert destroyed == [True]


def test_failed_recheck_keeps_known_update_available(fake_updater):
    service = UpdateService()
    assert service.check()['phase'] == 'available'
    fake_updater['latest'] = None
    state = service.check()
    assert state['phase'] == 'failed'
    assert state['error_kind'] == 'check'
    assert state['available'] is True
    assert state['latest']['tag'] == 'auto-23'
    # The known release can still be installed after the transient failure.
    result = service.install()
    assert result['ok'] is True
    assert _wait_for(lambda: service.state()['phase'] == 'restart_required')


def test_install_uses_selected_alias_asset_for_checksum(fake_updater):
    alias_url = 'https://example.invalid/ALOS_Browser.zip'
    fake_updater['asset_url'] = alias_url
    fake_updater['latest'] = {
        **RELEASE,
        'assets': {'ALOS_Browser.zip': alias_url},
    }
    service = UpdateService()
    service.check()
    service.install()
    assert _wait_for(lambda: service.state()['phase'] == 'restart_required')
    assert fake_updater['checksum_calls'][-1]['name'] == 'ALOS_Browser.zip'
    assert fake_updater['download_calls'][0]['url'] == alias_url


def test_install_fails_closed_when_release_checksum_is_missing(fake_updater):
    service = UpdateService()
    fake_updater['expected_sha'] = ''
    fake_updater['checksum_url'] = 'https://example.invalid/UAV_SHA256SUMS.txt'
    service.check()
    result = service.install()
    assert result['ok'] is True
    assert _wait_for(lambda: service.state()['phase'] == 'failed')
    state = service.state()
    assert state['error'] == 'checksum_failed'
    assert state['error_kind'] == 'install'
    assert fake_updater['download_calls'] == []


def test_install_reports_busy_while_a_check_is_in_flight(fake_updater, monkeypatch):
    gate = threading.Event()
    started = threading.Event()
    original = update_module.updater.check_latest

    def _slow_check(timeout=10):
        started.set()
        gate.wait(3)
        return original(timeout=timeout)

    monkeypatch.setattr(update_module.updater, 'check_latest', _slow_check)
    service = UpdateService()
    worker = threading.Thread(target=service.check, daemon=True)
    worker.start()
    assert started.wait(2)
    result = service.install()
    assert result['ok'] is False
    assert result['reason'] == 'busy'
    gate.set()
    worker.join(2)
    assert not worker.is_alive()
    assert service.state()['phase'] == 'available'


def test_restart_rejects_source_mode_and_missing_update(fake_updater):
    service = UpdateService()
    fake_updater['frozen'] = False
    result = service.restart()
    assert result['ok'] is False and result['reason'] == 'not_frozen'
    fake_updater['frozen'] = True
    result = service.restart()
    assert result['ok'] is False and result['reason'] == 'no_update'


def test_run_browser_mode_uses_update_exit_callback(monkeypatch):
    callbacks = []
    servers = []

    class _Server:
        server_port = 54321

        def serve_forever(self, poll_interval=0.5):
            pass

        def shutdown(self):
            pass

        def server_close(self):
            pass

    class _Service:
        def set_exit_callback(self, cb):
            callbacks.append(cb)

        def shutdown(self):
            pass

        def __init__(self, dest='download', *a, **k):
            pass

    service = _Service()
    monkeypatch.setattr(desktop_server, 'make_server',
                        lambda svc, token: servers.append(svc) or _Server())
    monkeypatch.setattr(
        'uav_downloader.web.desktop_service.DesktopService',
        lambda dest='download', *a, **k: service)

    def opener(url, new=2):
        assert callbacks and callable(callbacks[0])
        callbacks[0]()
        return True

    code = shell.run('', 'D:\\out', mode='browser', opener=opener)
    assert code == 0
    assert servers == [service]
