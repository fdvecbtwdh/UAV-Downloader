# Windows 下載與安全驗證

## 繁體中文

### 官方資產

只從本專案的 [GitHub Releases](https://github.com/fdvecbtwdh/UAV-Downloader/releases) 下載。每個目前版本只提供以下 canonical、可驗證資產：

- `UAV_Browser.zip`（便携版 onedir 压缩包：解压后运行 `UAV_Browser.exe`，含 `_internal` 目录；集成浏览、看片页与 Watcher 定时追踪）
- `UAV_Browser_Setup.exe`（NSIS 安装程序；安装同一套 onedir 程序（`UAV_Browser.exe` + `_internal`）到当前用户的 `%LOCALAPPDATA%\Programs\UAV Downloader`）
- `UAV_FFmpeg_7.1_Corresponding_Source.tar.xz`（綑綁 FFmpeg 建置的對應原始碼）
- `UAV_SHA256SUMS.txt`

AI 元件不會在每個版本重複發布。App 會在第一次實際使用對應功能時，自動從固定且已驗證的 v3.1.0 元件版本取得；正常使用者不必手動下載或解壓模型包。Release 也不再附帶 ALOS／Jable 舊檔名別名。

先用 `UAV_SHA256SUMS.txt` 核對檔案雜湊：

```powershell
Get-FileHash .\UAV_Browser.zip -Algorithm SHA256
Get-FileHash .\UAV_Browser_Setup.exe -Algorithm SHA256
```

若已安裝 GitHub CLI，也可驗證該 Release 資產是否由本專案的 GitHub Actions 產生：

```powershell
gh attestation verify .\UAV_Browser.zip `
  -R fdvecbtwdh/UAV-Downloader
gh attestation verify .\UAV_Browser_Setup.exe `
  -R fdvecbtwdh/UAV-Downloader
```

若 SSL／Proxy 攔截阻止 App 自動取得，才需要手動下載固定元件並原樣放在 EXE 旁：

- [`UAV_reazonspeech_asr_v1.zip`](https://github.com/Alos21750/UAV-Downloader/releases/download/v3.1.0/UAV_reazonspeech_asr_v1.zip)：`cf55e5485e14715beee6e0b12ca2b0998ad73ec755513e80138fa5161693c700`
- [`UAV_local_translation_v1.zip`](https://github.com/Alos21750/UAV-Downloader/releases/download/v3.1.0/UAV_local_translation_v1.zip)：`1259a2abeb5026411da39c6f3dcd69ebd70bed654ac9cfaaee0c7373867c0bb4`

兩者也可用 GitHub attestation 驗證：

```powershell

gh attestation verify .\UAV_reazonspeech_asr_v1.zip `
  -R Alos21750/UAV-Downloader

gh attestation verify .\UAV_local_translation_v1.zip `
  -R Alos21750/UAV-Downloader
```

雜湊只能證明檔案內容是否一致；GitHub attestation 只能證明建置來源。兩者都不等於防毒判定，也不能單獨證明程式安全。

### 自動更新

桌面程式啟動時會在背景查詢本專案 Release（`fdvecbtwdh/UAV-Downloader`，標籤 `auto-<建置號>`）是否有較新的建置；設定 → 更新也可手動「檢查更新」。按下「立即更新」後，程式只從該 Release 下載 `UAV_Browser.zip`，下載檔會先與同版本的 `UAV_SHA256SUMS.txt` 核對 SHA-256，再安全解壓到暫存目錄，頁面會提示「更新已下載，重啟即可完成安裝」。按下「立即重啟」後，外部 PowerShell 輔助指令碼會等待目前程式結束、備份並替換整個程式目錄（保留可攜版的 `.uav-watcher` 狀態與使用者檔案），再啟動新版本；替換失敗時會還原舊目錄。自動安裝僅在 onedir 打包版中可用；若你偏好手動驗證，仍可依上面的 `Get-FileHash`／`gh attestation verify` 步驟自行下載替換。

### 手機／遠端存取（選用）

「設定 → 手機 / 遠端存取」預設關閉。啟用後程式會在 `0.0.0.0` 上另開一個獨立於桌面視窗的 HTTP 監聽埠（預設 8787），使用儲存在 `%APPDATA%\UAV Downloader\remote_access.json` 的長期配對 Bearer 權杖；每個 `/api/*` 請求都必須帶上該權杖，沒有 Cookie、不開 CORS，並拒絕 Origin 與 Host 不符的跨來源請求。遠端監聽接受任何語法合法的 Host 標頭（以支援區域網路 IP、Tailscale IP/MagicDNS 或反向代理 HTTPS），因此請只在本機防火牆的私人網路或 Tailscale 等加密通道中開放此埠，**不要直接轉發到公網**；若需跨網路使用，請以 Tailscale Serve 等 HTTPS 通道發布。手機瀏覽器會把配對權杖記在本機站點儲存空間，以便 PWA 重新開啟；共用裝置請清除站點資料。若使用反向代理、Tailscale Serve 或 Cloudflare Tunnel 提供 HTTPS，代理必須保留原始 Host 標頭（Origin 必須與 Host 相符，否則 POST 會被拒絕）；設定頁可填寫公網 HTTPS 位址讓配對連結使用該網域，也可隨時重新產生權杖使舊連結失效。失敗認證會依用戶端限速並回傳 `Retry-After`，HTTPS 回應帶 HSTS；請只透過 HTTPS 隧道/反向代理公開，不要把 8787 直接做路由器連接埠轉送。桌面視窗本身的回環伺服器仍維持隨機啟動權杖與僅允許 localhost/127.0.0.1 Host 的檢查。

### SmartScreen 與 Defender Antivirus 不同

- SmartScreen 的「Windows 已保護您的電腦」通常是下載信譽或發行者信譽提醒。
- Defender Antivirus 若顯示威脅名稱並隔離或刪除檔案，則是防毒內容／行為偵測。

目前公開的 EXE 與 NSIS 安裝程式都尚未簽章。建置流程已改為自行編譯 PyInstaller bootloader 並明確停用 UPX，以降低常見 heuristic 誤判面；這些措施不能保證任何防毒產品永不誤判。

### Defender 隔離檔案時

請勿為了執行本工具而關閉防毒、降低全機安全設定，或建立廣泛排除項目。請依序：

1. 更新 Windows Security 的 security intelligence。
2. 在 Protection History 記下完整 threat name、偵測時間與處置。
3. 記下 Windows 版本、Defender platform／security intelligence version，以及被偵測檔案的 SHA-256。
4. 確認下載網址屬於本專案 Release，且 SHA-256 與該版 `UAV_SHA256SUMS.txt` 相同。
5. 將上述資料附在 GitHub issue；維護者才能比對正確的檔案與偵測規則。
6. 不要為了上傳而自行還原隔離檔。可使用 Windows Security 內建回報；維護者則應從官方 Release 取得位元完全相同的資產，以 software developer 身分提交至 [Microsoft Security Intelligence](https://www.microsoft.com/wdsi/filesubmission)，選擇 incorrectly detected 並保留 Submission ID。

在 Microsoft 或維護者完成判定前，不要因為檔名相同就假設遭隔離的檔案一定安全。

### 長期簽章

可信的 Authenticode 簽章能證明發行者與檔案完整性，但仍不保證 Defender 永不攔截。自簽憑證不適合公開散布；本專案後續應評估符合資格的開源專案簽章方案，或 CA 核發的 OV code-signing certificate。

---

## English

### Official assets

Download only from this project's [GitHub Releases](https://github.com/fdvecbtwdh/UAV-Downloader/releases). Each current release provides only these canonical, verifiable assets:

- `UAV_Browser.zip` (portable onedir archive: extract and run `UAV_Browser.exe` with its `_internal` folder; Browse, Watch and scheduled Watcher)
- `UAV_Browser_Setup.exe` (NSIS installer; installs the same onedir build (`UAV_Browser.exe` + `_internal`) for the current user under `%LOCALAPPDATA%\Programs\UAV Downloader`)
- `UAV_FFmpeg_7.1_Corresponding_Source.tar.xz` (corresponding source for the bundled FFmpeg build)
- `UAV_SHA256SUMS.txt`

AI components are not duplicated in each release. The app automatically fetches them from the fixed, verified v3.1.0 component release when the corresponding feature is first used; normal users do not manually download or extract a model pack. Legacy ALOS and Jable filename aliases are no longer included.

Compare the downloaded file with `UAV_SHA256SUMS.txt`:

```powershell
Get-FileHash .\UAV_Browser.zip -Algorithm SHA256
Get-FileHash .\UAV_Browser_Setup.exe -Algorithm SHA256
```

If GitHub CLI is installed, verify that the release asset was produced by this repository's GitHub Actions workflow:

```powershell
gh attestation verify .\UAV_Browser.zip `
  -R fdvecbtwdh/UAV-Downloader
gh attestation verify .\UAV_Browser_Setup.exe `
  -R fdvecbtwdh/UAV-Downloader
```

Only when SSL or proxy interception prevents the automatic fetch, download the fixed component and leave the ZIP unchanged beside the EXE:

- [`UAV_reazonspeech_asr_v1.zip`](https://github.com/Alos21750/UAV-Downloader/releases/download/v3.1.0/UAV_reazonspeech_asr_v1.zip): `cf55e5485e14715beee6e0b12ca2b0998ad73ec755513e80138fa5161693c700`
- [`UAV_local_translation_v1.zip`](https://github.com/Alos21750/UAV-Downloader/releases/download/v3.1.0/UAV_local_translation_v1.zip): `1259a2abeb5026411da39c6f3dcd69ebd70bed654ac9cfaaee0c7373867c0bb4`

GitHub attestations are also available for both fixed components:

```powershell

gh attestation verify .\UAV_reazonspeech_asr_v1.zip `
  -R Alos21750/UAV-Downloader

gh attestation verify .\UAV_local_translation_v1.zip `
  -R Alos21750/UAV-Downloader
```

A checksum proves byte identity. A GitHub attestation proves build provenance. Neither is an antivirus verdict or, by itself, proof that software is safe.

### Auto-update

On startup the desktop app checks this project's releases (`fdvecbtwdh/UAV-Downloader`, tags `auto-<build>`) in the background for a newer build; Settings → Updates also has a manual Check for updates button. Clicking Update now downloads `UAV_Browser.zip` only from that release, checks its SHA-256 against the same release's `UAV_SHA256SUMS.txt`, and extracts it to a staging folder; the page then asks for a restart. Clicking Restart now launches an external PowerShell helper that waits for the app to exit, backs up and replaces the whole application folder (keeping portable `.uav-watcher` state and user files), and starts the new version; on failure the old folder is restored. Automatic installation only works in the packaged onedir build; if you prefer to verify manually, the `Get-FileHash` and `gh attestation verify` steps above still apply.

### Phone / remote access (optional)

Settings → Phone / remote access is off by default. When enabled, the app starts a second HTTP listener on `0.0.0.0` (default port 8787), separate from the desktop window, protected by a persistent pairing bearer token in `%APPDATA%\UAV Downloader\remote_access.json`. Every `/api/*` call requires that token, no cookies are used, CORS is not enabled, and requests whose Origin does not match the Host are rejected. The remote listener accepts any syntactically valid Host header (to support LAN IPs, Tailscale IPs/MagicDNS or an HTTPS reverse proxy), so only expose it on a trusted private network or through an encrypted tunnel such as Tailscale; **do not forward the port directly to the public internet**. If you need remote access outside the LAN, publish it over HTTPS (for example with Tailscale Serve). Phone browsers remember the pairing token in local site storage so the PWA can reopen; clear site data on shared devices. If an HTTPS reverse proxy, Tailscale Serve or Cloudflare Tunnel fronts the listener, it must preserve the original Host header (Origin must match Host, otherwise POSTs are rejected). Settings accepts an optional public HTTPS address so pairing links use that hostname, and the access token can be regenerated at any time to invalidate old links. Failed authentication is rate-limited per client with `Retry-After`, and HTTPS responses carry HSTS; expose the port only through an HTTPS tunnel/reverse proxy, never a raw router port-forward to 8787. The desktop window's own loopback server keeps its random launch token and loopback-only Host allowlist.

### SmartScreen is not Defender Antivirus

- SmartScreen's “Windows protected your PC” message is generally a download or publisher reputation warning.
- Defender Antivirus quarantine or deletion with a threat name is a content or behavior detection.

The public executable and NSIS installer are currently unsigned. The build now uses a source-compiled PyInstaller bootloader and explicitly avoids UPX to reduce common heuristic surfaces. These mitigations cannot guarantee that every antivirus engine will always agree.

### If Defender quarantines the file

Do not weaken system-wide protection or create a broad exclusion just to run this tool. Instead:

1. Update Windows Security intelligence.
2. Record the complete threat name, detection time, and action from Protection History.
3. Record the Windows version, Defender platform and security intelligence versions, and the file's SHA-256.
4. Confirm that the URL is an official project release and that the SHA-256 matches that release's `UAV_SHA256SUMS.txt`.
5. Add those exact details to the GitHub issue so the maintainer can identify the affected sample and rule.
6. Do not restore a quarantined file merely to upload it. Use Windows Security's built-in reporting path when available. The maintainer should obtain the byte-identical asset from the official release, submit it as a software developer through [Microsoft Security Intelligence](https://www.microsoft.com/wdsi/filesubmission), choose the incorrectly detected category, and retain the Submission ID.

Until Microsoft or the maintainer has reviewed the exact sample, do not assume that a quarantined file is safe merely because its filename looks familiar.

### Long-term signing

Trusted Authenticode establishes publisher identity and file integrity, but still does not guarantee that Defender will never block a file. A self-signed certificate is not suitable for public distribution; the long-term path is an eligible open-source signing program or a CA-backed OV code-signing certificate.
