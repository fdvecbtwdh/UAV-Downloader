"""Offline tests for the merged HTML Watcher backend and its server routes."""
from __future__ import annotations

import json
import threading
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import pytest

from uav_downloader.apps import watch as app_watch
from uav_downloader.web import watcher
from uav_downloader.web.desktop_server import make_server

TOKEN = 'test-only-Z9k2W5m8P3r6D1v4J7x0N2c5'


@pytest.fixture
def watcher_paths(tmp_path, monkeypatch):
    state_dir = tmp_path / 'watch'
    state_dir.mkdir()
    monkeypatch.setattr(app_watch, 'STATE_DIR', str(state_dir))
    monkeypatch.setattr(app_watch, 'CONFIG_PATH', str(state_dir / 'config.json'))
    monkeypatch.setattr(app_watch, 'SEEN_PATH', str(state_dir / 'seen.json'))
    return tmp_path


class FakeWorker:
    instances = []

    def __init__(self, log_fn, status_fn=None):
        self.log_fn = log_fn
        self.status_fn = status_fn
        self.calls = []
        self.running = False
        self.monitoring = False
        self.scanning = False
        self.progress = None
        self.scan_state = None
        self.generation = 0
        self.stop_result = None
        FakeWorker.instances.append(self)

    @property
    def run_generation(self):
        return self.generation

    def start_monitoring(self):
        self.calls.append('start_monitoring')
        if self.stop_result is False:
            return False
        self.running = True
        self.monitoring = True
        self.generation += 1
        return True

    def start_once(self):
        self.calls.append('start_once')
        self.running = True
        self.monitoring = False
        return True

    def stop(self):
        self.calls.append('stop')
        self.running = False
        self.monitoring = False

    def cancel_active_download(self):
        self.calls.append('cancel_active_download')

    def is_running(self):
        return self.running

    def is_monitoring(self):
        return self.monitoring

    def is_scanning(self):
        return self.scanning

    def request_scan_now(self):
        self.calls.append('request_scan_now')
        return 'queued'

    def notify_schedule_changed(self):
        self.calls.append('notify_schedule_changed')

    def wait_until_stopped(self, timeout=None):
        self.calls.append(('wait_until_stopped', timeout))
        return True

    def get_progress(self):
        return self.progress

    def get_scan_state(self):
        return self.scan_state


@pytest.fixture
def fake_worker(watcher_paths, monkeypatch):
    FakeWorker.instances = []
    monkeypatch.setattr(app_watch, 'SmallToolWorker', FakeWorker)
    return FakeWorker


def _service():
    return watcher.WatcherService()


def test_catalog_lists_all_sites_and_stable_keys(fake_worker):
    service = _service()
    catalog = service.catalog()
    names = [site['name'] for site in catalog['sites']]
    assert names == ['JableTV', 'MissAV', 'SupJav', 'Hanime1', 'Huangguo']
    for site in catalog['sites']:
        assert site['groups']
        for group in site['groups']:
            assert group['label'] and group['targets']
            for target in group['targets']:
                assert target['key'] == f"{site['name']}|{target['id']}"
                assert target['label'] and target['name']


def test_state_defaults_and_incremental_logs_and_status(fake_worker, monkeypatch):
    service = _service()
    monkeypatch.setattr(
        app_watch, 'T', lambda key, **kwargs: f'{key}:{kwargs}')
    state = service.state(0)
    assert state['config']['subtitle_mode'] == 'none'
    assert state['config']['scan_schedule']['mode'] == 'interval'
    assert state['worker']['running'] is False
    assert state['worker']['status']['key'] == 'st_idle'
    assert state['logs'] == []
    assert state['log_seq'] == 0
    assert state['timezone']['offset'].startswith(('+', '-'))
    assert isinstance(state['schedule']['summary'], str)

    worker = FakeWorker.instances[0]
    worker.log_fn('hello')
    worker.generation = 1
    worker.status_fn('st_scanning', '#fff', 1)
    worker.progress = (12, 100, 1536.0, 'Example Video')
    worker.scan_state = ('JableTV', 'Feeds', 2, 7)
    worker.running = True
    worker.monitoring = True
    worker.scanning = True
    state = service.state(0)
    assert len(state['logs']) == 1 and state['logs'][0].endswith('hello')
    first_seq = state['log_seq']
    assert state['worker']['progress'] == {
        'done': 12, 'total': 100, 'speed': 1536.0, 'title': 'Example Video'}
    assert state['worker']['scan_state'] == {
        'site': 'JableTV', 'category': 'Feeds', 'page': 2, 'eligible_count': 7}
    assert state['worker']['status']['key'] == 'st_scanning'
    assert state['worker']['running'] is True
    assert state['worker']['monitoring'] is True
    assert state['worker']['scanning'] is True
    assert service.state(first_seq)['logs'] == []

    worker.running = False
    worker.status_fn('st_stopping', '', 1)
    assert service.state(first_seq)['worker']['status']['key'] == 'st_stopped'
    with pytest.raises(ValueError):
        service.state(-1)
    with pytest.raises(ValueError):
        service.state(True)


def test_save_config_validates_and_normalizes(fake_worker, watcher_paths):
    service = _service()
    bad_patches = [
        {},
        {'bogus': 1},
        {'baseline_date': '2026/12/20'},
        {'scan_schedule': {'mode': 'weekly'}},
        {'scan_schedule': {'mode': 'interval', 'interval_hours': 0}},
        {'scan_schedule': {'mode': 'daily', 'daily_time': '25:00'}},
        {'huangguo_collection': 'yes'},
        {'version_preference': 5},
        {'selected_targets': 'x'},
        {'site_settings': []},
        {'site_settings': {'JableTV': {'baseline_date': 'bad'}}},
        {'output_folder': 'bad\x01path'},
    ]
    for patch in bad_patches:
        with pytest.raises(ValueError):
            service.save_config(patch)
    result = service.save_config({
        'output_folder': '  C:/videos  ',
        'baseline_date': '2026-12-01',
        'version_preference': 'all',
        'subtitle_mode': 'zh',
        'huangguo_collection': True,
        'site_settings': {
            'JableTV': {'output_folder': 'C:/jable', 'baseline_date': '2026-11-01'},
            'UnknownSite': {'output_folder': 'C:/x'},
        },
        'scan_schedule': {
            'mode': 'daily', 'interval_hours': 12, 'daily_time': '07:30'},
        'selected_targets': [
            {'site': 'JableTV', 'id': 'feed:latest', 'category': 'x'},
            {'site': 'JableTV', 'id': 'feed:latest'},
            {'site': 'MissAV', 'id': 'role:no-such-role'},
            {'site': 'BadSite', 'id': 'feed:latest'},
        ],
    })
    assert result == {'ok': True}
    state = service.state(0)
    cfg = state['config']
    assert cfg['output_folder'] == 'C:/videos'
    assert cfg['baseline_date'] == '2026-12-01'
    assert cfg['version_preference'] == 'all'
    assert cfg['subtitle_mode'] == 'zh'
    assert cfg['huangguo_collection'] is True
    assert cfg['site_settings'] == {
        'JableTV': {'output_folder': 'C:/jable', 'baseline_date': '2026-11-01'}}
    assert cfg['scan_schedule'] == {
        'mode': 'daily', 'interval_hours': 12, 'daily_time': '07:30'}
    assert cfg['selected_targets'] == [{
        'site': 'JableTV', 'id': 'feed:latest', 'category': '最近更新'}]
    assert state['selected_keys'] == ['JableTV|feed:latest']
    worker = FakeWorker.instances[0]
    assert 'notify_schedule_changed' in worker.calls
    # Changing version preference resets first_run_done; same value does not.
    app_watch.update_config({'first_run_done': True})
    service.save_config({'version_preference': 'all'})
    assert app_watch.load_config()['first_run_done'] is True
    service.save_config({'version_preference': 'uncensored'})
    assert app_watch.load_config()['first_run_done'] is False


def test_start_stop_and_scan_now_actions(fake_worker, watcher_paths):
    service = _service()
    # No targets yet.
    assert service.start() == {
        'ok': False, 'code': 'no_targets', 'error': service._t('st_no_cat_msg')}
    assert service.scan_now()['code'] == 'no_targets'

    service.save_config({
        'output_folder': str(watcher_paths / 'downloads'),
        'baseline_date': '2026-12-01',
        'selected_targets': [{'site': 'JableTV', 'id': 'feed:latest'}],
    })
    result = service.start()
    assert result == {'ok': True}
    worker = FakeWorker.instances[0]
    assert 'start_monitoring' in worker.calls
    state = service.state(0)
    assert state['worker']['running'] is True
    assert state['worker']['status']['key'] in {
        'st_waiting_schedule', 'st_scanning'}
    assert any('st_started_msg' in line or '[' in line
               for line in state['logs'])

    # Check-now while monitoring just requests a scan.
    assert service.scan_now() == {'ok': True, 'mode': 'queued'}
    assert 'request_scan_now' in worker.calls

    assert service.stop()['ok'] is True
    assert 'stop' in worker.calls and 'cancel_active_download' in worker.calls
    assert service.state(0)['worker']['status']['key'] == 'st_stopped'
    assert service.stop()['was_running'] is False

    # Check-now from stopped starts a one-off scan.
    worker.running = False
    assert service.scan_now() == {'ok': True, 'mode': 'started'}
    assert worker.calls[-1] == 'start_once' or 'start_once' in worker.calls
    assert service.state(0)['worker']['status']['key'] == 'st_scanning'
    service.shutdown()
    assert any(isinstance(call, tuple) and call[0] == 'wait_until_stopped'
               for call in worker.calls)


def test_start_reports_folder_error_and_busy_worker(fake_worker, watcher_paths):
    service = _service()
    blocker = watcher_paths / 'blocker'
    blocker.write_text('not a directory', encoding='utf-8')
    service.save_config({
        'output_folder': str(blocker / 'sub'),
        'baseline_date': '2026-12-01',
        'selected_targets': [{'site': 'JableTV', 'id': 'feed:latest'}],
    })
    result = service.start()
    assert result['ok'] is False and result['code'] == 'folder_error'
    assert result['error']

    good = watcher_paths / 'downloads'
    service.save_config({'output_folder': str(good)})
    worker = FakeWorker.instances[0]
    worker.running = True
    assert service.start() == {'ok': False, 'code': 'running'}
    worker.running = False
    worker.stop_result = False
    worker.running = False
    assert service.start() == {'ok': False, 'code': 'running'}
    worker.stop_result = None


# ── Desktop server routes ────────────────────────────────────────────────
class StubWatcherService:
    def __init__(self):
        self.calls = []
        self.error = None

    def watcher_catalog(self):
        self.calls.append(('catalog',))
        if self.error:
            raise self.error
        return {'sites': []}

    def watcher_state(self, since=0):
        if isinstance(since, bool) or not isinstance(since, int) or since < 0:
            raise ValueError('Invalid watcher log cursor')
        self.calls.append(('state', since))
        return {'config': {}, 'logs': [], 'log_seq': 0, 'since': since}

    def watcher_config(self, patch):
        self.calls.append(('config', patch))
        return {'ok': True}

    def watcher_start(self):
        self.calls.append(('start',))
        return {'ok': True}

    def watcher_stop(self):
        self.calls.append(('stop',))
        return {'ok': True}

    def watcher_scan_now(self):
        self.calls.append(('scan_now',))
        return {'ok': True, 'mode': 'started'}


@pytest.fixture
def watcher_server():
    service = StubWatcherService()
    server = make_server(service, TOKEN, port=0)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f'http://127.0.0.1:{server.server_port}', service
    server.shutdown()
    server.server_close()


def _http(base, path, *, method='POST', data=None, auth=False):
    body = None
    headers = {}
    if data is not None:
        body = json.dumps(data).encode('utf-8')
        headers['Content-Type'] = 'application/json'
    if auth:
        headers['Authorization'] = 'Bearer ' + TOKEN
    request = Request(base + path, data=body, headers=headers, method=method)
    try:
        with urlopen(request, timeout=10) as response:
            return response.status, response.read()
    except HTTPError as exc:
        return exc.code, exc.read()


def test_watcher_server_routes_and_validation(watcher_server):
    base, service = watcher_server
    status, body = _http(base, '/api/watcher/catalog', data={}, auth=True)
    assert status == 200 and json.loads(body) == {'sites': []}
    assert _http(base, '/api/watcher/catalog', data={})[0] == 401

    status, body = _http(base, '/api/watcher/state', data={'since': 5}, auth=True)
    assert status == 200 and json.loads(body)['since'] == 5
    assert _http(base, '/api/watcher/state', data={'since': -1}, auth=True)[0] == 400
    assert _http(base, '/api/watcher/state', data={'since': 'x'}, auth=True)[0] == 400

    status, body = _http(
        base, '/api/watcher/config',
        data={'subtitle_mode': 'ja'}, auth=True)
    assert status == 200 and json.loads(body) == {'ok': True}
    assert _http(base, '/api/watcher/config', data={}, auth=True)[0] == 400
    assert _http(base, '/api/watcher/config',
                 data={'bogus': 1}, auth=True)[0] == 400
    assert ('config', {'subtitle_mode': 'ja'}) in service.calls

    for path, expected in (
            ('/api/watcher/start', {'ok': True}),
            ('/api/watcher/stop', {'ok': True}),
            ('/api/watcher/scan_now', {'ok': True, 'mode': 'started'})):
        status, body = _http(base, path, data={}, auth=True)
        assert status == 200 and json.loads(body) == expected
        assert _http(base, path, data={})[0] == 401
        assert _http(base, path, data={'extra': 1}, auth=True)[0] == 400

    service.error = RuntimeError('boom')
    assert _http(base, '/api/watcher/catalog', data={}, auth=True)[0] == 500
