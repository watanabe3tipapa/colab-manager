from datetime import date
from typing import Optional

import typer
from rich.console import Console
from rich.progress import BarColumn, Progress, TextColumn
from rich.table import Table
from rich.tree import Tree
from rich import print as rprint

from colab.auth import authenticate
from colab.drive_service import DriveService
from colab.exceptions import ColabManagerError
from colab.scheduler import BackupScheduler
from colab.utils import format_bytes, get_file_icon
from colab.watch_service import WatchService

app = typer.Typer(
    name="colab-manager",
    help="Google Drive ファイル管理ツール (Colab + CLI)",
    pretty_exceptions_show_locals=False,
)
console = Console()


VALID_SHARE_ROLES = {"reader", "commenter", "writer"}
VALID_BACKUP_INTERVALS = {"hourly", "daily", "weekly", "monthly"}


def _date_option(value: Optional[str], label: str) -> Optional[str]:
    if value is None:
        return None
    try:
        return date.fromisoformat(value).isoformat()
    except ValueError as exc:
        raise typer.BadParameter(f"{label} は YYYY-MM-DD 形式で指定してください") from exc


def _validate_share_role(value: str) -> str:
    if value not in VALID_SHARE_ROLES:
        choices = ", ".join(sorted(VALID_SHARE_ROLES))
        raise typer.BadParameter(f"権限は {choices} のいずれかで指定してください")
    return value


def _validate_interval(value: str) -> str:
    if value not in VALID_BACKUP_INTERVALS:
        choices = ", ".join(sorted(VALID_BACKUP_INTERVALS))
        raise typer.BadParameter(f"間隔は {choices} のいずれかで指定してください")
    return value


@app.callback()
def main_callback():
    pass


def _get_service() -> DriveService:
    credentials = authenticate()
    return DriveService(credentials)


@app.command()
def tree(
    folder: str = typer.Option("root", "--folder", "-f", help="フォルダID"),
    depth: int = typer.Option(5, "--depth", "-d", min=1, max=50, help="深さ (1-50)"),
):
    """ファイルツリーを取得"""
    drive = _get_service()
    files = drive.get_file_tree(folder, depth)

    def build_rich_tree(nodes, parent_tree):
        for node in nodes:
            icon = get_file_icon(node.mime_type)
            label = f"{icon} {node.name}"
            if node.size is not None and node.mime_type != "application/vnd.google-apps.folder":
                label += f"  ({format_bytes(node.size)})"
            branch = parent_tree.add(label)
            if node.children:
                build_rich_tree(node.children, branch)

    tree_root = Tree(f"📂 ファイルツリー (最深:{depth})")
    build_rich_tree(files, tree_root)
    console.print(tree_root)


@app.command()
def properties(
    file_id: str = typer.Argument(..., help="ファイルID"),
):
    """ファイルのプロパティを取得"""
    drive = _get_service()
    props = drive.get_file_properties(file_id)

    table = Table(title="ファイルプロパティ")
    table.add_column("項目", style="cyan")
    table.add_column("値")
    table.add_row("ID", props.id)
    table.add_row("名前", props.name)
    table.add_row("MIMEタイプ", props.mime_type)
    table.add_row("サイズ", format_bytes(props.size))
    table.add_row("作成日", props.created_time)
    table.add_row("更新日", props.modified_time)
    table.add_row("MD5", props.md5_checksum or "N/A")
    console.print(table)


@app.command()
def search(
    query: str = typer.Option("", "--query", "-q", help="検索クエリ"),
    type: str = typer.Option("", "--type", "-t", help="MIMEタイプ"),
    full_text: bool = typer.Option(False, "--full-text", help="フルテキスト検索"),
    min_size: Optional[int] = typer.Option(None, "--min-size", min=0, help="最小サイズ (byte)"),
    max_size: Optional[int] = typer.Option(None, "--max-size", min=0, help="最大サイズ (byte)"),
    after: Optional[str] = typer.Option(None, "--after", callback=lambda value: _date_option(value, "--after"), help="更新日 (YYYY-MM-DD) 以降"),
    before: Optional[str] = typer.Option(None, "--before", callback=lambda value: _date_option(value, "--before"), help="更新日 (YYYY-MM-DD) 以前"),
    order_by: str = typer.Option("", "--order-by", "-o", help="並び替え (例: modifiedTime desc)"),
    starred: bool = typer.Option(False, "--starred", help="スター付きのみ"),
):
    """ファイルを検索"""
    if min_size is not None and max_size is not None and min_size > max_size:
        raise typer.BadParameter("--min-size は --max-size 以下で指定してください")

    drive = _get_service()
    files = drive.search_files(
        query, type, full_text=full_text, min_size=min_size,
        max_size=max_size, modified_after=after, modified_before=before,
        order_by=order_by, starred=starred,
    )

    table = Table(title=f"検索結果: {len(files)} 件")
    table.add_column("名前")
    table.add_column("MIMEタイプ")
    table.add_column("サイズ")
    table.add_column("更新日")
    for f in files:
        table.add_row(
            f.name,
            f.mime_type,
            format_bytes(f.size) if f.size else "-",
            f.modified_time or "-",
        )
    console.print(table)


@app.command()
def duplicates():
    """重複ファイルを検索"""
    drive = _get_service()
    rprint("\n[bold]重複ファイルを検索中...[/bold]\n")
    result = drive.find_duplicates()

    if not result:
        rprint("[green]重複ファイルは見つかりませんでした[/green]")
        return

    for i, group in enumerate(result, 1):
        table = Table(title=f"[{i}] MD5: {group.md5}")
        table.add_column("ファイル名")
        table.add_column("サイズ")
        for f in group.files:
            table.add_row(f.name, format_bytes(f.size))
        table.add_row(
            "", f"[bold]合計: {format_bytes(group.total_size)}[/bold]"
        )
        console.print(table)


@app.command()
def download(
    file_id: str = typer.Argument(..., help="ファイルID"),
    dest_path: str = typer.Argument(..., help="保存先パス"),
):
    """ファイルをダウンロード"""
    drive = _get_service()
    progress = Progress(
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
        console=console,
    )
    with progress:
        task = progress.add_task("ダウンロード中...", total=100)

        def callback(current: int, total: int):
            progress.update(task, completed=min(current, total))

        drive.download_file(file_id, dest_path, progress_callback=callback)


@app.command()
def upload(
    file_path: str = typer.Argument(..., help="アップロードするファイルのパス"),
    folder: str = typer.Option("root", "--folder", "-f", help="アップロード先フォルダID"),
):
    """ファイルをアップロード"""
    drive = _get_service()
    progress = Progress(
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
        console=console,
    )
    with progress:
        task = progress.add_task("アップロード中...", total=100)

        def callback(current: int, total: int):
            progress.update(task, completed=min(current, total))

        drive.upload_file(file_path, folder, progress_callback=callback)


@app.command()
def move(
    file_id: str = typer.Argument(..., help="ファイルID"),
    new_parent_id: str = typer.Argument(..., help="新しい親フォルダID"),
):
    """ファイルを移動"""
    drive = _get_service()
    drive.move_file(file_id, new_parent_id)
    rprint("[green]移動完了[/green]")


@app.command()
def copy(
    file_id: str = typer.Argument(..., help="ファイルID"),
    new_name: str = typer.Argument(..., help="新しいファイル名"),
):
    """ファイルをコピー"""
    drive = _get_service()
    new_id = drive.copy_file(file_id, new_name)
    rprint(f"[green]コピー完了 (ID: {new_id})[/green]")


@app.command()
def rename(
    file_id: str = typer.Argument(..., help="ファイルID"),
    new_name: str = typer.Argument(..., help="新しいファイル名"),
):
    """ファイルの名前を変更"""
    drive = _get_service()
    drive.rename_file(file_id, new_name)
    rprint("[green]名前変更完了[/green]")


@app.command()
def delete(
    file_id: str = typer.Argument(..., help="ファイルID"),
    yes: bool = typer.Option(False, "--yes", "-y", help="確認なしに削除"),
):
    """ファイルを削除"""
    if not yes:
        confirm = typer.confirm("本当に削除しますか?")
        if not confirm:
            rprint("[yellow]キャンセルしました[/yellow]")
            return

    drive = _get_service()
    drive.delete_file(file_id)
    rprint("[green]削除完了[/green]")


@app.command()
def share(
    file_id: str = typer.Argument(..., help="ファイルID"),
    get: bool = typer.Option(False, "--get", "-g", help="共有設定を取得"),
    add: Optional[str] = typer.Option(None, "--add", "-a", help="共有するメールアドレス"),
    role: str = typer.Option("reader", "--role", "-r", callback=_validate_share_role, help="権限 (reader/commenter/writer)"),
):
    """ファイルの共有設定を取得/変更"""
    if not get and not add:
        raise typer.BadParameter("--get または --add のいずれかを指定してください")

    drive = _get_service()

    if get:
        perms = drive.get_share_settings(file_id)
        table = Table(title="共有設定")
        table.add_column("メールアドレス")
        table.add_column("権限")
        table.add_column("タイプ")
        for p in perms:
            table.add_row(
                p.email_address or p.display_name or "不明",
                p.role,
                p.type_,
            )
        console.print(table)
    elif add:
        drive.share_file(file_id, add, role)
        rprint("[green]共有設定完了[/green]")


@app.command()
def storage():
    """ストレージ使用状況の分析"""
    drive = _get_service()
    analysis = drive.get_storage_analysis()

    table = Table(title="ストレージ分析 (上位10件)")
    table.add_column("MIMEタイプ")
    table.add_column("ファイル数")
    table.add_column("合計サイズ")
    total_size = 0
    for item in analysis[:10]:
        total_size += item.total_size
        table.add_row(item.mime_type, str(item.count), format_bytes(item.total_size))
    table.add_row(
        "",
        f"[bold]{sum(a.count for a in analysis[:10])} 件[/bold]",
        f"[bold]{format_bytes(total_size)}[/bold]",
    )
    console.print(table)


@app.command()
def quota():
    """ドライブの容量と使用状況を表示"""
    drive = _get_service()
    q = drive.get_drive_quota()

    total = format_bytes(q.storage_limit)
    used = format_bytes(q.storage_used)
    remaining = format_bytes(q.storage_remaining)
    ratio = q.usage_ratio * 100

    table = Table(title="Drive クォータ")
    table.add_column("項目", style="cyan")
    table.add_column("値")
    table.add_row("総容量", total)
    table.add_row("使用量", f"{used} ({ratio:.1f}%)")
    table.add_row("空き容量", remaining)
    table.add_row("ゴミ箱使用量", format_bytes(q.trash_size))

    filled = min(20, max(0, int(ratio / 5)))
    bar = f"[{'█' * filled}{' ' * (20 - filled)}]"
    table.add_row("使用状況", f"{bar} {ratio:.1f}%")
    console.print(table)


@app.command()
def du(
    folder_id: str = typer.Argument("root", help="フォルダID"),
    top: int = typer.Option(20, "--top", "-t", help="上位件数"),
):
    """フォルダ別の使用量を表示"""
    drive = _get_service()
    usage = drive.get_directory_usage(folder_id)

    table = Table(title=f"フォルダ別使用量 (上位{min(top, len(usage))}/{len(usage)}件)")
    table.add_column("フォルダ名")
    table.add_column("合計サイズ")
    table.add_column("ファイル数")
    table.add_column("フォルダ数")
    total_size = 0
    for u in usage[:top]:
        total_size += u.total_size
        table.add_row(u.name, format_bytes(u.total_size), str(u.file_count), str(u.folder_count))
    table.add_row("", f"[bold]{format_bytes(total_size)}[/bold]", "", "")
    console.print(table)


@app.command()
def permissions():
    """全ファイルのアクセス権限を一覧表示"""
    drive = _get_service()
    perms = drive.get_all_permissions()

    table = Table(title=f"アクセス権限一覧: {len(perms)} 件 (先頭50件)")
    table.add_column("メールアドレス")
    table.add_column("権限")
    table.add_column("ファイル名")
    for p in perms[:50]:
        table.add_row(p.email, p.role, p.file_name)
    console.print(table)


@app.command()
def versions(
    file_id: str = typer.Argument(..., help="ファイルID"),
):
    """ファイルのバージョン履歴を表示"""
    drive = _get_service()
    vers = drive.get_file_versions(file_id)

    table = Table(title=f"バージョン履歴: {len(vers)} 件")
    table.add_column("バージョンID")
    table.add_column("更新日")
    table.add_column("サイズ")
    table.add_column("更新者")
    for v in vers:
        table.add_row(
            v.id,
            v.modified_time or "-",
            format_bytes(v.size) if v.size else "-",
            v.last_modifying_user or "-",
        )
    console.print(table)


@app.command()
def backup(
    folder_id: str = typer.Argument(..., help="バックアップするフォルダID"),
    name: str = typer.Argument(..., help="バックアップフォルダ名"),
):
    """フォルダをバックアップ"""
    drive = _get_service()
    drive.backup_folder(folder_id, name)
    rprint("[green]バックアップ完了[/green]")


@app.command()
def watch(
    folder_id: str = typer.Argument("root", help="監視するフォルダID"),
    interval: int = typer.Option(60, "--interval", "-i", help="ポーリング間隔（秒）"),
    max_polls: int = typer.Option(10, "--max-polls", "-m", help="最大ポーリング回数"),
):
    """ファイルの変更を監視"""
    drive = _get_service()
    watcher = WatchService(drive)
    page_token = watcher.get_start_page_token()

    rprint(f"[bold]監視開始: フォルダ {folder_id} (間隔: {interval}秒, 最大: {max_polls}回)[/bold]\n")
    try:
        if folder_id == "root":
            for events in watcher.watch_changes(page_token, interval, max_polls):
                for e in events:
                    icon = "🗑️" if e.trashed else "📝"
                    rprint(f"  {icon} [{e.type_}] {e.file_name or e.file_id}")
    except KeyboardInterrupt:
        rprint("\n[yellow]監視を停止しました[/yellow]")


@app.command()
def schedule_backup(
    folder_id: str = typer.Argument(..., help="バックアップするフォルダID"),
    name: str = typer.Argument(..., help="バックアップ名"),
    interval: str = typer.Option("daily", "--interval", "-i", callback=_validate_interval, help="間隔 (hourly/daily/weekly/monthly)"),
):
    """定期バックアップを設定"""
    drive = _get_service()
    scheduler = BackupScheduler(drive)
    config = scheduler.schedule_backup(folder_id, name, interval)
    rprint(f"[green]定期バックアップを登録しました: {config.job_id}[/green]")


@app.command()
def list_schedules():
    """登録済みの定期バックアップ一覧"""
    schedules = BackupScheduler.list_schedules()
    if not schedules:
        rprint("[yellow]登録された定期バックアップはありません[/yellow]")
        return

    table = Table(title="定期バックアップ一覧")
    table.add_column("ジョブID")
    table.add_column("フォルダID")
    table.add_column("名前")
    table.add_column("間隔")
    table.add_column("作成日")
    for s in schedules:
        table.add_row(s.job_id, s.folder_id, s.backup_name, s.interval, s.created_at)
    console.print(table)


@app.command()
def cancel_schedule(
    job_id: str = typer.Argument(..., help="キャンセルするジョブID"),
):
    """定期バックアップをキャンセル"""
    success = BackupScheduler.cancel_schedule(job_id)
    if success:
        rprint(f"[green]定期バックアップをキャンセルしました: {job_id}[/green]")
    else:
        rprint(f"[red]ジョブが見つかりません: {job_id}[/red]")


def main():
    try:
        app()
    except ColabManagerError as e:
        rprint(f"[red]エラー:[/red] {e}")
        raise typer.Exit(code=1)
    except Exception as e:
        rprint(f"[red]予期しないエラー:[/red] {e}")
        raise typer.Exit(code=1)


if __name__ == "__main__":
    main()
