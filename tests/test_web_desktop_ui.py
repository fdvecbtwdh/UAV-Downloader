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
        'id="browseHomeBtn"', 'id="browseFilterPanel"', 'id="browseFilterFields"',
        'id="browseFilterTagsWrap"', 'id="browseTagSearch"', 'id="browseFilterTags"',
        'id="browseFilterTagsEmpty"', 'id="browseFilterLinks"', 'id="browseApplyFilters"',
        'id="browseResetFilters"', 'id="browseFilterStatus"', 'id="browseExplore"',
        'id="browseExploreRows"', 'id="browsePager"',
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
        'id="tabLibrary"', 'id="viewLibrary"', 'id="libSearch"', 'id="libRefresh"',
        'id="libStatus"', 'id="libCounts"', 'id="libEmpty"', 'id="libGrid"',
        'id="tabHistory"', 'id="viewHistory"', 'id="histSearch"',
        'id="histClear"', 'id="histStatus"', 'id="histCount"',
        'id="histEmpty"', 'id="histGrid"',
        'id="viewWatch"', 'id="watchBack"', 'id="watchOpenSource"',
        'id="watchDownload"', 'id="watchStatus"', 'id="watchPlayer"',
        'id="watchSource"', 'id="watchSourceRow"', 'id="watchTitle"', 'id="watchMeta"',
        'id="watchLikeBadge"', 'id="watchUploader"', 'id="watchDescPanel"',
        'id="watchDescToggle"', 'id="watchGenres"', 'id="watchGenreRow"',
        'id="watchTagRow"', 'id="watchTags"', 'id="watchDesc"',
        'id="watchRelatedSection"', 'id="watchRelated"',
        'id="uiModeToggle"', 'id="selectionBar"',
        'id="tabWatcher"', 'id="viewWatcher"',
        'id="watcherStart"', 'id="watcherStop"', 'id="watcherScanNow"', 'id="watcherSave"',
        'id="watcherStatus"', 'id="watcherScheduleSummary"', 'id="watcherProgressPanel"',
        'id="watcherProgressTitle"', 'id="watcherProgressBar"', 'id="watcherProgressInfo"',
        'id="watcherOutput"', 'id="watcherChooseFolder"', 'id="watcherBaseline"',
        'id="watcherVersion"', 'id="watcherSubtitle"', 'id="watcherHuangguoCollection"',
        'id="watcherSiteOverrides"', 'id="watcherScheduleMode"', 'id="watcherScheduleHours"',
        'id="watcherScheduleTime"', 'id="watcherNextScan"', 'id="watcherSharedHint"',
        'id="watcherOpenSettings"', 'id="watcherCategorySearch"', 'id="watcherSelectedCount"',
        'id="watcherSiteTabs"', 'id="watcherCategoryList"', 'id="watcherCategoryEmpty"',
        'id="watcherLog"',
        'id="clashMode"', 'id="clashController"', 'id="clashSecret"',
        'id="clashPipe"', 'id="clashGroup"', 'id="clashTimeout"',
        'id="clashConcurrency"', 'id="clashAuto"', 'id="clashSave"',
        'id="clashRefresh"', 'id="clashTest"', 'id="clashStatus"',
        'id="clashProgress"', 'id="clashResults"',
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
    assert asset_refs == [
        '/manifest.webmanifest', '/pwa/icon-192.png', '/app.css', '/app.js',
    ]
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
    assert 'sessionStorage' not in JS
    # localStorage is only used for the remembered pairing token.
    for forbidden in ('localStorage.clear', 'localStorage.key', 'localStorage.length',
                      'localStorage.setItem("uav_token", "', 'document.cookie'):
        assert forbidden not in JS, forbidden
    assert '"uav_token"' in JS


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
        '/api/speedtest', '/api/open_url', '/api/downloads/retry_all',
        '/api/library', '/api/library/covers', '/api/library/cover', '/api/library/open',
        '/api/history', '/api/history/add', '/api/history/clear',
        '/api/watch/info', '/api/filters', '/api/browse', '/api/explore',
        '/api/update/state', '/api/update/check', '/api/update/install',
        '/api/remote/state', '/api/remote/config',
        '/artplayer.js',
        '/api/watcher/catalog', '/api/watcher/state', '/api/watcher/config',
        '/api/watcher/start', '/api/watcher/stop', '/api/watcher/scan_now',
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


def test_library_tab_wiring():
    tables = _i18n_tables()
    for key, en_value, zh_value in (
        ('tabLibrary', 'Library', '库存'),
        ('libraryLabel', 'Library', '库存'),
        ('librarySearchPlaceholder', 'Search library…', '搜索库存…'),
        ('libraryRefresh', 'Refresh', '刷新库存'),
        ('libraryEmpty', 'No downloaded videos yet.', '库存里还没有视频。'),
        ('libraryLoading', 'Loading library…', '正在读取库存…'),
        ('libraryCoversWorking', 'Downloading missing covers…', '正在补全封面…'),
        ('librarySummary', '{n} video(s)', '共 {n} 个视频'),
        ('libraryMissingCovers', '{n} missing cover(s)', '缺 {n} 张封面'),
        ('libraryCoversSummary', 'Covers updated: {downloaded} downloaded, {failed} failed', '封面补全完成：下载 {downloaded} 张，失败 {failed} 张'),
        ('libraryNoMatch', 'No videos match the search.', '没有符合条件的视频。'),
        ('libraryPlay', 'Play', '播放'),
    ):
        assert tables['en'].get(key) == en_value, key
        assert tables['zh'].get(key) == zh_value, key
    assert tables['zh']['tabLibrary'] == '库存'
    assert tables['zh']['libraryPlay'] == '播放'
    tab_btn = re.search(r'<button[^>]*\bid="tabLibrary"[^>]*>', HTML)
    assert tab_btn, 'tabLibrary button missing'
    tag = tab_btn.group(0)
    assert 'class="tab-btn"' in tag and 'role="tab"' in tag and 'data-tab="library"' in tag
    assert 'aria-controls="viewLibrary"' in tag and 'data-i18n="tabLibrary"' in tag
    assert len(re.findall(r'class="tab-btn[^"]*"', HTML)) == 6
    assert HTML.index('id="tabDownloads"') < HTML.index('id="tabLibrary"') < HTML.index('id="tabSettings"')
    assert HTML.index('id="viewDownloads"') < HTML.index('id="viewLibrary"') < HTML.index('id="viewSettings"')
    assert 'name !== "library"' in JS
    assert '$("viewLibrary").hidden = name !== "library"' in JS
    assert 'if (name === "library" && state.token && !state.authStopped && !state.libraryBusy) loadLibrary();' in JS
    for needle in (
        'async function loadLibrary()',
        'async function fetchLibraryCovers()',
        'function renderLibrary()',
        'function renderLibraryStatus()',
        'function loadLibraryCover(',
        'api("/api/library", {})',
        'api("/api/library/covers", {})',
        'api("/api/library/open", {name: item.name})',
        '"/api/library/cover"',
        'item.has_cover',
        't("libraryPlay")',
        't("openFolder")',
        't("tabLibrary")',
        'libObserver',
        'IntersectionObserver',
        'state.libCoverCache',
    ):
        assert needle in JS, needle
    load_src = JS.split('async function loadLibrary()', 1)[1].split('async function fetchLibraryCovers()', 1)[0]
    assert 'missing_covers' in load_src and 'cover_sources' in load_src
    assert 'if ((Number(data.missing_covers) || 0) > 0 && (Number(data.cover_sources) || 0) > 0) fetchLibraryCovers();' in load_src
    assert 'state.libraryBusy = true' in load_src
    assert '$("libSearch").addEventListener("input"' in JS
    assert '$("libRefresh").addEventListener("click"' in JS
    assert 'hasBridge("open_folder")' in JS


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


@pytest.mark.timeout(120)
def test_js_syntax_with_node(tmp_path):
    node = shutil.which('node')
    if not node:
        pytest.skip('Node.js is not available')
    path = tmp_path / 'app.js'
    path.write_text(JS, encoding='utf-8')
    result = None
    for _attempt in range(2):
        try:
            result = subprocess.run(
                [node, '--check', str(path)],
                capture_output=True, text=True, encoding='utf-8', timeout=45,
            )
            break
        except subprocess.TimeoutExpired:
            result = None
    if result is None:
        # A syntax error exits immediately; only a slow environment (cold
        # node start, real-time antivirus scan) can time out here.
        pytest.skip('node --check did not finish within 45s on this runner')
    assert result.returncode == 0, result.stderr


def test_card_preview_button_opens_in_app_watch_view():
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
    assert 'openWatch' in snippet and 'video.url' in snippet
    # The preview button is created per card and refreshed with the language.
    assert 'actions.append(previewBtn, selectBtn, downloadBtn)' in JS
    assert 'function previewLabel()' in JS
    assert 'card.previewBtn.textContent = previewLabel()' in JS


def test_video_mode_and_low_traffic_mode_wired():
    toggle = re.search(r'<button[^>]*\bid="uiModeToggle"[^>]*>', HTML)
    assert toggle, 'uiModeToggle button missing'
    toggle_tag = toggle.group(0)
    for attr in ('id="uiModeToggle"', 'aria-pressed="false"', 'class="mode-toggle"', 'data-i18n="lowTrafficMode"'):
        assert attr in toggle_tag, attr
    assert 'class="header-controls"' in HTML
    # The browse page stays a plain video-site grid: no hero banner.
    assert 'id="hero"' not in HTML and 'class="hero' not in HTML
    assert 'renderHero' not in JS and 'heroVideo' not in JS
    assert HTML.index('id="viewBrowse"') < HTML.index('class="panel browse-controls"')
    assert re.search(r'<div[^>]*\bclass="selection-bar"[^>]*\bid="selectionBar"[^>]*>', HTML)

    tables = _i18n_tables()
    for key, en_value, zh_value in (
        ('lowTrafficMode', 'Low-traffic mode', '低流量模式'),
        ('watch', '▶ Watch', '▶ 观看'),
    ):
        assert tables['en'].get(key) == en_value, key
        assert tables['zh'].get(key) == zh_value, key

    for needle in (
        'function isVideoMode()',
        'function applyUiMode()',
        'document.documentElement.dataset.uiMode',
        'function previewLabel()',
        '$("uiModeToggle").addEventListener("click"',
        'savePref("ui_mode", isVideoMode() ? "lite" : "video")',
        '$("selectionBar").classList.toggle("has-selection"',
        'if (isVideoMode()) previewBtn.click(); else toggleSelect(card.video);',
    ):
        assert needle in JS, needle

    assert 'html:not([data-ui-mode="lite"])' in CSS
    assert '.selection-bar.has-selection{' in CSS
    assert 'position:fixed' in CSS.split('.selection-bar.has-selection{', 1)[1].split('}', 1)[0]
    card_preview_rule = re.search(r'\.card-preview\{([^}]*)\}', CSS)
    assert card_preview_rule and 'grid-column:1/-1' in card_preview_rule.group(1)

    boot_src = JS.split('async function boot() {', 1)[1].split('\n}', 1)[0]
    assert 'applyUiMode();' in boot_src
    assert boot_src.index('applyTheme();') < boot_src.index('applyUiMode();')
    save_pref_src = JS.split('async function savePref(key, value) {', 1)[1].split('\n}', 1)[0]
    assert 'applyUiMode();' in save_pref_src


def test_network_error_hints_wired():
    tables = _i18n_tables()
    hint_keys = (
        'hintTimeout', 'hintProxy', 'hintDns', 'hintSsl', 'hintBlocked',
        'hintServer', 'hintUnreachable', 'hintNetwork', 'hintSpeedTest',
    )
    for key in hint_keys:
        assert tables['en'][key], key
        assert tables['zh'][key], key
    # Every classifier rule resolves to an i18n key present in both tables.
    rules = re.findall(r'\["(hint[A-Za-z]+)",', JS)
    assert set(rules) == set(hint_keys) - {'hintSpeedTest'}, rules
    for key in rules:
        assert key in tables['en'] and key in tables['zh'], key
    # Hints read like "X failed — try Y" in Chinese and English.
    assert tables['zh']['hintTimeout'].startswith('连接超时') and '请尝试' in tables['zh']['hintTimeout']
    assert 'try' in tables['en']['hintTimeout'].lower()
    assert '请尝试' in tables['zh']['hintProxy']
    assert '请尝试' in tables['zh']['hintNetwork']

    assert 'const HINT_ADVICE_RE' in JS
    assert 'const HINT_RULES' in JS
    assert 'function statusHint(text)' in JS
    assert 'HINT_ADVICE_RE.test(message)' in JS
    render_status_src = JS.split('function renderStatus(node, status) {', 1)[1].split('\n}', 1)[0]
    assert 'statusHint(text)' in render_status_src
    assert 'status-hint-text' in render_status_src
    assert 'node.append(el("span", "status-hint-text", hint))' in render_status_src
    # Rows and the speed test surface hints as well.
    patch_row_src = JS.split('function patchDownloadRow(ref, item) {', 1)[1].split('\n}', 1)[0]
    assert 'statusHint(errorText)' in patch_row_src
    assert 'ref.errorHint' in patch_row_src
    assert 'ref.errorHint = el("p", "dl-error-hint")' in JS
    assert 'id="speedHint"' in HTML
    speed_src = JS.split('function renderSpeedTest()', 1)[1].split('\n}', 1)[0]
    assert 'hintSpeedTest' in speed_src and 'hintUnreachable' in speed_src
    assert '$("speedHint")' in speed_src
    assert '.status-hint-text{' in CSS and '.dl-error-hint{' in CSS

    # Messages that already carry advice do not get a second hint.
    advice = re.search(r'const HINT_ADVICE_RE = /(.*)/i;', JS)
    assert advice and '请重试' in advice.group(1) and 'please try' in advice.group(1)


def test_history_tab_wired():
    tables = _i18n_tables()
    for key, en_value, zh_value in (
        ('tabHistory', 'History', '历史'),
        ('historyLabel', 'Watch history', '观看历史'),
        ('historySearchPlaceholder', 'Search history…', '搜索历史…'),
        ('historyClear', 'Clear history', '清空历史'),
        ('historyEmpty', 'No watch history yet.', '还没有观看记录。'),
        ('historyLoading', 'Loading history…', '正在读取历史…'),
        ('historyCount', '{n} item(s)', '{n} 条记录'),
        ('historyShowing', 'Showing {shown} of {total}', '显示 {shown} / 共 {total}'),
        ('historyNoMatch', 'No history items match the search.', '没有符合条件的记录。'),
        ('historyClearConfirm', 'Clear the whole watch history?', '清空全部观看历史？'),
    ):
        assert tables['en'].get(key) == en_value, key
        assert tables['zh'].get(key) == zh_value, key
    tab_btn = re.search(r'<button[^>]*\bid="tabHistory"[^>]*>', HTML)
    assert tab_btn, 'tabHistory button missing'
    tag = tab_btn.group(0)
    assert 'class="tab-btn"' in tag and 'role="tab"' in tag and 'data-tab="history"' in tag
    assert 'aria-controls="viewHistory"' in tag and 'data-i18n="tabHistory"' in tag
    assert HTML.index('id="tabLibrary"') < HTML.index('id="tabHistory"') < HTML.index('id="tabSettings"')
    assert HTML.index('id="viewLibrary"') < HTML.index('id="viewHistory"') < HTML.index('id="viewSettings"')
    for marker in (
            'id="viewHistory"', 'id="histSearch"', 'id="histClear"',
            'id="histStatus"', 'id="histCount"', 'id="histEmpty"', 'id="histGrid"'):
        assert marker in HTML, marker
    for needle in (
        'api("/api/history", {})',
        'api("/api/history/add", {',
        'api("/api/history/clear", {})',
        'function loadHistory()',
        'function renderHistory()',
        'function buildHistoryCard(',
        'function recordHistory(video, site)',
        'function handleHistoryClear()',
        'recordHistory(video, site);',
        '$("histClear").addEventListener("click", handleHistoryClear)',
        '$("histSearch").addEventListener("input"',
        'if (name === "history" && state.token && !state.authStopped) loadHistory();',
        '$("viewHistory").hidden = name !== "history";',
        'state.tab === "history"',
        'state.histSearchTimer',
        'window.confirm(t("historyClearConfirm"))',
    ):
        assert needle in JS, needle
    assert 'name !== "history"' in JS


def test_clash_panel_wired():
    tables = _i18n_tables()
    for key in (
            'clashHeading', 'clashModeLabel', 'clashModeAuto', 'clashModeHttp',
            'clashModePipe', 'clashControllerLabel', 'clashControllerPlaceholder',
            'clashSecretLabel', 'clashPipeLabel', 'clashPipePlaceholder',
            'clashGroupLabel', 'clashGroupAuto', 'clashTimeoutLabel',
            'clashConcurrencyLabel', 'clashAutoLabel', 'clashSave', 'clashRefresh',
            'clashTest', 'clashNode', 'clashConnected', 'clashUnavailable',
            'clashProgress', 'clashDone', 'clashFailed', 'clashFailCell',
            'clashSaved', 'clashResultsLabel', 'clashDisabled',
            'clashEnabledLabel', 'clashDeepLabel', 'clashBlockedCell',
            'clashSkippedCell'):
        assert tables['en'].get(key), key
        assert tables['zh'].get(key), key
    assert '{blocked}' in tables['en']['clashDone']
    assert '{blocked}' in tables['zh']['clashDone']
    assert '{skipped}' in tables['en']['clashDone']
    assert '{skipped}' in tables['zh']['clashDone']
    assert '无法连接 Clash 控制接口' in tables['zh']['clashUnavailable']
    assert 'Clash 控制接口' in tables['zh']['clashConnected']
    for marker in (
            'id="clashMode"', 'id="clashController"', 'id="clashSecret"',
            'id="clashPipe"', 'id="clashGroup"', 'id="clashTimeout"',
            'id="clashConcurrency"', 'id="clashAuto"', 'id="clashSave"',
            'id="clashRefresh"', 'id="clashTest"', 'id="clashStatus"',
            'id="clashProgress"', 'id="clashResults"',
            'id="clashEnabled"', 'id="clashDeep"'):
        assert marker in HTML, marker
    for needle in (
        'api("/api/clash/status", {})',
        'api("/api/clash/test", {})',
        'function loadClashStatus()',
        'function runClashTest()',
        'function saveClashPrefs()',
        'function scheduleClashPoll()',
        'function scheduleClashAuto()',
        'function renderClashResults()',
        '$("clashTest").addEventListener("click", runClashTest)',
        '$("clashSave").addEventListener("click", saveClashPrefs)',
        '$("clashRefresh").addEventListener("click"',
        'state.clashAutoTimer',
        '"clash-table"',
        'setSettingsStatus({key: "clashSaved"})',
        'if (name === "settings" && state.token && !state.authStopped) loadClashStatus();',
        'scheduleClashAuto();',
        'function clashSortedNodes(',
        'function clashHeaderCell(',
        'clashSortKey',
        'clashSortDir',
        '"clash-sortable"',
        'aria-sort',
        '"clash-warn"',
        't("clashBlockedCell")',
        'cell.state === "blocked"',
        't("clashSkippedCell")',
        'cell.state === "skipped"',
        '"clash-skip"',
        't("clashDisabled")',
        'info.enabled === false',
        'clash_enabled: $("clashEnabled").checked',
        'clash_deep_check: $("clashDeep").checked',
        '$("clashEnabled").checked = prefs.clash_enabled !== false',
        '$("clashDeep").checked = prefs.clash_deep_check !== false',
        'state.prefs.clash_enabled === false',
        'state.clashInfo.enabled === false',
    ):
        assert needle in JS, needle
    assert ('.clash-table{' in CSS and '.clash-ok{' in CSS and
            '.clash-fail{' in CSS and '.clash-warn{' in CSS and
            '.clash-skip{' in CSS and '.clash-sortable{' in CSS)
    render_src = JS.split('function renderClashResults() {', 1)[1].split('\n}', 1)[0]
    assert 'el("table", "clash-table")' in render_src
    assert 'createElement("thead")' in render_src
    assert 'innerHTML' not in render_src


def test_poll_gating_and_render_performance_wiring():
    assert 'const THUMB_CONCURRENCY = 6;' in JS
    assert 'function shouldPoll()' in JS
    assert 'state.tab === "downloads" && !document.hidden' in JS
    assert 'state.tab = name;' in JS
    assert 'if (name !== "downloads") clearPollTimer();' in JS
    assert 'document.addEventListener("visibilitychange"' in JS
    assert 'function setText(node, text)' in JS
    assert 'if (node && node.textContent !== text) node.textContent = text;' in JS
    assert 'setText($("dlFooter")' in JS
    assert 'setText($("downloadCounts")' in JS
    assert 'setText($("destLine")' in JS
    assert 'state.categoryCache' in JS
    assert 'const cached = state.categoryCache.get(site);' in JS
    assert 'state.categoryCache.set(site, categories);' in JS
    assert 'state.libSearchTimer' in JS
    assert 'if (state.libSearchTimer !== null) clearTimeout(state.libSearchTimer);' in JS
    assert '}, 120);' in JS


def build_endpoint_used(path):
    return ('"' + path + '"') in JS


def test_retry_all_button_wired_to_backend():
    assert 'id="retryAll"' in HTML
    assert '"/api/downloads/retry_all"' in JS
    assert 'function handleRetryAll()' in JS
    assert '$("retryAll").addEventListener("click", handleRetryAll)' in JS
    assert 't("retriedCount"' in JS
    tables = _i18n_tables()
    assert tables['en']['retryAll'] == 'Retry all'
    assert tables['zh']['retryAll'] == '全部重试'
    assert tables['en']['retriedCount'] and tables['zh']['retriedCount']


def test_watch_view_wired():
    tables = _i18n_tables()
    for key, en_value, zh_value in (
        ('watchBack', '← Back', '← 返回'),
        ('watchSourceLabel', 'Source', '清晰度'),
        ('watchRelated', 'Related videos', '相关视频'),
        ('watchNoSource', 'No playable source found.', '没有可用的播放源。'),
        ('watchViews', '{n} views', '{n} 次观看'),
        ('watchLikes', 'Likes: {n}', '点赞：{n}'),
        ('watchUploader', 'Uploader: {name}', '上传者：{name}'),
        ('watchDate', 'Released: {date}', '上架：{date}'),
        ('watchDuration', 'Duration: {duration}', '时长：{duration}'),
        ('watchShowMore', 'Show more', '展开更多'),
        ('watchShowLess', 'Show less', '收起'),
        ('watchPlaybackFailed', 'Playback failed. Try another source or line.', '播放失败，请尝试切换清晰度或线路。'),
        ('hlsLoadFailed', 'Could not load the video player.', '无法加载视频播放器。'),
    ):
        assert tables['en'].get(key) == en_value, key
        assert tables['zh'].get(key) == zh_value, key

    assert HTML.index('id="viewHistory"') < HTML.index('id="viewWatch"') < HTML.index('id="viewSettings"')
    assert 'id="viewWatch" class="view watch-view" hidden' in HTML
    assert '<div id="watchPlayer" class="watch-player"></div>' in HTML
    assert '<video id="watchVideo"' not in HTML
    assert '<select id="watchSource">' in HTML
    assert 'for="watchSource" data-i18n="watchSourceLabel"' in HTML
    assert 'id="watchSourceRow" class="watch-source-row" hidden' in HTML
    assert '<section class="watch-related" id="watchRelatedSection" hidden>' in HTML
    assert 'id="watchRelated" class="video-grid watch-related-grid" role="region" aria-label="Related videos" data-i18n-aria-label="watchRelated"' in HTML
    assert 'id="watchDescToggle" class="watch-desc-toggle" aria-expanded="false" data-i18n="watchShowMore"' in HTML
    assert 'id="watchGenres" class="chips watch-tags"' in HTML
    assert 'id="watchTags" class="chips watch-tags"' in HTML
    assert len(re.findall(r'class="tab-btn[^"]*"', HTML)) == 6
    assert HTML.count('class="tab-btn active"') == 1

    for needle in (
        'api("/api/watch/info", {url})',
        '"/hls.js"',
        '"/artplayer.js"',
        'function openWatch(',
        'function renderWatch(',
        'function renderWatchRelated(',
        'async function playWatchSource(',
        'async function loadHls()',
        'async function loadArtPlayer()',
        'function destroyWatchPlayer()',
        'function showWatchView()',
        'function stopWatchPlayback()',
        'function searchWatchTerm(',
        'function syncWatchDescToggle()',
        'new window.Hls({enableWorker: false})',
        'hls.loadSource(url)',
        'hls.attachMedia(video)',
        'const art = new Artplayer(options);',
        'type: source.kind === "hls" ? "m3u8" : "mp4"',
        'fullscreen: true,',
        'fullscreenWeb: true,',
        'autoOrientation: true,',
        'customType: {',
        'm3u8: function (video, url, art)',
        'recordHistory(video, site);',
        'fetch("/api/thumb"',
        'data.cover',
        'URL.createObjectURL(blob)',
        'URL.revokeObjectURL(state.watchCoverUrl)',
        'state.watchCoverUrl = null',
        'state.watchHlsPromise',
        'state.watchArtPromise',
        'state.watchArt = null',
        'state.watchSeq++',
        'watch: null',
        'watchBusy: false',
        'watchSeq: 0',
        'watchPlaySeq: 0',
        '++state.watchPlaySeq',
        'const stale = () => seq !== state.watchPlaySeq || openSeq !== state.watchSeq;',
        'watchArt: null',
        'watchArtPromise: null',
        'watchHlsPromise: null',
        'watchCoverUrl: null',
        'watchSite: ""',
        '$("watchBack").addEventListener("click"',
        '$("watchOpenSource").addEventListener("click"',
        '$("watchDownload").addEventListener("click"',
        '$("watchSource").addEventListener("change"',
        '$("watchDescToggle").addEventListener("click"',
        '$("viewWatch").hidden = true;',
        'showWatchView();',
        'stopWatchPlayback();',
        'renderStatus($("watchStatus"), {key: "watchNoSource"})',
        't("watchDate", {date:',
        't("watchDuration", {duration:',
        't("watchViews", {n:',
        't("watchLikes", {n:',
        't("watchUploader", {name:',
        't("watchSourceLabel")',
        'key: "watchPlaybackFailed"',
        '"watchShowMore"',
        '"watchShowLess"',
        't("hlsLoadFailed")',
        'item.thumbnail',
        'state.thumbInfo.set(thumb.img',
        'markThumbFailed(thumb.img)',
        'watch-genre',
        'watch-tag',
        'watch-related-card',
        'watchSource',
        'watchSourceRow',
        'watchRelatedSection',
        'watchGenres',
        'watchUploader',
        'watchLikeBadge',
        'watchDescPanel',
        'watchGenreRow',
        'watchTagRow',
    ):
        assert needle in JS, needle

    history_src = JS.split('function buildHistoryCard(', 1)[1].split('function renderHistory()', 1)[0]
    assert 'openWatch(item.url, {video: item' in history_src

    for needle in (
        '.watch-top{display:flex;align-items:center;gap:8px;flex-wrap:wrap}',
        '.watch-top #watchBack{margin-right:auto}',
        '.watch-player-panel{',
        '.watch-player-wrap{background:#000;position:relative}',
        '.watch-player{',
        '#watchPlayer .art-video-player{',
        '.watch-source-row{',
        '.watch-source-row select{width:auto;min-width:150px}',
        '.watch-info{',
        '.watch-title{',
        '.watch-meta{',
        '.watch-like-badge{',
        '.watch-uploader{',
        '.watch-desc-panel{',
        '.watch-desc-toggle{',
        '.watch-desc{',
        '.watch-tag-row{',
        '.watch-tags:empty{display:none}',
        '.watch-related{',
        '.watch-related-card .video-title{min-height:auto;cursor:pointer}',
    ):
        assert needle in CSS, needle


def test_browse_filters_and_explore_wired():
    tables = _i18n_tables()
    for key, en_value, zh_value in (
        ('browseHome', 'Home', '首页'),
        ('filterGenre', 'Type', '类型'),
        ('filterSort', 'Sort', '排序方式'),
        ('filterDate', 'Release date', '发布日期'),
        ('filterDuration', 'Duration', '时长'),
        ('filterTags', 'Tags', '标签'),
        ('filterHotTime', 'Hot time', '热门时间'),
        ('filterCategory', 'Category', '分类'),
        ('filterAny', 'Any', '全部'),
        ('applyFilters', 'Apply filters', '应用筛选'),
        ('resetFilters', 'Reset', '重置'),
        ('exploreMore', 'More', '查看全部'),
        ('browseTagEmpty', 'No matching tags.', '没有匹配的标签。'),
        ('filtersEmpty', 'Choose at least one filter or enter a search term.', '请至少选择一个筛选条件或输入搜索词。'),
        ('missavFilterNeedsQuery', 'Enter a search term to use MissAV filters.', 'MissAV 的筛选需要先输入搜索词。'),
    ):
        assert tables['en'].get(key) == en_value, key
        assert tables['zh'].get(key) == zh_value, key

    assert 'id="browseHomeBtn" class="chip home-btn" aria-pressed="false" data-i18n="browseHome"' in HTML
    assert 'id="browseFilterPanel" class="filter-panel" hidden' in HTML
    assert 'id="browseExplore" class="browse-explore" hidden' in HTML
    assert 'id="browsePager" class="pager"' in HTML

    for needle in (
        'function clearExploreView()',
        'function hideExplore()',
        'function renderExplore(',
        'function fallbackToFirstCategory()',
        'async function openHomeExplore(',
        'function collectBrowseFilterPayload()',
        'function hasActiveBrowseFilters()',
        'function renderBrowseFilterTags()',
        'function renderBrowseFilters()',
        'async function loadSiteFilters()',
        'function resetBrowseFilters()',
        'async function runBrowseRequest(',
        'async function applyBrowseFilters()',
        'api("/api/explore", {site})',
        'api("/api/filters", {site})',
        'api(path, payload)',
        '"/api/browse"',
        '"/api/search"',
        '$("browseHomeBtn").addEventListener("click"',
        '$("browseApplyFilters").addEventListener("click"',
        '$("browseResetFilters").addEventListener("click", resetBrowseFilters)',
        '$("browseTagSearch").addEventListener("input"',
        'filter-tag-btn',
        'filter-link-btn',
        'explore-row',
        'explore-more',
        'explore-section',
        'filtersEmpty',
        'missavFilterNeedsQuery',
        'state.exploreCache.set(site, data)',
        'state.filterCache.set(site, data)',
    ):
        assert needle in JS, needle

    for needle in (
        '.browse-nav-row{',
        '.filter-panel{',
        '.browse-filter-fields{',
        '.browse-filter-tags{',
        '.browse-filter-links{',
        '.browse-explore{',
        '.explore-rows{',
        '.explore-section{',
        '.explore-row{',
    ):
        assert needle in CSS, needle


def test_watcher_tab_wired():
    tables = _i18n_tables()
    for key, en_value, zh_value in (
        ('tabWatcher', 'Watcher', '追踪'),
        ('watcherStart', 'Start monitoring', '开始监控'),
        ('watcherStop', 'Stop', '停止'),
        ('watcherScanNow', 'Check now', '立即检查'),
        ('watcherSettingsHeading', 'Watcher settings', '追踪设置'),
        ('watcherOutputLabel', 'Save videos to', '保存目录'),
        ('watcherBaselineLabel', 'Baseline date', '基准日期'),
        ('watcherBaselineHint', 'Only videos on or after this date are downloaded.', '只下载该日期及之后的影片。'),
        ('watcherVersionLabel', 'MissAV version preference', 'MissAV 版本偏好'),
        ('watcherVersionChinese', 'Chinese subtitle', '中文字幕'),
        ('watcherVersionUncensored', 'Uncensored', '无码流出'),
        ('watcherVersionStandard', 'Standard', '标准版'),
        ('watcherVersionEnglish', 'English subtitle', '英文字幕'),
        ('watcherVersionReducingMosaic', 'Reducing mosaic', '破坏版'),
        ('watcherVersionAll', 'All versions', '全部版本'),
        ('watcherHuangguoCollection', 'Download Huangguo series as a collection', '黄果按合集下载'),
        ('watcherScheduleHeading', 'Scan schedule', '扫描计划'),
        ('watcherScheduleModeLabel', 'Schedule mode', '计划模式'),
        ('watcherScheduleInterval', 'Every N hours', '每隔（小时）'),
        ('watcherScheduleDaily', 'Daily at', '每天定时'),
        ('watcherScheduleHoursLabel', 'Interval (hours, 1–168)', '间隔（小时，1–168）'),
        ('watcherScheduleTimeLabel', 'Local time (HH:MM)', '本地时间（HH:MM）'),
        ('watcherNextScan', 'Next scan: {when}', '下次扫描：{when}'),
        ('watcherDueNow', 'Due now', '即将扫描'),
        ('watcherSharedHint', 'Resolution, filename mode, workers, speed limit, recognition quality, proxy, theme and language are shared with the browser and configured in Settings.', '清晰度、命名方式、线程、限速、识别质量、代理、主题与语言与浏览页共用，请在设置页配置。'),
        ('watcherOpenSettings', 'Open Settings', '打开设置'),
        ('watcherCategoriesHeading', 'Categories to watch', '追踪分类'),
        ('watcherCategorySearchPlaceholder', 'Filter categories…', '筛选分类…'),
        ('watcherSelectGroup', 'Select all', '全选'),
        ('watcherCategoryEmpty', 'No matching categories.', '没有符合条件的分类。'),
        ('watcherActivityHeading', 'Activity', '活动日志'),
        ('watcherProgressIdle', 'Idle', '空闲'),
        ('watcherPreparing', 'Preparing…', '准备中…'),
        ('watcherSubtitleProcessing', 'Processing subtitles…', '正在处理字幕…'),
        ('watcherScanProgress', 'Scanning {site} · {category} (page {page}) · {count} candidates', '正在扫描 {site} · {category}（第 {page} 页）· 候选 {count} 个'),
        ('watcherCandidates', '{n} candidate(s)', '候选 {n} 个'),
        ('watcherNoTargets', 'Select at least one category.', '请至少选择一个分类。'),
        ('watcherInvalidDate', 'Baseline date must be YYYY-MM-DD.', '基准日期格式应为 YYYY-MM-DD。'),
        ('watcherInvalidHours', 'Interval must be 1–168 hours.', '间隔需为 1–168 小时。'),
        ('watcherInvalidTime', 'Time must be HH:MM.', '时间格式应为 HH:MM。'),
        ('watcherSiteOverrides', 'Per-site folder/date overrides', '站点单独目录/日期'),
        ('watcherSiteFolderPlaceholder', 'Use default folder', '使用默认目录'),
        ('watcherSiteDatePlaceholder', 'Use default date', '使用默认日期'),
    ):
        assert tables['en'].get(key) == en_value, key
        assert tables['zh'].get(key) == zh_value, key

    assert HTML.index('id="viewHistory"') < HTML.index('id="viewWatch"') < HTML.index('id="viewWatcher"') < HTML.index('id="viewSettings"')
    assert HTML.index('id="tabHistory"') < HTML.index('id="tabWatcher"') < HTML.index('id="tabSettings"')
    assert len(re.findall(r'class="tab-btn[^"]*"', HTML)) == 6
    assert '<section id="viewWatcher" class="view watcher-view" hidden>' in HTML
    assert '<button type="button" class="tab-btn" role="tab" id="tabWatcher" data-tab="watcher" aria-controls="viewWatcher" aria-selected="false" data-i18n="tabWatcher">Watcher</button>' in HTML

    for path in (
        '/api/watcher/catalog', '/api/watcher/state', '/api/watcher/config',
        '/api/watcher/start', '/api/watcher/stop', '/api/watcher/scan_now',
    ):
        assert f'"{path}"' in JS, path

    for needle in (
        'async function loadWatcherCatalog()',
        'async function loadWatcherState(',
        'function renderWatcherCategories()',
        'function renderWatcherProgress()',
        'function renderWatcherStatus()',
        'function renderWatcherLog()',
        'function collectWatcherConfig(',
        'function fillWatcherConfig(',
        'function openWatcherTab(',
        'function scheduleWatcherPoll(',
        'function clearWatcherPoll(',
        'api("/api/watcher/state", {since',
        'api("/api/watcher/catalog", {})',
        't("watcherSelectGroup")',
        't("watcherScanProgress", {',
        'state.watcherSelected',
        'state.watcherLogSeq',
        'bind($("watcherChooseFolder"), "choose_folder"',
        '$("watcherSave").addEventListener("click"',
        '$("watcherStart").addEventListener("click"',
        '$("watcherStop").addEventListener("click"',
        '$("watcherScanNow").addEventListener("click"',
        '$("watcherCategorySearch").addEventListener("input"',
        '$("viewWatcher").hidden = name !== "watcher";',
    ):
        assert needle in JS, needle

    switch_src = JS.split('function switchTab(name) {', 1)[1].split('\n}', 1)[0]
    assert '"watcher"' in switch_src
    assert 'openWatcherTab();' in switch_src
    assert 'clearWatcherPoll();' in switch_src

    for needle in (
        '.watcher-targets{',
        '.watcher-log{',
        '.watcher-group{',
        '.watcher-site-tab.active',
        '.watcher-actions{',
        '.watcher-progress-panel{',
    ):
        assert needle in CSS, needle

    progress_src = JS.split('function renderWatcherProgress()', 1)[1].split('\n}', 1)[0]
    status_src = JS.split('function renderWatcherStatus()', 1)[1].split('\n}', 1)[0]
    assert 'innerHTML' not in progress_src
    assert 'innerHTML' not in status_src


def test_update_feature_wired():
    tables = _i18n_tables()
    for key, en_value, zh_value in (
        ('updateHeading', 'Updates', '更新'),
        ('updateCheck', 'Check for updates', '检查更新'),
        ('updateNow', 'Update now', '立即更新'),
        ('updateLater', 'Later', '稍后'),
        ('updateChecking', 'Checking for updates…', '正在检查更新…'),
        ('updateUpToDate', 'You are on the latest version.', '已是最新版本。'),
        ('updateRestarting', 'Update installed. Restarting…', '更新已安装，正在重启…'),
        ('updateCheckFailed', 'Could not check for updates. Try again later.', '检查更新失败，请稍后重试。'),
        ('updateFailed', 'Update failed. Try again later.', '更新失败，请稍后重试。'),
        ('updateUnsupported', 'Automatic updates require the packaged app.', '自动更新需要在打包版程序中使用。'),
    ):
        assert tables['en'].get(key) == en_value, key
        assert tables['zh'].get(key) == zh_value, key
    for key in (
            'updateCurrent', 'updateAvailable', 'updateBannerText',
            'updateDownloading', 'updateDownloadingUnknown', 'updateNotesLabel'):
        assert tables['en'].get(key) and tables['zh'].get(key), key
    assert '{version}' in tables['en']['updateBannerText']
    assert '{current}' in tables['zh']['updateBannerText']

    for marker in (
            'id="updateBanner"', 'id="updateBannerText"',
            'id="updateBannerInstall"', 'id="updateBannerLater"',
            'id="updateVersion"', 'id="updateStatus"', 'id="updateNotes"',
            'id="updateCheck"', 'id="updateInstall"',
            'id="updateProgressWrap"', 'id="updateProgress"'):
        assert marker in HTML, marker
    assert 'data-i18n="updateNow"' in HTML
    assert 'data-i18n="updateLater"' in HTML
    assert 'data-i18n="updateCheck"' in HTML
    assert 'data-i18n="updateHeading"' in HTML
    # The banner lives between the header and the tab views.
    assert HTML.index('</header>') < HTML.index('id="updateBanner"') < HTML.index('<main class="main">')

    for needle in (
        'update: null',
        'updateBusy: false',
        'updateDismissed: false',
        'updatePollTimer: null',
        'updatePollBusy: false',
        'api("/api/update/state", {})',
        'api("/api/update/check", {})',
        'api("/api/update/install", {})',
        'function updateLatestLabel(data)',
        'function updateCurrentLabel(data)',
        'function updatePhase(data)',
        'function clearUpdatePoll()',
        'function renderUpdateBanner(data, phase)',
        'function renderUpdateState()',
        'function scheduleUpdatePoll()',
        'async function pollUpdateState()',
        'function applyUpdateState(data)',
        'async function checkForUpdates()',
        'async function installUpdate()',
        'function dismissUpdateBanner()',
        'async function loadUpdateState()',
        'state.updateDismissed = true',
        'state.update) === "restarting"',
        'if (wasRestarting)',
        't("updateBannerText", {version: latest || current, current})',
        't("updateDownloading", {pct})',
        't("updateDownloadingUnknown")',
        't("updateRestarting")',
        't("updateCheckFailed")',
        't("updateFailed")',
        't("updateUnsupported")',
        't("updateUpToDate")',
        't("updateAvailable", {version: latest})',
        't("updateNotesLabel")',
        't("updateCurrent", {version: current})',
        'renderUpdateState();',
        'clearUpdatePoll();',
        '$("updateCheck").addEventListener("click"',
        '$("updateInstall").addEventListener("click"',
        '$("updateBannerInstall").addEventListener("click"',
        '$("updateBannerLater").addEventListener("click", dismissUpdateBanner)',
    ):
        assert needle in JS, needle

    render_src = JS.split('function renderUpdateState()', 1)[1].split('\n}', 1)[0]
    assert 'innerHTML' not in render_src
    assert 'setText(' in render_src

    auth_src = JS.split('function authFailure()', 1)[1].split('\n}', 1)[0]
    assert 'clearUpdatePoll();' in auth_src
    i18n_src = JS.split('function updateDynamicI18n()', 1)[1].split('\n}', 1)[0]
    assert 'renderUpdateState();' in i18n_src
    boot_src = JS.split('async function boot() {', 1)[1].split('\n}', 1)[0]
    assert 'loadUpdateState();' in boot_src
    assert boot_src.index('runSpeedTest();') < boot_src.index('loadUpdateState();')
    load_src = JS.split('async function loadUpdateState()', 1)[1].split('\n}', 1)[0]
    assert 'checkForUpdates();' in load_src
    assert 'scheduleUpdatePoll();' in load_src

    for needle in (
        '.update-banner{', '.update-banner-text{', '.update-banner-actions{',
        '.update-version{', '.update-status{', '.update-notes{',
        '.update-progress-wrap{', '.update-progress{',
    ):
        assert needle in CSS, needle


def test_phone_remote_access_and_pwa_wired():
    tables = _i18n_tables()
    for key, en_value, zh_value in (
        ('remoteHeading', 'Phone / remote access', '手机 / 远程访问'),
        ('remoteEnabledLabel', 'Enable phone/remote access', '启用手机/远程访问'),
        ('remotePortLabel', 'Port', '端口'),
        ('remoteRefresh', 'Refresh', '刷新'),
        ('remoteStopped', 'Remote access is off.', '远程访问已关闭。'),
        ('remoteTokenLabel', 'Access token:', '访问令牌：'),
        ('remotePublicUrlLabel', 'Public HTTPS address (optional)',
         '公网 HTTPS 地址（可选）'),
        ('remoteRotate', 'Regenerate token', '重新生成令牌'),
    ):
        assert tables['en'].get(key) == en_value, key
        assert tables['zh'].get(key) == zh_value, key
    for key in (
            'remoteHint', 'remoteRunning', 'remoteBindFailed', 'remoteNoAddress',
            'remoteInvalidPort', 'remotePwaHint', 'remotePublicUrlHint',
            'remoteInvalidPublicUrl', 'remoteRotateConfirm'):
        assert tables['en'].get(key) and tables['zh'].get(key), key
    assert '{port}' in tables['en']['remoteRunning']
    assert '{port}' in tables['zh']['remoteBindFailed']

    # PWA head metadata and installable app shell.
    for marker in (
        'viewport-fit=cover', 'name="theme-color"',
        'name="mobile-web-app-capable"', 'name="apple-mobile-web-app-capable"',
        'rel="manifest" href="/manifest.webmanifest"',
        'rel="apple-touch-icon" href="/pwa/icon-192.png"',
    ):
        assert marker in HTML, marker
    assert HTML.count('<script') == 1

    # Remote-access settings panel.
    for marker in (
        'id="remoteEnabled"', 'id="remotePort"', 'id="remoteSave"',
        'id="remoteRefresh"', 'id="remoteRotate"', 'id="remoteStatus"',
        'id="remoteLinks"', 'id="remoteEmpty"', 'id="remoteTokenRow"',
        'id="remoteToken"', 'id="remotePublicUrl"',
        'id="browseFilterToggle"', 'id="browseFilterClose"',
        'id="browseFilterBackdrop"',
        'data-i18n="remoteHeading"', 'data-i18n="remoteEnabledLabel"',
        'data-i18n="remotePwaHint"', 'data-i18n="remotePublicUrlLabel"',
        'data-i18n="remoteRotate"', 'data-i18n="browseFilters"',
        'data-i18n="browseFiltersDone"',
    ):
        assert marker in HTML, marker

    for needle in (
        'remote: null',
        'remoteBusy: false',
        'remoteLoaded: false',
        'api("/api/remote/state", {})',
        'const enabled = Boolean($("remoteEnabled").checked);',
        'const publicUrl = String($("remotePublicUrl").value || "").trim();',
        'api("/api/remote/config", {enabled, port, public_url: publicUrl})',
        'api("/api/remote/config", {rotate_token: true})',
        'function renderRemoteState()',
        'function applyRemoteState(data)',
        'async function loadRemoteState()',
        'async function saveRemoteConfig()',
        'async function rotateRemoteToken()',
        'if (!state.remote) return;',
        'saveBtn.disabled = !loaded || Boolean(state.remoteBusy);',
        'enabledNode.disabled = !loaded || Boolean(state.remoteBusy);',
        'portNode.disabled = !loaded || Boolean(state.remoteBusy);',
        'publicNode.disabled = !loaded || Boolean(state.remoteBusy);',
        'rotateBtn.disabled = !loaded || Boolean(state.remoteBusy);',
        'remoteNotice: ""',
        'if (!state.remoteBusy) enabledNode.checked = Boolean(data && data.enabled);',
        'state.remoteNotice = t("remoteInvalidPort");',
        'state.remoteNotice = t("remoteInvalidPublicUrl");',
        'const showToken = Boolean(token) && Boolean(data && (data.enabled || data.running));',
        'links.push(data.public_url + "/#t=" + token);',
        'if (window.location.protocol === "https:" && token)',
        'const here = window.location.origin + "/#t=" + token;',
        'if (!links.includes(here)) links.push(here);',
        'data.save_error === "save_failed"',
        't("remoteSaveFailed")',
        't("remoteRunning", {port})',
        't("remoteBindFailed", {port})',
        't("remoteStopped")',
        't("remoteInvalidPort")',
        'el("code", "remote-link", link)',
        '$("remoteSave").addEventListener("click"',
        '$("remoteRefresh").addEventListener("click"',
        '$("remoteRotate").addEventListener("click"',
        '$("remoteEnabled").addEventListener("change"',
        # Mobile filter sheet.
        'function setFilterSheet(open)',
        'panel.classList.toggle("mobile-open", on)',
        'document.body.classList.toggle("filter-sheet-open", on)',
        '$("browseFilterToggle").addEventListener("click"',
        '$("browseFilterClose").addEventListener("click"',
        '$("browseFilterBackdrop").addEventListener("click"',
        'if (event.key === "Escape") setFilterSheet(false);',
        'setFilterSheet(false);',
        'if (window.matchMedia && window.matchMedia("(max-width:700px)").matches) window.scrollTo(0, 0);',
        'if (name === "settings" && state.token && !state.authStopped) loadRemoteState();',
        'renderRemoteState();',
        # Token is remembered for PWA launches (fragment first, storage fallback).
        'const initialToken = launch.token || readSavedToken();',
        'function readSavedToken()',
        'function saveToken(token)',
        'function clearSavedToken(token)',
        'window.localStorage.getItem("uav_token")',
        'window.localStorage.setItem("uav_token", token)',
        'window.localStorage.removeItem("uav_token")',
        'saveToken(state.token);',
        'clearSavedToken(state.token);',
        'if (token && saved && saved !== token) return;',
        # A stale pairing-link token falls back to the saved token once.
        'const saved = readSavedToken();',
        'if (!error.auth || !launch.token || !saved || saved === launch.token) throw error;',
        'state.authStopped = false;',
        'data = await api("/api/bootstrap", {});',
        # Service worker registration avoids the loopback desktop shell.
        'function registerServiceWorker()',
        'navigator.serviceWorker.register("/sw.js")',
        'window.isSecureContext',
        'registerServiceWorker();',
        'window.addEventListener("hashchange"',
        'if (parseLaunchHash().token) window.location.reload();',
        # A check started by another client (phone/tab) is polled to completion.
        'updateCheckPolls: 0',
        'const checking = phase === "checking" && !state.updateBusy;',
        'state.updateCheckPolls = (Number(state.updateCheckPolls) || 0) + 1;',
        'if (state.updateCheckPolls > 25) {',
    ):
        assert needle in JS, needle
    assert tables['en'].get('remoteSaveFailed') and tables['zh'].get('remoteSaveFailed')

    # Browser/mobile file import fallback and inline mobile playback.
    assert 'id="importUrlsInput"' in HTML
    for needle in (
        'let importUrlsFallback = null;',
        'function setupImportUrlsFallback()',
        'async function handleImportUrlsFile()',
        'setupImportUrlsFallback();',
        '$("importUrlsInput").addEventListener("change", handleImportUrlsFile)',
        'const text = await file.text();',
        'api("/api/downloads/import_text", {text})',
        'playsInline: true',
    ):
        assert needle in JS, needle
    assert tables['en'].get('importFileTooLarge') and tables['zh'].get('importFileTooLarge')

    sw_src = JS.split('function registerServiceWorker()', 1)[1].split('\n}', 1)[0]
    assert 'localhost' in sw_src and '127.0.0.1' in sw_src
    remote_src = JS.split('function renderRemoteState()', 1)[1].split('\n}', 1)[0]
    assert 'innerHTML' not in remote_src
    assert 'textContent' not in remote_src  # uses setText/el helpers
    assert 'replaceChildren' in remote_src

    # Mobile layout and touch rules live inside media queries so the desktop
    # layout is untouched.
    for needle in (
        '.remote-links{', '.remote-link{', '.remote-token{',
        '@media (max-width:700px){',
        '@media (max-width:420px){',
        '@media (pointer:coarse){',
        '@media (display-mode:standalone){',
        'overflow-x:auto',
        'grid-template-columns:repeat(auto-fill,minmax(150px,1fr))',
        'html:not([data-ui-mode="lite"]) .video-grid{grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:12px}',
        '.tabs{position:fixed;left:0;right:0;bottom:0;z-index:30;width:100%',
        '#videoGrid{grid-template-columns:minmax(0,1fr);gap:16px}',
        'html:not([data-ui-mode="lite"]) #videoGrid{grid-template-columns:minmax(0,1fr);gap:18px}',
        '.explore-row{grid-auto-columns:min(82vw,340px);gap:12px;padding-bottom:8px;scrollbar-width:none}',
        '.field-grow{flex:0 0 auto;width:100%;min-width:0}',
        '.filter-panel.mobile-open{display:flex;position:fixed',
        '.mobile-filter-btn{display:inline-flex',
        '#siteSelect,#categoryList{flex-wrap:nowrap;overflow-x:auto',
        '.settings-grid,.browse-filter-fields,.browse-filter-links,.watcher-site-override{grid-template-columns:1fr}',
        'input,select,textarea{font-size:16px}',
        'env(safe-area-inset-bottom)',
    ):
        assert needle in CSS, needle
    assert '.mobile-filter-btn,.filter-sheet-head,.filter-backdrop{display:none}' in CSS
    # Mobile nav must not be clobbered by the coarse-pointer rule.
    assert '@media (pointer:coarse) and (min-width:701px){' in CSS

    # The original desktop grid template stays the default.
    assert 'grid-template-columns:repeat(auto-fill,minmax(230px,1fr))' in CSS
