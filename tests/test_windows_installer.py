"""NSIS installer contract tests for the Windows build workflow."""
import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / '.github' / 'workflows' / 'windows-build.yml'
NSIS = ROOT / 'packaging' / 'windows' / 'UAV_Browser.nsi'


def _workflow():
    return yaml.safe_load(WORKFLOW.read_text(encoding='utf-8'))


def test_installer_script_is_ascii_and_present():
    assert NSIS.is_file()
    text = NSIS.read_text(encoding='utf-8')
    assert text.isascii()
    assert '!include "MUI2.nsh"' in text
    assert 'OutFile "${OUTPUT_FILE}"' in text
    assert '!ifndef OUTPUT_FILE' in text
    assert '!ifndef PRODUCT_VERSION' in text
    assert '!ifndef SOURCE_DIR' in text


def test_app_icon_is_valid_and_wired_into_exe_and_installer():
    icon = NSIS.parent / 'UAV_Browser.ico'
    assert icon.is_file()
    data = icon.read_bytes()
    assert data[:4] == b'\x00\x00\x01\x00'  # ICO magic (reserved=0, type=1)
    assert len(data) > 5_000

    spec = (NSIS.parent / 'UAV_Browser.spec').read_text(encoding='utf-8')
    assert 'UAV_Browser.ico' in spec
    assert 'icon=' in spec

    text = NSIS.read_text(encoding='utf-8')
    # NSIS resolves these relative to the script directory (packaging/windows).
    assert '!define MUI_ICON "UAV_Browser.ico"' in text
    assert '!define MUI_UNICON "UAV_Browser.ico"' in text


def test_installer_is_per_user_writable_for_auto_update():
    text = NSIS.read_text(encoding='utf-8')
    assert 'Unicode true' in text
    assert 'RequestExecutionLevel user' in text
    assert 'InstallDir "$LOCALAPPDATA\\Programs\\UAV Downloader"' in text
    assert 'InstallDirRegKey HKCU' in text
    assert 'UAV_Browser.exe' in text
    assert 'File /r "${SOURCE_DIR}\\UAV_Browser\\*.*"' in text
    assert 'RMDir /r "$INSTDIR\\_internal"' in text
    assert 'WriteUninstaller "$INSTDIR\\Uninstall.exe"' in text
    assert 'CreateShortcut' in text
    assert 'Desktop shortcut' in text
    assert 'Uninstall' in text
    assert 'DeleteRegKey HKCU "${UNINSTALL_KEY}"' in text


def test_installer_stops_only_the_copy_installed_in_this_folder():
    text = NSIS.read_text(encoding='utf-8')
    assert 'taskkill' not in text
    assert '!macro StopInstalledCopy' in text
    assert 'SetEnvironmentVariable(t "UAV_INSTALL_EXE"' in text
    assert 'Get-CimInstance Win32_Process' in text
    assert 'ExecutablePath -ieq $$env:UAV_INSTALL_EXE' in text
    assert text.count('!insertmacro StopInstalledCopy') == 2
    assert 'IfSilent' in text
    assert 'Abort' in text


def test_installer_validates_folder_and_launches_in_downloads():
    text = NSIS.read_text(encoding='utf-8')
    assert 'MUI_PAGE_CUSTOMFUNCTION_LEAVE ValidateInstallDir' in text
    assert 'Function ValidateInstallDir' in text
    assert '${FileExists} "$INSTDIR\\*.*"' in text
    assert 'User Shell Folders' in text
    assert '{374DE290-123F-4565-9164-39C4925E467B}' in text
    assert 'SetOutPath "$R1"' in text
    assert 'FileSeek $0 0 END $1' in text
    assert 'GetSize' not in text


def test_desktop_shortcut_is_optional_and_tracked_for_uninstall():
    text = NSIS.read_text(encoding='utf-8')
    assert 'Section /o "Desktop shortcut" SecDesktop' in text
    assert 'WriteRegDWORD HKCU "${APP_KEY}" "DesktopShortcut" 1' in text
    assert 'Function .onInstSuccess' in text
    assert 'SectionGetFlags ${SecDesktop} $0' in text
    assert 'ReadRegDWORD $0 HKCU "${APP_KEY}" "DesktopShortcut"' in text
    assert 'Delete "${DESKTOP_LINK}"' in text


def test_uninstaller_does_not_delete_user_data_recursively():
    text = NSIS.read_text(encoding='utf-8')
    # Only the app's own _internal payload may be removed recursively; the
    # install directory itself is removed non-recursively so user files
    # (e.g. a .uav-watcher state folder or downloads) survive.
    assert 'RMDir /r "$INSTDIR"' not in text
    assert text.count('RMDir /r "$INSTDIR\\_internal"') == 2
    assert re.search(r'^\s*RMDir "\$INSTDIR"\s*$', text, re.MULTILINE)
    assert '${PRODUCT_EXE}.new' in text
    assert 'Delete "$INSTDIR\\LICENSE"' in text
    assert 'Delete "$INSTDIR\\THIRD_PARTY_NOTICES.md"' in text


def test_installer_registers_uninstall_metadata_and_shortcuts():
    text = NSIS.read_text(encoding='utf-8')
    for key in (
        'DisplayName',
        'DisplayVersion',
        'Publisher',
        'DisplayIcon',
        'InstallLocation',
        'UninstallString',
        'QuietUninstallString',
        'NoModify',
        'NoRepair',
        'EstimatedSize',
    ):
        assert f'"{key}"' in text
    assert 'SMPROGRAMS\\UAV Downloader' in text
    assert 'Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\UAVDownloader' in text
    assert 'VIProductVersion "${PRODUCT_VERSION}.0"' in text


def test_workflow_builds_and_checksums_installer():
    data = _workflow()
    steps = data['jobs']['build']['steps']
    names = [step.get('name') for step in steps]
    build_index = names.index('Build UAV Browser')
    installer_index = names.index('Build NSIS installer')
    checksum_index = names.index('Generate SHA-256 checksums')
    verify_index = names.index('Verify executable metadata')
    attest_index = names.index('Generate artifact attestation')
    upload_index = names.index('Upload Windows executables')
    assert build_index < installer_index < checksum_index < verify_index < attest_index < upload_index

    build_script = steps[build_index].get('run', '')
    assert 'dist\\UAV_Browser\\UAV_Browser.exe' in build_script
    assert 'Compress-Archive' in build_script
    assert 'dist\\UAV_Browser.zip' in build_script

    installer_script = steps[installer_index].get('run', '')
    assert 'choco install nsis --version=3.13.0' in installer_script
    assert 'makensis' in installer_script
    assert 'Unexpected NSIS version' in installer_script
    assert '3\\.13' in installer_script
    assert 'packaging\\windows\\UAV_Browser.nsi' in installer_script
    assert 'metadata.VERSION' in installer_script
    assert 'UAV_Browser_Setup.exe' in installer_script

    checksum_script = steps[checksum_index].get('run', '')
    assert 'UAV_Browser.zip' in checksum_script
    assert 'UAV_Browser_Setup.exe' in checksum_script
    assert 'UAV_FFmpeg_7.1_Corresponding_Source.tar.xz' in checksum_script

    verify_script = steps[verify_index].get('run', '')
    assert 'dist\\UAV_Browser_Setup.exe' in verify_script
    assert 'dist\\UAV_Browser\\UAV_Browser.exe' in verify_script

    attest = steps[attest_index].get('with', {})
    assert 'dist/UAV_Browser.zip' in attest.get('subject-path', '')
    assert 'dist/UAV_Browser_Setup.exe' in attest.get('subject-path', '')

    upload = steps[upload_index].get('with', {})
    assert 'dist/UAV_Browser.zip' in upload.get('path', '')
    assert 'dist/UAV_Browser_Setup.exe' in upload.get('path', '')


def test_release_publishes_installer_with_described_asset():
    text = WORKFLOW.read_text(encoding='utf-8')
    assert 'dist/UAV_Browser_Setup.exe' in text
    assert 'UAV_Browser_Setup.exe\\` - UAV Downloader NSIS installer' in text
    assert 'ASSETS=(' in text
    assets_block = text.split('ASSETS=(', 1)[1].split(')', 1)[0]
    assert 'dist/UAV_Browser_Setup.exe' in assets_block
