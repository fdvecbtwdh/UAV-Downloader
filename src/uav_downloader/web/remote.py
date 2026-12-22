"""Opt-in LAN / Tailscale listener for using the HTML UI from a phone.

The desktop window keeps its own loopback-only server and random launch token.
This manager optionally starts a second HTTP server on the same
``DesktopService`` bound to all interfaces so a phone (or another browser on a
LAN / Tailscale network) can open the same single-page app.  The remote
listener uses a persistent pairing token stored under the product data
directory; every ``/api/*`` request still requires that bearer token.
"""
from __future__ import annotations

import json
import os
import re
import secrets
import socket
import threading
from urllib.parse import urlsplit

from uav_downloader.core.paths import product_data_dir


DEFAULT_REMOTE_PORT = 8787
REMOTE_BIND_HOST = '0.0.0.0'
MIN_REMOTE_PORT = 1024
MAX_REMOTE_PORT = 65535

_TOKEN_RE = re.compile(r'^[A-Za-z0-9_-]{32,256}$')
_HOST_RE = re.compile(
    r'^(?=.{1,253}$)(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)*'
    r'[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$')
_PORT_PROBE_TIMEOUT = 0.25


def _normalize_public_url(value) -> str:
    """Return a canonical ``https://host[:port]`` origin, or '' when unset."""
    if value is None:
        return ''
    if not isinstance(value, str):
        raise ValueError('public_url must be a string')
    text = value.strip()
    if not text:
        return ''
    if len(text) > 300 or any(ord(ch) <= 32 or ord(ch) == 127 for ch in text):
        raise ValueError('public_url is invalid')
    try:
        parsed = urlsplit(text)
        port = parsed.port
    except ValueError as exc:
        raise ValueError('public_url is invalid') from exc
    if (parsed.scheme.lower() != 'https' or not parsed.hostname
            or parsed.username is not None or parsed.password is not None):
        raise ValueError('public_url must be an https origin')
    if parsed.path not in ('', '/') or parsed.query or parsed.fragment:
        raise ValueError('public_url must not contain a path, query or fragment')
    host = parsed.hostname.lower()
    if not _HOST_RE.fullmatch(host):
        raise ValueError('public_url host is invalid')
    if port is not None and not 1 <= port <= 65535:
        raise ValueError('public_url port is invalid')
    netloc = host if port in (None, 443) else f'{host}:{port}'
    return f'https://{netloc}'


def new_paired_token() -> str:
    return secrets.token_urlsafe(32)


def _valid_token(value) -> str:
    if not isinstance(value, str):
        return ''
    value = value.strip()
    return value if _TOKEN_RE.fullmatch(value) else ''


def local_ipv4_addresses() -> list[str]:
    """Best-effort list of non-loopback IPv4 addresses of this machine."""
    found: set[str] = set()
    try:
        for info in socket.getaddrinfo(
                socket.gethostname(), None, socket.AF_INET):
            address = info[4][0] if len(info) > 4 and info[4] else ''
            if (isinstance(address, str) and address
                    and not address.startswith('127.')
                    and address != '0.0.0.0'
                    and not address.startswith('169.254.')):
                found.add(address)
    except OSError:
        pass
    try:
        # UDP connect sends no packets; it only asks the OS which local
        # interface would be used for a default route (Wi-Fi / Ethernet /
        # Tailscale).
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            sock.settimeout(_PORT_PROBE_TIMEOUT)
            sock.connect(('8.8.8.8', 80))
            address = sock.getsockname()[0]
            if (isinstance(address, str) and address
                    and not address.startswith('127.')
                    and address != '0.0.0.0'
                    and not address.startswith('169.254.')):
                found.add(address)
        except OSError:
            pass
        finally:
            try:
                sock.close()
            except OSError:
                pass
    except OSError:
        pass
    return sorted(found)


def _default_server_factory(service, token, host, port):
    # Imported lazily: desktop_server imports the frontend modules and is
    # created by the running app, not by this manager's module import.
    from uav_downloader.web.desktop_server import make_server
    return make_server(
        service, token, host=host, port=port, allowed_hosts={'*'},
        exclusive_address=True)


class RemoteAccessManager:
    """Owns the opt-in remote HTTP listener and its persisted config."""

    def __init__(self, service, *, config_path=None, server_factory=None,
                 host=REMOTE_BIND_HOST):
        self._service = service
        self._config_path = (
            str(config_path) if config_path
            else str(product_data_dir() / 'remote_access.json'))
        self._server_factory = server_factory or _default_server_factory
        self._host = str(host or REMOTE_BIND_HOST)
        self._lock = threading.RLock()
        self._server = None
        self._thread = None
        self._error = ''
        self._save_error = ''
        self._enabled = False
        self._port = DEFAULT_REMOTE_PORT
        self._public_url = ''
        self._token = new_paired_token()
        self._load()

    # ── Persistence ─────────────────────────────────────────────────
    def _load(self):
        try:
            with open(self._config_path, 'r', encoding='utf-8') as handle:
                raw = json.load(handle)
        except (OSError, ValueError, TypeError):
            return
        if not isinstance(raw, dict):
            return
        enabled = raw.get('enabled')
        if isinstance(enabled, bool):
            self._enabled = enabled
        port = raw.get('port')
        if (not isinstance(port, bool) and isinstance(port, int)
                and MIN_REMOTE_PORT <= port <= MAX_REMOTE_PORT):
            self._port = port
        token = _valid_token(raw.get('token'))
        if token:
            self._token = token
        try:
            self._public_url = _normalize_public_url(raw.get('public_url'))
        except ValueError:
            self._public_url = ''

    def _save(self) -> bool:
        try:
            folder = os.path.dirname(self._config_path)
            if folder:
                os.makedirs(folder, exist_ok=True)
            tmp = self._config_path + '.tmp'
            payload = {
                'enabled': bool(self._enabled),
                'port': int(self._port),
                'public_url': self._public_url,
                'token': self._token,
            }
            with open(tmp, 'w', encoding='utf-8') as handle:
                json.dump(payload, handle, ensure_ascii=False,
                          indent=2, sort_keys=True)
                handle.flush()
                try:
                    os.fsync(handle.fileno())
                except OSError:
                    pass
            os.replace(tmp, self._config_path)
            return True
        except OSError:
            return False

    # ── Listener lifecycle ──────────────────────────────────────────
    def _start(self) -> bool:
        if self._server is not None:
            return True
        try:
            server = self._server_factory(
                self._service, self._token, self._host, self._port)
        except Exception:
            self._error = 'bind_failed'
            return False
        thread = threading.Thread(
            target=server.serve_forever, kwargs={'poll_interval': 0.25},
            daemon=True, name='uav-remote-http')
        thread.start()
        self._server = server
        self._thread = thread
        self._error = ''
        return True

    def _stop(self) -> None:
        server = self._server
        thread = self._thread
        self._server = None
        self._thread = None
        if server is not None:
            try:
                server.shutdown()
            except Exception:
                pass
            try:
                server.server_close()
            except Exception:
                pass
        if thread is not None and thread is not threading.current_thread():
            try:
                thread.join(2.0)
            except Exception:
                pass

    # ── Public API ──────────────────────────────────────────────────
    def state(self) -> dict:
        with self._lock:
            running = self._server is not None
            addresses = local_ipv4_addresses()
            links = []
            if running:
                links = [
                    f'http://{address}:{self._port}/#t={self._token}'
                    for address in addresses
                ]
            return {
                'enabled': bool(self._enabled),
                'running': running,
                'host': self._host,
                'port': int(self._port),
                'public_url': self._public_url,
                'token': self._token,
                'addresses': addresses,
                'links': links,
                'error': '' if running else str(self._error or ''),
                'save_error': str(self._save_error or ''),
            }

    def configure(self, patch: dict) -> dict:
        if not isinstance(patch, dict):
            raise ValueError('Remote access settings must be an object')
        if not patch:
            raise ValueError('At least one field is required')
        if not set(patch) <= {'enabled', 'port', 'public_url', 'rotate_token'}:
            raise ValueError('Unknown remote access setting')
        new_enabled = None
        new_port = None
        new_public_url = None
        rotate_token = False
        if 'enabled' in patch:
            value = patch['enabled']
            if not isinstance(value, bool):
                raise ValueError('enabled must be a boolean')
            new_enabled = value
        if 'port' in patch:
            value = patch['port']
            if isinstance(value, bool) or not isinstance(value, int):
                raise ValueError('port must be an integer')
            if not MIN_REMOTE_PORT <= value <= MAX_REMOTE_PORT:
                raise ValueError('port is out of range')
            new_port = value
        if 'public_url' in patch:
            new_public_url = _normalize_public_url(patch['public_url'])
        if 'rotate_token' in patch:
            value = patch['rotate_token']
            if not isinstance(value, bool):
                raise ValueError('rotate_token must be a boolean')
            rotate_token = value
        with self._lock:
            old_port = self._port
            if new_port is not None:
                self._port = new_port
            if new_enabled is not None:
                self._enabled = new_enabled
            if new_public_url is not None:
                self._public_url = new_public_url
            if rotate_token:
                self._token = new_paired_token()
            if not self._enabled:
                self._stop()
                self._error = ''
            elif self._server is None or self._port != old_port or rotate_token:
                self._stop()
                self._start()
            saved = self._save()
            self._save_error = '' if saved else 'save_failed'
            return self.state()

    def start_if_enabled(self) -> dict:
        with self._lock:
            if self._enabled and self._server is None:
                self._start()
            return self.state()

    def shutdown(self) -> None:
        with self._lock:
            self._stop()


__all__ = [
    'RemoteAccessManager',
    'DEFAULT_REMOTE_PORT',
    'REMOTE_BIND_HOST',
    'local_ipv4_addresses',
    'new_paired_token',
]
