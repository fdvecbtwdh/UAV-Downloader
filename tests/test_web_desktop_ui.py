"""Offline structural checks for the desktop single-page app assets."""
import json
import re
import shutil
import subprocess

import pytest

from uav_downloader.web.desktop_ui import CSS, HTML, JS


def test_html_shell_and_asset_links():
    assert HTML.startswith('<!doctype html>')
    assert '<meta charset="utf-8">' in HTML
    assert '<link rel="stylesheet" href="/app.css">' in HTML
    assert '<script src="/app.js" defer></script>' in HTML
    for marker in (
        'id="viewBrowse"', 'id="viewDownloads"', 'id="viewSettings"',
        'id="videoGrid"', 'id="downloadList"', 'id="siteSelect"',
        'id="categoryList"', 'id="searchForm"', 'id="addForm"',
        'id="prefDest"', 'id="prefResolution"', 'id="prefWorkers"',
        'id="prefConcurrency"', 'id="prefLang"', 'id="authBanner"',
        'id="authMessage"', 'id="downloadsEmpty"', 'id="browseStatus"',
        'id="prefTheme"', 'id="prefSubtitle"', 'id="prefRecognitionQuality"',
        'id="prefFilenameMode"', 'id="prefFilenameTemplate"',
        'id="prefSpeedLimit"', 'id="prefAutoRetry"', 'id="prefMinFree"',
        'id="prefNotify"', 'id="prefProxyUrl"', 'id="saveProxy"',
        'id="prefFastEngine"', 'id="prefFastConnections"', 'id="saveFastConnections"',
        'id="useSystemProxy"', 'id="clearProxy"', 'id="proxyStatus"',
        'id="cfHost"', 'id="cfCookie"', 'id="cfUserAgent"', 'id="cfLoad"',
        'id="cfSave"', 'id="cfClear"', 'id="cfStatus"',
        'id="dlDest"', 'id="dlBrowseDest"', 'id="dlOpenDest"',
        'id="downloadAll"', 'id="speedSelect"', 'id="pauseAll"',
        'id="cancelAll"', 'id="clearList"', 'id="subtitleLocal"',
        'id="importUrls"', 'id="pasteUrls"', 'id="exportQueue"',
        'id="dlFilters"', 'id="dlSearch"', 'id="dlSearchClear"',
        'id="dlNoMatches"', 'id="dlFooter"', 'id="cntAll"',
        'id="cntActive"', 'id="cntQueued"', 'id="cntFailed"',
        'id="cntDone"', 'id="cntPaused"', 'id="speedTest"', 'id="speedLatency"',
    ):
        assert marker in HTML, marker


def test_bridge_gated_buttons_hidden_until_bridge_ready():
    for element_id in ('dlBrowseDest', 'dlOpenDest', 'subtitleLocal', 'importUrls'):
        assert re.search(rf'<[^>]*\bid="{element_id}"[^>]*\bhidden\b', HTML), element_id


def test_every_dom_id_used_by_js_exists_in_html():
    referenced = set(re.findall(r'\$\(\s*"([^"]+)"\s*\)', JS))
    assert referenced
    for element_id in sorted(referenced):
        assert f'id="{element_id}"' in HTML, element_id


def _i18n_tables():
    match = re.search(r'const I18N = (\{.*?\n\});', JS, re.S)
    assert match, 'I18N JSON literal not found'
    tables = json.loads(match.group(1))
    assert set(tables) == {'en', 'zh'}
    return tables


def test_i18n_tables_cover_static_and_literal_keys():
    tables = _i18n_tables()
    en, zh = tables['en'], tables['zh']
    assert en and zh
    assert set(en) == set(zh)
    assert all(isinstance(value, str) and value for value in en.values())
    assert all(isinstance(value, str) and value for value in zh.values())
    html_keys = set(re.findall(r'data-i18n(?:-placeholder|-aria-label)?="([^"]+)"', HTML))
    js_keys = set(re.findall(r'\bt\(\s*"([^"]+)"', JS))
    assert html_keys
    assert js_keys
    for key in sorted(html_keys | js_keys):
        assert key in en, key
        assert key in zh, key


def test_no_csp_violations_in_markup_or_styles():
    for label, source in (('html', HTML), ('css', CSS)):
        lowered = source.lower()
        assert '<style' not in lowered, label
        assert not re.search(r'style\s*=', source, re.I), label
        assert not re.search(r'\son[a-z]+\s*=', source, re.I), label
        assert 'javascript:' not in lowered, label
    asset_refs = re.findall(r'\b(?:src|href)\s*=\s*"([^"]*)"', HTML)
    assert asset_refs == ['/app.css', '/app.js']
    for value in asset_refs:
        assert value.startswith('/') or value.startswith('#')
        assert not value.startswith('//')
    assert 'http://' not in HTML and 'https://' not in HTML
    assert not re.search(r'url\(\s*["\']?https?://', CSS)
    assert '@import' not in CSS
    assert HTML.count('<script') == 1
    assert not re.search(r'<script(?![^>]*\bsrc\s*=)[^>]*>', HTML, re.I)


def test_js_avoids_injection_and_dynamic_code():
    for forbidden in ('innerHTML', 'insertAdjacentHTML', 'eval(', 'document.write'):
        assert forbidden not in JS, forbidden
    assert 'localStorage' not in JS
    assert 'sessionStorage' not in JS


def test_js_uses_contract_endpoints():
    for path in (
        '/api/bootstrap', '/api/categories', '/api/search', '/api/page',
        '/api/thumb', '/api/downloads', '/api/downloads/add',
        '/api/downloads/action', '/api/downloads/clear', '/api/prefs',
        '/api/downloads/start_all', '/api/downloads/pause_all',
        '/api/downloads/cancel_all', '/api/downloads/clear_all',
        '/api/downloads/export', '/api/downloads/import_text',
        '/api/downloads/import_file', '/api/downloads/local_subtitles',
        '/api/cf', '/api/cf/get', '/api/cf/save', '/api/cf/clear',
        '/api/speedtest', '/api/open_url',
    ):
        assert f'"{path}"' in JS, path


def test_speedtest_feature_wired():
    tables = _i18n_tables()
    for key, en_value, zh_value in (
        ('speedTest', 'Speed test', '测速'),
        ('speedTesting', 'Testing latency…', '测速中…'),
        ('speedTestFailed', 'Speed test failed', '测速失败'),
        ('speedTestUnreachable', 'unreachable', '不可达'),
    ):
        assert tables['en'].get(key) == en_value, key
        assert tables['zh'].get(key) == zh_value, key
    assert 'state.speedtestBusy' in JS
    assert 'state.speedtestStatus' in JS
    assert 'async function runSpeedTest()' in JS
    assert 'function renderSpeedTest()' in JS
    assert 'api("/api/speedtest", {})' in JS
    assert 'state.speedtestStatus = {key: "speedTesting"}' in JS
    assert 'state.speedtestStatus = {key: "speedTestFailed"}' in JS
    assert 'if (!error.auth) state.speedtestStatus = {key: "speedTestFailed"}' in JS
    assert '$("speedTest").addEventListener("click"' in JS
    assert 'renderSpeedTest();' in JS
    render_src = JS.split('function renderSpeedTest()', 1)[1].split('\n}', 1)[0]
    assert 'textContent' in render_src
    assert 'innerHTML' not in render_src
    boot_match = re.search(r'async function boot\(\) \{.*?\n\}', JS, re.S)
    assert boot_match, 'boot() not found'
    boot_src = boot_match.group(0)
    assert boot_src.count('runSpeedTest();') == 1
    assert 'await runSpeedTest()' not in boot_src
    assert boot_src.index('/api/bootstrap') < boot_src.index('runSpeedTest();')


def test_legacy_download_features_wired():
    for needle in ('pick_file', 'pick_video_files', 'save_text_file', 'open_folder', 'category'):
        assert needle in JS, needle
    assert 'item.completed ? "done"' not in JS


def test_theme_support():
    assert re.search(r'html\[data-theme="light"\]', CSS)
    assert '--bg' in CSS and 'var(--bg)' in CSS
    assert 'document.documentElement.dataset.theme' in JS
    assert 'matchMedia' in JS
    assert 'prefers-color-scheme: light' in JS
    assert 'meta[name="color-scheme"]' in JS


def test_hash_deep_link_parsing():
    assert 'URLSearchParams' in JS
    assert 'state.initialUrl' in JS
    assert 'history.replaceState' in JS
    assert 'urlInput' in JS
    assert 'switchTab("downloads")' in JS
    assert 'parseLaunchHash' in JS


def test_required_browser_apis_and_fluent_layout_patterns():
    for needle in (
        'IntersectionObserver', 'URL.createObjectURL', 'URL.revokeObjectURL',
        'history.replaceState', '"Bearer "', 'insertBefore', 'textContent',
        'addEventListener', 'setTimeout', 'Authorization',
    ):
        assert needle in JS, needle
    assert '$("downloadList").replaceChildren' not in JS
    assert re.search(r'content-visibility\s*:\s*auto', CSS)
    assert re.search(r'contain-intrinsic-size\s*:\s*280px', CSS)
    assert 'repeat(auto-fill,minmax(230px,1fr))' in CSS
    assert ':focus-visible' in CSS


def test_js_syntax_with_node(tmp_path):
    node = shutil.which('node')
    if not node:
        pytest.skip('Node.js is not available')
    path = tmp_path / 'app.js'
    path.write_text(JS, encoding='utf-8')
    result = subprocess.run(
        [node, '--check', str(path)],
        capture_output=True, text=True, encoding='utf-8', timeout=10,
    )
    assert result.returncode == 0, result.stderr


def test_card_preview_button_opens_supported_site_page():
    assert build_endpoint_used('/api/open_url')
    assert 'card-preview' in JS
    assert 'previewBtn' in JS
    assert 't("previewOpen")' in JS
    tables = _i18n_tables()
    assert tables['en']['previewOpen'] == 'Preview ↗'
    assert tables['zh']['previewOpen'] == '预览 ↗'
    start = JS.find('previewBtn.addEventListener("click"')
    assert start > 0
    snippet = JS[start:start + 460]
    assert '/api/open_url' in snippet and 'video.url' in snippet
    # The preview button is created per card and refreshed with the language.
    assert 'actions.append(previewBtn, selectBtn, downloadBtn)' in JS
    assert 'card.previewBtn.textContent = t("previewOpen")' in JS


def build_endpoint_used(path):
    return ('"' + path + '"') in JS
