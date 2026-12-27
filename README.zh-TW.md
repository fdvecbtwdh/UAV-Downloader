<p align="center">
  <strong>繁體中文</strong> · <a href="./README.md">简体中文</a> · <a href="./README.en.md">English</a> · <a href="./README.ja.md">日本語</a> · <a href="./MANUAL.th.md">คู่มือภาษาไทย</a>
</p>

<h1 align="center">UAV Downloader <sub>個人分支</sub></h1>

<p align="center">
  <a href="https://github.com/fdvecbtwdh/UAV-Downloader/releases/latest"><img alt="最新版本" src="https://img.shields.io/github/v/release/fdvecbtwdh/UAV-Downloader?style=flat-square&label=release&color=ff5263" /></a>
  <a href="https://github.com/fdvecbtwdh/UAV-Downloader/releases"><img alt="總下載量" src="https://img.shields.io/github/downloads/fdvecbtwdh/UAV-Downloader/total?style=flat-square&label=downloads&color=2ea44f" /></a>
  <a href="https://github.com/fdvecbtwdh/UAV-Downloader"><img alt="GitHub Stars" src="https://img.shields.io/github/stars/fdvecbtwdh/UAV-Downloader?style=flat-square&logo=github&color=f5b942" /></a>
  <a href="./LICENSE"><img alt="Apache 2.0 授權" src="https://img.shields.io/github/license/fdvecbtwdh/UAV-Downloader?style=flat-square" /></a>
  <a href="https://github.com/fdvecbtwdh/UAV-Downloader/pkgs/container/uav-downloader"><img alt="Docker amd64 與 arm64" src="https://img.shields.io/badge/Docker-amd64%20%7C%20arm64-2496ed?style=flat-square&logo=docker&logoColor=white" /></a>
</p>

<p align="center">
  <strong><a href="https://github.com/fdvecbtwdh/UAV-Downloader/releases/latest/download/UAV_Browser_Setup.exe">下載安裝版（NSIS 安裝精靈）</a></strong>
  ·
  <strong><a href="https://github.com/fdvecbtwdh/UAV-Downloader/releases/latest/download/UAV_Browser.zip">下載便攜版 zip（含 Watcher，解壓後執行 UAV_Browser.exe）</a></strong>
  ·
  <a href="https://github.com/fdvecbtwdh/UAV-Downloader/releases/latest">查看最新版本</a>
</p>

## 簡介

本倉庫是 [Alos21750/UAV-Downloader](https://github.com/Alos21750/UAV-Downloader) 的個人分支，只改桌面介面與下載傳輸層；站點抓取、字幕、CLI、Docker 等沿用上游，並把上游 Watcher 的定時追蹤排程合併進同一個 HTML 桌面程式。

上游的主要功能：

- 抓取並下載 JableTV、MissAV、SupJav、Hanime1、Huangguo 五個站點的影片。
- UAV Watcher 按分類定時追蹤新片。
- 下載完成後自動產生 AI 字幕（`.ja.srt` / `.en.srt` / `.zh-TW.srt`），預設在本機辨識，無需 API Key。
- 無頭 CLI 與 Docker（amd64 / arm64）。

本頁只說明本分支的改動；`docs/` 與 `MANUAL.th.md` 保留上游原版文件。

## 本分支的改動

- **新的桌面介面（預設啟用）**：用內嵌 HTML/CSS/JS 的 pywebview 單頁替換原本的 CustomTkinter 介面，分瀏覽、下載、庫存、歷史、設定五個分頁；舊的 Tk/CustomTkinter 介面與舊 `uav-watcher` 命令已移除。
- **影片模式 / 低流量模式**：瀏覽頁預設大封面卡片，點封面或標題在應用內開啟看片頁（見下），勾選後底部浮出批次操作列；頂欄「低流量模式」可切回原本的緊湊介面（偏好 `ui_mode`，持久化保存）。
- **站內看片頁**：點瀏覽卡片或歷史記錄的「觀看」不再跳轉系統瀏覽器，而是在應用內開啟仿 hanime1.me 風格的詳情頁：內嵌 ArtPlayer 5.4.0 播放器（MIT；Hanime1 多清晰度 MP4 可在畫質選單切換，JableTV、MissAV、SupJav、Huangguo 的 HLS 經同源媒體中轉由內建 hls.js 播放，均支援倍速、畫中畫/網頁全螢幕/全螢幕與拖動進度）、標題、播放量/按讚/上傳者/日期/時長、可點擊搜尋的類型與標籤、可展開簡介以及相關推薦；提供「返回」「預覽 ↗」（在源站開啟）和「下載」（原站的下載連結已替換為應用內下載按鈕）。媒體中轉只代理本次解析出的播放與分片網址（帶上站點所需的 Referer/Origin/CDN 驗證標頭），HLS 播放清單會改寫成同源隨機權杖路徑；配套後端為 `src/uav_downloader/web/watch.py`，內建 ArtPlayer 5.4.0（MIT）與 hls.js 1.7.4（Apache-2.0，見 `THIRD_PARTY_NOTICES.md`）。
- **瀏覽頁首頁探索與站點篩選**：切換站點時先顯示站點首頁的探索內容（Hanime1、JableTV、MissAV 的首頁推薦列，可橫向捲動並「查看全部」；Huangguo/SupJav 回退到分類列表），並依照原站提供篩選：Hanime1 的類型、可搜尋多選標籤、排序方式、發佈日期與時長；JableTV 的熱門時間與分組標籤；MissAV 的搜尋分類與排序；同時保留搜尋框、分類與分頁。
- **Watcher 合併進桌面程式**：原本獨立的 `UAV_Watcher.exe` 不再作為獨立軟體發布，定時追蹤功能遷入瀏覽器介面的「追蹤」分頁：選擇五個站點/分類、預設與站點各自的儲存目錄/基準日期、MissAV 版本偏好、自動字幕、黃果合集、掃描計畫（間隔小時或每日定時）、開始/停止監控、立即檢查、即時狀態/進度與日誌；繼續使用原本的 Watcher 狀態目錄（可寫的 `.uav-watcher` 或 `%APPDATA%\UAV Downloader\watch` 中的 `config.sqlite3` / `seen.sqlite3`（SQLite/WAL，舊的 `config.json` / `seen.json` 首次執行自動匯入）），已設定的分類與紀錄會自動繼承；清晰度/檔名模式/執行緒/限速/辨識品質/代理/主題/語言與瀏覽頁共用設定頁；程式結束時會安全停止監控執行緒。發布包不再包含獨立的 `UAV_Watcher.exe`；桌面程式始終是 `UAV_Browser.exe`（以單檔便攜版或 NSIS 安裝版提供）。
- **Windows 安裝版**：每次發布除便攜版 `UAV_Browser.zip`（onedir，解壓後執行 `UAV_Browser.exe`）外，還會產生 NSIS 安裝程式 `UAV_Browser_Setup.exe`。預設安裝到目前使用者的 `%LOCALAPPDATA%\Programs\UAV Downloader`（無需管理員權限，目錄可寫，內建自動更新可在重啟後替換程式目錄），建立開始功能表捷徑、可選桌面捷徑，並在「應用程式與功能」中註冊解除安裝程式；安裝的是同一套 onedir 程式（`UAV_Browser.exe` 與 `_internal` 目錄），設定與佇列繼續保存在 `%APPDATA%\UAV Downloader`。從開始功能表或安裝完成頁啟動時，預設的相對下載目錄 `download` 位於目前使用者的「下載」資料夾下（可在設定中修改）；Watcher 狀態仍保存在程式目錄的 `.uav-watcher`，解除安裝時保留個人設定、下載與 Watcher 狀態。便攜版解壓後可直接執行，兩者二選一即可。
- **自動更新**：啟動後在背景檢查本倉庫 [GitHub Releases](https://github.com/fdvecbtwdh/UAV-Downloader/releases) 的最新建置（發布標籤 `auto-<N>`，打包時會把建置號寫入程式）；有新版本時頁面頂部彈出提示，也可在「設定 → 更新」手動檢查。點擊「立即更新」會下載最新 `UAV_Browser.zip`（發布中帶有 `UAV_SHA256SUMS.txt` 時先校驗 SHA-256）並解壓到暫存目錄；隨後頁面提示「更新已下載，重啟即可完成安裝」。點擊「立即重啟」後，外部指令碼會等程式退出，替換程式目錄（保留便攜版 `.uav-watcher` 狀態與使用者檔案）並啟動新版本；替換失敗會還原舊目錄。自動安裝僅在 onedir 打包版中可用，原始碼執行只會提示有新版本；舊的單檔版需要手動下載一次 `UAV_Browser.zip` 或安裝器切換到 onedir 版。
- **手機存取與 PWA**：設定 → 手機 / 遠端存取 可啟用第二個區域網路/Tailscale 監聽埠（預設 8787），所有 API 都需要配對存取權杖，遠端監聽同樣拒絕跨來源請求，本機視窗監聽仍只接受迴環 Host；設定頁會顯示含權杖的配對連結與權杖，並可填寫公網 HTTPS 位址（例如 Cloudflare Tunnel 的網域）讓配對連結改用該位址。失敗認證會依用戶端限速並回傳 `Retry-After`，回應帶 HSTS，也可在設定頁重新產生存取權杖；公網存取建議只透過 Cloudflare Tunnel/HTTPS 反向代理，不要直接把 8787 做連接埠轉送。手機瀏覽器開啟連結即可使用同一套瀏覽、看片、下載、庫存、歷史、Watcher 與設定介面（解析、媒體中轉、下載、字幕與定時追蹤仍由電腦執行，電腦關機後不可用）。介面新增 PWA manifest、Service Worker、圖示與手機響應式/觸控版面（兩欄封面、可橫向捲動的分頁列、較大的觸控按鈕與安全區適配），支援匯出佇列下載與在手機瀏覽器選擇 URL 檔案匯入，遠端控制台播放使用同源 HLS 中轉並在 iOS 上回退原生 HLS。
- **庫存**：掃描下載目錄中的影片，用佇列與本機索引補全標題、站點、解析度，自動補齊缺少的封面，可「播放」或「開啟資料夾」。
- **歷史**：記錄你在瀏覽頁開啟過的影片（標題、站點、封面、觀看時間），依最近觀看排序，可搜尋、重新觀看、直接下載或清空；紀錄儲存在 `%APPDATA%\UAV Downloader\watch_history.sqlite3`（SQLite/WAL，最多 300 筆，依網址去重；舊的 `watch_history.json` 會自動匯入）。
- **全部重試**：一鍵重排未完成、失敗、暫停、取消，以及「已下載但帶字幕失敗」的項目。
- **網路錯誤提示**：常見網路錯誤下方附一行處理建議，例如「連線逾時，請嘗試檢查代理（如 Clash）或切換節點後重試」。
- **Clash 節點可用性測試**（設定 → Clash 節點測試，預設啟用，可在設定裡關閉）：經本機 Clash / mihomo 控制器，測出目前分組所有節點 × 五個站點的延遲並以表格顯示；點擊任一表頭（節點名稱或站點欄）即可依延遲升冪 ▲ / 降冪 ▼ 排序。除延遲外也會做實際連通性檢測（`clash_deep_check`，預設開啟）：延遲介面會把 403/404 等任何 HTTP 回應都算成功，因此只對延遲階段通過的節點/站點繼續做深度檢測——切換目前節點後，其餘站點並行探測（最多 5 個並發，瀏覽器式 GET + Chrome TLS 指紋，自動套用已儲存的 cf_clearance 覆蓋，主站被 Cloudflare 攔截時回退到站點鏡像），使用依延遲自適應的短逾時（1.5–3 秒）；延遲階段已失敗的格子直接保留，不重複探測。Cloudflare 攔截標為黃字「被封鎖」（懸停看 HTTP 狀態/延遲）；若某站點規則指向另一個 Selector 分組且該節點在分組內，會一併切換並在結束後還原，無法強制節點走的規則分組標為「未測」。測試期間狀態輪詢使用快取的節點/分組資訊，不再每秒查詢控制器。測試期間會短暫切換目前節點（及符合的站點分組），下載中請避開。預設自動發現 Clash Party 具名管道，也可填 HTTP 控制器位址與金鑰；逾時、並發、自動測試間隔、分組等參數都在設定裡。
- **高速多連線下載引擎**（預設開啟）：分段 Range 探測、並發小塊下載、失敗回退；可在設定裡關閉或調整峰值連線數（4–64，預設 24）。
- **其他**：站點延遲測速、深層連結（`uav-browser --url`）、明暗主題與中英文介面、修正偶發連線重置。

## 執行

需要 Python 3.12+；Windows 視窗模式需要 WebView2 Runtime（Windows 11 通常已內建）。

```powershell
pip install -e ".[web]"                              # 或 pip install -r requirements.txt
uav-browser                                          # 預設：新介面（pywebview）
uav-browser --url "https://jable.tv/videos/xxxx/"    # 深層連結：開啟後預填下載頁
uav-browser --nogui --url "..." -o D:\videos         # 無介面下載（同上游）
```

- 設定與佇列儲存在 `%APPDATA%\UAV Downloader\`，佇列存於 `download_queue.sqlite3`（SQLite/WAL，舊的 `download_queue.csv` 首次執行自動匯入；CSV 僅作匯出格式），偏好設定仍在 `ui_prefs.json`。
- 本機可以把啟動命令存成 `UAV-Browser.cmd` 雙擊執行（本機自建，不入庫）。
- 代理：設定 → 代理選「使用 Windows 系統代理」（如 Clash）或手填位址；`direct` 為直連。
- 常用偏好：`ui_mode`（`video`/`lite`）、`fast_engine` / `fast_connections`、`clash_mode`（`auto`/`http`/`pipe`）、`clash_controller`、`clash_timeout_ms`、`clash_auto_minutes`。

## 手機 / PWA 使用

1. 在電腦上啟動 `UAV_Browser.exe`（或 `uav-browser`），開啟「設定 → 手機 / 遠端存取」。
2. 勾選「啟用手機/遠端存取」，視需要修改埠（預設 8787）並儲存；設定頁會列出區域網路位址的配對連結（形如 `http://192.168.x.x:8787/#t=<權杖>`）。埠首次監聽時 Windows 防火牆可能詢問，只需勾選「私人網路」放行。
3. 手機與電腦在同一 Wi-Fi/區域網路，或都加入 Tailscale 後，用手機瀏覽器開啟連結即可。存取權杖儲存在 `%APPDATA%\UAV Downloader\remote_access.json` 並會在下次啟動繼續生效；瀏覽器會為本機記住權杖，之後可直接開啟位址（清除站點資料後需重新開啟配對連結；共用裝置請勿保留權杖）。
4. 想在手機上像 App 一樣安裝：需要 HTTPS（瀏覽器只允許安全內容註冊 Service Worker/PWA）。例如用 `tailscale serve` 把本機埠發布成 HTTPS，開啟 `https://<你的 Tailscale 主機名>/#t=<設定頁顯示的權杖>` 後在 Chrome 選單選「加到主畫面」（設定頁在 HTTPS 下開啟時也會直接列出目前網域的 HTTPS 配對連結）。反向代理必須保留原始 Host 標頭，否則 Origin 與 Host 不一致的 POST 會被拒絕。
5. 公網 HTTPS（例如 Cloudflare Tunnel）：把隧道指向本機 `http://127.0.0.1:8787`（或設定頁的埠），再到「設定 → 手機 / 遠端存取」的「公網 HTTPS 位址」填入隧道網域（例如 `https://uav.example.com`）並儲存；配對連結會顯示該公網位址，可直接在手機加到主畫面。不要把 8787 直接在路由器上轉送到公網；若權杖可能外洩，可點「重新產生權杖」讓所有舊連結失效。
6. 安全提示：遠端存取使用 Bearer 權杖、無 Cookie、無 CORS，拒絕跨來源 Origin，並對失敗認證依用戶端限速（觸發後回傳 `Retry-After`）；HTTPS 回應帶 HSTS。檔案選擇/開啟資料夾等桌面橋接按鈕在手機上會自動隱藏，手機使用文字輸入、URL 檔案匯入與佇列匯出下載。
7. 電腦端功能保持不變：桌面視窗仍使用隨機迴環權杖與原有版面；只有窄螢幕/觸控裝置才套用行動端樣式。

## 測試

```powershell
pip install -e ".[dev,web]"
python -m pytest -q --timeout=30
```

- 新增測試：`tests/test_web_desktop_{app,server,ui}.py`（新介面）、`tests/test_watch.py`（站內看片頁與媒體中轉）、`tests/test_web_watcher.py`（HTML Watcher 後端）、`tests/test_library.py`（庫存）、`tests/test_history.py`（觀看歷史）、`tests/test_clash.py`（Clash）、`tests/test_config_prefs_cache.py`（偏好快取）、`tests/test_web_update.py`（自動更新）、`tests/test_web_remote.py`（手機存取與 PWA）、`tests/test_windows_installer.py`（NSIS 安裝包與發布資產）。
- `tests/` 下其餘檔案為上游原有測試。

## Stars 與專案活動

<p align="center">
  <img src="./docs/assets/star-history.svg" width="100%" alt="UAV Downloader GitHub Star 歷史" />
</p>

圖表由本倉庫的 GitHub Actions（`.github/workflows/star-history.yml`）依 Star 時間戳自動產生，只記錄日期、不記錄使用者名稱，每日更新。

## 授權與說明

程式碼沿用上游 [Apache-2.0](./LICENSE)。本工具僅供合法的個人或研究用途，請遵守所在地法律與網站條款，只下載您有權保存的內容。

上游專案：[Alos21750/UAV-Downloader](https://github.com/Alos21750/UAV-Downloader) · 版本與下載見 [Releases](https://github.com/fdvecbtwdh/UAV-Downloader/releases)。
