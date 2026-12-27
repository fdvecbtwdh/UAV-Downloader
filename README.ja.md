<p align="center">
  <strong>日本語</strong> · <a href="./README.md">简体中文</a> · <a href="./README.zh-TW.md">繁體中文</a> · <a href="./README.en.md">English</a> · <a href="./MANUAL.th.md">คู่มือภาษาไทย</a>
</p>

<h1 align="center">UAV Downloader <sub>個人フォーク</sub></h1>

<p align="center">
  <a href="https://github.com/fdvecbtwdh/UAV-Downloader/releases/latest"><img alt="最新リリース" src="https://img.shields.io/github/v/release/fdvecbtwdh/UAV-Downloader?style=flat-square&label=release&color=ff5263" /></a>
  <a href="https://github.com/fdvecbtwdh/UAV-Downloader/releases"><img alt="総ダウンロード数" src="https://img.shields.io/github/downloads/fdvecbtwdh/UAV-Downloader/total?style=flat-square&label=downloads&color=2ea44f" /></a>
  <a href="https://github.com/fdvecbtwdh/UAV-Downloader"><img alt="GitHub Stars" src="https://img.shields.io/github/stars/fdvecbtwdh/UAV-Downloader?style=flat-square&logo=github&color=f5b942" /></a>
  <a href="./LICENSE"><img alt="Apache 2.0 ライセンス" src="https://img.shields.io/github/license/fdvecbtwdh/UAV-Downloader?style=flat-square" /></a>
  <a href="https://github.com/fdvecbtwdh/UAV-Downloader/pkgs/container/uav-downloader"><img alt="Docker amd64 と arm64" src="https://img.shields.io/badge/Docker-amd64%20%7C%20arm64-2496ed?style=flat-square&logo=docker&logoColor=white" /></a>
</p>

<p align="center">
  <strong><a href="https://github.com/fdvecbtwdh/UAV-Downloader/releases/latest/download/UAV_Browser_Setup.exe">インストーラー版（NSIS セットアップ）をダウンロード</a></strong>
  ·
  <strong><a href="https://github.com/fdvecbtwdh/UAV-Downloader/releases/latest/download/UAV_Browser.zip">ポータブル版 zip（Watcher 同梱、展開して UAV_Browser.exe を実行）をダウンロード</a></strong>
  ·
  <a href="https://github.com/fdvecbtwdh/UAV-Downloader/releases/latest">最新リリースを見る</a>
</p>

## 概要

このリポジトリは [Alos21750/UAV-Downloader](https://github.com/Alos21750/UAV-Downloader) の個人フォークです。変更しているのはデスクトップ UI とダウンロードの転送層だけで、サイトの取得・字幕・CLI・Docker は上流のままです。上流 Watcher の定期追跡スケジュールは同じ HTML デスクトップアプリに統合しています。

上流の主な機能：

- JableTV、MissAV、SupJav、Hanime1、Huangguo の 5 サイトから動画を取得してダウンロード。
- UAV Watcher がカテゴリーごとに新着を定期的に追跡。
- ダウンロード後に AI 字幕（`.ja.srt` / `.en.srt` / `.zh-TW.srt`）を自動生成。既定ではローカル処理で、API キーは不要。
- ヘッドレス CLI と Docker（amd64 / arm64）。

このページではフォークの変更点だけを説明します。`docs/` と `MANUAL.th.md` は上流のドキュメントのままです。

## このフォークの変更点

- **新しいデスクトップ UI（既定で有効）**：CustomTkinter の画面を、HTML/CSS/JS の単一ページを pywebview で表示する形に置き換えました。タブは閲覧・ダウンロード・ライブラリ・履歴・設定の 5 つです。従来の Tk/CustomTkinter UI と旧 `uav-watcher` コマンドは削除しました。
- **ビデオモード / 低トラフィックモード**：閲覧ページは既定で大きなカバーカードを並べ、カバーやタイトルをクリックするとアプリ内の視聴ページを開きます（下記）。項目を選ぶと下部に一括操作バーが表示されます。ヘッダーの「低トラフィックモード」で従来のコンパクトな画面に切り替えられます（`ui_mode` 設定として保存）。
- **アプリ内視聴ページ**：閲覧カードや履歴の「再生」ボタンはシステムのブラウザーを開かず、アプリ内で hanime1.me 風の詳細ページを開きます。埋め込み ArtPlayer 5.4.0 プレイヤー（MIT。Hanime1 は画質メニュー付きの複数画質 MP4、JableTV・MissAV・SupJav・Huangguo の HLS は同一オリジンのメディアリレー経由で内蔵 hls.js により再生。再生速度、PiP/Web 全画面/全画面、シークに対応）、タイトル、再生数・いいね・投稿者・日付・長さ、クリックでサイト内検索するジャンルとタグ、展開できる説明、関連動画を表示し、「戻る」「プレビュー ↗」（元サイトで開く）「ダウンロード」（元サイトのダウンロードリンクではなくアプリ内ダウンロード）を用意します。メディアリレーは現在のページで解決した再生・セグメント URL のみをプロキシし（サイトに必要な Referer/Origin/CDN 認証ヘッダーを付与）、HLS プレイリストを同一オリジンのランダムトークンパスに書き換えます。バックエンドは `src/uav_downloader/web/watch.py`、内蔵 ArtPlayer 5.4.0（MIT）と hls.js 1.7.4（Apache-2.0、`THIRD_PARTY_NOTICES.md` 参照）。
- **閲覧ページのホーム探索とサイト別フィルター**：サイトを切り替えるとまずそのサイトのホームフィードを表示します（Hanime1・JableTV・MissAV は横スクロール可能なホーム行と「もっと見る」ボタン、Huangguo/SupJav はカテゴリ一覧にフォールバック）。さらに元サイトのフィルターを再現します：Hanime1 のタイプ、検索可能な複数選択タグ、並び順、公開日、長さ。JableTV のホット時間とグループ別タグ。MissAV の検索カテゴリと並び順。既存の検索ボックス、カテゴリ、ページ送りもそのまま使えます。
- **Watcher をデスクトップアプリに統合**：従来別アプリだった `UAV_Watcher.exe` は単独配布せず、定期追跡機能を HTML UI の「Watcher」タブに移しました。5 サイト/カテゴリの選択、既定およびサイト別の保存先/基準日、MissAV のバージョン優先、自動字幕、黄果コレクション、スキャンスケジュール（時間間隔または毎日の時刻）、監視の開始/停止、今すぐチェック、リアルタイムの状態/進捗/ログに対応します。設定は従来の Watcher 状態ディレクトリ（書き込み可能な `.uav-watcher` または `%APPDATA%\UAV Downloader\watch` の `config.sqlite3` / `seen.sqlite3`（SQLite/WAL、旧 `config.json` / `seen.json` は自動取り込み））をそのまま使うため、既存のカテゴリ選択と履歴を引き継ぎます。解像度・ファイル名モード・ワーカー数・速度制限・認識品質・プロキシ・テーマ・言語は閲覧ページと共有し、設定タブで指定します。終了時は監視スレッドを安全に停止します。リリースに独立した `UAV_Watcher.exe` は含まれなくなりました。デスクトップアプリは常に `UAV_Browser.exe`（単一ファイル版または NSIS インストーラー版）です。
- **Windows インストーラー版**：各リリースではポータブル版 `UAV_Browser.zip`（onedir、展開して `UAV_Browser.exe` を実行）に加えて NSIS インストーラー `UAV_Browser_Setup.exe` も生成します。現在のユーザーの `%LOCALAPPDATA%\Programs\UAV Downloader` にインストールし（管理者権限不要、フォルダーは書き込み可能なので内蔵の自動更新で再起動後にアプリフォルダーを置き換え可能）、スタートメニューのショートカット、任意のデスクトップショートカットを作成し、「アプリと機能」にアンインストーラーを登録します。インストールされるのは同じ onedir 構成（`UAV_Browser.exe` と `_internal` フォルダー）で、設定とキューは `%APPDATA%\UAV Downloader` に保存されます。スタートメニューのショートカットまたは完了画面から起動した場合、既定の相対ダウンロードフォルダー `download` はユーザーの「ダウンロード」フォルダー下に作成されます（設定で変更可能）。Watcher の状態はアプリ隣の `.uav-watcher` に保存され、アンインストールしても個人設定・ダウンロード・Watcher の状態は保持されます。ポータブル版も展開すればそのまま実行できるので、どちらかを選んでください。
- **自動アップデート**：起動後にこのリポジトリの [GitHub Releases](https://github.com/fdvecbtwdh/UAV-Downloader/releases) をバックグラウンドで確認し、最新ビルド（タグは `auto-<N>`、実行番号はパッケージされた exe に埋め込み）があるとページ上部にバナーを表示します。設定 → 更新から手動で確認することもできます。「今すぐ更新」を押すと最新の `UAV_Browser.zip` をダウンロードし（リリースの `UAV_SHA256SUMS.txt` があれば SHA-256 を検証）、ステージングフォルダーへ展開します。その後ページに「更新をダウンロードしました。再起動でインストールが完了します」と表示され、「今すぐ再起動」を押すと外部スクリプトがアプリの終了を待ってアプリフォルダーを置き換え（ポータブル版の `.uav-watcher` 状態やユーザーファイルは保持）、新しいバージョンを起動します。置き換えに失敗した場合は旧フォルダーを復元します。インストールはパッケージ版 onedir でのみ動作し、ソースから実行した場合は新しいビルドの存在を表示するだけです。旧単一ファイル版からは一度手動で `UAV_Browser.zip` またはインストーラーに入れ替える必要があります。
- **スマホアクセスと PWA**：設定 → スマホ / リモートアクセスから、LAN/Tailscale 向けの 2 つ目の待ち受けポート（既定 8787）を有効にできます。すべての API はペアリング用ベアラートークンを必要とし、リモート待ち受けはクロスオリジンを拒否、ローカルウィンドウは従来どおりループバック限定の Host 許可リストを維持します。設定画面にはトークン付きのペアリングリンクが表示され、公開 HTTPS アドレス（Cloudflare Tunnel のホスト名など）を任意で設定するとリンクに反映されます。認証失敗はクライアント別にレート制限され `Retry-After` を返し、HTTPS 応答には HSTS を付け、設定画面からトークンを再生成できます。公衆公開は Cloudflare Tunnel などの HTTPS トンネル/リバースプロキシ経由に限り、8787 の直接ポート転送は避けてください。スマホのブラウザーで開くと、閲覧・視聴・ダウンロード・ライブラリ・履歴・Watcher・設定の同じ UI を使えます（解析・メディアリレー・ダウンロード・字幕・定期追跡は引き続き PC 上で実行され、PC の電源が切れていると使えません）。PWA manifest、Service Worker、アイコン、スマホ向けレスポンシブ/タッチレイアウト（2 列カバー、横スクロールのタブバー、大きめのタッチ操作、セーフエリア対応）を追加し、キューのダウンロード書き出しとスマホブラウザーからの URL ファイル読み込みに対応します。リモート再生は同一オリジンの HLS リレーを使い、iOS ではネイティブ HLS にフォールバックします。
- **ライブラリ**：ダウンロードフォルダー内の動画を走査し、キューとローカル索引からタイトル・サイト・解像度を補完して、不足しているカバーを自動取得します。「再生」や「フォルダーを開く」ができます。
- **履歴**：閲覧ページで開いた動画（タイトル・サイト・カバー・視聴日時）を新しい順に記録します。検索、再視聴、直接ダウンロード、履歴の消去ができます。保存先は `%APPDATA%\UAV Downloader\watch_history.sqlite3`（SQLite/WAL、最大 300 件、URL で重複排除。旧 `watch_history.json` は自動取り込み）。
- **すべて再試行**：未完了・失敗・一時停止・キャンセルの項目に加え、「ダウンロード済みだが字幕エラーあり」の項目もまとめて再試行します。
- **ネットワークエラーのヒント**：よくあるネットワークエラーの下に 1 行の対処案を表示します（例：「接続がタイムアウトしました。プロキシ（Clash など）やノードを確認してから再試行してください」）。
- **Clash ノードの疎通テスト**（設定 → Clash ノードテスト、既定で有効・設定で無効化可）：ローカルの Clash / mihomo コントローラー経由で、現在のグループの全ノード × 5 サイトの遅延を測定し、表で表示します。任意の列見出し（ノード名またはサイト列）をクリックすると遅延の昇順 ▲ / 降順 ▼ で並べ替えられます。遅延に加えて実際の到達性チェック（`clash_deep_check`、既定で有効）も行います：遅延 API は 403/404 などどの HTTP 応答も成功と数えるため、遅延段階で成功したノード/サイトのみをさらに検査します——現在のノードを切り替えたあと、残りのサイトを並列に（最大 5 並列のブラウザー風 GET、Chrome の TLS フィンガープリント、保存済み cf_clearance 上書き、ホームページがチャレンジされた場合のミラーフォールバック）短い適応タイムアウト（1.5〜3 秒）でプローブします。遅延段階で失敗したセルはそのまま保持し、再度プローブしません。Cloudflare のブロックは黄色の「ブロック」表示（HTTP ステータス/遅延はホバーで表示）になり、サイトのルールが別の Selector グループを指していてそのノードがグループに含まれる場合はそのグループも切り替えて最後に元へ戻し、強制できないルートは「未測」と表示します。テスト中の状態ポーリングはキャッシュしたノード/グループ情報を使うため、毎秒コントローラーへ問い合わせません。テスト中は現在のノード（および該当するサイトグループ）が一時的に切り替わるので、ダウンロード中は避けてください。Windows では Clash Party の名前付きパイプを自動検出し、HTTP コントローラーのアドレスとシークレットも指定できます。タイムアウト・並列数・自動テスト間隔・グループは設定にあります。
- **高速マルチコネクション転送エンジン**（既定で有効）：セグメントごとの Range プローブ、並列チャンク取得、失敗時の自動フォールバック。設定で無効化でき、ピーク接続数（4–64、既定 24）も調整できます。
- **その他**：サイトの遅延テスト、ディープリンク（`uav-browser --url`）、ライト/ダークテーマと英語/中国語 UI、まれな接続リセットの修正。

## 実行

Python 3.12 以上が必要です。Windows のウィンドウ表示には WebView2 Runtime が必要です（Windows 11 には通常入っています）。

```powershell
pip install -e ".[web]"                              # または pip install -r requirements.txt
uav-browser                                          # 既定：新しい UI（pywebview）
uav-browser --url "https://jable.tv/videos/xxxx/"    # ディープリンク：ダウンロードタブに URL を入力
uav-browser --nogui --url "..." -o D:\videos         # ヘッドレスダウンロード（上流と同じ）
```

- 設定とキューは `%APPDATA%\UAV Downloader\ui_prefs.json` に保存され、キューは `download_queue.sqlite3`（SQLite/WAL、旧 `download_queue.csv` は初回に自動取り込み、CSV は書き出し専用）。2 つの UI を同時に開かないでください。
- Windows では起動コマンドを `UAV-Browser.cmd` として保存してダブルクリックできます（ローカル用で、リポジトリには含めません）。
- プロキシ：設定 → プロキシ → 「Windows のプロキシを使用」（Clash など）を選ぶか、アドレスを手動入力します。`direct` はプロキシを使いません。
- 主な設定キー：`ui_mode`（`video`/`lite`）、`fast_engine` / `fast_connections`、`clash_mode`（`auto`/`http`/`pipe`）、`clash_controller`、`clash_timeout_ms`、`clash_auto_minutes`。

## スマホ / PWA の使い方

1. PC で `UAV_Browser.exe`（または `uav-browser`）を起動し、「設定 → スマホ / リモートアクセス」を開きます。
2. 「スマホ/リモートアクセスを有効にする」をオンにし、必要ならポート（既定 8787）を変更して保存します。設定画面に LAN アドレスのペアリングリンク（`http://192.168.x.x:8787/#t=<トークン>` の形）と、任意で設定できる公開 HTTPS アドレス（Cloudflare Tunnel のホスト名など）が表示されます。初回待ち受け時に Windows ファイアウォールが確認したら「プライベート ネットワーク」のみ許可してください。
3. スマホと PC が同じ Wi-Fi/LAN にあるか、両方 Tailscale に参加している状態で、スマホのブラウザーからペアリングリンクを開きます。アクセストークンは `%APPDATA%\UAV Downloader\remote_access.json` に保存され次回起動でも同じです。ブラウザーはそのオリジンのトークンを記憶するため、以後はアドレスを直接開けます（サイトデータを消すと再ペアリングが必要。共用端末ではトークンを残さないでください）。
4. アプリのようにインストールするには HTTPS が必要です（Service Worker/PWA はセキュアコンテキストでのみ登録されます）。`tailscale serve` などでローカルポートを HTTPS 公開し、`https://<Tailscale のホスト名>/#t=<設定画面のトークン>` を Chrome で開いて「ホーム画面に追加」を選びます（設定画面を HTTPS で開いた場合は、そのオリジンの HTTPS ペアリングリンクも表示されます）。リバースプロキシは元の Host ヘッダーを保持する必要があります。Origin と Host が異なる POST は拒否されます。
5. 公開 HTTPS（Cloudflare Tunnel など）：トンネルを `http://127.0.0.1:8787`（または設定のポート）へ向け、「設定 → スマホ / リモートアクセス」の「公開 HTTPS アドレス」にトンネルのドメイン（例：`https://uav.example.com`）を入力して保存します。ペアリングリンクにその公開 URL が表示され、ホーム画面へ追加できます。8787 をルーターで直接公開せず、Cloudflare Tunnel などの HTTPS トンネルを使い、必要なら Cloudflare Access も併用してください。トークン漏洩が疑われる場合は「トークンを再生成」で古いリンクを無効化できます。
6. セキュリティ：リモート待ち受けはベアラートークン、Cookie なし、CORS なしで、クロスオリジンの Origin を拒否し、認証失敗をクライアント別にレート制限（`Retry-After` を返却）し、HTTPS 応答に HSTS を付けます。フォルダー選択・フォルダーを開く・ローカルファイル選択などのデスクトップブリッジボタンはスマホでは自動的に非表示になり、テキスト入力・URL ファイル読み込み・キュー書き出しダウンロードを使います。
7. デスクトップの動作は変わりません：pywebview ウィンドウは従来のランダムなループバックトークンとレイアウトを使い、モバイル向けスタイルは狭い画面とタッチ端末にのみ適用されます。

## テスト

```powershell
pip install -e ".[dev,web]"
python -m pytest -q --timeout=30
```

- 追加したテスト：`tests/test_web_desktop_{app,server,ui}.py`（新 UI）、`tests/test_watch.py`（視聴ページとメディアリレー）、`tests/test_web_watcher.py`（HTML Watcher バックエンド）、`tests/test_library.py`（ライブラリ）、`tests/test_history.py`（視聴履歴）、`tests/test_clash.py`（Clash）、`tests/test_config_prefs_cache.py`（設定キャッシュ）、`tests/test_web_update.py`（自動アップデート）、`tests/test_web_remote.py`（スマホアクセスと PWA）、`tests/test_windows_installer.py`（NSIS インストーラーとリリース資産）。
- `tests/` のその他のファイルは上流の既存テストです。

## Stars とアクティビティ

<p align="center">
  <img src="./docs/assets/star-history.svg" width="100%" alt="UAV Downloader GitHub Star 履歴" />
</p>

グラフはこのリポジトリの GitHub Actions（`.github/workflows/star-history.yml`）が Star のタイムスタンプから自動生成します。日付のみを記録し、ユーザー名は含めず、毎日更新されます。

## ライセンス

コードは上流の [Apache-2.0](./LICENSE) に従います。合法的な個人利用・研究用途のみを対象とし、所在地の法律とサイトの規約に従い、保存する権利のあるコンテンツだけをダウンロードしてください。

上流プロジェクト：[Alos21750/UAV-Downloader](https://github.com/Alos21750/UAV-Downloader) · ビルドとダウンロード：[Releases](https://github.com/fdvecbtwdh/UAV-Downloader/releases)。
