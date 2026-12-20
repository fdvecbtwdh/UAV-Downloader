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
  <strong><a href="https://github.com/fdvecbtwdh/UAV-Downloader/releases/latest/download/UAV_Browser.exe">UAV Downloader（Watcher 同梱）をダウンロード</a></strong>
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

- **新しいデスクトップ UI（既定で有効）**：CustomTkinter の画面を、HTML/CSS/JS の単一ページを pywebview で表示する形に置き換えました。タブは閲覧・ダウンロード・ライブラリ・履歴・設定の 5 つです。従来の Tk UI も `uav-browser --ui tk` で使えます。
- **ビデオモード / 低トラフィックモード**：閲覧ページは既定で大きなカバーカードを並べ、カバーやタイトルをクリックするとアプリ内の視聴ページを開きます（下記）。項目を選ぶと下部に一括操作バーが表示されます。ヘッダーの「低トラフィックモード」で従来のコンパクトな画面に切り替えられます（`ui_mode` 設定として保存）。
- **アプリ内視聴ページ**：閲覧カードや履歴の「再生」ボタンはシステムのブラウザーを開かず、アプリ内で hanime1.me 風の詳細ページを開きます。埋め込み ArtPlayer 5.4.0 プレイヤー（MIT。Hanime1 は画質メニュー付きの複数画質 MP4、JableTV・MissAV・SupJav・Huangguo の HLS は同一オリジンのメディアリレー経由で内蔵 hls.js により再生。再生速度、PiP/Web 全画面/全画面、シークに対応）、タイトル、再生数・いいね・投稿者・日付・長さ、クリックでサイト内検索するジャンルとタグ、展開できる説明、関連動画を表示し、「戻る」「プレビュー ↗」（元サイトで開く）「ダウンロード」（元サイトのダウンロードリンクではなくアプリ内ダウンロード）を用意します。メディアリレーは現在のページで解決した再生・セグメント URL のみをプロキシし（サイトに必要な Referer/Origin/CDN 認証ヘッダーを付与）、HLS プレイリストを同一オリジンのランダムトークンパスに書き換えます。バックエンドは `src/uav_downloader/web/watch.py`、内蔵 ArtPlayer 5.4.0（MIT）と hls.js 1.7.4（Apache-2.0、`THIRD_PARTY_NOTICES.md` 参照）。
- **閲覧ページのホーム探索とサイト別フィルター**：サイトを切り替えるとまずそのサイトのホームフィードを表示します（Hanime1・JableTV・MissAV は横スクロール可能なホーム行と「もっと見る」ボタン、Huangguo/SupJav はカテゴリ一覧にフォールバック）。さらに元サイトのフィルターを再現します：Hanime1 のタイプ、検索可能な複数選択タグ、並び順、公開日、長さ。JableTV のホット時間とグループ別タグ。MissAV の検索カテゴリと並び順。既存の検索ボックス、カテゴリ、ページ送りもそのまま使えます。
- **Watcher をデスクトップアプリに統合**：従来別アプリだった `UAV_Watcher.exe` は単独配布せず、定期追跡機能を HTML UI の「Watcher」タブに移しました。5 サイト/カテゴリの選択、既定およびサイト別の保存先/基準日、MissAV のバージョン優先、自動字幕、黄果コレクション、スキャンスケジュール（時間間隔または毎日の時刻）、監視の開始/停止、今すぐチェック、リアルタイムの状態/進捗/ログに対応します。設定は従来の Watcher 状態ディレクトリ（書き込み可能な `.uav-watcher` または `%APPDATA%\UAV Downloader\watch` の `config.json` / `seen.json`）をそのまま使うため、既存のカテゴリ選択と履歴を引き継ぎます。解像度・ファイル名モード・ワーカー数・速度制限・認識品質・プロキシ・テーマ・言語は閲覧ページと共有し、設定タブで指定します。終了時は監視スレッドを安全に停止します。旧 Tk 版の `uav-watcher` コマンドはソース/互換用に残りますが、リリースは単一の `UAV_Browser.exe` のみです。
- **ライブラリ**：ダウンロードフォルダー内の動画を走査し、キューとローカル索引からタイトル・サイト・解像度を補完して、不足しているカバーを自動取得します。「再生」や「フォルダーを開く」ができます。
- **履歴**：閲覧ページで開いた動画（タイトル・サイト・カバー・視聴日時）を新しい順に記録します。検索、再視聴、直接ダウンロード、履歴の消去ができます。保存先は `%APPDATA%\UAV Downloader\watch_history.json`（最大 300 件、URL で重複排除）。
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
uav-browser --ui tk                                  # 従来の Tk UI
uav-browser --url "https://jable.tv/videos/xxxx/"    # ディープリンク：ダウンロードタブに URL を入力
uav-browser --nogui --url "..." -o D:\videos         # ヘッドレスダウンロード（上流と同じ）
```

- 設定とキューは `%APPDATA%\UAV Downloader\` に保存され、上流と共通です（`download_queue.csv` / `ui_prefs.json`）。2 つの UI を同時に開かないでください。
- Windows では起動コマンドを `UAV-Browser.cmd` として保存してダブルクリックできます（ローカル用で、リポジトリには含めません）。
- プロキシ：設定 → プロキシ → 「Windows のプロキシを使用」（Clash など）を選ぶか、アドレスを手動入力します。`direct` はプロキシを使いません。
- 主な設定キー：`ui_mode`（`video`/`lite`）、`fast_engine` / `fast_connections`、`clash_mode`（`auto`/`http`/`pipe`）、`clash_controller`、`clash_timeout_ms`、`clash_auto_minutes`。

## テスト

```powershell
pip install -e ".[dev,web]"
python -m pytest -q --timeout=30
```

- 追加したテスト：`tests/test_web_desktop_{app,server,ui}.py`（新 UI）、`tests/test_watch.py`（視聴ページとメディアリレー）、`tests/test_web_watcher.py`（HTML Watcher バックエンド）、`tests/test_library.py`（ライブラリ）、`tests/test_history.py`（視聴履歴）、`tests/test_clash.py`（Clash）、`tests/test_config_prefs_cache.py`（設定キャッシュ）。
- `tests/` のその他のファイルは上流の既存テストです。

## Stars とアクティビティ

<p align="center">
  <img src="./docs/assets/star-history.svg" width="100%" alt="UAV Downloader GitHub Star 履歴" />
</p>

グラフはこのリポジトリの GitHub Actions（`.github/workflows/star-history.yml`）が Star のタイムスタンプから自動生成します。日付のみを記録し、ユーザー名は含めず、毎日更新されます。

## ライセンス

コードは上流の [Apache-2.0](./LICENSE) に従います。合法的な個人利用・研究用途のみを対象とし、所在地の法律とサイトの規約に従い、保存する権利のあるコンテンツだけをダウンロードしてください。

上流プロジェクト：[Alos21750/UAV-Downloader](https://github.com/Alos21750/UAV-Downloader) · ビルドとダウンロード：[Releases](https://github.com/fdvecbtwdh/UAV-Downloader/releases)。
