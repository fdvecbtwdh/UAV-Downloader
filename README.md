<p align="center">
  <strong>简体中文</strong> · <a href="./README.zh-TW.md">繁體中文</a> · <a href="./README.en.md">English</a> · <a href="./README.ja.md">日本語</a> · <a href="./MANUAL.th.md">คู่มือภาษาไทย</a>
</p>

<h1 align="center">UAV Downloader <sub>个人分支</sub></h1>

<p align="center">
  <a href="https://github.com/fdvecbtwdh/UAV-Downloader/releases/latest"><img alt="最新版本" src="https://img.shields.io/github/v/release/fdvecbtwdh/UAV-Downloader?style=flat-square&label=release&color=ff5263" /></a>
  <a href="https://github.com/fdvecbtwdh/UAV-Downloader/releases"><img alt="总下载量" src="https://img.shields.io/github/downloads/fdvecbtwdh/UAV-Downloader/total?style=flat-square&label=downloads&color=2ea44f" /></a>
  <a href="https://github.com/fdvecbtwdh/UAV-Downloader"><img alt="GitHub Stars" src="https://img.shields.io/github/stars/fdvecbtwdh/UAV-Downloader?style=flat-square&logo=github&color=f5b942" /></a>
  <a href="./LICENSE"><img alt="Apache 2.0 许可证" src="https://img.shields.io/github/license/fdvecbtwdh/UAV-Downloader?style=flat-square" /></a>
  <a href="https://github.com/fdvecbtwdh/UAV-Downloader/pkgs/container/uav-downloader"><img alt="Docker amd64 和 arm64" src="https://img.shields.io/badge/Docker-amd64%20%7C%20arm64-2496ed?style=flat-square&logo=docker&logoColor=white" /></a>
</p>

<p align="center">
  <strong><a href="https://github.com/fdvecbtwdh/UAV-Downloader/releases/latest/download/UAV_Browser_Setup.exe">下载安装版（NSIS 安装向导）</a></strong>
  ·
  <strong><a href="https://github.com/fdvecbtwdh/UAV-Downloader/releases/latest/download/UAV_Browser.zip">下载便携版 zip（含 Watcher，解压后运行 UAV_Browser.exe）</a></strong>
  ·
  <a href="https://github.com/fdvecbtwdh/UAV-Downloader/releases/latest">查看最新版本</a>
</p>

## 简介

本仓库是 [Alos21750/UAV-Downloader](https://github.com/Alos21750/UAV-Downloader) 的个人分支，只改桌面界面和下载传输层；站点抓取、字幕、CLI、Docker 等沿用上游，并把上游 Watcher 的定时追踪调度合并进同一个 HTML 桌面程序。

上游的主要功能：

- 抓取并下载 JableTV、MissAV、SupJav、Hanime1、Huangguo 五个站点的视频。
- UAV Watcher 按分类定时追踪新片。
- 下载完成后自动生成 AI 字幕（`.ja.srt` / `.en.srt` / `.zh-TW.srt`），默认在本机识别，无需 API Key。
- 无头 CLI 与 Docker（amd64 / arm64）。

本页只说明本分支的改动；`docs/` 与 `MANUAL.th.md` 保留上游原版文档。

## 本分支的改动

- **新的桌面界面（默认启用）**：用内嵌 HTML/CSS/JS 的 pywebview 单页替换原来的 CustomTkinter 界面，分浏览、下载、库存、历史、设置五个标签页；旧的 Tk/CustomTkinter 界面与旧 `uav-watcher` 命令已移除。
- **视频模式 / 低流量模式**：浏览页默认大封面卡片，点封面或标题在应用内打开看片页（见下），勾选后底部浮出批量操作条；顶栏「低流量模式」可切回原来的紧凑界面（偏好 `ui_mode`，持久化保存）。
- **站内看片页**：点浏览卡片或历史记录的「观看」不再跳转系统浏览器，而是在应用内打开仿 hanime1.me 风格的详情页：内嵌 ArtPlayer 5.4.0 播放器（MIT；Hanime1 多清晰度 MP4 可在画质菜单切换，JableTV、MissAV、SupJav、Huangguo 的 HLS 经同源媒体中转由内置 hls.js 播放，均支持倍速、画中画/网页全屏/全屏与拖动进度）、标题、播放量/点赞/上传者/日期/时长、可点击搜索的类型与标签、可展开简介以及相关推荐；提供「返回」「预览 ↗」（在源站打开）和「下载」（原站的下载链接已替换为应用内下载按钮）。媒体中转只代理本次解析出的播放与分片地址（带上站点所需的 Referer/Origin/CDN 鉴权头），HLS 播放列表会改写成同源随机令牌路径；配套后端为 `src/uav_downloader/web/watch.py`，内置 ArtPlayer 5.4.0（MIT）与 hls.js 1.7.4（Apache-2.0，见 `THIRD_PARTY_NOTICES.md`）。
- **浏览页首页探索与站点筛选**：切换站点时先展示站点首页的探索内容（Hanime1、JableTV、MissAV 的首页推荐行，可横向滚动并「查看全部」；Huangguo/SupJav 回退到分类列表），并按照原站提供筛选：Hanime1 的类型、可搜索多选标签、排序方式、发布日期与时长；JableTV 的热门时间与分组标签；MissAV 的搜索分类与排序；同时保留搜索框、分类与分页。
- **Watcher 合并进桌面程序**：原来单独的 `UAV_Watcher.exe` 不再作为独立软件发布，定时追踪功能迁入浏览器界面的「追踪」标签页：选择五个站点/分类、默认与站点单独的保存目录/基准日期、MissAV 版本偏好、自动字幕、黄果合集、扫描计划（间隔小时或每日定时）、开始/停止监控、立即检查、实时状态/进度与日志；继续使用原来的 Watcher 状态目录（可写的 `.uav-watcher` 或 `%APPDATA%\UAV Downloader\watch` 中的 `config.sqlite3` / `seen.sqlite3`（SQLite/WAL，旧的 `config.json` / `seen.json` 首次运行自动导入）），已配置的分类和记录会自动继承；清晰度/文件名/线程/限速/识别质量/代理/主题/语言与浏览页共用设置页；程序退出时会安全停止监控线程。发布包不再包含独立的 `UAV_Watcher.exe`；桌面程序始终是 `UAV_Browser.exe`（以单文件便携版或 NSIS 安装版提供）。
- **Windows 安装版**：每次发布除便携版 `UAV_Browser.zip`（onedir，解压后运行 `UAV_Browser.exe`）外，还会生成 NSIS 安装程序 `UAV_Browser_Setup.exe`。默认安装到当前用户的 `%LOCALAPPDATA%\Programs\UAV Downloader`（无需管理员权限，目录可写，内置自动更新可在重启后替换程序目录），创建开始菜单快捷方式、可选桌面快捷方式，并在「应用和功能」中注册卸载程序；安装的是同一套 onedir 程序（`UAV_Browser.exe` 与 `_internal` 目录），设置与队列继续保存在 `%APPDATA%\UAV Downloader`。从开始菜单或安装完成页启动时，默认的相对下载目录 `download` 位于当前用户的「下载」文件夹下（可在设置中修改）；Watcher 状态仍保存在程序目录的 `.uav-watcher`，卸载时保留个人设置、下载与 Watcher 状态。便携版可直接运行，两者二选一即可。
- **自动更新**：启动后在后台检查本仓库 [GitHub Releases](https://github.com/fdvecbtwdh/UAV-Downloader/releases) 的最新构建（发布标签 `auto-<N>`，打包时会把构建号写入程序）；有新版本时页面顶部弹出提示，也可在「设置 → 更新」手动检查。点击「立即更新」会下载最新 `UAV_Browser.zip`（发布中带有 `UAV_SHA256SUMS.txt` 时先校验 SHA-256）并解压到暂存目录；随后页面提示「更新已下载，重启即可完成安装」。点击「立即重启」后，外部脚本会等程序退出，替换程序目录（保留便携版 `.uav-watcher` 状态与用户文件）并启动新版本；替换失败会还原旧目录。自动安装仅在 onedir 打包版中可用，源码运行只会提示有新版本；旧的单文件版需要手动下载一次 `UAV_Browser.zip` 或安装器切换到 onedir 版。
- **手机访问与 PWA**：设置 → 手机 / 远程访问 可启用第二个局域网/Tailscale 监听端口（默认 8787），全部 API 都要求配对访问令牌，远端监听同样拒绝跨源请求，本地窗口监听仍只接受回环 Host；设置页显示带令牌的配对链接与令牌。可填写公网 HTTPS 地址（如 Cloudflare Tunnel 提供的域名），配对链接会改用该地址。失败认证按客户端限速并返回 `Retry-After`，响应带 HSTS，并可在设置页重新生成访问令牌；公网场景建议只通过 Cloudflare Tunnel/HTTPS 反向代理暴露，不要把 8787 直接做端口映射。手机浏览器打开链接即可使用同一套浏览、看片、下载、库存、历史、Watcher 与设置界面（解析、媒体中转、下载、字幕与定时追踪仍由电脑执行，电脑关机后不可用）。界面新增 PWA manifest、Service Worker、图标与手机响应式/触摸布局（两列封面、可横向滚动的标签栏、更大的触控按钮与安全区适配），支持导出队列下载与在手机浏览器选择 URL 文件导入，远程控制台播放使用同源 HLS 中转并在 iOS 上回退原生 HLS。
- **库存**：扫描下载目录里的视频，用队列与本地索引补全标题、站点、分辨率，自动补齐缺失封面，可「播放」或「打开文件夹」。
- **历史**：记录你在浏览页打开过的视频（标题、站点、封面、观看时间），按最近观看排序，可搜索、重新观看、直接下载或清空；保存在 `%APPDATA%\UAV Downloader\watch_history.sqlite3`（SQLite/WAL，最多 300 条，按网址去重；旧的 `watch_history.json` 会自动导入）。
- **全部重试**：一键重排未完成、失败、暂停、取消，以及「已下载但带字幕失败」的条目。
- **网络错误提示**：常见网络报错下方附一行处理建议，例如「连接超时，请尝试检查代理（如 Clash）或切换节点后重试」。
- **Clash 节点可用性测试**（设置 → Clash 节点测试，默认启用，可在设置里关闭）：经本地 Clash / mihomo 控制器，测出当前分组所有节点 × 五个站点的延迟并表格展示；点击任意表头（节点名或站点列）可按延迟升序 ▲ / 降序 ▼ 排序。除了延迟还做实际连通性检测（`clash_deep_check`，默认开启）：延迟接口会把 403/404 等任何 HTTP 响应都算成功，因此只对延迟阶段通过的节点/站点继续做深度检测——切换当前节点后，其余站点并行探测（最多 5 个并发，浏览器式 GET + Chrome TLS 指纹，自动应用已保存的 cf_clearance 覆盖，主站被 Cloudflare 拦截时回退到站点镜像），使用按延迟自适应的短超时（1.5–3 秒）；延迟阶段已失败的格子直接保留，不重复探测。Cloudflare 拦截标为黄字「被拦截」（悬停看 HTTP 状态/延迟）；若某站点规则指向另一个 Selector 分组且该节点在分组内，会一并切换并在结束后恢复，无法强制节点走的规则分组标为「未测」。测试期间状态轮询使用缓存的节点/分组信息，不再每秒查询控制器。测试期间会短暂切换当前节点（及匹配的站点分组），正在下载时请避开。默认自动发现 Clash Party 命名管道，也可填 HTTP 控制器地址与密钥；超时、并发、自动测试间隔、分组等参数都在设置里。
- **高速多连接下载引擎**（默认开启）：分片 Range 探测、并发小块下载、失败回退；可在设置里关闭或调整峰值连接数（4–64，默认 24）。
- **其他**：站点延迟测速、深链（`uav-browser --url`）、明暗主题与中英文界面、修复偶发连接重置。

## 运行

要求 Python 3.12+；Windows 窗口模式需要 WebView2 Runtime（Windows 11 一般自带）。

```powershell
pip install -e ".[web]"                              # 或 pip install -r requirements.txt
uav-browser                                          # 默认：新界面（pywebview）
uav-browser --url "https://jable.tv/videos/xxxx/"    # 深链：打开后预填下载页
uav-browser --nogui --url "..." -o D:\videos         # 无界面下载（同上游）
```

- 设置与队列保存在 `%APPDATA%\UAV Downloader\`，队列存于 `download_queue.sqlite3`（SQLite/WAL，旧的 `download_queue.csv` 首次运行自动导入；CSV 仅作导出格式），设置偏好仍在 `ui_prefs.json`。
- 本机可以把启动命令存成 `UAV-Browser.cmd` 双击运行（本机自建，不入库）。
- 代理：设置 → 代理选「使用 Windows 系统代理」（如 Clash）或手填地址；`direct` 为直连。
- 常用偏好：`ui_mode`（`video`/`lite`）、`fast_engine` / `fast_connections`、`clash_mode`（`auto`/`http`/`pipe`）、`clash_controller`、`clash_timeout_ms`、`clash_auto_minutes`、`clash_enabled` / `clash_deep_check`（默认 `true`）。

## 手机 / PWA 使用

1. 在电脑上启动 `UAV_Browser.exe`（或 `uav-browser`），打开「设置 → 手机 / 远程访问」。
2. 勾选「启用手机/远程访问」，按需修改端口（默认 8787）并保存；设置页会列出局域网地址的配对链接（形如 `http://192.168.x.x:8787/#t=<令牌>`）。端口首次监听时 Windows 防火墙可能询问，只需勾选「专用网络」放行。
3. 手机与电脑在同一 Wi-Fi/局域网，或都加入 Tailscale 后，用手机浏览器打开配对链接即可。访问令牌保存在 `%APPDATA%\UAV Downloader\remote_access.json` 并会在下次启动继续生效；浏览器会为本机记住令牌，之后可直接打开地址（清除站点数据后需重新打开配对链接；共用设备请勿保留令牌）。
4. 想在手机上像 App 一样安装：需要 HTTPS（浏览器只允许安全上下文注册 Service Worker/PWA）。例如用 `tailscale serve` 把本机端口发布成 HTTPS，打开 `https://<你的 Tailscale 主机名>/#t=<设置页显示的令牌>` 后在 Chrome 菜单选「添加到主屏幕」（设置页在 HTTPS 下打开时也会直接列出当前域名的 HTTPS 配对链接）。反向代理必须保留原始 Host 请求头，否则 Origin 与 Host 不一致的 POST 会被拒绝。
5. 公网 HTTPS（如 Cloudflare Tunnel）：把隧道指向本机 `http://127.0.0.1:8787`（或设置页中的端口），然后在「设置 → 手机 / 远程访问」的「公网 HTTPS 地址」填入隧道域名（例如 `https://uav.example.com`）并保存；配对链接会显示该公网地址，可直接在手机添加到主屏幕。不要把 8787 在路由器上直接端口映射到公网；建议用 Cloudflare Tunnel 等 HTTPS 隧道，按需再叠加 Cloudflare Access。若令牌可能泄露，点「重新生成令牌」使旧链接全部失效。
6. 安全提示：远程访问使用 Bearer 令牌、无 Cookie、无 CORS，拒绝跨源 Origin，并对失败认证按客户端限速（触发后返回 `Retry-After`）；HTTPS 响应带 HSTS。文件选择/打开文件夹等桌面桥接按钮在手机上会自动隐藏，手机使用文本输入、URL 文件导入与队列导出下载。
7. 电脑端功能保持不变：桌面窗口仍使用随机回环令牌与原有布局；只有窄屏/触屏设备才应用移动端样式。

## 测试

```powershell
pip install -e ".[dev,web]"
python -m pytest -q --timeout=30
```

- 新增测试：`tests/test_web_desktop_{app,server,ui}.py`（新界面）、`tests/test_watch.py`（站内看片页与媒体中转）、`tests/test_web_watcher.py`（HTML Watcher 后端）、`tests/test_library.py`（库存）、`tests/test_history.py`（观看历史）、`tests/test_clash.py`（Clash）、`tests/test_config_prefs_cache.py`（偏好缓存）、`tests/test_web_update.py`（自动更新）、`tests/test_web_remote.py`（手机访问与 PWA）、`tests/test_windows_installer.py`（NSIS 安装包与发布资产）。
- `tests/` 下其余文件为上游原有测试。

## Stars 与项目活动

<p align="center">
  <img src="./docs/assets/star-history.svg" width="100%" alt="UAV Downloader GitHub Star 历史" />
</p>

图表由本仓库的 GitHub Actions（`.github/workflows/star-history.yml`）按 Star 时间戳自动生成，只记录日期、不记录用户名，每日更新。

## 许可证与说明

代码沿用上游 [Apache-2.0](./LICENSE)。本工具仅供合法的个人或研究用途，请遵守所在地法律与网站条款，只下载您有权保存的内容。

上游项目：[Alos21750/UAV-Downloader](https://github.com/Alos21750/UAV-Downloader) · 版本与下载见 [Releases](https://github.com/fdvecbtwdh/UAV-Downloader/releases)。
