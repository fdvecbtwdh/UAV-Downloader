"""Offline tests for watch-history storage and its HTTP routes."""
from __future__ import annotations

import json
import threading
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import pytest

from uav_downloader.core import config
from uav_downloader.i18n import locales
from uav_downloader.sites import base as sites_base
from uav_downloader.web import history
from uav_downloader.web.desktop_server import make_server
from uav_downloader.web.desktop_service import DesktopService

TOKEN = 'test-only-Z9k2W5m8P3r6D1v4J7x0N2c5'


@pytest.fixture(autouse=True)
def isolate_config(monkeypatch, tmp_path):
    """Never read or write the real user profile from these tests."""
    monkeypatch.setattr(
        config, 'queue_csv_path',
        lambda: str(tmp_path / 'default_queue.csv'))
    monkeypatch.setattr(
        config, '_ui_prefs_path',
        lambda: str(tmp_path / 'ui_prefs.json'))
    monkeypatch.setattr(
        config, '_cf_store_path',
        lambda: str(tmp_path / 'cf_overrides.json'))
    monkeypatch.setattr(config, 'load_cf_overrides', lambda: None)
    monkeypatch.setattr(config, 'get_ui_lang', lambda: None)
    monkeypatch.setattr(config, 'get_download_directory', lambda: '')
    monkeypatch.setattr(config, 'get_download_concurrency', lambda: 2)
    monkeypatch.setattr(config, 'get_resolution_pref', lambda: 'highest')
    monkeypatch.setattr(config, 'get_speed_limit_mbps', lambda: 0.0)
    monkeypatch.setattr(sites_base, 'set_resolution_pref', lambda value: None)
    monkeypatch.setattr(
        sites_base.speed_limiter, 'set_limit', lambda value: None)
    original_lang = locales.get_lang()
    try:
        yield
    finally:
        locales.set_lang(original_lang)


def test_record_load_dedupe_order_and_cap(tmp_path):
    path = str(tmp_path / 'watch_history.json')
    assert history.load_history(path) == []
    items = history.record_history(
        path, url='https://jable.tv/videos/a/', title='A', site='JableTV',
        thumbnail='https://img.example/a.jpg', duration='12:30',
        watched_at=100.0)
    assert [item['url'] for item in items] == ['https://jable.tv/videos/a/']
    assert items[0] == {
        'url': 'https://jable.tv/videos/a/', 'title': 'A', 'site': 'JableTV',
        'thumbnail': 'https://img.example/a.jpg', 'duration': '12:30',
        'watched_at': 100.0,
    }
    items = history.record_history(
        path, url='https://jable.tv/videos/b/', title='B', watched_at=200.0)
    assert [item['url'] for item in items] == [
        'https://jable.tv/videos/b/', 'https://jable.tv/videos/a/']
    # Re-opening "a" moves it to the top without duplicating.
    items = history.record_history(
        path, url='https://jable.tv/videos/a/', title='A2', watched_at=300.0)
    assert [item['url'] for item in items] == [
        'https://jable.tv/videos/a/', 'https://jable.tv/videos/b/']
    assert items[0]['title'] == 'A2' and items[0]['watched_at'] == 300.0
    import sqlite3
    db_path = tmp_path / 'watch_history.sqlite3'
    assert db_path.is_file()
    with sqlite3.connect(db_path) as conn:
        assert conn.execute('PRAGMA journal_mode').fetchone()[0].lower() == 'wal'
        assert conn.execute(
            'SELECT COUNT(*) FROM history_items').fetchone()[0] == 2
    assert history.load_history(path) == items

    for index in range(history.MAX_HISTORY + 5):
        history.record_history(
            path, url=f'https://jable.tv/videos/x{index}/', title='X')
    capped = history.load_history(path)
    assert len(capped) == history.MAX_HISTORY
    assert capped[0]['url'] == (
        f'https://jable.tv/videos/x{history.MAX_HISTORY + 4}/')

    history.clear_history(path)
    assert history.load_history(path) == []
    with sqlite3.connect(db_path) as conn:
        assert conn.execute(
            'SELECT COUNT(*) FROM history_items').fetchone()[0] == 0


def test_corrupt_and_invalid_entries_are_tolerated(tmp_path):
    path = tmp_path / 'watch_history.json'
    path.write_text('{broken', encoding='utf-8')
    assert history.load_history(str(path)) == []
    path.write_text(json.dumps({'items': [
        None, {'url': ''}, {'url': 5},
        {'url': 'https://jable.tv/videos/ok/', 'title': 5, 'watched_at': 'nope'},
        {'url': 'https://jable.tv/videos/ok/', 'title': 'dup'},
    ]}), encoding='utf-8')
    items = history.load_history(str(path))
    assert len(items) == 1
    assert items[0]['title'] == '' and items[0]['watched_at'] == 0.0
    with pytest.raises(ValueError):
        history.record_history(str(path), url='')
    with pytest.raises(ValueError):
        history.record_history(str(path), url=123)
    # Saving to an unusable target (a directory) must not raise.
    directory = tmp_path / 'as-dir'
    directory.mkdir()
    history._save_history(str(directory), [])
    assert history.load_history(str(directory)) == []


class FakeManager:
    def __init__(self):
        self.items = []

    def get_items(self):
        return list(self.items)

    def save_csv(self, path):
        pass

    active_count = 0
    pending_count = 0


def post(base, path, data, *, auth=True):
    body = json.dumps(data).encode('utf-8') if data is not None else None
    headers = {'Content-Type': 'application/json'}
    if auth:
        headers['Authorization'] = 'Bearer ' + TOKEN
    request = Request(base + path, data=body, headers=headers, method='POST')
    try:
        with urlopen(request, timeout=4) as response:
            return response.status, response.read()
    except HTTPError as exc:
        with exc:
            return exc.code, exc.read()


@pytest.fixture
def server_factory():
    servers = []

    def start(service):
        srv = make_server(service, TOKEN, port=0)
        thread = threading.Thread(target=srv.serve_forever, daemon=True)
        thread.start()
        servers.append(srv)
        return f'http://127.0.0.1:{srv.server_port}'

    yield start
    for srv in servers:
        srv.shutdown()
        srv.server_close()


def test_history_http_routes(tmp_path, server_factory):
    service = DesktopService(
        dest=str(tmp_path / 'dl'), csv_path=str(tmp_path / 'q.csv'),
        manager=FakeManager())
    base = server_factory(service)

    status, body = post(base, '/api/history', {})
    assert status == 200 and json.loads(body) == {'items': []}
    assert post(base, '/api/history', {}, auth=False)[0] == 401

    thumb = 'https://img.example.com/a.jpg'
    status, body = post(base, '/api/history/add', {
        'url': 'https://jable.tv/videos/a/',
        'title': 'Video A', 'site': 'JableTV',
        'thumbnail': thumb, 'duration': '12:30',
    })
    assert status == 200
    items = json.loads(body)['items']
    assert len(items) == 1
    assert items[0]['url'] == 'https://jable.tv/videos/a/'
    assert items[0]['title'] == 'Video A' and items[0]['site'] == 'JableTV'
    assert items[0]['thumbnail'] == thumb
    assert items[0]['duration'] == '12:30'
    assert isinstance(items[0]['watched_at'], float)
    assert service._is_thumbnail_allowed(thumb)
    assert (tmp_path / 'watch_history.sqlite3').is_file()

    # Same URL again updates in place instead of duplicating.
    status, body = post(base, '/api/history/add', {
        'url': 'https://jable.tv/videos/a/', 'title': 'Video A updated'})
    items = json.loads(body)['items']
    assert len(items) == 1 and items[0]['title'] == 'Video A updated'
    assert items[0]['thumbnail'] == ''

    # Listing re-allows stored thumbnails for the /api/thumb allowlist.
    thumb_b = 'https://img.example.com/b.jpg'
    post(base, '/api/history/add', {
        'url': 'https://jable.tv/videos/b/', 'title': 'Video B',
        'thumbnail': thumb_b})
    service._thumb_allow.clear()
    status, body = post(base, '/api/history', {})
    assert status == 200 and len(json.loads(body)['items']) == 2
    assert service._is_thumbnail_allowed(thumb_b)

    for bad in (
            {},
            {'url': ''},
            {'url': 'ftp://example.com/x'},
            {'url': 'https://exa mple.com/'},
            {'url': 5},
            {'url': 'https://jable.tv/videos/x/', 'title': 5},
            {'url': 'https://jable.tv/videos/x/', 'title': 'a\nb'},
            {'url': 'https://jable.tv/videos/x/', 'extra': 1}):
        assert post(base, '/api/history/add', bad)[0] == 400, bad
    assert post(base, '/api/history/add',
                {'url': 'https://jable.tv/videos/x/'}, auth=False)[0] == 401

    status, body = post(base, '/api/history/clear', {})
    assert status == 200 and json.loads(body) == {'items': []}
    assert json.loads(post(base, '/api/history', {})[1]) == {'items': []}
    assert post(base, '/api/history/clear', {'extra': 1})[0] == 400
    assert post(base, '/api/history/clear', {}, auth=False)[0] == 401
