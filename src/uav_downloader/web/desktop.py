"""Desktop shell for the HTML Browser UI (pywebview, with browser fallback).

The old Tk window is replaced by a local, token-protected HTTP server
(`desktop_server`) that serves the single-page app (`desktop_ui`) and talks
to `DesktopService`.  This module only wires the pieces together:

* create a `DesktopService` (reuses `DownloadManager` and the site adapters),
* start `make_server` on 127.0.0.1 with an ephemeral port and random token,
* open `http://127.0.0.1:<port>/#t=<token>` in a pywebview (Edge WebView2)
  window, or in the user's default browser when pywebview is unavailable.

The token is kept in the URL fragment so it is never sent to the server in a
request line.  No Tk imports happen on this path.
"""
from __future__ import annotations

import argparse
import os
import secrets
import sys
import threading
import webbrowser
from urllib.parse import quote


def _title() -> str:
    try:
        from uav_downloader.metadata import APP_DISPLAY_NAMES, PRODUCT_NAME
        return f"{APP_DISPLAY_NAMES['browse']} - {PRODUCT_NAME}"
    except Exception:
        return 'UAV Browser'


# pywebview file filters: "Description (*.ext;*.ext)" (see webview.util.parse_file_type).
_URL_FILE_TYPES = (
    'URL files (*.txt;*.csv;*.json)',
    'Text files (*.txt)',
    'All files (*.*)',
)
_VIDEO_FILE_TYPES = (
    'Video files (*.mp4;*.mkv;*.ts;*.mov;*.m4v;*.webm;*.avi)',
    'All files (*.*)',
)
_SAVE_FILE_TYPES = (
    'CSV (*.csv)',
    'All files (*.*)',
)
_MAX_SAVE_TEXT = 32 * 1024 * 1024
_MAX_PICKED_VIDEOS = 100


class DesktopApi:
    """Bridge object exposed to the page as ``window.pywebview.api``."""

    def __init__(self, service):
        self._service = service
        self._window = None

    @staticmethod
    def _first_path(result) -> str:
        if not result:
            return ''
        if isinstance(result, str):
            return result
        try:
            first = next(iter(result))
        except (TypeError, StopIteration):
            return ''
        return first if isinstance(first, str) else ''

    def _dialog(self, kind: str, **kwargs):
        window = self._window
        if window is None:
            return None
        try:
            import webview
            dialog_type = {
                'folder': webview.FOLDER_DIALOG,
                'open': webview.OPEN_DIALOG,
                'save': webview.SAVE_DIALOG,
            }[kind]
            return window.create_file_dialog(dialog_type, **kwargs)
        except Exception:
            return None

    def choose_folder(self) -> str:
        """Native folder picker (WebView2). Returns '' on cancel/error."""
        if self._window is None:
            return ''
        result = self._dialog('folder')
        return self._first_path(result)

    def open_folder(self, path: str = '') -> bool:
        """Open a download directory (defaults to the service's dest) in Explorer."""
        explicit = ''
        if path not in (None, ''):
            if not isinstance(path, str) or not path.strip():
                return False
            explicit = path.strip()
        raw = explicit or (getattr(self._service, 'dest', '') or '')
        if not isinstance(raw, str) or not raw.strip():
            return False
        try:
            target = os.path.abspath(os.path.expanduser(raw))
            if explicit:
                if not os.path.isdir(target):
                    return False
            else:
                os.makedirs(target, exist_ok=True)
            if hasattr(os, 'startfile'):
                os.startfile(target)  # noqa: S606 - user-chosen download folder
                return True
            from pathlib import Path
            return bool(webbrowser.open(Path(target).as_uri()))
        except Exception:
            return False

    def pick_file(self, kind: str = 'urls') -> str:
        """Pick a URL list file for import. Returns '' on cancel/error."""
        if kind != 'urls':
            return ''
        result = self._dialog(
            'open', allow_multiple=False, file_types=_URL_FILE_TYPES)
        return self._first_path(result)

    def pick_video_files(self) -> list:
        """Pick local videos for subtitle-only jobs. Returns [] on cancel/error."""
        result = self._dialog(
            'open', allow_multiple=True, file_types=_VIDEO_FILE_TYPES)
        if not result:
            return []
        if isinstance(result, str):
            return [result]
        paths = []
        try:
            for item in result:
                if isinstance(item, str) and item:
                    paths.append(item)
                    if len(paths) >= _MAX_PICKED_VIDEOS:
                        break
        except TypeError:
            return []
        return paths

    def save_text_file(self, default_name: str = 'uav-downloads.csv',
                       content: str = '') -> str:
        """Save exported text via a Save dialog. Returns the path or ''."""
        if not isinstance(content, str) or len(content) > _MAX_SAVE_TEXT:
            return ''
        raw_name = default_name if isinstance(default_name, str) else ''
        name = os.path.basename(raw_name.strip()) or 'uav-downloads.csv'
        if (len(name) > 120 or name in {'.', '..'} or
                any(ord(ch) < 32 or ord(ch) == 127 for ch in name)):
            name = 'uav-downloads.csv'
        result = self._dialog(
            'save', save_filename=name, file_types=_SAVE_FILE_TYPES)
        path = self._first_path(result)
        if not path:
            return ''
        try:
            csv_like = os.path.splitext(path)[1].lower() != '.json'
            with open(path, 'w',
                      encoding='utf-8-sig' if csv_like else 'utf-8',
                      newline='') as handle:
                handle.write(content)
            return path
        except Exception:
            return ''


def _serve_in_background(server) -> threading.Thread:
    thread = threading.Thread(
        target=server.serve_forever, kwargs={'poll_interval': 0.25},
        daemon=True, name='uav-desktop-http')
    thread.start()
    return thread


def _app_url(server, token: str, url: str = '') -> str:
    """Build the page URL; the secret and any deep-link live in the fragment."""
    base = f'http://127.0.0.1:{server.server_port}/#t={token}'
    if isinstance(url, str) and url.strip():
        return base + '&url=' + quote(url.strip(), safe='')
    return base


def _set_exit_callback(service, callback) -> None:
    try:
        service.set_exit_callback(callback)
    except Exception:
        pass


def _run_window(app_url: str, service) -> None:
    """Block until the pywebview window is closed."""
    import webview

    api = DesktopApi(service)
    window = webview.create_window(
        _title(), app_url, width=1280, height=820,
        min_size=(980, 680), js_api=api)
    api._window = window
    exited = threading.Event()

    def _close_for_update():
        try:
            window.destroy()
        except Exception:
            pass

        def _guard():
            # If the GUI loop does not stop, the batch helper cannot replace the
            # locked executable.  Force the process out after a short grace.
            if not exited.wait(8):
                try:
                    os._exit(0)
                except Exception:
                    pass

        threading.Thread(
            target=_guard, daemon=True, name='uav-update-exit-guard').start()

    # A completed self-update closes the window so the batch helper can
    # replace the running UAV_Browser.exe and start the new build.
    _set_exit_callback(service, _close_for_update)
    try:
        webview.start()
    finally:
        exited.set()


def _run_browser(app_url: str, *, opener=None, stop: threading.Event | None = None) -> None:
    """Open the system browser and block until interrupted or `stop` is set."""
    opener = opener or webbrowser.open
    opened = bool(opener(app_url, new=2))
    if not opened:
        raise RuntimeError('Could not open the default browser')
    (stop or threading.Event()).wait()


def run(url: str = '', dest: str = 'download', *, mode: str = 'auto',
        service=None, opener=None, stop: threading.Event | None = None) -> int:
    """Start the local server and block in the window/browser until closed."""
    from uav_downloader.web.desktop_server import make_server
    from uav_downloader.web.desktop_service import DesktopService

    service = service if service is not None else DesktopService(dest=dest)
    stop_event = stop if stop is not None else threading.Event()
    token = secrets.token_urlsafe(32)
    server = make_server(service, token)
    _serve_in_background(server)
    # A non-empty `url` deep-links the SPA (prefills the Downloads URL box).
    app_url = _app_url(server, token, url)
    try:
        try:
            service.remote_start_if_enabled()
        except Exception:
            pass
        if mode == 'browser':
            _set_exit_callback(service, stop_event.set)
            _run_browser(app_url, opener=opener, stop=stop_event)
        elif mode == 'window':
            try:
                _run_window(app_url, service)
            except Exception as exc:
                print(f'pywebview window failed: {exc}', file=sys.stderr, flush=True)
                return 1
        else:  # auto
            try:
                _run_window(app_url, service)
            except Exception as exc:
                print(f'pywebview unavailable ({exc}); falling back to the browser UI.',
                      file=sys.stderr, flush=True)
                _set_exit_callback(service, stop_event.set)
                _run_browser(app_url, opener=opener, stop=stop_event)
        return 0
    except KeyboardInterrupt:
        return 0
    finally:
        try:
            service.shutdown()
        except Exception:
            pass
        try:
            server.shutdown()
            server.server_close()
        except Exception:
            pass


def _parse_args(argv=None):
    parser = argparse.ArgumentParser(
        prog='uav-browser-web',
        description='UAV Browser - HTML desktop window (pywebview) for the multi-site downloader')
    parser.add_argument('--url', type=str, default='',
                        help='Supported JableTV, MissAV, SupJav, Hanime1 or Huangguo video URL')
    parser.add_argument('-o', '--output', type=str, default='download', metavar='DIR',
                        help='Output directory for downloads (default: ./download)')
    parser.add_argument('--mode', choices=('auto', 'window', 'browser'), default=None,
                        help='Open in a pywebview window, the default browser, or auto (default)')
    return parser.parse_args(argv)


def main(argv=None) -> int:
    args = _parse_args(argv)
    from uav_downloader.core.bootstrap import (
        install_runtime_guards,
        run_translation_diagnostic_if_requested,
    )
    install_runtime_guards()
    run_translation_diagnostic_if_requested()
    mode = args.mode or os.environ.get('UAV_DESKTOP_MODE', 'auto')
    if mode not in ('auto', 'window', 'browser'):
        mode = 'auto'
    return run(args.url, args.output, mode=mode)


if __name__ == '__main__':
    raise SystemExit(main())
