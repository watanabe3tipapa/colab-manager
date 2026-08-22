# Colab Manager

Google Drive ファイル管理支援ツール（Colab ノートブック + CLI）。

ランディングページ: https://watanabe3tipapa.github.io/colab-manager/

## 概要

このリポジトリは「Colab を AI 支援なしで使いこなす」をテーマに設計されています。各ノートブック・コマンドの仕組みと意味を読み解けることを優先し、ユーザー自身がコードを理解して操作することを重視したツール群です。

主な提供物:
- Google Colab 用の解説付きノートブック（ipywidgets を使ったリッチ UI）
- ローカル実行可能な Python CLI（typer + rich）
- 共通のコア実装（colab/ パッケージ）

プロジェクトメタデータ（pyproject.toml より）: name = "colab-manager", version = "1.1.0"。

## 主要な機能（抜粋）

- ファイルツリー取得、プロパティ取得
- ファイル検索（名前 / MIME / フルテキスト / サイズ / 更新日 / 並び替え / スター）
- 重複ファイル検出（MD5）
- ダウンロード / アップロード（進捗表示）
- ファイル操作（移動 / コピー / 名前変更 / 削除）
- 共有管理、アクセス権限一覧
- ストレージ分析（matplotlib / plotly グラフ）
- ドライブ容量（クォータ）表示、フォルダ別使用量集計
- バージョン履歴・バックアップ、ファイル監視・定期バックアップ

## 始め方（確認済みの手順）

依存ライブラリは requirements.txt と pyproject.toml に記載されています。最低限のインストール手順（確認できるもの）:

```bash
pip install -r requirements.txt
```

開発用（テスト実行／編集用）:

```bash
pip install -e ".[dev]"
```

インストール後の実行例（確認済み）:
- 直接スクリプトから: `python main.py <コマンド> ...`
- pyproject.toml に console script が定義されているため、パッケージとしてインストールすると `colab-manager` コマンドが利用可能になる設定があります（pyproject.toml の [project.scripts] に `colab-manager = "main:app"` が含まれます）。

各コマンドの詳細は実行環境で `python main.py <コマンド> --help` を参照してください。

テスト:

```bash
pytest
```

## CLI の主なコマンド例

（README に記載されている既存コマンド例をそのまま掲載しています）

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

## Colab ノートブック

notebooks/ 配下の `.ipynb` を Google Colab で開いて実行します。各ノートブックは解説付きで、セットアップセルは自己完結する設計です（clone / 依存導入 / 認証を含む）。

主なノートブック（README に記載されている一覧）:

- `00_認証とセットアップ` — セットアップ + 認証
- `01_ファイルツリー` — ツリー表示
- `02_ファイル検索` — 検索 + 結果テーブル
- `03_重複ファイル検出` — MD5 重複スキャン
- `04_ストレージ分析` — matplotlib / plotly グラフ
- `05_ファイル操作` — ダウンロード/アップロード/移動/コピー/リネーム/削除
- `06_共有管理と権限` — 共有取得/追加/権限一覧
- `07_バックアップとバージョン管理` — バックアップ + バージョン履歴
- `08_クォータと容量` — 容量 / 使用量 / 空き / ゴミ箱
- `09_フォルダ別使用量` — フォルダごとの合計サイズ集計
- `10_高度な検索` — 複数フィルタを組み合わせた検索

Colab の長所・短所や使い分け（README の説明を要約）:
- Colab: ブラウザ上でのワンクリック認証、環境構築ゼロ、対話的な視覚化に向く。
- CLI: 常時/定期実行、長時間バッチ、大量ファイルの自動処理に向く。

注意点（確認済み）:
- Colab セッションは一時的（アイドル約90分、最長約12時間で切断）ため、セッションごとにセットアップセルを実行してください。
- マウントは用途によって任意（通常は API 経由で動作するため必須ではありません）。

## 認証（README に記載の内容）

- Colab: 実行環境を自動判別して `google.colab.auth` によるブラウザ認証を使用（追加設定不要）。
- ローカル CLI: `GOOGLE_CLIENT_ID` / `GOOGLE_CLIENT_SECRET` を環境変数に設定し、初回はブラウザで OAuth を行う。以降は `~/.colab-manager/token.json` から自動復元する仕組みが記載されています。

## プロジェクト構成（説明）

- 共通コア: `colab/` パッケージ（CLI と Colab で共有）
- `main.py` — CLI エントリポイント
- `notebooks/` — Colab ノートブック
- `docs/` — ランディングページ用コンテンツ
- `tests/` — pytest テスト

依存関係の主要項目は pyproject.toml に記載されています（google-api-python-client / google-auth-oauthlib / typer / rich / ipywidgets / matplotlib / plotly など）。

## 開発・保守状態

- 最終更新日時（リポジトリ情報）: 2026-08-09T23:48:45Z
- リポジトリはアーカイブされていません（archived: false）。

## ライセンス

リポジトリ内に明示的なライセンスファイル（LICENSE）は確認できません。ライセンスの有無・詳細はリポジトリのルートやパッケージメタデータを直接ご確認ください。

---

利用・導入の詳細や各コマンドの追加説明は、リポジトリ本体のドキュメント（notebooks/、docs/、コード内の docstring）や `python main.py <コマンド> --help` を参照してください。
