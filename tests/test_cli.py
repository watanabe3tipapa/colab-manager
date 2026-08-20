from __future__ import annotations

from unittest.mock import patch

import pytest
from typer.testing import CliRunner

from main import app
from colab.drive_service import DirectoryUsage, DriveQuota


@pytest.fixture
def runner():
    return CliRunner()


@pytest.fixture
def mock_service():
    with patch("main._get_service") as mock:
        yield mock


class TestCli:
    def test_help(self, runner: CliRunner):
        result = runner.invoke(app, ["--help"])
        assert result.exit_code == 0
        assert "Google Drive" in result.stdout

    def test_tree(self, runner: CliRunner, mock_service):
        from colab.drive_service import FileNode

        mock_service.return_value.get_file_tree.return_value = [
            FileNode(id="f1", name="root.txt", mime_type="text/plain", size=100),
        ]
        result = runner.invoke(app, ["tree", "--folder", "root", "--depth", "2"])
        assert result.exit_code == 0
        assert "root.txt" in result.stdout

    def test_search(self, runner: CliRunner, mock_service):
        from colab.drive_service import FileNode

        mock_service.return_value.search_files.return_value = [
            FileNode(id="f1", name="found.txt", mime_type="text/plain", size=200),
        ]
        result = runner.invoke(app, ["search", "--query", "test", "--type", "text/plain"])
        assert result.exit_code == 0
        assert "found.txt" in result.stdout

    def test_duplicates_none(self, runner: CliRunner, mock_service):
        mock_service.return_value.find_duplicates.return_value = []
        result = runner.invoke(app, ["duplicates"])
        assert result.exit_code == 0
        assert "見つかりませんでした" in result.stdout

    def test_duplicates_found(self, runner: CliRunner, mock_service):
        from colab.drive_service import DuplicateGroup, FileProperty

        mock_service.return_value.find_duplicates.return_value = [
            DuplicateGroup(
                md5="abc123",
                files=[FileProperty(id="f1", name="dup1.txt", mime_type="text/plain", size=100, created_time="", modified_time="", parents=[], owners=[])],
                total_size=200,
            )
        ]
        result = runner.invoke(app, ["duplicates"])
        assert result.exit_code == 0
        assert "abc123" in result.stdout

    def test_properties(self, runner: CliRunner, mock_service):
        from colab.drive_service import FileProperty

        mock_service.return_value.get_file_properties.return_value = FileProperty(
            id="f1", name="doc.txt", mime_type="text/plain", size=1024,
            created_time="2026-01-01", modified_time="2026-01-02",
            parents=["root"], owners=["me"], md5_checksum="abc",
        )
        result = runner.invoke(app, ["properties", "f1"])
        assert result.exit_code == 0
        assert "doc.txt" in result.stdout
        assert "1.00 KB" in result.stdout

    def test_storage(self, runner: CliRunner, mock_service):
        from colab.drive_service import StorageUsage

        mock_service.return_value.get_storage_analysis.return_value = [
            StorageUsage(mime_type="image/png", count=5, total_size=5000),
        ]
        result = runner.invoke(app, ["storage"])
        assert result.exit_code == 0
        assert "image/png" in result.stdout

    def test_download(self, runner: CliRunner, mock_service):
        result = runner.invoke(app, ["download", "f1", "/tmp/test.txt"])
        assert result.exit_code == 0
        mock_service.return_value.download_file.assert_called_once_with("f1", "/tmp/test.txt", progress_callback=mock_service.return_value.download_file.call_args[1]["progress_callback"])

    def test_upload(self, runner: CliRunner, mock_service):
        with patch("os.path.getsize", return_value=100):
            result = runner.invoke(app, ["upload", "/tmp/test.txt", "--folder", "root"])
        assert result.exit_code == 0

    def test_delete_with_yes(self, runner: CliRunner, mock_service):
        result = runner.invoke(app, ["delete", "f1", "--yes"])
        assert result.exit_code == 0
        mock_service.return_value.delete_file.assert_called_once_with("f1")

    def test_delete_without_yes(self, runner: CliRunner, mock_service):
        result = runner.invoke(app, ["delete", "f1"], input="y\n")
        assert result.exit_code == 0
        mock_service.return_value.delete_file.assert_called_once_with("f1")

    def test_move(self, runner: CliRunner, mock_service):
        result = runner.invoke(app, ["move", "f1", "new_parent"])
        assert result.exit_code == 0

    def test_copy(self, runner: CliRunner, mock_service):
        mock_service.return_value.copy_file.return_value = "new_id"
        result = runner.invoke(app, ["copy", "f1", "copy_name"])
        assert result.exit_code == 0
        assert "new_id" in result.stdout

    def test_rename(self, runner: CliRunner, mock_service):
        result = runner.invoke(app, ["rename", "f1", "new_name.txt"])
        assert result.exit_code == 0

    def test_share_get(self, runner: CliRunner, mock_service):
        from colab.drive_service import SharePermission

        mock_service.return_value.get_share_settings.return_value = [
            SharePermission(id="p1", type_="user", role="reader", email_address="user@example.com"),
        ]
        result = runner.invoke(app, ["share", "f1", "--get"])
        assert result.exit_code == 0
        assert "user@example.com" in result.stdout

    def test_share_add(self, runner: CliRunner, mock_service):
        result = runner.invoke(app, ["share", "f1", "--add", "user@example.com", "--role", "writer"])
        assert result.exit_code == 0

    def test_permissions(self, runner: CliRunner, mock_service):
        from colab.drive_service import AccessPermission

        mock_service.return_value.get_all_permissions.return_value = [
            AccessPermission(email="user@example.com", role="reader", type_="user", file_id="f1", file_name="doc.txt"),
        ]
        result = runner.invoke(app, ["permissions"])
        assert result.exit_code == 0
        assert "user@example.com" in result.stdout

    def test_versions(self, runner: CliRunner, mock_service):
        from colab.drive_service import FileVersion

        mock_service.return_value.get_file_versions.return_value = [
            FileVersion(id="v1", modified_time="2026-01-01", size=100, last_modifying_user="user@example.com"),
        ]
        result = runner.invoke(app, ["versions", "f1"])
        assert result.exit_code == 0
        assert "v1" in result.stdout

    def test_backup(self, runner: CliRunner, mock_service):
        result = runner.invoke(app, ["backup", "f1", "my_backup"])
        assert result.exit_code == 0

    def test_quota(self, runner: CliRunner, mock_service):
        mock_service.return_value.get_drive_quota.return_value = DriveQuota(
            storage_limit=1000, storage_used=200, storage_remaining=800, trash_size=10
        )
        result = runner.invoke(app, ["quota"])
        assert result.exit_code == 0
        assert "1000" in result.stdout

    def test_du(self, runner: CliRunner, mock_service):
        mock_service.return_value.get_directory_usage.return_value = [
            DirectoryUsage(id="fc", name="folder1", total_size=200, file_count=1, folder_count=1),
        ]
        result = runner.invoke(app, ["du", "root", "--top", "5"])
        assert result.exit_code == 0
        assert "folder1" in result.stdout

    def test_search_advanced(self, runner: CliRunner, mock_service):
        from colab.drive_service import FileNode

        mock_service.return_value.search_files.return_value = [
            FileNode(id="f1", name="found.txt", mime_type="text/plain", size=200),
        ]
        result = runner.invoke(app, [
            "search", "--query", "test", "--full-text",
            "--min-size", "100", "--max-size", "500",
            "--after", "2026-01-01", "--order-by", "modifiedTime desc", "--starred",
        ])
        assert result.exit_code == 0
        mock_service.return_value.search_files.assert_called_once_with(
            "test", "", full_text=True, min_size=100, max_size=500,
            modified_after="2026-01-01", modified_before=None,
            order_by="modifiedTime desc", starred=True,
        )


class TestCliValidation:
    @staticmethod
    def output(result):
        return result.stdout + (result.stderr if result.exception else "")

    def test_search_rejects_reversed_size_range(self, runner: CliRunner):
        result = runner.invoke(
            app,
            ["search", "--min-size", "100", "--max-size", "10"],
        )
        assert result.exit_code != 0
        assert "--min-size" in self.output(result)

    def test_search_rejects_invalid_date(self, runner: CliRunner):
        result = runner.invoke(app, ["search", "--after", "2026-99-01"])
        assert result.exit_code != 0
        assert "YYYY-MM-DD" in self.output(result)

    def test_share_requires_action(self, runner: CliRunner):
        result = runner.invoke(app, ["share", "file-1"])
        assert result.exit_code != 0
        assert "--get または --add" in self.output(result)

    def test_share_rejects_invalid_role(self, runner: CliRunner):
        result = runner.invoke(
            app, ["share", "file-1", "--add", "user@example.com", "--role", "owner"]
        )
        assert result.exit_code != 0
        assert "reader" in self.output(result)

    def test_schedule_rejects_invalid_interval(self, runner: CliRunner):
        result = runner.invoke(
            app,
            ["schedule-backup", "folder-1", "backup", "--interval", "yearly"],
        )
        assert result.exit_code != 0
        assert "hourly" in self.output(result)

    def test_tree_rejects_invalid_depth(self, runner: CliRunner):
        result = runner.invoke(app, ["tree", "--depth", "0"])
        assert result.exit_code != 0
        assert "1以上" in self.output(result) or "Invalid value" in self.output(result)
