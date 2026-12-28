"""Offline tests for the Library tab backend (scan, covers, HTTP routes)."""
from __future__ import annotations

import io
import json
import os
import re
import threading
from types import SimpleNamespace
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import pytest
from PIL import Image

from uav_downloader.core import config
from uav_downloader.i18n import locales
from uav_downloader.sites import base as sites_base
from uav_downloader.web import library
from uav_downloader.web.desktop_server import make_server
from uav_downloader.web.desktop_service import DesktopService


TOKEN = 'test-only-Z9k2W5m8P3r6D1v4J7x0N2c5'
ITEM_KEYS = {
    'name', 'stem', 'title', 'site', 'resolution', 'url', 'size', 'mtime',
    'cover', 'has_cover', 'cover_url', 'subtitles',
}
INDEX_ENTRY_KEYS = {
    'title', 'site', 'resolution', 'url', 'cover', 'cover_url',
    'size', 'mtime', 'subtitles', 'updated_at',
}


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


def make_item(url='https://hanime1.me/watch?v=1', name='', site='Hanime1',
              resolution='1080p', thumbnail=''):
    return SimpleNamespace(
        url=url, name=name, site=site,
        resolution=resolution, thumbnail=thumbnail)


def write_video(root, name, content=b'video-bytes', mtime=None):
    path = root / name
    path.write_bytes(content)
    if mtime is not None:
        os.utime(path, (mtime, mtime))
    return path


def jpeg_bytes(color=(1, 2, 3), size=(8, 6)):
    buffer = io.BytesIO()
    Image.new('RGB', size, color).save(buffer, 'JPEG', quality=85)
    return buffer.getvalue()


def assert_item_schema(item):
    assert set(item) == ITEM_KEYS
    for key in (
            'name', 'stem', 'title', 'site', 'resolution', 'url',
            'cover', 'cover_url'):
        assert isinstance(item[key], str), (key, item)
    assert isinstance(item['size'], int) and not isinstance(item['size'], bool)
    assert isinstance(item['mtime'], float)
    assert isinstance(item['has_cover'], bool)
    assert isinstance(item['subtitles'], list)
    assert all(isinstance(lang, str) for lang in item['subtitles'])


# ── scan_library ────────────────────────────────────────────────────

def test_scan_library_lists_videos_subtitles_and_covers(tmp_path):
    root = tmp_path / 'lib'
    root.mkdir()
    idx = tmp_path / 'library_index.json'
    write_video(root, 'Video A.mp4', b'aaaa', mtime=1_700_000_000)
    write_video(root, 'Video B.mkv', b'bbbbbb', mtime=1_700_000_100)
    (root / 'notes.txt').write_text('notes', encoding='utf-8')
    (root / 'Video A.srt').write_text('srt', encoding='utf-8')
    (root / 'Video A.jpg').write_bytes(jpeg_bytes())
    (root / 'Video B.mp4.part').write_bytes(b'partial')
    (root / '.hidden.mp4').write_bytes(b'hidden')
    (root / 'orphan.jpg').write_bytes(jpeg_bytes())
    # Subtitles created out of order to check the ja, en, zh-TW ordering.
    (root / 'Video A.zh-TW.srt').write_text('zh', encoding='utf-8')
    (root / 'Video A.en.srt').write_text('en', encoding='utf-8')
    (root / 'Video A.ja.srt').write_text('ja', encoding='utf-8')
    (root / 'Video B.ja.srt').write_text('ja', encoding='utf-8')

    queue_items = [
        make_item(
            url='https://hanime1.me/watch?v=b', name='Video B',
            site='Hanime1', resolution='720',
            thumbnail='https://cdn.example.com/b.jpg'),
        make_item(
            url='https://jable.tv/videos/unmatched/',
            name='Totally Unrelated Name', site='JableTV',
            resolution='480', thumbnail='https://cdn.example.com/u.jpg'),
    ]
    payload = library.scan_library(str(root), queue_items, str(idx))
    assert set(payload) == {
        'dest', 'index_path', 'items', 'missing_covers', 'cover_sources'}
    assert payload['dest'] == os.path.abspath(str(root))
    assert payload['index_path'] == str(idx)
    items = payload['items']
    assert [item['name'] for item in items] == ['Video B.mkv', 'Video A.mp4']
    assert all(isinstance(item['mtime'], float) for item in items)
    assert all(isinstance(item['size'], int) for item in items)
    for item in items:
        assert_item_schema(item)

    a = items[1]
    assert a['stem'] == 'Video A'
    assert a['title'] == 'Video A'
    assert a['has_cover'] is True
    assert a['cover'] == 'Video A.jpg'
    assert a['cover_url'] == ''
    assert a['subtitles'] == ['ja', 'en', 'zh-TW']
    assert a['size'] == 4
    assert a['site'] == '' and a['url'] == '' and a['resolution'] == ''

    b = items[0]
    assert b['stem'] == 'Video B'
    assert b['title'] == 'Video B'
    assert b['has_cover'] is False
    assert b['cover'] == ''
    assert b['site'] == 'Hanime1'
    assert b['resolution'] == '720'
    assert b['url'] == 'https://hanime1.me/watch?v=b'
    assert b['cover_url'] == 'https://cdn.example.com/b.jpg'
    assert b['subtitles'] == ['ja']
    assert b['size'] == 6

    assert payload['missing_covers'] == 1
    assert payload['cover_sources'] == 1


def test_scan_library_accepts_cjk_and_punctuation_names(tmp_path):
    root = tmp_path / 'lib'
    root.mkdir()
    idx = tmp_path / 'index.json'
    write_video(root, '中文標題 第1話.mp4')
    item = make_item(
        url='https://hanime1.me/watch?v=zh1',
        name='中文標題：第1話！', site='', resolution='720',
        thumbnail='https://cdn.example.com/zh.jpg')
    payload = library.scan_library(str(root), [item], str(idx))
    [row] = payload['items']
    assert row['title'] == '中文標題：第1話！'
    assert row['site'] == 'Hanime1'
    assert row['url'] == 'https://hanime1.me/watch?v=zh1'
    assert row['resolution'] == '720'
    assert row['cover_url'] == 'https://cdn.example.com/zh.jpg'


def test_queue_matching_prefix_truncation_and_rejections(tmp_path):
    # Long prefix: candidate with the longest common prefix wins.
    root = tmp_path / 'prefix'
    root.mkdir()
    idx = tmp_path / 'prefix.json'
    write_video(root, 'abcdefghijklmnopqrstuvwxyz.mp4')
    short = make_item(
        url='https://jable.tv/videos/aaa/', name='abcdefghijklmno',
        site='JableTV', resolution='480',
        thumbnail='https://cdn.example.com/short.jpg')
    long = make_item(
        url='https://jable.tv/videos/zzz/', name='abcdefghijklmnopqrst',
        site='JableTV', resolution='1080',
        thumbnail='https://cdn.example.com/long.jpg')
    [row] = library.scan_library(
        str(root), [short, long], str(idx))['items']
    assert row['title'] == 'abcdefghijklmnopqrst'
    assert row['url'] == 'https://jable.tv/videos/zzz/'
    assert row['resolution'] == '1080'

    # Truncated on-disk filename matches a longer queue name (min >= 12).
    root2 = tmp_path / 'truncated'
    root2.mkdir()
    write_video(root2, 'abcdefghijklmnopqrst.mp4')
    full = make_item(
        url='https://jable.tv/videos/full/',
        name='abcdefghijklmnopqrstuvwxyz0123456789',
        site='JableTV', resolution='720',
        thumbnail='https://cdn.example.com/full.jpg')
    [row2] = library.scan_library(
        str(root2), [full], str(tmp_path / 'truncated.json'))['items']
    assert row2['title'] == 'abcdefghijklmnopqrstuvwxyz0123456789'
    assert row2['url'] == 'https://jable.tv/videos/full/'

    # Short prefix is not enough; fall back to the filename stem.
    root3 = tmp_path / 'short'
    root3.mkdir()
    write_video(root3, 'abcdef.mp4')
    payload3 = library.scan_library(
        str(root3),
        [make_item(url='https://jable.tv/videos/short/', name='abc',
                   site='JableTV', resolution='480',
                   thumbnail='https://cdn.example.com/x.jpg'),
         make_item(url='https://jable.tv/videos/one/', name='a!',
                   site='JableTV', resolution='480',
                   thumbnail='https://cdn.example.com/y.jpg')],
        str(tmp_path / 'short.json'))
    [row3] = payload3['items']
    assert row3['title'] == 'abcdef'
    assert row3['url'] == '' and row3['site'] == ''
    assert row3['resolution'] == '' and row3['cover_url'] == ''
    assert payload3['cover_sources'] == 0

    # Exact short match is still accepted (key length >= 2).
    root4 = tmp_path / 'exactshort'
    root4.mkdir()
    write_video(root4, 'ab.mp4')
    [row4] = library.scan_library(
        str(root4),
        [make_item(url='https://hanime1.me/watch?v=ab', name='A-B',
                   site='Hanime1', resolution='720', thumbnail='')],
        str(tmp_path / 'exactshort.json'))['items']
    assert row4['title'] == 'A-B'

    # Tie-break by item URL (smaller URL wins deterministically).
    root5 = tmp_path / 'tie'
    root5.mkdir()
    write_video(root5, 'abcdefghijklmnop.mp4')
    [row5] = library.scan_library(
        str(root5),
        [make_item(url='https://jable.tv/videos/bbb/',
                   name='abcdefghijklmnop', site='JableTV'),
         make_item(url='https://jable.tv/videos/aaa/',
                   name='abcdefghijklmnop', site='JableTV')],
        str(tmp_path / 'tie.json'))['items']
    assert row5['url'] == 'https://jable.tv/videos/aaa/'


def test_index_persistence_pruning_and_saved_fallback(tmp_path, monkeypatch):
    root = tmp_path / 'lib'
    root.mkdir()
    idx = tmp_path / 'custom' / 'library_index.json'
    monkeypatch.setattr(library, 'index_path', lambda: str(idx))
    write_video(root, 'clip.mp4', b'clip', mtime=1_700_000_000)
    (root / 'clip.jpg').write_bytes(jpeg_bytes())
    item = make_item(
        url='https://hanime1.me/watch?v=clip', name='clip', site='Hanime1',
        resolution='1080p', thumbnail='https://cdn.example.com/clip.jpg')

    first = library.scan_library(str(root), [item])
    assert idx.exists()
    assert first['index_path'] == str(idx)
    raw = json.loads(idx.read_text(encoding='utf-8'))
    assert raw['version'] == 1
    root_key = os.path.normcase(os.path.abspath(str(root)))
    assert root_key in raw['roots']
    entry = raw['roots'][root_key]['entries']['clip.mp4']
    assert set(entry) == INDEX_ENTRY_KEYS
    assert entry['title'] == 'clip'
    assert entry['site'] == 'Hanime1'
    assert entry['url'] == 'https://hanime1.me/watch?v=clip'
    assert entry['cover'] == 'clip.jpg'
    assert entry['cover_url'] == 'https://cdn.example.com/clip.jpg'
    assert entry['subtitles'] == []
    assert isinstance(entry['updated_at'], (int, float))
    assert isinstance(entry['size'], int)
    assert isinstance(entry['mtime'], float)

    # Matching queue entry without a thumbnail keeps the saved cover_url.
    partial = make_item(
        url='', name='clip', site='', resolution='', thumbnail='')
    second = library.scan_library(str(root), [partial])
    [row] = second['items']
    assert row['cover_url'] == 'https://cdn.example.com/clip.jpg'
    assert row['url'] == 'https://hanime1.me/watch?v=clip'
    assert row['site'] == 'Hanime1'
    assert row['resolution'] == '1080p'

    # No queue items at all falls back to the saved index entry.
    third = library.scan_library(str(root), [])
    [row3] = third['items']
    assert row3['title'] == 'clip'
    assert row3['url'] == 'https://hanime1.me/watch?v=clip'
    assert row3['site'] == 'Hanime1'
    assert row3['resolution'] == '1080p'
    assert row3['cover_url'] == 'https://cdn.example.com/clip.jpg'

    # Fresh queue metadata overrides saved values.
    fourth = library.scan_library(
        str(root), [make_item(url='https://jable.tv/videos/new/',
                              name='clip', site='JableTV',
                              resolution='480',
                              thumbnail='https://cdn.example.com/new.jpg')])
    assert fourth['items'][0]['resolution'] == '480'
    assert fourth['items'][0]['site'] == 'JableTV'
    assert fourth['items'][0]['url'] == 'https://jable.tv/videos/new/'
    assert fourth['items'][0]['cover_url'] == (
        'https://cdn.example.com/new.jpg')

    # Deleting the video prunes its index entry.
    (root / 'clip.mp4').unlink()
    library.scan_library(str(root), [item])
    raw_after = json.loads(idx.read_text(encoding='utf-8'))
    assert raw_after['roots'][root_key]['entries'] == {}


def test_corrupt_index_and_write_failures_are_tolerated(tmp_path, monkeypatch):
    root = tmp_path / 'lib'
    root.mkdir()
    write_video(root, 'movie.mp4', b'movie')
    idx = tmp_path / 'library_index.json'
    idx.write_text('{broken json', encoding='utf-8')

    payload = library.scan_library(str(root), [], str(idx))
    assert [item['name'] for item in payload['items']] == ['movie.mp4']
    # The corrupted file was replaced with a valid index after the scan.
    raw = json.loads(idx.read_text(encoding='utf-8'))
    assert raw['version'] == 1
    root_key = os.path.normcase(os.path.abspath(str(root)))
    assert 'movie.mp4' in raw['roots'][root_key]['entries']

    # Missing index location is also fine.
    missing_idx = tmp_path / 'new-dir' / 'library_index.json'
    payload2 = library.scan_library(str(root), [], str(missing_idx))
    assert [item['name'] for item in payload2['items']] == ['movie.mp4']
    assert missing_idx.exists()

    # A patched _save_index that raises must not break scan_library.
    def broken_save(path, data):
        raise OSError('disk full')

    with monkeypatch.context() as patch:
        patch.setattr(library, '_save_index', broken_save)
        payload3 = library.scan_library(
            str(root), [], str(tmp_path / 'x.json'))
        assert [item['name'] for item in payload3['items']] == ['movie.mp4']

    # An index path whose parent is a regular file is also tolerated.
    blocker = tmp_path / 'blocker'
    blocker.write_text('not a directory', encoding='utf-8')
    payload4 = library.scan_library(
        str(root), [], str(blocker / 'library_index.json'))
    assert [item['name'] for item in payload4['items']] == ['movie.mp4']


def test_scan_library_missing_root_creates_no_files(tmp_path):
    root = tmp_path / 'does-not-exist'
    idx = tmp_path / 'nested' / 'library_index.json'
    payload = library.scan_library(str(root), [], str(idx))
    assert payload == {
        'dest': os.path.abspath(str(root)),
        'index_path': str(idx),
        'items': [],
        'missing_covers': 0,
        'cover_sources': 0,
    }
    assert not idx.exists()
    assert not idx.parent.exists()


# ── fetch_missing_covers ────────────────────────────────────────────

def test_fetch_missing_covers_mixed_success_failure_and_retry(
        tmp_path, monkeypatch):
    root = tmp_path / 'lib'
    root.mkdir()
    idx = tmp_path / 'library_index.json'
    write_video(root, 'alpha.mp4', b'a', mtime=1_700_000_001)
    write_video(root, 'beta.mkv', b'b', mtime=1_700_000_002)
    write_video(root, 'gamma.mp4', b'c', mtime=1_700_000_003)
    write_video(root, 'delta.mp4', b'd', mtime=1_700_000_004)
    write_video(root, 'epsilon.mp4', b'e', mtime=1_700_000_005)
    write_video(root, 'done.mp4', b'f', mtime=1_700_000_006)
    (root / 'done.jpg').write_bytes(jpeg_bytes((9, 9, 9)))

    ok1 = 'https://cdn.example.com/ok1.jpg'
    ok2 = 'https://cdn.example.com/ok2.jpg'
    none_url = 'https://cdn.example.com/none.jpg'
    boom_url = 'https://cdn.example.com/boom.jpg'
    done_url = 'https://cdn.example.com/done.jpg'
    items = [
        make_item(url='https://hanime1.me/watch?v=alpha', name='alpha',
                  site='Hanime1', resolution='1080p', thumbnail=ok1),
        make_item(url='https://hanime1.me/watch?v=beta', name='beta',
                  site='Hanime1', resolution='1080p', thumbnail=ok2),
        make_item(url='https://hanime1.me/watch?v=gamma', name='gamma',
                  site='Hanime1', resolution='1080p', thumbnail=none_url),
        make_item(url='https://hanime1.me/watch?v=delta', name='delta',
                  site='Hanime1', resolution='1080p', thumbnail=boom_url),
        make_item(url='https://hanime1.me/watch?v=epsilon', name='epsilon',
                  site='Hanime1', resolution='1080p', thumbnail=''),
        make_item(url='https://hanime1.me/watch?v=done', name='done',
                  site='Hanime1', resolution='1080p', thumbnail=done_url),
    ]

    calls = []
    lock = threading.Lock()

    def fake_fetch(url, site=''):
        with lock:
            calls.append((url, site))
        if url in {ok1, ok2}:
            return Image.new('RGB', (16, 9), (1, 2, 3))
        if url == none_url:
            return None
        if url == boom_url:
            raise RuntimeError('network down')
        return None

    monkeypatch.setattr(library, '_fetch_cover_image', fake_fetch)
    payload = library.fetch_missing_covers(str(root), items, str(idx))
    assert set(payload) == {
        'dest', 'index_path', 'items', 'missing_covers', 'cover_sources',
        'downloaded', 'failed'}
    assert payload['downloaded'] == 2
    assert payload['failed'] == 2
    used = {call[0] for call in calls}
    assert used == {ok1, ok2, none_url, boom_url}
    assert done_url not in used
    assert len(calls) == 4
    assert all(site == 'Hanime1' for _url, site in calls)

    for name in ('alpha.jpg', 'beta.jpg'):
        cover_path = root / name
        assert cover_path.is_file() and cover_path.stat().st_size > 0
        with Image.open(cover_path) as image:
            assert image.format == 'JPEG'
            assert image.size == (16, 9)
    assert not (root / 'gamma.jpg').exists()
    assert not (root / 'delta.jpg').exists()
    assert not any(path.name.endswith('.tmp') for path in root.iterdir())

    by_name = {item['name']: item for item in payload['items']}
    assert by_name['alpha.mp4']['has_cover'] is True
    assert by_name['alpha.mp4']['cover'] == 'alpha.jpg'
    assert by_name['beta.mkv']['has_cover'] is True
    assert by_name['beta.mkv']['cover'] == 'beta.jpg'
    assert by_name['gamma.mp4']['has_cover'] is False
    assert by_name['delta.mp4']['has_cover'] is False
    assert by_name['epsilon.mp4']['cover_url'] == ''
    assert by_name['done.mp4']['has_cover'] is True
    assert payload['missing_covers'] == 3  # gamma, delta, epsilon
    assert payload['cover_sources'] == 2  # gamma, delta

    # A second run only retries the remaining covered sources.
    calls.clear()
    second = library.fetch_missing_covers(str(root), items, str(idx))
    assert second['downloaded'] == 0
    assert second['failed'] == 2
    assert {call[0] for call in calls} == {none_url, boom_url}
    assert len(calls) == 2


def test_fetch_missing_covers_second_call_downloads_zero_and_max_items(
        tmp_path, monkeypatch):
    root = tmp_path / 'lib'
    root.mkdir()
    idx = tmp_path / 'library_index.json'
    write_video(root, 'one.mp4', b'1', mtime=1_700_000_001)
    write_video(root, 'two.mp4', b'2', mtime=1_700_000_002)
    one_url = 'https://cdn.example.com/one.jpg'
    two_url = 'https://cdn.example.com/two.jpg'
    items = [
        make_item(url='https://hanime1.me/watch?v=one', name='one',
                  site='Hanime1', thumbnail=one_url),
        make_item(url='https://hanime1.me/watch?v=two', name='two',
                  site='Hanime1', thumbnail=two_url),
    ]
    calls = []
    lock = threading.Lock()

    def fake_fetch(url, site=''):
        with lock:
            calls.append((url, site))
        return Image.new('RGB', (10, 5), (4, 5, 6))

    monkeypatch.setattr(library, '_fetch_cover_image', fake_fetch)

    first = library.fetch_missing_covers(
        str(root), items, str(idx), workers=2, max_items=1)
    assert first['downloaded'] == 1
    assert first['failed'] == 0
    assert first['missing_covers'] == 1
    assert first['cover_sources'] == 1
    assert len(calls) == 1

    second = library.fetch_missing_covers(
        str(root), items, str(idx), workers=2)
    assert second['downloaded'] == 1
    assert second['failed'] == 0
    assert second['missing_covers'] == 0
    assert second['cover_sources'] == 0
    assert len(calls) == 2

    third = library.fetch_missing_covers(
        str(root), items, str(idx), workers=2)
    assert third['downloaded'] == 0
    assert third['failed'] == 0
    assert len(calls) == 2
    assert (root / 'one.jpg').is_file()
    assert (root / 'two.jpg').is_file()


# ── cover_file ──────────────────────────────────────────────────────

def test_cover_file_returns_bytes_and_validates_names(tmp_path, monkeypatch):
    root = tmp_path / 'lib'
    root.mkdir()
    cover_data = jpeg_bytes((7, 8, 9))
    write_video(root, 'movie.mp4')
    (root / 'movie.jpg').write_bytes(cover_data)

    assert library.cover_file(str(root), 'movie.mp4') == cover_data
    assert library.cover_file(str(root), 'missing.mp4') is None
    write_video(root, 'nocover.mp4')
    assert library.cover_file(str(root), 'nocover.mp4') is None

    with monkeypatch.context() as patch:
        patch.setattr(library, 'MAX_COVER_BYTES', len(cover_data) - 1)
        assert library.cover_file(str(root), 'movie.mp4') is None

    invalid_names = [
        '../x.mp4', 'a/b.mp4', 'a\\b.mp4', 'a:b.mp4', '..', '.', '',
        'x' * 301, 'bad\x00.mp4', 'bad\n.mp4', 'bad\x7f.mp4',
        123, None, b'x.mp4',
    ]
    for name in invalid_names:
        with pytest.raises(ValueError):
            library.cover_file(str(root), name)


def test_cover_file_rejects_symlink(tmp_path):
    root = tmp_path / 'lib'
    root.mkdir()
    target = tmp_path / 'outside.jpg'
    target.write_bytes(jpeg_bytes())
    link = root / 'linked.jpg'
    video_link = root / 'linked.mp4'
    try:
        os.symlink(str(target), str(link))
        os.symlink(str(target), str(video_link))
    except (OSError, NotImplementedError):
        pytest.skip('symlinks are not available on this platform')
    assert library.cover_file(str(root), 'linked.mp4') is None
    opened = []
    with pytest.raises(ValueError):
        library.open_video(str(root), 'linked.mp4', opener=opened.append)
    assert opened == []


# ── open_video ──────────────────────────────────────────────────────

def test_open_video_validation_and_openers(tmp_path, monkeypatch):
    root = tmp_path / 'lib'
    root.mkdir()
    write_video(root, 'clip.mp4')
    (root / 'notes.txt').write_text('notes', encoding='utf-8')
    expected_path = os.path.abspath(str(root / 'clip.mp4'))

    opened = []
    assert library.open_video(
        str(root), 'clip.mp4', opener=opened.append) is True
    assert opened == [expected_path]

    with pytest.raises(KeyError):
        library.open_video(str(root), 'missing.mp4', opener=opened.append)
    with pytest.raises(ValueError):
        library.open_video(str(root), 'notes.txt', opener=opened.append)
    assert len(opened) == 1

    for name in ('../x.mp4', 'a/b.mp4', 'a\\b.mp4', '..', '.', '',
                 'x' * 301, 'bad\nname.mp4', 123, None):
        with pytest.raises(ValueError):
            library.open_video(str(root), name, opener=opened.append)

    def failing_opener(path):
        raise RuntimeError('no handler')

    with pytest.raises(ValueError):
        library.open_video(str(root), 'clip.mp4', opener=failing_opener)

    recorded = []
    with monkeypatch.context() as patch:
        patch.setattr(
            library.os.path, 'islink', lambda path: path == expected_path)
        with pytest.raises(ValueError):
            library.open_video(str(root), 'clip.mp4', opener=opened.append)
    assert len(opened) == 1

    monkeypatch.setattr(
        library.os, 'startfile', lambda path: recorded.append(path),
        raising=False)
    assert library.open_video(str(root), 'clip.mp4') is True
    assert recorded == [expected_path]


# ── DesktopService + HTTP routes ────────────────────────────────────

class FakeManager:
    def __init__(self, items=None):
        self.items = list(items or [])

    def get_items(self):
        return list(self.items)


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


def http_request(base, path, data=None, *, auth=True):
    body = None if data is None else json.dumps(data).encode('utf-8')
    headers = {'Authorization': 'Bearer ' + TOKEN} if auth else {}
    if data is not None:
        headers['Content-Type'] = 'application/json'
    req = Request(base + path, data=body, headers=headers, method='POST')
    try:
        response = urlopen(req, timeout=4)
    except HTTPError as exc:
        response = exc
    with response:
        return response.status, response.headers, response.read()


def json_payload(body):
    return json.loads(body.decode('utf-8'))


def test_library_service_http_routes(tmp_path, server_factory, monkeypatch):
    dest = tmp_path / 'dl'
    idx = tmp_path / 'library_index.json'
    monkeypatch.setattr(library, 'index_path', lambda: str(idx))

    needs_url = 'https://cdn.example.com/needs.jpg'
    item = make_item(
        url='https://hanime1.me/watch?v=needs', name='needs',
        site='Hanime1', resolution='1080p', thumbnail=needs_url)
    manager = FakeManager([item])
    service = DesktopService(
        dest=str(dest), csv_path=str(tmp_path / 'q.csv'), manager=manager)
    base = server_factory(service)

    # Missing/empty destination still returns an empty payload, no index file.
    status, _headers, body = http_request(base, '/api/library', {})
    assert status == 200
    data = json_payload(body)
    assert set(data) == {
        'dest', 'index_path', 'items', 'missing_covers', 'cover_sources'}
    assert data['dest'] == os.path.abspath(str(dest))
    assert data['index_path'] == str(idx)
    assert data['items'] == []
    assert data['missing_covers'] == 0
    assert data['cover_sources'] == 0
    assert not idx.exists()
    assert http_request(base, '/api/library', {}, auth=False)[0] == 401

    dest.mkdir()
    cover_data = jpeg_bytes((5, 6, 7), size=(6, 4))
    write_video(dest, 'sample.mp4', b'sample-video', mtime=1_700_000_001)
    (dest / 'sample.jpg').write_bytes(cover_data)
    write_video(dest, 'needs.mp4', b'needs-video', mtime=1_700_000_002)
    write_video(dest, 'bare.mp4', b'bare-video', mtime=1_700_000_003)
    (dest / 'notes.txt').write_text('notes', encoding='utf-8')

    status, _headers, body = http_request(base, '/api/library', {})
    assert status == 200
    data = json_payload(body)
    assert set(data) == {
        'dest', 'index_path', 'items', 'missing_covers', 'cover_sources'}
    assert len(data['items']) == 3
    for row in data['items']:
        assert_item_schema(row)
    by_name = {row['name']: row for row in data['items']}
    assert set(by_name) == {'sample.mp4', 'needs.mp4', 'bare.mp4'}

    sample = by_name['sample.mp4']
    assert sample['stem'] == 'sample'
    assert sample['title'] == 'sample'
    assert sample['has_cover'] is True
    assert sample['cover'] == 'sample.jpg'
    assert sample['cover_url'] == ''
    assert sample['size'] == len(b'sample-video')

    needs = by_name['needs.mp4']
    assert needs['title'] == 'needs'
    assert needs['site'] == 'Hanime1'
    assert needs['resolution'] == '1080p'
    assert needs['url'] == 'https://hanime1.me/watch?v=needs'
    assert needs['cover_url'] == needs_url
    assert needs['has_cover'] is False
    assert needs['cover'] == ''

    bare = by_name['bare.mp4']
    assert bare['has_cover'] is False
    assert bare['cover_url'] == ''
    assert data['missing_covers'] == 2
    assert data['cover_sources'] == 1

    fetch_calls = []
    lock = threading.Lock()

    def fake_fetch(url, site=''):
        with lock:
            fetch_calls.append((url, site))
        if url == needs_url:
            return Image.new('RGB', (12, 8), (20, 30, 40))
        return None

    monkeypatch.setattr(library, '_fetch_cover_image', fake_fetch)
    status, _headers, body = http_request(base, '/api/library/covers', {})
    assert status == 200
    data = json_payload(body)
    assert set(data) == {
        'dest', 'index_path', 'items', 'missing_covers', 'cover_sources',
        'downloaded', 'failed'}
    assert data['downloaded'] == 1
    assert data['failed'] == 0
    assert data['missing_covers'] == 1
    assert data['cover_sources'] == 0
    by_name = {row['name']: row for row in data['items']}
    assert by_name['needs.mp4']['has_cover'] is True
    assert by_name['needs.mp4']['cover'] == 'needs.jpg'
    assert by_name['bare.mp4']['has_cover'] is False
    assert (dest / 'needs.jpg').is_file()
    with Image.open(dest / 'needs.jpg') as image:
        assert image.format == 'JPEG'
        assert image.size == (12, 8)
    assert fetch_calls == [(needs_url, 'Hanime1')]

    status, headers, body = http_request(
        base, '/api/library/cover', {'name': 'sample.mp4'})
    assert status == 200
    assert headers['Content-Type'] == 'image/jpeg'
    assert headers['Content-Length'] == str(len(cover_data))
    assert body == cover_data
    assert headers['X-Content-Type-Options'] == 'nosniff'

    status, _headers, body = http_request(
        base, '/api/library/cover', {'name': 'bare.mp4'})
    assert status == 404
    assert json_payload(body) == {'error': 'Cover unavailable'}

    status, _headers, _body = http_request(
        base, '/api/library/cover', {'name': '../x.mp4'})
    assert status == 400
    status, _headers, _body = http_request(
        base, '/api/library/cover', {'name': 'sample.mp4', 'extra': 1})
    assert status == 400
    status, _headers, _body = http_request(
        base, '/api/library/cover', {})
    assert status == 400
    status, _headers, _body = http_request(
        base, '/api/library/cover', {'name': 'sample.mp4'}, auth=False)
    assert status == 401

    opened = []
    monkeypatch.setattr(
        library.os, 'startfile', lambda path: opened.append(path),
        raising=False)
    status, _headers, body = http_request(
        base, '/api/library/open', {'name': 'sample.mp4'})
    assert status == 200
    assert json_payload(body) == {'opened': True}
    assert opened == [os.path.abspath(str(dest / 'sample.mp4'))]

    status, _headers, body = http_request(
        base, '/api/library/open', {'name': 'missing.mp4'})
    assert status == 404
    status, _headers, _body = http_request(
        base, '/api/library/open', {'name': '../x.mp4'})
    assert status == 400
    status, _headers, _body = http_request(
        base, '/api/library/open', {'name': 'notes.txt'})
    assert status == 400
    status, _headers, _body = http_request(
        base, '/api/library/open', {'name': 'sample.mp4', 'extra': 1})
    assert status == 400


# ── performance helpers ─────────────────────────────────────────────

def test_rescan_skips_index_write_when_entries_unchanged(tmp_path, monkeypatch):
    root = tmp_path / 'lib'
    root.mkdir()
    idx = tmp_path / 'library_index.json'
    write_video(root, 'clip.mp4', b'clip', mtime=1_700_000_000)
    calls = []
    original = library._save_index

    def counting_save(path, data):
        calls.append(path)
        return original(path, data)

    monkeypatch.setattr(library, '_save_index', counting_save)
    first = library.scan_library(str(root), [], str(idx))
    assert [item['name'] for item in first['items']] == ['clip.mp4']
    assert len(calls) == 1
    before = idx.read_text(encoding='utf-8')

    second = library.scan_library(str(root), [], str(idx))
    assert [item['name'] for item in second['items']] == ['clip.mp4']
    assert len(calls) == 1
    assert idx.read_text(encoding='utf-8') == before

    # A new file changes the entries and rewrites the index.
    write_video(root, 'clip2.mp4', b'clip2', mtime=1_700_000_100)
    library.scan_library(str(root), [], str(idx))
    assert len(calls) == 2

    # Removing a file prunes its entry and rewrites again.
    (root / 'clip.mp4').unlink()
    library.scan_library(str(root), [], str(idx))
    assert len(calls) == 3
    raw = json.loads(idx.read_text(encoding='utf-8'))
    root_key = os.path.normcase(os.path.abspath(str(root)))
    assert list(raw['roots'][root_key]['entries']) == ['clip2.mp4']


def test_fetch_thumbnail_cache_flag_controls_pil_cache(monkeypatch):
    from uav_downloader.apps import browse as browse_module
    buffer = io.BytesIO()
    Image.new('RGB', (32, 18), (10, 20, 30)).save(buffer, 'PNG')
    payload = buffer.getvalue()

    class _Response:
        status_code = 200
        content = payload

        def close(self):
            pass

    class _Session:
        def __init__(self):
            self.calls = []

        def get(self, url, **kwargs):
            self.calls.append(url)
            return _Response()

    session = _Session()
    monkeypatch.setattr(browse_module, '_get_thumb_session', lambda: session)
    monkeypatch.setattr(browse_module, '_thumb_cache', {})

    first = browse_module._fetch_thumbnail(
        'https://img.example/a.jpg', 'Hanime1', cache=False)
    second = browse_module._fetch_thumbnail(
        'https://img.example/a.jpg', 'Hanime1', cache=False)
    assert first is not None and second is not None
    assert len(session.calls) == 2
    assert browse_module._thumb_cache == {}

    cached_a = browse_module._fetch_thumbnail(
        'https://img.example/b.jpg', 'Hanime1')
    cached_b = browse_module._fetch_thumbnail(
        'https://img.example/b.jpg', 'Hanime1')
    assert cached_a is cached_b
    assert len(session.calls) == 3
    assert 'https://img.example/b.jpg' in browse_module._thumb_cache


# ── in-app ArtPlayer playback for library items ─────────────────────

def _media_get(base, path, headers=None):
    req = Request(base + path, headers=headers or {}, method='GET')
    try:
        response = urlopen(req, timeout=4)
    except HTTPError as exc:
        response = exc
    with response:
        return response.status, response.headers, response.read()


def test_library_watch_streams_local_video_and_subtitles(tmp_path, server_factory):
    dest = tmp_path / 'dl'
    dest.mkdir()
    video = b'0123456789abcdef'
    write_video(dest, 'sample.mp4', video)
    srt = '1\n00:00:00,000 --> 00:00:01,000\n{sub}\n'
    (dest / 'sample.ja.srt').write_text(srt.format(sub='ja'), encoding='utf-8')
    (dest / 'sample.en.srt').write_text(srt.format(sub='en'), encoding='utf-8')
    (dest / 'sample.zh-TW.srt').write_text(srt.format(sub='zh'), encoding='utf-8')
    (dest / 'sample.jpg').write_bytes(jpeg_bytes())
    item = make_item(url='https://hanime1.me/watch?v=needs', name='sample',
                     site='Hanime1', resolution='1080p')
    service = DesktopService(
        dest=str(dest), csv_path=str(tmp_path / 'q.csv'),
        manager=FakeManager([item]))
    base = server_factory(service)

    status, _headers, body = http_request(
        base, '/api/library/watch_info', {'name': 'sample.mp4'})
    assert status == 200
    data = json_payload(body)
    assert data['local'] is True and data['name'] == 'sample.mp4'
    assert data['title'] == 'sample' and data['site'] == 'Hanime1'
    assert data['resolution'] == '1080p' and data['size'] == len(video)
    assert data['has_local_cover'] is True
    assert data['url'] == 'https://hanime1.me/watch?v=needs'
    assert data['related'] == [] and data['genres'] == [] and data['tags'] == []
    assert len(data['sources']) == 1
    source = data['sources'][0]
    assert source['kind'] == 'mp4' and source['height'] == 1080
    assert re.fullmatch(
        r'/media/[A-Za-z0-9_-]{8,48}/[A-Za-z0-9_-]{8,64}', source['url'])
    subs = {entry['lang']: entry for entry in data['subtitles']}
    assert set(subs) == {'ja', 'en', 'zh-TW'}
    assert all(entry['type'] == 'srt' for entry in subs.values())

    status, headers, body = _media_get(base, source['url'])
    assert status == 200 and body == video
    assert headers['Content-Type'] == 'video/mp4'
    assert headers['Accept-Ranges'] == 'bytes'
    assert headers['Content-Length'] == str(len(video))

    status, headers, body = _media_get(
        base, source['url'], {'Range': 'bytes=2-5'})
    assert status == 206 and body == b'2345'
    assert headers['Content-Range'] == f'bytes 2-5/{len(video)}'
    assert headers['Content-Length'] == '4'

    status, headers, body = _media_get(
        base, source['url'], {'Range': 'bytes=-4'})
    assert status == 206 and body == video[-4:]
    assert headers['Content-Range'] == f'bytes 12-15/{len(video)}'

    status, headers, body = _media_get(
        base, source['url'], {'Range': 'bytes=1-'})
    assert status == 206 and body == video[1:]

    status, headers, _body = _media_get(
        base, source['url'], {'Range': 'bytes=99-'})
    assert status == 416
    assert headers['Content-Range'] == f'bytes */{len(video)}'

    status, headers, body = _media_get(base, subs['zh-TW']['url'])
    assert status == 200 and body.decode('utf-8').replace('\r\n', '\n').endswith('zh\n')
    assert headers['Content-Type'].startswith('application/x-subrip')

    assert http_request(
        base, '/api/library/watch_info', {'name': '../x.mp4'})[0] == 400
    assert http_request(
        base, '/api/library/watch_info', {'name': 'notes.txt'})[0] == 400
    assert http_request(
        base, '/api/library/watch_info', {'name': 'missing.mp4'})[0] == 404
    assert http_request(
        base, '/api/library/watch_info', {'name': 'sample.mp4', 'extra': 1})[0] == 400
    assert http_request(
        base, '/api/library/watch_info', {'name': 'sample.mp4'}, auth=False)[0] == 401

    status, _headers, body = http_request(
        base, '/api/library/watch_for_url', {'url': 'https://hanime1.me/watch?v=needs'})
    assert status == 200 and json_payload(body)['name'] == 'sample.mp4'
    assert http_request(
        base, '/api/library/watch_for_url',
        {'url': 'https://hanime1.me/watch?v=other'})[0] == 404
    assert http_request(
        base, '/api/library/watch_for_url', {'url': 'bad\nurl'})[0] == 400
    assert http_request(
        base, '/api/library/watch_for_url', {'url': 'https://hanime1.me/watch?v=needs'},
        auth=False)[0] == 401


def test_library_watch_handles_video_without_subtitles(tmp_path, server_factory):
    dest = tmp_path / 'dl'
    dest.mkdir()
    write_video(dest, 'bare.mp4', b'bare-video')
    service = DesktopService(
        dest=str(dest), csv_path=str(tmp_path / 'q.csv'),
        manager=FakeManager([]))
    base = server_factory(service)
    status, _headers, body = http_request(
        base, '/api/library/watch_info', {'name': 'bare.mp4'})
    assert status == 200
    data = json_payload(body)
    assert data['subtitles'] == []
    assert data['sources'][0]['url'].startswith('/media/')
    assert data['has_local_cover'] is False
