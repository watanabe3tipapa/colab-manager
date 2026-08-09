# Colab Manager

Google Drive ファイル管理支援ツール。Colab ノートブック（ipywidgets リッチ UI）と Python CLI（typer + rich）の両方で利用できます。

## 機能

- ファイルツリー取得、プロパティ取得
- ファイル検索（名前 / MIME / フルテキスト / サイズ / 更新日 / 並び替え / スター）
- 重複ファイル検出（MD5）
- ダウンロード / アップロード（進捗バー付き）
- ファイル操作（移動 / コピー / 名前変更 / 削除）
- 共有管理、アクセス権限一覧
- ストレージ分析（matplotlib / plotly グラフ）
- **ドライブ容量（クォータ）表示**
- **フォルダ別使用量（du）**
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

## Colab ノートブック

`notebooks/` 配下の `.ipynb` を Google Colab で開いて実行します。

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

## 認証

- **Colab**: 実行環境を自動判別し `google.colab.auth` でブラウザ認証。
- **ローカル CLI**: `GOOGLE_CLIENT_ID` / `GOOGLE_CLIENT_SECRET` を環境変数に設定。初回はブラウザで OAuth、以降は `~/.colab-manager/token.json` から自動復元。

## テスト

```bash
pytest
```

## ランディングページ（GitHub Pages）

`docs/index.html` が GitHub Pages で公開する LP です。`.github/workflows/pages.yml` により、`main` ブランチへの push で自動デプロイされます。

### 公開手順

1. GitHub でリポジトリを新規作成し、リモートを設定
   ```bash
   git remote add origin https://github.com/<あなたのID>/colab-manager.git
   git push -u origin main
   ```
2. GitHub で **Settings → Pages** を開き、Source を **GitHub Actions** に設定
3. `https://<あなたのID>.github.io/colab-manager/` で LP が公開されます

LP の内容を編集したら `docs/index.html` を変更し、`git push` するだけです。

## ライセンス / 構成

- 共通コア: `colab/` パッケージ（CLI と Colab で共有）
- ファイル構成: `main.py`（CLI）、`notebooks/`（ノートブック）、`tests/`（pytest）