# Colab Manager

> ## 🎯 テーマ：Colab を AI 支援なしで使いこなす
> **このツールは「AI にコードを生成してもらう」前提では作られていません。**
> 各ノートブック・コマンドの**仕組みと意味を読み解けること**を最優先に設計しています。
> AI に投げる前に、**自分の手で理解して実行する** — 装着ではなく、運用スキルを育てるための道具です。

Google Drive ファイル管理支援ツール。Colab ノートブック（ipywidgets リッチ UI）と Python CLI（typer + rich）の両方で利用できます。

**ランディングページ**: https://watanabe3tipapa.github.io/colab-manager/

## このテーマが何を意味するか

- **自己完結のセットアップ** — どのノートブックも「開いて実行するだけ」。clone / 依存導入 / 認証を自動化し、外部環境や AI の助けを必要としません。
- **解説つきのノートブック** — 各セルが「何を・なぜ・どう読むか」を言葉で説明します。コードを読んで理解できるからこそ、AI に頼らず使えます。
- **ローカルで検証できる** — `pytest` と `main.py --help` だけで動く仕組みを保ち、実行前にコマンドの意味を自分で確認できます。
- **見える化で確認** — クォータ・ストレージ・フォルダ使用量をグラフ化し、結果を数字だけでなく「目で」検証。理解の裏付けになります。

> **使い方**: まず `docs/` の LP か本 README で全体像を掴み、`notebooks/` の解説を読みながら自分の Drive で実行してください。分からない用語は各ノートブックの「仕組みメモ」に要点を集約しています。

## 機能

- ファイルツリー取得、プロパティ取得
- ファイル検索（名前 / MIME / フルテキスト / サイズ / 更新日 / 並び替え / スター）
- 重複ファイル検出（MD5）
- ダウンロード / アップロード（進捗バー付き）
- ファイル操作（移動 / コピー / 名前変更 / 削除）
- 共有管理、アクセス権限一覧
- ストレージ分析（matplotlib / plotly グラフ）
- ドライブ容量（クォータ）表示
- フォルダ別使用量（du）
- バージョン履歴、バックアップ
- ファイル監視、定期バックアップ

## インストール

```bash
pip install -r requirements.txt
```

開発用（テスト）:

```bash
pip install -e ".[dev]"
```

## CLI 使用法

```bash
# 基本
python main.py tree [--folder <ID>] [--depth 5]
python main.py properties <FILE_ID>
python main.py search -q "test" [--full-text] [--min-size 1000] [--max-size 1048576] [--after 2026-01-01] [--before 2026-06-01] [--order-by "modifiedTime desc"] [--starred]

# 重複
python main.py duplicates

# 転送
python main.py download <FILE_ID> <DEST_PATH>
python main.py upload <FILE_PATH> [--folder <FOLDER_ID>]

# 操作
python main.py move <FILE_ID> <NEW_PARENT_ID>
python main.py copy <FILE_ID> <NEW_NAME>
python main.py rename <FILE_ID> <NEW_NAME>
python main.py delete <FILE_ID> [--yes]

# 共有 / 権限
python main.py share <FILE_ID> [--get | --add <EMAIL> --role writer]
python main.py permissions

# 容量・分析
python main.py quota
python main.py du [FOLDER_ID] [--top 20]
python main.py storage

# バージョン / バックアップ
python main.py versions <FILE_ID>
python main.py backup <FOLDER_ID> <NAME>

# 監視 / 定期バックアップ
python main.py watch [FOLDER_ID] [--interval 60] [--max-polls 10]
python main.py schedule-backup <FOLDER_ID> <NAME> [--interval daily]
python main.py list-schedules
python main.py cancel-schedule <JOB_ID>
```

各コマンドの詳細は `python main.py <コマンド> --help` で確認できます。

## Colab ノートブック

`notebooks/` 配下の `.ipynb` を Google Colab で開いて実行します。

各ノートブックの**セットアップセルは自己完結**しています。Colab では single click で
`git clone` + 依存インストール + 認証まで自動実行されるため、初回は `00` → 目的のノートブックの順で進めます。

```bash
# Colab にノートブックを読み込む（Gist ではなく GitHub から直接）
# 例: https://colab.research.google.com/github/watanabe3tipapa/colab-manager/blob/main/notebooks/04_ストレージ分析.ipynb
```

| ノートブック | 内容 |
|--------------|------|
| `00_認証とセットアップ` | セットアップ + 認証 |
| `01_ファイルツリー` | ツリー表示 |
| `02_ファイル検索` | 検索 + 結果テーブル |
| `03_重複ファイル検出` | MD5 重複スキャン |
| `04_ストレージ分析` | matplotlib / plotly グラフ |
| `05_ファイル操作` | DL / UL / Move / Copy / Rename / Delete |
| `06_共有管理と権限` | 共有取得 / 追加 / 権限一覧 |
| `07_バックアップとバージョン管理` | バックアップ + バージョン履歴 |
| `08_クォータと容量` | 容量 / 使用量 / 空き / ゴミ箱 |
| `09_フォルダ別使用量` | フォルダごとの合計サイズ集計 |
| `10_高度な検索` | 複数フィルタを組み合わせた検索 |

## Colab をどう使い分けるべきか

Colab と CLI は同じ `colab/` コアを共有しますが、**向き不向きが異なります**。目的に応じて使い分けるのがポイントです。

### Colab が向く用途（ブラウザ完結・対話型・視覚化）

- Google アカウントでの**ワンクリック認証**（CLI のような OAuth 設定不要）
- **環境構築ゼロ**：セットアップセルが clone + 依存インストールを自動実行
- ツリー / 検索 / 重複検出などの**対話的操作**
- **グラフ即時表示**（ストレージ分析・フォルダ使用量は matplotlib / plotly で視覚化）
- 端末を選ばない（ブラウザがあればスマホ・共用 PC でも実行可能）

```text
Colab = 「今すぐ・さっと・見ながら操作する」
```

### CLI が向く用途（常時・定期・長時間・自動化）

- `watch`（ファイル監視）や `schedule-backup`（定期バックアップ）のような**常時/定期実行**
- 大量ファイルの一括処理など**長時間のバッチ**
- シェルスクリプト / cron / CI での**自動化連携**

```text
CLI = 「コマンドで・繰り返し・自動化する」
```

### Colab を有効活用する際の注意点

- **セッションは一時的**：アイドル約90分・最長12時間で切断。`/tmp` に clone したパッケージは保持されないため、**セッション毎にセットアップセルを実行**してください（自己完結セットアップで自動復元されます）。
- **変更の反映には再実行**：セットアップセルは起動時に `git pull` を実行するため、リポジトリを更新すると次回実行で最新版が読み込まれます。
- **マウントは用途次第**：Drive 上の既存パスに直接書き込みたい場合は `from google.colab import drive; drive.mount('/content/drive')` で接続できます（本ツールは API 経由で動くため、通常はマウント不要です）。

## 認証

- **Colab**: 実行環境を自動判別し `google.colab.auth` でブラウザ認証（追加設定不要）。
- **ローカル CLI**: `GOOGLE_CLIENT_ID` / `GOOGLE_CLIENT_SECRET` を環境変数に設定。初回はブラウザで OAuth、以降は `~/.colab-manager/token.json` から自動復元。

## テスト

```bash
pytest
```

## CLIの入力検証と安全な使い方

CLIは、実行前に危険または矛盾した指定を検証します。検索ではサイズ範囲の逆転と不正な日付形式を拒否し、ファイルツリーの深さは1〜50、サイズ指定は0以上に制限しています。共有設定では `reader`、`commenter`、`writer` のみを受け付け、`--get` または `--add` の指定を必須としています。定期バックアップの間隔も `hourly`、`daily`、`weekly`、`monthly` に限定されます。

```bash
python main.py search --after 2026-01-01 --min-size 1024 --max-size 1048576
python main.py share FILE_ID --add user@example.com --role reader
python main.py schedule-backup FOLDER_ID backup-name --interval daily
```

GitHub Actionsでは、プッシュおよびプルリクエスト時にPython 3.11・3.12の両方で `pytest` を実行します。認証情報を必要とするGoogle Driveの実処理はテストから分離されているため、CIに秘密情報を登録せずに回帰検証できます。

## 構成

- 共通コア: `colab/` パッケージ（CLI と Colab で共有）
- `main.py` — CLI エントリポイント
- `notebooks/` — Colab ノートブック
- `docs/` — ランディングページ
- `tests/` — pytest