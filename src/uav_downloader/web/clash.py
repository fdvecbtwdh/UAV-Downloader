"""Clash / mihomo controller integration for node availability testing.

The desktop app talks to the local Clash core's external controller: either
an HTTP controller (``http://127.0.0.1:9090`` plus an optional secret) or,
on Windows with Clash Party / mihomo-party (which disables the TCP
controller), the core's named pipe (``\\\\.\\pipe\\MihomoParty\\...``).

Every check uses ``GET /proxies/{node}/delay`` so tests never change the
selected node of any proxy group.
"""
from __future__ import annotations

import json
import os
import re
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib.parse import urlsplit, urlunsplit

from uav_downloader.core import config

DEFAULT_CONTROLLER = '127.0.0.1:9090'
DEFAULT_TIMEOUT_MS = 5000
MIN_TIMEOUT_MS = 500
MAX_TIMEOUT_MS = 30000
DEFAULT_CONCURRENCY = 12
MIN_CONCURRENCY = 1
MAX_CONCURRENCY = 32
DEFAULT_AUTO_MINUTES = 0
MAX_AUTO_MINUTES = 1440
VALID_MODES = frozenset({'auto', 'http', 'pipe'})
GROUP_TYPES = frozenset({
    'Selector', 'URLTest', 'Fallback', 'LoadBalance', 'Relay',
})
NON_NODE_TYPES = GROUP_TYPES | frozenset({
    'Direct', 'Reject', 'Compatible', 'Pass',
})
DEFAULT_SITES = (
    ('JableTV', 'https://jable.tv/'),
    ('MissAV', 'https://missav.ai/'),
    ('SupJav', 'https://supjav.com/'),
    ('Hanime1', 'https://hanime1.me/'),
    ('Huangguo', 'https://huangguoai.com/'),
)
PROBE_MAX_WORKERS = 5
MIRROR_PROBE_LIMIT = 3
MIRROR_PROBE_TIMEOUT_S = 2.0
DEEP_TIMEOUT_MIN_S = 1.5
DEEP_TIMEOUT_MAX_S = 3.0
_PIPE_ROOT = '\\\\.\\pipe'
_PIPE_LOCKS = {}
_PIPE_LOCKS_GUARD = threading.Lock()


def _pipe_lock(path: str) -> threading.Lock:
    with _PIPE_LOCKS_GUARD:
        lock = _PIPE_LOCKS.get(path)
        if lock is None:
            lock = threading.Lock()
            _PIPE_LOCKS[path] = lock
        return lock


class ClashError(Exception):
    """A controller/protocol failure; ``status`` is the HTTP-like status."""

    def __init__(self, message, status=None):
        super().__init__(message)
        self.status = status


def normalize_pipe_name(pipe) -> str:
    value = str(pipe or '').strip()
    if not value:
        return ''
    if value.startswith(_PIPE_ROOT + '\\'):
        return value
    if value.startswith(_PIPE_ROOT):
        rest = value[len(_PIPE_ROOT):].lstrip('\\')
        return _PIPE_ROOT + '\\' + rest if rest else ''
    return _PIPE_ROOT + '\\' + value.lstrip('\\')


def discover_pipe() -> str:
    """Return the first Clash/mihomo named pipe on Windows, or ''."""
    if os.name != 'nt':
        return ''
    try:
        names = os.listdir(_PIPE_ROOT)
    except OSError:
        return ''
    candidates = [
        name for name in names
        if isinstance(name, str) and 'mihomo' in name.lower()
    ]
    if not candidates:
        return ''
    candidates.sort(key=lambda name: (len(name), name.lower()))
    return _PIPE_ROOT + '\\' + candidates[0]


def _decode_chunked(data: bytes) -> bytes:
    out = bytearray()
    while data:
        line, sep, rest = data.partition(b'\r\n')
        if not sep:
            break
        try:
            size = int(line.split(b';', 1)[0].strip() or b'0', 16)
        except ValueError:
            break
        if size <= 0:
            break
        out += rest[:size]
        data = rest[size + 2:]
    return bytes(out)


def _parse_http_response(data: bytes):
    head, sep, rest = data.partition(b'\r\n\r\n')
    if not sep:
        raise ClashError('Invalid controller response')
    lines = head.split(b'\r\n')
    try:
        status = int(lines[0].split(b' ')[1])
    except (IndexError, ValueError):
        raise ClashError('Invalid controller response') from None
    headers = {}
    for line in lines[1:]:
        key, colon, value = line.partition(b':')
        if colon:
            headers[key.strip().lower().decode('latin-1')] = (
                value.strip().decode('latin-1'))
    if headers.get('transfer-encoding', '').lower() == 'chunked':
        rest = _decode_chunked(rest)
    elif 'content-length' in headers:
        try:
            length = int(headers['content-length'])
        except ValueError:
            length = len(rest)
        rest = rest[:max(0, length)]
    return status, headers, rest


def _json_payload(data: bytes):
    if not data:
        return {}
    try:
        return json.loads(data.decode('utf-8'))
    except (UnicodeDecodeError, ValueError):
        return {'message': data[:200].decode('utf-8', 'replace')}


class PipeTransport:
    kind = 'pipe'

    def __init__(self, pipe_path: str):
        self.pipe_path = normalize_pipe_name(pipe_path)
        if not self.pipe_path:
            raise ClashError('No Clash named pipe found on this system')

    @property
    def endpoint(self) -> str:
        return self.pipe_path

    def request(self, method: str, path: str, body=None, timeout: float = 15.0):
        raw = json.dumps(body).encode('utf-8') if body is not None else b''
        head = (
            f'{method} {path} HTTP/1.1\r\n'
            f'Host: 127.0.0.1\r\n'
            f'Connection: close\r\n'
            f'Content-Type: application/json\r\n'
            f'Content-Length: {len(raw)}\r\n\r\n'
        ).encode('ascii')
        # Clash Party's controller pipe accepts a single connection at a time;
        # serialize requests through it and retry briefly if another local
        # client (e.g. the Clash Party window) holds the pipe.
        with _pipe_lock(self.pipe_path):
            last_error = None
            for attempt in range(3):
                try:
                    data = self._roundtrip(head + raw, timeout)
                    break
                except OSError as exc:
                    last_error = exc
                    time.sleep(0.05 + 0.1 * attempt)
            else:
                raise ClashError(
                    f'Clash controller pipe unavailable: '
                    f'{type(last_error).__name__}'
                ) from last_error
        status, _headers, payload = _parse_http_response(data)
        return status, _json_payload(payload)

    def _roundtrip(self, request_bytes: bytes, timeout: float) -> bytes:
        del timeout  # the controller bounds delay tests itself; reads end at EOF
        handle = open(self.pipe_path, 'r+b', buffering=0)
        try:
            handle.write(request_bytes)
            chunks = []
            while True:
                chunk = handle.read(65536)
                if not chunk:
                    break
                chunks.append(chunk)
            return b''.join(chunks)
        finally:
            try:
                handle.close()
            except OSError:
                pass


class HttpTransport:
    kind = 'http'

    def __init__(self, controller: str, secret: str = ''):
        value = str(controller or '').strip()
        if '://' not in value:
            value = 'http://' + value
        parsed = urllib.parse.urlsplit(value)
        if (parsed.scheme not in {'http', 'https'} or not parsed.hostname or
                parsed.username is not None or parsed.password is not None or
                parsed.query or parsed.fragment):
            raise ClashError('Invalid Clash controller address')
        self.base = value.rstrip('/')
        self.secret = str(secret or '')

    @property
    def endpoint(self) -> str:
        return self.base

    def request(self, method: str, path: str, body=None, timeout: float = 15.0):
        data = json.dumps(body).encode('utf-8') if body is not None else None
        request = urllib.request.Request(
            self.base + path, data=data, method=method)
        if data is not None:
            request.add_header('Content-Type', 'application/json')
        if self.secret:
            request.add_header('Authorization', 'Bearer ' + self.secret)
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        try:
            with opener.open(request, timeout=timeout) as response:
                return response.status, _json_payload(response.read())
        except urllib.error.HTTPError as exc:
            try:
                payload = _json_payload(exc.read())
            except Exception:
                payload = {}
            return exc.code, payload
        except Exception as exc:
            raise ClashError(
                f'Clash controller unreachable: {type(exc).__name__}'
            ) from exc


class ClashClient:
    """Minimal controller client that transparently picks a transport."""

    def __init__(self, *, mode='auto', controller=DEFAULT_CONTROLLER,
                 secret='', pipe='', timeout: float = 15.0):
        self.mode = mode if mode in VALID_MODES else 'auto'
        self.controller = controller or DEFAULT_CONTROLLER
        self.secret = secret or ''
        self.pipe = pipe or ''
        self.timeout = timeout
        self.transport = None

    def _build_transports(self):
        if self.mode == 'pipe':
            pipe_path = normalize_pipe_name(self.pipe) or discover_pipe()
            return [PipeTransport(pipe_path)]
        if self.mode == 'http':
            return [HttpTransport(self.controller, self.secret)]
        transports = []
        pipe_path = normalize_pipe_name(self.pipe) or discover_pipe()
        if pipe_path:
            transports.append(PipeTransport(pipe_path))
        try:
            transports.append(HttpTransport(self.controller, self.secret))
        except ClashError:
            pass
        if not transports:
            raise ClashError('No Clash controller is available')
        return transports

    def _call(self, method: str, path: str, body=None,
              ok_statuses=(200,)) -> dict:
        errors = []
        for transport in self._build_transports():
            try:
                status, payload = transport.request(
                    method, path, body=body, timeout=self.timeout)
            except ClashError as exc:
                errors.append(str(exc))
                continue
            if status not in ok_statuses:
                message = ''
                if isinstance(payload, dict):
                    message = payload.get('message') or payload.get('error') or ''
                raise ClashError(
                    str(message) or f'Controller returned HTTP {status}',
                    status=status)
            self.transport = transport
            return payload if isinstance(payload, dict) else {}
        raise ClashError('; '.join(dict.fromkeys(errors))
                         if errors else 'Clash controller is not available')

    def get_json(self, path: str) -> dict:
        return self._call('GET', path, ok_statuses=(200,))

    def put_json(self, path: str, body) -> dict:
        return self._call('PUT', path, body=body, ok_statuses=(200, 204))

    def version(self) -> dict:
        return self.get_json('/version')

    def proxies(self) -> dict:
        data = self.get_json('/proxies')
        proxies = data.get('proxies')
        return proxies if isinstance(proxies, dict) else {}

    def rules(self) -> list:
        data = self.get_json('/rules')
        rules = data.get('rules')
        return rules if isinstance(rules, list) else []


def probe(client):
    """Return (version, proxies, rules) from an initialized client."""
    version_data = client.version()
    version = ''
    if isinstance(version_data, dict):
        version = str(version_data.get('version') or '')
    return version, client.proxies(), client.rules()


def group_map(proxies) -> dict:
    groups = {}
    for name, data in (proxies or {}).items():
        if isinstance(name, str) and isinstance(data, dict) and isinstance(
                data.get('all'), list):
            groups[name] = data
    return groups


def group_nodes(proxies, group_name) -> list:
    if not isinstance(proxies, dict):
        return []
    group = proxies.get(group_name)
    if not isinstance(group, dict) or not isinstance(group.get('all'), list):
        return []
    nodes = []
    for member in group.get('all', []):
        if not isinstance(member, str) or not member:
            continue
        data = proxies.get(member)
        proxy_type = data.get('type') if isinstance(data, dict) else None
        if proxy_type in NON_NODE_TYPES:
            continue
        if member not in nodes:
            nodes.append(member)
    return nodes


def pick_group(proxies, rules, configured='') -> str:
    groups = group_map(proxies)
    if isinstance(configured, str) and configured.strip():
        wanted = configured.strip()
        if wanted in groups:
            return wanted
        raise ClashError('Proxy group not found')
    counts = {}
    if isinstance(rules, list):
        for rule in rules:
            if not isinstance(rule, dict):
                continue
            target = rule.get('proxy')
            if isinstance(target, str) and target in groups:
                counts[target] = counts.get(target, 0) + 1
    if counts:
        return max(counts, key=lambda name: (counts[name], name))
    for name, data in groups.items():
        if name != 'GLOBAL' and data.get('type') == 'Selector':
            return name
    if groups:
        return next(iter(groups))
    raise ClashError('No proxy group found')


def groups_summary(proxies, rules, configured=''):
    """Return (groups list for the UI, selected group name)."""
    groups = group_map(proxies)
    summary = []
    for name, data in groups.items():
        summary.append({
            'name': name,
            'type': str(data.get('type') or ''),
            'now': str(data.get('now') or ''),
            'count': len(group_nodes(proxies, name)),
        })
    try:
        selected = pick_group(proxies, rules, configured)
    except ClashError:
        selected = ''
    return summary, selected


def delay_test(client, node: str, url: str, timeout_ms: int) -> dict:
    """Run one controller delay check; never raises."""
    safe_node = urllib.parse.quote(str(node), safe='')
    safe_url = urllib.parse.quote(str(url), safe='')
    path = (
        f'/proxies/{safe_node}/delay?timeout={int(timeout_ms)}'
        f'&url={safe_url}'
    )
    try:
        payload = client.get_json(path)
    except ClashError as exc:
        return {'ok': False, 'delay_ms': None, 'error': str(exc)[:120]}
    except Exception as exc:  # pragma: no cover - defensive
        return {'ok': False, 'delay_ms': None,
                'error': type(exc).__name__}
    delay = payload.get('delay') if isinstance(payload, dict) else None
    if isinstance(delay, int) and not isinstance(delay, bool) and delay > 0:
        return {'ok': True, 'delay_ms': int(delay), 'error': ''}
    message = payload.get('message') if isinstance(payload, dict) else ''
    return {'ok': False, 'delay_ms': None,
            'error': str(message or 'no delay')[:120]}


def group_delay(client, group: str, url: str, timeout_ms: int) -> dict:
    """Test every member of a proxy group in one controller request.

    mihomo runs the checks for all group members in parallel and returns
    ``{node: delay_ms}``; members that fail are simply absent.  Any HTTP
    response counts as success here (even a 403 Cloudflare page), which is
    why a deep connectivity pass exists for the strict check.
    """
    safe_group = urllib.parse.quote(str(group), safe='')
    safe_url = urllib.parse.quote(str(url), safe='')
    path = (
        f'/group/{safe_group}/delay?timeout={int(timeout_ms)}'
        f'&url={safe_url}'
    )
    payload = client.get_json(path)
    if not isinstance(payload, dict):
        raise ClashError('Invalid group delay response')
    return payload


def controller_config(client) -> dict:
    """Return the controller's runtime settings (ports, mode), tolerating errors."""
    try:
        data = client.get_json('/configs')
    except Exception:
        return {}
    return data if isinstance(data, dict) else {}


def proxy_port(cfg) -> int:
    """Pick the local HTTP proxy port (mixed-port first, then the HTTP port)."""
    if not isinstance(cfg, dict):
        return 0
    for key in ('mixed-port', 'port'):
        try:
            value = int(cfg.get(key) or 0)
        except (TypeError, ValueError):
            continue
        if 0 < value < 65536:
            return value
    return 0


BROWSER_UA = (
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
    '(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36'
)


def classify_response(status, headers) -> dict:
    """Map one real HTTP response to ok / blocked (Cloudflare) / error."""
    try:
        status = int(status or 0)
    except (TypeError, ValueError):
        status = 0
    lowered = {}
    if headers is not None:
        try:
            for key, value in headers.items():
                lowered[str(key).lower()] = str(value).lower()
        except Exception:
            lowered = {}
    mitigated = lowered.get('cf-mitigated', '')
    server = lowered.get('server', '')
    cloudflare = 'cloudflare' in server or bool(mitigated)
    if mitigated == 'challenge' or status in (403, 429) or (
            status == 503 and 'cloudflare' in server):
        return {
            'state': 'blocked',
            'status': status or None,
            'error': 'Cloudflare' if cloudflare else f'HTTP {status}',
        }
    if 200 <= status < 400:
        return {'state': 'ok', 'status': status, 'error': ''}
    return {'state': 'error', 'status': status or None,
            'error': f'HTTP {status}' if status else 'Invalid response'}


def _mirror_hosts_for(host: str) -> list:
    host = str(host or '').strip().lower().rstrip('.')
    if host.startswith('www.'):
        host = host[4:]
    mirrors = getattr(config, 'MIRRORS', {}) or {}
    for hosts in mirrors.values():
        normalized = [
            str(item).strip().lower().rstrip('.')
            for item in (hosts or [])
            if str(item).strip()
        ]
        if host in normalized:
            return normalized
    return []


def probe_candidates(url: str, limit: int = MIRROR_PROBE_LIMIT) -> list:
    """Return the homepage plus allowed mirror hosts for the same path."""
    raw = str(url or '')
    try:
        parsed = urlsplit(raw)
    except ValueError:
        return [raw]
    host = (parsed.hostname or '').strip().lower().rstrip('.')
    hosts = _mirror_hosts_for(host)
    candidates = [raw]
    try:
        max_items = max(1, int(limit))
    except (TypeError, ValueError):
        max_items = MIRROR_PROBE_LIMIT
    for alternate in hosts:
        if not alternate:
            continue
        if alternate in {host, 'www.' + host} or 'www.' + alternate == host:
            continue
        candidate = urlunsplit((
            parsed.scheme or 'https', alternate, parsed.path or '/',
            parsed.query, ''))
        if candidate not in candidates:
            candidates.append(candidate)
        if len(candidates) >= max_items:
            break
    return candidates


def _cf_override_for_url(url: str):
    getter = getattr(config, 'get_cf_override', None)
    if not callable(getter):
        return None
    try:
        host = (urlsplit(str(url or '')).hostname or '').strip().lower().rstrip('.')
    except ValueError:
        return None
    if not host:
        return None
    try:
        override = getter(host)
        if not override and host.startswith('www.'):
            override = getter(host[4:])
    except Exception:
        return None
    if isinstance(override, dict) and override:
        return override
    return None


def _make_probe_session():
    """Prefer a Chrome-impersonating session, falling back to requests."""
    try:
        from curl_cffi import requests as cffi_requests
        return cffi_requests.Session(impersonate='chrome')
    except Exception:
        pass
    import requests
    session = requests.Session()
    try:
        session.trust_env = False
    except Exception:
        pass
    return session


def _probe_once(url, port, timeout_s, *, session, user_agent=BROWSER_UA):
    proxies = {
        'http': f'http://127.0.0.1:{int(port)}',
        'https': f'http://127.0.0.1:{int(port)}',
    }
    override = _cf_override_for_url(url)
    ua = user_agent
    cookies = None
    if override:
        if isinstance(override.get('ua'), str) and override['ua'].strip():
            ua = override['ua'].strip()
        cookie = override.get('cookie')
        if isinstance(cookie, str) and cookie:
            cookies = {'cf_clearance': cookie}
    headers = {
        'User-Agent': ua,
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
        'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
    }
    kwargs = {
        'proxies': proxies,
        'timeout': timeout_s,
        'allow_redirects': True,
        'headers': headers,
        'stream': True,
    }
    if cookies:
        kwargs['cookies'] = cookies
    try:
        response = session.request('GET', url, **kwargs)
        status = getattr(response, 'status_code', 0)
        response_headers = getattr(response, 'headers', {})
        try:
            response.close()
        except Exception:
            pass
        return classify_response(status, response_headers)
    except Exception as exc:
        name = type(exc).__name__
        state = 'timeout' if 'timeout' in name.lower() else 'error'
        return {'state': state, 'status': None, 'error': name[:120]}


def probe_site(url: str, port: int, timeout_s: float, *, session=None,
               user_agent: str = BROWSER_UA) -> dict:
    """Send a browser-like GET through the currently selected node.

    Uses Chrome TLS impersonation when curl_cffi is available, applies any
    saved Cloudflare override for the host, and treats a site as reachable
    when its primary homepage or an allowed mirror answers with a non-blocked
    response.  Never raises.
    """
    own = session is None
    if own:
        try:
            session = _make_probe_session()
        except Exception as exc:
            return {'state': 'error', 'status': None,
                    'error': type(exc).__name__}
    try:
        candidates = probe_candidates(url) if own else [str(url)]
        primary = None
        for index, candidate in enumerate(candidates):
            effective_timeout = timeout_s
            if index > 0:
                try:
                    effective_timeout = min(
                        float(timeout_s), MIRROR_PROBE_TIMEOUT_S)
                except (TypeError, ValueError):
                    effective_timeout = MIRROR_PROBE_TIMEOUT_S
            outcome = _probe_once(
                candidate, port, effective_timeout,
                session=session, user_agent=user_agent)
            if primary is None:
                primary = outcome
            if isinstance(outcome, dict) and outcome.get('state') == 'ok':
                return outcome
            if index == 0 and not (
                    isinstance(primary, dict)
                    and primary.get('state') == 'blocked'):
                break
        if isinstance(primary, dict):
            return primary
        return {'state': 'error', 'status': None,
                'error': 'invalid probe result'}
    finally:
        if own:
            try:
                session.close()
            except Exception:
                pass


def select_group(client, group: str, name: str) -> None:
    """Select one member in a Selector group (PUT /proxies/{group})."""
    path = '/proxies/' + urllib.parse.quote(str(group), safe='')
    client.put_json(path, {'name': str(name)})


def _normalized_rule_type(value) -> str:
    return ''.join(ch for ch in str(value or '').lower() if ch.isalnum())


def rule_group_for_url(rules, url: str, default: str = '') -> str:
    """Best-effort domain-rule match; falls back to *default* if unknown."""
    try:
        host = (urlsplit(str(url or '')).hostname or '').strip().lower().rstrip('.')
    except ValueError:
        return default
    if not host:
        return default
    for rule in rules or ():
        if not isinstance(rule, dict):
            continue
        kind = _normalized_rule_type(rule.get('type'))
        payload = str(rule.get('payload') or '').strip().lower()
        target = rule.get('proxy')
        if not isinstance(target, str) or not target:
            continue
        if kind == 'domain':
            if host == payload:
                return target
        elif kind == 'domainsuffix':
            if payload and (host == payload or host.endswith('.' + payload)):
                return target
        elif kind == 'domainkeyword':
            if payload and payload in host:
                return target
        elif kind == 'domainregex':
            try:
                if payload and re.search(payload, host):
                    return target
            except re.error:
                continue
        elif kind in ('match', 'final'):
            return target
    return default


def resolve_site_groups(proxies, rules, sites, default_group: str = '') -> dict:
    """Map each site key to the proxy group its domain rules route to."""
    result = {}
    for site, url in sites:
        target = rule_group_for_url(rules, url, default_group)
        result[str(site)] = target or str(default_group or '')
    return result


def deep_probe_timeout(timeout_ms, base) -> float:
    """Adaptive GET timeout for one deep cell from its phase-A delay."""
    try:
        configured = max(2.0, min(15.0, float(timeout_ms) / 1000.0))
    except (TypeError, ValueError):
        configured = 5.0
    cap = min(configured, DEEP_TIMEOUT_MAX_S)
    delay = base.get('delay_ms') if isinstance(base, dict) else None
    if (isinstance(delay, (int, float)) and not isinstance(delay, bool)
            and delay > 0):
        scaled = float(delay) / 1000.0 * 3.0 + 1.0
        return max(DEEP_TIMEOUT_MIN_S, min(cap, scaled))
    return max(DEEP_TIMEOUT_MIN_S, cap)


def _run_probe(probe, url, port, timeout_s):
    try:
        outcome = probe(url, port, timeout_s)
    except Exception as exc:
        outcome = {'state': 'error', 'status': None,
                   'error': type(exc).__name__}
    if not isinstance(outcome, dict):
        outcome = {'state': 'error', 'status': None,
                   'error': 'invalid probe result'}
    return outcome


def _deep_cell(base, outcome) -> dict:
    base = base if isinstance(base, dict) else {}
    state = str(outcome.get('state') or 'error')
    ok = state == 'ok'
    return {
        'ok': ok,
        'delay_ms': base.get('delay_ms'),
        'error': '' if ok else str(outcome.get('error') or '')[:120],
        'state': state,
        'status': outcome.get('status'),
    }


def deep_check_matrix(client, group: str, nodes, sites, results, *,
                      port: int, timeout_ms: int, on_cell=None,
                      probe=None, original_now: str = '',
                      site_groups=None, proxies=None) -> dict:
    """Strict availability pass: temporarily switch the group per node.

    For every node that passed the delay pass, the group selection is moved
    to that node and one tiny browser-like GET per site is made through
    Clash's local HTTP port.  Sites whose phase-A delay already failed are
    left untouched, and the sites that remain are probed concurrently after
    each node switch.  When a site's rules route through a different Selector
    group, that group is switched with the node (and restored afterwards);
    non-selectable routes are recorded as ``skipped`` instead of pretending
    the node blocked the site.  The original selections are restored at the
    end.  Only response headers are transferred.
    """
    probe = probe or probe_site
    pairs = [(str(site), str(url)) for site, url in sites]
    node_names = [str(node) for node in nodes]
    reachable = [
        node for node in node_names
        if any(results.get(node, {}).get(site, {}).get('ok')
               for site, _url in pairs)
    ]
    group_name = str(group)
    groups = group_map(proxies) if isinstance(proxies, dict) else {}
    route_groups = {}
    for site, _url in pairs:
        target = (site_groups or {}).get(site) if isinstance(site_groups, dict) else None
        if not isinstance(target, str) or not target:
            target = group_name
        route_groups[site] = target

    extra_groups = []
    for site, _url in pairs:
        target = route_groups[site]
        if target == group_name or target in extra_groups:
            continue
        data = groups.get(target)
        if isinstance(data, dict) and str(data.get('type') or '') == 'Selector':
            extra_groups.append(target)
    original_extra = {}
    for extra in extra_groups:
        data = groups.get(extra)
        original_extra[extra] = (
            str(data.get('now') or '') if isinstance(data, dict) else '')

    switched_extra = set()
    pool = ThreadPoolExecutor(max_workers=min(
        PROBE_MAX_WORKERS, max(1, len(pairs))))
    try:
        for node in reachable:
            forceable = {}
            node_extra = []
            for site, _url in pairs:
                target = route_groups[site]
                if target == group_name:
                    forceable[site] = True
                elif target in extra_groups:
                    data = groups.get(target) or {}
                    members = data.get('all') if isinstance(data.get('all'), list) else []
                    if node in members:
                        forceable[site] = True
                        if target not in node_extra:
                            node_extra.append(target)
                    else:
                        forceable[site] = False
                else:
                    forceable[site] = False
            select_group(client, group, node)
            failed_extra = set()
            for extra in node_extra:
                try:
                    select_group(client, extra, node)
                    switched_extra.add(extra)
                except Exception:
                    failed_extra.add(extra)
            pending = []
            skipped = []
            for site, url in pairs:
                base = results.get(node, {}).get(site, {})
                if not isinstance(base, dict) or not base.get('ok'):
                    continue
                target = route_groups[site]
                if not forceable.get(site, True) or target in failed_extra:
                    skipped.append(site)
                else:
                    pending.append((site, url, base))
            for site in skipped:
                base = results.get(node, {}).get(site, {})
                cell = {
                    'ok': False,
                    'delay_ms': (base.get('delay_ms')
                                 if isinstance(base, dict) else None),
                    'error': 'Rules route this site through a non-selectable group',
                    'state': 'skipped',
                    'status': None,
                }
                results.setdefault(node, {})[site] = cell
                if on_cell is not None:
                    try:
                        on_cell(node, site, cell)
                    except Exception:
                        pass
            if not pending:
                continue
            futures = {}
            for site, url, base in pending:
                probe_timeout = deep_probe_timeout(timeout_ms, base)
                future = pool.submit(
                    _run_probe, probe, url, port, probe_timeout)
                futures[future] = (site, base)
            for future in as_completed(futures):
                site, base = futures[future]
                try:
                    outcome = future.result()
                except Exception:
                    outcome = {'state': 'error', 'status': None,
                               'error': 'probe failed'}
                cell = _deep_cell(base, outcome)
                results.setdefault(node, {})[site] = cell
                if on_cell is not None:
                    try:
                        on_cell(node, site, cell)
                    except Exception:
                        pass
    finally:
        try:
            pool.shutdown(wait=True)
        except Exception:
            pass
        for extra in [name for name in extra_groups if name in switched_extra]:
            now = original_extra.get(extra)
            if now:
                try:
                    select_group(client, extra, now)
                except Exception:
                    pass
        if original_now:
            try:
                select_group(client, group, original_now)
            except Exception:
                pass
    return results


def run_matrix(client, group: str, nodes, sites, *,
               timeout_ms=DEFAULT_TIMEOUT_MS,
               concurrency=DEFAULT_CONCURRENCY, on_cell=None,
               stop_event=None) -> dict:
    """Test every node against every site; returns {node: {site_key: cell}}.

    Each site is one ``/group/{group}/delay`` request (the controller tests
    all nodes in parallel), so a 60-node group costs five requests rather
    than three hundred.
    """
    pairs = [(str(site), str(url)) for site, url in sites]
    node_names = [str(node) for node in nodes]
    results = {node: {} for node in node_names}
    lock = threading.Lock()

    def test_site(site: str, url: str):
        delays = {}
        error = ''
        if stop_event is not None and stop_event.is_set():
            error = 'cancelled'
        else:
            try:
                delays = group_delay(client, group, url, timeout_ms)
            except ClashError as exc:
                error = str(exc)[:120]
            except Exception as exc:  # pragma: no cover - defensive
                error = type(exc).__name__
        cells = {}
        for node in node_names:
            value = delays.get(node) if isinstance(delays, dict) else None
            if (isinstance(value, int) and not isinstance(value, bool)
                    and value > 0):
                cells[node] = {
                    'ok': True, 'delay_ms': int(value), 'error': '',
                    'state': 'ok', 'status': None,
                }
            else:
                cells[node] = {
                    'ok': False, 'delay_ms': None,
                    'error': error or 'timeout',
                    'state': 'unreachable', 'status': None,
                }
        with lock:
            for node in node_names:
                results[node][site] = cells[node]
        if on_cell is not None:
            for node in node_names:
                try:
                    on_cell(node, site, cells[node])
                except Exception:
                    pass

    if not node_names or not pairs:
        return results
    try:
        workers = max(1, min(int(concurrency), len(pairs)))
    except (TypeError, ValueError):
        workers = 1
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = [
            pool.submit(test_site, site, url) for site, url in pairs
        ]
        for future in futures:
            try:
                future.result()
            except Exception:
                pass
    return results


__all__ = [
    'ClashError', 'ClashClient', 'PipeTransport', 'HttpTransport',
    'DEFAULT_CONTROLLER', 'DEFAULT_TIMEOUT_MS', 'MIN_TIMEOUT_MS',
    'MAX_TIMEOUT_MS', 'DEFAULT_CONCURRENCY', 'MIN_CONCURRENCY',
    'MAX_CONCURRENCY', 'DEFAULT_AUTO_MINUTES', 'MAX_AUTO_MINUTES',
    'VALID_MODES', 'GROUP_TYPES', 'NON_NODE_TYPES', 'DEFAULT_SITES',
    'BROWSER_UA', 'normalize_pipe_name', 'discover_pipe', 'probe',
    'group_map', 'group_nodes', 'pick_group', 'groups_summary',
    'delay_test', 'group_delay', 'run_matrix', 'controller_config',
    'proxy_port', 'classify_response', 'probe_candidates', 'probe_site',
    'rule_group_for_url', 'resolve_site_groups', 'deep_probe_timeout',
    'select_group', 'deep_check_matrix', 'PROBE_MAX_WORKERS',
    'MIRROR_PROBE_LIMIT', 'MIRROR_PROBE_TIMEOUT_S',
    'DEEP_TIMEOUT_MIN_S', 'DEEP_TIMEOUT_MAX_S',
]
