"""Tests for the ranged multi-connection segment transport ("fast engine").

Covers the pure helpers, the chunk pool (budget, work stealing, retry/split,
protocol errors, cancellation) and real loopback HTTP crawls with and without
AES-128 encryption, fallback paths and a throttled speed comparison.
"""
from __future__ import annotations

import os
import re
import threading
import time
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from types import SimpleNamespace
from urllib.parse import urlsplit

import pytest
from Crypto.Cipher import AES

from uav_downloader.core import config
from uav_downloader.sites import base, fast_engine
from uav_downloader.sites.missav import SiteMissAV


# ── pure helpers ───────────────────────────────────────────────────────────
def test_parse_content_range_accepts_standard_and_rejects_garbage():
    parsed = fast_engine.parse_content_range('bytes 0-511/4096')
    assert parsed == fast_engine.ContentRange(0, 511, 4096)
    parsed = fast_engine.parse_content_range('BYTES 100-200/300')
    assert parsed == fast_engine.ContentRange(100, 200, 300)
    for bad in (
            None, 123, '', 'bytes', 'bytes */4096', 'bytes 0-10', 'bytes -1-5/10',
            'bytes 5-4/10', 'bytes 0-10/10', 'bytes 0-10/0', 'items 0-1/2',
            'bytes a-b/c', 'bytes 0-10/20/30'):
        assert fast_engine.parse_content_range(bad) is None, bad


def test_header_value_is_case_insensitive_for_dicts_and_objects():
    assert fast_engine.header_value({'Content-Range': 'x'}, 'content-range') == 'x'
    assert fast_engine.header_value({'content-range': 'y'}, 'Content-Range') == 'y'
    assert fast_engine.header_value({'other': 'z'}, 'Content-Range') == ''
    assert fast_engine.header_value(None, 'Content-Range') == ''


def test_plan_chunks_covers_remaining_bytes_and_bounds_parallelism():
    total = 8 * 1024 * 1024
    workers, chunks = fast_engine.plan_chunks(
        256 * 1024 - 1, total, connections=6)
    assert workers == 6
    assert chunks[0][0] == 256 * 1024
    assert chunks[-1][1] == total - 1
    position = 256 * 1024
    ordered_chunks = list(chunks)
    for index, (start, end) in enumerate(ordered_chunks):
        assert start == position
        assert start <= end
        assert end - start + 1 <= fast_engine.MAX_CHUNK
        if index < len(ordered_chunks) - 1:
            assert end - start + 1 >= fast_engine.MIN_CHUNK
        position = end + 1
    assert position == total
    # ~two pieces per worker for work stealing
    assert 6 <= len(chunks) <= 18

    workers, chunks = fast_engine.plan_chunks(
        0, fast_engine.MIN_CHUNK, connections=8)
    assert workers == 1
    assert list(chunks) == [(1, fast_engine.MIN_CHUNK - 1)]

    workers, chunks = fast_engine.plan_chunks(100, 101, connections=8)
    assert workers == 0 and not chunks

    workers, chunks = fast_engine.plan_chunks(
        0, 32, connections=999, min_chunk=8, max_chunk=16)
    assert workers == 4
    assert len(chunks) <= 8
    assert chunks[0][0] == 1 and chunks[-1][1] == 31


# ── RangeChunkPool ─────────────────────────────────────────────────────────
def _expected(start, end):
    return bytes((i % 251) for i in range(start, end + 1))


def test_pool_fetches_all_pieces_within_shared_budget():
    total = 40000
    first_end = 999
    lock = threading.Lock()
    active = 0
    peak = 0
    calls = []

    def fetch(start, end):
        nonlocal active, peak
        with lock:
            active += 1
            peak = max(peak, active)
            calls.append((start, end))
        time.sleep(0.01)
        with lock:
            active -= 1
        return _expected(start, end)

    budget = threading.BoundedSemaphore(3)
    pool = fast_engine.RangeChunkPool(
        fetch, budget=budget, cancel_check=lambda: False, connections=6,
        min_chunk=4096, max_chunk=12000, sleep=None)
    pieces = pool.run(first_end, total)

    body = b''.join(pieces[key] for key in sorted(pieces))
    assert body == _expected(first_end + 1, total - 1)
    assert 1 < peak <= 3
    assert len(calls) == len(pieces)
    assert len(set(calls)) == len(calls)  # every piece fetched exactly once


def test_pool_retries_a_piece_before_succeeding():
    attempts = []
    failures_left = {'count': 2}

    def fetch(start, end):
        attempts.append((start, end))
        if failures_left['count'] > 0:
            failures_left['count'] -= 1
            raise ConnectionError('transient')
        return _expected(start, end)

    slept = []
    pool = fast_engine.RangeChunkPool(
        fetch, budget=None, cancel_check=lambda: False, connections=1,
        min_chunk=4096, max_chunk=8192, retries=2, retry_delay=0.5,
        sleep=slept.append)
    pieces = pool.run(99, 5000)
    body = b''.join(pieces[key] for key in sorted(pieces))
    assert body == _expected(100, 4999)
    assert len(attempts) == 3
    assert slept == [0.5, 1.0]


def test_pool_splits_a_piece_that_keeps_failing():
    min_chunk = 4096
    attempts = []

    def fetch(start, end):
        attempts.append((start, end))
        if end - start + 1 > min_chunk:
            raise ConnectionError('too big for this connection')
        return _expected(start, end)

    pool = fast_engine.RangeChunkPool(
        fetch, budget=None, cancel_check=lambda: False, connections=2,
        min_chunk=min_chunk, max_chunk=16384, retries=0, retry_delay=0,
        sleep=None)
    pieces = pool.run(0, 32768)
    body = b''.join(pieces[key] for key in sorted(pieces))
    assert body == _expected(1, 32767)
    # Oversized requests failed and were split; only <= min_chunk pieces landed.
    assert any(end - start + 1 > min_chunk for start, end in attempts)
    assert len(pieces) >= 4
    assert all(len(data) <= min_chunk for data in pieces.values())


def test_pool_raises_transfer_error_when_split_pieces_also_fail():
    def fetch(start, end):
        raise ConnectionError('down')

    pool = fast_engine.RangeChunkPool(
        fetch, budget=None, cancel_check=lambda: False, connections=1,
        min_chunk=4096, max_chunk=8192, retries=0, retry_delay=0, sleep=None)
    with pytest.raises(fast_engine.RangeTransferError):
        pool.run(0, 9000)


def test_pool_propagates_protocol_errors_without_retrying():
    attempts = []

    def fetch(start, end):
        attempts.append((start, end))
        raise fast_engine.RangeProtocolError('HTTP 200')

    pool = fast_engine.RangeChunkPool(
        fetch, budget=None, cancel_check=lambda: False, connections=2,
        min_chunk=4096, max_chunk=8192, retries=2, retry_delay=0, sleep=None)
    with pytest.raises(fast_engine.RangeProtocolError):
        pool.run(0, 9000)
    assert len(attempts) <= 2


def test_pool_cancels_while_waiting_for_the_connection_budget():
    cancelled = threading.Event()
    budget = threading.BoundedSemaphore(1)
    assert budget.acquire(timeout=0)  # exhaust the shared budget

    def fetch(start, end):  # pragma: no cover - must never run
        raise AssertionError('fetch must not run without a permit')

    pool = fast_engine.RangeChunkPool(
        fetch, budget=budget, cancel_check=cancelled.is_set,
        connections=2, min_chunk=4096, max_chunk=8192, sleep=None)
    threading.Timer(0.15, cancelled.set).start()
    started = time.monotonic()
    with pytest.raises(fast_engine.RangeCancelled):
        pool.run(0, 9000)
    assert time.monotonic() - started < 3
    budget.release()


# ── loopback HTTP fixtures ─────────────────────────────────────────────────
class _FixtureServer:
    """Tiny range-aware HTTP server with optional per-connection throttling."""

    def __init__(self, segments, *, playlist_extra='', key=None,
                 ignore_range=False, break_mid_range=False, deny=False,
                 rate_bps=None):
        self.segments = list(segments)
        self.playlist_extra = playlist_extra
        self.key = key
        self.ignore_range = ignore_range
        self.break_mid_range = break_mid_range
        self.deny = deny
        self.rate_bps = rate_bps
        self.requests = []
        self._lock = threading.Lock()
        fixture = self

        class Handler(BaseHTTPRequestHandler):
            protocol_version = 'HTTP/1.1'

            def log_message(self, *_args):
                pass

            def do_GET(self):
                path = urlsplit(self.path).path
                range_header = self.headers.get('Range', '')
                with fixture._lock:
                    fixture.requests.append((path, range_header))
                if path == '/playlist.m3u8':
                    text = ''.join(
                        f'#EXTINF:1.0,\n{fixture.base_url}/seg/{index}.ts\n'
                        for index in range(len(fixture.segments)))
                    body = ('#EXTM3U\n#EXT-X-VERSION:3\n'
                            '#EXT-X-TARGETDURATION:1\n'
                            '#EXT-X-MEDIA-SEQUENCE:0\n'
                            + fixture.playlist_extra + text
                            + '#EXT-X-ENDLIST\n').encode('utf-8')
                    self._send(200, body, 'application/vnd.apple.mpegurl')
                    return
                if path == '/key.bin' and fixture.key is not None:
                    self._send(200, fixture.key, 'application/octet-stream')
                    return
                match = re.fullmatch(r'/seg/(\d+)\.ts', path)
                if not match or int(match.group(1)) >= len(fixture.segments):
                    self._send(404, b'missing', 'text/plain')
                    return
                if fixture.deny:
                    self._send(403, b'denied', 'text/plain')
                    return
                data = fixture.segments[int(match.group(1))]
                total = len(data)
                start, end, status = 0, total - 1, 200
                if range_header and not fixture.ignore_range:
                    parsed = re.fullmatch(r'bytes=(\d+)-(\d*)',
                                          range_header.strip())
                    if parsed:
                        start = int(parsed.group(1))
                        end = (int(parsed.group(2)) if parsed.group(2)
                               else total - 1)
                        end = min(end, total - 1)
                        if start >= total:
                            self._send(416, b'', 'text/plain')
                            return
                        if fixture.break_mid_range and start > 0:
                            self._send(500, b'range broke', 'text/plain')
                            return
                        status = 206
                body = data[start:end + 1]
                self.send_response(status)
                self.send_header('Content-Type', 'video/mp2t')
                self.send_header('Content-Length', str(len(body)))
                self.send_header('Accept-Ranges', 'bytes')
                if status == 206:
                    self.send_header('Content-Range',
                                     f'bytes {start}-{end}/{total}')
                self.end_headers()
                self._write_body(body)

            def _send(self, status, body, content_type):
                self.send_response(status)
                self.send_header('Content-Type', content_type)
                self.send_header('Content-Length', str(len(body)))
                self.end_headers()
                self._write_body(body)

            def _write_body(self, body):
                rate = fixture.rate_bps
                if not rate:
                    try:
                        self.wfile.write(body)
                    except (BrokenPipeError, ConnectionResetError,
                            ConnectionAbortedError):
                        pass
                    return
                step = 8192
                for offset in range(0, len(body), step):
                    piece = body[offset:offset + step]
                    try:
                        self.wfile.write(piece)
                        self.wfile.flush()
                    except (BrokenPipeError, ConnectionResetError,
                            ConnectionAbortedError):
                        return
                    time.sleep(len(piece) / rate)

        self.httpd = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        self.httpd.daemon_threads = True
        self._thread = threading.Thread(target=self.httpd.serve_forever,
                                        daemon=True)

    def start(self):
        self._thread.start()
        return self

    @property
    def base_url(self):
        return f'http://127.0.0.1:{self.httpd.server_port}'

    @property
    def playlist_url(self):
        return self.base_url + '/playlist.m3u8'

    def close(self):
        self.httpd.shutdown()
        self.httpd.server_close()
        self._thread.join(timeout=2)


@pytest.fixture
def fixture_server():
    servers = []

    def start(segments, **kwargs):
        server = _FixtureServer(segments, **kwargs).start()
        servers.append(server)
        return server

    yield start
    for server in servers:
        server.close()


class _LocalCrawler(base.M3U8Crawler):
    """Minimal concrete crawler that points at a loopback playlist."""

    @classmethod
    def validate_url(cls, url):
        return 'fixture-video'

    def get_url_infos(self):
        self._targetName = 'fixture'
        self._m3u8url = self._url


class _DenyAwareCrawler(_LocalCrawler):
    respect_segment_denials = True


def _ts_payload(size):
    assert size > 188
    return b'\x47' + bytes((i * 37 + 11) % 251 for i in range(size - 1))


def _small_engine(monkeypatch, *, probe=16 * 1024, min_chunk=8 * 1024,
                  max_chunk=32 * 1024):
    """Shrink range thresholds so loopback fixtures stay tiny and fast."""
    monkeypatch.setattr(fast_engine, 'PROBE_BYTES', probe)
    monkeypatch.setattr(fast_engine, 'MIN_CHUNK', min_chunk)
    monkeypatch.setattr(fast_engine, 'MAX_CHUNK', max_chunk)


def _run_local_crawl(monkeypatch, tmp_path, playlist_url, *, fast,
                     workers=2, connections=8, use_cffi=False,
                     crawler_cls=_LocalCrawler):
    monkeypatch.setattr(config, 'get_fast_engine', lambda: fast)
    monkeypatch.setattr(config, 'get_fast_connections', lambda: connections)
    monkeypatch.setattr(config, 'get_max_workers_per_video', lambda: workers)
    monkeypatch.setattr(config, 'proxy_request_kwargs',
                        lambda: {'proxies': {'http': '', 'https': ''}})
    monkeypatch.setattr(base, '_use_cffi', use_cffi)
    monkeypatch.setattr(base, '_cffi_tls', threading.local())
    crawler = crawler_cls(playlist_url, str(tmp_path / 'out'),
                          silence=True, max_workers=workers)
    crawler._extra_headers = {}
    crawler._cancel_job = False
    crawler._create_temp_folder()
    crawler._create_m3u8()
    crawler._scan_segments()
    progress = []
    crawler._progress_callback = (
        lambda done, total, speed: progress.append((done, total, speed)))
    started = time.perf_counter()
    crawler._startCrawl()
    elapsed = time.perf_counter() - started
    return crawler, progress, elapsed


def _segment_files(crawler):
    return [open(crawler._seg_savename(index), 'rb').read()
            for index in range(len(crawler._tsList))]


@pytest.mark.parametrize('use_cffi', [False, True])
def test_fast_engine_crawl_produces_identical_segments(monkeypatch, tmp_path,
                                                        fixture_server,
                                                        use_cffi):
    _small_engine(monkeypatch)
    payloads = [_ts_payload(64 * 1024 + index * 100) for index in range(4)]
    server = fixture_server(payloads)

    legacy_crawler, legacy_progress, _ = _run_local_crawl(
        monkeypatch, tmp_path / 'legacy', server.playlist_url, fast=False,
        use_cffi=use_cffi)
    assert _segment_files(legacy_crawler) == payloads
    assert not any(header for _, header in server.requests)
    assert not legacy_crawler._pending_set

    server.requests.clear()
    fast_crawler, progress, _ = _run_local_crawl(
        monkeypatch, tmp_path / 'fast', server.playlist_url, fast=True,
        workers=2, connections=8, use_cffi=use_cffi)
    assert _segment_files(fast_crawler) == payloads
    assert not fast_crawler._pending_set
    ranged = [header for _, header in server.requests if header]
    assert ranged, 'fast engine must use HTTP Range requests'
    assert all(header.startswith('bytes=') for header in ranged)
    assert any(header == 'bytes=0-16383' for header in ranged)
    assert progress[-1][0] == progress[-1][1] == 4
    assert progress[-1][2] > 0


def test_fast_engine_decrypts_standard_aes128_segments(monkeypatch, tmp_path,
                                                       fixture_server):
    _small_engine(monkeypatch)
    key = bytes(range(16))
    iv_bytes = bytes(range(16, 32))
    iv_hex = '0x' + iv_bytes.hex()
    plaintexts = [_ts_payload(188 * (220 + index)) for index in range(3)]
    ciphertexts = []
    for plain in plaintexts:
        pad = 16 - (len(plain) % 16)
        padded = plain + bytes([pad]) * pad
        ciphertexts.append(AES.new(key, AES.MODE_CBC, iv_bytes).encrypt(padded))
    server = fixture_server(ciphertexts, key=key)
    server.playlist_extra = (
        '#EXT-X-KEY:METHOD=AES-128,'
        f'URI="{server.base_url}/key.bin",IV={iv_hex}\n')

    crawler, _progress, _ = _run_local_crawl(
        monkeypatch, tmp_path, server.playlist_url, fast=True,
        workers=2, connections=8)
    assert _segment_files(crawler) == plaintexts
    assert any(path == '/key.bin' for path, _ in server.requests)
    assert any(header for _, header in server.requests)


def test_fast_engine_falls_back_to_one_full_request_when_ranges_break(
        monkeypatch, tmp_path, fixture_server):
    _small_engine(monkeypatch)
    payloads = [_ts_payload(64 * 1024) for _ in range(2)]
    server = fixture_server(payloads, break_mid_range=True)

    crawler, _progress, _ = _run_local_crawl(
        monkeypatch, tmp_path, server.playlist_url, fast=True,
        workers=2, connections=8)
    assert _segment_files(crawler) == payloads
    assert not crawler._pending_set
    # After the probe (bytes=0-...) failed to split, the legacy full GET
    # without a Range header completed the segment.
    for index in range(2):
        path = f'/seg/{index}.ts'
        headers = [header for p, header in server.requests if p == path]
        assert headers and headers[0].startswith('bytes=0-')
        assert '' in headers, 'fallback full GET without Range expected'


def test_fast_engine_server_ignoring_range_uses_single_request(monkeypatch,
                                                               tmp_path,
                                                               fixture_server):
    _small_engine(monkeypatch)
    payloads = [_ts_payload(48 * 1024) for _ in range(2)]
    server = fixture_server(payloads, ignore_range=True)

    crawler, _progress, _ = _run_local_crawl(
        monkeypatch, tmp_path, server.playlist_url, fast=True,
        workers=2, connections=8)
    assert _segment_files(crawler) == payloads
    segment_requests = [(p, h) for p, h in server.requests
                        if p.startswith('/seg/')]
    assert len(segment_requests) == 2  # one probe per segment, nothing else
    assert all(header.startswith('bytes=0-') for _, header in segment_requests)


def test_fast_engine_403_probe_classifies_denial(monkeypatch, tmp_path,
                                                 fixture_server):
    _small_engine(monkeypatch)
    payloads = [_ts_payload(48 * 1024)]
    server = fixture_server(payloads, deny=True)
    monkeypatch.setattr(config, 'get_fast_engine', lambda: True)
    monkeypatch.setattr(config, 'get_fast_connections', lambda: 8)
    monkeypatch.setattr(config, 'proxy_request_kwargs',
                        lambda: {'proxies': {'http': '', 'https': ''}})
    monkeypatch.setattr(base, '_use_cffi', False)
    crawler = _DenyAwareCrawler(server.playlist_url, str(tmp_path / 'out'),
                                silence=True, max_workers=1)
    crawler._extra_headers = {}
    crawler._cancel_job = False
    crawler._create_temp_folder()
    crawler._create_m3u8()
    crawler._scan_segments()
    crawler._round_failures = {}
    crawler._denied_indices = set()

    assert crawler._scrape((0, crawler._tsList[0])) is False
    assert 0 in crawler._denied_indices
    assert crawler._round_failures.get('HTTP 403', (0, 0))[0] == 1


def test_fast_engine_beats_single_connection_under_per_connection_throttle(
        monkeypatch, tmp_path, fixture_server):
    _small_engine(monkeypatch)
    payloads = [_ts_payload(64 * 1024) for _ in range(4)]
    server = fixture_server(payloads, rate_bps=128 * 1024)

    _lc, _lp, legacy_elapsed = _run_local_crawl(
        monkeypatch, tmp_path / 'legacy', server.playlist_url, fast=False,
        workers=2, use_cffi=False)
    server.requests.clear()
    _fc, _fp, fast_elapsed = _run_local_crawl(
        monkeypatch, tmp_path / 'fast', server.playlist_url, fast=True,
        workers=2, connections=8, use_cffi=False)
    assert any(header for _, header in server.requests)
    # 256 KiB at 128 KiB/s per connection: two legacy connections need ~1 s;
    # the ranged pool spreads the same bytes over up to eight connections.
    assert fast_elapsed < legacy_elapsed, (
        f'fast={fast_elapsed:.2f}s legacy={legacy_elapsed:.2f}s')
    assert fast_elapsed <= legacy_elapsed * 0.85, (
        f'fast={fast_elapsed:.2f}s legacy={legacy_elapsed:.2f}s')


# ── crawler wiring ─────────────────────────────────────────────────────────
def test_crawler_reads_fast_engine_settings_and_site_caps(monkeypatch,
                                                           tmp_path):
    monkeypatch.setattr(config, 'get_fast_engine', lambda: True)
    monkeypatch.setattr(config, 'get_fast_connections', lambda: 10)
    crawler = _LocalCrawler('http://127.0.0.1:1/playlist.m3u8',
                            str(tmp_path), silence=True, max_workers=2)
    assert crawler._fast_engine is True
    assert crawler._fast_connections == 10
    assert crawler._fast_budget is not None

    monkeypatch.setattr(config, 'get_fast_connections', lambda: 64)
    capped_cls = type('CappedCrawler', (_LocalCrawler,),
                      {'fast_engine_connections_cap': 6})
    capped = capped_cls('http://127.0.0.1:1/playlist.m3u8', str(tmp_path),
                        silence=True, max_workers=2)
    assert capped._fast_connections == 6

    assert SiteMissAV.fast_engine_connections_cap == 8
    assert SiteMissAV.segment_worker_cap == 4

    monkeypatch.setattr(config, 'get_fast_engine', lambda: False)
    legacy = _LocalCrawler('http://127.0.0.1:1/playlist.m3u8', str(tmp_path),
                           silence=True, max_workers=2)
    assert legacy._fast_engine is False
    assert legacy._fast_budget is None


def test_legacy_default_fixture_keeps_fast_engine_disabled():
    # conftest pins the legacy transport for the existing suite; the new
    # engine has its own explicit coverage above.
    assert config.get_fast_engine() is False


def test_media_get_extra_headers_are_merged_without_mutating_site_headers(
        monkeypatch):
    crawler = base.M3U8Crawler.__new__(base.M3U8Crawler)
    crawler._extra_headers = {'Referer': 'https://fixture.example/'}
    calls = []
    monkeypatch.setattr(base, '_http_get',
                        lambda url, headers, **kw: calls.append((url, headers, kw)))
    crawler._media_get('https://cdn.example/seg.ts', timeout=9,
                       stream=True, extra_headers={'Range': 'bytes=0-9'})
    url, headers, kw = calls[-1]
    assert url == 'https://cdn.example/seg.ts'
    assert headers['Range'] == 'bytes=0-9'
    assert headers['Referer'] == 'https://fixture.example/'
    assert kw['stream'] is True and kw['timeout'] == 9
    assert 'Range' not in crawler._m3u8_headers()
    crawler._media_get('https://cdn.example/seg.ts', timeout=5)
    assert 'Range' not in calls[-1][1]
