# PLAN_colab-manager

## Google Drive ファイル管理支援ツール（Colab + CLI）

### 提供する機能

#### 基本機能
- ファイルツリー取得 - フォルダ単位で再帰取得
- ファイルプロパティ取得 - 全メタデータ取得
- 重複ファイルの発見 - MD5 ハッシュベース検出

#### 拡張機能
- ファイル検索（名前、MIMEタイプ）
- ダウンロード / アップロード
- ファイル操作（移動、コピー、名前の変更、削除）
- 共有設定の管理
- ストレージ分析（matplotlib グラフ可視化）
- アクセス権限の管理
- ファイルバージョン管理（履歴の表示）
- バックアップ（特定フォルダのコピー）

### 提供するツール

#### Python CLI
- `python main.py` で全15コマンド実行可能
- `typer` による自動ヘルプ生成（`--help`）
- `rich` によるカラー出力、テーブル、ツリー表示

#### Colab ノートブック
- 機能ごとに分割された8つの `.ipynb`
- `ipywidgets` によるリッチ UI（ボタン、入力フォーム、タブ）
- ストレージ分析は `matplotlib` でグラフ表示
- ブラウザだけで完結

### 技術要件
- Google Drive API v3
- 認証: `google.colab.auth` / `google-auth-oauthlib`（環境自動判別）
- Python 3.10+
- `google-api-python-client`（Drive API）
- `typer` + `rich`（CLI）
- `ipywidgets` + `matplotlib`（Colab UI）
