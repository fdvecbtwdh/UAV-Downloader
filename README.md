# UAV Downloader（个人分支）

基于 [Alos21750/UAV-Downloader](https://github.com/Alos21750/UAV-Downloader) 的个人分支。

原仓库是一个多站点视频下载器：支持 JableTV / MissAV / SupJav / Hanime1 / Huangguo 五个站点的抓取与下载，带无头 CLI、Docker/NAS 队列、定时 Watcher、AI 字幕与翻译、Windows 免安装 EXE 等。原版完整说明、下载记录与使用方法请看上游仓库：

- 上游仓库：https://github.com/Alos21750/UAV-Downloader
- 原版多语言文档（本仓库保留的上游内容）：`README.en.md` / `README.zh-CN.md` / `README.ja.md` / `docs/`

本分支只改了桌面界面与下载传输层，站点的抓取、解析、字幕、Watcher 等逻辑仍沿用上游。

## 本分支的改动

### 1. 新的桌面界面（HTML 单页 + pywebview，默认启用）

- 用内嵌 HTML/CSS/JS 的单页应用替换原来的 CustomTkinter 界面。界面由本地 `127.0.0.1` 随机端口 + 随机 token 的 HTTP 服务承载（Host/Origin 校验、禁查询串、CSP、Bearer 鉴权），桌面窗口用 pywebview（Edge WebView2）；没有 WebView2 或窗口启动失败时自动回退系统浏览器。
- `uav-browser` 现在默认打开新界面；旧 Tk 界面仍保留：`--ui tk`（或环境变量 `UAV_BROWSER_UI=tk`），新界面启动失败也会自动回退到 Tk。
- 三个标签页：
  - **浏览**：站点切换、分类、搜索、翻页、卡片网格与懒加载缩略图、单选/多选后批量加入下载。
  - **下载**：粘贴/导入/剪贴板加 URL、分辨率选择、「全部下载 / 全部暂停 / 全部取消 / 清空」、旧视频字幕、导出列表（CSV）、筛选（全部 / 进行中 / 排队中 / 失败 / 历史记录 / 已暂停）+ 搜索 + 计数、每行缩略图/进度/速度/错误，以及暂停·继续·重试·移除·打开文件夹。
  - **设置**：下载目录（含选择/打开文件夹）、分辨率、分段线程、同时下载数、高速引擎开关、峰值连接数、文件名模式/模板、限速、自动重试、最小剩余空间、完成通知、字幕模式与识别质量、界面语言、主题（跟随系统/浅色/深色）、代理（手填 / 使用 Windows 系统代理 / 清除）、Cloudflare 覆盖（host + cf_clearance + UA）。
- 支持深链：`uav-browser --url "https://..."` 会把网址预填到下载页。
- 亮/暗两套主题；界面文案支持英文与简体中文（其他界面语言回退英文）。
- 旧的 Tk 界面与 Watcher 程序未改动，仍可照旧使用。

### 2. 高速多连接下载引擎（默认开启）

- 新增下载传输层 `src/uav_downloader/sites/fast_engine.py`，设计参考了开源下载引擎的做法：Mister Download Manager 的共享连接预算与分片再切分、N_m3u8DL-RE 的大文件 HTTP Range 切割、aria2 的并发连接与工作窃取。
- 每个分片先发一个小的 `Range` 探测请求：服务器支持 Range 时，把剩余字节切成若干小块并发下载（受全局连接预算约束；先下完的连接领下一块；一直失败的分片对半再切；连接慢的让出名额）；不支持 Range 或中途出错时自动回退到原来的单请求整包方式，不会截断文件。分片解密、TS 校验、缓存续传、进度统计等仍沿用原实现。
- 可在 设置 → 下载 关闭「高速引擎」或调整「峰值连接数」（4–64，默认 24）；站点限制也会生效（如 MissAV 每视频最多 8 条连接）。
- 旧 Tk 界面同样读取这两个配置项。

### 3. 其他

- `desktop_server`：提前拒绝请求前先读掉已声明的小请求体，修复偶发的连接重置（WinError 10053）。
- Windows 打包配置 `packaging/windows/UAV_Browser.spec` 与 CI workflow 已适配新前端依赖（`pywebview` 等）。
- 本机快捷启动：仓库目录下的 `UAV-Browser.cmd`（本机路径生成，不入库）双击即可打开新界面。

## 环境与运行

要求：Python 3.12+；Windows 窗口模式需要 WebView2 Runtime（Windows 11 / 新版 Windows 10 一般已自带）。

```powershell
pip install -e ".[web]"        # 或 pip install -r requirements.txt
uav-browser                    # 默认：新界面（pywebview 窗口，失败自动开浏览器）
uav-browser --mode browser     # 强制使用系统默认浏览器
uav-browser --ui tk            # 使用旧 Tk 界面
uav-browser --url "https://jable.tv/videos/xxxx/"   # 深链：打开后预填下载页
uav-browser --nogui --url "..." -o D:\videos        # 无界面下载（同上游）
```

- 设置与队列保存在 `%APPDATA%\UAV Downloader\`，与上游 Tk 版共用 `download_queue.csv` / `ui_prefs.json`，两个界面不要同时打开。
- 代理：`direct`（直连）模式不会走系统/环境代理；需要走 Clash 等系统代理时，在 设置 → 代理 点「使用 Windows 系统代理」或手填代理地址保存。
- 高速引擎配置键：`fast_engine`（bool，默认 `true`）、`fast_connections`（4–64，默认 24）。

## 测试

```powershell
pip install -e ".[dev,web]"
python -m pytest -q --timeout=30
```

- `tests/test_web_desktop_{app,server,ui}.py`：新桌面界面的壳 / 后端 / 前端资产。
- `tests/test_fast_engine.py`：高速引擎（含本地回环 HTTP、AES-128 解密、回退路径、限速对比）。
- `tests/test_web_queue.py` 及 `tests/` 下其余文件为上游原有测试。

## 许可与说明

- 沿用上游 Apache-2.0 许可，详见 `LICENSE` 与 `THIRD_PARTY_NOTICES.md`。
- 仅用于学习与技术研究，请遵守所在地区法律法规，只下载你有权保存的内容。
- 上游项目：**Alos21750/UAV-Downloader** — https://github.com/Alos21750/UAV-Downloader
