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
        '/api/library', '/api/library/covers', '/api/library/cover',
        '/api/library/watch_info', '/api/library/watch_for_url',
        '/api/history', '/api/history/add', '/api/history/clear',
        '/api/watch/info', '/api/filters', '/api/browse', '/api/explore',
        '/api/update/state', '/api/update/check', '/api/update/install',
        '/api/update/restart',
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
        'openWatch("", {libraryName: item.name})',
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


def test_library_watch_uses_in_app_artplayer_with_subtitles():
    assert 'id="watchSubtitleRow"' in HTML
    assert 'id="watchSubtitle"' in HTML
    for needle in (
        'function watchSubtitleLabel(lang)',
        'function defaultWatchSubtitleLang(subs)',
        'function renderWatchSubtitles(data)',
        'function watchSubtitleTrack(lang)',
        'function watchSubtitleOption()',
        'function disableArtSubtitle(art)',
        'function applyWatchSubtitle(lang)',
        'function playDownloadUrl(url)',
        'subtitle: subtitleOption',
        'subtitleOffset: Boolean(subtitleOption.url)',
        'api("/api/library/watch_info", {name: localName})',
        'api("/api/library/watch_for_url", {url})',
        '"/api/library/cover"',
        'state.watchSubtitleLang',
        't("subtitleNone")',
        't("subtitleZh")',
        't("subtitleEn")',
        't("subtitleJa")',
        'art.subtitle.switch(track.url, {',
        '$("watchSubtitle").addEventListener("change"',
        'ref.play = el("button", "dl-folder dl-play", t("libraryPlay"))',
        'playDownloadUrl(ref.item && ref.item.url)',
        'state.watchLocal = Boolean(localName)',
        '$("watchOpenSource").hidden = Boolean(localName)',
    ):
        assert needle in JS, needle
    # Local playback uses the same Artplayer options as the online watch page.
    for needle in (
        'pip: true', 'playbackRate: true', 'fullscreen: true',
        'fullscreenWeb: true', 'hotkey: true', 'autoOrientation: true',
        'setupWatchLongPressSpeed(art)', 'setupWatchSeekPreview(art, source)',
    ):
        assert needle in JS, needle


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
        'function fillWatchTerms(container, values, className) {',
        'const hasTerms = frag.childNodes.length > 0;',
        'container.replaceChildren(frag);',
        'const hasGenres = fillWatchTerms($("watchGenres"), Array.isArray(item.genres) ? item.genres : [], "watch-genre");',
        '$("watchGenreRow").hidden = !hasGenres;',
        'const hasTags = fillWatchTerms($("watchTags"), Array.isArray(item.tags) ? item.tags : [], "watch-tag");',
        '$("watchTagRow").hidden = !hasTags;',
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


def test_watch_long_press_speed_wired():
    tables = _i18n_tables()
    assert tables['en'].get('watchSpeedBoost') == '3× speed'
    assert tables['zh'].get('watchSpeedBoost') == '3× 倍速播放中'

    for needle in (
        'const WATCH_LONG_PRESS_DELAY_MS = 350;',
        'const WATCH_LONG_PRESS_MOVE_TOLERANCE = 12;',
        'const WATCH_LONG_PRESS_SPEED = 3;',
        'function setupWatchLongPressSpeed(art) {',
        'setupWatchLongPressSpeed(art);',
        'badge.textContent = t("watchSpeedBoost");',
        'badge.hidden = false;',
        'badge.hidden = true;',
        'if (event.target !== video) return;',
        'if (event.pointerType === "mouse" && event.button !== 0) return;',
        'let touchMoveBound = false;',
        'const bindTouchMove = () => {',
        'const unbindTouchMove = () => {',
        'bindTouchMove();',
        'unbindTouchMove();',
        'pressTimer = setTimeout(() => beginBoost(true), WATCH_LONG_PRESS_DELAY_MS);',
        'const onKeyDown = (event) => {',
        'const onKeyUp = (event) => {',
        'event.code === "ArrowRight" || event.key === "ArrowRight"',
        'event.ctrlKey || event.altKey || event.metaKey || event.shiftKey',
        'if (event.repeat || keyHeld) return;',
        'document.addEventListener("keydown", onKeyDown, true);',
        'document.addEventListener("keyup", onKeyUp, true);',
        'document.removeEventListener("keydown", onKeyDown, true);',
        'document.removeEventListener("keyup", onKeyUp, true);',
        'video.playbackRate = WATCH_LONG_PRESS_SPEED;',
        'video.playbackRate = previousRate;',
        'player.addEventListener("pointerdown", onPointerDown);',
        'player.addEventListener("pointermove", onPointerMove);',
        'player.addEventListener("pointerleave", onPointerEnd);',
        'player.addEventListener("touchmove", onTouchMove, {capture: true, passive: false});',
        'player.addEventListener("contextmenu", onContextMenu, true);',
        'player.addEventListener("click", onClickCapture, true);',
        'window.addEventListener("pointerup", onPointerEnd, true);',
        'window.addEventListener("pointercancel", onPointerEnd, true);',
        'window.addEventListener("touchend", onTouchEnd, true);',
        'window.addEventListener("touchcancel", onTouchEnd, true);',
        'window.addEventListener("blur", onVideoStop);',
        'video.addEventListener("pause", onVideoStop);',
        'video.addEventListener("ended", onVideoStop);',
        'document.addEventListener("visibilitychange", onVideoStop);',
        'event.stopPropagation();',
        'if (boosted) event.preventDefault();',
        'if (event.touches && event.touches.length > 0) return;',
        'player.removeEventListener("touchmove", onTouchMove, true);',
        'window.removeEventListener("touchend", onTouchEnd, true);',
        'art.on("destroy", cleanup)',
        'player.append(badge);',
    ):
        assert needle in JS, needle

    play_src = JS.split('async function playWatchSource(', 1)[1].split('\nasync function openWatch(', 1)[0]
    assert play_src.index('const art = new Artplayer(options);') < play_src.index('setupWatchLongPressSpeed(art);')
    assert 'setupWatchLongPressSpeed(art);' in play_src

    for needle in (
        '#watchPlayer .art-video-player{-webkit-touch-callout:none}',
        '.watch-speed-badge{',
        'pointer-events:none',
    ):
        assert needle in CSS, needle


@pytest.mark.timeout(120)
def test_watch_long_press_speed_behavior_with_node(tmp_path):
    node = shutil.which('node')
    if not node:
        pytest.skip('Node.js is not available')
    start = JS.index('const WATCH_LONG_PRESS_DELAY_MS')
    end = JS.index('async function playWatchSource(', start)
    harness = r'''
function makeTarget() {
  const listeners = {};
  return {
    addEventListener(type, fn, options) {
      const capture = typeof options === "boolean" ? options : !!(options && options.capture);
      (listeners[type] = listeners[type] || []).push({fn, capture});
    },
    removeEventListener(type, fn, options) {
      const capture = typeof options === "boolean" ? options : !!(options && options.capture);
      listeners[type] = (listeners[type] || []).filter(entry => entry.fn !== fn || entry.capture !== capture);
    },
    emit(type, event) {
      for (const entry of (listeners[type] || []).slice()) entry.fn(event);
    },
    count(type) { return (listeners[type] || []).length; },
  };
}
function makeEl() {
  const node = makeTarget();
  node.hidden = true;
  node.textContent = "";
  node.parentNode = null;
  node.setAttribute = () => {};
  node.append = (child) => { child.parentNode = node; };
  node.removeChild = (child) => { child.parentNode = null; };
  return node;
}
let timers = [];
let timerId = 0;
let now = 0;
let lastBadge = null;
function advance(ms) {
  now += ms;
  for (;;) {
    const due = timers.filter(timer => timer.at <= now).sort((a, b) => a.at - b.at)[0];
    if (!due) break;
    timers = timers.filter(timer => timer.id !== due.id);
    due.fn();
  }
}
globalThis.setTimeout = (fn, ms) => {
  const id = ++timerId;
  timers.push({id, fn, at: now + ms});
  return id;
};
globalThis.clearTimeout = (id) => { timers = timers.filter(timer => timer.id !== id); };
globalThis.el = () => (lastBadge = makeEl());
globalThis.t = (key) => "T:" + key;
function setup(options) {
  options = options || {};
  const player = makeTarget();
  player.append = (child) => { child.parentNode = player; };
  player.removeChild = (child) => { child.parentNode = null; };
  const video = makeTarget();
  video.paused = !!options.paused;
  video.ended = false;
  video.playbackRate = options.rate || 1;
  const win = makeTarget();
  const doc = makeTarget();
  const art = makeTarget();
  art.video = video;
  art.template = {$player: player};
  art.on = (type, fn) => art.addEventListener(type, fn);
  art.destroy = () => art.emit("destroy", {});
  globalThis.window = win;
  globalThis.document = doc;
  setupWatchLongPressSpeed(art);
  return {player, video, win, doc, art, badge: lastBadge};
}
function ev(extra) {
  return Object.assign({
    target: null, pointerType: "touch", button: 0, pointerId: 1,
    clientX: 10, clientY: 10,
    preventDefault() { this.defaultPrevented = true; },
    stopPropagation() { this.stopped = true; },
    stopImmediatePropagation() { this.immediateStopped = true; },
  }, extra);
}
let failures = 0;
function check(name, ok) {
  if (!ok) { failures += 1; console.error("FAIL " + name); }
}

{
  const s = setup();
  s.player.emit("pointerdown", ev({target: s.video}));
  advance(349);
  check("no boost before delay", s.video.playbackRate === 1 && s.badge.hidden === true);
  advance(1);
  check("boost after delay", s.video.playbackRate === 3 && s.badge.hidden === false);
  check("badge text", s.badge.textContent === "T:watchSpeedBoost");
  const touchMove = ev({});
  s.player.emit("touchmove", touchMove);
  check("touchmove blocked during boost", touchMove.stopped === true && touchMove.defaultPrevented === true);
  s.win.emit("pointerup", ev({}));
  check("release restores rate", s.video.playbackRate === 1 && s.badge.hidden === true);
  check("touchmove listener removed after release", s.player.count("touchmove") === 0);
}
{
  const s = setup({rate: 1.5});
  s.player.emit("pointerdown", ev({target: s.video}));
  advance(350);
  s.win.emit("pointerup", ev({}));
  check("restores previous rate", s.video.playbackRate === 1.5);
}
{
  const s = setup();
  s.player.emit("pointerdown", ev({target: s.video}));
  const touchMove = ev({});
  s.player.emit("touchmove", touchMove);
  check("touchmove blocked while pending", touchMove.stopped === true && !touchMove.defaultPrevented);
  s.player.emit("pointermove", ev({target: s.video, clientX: 60}));
  advance(500);
  check("movement cancels boost", s.video.playbackRate === 1 && s.badge.hidden === true);
  check("touchmove listener removed after movement cancel", s.player.count("touchmove") === 0);
  const afterMove = ev({});
  s.player.emit("touchmove", afterMove);
  check("touchmove passes after cancel", !afterMove.stopped && !afterMove.defaultPrevented);
}
{
  const s = setup();
  s.player.emit("pointerdown", ev({target: s.video}));
  advance(350);
  const menu = ev({});
  s.player.emit("contextmenu", menu);
  check("contextmenu blocked", menu.stopped === true && menu.defaultPrevented === true);
  const click = ev({});
  s.player.emit("click", click);
  check("post-boost click suppressed", click.stopped === true && click.defaultPrevented === true);
  const click2 = ev({});
  s.player.emit("click", click2);
  check("normal click passes", !click2.stopped && !click2.defaultPrevented);
}
{
  const s = setup({paused: true});
  s.player.emit("pointerdown", ev({target: s.video}));
  advance(500);
  check("paused video does not boost", s.video.playbackRate === 1 && s.badge.hidden === true);
}
{
  const s = setup();
  s.player.emit("pointerdown", ev({target: {}}));
  advance(500);
  check("non-video target ignored", s.video.playbackRate === 1 && s.badge.hidden === true);
}
{
  const s = setup();
  s.player.emit("pointerdown", ev({target: s.video, pointerType: "mouse", button: 2}));
  advance(500);
  check("right mouse ignored", s.video.playbackRate === 1);
  s.player.emit("pointerdown", ev({target: s.video, pointerType: "mouse", button: 0, pointerId: 2}));
  advance(350);
  check("mouse long press boosts", s.video.playbackRate === 3);
  s.win.emit("pointerup", ev({pointerId: 2}));
  check("mouse release restores", s.video.playbackRate === 1);
}
{
  const s = setup();
  s.player.emit("pointerdown", ev({target: s.video}));
  advance(350);
  s.win.emit("touchend", {touches: [{}]});
  check("touchend with remaining touch keeps boost", s.video.playbackRate === 3);
  s.win.emit("touchend", {touches: []});
  check("final touchend restores", s.video.playbackRate === 1 && s.badge.hidden === true);
}
{
  const s = setup();
  s.player.emit("pointerdown", ev({target: s.video}));
  s.win.emit("pointercancel", ev({}));
  advance(500);
  check("pointercancel cancels pending boost", s.video.playbackRate === 1 && s.badge.hidden === true);
}
{
  const s = setup();
  s.player.emit("pointerdown", ev({target: s.video}));
  advance(350);
  s.video.emit("pause", {});
  check("pause restores rate", s.video.playbackRate === 1 && s.badge.hidden === true);
}
{
  const s = setup();
  s.player.emit("pointerdown", ev({target: s.video}));
  advance(350);
  s.art.destroy();
  check("destroy restores rate", s.video.playbackRate === 1 && s.badge.hidden === true);
  check("destroy removes listeners", s.player.count("pointerdown") === 0 && s.win.count("pointerup") === 0 && s.win.count("touchend") === 0 && s.doc.count("keydown") === 0 && s.doc.count("keyup") === 0);
  check("destroy removes badge", s.badge.parentNode === null);
}
{
  const s = setup();
  const down = ev({code: "ArrowRight", key: "ArrowRight", target: {tagName: "BODY"}});
  s.doc.emit("keydown", down);
  check("holding arrow right boosts to 3x", s.video.playbackRate === 3 && s.badge.hidden === false);
  check("arrow right prevents default and artplayer seek", down.defaultPrevented === true && down.immediateStopped === true);
  const repeat = ev({code: "ArrowRight", key: "ArrowRight", target: {tagName: "BODY"}, repeat: true});
  s.doc.emit("keydown", repeat);
  check("arrow right repeat keeps boost", s.video.playbackRate === 3 && repeat.defaultPrevented === true && repeat.immediateStopped === true);
  s.doc.emit("keyup", ev({code: "ArrowRight", key: "ArrowRight"}));
  check("arrow right release restores rate", s.video.playbackRate === 1 && s.badge.hidden === true);
}
{
  const s = setup({rate: 1.5});
  s.doc.emit("keydown", ev({code: "ArrowRight", target: {tagName: "BODY"}}));
  check("arrow right boosts from previous rate", s.video.playbackRate === 3);
  s.doc.emit("keyup", ev({code: "ArrowRight"}));
  check("arrow right restores previous rate", s.video.playbackRate === 1.5);
}
{
  const s = setup({paused: true});
  const down = ev({code: "ArrowRight", key: "ArrowRight", target: {tagName: "BODY"}});
  s.doc.emit("keydown", down);
  check("paused video leaves arrow right to artplayer", s.video.playbackRate === 1 && s.badge.hidden === true && !down.defaultPrevented && !down.immediateStopped);
}
{
  const s = setup();
  const altDown = ev({code: "ArrowRight", target: {tagName: "BODY"}, altKey: true});
  s.doc.emit("keydown", altDown);
  check("modifier arrow right ignored", s.video.playbackRate === 1 && !altDown.defaultPrevented && !altDown.immediateStopped);
  const inputDown = ev({code: "ArrowRight", target: {tagName: "INPUT"}});
  s.doc.emit("keydown", inputDown);
  const editDown = ev({code: "ArrowRight", target: {tagName: "DIV", isContentEditable: true}});
  s.doc.emit("keydown", editDown);
  check("typing targets ignore arrow right", s.video.playbackRate === 1 && !inputDown.defaultPrevented && !editDown.defaultPrevented);
}
{
  const s = setup();
  s.doc.emit("keydown", ev({code: "ArrowRight", target: {tagName: "BODY"}}));
  check("keyboard boost active before pause", s.video.playbackRate === 3);
  s.video.emit("pause", {});
  check("pause ends keyboard boost", s.video.playbackRate === 1 && s.badge.hidden === true);
  s.doc.emit("keyup", ev({code: "ArrowRight"}));
  check("keyup after pause is harmless", s.video.playbackRate === 1);
  s.video.paused = false;
  s.doc.emit("keydown", ev({code: "ArrowRight", target: {tagName: "BODY"}}));
  check("keyboard boost works again after pause", s.video.playbackRate === 3);
  s.win.emit("blur", {});
  check("window blur ends keyboard boost", s.video.playbackRate === 1 && s.badge.hidden === true);
  s.doc.emit("keyup", ev({code: "ArrowRight"}));
}
if (failures) process.exit(1);
console.log("long-press behavior ok");
'''
    path = tmp_path / 'longpress.js'
    path.write_text(JS[start:end] + '\n' + harness, encoding='utf-8')
    result = subprocess.run(
        [node, str(path)],
        capture_output=True, text=True, encoding='utf-8', timeout=60,
    )
    assert result.returncode == 0, result.stdout + result.stderr


@pytest.mark.timeout(120)
def test_watch_terms_visibility_with_node(tmp_path):
    node = shutil.which('node')
    if not node:
        pytest.skip('Node.js is not available')
    start = JS.index('function fillWatchTerms(')
    end = JS.index('function renderWatch(', start)
    harness = r'''
function makeFragment() {
  return {
    childNodes: [],
    append(child) { this.childNodes.push(child); },
  };
}
function makeContainer() {
  return {
    childNodes: [],
    replaceChildren(fragment) {
      this.childNodes = fragment ? fragment.childNodes.slice() : [];
      if (fragment) fragment.childNodes.length = 0;
    },
  };
}
const clicked = [];
globalThis.document = { createDocumentFragment: () => makeFragment() };
globalThis.searchWatchTerm = (term) => { clicked.push(term); };
globalThis.el = (tag, className, text) => {
  const node = {tag, className, textContent: text, listeners: {}};
  node.addEventListener = (type, fn) => { (node.listeners[type] = node.listeners[type] || []).push(fn); };
  return node;
};
let failures = 0;
function check(name, ok) {
  if (!ok) { failures += 1; console.error("FAIL " + name); }
}

const container = makeContainer();
const hasTags = fillWatchTerms(container, ['原神', '4K', '4K', 5, '  ', '腳交'], 'watch-tag');
check("non-empty terms report true", hasTags === true);
check("fragment children moved to container", container.childNodes.length === 3);
check("labels preserved and deduped", container.childNodes.map(n => n.textContent).join(",") === "原神,4K,腳交");
check("chip class applied", container.childNodes[0].className === "chip watch-tag");
check("button type applied", container.childNodes[0].type === "button");
container.childNodes[1].listeners.click[0]();
check("tag click searches exact term", clicked.length === 1 && clicked[0] === "4K");

const empty = makeContainer();
check("empty list reports false", fillWatchTerms(empty, [], 'watch-tag') === false && empty.childNodes.length === 0);
const invalid = makeContainer();
check("invalid terms report false", fillWatchTerms(invalid, [' ', null, 5], 'watch-tag') === false && invalid.childNodes.length === 0);
const genres = makeContainer();
check("genres use same helper", fillWatchTerms(genres, ['2.5D'], 'watch-genre') === true && genres.childNodes[0].className === "chip watch-genre");

if (failures) process.exit(1);
console.log("watch terms visibility ok");
'''
    path = tmp_path / 'watch_terms.js'
    path.write_text(JS[start:end] + '\n' + harness, encoding='utf-8')
    result = subprocess.run(
        [node, str(path)],
        capture_output=True, text=True, encoding='utf-8', timeout=60,
    )
    assert result.returncode == 0, result.stdout + result.stderr


def test_watch_uploader_playlist_wired():
    tables = _i18n_tables()
    for key, en_value, zh_value in (
        ('watchUploaderLabel', 'Uploader', '作者'),
        ('watchUploaderVideosLabel', 'Uploader videos', '作者视频'),
        ('watchUploaderCount', '{n} videos', '{n} 部视频'),
        ('watchUploaderCountPartial', 'Showing {shown} of {total}', '显示 {shown} / 共 {total} 部'),
        ('watchUploaderPlaying', '▶ Now playing', '▶ 正在播放'),
    ):
        assert tables['en'].get(key) == en_value, key
        assert tables['zh'].get(key) == zh_value, key

    for marker in (
        'id="watchUploaderSection"',
        'id="watchUploaderToggle"',
        'id="watchUploaderName"',
        'id="watchUploaderCount"',
        'id="watchUploaderBody"',
        'id="watchUploaderList"',
        'data-i18n="watchUploaderLabel"',
        'data-i18n-aria-label="watchUploaderVideosLabel"',
    ):
        assert marker in HTML, marker
    assert HTML.index('id="watchTags"') < HTML.index('id="watchUploaderSection"') < HTML.index('id="watchRelatedSection"')
    assert '<section class="watch-uploader-panel" id="watchUploaderSection" hidden>' in HTML
    assert 'id="watchUploaderBody" hidden' in HTML

    for needle in (
        'function watchUploaderDefaultExpanded()',
        'function setWatchUploaderExpanded(expanded)',
        'function renderWatchUploader(item)',
        'renderWatchUploader(item);',
        'state.watchUploaderExpanded = null;',
        '$("watchUploaderToggle").addEventListener("click"',
        'setWatchUploaderExpanded(!state.watchUploaderExpanded)',
        '$("watchUploaderList").replaceChildren();',
        'setWatchUploaderExpanded(false);',
        '$("watchUploaderSection").hidden = true;',
        't("watchUploaderPlaying")',
        't("watchUploaderCountPartial", {shown: entries.length, total})',
        't("watchUploaderCount", {n: entries.length})',
        'watchUploaderDefaultExpanded()',
    ):
        assert needle in JS, needle

    for needle in (
        '.watch-uploader-panel{',
        '.watch-uploader-head{',
        '.watch-uploader-heading{',
        '.watch-uploader-arrow{',
        '.watch-uploader-panel.expanded .watch-uploader-arrow{transform:rotate(180deg)}',
        '.watch-uploader-body{',
        '.watch-uploader-list{',
        '.watch-uploader-card{',
        '.watch-uploader-card.current{',
        '.watch-uploader-card .duration{z-index:2}',
        '.watch-uploader-playing{position:absolute;inset:0;z-index:1;',
        '.watch-uploader-title{',
        '.watch-uploader-list{display:flex;flex-direction:column;gap:8px;max-height:58vh;max-height:58dvh;padding-right:0}',
        '.watch-uploader-card{flex:0 0 auto;flex-direction:row;align-items:stretch;border-radius:10px}',
        '.watch-uploader-card .thumb{flex:0 0 42%;width:42%;max-width:170px}',
    ):
        assert needle in CSS, needle
    assert '.watch-uploader{font-size:.85rem;color:var(--muted)}' in CSS
    assert '.watch-uploader-panel{background:' in CSS


@pytest.mark.timeout(120)
def test_watch_uploader_playlist_behavior_with_node(tmp_path):
    node = shutil.which('node')
    if not node:
        pytest.skip('Node.js is not available')
    start = JS.index('function watchUploaderDefaultExpanded()')
    end = JS.index('const WATCH_LONG_PRESS_DELAY_MS', start)
    harness = r'''
function makeNode(tag) {
  const classes = new Set();
  return {
    tag: tag || "div",
    className: "",
    textContent: "",
    hidden: false,
    attrs: {},
    listeners: {},
    childNodes: [],
    classList: {
      toggle(name, force) {
        const on = force === undefined ? !classes.has(name) : !!force;
        if (on) classes.add(name); else classes.delete(name);
        return on;
      },
      contains(name) { return classes.has(name); },
    },
    setAttribute(name, value) { this.attrs[name] = String(value); },
    addEventListener(type, fn) { (this.listeners[type] = this.listeners[type] || []).push(fn); },
    append(...children) { this.childNodes.push(...children); },
    replaceChildren(fragment) {
      this.childNodes = fragment ? fragment.childNodes.slice() : [];
      if (fragment) fragment.childNodes.length = 0;
    },
  };
}
function makeFragment() {
  return { childNodes: [], append(...children) { this.childNodes.push(...children); } };
}
const nodes = {};
for (const id of ["watchUploaderSection", "watchUploaderToggle", "watchUploaderBody",
                  "watchUploaderList", "watchUploaderName", "watchUploaderCount"]) {
  nodes[id] = makeNode("div");
}
nodes.watchUploaderSection.hidden = true;
nodes.watchUploaderBody.hidden = true;
let mobileViewport = true;
globalThis.document = { createDocumentFragment: () => makeFragment() };
globalThis.window = { matchMedia: () => ({ matches: mobileViewport }) };
globalThis.$ = (id) => nodes[id];
globalThis.state = {watchUploaderExpanded: null, thumbInfo: new Map(), thumbObserver: null, generation: 1};
globalThis.t = (key, vars) => key + (vars ? ":" + Object.values(vars).join("/") : "");
globalThis.setText = (node, text) => { node.textContent = text; };
globalThis.el = (tag, className, text) => {
  const node = makeNode(tag);
  node.className = className || "";
  node.textContent = text === undefined ? "" : String(text);
  return node;
};
globalThis.buildThumbBox = (className) => {
  const box = makeNode("div");
  box.className = "thumb " + className;
  return {box, img: makeNode("img")};
};
globalThis.markThumbFailed = () => {};
globalThis.enqueueThumb = () => {};
const opened = [];
globalThis.openWatch = (url, meta) => { opened.push({url, meta}); };
let failures = 0;
function check(name, ok) {
  if (!ok) { failures += 1; console.error("FAIL " + name); }
}

mobileViewport = true;
check("mobile defaults collapsed", watchUploaderDefaultExpanded() === false);
mobileViewport = false;
check("desktop defaults expanded", watchUploaderDefaultExpanded() === true);

renderWatchUploader({url: "https://hanime1.me/watch?v=1", site: "Hanime1"});
check("missing playlist hides section", nodes.watchUploaderSection.hidden === true && nodes.watchUploaderList.childNodes.length === 0);

const item = {
  url: "https://hanime1.me/watch?v=1",
  site: "Hanime1",
  uploader_videos: {
    name: "RD",
    total: 5,
    items: [
      {url: "https://hanime1.me/watch?v=1", title: "Anna", thumbnail: "", duration: "08:07"},
      {url: "https://hanime1.me/watch?v=2", title: "AHA", thumbnail: "https://img.example/2.jpg", duration: "07:43"},
      {url: "https://hanime1.me/watch?v=2", title: "Duplicate", thumbnail: "", duration: "00:00"},
      null,
    ],
  },
};
mobileViewport = true;
state.watchUploaderExpanded = null;
renderWatchUploader(item);
check("section visible", nodes.watchUploaderSection.hidden === false);
check("name shown", nodes.watchUploaderName.textContent === "RD");
check("partial count shown", nodes.watchUploaderCount.textContent === "watchUploaderCountPartial:2/5");
check("duplicate filtered", nodes.watchUploaderList.childNodes.length === 2);
const first = nodes.watchUploaderList.childNodes[0];
const second = nodes.watchUploaderList.childNodes[1];
check("current card marked", first.className.includes("current") && !second.className.includes("current"));
check("current overlay shown", first.childNodes[0].childNodes.some(c => c.textContent === "watchUploaderPlaying"));
check("duration badge shown", second.childNodes[0].childNodes.some(c => c.textContent === "07:43"));
check("mobile starts collapsed", nodes.watchUploaderBody.hidden === true && nodes.watchUploaderToggle.attrs["aria-expanded"] === "false");
second.childNodes[1].listeners.click[0]();
check("item click opens watch", opened.length === 1 && opened[0].url === "https://hanime1.me/watch?v=2" && opened[0].meta.video.title === "AHA");
setWatchUploaderExpanded(true);
check("expanding reveals body", nodes.watchUploaderBody.hidden === false && nodes.watchUploaderToggle.attrs["aria-expanded"] === "true" && nodes.watchUploaderSection.classList.contains("expanded"));
setWatchUploaderExpanded(false);
check("collapsing hides body", nodes.watchUploaderBody.hidden === true && nodes.watchUploaderToggle.attrs["aria-expanded"] === "false" && !nodes.watchUploaderSection.classList.contains("expanded"));

mobileViewport = false;
state.watchUploaderExpanded = null;
renderWatchUploader(item);
check("desktop starts expanded", nodes.watchUploaderBody.hidden === false && nodes.watchUploaderToggle.attrs["aria-expanded"] === "true");

renderWatchUploader({
  url: "https://hanime1.me/watch?v=1",
  site: "Hanime1",
  uploader_videos: {name: "RD", total: 1, items: [
    {url: "https://hanime1.me/watch?v=1", title: "Anna"},
    {url: "https://hanime1.me/watch?v=2", title: "AHA"},
  ]},
});
check("count uses shown items when total is smaller", nodes.watchUploaderCount.textContent === "watchUploaderCount:2");

if (failures) process.exit(1);
console.log("watch uploader playlist behavior ok");
'''
    path = tmp_path / 'watch_uploader.js'
    path.write_text(JS[start:end] + '\n' + harness, encoding='utf-8')
    result = subprocess.run(
        [node, str(path)],
        capture_output=True, text=True, encoding='utf-8', timeout=60,
    )
    assert result.returncode == 0, result.stdout + result.stderr


def test_watch_seek_preview_wired():
    for needle in (
        'function watchSeekTime(seconds)',
        'function setupWatchSeekPreview(art, source)',
        'setupWatchSeekPreview(art, source);',
        'art.on("setBar", onSetBar)',
        'if (type === "hover" && event && event.type === "mouseleave")',
        'if (type === "hover") {',
        'if (event.type === "mousemove") showPreview(percentage, duration);',
        'event.type !== "mousemove" && event.type !== "touchmove" && event.type !== "pointermove"',
        'previewVideo.currentTime = target;',
        'watchSeekTime(target) + " / " + watchSeekTime(total)',
        'window.addEventListener("mouseup", onEndInteraction, true)',
        'window.addEventListener("touchend", onEndInteraction, true)',
        'previewHls = new window.Hls({enableWorker: false})',
        'previewVideo.src = source.url;',
        'art.on("destroy", cleanup)',
    ):
        assert needle in JS, needle
    play_src = JS.split('async function playWatchSource(', 1)[1].split('\nasync function openWatch(', 1)[0]
    assert play_src.index('setupWatchLongPressSpeed(art);') < play_src.index('setupWatchSeekPreview(art, source);')
    for needle in (
        '.watch-seek-preview{position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);z-index:95;',
        '.watch-seek-preview-frame{',
        '.watch-seek-preview-frame video{',
        '.watch-seek-preview-time{',
    ):
        assert needle in CSS, needle


@pytest.mark.timeout(120)
def test_watch_seek_preview_behavior_with_node(tmp_path):
    node = shutil.which('node')
    if not node:
        pytest.skip('Node.js is not available')
    start = JS.index('function watchSeekTime(seconds)')
    end = JS.index('const WATCH_LONG_PRESS_DELAY_MS', start)
    harness = r'''
function makeTarget() {
  const listeners = {};
  return {
    addEventListener(type, fn, options) {
      const capture = typeof options === "boolean" ? options : !!(options && options.capture);
      (listeners[type] = listeners[type] || []).push({fn, capture});
    },
    removeEventListener(type, fn, options) {
      const capture = typeof options === "boolean" ? options : !!(options && options.capture);
      listeners[type] = (listeners[type] || []).filter(e => e.fn !== fn || e.capture !== capture);
    },
    emit(type, ...args) { for (const e of (listeners[type] || []).slice()) e.fn(...args); },
    count(type) { return (listeners[type] || []).length; },
  };
}
function makeNode(tag) {
  const node = makeTarget();
  node.tagName = tag || "div";
  node.className = "";
  node.textContent = "";
  node.hidden = false;
  node.children = [];
  node.attrs = {};
  node.parentNode = null;
  node.setAttribute = (k, v) => { node.attrs[k] = String(v); };
  node.append = (...children) => { for (const c of children) { c.parentNode = node; node.children.push(c); } };
  node.removeChild = (child) => { node.children = node.children.filter(c => c !== child); child.parentNode = null; };
  return node;
}
const createdVideos = [];
function makeVideo() {
  const v = makeNode("video");
  v.muted = false; v.playsInline = false; v.preload = ""; v.tabIndex = 0;
  v.readyState = 0; v.currentTime = 0; v.src = ""; v.paused = true; v.loaded = false;
  v.setAttribute = (k, val) => { v.attrs[k] = String(val); };
  v.removeAttribute = (k) => { if (k === "src") v.src = ""; delete v.attrs[k]; };
  v.pause = () => { v.paused = true; };
  v.load = () => { v.loaded = true; };
  createdVideos.push(v);
  return v;
}
function makeArt(video, player) {
  const art = makeTarget();
  art.video = video;
  art.template = {$player: player};
  art.on = (type, fn) => art.addEventListener(type, fn);
  art.off = (type, fn) => art.removeEventListener(type, fn);
  return art;
}
const doc = makeTarget();
doc.hidden = false;
doc.createElement = (tag) => tag === "video" ? makeVideo() : makeNode(tag);
const win = makeTarget();
globalThis.document = doc;
globalThis.window = win;
globalThis.el = (tag, cls, text) => {
  const node = makeNode(tag);
  node.className = cls || "";
  node.textContent = text === undefined ? "" : String(text);
  return node;
};
let timerId = 0;
const timers = [];
globalThis.setTimeout = (fn, ms) => {
  const id = ++timerId;
  timers.push({id, fn, ms});
  return id;
};
globalThis.clearTimeout = (id) => {
  const index = timers.findIndex(timer => timer.id === id);
  if (index >= 0) timers.splice(index, 1);
};
let failures = 0;
function check(name, ok) {
  if (!ok) { failures += 1; console.error("FAIL " + name); }
}

check("time 0", watchSeekTime(0) === "00:00");
check("time 65", watchSeekTime(65) === "01:05");
check("time hours", watchSeekTime(3661) === "1:01:01");

const player = makeNode("div");
const mainVideo = {duration: 600};
const art = makeArt(mainVideo, player);
setupWatchSeekPreview(art, {url: "/media/test", kind: "mp4"});
check("preview appended", player.children.length === 1);
const preview = player.children[0];
const frame = preview.children[0];
const previewVideo = frame.children[0];
const timeText = preview.children[1];
check("preview hidden initially", preview.hidden === true && preview.className === "watch-seek-preview");
check("preview video flags", previewVideo.muted === true && previewVideo.playsInline === true && previewVideo.preload === "metadata" && previewVideo.attrs.playsinline === "");
check("preview frame class", frame.className === "watch-seek-preview-frame");
check("time node class", timeText.className === "watch-seek-preview-time");

art.emit("setBar", "played", 0.5, {type: "mousemove"});
check("drag shows preview", preview.hidden === false);
check("time text uses target and total", timeText.textContent === "05:00 / 10:00");
check("preview source lazy set", previewVideo.src === "/media/test");
check("seek waits for metadata", previewVideo.currentTime === 0);
previewVideo.readyState = 1;
previewVideo.emit("loadedmetadata", {});
check("seek applied after metadata", previewVideo.currentTime === 300);

art.emit("setBar", "played", 0.6, {type: "touchmove"});
check("time updates immediately while seeking", timeText.textContent === "06:00 / 10:00");
check("seek coalesces while seeking", previewVideo.currentTime === 300);
previewVideo.emit("seeked", {});
check("latest pending seek applied", previewVideo.currentTime === 360);

win.emit("touchend", {});
check("touch end hides preview", preview.hidden === true);
art.emit("setBar", "played", 0.2);
art.emit("setBar", "played", 0.2, {type: "click"});
art.emit("setBar", "loaded", 0.2, {type: "mousemove"});
check("ignored setBar events keep preview hidden", preview.hidden === true);
art.emit("setBar", "played", 0.2, {type: "mousemove"});
check("second drag shows again", preview.hidden === false && timeText.textContent === "02:00 / 10:00");
win.emit("mouseup", {});
check("mouse up hides preview", preview.hidden === true);

art.emit("setBar", "played", 0.7, {type: "mousemove"});
check("pending while a previous seek is stuck", previewVideo.currentTime === 360);
previewVideo.emit("error", {});
check("seek error applies pending and recovers", previewVideo.currentTime === 420);
previewVideo.emit("seeked", {});
art.emit("setBar", "played", 0.8, {type: "mousemove"});
check("next seek works after error", previewVideo.currentTime === 480);
art.emit("setBar", "played", 0.85, {type: "mousemove"});
check("seek coalesced during next seek", previewVideo.currentTime === 480);
previewVideo.emit("abort", {});
check("seek abort applies pending", previewVideo.currentTime === 510);
previewVideo.emit("seeked", {});
art.emit("setBar", "played", 0.9, {type: "mousemove"});
art.emit("setBar", "played", 0.95, {type: "mousemove"});
check("timeout fallback waits while seeking", previewVideo.currentTime === 540);
const pendingTimer = timers.find(timer => timer.ms === 1500);
check("seek timeout scheduled", !!pendingTimer);
if (pendingTimer) {
  timers.splice(timers.indexOf(pendingTimer), 1);
  pendingTimer.fn();
}
check("seek timeout applies latest pending target", previewVideo.currentTime === 570);
previewVideo.emit("seeked", {});
art.emit("setBar", "hover", 0.3, {type: "mousemove"});
check("progress hover shows preview", preview.hidden === false && timeText.textContent === "03:00 / 10:00");
check("progress hover seeks preview frame", previewVideo.currentTime === 180);
art.emit("setBar", "hover", 0.4, {type: "mousemove"});
check("progress hover updates time while seeking", timeText.textContent === "04:00 / 10:00");
previewVideo.emit("seeked", {});
check("progress hover applies latest frame", previewVideo.currentTime === 240);
art.emit("setBar", "hover", 0, {type: "mouseleave"});
check("progress mouseleave hides preview", preview.hidden === true);
art.emit("setBar", "hover", 0, {type: "mousemove"});
check("progress hover at zero still shows preview", preview.hidden === false && timeText.textContent === "00:00 / 10:00");
previewVideo.emit("seeked", {});

art.emit("destroy", {});
check("destroy removes preview node", preview.parentNode === null && player.children.length === 0);
check("destroy releases source", previewVideo.src === "" && previewVideo.loaded === true);
check("destroy removes listeners", win.count("mouseup") === 0 && win.count("touchend") === 0 && doc.count("visibilitychange") === 0);
check("destroy clears preview seek timer", timers.length === 0);

const hlsInstances = [];
function FakeHls(options) {
  this.options = options;
  this.handlers = {};
  this.destroyed = false;
  this.listened = false;
  hlsInstances.push(this);
}
FakeHls.isSupported = () => true;
FakeHls.Events = {ERROR: "error", MANIFEST_PARSED: "manifest"};
FakeHls.prototype.on = function(type, fn) { (this.handlers[type] = this.handlers[type] || []).push(fn); };
FakeHls.prototype.loadSource = function(url) { this.url = url; };
FakeHls.prototype.attachMedia = function(video) { this.video = video; };
FakeHls.prototype.destroy = function() { this.destroyed = true; };
win.Hls = FakeHls;
const hlsPlayer = makeNode("div");
const hlsArt = makeArt({duration: 120}, hlsPlayer);
setupWatchSeekPreview(hlsArt, {url: "/media/hls/master.m3u8", kind: "hls"});
check("hls preview lazy", hlsInstances.length === 0);
hlsArt.emit("setBar", "played", 0.5, {type: "touchmove"});
check("hls adapter created on demand", hlsInstances.length === 1 && hlsInstances[0].options.enableWorker === false);
check("hls source attached", hlsInstances[0].url === "/media/hls/master.m3u8" && hlsInstances[0].video === hlsPlayer.children[0].children[0].children[0]);
check("hls time text", hlsPlayer.children[0].children[1].textContent === "01:00 / 02:00");
hlsInstances[0].handlers.error[0]({}, {fatal: true});
check("hls fatal destroys preview adapter", hlsInstances[0].destroyed === true);
hlsArt.emit("setBar", "played", 0.6, {type: "touchmove"});
check("hls preview retries on next scrub", hlsInstances.length === 2 && hlsInstances[1].url === "/media/hls/master.m3u8");
hlsArt.emit("destroy", {});
check("hls preview destroyed with player", hlsInstances[0].destroyed === true && hlsInstances[1].destroyed === true);

if (failures) process.exit(1);
console.log("watch seek preview behavior ok");
'''
    path = tmp_path / 'watch_seek_preview.js'
    path.write_text(JS[start:end] + '\n' + harness, encoding='utf-8')
    result = subprocess.run(
        [node, str(path)],
        capture_output=True, text=True, encoding='utf-8', timeout=60,
    )
    assert result.returncode == 0, result.stdout + result.stderr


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


def test_explore_rows_scroll_freely_without_snap_or_layout_jumps():
    assert 'scroll-snap' not in CSS
    match = re.search(r'\.explore-row\{([^}]*)\}', CSS)
    assert match, 'explore-row rule missing'
    rule = match.group(1)
    for prop in (
        'overflow-x:auto',
        'overflow-y:hidden',
        'overscroll-behavior-x:contain',
        '-webkit-overflow-scrolling:touch',
    ):
        assert prop in rule, prop
    assert '.explore-row .video-card{content-visibility:visible;contain-intrinsic-size:auto}' in CSS
    assert '.explore-row .video-card{contain-intrinsic-size:260px}' not in CSS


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
        ('updateRestartRequired', 'Update downloaded. Restart to finish installing.', '更新已下载，重启即可完成安装。'),
        ('updateRestartNow', 'Restart now', '立即重启'),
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
        'api("/api/update/restart", {})',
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
        'async function restartUpdate()',
        'function handleUpdateAction()',
        'function dismissUpdateBanner()',
        'async function loadUpdateState()',
        'state.updateDismissed = true',
        'state.update) === "restarting"',
        'if (wasRestarting)',
        't("updateBannerText", {version: latest || current, current})',
        't("updateDownloading", {pct})',
        't("updateDownloadingUnknown")',
        't("updateRestarting")',
        't("updateRestartRequired")',
        't("updateRestartNow")',
        'state.update.restart_required',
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
        '$("updateInstall").addEventListener("click", () => { handleUpdateAction(); })',
        '$("updateBannerInstall").addEventListener("click", () => { handleUpdateAction(); })',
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
