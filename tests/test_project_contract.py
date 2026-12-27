from pathlib import Path

from uav_downloader.apps import browse as gui_modern
from uav_downloader.apps import watch as jable_smalltool
from uav_downloader.i18n import locales


def test_current_version_and_locale_strings_are_complete():
    assert gui_modern.APP_VERSION == jable_smalltool.APP_VERSION == '4.0.0'
    # Keys still consumed by the Watcher worker / desktop backend. Legacy Tk
    # widget-only labels were retired with the Tk frontend.
    required = {
        'st_activity', 'st_scanning', 'st_downloading',
        'st_folder_error', 'st_pref_chinese',
        'st_schedule', 'st_schedule_summary_interval',
        'st_schedule_summary_daily', 'st_scan_queued',
        'st_waiting_schedule', 'st_stopping',
    }
    for language, strings in locales.STRINGS.items():
        assert strings['version_label'] == 'v4.0.0', language
        assert required <= strings.keys(), language


def test_windows_version_resources_match_app_version():
    root = Path(__file__).resolve().parents[1]
    workflow = (root / '.github' / 'workflows' / 'windows-build.yml').read_text(
        encoding='utf-8')
    assert '$expected = "4.0.0.0"' in workflow
    packaging = root / 'packaging' / 'windows'
    generator = (packaging / 'gen_version.py').read_text(
        encoding='utf-8')
    assert 'VERSION = (4, 0, 0, 0)' in generator
    resource = (packaging / 'UAV_Browser.version').read_text(encoding='utf-8')
    assert 'filevers=(4, 0, 0, 0)' in resource
    assert "StringStruct('FileVersion', '4.0.0.0')" in resource
    assert "StringStruct('ProductName', 'UAV Downloader')" in resource
    spec = (packaging / 'UAV_Browser.spec').read_text(encoding='utf-8')
    assert "'numpy._core._exceptions'" in spec


def test_windows_distribution_is_hardened_and_verifiable():
    root = Path(__file__).resolve().parents[1]
    browse_spec = (
        root / 'packaging' / 'windows' / 'UAV_Browser.spec'
    ).read_text(encoding='utf-8')
    workflow = (
        root / '.github' / 'workflows' / 'windows-build.yml'
    ).read_text(encoding='utf-8')

    assert 'upx=False' in browse_spec
    assert 'upx=True' not in browse_spec

    # The single HTML desktop app is the only frontend; the release workflow
    # builds and publishes only the onedir zip (UAV_Browser.zip).
    assert "'uav_downloader.core.updater'" in browse_spec
    assert 'UAV_Browser.spec' in workflow
    assert 'UAV_Watcher.spec' not in workflow
    assert 'UAV_Watcher.exe' not in workflow
    assert 'UAV_Watcher_portable.zip' not in workflow

    # The official PyInstaller guidance recommends rebuilding its bootloader
    # from source to reduce false positives tied to widely shared bootloaders.
    assert 'PYINSTALLER_COMPILE_BOOTLOADER' in workflow
    assert '--no-binary=PyInstaller' in workflow
    assert 'pip uninstall --yes PyInstaller' in workflow
    assert 'pip cache remove PyInstaller' in workflow
    # Keep the previously qualified PyInstaller release for this hotfix;
    # only the bootloader provenance changes.
    assert 'pyinstaller==6.13.0' in workflow.lower()

    # Checksums and provenance help users verify origin.  They do not replace
    # Authenticode and must remain separate from malware-detection claims.
    assert 'UAV_SHA256SUMS.txt' in workflow
    assert 'actions/attest@v4' in workflow
    assert 'attestations: write' in workflow
    assert 'Compatibility alias is not byte-identical' not in workflow
    # The workflow builds on every push to master (see
    # tests/test_auto_release_workflow.py); it must not carry an exclusive
    # path filter that would skip documentation-only commits.
    assert 'paths:' not in workflow


def test_all_readme_languages_are_complete_and_cross_linked():
    root = Path(__file__).resolve().parents[1]
    # All READMEs are translations of this fork's own readme (README.md,
    # Simplified Chinese); Traditional Chinese lives in README.zh-TW.md.
    assert not (root / 'README.zh-CN.md').exists()
    readmes = {
        'zh-Hans': root / 'README.md',
        'zh-Hant': root / 'README.zh-TW.md',
        'en': root / 'README.en.md',
        'ja': root / 'README.ja.md',
    }
    cross_links = {
        'zh-Hans': ('./README.zh-TW.md', './README.en.md', './README.ja.md'),
        'zh-Hant': ('./README.md', './README.en.md', './README.ja.md'),
        'en': ('./README.md', './README.zh-TW.md', './README.ja.md'),
        'ja': ('./README.md', './README.zh-TW.md', './README.en.md'),
    }

    for language, path in readmes.items():
        assert path.is_file(), language
        text = path.read_text(encoding='utf-8')
        assert '\ufffd' not in text, language
        assert len(text.splitlines()) >= 60, language
        for target in cross_links[language]:
            assert target in text, (language, target)
        assert all(token in text for token in (
            'UAV Downloader', 'UAV_Browser.exe', 'UAV_Browser_Setup.exe', 'Watcher',
            'pywebview', 'uav-browser',
            'fast_engine', 'fast_connections', 'UAV-Browser.cmd',
            '.ja.srt', '.en.srt', '.zh-TW.srt', 'Apache-2.0',
            'Alos21750/UAV-Downloader', 'fdvecbtwdh/UAV-Downloader',
            'Clash', 'star-history.svg',
            'JableTV', 'MissAV', 'SupJav', 'Hanime1',
        )), language

    assert '全部重试' in readmes['zh-Hans'].read_text(encoding='utf-8')
    assert '全部重試' in readmes['zh-Hant'].read_text(encoding='utf-8')
    assert 'Retry all' in readmes['en'].read_text(encoding='utf-8')
    assert 'すべて再試行' in readmes['ja'].read_text(encoding='utf-8')
    # The star history chart belongs to this fork now, not upstream.
    chart = (root / 'docs' / 'assets' / 'star-history.svg').read_text(
        encoding='utf-8')
    assert 'GitHub star history for fdvecbtwdh/UAV-Downloader' in chart


def test_fork_readme_links_upstream_and_documents_features():
    root = Path(__file__).resolve().parents[1]
    text = (root / 'README.md').read_text(encoding='utf-8')
    assert '\ufffd' not in text
    assert len(text.splitlines()) >= 30
    assert 'https://github.com/Alos21750/UAV-Downloader' in text
    for token in (
        'UAV Downloader', 'pywebview', 'uav-browser',
        'fast_engine', 'fast_connections', 'UAV-Browser.cmd',
        'JableTV', 'MissAV', 'SupJav', 'Hanime1', 'Apache-2.0',
    ):
        assert token in text, token


def test_tk_frontend_and_legacy_fallbacks_are_retired():
    root = Path(__file__).resolve().parents[1]
    package = root / 'src' / 'uav_downloader'
    assert not (package / 'legacy').exists()
    assert not (package / 'entrypoints' / 'watch.py').exists()
    for name in ('theme.py', 'scroll.py', 'translation_settings.py', 'bandwidth.py'):
        assert not (package / 'ui' / name).exists()
    for relative in ('apps/browse.py', 'apps/watch.py'):
        source = (package / relative).read_text(encoding='utf-8')
        assert 'customtkinter' not in source, relative
        assert 'import tkinter' not in source, relative
        assert 'ui.theme' not in source, relative
        assert 'ui.translation_settings' not in source, relative


def test_windows_security_guidance_does_not_ask_for_defender_bypass():
    root = Path(__file__).resolve().parents[1]
    chinese = (root / 'README.md').read_text(encoding='utf-8')
    security_path = root / 'WINDOWS_SECURITY.md'

    assert security_path.is_file()
    security = security_path.read_text(encoding='utf-8')
    combined = '\n'.join((chinese, security))

    assert 'UAV_Browser.exe' in combined
    assert 'UAV_SHA256SUMS.txt' in security
    assert 'Get-FileHash' in security
    assert 'gh attestation verify' in security
    assert 'gh attestation verify .\\UAV_Browser.zip' in security
    assert 'https://www.microsoft.com/wdsi/filesubmission' in security
    assert 'SmartScreen' in security
    assert 'Defender Antivirus' in security
    assert '未簽章' in security
    assert 'unsigned' in security.lower()
    assert '不要為了上傳而自行還原隔離檔' in security
    assert 'Do not restore a quarantined file merely to upload it' in security

    lowered = combined.lower()
    for unsafe_advice in (
        'disable defender',
        'turn off defender',
        'add a broad exclusion',
        '停用 defender',
        '關閉 defender',
        '整個資料夾加入排除',
    ):
        assert unsafe_advice not in lowered
