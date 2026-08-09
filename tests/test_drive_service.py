from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest
from googleapiclient.errors import HttpError

from colab.drive_service import DriveService
from colab.exceptions import ApiError, FileNotFoundError, PermissionDeniedError


def _mock_response(data: dict, status: int = 200) -> MagicMock:
    resp = MagicMock()
    resp.status = status
    execute = MagicMock(return_value=data)
    execute_response = MagicMock()
    execute_response.execute = execute
    return execute_response


class TestGetFileProperties:
    def test_success(self, mock_drive_service: DriveService, make_file):
        file_data = make_file(file_id="f1", name="doc.txt", mime_type="text/plain", size=512)
        file_data["createdTime"] = "2026-01-01T00:00:00.000Z"
        file_data["owners"] = [{"emailAddress": "user@example.com"}]

        mock_drive_service.drive.files.return_value.get.return_value.execute.return_value = file_data

        props = mock_drive_service.get_file_properties("f1")
        assert props.id == "f1"
        assert props.name == "doc.txt"
        assert props.size == 512
        assert props.owners == ["user@example.com"]

    def test_not_found(self, mock_drive_service: DriveService):
        from googleapiclient.errors import HttpError
        import io

        resp = MagicMock()
        resp.status = 404
        error = HttpError(resp, b'{"error":{"message":"File not found"}}')

        mock_drive_service.drive.files.return_value.get.return_value.execute.side_effect = error

        with pytest.raises(FileNotFoundError):
            mock_drive_service.get_file_properties("nonexistent")

    def test_permission_denied(self, mock_drive_service: DriveService):
        resp = MagicMock()
        resp.status = 403
        error = HttpError(resp, b'{"error":{"message":"Permission denied"}}')

        mock_drive_service.drive.files.return_value.get.return_value.execute.side_effect = error

        with pytest.raises(PermissionDeniedError):
            mock_drive_service.get_file_properties("restricted")


class TestSearchFiles:
    def test_search_by_name(self, mock_drive_service: DriveService, make_file):
        result_data = {
            "files": [
                make_file(file_id="f1", name="test_doc.txt"),
                make_file(file_id="f2", name="test_image.png", mime_type="image/png"),
            ]
        }
        mock_drive_service.drive.files.return_value.list.return_value.execute.return_value = result_data

        files = mock_drive_service.search_files(query="test")
        assert len(files) == 2
        assert files[0].name == "test_doc.txt"
        assert files[1].mime_type == "image/png"

    def test_search_with_mime_filter(self, mock_drive_service: DriveService, make_file):
        result_data = {
            "files": [
                make_file(file_id="f1", name="pic.png", mime_type="image/png"),
            ]
        }
        mock_drive_service.drive.files.return_value.list.return_value.execute.return_value = result_data

        files = mock_drive_service.search_files(mime_type="image/png")
        assert len(files) == 1
        assert files[0].mime_type == "image/png"

    def test_pagination(self, mock_drive_service: DriveService, make_file):
        page1 = {"files": [make_file(file_id="f1")], "nextPageToken": "token2"}
        page2 = {"files": [make_file(file_id="f2")]}

        mock_drive_service.drive.files.return_value.list.return_value.execute.side_effect = [page1, page2]

        files = mock_drive_service.search_files()
        assert len(files) == 2


class TestFindDuplicates:
    def test_no_duplicates(self, mock_drive_service: DriveService, make_file):
        result_data = {
            "files": [
                make_file(file_id="f1", md5_checksum="abc"),
                make_file(file_id="f2", md5_checksum="def"),
            ]
        }
        mock_drive_service.drive.files.return_value.list.return_value.execute.return_value = result_data

        dups = mock_drive_service.find_duplicates()
        assert len(dups) == 0

    def test_duplicates_found(self, mock_drive_service: DriveService, make_file):
        result_data = {
            "files": [
                make_file(file_id="f1", size=100, md5_checksum="same"),
                make_file(file_id="f2", size=100, md5_checksum="same"),
                make_file(file_id="f3", size=200, md5_checksum="unique"),
            ]
        }
        mock_drive_service.drive.files.return_value.list.return_value.execute.return_value = result_data

        dups = mock_drive_service.find_duplicates()
        assert len(dups) == 1
        assert dups[0].md5 == "same"
        assert len(dups[0].files) == 2


class TestCopyFile:
    def test_copy_success(self, mock_drive_service: DriveService):
        mock_drive_service.drive.files.return_value.copy.return_value.execute.return_value = {"id": "new_file_id"}

        new_id = mock_drive_service.copy_file("source_id", "copy_name")
        assert new_id == "new_file_id"

    def test_copy_to_folder(self, mock_drive_service: DriveService):
        mock_drive_service.drive.files.return_value.copy.return_value.execute.return_value = {"id": "new_file_id"}

        new_id = mock_drive_service.copy_file("source_id", "copy_name", parent_folder_id="folder_123")
        assert new_id == "new_file_id"


class TestDeleteFile:
    def test_delete_success(self, mock_drive_service: DriveService):
        mock_drive_service.drive.files.return_value.delete.return_value.execute.return_value = None
        mock_drive_service.delete_file("file_id")

    def test_delete_not_found(self, mock_drive_service: DriveService):
        resp = MagicMock()
        resp.status = 404
        error = HttpError(resp, b'{"error":{"message":"Not found"}}')
        mock_drive_service.drive.files.return_value.delete.return_value.execute.side_effect = error

        with pytest.raises(FileNotFoundError):
            mock_drive_service.delete_file("nonexistent")


class TestGetStorageAnalysis:
    def test_analysis(self, mock_drive_service: DriveService, make_file):
        result_data = {
            "files": [
                make_file(file_id="f1", mime_type="image/png", size=5000),
                make_file(file_id="f2", mime_type="image/png", size=3000),
                make_file(file_id="f3", mime_type="text/plain", size=1000),
            ]
        }
        mock_drive_service.drive.files.return_value.list.return_value.execute.return_value = result_data

        analysis = mock_drive_service.get_storage_analysis()
        assert len(analysis) == 2
        image_entry = next(a for a in analysis if a.mime_type == "image/png")
        assert image_entry.count == 2
        assert image_entry.total_size == 8000


class TestShareFile:
    def test_share_success(self, mock_drive_service: DriveService):
        mock_drive_service.drive.permissions.return_value.create.return_value.execute.return_value = {"id": "perm_id"}

        mock_drive_service.share_file("f1", "user@example.com", "reader")
        mock_drive_service.drive.permissions.return_value.create.assert_called_once()

    def test_share_no_email(self, mock_drive_service: DriveService):
        mock_drive_service.drive.permissions.return_value.create.return_value.execute.return_value = {"id": "perm_id"}

        mock_drive_service.share_file("f1", "user@example.com", "writer")
        call_kwargs = mock_drive_service.drive.permissions.return_value.create.call_args
        assert call_kwargs is not None
        body = call_kwargs[1]["body"]
        assert body["role"] == "writer"
        assert body["emailAddress"] == "user@example.com"


class TestBackupFolder:
    def test_backup_success(self, mock_drive_service: DriveService):
        mock_drive_service.drive.files.return_value.create.return_value.execute.return_value = {"id": "backup_folder_id"}

        with patch.object(mock_drive_service, "get_file_tree") as mock_get_tree, \
             patch.object(mock_drive_service, "copy_file") as mock_copy:
            mock_get_tree.return_value = []
            mock_drive_service.backup_folder("source_id", "my_backup")
            mock_copy.assert_not_called()

    def test_backup_with_files(self, mock_drive_service: DriveService, make_file):
        from colab.drive_service import FileNode

        mock_drive_service.drive.files.return_value.create.return_value.execute.return_value = {"id": "backup_folder_id"}

        with patch.object(mock_drive_service, "get_file_tree") as mock_get_tree, \
             patch.object(mock_drive_service, "copy_file") as mock_copy:
            mock_get_tree.return_value = [
                FileNode(id="f1", name="doc.txt", mime_type="text/plain", size=100),
            ]
            mock_drive_service.backup_folder("source_id", "my_backup")
            mock_copy.assert_called_once_with("f1", "doc.txt", "backup_folder_id")


class TestGetDriveQuota:
    def test_success(self, mock_drive_service: DriveService):
        mock_drive_service.drive.about.return_value.get.return_value.execute.return_value = {
            "storageQuota": {
                "limit": "1000",
                "usage": "250",
                "usageInDrive": "200",
                "usageInDriveTrash": "10",
            }
        }

        q = mock_drive_service.get_drive_quota()
        assert q.storage_limit == 1000
        assert q.storage_used == 200
        assert q.storage_remaining == 800
        assert q.trash_size == 10
        assert q.usage_ratio == 0.2

    def test_remaining_is_zero_when_over(self, mock_drive_service: DriveService):
        mock_drive_service.drive.about.return_value.get.return_value.execute.return_value = {
            "storageQuota": {"limit": "100", "usage": "150", "usageInDrive": "150"}
        }
        q = mock_drive_service.get_drive_quota()
        assert q.storage_remaining == 0


class TestAdvancedSearch:
    def test_full_text(self, mock_drive_service: DriveService):
        mock_drive_service.drive.files.return_value.list.return_value.execute.return_value = {"files": []}
        mock_drive_service.search_files("hello", full_text=True)
        kwargs = mock_drive_service.drive.files.return_value.list.call_args.kwargs
        assert "fullText contains 'hello'" in kwargs["q"]

    def test_size_range(self, mock_drive_service: DriveService, make_file):
        mock_drive_service.drive.files.return_value.list.return_value.execute.side_effect = [
            {"files": [make_file(file_id="f1")]}
        ]
        mock_drive_service.search_files(min_size=100, max_size=500)
        kwargs = mock_drive_service.drive.files.return_value.list.call_args.kwargs
        assert "size >= 100" in kwargs["q"]
        assert "size <= 500" in kwargs["q"]

    def test_modified_range(self, mock_drive_service: DriveService):
        mock_drive_service.drive.files.return_value.list.return_value.execute.return_value = {"files": []}
        mock_drive_service.search_files(modified_after="2026-01-01", modified_before="2026-06-30")
        kwargs = mock_drive_service.drive.files.return_value.list.call_args.kwargs
        assert "modifiedTime > '2026-01-01T00:00:00'" in kwargs["q"]
        assert "modifiedTime < '2026-06-30T00:00:00'" in kwargs["q"]

    def test_order_by(self, mock_drive_service: DriveService):
        mock_drive_service.drive.files.return_value.list.return_value.execute.return_value = {"files": []}
        mock_drive_service.search_files(order_by="modifiedTime desc")
        kwargs = mock_drive_service.drive.files.return_value.list.call_args.kwargs
        assert kwargs["orderBy"] == "modifiedTime desc"

    def test_starred(self, mock_drive_service: DriveService):
        mock_drive_service.drive.files.return_value.list.return_value.execute.return_value = {"files": []}
        mock_drive_service.search_files(starred=True)
        kwargs = mock_drive_service.drive.files.return_value.list.call_args.kwargs
        assert "starred = true" in kwargs["q"]

    def test_default_not_trashed(self, mock_drive_service: DriveService):
        mock_drive_service.drive.files.return_value.list.return_value.execute.return_value = {"files": []}
        mock_drive_service.search_files(query="test")
        kwargs = mock_drive_service.drive.files.return_value.list.call_args.kwargs
        assert "trashed = false" in kwargs["q"]


class TestGetDirectoryUsage:
    def test_aggregation(self, mock_drive_service: DriveService, make_file):
        folder_mime = "application/vnd.google-apps.folder"
        root_files = {
            "files": [
                make_file(file_id="fa", name="a.txt", mime_type="text/plain", size=100, parents=["root"]),
                make_file(file_id="fc", name="folder1", mime_type=folder_mime, size=0, parents=["root"]),
            ]
        }
        child_files = {
            "files": [
                make_file(file_id="fb", name="b.txt", mime_type="text/plain", size=200, parents=["fc"]),
            ]
        }
        mock_drive_service.drive.files.return_value.list.return_value.execute.side_effect = [root_files, child_files]

        usage = mock_drive_service.get_directory_usage("root")
        assert len(usage) == 2

        folder1 = next(u for u in usage if u.id == "fc")
        assert folder1.total_size == 200
        assert folder1.file_count == 1
        assert folder1.folder_count == 1

        a_txt = next(u for u in usage if u.id == "fa")
        assert a_txt.total_size == 100
        assert a_txt.file_count == 1

    def test_sorted_by_size(self, mock_drive_service: DriveService, make_file):
        folder_mime = "application/vnd.google-apps.folder"
        root_files = {
            "files": [
                make_file(file_id="fs", name="small.txt", mime_type="text/plain", size=10, parents=["root"]),
                make_file(file_id="fl", name="large.txt", mime_type="text/plain", size=999, parents=["root"]),
            ]
        }
        mock_drive_service.drive.files.return_value.list.return_value.execute.side_effect = [root_files, {"files": []}]

        usage = mock_drive_service.get_directory_usage("root")
        ids = [u.id for u in usage]
        assert ids == ["fl", "fs"]
