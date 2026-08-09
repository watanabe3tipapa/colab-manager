# Colab Manager 開発メモ

## プロジェクト概要

Google Colaboratory + Python CLI による Google Drive ファイル管理支援ツール

## 技術スタック

- **コア**: Python 3.10+
- **API**: google-api-python-client (Drive API v3)
- **認証**: google.colab.auth (Colab) / google-auth-oauthlib (ローカルCLI)
- **CLI**: typer + rich
- **Colab UI**: ipywidgets + matplotlib
- **フォーマット**: ruff

## ディレクトリ構造

```
colab-manager/
├── colab/                       # Python パッケージ（核）
│   ├── __init__.py
│   ├── auth.py                  # 認証（Colab / ローカル自動判別）
│   ├── drive_service.py         # Google Drive API 操作（全機能）
│   └── utils.py                 # フォーマット・ユーティリティ
├── notebooks/                   # Colab ノートブック群
│   ├── 00_認証とセットアップ.ipynb
│   ├── 01_ファイルツリー.ipynb
│   ├── 02_ファイル検索.ipynb
│   ├── 03_重複ファイル検出.ipynb
│   ├── 04_ストレージ分析.ipynb
│   ├── 05_ファイル操作.ipynb
│   ├── 06_共有管理と権限.ipynb
│   └── 07_バックアップとバージョン管理.ipynb
├── main.py                      # Python CLI エントリポイント（typer）
├── requirements.txt
├── pyproject.toml
└── .gitignore
```

## 実装機能

### システム機能（2026-08-10 追加）
1. **クォータ表示** - `about.get()` で総容量 / 使用量 / 空き / ゴミ箱使用量を表示（`quota`）
2. **高度な検索** - フルテキスト / サイズ範囲 / 更新日 / 並び替え / スター / ゴミ箱を絞り込み可能（`search`）
3. **フォルダ別使用量** - 直下フォルダごとの合計サイズ・ファイル数・フォルダ数を集計（`du`）

### 基本機能
1. **ファイルツリー取得** - フォルダ単位で再帰取得（`rich.Tree` / HTMLツリー）
2. **ファイルプロパティ取得** - 全メタデータ取得（`rich.Table`）
3. **重複ファイル発見** - MD5 ハッシュベース検出

### 拡張機能
- `search` - ファイル検索（名前、MIMEタイプ）
- `download` / `upload` - ファイル転送
- `move` / `copy` / `rename` / `delete` - ファイル操作
- `share` - 共有設定の取得・設定
- `storage` - ストレージ使用量分析（matplotlib グラフ可視化）
- `permissions` - アクセス権限一覧
- `versions` - ファイルバージョン履歴
- `backup` - フォルダバックアップ

### 新規追加コマンド（2026-08-10）
- `du [FOLDER_ID]` - フォルダ別使用量（サイズ降順、`--top N` で上位表示）
- `quota` - ドライブ容量と使用状況

### search の拡張オプション（2026-08-10）
- `--full-text` - フルテキスト検索（`fullText contains`）
- `--min-size` / `--max-size` - サイズ範囲（byte）
- `--after` / `--before` - 更新日フィルタ（`YYYY-MM-DD`）
- `--order-by` - 並び替え（例 `modifiedTime desc`）
- `--starred` - スター付きのみ
- （`--trashed` は `search_files` 引数で対応、CLI 未公開）

## 認証方式

### Colab（自動判別）
- `google.colab.auth.authenticate_user()`
- ブラウザポップアップで Google アカウント選択
- 同一セッション内で使い回し

### ローカルCLI（自動判別）
- OAuth 2.0 デスクトップフロー
- 初回: ブラウザ起動 → `~/.colab-manager/token.json` に保存
- 2回目以降: token.json から自動復元（期限切れは自動リフレッシュ）

## 実行方法

### Colab
1. https://colab.research.google.com を開く
2. GitHub リポジトリから notebooks/*.ipynb を開く
3. 各ノートブックのセルを順に実行

### CLI
```bash
pip install -r requirements.txt
python main.py tree
python main.py search -q "test"
python main.py duplicates
python main.py storage
python main.py download <FILE_ID> <DEST_PATH>
python main.py upload <FILE_PATH> --folder <FOLDER_ID>
python main.py move <FILE_ID> <NEW_PARENT_ID>
python main.py copy <FILE_ID> <NEW_NAME>
python main.py rename <FILE_ID> <NEW_NAME>
python main.py delete <FILE_ID> --yes
python main.py share <FILE_ID> --get
python main.py share <FILE_ID> --add <EMAIL> --role writer
python main.py permissions
python main.py versions <FILE_ID>
python main.py backup <FOLDER_ID> <NAME>
```

## 設計方針

- **共通コア**: CLI と Colab で `colab/drive_service.py` を共有
- **認証自動判別**: `colab/auth.py` が実行環境を検出して適切な認証方式を選択
- **リッチ UI**: Colab ノートブックは `ipywidgets` + `matplotlib` で直感的な操作
- **見やすい CLI**: `typer` + `rich` でカラー出力・テーブル表示

## 移行元（旧 GD Manager）

- 旧構成: Node.js CLI (Commander.js) + Next.js Web
- 問題点: コード重複（CLI/Web）、型安全性不足、テスト未実装
- 移行後: Python 統一、コード重複解消、型アノテーション完全対応

## TODO（完了済み）

- [x] エラーハンドリング強化（カスタム例外クラス） — 2026-05-13
- [x] テスト実装（pytest） — 2026-05-13
- [x] アップロード/ダウンロードの進捗バー表示 — 2026-05-13
- [x] `ipytree` によるインタラクティブツリー表示の検証 — 2026-05-13
- [x] ファイル監視機能 — 2026-05-13
- [x] 定期バックアップ機能 — 2026-05-13

## 残課題（未着手）

- なし

## 設計判断メモ

### エラーハンドリング（課題2）
- カスタム例外: `ColabManagerError` → `AuthError`, `ApiError`, `FileNotFoundError`, `PermissionDeniedError`, `ConfigError`
- 戻り値方針: エラー時は例外raise（`Optional` / `bool` 返しから変更）
  - `download_file` → 例外raise（None返し廃止）
  - `get_file_properties` → 例外raise（None返し廃止）
  - その他全メソッドも同様に統一
- main.py: `@app` コールバックでキャッチして rich エラー表示

### テスト（課題1）
- pytest + pytest-mock（Drive API を unitttest.mock で完全モック）
- テスト対象: utils（全関数）, drive_service（主要メソッド）, CLI（CliRunner）

### 進捗バー（課題3）
- CLI: rich.progress.Progress + track()
- Colab: ipywidgets.FloatProgress
- コールバック方式: `progress_callback(current: int, total: int)`

### ファイル監視（課題5）
- `drive.changes().list()` を使用
- クラス: `WatchService(start_page_token, drive)`
- CLI: `python main.py watch <FOLDER_ID> [--interval 60]`
- Colab: 07_にタブ追加

### 定期バックアップ（課題6）
- `schedule` ライブラリ使用
- Colab 非対応（セッション切れ問題）
- CLI: `python main.py schedule-backup ...`
- 設定保存: `~/.colab-manager/schedules.json`

### ipytree（課題4）
- Colab 非対応のため代替案採用
- 現行 HTML ツリー維持 + `plotly` サンバースト図をオプション追加

## 修正履歴

### 2026-05-13（大改変）
- [x] 旧 GD Manager（Node.js CLI + Next.js Web）を完全削除
- [x] Python ベースの Colab + CLI に全面移行
- [x] `colab/` パッケージ作成（auth, drive_service, utils）
- [x] `main.py` CLI（typer + rich、全15コマンド）
- [x] ノートブック8種作成（ipywidgets リッチUI）
- [x] requirements.txt / pyproject.toml 作成
- [x] 課題2: エラーハンドリング強化（`colab/exceptions.py` + 全ファイル修正）
- [x] 課題1: テスト実装（`tests/` — pytest, conftest, test_utils, test_drive_service, test_cli）
- [x] 課題3: 進捗バー実装（CLI: rich, Colab: ipywidgets）
- [x] 課題4: ipytree 検証（Colab非対応のため plotly サンバースト図を代替として追加）
- [x] 課題5: ファイル監視機能（`colab/watch_service.py` + CLI + ノートブック）
- [x] 課題6: 定期バックアップ機能（`colab/scheduler.py` + CLIコマンド）

### 2026-08-10（機能強化）
- [x] 機能A: クォータ表示（`colab/drive_service.py` の `get_drive_quota` + `main.py quota` + `notebooks/08`)
- [x] 機能D: 高度な検索（`search_files` 拡張 + `main.py search` 新オプション + `notebooks/10`)
- [x] 機能E: フォルダ別使用量（`get_directory_usage` + `main.py du` + `notebooks/09`)
- [x] `README.md` 新規作成（欠落していた `pyproject.toml` の readme 参照を解消）
- [x] `pyproject.toml` 修正（`build-backend` を `setuptools.build_meta` に、`schedule`/`plotly` を依存に追加、version 1.1.0）
- [x] テスト追加（quota / 高度検索 / フォルダ使用量 の drive_service と CLI）

### 2026-08-10（Colab 有効活用のための改修）
- [x] 00 ノートブックの clone URL 誤り（anomalyco→watanabe3tipapa）を修正、依存（plotly/pandas/schedule/typer/rich）を pip 導入に追加
- [x] 01-10 のセットアップを自己完結化：clone or `git pull` + 依存自動導入 + sys.path 設定を単一セル化（00 依存を排除）
- [x] `README.md` に「Colab をどう使い分けるか」セクション追加（用途・制約・ベストプラクティス）
- [x] `docs/index.html` に Colab 使い分けセクション（`#colab-usage`）追加
- [x] GitHub Pages で公開（`.github/workflows/pages.yml` + `docs/` による自動デプロイ）
- [x] README/LP の「公開手順」記載は削除（公開済みのため）

### 2026-08-10（テーマ：Colab を AI 支援なしで活用）
- [x] テーマを掲げる：AI にコード生成を頼るのではなく「仕組みを読み解いて自分の手で使う」設計へ
- [x] `README.md` 冒頭にテーマを明文化（自己完結セットアップ / 解説つき / ローカル検証 / 見える化）
- [x] `docs/index.html`：ヒーローバッジ・見出し・`#philosophy` セクションを追加してテーマを反映
- [x] ノートブック 01-10 の冒頭に「仕組みメモ＋出力の読み方」を各ノートブック固有で挿入（AI なしで理解できる解説）
- [x] ノートブック 00 にもテーマの注記を追加
