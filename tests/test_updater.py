# coding: utf-8
"""Auto-updater tests: version compare (drives whether users are offered updates) and
download_asset validation (size floor + MZ-header check + atomic replace)."""
from uav_downloader.core import updater
from uav_downloader import metadata
import hashlib
import io
import os
import pytest


def test_real_encoded_update_checks_compressed_not_decoded_length(monkeypatch, tmp_path):
    import gzip
    import threading
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

    body = b'PK\x03\x04' + b'abcd' * 250_000
    wire = gzip.compress(body)
    requested_encodings = []

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            requested_encodings.append(self.headers.get('Accept-Encoding'))
            self.send_response(200)
            self.send_header('Content-Encoding', 'gzip')
            self.send_header('Content-Length', str(len(wire)))
            self.end_headers()
            self.wfile.write(wire)

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    session = updater.requests.Session()
    session.trust_env = False
    monkeypatch.setattr(updater, '_session', lambda: session)
    monkeypatch.setattr(updater.config, 'proxy_request_kwargs', lambda: {})
    try:
        dest = tmp_path / 'fixture.zip'
        assert updater.download_asset(f'http://127.0.0.1:{server.server_port}/asset', str(dest))
        assert dest.read_bytes() == body
        assert requested_encodings == ['identity']
    finally:
        server.shutdown()
        server.server_close()
        thread.join(2)


def test_parse_version():
    assert updater.parse_version('2.5.18') == (2, 5, 18)
    assert updater.parse_version('v2.5.18') == (2, 5, 18)
    assert updater.parse_version('2.10.0') == (2, 10, 0)
    assert updater.parse_version('2.5') == (2, 5, 0)
    assert updater.parse_version('2') == (2, 0, 0)
    assert updater.parse_version('') == (0, 0, 0)
    assert updater.parse_version(None) == (0, 0, 0)
    assert updater.parse_version('v2.5.18-beta1') == (2, 5, 18)


def test_is_newer_is_numeric_not_lexical():
    assert updater.is_newer('2.10.0', '2.9.0') is True      # 10 > 9 numerically, not "1" < "9"
    assert updater.is_newer('2.5.18', '2.5.17') is True
    assert updater.is_newer('2.5.17', '2.5.18') is False
    assert updater.is_newer('2.5.18', '2.5.18') is False
    assert updater.is_newer('v2.6.0', '2.5.99') is True


def test_updater_uses_onedir_zip_asset():
    zip_info = {
        'assets': {
            'UAV_Browser.zip': 'https://example.invalid/uav.zip',
        },
    }
    legacy_exe = {
        'assets': {
            'UAV_Browser.exe': 'https://example.invalid/uav.exe',
            'ALOS_Browse.exe': 'https://example.invalid/alos.exe',
        },
    }

    assert updater.find_asset_url(zip_info, 'browse').endswith('/uav.zip')
    # Old single-file exe assets are not installable by the onedir updater.
    assert updater.find_asset_url(legacy_exe, 'browse') == ''
    assert updater.update_archive_name() == 'UAV_Browser.zip'


class _FakeResp:
    def __init__(self, status=200, chunks=(b'',), headers=None):
        self.status_code = status
        self._chunks = chunks
        self.headers = headers or {}

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def iter_content(self, chunk_size=0):
        for c in self._chunks:
            yield c


class _FakeSession:
    def __init__(self, resp):
        self._resp = resp

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def get(self, *a, **k):
        return self._resp


def _patch_session(monkeypatch, resp):
    monkeypatch.setattr(updater, '_session', lambda: _FakeSession(resp))


def test_check_latest_skips_unreachable_candidate(monkeypatch):
    from types import SimpleNamespace
    calls = []

    class Session(_FakeSession):
        def get(self, url, **kwargs):
            calls.append(url)
            if len(calls) == 1:
                raise updater.requests.ConnectionError('offline fixture')
            return SimpleNamespace(status_code=200, json=lambda: {'tag_name': 'v1.2.3'})

    monkeypatch.setattr(updater, '_session', lambda: Session(None))
    monkeypatch.setattr(updater, 'API_CANDIDATES',
                        ('https://example.invalid/a', 'https://example.invalid/b'))
    assert updater.check_latest()['version'] == '1.2.3'
    assert calls == list(updater.API_CANDIDATES)


def test_download_asset_rejects_too_small(monkeypatch, tmp_path):
    _patch_session(monkeypatch, _FakeResp(chunks=[b'PK\x03\x04' + b'\x00' * 100]))
    dest = str(tmp_path / 'out.zip')
    assert updater.download_asset('http://x/app.exe', dest) is False
    assert not (tmp_path / 'out.exe').exists()


def test_download_asset_rejects_non_zip(monkeypatch, tmp_path):
    _patch_session(monkeypatch, _FakeResp(chunks=[b'XX' + b'\x00' * 1_000_001]))
    dest = str(tmp_path / 'out.zip')
    assert updater.download_asset('http://x/app.exe', dest) is False
    assert not (tmp_path / 'out.zip').exists()
    assert not (tmp_path / 'out.zip.part').exists()


@pytest.mark.parametrize('encoding,declared,wire,valid', [
    ('identity', 1_100_000, None, False),
    ('identity', 0, None, False),
    ('identity', 1_000_004, None, True),
    ('gzip', 4_000, 4_000, True),
    ('gzip', 4_000, 3_000, False),
])
def test_update_checks_wire_length_and_preserves_previous_file(
        monkeypatch, tmp_path, encoding, declared, wire, valid):
    payload = b'PK\x03\x04' + b'x' * 1_000_000
    response = _FakeResp(chunks=[payload], headers={
        'content-length': str(declared), 'content-encoding': encoding,
    })
    if wire is not None:
        response.raw = io.BytesIO()
        response.raw.seek(wire)
    _patch_session(monkeypatch, response)
    dest = tmp_path / 'update.zip'
    dest.write_bytes(b'previous')
    progress = []
    assert updater.download_asset('https://example.invalid/update.zip', str(dest),
                                  lambda *args: progress.append(args)) is valid
    assert dest.read_bytes() == (payload if valid else b'previous')
    assert not (tmp_path / 'update.zip.part').exists()
    if valid and encoding != 'identity':
        assert progress[-1] == (len(payload), 0)


def test_download_asset_accepts_valid(monkeypatch, tmp_path):
    _patch_session(monkeypatch, _FakeResp(chunks=[b'PK\x03\x04' + b'\x00' * 1_000_000]))
    dest = str(tmp_path / 'out.zip')
    assert updater.download_asset('http://x/app.zip', dest) is True
    assert (tmp_path / 'out.zip').exists()


def test_download_asset_rejects_http_error(monkeypatch, tmp_path):
    _patch_session(monkeypatch, _FakeResp(status=404, chunks=[b'']))
    dest = str(tmp_path / 'out.zip')
    assert updater.download_asset('http://x/app.zip', dest) is False


@pytest.mark.parametrize('tag,expected', [
    ('auto-22', 22),
    ('auto_22', 22),
    ('auto.22', 22),
    ('AUTO22', 22),
    ('auto-0', 0),
    ('v4.0.0', None),
    ('', None),
    (None, None),
    ('junk', None),
])
def test_release_build_parses_auto_tags(tag, expected):
    assert updater.release_build({'tag': tag}) == expected


def test_release_build_tolerates_missing_release_info():
    assert updater.release_build(None) is None
    assert updater.release_build({}) is None


def test_release_is_newer_uses_build_numbers_for_auto_releases():
    assert updater.release_is_newer({'tag': 'auto-23'}, running_build=22) is True
    assert updater.release_is_newer({'tag': 'auto-22'}, running_build=22) is False
    assert updater.release_is_newer({'tag': 'auto-21'}, running_build=22) is False
    assert updater.release_is_newer({'tag': 'auto-1'}, running_build=0) is True
    assert updater.release_is_newer({'tag': 'auto-0'}, running_build=0) is False


def test_release_is_newer_falls_back_to_version_comparison():
    assert updater.release_is_newer(
        {'tag': 'v4.1.0', 'version': '4.1.0'}, running_build=0) is True
    assert updater.release_is_newer(
        {'tag': 'v4.0.0', 'version': '4.0.0'}, running_build=0) is False


def test_release_is_newer_defaults_running_build_to_build_info(monkeypatch):
    from uav_downloader import build_info
    monkeypatch.setattr(build_info, 'BUILD_NUMBER', 22)
    assert updater.release_is_newer({'tag': 'auto-23'}) is True
    assert updater.release_is_newer({'tag': 'auto-22'}) is False


def test_current_build_reads_build_info(monkeypatch):
    from uav_downloader import build_info
    monkeypatch.setattr(build_info, 'BUILD_NUMBER', 23)
    assert updater.current_build() == 23
    monkeypatch.setattr(build_info, 'BUILD_NUMBER', True)
    assert updater.current_build() == 0
    monkeypatch.setattr(build_info, 'BUILD_NUMBER', -5)
    assert updater.current_build() == 0
    monkeypatch.setattr(build_info, 'BUILD_NUMBER', '23')
    assert updater.current_build() == 0


def test_default_build_info_is_shape_compatible():
    from uav_downloader import build_info
    assert isinstance(build_info.BUILD_NUMBER, int)
    assert not isinstance(build_info.BUILD_NUMBER, bool)
    assert isinstance(build_info.COMMIT, str)


def test_updater_uses_fork_release_feed_first():
    assert metadata.RELEASE_REPOSITORY == 'fdvecbtwdh/UAV-Downloader'
    assert updater.REPO == 'fdvecbtwdh/UAV-Downloader'
    assert updater.API_CANDIDATES[0] == (
        'https://api.github.com/repos/fdvecbtwdh/UAV-Downloader/releases/latest')
    assert updater.API_CANDIDATES[1] == (
        f'https://api.github.com/repos/{metadata.GITHUB_REPOSITORY}/releases/latest')
    assert updater.API_CANDIDATES[2:] == tuple(
        f'https://api.github.com/repos/{repo}/releases/latest'
        for repo in metadata.LEGACY_GITHUB_REPOSITORIES)


def test_check_latest_exposes_auto_build_metadata(monkeypatch):
    from types import SimpleNamespace
    payload = {
        'tag_name': 'auto-22',
        'name': '  UAV Downloader auto build #22  ',
        'published_at': '2026-12-21T10:00:00Z',
        'html_url': 'https://example.invalid/release',
        'body': 'release notes',
        'assets': [
            {
                'name': 'UAV_Browser.zip',
                'browser_download_url': 'https://example.invalid/uav.zip',
            },
            {
                'name': 'UAV_SHA256SUMS.txt',
                'browser_download_url': 'https://example.invalid/UAV_SHA256SUMS.txt',
            },
        ],
    }

    class Session(_FakeSession):
        def get(self, url, **kwargs):
            return SimpleNamespace(status_code=200, json=lambda: payload)

    monkeypatch.setattr(updater, '_session', lambda: Session(None))
    info = updater.check_latest()
    assert info['tag'] == 'auto-22'
    assert info['version'] == 'auto-22'
    assert info['name'] == 'UAV Downloader auto build #22'
    assert info['published_at'] == '2026-12-21T10:00:00Z'
    assert info['build'] == 22
    assert info['assets']['UAV_SHA256SUMS.txt'].endswith('/UAV_SHA256SUMS.txt')
    assert info['assets']['UAV_Browser.zip'] == 'https://example.invalid/uav.zip'


def test_checksum_asset_url_finds_checksum_file():
    info = {
        'assets': {
            'UAV_SHA256SUMS.txt': 'https://example.invalid/UAV_SHA256SUMS.txt',
        },
    }
    assert updater.checksum_asset_url(info) == (
        'https://example.invalid/UAV_SHA256SUMS.txt')
    assert updater.checksum_asset_url({'assets': {}}) == ''
    assert updater.checksum_asset_url(None) == ''


class _ShaResp:
    def __init__(self, status=200, content=b'', text=None):
        self.status_code = status
        if content is not None:
            self.content = content
        if text is not None:
            self.text = text

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def _patch_sha_session(monkeypatch, resp):
    monkeypatch.setattr(updater, '_session', lambda: _FakeSession(resp))
    monkeypatch.setattr(updater.config, 'proxy_request_kwargs', lambda: {})


def test_fetch_expected_sha256_reads_matching_asset(monkeypatch):
    digest = 'a' * 64
    other = 'B' * 64
    sums = (
        f'{digest} *UAV_Browser.zip\n'
        f'{other}  other.exe\n'
        f'{"c" * 64}  UPPER.exe\n'
    ).encode('utf-8')
    resp = _ShaResp(200, content=sums)
    _patch_sha_session(monkeypatch, resp)
    info = {
        'assets': {
            'UAV_SHA256SUMS.txt': 'https://example.invalid/UAV_SHA256SUMS.txt',
        },
    }
    assert updater.fetch_expected_sha256(info, 'UAV_Browser.zip') == digest
    assert updater.fetch_expected_sha256(info, 'other.exe') == other.lower()
    assert updater.fetch_expected_sha256(info, 'UPPER.exe') == 'c' * 64


def test_fetch_expected_sha256_accepts_text_only_response(monkeypatch):
    digest = 'd' * 64
    resp = _ShaResp(200, content=None, text=f'{digest}  UAV_Browser.zip\n')
    _patch_sha_session(monkeypatch, resp)
    info = {
        'assets': {
            'UAV_SHA256SUMS.txt': 'https://example.invalid/UAV_SHA256SUMS.txt',
        },
    }
    assert updater.fetch_expected_sha256(info, 'UAV_Browser.zip') == digest


def test_fetch_expected_sha256_rejects_wrong_or_missing_entries(monkeypatch):
    sums = f'{"e" * 64}  UAV_Browser.zip\nbad-hash  other.exe\n'.encode()
    info = {
        'assets': {
            'UAV_SHA256SUMS.txt': 'https://example.invalid/UAV_SHA256SUMS.txt',
        },
    }
    _patch_sha_session(monkeypatch, _ShaResp(200, content=sums))
    assert updater.fetch_expected_sha256(info, 'missing.exe') == ''
    assert updater.fetch_expected_sha256(info, 'other.exe') == ''
    assert updater.fetch_expected_sha256({'assets': {}}, 'UAV_Browser.zip') == ''
    assert updater.fetch_expected_sha256(info, '../UAV_Browser.zip') == ''
    assert updater.fetch_expected_sha256(info, 'a\\b.exe') == ''
    assert updater.fetch_expected_sha256(info, 'bad\nname') == ''


def test_fetch_expected_sha256_rejects_bad_status_and_oversize(monkeypatch):
    info = {
        'assets': {
            'UAV_SHA256SUMS.txt': 'https://example.invalid/UAV_SHA256SUMS.txt',
        },
    }
    _patch_sha_session(monkeypatch, _ShaResp(404, content=b''))
    assert updater.fetch_expected_sha256(info, 'UAV_Browser.zip') == ''
    oversize = (b'0' * 64 + b'  UAV_Browser.zip\n') * 10000
    _patch_sha_session(monkeypatch, _ShaResp(200, content=oversize))
    assert updater.fetch_expected_sha256(info, 'UAV_Browser.zip') == ''


def test_download_asset_verifies_expected_sha256(monkeypatch, tmp_path):
    payload = b'PK\x03\x04' + b'\x01' * 1_000_000
    good = hashlib.sha256(payload).hexdigest()
    _patch_session(monkeypatch, _FakeResp(chunks=[payload]))
    dest = tmp_path / 'update.zip'
    dest.write_bytes(b'previous')
    assert updater.download_asset(
        'https://example.invalid/update.zip', str(dest),
        expected_sha256=good.upper()) is True
    assert dest.read_bytes() == payload
    assert not (tmp_path / 'update.zip.part').exists()


def test_download_asset_rejects_expected_sha256_mismatch(monkeypatch, tmp_path):
    payload = b'PK\x03\x04' + b'\x02' * 1_000_000
    _patch_session(monkeypatch, _FakeResp(chunks=[payload]))
    dest = tmp_path / 'update.zip'
    dest.write_bytes(b'previous')
    assert updater.download_asset(
        'https://example.invalid/update.zip', str(dest),
        expected_sha256='0' * 64) is False
    assert dest.read_bytes() == b'previous'
    assert not (tmp_path / 'update.zip.part').exists()
    assert updater.download_asset(
        'https://example.invalid/update.zip', str(dest),
        expected_sha256='not-a-valid-hash') is False
    assert dest.read_bytes() == b'previous'
    assert not (tmp_path / 'update.zip.part').exists()


def _install_frozen_paths(monkeypatch, tmp_path):
    app_dir = tmp_path / 'UAV Downloader'
    app_dir.mkdir(exist_ok=True)
    exe = app_dir / 'UAV_Browser.exe'
    exe.write_bytes(b'MZ')
    tmp_dir = tmp_path / 'tmp'
    tmp_dir.mkdir(exist_ok=True)
    monkeypatch.setattr(updater, 'is_frozen', lambda: True)
    monkeypatch.setattr(updater.sys, 'executable', str(exe))
    monkeypatch.setattr(updater.tempfile, 'gettempdir', lambda: str(tmp_dir))
    return app_dir, exe, tmp_dir


def _make_payload(root, name='payload'):
    payload = root / name
    (payload / '_internal').mkdir(parents=True, exist_ok=True)
    (payload / 'UAV_Browser.exe').write_bytes(b'MZ' + b'x' * 32)
    (payload / '_internal' / 'python312.dll').write_bytes(b'dll')
    return payload


def _make_update_zip(zip_path, wrapper='UAV_Browser'):
    import zipfile
    with zipfile.ZipFile(zip_path, 'w') as zf:
        prefix = f'{wrapper}/' if wrapper else ''
        zf.writestr(prefix + 'UAV_Browser.exe', b'MZ' + b'x' * 64)
        zf.writestr(prefix + '_internal/python312.dll', b'dll')
        zf.writestr(prefix + '_internal/base_library.zip', b'PK\x03\x04')
    return zip_path


def test_staged_update_path_uses_sibling_staging_dir_when_frozen(monkeypatch, tmp_path):
    app_dir, _exe, tmp_dir = _install_frozen_paths(monkeypatch, tmp_path)
    path = updater.staged_update_path()
    expected_root = tmp_path / '.uav-update-UAV Downloader'
    assert path == str(expected_root / 'UAV_Browser.zip')
    assert expected_root.is_dir()
    assert updater.staged_payload_dir() == str(expected_root / 'payload')
    assert updater.validate_payload_dir(str(expected_root / 'payload')) is False


def test_staged_update_path_falls_back_to_tempdir(monkeypatch, tmp_path):
    blocker = tmp_path / 'blocker'
    blocker.write_text('not a directory', encoding='utf-8')
    tmp_dir = tmp_path / 'tmp'
    tmp_dir.mkdir()
    monkeypatch.setattr(updater, 'is_frozen', lambda: True)
    monkeypatch.setattr(
        updater.sys, 'executable', str(blocker / 'app' / 'UAV_Browser.exe'))
    monkeypatch.setattr(updater.tempfile, 'gettempdir', lambda: str(tmp_dir))
    assert updater.staged_update_path() == str(
        tmp_dir / 'uav-update-staging' / 'UAV_Browser.zip')


def test_staged_update_path_unfrozen_uses_tempdir(monkeypatch, tmp_path):
    tmp_dir = tmp_path / 'tmp'
    tmp_dir.mkdir()
    monkeypatch.setattr(updater, 'is_frozen', lambda: False)
    monkeypatch.setattr(updater.tempfile, 'gettempdir', lambda: str(tmp_dir))
    assert updater.staged_update_path() == str(
        tmp_dir / 'uav-update-staging' / 'UAV_Browser.zip')


def test_download_asset_validates_zip_magic_and_floor(monkeypatch, tmp_path):
    payload = b'PK\x03\x04' + b'\x00' * 1_000_001
    _patch_session(monkeypatch, _FakeResp(chunks=[payload]))
    dest = tmp_path / 'UAV_Browser.zip'
    assert updater.download_asset(
        'https://example.invalid/UAV_Browser.zip', str(dest)) is True
    assert dest.read_bytes() == payload

    _patch_session(monkeypatch, _FakeResp(chunks=[b'MZ' + b'\x00' * 1_000_001]))
    wrong_magic = tmp_path / 'wrong.zip'
    assert updater.download_asset(
        'https://example.invalid/UAV_Browser.zip', str(wrong_magic)) is False
    assert not wrong_magic.exists()

    _patch_session(monkeypatch, _FakeResp(chunks=[b'PK\x03\x04' + b'\x00' * 1000]))
    tiny = tmp_path / 'tiny.zip'
    assert updater.download_asset(
        'https://example.invalid/UAV_Browser.zip', str(tiny)) is False
    assert not tiny.exists()


def test_extract_update_archive_stages_payload_and_pending_marker(monkeypatch, tmp_path):
    _install_frozen_paths(monkeypatch, tmp_path)
    zip_path = _make_update_zip(tmp_path / 'UAV_Browser.zip', 'UAV_Browser')
    payload = updater.extract_update_archive(
        str(zip_path), {'tag': 'auto-24', 'version': 'auto-24', 'build': 24})
    assert payload == updater.staged_payload_dir()
    assert updater.validate_payload_dir(payload)
    assert (tmp_path / 'UAV Downloader' / 'UAV_Browser.exe').is_file()
    pending = updater.pending_update()
    assert pending is not None
    assert pending['build'] == 24
    assert pending['payload_dir'] == payload

    updater.clear_pending_update()
    assert updater.pending_update() is None


def test_extract_update_archive_accepts_root_level_entries(monkeypatch, tmp_path):
    _install_frozen_paths(monkeypatch, tmp_path)
    zip_path = _make_update_zip(tmp_path / 'UAV_Browser.zip', wrapper='')
    payload = updater.extract_update_archive(str(zip_path))
    assert updater.validate_payload_dir(payload)


def test_extract_update_archive_rejects_traversal_and_non_payload(monkeypatch, tmp_path):
    import zipfile
    _install_frozen_paths(monkeypatch, tmp_path)
    evil = tmp_path / 'evil.zip'
    with zipfile.ZipFile(evil, 'w') as zf:
        zf.writestr('../evil.txt', b'x')
    assert updater.extract_update_archive(str(evil)) == ''
    assert updater.pending_update() is None

    junk = tmp_path / 'junk.zip'
    with zipfile.ZipFile(junk, 'w') as zf:
        zf.writestr('readme.txt', b'not an app')
    assert updater.extract_update_archive(str(junk)) == ''
    assert updater.pending_update() is None


def test_apply_update_and_restart_launches_external_swap_script(monkeypatch, tmp_path):
    _app_dir, exe, _tmp_dir = _install_frozen_paths(monkeypatch, tmp_path)
    payload = _make_payload(tmp_path)
    monkeypatch.setenv('_PYI_APPLICATION_HOME_DIR', str(tmp_path / '_MEI287002'))
    monkeypatch.setenv('_PYI_PARENT_PROCESS_LEVEL', '1')
    monkeypatch.setenv('PYINSTALLER_RESET_ENVIRONMENT', '0')
    monkeypatch.setenv('UAV_TEST_KEEP_ENV', 'keep-me')
    monkeypatch.setattr(
        updater.sys, 'argv', ['UAV_Browser.exe', '--url', 'https://example.test/x'])
    captured = {}

    class FakePopen:
        def __init__(self, args, **kwargs):
            captured['args'] = args
            captured['kwargs'] = kwargs

    monkeypatch.setattr(updater.subprocess, 'Popen', FakePopen)
    assert updater.apply_update_and_restart(str(payload)) is True
    args = captured['args']
    assert args[0] == 'powershell.exe'
    assert '-File' in args
    script_path = args[args.index('-File') + 1]
    assert script_path.endswith('.ps1') and os.path.exists(script_path)
    env = captured['kwargs']['env']
    assert env['PYINSTALLER_RESET_ENVIRONMENT'] == '1'
    assert env['UAV_TEST_KEEP_ENV'] == 'keep-me'
    assert not [key for key in env if key.upper().startswith('_PYI_')]
    # The running process environment must not be mutated for unrelated work.
    assert '_PYI_APPLICATION_HOME_DIR' in os.environ
    text = open(script_path, encoding='utf-8-sig').read()
    assert str(exe.parent) in text
    assert str(payload) in text
    assert '[System.IO.Directory]::Move(' in text
    assert 'Start-Process' in text
    assert '.uav-watcher' in text
    assert "'--url'" in text and 'https://example.test/x' in text
    assert updater.apply_update_and_restart(str(tmp_path / 'missing')) is False
