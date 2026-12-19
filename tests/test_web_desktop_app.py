"""Offline tests for the pywebview/browser desktop shell wiring."""
import subprocess
import sys
import threading
from pathlib import Path

import pytest

SRC = str(Path(__file__).resolve().parents[1] / 'src')
if SRC not in sys.path:
    sys.path.insert(0, SRC)

from uav_downloader.web import desktop as shell
from uav_downloader.web import desktop_server


class _FakeServer:
    def __init__(self):
        self.server_port = 54321
        self.serve_started = False
        self.shutdown_calls = 0
        self.closed = False

    def serve_forever(self, poll_interval=0.5):
        self.serve_started = True
        # Return immediately; the shell only needs the thread to exist.

    def shutdown(self):
        self.shutdown_calls += 1

    def server_close(self):
        self.closed = True


class _FakeService:
    dest = 'D:\\downloads'
    shutdown_calls = 0

    def shutdown(self):
        self.shutdown_calls += 1


def _patch_shell(monkeypatch, *, mode='browser', opened=None, stop=None):
    fake_server = _FakeServer()
    fake_service = _FakeService()
    seen = {'token': None, 'service': None}

    def fake_make_server(service, token):
        seen['token'] = token
        seen['service'] = service
        return fake_server

    class FakeDesktopService:
        def __init__(self, dest='download', *args, **kwargs):
            seen['dest'] = dest
            self.inner = fake_service

        def shutdown(self):
            fake_service.shutdown()

    opened_urls = []

    def fake_opener(url, new=2):
        opened_urls.append(url)
        if opened is not None:
            return opened
        return True

    monkeypatch.setattr(desktop_server, 'make_server', fake_make_server)
    monkeypatch.setattr(
        'uav_downloader.web.desktop_service.DesktopService', FakeDesktopService)
    event = stop if stop is not None else threading.Event()
    event.set()
    return fake_server, fake_service, seen, opened_urls, fake_opener, event


def test_run_browser_mode_serves_with_ephemeral_token_and_cleans_up(monkeypatch):
    fake_server, fake_service, seen, opened, opener, stop = _patch_shell(monkeypatch)

    code = shell.run(
        'https://jable.tv/videos/x/', 'D:\\out', mode='browser',
        opener=opener, stop=stop)

    assert code == 0
    token = seen['token']
    assert isinstance(token, str) and len(token) >= 32
    # A deep-linked video URL travels in the fragment, never the request line.
    assert opened == [
        f'http://127.0.0.1:54321/#t={token}'
        '&url=https%3A%2F%2Fjable.tv%2Fvideos%2Fx%2F']
    assert seen['service'] is not None
    assert seen['dest'] == 'D:\\out'
    assert fake_service.shutdown_calls == 1
    assert fake_server.shutdown_calls == 1 and fake_server.closed


def test_run_browser_mode_returns_error_when_browser_cannot_open(monkeypatch):
    fake_server, fake_service, seen, opened, opener, stop = _patch_shell(
        monkeypatch, opened=False)

    with pytest.raises(RuntimeError):
        shell.run(mode='browser', opener=opener, stop=stop)

    # Cleanup still happens when opening the browser fails.
    assert fake_service.shutdown_calls == 1
    assert fake_server.shutdown_calls == 1 and fake_server.closed


def test_run_window_mode_reports_failure_without_falling_back(monkeypatch):
    fake_server, fake_service, seen, opened, opener, stop = _patch_shell(monkeypatch)

    def broken_window(url, service):
        raise RuntimeError('no webview here')

    monkeypatch.setattr(shell, '_run_window', broken_window)
    code = shell.run(mode='window')

    assert code == 1
    assert opened == []
    assert fake_service.shutdown_calls == 1
    assert fake_server.shutdown_calls == 1


def test_run_auto_mode_falls_back_to_browser_when_window_fails(monkeypatch):
    fake_server, fake_service, seen, opened, opener, stop = _patch_shell(monkeypatch)

    def broken_window(url, service):
        raise RuntimeError('no webview here')

    monkeypatch.setattr(shell, '_run_window', broken_window)
    code = shell.run(
        mode='auto', stop=stop, opener=lambda url, new=2: opened.append(url) or True)

    assert code == 0
    assert opened == [f'http://127.0.0.1:54321/#t={seen["token"]}']
    assert fake_service.shutdown_calls == 1


def test_run_window_mode_uses_pywebview_window(monkeypatch):
    fake_server, fake_service, seen, opened, opener, stop = _patch_shell(monkeypatch)
    calls = []
    monkeypatch.setattr(shell, '_run_window', lambda url, service: calls.append((url, service)))
    code = shell.run(mode='window')

    assert code == 0
    assert len(calls) == 1
    url, service = calls[0]
    assert url == f'http://127.0.0.1:54321/#t={seen["token"]}'
    assert service is seen['service']
    assert opened == []
    assert fake_service.shutdown_calls == 1


def test_app_url_without_and_with_deep_link():
    server = _FakeServer()
    assert shell._app_url(server, 'TOK') == 'http://127.0.0.1:54321/#t=TOK'
    assert shell._app_url(server, 'TOK', '   ') == 'http://127.0.0.1:54321/#t=TOK'
    linked = shell._app_url(server, 'TOK', ' https://missav.ai/ja/abc-123 ')
    assert linked == (
        'http://127.0.0.1:54321/#t=TOK&url=https%3A%2F%2Fmissav.ai%2Fja%2Fabc-123')
    assert 'abc-123' not in linked.split('#', 1)[0]


def test_parse_args_defaults_and_mode(monkeypatch):
    args = shell._parse_args(['--url', 'https://x/', '-o', 'C:\\dl'])
    assert args.url == 'https://x/'
    assert args.output == 'C:\\dl'
    assert args.mode is None
    assert shell._parse_args(['--mode', 'browser']).mode == 'browser'
    with pytest.raises(SystemExit):
        shell._parse_args(['--mode', 'nope'])


def test_desktop_api_choose_folder_variants(monkeypatch):
    api = shell.DesktopApi(_FakeService())
    assert api.choose_folder() == ''
    api._window = type('W', (), {'create_file_dialog': lambda self, kind: ('C:\\vids',)})()
    assert api.choose_folder() == 'C:\\vids'
    api._window = type('W', (), {'create_file_dialog': lambda self, kind: 'C:\\single'})()
    assert api.choose_folder() == 'C:\\single'
    api._window = type('W', (), {'create_file_dialog': lambda self, kind: None})()
    assert api.choose_folder() == ''

    def boom(self, kind):
        raise RuntimeError('dialog failed')

    api._window = type('W', (), {'create_file_dialog': boom})()
    assert api.choose_folder() == ''


def test_desktop_api_open_folder(monkeypatch, tmp_path):
    target = tmp_path / 'videos'
    monkeypatch.setattr(_FakeService, 'dest', str(target))
    api = shell.DesktopApi(_FakeService())
    calls = []
    monkeypatch.setattr(shell.os, 'startfile', lambda path: calls.append(path), raising=False)
    assert api.open_folder() is True
    assert calls == [str(target.resolve())]
    assert target.is_dir()

    # An explicit path opens that existing folder (per-row button) and rejects
    # non-directories or garbage instead of falling back to the default.
    other = tmp_path / 'other'
    other.mkdir()
    calls.clear()
    assert api.open_folder(str(other)) is True
    assert calls == [str(other.resolve())]
    calls.clear()
    missing = tmp_path / 'missing'
    assert api.open_folder(str(missing)) is False
    assert calls == []
    assert api.open_folder(123) is False
    assert api.open_folder('   ') is False
    assert calls == []


class _RecordingWindow:
    def __init__(self, result=None, error=None):
        self.result = result
        self.error = error
        self.calls = []

    def create_file_dialog(self, dialog_type, **kwargs):
        self.calls.append((dialog_type, kwargs))
        if self.error is not None:
            raise self.error
        return self.result


def test_desktop_api_pick_file_and_video_files(monkeypatch):
    api = shell.DesktopApi(_FakeService())
    assert api.pick_file('urls') == ''
    assert api.pick_video_files() == []

    window = _RecordingWindow(result=('C:\\urls.txt',))
    api._window = window
    assert api.pick_file('urls') == 'C:\\urls.txt'
    dialog_type, kwargs = window.calls[-1]
    assert dialog_type == shell_webview().OPEN_DIALOG
    assert kwargs['allow_multiple'] is False
    assert kwargs['file_types'] == shell._URL_FILE_TYPES
    assert not api.pick_file('other')
    assert len(window.calls) == 1

    window = _RecordingWindow(result=('C:\\a.mp4', 'C:\\b.mkv'))
    api._window = window
    assert api.pick_video_files() == ['C:\\a.mp4', 'C:\\b.mkv']
    _, kwargs = window.calls[-1]
    assert kwargs['allow_multiple'] is True
    assert kwargs['file_types'] == shell._VIDEO_FILE_TYPES

    api._window = _RecordingWindow(result=None)
    assert api.pick_video_files() == [] and api.pick_file('urls') == ''
    api._window = _RecordingWindow(result='C:\\single.txt')
    assert api.pick_file('urls') == 'C:\\single.txt'
    assert api.pick_video_files() == ['C:\\single.txt']
    api._window = _RecordingWindow(result=tuple(f'C:\\v{i}.mp4' for i in range(120)))
    assert len(api.pick_video_files()) == 100
    api._window = _RecordingWindow(error=RuntimeError('dialog failed'))
    assert api.pick_file('urls') == '' and api.pick_video_files() == []


def shell_webview():
    import webview
    return webview


def test_desktop_api_save_text_file(monkeypatch, tmp_path):
    api = shell.DesktopApi(_FakeService())
    assert api.save_text_file('a.csv', 'x') == ''

    target = tmp_path / 'uav-downloads.csv'
    window = _RecordingWindow(result=(str(target),))
    api._window = window
    assert api.save_text_file('uav-downloads.csv', 'a,b\r\n1,2\r\n') == str(target)
    dialog_type, kwargs = window.calls[-1]
    assert dialog_type == shell_webview().SAVE_DIALOG
    assert kwargs['save_filename'] == 'uav-downloads.csv'
    assert kwargs['file_types'] == shell._SAVE_FILE_TYPES
    raw = target.read_bytes()
    assert raw.startswith(b'\xef\xbb\xbf')
    assert '1,2' in raw.decode('utf-8-sig')

    json_target = tmp_path / 'export.json'
    window.result = (str(json_target),)
    assert api.save_text_file('export.json', '{"items": []}') == str(json_target)
    assert not json_target.read_bytes().startswith(b'\xef\xbb\xbf')

    # The suggested default name is sanitized to a basename.
    assert api.save_text_file('..\\..\\evil.csv', 'x') == str(json_target)
    assert window.calls[-1][1]['save_filename'] == 'evil.csv'

    # Cancelled dialog and oversized payloads never touch disk.
    window.result = None
    assert api.save_text_file('a.csv', 'x') == ''
    window.result = (str(tmp_path / 'big.csv'),)
    assert api.save_text_file('a.csv', 'x' * (shell._MAX_SAVE_TEXT + 1)) == ''
    assert not (tmp_path / 'big.csv').exists()
    window.result = (str(tmp_path / 'bad.csv'),)
    window.error = OSError('disk full')
    api._window = window
    # An error during create_file_dialog yields '' (handled in _dialog).
    assert api.save_text_file('a.csv', 'x') == ''


def test_shell_module_does_not_import_tkinter_in_a_fresh_interpreter():
    if sys.executable is None:
        pytest.skip('no interpreter available')
    code = (
        'import sys; sys.path.insert(0, %r); '
        "import uav_downloader.web.desktop; "
        "assert 'tkinter' not in sys.modules, 'tkinter imported'; "
        "assert 'customtkinter' not in sys.modules, 'customtkinter imported'; "
        "print('clean')"
    ) % SRC
    result = subprocess.run(
        [sys.executable, '-c', code], capture_output=True, text=True, timeout=60)
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == 'clean'


# ── uav-browser entry point: HTML shell by default, Tk opt-in/fallback ─────
import argparse  # noqa: E402
import runpy  # noqa: E402
import types  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
ENTRYPOINT = ROOT / 'src' / 'uav_downloader' / 'entrypoints' / 'browse.py'


def _run_entrypoint(monkeypatch, namespace, *, web_behavior='ok', ui_env=None):
    import uav_downloader
    from uav_downloader import apps, cli, core
    from uav_downloader import web as web_pkg

    web_calls, tk_calls = [], []
    defaults = dict(random=False, url='', nogui=False,
                    output='download', max_workers_per_video=None)
    defaults.update(namespace)

    fake_args = types.ModuleType('uav_downloader.cli.args')
    fake_args.get_parser = lambda: types.SimpleNamespace(
        parse_args=lambda: argparse.Namespace(**defaults))
    fake_args.av_recommand = lambda: None

    fake_sites = types.ModuleType('uav_downloader.sites')
    fake_sites.consoles_main = lambda *a: 0

    fake_gui = types.ModuleType('uav_downloader.apps.browse')
    fake_gui.gui_modern_main = lambda url, dest: tk_calls.append((url, dest))

    fake_crashlog = types.ModuleType('uav_downloader.core.crashlog')
    fake_crashlog.install = lambda: None

    fake_web = types.ModuleType('uav_downloader.web.desktop')

    def fake_run(url='', dest='download', mode='auto'):
        web_calls.append((url, dest, mode))
        if web_behavior == 'error':
            raise RuntimeError('webview runtime missing')
        return 0

    fake_web.run = fake_run

    monkeypatch.setitem(sys.modules, 'uav_downloader.cli.args', fake_args)
    monkeypatch.setitem(sys.modules, 'uav_downloader.sites', fake_sites)
    monkeypatch.setitem(sys.modules, 'uav_downloader.apps.browse', fake_gui)
    monkeypatch.setitem(sys.modules, 'uav_downloader.core.crashlog', fake_crashlog)
    monkeypatch.setitem(sys.modules, 'uav_downloader.web.desktop', fake_web)
    monkeypatch.setattr(cli, 'args', fake_args, raising=False)
    monkeypatch.setattr(uav_downloader, 'sites', fake_sites)
    monkeypatch.setattr(apps, 'browse', fake_gui, raising=False)
    monkeypatch.setattr(core, 'crashlog', fake_crashlog, raising=False)
    monkeypatch.setattr(web_pkg, 'desktop', fake_web, raising=False)
    monkeypatch.delenv('UAV_BROWSER_UI', raising=False)
    if ui_env:
        monkeypatch.setenv('UAV_BROWSER_UI', ui_env)
    for name in (
            'UAV_WHISPER_DIAGNOSTIC_INPUT', 'UAV_WHISPER_DIAGNOSTIC_OUTPUT',
            'UAV_LOCAL_TRANSLATION_DIAGNOSTIC_OUTPUT',
            'UAV_LOCAL_TRANSLATION_SOAK_DIAGNOSTIC_OUTPUT',
            'UAV_LLM_TRANSLATION_DIAGNOSTIC_OUTPUT',
            'JABLE_WHISPER_DIAGNOSTIC_INPUT', 'JABLE_WHISPER_DIAGNOSTIC_OUTPUT',
            'JABLE_LOCAL_TRANSLATION_DIAGNOSTIC_OUTPUT',
            'JABLE_LOCAL_TRANSLATION_SOAK_DIAGNOSTIC_OUTPUT',
            'JABLE_LLM_TRANSLATION_DIAGNOSTIC_OUTPUT'):
        monkeypatch.delenv(name, raising=False)

    with pytest.raises(SystemExit) as caught:
        runpy.run_path(str(ENTRYPOINT), run_name='__main__')
    return caught.value.code, web_calls, tk_calls


def test_browser_entrypoint_defaults_to_web_shell(monkeypatch, tmp_path):
    out = str(tmp_path / 'dl')
    code, web_calls, tk_calls = _run_entrypoint(
        monkeypatch,
        {'url': 'https://jable.tv/videos/example/', 'output': out})
    assert code == 0
    assert web_calls == [('https://jable.tv/videos/example/', out, 'auto')]
    assert tk_calls == []


def test_browser_entrypoint_ui_tk_runs_legacy_gui(monkeypatch, tmp_path):
    out = str(tmp_path / 'dl')
    code, web_calls, tk_calls = _run_entrypoint(
        monkeypatch,
        {'url': 'https://jable.tv/videos/example/', 'output': out, 'ui': 'tk'})
    assert code == 0
    assert web_calls == []
    assert tk_calls == [('https://jable.tv/videos/example/', out)]


def test_browser_entrypoint_env_ui_tk_and_mode_forwarding(monkeypatch, tmp_path):
    out = str(tmp_path / 'dl')
    code, web_calls, tk_calls = _run_entrypoint(
        monkeypatch,
        {'url': '', 'output': out, 'mode': 'browser'})
    assert code == 0
    assert web_calls == [('', out, 'browser')]
    assert tk_calls == []

    code, web_calls, tk_calls = _run_entrypoint(
        monkeypatch, {'url': 'https://jable.tv/videos/x/', 'output': out},
        ui_env='tk')
    assert code == 0
    assert web_calls == []
    assert tk_calls == [('https://jable.tv/videos/x/', out)]


def test_browser_entrypoint_falls_back_to_tk_when_web_shell_fails(monkeypatch, tmp_path):
    out = str(tmp_path / 'dl')
    code, web_calls, tk_calls = _run_entrypoint(
        monkeypatch,
        {'url': 'https://jable.tv/videos/example/', 'output': out},
        web_behavior='error')
    assert code == 0
    assert len(web_calls) == 1
    assert tk_calls == [('https://jable.tv/videos/example/', out)]
