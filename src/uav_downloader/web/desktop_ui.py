"""Desktop single-page app assets for the pywebview shell. User content is always rendered as text."""
from __future__ import annotations

from .artplayer_js import ARTPLAYER_CSS

HTML = r'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><meta name="color-scheme" content="dark"><meta name="theme-color" content="#0f1419"><meta name="mobile-web-app-capable" content="yes"><meta name="apple-mobile-web-app-capable" content="yes"><meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
<title>UAV Downloader</title><link rel="manifest" href="/manifest.webmanifest"><link rel="apple-touch-icon" href="/pwa/icon-192.png"><link rel="stylesheet" href="/app.css"><script src="/app.js" defer></script></head>
<body>
<div id="authBanner" class="banner" role="alert" hidden><span id="authMessage" data-i18n="authError">Session expired. Please reopen the app.</span></div>
<div id="app" hidden>
<header class="app-header"><div class="header-inner">
<h1 class="product"><span class="product-mark" aria-hidden="true">UAV</span>UAV Downloader</h1>
<div class="header-controls">
<nav class="tabs" role="tablist" aria-label="Sections" data-i18n-aria-label="tabsLabel">
<button type="button" class="tab-btn active" role="tab" id="tabBrowse" data-tab="browse" aria-controls="viewBrowse" aria-selected="true" data-i18n="tabBrowse">Browse</button>
<button type="button" class="tab-btn" role="tab" id="tabDownloads" data-tab="downloads" aria-controls="viewDownloads" aria-selected="false" data-i18n="tabDownloads">Downloads</button>
<button type="button" class="tab-btn" role="tab" id="tabLibrary" data-tab="library" aria-controls="viewLibrary" aria-selected="false" data-i18n="tabLibrary">Library</button>
<button type="button" class="tab-btn" role="tab" id="tabHistory" data-tab="history" aria-controls="viewHistory" aria-selected="false" data-i18n="tabHistory">History</button>
<button type="button" class="tab-btn" role="tab" id="tabWatcher" data-tab="watcher" aria-controls="viewWatcher" aria-selected="false" data-i18n="tabWatcher">Watcher</button>
<button type="button" class="tab-btn" role="tab" id="tabSettings" data-tab="settings" aria-controls="viewSettings" aria-selected="false" data-i18n="tabSettings">Settings</button>
</nav>
<button type="button" id="uiModeToggle" class="mode-toggle" aria-pressed="false" data-i18n="lowTrafficMode">Low-traffic mode</button>
</div>
</div></header>
<div id="updateBanner" class="update-banner" role="status" aria-live="polite" hidden><span id="updateBannerText" class="update-banner-text"></span><div class="update-banner-actions"><button type="button" id="updateBannerInstall" class="primary" data-i18n="updateNow">Update now</button><button type="button" id="updateBannerLater" data-i18n="updateLater">Later</button></div></div>
<main class="main">
<section id="viewBrowse" class="view" role="tabpanel" aria-labelledby="tabBrowse">
<div class="panel browse-controls">
<div class="field-row">
<div class="field"><span class="field-label" data-i18n="siteLabel">Site</span><div id="siteSelect" class="chips" role="group" aria-label="Site" data-i18n-aria-label="siteLabel"></div></div>
<form id="searchForm" class="search-form field field-grow" role="search">
<label class="field-label" for="searchInput" data-i18n="searchLabel">Search query</label>
<div class="search-line"><input id="searchInput" type="search" autocomplete="off" spellcheck="false" placeholder="Search videos…" data-i18n-placeholder="searchPlaceholder"><button type="submit" class="primary" data-i18n="search">Search</button></div>
</form>
</div>
<div class="field"><span class="field-label" data-i18n="categoriesLabel">Categories</span>
<div class="browse-nav-row">
<button type="button" id="browseHomeBtn" class="chip home-btn" aria-pressed="false" data-i18n="browseHome">Home</button>
<div id="categoryList" class="chips" role="group" aria-label="Categories" data-i18n-aria-label="categoriesLabel"></div>
</div>
<p id="catStatus" class="hint" role="status" aria-live="polite"></p>
</div>
<div id="browseFilterPanel" class="filter-panel" hidden>
<div class="filter-sheet-head"><span class="filter-sheet-title" data-i18n="browseFilters">Filters</span><button type="button" id="browseFilterClose" class="filter-sheet-close" data-i18n="browseFiltersDone">Done</button></div>
<div id="browseFilterFields" class="browse-filter-fields"></div>
<div id="browseFilterTagsWrap" class="browse-filter-tags-wrap" hidden>
<input id="browseTagSearch" type="search" autocomplete="off" spellcheck="false" placeholder="Search tags…" data-i18n-placeholder="browseTagSearchPlaceholder">
<div id="browseFilterTags" class="chips browse-filter-tags" role="group" aria-label="Tags" data-i18n-aria-label="filterTags"></div>
<p id="browseFilterTagsEmpty" class="hint" data-i18n="browseTagEmpty" hidden>No matching tags.</p>
</div>
<div id="browseFilterLinks" class="browse-filter-links" hidden></div>
<div class="browse-filter-actions">
<button type="button" id="browseApplyFilters" class="primary" data-i18n="applyFilters">Apply filters</button>
<button type="button" id="browseResetFilters" data-i18n="resetFilters">Reset</button>
<span id="browseFilterStatus" class="hint" role="status" aria-live="polite"></span>
</div>
</div>
<div id="browseFilterBackdrop" class="filter-backdrop" hidden></div>
<div class="speedtest-row">
<button type="button" id="browseFilterToggle" class="mobile-filter-btn" aria-expanded="false" aria-controls="browseFilterPanel" data-i18n="browseFilters">Filters</button>
<button type="button" id="speedTest" data-i18n="speedTest">Speed test</button>
<span id="speedLatency" class="speed-latency" role="status" aria-live="polite"></span>
</div>
<p id="speedHint" class="speed-hint" hidden></p>
</div>
<div class="selection-bar" id="selectionBar">
<span id="selectedCount" class="selected-count" aria-live="polite">0 selected</span>
<button type="button" id="downloadSelected" class="primary" data-i18n="downloadSelected">Download selected</button>
<button type="button" id="clearSelection" data-i18n="clearSelection">Clear selection</button>
</div>
<p id="browseStatus" class="status-line" role="status" aria-live="polite"></p>
<section id="browseExplore" class="browse-explore" hidden>
<div id="browseExploreRows" class="explore-rows"></div>
</section>
<div id="videoGrid" class="video-grid" role="region" aria-label="Videos" data-i18n-aria-label="videosLabel"></div>
<nav id="browsePager" class="pager" aria-label="Pagination" data-i18n-aria-label="pagerLabel">
<button type="button" id="prevPage" data-i18n="prev">Previous</button>
<span id="pageLabel" class="page-label">Page 1</span>
<button type="button" id="nextPage" data-i18n="next">Next</button>
</nav>
</section>
<section id="viewDownloads" class="view" role="tabpanel" aria-labelledby="tabDownloads" hidden>
<div class="panel dest-row">
<label class="field-label" for="dlDest" data-i18n="saveToLabel">Save to</label>
<div class="inline-row">
<input id="dlDest" type="text" spellcheck="false">
<button type="button" id="dlBrowseDest" data-i18n="browseShort" hidden>Browse…</button>
<button type="button" id="dlOpenDest" data-i18n="openShort" hidden>Open</button>
</div>
</div>
<form id="addForm" class="panel add-form">
<label class="field" for="urlInput"><span class="field-label" data-i18n="urlsLabel">Video URLs (one per line)</span>
<textarea id="urlInput" rows="4" spellcheck="false" placeholder="Paste one URL per line" data-i18n-placeholder="urlsPlaceholder"></textarea></label>
<div class="add-row">
<label class="field" for="addResolution"><span class="field-label" data-i18n="resolutionLabel">Resolution</span>
<select id="addResolution"><option value="highest" data-i18n="resHighest">Highest</option><option value="lowest" data-i18n="resLowest">Lowest</option><option value="1080">1080</option><option value="720">720</option><option value="480">480</option><option value="360">360</option></select></label>
<button type="submit" id="addButton" class="primary" data-i18n="addDownloads">Add downloads</button>
</div>
<p id="addStatus" class="status-line" role="status" aria-live="polite"></p>
</form>
<input id="importUrlsInput" type="file" accept=".txt,.csv,.json,text/plain" hidden>
<div class="panel downloads-toolbar">
<div class="toolbar-row">
<button type="button" id="downloadAll" data-i18n="downloadAll">Download all</button>
<button type="button" id="retryAll" data-i18n="retryAll">Retry all</button>
<label class="speed-label" for="speedSelect" data-i18n="speedLimitShort">Speed limit</label>
<select id="speedSelect"><option value="0" data-i18n="unlimited">Unlimited</option><option value="0.5">0.5 MB/s</option><option value="1">1 MB/s</option><option value="2">2 MB/s</option><option value="5">5 MB/s</option><option value="10">10 MB/s</option><option value="15">15 MB/s</option><option value="25">25 MB/s</option></select>
<button type="button" id="pauseAll" data-i18n="pauseAll">Pause all</button>
<button type="button" id="cancelAll" data-i18n="cancelAll">Cancel all</button>
<button type="button" id="clearList" data-i18n="clearList">Clear list</button>
</div>
<div class="toolbar-row">
<button type="button" id="subtitleLocal" data-i18n="subtitleLocal" hidden>Add local videos</button>
<button type="button" id="importUrls" data-i18n="importUrls" hidden>Import URL file…</button>
<button type="button" id="pasteUrls" data-i18n="pasteUrls">Paste URLs</button>
<button type="button" id="exportQueue" data-i18n="exportQueue">Export queue</button>
</div>
</div>
<div class="downloads-head panel">
<div class="downloads-summary">
<p id="destLine" class="dest-line">Downloading to: </p>
<p id="downloadCounts" class="counts-line"></p>
</div>
<button type="button" id="clearFinished" data-i18n="clearFinished">Clear finished</button>
</div>
<div id="dlFilters" class="chips">
<button type="button" class="chip filter-chip active" data-filter="all" aria-pressed="true"><span data-i18n="queueFilterAll">All</span><span class="chip-count" id="cntAll">0</span></button>
<button type="button" class="chip filter-chip" data-filter="active" aria-pressed="false"><span data-i18n="queueFilterActive">Active</span><span class="chip-count" id="cntActive">0</span></button>
<button type="button" class="chip filter-chip" data-filter="queued" aria-pressed="false"><span data-i18n="queueFilterQueued">Queued</span><span class="chip-count" id="cntQueued">0</span></button>
<button type="button" class="chip filter-chip" data-filter="failed" aria-pressed="false"><span data-i18n="queueFilterFailed">Failed</span><span class="chip-count" id="cntFailed">0</span></button>
<button type="button" class="chip filter-chip" data-filter="done" aria-pressed="false"><span data-i18n="queueFilterDone">Done</span><span class="chip-count" id="cntDone">0</span></button>
<button type="button" class="chip filter-chip" data-filter="paused" aria-pressed="false"><span data-i18n="queueFilterPaused">Paused</span><span class="chip-count" id="cntPaused">0</span></button>
</div>
<div class="dl-search-row">
<input id="dlSearch" type="search" autocomplete="off" spellcheck="false" placeholder="Search queue…" data-i18n-placeholder="queueSearchPlaceholder">
<button type="button" id="dlSearchClear" aria-label="Clear search" data-i18n-aria-label="clearSearch">×</button>
</div>
<p id="dlNoMatches" class="hint" data-i18n="dlNoMatches" hidden>No downloads match the current filter.</p>
<p id="dlFooter" class="counts-line"></p>
<p id="saveError" class="banner banner-inline" role="alert" hidden></p>
<p id="downloadsStatus" class="status-line" role="status" aria-live="polite"></p>
<p id="downloadsEmpty" class="empty-hint" data-i18n="downloadsEmpty">No downloads yet.</p>
<div id="downloadList" class="download-list" role="region" aria-label="Download list" data-i18n-aria-label="downloadListLabel"></div>
</section>
<section id="viewLibrary" class="view" role="tabpanel" aria-labelledby="tabLibrary" hidden>
<div class="panel browse-controls">
<div class="lib-toolbar">
<input id="libSearch" type="search" autocomplete="off" spellcheck="false" placeholder="Search library…" data-i18n-placeholder="librarySearchPlaceholder">
<button type="button" id="libRefresh" data-i18n="libraryRefresh">Refresh</button>
</div>
<p id="libStatus" class="status-line" role="status" aria-live="polite"></p>
<p id="libCounts" class="counts-line"></p>
</div>
<p id="libEmpty" class="empty-hint" data-i18n="libraryEmpty" hidden>No downloaded videos yet.</p>
<div id="libGrid" class="video-grid" role="region" aria-label="Library" data-i18n-aria-label="libraryLabel"></div>
</section>
<section id="viewHistory" class="view" role="tabpanel" aria-labelledby="tabHistory" hidden>
<div class="panel browse-controls">
<div class="lib-toolbar">
<input id="histSearch" type="search" autocomplete="off" spellcheck="false" placeholder="Search history…" data-i18n-placeholder="historySearchPlaceholder">
<button type="button" id="histClear" data-i18n="historyClear">Clear history</button>
</div>
<p id="histStatus" class="status-line" role="status" aria-live="polite"></p>
<p id="histCount" class="counts-line"></p>
</div>
<p id="histEmpty" class="empty-hint" data-i18n="historyEmpty" hidden>No watch history yet.</p>
<div id="histGrid" class="video-grid" role="region" aria-label="Watch history" data-i18n-aria-label="historyLabel"></div>
</section>
<section id="viewWatch" class="view watch-view" hidden>
<div class="watch-top">
<button type="button" id="watchBack" data-i18n="watchBack">← Back</button>
<button type="button" id="watchOpenSource" data-i18n="previewOpen">Preview ↗</button>
<button type="button" id="watchDownload" class="primary" data-i18n="download">Download</button>
</div>
<p id="watchStatus" class="status-line" role="status" aria-live="polite"></p>
<div class="watch-player-panel">
<div class="watch-player-wrap"><div id="watchPlayer" class="watch-player"></div></div>
<div id="watchSourceRow" class="watch-source-row" hidden>
<label for="watchSource" data-i18n="watchSourceLabel">Source</label>
<select id="watchSource"></select>
</div>
<div id="watchSubtitleRow" class="watch-source-row" hidden>
<label for="watchSubtitle" data-i18n="subtitleLabel">Subtitle</label>
<select id="watchSubtitle"></select>
</div>
</div>
<div class="watch-info">
<h1 id="watchTitle" class="watch-title"></h1>
<p id="watchMeta" class="watch-meta"></p>
<div class="watch-action-row">
<span id="watchLikeBadge" class="watch-like-badge" hidden></span>
<span id="watchUploader" class="watch-uploader" hidden></span>
</div>
<div id="watchDescPanel" class="watch-desc-panel" hidden>
<button type="button" id="watchDescToggle" class="watch-desc-toggle" aria-expanded="false" data-i18n="watchShowMore">Show more</button>
<p id="watchDesc" class="watch-desc"></p>
</div>
<div id="watchGenreRow" class="watch-tag-row" hidden>
<span class="watch-tag-label" data-i18n="watchGenresLabel">Genres</span>
<div id="watchGenres" class="chips watch-tags" role="group" aria-label="Genres" data-i18n-aria-label="watchGenresLabel"></div>
</div>
<div id="watchTagRow" class="watch-tag-row" hidden>
<span class="watch-tag-label" data-i18n="watchTagsLabel">Tags</span>
<div id="watchTags" class="chips watch-tags" role="group" aria-label="Tags" data-i18n-aria-label="watchTagsLabel"></div>
</div>
</div>
<section class="watch-uploader-panel" id="watchUploaderSection" hidden>
<button type="button" class="watch-uploader-head" id="watchUploaderToggle" aria-expanded="false" aria-controls="watchUploaderBody">
<span class="watch-uploader-heading">
<span class="watch-uploader-label" data-i18n="watchUploaderLabel">Uploader</span>
<span class="watch-uploader-name" id="watchUploaderName"></span>
<span class="watch-uploader-count" id="watchUploaderCount"></span>
</span>
<span class="watch-uploader-arrow" aria-hidden="true">▾</span>
</button>
<div class="watch-uploader-body" id="watchUploaderBody" hidden>
<div class="watch-uploader-list" id="watchUploaderList" role="region" aria-label="Uploader videos" data-i18n-aria-label="watchUploaderVideosLabel"></div>
</div>
</section>
<section class="watch-related" id="watchRelatedSection" hidden>
<h2 class="panel-title" data-i18n="watchRelated">Related videos</h2>
<div id="watchRelated" class="video-grid watch-related-grid" role="region" aria-label="Related videos" data-i18n-aria-label="watchRelated"></div>
</section>
</section>
<section id="viewWatcher" class="view watcher-view" hidden>
<div class="watcher-actions">
<button type="button" id="watcherStart" class="primary" data-i18n="watcherStart">Start monitoring</button>
<button type="button" id="watcherStop" data-i18n="watcherStop">Stop</button>
<button type="button" id="watcherScanNow" data-i18n="watcherScanNow">Check now</button>
<button type="button" id="watcherSave" data-i18n="save">Save</button>
</div>
<p id="watcherStatus" class="status-line" role="status" aria-live="polite"></p>
<p id="watcherScheduleSummary" class="counts-line"></p>
<div id="watcherProgressPanel" class="panel watcher-progress-panel" hidden>
<h2 id="watcherProgressTitle" class="watcher-progress-title"></h2>
<progress id="watcherProgressBar" max="100" value="0"></progress>
<p id="watcherProgressInfo" class="counts-line"></p>
</div>
<div class="panel settings-panel">
<h2 class="panel-title" data-i18n="watcherSettingsHeading">Watcher settings</h2>
<div class="field">
<label class="field-label" for="watcherOutput" data-i18n="watcherOutputLabel">Save videos to</label>
<div class="inline-row"><input id="watcherOutput" type="text" spellcheck="false">
<button type="button" id="watcherChooseFolder" data-i18n="browseShort" hidden>Browse…</button></div>
</div>
<div class="field">
<label class="field-label" for="watcherBaseline" data-i18n="watcherBaselineLabel">Baseline date</label>
<input id="watcherBaseline" type="date">
<p class="hint" data-i18n="watcherBaselineHint">Only videos on or after this date are downloaded.</p>
</div>
<div class="settings-grid">
<div class="field">
<label class="field-label" for="watcherVersion" data-i18n="watcherVersionLabel">MissAV version preference</label>
<select id="watcherVersion"><option value="chinese-subtitle" data-i18n="watcherVersionChinese">Chinese subtitle</option><option value="uncensored" data-i18n="watcherVersionUncensored">Uncensored</option><option value="standard" data-i18n="watcherVersionStandard">Standard</option><option value="english-subtitle" data-i18n="watcherVersionEnglish">English subtitle</option><option value="reducing-mosaic" data-i18n="watcherVersionReducingMosaic">Reducing mosaic</option><option value="all" data-i18n="watcherVersionAll">All versions</option></select>
</div>
<div class="field">
<label class="field-label" for="watcherSubtitle" data-i18n="subtitleLabel">Subtitle</label>
<select id="watcherSubtitle"><option value="none" data-i18n="subtitleNone">Off</option><option value="ja" data-i18n="subtitleJa">Japanese (JA)</option><option value="en" data-i18n="subtitleEn">English (EN)</option><option value="zh" data-i18n="subtitleZh">Chinese (ZH)</option><option value="all" data-i18n="subtitleAll">JA+EN+ZH (all)</option></select>
</div>
</div>
<div class="field">
<label class="check-line" for="watcherHuangguoCollection"><input id="watcherHuangguoCollection" type="checkbox"><span data-i18n="watcherHuangguoCollection">Download Huangguo series as a collection</span></label>
</div>
<div class="field">
<span class="field-label" data-i18n="watcherSiteOverrides">Per-site folder/date overrides</span>
<div id="watcherSiteOverrides" class="watcher-site-overrides"></div>
</div>
<h2 class="panel-title" data-i18n="watcherScheduleHeading">Scan schedule</h2>
<div class="settings-grid">
<div class="field">
<label class="field-label" for="watcherScheduleMode" data-i18n="watcherScheduleModeLabel">Schedule mode</label>
<select id="watcherScheduleMode"><option value="interval" data-i18n="watcherScheduleInterval">Every N hours</option><option value="daily" data-i18n="watcherScheduleDaily">Daily at</option></select>
</div>
<div class="field">
<label class="field-label" for="watcherScheduleHours" data-i18n="watcherScheduleHoursLabel">Interval (hours, 1–168)</label>
<input id="watcherScheduleHours" type="number" min="1" max="168" step="1">
</div>
<div class="field">
<label class="field-label" for="watcherScheduleTime" data-i18n="watcherScheduleTimeLabel">Local time (HH:MM)</label>
<input id="watcherScheduleTime" type="text" spellcheck="false" placeholder="HH:MM">
</div>
</div>
<p id="watcherNextScan" class="counts-line"></p>
<p id="watcherSharedHint" class="hint" data-i18n="watcherSharedHint">Resolution, filename mode, workers, speed limit, recognition quality, proxy, theme and language are shared with the browser and configured in Settings.</p>
<div class="inline-row">
<button type="button" id="watcherOpenSettings" data-i18n="watcherOpenSettings">Open Settings</button>
</div>
</div>
<div class="panel settings-panel">
<h2 class="panel-title" data-i18n="watcherCategoriesHeading">Categories to watch</h2>
<div class="lib-toolbar">
<input id="watcherCategorySearch" type="search" autocomplete="off" spellcheck="false" placeholder="Filter categories…" data-i18n-placeholder="watcherCategorySearchPlaceholder">
<span id="watcherSelectedCount" class="counts-line"></span>
</div>
<div id="watcherSiteTabs" class="chips watcher-site-tabs"></div>
<div id="watcherCategoryList" class="watcher-category-list"></div>
<p id="watcherCategoryEmpty" class="hint" data-i18n="watcherCategoryEmpty" hidden>No matching categories.</p>
</div>
<div class="panel settings-panel">
<h2 class="panel-title" data-i18n="watcherActivityHeading">Activity</h2>
<pre id="watcherLog" class="watcher-log" role="log" aria-live="polite"></pre>
</div>
</section>
<section id="viewSettings" class="view" role="tabpanel" aria-labelledby="tabSettings" hidden>
<div class="panel settings-panel">
<h2 class="panel-title" data-i18n="generalHeading">General</h2>
<div class="field">
<label class="field-label" for="prefDest" data-i18n="destLabel">Download folder</label>
<div class="inline-row"><input id="prefDest" type="text" autocomplete="off" spellcheck="false">
<button type="button" id="saveDest" data-i18n="save">Save</button>
<button type="button" id="chooseFolder" data-i18n="chooseFolder" hidden>Choose folder…</button>
<button type="button" id="openFolder" data-i18n="openFolder" hidden>Open folder</button></div>
</div>
<div class="settings-grid">
<div class="field">
<label class="field-label" for="prefResolution" data-i18n="resolutionLabel">Resolution</label>
<select id="prefResolution"><option value="highest" data-i18n="resHighest">Highest</option><option value="lowest" data-i18n="resLowest">Lowest</option><option value="1080">1080</option><option value="720">720</option><option value="480">480</option><option value="360">360</option></select>
</div>
<div class="field">
<label class="field-label" for="prefWorkers" data-i18n="workersLabel">Segment workers</label>
<div class="inline-row"><input id="prefWorkers" type="number" min="1" max="16" step="1" value="4"><button type="button" id="saveWorkers" data-i18n="save">Save</button></div>
</div>
<div class="field">
<label class="field-label" for="prefConcurrency" data-i18n="concurrencyLabel">Concurrent downloads</label>
<div class="inline-row"><input id="prefConcurrency" type="number" min="1" max="32" step="1" value="2"><button type="button" id="saveConcurrency" data-i18n="save">Save</button></div>
</div>
<div class="field">
<label class="field-label" for="prefLang" data-i18n="languageLabel">Language</label>
<select id="prefLang"></select>
</div>
<div class="field">
<label class="field-label" for="prefTheme" data-i18n="themeLabel">Theme</label>
<select id="prefTheme"><option value="system" data-i18n="themeSystem">System</option><option value="light" data-i18n="themeLight">Light</option><option value="dark" data-i18n="themeDark">Dark</option></select>
</div>
</div>
</div>
<div class="panel settings-panel">
<h2 class="panel-title" data-i18n="downloadHeading">Download</h2>
<div class="settings-grid">
<div class="field">
<label class="field-label" for="prefFastConnections" data-i18n="fastConnectionsLabel">Peak connections</label>
<div class="inline-row"><input id="prefFastConnections" type="number" min="4" max="64" step="1" value="24"><button type="button" id="saveFastConnections" data-i18n="save">Save</button></div>
</div>
<div class="field">
<label class="check-line" for="prefFastEngine"><input id="prefFastEngine" type="checkbox"><span data-i18n="fastEngineLabel">Fast engine (multi-connection)</span></label>
</div>
<div class="field">
<label class="field-label" for="prefFilenameMode" data-i18n="filenameModeLabel">Filename mode</label>
<select id="prefFilenameMode"><option value="full-title" data-i18n="filenameFullTitle">Full title</option><option value="code-only" data-i18n="filenameCodeOnly">Code only</option></select>
</div>
<div class="field">
<label class="field-label" for="prefFilenameTemplate" data-i18n="filenameTemplateLabel">Filename template</label>
<div class="inline-row"><input id="prefFilenameTemplate" type="text" spellcheck="false"><button type="button" id="saveFilenameTemplate" data-i18n="save">Save</button></div>
</div>
<div class="field">
<label class="field-label" for="prefSpeedLimit" data-i18n="speedLimitLabel">Speed limit (Mbps)</label>
<div class="inline-row"><input id="prefSpeedLimit" type="number" min="0" max="10000" step="0.1"><button type="button" id="saveSpeedLimit" data-i18n="save">Save</button></div>
</div>
<div class="field">
<label class="field-label" for="prefAutoRetry" data-i18n="autoRetryLabel">Auto retry count</label>
<div class="inline-row"><input id="prefAutoRetry" type="number" min="0" max="10" step="1"><button type="button" id="saveAutoRetry" data-i18n="save">Save</button></div>
</div>
<div class="field">
<label class="field-label" for="prefMinFree" data-i18n="minFreeLabel">Minimum free space (GB)</label>
<div class="inline-row"><input id="prefMinFree" type="number" min="0" max="1024" step="0.1"><button type="button" id="saveMinFree" data-i18n="save">Save</button></div>
</div>
<div class="field">
<label class="check-line" for="prefNotify"><input id="prefNotify" type="checkbox"><span data-i18n="notifyLabel">Notify when complete</span></label>
</div>
</div>
</div>
<div class="panel settings-panel">
<h2 class="panel-title" data-i18n="subtitlesHeading">Subtitles</h2>
<div class="settings-grid">
<div class="field">
<label class="field-label" for="prefSubtitle" data-i18n="subtitleLabel">Subtitle</label>
<select id="prefSubtitle"><option value="none" data-i18n="subtitleNone">Off</option><option value="ja" data-i18n="subtitleJa">Japanese (JA)</option><option value="en" data-i18n="subtitleEn">English (EN)</option><option value="zh" data-i18n="subtitleZh">Chinese (ZH)</option><option value="all" data-i18n="subtitleAll">JA+EN+ZH (all)</option></select>
</div>
<div class="field">
<label class="field-label" for="prefRecognitionQuality" data-i18n="recognitionQualityLabel">Recognition quality</label>
<select id="prefRecognitionQuality"><option value="auto" data-i18n="rqAuto">Auto</option><option value="quality" data-i18n="rqQuality">Quality</option><option value="balanced" data-i18n="rqBalanced">Balanced</option><option value="fast" data-i18n="rqFast">Fast</option></select>
</div>
</div>
</div>
<div class="panel settings-panel">
<h2 class="panel-title" data-i18n="proxyHeading">Proxy</h2>
<div class="field">
<label class="field-label" for="prefProxyUrl" data-i18n="proxyUrlLabel">Proxy URL</label>
<div class="inline-row"><input id="prefProxyUrl" type="text" spellcheck="false"><button type="button" id="saveProxy" data-i18n="save">Save</button><button type="button" id="useSystemProxy" data-i18n="useSystemProxy">Use Windows proxy</button><button type="button" id="clearProxy" data-i18n="clearProxy">Clear</button></div>
</div>
<p id="proxyStatus" class="hint" role="status" aria-live="polite"></p>
</div>
<div class="panel settings-panel">
<h2 class="panel-title" data-i18n="clashHeading">Clash node test</h2>
<div class="field">
<label class="check-line" for="clashEnabled"><input id="clashEnabled" type="checkbox"><span data-i18n="clashEnabledLabel">Enable Clash integration</span></label>
<label class="check-line" for="clashDeep"><input id="clashDeep" type="checkbox"><span data-i18n="clashDeepLabel">Real connectivity check (Cloudflare) — temporarily switches the active node while testing</span></label>
</div>
<div class="settings-grid">
<div class="field">
<label class="field-label" for="clashMode" data-i18n="clashModeLabel">Controller mode</label>
<select id="clashMode"><option value="auto" data-i18n="clashModeAuto">Auto</option><option value="http" data-i18n="clashModeHttp">HTTP address</option><option value="pipe" data-i18n="clashModePipe">Named pipe</option></select>
</div>
<div class="field">
<label class="field-label" for="clashController" data-i18n="clashControllerLabel">Controller address</label>
<input id="clashController" type="text" spellcheck="false" placeholder="127.0.0.1:9090" data-i18n-placeholder="clashControllerPlaceholder">
</div>
<div class="field">
<label class="field-label" for="clashSecret" data-i18n="clashSecretLabel">Secret</label>
<input id="clashSecret" type="password" spellcheck="false" autocomplete="off">
</div>
<div class="field">
<label class="field-label" for="clashPipe" data-i18n="clashPipeLabel">Pipe name</label>
<input id="clashPipe" type="text" spellcheck="false" placeholder="auto-detect" data-i18n-placeholder="clashPipePlaceholder">
</div>
<div class="field">
<label class="field-label" for="clashGroup" data-i18n="clashGroupLabel">Proxy group</label>
<select id="clashGroup"><option value="" data-i18n="clashGroupAuto">Auto (active group)</option></select>
</div>
<div class="field">
<label class="field-label" for="clashTimeout" data-i18n="clashTimeoutLabel">Delay timeout (ms)</label>
<input id="clashTimeout" type="number" min="500" max="30000" step="100">
</div>
<div class="field">
<label class="field-label" for="clashConcurrency" data-i18n="clashConcurrencyLabel">Test concurrency</label>
<input id="clashConcurrency" type="number" min="1" max="32" step="1">
</div>
<div class="field">
<label class="field-label" for="clashAuto" data-i18n="clashAutoLabel">Auto test interval (min)</label>
<input id="clashAuto" type="number" min="0" max="1440" step="1">
</div>
</div>
<div class="inline-row">
<button type="button" id="clashSave" data-i18n="clashSave">Save Clash settings</button>
<button type="button" id="clashRefresh" data-i18n="clashRefresh">Refresh groups</button>
<button type="button" id="clashTest" data-i18n="clashTest">Test all nodes × sites</button>
</div>
<p id="clashStatus" class="status-line" role="status" aria-live="polite"></p>
<p id="clashProgress" class="counts-line"></p>
<div id="clashResults" class="clash-results" role="region" aria-label="Node availability" data-i18n-aria-label="clashResultsLabel"></div>
</div>
<div class="panel settings-panel">
<h2 class="panel-title" data-i18n="cfHeading">Cloudflare override</h2>
<div class="settings-grid">
<div class="field">
<label class="field-label" for="cfHost" data-i18n="cfHostLabel">Host</label>
<div class="inline-row"><input id="cfHost" type="text" spellcheck="false" placeholder="supjav.com"><button type="button" id="cfLoad" data-i18n="cfLoad">Load</button></div>
</div>
<div class="field">
<label class="field-label" for="cfUserAgent" data-i18n="cfUserAgentLabel">User-Agent</label>
<input id="cfUserAgent" type="text" spellcheck="false">
</div>
</div>
<div class="field">
<label class="field-label" for="cfCookie" data-i18n="cfCookieLabel">cf_clearance cookie</label>
<textarea id="cfCookie" rows="2" spellcheck="false"></textarea>
</div>
<div class="inline-row"><button type="button" id="cfSave" data-i18n="save">Save</button><button type="button" id="cfClear" data-i18n="cfClear">Clear</button></div>
<p id="cfStatus" class="hint" role="status" aria-live="polite"></p>
</div>
<div class="panel settings-panel">
<h2 class="panel-title" data-i18n="updateHeading">Updates</h2>
<p id="updateVersion" class="update-version"></p>
<p id="updateStatus" class="update-status" role="status" aria-live="polite"></p>
<p id="updateNotes" class="update-notes" hidden></p>
<div class="inline-row update-actions">
<button type="button" id="updateCheck" data-i18n="updateCheck">Check for updates</button>
<button type="button" id="updateInstall" class="primary" data-i18n="updateNow" hidden>Update now</button>
</div>
<div id="updateProgressWrap" class="update-progress-wrap" hidden>
<progress id="updateProgress" class="update-progress" max="100" value="0"></progress>
</div>
</div>
<div class="panel settings-panel remote-panel">
<h2 class="panel-title" data-i18n="remoteHeading">Phone / remote access</h2>
<p class="hint" data-i18n="remoteHint">Open this app on your phone over the local network, Tailscale, or an HTTPS tunnel such as Cloudflare Tunnel. Keep the access token private and never forward the raw HTTP port directly to the public internet.</p>
<div class="field">
<label class="check-line" for="remoteEnabled"><input id="remoteEnabled" type="checkbox"><span data-i18n="remoteEnabledLabel">Enable phone/remote access</span></label>
</div>
<div class="inline-row remote-port-row">
<label class="field-label" for="remotePort" data-i18n="remotePortLabel">Port</label>
<input id="remotePort" type="number" min="1024" max="65535" step="1" value="8787">
<button type="button" id="remoteSave" class="primary" data-i18n="save">Save</button>
<button type="button" id="remoteRefresh" data-i18n="remoteRefresh">Refresh</button>
<button type="button" id="remoteRotate" data-i18n="remoteRotate">Regenerate token</button>
</div>
<div class="inline-row remote-public-row">
<label class="field-label" for="remotePublicUrl" data-i18n="remotePublicUrlLabel">Public HTTPS address (optional)</label>
<input id="remotePublicUrl" type="url" placeholder="uav.example.com" autocomplete="off" spellcheck="false">
</div>
<p class="hint" data-i18n="remotePublicUrlHint">For Cloudflare Tunnel or an HTTPS reverse proxy, enter the public https origin; it is saved and shown as a pairing link. The tunnel must forward to this port.</p>
<p id="remoteStatus" class="update-status" role="status" aria-live="polite"></p>
<div id="remoteLinks" class="remote-links"></div>
<p id="remoteEmpty" class="hint" data-i18n="remoteNoAddress" hidden>No LAN address detected. Connect this computer to Wi-Fi / Ethernet or Tailscale.</p>
<p id="remoteTokenRow" class="hint remote-token-row" hidden><span data-i18n="remoteTokenLabel">Access token:</span> <code id="remoteToken" class="remote-token"></code></p>
<p class="hint" data-i18n="remotePwaHint">To install it like an app (PWA), open the link over HTTPS such as Tailscale Serve, then use your browser's "Add to Home Screen".</p>
</div>
<p id="settingsStatus" class="status-line" role="status" aria-live="polite"></p>
</section>
</main>
</div>
</body></html>'''

CSS = r''':root{
  --bg:#0f1419; --panel:#161d24; --card:#1b232c; --card-hover:#202a35;
  --border:#2a3540; --border-strong:#3a4856; --border-hover:#4a5b6c;
  --text:#e6edf3; --muted:#9aa8b6; --placeholder:#7f8d9b;
  --input-bg:#0d1217; --strip-bg:#0c1116; --chip-bg:#121920;
  --header-bg:#0f1419f2;
  --accent:#2bb6a8; --accent-hover:#37cbb9; --accent-ink:#04120f; --blue:#58a6ff;
  --danger:#ff7b72; --warn:#e3b341; --ok:#3fb950; --focus:#7ee3d8;
  --selected-bg:#123c37; --selected-ink:#8ff0e4;
  --error-row-bg:#1e181b; --error-bg:#2a1618; --error-border:#5a272b;
  --banner-bg:#3a171a; --banner-border:#6b2a2f; --banner-ink:#ffd7d3;
  --thumb-a:#1a232d; --thumb-b:#121a22; --shimmer-a:#141c24; --shimmer-b:#1c2732;
  --overlay-bg:#000000c7; --overlay-ink:#ffffff;
  --radius:12px; --radius-sm:8px; --shadow:0 8px 22px #00000040;
}
html[data-theme="light"]{
  color-scheme:light;
  --bg:#f4f6f8; --panel:#ffffff; --card:#ffffff; --card-hover:#eef2f5;
  --border:#d3dbe2; --border-strong:#b5c2cc; --border-hover:#8fa1af;
  --text:#14202b; --muted:#4d5d6b; --placeholder:#5b6b79;
  --input-bg:#ffffff; --strip-bg:#e7edf1; --chip-bg:#f1f5f8;
  --header-bg:#fffffff2;
  --accent:#0b7268; --accent-hover:#085c54; --accent-ink:#ffffff; --blue:#0b5cad;
  --danger:#b3261e; --warn:#7a4f00; --ok:#1b6e2f; --focus:#0b7268;
  --selected-bg:#d7f2ee; --selected-ink:#06443f;
  --error-row-bg:#fdeeee; --error-bg:#fdeeee; --error-border:#e3a8a4;
  --banner-bg:#fde8e7; --banner-border:#e0a09b; --banner-ink:#7a1712;
  --thumb-a:#e6ecf0; --thumb-b:#d6e0e6; --shimmer-a:#eef3f6; --shimmer-b:#dfe7ec;
  --overlay-bg:#000000b3; --overlay-ink:#ffffff;
  --shadow:0 8px 22px #0000001f;
}
*{box-sizing:border-box}
html{color-scheme:dark}
body{margin:0;background:var(--bg);color:var(--text);font:15px/1.45 system-ui,-apple-system,"Segoe UI",Roboto,"Noto Sans",sans-serif;-webkit-font-smoothing:antialiased}
[hidden]{display:none!important}
button,input,select,textarea{font:inherit;color:inherit}
button{background:var(--panel);border:1px solid var(--border-strong);border-radius:10px;padding:9px 14px;cursor:pointer;transition:background .15s,border-color .15s,transform .1s}
button:hover{background:var(--card-hover);border-color:var(--border-hover)}
button:active{transform:translateY(1px)}
button:disabled{opacity:.5;cursor:not-allowed;transform:none}
button:focus-visible,input:focus-visible,select:focus-visible,textarea:focus-visible{outline:3px solid var(--focus);outline-offset:2px}
.primary{background:var(--accent);border-color:var(--accent);color:var(--accent-ink);font-weight:700}
.primary:hover{background:var(--accent-hover);border-color:var(--accent-hover)}
input,select,textarea{width:100%;background:var(--input-bg);border:1px solid var(--border-strong);border-radius:10px;padding:9px 11px;color:var(--text)}
textarea{resize:vertical;min-height:96px}
input[type="number"]{width:88px}
input[type="checkbox"]{width:auto;margin:0;padding:0;accent-color:var(--accent)}
::placeholder{color:var(--placeholder);opacity:1}
.app-header{position:sticky;top:0;z-index:20;background:var(--header-bg);backdrop-filter:blur(10px);border-bottom:1px solid var(--border)}
.header-inner{max-width:1400px;margin:0 auto;padding:12px clamp(14px,3vw,28px);display:flex;align-items:center;justify-content:space-between;gap:16px;flex-wrap:wrap}
.product{margin:0;font-size:1.15rem;letter-spacing:-.01em;display:flex;align-items:center;gap:10px;font-weight:800}
.product-mark{background:var(--accent);color:var(--accent-ink);border-radius:6px;padding:2px 7px;font-size:.72rem;letter-spacing:.08em}
.header-controls{display:flex;align-items:center;gap:10px;flex-wrap:wrap}
.tabs{display:flex;gap:6px;background:var(--strip-bg);padding:4px;border-radius:999px;border:1px solid var(--border)}
.tab-btn{border:0;background:transparent;padding:7px 14px;font-weight:600;color:var(--muted);border-radius:999px}
.mode-toggle{border-radius:999px;padding:7px 13px;font-size:.8rem;font-weight:650;color:var(--muted);background:var(--strip-bg)}
.mode-toggle.active{background:var(--selected-bg);border-color:var(--accent);color:var(--selected-ink)}
.tab-btn:hover{background:var(--panel);color:var(--text)}
.tab-btn.active{background:var(--accent);color:var(--accent-ink)}
.tab-btn.active:hover{background:var(--accent-hover);color:var(--accent-ink)}
.main{max-width:1400px;margin:0 auto;padding:20px clamp(14px,3vw,28px) 48px}
.view{display:flex;flex-direction:column;gap:16px}
.panel{background:var(--panel);border:1px solid var(--border);border-radius:14px;padding:16px}
.panel-title{margin:0;font-size:1rem;font-weight:800;letter-spacing:-.01em}
.field{display:flex;flex-direction:column;gap:7px;min-width:0}
.field-label{font-size:.78rem;text-transform:uppercase;letter-spacing:.06em;color:var(--muted);font-weight:700}
.check-line{display:flex;align-items:center;gap:8px;font-weight:600;cursor:pointer}
.field-row{display:flex;gap:16px;flex-wrap:wrap;align-items:flex-end}
.field-grow{flex:1 1 320px}
.search-line,.inline-row,.add-row{display:flex;gap:8px;align-items:center;flex-wrap:wrap}
.search-line input{flex:1 1 200px;min-width:0}
.inline-row input[type="text"]{flex:1 1 240px}
.add-row{align-items:flex-end}
.add-row .field{flex:1 1 160px}
.browse-controls{display:flex;flex-direction:column;gap:14px}
.chips{display:flex;flex-wrap:wrap;gap:7px}
.chip{background:var(--chip-bg);border:1px solid var(--border);border-radius:999px;padding:6px 12px;font-size:.85rem;color:var(--text)}
.chip:hover{background:var(--card-hover);border-color:var(--border-strong)}
.chip.active{background:var(--accent);border-color:var(--accent);color:var(--accent-ink);font-weight:700}
.chip.active:hover{background:var(--accent-hover)}
.selection-bar{display:flex;align-items:center;gap:10px;flex-wrap:wrap;background:var(--panel);border:1px solid var(--border);border-radius:var(--radius);padding:10px 14px}
.selected-count{font-weight:600;margin-right:auto;color:var(--text)}
.status-line{min-height:1.2em;margin:0;font-size:.88rem;color:var(--muted)}
.status-line:empty{display:none}
.status-hint-text{display:block;margin-top:3px;font-size:.82rem;color:var(--muted);line-height:1.4}
.dl-error-hint{margin:0;font-size:.78rem;color:var(--muted);line-height:1.4}
.speed-hint{margin:0;font-size:.8rem;color:var(--muted)}
.clash-results{max-height:460px;overflow:auto}
.clash-results:empty{display:none}
.clash-table{border-collapse:collapse;width:100%;font-size:.8rem}
.clash-table th,.clash-table td{border:1px solid var(--border);padding:4px 8px;text-align:left;white-space:nowrap}
.clash-table th{position:sticky;top:0;background:var(--strip-bg);color:var(--muted);font-weight:600}
.clash-node{max-width:280px;overflow:hidden;text-overflow:ellipsis}
.clash-ok{color:var(--ok)}
.clash-warn{color:var(--warn)}
.clash-fail{color:var(--danger)}
.clash-skip{color:var(--muted)}
.clash-sortable{cursor:pointer;user-select:none}
.clash-sortable:hover{color:var(--text)}
.hint{font-size:.82rem;color:var(--muted);margin:0}
.empty-hint{color:var(--muted);text-align:center;padding:28px 12px;border:1px dashed var(--border-strong);border-radius:var(--radius);margin:0}
.video-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:16px}
.video-card{background:var(--card);border:1px solid var(--border);border-radius:14px;overflow:hidden;display:flex;flex-direction:column;content-visibility:auto;contain-intrinsic-size:280px;transition:border-color .15s,transform .15s,box-shadow .15s}
.video-card:hover{border-color:var(--border-strong);transform:translateY(-2px);box-shadow:var(--shadow)}
.video-card.selected{border-color:var(--accent);box-shadow:0 0 0 1px var(--accent)}
.thumb{position:relative;aspect-ratio:16/9;background:linear-gradient(135deg,var(--thumb-a),var(--thumb-b));overflow:hidden;display:flex;align-items:center;justify-content:center}
.video-card .thumb{cursor:pointer}
.thumb-img{width:100%;height:100%;object-fit:cover;display:block;opacity:0;transition:opacity .25s ease}
.thumb-img.loaded{opacity:1}
.thumb-img.failed{display:none}
.thumb-placeholder{position:absolute;inset:0;background:linear-gradient(110deg,var(--shimmer-a) 30%,var(--shimmer-b) 50%,var(--shimmer-a) 70%);background-size:200% 100%;animation:shimmer 1.6s linear infinite}
.thumb-loaded .thumb-placeholder,.thumb-failed .thumb-placeholder{display:none}
.thumb-fallback{display:none;position:relative;z-index:1;color:var(--muted);font-size:.78rem;text-align:center;padding:4px}
.thumb-failed .thumb-fallback{display:block}
@keyframes shimmer{from{background-position:200% 0}to{background-position:-200% 0}}
.duration{position:absolute;right:7px;bottom:7px;background:var(--overlay-bg);color:var(--overlay-ink);font-size:.72rem;font-weight:700;padding:2px 6px;border-radius:5px;font-variant-numeric:tabular-nums}
.video-title{margin:0;padding:11px 12px 6px;font-size:.94rem;line-height:1.35;font-weight:650;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden;overflow-wrap:anywhere;cursor:pointer;min-height:2.7em}
.card-actions{display:flex;gap:6px;padding:8px 12px 12px;margin-top:auto;flex-wrap:wrap}
.card-actions button{flex:1 1 auto;padding:7px 8px;font-size:.8rem;white-space:nowrap}
.card-select[aria-pressed="true"]{background:var(--selected-bg);border-color:var(--accent);color:var(--selected-ink)}
.lib-toolbar{display:flex;align-items:center;gap:10px;flex-wrap:wrap}
.lib-toolbar input{flex:1 1 220px;min-width:0}
.lib-card .video-title{cursor:default;min-height:auto}
.lib-card .thumb{cursor:default}
.lib-meta{padding:0 12px 4px;margin:0;font-size:.8rem;color:var(--muted);overflow-wrap:anywhere}
.pager{display:flex;align-items:center;justify-content:center;gap:14px}
.pager button{border-radius:999px;padding:9px 20px}
.page-label{color:var(--muted);font-size:.9rem;font-variant-numeric:tabular-nums}
.add-form{display:flex;flex-direction:column;gap:12px}
.dest-row{display:flex;flex-direction:column;gap:7px}
.downloads-toolbar{display:flex;flex-direction:column;gap:10px}
.toolbar-row{display:flex;align-items:center;gap:8px;flex-wrap:wrap}
.toolbar-row select{width:auto;min-width:118px}
.speed-label{font-size:.78rem;text-transform:uppercase;letter-spacing:.06em;color:var(--muted);font-weight:700}
.speedtest-row{display:flex;align-items:center;gap:10px;flex-wrap:wrap;border-top:1px solid var(--border);padding-top:12px}
.speed-latency{font-size:.85rem;color:var(--muted);overflow-wrap:anywhere;min-height:1.2em}
.speed-item.ok{color:var(--ok)}
.speed-item.fail{color:var(--danger)}
.filter-chip{display:inline-flex;align-items:center;gap:6px}
.chip-count{font-size:.75em;opacity:.75;font-variant-numeric:tabular-nums}
.dl-search-row{display:flex;gap:8px;align-items:center}
.dl-search-row input{flex:1 1 220px;min-width:0}
.downloads-head{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap}
.downloads-summary{display:flex;flex-direction:column;gap:3px;min-width:0}
.dest-line{margin:0;font-weight:650;overflow-wrap:anywhere}
.counts-line{margin:0;font-size:.85rem;color:var(--muted)}
.download-list{display:flex;flex-direction:column;gap:10px}
.dl-row{display:flex;gap:12px;background:var(--card);border:1px solid var(--border);border-left:3px solid var(--border-strong);border-radius:14px;padding:12px;align-items:flex-start;transition:border-color .15s,background .15s}
.dl-row:hover{background:var(--card-hover)}
.dl-row.state-active{border-left-color:var(--accent)}
.dl-row.state-queued{border-left-color:var(--blue)}
.dl-row.state-done{border-left-color:var(--ok)}
.dl-row.state-paused{border-left-color:var(--warn)}
.dl-row.state-failed{border-left-color:var(--danger);background:var(--error-row-bg)}
.dl-row.state-other{border-left-color:var(--border-strong)}
.dl-row.busy{opacity:.72}
.dl-thumb{width:80px;height:45px;aspect-ratio:auto;flex:0 0 80px;border-radius:10px;display:block}
.dl-thumb .thumb-img{position:absolute;inset:0}
.dl-main{flex:1;min-width:0;display:flex;flex-direction:column;gap:5px}
.dl-title{margin:0;font-size:.94rem;font-weight:650;overflow-wrap:anywhere;line-height:1.35}
.dl-meta{margin:0;font-size:.8rem;color:var(--muted);overflow-wrap:anywhere}
.dl-progress-wrap{display:flex;align-items:center;gap:10px}
.dl-progress-wrap progress{flex:1}
progress{width:100%;height:8px;accent-color:var(--accent);border:0;border-radius:999px;overflow:hidden;background:var(--strip-bg);display:block}
progress::-webkit-progress-bar{background:var(--strip-bg);border-radius:999px}
progress::-webkit-progress-value{background:linear-gradient(90deg,var(--accent),var(--blue));border-radius:999px}
progress::-moz-progress-bar{background:var(--accent);border-radius:999px}
.dl-percent{font-size:.78rem;color:var(--muted);font-variant-numeric:tabular-nums;min-width:3.2em;text-align:right}
.dl-transfer{margin:0;font-size:.78rem;color:var(--muted)}
.dl-error{margin:0;font-size:.82rem;color:var(--danger);background:var(--error-bg);border:1px solid var(--error-border);border-radius:6px;padding:5px 8px;overflow-wrap:anywhere}
.dl-actions{display:flex;gap:7px;flex-wrap:wrap;margin-top:2px}
.dl-actions button{padding:6px 11px;font-size:.8rem}
.dl-remove:hover{border-color:var(--danger);color:var(--danger)}
.settings-panel{display:flex;flex-direction:column;gap:18px}
.settings-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:16px}
.banner{background:var(--banner-bg);border-bottom:1px solid var(--banner-border);color:var(--banner-ink);padding:10px 16px;text-align:center;font-weight:600}
.banner-inline{border:1px solid var(--banner-border);border-radius:var(--radius);padding:10px 12px;text-align:left}
html:not([data-ui-mode="lite"]) .browse-controls{background:transparent;border:0;padding:0;gap:12px}
html:not([data-ui-mode="lite"]) .browse-controls .field-label{text-transform:none;letter-spacing:0;font-size:.8rem;font-weight:600}
html:not([data-ui-mode="lite"]) .search-line input{border-radius:999px;padding:11px 18px;font-size:1rem;background:var(--card)}
html:not([data-ui-mode="lite"]) .search-line button{border-radius:999px;padding:11px 20px}
html:not([data-ui-mode="lite"]) .speedtest-row{border-top:0;padding-top:0}
html:not([data-ui-mode="lite"]) .video-grid{grid-template-columns:repeat(auto-fill,minmax(270px,1fr));gap:20px}
html:not([data-ui-mode="lite"]) .video-card{background:transparent;border-color:transparent}
html:not([data-ui-mode="lite"]) .video-card:hover{background:transparent;border-color:transparent;transform:none;box-shadow:none}
html:not([data-ui-mode="lite"]) .video-card .thumb{border-radius:10px;border:1px solid var(--border)}
html:not([data-ui-mode="lite"]) .video-card .video-thumb::after{content:"▶";position:absolute;inset:0;display:flex;align-items:center;justify-content:center;background:var(--overlay-bg);color:var(--overlay-ink);font-size:1.6rem;opacity:0;transition:opacity .15s;pointer-events:none}
html:not([data-ui-mode="lite"]) .video-card .video-thumb:hover::after{opacity:1}
html:not([data-ui-mode="lite"]) .video-title{padding:10px 4px 4px;font-size:.98rem;min-height:2.6em}
html:not([data-ui-mode="lite"]) .lib-card .video-title{padding:10px 4px 4px}
html:not([data-ui-mode="lite"]) .card-actions{display:grid;grid-template-columns:1fr 1fr;gap:6px;padding:8px 4px 4px}
html:not([data-ui-mode="lite"]) .card-preview{grid-column:1/-1;background:var(--accent);border-color:var(--accent);color:var(--accent-ink);font-weight:700}
html:not([data-ui-mode="lite"]) .card-preview:hover{background:var(--accent-hover);border-color:var(--accent-hover)}
html:not([data-ui-mode="lite"]) .card-select,html:not([data-ui-mode="lite"]) .card-download{background:transparent;border-color:var(--border);color:var(--muted);font-size:.78rem;padding:7px 8px}
html:not([data-ui-mode="lite"]) .lib-card .card-actions{display:flex}
html:not([data-ui-mode="lite"]) .selection-bar{display:none}
html:not([data-ui-mode="lite"]) .selection-bar.has-selection{display:flex;position:fixed;left:50%;bottom:18px;transform:translateX(-50%);width:min(720px,calc(100vw - 32px));border-radius:18px;z-index:15;box-shadow:var(--shadow);border-color:var(--accent)}
.browse-nav-row{display:flex;gap:7px;align-items:center;flex-wrap:wrap}
.browse-nav-row .chips{flex:1 1 auto}
.filter-panel{background:var(--panel);border:1px solid var(--border);border-radius:14px;padding:14px;display:flex;flex-direction:column;gap:12px}
.browse-filter-fields{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:10px}
.filter-field{display:flex;flex-direction:column;gap:5px;min-width:0}
.browse-filter-tags-wrap{display:flex;flex-direction:column;gap:8px}
.browse-filter-tags{max-height:180px;overflow:auto;gap:6px;padding:2px}
.filter-tag-btn{font-size:.8rem;padding:4px 10px}
.browse-filter-links{display:grid;grid-template-columns:repeat(auto-fit,minmax(250px,1fr));gap:12px;max-height:230px;overflow:auto;padding-right:4px}
.filter-link-group{display:flex;flex-direction:column;gap:6px}
.filter-link-title{font-size:.78rem;text-transform:uppercase;letter-spacing:.06em;color:var(--muted);font-weight:700}
.browse-filter-actions{display:flex;align-items:center;gap:8px;flex-wrap:wrap}
.browse-filter-actions .hint{flex:1 1 200px;min-height:1.2em}
.mobile-filter-btn,.filter-sheet-head,.filter-backdrop{display:none}
.filter-sheet-title{font-weight:800;font-size:1rem}
.filter-sheet-close{padding:6px 14px;font-size:.8rem;border-radius:999px}
.browse-explore{display:flex;flex-direction:column;gap:20px}
.explore-rows{display:flex;flex-direction:column;gap:24px}
.explore-section{display:flex;flex-direction:column;gap:10px}
.explore-head{display:flex;align-items:center;justify-content:space-between;gap:10px}
.explore-title{margin:0;font-size:1.1rem;font-weight:800;letter-spacing:-.01em}
.explore-more{padding:5px 12px;font-size:.8rem;border-radius:999px;color:var(--muted)}
.explore-row{display:grid;grid-auto-flow:column;grid-auto-columns:minmax(200px,240px);gap:16px;overflow-x:auto;overflow-y:hidden;padding-bottom:6px;overscroll-behavior-x:contain;-webkit-overflow-scrolling:touch}
.explore-row .video-card{content-visibility:visible;contain-intrinsic-size:auto}
.watch-view{display:flex;flex-direction:column;gap:14px}
.watch-top{display:flex;align-items:center;gap:8px;flex-wrap:wrap}
.watch-top #watchBack{margin-right:auto}
.watch-player-panel{background:#141414;border:1px solid var(--border);border-radius:14px;overflow:hidden}
.watch-player-wrap{background:#000;position:relative}
.watch-player{width:100%;aspect-ratio:16/9;background:#000}
#watchPlayer .art-video-player{width:100%;height:100%;aspect-ratio:16/9}
#watchPlayer .art-video-player{-webkit-touch-callout:none}
.watch-speed-badge{position:absolute;top:14px;left:50%;transform:translateX(-50%);z-index:85;display:inline-flex;align-items:center;padding:6px 14px;border-radius:999px;background:#000000b3;color:#fff;font-size:.85rem;font-weight:700;letter-spacing:.02em;white-space:nowrap;pointer-events:none}
.watch-seek-preview{position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);z-index:95;display:flex;flex-direction:column;align-items:center;gap:6px;width:clamp(132px,24%,240px);padding:8px;border-radius:12px;background:#000000cc;box-shadow:0 8px 28px #000a;pointer-events:none}
.watch-seek-preview-frame{width:100%;aspect-ratio:16/9;border-radius:8px;overflow:hidden;background:#000;display:flex;align-items:center;justify-content:center}
.watch-seek-preview-frame video{width:100%;height:100%;object-fit:contain;background:#000;display:block}
.watch-seek-preview-time{margin:0;font-size:.78rem;line-height:1.2;font-weight:700;color:#fff;white-space:nowrap;font-variant-numeric:tabular-nums;text-shadow:0 1px 2px #000}
.watch-source-row{display:flex;align-items:center;gap:10px;padding:10px 14px;flex-wrap:wrap;background:var(--panel);border-top:1px solid var(--border)}
.watch-source-row label{font-size:.78rem;text-transform:uppercase;letter-spacing:.06em;color:var(--muted);font-weight:700}
.watch-source-row select{width:auto;min-width:150px}
.watch-info{display:flex;flex-direction:column;gap:10px;background:var(--panel);border:1px solid var(--border);border-radius:14px;padding:16px}
.watch-title{margin:0;font-size:1.35rem;line-height:1.35;overflow-wrap:anywhere}
.watch-meta{margin:0;font-size:.9rem;color:var(--muted);overflow-wrap:anywhere}
.watch-action-row{display:flex;align-items:center;gap:8px;flex-wrap:wrap}
.watch-like-badge{display:inline-flex;align-items:center;gap:4px;padding:5px 12px;border-radius:999px;background:var(--selected-bg);color:var(--selected-ink);font-size:.85rem;font-weight:650}
.watch-uploader{font-size:.85rem;color:var(--muted)}
.watch-desc-panel{border-top:1px solid var(--border);padding-top:10px;display:flex;flex-direction:column;gap:6px;align-items:flex-start}
.watch-desc-toggle{padding:4px 11px;font-size:.8rem;border-radius:999px;color:var(--muted)}
.watch-desc{margin:0;line-height:1.65;white-space:pre-wrap;overflow-wrap:anywhere;width:100%}
.watch-desc-panel:not(.expanded) .watch-desc{display:-webkit-box;-webkit-line-clamp:4;-webkit-box-orient:vertical;overflow:hidden}
.watch-tag-row{display:flex;align-items:flex-start;gap:10px;flex-wrap:wrap;border-top:1px solid var(--border);padding-top:10px}
.watch-tag-label{font-size:.78rem;text-transform:uppercase;letter-spacing:.06em;color:var(--muted);font-weight:700;padding-top:6px}
.watch-tags{display:flex;flex-wrap:wrap;gap:7px;flex:1}
.watch-tags:empty{display:none}
.watch-tags .chip{font-size:.82rem;padding:5px 11px}
.watch-tags button.chip{cursor:pointer}
.watch-uploader-panel{background:var(--panel);border:1px solid var(--border);border-radius:14px;overflow:hidden}
.watch-uploader-head{display:flex;align-items:center;gap:12px;width:100%;padding:12px 16px;background:var(--strip-bg);border:0;border-radius:0;text-align:left;color:var(--text);cursor:pointer}
.watch-uploader-head:hover{background:var(--card-hover)}
.watch-uploader-heading{display:flex;flex-direction:column;gap:2px;min-width:0;flex:1}
.watch-uploader-label{font-size:.72rem;text-transform:uppercase;letter-spacing:.06em;color:var(--muted);font-weight:700}
.watch-uploader-name{font-size:.98rem;font-weight:750;overflow-wrap:anywhere}
.watch-uploader-count{font-size:.8rem;color:var(--muted)}
.watch-uploader-arrow{flex:0 0 auto;font-size:1rem;line-height:1;color:var(--muted);transition:transform .15s}
.watch-uploader-panel.expanded .watch-uploader-arrow{transform:rotate(180deg)}
.watch-uploader-body{padding:12px;border-top:1px solid var(--border)}
.watch-uploader-list{display:grid;grid-template-columns:repeat(auto-fill,minmax(190px,1fr));gap:12px;max-height:520px;overflow:auto;padding-right:2px}
.watch-uploader-card{display:flex;flex-direction:column;min-width:0;background:var(--card);border:1px solid var(--border);border-radius:12px;overflow:hidden}
.watch-uploader-card.current{border-color:var(--accent);box-shadow:0 0 0 1px var(--accent)}
.watch-uploader-card .thumb{cursor:pointer;border-radius:0}
.watch-uploader-card .duration{z-index:2}
.watch-uploader-playing{position:absolute;inset:0;z-index:1;display:flex;align-items:center;justify-content:center;background:var(--overlay-bg);color:var(--overlay-ink);font-size:.78rem;font-weight:700;pointer-events:none}
.watch-uploader-title{margin:0;padding:9px 10px 10px;font-size:.88rem;line-height:1.35;font-weight:650;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden;overflow-wrap:anywhere;cursor:pointer;min-height:2.7em}
.watch-related{display:flex;flex-direction:column;gap:12px}
.watch-related-card .video-title{min-height:auto;cursor:pointer}
.watcher-view{display:flex;flex-direction:column;gap:16px}
.watcher-actions{display:flex;align-items:center;gap:8px;flex-wrap:wrap}
.watcher-progress-panel{display:flex;flex-direction:column;gap:8px}
.watcher-progress-title{margin:0;font-size:.95rem;font-weight:700;overflow-wrap:anywhere}
.watcher-site-overrides{display:flex;flex-direction:column;gap:8px}
.watcher-site-override{display:grid;grid-template-columns:minmax(90px,auto) 1fr 160px;gap:8px;align-items:center}
.watcher-site-name{font-weight:650;overflow-wrap:anywhere}
.watcher-site-tabs{margin:0}
.watcher-site-tab.active{background:var(--accent);border-color:var(--accent);color:var(--accent-ink);font-weight:700}
.watcher-site-tab.active:hover{background:var(--accent-hover)}
.watcher-group{display:flex;flex-direction:column;gap:8px;border:1px solid var(--border);border-radius:12px;padding:12px;background:var(--card)}
.watcher-group-head{display:flex;align-items:center;gap:10px;flex-wrap:wrap}
.watcher-group-head h3{margin:0 auto 0 0;font-size:.92rem;font-weight:700}
.watcher-group-select{font-size:.78rem;padding:4px 10px}
.watcher-targets{display:grid;grid-template-columns:repeat(auto-fill,minmax(190px,1fr));gap:6px 12px;max-height:340px;overflow:auto}
.watcher-target{font-weight:500;min-width:0}
.watcher-target span{overflow-wrap:anywhere}
.watcher-category-list{display:flex;flex-direction:column;gap:12px}
.watcher-log{max-height:240px;overflow:auto;white-space:pre-wrap;overflow-wrap:anywhere;font:12px/1.45 ui-monospace,Consolas,monospace;background:var(--strip-bg);border:1px solid var(--border);border-radius:10px;padding:10px;color:var(--muted);margin:0}
.watcher-log:empty{display:none}
.update-banner{display:flex;align-items:center;gap:12px;flex-wrap:wrap;margin:10px auto 0;max-width:1280px;padding:10px 16px;border:1px solid var(--accent);border-radius:12px;background:var(--selected-bg);color:var(--selected-ink)}
.update-banner-text{flex:1 1 260px;font-weight:600;overflow-wrap:anywhere}
.update-banner-actions{display:flex;gap:8px;flex-wrap:wrap}
.update-version{margin:0;font-size:.95rem;font-weight:650;overflow-wrap:anywhere}
.update-status{margin:0;font-size:.88rem;color:var(--muted);overflow-wrap:anywhere}
.update-status:empty{display:none}
.update-notes{margin:0;font-size:.85rem;color:var(--muted);white-space:pre-wrap;overflow-wrap:anywhere;max-height:180px;overflow:auto}
.update-actions{align-items:center}
.update-progress-wrap{margin-top:4px}
.update-progress{width:100%;height:10px;accent-color:var(--accent)}
.remote-links{display:flex;flex-direction:column;gap:6px}
.remote-links:empty{display:none}
.remote-link{display:block;padding:8px 10px;border:1px solid var(--border);border-radius:10px;background:var(--input-bg);font:12px/1.45 ui-monospace,Consolas,monospace;overflow-wrap:anywhere;user-select:all}
.remote-token-row{margin:0}
.remote-token{font:12px/1.45 ui-monospace,Consolas,monospace;overflow-wrap:anywhere;user-select:all}
.remote-port-row{align-items:center}
.remote-port-row input[type="number"]{width:110px}
.remote-public-row{align-items:center;margin-top:8px}
.remote-public-row input[type="url"]{flex:1 1 260px;min-width:200px}
.inline-row input[type="url"]{flex:1 1 240px}
@media (prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important}}
@media (max-width:700px){
  .app-header{backdrop-filter:none;-webkit-backdrop-filter:none;background:var(--bg)}
  .header-inner{padding:8px 12px;gap:8px;flex-wrap:nowrap;align-items:center}
  .product{font-size:1rem;min-width:0;gap:6px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
  .product-mark{font-size:.64rem;padding:1px 5px}
  .header-controls{width:auto;gap:6px;margin-left:auto;flex-wrap:nowrap}
  .tabs{position:fixed;left:0;right:0;bottom:0;z-index:30;width:100%;border-radius:0;border:0;border-top:1px solid var(--border);background:var(--header-bg);backdrop-filter:blur(16px);-webkit-backdrop-filter:blur(16px);padding:5px 4px calc(5px + env(safe-area-inset-bottom));gap:2px;overflow:visible;box-shadow:0 -4px 16px #0004}
  .tab-btn{flex:1 1 0;min-width:0;padding:8px 1px;text-align:center;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;font-size:.7rem;line-height:1.15;border-radius:10px}
  .mode-toggle{padding:6px 10px;font-size:.7rem;white-space:nowrap;border-radius:999px;flex:0 0 auto}
  .main{padding:10px 10px calc(78px + env(safe-area-inset-bottom))}
  .view{gap:12px}
  .panel{padding:12px}
  .field-row{flex-direction:column;align-items:stretch;gap:10px;min-width:0}
  .field-row > .field{width:100%;max-width:100%;min-width:0}
  .field-grow{flex:0 0 auto;width:100%;min-width:0}
  .selection-bar{padding:9px 10px}
  .selected-count{flex:1 1 100%}
  .video-grid{grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:12px}
  html:not([data-ui-mode="lite"]) .video-grid{grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:12px}
  html:not([data-ui-mode="lite"]) .video-title{font-size:.9rem}
  /* Browse: one large cover per row on phones and compact horizontal pickers. */
  #videoGrid{grid-template-columns:minmax(0,1fr);gap:16px}
  html:not([data-ui-mode="lite"]) #videoGrid{grid-template-columns:minmax(0,1fr);gap:18px}
  #videoGrid .video-card{contain-intrinsic-size:320px}
  #videoGrid .video-title{font-size:.96rem;padding:10px 8px 6px}
  html:not([data-ui-mode="lite"]) #videoGrid .video-title{font-size:1rem;padding:10px 2px 4px}
  #videoGrid .card-actions{padding:6px 8px 8px}
  html:not([data-ui-mode="lite"]) #videoGrid .card-actions{padding:8px 2px 4px}
  #videoGrid .card-actions button{padding:10px 8px;font-size:.82rem}
  .browse-controls{gap:10px}
  html:not([data-ui-mode="lite"]) .browse-controls{gap:10px}
  .browse-controls .field{gap:5px}
  .browse-controls .field-label{font-size:.72rem}
  .browse-controls .search-form .search-line{gap:6px}
  .browse-controls .search-line{flex-wrap:nowrap}
  .browse-controls .search-line input{flex:1 1 0;width:0;min-width:0;padding:10px 14px}
  .browse-controls .search-line button{flex:0 0 auto;padding:10px 16px}
  #siteSelect,#categoryList{flex-wrap:nowrap;overflow-x:auto;overscroll-behavior-x:contain;-webkit-overflow-scrolling:touch;scrollbar-width:none;padding-bottom:2px;width:100%;min-width:0;max-width:100%}
  #siteSelect::-webkit-scrollbar,#categoryList::-webkit-scrollbar{display:none}
  #siteSelect .chip,#categoryList .chip{flex:0 0 auto;white-space:nowrap}
  .browse-nav-row{flex-wrap:nowrap;align-items:center;gap:6px;overflow:hidden}
  #browseHomeBtn{flex:0 0 auto}
  #categoryList{flex:1 1 auto;min-width:0}
  .browse-controls .speedtest-row{border-top:0;padding-top:0;gap:8px}
  .mobile-filter-btn{display:inline-flex;align-items:center;justify-content:center;border-radius:999px;padding:8px 14px;font-size:.82rem;font-weight:650;background:var(--chip-bg)}
  .mobile-filter-btn[aria-expanded="true"]{background:var(--selected-bg);border-color:var(--accent);color:var(--selected-ink)}
  .filter-panel{display:none}
  .filter-panel.mobile-open{display:flex;position:fixed;left:0;right:0;bottom:0;z-index:45;max-height:84vh;max-height:84dvh;overflow-y:auto;-webkit-overflow-scrolling:touch;border-radius:18px 18px 0 0;padding:12px 14px calc(18px + env(safe-area-inset-bottom));border-color:var(--border-strong);box-shadow:0 -12px 40px #000a}
  body.filter-sheet-open{overflow:hidden}
  .filter-sheet-head{display:flex;align-items:center;justify-content:space-between;position:sticky;top:-12px;z-index:2;margin:-12px -14px 0;padding:12px 14px 8px;background:var(--panel);border-bottom:1px solid var(--border)}
  .filter-sheet-close{padding:6px 14px;font-size:.8rem;border-radius:999px}
  .filter-backdrop{display:block;position:fixed;inset:0;z-index:40;background:#000a}
  .filter-panel.mobile-open .browse-filter-fields{grid-template-columns:1fr}
  .filter-panel.mobile-open .browse-filter-tags{max-height:none;overflow:visible;flex-wrap:wrap}
  .filter-panel.mobile-open .browse-filter-links{grid-template-columns:1fr;max-height:none;overflow:visible}
  .filter-panel.mobile-open .browse-filter-actions{position:sticky;bottom:-18px;background:var(--panel);padding:10px 0 calc(6px + env(safe-area-inset-bottom));border-top:1px solid var(--border);z-index:2}
  .filter-panel.mobile-open .browse-filter-actions .hint{flex:1 1 100%;min-height:0}
  .filter-panel.mobile-open .browse-filter-actions button{flex:1 1 auto}
  .settings-grid,.browse-filter-fields,.browse-filter-links,.watcher-site-override{grid-template-columns:1fr}
  .browse-filter-links{max-height:260px}
  .explore-row{grid-auto-columns:min(82vw,340px);gap:12px;padding-bottom:8px;scrollbar-width:none}
  .explore-row::-webkit-scrollbar{display:none}
  .explore-rows{gap:18px}
  .explore-title{font-size:1rem}
  .browse-controls .speed-latency{font-size:.78rem;line-height:1.35}
  .dl-row{gap:10px;padding:10px}
  .dl-thumb{width:64px;height:36px;flex:0 0 64px;border-radius:8px}
  .dl-actions button{padding:8px 11px}
  .downloads-toolbar{gap:8px}
  .toolbar-row{gap:6px}
  .downloads-toolbar .toolbar-row button{flex:1 1 calc(50% - 4px);min-width:0;padding-left:8px;padding-right:8px}
  .downloads-toolbar .toolbar-row select{flex:1 1 100%;width:100%;min-width:0}
  .downloads-toolbar .speed-label{flex:1 1 100%}
  .watch-title{font-size:1.1rem}
  .watch-info{padding:12px}
  .watch-source-row{padding:10px 12px}
  .watch-uploader-head{padding:11px 12px}
  .watch-uploader-body{padding:10px}
  .watch-uploader-list{display:flex;flex-direction:column;gap:8px;max-height:58vh;max-height:58dvh;padding-right:0}
  .watch-uploader-card{flex:0 0 auto;flex-direction:row;align-items:stretch;border-radius:10px}
  .watch-uploader-card .thumb{flex:0 0 42%;width:42%;max-width:170px}
  .watch-uploader-title{padding:8px 10px;font-size:.85rem;min-height:0;align-self:center}
  .watch-uploader-playing{font-size:.7rem}
  html:not([data-ui-mode="lite"]) .selection-bar.has-selection{bottom:calc(58px + env(safe-area-inset-bottom))}
  .watcher-targets{grid-template-columns:repeat(auto-fill,minmax(140px,1fr))}
  .watcher-actions button{flex:1 1 auto}
  .update-banner{margin:8px 10px 0;padding:10px 12px}
  .update-actions button{flex:1 1 auto}
  .pager{gap:10px}
  .pager button{padding:9px 16px}
}
@media (max-width:420px){
  .header-inner{padding:8px 10px}
  .tab-btn{font-size:.66rem;padding:8px 1px}
  .video-title{font-size:.86rem;padding:8px 8px 4px}
  html:not([data-ui-mode="lite"]) .video-title{font-size:.88rem}
  .card-actions{padding:6px 8px 8px}
  .card-actions button{font-size:.78rem;padding:8px 6px}
  #videoGrid .video-title{font-size:.95rem;padding:10px 6px 6px}
  html:not([data-ui-mode="lite"]) #videoGrid .video-title{font-size:.98rem;padding:10px 2px 4px}
  .explore-row{grid-auto-columns:min(84vw,330px)}
  .watch-title{font-size:1rem}
  .product-mark{display:none}
}
@media (pointer:coarse){
  button,.chip,.tab-btn,.mode-toggle{touch-action:manipulation}
  input,select,textarea{font-size:16px}
  button{padding-top:9px;padding-bottom:9px}
  .chip{padding-top:8px;padding-bottom:8px}
  .card-actions button{padding:10px 8px}
  .dl-actions button{padding:9px 12px}
  .watch-desc-toggle{padding:8px 14px}
  .filter-tag-btn{padding:7px 12px}
}
@media (pointer:coarse) and (min-width:701px){
  .tab-btn{padding:10px 14px}
}
@media (display-mode:standalone){
  .app-header{padding-top:env(safe-area-inset-top)}
  .main{padding-bottom:calc(32px + env(safe-area-inset-bottom))}
  html:not([data-ui-mode="lite"]) .selection-bar.has-selection{bottom:calc(18px + env(safe-area-inset-bottom))}
}
@media (display-mode:standalone) and (max-width:700px){
  .main{padding-bottom:calc(84px + env(safe-area-inset-bottom))}
  html:not([data-ui-mode="lite"]) .selection-bar.has-selection{bottom:calc(60px + env(safe-area-inset-bottom))}
}
'''

CSS = CSS + '\n' + ARTPLAYER_CSS


JS = r'''"use strict";
const I18N = {
  "en": {
    "tabBrowse": "Browse", "tabDownloads": "Downloads", "tabLibrary": "Library", "tabHistory": "History", "tabSettings": "Settings", "tabsLabel": "Sections",
    "siteLabel": "Site", "categoriesLabel": "Categories", "videosLabel": "Videos", "pagerLabel": "Pagination",
    "searchLabel": "Search query", "searchPlaceholder": "Search videos…", "search": "Search", "selectedCount": "{n} selected",
    "downloadSelected": "Download selected", "clearSelection": "Clear selection", "prev": "Previous", "next": "Next",
    "pageN": "Page {n}", "loading": "Loading…", "noCategories": "No categories", "noResults": "No results",
    "blocked": "Access blocked — try another mirror or later.", "noPreview": "No preview", "select": "Select", "selected": "Selected",
    "previewOpen": "Preview ↗", "download": "Download", "urlsLabel": "Video URLs (one per line)", "urlsPlaceholder": "Paste one URL per line", "urlsRequired": "Enter at least one URL",
    "addDownloads": "Add downloads", "resolutionLabel": "Resolution", "resHighest": "Highest", "resLowest": "Lowest",
    "downloadingTo": "Downloading to: {dest}", "countsLine": "{total} total · {active} active · {pending} pending", "clearFinished": "Clear finished", "downloadsEmpty": "No downloads yet.",
    "downloadListLabel": "Download list", "downloadProgress": "Download progress", "destLabel": "Download folder", "save": "Save",
    "chooseFolder": "Choose folder…", "openFolder": "Open folder", "chooseFolderFailed": "Could not choose folder", "openFolderFailed": "Could not open folder",
    "workersLabel": "Segment workers", "concurrencyLabel": "Concurrent downloads", "languageLabel": "Language", "invalidWorkers": "Workers must be 1–16",
    "invalidConcurrency": "Concurrency must be 1–32", "fastEngineLabel": "Fast engine (multi-connection)", "fastConnectionsLabel": "Peak connections", "invalidFastConnections": "Connections must be 4–64", "saved": "Saved", "actionPause": "Pause", "actionResume": "Resume",
    "actionRetry": "Retry", "remove": "Remove", "authError": "Session expired. Please reopen the app.", "noToken": "Missing access token. Reopen the app from the launcher.",
    "requestFailed": "Request failed",
    "generalHeading": "General", "downloadHeading": "Download", "subtitlesHeading": "Subtitles", "proxyHeading": "Proxy", "cfHeading": "Cloudflare override",
    "themeLabel": "Theme", "themeSystem": "System", "themeLight": "Light", "themeDark": "Dark",
    "filenameModeLabel": "Filename mode", "filenameFullTitle": "Full title", "filenameCodeOnly": "Code only",
    "filenameTemplateLabel": "Filename template", "filenameTemplateRequired": "Enter a filename template",
    "speedLimitLabel": "Speed limit (Mbps)", "invalidSpeedLimit": "Speed limit must be 0–10000",
    "autoRetryLabel": "Auto retry count", "invalidAutoRetry": "Auto retry must be 0–10",
    "minFreeLabel": "Minimum free space (GB)", "invalidMinFree": "Minimum free space must be 0–1024",
    "notifyLabel": "Notify when complete",
    "subtitleLabel": "Subtitle", "subtitleNone": "Off", "subtitleJa": "Japanese (JA)", "subtitleEn": "English (EN)", "subtitleZh": "Chinese (ZH)", "subtitleAll": "JA+EN+ZH (all)",
    "recognitionQualityLabel": "Recognition quality", "rqAuto": "Auto", "rqQuality": "Quality", "rqBalanced": "Balanced", "rqFast": "Fast",
    "proxyUrlLabel": "Proxy URL", "useSystemProxy": "Use Windows proxy", "clearProxy": "Clear",
    "proxyManual": "Manual proxy enabled", "proxySystemDetected": "Using Windows system proxy: {url}",
    "proxySystemPac": "Windows proxy uses a PAC/script URL; set a manual proxy.", "proxySystemInvalid": "Windows proxy settings are invalid.",
    "proxySystemDisabled": "No Windows proxy configured.", "proxyDirect": "Direct connection (no proxy)",
    "cfHostLabel": "Host", "cfLoad": "Load", "cfCookieLabel": "cf_clearance cookie", "cfUserAgentLabel": "User-Agent", "cfClear": "Clear",
    "cfHosts": "Saved overrides: {hosts}", "cfNone": "No overrides saved", "cfHostRequired": "Enter a host first",
    "saveToLabel": "Save to", "browseShort": "Browse…", "openShort": "Open", "clearSearch": "Clear search",
    "downloadAll": "Download all", "retryAll": "Retry all", "speedLimitShort": "Speed limit", "unlimited": "Unlimited",
    "pauseAll": "Pause all", "cancelAll": "Cancel all", "clearList": "Clear list",
    "subtitleLocal": "Add local videos", "importUrls": "Import URL file…", "pasteUrls": "Paste URLs", "exportQueue": "Export queue",
    "queueFilterAll": "All", "queueFilterActive": "Active", "queueFilterQueued": "Queued",
    "queueFilterFailed": "Failed", "queueFilterDone": "Done", "queueFilterPaused": "Paused",
    "queueSearchPlaceholder": "Search queue…", "dlNoMatches": "No downloads match the current filter.",
    "dlFooterDone": "Done {done} · Showing {shown} / {total}",
    "startedCount": "Started {n} downloads", "retriedCount": "Retrying {n} item(s)", "pausedCount": "Paused {n} downloads",
    "cancelAllConfirm": "Cancel all active and pending downloads?", "clearQueueConfirm": "Clear the entire download list?",
    "exportComplete": "Queue exported", "pasteUnavailable": "Clipboard is unavailable.",
    "subtitleLocalNeedMode": "Enable a subtitle mode in Settings first.",
    "speedTest": "Speed test", "speedTesting": "Testing latency…", "speedTestFailed": "Speed test failed", "speedTestUnreachable": "unreachable",
    "hintTimeout": "Timed out — try checking your proxy (e.g. Clash) or switching node, then retry.",
    "hintProxy": "Connection failed or proxy unavailable — try checking that Clash/proxy is running, or switch node, then retry.",
    "hintDns": "DNS lookup failed — try checking your network or switching node/DNS, then retry.",
    "hintSsl": "TLS/certificate error — try checking the system clock or proxy certificate settings.",
    "hintBlocked": "Request blocked — try switching node/mirror, or import a cf_clearance cookie in Settings.",
    "hintServer": "Site server error — try again later or switch node.",
    "hintUnreachable": "Site unreachable — try checking your proxy or node, then retry.",
    "hintNetwork": "Network request failed — try checking your connection and proxy settings, then retry.",
    "hintSpeedTest": "Speed test failed — try checking the proxy or node in Settings, then retry.",
    "libraryLabel": "Library", "librarySearchPlaceholder": "Search library…", "libraryRefresh": "Refresh", "libraryEmpty": "No downloaded videos yet.",
    "libraryLoading": "Loading library…", "libraryCoversWorking": "Downloading missing covers…",
    "librarySummary": "{n} video(s)", "libraryMissingCovers": "{n} missing cover(s)",
    "libraryCoversSummary": "Covers updated: {downloaded} downloaded, {failed} failed",
    "libraryNoMatch": "No videos match the search.", "libraryPlay": "Play", "libraryNotFound": "No matching local video was found.",
    "libraryShowing": "Showing {shown} of {total}",
    "lowTrafficMode": "Low-traffic mode", "watch": "▶ Watch",
    "clashHeading": "Clash node test", "clashModeLabel": "Controller mode", "clashModeAuto": "Auto",
    "clashModeHttp": "HTTP address", "clashModePipe": "Named pipe", "clashControllerLabel": "Controller address",
    "clashControllerPlaceholder": "127.0.0.1:9090", "clashSecretLabel": "Secret", "clashPipeLabel": "Pipe name",
    "clashPipePlaceholder": "auto-detect", "clashGroupLabel": "Proxy group", "clashGroupAuto": "Auto (active group)",
    "clashTimeoutLabel": "Delay timeout (ms)", "clashConcurrencyLabel": "Test concurrency",
    "clashAutoLabel": "Auto test interval (min, 0 = off)", "clashSave": "Save Clash settings",
    "clashRefresh": "Refresh groups", "clashTest": "Test all nodes × sites", "clashNode": "Node",
    "clashConnected": "Clash controller: {transport} · {endpoint} ({version}) · group {group} ({count} nodes)",
    "clashUnavailable": "Cannot reach the Clash controller. Make sure Clash is running and check the controller settings.",
    "clashProgress": "Testing {done}/{total}…", "clashDone": "Done: {ok} available, {blocked} blocked, {skipped} not tested, {failed} unavailable ({total} checks)",
    "clashFailed": "Test failed: {error}", "clashFailCell": "unavailable", "clashBlockedCell": "blocked", "clashSkippedCell": "not tested",
    "clashSaved": "Clash settings saved", "clashDisabled": "Clash integration is off.",
    "clashEnabledLabel": "Enable Clash integration",
    "clashDeepLabel": "Real connectivity check (Cloudflare) — temporarily switches the active node while testing",
    "clashResultsLabel": "Node availability results",
    "historyLabel": "Watch history", "historySearchPlaceholder": "Search history…", "historyClear": "Clear history",
    "historyEmpty": "No watch history yet.", "historyLoading": "Loading history…", "historyCount": "{n} item(s)",
    "historyShowing": "Showing {shown} of {total}", "historyNoMatch": "No history items match the search.",
    "historyClearConfirm": "Clear the whole watch history?",
    "watchBack": "← Back", "watchSourceLabel": "Source", "watchRelated": "Related videos",
    "watchNoSource": "No playable source found.", "watchViews": "{n} views", "watchLikes": "Likes: {n}",
    "watchUploader": "Uploader: {name}", "watchDate": "Released: {date}", "watchDuration": "Duration: {duration}",
    "watchShowMore": "Show more", "watchShowLess": "Show less", "watchDescription": "Description",
    "watchGenresLabel": "Genres", "watchTagsLabel": "Tags", "watchPlaybackFailed": "Playback failed. Try another source or line.",
    "hlsLoadFailed": "Could not load the video player.",
    "watchSpeedBoost": "3× speed",
    "watchUploaderLabel": "Uploader", "watchUploaderVideosLabel": "Uploader videos",
    "watchUploaderCount": "{n} videos", "watchUploaderCountPartial": "Showing {shown} of {total}",
    "watchUploaderPlaying": "▶ Now playing",
    "browseHome": "Home", "browseTagSearchPlaceholder": "Search tags…", "browseTagEmpty": "No matching tags.",
    "filterGenre": "Type", "filterSort": "Sort", "filterDate": "Release date", "filterDuration": "Duration",
    "filterTags": "Tags", "filterHotTime": "Hot time", "filterCategory": "Category", "filterAny": "Any",
    "applyFilters": "Apply filters", "resetFilters": "Reset", "exploreMore": "More",
    "browseFilters": "Filters", "browseFiltersDone": "Done",
    "filtersEmpty": "Choose at least one filter or enter a search term.",
    "missavFilterNeedsQuery": "Enter a search term to use MissAV filters.",
    "tabWatcher": "Watcher", "watcherStart": "Start monitoring", "watcherStop": "Stop", "watcherScanNow": "Check now",
    "watcherSettingsHeading": "Watcher settings", "watcherOutputLabel": "Save videos to",
    "watcherBaselineLabel": "Baseline date", "watcherBaselineHint": "Only videos on or after this date are downloaded.",
    "watcherVersionLabel": "MissAV version preference", "watcherVersionChinese": "Chinese subtitle",
    "watcherVersionUncensored": "Uncensored", "watcherVersionStandard": "Standard",
    "watcherVersionEnglish": "English subtitle", "watcherVersionReducingMosaic": "Reducing mosaic",
    "watcherVersionAll": "All versions", "watcherHuangguoCollection": "Download Huangguo series as a collection",
    "watcherScheduleHeading": "Scan schedule", "watcherScheduleModeLabel": "Schedule mode",
    "watcherScheduleInterval": "Every N hours", "watcherScheduleDaily": "Daily at",
    "watcherScheduleHoursLabel": "Interval (hours, 1–168)", "watcherScheduleTimeLabel": "Local time (HH:MM)",
    "watcherNextScan": "Next scan: {when}", "watcherDueNow": "Due now",
    "watcherSharedHint": "Resolution, filename mode, workers, speed limit, recognition quality, proxy, theme and language are shared with the browser and configured in Settings.",
    "watcherOpenSettings": "Open Settings", "watcherCategoriesHeading": "Categories to watch",
    "watcherCategorySearchPlaceholder": "Filter categories…", "watcherSelectGroup": "Select all",
    "watcherCategoryEmpty": "No matching categories.", "watcherActivityHeading": "Activity",
    "watcherProgressIdle": "Idle", "watcherPreparing": "Preparing…", "watcherSubtitleProcessing": "Processing subtitles…",
    "watcherScanProgress": "Scanning {site} · {category} (page {page}) · {count} candidates",
    "watcherCandidates": "{n} candidate(s)", "watcherNoTargets": "Select at least one category.",
    "watcherInvalidDate": "Baseline date must be YYYY-MM-DD.", "watcherInvalidHours": "Interval must be 1–168 hours.",
    "watcherInvalidTime": "Time must be HH:MM.", "watcherSiteOverrides": "Per-site folder/date overrides",
    "watcherSiteFolderPlaceholder": "Use default folder", "watcherSiteDatePlaceholder": "Use default date",
    "updateHeading": "Updates", "updateCurrent": "Current version: {version}",
    "updateCheck": "Check for updates", "updateChecking": "Checking for updates…",
    "updateUpToDate": "You are on the latest version.", "updateAvailable": "New version available: {version}",
    "updateNow": "Update now", "updateLater": "Later",
    "updateBannerText": "New version {version} is available (current: {current}).",
    "updateDownloading": "Downloading update… {pct}%", "updateDownloadingUnknown": "Downloading update…",
    "updateRestarting": "Update installed. Restarting…",
    "updateRestartRequired": "Update downloaded. Restart to finish installing.",
    "updateRestartNow": "Restart now",
    "updateCheckFailed": "Could not check for updates. Try again later.",
    "updateFailed": "Update failed. Try again later.",
    "updateUnsupported": "Automatic updates require the packaged app.",
    "updateNotesLabel": "Release notes",
    "remoteHeading": "Phone / remote access",
    "remoteHint": "Open this app on your phone over the local network or Tailscale. Keep the access token private; use Tailscale/HTTPS or a trusted network instead of exposing the port to the internet.",
    "remoteEnabledLabel": "Enable phone/remote access",
    "remotePortLabel": "Port",
    "remoteRefresh": "Refresh",
    "remoteRunning": "Remote access is on (port {port}). Open one of the links below on your phone.",
    "remoteBindFailed": "Could not listen on port {port}. Choose another port or check that it is not in use.",
    "remoteStopped": "Remote access is off.",
    "remoteNoAddress": "No LAN address detected. Connect this computer to Wi-Fi / Ethernet or Tailscale.",
    "remoteTokenLabel": "Access token:",
    "remoteInvalidPort": "Port must be 1024–65535.",
    "remotePwaHint": "To install it like an app (PWA), open an HTTPS link such as Tailscale Serve or Cloudflare Tunnel, then use your browser's Add to Home Screen.",
    "remotePublicUrlLabel": "Public HTTPS address (optional)",
    "remotePublicUrlHint": "For Cloudflare Tunnel or an HTTPS reverse proxy, enter the public https origin; it is saved and shown as a pairing link. The tunnel must forward to this port.",
    "remoteInvalidPublicUrl": "Enter an https:// address without a path, query or fragment.",
    "remoteRotate": "Regenerate token",
    "remoteRotateConfirm": "Regenerate the access token? Every paired phone or browser will need the new link.",
    "importFileTooLarge": "File is too large (max 512 KB).",
    "remoteSaveFailed": "Remote access settings could not be saved to disk."
  },
  "zh": {
    "tabBrowse": "浏览", "tabDownloads": "下载", "tabLibrary": "库存", "tabHistory": "历史", "tabSettings": "设置", "tabsLabel": "分区",
    "siteLabel": "站点", "categoriesLabel": "分类", "videosLabel": "视频", "pagerLabel": "分页",
    "searchLabel": "搜索关键词", "searchPlaceholder": "搜索视频…", "search": "搜索", "selectedCount": "已选 {n} 项",
    "downloadSelected": "下载所选", "clearSelection": "清除所选", "prev": "上一页", "next": "下一页",
    "pageN": "第 {n} 页", "loading": "加载中…", "noCategories": "没有分类", "noResults": "没有结果",
    "blocked": "访问被拦截，请稍后或更换镜像重试。", "noPreview": "无预览", "select": "选择", "selected": "已选择",
    "previewOpen": "预览 ↗", "download": "下载", "urlsLabel": "视频网址（每行一个）", "urlsPlaceholder": "粘贴视频网址，每行一个", "urlsRequired": "请至少输入一个网址",
    "addDownloads": "添加下载", "resolutionLabel": "分辨率", "resHighest": "最高", "resLowest": "最低",
    "downloadingTo": "下载目录：{dest}", "countsLine": "共 {total} 项 · 进行中 {active} · 等待 {pending}", "clearFinished": "清除已完成", "downloadsEmpty": "暂无下载任务。",
    "downloadListLabel": "下载列表", "downloadProgress": "下载进度", "destLabel": "下载目录", "save": "保存",
    "chooseFolder": "选择文件夹…", "openFolder": "打开文件夹", "chooseFolderFailed": "无法选择文件夹", "openFolderFailed": "无法打开文件夹",
    "workersLabel": "分段线程", "concurrencyLabel": "同时下载数", "languageLabel": "语言", "invalidWorkers": "线程数需在 1–16 之间",
    "invalidConcurrency": "同时下载数需在 1–32 之间", "fastEngineLabel": "高速引擎（多连接分段）", "fastConnectionsLabel": "峰值连接数", "invalidFastConnections": "连接数需在 4–64 之间", "saved": "已保存", "actionPause": "暂停", "actionResume": "继续",
    "actionRetry": "重试", "remove": "移除", "authError": "会话已失效，请重新打开应用。", "noToken": "缺少访问令牌，请从启动器重新打开应用。",
    "requestFailed": "请求失败",
    "generalHeading": "常规", "downloadHeading": "下载", "subtitlesHeading": "字幕", "proxyHeading": "代理", "cfHeading": "Cloudflare 覆盖",
    "themeLabel": "主题", "themeSystem": "跟随系统", "themeLight": "浅色", "themeDark": "深色",
    "filenameModeLabel": "文件命名方式", "filenameFullTitle": "完整标题", "filenameCodeOnly": "仅番号",
    "filenameTemplateLabel": "文件名模板", "filenameTemplateRequired": "请输入文件名模板",
    "speedLimitLabel": "限速（Mbps）", "invalidSpeedLimit": "限速需在 0–10000 之间",
    "autoRetryLabel": "自动重试次数", "invalidAutoRetry": "自动重试次数需在 0–10 之间",
    "minFreeLabel": "最小剩余空间（GB）", "invalidMinFree": "最小剩余空间需在 0–1024 之间",
    "notifyLabel": "完成后通知",
    "subtitleLabel": "字幕", "subtitleNone": "关闭", "subtitleJa": "日语（JA）", "subtitleEn": "英语（EN）", "subtitleZh": "中文（ZH）", "subtitleAll": "全部（JA+EN+ZH）",
    "recognitionQualityLabel": "识别质量", "rqAuto": "自动", "rqQuality": "高质量", "rqBalanced": "均衡", "rqFast": "快速",
    "proxyUrlLabel": "代理地址", "useSystemProxy": "使用 Windows 代理", "clearProxy": "清除",
    "proxyManual": "已启用手动代理", "proxySystemDetected": "正在使用 Windows 系统代理：{url}",
    "proxySystemPac": "Windows 代理使用 PAC/脚本地址，请改用手动代理。", "proxySystemInvalid": "Windows 代理设置无效。",
    "proxySystemDisabled": "未配置 Windows 系统代理。", "proxyDirect": "直接连接（不使用代理）",
    "cfHostLabel": "主机", "cfLoad": "加载", "cfCookieLabel": "cf_clearance Cookie", "cfUserAgentLabel": "User-Agent（用户代理）", "cfClear": "清除",
    "cfHosts": "已保存的覆盖：{hosts}", "cfNone": "未保存任何覆盖", "cfHostRequired": "请先输入主机名",
    "saveToLabel": "保存到", "browseShort": "浏览…", "openShort": "打开", "clearSearch": "清除搜索",
    "downloadAll": "全部下载", "retryAll": "全部重试", "speedLimitShort": "限速", "unlimited": "不限速",
    "pauseAll": "全部暂停", "cancelAll": "全部取消", "clearList": "清空",
    "subtitleLocal": "旧视频字幕", "importUrls": "导入网址", "pasteUrls": "粘贴网址", "exportQueue": "导出列表",
    "queueFilterAll": "全部", "queueFilterActive": "进行中", "queueFilterQueued": "排队中",
    "queueFilterFailed": "失败", "queueFilterDone": "历史记录", "queueFilterPaused": "已暂停",
    "queueSearchPlaceholder": "搜索队列…", "dlNoMatches": "没有符合当前筛选的下载任务。",
    "dlFooterDone": "已完成 {done} · 显示 {shown} / 共 {total}",
    "startedCount": "已开始 {n} 个下载", "retriedCount": "已开始重试 {n} 项", "pausedCount": "已暂停 {n} 个下载",
    "cancelAllConfirm": "取消所有进行中和等待中的下载？", "clearQueueConfirm": "清空整个下载列表？",
    "exportComplete": "队列已导出", "pasteUnavailable": "剪贴板不可用。",
    "subtitleLocalNeedMode": "请先在设置中启用字幕模式。",
    "speedTest": "测速", "speedTesting": "测速中…", "speedTestFailed": "测速失败", "speedTestUnreachable": "不可达",
    "hintTimeout": "连接超时，请尝试检查代理（如 Clash）或切换节点后重试。",
    "hintProxy": "连接失败或代理不可用，请尝试确认 Clash/代理正在运行，或切换节点后重试。",
    "hintDns": "域名解析失败，请尝试检查网络，或切换节点/DNS 后重试。",
    "hintSsl": "TLS/证书校验失败，请尝试检查系统时间或代理证书设置。",
    "hintBlocked": "请求被拦截，请尝试切换节点或镜像，或在设置中导入 cf_clearance Cookie。",
    "hintServer": "站点服务器暂时出错，请尝试稍后重试或切换节点。",
    "hintUnreachable": "无法连接到站点，请尝试检查代理或节点是否可用后重试。",
    "hintNetwork": "网络请求失败，请尝试检查网络连接和代理设置后重试。",
    "hintSpeedTest": "测速失败，请尝试检查设置中的代理或节点后重试。",
    "libraryLabel": "库存", "librarySearchPlaceholder": "搜索库存…", "libraryRefresh": "刷新库存", "libraryEmpty": "库存里还没有视频。",
    "libraryLoading": "正在读取库存…", "libraryCoversWorking": "正在补全封面…",
    "librarySummary": "共 {n} 个视频", "libraryMissingCovers": "缺 {n} 张封面",
    "libraryCoversSummary": "封面补全完成：下载 {downloaded} 张，失败 {failed} 张",
    "libraryNoMatch": "没有符合条件的视频。", "libraryPlay": "播放", "libraryNotFound": "未找到对应的本地视频文件。",
    "libraryShowing": "显示 {shown} / 共 {total}",
    "lowTrafficMode": "低流量模式", "watch": "▶ 观看",
    "clashHeading": "Clash 节点测试", "clashModeLabel": "控制器方式", "clashModeAuto": "自动",
    "clashModeHttp": "HTTP 地址", "clashModePipe": "命名管道", "clashControllerLabel": "控制器地址",
    "clashControllerPlaceholder": "127.0.0.1:9090", "clashSecretLabel": "密钥（Secret）", "clashPipeLabel": "管道名",
    "clashPipePlaceholder": "留空自动发现", "clashGroupLabel": "代理分组", "clashGroupAuto": "自动（当前生效分组）",
    "clashTimeoutLabel": "延迟超时（毫秒）", "clashConcurrencyLabel": "测试并发数",
    "clashAutoLabel": "自动测试间隔（分钟，0 关闭）", "clashSave": "保存 Clash 设置",
    "clashRefresh": "刷新分组", "clashTest": "测试全部节点 × 站点", "clashNode": "节点",
    "clashConnected": "Clash 控制接口：{transport} · {endpoint}（{version}）· 分组 {group}（{count} 个节点）",
    "clashUnavailable": "无法连接 Clash 控制接口，请确认 Clash 正在运行并检查控制器设置。",
    "clashProgress": "测试中 {done}/{total}…", "clashDone": "测试完成：{ok} 个可用，{blocked} 个被拦截，{skipped} 个未测，{failed} 个不可用（共 {total} 项）",
    "clashFailed": "测试失败：{error}", "clashFailCell": "不可用", "clashBlockedCell": "被拦截", "clashSkippedCell": "未测",
    "clashSaved": "Clash 设置已保存", "clashDisabled": "Clash 功能已关闭。",
    "clashEnabledLabel": "启用 Clash 功能",
    "clashDeepLabel": "实际连通性检测（Cloudflare）——测试时会临时切换当前节点",
    "clashResultsLabel": "节点可用性结果",
    "historyLabel": "观看历史", "historySearchPlaceholder": "搜索历史…", "historyClear": "清空历史",
    "historyEmpty": "还没有观看记录。", "historyLoading": "正在读取历史…", "historyCount": "{n} 条记录",
    "historyShowing": "显示 {shown} / 共 {total}", "historyNoMatch": "没有符合条件的记录。",
    "historyClearConfirm": "清空全部观看历史？",
    "watchBack": "← 返回", "watchSourceLabel": "清晰度", "watchRelated": "相关视频",
    "watchNoSource": "没有可用的播放源。", "watchViews": "{n} 次观看", "watchLikes": "点赞：{n}",
    "watchUploader": "上传者：{name}", "watchDate": "上架：{date}", "watchDuration": "时长：{duration}",
    "watchShowMore": "展开更多", "watchShowLess": "收起", "watchDescription": "简介",
    "watchGenresLabel": "类型", "watchTagsLabel": "标签", "watchPlaybackFailed": "播放失败，请尝试切换清晰度或线路。",
    "hlsLoadFailed": "无法加载视频播放器。",
    "watchSpeedBoost": "3× 倍速播放中",
    "watchUploaderLabel": "作者", "watchUploaderVideosLabel": "作者视频",
    "watchUploaderCount": "{n} 部视频", "watchUploaderCountPartial": "显示 {shown} / 共 {total} 部",
    "watchUploaderPlaying": "▶ 正在播放",
    "browseHome": "首页", "browseTagSearchPlaceholder": "搜索标签…", "browseTagEmpty": "没有匹配的标签。",
    "filterGenre": "类型", "filterSort": "排序方式", "filterDate": "发布日期", "filterDuration": "时长",
    "filterTags": "标签", "filterHotTime": "热门时间", "filterCategory": "分类", "filterAny": "全部",
    "applyFilters": "应用筛选", "resetFilters": "重置", "exploreMore": "查看全部",
    "browseFilters": "筛选", "browseFiltersDone": "完成",
    "filtersEmpty": "请至少选择一个筛选条件或输入搜索词。",
    "missavFilterNeedsQuery": "MissAV 的筛选需要先输入搜索词。",
    "tabWatcher": "追踪", "watcherStart": "开始监控", "watcherStop": "停止", "watcherScanNow": "立即检查",
    "watcherSettingsHeading": "追踪设置", "watcherOutputLabel": "保存目录",
    "watcherBaselineLabel": "基准日期", "watcherBaselineHint": "只下载该日期及之后的影片。",
    "watcherVersionLabel": "MissAV 版本偏好", "watcherVersionChinese": "中文字幕",
    "watcherVersionUncensored": "无码流出", "watcherVersionStandard": "标准版",
    "watcherVersionEnglish": "英文字幕", "watcherVersionReducingMosaic": "破坏版",
    "watcherVersionAll": "全部版本", "watcherHuangguoCollection": "黄果按合集下载",
    "watcherScheduleHeading": "扫描计划", "watcherScheduleModeLabel": "计划模式",
    "watcherScheduleInterval": "每隔（小时）", "watcherScheduleDaily": "每天定时",
    "watcherScheduleHoursLabel": "间隔（小时，1–168）", "watcherScheduleTimeLabel": "本地时间（HH:MM）",
    "watcherNextScan": "下次扫描：{when}", "watcherDueNow": "即将扫描",
    "watcherSharedHint": "清晰度、命名方式、线程、限速、识别质量、代理、主题与语言与浏览页共用，请在设置页配置。",
    "watcherOpenSettings": "打开设置", "watcherCategoriesHeading": "追踪分类",
    "watcherCategorySearchPlaceholder": "筛选分类…", "watcherSelectGroup": "全选",
    "watcherCategoryEmpty": "没有符合条件的分类。", "watcherActivityHeading": "活动日志",
    "watcherProgressIdle": "空闲", "watcherPreparing": "准备中…", "watcherSubtitleProcessing": "正在处理字幕…",
    "watcherScanProgress": "正在扫描 {site} · {category}（第 {page} 页）· 候选 {count} 个",
    "watcherCandidates": "候选 {n} 个", "watcherNoTargets": "请至少选择一个分类。",
    "watcherInvalidDate": "基准日期格式应为 YYYY-MM-DD。", "watcherInvalidHours": "间隔需为 1–168 小时。",
    "watcherInvalidTime": "时间格式应为 HH:MM。", "watcherSiteOverrides": "站点单独目录/日期",
    "watcherSiteFolderPlaceholder": "使用默认目录", "watcherSiteDatePlaceholder": "使用默认日期",
    "updateHeading": "更新", "updateCurrent": "当前版本：{version}",
    "updateCheck": "检查更新", "updateChecking": "正在检查更新…",
    "updateUpToDate": "已是最新版本。", "updateAvailable": "发现新版本：{version}",
    "updateNow": "立即更新", "updateLater": "稍后",
    "updateBannerText": "发现新版本 {version}（当前 {current}）。",
    "updateDownloading": "正在下载更新… {pct}%", "updateDownloadingUnknown": "正在下载更新…",
    "updateRestarting": "更新已安装，正在重启…",
    "updateRestartRequired": "更新已下载，重启即可完成安装。",
    "updateRestartNow": "立即重启",
    "updateCheckFailed": "检查更新失败，请稍后重试。",
    "updateFailed": "更新失败，请稍后重试。",
    "updateUnsupported": "自动更新需要在打包版程序中使用。",
    "updateNotesLabel": "更新内容",
    "remoteHeading": "手机 / 远程访问",
    "remoteHint": "在局域网、Tailscale 或 Cloudflare Tunnel 等 HTTPS 隧道下用手机打开本应用。请妥善保管访问令牌，切勿把原始 HTTP 端口直接转发到公网。",
    "remoteEnabledLabel": "启用手机/远程访问",
    "remotePortLabel": "端口",
    "remoteRefresh": "刷新",
    "remoteRunning": "远程访问已开启（端口 {port}）。请在手机浏览器中打开下面的链接。",
    "remoteBindFailed": "无法监听端口 {port}，请更换端口或检查端口是否被占用。",
    "remoteStopped": "远程访问已关闭。",
    "remoteNoAddress": "未检测到局域网地址，请确认电脑已连接 Wi-Fi / 以太网或 Tailscale。",
    "remoteTokenLabel": "访问令牌：",
    "remoteInvalidPort": "端口需在 1024–65535 之间。",
    "remotePwaHint": "如需像 App 一样安装到桌面（PWA），请通过 HTTPS（例如 Tailscale Serve 或 Cloudflare Tunnel）打开链接，再在浏览器菜单中选择「添加到主屏幕」。",
    "remotePublicUrlLabel": "公网 HTTPS 地址（可选）",
    "remotePublicUrlHint": "使用 Cloudflare Tunnel 或 HTTPS 反向代理时，填写公网 https 地址；保存后会显示为配对链接。隧道需要转发到本端口。",
    "remoteInvalidPublicUrl": "请输入不带路径、查询或片段的 https:// 地址。",
    "remoteRotate": "重新生成令牌",
    "remoteRotateConfirm": "重新生成访问令牌？所有已配对的手机或浏览器都需要使用新链接。",
    "importFileTooLarge": "文件过大（最大 512 KB）。",
    "remoteSaveFailed": "无法将远程访问设置保存到磁盘。"
  }
};

const POLL_MS = 2000;
const THUMB_CONCURRENCY = 6;
const THUMB_CACHE_MAX = 300;
const LIB_COVER_CONCURRENCY = 4;
const LIB_COVER_CACHE_MAX = 200;
const ACTION_KEYS = {"pause": "actionPause", "resume": "actionResume", "retry": "actionRetry"};
const DL_CATEGORIES = ["active", "queued", "failed", "done", "paused", "other"];
const DL_FILTERS = ["all", "active", "queued", "failed", "done", "paused"];
const PREF_FIELD_KEYS = [
  "dest", "resolution", "max_workers", "concurrency", "lang", "theme",
  "filename_mode", "filename_template", "speed_limit_mbps", "auto_retry_count",
  "minimum_free_gb", "notify_on_complete", "subtitle", "recognition_quality", "proxy_url",
  "fast_engine", "fast_connections"
];
const $ = id => document.getElementById(id);

function hasBridge(name) {
  const bridge = window.pywebview && window.pywebview.api;
  return Boolean(bridge && typeof bridge[name] === "function");
}

const state = {
  token: "",
  initialUrl: "",
  lang: "en",
  langCode: "en",
  tab: "browse",
  sites: [],
  languages: [],
  prefs: {},
  themeQuery: null,
  cfHosts: [],
  cfLoaded: false,
  site: "",
  mode: "",
  base: "",
  searchQuery: "",
  page: 1,
  hasNext: false,
  pageLoading: false,
  categories: [],
  selected: new Set(),
  selectedMeta: new Map(),
  selectionBusy: false,
  generation: 0,
  catSeq: 0,
  searchSeq: 0,
  pageSeq: 0,
  cardByUrl: new Map(),
  thumbCache: new Map(),
  thumbFailed: new Set(),
  thumbHigh: [],
  thumbLow: [],
  thumbActive: 0,
  thumbObserver: null,
  thumbInfo: new WeakMap(),
  authStopped: false,
  pollStopped: false,
  pollTimer: null,
  pollInFlight: false,
  pollQueued: false,
  snapshot: null,
  snapshotEpoch: 0,
  rows: new Map(),
  dlFilter: "all",
  dlQuery: "",
  settingsTimer: null,
  browseStatus: null,
  categoriesStatus: null,
  addStatus: null,
  downloadsStatus: null,
  settingsStatus: null,
  update: null,
  updateBusy: false,
  updateDismissed: false,
  updatePollTimer: null,
  updatePollBusy: false,
  updateCheckPolls: 0,
  remote: null,
  remoteBusy: false,
  remoteLoaded: false,
  remoteNotice: "",
  authStatus: null,
  speedtestBusy: false,
  speedtestStatus: null,
  libraryItems: [],
  libraryMeta: null,
  libraryLoaded: false,
  libraryBusy: false,
  libraryCoversBusy: false,
  libQuery: "",
  libStatus: null,
  libCoverCache: new Map(),
  libCoverLoading: new Set(),
  libCoverTargets: new Map(),
  libCoverQueue: [],
  libCoverActive: 0,
  libObserver: null,
  libGen: 0,
  libSearchTimer: null,
  historyItems: [],
  historyLoaded: false,
  historyBusy: false,
  histQuery: "",
  histStatus: null,
  histSearchTimer: null,
  categoryCache: new Map(),
  filters: null,
  filterCache: new Map(),
  filterSelection: {},
  filterSeq: 0,
  filterTagQuery: "",
  tagSearchTimer: null,
  exploreCache: new Map(),
  exploreData: null,
  exploreVisible: false,
  exploreSeq: 0,
  clashInfo: null,
  clashJob: null,
  clashBusy: false,
  clashPollTimer: null,
  clashAutoTimer: null,
  clashSortKey: null,
  clashSortDir: 1,
  uiModeBusy: false,
  watch: null,
  watchBusy: false,
  watchLocal: false,
  watchSubtitles: [],
  watchSubtitleLang: null,
  watchSeq: 0,
  watchPlaySeq: 0,
  watchArt: null,
  watchArtPromise: null,
  watchHlsPromise: null,
  watchCoverUrl: null,
  watchSite: "",
  watchUploaderExpanded: null,
  watcherCatalog: null,
  watcherCatalogLang: "",
  watcherState: null,
  watcherConfigLoaded: false,
  watcherLogSeq: 0,
  watcherLogLines: [],
  watcherPollTimer: null,
  watcherBusy: false,
  watcherSite: "",
  watcherSearch: "",
  watcherSearchTimer: null,
  watcherSelected: new Set(),
  watcherSiteOverridesBuilt: false
};

function normalizeLang(lang) { return lang === "zh" || lang === "zh-Hans" ? "zh" : "en"; }

function t(key, vars) {
  let text = (I18N[state.lang] || I18N.en)[key];
  if (text === undefined) text = I18N.en[key];
  if (text === undefined) text = key;
  if (vars) for (const name of Object.keys(vars)) text = text.split("{" + name + "}").join(String(vars[name]));
  return text;
}

function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined && text !== null) node.textContent = text;
  return node;
}

const HINT_ADVICE_RE = /(请尝试|请检查|请稍后|请使用|请确认|请重试|请改用|请切换|请先|請嘗試|請檢查|請稍後|請使用|請確認|請重試|請改用|請切換|請先|please try|try again|try later|try another|check your|check the|reopen the app|in settings|in the settings)/i;
const HINT_RULES = [
  ["hintTimeout", /(timed?\s*out|readtimeout|connecttimeout|timeout|超时|逾時|タイムアウト|errcode:?\s*28\b|winerror 10060)/i],
  ["hintProxy", /(proxyerror|connect to proxy|proxy handshake|connection refused|actively refused|winerror 10061|connection\s*reset|connectionreset|connection aborted|connectionerror|remotedisconnected|强迫关闭|強制關閉|errcode:?\s*(7|97)\b|couldn't connect to server|failed to establish a new connection|连接被拒绝|連接被拒絕)/i],
  ["hintDns", /(getaddrinfo|nameresolution|name or service not known|failed to resolve|err_name_not_resolved|nodename nor servname|could not resolve|域名解析)/i],
  ["hintSsl", /(sslerror|ssl:|certificate verify|certificate|tlsv1|handshake failure|unknown ca)/i],
  ["hintBlocked", /(cloudflare|cf-chl|attention required|just a moment|\b403\b|\b429\b|too many requests|blocked|拦截|攔截|封锁|封鎖)/i],
  ["hintServer", /(\b50[0-4]\b|bad gateway|service unavailable|gateway time-?out|internal server error)/i],
  ["hintUnreachable", /(unreachable|不可达|不可達|无法连接到站点)/i],
  ["hintNetwork", /(network|网络|網路|socket|fetch failed|failed to fetch|load failed|httpconnectionpool|httpsconnectionpool|max retries exceeded|connecterror|请求失败|request failed)/i]
];

function statusHint(text) {
  const message = typeof text === "string" ? text : "";
  if (!message || HINT_ADVICE_RE.test(message)) return "";
  for (const rule of HINT_RULES) {
    if (rule[1].test(message)) return t(rule[0]);
  }
  return "";
}

function renderStatus(node, status) {
  if (!node) return;
  const text = !status ? "" : (status.raw !== undefined ? status.raw : t(status.key, status.vars));
  node.textContent = text;
  const hint = text ? statusHint(text) : "";
  if (hint) node.append(el("span", "status-hint-text", hint));
}

function patchText(ref, key, node, value) {
  if (ref.lastText[key] === value) return;
  ref.lastText[key] = value;
  node.textContent = value;
}

function setText(node, text) {
  if (node && node.textContent !== text) node.textContent = text;
}

function setBrowseStatus(status) { state.browseStatus = status; renderStatus($("browseStatus"), status); }
function setCategoryStatus(status) { state.categoriesStatus = status; renderStatus($("catStatus"), status); }
function setAddStatus(status) { state.addStatus = status; renderStatus($("addStatus"), status); }
function setDownloadsStatus(status) { state.downloadsStatus = status; renderStatus($("downloadsStatus"), status); }
function setSettingsStatus(status) { state.settingsStatus = status; renderStatus($("settingsStatus"), status); }
function setAuthBanner(status) {
  state.authStatus = status;
  renderStatus($("authMessage"), status);
  $("authBanner").hidden = !status;
}

function parseLaunchHash() {
  const result = {token: "", url: ""};
  const raw = (window.location.hash || "").replace(/^#/, "");
  if (!raw) return result;
  let params;
  try { params = new URLSearchParams(raw); } catch (_error) { return result; }
  result.token = params.get("t") || "";
  result.url = params.get("url") || "";
  return result;
}

function eraseHash() {
  if (window.location.hash) window.history.replaceState(null, "", window.location.pathname);
}

function readSavedToken() {
  try {
    const value = window.localStorage.getItem("uav_token");
    return typeof value === "string" ? value.trim() : "";
  } catch (_error) {
    return "";
  }
}

function saveToken(token) {
  try { window.localStorage.setItem("uav_token", token); } catch (_error) {}
}

function clearSavedToken(token) {
  try {
    const saved = window.localStorage.getItem("uav_token");
    if (token && saved && saved !== token) return;
    window.localStorage.removeItem("uav_token");
  } catch (_error) {}
}

function registerServiceWorker() {
  if (!("serviceWorker" in navigator) || !window.isSecureContext) return;
  const host = window.location.hostname || "";
  if (host === "127.0.0.1" || host === "localhost" || host === "::1" || host === "[::1]") return;
  try {
    const registration = navigator.serviceWorker.register("/sw.js");
    if (registration && typeof registration.catch === "function") registration.catch(() => {});
  } catch (_error) {}
}

function clearPollTimer() {
  if (state.pollTimer !== null) { clearTimeout(state.pollTimer); state.pollTimer = null; }
}

function stopPolling() {
  clearPollTimer();
  state.pollQueued = false;
}

function authFailure() {
  if (state.authStopped) return;
  state.authStopped = true;
  state.pollStopped = true;
  clearSavedToken(state.token);
  state.token = "";
  stopPolling();
  clearWatcherPoll();
  clearUpdatePoll();
  state.generation++;
  if (state.thumbObserver) { state.thumbObserver.disconnect(); state.thumbObserver = null; }
  state.thumbHigh = [];
  state.thumbLow = [];
  if (state.libObserver) { state.libObserver.disconnect(); state.libObserver = null; }
  state.libCoverQueue = [];
  state.libGen++;
  setAuthBanner({key: "authError"});
}

async function api(path, body) {
  const response = await fetch(path, {
    method: "POST", cache: "no-store", credentials: "omit",
    headers: {"Authorization": "Bearer " + state.token, "Content-Type": "application/json"},
    body: JSON.stringify(body || {})
  });
  if (response.status === 401) {
    authFailure();
    const error = new Error(t("authError"));
    error.auth = true;
    error.status = 401;
    throw error;
  }
  let data = null;
  try { data = await response.json(); } catch (_error) { data = null; }
  if (!response.ok) {
    const message = data && typeof data.error === "string" && data.error ? data.error : t("requestFailed");
    const error = new Error(message);
    error.status = response.status;
    throw error;
  }
  if (data === null || typeof data !== "object") throw new Error(t("requestFailed"));
  return data;
}

function shouldPoll() {
  return Boolean(state.token) && !state.authStopped && !state.pollStopped &&
    state.tab === "downloads" && !document.hidden;
}

function schedulePoll(delay) {
  clearPollTimer();
  if (!shouldPoll()) return;
  state.pollTimer = setTimeout(() => { state.pollTimer = null; pollDownloads(); }, delay);
}

function resetPoll() { schedulePoll(POLL_MS); }

async function pollDownloads() {
  if (!state.token || state.authStopped || state.pollStopped) return;
  if (state.pollInFlight) { state.pollQueued = true; return; }
  state.pollInFlight = true;
  state.pollQueued = false;
  const epoch = state.snapshotEpoch;
  let keepGoing = true;
  try {
    const snapshot = await api("/api/downloads", {});
    if (epoch === state.snapshotEpoch) applyDownloads(snapshot);
  } catch (error) {
    if (error && (error.status === 401 || error.status === 403)) {
      state.pollStopped = true;
      keepGoing = false;
      clearPollTimer();
    } else if (error && !error.auth) {
      setDownloadsStatus({raw: error.message});
    }
  } finally {
    state.pollInFlight = false;
    if (keepGoing && !state.authStopped && !state.pollStopped && state.token) {
      if (state.pollQueued) { state.pollQueued = false; schedulePoll(0); }
      else schedulePoll(POLL_MS);
    }
  }
}

function useSnapshot(data) {
  if (data && data.downloads) { applyDownloads(data.downloads); resetPoll(); }
}

function renderDownloadsHeader() {
  const snapshot = state.snapshot || {};
  const prefs = state.prefs || {};
  const dest = (typeof snapshot.dest === "string" && snapshot.dest) || (typeof prefs.dest === "string" ? prefs.dest : "");
  setText($("destLine"), t("downloadingTo", {dest}));
  const items = Array.isArray(snapshot.items) ? snapshot.items : [];
  const total = Number.isFinite(Number(snapshot.total)) ? Number(snapshot.total) : items.length;
  const counts = snapshot.counts && typeof snapshot.counts === "object" ? snapshot.counts : {};
  const active = Number.isFinite(Number(counts.active)) ? Number(counts.active) : 0;
  const pending = Number.isFinite(Number(counts.pending)) ? Number(counts.pending) : 0;
  setText($("downloadCounts"), t("countsLine", {total, active, pending}));
}

function applyDownloads(snapshot) {
  if (!snapshot || typeof snapshot !== "object") return;
  state.snapshot = snapshot;
  state.snapshotEpoch++;
  const saveError = typeof snapshot.save_error === "string" ? snapshot.save_error : "";
  const saveNode = $("saveError");
  saveNode.textContent = saveError;
  saveNode.hidden = !saveError;
  const items = Array.isArray(snapshot.items) ? snapshot.items : [];
  mergeDownloadRows(items);
  applyDownloadFilter();
}

function itemCategory(item) {
  return item && typeof item.category === "string" && DL_CATEGORIES.includes(item.category) ? item.category : "other";
}

function applyDownloadFilter() {
  renderDownloadsHeader();
  const snapshot = state.snapshot || {};
  const rawItems = Array.isArray(snapshot.items) ? snapshot.items : [];
  const items = rawItems.filter(item => item && typeof item.url === "string" && item.url);
  const nodes = {
    all: $("cntAll"), active: $("cntActive"), queued: $("cntQueued"),
    failed: $("cntFailed"), done: $("cntDone"), paused: $("cntPaused")
  };
  const counts = {all: items.length, active: 0, queued: 0, failed: 0, done: 0, paused: 0};
  for (const item of items) {
    const category = itemCategory(item);
    if (category !== "other" && Object.prototype.hasOwnProperty.call(counts, category)) counts[category]++;
  }
  for (const name of DL_FILTERS) if (nodes[name]) setText(nodes[name], String(counts[name] || 0));
  const filter = DL_FILTERS.includes(state.dlFilter) ? state.dlFilter : "all";
  state.dlFilter = filter;
  for (const chip of $("dlFilters").querySelectorAll(".filter-chip")) {
    const on = chip.dataset.filter === filter;
    chip.classList.toggle("active", on);
    chip.setAttribute("aria-pressed", on ? "true" : "false");
  }
  const terms = String(state.dlQuery || "").toLowerCase().split(/\s+/).filter(Boolean);
  let visible = 0;
  for (const item of items) {
    const ref = state.rows.get(item.url);
    if (!ref) continue;
    let match = filter === "all" || itemCategory(item) === filter;
    if (match && terms.length) {
      const text = [item.site, item.name, item.url].map(value => typeof value === "string" ? value : "").join(" ").toLowerCase();
      for (const term of terms) { if (!text.includes(term)) { match = false; break; } }
    }
    if (ref.root.hidden !== !match) ref.root.hidden = !match;
    if (match) visible++;
  }
  let done = 0;
  for (const item of items) if (itemCategory(item) === "done") done++;
  const total = items.length;
  setText($("dlFooter"), t("dlFooterDone", {done, shown: visible, total}));
  const noMatches = $("dlNoMatches");
  const showNoMatches = total > 0 && visible === 0;
  if (noMatches.hidden !== !showNoMatches) noMatches.hidden = !showNoMatches;
  $("downloadsEmpty").hidden = total > 0;
}

function markThumbFailed(img) {
  img.classList.add("failed");
  img.hidden = true;
  const box = img.parentElement;
  if (box) box.classList.add("thumb-failed");
}

function applyThumb(img, objectUrl) {
  if (img.dataset.thumbLoaded === "1") return;
  img.dataset.thumbLoaded = "1";
  img.addEventListener("load", () => {
    img.classList.add("loaded");
    const box = img.parentElement;
    if (box) box.classList.add("thumb-loaded");
  }, {once: true});
  img.addEventListener("error", () => markThumbFailed(img), {once: true});
  img.src = objectUrl;
}

function cacheThumb(url, objectUrl) {
  const existing = state.thumbCache.get(url);
  if (existing && existing !== objectUrl) URL.revokeObjectURL(existing);
  state.thumbCache.delete(url);
  state.thumbCache.set(url, objectUrl);
  while (state.thumbCache.size > THUMB_CACHE_MAX) {
    const oldestKey = state.thumbCache.keys().next().value;
    const oldestUrl = state.thumbCache.get(oldestKey);
    state.thumbCache.delete(oldestKey);
    URL.revokeObjectURL(oldestUrl);
  }
}

function isThumbTaskCurrent(task) {
  return !state.authStopped && (task.gen === null || task.gen === state.generation);
}

function nextThumbTask() {
  if (state.thumbHigh.length) return state.thumbHigh.shift();
  if (state.thumbLow.length) return state.thumbLow.shift();
  return null;
}

function enqueueThumb(url, site, img, gen, priority) {
  if (!url || state.thumbFailed.has(url)) { markThumbFailed(img); return; }
  if (state.thumbCache.has(url)) { applyThumb(img, state.thumbCache.get(url)); return; }
  const task = {url, site: site || "", img, gen, priority};
  if (priority === 0) state.thumbHigh.push(task);
  else state.thumbLow.push(task);
  drainThumbs();
}

function drainThumbs() {
  while (state.thumbActive < THUMB_CONCURRENCY) {
    const task = nextThumbTask();
    if (!task) return;
    state.thumbActive++;
    runThumbTask(task).catch(() => {}).finally(() => { state.thumbActive--; drainThumbs(); });
  }
}

async function runThumbTask(task) {
  if (!isThumbTaskCurrent(task)) return;
  if (state.thumbCache.has(task.url)) { applyThumb(task.img, state.thumbCache.get(task.url)); return; }
  if (state.thumbFailed.has(task.url)) { markThumbFailed(task.img); return; }
  const response = await fetch("/api/thumb", {
    method: "POST", cache: "no-store", credentials: "omit",
    headers: {"Authorization": "Bearer " + state.token, "Content-Type": "application/json"},
    body: JSON.stringify({url: task.url, site: task.site})
  });
  if (response.status === 401) { authFailure(); return; }
  if (!response.ok) {
    if (response.status === 404 || response.status === 403) state.thumbFailed.add(task.url);
    if (isThumbTaskCurrent(task)) markThumbFailed(task.img);
    return;
  }
  const blob = await response.blob();
  if (!isThumbTaskCurrent(task)) return;
  if (!blob || !blob.size) {
    state.thumbFailed.add(task.url);
    markThumbFailed(task.img);
    return;
  }
  const objectUrl = URL.createObjectURL(blob);
  cacheThumb(task.url, objectUrl);
  applyThumb(task.img, objectUrl);
}

function handleThumbIntersections(entries, observer) {
  for (const entry of entries) {
    if (!entry.isIntersecting) continue;
    observer.unobserve(entry.target);
    const info = state.thumbInfo.get(entry.target);
    if (!info) continue;
    state.thumbInfo.delete(entry.target);
    if (info.gen !== state.generation) continue;
    enqueueThumb(info.url, info.site, entry.target, info.gen, 0);
  }
}

function bumpGeneration() {
  state.generation++;
  if (state.thumbObserver) { state.thumbObserver.disconnect(); state.thumbObserver = null; }
  state.thumbHigh = [];
  state.thumbInfo = new WeakMap();
  state.thumbFailed.clear();
  if (!state.authStopped && typeof IntersectionObserver === "function") {
    state.thumbObserver = new IntersectionObserver(handleThumbIntersections, {root: null, rootMargin: "200px 0px", threshold: 0.01});
  }
  return state.generation;
}

function buildThumbBox(extraClass) {
  const box = el("div", extraClass ? "thumb " + extraClass : "thumb");
  const placeholder = el("span", "thumb-placeholder");
  placeholder.setAttribute("aria-hidden", "true");
  const img = el("img", "thumb-img");
  img.loading = "lazy";
  img.decoding = "async";
  img.alt = "";
  const fallback = el("span", "thumb-fallback", t("noPreview"));
  fallback.setAttribute("data-i18n", "noPreview");
  box.append(placeholder, img, fallback);
  return {box, img};
}

function actionLabel(action) {
  const key = ACTION_KEYS[action];
  return key ? t(key) : "";
}

function createDownloadRow(item) {
  const root = el("article", "dl-row");
  root.setAttribute("aria-busy", "false");
  const ref = {
    root, item, title: null, meta: null, progressWrap: null, progress: null, percent: null,
    transfer: null, error: null, errorHint: null, folder: null, play: null, primary: null, remove: null, busy: false, category: "",
    primaryAction: "", showProgress: false, lastProgress: null, lastText: Object.create(null)
  };
  if (typeof item.thumbnail === "string" && item.thumbnail) {
    const thumb = buildThumbBox("dl-thumb");
    root.append(thumb.box);
    enqueueThumb(item.thumbnail, item.site || "", thumb.img, null, 1);
  }
  const main = el("div", "dl-main");
  ref.title = el("h3", "dl-title");
  ref.meta = el("p", "dl-meta");
  ref.progressWrap = el("div", "dl-progress-wrap");
  ref.progress = document.createElement("progress");
  ref.progress.max = 100;
  ref.progress.setAttribute("aria-label", t("downloadProgress"));
  ref.percent = el("span", "dl-percent");
  ref.progressWrap.append(ref.progress, ref.percent);
  ref.progressWrap.hidden = true;
  ref.transfer = el("p", "dl-transfer");
  ref.transfer.hidden = true;
  ref.error = el("p", "dl-error");
  ref.error.hidden = true;
  ref.error.setAttribute("role", "alert");
  ref.errorHint = el("p", "dl-error-hint");
  ref.errorHint.hidden = true;
  const actions = el("div", "dl-actions");
  ref.folder = el("button", "dl-folder", t("openShort"));
  ref.folder.type = "button";
  ref.folder.hidden = true;
  ref.play = el("button", "dl-folder dl-play", t("libraryPlay"));
  ref.play.type = "button";
  ref.play.hidden = true;
  ref.primary = el("button", "dl-primary");
  ref.primary.type = "button";
  ref.primary.hidden = true;
  ref.remove = el("button", "dl-remove", t("remove"));
  ref.remove.type = "button";
  actions.append(ref.folder, ref.play, ref.primary, ref.remove);
  main.append(ref.title, ref.meta, ref.progressWrap, ref.transfer, ref.error, ref.errorHint, actions);
  root.append(main);
  ref.folder.addEventListener("click", () => {
    const dest = ref.item && typeof ref.item.dest === "string" ? ref.item.dest : "";
    if (dest && hasBridge("open_folder")) openFolderPath(dest);
  });
  ref.play.addEventListener("click", () => {
    playDownloadUrl(ref.item && ref.item.url);
  });
  ref.primary.addEventListener("click", () => {
    if (!ref.item || ref.busy) return;
    const action = typeof ref.item.primary_action === "string" ? ref.item.primary_action : "";
    if (action) runDownloadAction(ref.item.url, action, ref);
  });
  ref.remove.addEventListener("click", () => {
    if (ref.item && !ref.busy) runDownloadAction(ref.item.url, "remove", ref);
  });
  return ref;
}

function openFolderPath(dest) {
  try {
    const result = window.pywebview.api.open_folder(dest);
    if (result && typeof result.catch === "function") {
      result.catch(error => setDownloadsStatus({raw: error && error.message ? error.message : t("openFolderFailed")}));
    }
  } catch (error) {
    setDownloadsStatus({raw: error && error.message ? error.message : t("openFolderFailed")});
  }
}

function setRowBusy(ref, busy) {
  ref.root.classList.toggle("busy", busy);
  ref.root.setAttribute("aria-busy", busy ? "true" : "false");
  ref.primary.disabled = busy;
  ref.folder.disabled = busy;
  if (ref.play) ref.play.disabled = busy;
  ref.remove.disabled = busy;
}

function patchDownloadRow(ref, item) {
  ref.item = item;
  const category = itemCategory(item);
  if (ref.category !== category) {
    for (const name of DL_CATEGORIES) ref.root.classList.remove("state-" + name);
    ref.root.classList.add("state-" + category);
    ref.category = category;
  }
  const titleText = typeof item.name === "string" && item.name ? item.name : String(item.url || "");
  patchText(ref, "title", ref.title, titleText);
  const metaParts = [];
  if (item.state_label) metaParts.push(String(item.state_label));
  const siteText = item.site_name || item.site;
  if (siteText) metaParts.push(String(siteText));
  if (item.resolution) metaParts.push(String(item.resolution));
  patchText(ref, "meta", ref.meta, metaParts.join(" · "));
  const progress = Number(item.progress);
  const showProgress = Boolean(item.active && Number.isFinite(progress) && progress > 0);
  if (ref.showProgress !== showProgress) { ref.showProgress = showProgress; ref.progressWrap.hidden = !showProgress; }
  if (showProgress) {
    const pct = Math.max(0, Math.min(100, progress));
    const display = (Number.isInteger(pct) ? String(pct) : pct.toFixed(1)) + "%";
    if (ref.lastProgress !== pct) { ref.lastProgress = pct; ref.progress.value = pct; }
    patchText(ref, "percent", ref.percent, display);
  } else {
    patchText(ref, "percent", ref.percent, "");
  }
  const transferParts = [];
  if (item.speed) transferParts.push(String(item.speed));
  if (item.eta) transferParts.push(String(item.eta));
  const transferText = transferParts.join(" · ");
  patchText(ref, "transfer", ref.transfer, transferText);
  if (ref.transfer.hidden !== !transferText) ref.transfer.hidden = !transferText;
  const errorText = typeof item.error_text === "string" ? item.error_text : "";
  patchText(ref, "error", ref.error, errorText);
  if (ref.error.hidden !== !errorText) ref.error.hidden = !errorText;
  const errorHint = errorText ? statusHint(errorText) : "";
  patchText(ref, "errorHint", ref.errorHint, errorHint);
  if (ref.errorHint.hidden !== !errorHint) ref.errorHint.hidden = !errorHint;
  const playable = category === "done" && !item.local;
  if (ref.play) ref.play.hidden = !playable;
  const action = typeof item.primary_action === "string" ? item.primary_action : "";
  const visibleAction = action && ACTION_KEYS[action] ? action : "";
  if (ref.primaryAction !== visibleAction) {
    ref.primaryAction = visibleAction;
    ref.primary.hidden = !visibleAction;
    ref.primary.textContent = visibleAction ? actionLabel(visibleAction) : "";
  }
  const dest = typeof item.dest === "string" ? item.dest : "";
  const showFolder = Boolean(dest) && hasBridge("open_folder");
  if (ref.folder.hidden !== !showFolder) ref.folder.hidden = !showFolder;
  patchText(ref, "folder", ref.folder, t("openShort"));
}

function mergeDownloadRows(items) {
  const list = $("downloadList");
  const seen = new Set();
  let anchor = list.firstChild;
  for (const item of items) {
    if (!item || typeof item.url !== "string" || !item.url) continue;
    const url = item.url;
    seen.add(url);
    let ref = state.rows.get(url);
    if (!ref) {
      ref = createDownloadRow(item);
      state.rows.set(url, ref);
    }
    if (ref.root !== anchor) list.insertBefore(ref.root, anchor);
    else anchor = anchor.nextSibling;
    patchDownloadRow(ref, item);
  }
  for (const [url, ref] of Array.from(state.rows.entries())) {
    if (seen.has(url)) continue;
    ref.root.remove();
    state.rows.delete(url);
  }
}

async function runDownloadAction(url, action, ref) {
  if (typeof url !== "string" || !url) return;
  if (ref && ref.busy) return;
  if (ref) {
    ref.busy = true;
    setRowBusy(ref, true);
  }
  try {
    const data = await api("/api/downloads/action", {url, action});
    if (data.message) setDownloadsStatus({raw: data.message});
    useSnapshot(data);
  } catch (error) {
    if (!error.auth) setDownloadsStatus({raw: error.message});
  } finally {
    if (ref) {
      ref.busy = false;
      setRowBusy(ref, false);
    }
  }
}

async function playDownloadUrl(url) {
  if (typeof url !== "string" || !url) return;
  try {
    const data = await api("/api/library/watch_for_url", {url});
    if (data && typeof data.name === "string" && data.name) {
      await openWatch("", {libraryName: data.name, preloaded: data});
    }
  } catch (error) {
    if (!error.auth) setDownloadsStatus({raw: t("libraryNotFound")});
  }
}

function updatePagerUI() {
  $("pageLabel").textContent = t("pageN", {n: state.page || 1});
  const loading = Boolean(state.pageLoading);
  $("prevPage").disabled = loading || (state.page || 1) <= 1;
  $("nextPage").disabled = loading || !state.hasNext;
  $("browsePager").hidden = Boolean(state.exploreVisible) || state.mode === "explore";
}

function updateSelectionUI() {
  $("selectedCount").textContent = t("selectedCount", {n: state.selected.size});
  $("downloadSelected").disabled = state.selected.size === 0 || state.selectionBusy;
  $("clearSelection").disabled = state.selected.size === 0;
  $("selectionBar").classList.toggle("has-selection", state.selected.size > 0);
}

function updateDynamicI18n() {
  renderStatus($("browseStatus"), state.browseStatus);
  renderStatus($("catStatus"), state.categoriesStatus);
  renderStatus($("addStatus"), state.addStatus);
  renderStatus($("downloadsStatus"), state.downloadsStatus);
  renderStatus($("settingsStatus"), state.settingsStatus);
  renderStatus($("authMessage"), state.authStatus);
  updateSelectionUI();
  updatePagerUI();
  applyDownloadFilter();
  renderSpeedTest();
  renderProxyStatus();
  renderCfStatus();
  syncClashGroupSelect();
  renderClashStatus();
  renderClashResults();
  renderUpdateState();
  renderRemoteState();
  for (const card of state.cardByUrl.values()) {
    card.selectBtn.textContent = t(state.selected.has(card.video.url) ? "selected" : "select");
    card.previewBtn.textContent = previewLabel();
    card.downloadBtn.textContent = t("download");
  }
  if (state.filters) renderBrowseFilters();
  if (state.exploreVisible && state.exploreData) renderExplore(state.exploreData, state.site);
  syncWatchDescToggle();
  if (state.watch && Array.isArray(state.watch.subtitles) && state.watch.subtitles.length) {
    renderWatchSubtitles(state.watch);
  }
  for (const ref of state.rows.values()) {
    if (!ref.item) continue;
    if (ref.primaryAction) ref.primary.textContent = actionLabel(ref.primaryAction);
    if (ref.play) ref.play.textContent = t("libraryPlay");
    ref.remove.textContent = t("remove");
    ref.folder.textContent = t("openShort");
    ref.lastText.folder = t("openShort");
    ref.progress.setAttribute("aria-label", t("downloadProgress"));
    if (ref.errorHint) {
      const hintText = typeof ref.item.error_text === "string" ? statusHint(ref.item.error_text) : "";
      patchText(ref, "errorHint", ref.errorHint, hintText);
      if (ref.errorHint.hidden !== !hintText) ref.errorHint.hidden = !hintText;
    }
  }
  $("tabLibrary").textContent = t("tabLibrary");
  if (state.libraryLoaded) renderLibrary();
  else renderLibraryStatus();
  if (state.historyLoaded) renderHistory();
  else renderStatus($("histStatus"), state.histStatus);
  if (state.watcherCatalog) {
    buildWatcherSiteTabs();
    for (const input of document.querySelectorAll(".watcher-site-folder")) input.placeholder = t("watcherSiteFolderPlaceholder");
    for (const input of document.querySelectorAll(".watcher-site-date")) {
      const site = input.dataset.site || "";
      input.setAttribute("aria-label", site + " " + t("watcherBaselineLabel"));
    }
    renderWatcherCategories();
    if (state.watcherState) {
      renderWatcherStatus();
      renderWatcherProgress();
    }
  }
}

function applyI18n() {
  document.documentElement.lang = state.lang === "zh" ? "zh-Hans" : "en";
  for (const node of document.querySelectorAll("[data-i18n]")) node.textContent = t(node.dataset.i18n);
  for (const node of document.querySelectorAll("[data-i18n-placeholder]")) node.setAttribute("placeholder", t(node.dataset.i18nPlaceholder));
  for (const node of document.querySelectorAll("[data-i18n-aria-label]")) node.setAttribute("aria-label", t(node.dataset.i18nAriaLabel));
  updateDynamicI18n();
  if (state.tab === "watcher" && state.watcherCatalog && state.watcherCatalogLang !== state.lang && state.token && !state.authStopped) {
    loadWatcherCatalog();
  }
}

function applyTheme() {
  const prefs = state.prefs || {};
  const pref = typeof prefs.theme === "string" && prefs.theme ? prefs.theme : "system";
  let theme = pref;
  if (pref !== "light" && pref !== "dark") {
    theme = state.themeQuery && state.themeQuery.matches ? "light" : "dark";
  }
  document.documentElement.dataset.theme = theme;
  const meta = document.querySelector('meta[name="color-scheme"]');
  if (meta) meta.setAttribute("content", theme);
}

function initTheme() {
  if (typeof window.matchMedia === "function") {
    state.themeQuery = window.matchMedia("(prefers-color-scheme: light)");
    if (state.themeQuery && typeof state.themeQuery.addEventListener === "function") {
      state.themeQuery.addEventListener("change", applyTheme);
    }
  }
  applyTheme();
}

function isVideoMode() { return !(state.prefs && state.prefs.ui_mode === "lite"); }

function previewLabel() { return isVideoMode() ? t("watch") : t("previewOpen"); }

function applyUiMode() {
  const lite = !isVideoMode();
  document.documentElement.dataset.uiMode = lite ? "lite" : "video";
  const toggle = $("uiModeToggle");
  if (toggle) {
    toggle.classList.toggle("active", lite);
    toggle.setAttribute("aria-pressed", lite ? "true" : "false");
  }
  for (const card of state.cardByUrl.values()) card.previewBtn.textContent = previewLabel();
  if (state.historyLoaded) renderHistory();
}

async function toggleUiMode() {
  if (state.uiModeBusy) return;
  state.uiModeBusy = true;
  try {
    await savePref("ui_mode", isVideoMode() ? "lite" : "video");
  } finally {
    state.uiModeBusy = false;
  }
}

function updateSiteButtons() {
  for (const btn of $("siteSelect").querySelectorAll(".site-btn")) {
    const on = btn.dataset.site === state.site;
    btn.classList.toggle("active", on);
    btn.setAttribute("aria-pressed", on ? "true" : "false");
  }
}

function buildSiteButtons() {
  const frag = document.createDocumentFragment();
  for (const site of state.sites) {
    if (!site || typeof site.key !== "string") continue;
    const btn = el("button", "chip site-btn", String(site.name || site.key));
    btn.type = "button";
    btn.dataset.site = site.key;
    btn.setAttribute("aria-pressed", "false");
    btn.addEventListener("click", () => { if (btn.dataset.site !== state.site) selectSite(btn.dataset.site); });
    frag.append(btn);
  }
  $("siteSelect").replaceChildren(frag);
  updateSiteButtons();
}

function updateCardSelectionState(card) {
  const on = state.selected.has(card.video.url);
  card.root.classList.toggle("selected", on);
  card.selectBtn.setAttribute("aria-pressed", on ? "true" : "false");
  card.selectBtn.dataset.selected = on ? "1" : "0";
  card.selectBtn.textContent = t(on ? "selected" : "select");
}

function clearSelectedVideos() {
  state.selected.clear();
  state.selectedMeta.clear();
  for (const card of state.cardByUrl.values()) updateCardSelectionState(card);
  updateSelectionUI();
}

function toggleSelect(video) {
  const url = video.url;
  if (typeof url !== "string" || !url) return;
  if (state.selected.has(url)) {
    state.selected.delete(url);
    state.selectedMeta.delete(url);
  } else {
    state.selected.add(url);
    state.selectedMeta.set(url, {title: String(video.title || ""), thumbnail: String(video.thumbnail || ""), url});
  }
  const card = state.cardByUrl.get(url);
  if (card) updateCardSelectionState(card);
  updateSelectionUI();
}

function selectSite(key) {
  if (typeof key !== "string" || !key) return;
  state.site = key;
  state.mode = "";
  state.base = "";
  state.page = 1;
  state.hasNext = false;
  state.pageLoading = false;
  state.filters = null;
  state.filterSelection = {};
  state.filterTagQuery = "";
  state.exploreData = null;
  setFilterSheet(false);
  $("searchInput").value = "";
  clearSelectedVideos();
  bumpGeneration();
  updateSiteButtons();
  updatePagerUI();
  clearExploreView();
  state.exploreSeq++;
  $("videoGrid").hidden = false;
  $("videoGrid").replaceChildren();
  state.cardByUrl = new Map();
  $("categoryList").replaceChildren();
  setCategoryStatus(null);
  setBrowseStatus(null);
  renderBrowseFilters();
  openHomeExplore(false);
  loadSiteFilters();
  loadCategories();
}

function updateCategoryActive() {
  const home = $("browseHomeBtn");
  if (home) {
    const on = state.mode === "explore";
    home.classList.toggle("active", on);
    home.setAttribute("aria-pressed", on ? "true" : "false");
  }
  for (const btn of $("categoryList").querySelectorAll(".category-btn")) {
    const on = state.mode === "category" && state.base !== "" && btn.dataset.url === state.base;
    btn.classList.toggle("active", on);
    btn.setAttribute("aria-pressed", on ? "true" : "false");
  }
}

function buildCategoryButtons(categories) {
  const frag = document.createDocumentFragment();
  for (const cat of categories) {
    if (!cat || typeof cat.url !== "string" || !cat.url) continue;
    const btn = el("button", "chip category-btn", String(cat.name || cat.url));
    btn.type = "button";
    btn.dataset.url = cat.url;
    btn.setAttribute("aria-pressed", "false");
    btn.addEventListener("click", () => {
      state.mode = "category";
      state.base = btn.dataset.url;
      state.page = 1;
      state.hasNext = false;
      hideExplore();
      updateCategoryActive();
      loadPage(1);
    });
    frag.append(btn);
  }
  $("categoryList").replaceChildren(frag);
  updateCategoryActive();
}

async function loadCategories() {
  const site = state.site;
  const seq = ++state.catSeq;
  const cached = state.categoryCache.get(site);
  if (cached && cached.length) {
    // Show the last known categories at once, then refresh them in the background.
    buildCategoryButtons(cached);
    setCategoryStatus(null);
    if (state.mode === "" && !state.base) {
      const firstBtn = $("categoryList").querySelector(".category-btn");
      if (firstBtn) firstBtn.click();
    }
  } else {
    setCategoryStatus({key: "loading"});
  }
  try {
    const data = await api("/api/categories", {site});
    if (seq !== state.catSeq || site !== state.site) return;
    const categories = Array.isArray(data.categories) ? data.categories : [];
    if (categories.length) state.categoryCache.set(site, categories);
    buildCategoryButtons(categories);
    if (typeof data.error === "string" && data.error) setCategoryStatus({raw: data.error});
    else if (!categories.length) setCategoryStatus({key: "noCategories"});
    else setCategoryStatus(null);
    // Like the Tk UI, open the first category right away so the grid is never blank.
    if (state.mode === "" && !state.base && categories.length) {
      const first = $("categoryList").querySelector(".category-btn");
      if (first) first.click();
    }
  } catch (error) {
    if (seq !== state.catSeq || site !== state.site || error.auth) return;
    setCategoryStatus({raw: error.message});
  }
}

function clearExploreView() {
  const explore = $("browseExplore");
  if (explore) explore.hidden = true;
  const rows = $("browseExploreRows");
  if (rows) rows.replaceChildren();
  state.exploreVisible = false;
  state.exploreData = null;
  if (state.mode === "explore") state.mode = "";
}

function hideExplore() {
  state.exploreSeq++;
  clearExploreView();
  $("videoGrid").hidden = false;
  $("browsePager").hidden = false;
}

function renderExplore(data, site) {
  const sections = Array.isArray(data && data.sections) ? data.sections : [];
  const frag = document.createDocumentFragment();
  const map = new Map();
  const gen = state.generation;
  for (const section of sections) {
    if (!section || !Array.isArray(section.videos) || !section.videos.length) continue;
    const wrap = el("section", "explore-section");
    const head = el("div", "explore-head");
    head.append(el("h2", "explore-title", String(section.title || "")));
    if (typeof section.url === "string" && section.url) {
      const more = el("button", "explore-more", t("exploreMore"));
      more.type = "button";
      more.addEventListener("click", () => {
        if (state.pageLoading || !section.url) return;
        state.mode = "category";
        state.base = section.url;
        state.page = 1;
        state.hasNext = false;
        hideExplore();
        updateCategoryActive();
        loadPage(1);
      });
      head.append(more);
    }
    const row = el("div", "explore-row");
    for (const video of section.videos) {
      if (!video || typeof video.url !== "string" || !video.url) continue;
      if (map.has(video.url)) continue;
      const card = buildVideoCard(video, site, gen);
      map.set(video.url, card);
      row.append(card.root);
    }
    if (!row.childNodes.length) continue;
    wrap.append(head, row);
    frag.append(wrap);
  }
  const hasSections = frag.childNodes.length > 0;
  state.cardByUrl = map;
  state.exploreData = data;
  state.exploreVisible = hasSections;
  state.mode = hasSections ? "explore" : "";
  state.base = "";
  state.hasNext = false;
  $("browseExploreRows").replaceChildren(frag);
  $("browseExplore").hidden = !hasSections;
  $("videoGrid").hidden = hasSections;
  $("videoGrid").replaceChildren();
  updateCategoryActive();
  updateSelectionUI();
  updatePagerUI();
}

function fallbackToFirstCategory() {
  if (state.mode !== "") return;
  const first = $("categoryList").querySelector(".category-btn");
  if (first) first.click();
}

async function openHomeExplore(force) {
  const site = state.site;
  if (!site) return;
  if (!force && state.exploreCache.has(site)) {
    const cached = state.exploreCache.get(site);
    const sections = cached && Array.isArray(cached.sections) ? cached.sections : [];
    if (sections.length) {
      state.exploreSeq++;
      clearExploreView();
      bumpGeneration();
      renderExplore(cached, site);
      setBrowseStatus(cached.blocked ? {key: "blocked"} : (cached.error ? {raw: cached.error} : null));
      return;
    }
    state.exploreSeq++;
    clearExploreView();
    $("videoGrid").hidden = false;
    if (cached && cached.blocked) {
      setBrowseStatus({key: "blocked"});
      return;
    }
    setBrowseStatus(cached && cached.error ? {raw: cached.error} : null);
    fallbackToFirstCategory();
    return;
  }
  const seq = ++state.exploreSeq;
  state.mode = "explore";
  state.base = "";
  state.hasNext = false;
  state.page = 1;
  state.pageLoading = false;
  clearSelectedVideos();
  bumpGeneration();
  state.exploreVisible = false;
  state.exploreData = null;
  $("browseExplore").hidden = true;
  $("browseExploreRows").replaceChildren();
  $("videoGrid").hidden = true;
  $("videoGrid").replaceChildren();
  state.cardByUrl = new Map();
  updateCategoryActive();
  updateSelectionUI();
  updatePagerUI();
  setBrowseStatus({key: "loading"});
  try {
    const data = await api("/api/explore", {site});
    if (seq !== state.exploreSeq || site !== state.site) return;
    const sections = Array.isArray(data.sections) ? data.sections : [];
    if (sections.length || data.blocked) state.exploreCache.set(site, data);
    if (sections.length) {
      renderExplore(data, site);
      setBrowseStatus(data.blocked ? {key: "blocked"} : (data.error ? {raw: data.error} : null));
      return;
    }
    if (data.blocked) {
      state.mode = "";
      updateCategoryActive();
      updatePagerUI();
      setBrowseStatus({key: "blocked"});
      return;
    }
    state.mode = "";
    $("videoGrid").hidden = false;
    updateCategoryActive();
    updatePagerUI();
    setBrowseStatus(data.error ? {raw: data.error} : null);
    fallbackToFirstCategory();
  } catch (error) {
    if (seq !== state.exploreSeq || site !== state.site || error.auth) return;
    state.mode = "";
    $("videoGrid").hidden = false;
    updateCategoryActive();
    updatePagerUI();
    setBrowseStatus({raw: error.message});
    fallbackToFirstCategory();
  }
}

function collectBrowseFilterPayload() {
  const payload = {};
  const selection = state.filterSelection || {};
  const facets = state.filters && Array.isArray(state.filters.facets) ? state.filters.facets : [];
  for (const facet of facets) {
    if (!facet || typeof facet.key !== "string") continue;
    const value = selection[facet.key];
    if (facet.kind === "tags") {
      if (Array.isArray(value) && value.length) payload[facet.key] = value.slice(0, 50);
    } else if (typeof value === "string" && value) {
      payload[facet.key] = value;
    }
  }
  return payload;
}

function hasActiveBrowseFilters() {
  return Object.keys(collectBrowseFilterPayload()).length > 0;
}

function renderBrowseFilterTags() {
  const container = $("browseFilterTags");
  if (!container) return;
  const facets = state.filters && Array.isArray(state.filters.facets) ? state.filters.facets : [];
  const facet = facets.find(item => item && item.key === "tags");
  if (!facet) {
    container.replaceChildren();
    $("browseFilterTagsEmpty").hidden = true;
    return;
  }
  const selected = Array.isArray(state.filterSelection.tags) ? state.filterSelection.tags : [];
  const query = String(state.filterTagQuery || "").trim().toLowerCase();
  const frag = document.createDocumentFragment();
  let shown = 0;
  for (const option of facet.options || []) {
    if (!option || typeof option.value !== "string") continue;
    const label = String(option.label || option.value);
    if (query && !label.toLowerCase().includes(query) && !option.value.toLowerCase().includes(query)) continue;
    const on = selected.includes(option.value);
    const btn = el("button", "chip filter-tag-btn" + (on ? " active" : ""), label);
    btn.type = "button";
    btn.dataset.value = option.value;
    btn.setAttribute("aria-pressed", on ? "true" : "false");
    btn.addEventListener("click", () => {
      const list = Array.isArray(state.filterSelection.tags) ? state.filterSelection.tags : [];
      const index = list.indexOf(option.value);
      if (index >= 0) list.splice(index, 1);
      else if (list.length < 50) list.push(option.value);
      state.filterSelection.tags = list;
      const active = index < 0;
      btn.classList.toggle("active", active);
      btn.setAttribute("aria-pressed", active ? "true" : "false");
      renderStatus($("browseFilterStatus"), null);
    });
    frag.append(btn);
    shown++;
  }
  container.replaceChildren(frag);
  $("browseFilterTagsEmpty").hidden = shown > 0;
}

function setFilterSheet(open) {
  const panel = $("browseFilterPanel");
  const backdrop = $("browseFilterBackdrop");
  const toggle = $("browseFilterToggle");
  if (!panel) return;
  const on = Boolean(open);
  panel.classList.toggle("mobile-open", on);
  if (backdrop) backdrop.hidden = !on;
  if (toggle) toggle.setAttribute("aria-expanded", on ? "true" : "false");
  document.body.classList.toggle("filter-sheet-open", on);
}

function renderBrowseFilters() {
  const panel = $("browseFilterPanel");
  const toggle = $("browseFilterToggle");
  const data = state.filters;
  const facets = data && Array.isArray(data.facets) ? data.facets : [];
  const links = data && Array.isArray(data.links) ? data.links : [];
  if (!data || (!facets.length && !links.length)) {
    setFilterSheet(false);
    if (toggle) toggle.hidden = true;
    panel.hidden = true;
    $("browseFilterFields").replaceChildren();
    $("browseFilterTagsWrap").hidden = true;
    $("browseFilterTags").replaceChildren();
    $("browseFilterLinks").replaceChildren();
    $("browseFilterLinks").hidden = true;
    renderStatus($("browseFilterStatus"), null);
    return;
  }
  if (toggle) toggle.hidden = false;
  panel.hidden = false;
  const fields = document.createDocumentFragment();
  for (const facet of facets) {
    if (!facet || typeof facet.key !== "string" || facet.kind !== "select") continue;
    const label = el("label", "filter-field");
    label.append(el("span", "field-label", t(facet.labelKey || facet.key)));
    const select = el("select", "");
    select.dataset.filterKey = facet.key;
    select.setAttribute("aria-label", t(facet.labelKey || facet.key));
    const anyOption = el("option", "", t("filterAny"));
    anyOption.value = "";
    select.append(anyOption);
    for (const option of facet.options || []) {
      if (!option || typeof option.value !== "string") continue;
      const node = el("option", "", String(option.label || option.value));
      node.value = option.value;
      select.append(node);
    }
    const current = state.filterSelection[facet.key];
    select.value = typeof current === "string" ? current : "";
    select.addEventListener("change", () => {
      state.filterSelection[facet.key] = select.value;
      renderStatus($("browseFilterStatus"), null);
    });
    label.append(select);
    fields.append(label);
  }
  $("browseFilterFields").replaceChildren(fields);

  const hasTags = facets.some(item => item && item.key === "tags");
  $("browseFilterTagsWrap").hidden = !hasTags;
  if (hasTags) {
    $("browseTagSearch").value = state.filterTagQuery || "";
    renderBrowseFilterTags();
  } else {
    $("browseFilterTags").replaceChildren();
  }

  if (links.length) {
    const frag = document.createDocumentFragment();
    for (const group of links) {
      if (!group || !Array.isArray(group.options)) continue;
      const section = el("div", "filter-link-group");
      section.append(el("span", "filter-link-title", String(group.title || "")));
      const chips = el("div", "chips");
      for (const option of group.options) {
        if (!option || typeof option.url !== "string" || !option.url) continue;
        const btn = el("button", "chip filter-link-btn", String(option.label || option.url));
        btn.type = "button";
        btn.addEventListener("click", () => {
          state.mode = "category";
          state.base = option.url;
          state.page = 1;
          state.hasNext = false;
          setFilterSheet(false);
          hideExplore();
          updateCategoryActive();
          loadPage(1);
        });
        chips.append(btn);
      }
      section.append(chips);
      frag.append(section);
    }
    $("browseFilterLinks").replaceChildren(frag);
    $("browseFilterLinks").hidden = false;
  } else {
    $("browseFilterLinks").replaceChildren();
    $("browseFilterLinks").hidden = true;
  }
}

async function loadSiteFilters() {
  const site = state.site;
  const seq = ++state.filterSeq;
  state.filterSelection = {};
  state.filterTagQuery = "";
  const cached = state.filterCache.get(site);
  state.filters = cached || null;
  renderBrowseFilters();
  if (cached) return;
  try {
    const data = await api("/api/filters", {site});
    if (seq !== state.filterSeq || site !== state.site) return;
    state.filterCache.set(site, data);
    state.filters = data;
    renderBrowseFilters();
  } catch (error) {
    if (seq !== state.filterSeq || site !== state.site || error.auth) return;
    state.filters = null;
    renderBrowseFilters();
  }
}

function resetBrowseFilters() {
  const facets = state.filters && Array.isArray(state.filters.facets) ? state.filters.facets : [];
  const selection = {};
  for (const facet of facets) {
    if (!facet || typeof facet.key !== "string") continue;
    if (facet.kind === "tags") selection[facet.key] = [];
    else selection[facet.key] = "";
  }
  state.filterSelection = selection;
  state.filterTagQuery = "";
  renderBrowseFilters();
  renderStatus($("browseFilterStatus"), null);
}

async function runBrowseRequest(path, payload, query) {
  const site = state.site;
  const seq = ++state.searchSeq;
  bumpGeneration();
  const gen = state.generation;
  hideExplore();
  state.mode = "search";
  state.searchQuery = query;
  state.base = "";
  state.page = 1;
  state.hasNext = false;
  state.pageLoading = false;
  updateCategoryActive();
  $("videoGrid").replaceChildren();
  state.cardByUrl = new Map();
  setBrowseStatus({key: "loading"});
  updatePagerUI();
  try {
    const data = await api(path, payload);
    if (seq !== state.searchSeq || site !== state.site || gen !== state.generation) return;
    state.base = typeof data.base === "string" ? data.base : "";
    applyPageResponse(data, site);
  } catch (error) {
    if (seq !== state.searchSeq || site !== state.site || gen !== state.generation || error.auth) return;
    setBrowseStatus({raw: error.message});
  }
}

async function applyBrowseFilters() {
  const site = state.site;
  const query = $("searchInput").value.trim();
  const payload = collectBrowseFilterPayload();
  if (!Object.keys(payload).length && !query) {
    renderStatus($("browseFilterStatus"), {key: "filtersEmpty"});
    return;
  }
  if (site === "MissAV" && !query && (payload.filters || payload.sort_by)) {
    renderStatus($("browseFilterStatus"), {key: "missavFilterNeedsQuery"});
    return;
  }
  renderStatus($("browseFilterStatus"), null);
  clearSelectedVideos();
  setFilterSheet(false);
  payload.site = site;
  if (query) payload.query = query;
  await runBrowseRequest("/api/browse", payload, query);
}

function buildVideoCard(video, site, gen) {
  const root = el("article", "video-card");
  root.dataset.url = video.url;
  const thumb = buildThumbBox("video-thumb");
  if (video.duration) thumb.box.append(el("span", "duration", String(video.duration)));
  const title = el("h3", "video-title", String(video.title || video.url));
  const actions = el("div", "card-actions");
  const previewBtn = el("button", "card-preview", previewLabel());
  previewBtn.type = "button";
  const selectBtn = el("button", "card-select", t("select"));
  selectBtn.type = "button";
  selectBtn.setAttribute("aria-pressed", "false");
  selectBtn.dataset.selected = "0";
  const downloadBtn = el("button", "card-download primary", t("download"));
  downloadBtn.type = "button";
  actions.append(previewBtn, selectBtn, downloadBtn);
  root.append(thumb.box, title, actions);
  const card = {root, video, previewBtn, selectBtn, downloadBtn};
  const toggle = () => toggleSelect(card.video);
  const activate = () => { if (isVideoMode()) previewBtn.click(); else toggleSelect(card.video); };
  thumb.box.addEventListener("click", activate);
  title.addEventListener("click", activate);
  selectBtn.addEventListener("click", toggle);
  previewBtn.addEventListener("click", async () => {
    if (previewBtn.disabled) return;
    previewBtn.disabled = true;
    try {
      await openWatch(video.url, {video, site});
    } catch (error) {
      if (!error.auth) setBrowseStatus({raw: error.message});
    } finally {
      previewBtn.disabled = false;
    }
  });
  downloadBtn.addEventListener("click", async () => {
    if (downloadBtn.disabled) return;
    downloadBtn.disabled = true;
    try {
      const data = await api("/api/downloads/add", {urls: [video.url]});
      if (data.message) setBrowseStatus({raw: data.message});
      useSnapshot(data);
    } catch (error) {
      if (!error.auth) setBrowseStatus({raw: error.message});
    } finally {
      downloadBtn.disabled = false;
    }
  });
  if (typeof video.thumbnail === "string" && video.thumbnail) {
    state.thumbInfo.set(thumb.img, {url: video.thumbnail, site: site || "", gen});
    if (state.thumbObserver) state.thumbObserver.observe(thumb.img);
    else enqueueThumb(video.thumbnail, site || "", thumb.img, gen, 0);
  } else {
    markThumbFailed(thumb.img);
  }
  updateCardSelectionState(card);
  return card;
}

function renderVideos(videos, site) {
  const frag = document.createDocumentFragment();
  const map = new Map();
  const gen = state.generation;
  for (const video of videos) {
    if (!video || typeof video.url !== "string" || !video.url) continue;
    const card = buildVideoCard(video, site, gen);
    frag.append(card.root);
    map.set(video.url, card);
  }
  state.cardByUrl = map;
  $("videoGrid").replaceChildren(frag);
  updateSelectionUI();
}

function applyPageResponse(data, site) {
  const pageNumber = Number(data.page);
  if (Number.isFinite(pageNumber) && pageNumber > 0) state.page = pageNumber;
  state.hasNext = Boolean(data.has_next);
  state.exploreVisible = false;
  $("browseExplore").hidden = true;
  $("videoGrid").hidden = false;
  const videos = Array.isArray(data.videos) ? data.videos : [];
  renderVideos(videos, typeof data.site === "string" && data.site ? data.site : site);
  if (data.blocked) setBrowseStatus({key: "blocked"});
  else if (typeof data.error === "string" && data.error) setBrowseStatus({raw: data.error});
  else if (!videos.length) setBrowseStatus({key: "noResults"});
  else setBrowseStatus(null);
  updateCategoryActive();
  updatePagerUI();
}

async function submitSearch() {
  const query = $("searchInput").value.trim();
  const site = state.site;
  const payload = collectBrowseFilterPayload();
  const hasFilters = Object.keys(payload).length > 0;
  if (!query && !hasFilters) return;
  if (hasFilters) {
    if (site === "MissAV" && !query && (payload.filters || payload.sort_by)) {
      setBrowseStatus({key: "missavFilterNeedsQuery"});
      return;
    }
    payload.site = site;
    if (query) payload.query = query;
    clearSelectedVideos();
    renderStatus($("browseFilterStatus"), null);
    await runBrowseRequest("/api/browse", payload, query);
    return;
  }
  if (!query) return;
  clearSelectedVideos();
  await runBrowseRequest("/api/search", {site, query}, query);
}

async function loadPage(page) {
  const base = state.base;
  if (!base) return;
  const site = state.site;
  const seq = ++state.pageSeq;
  bumpGeneration();
  const gen = state.generation;
  state.pageLoading = true;
  $("videoGrid").replaceChildren();
  state.cardByUrl = new Map();
  setBrowseStatus({key: "loading"});
  updatePagerUI();
  updateSelectionUI();
  try {
    const data = await api("/api/page", {site, base, page});
    if (seq !== state.pageSeq || site !== state.site || base !== state.base || gen !== state.generation) return;
    state.base = typeof data.base === "string" && data.base ? data.base : base;
    applyPageResponse(data, site);
  } catch (error) {
    if (seq !== state.pageSeq || site !== state.site || base !== state.base || gen !== state.generation || error.auth) return;
    setBrowseStatus({raw: error.message});
  } finally {
    if (seq === state.pageSeq && gen === state.generation) {
      state.pageLoading = false;
      updatePagerUI();
    }
  }
}

async function handleDownloadSelected() {
  if (state.selectionBusy || !state.selected.size) return;
  const urls = Array.from(state.selected);
  state.selectionBusy = true;
  updateSelectionUI();
  try {
    const data = await api("/api/downloads/add", {urls, start: true});
    if (data.message) setBrowseStatus({raw: data.message});
    useSnapshot(data);
  } catch (error) {
    if (!error.auth) setBrowseStatus({raw: error.message});
  } finally {
    state.selectionBusy = false;
    updateSelectionUI();
  }
}

async function submitAddForm() {
  const urls = $("urlInput").value.split(/\r?\n/).map(line => line.trim()).filter(Boolean);
  if (!urls.length) {
    setAddStatus({key: "urlsRequired"});
    return;
  }
  const button = $("addButton");
  if (button.disabled) return;
  button.disabled = true;
  try {
    const data = await api("/api/downloads/add", {urls, resolution: $("addResolution").value});
    if (data.message) setAddStatus({raw: data.message});
    $("urlInput").value = "";
    useSnapshot(data);
  } catch (error) {
    if (!error.auth) setAddStatus({raw: error.message});
  } finally {
    button.disabled = false;
  }
}

async function handleClearFinished() {
  const button = $("clearFinished");
  if (button.disabled) return;
  button.disabled = true;
  try {
    useSnapshot(await api("/api/downloads/clear", {}));
  } catch (error) {
    if (!error.auth) setDownloadsStatus({raw: error.message});
  } finally {
    button.disabled = false;
  }
}

async function runQueueRequest(button, path, body, onDone) {
  if (button && button.disabled) return null;
  if (button) button.disabled = true;
  try {
    const data = await api(path, body || {});
    useSnapshot(data);
    if (onDone) onDone(data);
    return data;
  } catch (error) {
    if (!error.auth) setDownloadsStatus({raw: error.message});
    return null;
  } finally {
    if (button) button.disabled = false;
  }
}

function handleDownloadAll() {
  return runQueueRequest($("downloadAll"), "/api/downloads/start_all", {}, data => {
    setDownloadsStatus({raw: t("startedCount", {n: Number(data.started) || 0})});
  });
}

function handleRetryAll() {
  return runQueueRequest($("retryAll"), "/api/downloads/retry_all", {}, data => {
    setDownloadsStatus({raw: t("retriedCount", {n: Number(data.retried) || 0})});
  });
}

function handlePauseAll() {
  return runQueueRequest($("pauseAll"), "/api/downloads/pause_all", {}, data => {
    setDownloadsStatus({raw: t("pausedCount", {n: Number(data.count) || 0})});
  });
}

function snapshotCounts() {
  const snapshot = state.snapshot || {};
  return snapshot.counts && typeof snapshot.counts === "object" ? snapshot.counts : {};
}

function snapshotTotal() {
  const snapshot = state.snapshot || {};
  const items = Array.isArray(snapshot.items) ? snapshot.items : [];
  const total = Number(snapshot.total);
  return Number.isFinite(total) ? total : items.length;
}

function handleCancelAll() {
  const counts = snapshotCounts();
  const active = Number(counts.active) || 0;
  const pending = Number(counts.pending) || 0;
  if (!(active + pending > 0)) return;
  if (!window.confirm(t("cancelAllConfirm"))) return;
  return runQueueRequest($("cancelAll"), "/api/downloads/cancel_all", {});
}

function handleClearList() {
  if (!(snapshotTotal() > 0)) return;
  if (!window.confirm(t("clearQueueConfirm"))) return;
  return runQueueRequest($("clearList"), "/api/downloads/clear_all", {});
}

async function handleSubtitleLocal() {
  const button = $("subtitleLocal");
  if (button.disabled) return;
  if ((state.prefs || {}).subtitle === "none") {
    setDownloadsStatus({raw: t("subtitleLocalNeedMode")});
    return;
  }
  if (!hasBridge("pick_video_files")) return;
  button.disabled = true;
  try {
    const paths = await window.pywebview.api.pick_video_files();
    if (Array.isArray(paths) && paths.length) {
      const data = await api("/api/downloads/local_subtitles", {paths});
      useSnapshot(data);
      setDownloadsStatus(data.message ? {raw: data.message} : null);
    }
  } catch (error) {
    if (!error.auth) setDownloadsStatus({raw: error && error.message ? error.message : t("requestFailed")});
  } finally {
    button.disabled = false;
  }
}

async function handleImportUrls() {
  const button = $("importUrls");
  if (button.disabled) return;
  if (!hasBridge("pick_file")) return;
  button.disabled = true;
  try {
    const path = await window.pywebview.api.pick_file("urls");
    if (typeof path === "string" && path) {
      const data = await api("/api/downloads/import_file", {path});
      useSnapshot(data);
      setDownloadsStatus(data.message ? {raw: data.message} : null);
    }
  } catch (error) {
    if (!error.auth) setDownloadsStatus({raw: error && error.message ? error.message : t("requestFailed")});
  } finally {
    button.disabled = false;
  }
}

let importUrlsFallback = null;

function setupImportUrlsFallback() {
  const button = $("importUrls");
  if (!button || hasBridge("pick_file") || button.dataset.fallback === "1") return;
  button.hidden = false;
  importUrlsFallback = () => {
    const input = $("importUrlsInput");
    if (!input) return;
    input.value = "";
    input.click();
  };
  button.addEventListener("click", importUrlsFallback);
  button.dataset.fallback = "1";
}

async function handleImportUrlsFile() {
  const input = $("importUrlsInput");
  const file = input && input.files && input.files[0];
  if (!file) return;
  try {
    if (Number(file.size) > 512 * 1024) {
      setDownloadsStatus({key: "importFileTooLarge"});
      return;
    }
    const text = await file.text();
    if (typeof text !== "string" || !text.trim()) {
      setDownloadsStatus({key: "urlsRequired"});
      return;
    }
    const data = await api("/api/downloads/import_text", {text});
    useSnapshot(data);
    setDownloadsStatus(data.message ? {raw: data.message} : null);
  } catch (error) {
    if (!error.auth) setDownloadsStatus({raw: error && error.message ? error.message : t("requestFailed")});
  } finally {
    if (input) input.value = "";
  }
}

async function handlePasteUrls() {
  const button = $("pasteUrls");
  if (button.disabled) return;
  button.disabled = true;
  try {
    let text = "";
    try {
      text = await navigator.clipboard.readText();
    } catch (_error) {
      setDownloadsStatus({raw: t("pasteUnavailable")});
      return;
    }
    if (typeof text !== "string" || !text.trim()) {
      setDownloadsStatus({key: "urlsRequired"});
      return;
    }
    const data = await api("/api/downloads/import_text", {text});
    useSnapshot(data);
    setDownloadsStatus(data.message ? {raw: data.message} : null);
  } catch (error) {
    if (!error.auth) setDownloadsStatus({raw: error.message});
  } finally {
    button.disabled = false;
  }
}

async function handleExportQueue() {
  const button = $("exportQueue");
  if (button.disabled) return;
  button.disabled = true;
  try {
    const data = await api("/api/downloads/export", {});
    const filename = typeof data.filename === "string" && data.filename ? data.filename : "uav-downloads.csv";
    const content = typeof data.content === "string" ? data.content : "";
    if (hasBridge("save_text_file")) {
      const saved = await window.pywebview.api.save_text_file(filename, content);
      if (saved) setDownloadsStatus({key: "exportComplete"});
      return;
    }
    const blob = new Blob(["\ufeff", content], {type: "text/csv;charset=utf-8"});
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = filename;
    document.body.append(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(url);
    setDownloadsStatus({key: "exportComplete"});
  } catch (error) {
    if (!error.auth) setDownloadsStatus({raw: error && error.message ? error.message : t("requestFailed")});
  } finally {
    button.disabled = false;
  }
}

function buildLanguageSelect() {
  const select = $("prefLang");
  const frag = document.createDocumentFragment();
  for (const entry of state.languages) {
    if (!Array.isArray(entry) || entry.length < 2) continue;
    const option = el("option", "", String(entry[1]));
    option.value = String(entry[0]);
    frag.append(option);
  }
  if (!frag.childNodes.length) {
    const option = el("option", "", String(state.langCode || state.lang));
    option.value = String(state.langCode || state.lang);
    frag.append(option);
  }
  select.replaceChildren(frag);
  if (Array.from(select.options).some(opt => opt.value === state.langCode)) select.value = state.langCode;
}

function renderSpeedTest() {
  const button = $("speedTest");
  if (!button) return;
  button.disabled = Boolean(state.speedtestBusy);
  const node = $("speedLatency");
  if (!node) return;
  const hintNode = $("speedHint");
  let hint = "";
  const status = state.speedtestStatus;
  if (!status) {
    node.textContent = "";
  } else if (status.key) {
    node.textContent = t(status.key);
    if (status.key === "speedTestFailed") hint = t("hintSpeedTest");
  } else {
    const results = Array.isArray(status.results) ? status.results : [];
    const frag = document.createDocumentFragment();
    let total = 0;
    let failures = 0;
    for (const result of results) {
      if (!result || typeof result !== "object") continue;
      if (frag.childNodes.length) frag.append(document.createTextNode(" · "));
      const ok = result.ok === true;
      const site = typeof result.site === "string" ? result.site : "";
      const text = ok ? `${site} ${Math.round(Number(result.latency_ms) || 0)} ms` : `${site} ${t("speedTestUnreachable")}`;
      frag.append(el("span", ok ? "speed-item ok" : "speed-item fail", text));
      total++;
      if (!ok) failures++;
    }
    node.replaceChildren(frag);
    if (total > 0 && failures === total) hint = t("hintUnreachable");
  }
  if (hintNode) {
    hintNode.textContent = hint;
    hintNode.hidden = !hint;
  }
}

async function runSpeedTest() {
  if (state.speedtestBusy) return;
  state.speedtestBusy = true;
  state.speedtestStatus = {key: "speedTesting"};
  renderSpeedTest();
  try {
    const data = await api("/api/speedtest", {});
    state.speedtestStatus = {results: Array.isArray(data && data.results) ? data.results : []};
  } catch (error) {
    if (!error.auth) state.speedtestStatus = {key: "speedTestFailed"};
  } finally {
    state.speedtestBusy = false;
    renderSpeedTest();
  }
}

function libraryFilteredItems() {
  const items = Array.isArray(state.libraryItems)
    ? state.libraryItems.filter(item => item && typeof item.name === "string" && item.name)
    : [];
  const query = String(state.libQuery || "").trim().toLowerCase();
  if (!query) return items;
  return items.filter(item => {
    const text = [item.title, item.name, item.site].map(value => typeof value === "string" ? value : "").join(" ").toLowerCase();
    return text.includes(query);
  });
}

function formatLibSize(bytes) {
  const value = Number(bytes);
  if (!Number.isFinite(value) || value <= 0) return "";
  if (value < 1024) return Math.round(value) + " B";
  const units = ["KB", "MB", "GB", "TB"];
  let size = value;
  let index = -1;
  do { size /= 1024; index++; } while (size >= 1024 && index < units.length - 1);
  return (size >= 100 ? size.toFixed(0) : size.toFixed(1)) + " " + units[index];
}

function renderLibraryStatus() {
  const statusNode = $("libStatus");
  if (statusNode) renderStatus(statusNode, state.libStatus);
  const items = Array.isArray(state.libraryItems) ? state.libraryItems.filter(item => item && typeof item.name === "string" && item.name) : [];
  const total = items.length;
  const countsNode = $("libCounts");
  if (countsNode) {
    const parts = [];
    if (state.libraryLoaded) {
      const shown = libraryFilteredItems().length;
      if (String(state.libQuery || "").trim() && shown !== total) parts.push(t("libraryShowing", {shown, total}));
      else parts.push(t("librarySummary", {n: total}));
      const missing = state.libraryMeta ? Number(state.libraryMeta.missingCovers) || 0 : 0;
      if (missing > 0) parts.push(t("libraryMissingCovers", {n: missing}));
    }
    countsNode.textContent = parts.join(" · ");
  }
  const emptyNode = $("libEmpty");
  if (emptyNode) emptyNode.hidden = !(state.libraryLoaded && total === 0);
  const refreshBtn = $("libRefresh");
  if (refreshBtn) refreshBtn.disabled = Boolean(state.libraryBusy);
}

function cacheLibCover(name, objectUrl) {
  const existing = state.libCoverCache.get(name);
  if (existing && existing !== objectUrl) URL.revokeObjectURL(existing);
  state.libCoverCache.delete(name);
  state.libCoverCache.set(name, objectUrl);
  while (state.libCoverCache.size > LIB_COVER_CACHE_MAX) {
    const oldestKey = state.libCoverCache.keys().next().value;
    const oldestUrl = state.libCoverCache.get(oldestKey);
    state.libCoverCache.delete(oldestKey);
    URL.revokeObjectURL(oldestUrl);
  }
}

function applyLibCoverTarget(name) {
  const target = state.libCoverTargets.get(name);
  const objectUrl = state.libCoverCache.get(name);
  if (!target || !target.img || !objectUrl) return;
  applyThumb(target.img, objectUrl);
}

function markLibCoverFailed(name) {
  const target = state.libCoverTargets.get(name);
  if (target && target.img) markThumbFailed(target.img);
}

async function runLibCoverTask(name) {
  if (!state.token || state.authStopped) return;
  const response = await fetch("/api/library/cover", {
    method: "POST", cache: "no-store", credentials: "omit",
    headers: {"Authorization": "Bearer " + state.token, "Content-Type": "application/json"},
    body: JSON.stringify({name})
  });
  if (response.status === 401) { authFailure(); markLibCoverFailed(name); return; }
  if (!response.ok) { markLibCoverFailed(name); return; }
  const blob = await response.blob();
  if (!blob || !blob.size) { markLibCoverFailed(name); return; }
  const objectUrl = URL.createObjectURL(blob);
  cacheLibCover(name, objectUrl);
  applyLibCoverTarget(name);
}

function drainLibCovers() {
  while (state.libCoverActive < LIB_COVER_CONCURRENCY) {
    if (!state.libCoverQueue.length) return;
    const name = state.libCoverQueue.shift();
    if (state.libCoverCache.has(name)) { applyLibCoverTarget(name); continue; }
    if (state.libCoverLoading.has(name)) continue;
    state.libCoverLoading.add(name);
    state.libCoverActive++;
    runLibCoverTask(name).catch(() => {}).finally(() => {
      state.libCoverActive--;
      state.libCoverLoading.delete(name);
      drainLibCovers();
    });
  }
}

function loadLibraryCover(name, img, box) {
  if (!name) return;
  if (state.libCoverCache.has(name)) {
    applyThumb(img, state.libCoverCache.get(name));
    return;
  }
  if (box && img) state.libCoverTargets.set(name, {img, box});
  if (state.libCoverLoading.has(name)) return;
  if (!state.libCoverQueue.includes(name)) state.libCoverQueue.push(name);
  drainLibCovers();
}

function handleLibIntersections(entries, observer) {
  for (const entry of entries) {
    if (!entry.isIntersecting) continue;
    observer.unobserve(entry.target);
    const img = entry.target;
    if (img.dataset.libGen !== String(state.libGen)) continue;
    const name = img.dataset.libCover || "";
    if (!name) continue;
    loadLibraryCover(name, img, img.parentElement);
  }
}

function buildLibraryCard(item) {
  const name = String(item.name);
  const root = el("article", "video-card lib-card");
  root.dataset.name = name;
  const thumb = buildThumbBox("video-thumb");
  const title = el("h3", "video-title", String(item.title || item.stem || name));
  const metaParts = [];
  if (item.site) metaParts.push(String(item.site));
  if (item.resolution) metaParts.push(String(item.resolution));
  const sizeText = formatLibSize(item.size);
  if (sizeText) metaParts.push(sizeText);
  const meta = el("p", "dl-meta lib-meta", metaParts.join(" · "));
  const actions = el("div", "card-actions");
  const playBtn = el("button", "lib-play primary", t("libraryPlay"));
  playBtn.type = "button";
  const folderBtn = el("button", "lib-folder", t("openFolder"));
  folderBtn.type = "button";
  folderBtn.hidden = !hasBridge("open_folder");
  actions.append(playBtn, folderBtn);
  root.append(thumb.box, title, meta, actions);
  playBtn.addEventListener("click", () => {
    if (playBtn.disabled) return;
    openWatch("", {libraryName: item.name});
  });
  folderBtn.addEventListener("click", () => {
    try {
      const result = window.pywebview.api.open_folder();
      if (result && typeof result.catch === "function") {
        result.catch(error => {
          state.libStatus = {raw: error && error.message ? error.message : t("openFolderFailed")};
          renderLibraryStatus();
        });
      }
    } catch (error) {
      state.libStatus = {raw: error && error.message ? error.message : t("openFolderFailed")};
      renderLibraryStatus();
    }
  });
  if (item.has_cover) {
    state.libCoverTargets.set(name, {img: thumb.img, box: thumb.box});
    if (state.libCoverCache.has(name)) {
      applyThumb(thumb.img, state.libCoverCache.get(name));
    } else {
      thumb.img.dataset.libCover = name;
      thumb.img.dataset.libGen = String(state.libGen);
      if (state.libObserver) state.libObserver.observe(thumb.img);
      else loadLibraryCover(name, thumb.img, thumb.box);
    }
  } else {
    markThumbFailed(thumb.img);
  }
  return root;
}

function renderLibrary() {
  state.libGen++;
  if (state.libObserver) { state.libObserver.disconnect(); state.libObserver = null; }
  if (typeof IntersectionObserver === "function" && !state.authStopped) {
    state.libObserver = new IntersectionObserver(handleLibIntersections, {root: null, rootMargin: "200px", threshold: 0.01});
  }
  state.libCoverTargets = new Map();
  const items = libraryFilteredItems();
  const frag = document.createDocumentFragment();
  for (const item of items) frag.append(buildLibraryCard(item));
  $("libGrid").replaceChildren(frag);
  if (state.libraryLoaded && state.libraryItems.length > 0 && items.length === 0) state.libStatus = {key: "libraryNoMatch"};
  else if (state.libStatus && state.libStatus.key === "libraryNoMatch") state.libStatus = null;
  renderLibraryStatus();
}

async function loadLibrary() {
  if (state.libraryBusy) return;
  if (!state.token || state.authStopped) return;
  state.libraryBusy = true;
  state.libStatus = {key: "libraryLoading"};
  renderLibraryStatus();
  try {
    const data = await api("/api/library", {});
    state.libraryItems = Array.isArray(data.items) ? data.items : [];
    state.libraryLoaded = true;
    state.libraryMeta = {
      dest: typeof data.dest === "string" ? data.dest : "",
      indexPath: typeof data.index_path === "string" ? data.index_path : "",
      missingCovers: Number(data.missing_covers) || 0,
      coverSources: Number(data.cover_sources) || 0
    };
    state.libStatus = null;
    state.libraryBusy = false;
    renderLibrary();
    if ((Number(data.missing_covers) || 0) > 0 && (Number(data.cover_sources) || 0) > 0) fetchLibraryCovers();
  } catch (error) {
    if (!error.auth) state.libStatus = {raw: error.message};
    renderLibraryStatus();
  } finally {
    state.libraryBusy = false;
    renderLibraryStatus();
  }
}

async function fetchLibraryCovers() {
  if (state.libraryCoversBusy) return;
  if (!state.token || state.authStopped) return;
  state.libraryCoversBusy = true;
  state.libStatus = {key: "libraryCoversWorking"};
  renderLibraryStatus();
  try {
    const data = await api("/api/library/covers", {});
    state.libraryItems = Array.isArray(data.items) ? data.items : [];
    state.libraryMeta = {
      dest: typeof data.dest === "string" ? data.dest : "",
      indexPath: typeof data.index_path === "string" ? data.index_path : "",
      missingCovers: Number(data.missing_covers) || 0,
      coverSources: Number(data.cover_sources) || 0
    };
    state.libStatus = {
      key: "libraryCoversSummary",
      vars: {downloaded: Number(data.downloaded) || 0, failed: Number(data.failed) || 0}
    };
    renderLibrary();
  } catch (error) {
    if (!error.auth) {
      state.libStatus = {raw: error.message};
      renderLibraryStatus();
    }
  } finally {
    state.libraryCoversBusy = false;
    renderLibraryStatus();
  }
}

function setHistStatus(status) {
  state.histStatus = status;
  renderStatus($("histStatus"), status);
}

function historyFilteredItems() {
  const items = Array.isArray(state.historyItems)
    ? state.historyItems.filter(item => item && typeof item.url === "string" && item.url)
    : [];
  const query = String(state.histQuery || "").trim().toLowerCase();
  if (!query) return items;
  return items.filter(item => {
    const text = [item.title, item.site, item.url].map(value => typeof value === "string" ? value : "").join(" ").toLowerCase();
    return text.includes(query);
  });
}

function formatHistoryTime(value) {
  const stamp = Number(value);
  if (!Number.isFinite(stamp) || stamp <= 0) return "";
  const date = new Date(stamp * 1000);
  if (Number.isNaN(date.getTime())) return "";
  return date.toLocaleString();
}

function buildHistoryCard(item) {
  const root = el("article", "video-card lib-card hist-card");
  root.dataset.url = item.url;
  const thumb = buildThumbBox("video-thumb");
  if (item.duration) thumb.box.append(el("span", "duration", String(item.duration)));
  const title = el("h3", "video-title", String(item.title || item.url));
  const metaParts = [];
  if (item.site) metaParts.push(String(item.site));
  const when = formatHistoryTime(item.watched_at);
  if (when) metaParts.push(when);
  const meta = el("p", "dl-meta lib-meta", metaParts.join(" · "));
  const actions = el("div", "card-actions");
  const watchBtn = el("button", "lib-play primary", previewLabel());
  watchBtn.type = "button";
  const downloadBtn = el("button", "card-download", t("download"));
  downloadBtn.type = "button";
  actions.append(watchBtn, downloadBtn);
  root.append(thumb.box, title, meta, actions);
  const open = async () => {
    if (watchBtn.disabled) return;
    watchBtn.disabled = true;
    try {
      await openWatch(item.url, {video: item, site: item.site || ""});
    } catch (error) {
      if (!error.auth) setHistStatus({raw: error.message});
    } finally {
      watchBtn.disabled = false;
    }
  };
  watchBtn.addEventListener("click", open);
  thumb.box.addEventListener("click", () => { if (isVideoMode()) open(); });
  title.addEventListener("click", () => { if (isVideoMode()) open(); });
  downloadBtn.addEventListener("click", async () => {
    if (downloadBtn.disabled) return;
    downloadBtn.disabled = true;
    try {
      const data = await api("/api/downloads/add", {urls: [item.url]});
      if (data.message) setHistStatus({raw: data.message});
      useSnapshot(data);
    } catch (error) {
      if (!error.auth) setHistStatus({raw: error.message});
    } finally {
      downloadBtn.disabled = false;
    }
  });
  if (typeof item.thumbnail === "string" && item.thumbnail) {
    enqueueThumb(item.thumbnail, item.site || "", thumb.img, null, 1);
  } else {
    markThumbFailed(thumb.img);
  }
  return root;
}

function renderHistory() {
  const all = Array.isArray(state.historyItems)
    ? state.historyItems.filter(item => item && typeof item.url === "string" && item.url)
    : [];
  const items = historyFilteredItems();
  if (state.historyLoaded && all.length > 0 && items.length === 0) {
    state.histStatus = {key: "historyNoMatch"};
  } else if (state.histStatus && state.histStatus.key === "historyNoMatch") {
    state.histStatus = null;
  }
  renderStatus($("histStatus"), state.histStatus);
  const frag = document.createDocumentFragment();
  for (const item of items) frag.append(buildHistoryCard(item));
  $("histGrid").replaceChildren(frag);
  const counts = $("histCount");
  if (counts) {
    if (!state.historyLoaded) setText(counts, "");
    else if (String(state.histQuery || "").trim()) setText(counts, t("historyShowing", {shown: items.length, total: all.length}));
    else setText(counts, t("historyCount", {n: all.length}));
  }
  const empty = $("histEmpty");
  if (empty) empty.hidden = !(state.historyLoaded && all.length === 0);
  const clearBtn = $("histClear");
  if (clearBtn) clearBtn.disabled = !all.length;
}

async function loadHistory() {
  if (state.historyBusy) return;
  if (!state.token || state.authStopped) return;
  state.historyBusy = true;
  state.histStatus = {key: "historyLoading"};
  renderHistory();
  try {
    const data = await api("/api/history", {});
    state.historyItems = Array.isArray(data.items) ? data.items : [];
    state.historyLoaded = true;
    state.histStatus = null;
  } catch (error) {
    if (!error.auth) state.histStatus = {raw: error.message};
  } finally {
    state.historyBusy = false;
    renderHistory();
  }
}

async function recordHistory(video, site) {
  if (!video || typeof video.url !== "string" || !video.url) return;
  try {
    const data = await api("/api/history/add", {
      url: video.url,
      title: typeof video.title === "string" ? video.title : "",
      site: typeof site === "string" ? site : "",
      thumbnail: typeof video.thumbnail === "string" ? video.thumbnail : "",
      duration: video.duration === undefined || video.duration === null ? "" : String(video.duration)
    });
    if (data && Array.isArray(data.items)) {
      state.historyItems = data.items;
      state.historyLoaded = true;
      if (state.tab === "history") renderHistory();
    }
  } catch (_error) {
    // History bookkeeping must never break opening a video.
  }
}

async function handleHistoryClear() {
  if (!state.historyItems.length) return;
  if (typeof window.confirm === "function" && !window.confirm(t("historyClearConfirm"))) return;
  try {
    const data = await api("/api/history/clear", {});
    state.historyItems = Array.isArray(data.items) ? data.items : [];
    state.histStatus = null;
    renderHistory();
  } catch (error) {
    if (!error.auth) setHistStatus({raw: error.message});
  }
}

function renderProxyStatus() {
  const node = $("proxyStatus");
  if (!node) return;
  const prefs = state.prefs || {};
  const mode = typeof prefs.proxy_mode === "string" ? prefs.proxy_mode : "";
  let text = "";
  if (mode === "manual") text = t("proxyManual");
  else if (mode === "system") {
    const status = typeof prefs.system_proxy_status === "string" ? prefs.system_proxy_status : "";
    const url = typeof prefs.system_proxy_url === "string" ? prefs.system_proxy_url : "";
    if (status === "detected") text = t("proxySystemDetected", {url});
    else if (status === "pac") text = t("proxySystemPac");
    else if (status === "invalid") text = t("proxySystemInvalid");
    else text = t("proxySystemDisabled");
  } else if (mode === "direct") text = t("proxyDirect");
  node.textContent = text;
}

function renderCfStatus() {
  const node = $("cfStatus");
  if (!node) return;
  const hosts = Array.isArray(state.cfHosts) ? state.cfHosts : [];
  if (!hosts.length) { node.textContent = t("cfNone"); return; }
  node.textContent = t("cfHosts", {hosts: hosts.map(String).join(", ")});
}

function applyCfHosts(data) {
  if (data && Array.isArray(data.hosts)) state.cfHosts = data.hosts.map(String);
  renderCfStatus();
}

function syncClashGroupSelect() {
  const select = $("clashGroup");
  if (!select) return;
  const prefs = state.prefs || {};
  const wanted = typeof prefs.clash_group === "string" ? prefs.clash_group : "";
  const info = state.clashInfo;
  const groups = info && Array.isArray(info.groups) ? info.groups : [];
  const frag = document.createDocumentFragment();
  const auto = el("option", "", t("clashGroupAuto"));
  auto.value = "";
  frag.append(auto);
  const names = [];
  for (const group of groups) {
    if (!group || typeof group.name !== "string" || !group.name) continue;
    const option = el("option", "", group.name + " (" + (Number(group.count) || 0) + ")");
    option.value = group.name;
    frag.append(option);
    names.push(group.name);
  }
  select.replaceChildren(frag);
  select.value = wanted && names.includes(wanted) ? wanted : "";
}

function syncClashInputs() {
  if (!$("clashMode")) return;
  const prefs = state.prefs || {};
  const mode = typeof prefs.clash_mode === "string" && ["auto", "http", "pipe"].includes(prefs.clash_mode) ? prefs.clash_mode : "auto";
  $("clashMode").value = mode;
  $("clashController").value = typeof prefs.clash_controller === "string" ? prefs.clash_controller : "";
  $("clashSecret").value = typeof prefs.clash_secret === "string" ? prefs.clash_secret : "";
  $("clashPipe").value = typeof prefs.clash_pipe === "string" ? prefs.clash_pipe : "";
  $("clashTimeout").value = String(Number(prefs.clash_timeout_ms) || 5000);
  $("clashConcurrency").value = String(Number(prefs.clash_concurrency) || 12);
  $("clashAuto").value = String(Number(prefs.clash_auto_minutes) || 0);
  $("clashEnabled").checked = prefs.clash_enabled !== false;
  $("clashDeep").checked = prefs.clash_deep_check !== false;
  syncClashGroupSelect();
}

function renderClashStatus() {
  const node = $("clashStatus");
  if (!node) return;
  const info = state.clashInfo;
  const disabled = Boolean(info && info.enabled === false);
  const testBtn = $("clashTest");
  if (testBtn) testBtn.disabled = disabled || Boolean(state.clashBusy);
  const refreshBtn = $("clashRefresh");
  if (refreshBtn) refreshBtn.disabled = disabled;
  if (!info) { renderStatus(node, null); return; }
  if (disabled) {
    renderStatus(node, {raw: t("clashDisabled")});
    return;
  }
  if (info.available) {
    renderStatus(node, {raw: t("clashConnected", {
      transport: typeof info.transport === "string" ? info.transport : "",
      endpoint: typeof info.endpoint === "string" ? info.endpoint : "",
      version: typeof info.version === "string" ? info.version : "",
      group: typeof info.group === "string" ? info.group : "",
      count: Array.isArray(info.nodes) ? info.nodes.length : 0
    })});
  } else {
    const detail = typeof info.error === "string" && info.error ? " · " + info.error : "";
    renderStatus(node, {raw: t("clashUnavailable") + detail});
  }
}

function clashSortValue(node, key, results) {
  if (key === "__node__") return String(node);
  const cells = results[node] && typeof results[node] === "object" ? results[node] : {};
  const cell = cells[key];
  if (!cell || typeof cell !== "object") return null;
  const delay = Number(cell.delay_ms);
  if (cell.delay_ms === null || cell.delay_ms === undefined || !Number.isFinite(delay)) return null;
  return delay;
}

function clashSortedNodes(nodes, results) {
  const key = state.clashSortKey;
  const dir = state.clashSortDir === -1 ? -1 : 1;
  if (!key) return nodes.slice();
  return nodes.slice().sort((a, b) => {
    const va = clashSortValue(a, key, results);
    const vb = clashSortValue(b, key, results);
    if (key === "__node__") return dir * String(va).localeCompare(String(vb));
    if (va === null && vb === null) return 0;
    if (va === null) return 1;
    if (vb === null) return -1;
    return dir * (va - vb);
  });
}

function clashHeaderCell(label, key) {
  const active = state.clashSortKey === key;
  const arrow = active ? (state.clashSortDir === -1 ? " ▼" : " ▲") : "";
  const th = el("th", "clash-sortable", label + arrow);
  th.dataset.sortKey = key;
  th.tabIndex = 0;
  if (active) th.setAttribute("aria-sort", state.clashSortDir === -1 ? "descending" : "ascending");
  const activate = () => {
    if (state.clashSortKey === key) state.clashSortDir = state.clashSortDir === 1 ? -1 : 1;
    else { state.clashSortKey = key; state.clashSortDir = 1; }
    renderClashResults();
  };
  th.addEventListener("click", activate);
  th.addEventListener("keydown", event => {
    if (event.key === "Enter" || event.key === " ") { event.preventDefault(); activate(); }
  });
  return th;
}

function renderClashResults() {
  const container = $("clashResults");
  const progress = $("clashProgress");
  if (!container || !progress) return;
  const job = state.clashJob;
  if (!job || typeof job !== "object") {
    container.replaceChildren();
    setText(progress, "");
    return;
  }
  const sites = Array.isArray(job.sites) ? job.sites.filter(site => site && typeof site.key === "string" && site.key) : [];
  const nodes = Array.isArray(job.nodes) ? job.nodes.filter(node => typeof node === "string" && node) : [];
  const results = job.results && typeof job.results === "object" ? job.results : {};
  let ok = 0;
  let blocked = 0;
  let failed = 0;
  let skipped = 0;
  for (const node of nodes) {
    const cells = results[node] && typeof results[node] === "object" ? results[node] : {};
    for (const site of sites) {
      const cell = cells[site.key];
      if (!cell || typeof cell !== "object") continue;
      if (cell.ok === true) ok++;
      else if (cell.state === "blocked") blocked++;
      else if (cell.state === "skipped") skipped++;
      else failed++;
    }
  }
  if (job.state === "running") setText(progress, t("clashProgress", {done: Number(job.done) || 0, total: Number(job.total) || 0}));
  else if (job.state === "error") setText(progress, t("clashFailed", {error: typeof job.error === "string" ? job.error : ""}));
  else if (job.state === "done") setText(progress, t("clashDone", {ok, blocked, skipped, failed, total: Number(job.total) || (ok + blocked + skipped + failed)}));
  else setText(progress, "");
  if (!sites.length || !nodes.length) {
    container.replaceChildren();
    return;
  }
  const ordered = clashSortedNodes(nodes, results);
  const table = el("table", "clash-table");
  const thead = document.createElement("thead");
  const headRow = document.createElement("tr");
  headRow.append(clashHeaderCell(t("clashNode"), "__node__"));
  for (const site of sites) headRow.append(clashHeaderCell(site.key, site.key));
  thead.append(headRow);
  const tbody = document.createElement("tbody");
  for (const node of ordered) {
    const row = document.createElement("tr");
    const nameCell = el("td", "clash-node", node);
    nameCell.title = node;
    row.append(nameCell);
    const cells = results[node] && typeof results[node] === "object" ? results[node] : {};
    for (const site of sites) {
      const cell = cells[site.key];
      let text = "";
      let cls = "";
      if (cell && typeof cell === "object") {
        if (cell.ok === true) { text = Math.round(Number(cell.delay_ms) || 0) + " ms"; cls = "clash-ok"; }
        else if (cell.state === "blocked") { text = t("clashBlockedCell"); cls = "clash-warn"; }
        else if (cell.state === "skipped") { text = t("clashSkippedCell"); cls = "clash-skip"; }
        else { text = t("clashFailCell"); cls = "clash-fail"; }
      }
      const td = el("td", cls, text);
      if (cell && cell.ok !== true) {
        const detail = [];
        if (typeof cell.error === "string" && cell.error) detail.push(cell.error);
        if (cell.status !== undefined && cell.status !== null) detail.push("HTTP " + cell.status);
        if (cell.delay_ms !== undefined && cell.delay_ms !== null) detail.push(Math.round(Number(cell.delay_ms)) + " ms");
        if (detail.length) td.title = detail.join(" · ");
      } else if (cell && cell.ok === true && cell.status !== undefined && cell.status !== null) {
        td.title = "HTTP " + cell.status;
      }
      row.append(td);
    }
    tbody.append(row);
  }
  table.append(thead, tbody);
  container.replaceChildren(table);
}

async function loadClashStatus() {
  if (!state.token || state.authStopped) return;
  try {
    const data = await api("/api/clash/status", {});
    state.clashInfo = data.info && typeof data.info === "object" ? data.info : null;
    if (data.job && typeof data.job === "object") state.clashJob = data.job;
    syncClashGroupSelect();
    renderClashStatus();
    renderClashResults();
    if (state.clashJob && state.clashJob.state === "running") scheduleClashPoll();
  } catch (error) {
    if (error.auth) return;
    state.clashInfo = {available: false, error: error.message, groups: [], nodes: [], sites: []};
    syncClashGroupSelect();
    renderClashStatus();
  }
}

function scheduleClashPoll() {
  if (state.clashPollTimer !== null) return;
  state.clashPollTimer = setTimeout(async () => {
    state.clashPollTimer = null;
    await loadClashStatus();
    if (state.clashJob && state.clashJob.state === "running") scheduleClashPoll();
  }, 1000);
}

async function runClashTest() {
  if (state.clashBusy) return;
  if (state.clashInfo && state.clashInfo.enabled === false) return;
  state.clashBusy = true;
  const button = $("clashTest");
  if (button) button.disabled = true;
  try {
    const data = await api("/api/clash/test", {});
    if (data.info && typeof data.info === "object") state.clashInfo = data.info;
    if (data.job && typeof data.job === "object") state.clashJob = data.job;
    syncClashGroupSelect();
    renderClashStatus();
    renderClashResults();
    if (state.clashJob && state.clashJob.state === "running") scheduleClashPoll();
  } catch (error) {
    if (!error.auth) setSettingsStatus({raw: error.message});
  } finally {
    state.clashBusy = false;
    if (button) button.disabled = Boolean(state.clashInfo && state.clashInfo.enabled === false);
  }
}

async function saveClashPrefs() {
  const body = {
    clash_enabled: $("clashEnabled").checked,
    clash_deep_check: $("clashDeep").checked,
    clash_mode: $("clashMode").value,
    clash_controller: $("clashController").value.trim(),
    clash_secret: $("clashSecret").value.trim(),
    clash_pipe: $("clashPipe").value.trim(),
    clash_group: $("clashGroup").value,
    clash_timeout_ms: Number($("clashTimeout").value),
    clash_concurrency: Number($("clashConcurrency").value),
    clash_auto_minutes: Number($("clashAuto").value)
  };
  try {
    const data = await api("/api/prefs", body);
    if (data.prefs && typeof data.prefs === "object") state.prefs = data.prefs;
    syncPrefInputs();
    applyTheme();
    applyUiMode();
    scheduleClashAuto();
    setSettingsStatus({key: "clashSaved"});
    await loadClashStatus();
  } catch (error) {
    if (!error.auth) setSettingsStatus({raw: error.message});
  }
}

function scheduleClashAuto() {
  if (state.clashAutoTimer !== null) { clearInterval(state.clashAutoTimer); state.clashAutoTimer = null; }
  if (state.prefs && state.prefs.clash_enabled === false) return;
  const minutes = Number(state.prefs && state.prefs.clash_auto_minutes) || 0;
  if (!(minutes > 0)) return;
  const interval = Math.min(1440, Math.max(1, Math.round(minutes))) * 60000;
  state.clashAutoTimer = setInterval(() => {
    if (!state.token || state.authStopped) return;
    if (state.clashJob && state.clashJob.state === "running") return;
    runClashTest();
  }, interval);
}

function syncPrefInputsField(key) {
  const prefs = state.prefs || {};
  if (key === "dest" && typeof prefs.dest === "string") {
    $("prefDest").value = prefs.dest;
    $("dlDest").value = prefs.dest;
  }
  else if (key === "resolution" && typeof prefs.resolution === "string") $("prefResolution").value = prefs.resolution;
  else if (key === "max_workers" && prefs.max_workers !== undefined) $("prefWorkers").value = String(prefs.max_workers);
  else if (key === "concurrency" && prefs.concurrency !== undefined) $("prefConcurrency").value = String(prefs.concurrency);
  else if (key === "lang") {
    const select = $("prefLang");
    if (Array.from(select.options).some(opt => opt.value === state.langCode)) select.value = state.langCode;
  }
  else if (key === "theme" && typeof prefs.theme === "string") $("prefTheme").value = prefs.theme;
  else if (key === "filename_mode" && typeof prefs.filename_mode === "string") $("prefFilenameMode").value = prefs.filename_mode;
  else if (key === "filename_template" && typeof prefs.filename_template === "string") $("prefFilenameTemplate").value = prefs.filename_template;
  else if (key === "speed_limit_mbps" && prefs.speed_limit_mbps !== undefined) {
    $("prefSpeedLimit").value = String(prefs.speed_limit_mbps);
    const select = $("speedSelect");
    const target = Number(prefs.speed_limit_mbps);
    let matched = null;
    for (const opt of select.options) { if (Number(opt.value) === target) { matched = opt; break; } }
    if (matched) select.value = matched.value;
    else {
      let custom = select.querySelector('option[data-custom="1"]');
      if (!custom) {
        custom = document.createElement("option");
        custom.dataset.custom = "1";
        select.append(custom);
      }
      custom.value = String(prefs.speed_limit_mbps);
      custom.textContent = String(prefs.speed_limit_mbps) + " MB/s";
      select.value = custom.value;
    }
  }
  else if (key === "auto_retry_count" && prefs.auto_retry_count !== undefined) $("prefAutoRetry").value = String(prefs.auto_retry_count);
  else if (key === "minimum_free_gb" && prefs.minimum_free_gb !== undefined) $("prefMinFree").value = String(prefs.minimum_free_gb);
  else if (key === "notify_on_complete" && prefs.notify_on_complete !== undefined) $("prefNotify").checked = Boolean(prefs.notify_on_complete);
  else if (key === "subtitle" && typeof prefs.subtitle === "string") $("prefSubtitle").value = prefs.subtitle;
  else if (key === "recognition_quality" && typeof prefs.recognition_quality === "string") $("prefRecognitionQuality").value = prefs.recognition_quality;
  else if (key === "proxy_url" && typeof prefs.proxy_url === "string") $("prefProxyUrl").value = prefs.proxy_url;
  else if (key === "fast_engine") $("prefFastEngine").checked = Boolean(prefs.fast_engine);
  else if (key === "fast_connections") $("prefFastConnections").value = String(prefs.fast_connections);
}

function syncPrefInputs() {
  for (const key of PREF_FIELD_KEYS) syncPrefInputsField(key);
  syncClashInputs();
  renderProxyStatus();
  renderCfStatus();
}

async function savePref(key, value) {
  try {
    const body = {};
    body[key] = value;
    const data = await api("/api/prefs", body);
    if (data.prefs && typeof data.prefs === "object") state.prefs = data.prefs;
    if (typeof data.lang === "string" && data.lang) {
      state.langCode = data.lang;
      state.prefs.lang = data.lang;
      const normalized = normalizeLang(data.lang);
      if (normalized !== state.lang) { state.lang = normalized; applyI18n(); }
    }
    applyTheme();
    applyUiMode();
    syncPrefInputsField(key);
    renderProxyStatus();
    renderCfStatus();
    useSnapshot(data);
    renderDownloadsHeader();
    setSettingsStatus({key: "saved"});
    if (state.settingsTimer !== null) clearTimeout(state.settingsTimer);
    state.settingsTimer = setTimeout(() => { state.settingsTimer = null; setSettingsStatus(null); }, 1800);
  } catch (error) {
    if (!error.auth) setSettingsStatus({raw: error.message});
  }
}

function saveWorkersPref() {
  const value = Number($("prefWorkers").value);
  if (!Number.isInteger(value) || value < 1 || value > 16) { setSettingsStatus({key: "invalidWorkers"}); return; }
  savePref("max_workers", value);
}

function saveConcurrencyPref() {
  const value = Number($("prefConcurrency").value);
  if (!Number.isInteger(value) || value < 1 || value > 32) { setSettingsStatus({key: "invalidConcurrency"}); return; }
  savePref("concurrency", value);
}

function saveFastConnectionsPref() {
  const value = Number($("prefFastConnections").value);
  if (!Number.isInteger(value) || value < 4 || value > 64) { setSettingsStatus({key: "invalidFastConnections"}); return; }
  savePref("fast_connections", value);
}

function saveFilenameTemplatePref() {
  const value = $("prefFilenameTemplate").value.trim();
  if (!value) { setSettingsStatus({key: "filenameTemplateRequired"}); return; }
  savePref("filename_template", value);
}

function saveSpeedLimitPref() {
  const raw = $("prefSpeedLimit").value.trim();
  const value = Number(raw);
  if (!raw || !Number.isFinite(value) || value < 0 || value > 10000) { setSettingsStatus({key: "invalidSpeedLimit"}); return; }
  savePref("speed_limit_mbps", value);
}

function saveAutoRetryPref() {
  const raw = $("prefAutoRetry").value.trim();
  const value = Number(raw);
  if (!raw || !Number.isInteger(value) || value < 0 || value > 10) { setSettingsStatus({key: "invalidAutoRetry"}); return; }
  savePref("auto_retry_count", value);
}

function saveMinFreePref() {
  const raw = $("prefMinFree").value.trim();
  const value = Number(raw);
  if (!raw || !Number.isFinite(value) || value < 0 || value > 1024) { setSettingsStatus({key: "invalidMinFree"}); return; }
  savePref("minimum_free_gb", value);
}

function updateLatestLabel(data) {
  const latest = data && data.latest && typeof data.latest === "object" ? data.latest : {};
  const tag = typeof latest.tag === "string" ? latest.tag : "";
  const version = typeof latest.version === "string" ? latest.version : "";
  return tag || version;
}

function updateCurrentLabel(data) {
  if (data && typeof data.current_label === "string" && data.current_label) return data.current_label;
  const version = data && typeof data.current_version === "string" ? data.current_version : "";
  return version ? ("v" + version.replace(/^v/i, "")) : "";
}

function updatePhase(data) {
  return data && typeof data.phase === "string" ? data.phase : "idle";
}

function clearUpdatePoll() {
  if (state.updatePollTimer !== null) { clearTimeout(state.updatePollTimer); state.updatePollTimer = null; }
}

function renderUpdateBanner(data, phase) {
  const banner = $("updateBanner");
  const textNode = $("updateBannerText");
  const installBtn = $("updateBannerInstall");
  const laterBtn = $("updateBannerLater");
  if (!banner || !textNode || !installBtn || !laterBtn) return;
  let text = "";
  let show = false;
  let showButtons = false;
  const latest = updateLatestLabel(data);
  const current = updateCurrentLabel(data);
  if (phase === "downloading") {
    show = true;
    const total = Number(data && data.total) || 0;
    const pct = Math.max(0, Math.min(100, Number(data && data.progress) || 0));
    text = total > 0 ? t("updateDownloading", {pct}) : t("updateDownloadingUnknown");
  } else if (phase === "restarting") {
    show = true;
    text = t("updateRestarting");
  } else if (phase === "restart_required") {
    show = true;
    text = t("updateRestartRequired");
    showButtons = true;
  } else if (phase === "available") {
    if (data && data.can_install !== false && !state.updateDismissed) {
      show = true;
      text = t("updateBannerText", {version: latest || current, current});
      showButtons = true;
    }
  } else if (phase === "failed") {
    if (data && data.restart_required && !state.updateDismissed) {
      show = true;
      text = t("updateRestartRequired");
      showButtons = true;
    } else if (data && data.available && data.can_install !== false && !state.updateDismissed) {
      show = true;
      text = data.error_kind === "install"
        ? t("updateFailed")
        : t("updateBannerText", {version: latest || current, current});
      showButtons = true;
    }
  }
  banner.hidden = !show;
  if (show) setText(textNode, text);
  const restartAction = phase === "restart_required" || (phase === "failed" && data && data.restart_required);
  setText(installBtn, restartAction ? t("updateRestartNow") : t("updateNow"));
  installBtn.hidden = !showButtons;
  laterBtn.hidden = !showButtons;
  installBtn.disabled = Boolean(state.updateBusy) || phase === "downloading" || phase === "restarting";
}

function renderUpdateState() {
  const data = state.update && typeof state.update === "object" ? state.update : null;
  const phase = updatePhase(data);
  const busyPhase = phase === "checking" || phase === "downloading" || phase === "restarting";
  const versionNode = $("updateVersion");
  const statusNode = $("updateStatus");
  const checkBtn = $("updateCheck");
  const installBtn = $("updateInstall");
  const notes = $("updateNotes");
  const progressWrap = $("updateProgressWrap");
  const progress = $("updateProgress");
  if (versionNode) {
    const current = data ? updateCurrentLabel(data) : "";
    setText(versionNode, current ? t("updateCurrent", {version: current}) : "");
  }
  let status = "";
  let showInstall = false;
  let showRestart = false;
  let showProgress = false;
  if (data) {
    const latest = updateLatestLabel(data) || updateCurrentLabel(data);
    if (phase === "checking") status = t("updateChecking");
    else if (phase === "uptodate") status = t("updateUpToDate");
    else if (phase === "available") {
      status = t("updateAvailable", {version: latest});
      if (data.can_install === false) status += " " + t("updateUnsupported");
      else showInstall = true;
    } else if (phase === "downloading") {
      showProgress = true;
      const total = Number(data.total) || 0;
      const pct = Math.max(0, Math.min(100, Number(data.progress) || 0));
      status = total > 0 ? t("updateDownloading", {pct}) : t("updateDownloadingUnknown");
    } else if (phase === "restart_required") {
      showProgress = true;
      showRestart = true;
      status = t("updateRestartRequired");
    } else if (phase === "restarting") {
      showProgress = true;
      status = t("updateRestarting");
    } else if (phase === "failed") {
      if (data.restart_required) {
        status = t("updateRestartRequired");
        showRestart = true;
      } else {
        status = data.error_kind === "check" ? t("updateCheckFailed") : t("updateFailed");
        if (data.available && data.can_install !== false) showInstall = true;
      }
    }
  }
  setText(statusNode, status);
  if (checkBtn) checkBtn.disabled = busyPhase || Boolean(state.updateBusy);
  if (installBtn) {
    installBtn.hidden = !(showInstall || showRestart) || busyPhase;
    installBtn.disabled = Boolean(state.updateBusy) || busyPhase;
    setText(installBtn, showRestart ? t("updateRestartNow") : t("updateNow"));
  }
  if (progressWrap) progressWrap.hidden = !showProgress;
  if (progress) {
    const pct = showProgress ? Math.max(0, Math.min(100, Number(data && data.progress) || 0)) : 0;
    progress.value = pct;
    progress.setAttribute("aria-valuetext", String(pct) + "%");
  }
  if (notes) {
    const raw = data && data.latest && typeof data.latest === "object" && typeof data.latest.notes === "string" ? data.latest.notes.trim() : "";
    const showNotes = Boolean(raw) && (phase === "available" || phase === "downloading" || phase === "restarting" || phase === "restart_required");
    notes.hidden = !showNotes;
    if (showNotes) setText(notes, t("updateNotesLabel") + "\n" + raw);
  }
  renderUpdateBanner(data, phase);
}

function scheduleUpdatePoll() {
  clearUpdatePoll();
  const phase = updatePhase(state.update);
  const checking = phase === "checking" && !state.updateBusy;
  if (phase !== "downloading" && phase !== "restarting" && !checking) {
    state.updateCheckPolls = 0;
    return;
  }
  if (!state.token || state.authStopped) return;
  let delay = 500;
  if (checking) {
    // Another client (phone/tab) is running the check: poll until it ends.
    state.updateCheckPolls = (Number(state.updateCheckPolls) || 0) + 1;
    if (state.updateCheckPolls > 25) {
      state.updateCheckPolls = 0;
      state.update = Object.assign({}, state.update || {}, {phase: "failed", error_kind: "check", error: "check_failed"});
      renderUpdateState();
      return;
    }
    delay = 700;
  } else {
    state.updateCheckPolls = 0;
  }
  state.updatePollTimer = setTimeout(() => { state.updatePollTimer = null; pollUpdateState(); }, delay);
}

async function pollUpdateState() {
  if (!state.token || state.authStopped) return;
  if (state.updatePollBusy) { scheduleUpdatePoll(); return; }
  state.updatePollBusy = true;
  const wasRestarting = updatePhase(state.update) === "restarting";
  try {
    const data = await api("/api/update/state", {});
    if (data && typeof data === "object") {
      state.update = data;
      renderUpdateState();
    }
  } catch (error) {
    if (error && error.auth) return;
    if (wasRestarting) {
      state.updatePollTimer = setTimeout(() => { state.updatePollTimer = null; pollUpdateState(); }, 1200);
      return;
    }
  } finally {
    state.updatePollBusy = false;
  }
  scheduleUpdatePoll();
}

function applyUpdateState(data) {
  if (!data || typeof data !== "object") return;
  state.update = data;
  renderUpdateState();
  scheduleUpdatePoll();
}

async function checkForUpdates() {
  if (!state.token || state.authStopped || state.updateBusy) return;
  const phase = updatePhase(state.update);
  if (phase === "downloading" || phase === "restarting" || phase === "restart_required") return;
  if (state.update && state.update.restart_required) return;
  state.updateBusy = true;
  const previous = state.update && typeof state.update === "object" ? state.update : {};
  state.update = Object.assign({}, previous, {phase: "checking", error: "", error_kind: ""});
  state.updateDismissed = false;
  renderUpdateState();
  try {
    const data = await api("/api/update/check", {});
    if (data && typeof data === "object") {
      state.update = data;
      state.updateDismissed = false;
    }
    renderUpdateState();
    scheduleUpdatePoll();
  } catch (error) {
    if (!error.auth) {
      state.update = Object.assign({}, previous, {phase: "failed", error_kind: "check", error: "check_failed"});
      renderUpdateState();
    }
  } finally {
    state.updateBusy = false;
    renderUpdateState();
    scheduleUpdatePoll();
  }
}

async function restartUpdate() {
  if (!state.token || state.authStopped || state.updateBusy) return;
  const phase = updatePhase(state.update);
  if (phase === "downloading" || phase === "restarting") return;
  if (!(state.update && state.update.restart_required)) {
    renderUpdateState();
    return;
  }
  state.updateBusy = true;
  renderUpdateState();
  try {
    const data = await api("/api/update/restart", {});
    if (data && data.state && typeof data.state === "object") {
      state.update = data.state;
      renderUpdateState();
    }
    if (data && data.ok === false) {
      const reason = typeof data.reason === "string" ? data.reason : "";
      state.update = Object.assign({}, state.update || {}, {phase: "failed", error_kind: "install", error: reason || "apply_failed"});
      renderUpdateState();
    }
    scheduleUpdatePoll();
  } catch (error) {
    if (!error.auth) {
      state.update = Object.assign({}, state.update || {}, {phase: "failed", error_kind: "install", error: "apply_failed"});
      renderUpdateState();
    }
  } finally {
    state.updateBusy = false;
    renderUpdateState();
    scheduleUpdatePoll();
  }
}

function handleUpdateAction() {
  const phase = updatePhase(state.update);
  if (phase === "restart_required" || (state.update && state.update.restart_required)) {
    restartUpdate();
  } else {
    installUpdate();
  }
}

async function installUpdate() {
  if (!state.token || state.authStopped || state.updateBusy) return;
  const phase = updatePhase(state.update);
  if (phase === "downloading" || phase === "restarting") return;
  if (phase === "restart_required") { restartUpdate(); return; }
  if (state.update && state.update.can_install === false) {
    renderUpdateState();
    return;
  }
  state.updateBusy = true;
  renderUpdateState();
  try {
    const data = await api("/api/update/install", {});
    if (data && data.state && typeof data.state === "object") {
      state.update = data.state;
      renderUpdateState();
    }
    if (data && data.ok === false) {
      const reason = typeof data.reason === "string" ? data.reason : "";
      if (reason === "not_frozen") {
        state.update = Object.assign({}, state.update || {}, {phase: "available", available: true, can_install: false});
        renderUpdateState();
      } else if (reason === "busy" || reason === "no_update") {
        renderUpdateState();
      } else {
        state.update = Object.assign({}, state.update || {}, {phase: "failed", error_kind: "install", error: reason || "install_failed"});
        renderUpdateState();
      }
    }
    scheduleUpdatePoll();
  } catch (error) {
    if (!error.auth) {
      state.update = Object.assign({}, state.update || {}, {phase: "failed", error_kind: "install", error: "install_failed"});
      renderUpdateState();
    }
  } finally {
    state.updateBusy = false;
    renderUpdateState();
    scheduleUpdatePoll();
  }
}

function dismissUpdateBanner() {
  state.updateDismissed = true;
  renderUpdateState();
}

async function loadUpdateState() {
  if (!state.token || state.authStopped) return;
  try {
    const data = await api("/api/update/state", {});
    if (data && typeof data === "object") {
      state.update = data;
      renderUpdateState();
    }
    const phase = updatePhase(state.update);
    if (phase === "downloading" || phase === "restarting") scheduleUpdatePoll();
    else if (phase === "restart_required") renderUpdateState();
    else checkForUpdates();
  } catch (error) {
    if (error && error.auth) return;
    checkForUpdates();
  }
}

function renderRemoteState() {
  const data = state.remote && typeof state.remote === "object" ? state.remote : null;
  const loaded = Boolean(data);
  const enabledNode = $("remoteEnabled");
  const portNode = $("remotePort");
  const publicNode = $("remotePublicUrl");
  const saveBtn = $("remoteSave");
  const refreshBtn = $("remoteRefresh");
  const rotateBtn = $("remoteRotate");
  if (enabledNode) {
    if (!state.remoteBusy) enabledNode.checked = Boolean(data && data.enabled);
    enabledNode.disabled = !loaded || Boolean(state.remoteBusy);
  }
  if (portNode) {
    if (data && document.activeElement !== portNode) {
      portNode.value = String(Number(data.port) || 8787);
    }
    portNode.disabled = !loaded || Boolean(state.remoteBusy);
  }
  if (publicNode) {
    if (data && document.activeElement !== publicNode) {
      publicNode.value = typeof data.public_url === "string" ? data.public_url : "";
    }
    publicNode.disabled = !loaded || Boolean(state.remoteBusy);
  }
  if (saveBtn) saveBtn.disabled = !loaded || Boolean(state.remoteBusy);
  if (refreshBtn) refreshBtn.disabled = Boolean(state.remoteBusy);
  if (rotateBtn) rotateBtn.disabled = !loaded || Boolean(state.remoteBusy);
  let status = state.remoteNotice || "";
  if (!status && data) {
    const port = Number(data.port) || 0;
    if (data.running) status = t("remoteRunning", {port});
    else if (data.enabled && data.error === "bind_failed") status = t("remoteBindFailed", {port});
    else status = t("remoteStopped");
    if (data.save_error === "save_failed") {
      status = (status ? status + " " : "") + t("remoteSaveFailed");
    }
  }
  setText($("remoteStatus"), status);
  const token = data && typeof data.token === "string" ? data.token : "";
  const links = [];
  if (data && typeof data.public_url === "string" && data.public_url && token) {
    links.push(data.public_url + "/#t=" + token);
  }
  if (window.location.protocol === "https:" && token) {
    const here = window.location.origin + "/#t=" + token;
    if (!links.includes(here)) links.push(here);
  }
  if (data && Array.isArray(data.links)) {
    for (const link of data.links) {
      if (typeof link === "string" && link && !links.includes(link)) links.push(link);
    }
  }
  const linksNode = $("remoteLinks");
  if (linksNode) {
    const frag = document.createDocumentFragment();
    for (const link of links) frag.append(el("code", "remote-link", link));
    linksNode.replaceChildren(frag);
  }
  const emptyNode = $("remoteEmpty");
  if (emptyNode) emptyNode.hidden = !(data && data.running && links.length === 0);
  const tokenRow = $("remoteTokenRow");
  const showToken = Boolean(token) && Boolean(data && (data.enabled || data.running));
  if (tokenRow) tokenRow.hidden = !showToken;
  setText($("remoteToken"), showToken ? token : "");
}

function applyRemoteState(data) {
  if (data && typeof data === "object") {
    state.remote = data;
    state.remoteNotice = "";
  }
  renderRemoteState();
}

async function loadRemoteState() {
  if (!state.token || state.authStopped || state.remoteBusy) return;
  try {
    const data = await api("/api/remote/state", {});
    state.remoteLoaded = true;
    applyRemoteState(data);
  } catch (error) {
    if (!error.auth) {
      state.remoteNotice = error.message || t("requestFailed");
      renderRemoteState();
    }
  }
}

async function saveRemoteConfig() {
  if (!state.token || state.authStopped || state.remoteBusy) return;
  if (!state.remote) return;
  const enabled = Boolean($("remoteEnabled").checked);
  const raw = String($("remotePort").value || "").trim();
  const port = Number(raw);
  if (!raw || !Number.isInteger(port) || port < 1024 || port > 65535) {
    state.remoteNotice = t("remoteInvalidPort");
    renderRemoteState();
    return;
  }
  const publicUrl = String($("remotePublicUrl").value || "").trim();
  if (publicUrl) {
    let valid = false;
    try {
      const parsed = new URL(publicUrl);
      valid = parsed.protocol === "https:" && !parsed.username && !parsed.password
        && (parsed.pathname === "/" || parsed.pathname === "")
        && !parsed.search && !parsed.hash;
    } catch (_error) {
      valid = false;
    }
    if (!valid) {
      state.remoteNotice = t("remoteInvalidPublicUrl");
      renderRemoteState();
      return;
    }
  }
  state.remoteNotice = "";
  state.remoteBusy = true;
  renderRemoteState();
  try {
    const data = await api("/api/remote/config", {enabled, port, public_url: publicUrl});
    applyRemoteState(data);
  } catch (error) {
    if (!error.auth) state.remoteNotice = error.message || t("requestFailed");
  } finally {
    state.remoteBusy = false;
    renderRemoteState();
  }
}

async function rotateRemoteToken() {
  if (!state.token || state.authStopped || state.remoteBusy) return;
  if (!state.remote) return;
  if (!window.confirm(t("remoteRotateConfirm"))) return;
  state.remoteNotice = "";
  state.remoteBusy = true;
  renderRemoteState();
  try {
    const data = await api("/api/remote/config", {rotate_token: true});
    applyRemoteState(data);
  } catch (error) {
    if (!error.auth) state.remoteNotice = error.message || t("requestFailed");
  } finally {
    state.remoteBusy = false;
    renderRemoteState();
  }
}

function saveProxyAction() { savePref("proxy_url", $("prefProxyUrl").value.trim()); }
function useSystemProxyAction() { savePref("proxy_mode", "system"); }
function clearProxyAction() { savePref("proxy_url", ""); }

async function loadCfHosts() {
  state.cfLoaded = true;
  try {
    applyCfHosts(await api("/api/cf", {}));
  } catch (error) {
    if (!error.auth) setSettingsStatus({raw: error.message});
  }
}

async function cfLoadAction() {
  const host = $("cfHost").value.trim();
  if (!host) { setSettingsStatus({key: "cfHostRequired"}); return; }
  try {
    const data = await api("/api/cf/get", {host});
    applyCfHosts(data);
    $("cfCookie").value = typeof data.cookie === "string" ? data.cookie : "";
    $("cfUserAgent").value = typeof data.ua === "string" ? data.ua : "";
  } catch (error) {
    if (!error.auth) setSettingsStatus({raw: error.message});
  }
}

async function cfSaveAction() {
  const host = $("cfHost").value.trim();
  if (!host) { setSettingsStatus({key: "cfHostRequired"}); return; }
  try {
    const data = await api("/api/cf/save", {host, cookie: $("cfCookie").value.trim(), ua: $("cfUserAgent").value.trim()});
    applyCfHosts(data);
    setSettingsStatus({key: "saved"});
  } catch (error) {
    if (!error.auth) setSettingsStatus({raw: error.message});
  }
}

async function cfClearAction() {
  const host = $("cfHost").value.trim();
  if (!host) { setSettingsStatus({key: "cfHostRequired"}); return; }
  try {
    const data = await api("/api/cf/clear", {host});
    applyCfHosts(data);
    setSettingsStatus({key: "saved"});
  } catch (error) {
    if (!error.auth) setSettingsStatus({raw: error.message});
  }
}

async function chooseFolderAction() {
  try {
    const picked = await window.pywebview.api.choose_folder();
    if (typeof picked === "string" && picked.trim()) {
      $("prefDest").value = picked;
      $("dlDest").value = picked;
      await savePref("dest", picked);
    }
  } catch (error) {
    setSettingsStatus({raw: error && error.message ? error.message : t("chooseFolderFailed")});
  }
}

async function openFolderAction() {
  try {
    await window.pywebview.api.open_folder();
  } catch (error) {
    setSettingsStatus({raw: error && error.message ? error.message : t("openFolderFailed")});
  }
}

function setupDesktopBridge() {
  const bridge = window.pywebview && window.pywebview.api;
  if (!bridge) return;
  const fallbackButton = $("importUrls");
  if (fallbackButton && importUrlsFallback) {
    fallbackButton.removeEventListener("click", importUrlsFallback);
    importUrlsFallback = null;
    delete fallbackButton.dataset.fallback;
  }
  const bind = (button, method, handler) => {
    if (!button || typeof bridge[method] !== "function") return;
    button.hidden = false;
    if (button.dataset.bound) return;
    button.dataset.bound = "1";
    button.addEventListener("click", handler);
  };
  bind($("chooseFolder"), "choose_folder", chooseFolderAction);
  bind($("openFolder"), "open_folder", openFolderAction);
  bind($("dlBrowseDest"), "choose_folder", chooseFolderAction);
  bind($("dlOpenDest"), "open_folder", openFolderAction);
  bind($("subtitleLocal"), "pick_video_files", handleSubtitleLocal);
  bind($("importUrls"), "pick_file", handleImportUrls);
  bind($("watcherChooseFolder"), "choose_folder", chooseWatcherFolderAction);
  for (const ref of state.rows.values()) {
    if (ref.item) patchDownloadRow(ref, ref.item);
  }
  for (const btn of $("libGrid").querySelectorAll(".lib-folder")) btn.hidden = !hasBridge("open_folder");
  if (state.libraryLoaded) renderLibrary();
}

function showWatchView() {
  for (const name of ["viewBrowse", "viewDownloads", "viewLibrary", "viewHistory", "viewWatcher", "viewSettings"]) {
    const view = $(name);
    if (view) view.hidden = true;
  }
  const watchView = $("viewWatch");
  if (watchView) watchView.hidden = false;
  for (const btn of document.querySelectorAll(".tab-btn")) {
    btn.classList.remove("active");
    btn.setAttribute("aria-selected", "false");
    btn.tabIndex = -1;
  }
  if (state.tab === "downloads") clearPollTimer();
  if (state.tab === "watcher") clearWatcherPoll();
}

function destroyWatchPlayer() {
  const art = state.watchArt;
  state.watchArt = null;
  if (art) {
    try { if (typeof art.destroy === "function") art.destroy(); } catch (_error) {}
  }
  const container = $("watchPlayer");
  if (container) container.replaceChildren();
}

function stopWatchPlayback() {
  state.watchPlaySeq++;
  destroyWatchPlayer();
  if (state.watchCoverUrl) {
    URL.revokeObjectURL(state.watchCoverUrl);
    state.watchCoverUrl = null;
  }
}

async function loadHls() {
  if (window.Hls) return window.Hls;
  if (state.watchHlsPromise) return state.watchHlsPromise;
  state.watchHlsPromise = new Promise((resolve, reject) => {
    const script = document.createElement("script");
    script.src = "/hls.js";
    script.async = true;
    script.addEventListener("load", () => {
      if (window.Hls) { resolve(window.Hls); return; }
      state.watchHlsPromise = null;
      reject(new Error(t("hlsLoadFailed")));
    }, {once: true});
    script.addEventListener("error", () => {
      state.watchHlsPromise = null;
      reject(new Error(t("hlsLoadFailed")));
    }, {once: true});
    document.head.append(script);
  });
  return state.watchHlsPromise;
}

async function loadArtPlayer() {
  if (window.Artplayer) return window.Artplayer;
  if (state.watchArtPromise) return state.watchArtPromise;
  state.watchArtPromise = new Promise((resolve, reject) => {
    const script = document.createElement("script");
    script.src = "/artplayer.js";
    script.async = true;
    script.addEventListener("load", () => {
      if (window.Artplayer) { resolve(window.Artplayer); return; }
      state.watchArtPromise = null;
      reject(new Error(t("hlsLoadFailed")));
    }, {once: true});
    script.addEventListener("error", () => {
      state.watchArtPromise = null;
      reject(new Error(t("hlsLoadFailed")));
    }, {once: true});
    document.head.append(script);
  });
  return state.watchArtPromise;
}

function watchSiteKey() {
  const name = state.watch && typeof state.watch.site === "string" ? state.watch.site : "";
  if (state.sites.some(site => site && site.key === name)) return name;
  if (state.watchSite && state.sites.some(site => site && site.key === state.watchSite)) return state.watchSite;
  return state.site;
}

function artThemeColor() {
  try {
    const value = getComputedStyle(document.documentElement).getPropertyValue("--accent").trim();
    if (value) return value;
  } catch (_error) {}
  return "#2bb6a8";
}

function preferredMp4Index(sources) {
  for (let i = 0; i < sources.length; i++) {
    const height = Number(sources[i] && sources[i].height);
    if (Number.isFinite(height) && height === 720) return i;
  }
  return 0;
}

function syncWatchDescToggle() {
  const panel = $("watchDescPanel");
  const toggle = $("watchDescToggle");
  if (!panel || !toggle) return;
  const expanded = panel.classList.contains("expanded");
  toggle.setAttribute("aria-expanded", expanded ? "true" : "false");
  toggle.textContent = t(expanded ? "watchShowLess" : "watchShowMore");
}

function fillWatchTerms(container, values, className) {
  const frag = document.createDocumentFragment();
  const seen = new Set();
  for (const raw of values) {
    if (typeof raw !== "string") continue;
    const term = raw.trim();
    if (!term || seen.has(term)) continue;
    seen.add(term);
    const btn = el("button", "chip " + className, term);
    btn.type = "button";
    btn.addEventListener("click", () => { searchWatchTerm(term); });
    frag.append(btn);
  }
  const hasTerms = frag.childNodes.length > 0;
  container.replaceChildren(frag);
  return hasTerms;
}

function watchSubtitleLabel(lang) {
  if (lang === "zh-TW") return t("subtitleZh");
  if (lang === "en") return t("subtitleEn");
  if (lang === "ja") return t("subtitleJa");
  return String(lang || "");
}

function defaultWatchSubtitleLang(subs) {
  const langs = (subs || []).map(s => s && s.lang).filter(l => typeof l === "string");
  if (!langs.length) return "";
  const pref = state.prefs && typeof state.prefs.subtitle === "string" ? state.prefs.subtitle : "";
  const prefLang = pref === "zh" ? "zh-TW" : (pref === "en" ? "en" : (pref === "ja" ? "ja" : ""));
  const ui = String(state.lang || "").toLowerCase();
  const uiOrder = ui.startsWith("zh")
    ? ["zh-TW", "en", "ja"]
    : (ui.startsWith("ja") ? ["ja", "en", "zh-TW"] : ["en", "zh-TW", "ja"]);
  const order = prefLang ? [prefLang].concat(uiOrder) : uiOrder;
  for (const lang of order) if (langs.includes(lang)) return lang;
  return ["zh-TW", "en", "ja"].find(l => langs.includes(l)) || langs[0];
}

function renderWatchSubtitles(data) {
  const select = $("watchSubtitle");
  const row = $("watchSubtitleRow");
  if (!select || !row) return;
  const raw = Array.isArray(data && data.subtitles) ? data.subtitles : [];
  const order = ["zh-TW", "en", "ja"];
  const subs = raw
    .filter(s => s && typeof s.lang === "string" && typeof s.url === "string" && s.url)
    .sort((a, b) => order.indexOf(a.lang) - order.indexOf(b.lang));
  state.watchSubtitles = subs;
  const frag = document.createDocumentFragment();
  const off = el("option", "", t("subtitleNone"));
  off.value = "";
  frag.append(off);
  for (const sub of subs) {
    const option = el("option", "", watchSubtitleLabel(sub.lang));
    option.value = sub.lang;
    frag.append(option);
  }
  select.replaceChildren(frag);
  const langs = subs.map(s => s.lang);
  if (state.watchSubtitleLang === null || state.watchSubtitleLang === undefined
      || (state.watchSubtitleLang !== "" && !langs.includes(state.watchSubtitleLang))) {
    state.watchSubtitleLang = defaultWatchSubtitleLang(subs);
  }
  select.value = state.watchSubtitleLang || "";
  row.hidden = !subs.length;
}

function watchSubtitleTrack(lang) {
  const subs = state.watch && Array.isArray(state.watch.subtitles) ? state.watch.subtitles : [];
  return subs.find(s => s && s.lang === lang && typeof s.url === "string" && s.url) || null;
}

function watchSubtitleOption() {
  const track = watchSubtitleTrack(state.watchSubtitleLang);
  if (!track) return {url: ""};
  return {
    url: track.url,
    name: watchSubtitleLabel(track.lang),
    type: track.type || "srt",
    encoding: "utf-8"
  };
}

function disableArtSubtitle(art) {
  try {
    const video = art && art.video;
    if (video && video.textTracks) {
      for (const track of video.textTracks) {
        try { track.mode = "disabled"; } catch (_error) {}
      }
    }
  } catch (_error) {}
  try {
    const node = art && art.template && art.template.$subtitle;
    if (node) node.replaceChildren();
  } catch (_error) {}
}

function applyWatchSubtitle(lang) {
  const art = state.watchArt;
  if (!art || !art.subtitle) return;
  const track = watchSubtitleTrack(lang);
  if (!track) { disableArtSubtitle(art); return; }
  try {
    const pending = art.subtitle.switch(track.url, {
      name: watchSubtitleLabel(track.lang),
      type: track.type || "srt",
      encoding: "utf-8"
    });
    if (pending && typeof pending.catch === "function") pending.catch(() => {});
  } catch (_error) {}
}

function renderWatch(data) {
  const item = data && typeof data === "object" ? data : {};
  setText($("watchTitle"), String(item.title || item.url || ""));
  const metaParts = [];
  if (item.site) metaParts.push(String(item.site));
  if (item.local && item.resolution) metaParts.push(String(item.resolution));
  if (item.local && Number(item.size) > 0) metaParts.push(formatLibSize(Number(item.size)));
  if (item.date) metaParts.push(t("watchDate", {date: item.date}));
  if (item.duration) metaParts.push(t("watchDuration", {duration: item.duration}));
  if (item.views) metaParts.push(t("watchViews", {n: item.views}));
  setText($("watchMeta"), metaParts.join(" ? "));
  const uploader = typeof item.uploader === "string" ? item.uploader : "";
  setText($("watchUploader"), uploader ? t("watchUploader", {name: uploader}) : "");
  $("watchUploader").hidden = !uploader;
  const likes = typeof item.likes === "string" ? item.likes : "";
  setText($("watchLikeBadge"), likes ? t("watchLikes", {n: likes}) : "");
  $("watchLikeBadge").hidden = !likes;

  const hasGenres = fillWatchTerms($("watchGenres"), Array.isArray(item.genres) ? item.genres : [], "watch-genre");
  $("watchGenreRow").hidden = !hasGenres;
  const hasTags = fillWatchTerms($("watchTags"), Array.isArray(item.tags) ? item.tags : [], "watch-tag");
  $("watchTagRow").hidden = !hasTags;

  const description = typeof item.description === "string" ? item.description : "";
  setText($("watchDesc"), description);
  $("watchDescPanel").hidden = !description;
  $("watchDescPanel").classList.remove("expanded");
  $("watchDescToggle").hidden = false;
  syncWatchDescToggle();
  if (description) {
    const descNode = $("watchDesc");
    $("watchDescToggle").hidden = descNode.scrollHeight <= descNode.clientHeight + 2;
  } else {
    $("watchDescToggle").hidden = true;
  }

  const sources = Array.isArray(item.sources) ? item.sources : [];
  const sourceFrag = document.createDocumentFragment();
  for (let i = 0; i < sources.length; i++) {
    const source = sources[i] || {};
    const option = el("option", "", source.label || t("watchSourceLabel"));
    option.value = String(i);
    sourceFrag.append(option);
  }
  const sourceSelect = $("watchSource");
  sourceSelect.replaceChildren(sourceFrag);
  sourceSelect.value = "0";
  $("watchSourceRow").hidden = true;
  renderWatchRelated(item);
  renderWatchUploader(item);
  renderWatchSubtitles(item);
}

function renderWatchRelated(data) {
  const frag = document.createDocumentFragment();
  const list = Array.isArray(data && data.related) ? data.related : [];
  for (const item of list) {
    if (!item || typeof item.url !== "string" || !item.url) continue;
    const card = el("article", "video-card watch-related-card");
    const thumb = buildThumbBox("video-thumb");
    if (item.duration) thumb.box.append(el("span", "duration", String(item.duration)));
    const title = el("h3", "video-title", String(item.title || item.url));
    const open = () => {
      openWatch(item.url, {
        video: {url: item.url, title: item.title || "", thumbnail: item.thumbnail || "", duration: item.duration || ""},
        site: data.site || ""
      });
    };
    thumb.box.addEventListener("click", open);
    title.addEventListener("click", open);
    card.append(thumb.box, title);
    if (typeof item.thumbnail === "string" && item.thumbnail) {
      state.thumbInfo.set(thumb.img, {url: item.thumbnail, site: data.site || "", gen: state.generation});
      if (state.thumbObserver) state.thumbObserver.observe(thumb.img);
      else enqueueThumb(item.thumbnail, data.site || "", thumb.img, state.generation, 1);
    } else {
      markThumbFailed(thumb.img);
    }
    frag.append(card);
  }
  const hasRelated = frag.childNodes.length > 0;
  $("watchRelatedSection").hidden = !hasRelated;
  $("watchRelated").replaceChildren(frag);
}

function watchUploaderDefaultExpanded() {
  try {
    return !(window.matchMedia && window.matchMedia("(max-width: 700px)").matches);
  } catch (_error) {
    return true;
  }
}

function setWatchUploaderExpanded(expanded) {
  const section = $("watchUploaderSection");
  const toggle = $("watchUploaderToggle");
  const body = $("watchUploaderBody");
  if (!section || !toggle || !body) return;
  state.watchUploaderExpanded = !!expanded;
  toggle.setAttribute("aria-expanded", expanded ? "true" : "false");
  body.hidden = !expanded;
  section.classList.toggle("expanded", !!expanded);
}

function renderWatchUploader(item) {
  const section = $("watchUploaderSection");
  const list = $("watchUploaderList");
  if (!section || !list) return;
  const data = item && item.uploader_videos && typeof item.uploader_videos === "object" ? item.uploader_videos : {};
  const rawItems = Array.isArray(data.items) ? data.items : [];
  const entries = [];
  const seen = new Set();
  for (const entry of rawItems) {
    if (!entry || typeof entry.url !== "string" || !entry.url || seen.has(entry.url)) continue;
    seen.add(entry.url);
    entries.push(entry);
  }
  const name = typeof data.name === "string" ? data.name.trim() : "";
  if (!entries.length || !name) {
    section.hidden = true;
    list.replaceChildren();
    setText($("watchUploaderName"), "");
    setText($("watchUploaderCount"), "");
    return;
  }
  const frag = document.createDocumentFragment();
  for (const entry of entries) {
    const current = entry.url === item.url;
    const card = el("article", "watch-uploader-card" + (current ? " current" : ""));
    const thumb = buildThumbBox("watch-uploader-thumb");
    if (entry.duration) thumb.box.append(el("span", "duration", String(entry.duration)));
    if (current) thumb.box.append(el("span", "watch-uploader-playing", t("watchUploaderPlaying")));
    const title = el("h3", "watch-uploader-title", String(entry.title || entry.url));
    const open = () => {
      openWatch(entry.url, {
        video: {url: entry.url, title: entry.title || "", thumbnail: entry.thumbnail || "", duration: entry.duration || ""},
        site: item.site || ""
      });
    };
    thumb.box.addEventListener("click", open);
    title.addEventListener("click", open);
    card.append(thumb.box, title);
    if (typeof entry.thumbnail === "string" && entry.thumbnail) {
      state.thumbInfo.set(thumb.img, {url: entry.thumbnail, site: item.site || "", gen: state.generation});
      if (state.thumbObserver) state.thumbObserver.observe(thumb.img);
      else enqueueThumb(entry.thumbnail, item.site || "", thumb.img, state.generation, 1);
    } else {
      markThumbFailed(thumb.img);
    }
    frag.append(card);
  }
  list.replaceChildren(frag);
  setText($("watchUploaderName"), name);
  const totalRaw = Number(data.total);
  const total = Number.isFinite(totalRaw) && totalRaw > entries.length ? Math.floor(totalRaw) : entries.length;
  setText($("watchUploaderCount"), total > entries.length
    ? t("watchUploaderCountPartial", {shown: entries.length, total})
    : t("watchUploaderCount", {n: entries.length}));
  section.hidden = false;
  if (state.watchUploaderExpanded === null || state.watchUploaderExpanded === undefined) {
    state.watchUploaderExpanded = watchUploaderDefaultExpanded();
  }
  setWatchUploaderExpanded(state.watchUploaderExpanded);
}

function watchSeekTime(seconds) {
  const total = Math.max(0, Math.floor(Number(seconds) || 0));
  const hours = Math.floor(total / 3600);
  const minutes = Math.floor((total % 3600) / 60);
  const secs = total % 60;
  const mm = String(minutes).padStart(2, "0");
  const ss = String(secs).padStart(2, "0");
  return hours > 0 ? hours + ":" + mm + ":" + ss : mm + ":" + ss;
}

function setupWatchSeekPreview(art, source) {
  const video = art && art.video;
  const player = art && art.template && art.template.$player;
  if (!video || !player || !source || typeof source.url !== "string" || !source.url) return;
  const preview = el("div", "watch-seek-preview");
  preview.hidden = true;
  preview.setAttribute("aria-hidden", "true");
  const frame = el("div", "watch-seek-preview-frame");
  const previewVideo = document.createElement("video");
  previewVideo.muted = true;
  previewVideo.playsInline = true;
  previewVideo.preload = "metadata";
  previewVideo.tabIndex = -1;
  previewVideo.setAttribute("playsinline", "");
  previewVideo.setAttribute("aria-hidden", "true");
  const timeText = el("span", "watch-seek-preview-time", "");
  frame.append(previewVideo);
  preview.append(frame, timeText);
  player.append(preview);
  let sourceLoaded = false;
  let previewHls = null;
  let pendingTime = null;
  let previewSeeking = false;
  let previewSeekTimer = null;
  let destroyed = false;

  const clearSeekTimer = () => {
    if (previewSeekTimer !== null) {
      clearTimeout(previewSeekTimer);
      previewSeekTimer = null;
    }
  };

  const applyPreviewSeek = () => {
    if (destroyed || previewSeeking || pendingTime === null) return;
    if (previewVideo.readyState < 1) return;
    const target = pendingTime;
    pendingTime = null;
    if (Math.abs(previewVideo.currentTime - target) < 0.05) return;
    previewSeeking = true;
    clearSeekTimer();
    previewSeekTimer = setTimeout(() => {
      previewSeekTimer = null;
      if (destroyed) return;
      previewSeeking = false;
      applyPreviewSeek();
    }, 1500);
    try {
      previewVideo.currentTime = target;
    } catch (_error) {
      clearSeekTimer();
      previewSeeking = false;
    }
  };

  const loadPreviewSource = () => {
    if (sourceLoaded) return;
    sourceLoaded = true;
    if (source.kind === "hls" && window.Hls && typeof window.Hls.isSupported === "function" && window.Hls.isSupported()) {
      try {
        previewHls = new window.Hls({enableWorker: false});
        previewHls.on(window.Hls.Events.ERROR, (_event, info) => {
          if (!info || !info.fatal) return;
          if (previewHls) {
            try { previewHls.destroy(); } catch (_error) {}
            previewHls = null;
          }
          sourceLoaded = false;
          clearSeekTimer();
          previewSeeking = false;
          try {
            previewVideo.removeAttribute("src");
            previewVideo.load();
          } catch (_error) {}
        });
        previewHls.on(window.Hls.Events.MANIFEST_PARSED, () => { applyPreviewSeek(); });
        previewHls.loadSource(source.url);
        previewHls.attachMedia(previewVideo);
        return;
      } catch (_error) {
        previewHls = null;
      }
    }
    previewVideo.src = source.url;
  };

  const showPreview = (percentage, duration) => {
    const total = Number.isFinite(duration) && duration > 0 ? duration : 0;
    if (!total) return;
    const pct = Math.max(0, Math.min(1, Number(percentage) || 0));
    const target = Math.max(0, Math.min(total, pct * total));
    preview.hidden = false;
    timeText.textContent = watchSeekTime(target) + " / " + watchSeekTime(total);
    pendingTime = target;
    loadPreviewSource();
    applyPreviewSeek();
  };

  const hidePreview = () => {
    if (!preview.hidden) preview.hidden = true;
    pendingTime = null;
  };

  const onSetBar = (type, percentage, event) => {
    if (type === "hover" && event && event.type === "mouseleave") {
      hidePreview();
      return;
    }
    if (!event) return;
    const duration = Number(video.duration);
    if (!Number.isFinite(duration) || duration <= 0) return;
    if (type === "hover") {
      if (event.type === "mousemove") showPreview(percentage, duration);
      return;
    }
    if (type !== "played") return;
    if (event.type !== "mousemove" && event.type !== "touchmove" && event.type !== "pointermove") return;
    showPreview(percentage, duration);
  };

  const onSeeked = () => {
    clearSeekTimer();
    previewSeeking = false;
    applyPreviewSeek();
  };
  const onSeekFailed = () => {
    clearSeekTimer();
    previewSeeking = false;
    applyPreviewSeek();
  };
  const onMeta = () => { applyPreviewSeek(); };
  const onEndInteraction = () => { hidePreview(); };
  const onVisibility = () => { if (document.hidden) hidePreview(); };

  previewVideo.addEventListener("seeked", onSeeked);
  previewVideo.addEventListener("error", onSeekFailed);
  previewVideo.addEventListener("abort", onSeekFailed);
  previewVideo.addEventListener("loadedmetadata", onMeta);
  previewVideo.addEventListener("canplay", onMeta);
  window.addEventListener("mouseup", onEndInteraction, true);
  window.addEventListener("pointerup", onEndInteraction, true);
  window.addEventListener("pointercancel", onEndInteraction, true);
  window.addEventListener("touchend", onEndInteraction, true);
  window.addEventListener("touchcancel", onEndInteraction, true);
  window.addEventListener("blur", onEndInteraction);
  document.addEventListener("visibilitychange", onVisibility);
  if (typeof art.on === "function") art.on("setBar", onSetBar);

  const cleanup = () => {
    destroyed = true;
    hidePreview();
    if (typeof art.off === "function") {
      try { art.off("setBar", onSetBar); } catch (_error) {}
    }
    clearSeekTimer();
    previewVideo.removeEventListener("seeked", onSeeked);
    previewVideo.removeEventListener("error", onSeekFailed);
    previewVideo.removeEventListener("abort", onSeekFailed);
    previewVideo.removeEventListener("loadedmetadata", onMeta);
    previewVideo.removeEventListener("canplay", onMeta);
    window.removeEventListener("mouseup", onEndInteraction, true);
    window.removeEventListener("pointerup", onEndInteraction, true);
    window.removeEventListener("pointercancel", onEndInteraction, true);
    window.removeEventListener("touchend", onEndInteraction, true);
    window.removeEventListener("touchcancel", onEndInteraction, true);
    window.removeEventListener("blur", onEndInteraction);
    document.removeEventListener("visibilitychange", onVisibility);
    if (previewHls) {
      try { previewHls.destroy(); } catch (_error) {}
      previewHls = null;
    }
    try { previewVideo.pause(); } catch (_error) {}
    previewVideo.removeAttribute("src");
    try { previewVideo.load(); } catch (_error) {}
    if (preview.parentNode) preview.parentNode.removeChild(preview);
  };
  if (typeof art.on === "function") art.on("destroy", cleanup);
}

const WATCH_LONG_PRESS_DELAY_MS = 350;
const WATCH_LONG_PRESS_MOVE_TOLERANCE = 12;
const WATCH_LONG_PRESS_SPEED = 3;

function setupWatchLongPressSpeed(art) {
  const video = art && art.video;
  const player = art && art.template && art.template.$player;
  if (!video || !player) return;
  const badge = el("div", "watch-speed-badge");
  badge.hidden = true;
  badge.setAttribute("role", "status");
  badge.setAttribute("aria-live", "polite");
  player.append(badge);
  let pressTimer = null;
  let pointerId = null;
  let startX = 0;
  let startY = 0;
  let boosted = false;
  let previousRate = 1;
  let suppressClick = false;
  let touchMoveBound = false;
  let keyHeld = false;
  let keyBoosted = false;

  const clearPressTimer = () => {
    if (pressTimer !== null) {
      clearTimeout(pressTimer);
      pressTimer = null;
    }
  };

  const onTouchMove = (event) => {
    if (pointerId === null) return;
    if (pressTimer === null && !boosted) return;
    event.stopPropagation();
    if (boosted) event.preventDefault();
  };

  const bindTouchMove = () => {
    if (touchMoveBound) return;
    touchMoveBound = true;
    player.addEventListener("touchmove", onTouchMove, {capture: true, passive: false});
  };

  const unbindTouchMove = () => {
    if (!touchMoveBound) return;
    touchMoveBound = false;
    player.removeEventListener("touchmove", onTouchMove, true);
  };

  const endBoost = () => {
    clearPressTimer();
    pointerId = null;
    unbindTouchMove();
    if (!boosted) return;
    boosted = false;
    badge.hidden = true;
    try { video.playbackRate = previousRate; } catch (_error) {}
  };

  const beginBoost = (fromPointer) => {
    pressTimer = null;
    if (boosted) return;
    if (video.paused || video.ended) { endBoost(); return; }
    const rate = Number(video.playbackRate);
    previousRate = Number.isFinite(rate) && rate > 0 ? rate : 1;
    boosted = true;
    if (fromPointer) suppressClick = true;
    badge.textContent = t("watchSpeedBoost");
    badge.hidden = false;
    try { video.playbackRate = WATCH_LONG_PRESS_SPEED; } catch (_error) {}
  };

  const onPointerDown = (event) => {
    if (event.target !== video) return;
    if (event.pointerType === "mouse" && event.button !== 0) return;
    if (pointerId !== null) return;
    suppressClick = false;
    if (video.paused || video.ended) return;
    pointerId = event.pointerId;
    startX = event.clientX;
    startY = event.clientY;
    clearPressTimer();
    bindTouchMove();
    pressTimer = setTimeout(() => beginBoost(true), WATCH_LONG_PRESS_DELAY_MS);
  };

  const onPointerMove = (event) => {
    if (pointerId === null || event.pointerId !== pointerId || boosted) return;
    const dx = event.clientX - startX;
    const dy = event.clientY - startY;
    if (dx * dx + dy * dy > WATCH_LONG_PRESS_MOVE_TOLERANCE * WATCH_LONG_PRESS_MOVE_TOLERANCE) {
      clearPressTimer();
      pointerId = null;
      unbindTouchMove();
    }
  };

  const onPointerEnd = (event) => {
    if (pointerId === null || event.pointerId !== pointerId) return;
    endBoost();
  };

  const onTouchEnd = (event) => {
    if (pointerId === null) return;
    if (event.touches && event.touches.length > 0) return;
    endBoost();
  };

  const onContextMenu = (event) => {
    if (!boosted && pressTimer === null) return;
    event.preventDefault();
    event.stopPropagation();
  };

  const onClickCapture = (event) => {
    if (!suppressClick) return;
    suppressClick = false;
    event.preventDefault();
    event.stopPropagation();
  };

  const onVideoStop = () => {
    keyHeld = false;
    keyBoosted = false;
    endBoost();
  };

  const isArrowRight = (event) => !!event && (event.code === "ArrowRight" || event.key === "ArrowRight");
  const isTypingTarget = (target) => {
    if (!target || !target.tagName) return false;
    const tag = String(target.tagName).toUpperCase();
    if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT") return true;
    if (target.isContentEditable === true) return true;
    if (typeof target.getAttribute !== "function") return false;
    try {
      const editable = target.getAttribute("contenteditable");
      return editable === "" || editable === "true";
    } catch (_error) {
      return false;
    }
  };

  const onKeyDown = (event) => {
    if (!isArrowRight(event)) return;
    if (event.ctrlKey || event.altKey || event.metaKey || event.shiftKey) return;
    if (isTypingTarget(event.target)) return;
    if (video.paused || video.ended) return;
    event.preventDefault();
    if (typeof event.stopImmediatePropagation === "function") event.stopImmediatePropagation();
    else if (typeof event.stopPropagation === "function") event.stopPropagation();
    if (event.repeat || keyHeld) return;
    keyHeld = true;
    if (boosted) {
      keyBoosted = false;
      return;
    }
    beginBoost(false);
    keyBoosted = boosted;
  };

  const onKeyUp = (event) => {
    if (!isArrowRight(event)) return;
    if (!keyHeld && !keyBoosted) return;
    keyHeld = false;
    if (!keyBoosted) return;
    keyBoosted = false;
    endBoost();
  };

  player.addEventListener("pointerdown", onPointerDown);
  player.addEventListener("pointermove", onPointerMove);
  player.addEventListener("pointerleave", onPointerEnd);
  player.addEventListener("contextmenu", onContextMenu, true);
  player.addEventListener("click", onClickCapture, true);
  window.addEventListener("pointerup", onPointerEnd, true);
  window.addEventListener("pointercancel", onPointerEnd, true);
  window.addEventListener("touchend", onTouchEnd, true);
  window.addEventListener("touchcancel", onTouchEnd, true);
  window.addEventListener("blur", onVideoStop);
  video.addEventListener("pause", onVideoStop);
  video.addEventListener("ended", onVideoStop);
  document.addEventListener("visibilitychange", onVideoStop);
  document.addEventListener("keydown", onKeyDown, true);
  document.addEventListener("keyup", onKeyUp, true);

  const cleanup = () => {
    keyHeld = false;
    keyBoosted = false;
    endBoost();
    player.removeEventListener("pointerdown", onPointerDown);
    player.removeEventListener("pointermove", onPointerMove);
    player.removeEventListener("pointerleave", onPointerEnd);
    player.removeEventListener("touchmove", onTouchMove, true);
    player.removeEventListener("contextmenu", onContextMenu, true);
    player.removeEventListener("click", onClickCapture, true);
    window.removeEventListener("pointerup", onPointerEnd, true);
    window.removeEventListener("pointercancel", onPointerEnd, true);
    window.removeEventListener("touchend", onTouchEnd, true);
    window.removeEventListener("touchcancel", onTouchEnd, true);
    window.removeEventListener("blur", onVideoStop);
    video.removeEventListener("pause", onVideoStop);
    video.removeEventListener("ended", onVideoStop);
    document.removeEventListener("visibilitychange", onVideoStop);
    document.removeEventListener("keydown", onKeyDown, true);
    document.removeEventListener("keyup", onKeyUp, true);
    if (badge.parentNode) badge.parentNode.removeChild(badge);
  };
  if (typeof art.on === "function") art.on("destroy", cleanup);
}

async function playWatchSource(index) {
  const watch = state.watch;
  const sources = watch && Array.isArray(watch.sources) ? watch.sources : [];
  const allMp4 = sources.length > 1 && sources.every(source => source && source.kind !== "hls");
  let i = Number(index);
  if (!Number.isFinite(i) || i < 0 || i >= sources.length) i = 0;
  if (allMp4) i = preferredMp4Index(sources);
  const source = sources[i];
  if (!source || typeof source.url !== "string" || !source.url) {
    renderStatus($("watchStatus"), {key: "watchNoSource"});
    return;
  }
  const openSeq = state.watchSeq;
  const seq = ++state.watchPlaySeq;
  const stale = () => seq !== state.watchPlaySeq || openSeq !== state.watchSeq;
  const sourceSelect = $("watchSource");
  $("watchSourceRow").hidden = allMp4 || sources.length <= 1;
  if (sourceSelect && sourceSelect.value !== String(i)) sourceSelect.value = String(i);
  destroyWatchPlayer();
  renderStatus($("watchStatus"), null);
  let Artplayer;
  try {
    Artplayer = await loadArtPlayer();
    if (stale()) return;
    if (source.kind === "hls") {
      await loadHls();
      if (stale()) return;
    }
  } catch (error) {
    if (stale() || (error && error.auth)) return;
    renderStatus($("watchStatus"), {raw: error && error.message ? error.message : t("hlsLoadFailed")});
    return;
  }
  if (stale()) return;
  const qualities = allMp4 ? sources.map((item, idx) => ({
    html: String((item && item.label) || "MP4"),
    url: item.url,
    default: idx === i
  })) : [];
  const subtitleOption = watchSubtitleOption();
  const options = {
    container: $("watchPlayer"),
    url: source.url,
    type: source.kind === "hls" ? "m3u8" : "mp4",
    poster: state.watchCoverUrl || "",
    theme: artThemeColor(),
    lang: state.lang === "zh" ? "zh-cn" : "en",
    volume: 0.8,
    autoplay: false,
    muted: false,
    pip: true,
    setting: true,
    playbackRate: true,
    aspectRatio: true,
    playsInline: true,
    fullscreen: true,
    fullscreenWeb: true,
    autoOrientation: true,
    miniProgressBar: true,
    hotkey: true,
    autoSize: false,
    autoMini: false,
    screenshot: false,
    airplay: false,
    loop: false,
    quality: qualities,
    subtitle: subtitleOption,
    subtitleOffset: Boolean(subtitleOption.url),
    customType: {
      m3u8: function (video, url, art) {
        if (window.Hls && typeof window.Hls.isSupported === "function" && window.Hls.isSupported()) {
          if (art.hls) {
            try { art.hls.destroy(); } catch (_error) {}
          }
          const hls = new window.Hls({enableWorker: false});
          art.hls = hls;
          hls.on(window.Hls.Events.ERROR, (_event, info) => {
            if (stale()) return;
            if (info && info.fatal) renderStatus($("watchStatus"), {raw: "HLS: " + String(info.details || info.type || "error")});
          });
          hls.loadSource(url);
          hls.attachMedia(video);
          art.on("destroy", () => {
            try { hls.destroy(); } catch (_error) {}
          });
        } else if (video.canPlayType && video.canPlayType("application/vnd.apple.mpegurl")) {
          video.src = url;
        } else {
          renderStatus($("watchStatus"), {key: "watchNoSource"});
        }
      }
    }
  };
  try {
    const art = new Artplayer(options);
    state.watchArt = art;
    setupWatchLongPressSpeed(art);
    setupWatchSeekPreview(art, source);
    art.on("error", () => {
      if (stale()) return;
      renderStatus($("watchStatus"), {key: "watchPlaybackFailed"});
    });
    art.on("video:error", () => {
      if (stale()) return;
      renderStatus($("watchStatus"), {key: "watchPlaybackFailed"});
    });
  } catch (error) {
    if (stale()) return;
    renderStatus($("watchStatus"), {raw: error && error.message ? error.message : t("hlsLoadFailed")});
  }
}

async function openWatch(url, meta) {
  const localName = meta && typeof meta.libraryName === "string" ? meta.libraryName : "";
  const preloaded = meta && meta.preloaded && typeof meta.preloaded === "object" ? meta.preloaded : null;
  if (!localName && (typeof url !== "string" || !url)) return;
  const seq = ++state.watchSeq;
  state.watchBusy = true;
  state.watchLocal = Boolean(localName);
  showWatchView();
  stopWatchPlayback();
  renderStatus($("watchStatus"), {key: "loading"});
  state.watch = null;
  state.watchSite = "";
  state.watchSubtitles = [];
  state.watchSubtitleLang = null;
  setText($("watchTitle"), "");
  setText($("watchMeta"), "");
  setText($("watchUploader"), "");
  $("watchUploader").hidden = true;
  setText($("watchLikeBadge"), "");
  $("watchLikeBadge").hidden = true;
  $("watchGenres").replaceChildren();
  $("watchGenreRow").hidden = true;
  $("watchTags").replaceChildren();
  $("watchTagRow").hidden = true;
  setText($("watchDesc"), "");
  $("watchDescPanel").hidden = true;
  $("watchDescPanel").classList.remove("expanded");
  $("watchSource").replaceChildren();
  $("watchSourceRow").hidden = true;
  $("watchSubtitle").replaceChildren();
  $("watchSubtitleRow").hidden = true;
  $("watchRelated").replaceChildren();
  $("watchRelatedSection").hidden = true;
  $("watchUploaderList").replaceChildren();
  setText($("watchUploaderName"), "");
  setText($("watchUploaderCount"), "");
  setWatchUploaderExpanded(false);
  $("watchUploaderSection").hidden = true;
  state.watchUploaderExpanded = null;
  $("watchOpenSource").hidden = Boolean(localName);
  $("watchDownload").hidden = Boolean(localName);
  $("watchOpenSource").disabled = true;
  $("watchDownload").disabled = true;
  try {
    let data;
    if (preloaded) data = preloaded;
    else if (localName) data = await api("/api/library/watch_info", {name: localName});
    else data = await api("/api/watch/info", {url});
    if (seq !== state.watchSeq) return;
    state.watch = data;
    state.watchSite = typeof data.site === "string" ? data.site : "";
    renderWatch(data);
    if (data.local) {
      if (data.has_local_cover) {
        try {
          const response = await fetch("/api/library/cover", {
            method: "POST", cache: "no-store", credentials: "omit",
            headers: {"Authorization": "Bearer " + state.token, "Content-Type": "application/json"},
            body: JSON.stringify({name: data.name})
          });
          if (response.status === 401) {
            authFailure();
            return;
          } else if (response.ok && seq === state.watchSeq) {
            const blob = await response.blob();
            if (seq === state.watchSeq && blob && blob.size) {
              if (state.watchCoverUrl) URL.revokeObjectURL(state.watchCoverUrl);
              state.watchCoverUrl = URL.createObjectURL(blob);
            }
          }
        } catch (_error) {
          // The cover is optional; keep the player usable if it fails.
        }
      }
    } else if (typeof data.cover === "string" && data.cover) {
      try {
        const response = await fetch("/api/thumb", {
          method: "POST", cache: "no-store", credentials: "omit",
          headers: {"Authorization": "Bearer " + state.token, "Content-Type": "application/json"},
          body: JSON.stringify({url: data.cover, site: data.site || ""})
        });
        if (response.status === 401) {
          authFailure();
          return;
        } else if (response.ok && seq === state.watchSeq) {
          const blob = await response.blob();
          if (seq === state.watchSeq && blob && blob.size) {
            if (state.watchCoverUrl) URL.revokeObjectURL(state.watchCoverUrl);
            state.watchCoverUrl = URL.createObjectURL(blob);
          }
        }
      } catch (_error) {
        // The cover is optional; keep the player usable if it fails.
      }
    }
    if (seq !== state.watchSeq) return;
    if (!data.local) {
      $("watchOpenSource").disabled = false;
      $("watchDownload").disabled = false;
    }
    const sources = Array.isArray(data.sources) ? data.sources : [];
    if (!sources.length) {
      renderStatus($("watchStatus"), {key: "watchNoSource"});
    } else {
      renderStatus($("watchStatus"), null);
      await playWatchSource(0);
    }
    if (seq !== state.watchSeq) return;
    if (!data.local) {
      const video = (meta && meta.video) || {url: data.url || url, title: data.title || "", thumbnail: data.cover || "", duration: data.duration || ""};
      const site = (meta && typeof meta.site === "string" && meta.site) || data.site || "";
      recordHistory(video, site);
    }
  } catch (error) {
    if (seq !== state.watchSeq || error.auth) return;
    renderStatus($("watchStatus"), {raw: error.message});
  } finally {
    state.watchBusy = false;
  }
}

async function searchWatchTerm(term) {
  const query = String(term || "").trim();
  if (!query) return;
  const site = watchSiteKey();
  switchTab("browse");
  if (site && state.site !== site) {
    selectSite(site);
    state.mode = "search";
    state.exploreSeq++;
  }
  hideExplore();
  $("searchInput").value = query;
  clearSelectedVideos();
  let payload = null;
  const catalog = state.filters;
  if (catalog && Array.isArray(catalog.facets)) {
    const tagFacet = catalog.facets.find(item => item && item.key === "tags");
    if (tagFacet && Array.isArray(tagFacet.options) && tagFacet.options.some(option => option && option.value === query)) {
      payload = {site: state.site, tags: [query]};
    }
    if (!payload) {
      const genreFacet = catalog.facets.find(item => item && item.key === "genre");
      if (genreFacet && Array.isArray(genreFacet.options) && genreFacet.options.some(option => option && option.value === query)) {
        payload = {site: state.site, genre: query};
      }
    }
  }
  renderStatus($("browseFilterStatus"), null);
  if (payload) {
    await runBrowseRequest("/api/browse", payload, query);
  } else {
    await submitSearch();
  }
}

function clearWatcherPoll() {
  if (state.watcherPollTimer !== null) {
    clearTimeout(state.watcherPollTimer);
    state.watcherPollTimer = null;
  }
}

function scheduleWatcherPoll() {
  if (state.watcherPollTimer !== null) return;
  if (state.tab !== "watcher" || !state.token || state.authStopped) return;
  state.watcherPollTimer = setTimeout(() => {
    state.watcherPollTimer = null;
    loadWatcherState(false, false);
  }, 1000);
}

async function loadWatcherCatalog() {
  if (state.watcherCatalog && state.watcherCatalogLang === state.lang) {
    buildWatcherSiteTabs();
    if (!state.watcherSiteOverridesBuilt) buildWatcherSiteOverrides();
    renderWatcherCategories();
    return;
  }
  if (!state.token || state.authStopped) return;
  try {
    const data = await api("/api/watcher/catalog", {});
    state.watcherCatalog = Array.isArray(data.sites) ? data.sites : [];
    state.watcherCatalogLang = state.lang;
    const sites = state.watcherCatalog;
    if (!state.watcherSite || !sites.some(site => site && site.name === state.watcherSite)) {
      const first = sites.find(site => site && typeof site.name === "string" && site.name);
      state.watcherSite = first ? first.name : "";
    }
    state.watcherSiteOverridesBuilt = false;
    buildWatcherSiteTabs();
    buildWatcherSiteOverrides();
    renderWatcherCategories();
    if (state.watcherState) fillWatcherConfig(state.watcherState.config || {});
  } catch (error) {
    if (!error.auth) renderStatus($("watcherStatus"), {raw: error.message});
  }
}

function buildWatcherSiteTabs() {
  const container = $("watcherSiteTabs");
  if (!container) return;
  const frag = document.createDocumentFragment();
  const sites = Array.isArray(state.watcherCatalog) ? state.watcherCatalog : [];
  for (const site of sites) {
    if (!site || typeof site.name !== "string" || !site.name) continue;
    const btn = el("button", "watcher-site-tab chip", site.name);
    btn.type = "button";
    btn.dataset.site = site.name;
    const on = site.name === state.watcherSite;
    btn.classList.toggle("active", on);
    btn.setAttribute("aria-pressed", on ? "true" : "false");
    btn.addEventListener("click", () => {
      if (state.watcherSite === btn.dataset.site) return;
      state.watcherSite = btn.dataset.site;
      buildWatcherSiteTabs();
      renderWatcherCategories();
    });
    frag.append(btn);
  }
  container.replaceChildren(frag);
}

function buildWatcherSiteOverrides() {
  const container = $("watcherSiteOverrides");
  if (!container) return;
  const frag = document.createDocumentFragment();
  const sites = Array.isArray(state.watcherCatalog) ? state.watcherCatalog : [];
  const cfg = state.watcherState && state.watcherState.config && typeof state.watcherState.config === "object"
    ? state.watcherState.config : {};
  const settings = cfg.site_settings && typeof cfg.site_settings === "object" ? cfg.site_settings : {};
  for (const site of sites) {
    if (!site || typeof site.name !== "string" || !site.name) continue;
    const row = el("div", "watcher-site-override");
    const name = el("span", "watcher-site-name", site.name);
    const folder = el("input", "watcher-site-folder");
    folder.type = "text";
    folder.spellcheck = false;
    folder.dataset.site = site.name;
    folder.placeholder = t("watcherSiteFolderPlaceholder");
    folder.setAttribute("aria-label", site.name + " " + t("watcherOutputLabel"));
    const date = el("input", "watcher-site-date");
    date.type = "date";
    date.dataset.site = site.name;
    date.setAttribute("aria-label", site.name + " " + t("watcherBaselineLabel"));
    const override = settings[site.name] && typeof settings[site.name] === "object" ? settings[site.name] : {};
    folder.value = typeof override.output_folder === "string" ? override.output_folder : "";
    date.value = typeof override.baseline_date === "string" ? override.baseline_date : "";
    row.append(name, folder, date);
    frag.append(row);
  }
  container.replaceChildren(frag);
  state.watcherSiteOverridesBuilt = true;
}

function updateWatcherSelectedCount() {
  const node = $("watcherSelectedCount");
  if (node) node.textContent = t("selectedCount", {n: state.watcherSelected.size});
}

function renderWatcherCategories() {
  const list = $("watcherCategoryList");
  if (!list) return;
  const sites = Array.isArray(state.watcherCatalog) ? state.watcherCatalog : [];
  const site = sites.find(item => item && item.name === state.watcherSite) || sites[0] || null;
  const query = String(state.watcherSearch || "").trim().toLowerCase();
  const frag = document.createDocumentFragment();
  let shown = 0;
  const groups = site && Array.isArray(site.groups) ? site.groups : [];
  for (const group of groups) {
    if (!group || typeof group !== "object") continue;
    const targets = Array.isArray(group.targets) ? group.targets : [];
    const matched = [];
    for (const target of targets) {
      if (!target || typeof target.key !== "string" || !target.key) continue;
      const label = typeof target.label === "string" && target.label
        ? target.label
        : (typeof target.name === "string" && target.name ? target.name : target.key);
      const name = typeof target.name === "string" ? target.name : "";
      if (query && !label.toLowerCase().includes(query) && !name.toLowerCase().includes(query)) continue;
      matched.push({target, label});
    }
    if (!matched.length) continue;
    shown += matched.length;
    const section = el("section", "watcher-group");
    const head = el("div", "watcher-group-head");
    const heading = el("h3", "", String(group.label || group.name || group.id || ""));
    const selectBtn = el("button", "chip watcher-group-select", t("watcherSelectGroup"));
    selectBtn.type = "button";
    selectBtn.addEventListener("click", () => {
      const allOn = matched.every(entry => state.watcherSelected.has(entry.target.key));
      for (const entry of matched) {
        if (allOn) state.watcherSelected.delete(entry.target.key);
        else state.watcherSelected.add(entry.target.key);
      }
      renderWatcherCategories();
      updateWatcherSelectedCount();
    });
    head.append(heading, selectBtn);
    const grid = el("div", "watcher-targets");
    for (const entry of matched) {
      const labelNode = el("label", "check-line watcher-target");
      const checkbox = el("input");
      checkbox.type = "checkbox";
      checkbox.checked = state.watcherSelected.has(entry.target.key);
      checkbox.addEventListener("change", () => {
        if (checkbox.checked) state.watcherSelected.add(entry.target.key);
        else state.watcherSelected.delete(entry.target.key);
        updateWatcherSelectedCount();
      });
      labelNode.append(checkbox, el("span", "", entry.label));
      grid.append(labelNode);
    }
    section.append(head, grid);
    frag.append(section);
  }
  list.replaceChildren(frag);
  const empty = $("watcherCategoryEmpty");
  if (empty) empty.hidden = shown > 0;
  updateWatcherSelectedCount();
}

function collectWatcherConfig(requireTargets) {
  const baseline = $("watcherBaseline").value.trim();
  if (!/^\d{4}-\d{2}-\d{2}$/.test(baseline)) {
    renderStatus($("watcherStatus"), {key: "watcherInvalidDate"});
    return null;
  }
  if (requireTargets && !state.watcherSelected.size) {
    renderStatus($("watcherStatus"), {key: "watcherNoTargets"});
    return null;
  }
  const mode = $("watcherScheduleMode").value === "daily" ? "daily" : "interval";
  const rawHours = Number($("watcherScheduleHours").value);
  const time = $("watcherScheduleTime").value.trim();
  const previousSchedule = state.watcherState && state.watcherState.config && state.watcherState.config.scan_schedule &&
    typeof state.watcherState.config.scan_schedule === "object" ? state.watcherState.config.scan_schedule : {};
  let intervalHours = rawHours;
  if (mode === "interval") {
    if (!Number.isInteger(rawHours) || rawHours < 1 || rawHours > 168) {
      renderStatus($("watcherStatus"), {key: "watcherInvalidHours"});
      return null;
    }
  } else if (!/^([01]\d|2[0-3]):[0-5]\d$/.test(time)) {
    renderStatus($("watcherStatus"), {key: "watcherInvalidTime"});
    return null;
  } else if (!Number.isInteger(rawHours) || rawHours < 1 || rawHours > 168) {
    const prevHours = Number(previousSchedule.interval_hours);
    intervalHours = Number.isInteger(prevHours) && prevHours >= 1 && prevHours <= 168 ? prevHours : 24;
  }
  let dailyTime = time;
  if (!/^([01]\d|2[0-3]):[0-5]\d$/.test(dailyTime)) {
    const prevTime = typeof previousSchedule.daily_time === "string" ? previousSchedule.daily_time : "";
    dailyTime = /^([01]\d|2[0-3]):[0-5]\d$/.test(prevTime) ? prevTime : "03:00";
  }
  const siteSettings = {};
  for (const input of document.querySelectorAll(".watcher-site-folder")) {
    const site = input.dataset.site || "";
    const value = input.value.trim();
    if (!site || !value) continue;
    if (!siteSettings[site]) siteSettings[site] = {};
    siteSettings[site].output_folder = value;
  }
  for (const input of document.querySelectorAll(".watcher-site-date")) {
    const site = input.dataset.site || "";
    const value = input.value.trim();
    if (!site || !value) continue;
    if (!siteSettings[site]) siteSettings[site] = {};
    siteSettings[site].baseline_date = value;
  }
  const selectedTargets = [];
  for (const key of state.watcherSelected) {
    const idx = key.indexOf("|");
    if (idx <= 0) continue;
    selectedTargets.push({site: key.slice(0, idx), id: key.slice(idx + 1)});
  }
  return {
    output_folder: $("watcherOutput").value.trim(),
    baseline_date: baseline,
    site_settings: siteSettings,
    version_preference: $("watcherVersion").value,
    subtitle_mode: $("watcherSubtitle").value,
    huangguo_collection: $("watcherHuangguoCollection").checked,
    scan_schedule: {mode, interval_hours: intervalHours, daily_time: dailyTime},
    selected_targets: selectedTargets
  };
}

function syncWatcherScheduleInputs() {
  const daily = $("watcherScheduleMode").value === "daily";
  if ($("watcherScheduleHours")) $("watcherScheduleHours").disabled = daily;
  if ($("watcherScheduleTime")) $("watcherScheduleTime").disabled = !daily;
}

function fillWatcherConfig(cfg) {
  const config = cfg && typeof cfg === "object" ? cfg : {};
  if ($("watcherOutput")) $("watcherOutput").value = typeof config.output_folder === "string" ? config.output_folder : "";
  if ($("watcherBaseline")) $("watcherBaseline").value = typeof config.baseline_date === "string" ? config.baseline_date : "";
  if ($("watcherVersion")) {
    const version = typeof config.version_preference === "string" ? config.version_preference : "chinese-subtitle";
    if (Array.from($("watcherVersion").options).some(opt => opt.value === version)) $("watcherVersion").value = version;
  }
  if ($("watcherSubtitle")) {
    const subtitle = typeof config.subtitle_mode === "string" ? config.subtitle_mode : "none";
    if (Array.from($("watcherSubtitle").options).some(opt => opt.value === subtitle)) $("watcherSubtitle").value = subtitle;
  }
  if ($("watcherHuangguoCollection")) $("watcherHuangguoCollection").checked = Boolean(config.huangguo_collection);
  const schedule = config.scan_schedule && typeof config.scan_schedule === "object" ? config.scan_schedule : {};
  if ($("watcherScheduleMode")) $("watcherScheduleMode").value = schedule.mode === "daily" ? "daily" : "interval";
  if ($("watcherScheduleHours")) {
    const hours = Number(schedule.interval_hours);
    $("watcherScheduleHours").value = String(Number.isInteger(hours) && hours >= 1 && hours <= 168 ? hours : 24);
  }
  if ($("watcherScheduleTime")) $("watcherScheduleTime").value = typeof schedule.daily_time === "string" ? schedule.daily_time : "03:00";
  syncWatcherScheduleInputs();
  const settings = config.site_settings && typeof config.site_settings === "object" ? config.site_settings : {};
  for (const input of document.querySelectorAll(".watcher-site-folder")) {
    const site = input.dataset.site || "";
    const override = settings[site] && typeof settings[site] === "object" ? settings[site] : {};
    input.value = typeof override.output_folder === "string" ? override.output_folder : "";
  }
  for (const input of document.querySelectorAll(".watcher-site-date")) {
    const site = input.dataset.site || "";
    const override = settings[site] && typeof settings[site] === "object" ? settings[site] : {};
    input.value = typeof override.baseline_date === "string" ? override.baseline_date : "";
  }
  const selected = state.watcherState && Array.isArray(state.watcherState.selected_keys) ? state.watcherState.selected_keys : [];
  state.watcherSelected = new Set(selected.filter(key => typeof key === "string" && key));
  updateWatcherSelectedCount();
  if (state.watcherCatalog) renderWatcherCategories();
}

function renderWatcherLog() {
  const node = $("watcherLog");
  if (!node) return;
  const nearBottom = node.scrollHeight - node.scrollTop - node.clientHeight < 40;
  node.textContent = state.watcherLogLines.join("\n");
  if (nearBottom) node.scrollTop = node.scrollHeight;
}

async function loadWatcherState(resetLogs, refreshConfig) {
  if (!state.token || state.authStopped) return;
  const since = resetLogs ? 0 : (state.watcherLogSeq || 0);
  try {
    const data = await api("/api/watcher/state", {since});
    const logs = Array.isArray(data.logs) ? data.logs.filter(line => typeof line === "string") : [];
    state.watcherLogLines = resetLogs ? logs.slice() : state.watcherLogLines.concat(logs);
    if (state.watcherLogLines.length > 600) state.watcherLogLines = state.watcherLogLines.slice(-600);
    state.watcherLogSeq = Number(data.log_seq) || 0;
    renderWatcherLog();
    state.watcherState = data;
    if (!state.watcherConfigLoaded || refreshConfig) {
      fillWatcherConfig(data.config || {});
      state.watcherConfigLoaded = true;
    }
    renderWatcherStatus();
    renderWatcherProgress();
  } catch (error) {
    if (!error.auth) renderStatus($("watcherStatus"), {raw: error.message});
  }
  if (state.tab === "watcher" && state.token && !state.authStopped) scheduleWatcherPoll();
}

function renderWatcherStatus() {
  const data = state.watcherState;
  if (!data || typeof data !== "object") return;
  const worker = data.worker && typeof data.worker === "object" ? data.worker : {};
  const status = worker.status && typeof worker.status === "object" ? worker.status : {};
  const text = status.text || status.key || "";
  renderStatus($("watcherStatus"), text ? {raw: String(text)} : null);
  const busy = Boolean(state.watcherBusy);
  const running = Boolean(worker.running);
  const monitoring = Boolean(worker.monitoring);
  if ($("watcherStart")) $("watcherStart").disabled = busy || running;
  if ($("watcherStop")) $("watcherStop").disabled = busy || !running;
  if ($("watcherScanNow")) $("watcherScanNow").disabled = busy || (running && !monitoring);
  if ($("watcherSave")) $("watcherSave").disabled = busy;
  const schedule = data.schedule && typeof data.schedule === "object" ? data.schedule : {};
  if ($("watcherScheduleSummary")) setText($("watcherScheduleSummary"), typeof schedule.summary === "string" ? schedule.summary : "");
  const nextNode = $("watcherNextScan");
  if (nextNode) {
    let nextText = "";
    if (schedule.due) nextText = t("watcherDueNow");
    else if (typeof schedule.next_scan === "string" && schedule.next_scan) {
      const when = new Date(schedule.next_scan);
      if (!isNaN(when.getTime())) nextText = t("watcherNextScan", {when: when.toLocaleString()});
    }
    setText(nextNode, nextText);
  }
}

function renderWatcherProgress() {
  const panel = $("watcherProgressPanel");
  if (!panel) return;
  const data = state.watcherState;
  const worker = data && data.worker && typeof data.worker === "object" ? data.worker : {};
  const progress = worker.progress && typeof worker.progress === "object" ? worker.progress : null;
  const scanState = worker.scan_state && typeof worker.scan_state === "object" ? worker.scan_state : null;
  const titleNode = $("watcherProgressTitle");
  const bar = $("watcherProgressBar");
  const info = $("watcherProgressInfo");
  if (progress) {
    panel.hidden = false;
    const rawTitle = typeof progress.title === "string" ? progress.title : "";
    const shortTitle = rawTitle.length > 50 ? rawTitle.slice(0, 50) : rawTitle;
    if (titleNode) setText(titleNode, shortTitle ? "↓ " + shortTitle : "");
    const total = Number(progress.total);
    const done = Number(progress.done) || 0;
    const speed = Number(progress.speed);
    if (total > 0) {
      const pct = Math.max(0, Math.min(100, (done / total) * 100));
      if (bar) bar.value = pct;
      let infoText;
      if (speed < 0) infoText = t("watcherSubtitleProcessing");
      else {
        const speedStr = speed < 1024 * 1024
          ? (speed / 1024).toFixed(1) + " KB/s"
          : (speed / (1024 * 1024)).toFixed(1) + " MB/s";
        infoText = done + "/" + total + " | " + speedStr;
      }
      if (info) setText(info, infoText);
    } else if (total < 0) {
      if (bar) bar.value = 0;
      if (info) setText(info, t("watcherSubtitleProcessing"));
    } else {
      if (bar) bar.value = 0;
      if (info) setText(info, t("watcherPreparing"));
    }
  } else if (scanState) {
    panel.hidden = false;
    if (bar) bar.value = 0;
    const site = typeof scanState.site === "string" ? scanState.site : "";
    const category = typeof scanState.category === "string" ? scanState.category : "";
    const page = Number(scanState.page) || 0;
    const count = Number(scanState.eligible_count) || 0;
    if (titleNode) setText(titleNode, t("watcherScanProgress", {site, category, page, count}));
    if (info) setText(info, t("watcherCandidates", {n: count}));
  } else {
    panel.hidden = true;
    if (titleNode) setText(titleNode, "");
    if (info) setText(info, "");
    if (bar) bar.value = 0;
  }
}

async function openWatcherTab() {
  if (!state.token || state.authStopped) return;
  if (!state.watcherState) state.watcherConfigLoaded = false;
  await loadWatcherCatalog();
  if (!state.token || state.authStopped) return;
  await loadWatcherState(false, !state.watcherConfigLoaded);
  if (state.tab === "watcher" && state.token && !state.authStopped) scheduleWatcherPoll();
}

async function handleWatcherSave() {
  if (state.watcherBusy) return;
  const cfg = collectWatcherConfig(false);
  if (!cfg) return;
  state.watcherBusy = true;
  renderWatcherStatus();
  let failure = "";
  let saved = false;
  try {
    await api("/api/watcher/config", cfg);
    state.watcherConfigLoaded = false;
    saved = true;
    await loadWatcherState(false, true);
  } catch (error) {
    if (!error.auth) failure = error.message;
  } finally {
    state.watcherBusy = false;
    renderWatcherStatus();
    if (failure) renderStatus($("watcherStatus"), {raw: failure});
    else if (saved) renderStatus($("watcherStatus"), {key: "saved"});
  }
}

async function handleWatcherStart() {
  if (state.watcherBusy) return;
  const cfg = collectWatcherConfig(true);
  if (!cfg) return;
  state.watcherBusy = true;
  renderWatcherStatus();
  let failure = "";
  try {
    await api("/api/watcher/config", cfg);
    const result = await api("/api/watcher/start", {});
    if (result && result.ok === false) failure = result.error || t("requestFailed");
    await loadWatcherState(false, false);
  } catch (error) {
    if (!error.auth) failure = error.message;
  } finally {
    state.watcherBusy = false;
    renderWatcherStatus();
    if (failure) renderStatus($("watcherStatus"), {raw: failure});
  }
}

async function handleWatcherStop() {
  if (state.watcherBusy) return;
  state.watcherBusy = true;
  renderWatcherStatus();
  let failure = "";
  try {
    await api("/api/watcher/stop", {});
    await loadWatcherState(false, false);
  } catch (error) {
    if (!error.auth) failure = error.message;
  } finally {
    state.watcherBusy = false;
    renderWatcherStatus();
    if (failure) renderStatus($("watcherStatus"), {raw: failure});
  }
}

async function handleWatcherScanNow() {
  if (state.watcherBusy) return;
  const cfg = collectWatcherConfig(true);
  if (!cfg) return;
  state.watcherBusy = true;
  renderWatcherStatus();
  let failure = "";
  try {
    await api("/api/watcher/config", cfg);
    const result = await api("/api/watcher/scan_now", {});
    if (result && result.ok === false) failure = result.error || t("requestFailed");
    await loadWatcherState(false, false);
  } catch (error) {
    if (!error.auth) failure = error.message;
  } finally {
    state.watcherBusy = false;
    renderWatcherStatus();
    if (failure) renderStatus($("watcherStatus"), {raw: failure});
  }
}

async function chooseWatcherFolderAction() {
  try {
    const picked = await window.pywebview.api.choose_folder();
    if (typeof picked === "string" && picked.trim()) $("watcherOutput").value = picked;
  } catch (error) {
    renderStatus($("watcherStatus"), {raw: error && error.message ? error.message : t("chooseFolderFailed")});
  }
}

function switchTab(name) {
  if (name !== "browse" && name !== "downloads" && name !== "library" && name !== "history" && name !== "watcher" && name !== "settings") name = "browse";
  state.tab = name;
  if (!$("viewWatch").hidden) {
    state.watchSeq++;
    stopWatchPlayback();
    $("viewWatch").hidden = true;
    state.watch = null;
    state.watchLocal = false;
    state.watchSubtitles = [];
    state.watchSubtitleLang = null;
  }
  setFilterSheet(false);
  if (name !== "downloads") clearPollTimer();
  if (name !== "watcher") clearWatcherPoll();
  for (const btn of document.querySelectorAll(".tab-btn")) {
    const on = btn.dataset.tab === name;
    btn.classList.toggle("active", on);
    btn.setAttribute("aria-selected", on ? "true" : "false");
    btn.tabIndex = on ? 0 : -1;
  }
  $("viewBrowse").hidden = name !== "browse";
  $("viewDownloads").hidden = name !== "downloads";
  $("viewLibrary").hidden = name !== "library";
  $("viewHistory").hidden = name !== "history";
  $("viewWatcher").hidden = name !== "watcher";
  $("viewSettings").hidden = name !== "settings";
  if (name === "downloads" && state.token && !state.authStopped && !state.pollStopped) pollDownloads();
  if (name === "library" && state.token && !state.authStopped && !state.libraryBusy) loadLibrary();
  if (name === "history" && state.token && !state.authStopped) loadHistory();
  if (name === "watcher" && state.token && !state.authStopped) openWatcherTab();
  if (name === "settings" && state.token && !state.authStopped && !state.cfLoaded) loadCfHosts();
  if (name === "settings" && state.token && !state.authStopped) loadClashStatus();
  if (name === "settings" && state.token && !state.authStopped) loadRemoteState();
  if (window.matchMedia && window.matchMedia("(max-width:700px)").matches) window.scrollTo(0, 0);
}

function bindEvents() {
  for (const btn of document.querySelectorAll(".tab-btn")) btn.addEventListener("click", () => switchTab(btn.dataset.tab));
  $("uiModeToggle").addEventListener("click", toggleUiMode);
  $("searchForm").addEventListener("submit", event => { event.preventDefault(); submitSearch(); });
  $("browseHomeBtn").addEventListener("click", () => {
    clearSelectedVideos();
    openHomeExplore(false);
  });
  $("browseApplyFilters").addEventListener("click", () => { applyBrowseFilters(); });
  $("browseResetFilters").addEventListener("click", resetBrowseFilters);
  $("browseFilterToggle").addEventListener("click", () => {
    setFilterSheet(!$("browseFilterPanel").classList.contains("mobile-open"));
  });
  $("browseFilterClose").addEventListener("click", () => { setFilterSheet(false); });
  $("browseFilterBackdrop").addEventListener("click", () => { setFilterSheet(false); });
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape") setFilterSheet(false);
  });
  $("browseTagSearch").addEventListener("input", () => {
    if (state.tagSearchTimer !== null) clearTimeout(state.tagSearchTimer);
    state.tagSearchTimer = setTimeout(() => {
      state.tagSearchTimer = null;
      state.filterTagQuery = $("browseTagSearch").value;
      renderBrowseFilterTags();
    }, 120);
  });
  $("prevPage").addEventListener("click", () => {
    if (state.base && !state.pageLoading && state.page > 1) loadPage(state.page - 1);
  });
  $("nextPage").addEventListener("click", () => {
    if (state.base && !state.pageLoading && state.hasNext) loadPage(state.page + 1);
  });
  $("downloadSelected").addEventListener("click", handleDownloadSelected);
  $("clearSelection").addEventListener("click", clearSelectedVideos);
  $("speedTest").addEventListener("click", () => runSpeedTest());
  $("addForm").addEventListener("submit", event => { event.preventDefault(); submitAddForm(); });
  $("clearFinished").addEventListener("click", handleClearFinished);
  $("dlDest").addEventListener("change", () => {
    const value = $("dlDest").value.trim();
    if (!value) { syncPrefInputsField("dest"); return; }
    savePref("dest", value);
  });
  $("speedSelect").addEventListener("change", () => savePref("speed_limit_mbps", Number($("speedSelect").value)));
  $("downloadAll").addEventListener("click", handleDownloadAll);
  $("retryAll").addEventListener("click", handleRetryAll);
  $("pauseAll").addEventListener("click", handlePauseAll);
  $("cancelAll").addEventListener("click", handleCancelAll);
  $("clearList").addEventListener("click", handleClearList);
  $("pasteUrls").addEventListener("click", handlePasteUrls);
  $("exportQueue").addEventListener("click", handleExportQueue);
  $("importUrlsInput").addEventListener("change", handleImportUrlsFile);
  for (const chip of $("dlFilters").querySelectorAll(".filter-chip")) {
    chip.addEventListener("click", () => {
      const filter = typeof chip.dataset.filter === "string" ? chip.dataset.filter : "all";
      state.dlFilter = DL_FILTERS.includes(filter) ? filter : "all";
      applyDownloadFilter();
    });
  }
  $("dlSearch").addEventListener("input", () => {
    state.dlQuery = $("dlSearch").value;
    applyDownloadFilter();
  });
  $("dlSearchClear").addEventListener("click", () => {
    $("dlSearch").value = "";
    state.dlQuery = "";
    applyDownloadFilter();
  });
  $("libSearch").addEventListener("input", () => {
    if (state.libSearchTimer !== null) clearTimeout(state.libSearchTimer);
    state.libSearchTimer = setTimeout(() => {
      state.libSearchTimer = null;
      state.libQuery = $("libSearch").value;
      renderLibrary();
    }, 120);
  });
  $("libRefresh").addEventListener("click", () => { if (!state.libraryBusy) loadLibrary(); });
  $("histSearch").addEventListener("input", () => {
    if (state.histSearchTimer !== null) clearTimeout(state.histSearchTimer);
    state.histSearchTimer = setTimeout(() => {
      state.histSearchTimer = null;
      state.histQuery = $("histSearch").value;
      renderHistory();
    }, 120);
  });
  $("histClear").addEventListener("click", handleHistoryClear);
  $("watchBack").addEventListener("click", () => { switchTab(state.tab); });
  $("watchOpenSource").addEventListener("click", async () => {
    if (!state.watch || state.watch.local || !state.watch.url) return;
    try {
      await api("/api/open_url", {url: state.watch.url});
    } catch (error) {
      if (!error.auth) renderStatus($("watchStatus"), {raw: error.message});
    }
  });
  $("watchDownload").addEventListener("click", async () => {
    if (!state.watch || state.watch.local || !state.watch.url) return;
    try {
      const data = await api("/api/downloads/add", {urls: [state.watch.url]});
      if (data.message) renderStatus($("watchStatus"), {raw: data.message});
      useSnapshot(data);
    } catch (error) {
      if (!error.auth) renderStatus($("watchStatus"), {raw: error.message});
    }
  });
  $("watchSource").addEventListener("change", () => {
    playWatchSource(Number($("watchSource").value) || 0);
  });
  $("watchSubtitle").addEventListener("change", () => {
    state.watchSubtitleLang = $("watchSubtitle").value;
    applyWatchSubtitle(state.watchSubtitleLang);
  });
  $("watchDescToggle").addEventListener("click", () => {
    const panel = $("watchDescPanel");
    if (!panel) return;
    panel.classList.toggle("expanded");
    syncWatchDescToggle();
  });
  $("watchUploaderToggle").addEventListener("click", () => {
    setWatchUploaderExpanded(!state.watchUploaderExpanded);
  });
  $("saveDest").addEventListener("click", () => savePref("dest", $("prefDest").value.trim()));
  $("prefResolution").addEventListener("change", () => savePref("resolution", $("prefResolution").value));
  $("saveWorkers").addEventListener("click", saveWorkersPref);
  $("saveConcurrency").addEventListener("click", saveConcurrencyPref);
  $("prefFastEngine").addEventListener("change", () => savePref("fast_engine", $("prefFastEngine").checked));
  $("saveFastConnections").addEventListener("click", saveFastConnectionsPref);
  $("prefLang").addEventListener("change", () => savePref("lang", $("prefLang").value));
  $("prefTheme").addEventListener("change", () => savePref("theme", $("prefTheme").value));
  $("prefFilenameMode").addEventListener("change", () => savePref("filename_mode", $("prefFilenameMode").value));
  $("saveFilenameTemplate").addEventListener("click", saveFilenameTemplatePref);
  $("saveSpeedLimit").addEventListener("click", saveSpeedLimitPref);
  $("saveAutoRetry").addEventListener("click", saveAutoRetryPref);
  $("saveMinFree").addEventListener("click", saveMinFreePref);
  $("prefNotify").addEventListener("change", () => savePref("notify_on_complete", $("prefNotify").checked));
  $("prefSubtitle").addEventListener("change", () => savePref("subtitle", $("prefSubtitle").value));
  $("prefRecognitionQuality").addEventListener("change", () => savePref("recognition_quality", $("prefRecognitionQuality").value));
  document.addEventListener("visibilitychange", () => {
    if (document.hidden) { clearPollTimer(); return; }
    if (state.tab === "downloads" && state.token && !state.authStopped && !state.pollStopped) pollDownloads();
  });
  window.addEventListener("hashchange", () => {
    // Opening a fresh pairing link in the same tab/tab-app only fires a hash
    // change; reload so boot() consumes the new token.
    if (parseLaunchHash().token) window.location.reload();
  });
  $("updateCheck").addEventListener("click", () => { checkForUpdates(); });
  $("updateInstall").addEventListener("click", () => { handleUpdateAction(); });
  $("updateBannerInstall").addEventListener("click", () => { handleUpdateAction(); });
  $("updateBannerLater").addEventListener("click", dismissUpdateBanner);
  $("remoteSave").addEventListener("click", () => { saveRemoteConfig(); });
  $("remoteRefresh").addEventListener("click", () => { loadRemoteState(); });
  $("remoteRotate").addEventListener("click", () => { rotateRemoteToken(); });
  $("remoteEnabled").addEventListener("change", () => { saveRemoteConfig(); });
  $("clashSave").addEventListener("click", saveClashPrefs);
  $("clashRefresh").addEventListener("click", () => { loadClashStatus(); });
  $("clashTest").addEventListener("click", runClashTest);
  $("saveProxy").addEventListener("click", saveProxyAction);
  $("useSystemProxy").addEventListener("click", useSystemProxyAction);
  $("clearProxy").addEventListener("click", clearProxyAction);
  $("cfLoad").addEventListener("click", cfLoadAction);
  $("cfSave").addEventListener("click", cfSaveAction);
  $("cfClear").addEventListener("click", cfClearAction);
  $("watcherSave").addEventListener("click", handleWatcherSave);
  $("watcherStart").addEventListener("click", handleWatcherStart);
  $("watcherStop").addEventListener("click", handleWatcherStop);
  $("watcherScanNow").addEventListener("click", handleWatcherScanNow);
  $("watcherOpenSettings").addEventListener("click", () => switchTab("settings"));
  $("watcherCategorySearch").addEventListener("input", () => {
    if (state.watcherSearchTimer !== null) clearTimeout(state.watcherSearchTimer);
    state.watcherSearchTimer = setTimeout(() => {
      state.watcherSearchTimer = null;
      state.watcherSearch = $("watcherCategorySearch").value;
      renderWatcherCategories();
    }, 120);
  });
  const watcherInputChanged = () => renderStatus($("watcherStatus"), null);
  for (const id of ["watcherOutput", "watcherBaseline", "watcherVersion", "watcherSubtitle", "watcherHuangguoCollection"]) {
    const node = $(id);
    if (node) node.addEventListener("change", watcherInputChanged);
  }
  $("watcherScheduleMode").addEventListener("change", syncWatcherScheduleInputs);
  $("watcherScheduleHours").addEventListener("change", watcherInputChanged);
  $("watcherScheduleTime").addEventListener("change", watcherInputChanged);
  window.addEventListener("pywebviewready", setupDesktopBridge);
}

async function boot() {
  initTheme();
  bindEvents();
  const launch = parseLaunchHash();
  eraseHash();
  const initialToken = launch.token || readSavedToken();
  if (!initialToken) { setAuthBanner({key: "noToken"}); return; }
  state.token = initialToken;
  state.initialUrl = launch.url;
  registerServiceWorker();
  try {
    let data;
    try {
      data = await api("/api/bootstrap", {});
    } catch (error) {
      // A stale pairing link must not break an already-saved token; retry
      // with the stored token before showing the auth banner.
      const saved = readSavedToken();
      if (!error.auth || !launch.token || !saved || saved === launch.token) throw error;
      state.authStopped = false;
      state.pollStopped = false;
      state.token = saved;
      setAuthBanner(null);
      data = await api("/api/bootstrap", {});
    }
    saveToken(state.token);
    state.lang = normalizeLang(data.lang);
    state.langCode = typeof data.lang === "string" && data.lang ? data.lang : state.lang;
    state.sites = Array.isArray(data.sites) ? data.sites : [];
    state.languages = Array.isArray(data.languages) ? data.languages : [];
    state.prefs = data.prefs && typeof data.prefs === "object" ? data.prefs : {};
    if (!state.prefs.lang) state.prefs.lang = state.langCode;
    $("app").hidden = false;
    setAuthBanner(null);
    buildLanguageSelect();
    applyI18n();
    applyTheme();
    applyUiMode();
    buildSiteButtons();
    syncPrefInputs();
    scheduleClashAuto();
    setupDesktopBridge();
    setupImportUrlsFallback();
    applyDownloads(data.downloads);
    if (state.initialUrl) {
      $("urlInput").value = state.initialUrl;
      switchTab("downloads");
    } else {
      switchTab("browse");
    }
    resetPoll();
    if (!state.initialUrl && state.sites.length) {
      const first = state.sites.find(site => site && typeof site.key === "string");
      if (first) selectSite(first.key);
    }
    runSpeedTest();
    loadUpdateState();
  } catch (error) {
    if (!error.auth) setAuthBanner({raw: error.message});
  }
}

boot();
'''
