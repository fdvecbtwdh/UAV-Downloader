"""Local authenticated HTTP surface for the HTML desktop UI."""
from __future__ import annotations

import hashlib
import hmac
from http.server import BaseHTTPRequestHandler
import ipaddress
import json
import re
import sys
import threading
import time
from urllib.parse import urlsplit

from uav_downloader.core.storage import StorageWriteError

from .artplayer_js import ARTPLAYER_JS
from .desktop_ui import HTML, CSS, JS
from .hls_js import HLS_JS
from .pwa import (
    PWA_ICON_192_PNG,
    PWA_ICON_512_PNG,
    PWA_MANIFEST_JSON,
    PWA_SERVICE_WORKER_JS,
)
from .server import BoundedServer, validate_token
from .watch import MediaNotFound, WatchError

MAX_BODY = 1024 * 1024
AUTH_FAILURE_LIMIT = 12
AUTH_FAILURE_WINDOW = 300.0
AUTH_BLOCK_SECONDS = 120.0
_AUTH_FAILURE_KEYS_MAX = 2048
_MEDIA_PATH_RE = re.compile(
    r'^/media/([A-Za-z0-9_-]{8,48})/([A-Za-z0-9_-]{8,64})$')

_CSP = (
    "default-src 'none'; script-src 'self'; style-src 'self'; "
    "connect-src 'self'; img-src 'self' blob:; media-src 'self' blob:; "
    "font-src 'self'; worker-src 'self'; manifest-src 'self'; "
    "base-uri 'none'; form-action 'none'; "
    "frame-ancestors 'none'; object-src 'none'"
)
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


def make_server(service, token, host='127.0.0.1', port=0, allowed_hosts=None,
                exclusive_address=False):
    digest = hashlib.sha256(validate_token(token).encode()).digest()
    auth_failures = {}
    auth_lock = threading.Lock()

    def _page_call(data):
        page = data['page']
        if isinstance(page, bool) or not isinstance(page, int):
            raise ValueError('page must be an integer')
        return service.page(data['site'], data['base'], page)

    def _add_call(data):
        start = data.get('start', True)
        if not isinstance(start, bool):
            raise ValueError('start must be a boolean')
        return service.add(
            data['urls'],
            resolution=data.get('resolution', ''),
            filename_template=data.get('filename_template', ''),
            start=start)

    routes = {
        '/api/bootstrap': (set(), set(), 0, lambda data: service.bootstrap()),
        '/api/update/state': (set(), set(), 0,
                              lambda data: service.update_state()),
        '/api/update/check': (set(), set(), 0,
                              lambda data: service.update_check()),
        '/api/update/install': (set(), set(), 0,
                                lambda data: service.update_install()),
        '/api/update/restart': (set(), set(), 0,
                                lambda data: service.update_restart()),
        '/api/remote/state': (set(), set(), 0,
                              lambda data: service.remote_state()),
        '/api/remote/config': (
            {'enabled', 'port', 'public_url', 'rotate_token'}, set(), 1,
            lambda data: service.remote_config(data)),
        '/api/speedtest': (set(), set(), 0, lambda data: service.speedtest()),
        '/api/open_url': ({'url'}, {'url'}, 0,
                          lambda data: service.open_url(data['url'])),
        '/api/watch/info': ({'url'}, {'url'}, 0,
                            lambda data: service.watch_info(data['url'])),
        '/api/watcher/catalog': (set(), set(), 0,
                                 lambda data: service.watcher_catalog()),
        '/api/watcher/state': ({'since'}, set(), 0,
                               lambda data: service.watcher_state(
                                   data.get('since', 0))),
        '/api/watcher/config': (
            {'output_folder', 'baseline_date', 'site_settings',
             'version_preference', 'subtitle_mode', 'huangguo_collection',
             'scan_schedule', 'selected_targets'},
            set(), 1, lambda data: service.watcher_config(data)),
        '/api/watcher/start': (set(), set(), 0,
                               lambda data: service.watcher_start()),
        '/api/watcher/stop': (set(), set(), 0,
                              lambda data: service.watcher_stop()),
        '/api/watcher/scan_now': (set(), set(), 0,
                                  lambda data: service.watcher_scan_now()),
        '/api/categories': ({'site'}, {'site'}, 0,
                            lambda data: service.categories(data['site'])),
        '/api/page': ({'site', 'base', 'page'}, {'site', 'base', 'page'}, 0,
                      _page_call),
        '/api/search': ({'site', 'query'}, {'site', 'query'}, 0,
                        lambda data: service.search(data['site'], data['query'])),
        '/api/filters': ({'site'}, {'site'}, 0,
                         lambda data: service.filters(data['site'])),
        '/api/browse': (
            {'site', 'query', 'genre', 'sort', 'date', 'duration', 'tags',
             'filters', 'sort_by', 'hot_time'}, {'site'}, 0,
            lambda data: service.browse(data['site'], data)),
        '/api/explore': ({'site'}, {'site'}, 0,
                         lambda data: service.explore(data['site'])),
        '/api/thumb': ({'url', 'site'}, {'url'}, 0,
                       lambda data: service.thumbnail(
                           data['url'], data.get('site', ''))),
        '/api/downloads': (set(), set(), 0, lambda data: service.downloads()),
        '/api/downloads/add': (
            {'urls', 'resolution', 'filename_template', 'start'},
            {'urls'}, 0, _add_call),
        '/api/downloads/action': ({'url', 'action'}, {'url', 'action'}, 0,
                                  lambda data: service.action(
                                      data['url'], data['action'])),
        '/api/downloads/clear': (set(), set(), 0,
                                 lambda data: service.clear_finished()),
        '/api/downloads/start_all': (set(), set(), 0,
                                     lambda data: service.start_all()),
        '/api/downloads/retry_all': (set(), set(), 0,
                                     lambda data: service.retry_all()),
        '/api/downloads/pause_all': (set(), set(), 0,
                                     lambda data: service.pause_all()),
        '/api/downloads/cancel_all': (set(), set(), 0,
                                      lambda data: service.cancel_all()),
        '/api/downloads/clear_all': (set(), set(), 0,
                                     lambda data: service.clear_all()),
        '/api/downloads/export': (set(), set(), 0,
                                  lambda data: service.export_queue()),
        '/api/downloads/import_text': (
            {'text'}, {'text'}, 0,
            lambda data: service.import_urls_text(data['text'])),
        '/api/downloads/import_file': (
            {'path'}, {'path'}, 0,
            lambda data: service.import_urls_file(data['path'])),
        '/api/downloads/local_subtitles': (
            {'paths'}, {'paths'}, 0,
            lambda data: service.enqueue_local_subtitles(data['paths'])),
        '/api/prefs': (set(_PREF_KEYS), set(), 1,
                       lambda data: service.set_prefs(data)),
        '/api/cf': (set(), set(), 0, lambda data: service.cf_hosts()),
        '/api/cf/get': ({'host'}, {'host'}, 0,
                        lambda data: service.cf_get(data['host'])),
        '/api/cf/save': (
            {'host', 'cookie', 'ua'}, {'host', 'cookie', 'ua'}, 0,
            lambda data: service.cf_save(
                data['host'], data['cookie'], data['ua'])),
        '/api/cf/clear': ({'host'}, {'host'}, 0,
                          lambda data: service.cf_clear(data['host'])),
        '/api/library': (set(), set(), 0, lambda data: service.library()),
        '/api/library/covers': (set(), set(), 0,
                                lambda data: service.library_covers()),
        '/api/library/cover': (
            {'name'}, {'name'}, 0,
            lambda data: service.library_cover(data['name'])),
        '/api/library/open': (
            {'name'}, {'name'}, 0,
            lambda data: service.open_library_video(data['name'])),
        '/api/library/watch_info': (
            {'name'}, {'name'}, 0,
            lambda data: service.library_watch_info(data['name'])),
        '/api/library/watch_for_url': (
            {'url'}, {'url'}, 0,
            lambda data: service.library_watch_for_url(data['url'])),
        '/api/clash/status': (set(), set(), 0,
                              lambda data: service.clash_status()),
        '/api/clash/test': (set(), set(), 0,
                            lambda data: service.clash_test()),
        '/api/history': (set(), set(), 0, lambda data: service.history()),
        '/api/history/add': (
            {'url', 'title', 'site', 'thumbnail', 'duration'}, {'url'}, 0,
            lambda data: service.history_add(data)),
        '/api/history/clear': (set(), set(), 0,
                               lambda data: service.history_clear()),
    }

    class Handler(BaseHTTPRequestHandler):
        protocol_version = 'HTTP/1.1'

        def setup(self):
            super().setup()
            self.connection.settimeout(8)

        def handle_one_request(self):
            # Keep-alive connections wait briefly for the next request rather
            # than tying up a worker thread/slot for the full API timeout.
            if not self.close_connection:
                try:
                    self.connection.settimeout(2.5)
                except OSError:
                    pass
            super().handle_one_request()

        def parse_request(self):
            try:
                return super().parse_request()
            finally:
                try:
                    self.connection.settimeout(8)
                except OSError:
                    pass

        def log_message(self, *_args):
            pass  # Never log Authorization, attacker-controlled paths or tokens.

        def _send(self, status, payload, kind='application/json; charset=utf-8',
                  headers=None):
            if isinstance(payload, (dict, list)):
                payload = json.dumps(payload, ensure_ascii=True).encode()
            elif isinstance(payload, str):
                payload = payload.encode('utf-8')
            elif isinstance(payload, (bytearray, memoryview)):
                payload = bytes(payload)
            elif not isinstance(payload, bytes):
                payload = str(payload).encode('utf-8')
            try:
                self.send_response(status)
                self.send_header('Content-Type', kind)
                self.send_header('Content-Length', str(len(payload)))
                self.send_header('Cache-Control', 'no-store')
                self.send_header('X-Content-Type-Options', 'nosniff')
                self.send_header('Referrer-Policy', 'no-referrer')
                self.send_header('X-Frame-Options', 'DENY')
                self.send_header('Strict-Transport-Security', 'max-age=31536000')
                self.send_header(
                    'Permissions-Policy',
                    'camera=(), microphone=(), geolocation=(), payment=()')
                self.send_header('Content-Security-Policy', _CSP)
                for name, value in (headers or {}).items():
                    self.send_header(str(name), str(value))
                self.end_headers()
                self.wfile.write(payload)
            except (ConnectionError, TimeoutError):
                pass  # The window closed while the response was in flight.

        def _guard(self):
            hosts = self.headers.get_all('Host', [])
            allowed = self.server.allowed_hosts
            wildcard = '*' in allowed

            def _valid_host(value):
                if not value or len(value) > 255:
                    return False
                if any(ord(ch) <= 32 or ord(ch) == 127 for ch in value):
                    return False
                return not any(ch in value for ch in '/\\@?#,')

            if len(hosts) != 1 or not (
                    hosts[0].lower() in allowed
                    or (wildcard and _valid_host(hosts[0].lower()))):
                self._send(403, {'error': 'Host is not allowed'})
                return False
            if '?' in self.path or '#' in self.path:
                self._send(400, {'error': 'Query parameters are not accepted'})
                return False
            origin = self.headers.get('Origin')
            if origin:
                try:
                    parsed = urlsplit(origin)
                    valid = (
                        parsed.scheme in {'http', 'https'} and
                        parsed.netloc.lower() == hosts[0].lower() and
                        not parsed.path and not parsed.query and not parsed.fragment)
                except ValueError:
                    valid = False
                if not valid:
                    self._send(403, {'error': 'Cross-origin request denied'})
                    return False
            return True

        def _client_key(self):
            peer = ''
            try:
                peer = str(self.client_address[0])
            except Exception:
                pass
            # Cloudflare Tunnel connects from loopback and sets this header at
            # the edge. Only trust it for loopback peers so a LAN client cannot
            # spoof its way around the per-client failure budget.
            if peer in ('127.0.0.1', '::1', '::ffff:127.0.0.1'):
                values = self.headers.get_all('CF-Connecting-IP', [])
                if len(values) == 1:
                    candidate = values[0].strip()
                    try:
                        ipaddress.ip_address(candidate)
                    except ValueError:
                        pass
                    else:
                        return 'cf:' + candidate
            return peer or 'unknown'

        def _auth(self):
            key = self._client_key()
            now = time.monotonic()
            with auth_lock:
                record = auth_failures.get(key)
                blocked_until = record.get('blocked_until', 0.0) if record else 0.0
                if blocked_until > now:
                    retry_after = str(max(1, int(blocked_until - now + 0.999)))
                    self._send(
                        429, {'error': 'Too many failed attempts'},
                        headers={'Retry-After': retry_after})
                    return False
            values = self.headers.get_all('Authorization', [])
            value = values[0] if len(values) == 1 else ''
            supplied = value[7:] if value.startswith('Bearer ') else ''
            if hmac.compare_digest(
                    hashlib.sha256(supplied.encode()).digest(), digest):
                with auth_lock:
                    auth_failures.pop(key, None)
                return True
            with auth_lock:
                record = auth_failures.get(key)
                if record is None or now - record['start'] > AUTH_FAILURE_WINDOW:
                    record = {'start': now, 'count': 0, 'blocked_until': 0.0}
                record['count'] += 1
                if record['count'] >= AUTH_FAILURE_LIMIT:
                    record['blocked_until'] = now + AUTH_BLOCK_SECONDS
                    record['count'] = 0
                    record['start'] = now
                auth_failures[key] = record
                if len(auth_failures) > _AUTH_FAILURE_KEYS_MAX:
                    cutoff = now - AUTH_FAILURE_WINDOW
                    for stale in [
                            name for name, item in auth_failures.items()
                            if item.get('blocked_until', 0.0) <= now
                            and item.get('start', 0.0) < cutoff]:
                        auth_failures.pop(stale, None)
            self._send(401, {'error': 'Authentication required'})
            return False

        def _send_media(self, result):
            try:
                self.send_response(result.status)
                headers = {
                    str(name).lower(): str(value)
                    for name, value in result.headers.items()
                }
                declared = None
                raw_length = headers.get('content-length')
                if raw_length is not None:
                    try:
                        candidate = int(raw_length)
                    except (TypeError, ValueError):
                        candidate = -1
                    if candidate >= 0:
                        declared = candidate
                for name, value in result.headers.items():
                    if (str(name).lower() == 'content-length'
                            and declared is None):
                        continue
                    self.send_header(str(name), str(value))
                self.send_header('Cache-Control', 'no-store')
                self.send_header('X-Content-Type-Options', 'nosniff')
                self.send_header('Referrer-Policy', 'no-referrer')
                self.send_header('Strict-Transport-Security', 'max-age=31536000')
                self.send_header(
                    'Permissions-Policy',
                    'camera=(), microphone=(), geolocation=(), payment=()')
                if declared is None:
                    # HTTP/1.1 keep-alive needs an explicit length; an
                    # unknown-size stream must close after the body.
                    self.close_connection = True
                    self.send_header('Connection', 'close')
                self.end_headers()
                written = 0
                for chunk in result.chunks:
                    if chunk:
                        written += len(chunk)
                        self.wfile.write(chunk)
                if declared is not None and written != declared:
                    # Do not reuse a connection whose framing no longer matches
                    # the advertised Content-Length.
                    self.close_connection = True
                try:
                    self.wfile.flush()
                except Exception:
                    pass
            except (ConnectionError, TimeoutError, OSError):
                self.close_connection = True
            except Exception:
                self.close_connection = True
            finally:
                result.close()

        def _handle_media(self):
            match = _MEDIA_PATH_RE.fullmatch(self.path)
            if not match:
                self._send(404, {'error': 'Not found'})
                return
            ranges = self.headers.get_all('Range', [])
            range_header = ranges[0] if len(ranges) == 1 else ''
            if (range_header and (
                    len(range_header) > 64 or '\r' in range_header
                    or '\n' in range_header)):
                range_header = ''
            try:
                # A slow phone or tunnel may pause between writes; keep
                # API/request timeouts short but allow media streaming to
                # outlast a single short socket timeout.
                self.connection.settimeout(60)
                result = service.media_get(
                    match.group(1), match.group(2), range_header)
            except MediaNotFound:
                self._send(404, {'error': 'Not found'})
                self.connection.settimeout(8)
                return
            except Exception:
                self._send(502, {'error': 'Media unavailable'})
                self.connection.settimeout(8)
                return
            try:
                self._send_media(result)
            finally:
                try:
                    self.connection.settimeout(8)
                except OSError:
                    pass

        def _request_has_body(self):
            if self.headers.get('Transfer-Encoding'):
                return True
            lengths = self.headers.get_all('Content-Length', [])
            if not lengths:
                return False
            if len(lengths) != 1:
                return True
            try:
                return int(lengths[0]) != 0
            except (TypeError, ValueError):
                return True

        def do_GET(self):
            if self._request_has_body():
                self.close_connection = True
                self._send(400, {'error': 'GET request bodies are not accepted'})
                return
            if not self._guard():
                return
            static = {
                '/': (HTML, 'text/html; charset=utf-8'),
                '/app.css': (CSS, 'text/css; charset=utf-8'),
                '/app.js': (JS, 'text/javascript; charset=utf-8'),
            }
            if self.path in static:
                self._send(200, *static[self.path])
            elif self.path == '/manifest.webmanifest':
                self._send(200, PWA_MANIFEST_JSON,
                           'application/manifest+json; charset=utf-8')
            elif self.path == '/sw.js':
                self._send(200, PWA_SERVICE_WORKER_JS,
                           'text/javascript; charset=utf-8')
            elif self.path == '/pwa/icon-192.png':
                self._send(200, PWA_ICON_192_PNG, 'image/png')
            elif self.path == '/pwa/icon-512.png':
                self._send(200, PWA_ICON_512_PNG, 'image/png')
            elif self.path == '/hls.js':
                self._send(200, HLS_JS, 'text/javascript; charset=utf-8')
            elif self.path == '/artplayer.js':
                self._send(200, ARTPLAYER_JS, 'text/javascript; charset=utf-8')
            elif (self.path.startswith('/media/')
                  and not self.path.startswith('/media/../')):
                self._handle_media()
            elif self.path.startswith('/api/'):
                if not self._auth():
                    return
                self._send(404, {'error': 'Not found'})
            else:
                self._send(404, {'error': 'Not found'})

        def _drain_chunked_body(self, limit=MAX_BODY):
            """Best-effort bounded discard of a chunked request body."""
            total = 0
            try:
                while True:
                    line = self.rfile.readline(64)
                    if not line:
                        return False
                    size_text = line.split(b';', 1)[0].strip()
                    size = int(size_text, 16)
                    if size < 0:
                        return False
                    total += size
                    if total > limit:
                        return False
                    if size == 0:
                        while True:
                            tail = self.rfile.readline(1024)
                            if tail in (b'\r\n', b'\n', b''):
                                return True
                    remaining = size + 2
                    while remaining > 0:
                        data = self.rfile.read(min(remaining, 65536))
                        if not data:
                            return False
                        remaining -= len(data)
            except (ValueError, OSError):
                return False

        def do_POST(self):
            # Consume a small declared body before any early rejection.  Closing
            # a socket with unread request bytes makes the client see a TCP RST
            # (ConnectionAbortedError) instead of the 401/403/400 response.
            declared_body = None
            unread_body = False
            try:
                lengths = self.headers.get_all('Content-Length', [])
                if self.headers.get('Transfer-Encoding'):
                    unread_body = not self._drain_chunked_body()
                elif len(lengths) == 1:
                    declared = int(lengths[0])
                    if 0 < declared <= MAX_BODY:
                        declared_body = self.rfile.read(declared)
                    elif declared > MAX_BODY:
                        unread_body = True
                else:
                    unread_body = True
            except (ValueError, OSError):
                declared_body = None
                unread_body = True
            if not self._guard() or not self._auth():
                if unread_body:
                    self.close_connection = True
                return
            try:
                lengths = self.headers.get_all('Content-Length', [])
                if self.headers.get('Transfer-Encoding') or len(lengths) != 1:
                    raise ValueError(
                        'Content-Length is required; chunked bodies are not accepted')
                size = int(lengths[0])
                if not 0 < size <= MAX_BODY:
                    if unread_body:
                        self.close_connection = True
                    self._send(413, {'error': 'Request is too large or empty'})
                    return
                if self.headers.get_content_type() != 'application/json':
                    raise ValueError('Use application/json')
                if declared_body is not None and len(declared_body) == size:
                    raw = declared_body
                else:
                    raw = self.rfile.read(size)
                if len(raw) != size:
                    raise ValueError('Incomplete request body')
                data = json.loads(raw.decode('utf-8'))
                if not isinstance(data, dict):
                    raise ValueError('Expected an object')
                route = routes.get(self.path)
                if route is None:
                    self._send(404, {'error': 'Not found'})
                    return
                allowed, required, min_keys, handler = route
                keys = set(data)
                if not keys <= allowed:
                    raise ValueError('Unexpected field')
                if not required <= keys:
                    raise ValueError('Missing required field')
                if len(keys) < min_keys:
                    raise ValueError('At least one field is required')
                result = handler(data)
                if self.path == '/api/thumb':
                    if result is None:
                        self._send(404, {'error': 'Thumbnail unavailable'})
                    else:
                        self._send(200, result, 'image/jpeg')
                elif self.path == '/api/library/cover':
                    if result is None:
                        self._send(404, {'error': 'Cover unavailable'})
                    else:
                        self._send(200, result, 'image/jpeg')
                else:
                    self._send(200, result)
            except KeyError:
                self.close_connection = True
                self._send(404, {'error': 'Not found'})
            except StorageWriteError:
                self._send(503, {
                    'error': 'Storage failed; queue halted. Check disk health before resuming.'})
            except (ValueError, TypeError, UnicodeError, RecursionError):
                self.close_connection = True
                self._send(400, {'error': 'Invalid request or unsupported value'})
            except WatchError as exc:
                self._send(503, {
                    'error': str(exc)[:300] or 'Watch page unavailable'})
            except (ConnectionError, TimeoutError):
                pass  # Client disconnected mid-request (window closing).
            except OSError:
                self._send(503, {'error': 'I/O unavailable'})
            except Exception as exc:
                print(f'[desktop server] {type(exc).__name__}: {exc}',
                      file=sys.stderr, flush=True)
                self._send(500, {'error': 'Internal error'})

    server = BoundedServer((host, port), Handler,
                           exclusive_address=exclusive_address)
    actual_port = server.server_port
    defaults = {f'localhost:{actual_port}', f'127.0.0.1:{actual_port}'}
    if host not in {'0.0.0.0', '::', ''}:
        defaults.add(f'{host.lower()}:{actual_port}')
    server.allowed_hosts = {
        value.lower() for value in (allowed_hosts or defaults)}
    return server


__all__ = ['make_server', 'MAX_BODY', 'HTML', 'CSS', 'JS']
