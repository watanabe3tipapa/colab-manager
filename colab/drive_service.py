from __future__ import annotations

import io
import os
from dataclasses import dataclass, field
from datetime import datetime, date
from typing import Any, Callable, Optional

from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaFileUpload, MediaIoBaseDownload

from colab.exceptions import ApiError, FileNotFoundError, PermissionDeniedError
from colab.utils import format_bytes

ProgressCallback = Callable[[int, int], None]


@dataclass
class FileNode:
    id: str
    name: str
    mime_type: str
    size: Optional[int] = None
    modified_time: Optional[str] = None
    parents: list[str] = field(default_factory=list)
    children: list[FileNode] = field(default_factory=list)
    web_view_link: Optional[str] = None
    icon_link: Optional[str] = None


@dataclass
class FileProperty:
    id: str
    name: str
    mime_type: str
    size: int
    created_time: str
    modified_time: str
    parents: list[str]
    owners: list[str]
    md5_checksum: Optional[str] = None
    web_view_link: Optional[str] = None


@dataclass
class DuplicateGroup:
    md5: str
    files: list[FileProperty]
    total_size: int


@dataclass
class StorageUsage:
    mime_type: str
    count: int
    total_size: int


@dataclass
class AccessPermission:
    email: str
    role: str
    type_: str
    file_id: str
    file_name: str


@dataclass
class SharePermission:
    id: str
    type_: str
    role: str
    email_address: Optional[str] = None
    display_name: Optional[str] = None


@dataclass
class FileVersion:
    id: str
    modified_time: Optional[str] = None
    size: Optional[int] = None
    last_modifying_user: Optional[str] = None


@dataclass
class DriveQuota:
    storage_limit: int
    storage_used: int
    storage_remaining: int
    trash_size: int = 0

    @property
    def usage_ratio(self) -> float:
        if self.storage_limit <= 0:
            return 0.0
        return self.storage_used / self.storage_limit


@dataclass
class DirectoryUsage:
    id: str
    name: str
    total_size: int
    file_count: int
    folder_count: int


def _handle_drive_error(e: HttpError) -> None:
    status = e.resp.status if e.resp else 0
    if status == 404:
        raise FileNotFoundError(str(e)) from e
    if status == 403:
        raise PermissionDeniedError(str(e)) from e
    raise ApiError(str(e)) from e


def _normalize_datetime(value: str) -> str:
    stripped = value.strip()
    try:
        parsed = date.fromisoformat(stripped)
        return parsed.isoformat() + "T00:00:00"
    except ValueError:
        pass
    if "T" in stripped:
        return stripped
    return stripped + "T00:00:00"


class DriveService:
    def __init__(self, credentials: Credentials) -> None:
        self.drive = build("drive", "v3", credentials=credentials)

    def get_file_tree(
        self, folder_id: str = "root", depth: int = 5
    ) -> list[FileNode]:
        files: list[FileNode] = []
        self._fetch_folder_contents(folder_id, files, depth, 0)
        return files

    def _fetch_folder_contents(
        self,
        folder_id: str,
        files: list[FileNode],
        max_depth: int,
        current_depth: int,
    ) -> None:
        if current_depth >= max_depth:
            return

        page_token: Optional[str] = None
        while True:
            try:
                response = (
                    self.drive.files()
                    .list(
                        q=f"'{folder_id}' in parents and trashed = false",
                        fields="nextPageToken, files(id, name, mimeType, size, modifiedTime, parents, webViewLink, iconLink)",
                        pageSize=100,
                        pageToken=page_token,
                    )
                    .execute()
                )
            except HttpError as e:
                _handle_drive_error(e)

            items = response.get("files", [])
            for item in items:
                node = FileNode(
                    id=item["id"],
                    name=item["name"],
                    mime_type=item["mimeType"],
                    size=int(item.get("size", 0)) if item.get("size") else None,
                    modified_time=item.get("modifiedTime"),
                    parents=item.get("parents", []),
                    web_view_link=item.get("webViewLink"),
                    icon_link=item.get("iconLink"),
                )
                if item["mimeType"] == "application/vnd.google-apps.folder":
                    self._fetch_folder_contents(
                        item["id"], node.children, max_depth, current_depth + 1
                    )
                files.append(node)

            page_token = response.get("nextPageToken")
            if not page_token:
                break

    def get_file_properties(self, file_id: str) -> FileProperty:
        try:
            file = (
                self.drive.files()
                .get(fileId=file_id, fields="*")
                .execute()
            )
        except HttpError as e:
            _handle_drive_error(e)

        return FileProperty(
            id=file["id"],
            name=file["name"],
            mime_type=file["mimeType"],
            size=int(file.get("size", 0)),
            created_time=file.get("createdTime", ""),
            modified_time=file.get("modifiedTime", ""),
            parents=file.get("parents", []),
            owners=[o.get("emailAddress", "") for o in file.get("owners", [])],
            md5_checksum=file.get("md5Checksum"),
            web_view_link=file.get("webViewLink"),
        )

    def search_files(
        self,
        query: str = "",
        mime_type: str = "",
        *,
        full_text: bool = False,
        min_size: Optional[int] = None,
        max_size: Optional[int] = None,
        modified_after: Optional[str] = None,
        modified_before: Optional[str] = None,
        order_by: str = "",
        starred: bool = False,
        trashed: bool = False,
    ) -> list[FileNode]:
        q_parts = [f"trashed = {str(trashed).lower()}"]
        if query:
            if full_text:
                q_parts.append(f"fullText contains '{query}'")
            else:
                q_parts.append(f"name contains '{query}'")
        if mime_type:
            q_parts.append(f"mimeType = '{mime_type}'")
        if min_size is not None:
            q_parts.append(f"size >= {int(min_size)}")
        if max_size is not None:
            q_parts.append(f"size <= {int(max_size)}")
        if modified_after:
            q_parts.append(f"modifiedTime > '{_normalize_datetime(modified_after)}'")
        if modified_before:
            q_parts.append(f"modifiedTime < '{_normalize_datetime(modified_before)}'")
        if starred:
            q_parts.append("starred = true")
        q = " and ".join(q_parts)

        files: list[FileNode] = []
        page_token: Optional[str] = None
        while True:
            try:
                kwargs: dict[str, Any] = {
                    "q": q,
                    "fields": "nextPageToken, files(id, name, mimeType, size, modifiedTime, parents)",
                    "pageSize": 100,
                    "pageToken": page_token,
                }
                if order_by:
                    kwargs["orderBy"] = order_by
                response = (
                    self.drive.files()
                    .list(**kwargs)
                    .execute()
                )
            except HttpError as e:
                _handle_drive_error(e)

            items = response.get("files", [])
            for item in items:
                files.append(
                    FileNode(
                        id=item["id"],
                        name=item["name"],
                        mime_type=item["mimeType"],
                        size=int(item.get("size", 0)) if item.get("size") else None,
                        modified_time=item.get("modifiedTime"),
                        parents=item.get("parents", []),
                    )
                )

            page_token = response.get("nextPageToken")
            if not page_token:
                break

        return files

    def find_duplicates(self) -> list[DuplicateGroup]:
        files_with_checksum: list[FileProperty] = []
        page_token: Optional[str] = None
        while True:
            try:
                response = (
                    self.drive.files()
                    .list(
                        q="trashed = false and md5Checksum != null",
                        fields="nextPageToken, files(id, name, mimeType, size, md5Checksum, modifiedTime)",
                        pageSize=100,
                        pageToken=page_token,
                    )
                    .execute()
                )
            except HttpError as e:
                _handle_drive_error(e)

            items = response.get("files", [])
            for item in items:
                md5 = item.get("md5Checksum")
                if md5:
                    files_with_checksum.append(
                        FileProperty(
                            id=item["id"],
                            name=item["name"],
                            mime_type=item["mimeType"],
                            size=int(item.get("size", 0)),
                            created_time="",
                            modified_time=item.get("modifiedTime", ""),
                            parents=[],
                            owners=[],
                            md5_checksum=md5,
                        )
                    )

            page_token = response.get("nextPageToken")
            if not page_token:
                break

        hash_map: dict[str, list[FileProperty]] = {}
        for f in files_with_checksum:
            md5 = f.md5_checksum or ""
            if md5 not in hash_map:
                hash_map[md5] = []
            hash_map[md5].append(f)

        duplicates: list[DuplicateGroup] = []
        for md5, files in hash_map.items():
            if len(files) > 1:
                total_size = sum(f.size for f in files)
                duplicates.append(DuplicateGroup(md5=md5, files=files, total_size=total_size))
                print(
                    f"重複発見: {len(files)}件のファイル "
                    f"({format_bytes(files[0].size)} × {len(files)})"
                )

        return duplicates

    def download_file(
        self,
        file_id: str,
        dest_path: str,
        progress_callback: Optional[ProgressCallback] = None,
    ) -> None:
        try:
            request = self.drive.files().get_media(fileId=file_id)
        except HttpError as e:
            _handle_drive_error(e)

        file_name = os.path.basename(dest_path)

        with io.FileIO(dest_path, "wb") as f:
            downloader = MediaIoBaseDownload(f, request)
            done = False
            while not done:
                status, done = downloader.next_chunk()
                if progress_callback and status:
                    progress_callback(int(status.progress() * 100), 100)

        print(f"ダウンロード完了: {file_name}")

    def upload_file(
        self,
        file_path: str,
        parent_folder_id: str = "root",
        progress_callback: Optional[ProgressCallback] = None,
    ) -> str:
        file_name = os.path.basename(file_path)
        file_size = os.path.getsize(file_path)

        media = MediaFileUpload(file_path, resumable=True, chunksize=25 * 1024 * 1024)
        try:
            request = self.drive.files().create(
                body={"name": file_name, "parents": [parent_folder_id]},
                media_body=media,
                fields="id",
            )
        except HttpError as e:
            _handle_drive_error(e)

        response = None
        total_progress = 0
        chunk_size = 25 * 1024 * 1024

        if file_size <= chunk_size:
            response = request.execute()
        else:
            while response is None:
                status, response = request.next_chunk()
                if status and progress_callback:
                    total_progress = min(int(status.progress() * 100), 99)
                    progress_callback(total_progress, 100)

        if progress_callback:
            progress_callback(100, 100)

        file_id = response.get("id")
        print(f"アップロード完了: {file_name}")
        return file_id

    def move_file(self, file_id: str, new_parent_id: str) -> None:
        try:
            file = (
                self.drive.files()
                .get(fileId=file_id, fields="parents")
                .execute()
            )
        except HttpError as e:
            _handle_drive_error(e)

        previous_parents = ",".join(file.get("parents", []))
        try:
            self.drive.files().update(
                fileId=file_id,
                addParents=new_parent_id,
                removeParents=previous_parents,
                fields="id",
            ).execute()
        except HttpError as e:
            _handle_drive_error(e)

        print("ファイル移動完了")

    def copy_file(
        self, file_id: str, new_name: str, parent_folder_id: Optional[str] = None
    ) -> str:
        body: dict[str, Any] = {"name": new_name}
        if parent_folder_id:
            body["parents"] = [parent_folder_id]
        try:
            response = (
                self.drive.files()
                .copy(fileId=file_id, body=body, fields="id")
                .execute()
            )
        except HttpError as e:
            _handle_drive_error(e)

        return response["id"]

    def rename_file(self, file_id: str, new_name: str) -> None:
        try:
            self.drive.files().update(
                fileId=file_id, body={"name": new_name}, fields="id"
            ).execute()
        except HttpError as e:
            _handle_drive_error(e)

    def delete_file(self, file_id: str) -> None:
        try:
            self.drive.files().delete(fileId=file_id).execute()
        except HttpError as e:
            _handle_drive_error(e)

    def get_share_settings(self, file_id: str) -> list[SharePermission]:
        try:
            response = (
                self.drive.permissions()
                .list(
                    fileId=file_id,
                    fields="permissions(id, type, role, emailAddress, displayName)",
                )
                .execute()
            )
        except HttpError as e:
            _handle_drive_error(e)

        perms = response.get("permissions", [])
        return [
            SharePermission(
                id=p["id"],
                type_=p["type"],
                role=p["role"],
                email_address=p.get("emailAddress"),
                display_name=p.get("displayName"),
            )
            for p in perms
        ]

    def share_file(self, file_id: str, email: str, role: str = "reader") -> None:
        try:
            self.drive.permissions().create(
                fileId=file_id,
                body={"type": "user", "role": role, "emailAddress": email},
                fields="id",
            ).execute()
        except HttpError as e:
            _handle_drive_error(e)

        print(f"共有設定完了: {email} に {role} 権限を付与")

    def get_storage_analysis(self) -> list[StorageUsage]:
        usage_map: dict[str, dict[str, int]] = {}
        page_token: Optional[str] = None
        while True:
            try:
                response = (
                    self.drive.files()
                    .list(
                        q="trashed = false",
                        fields="nextPageToken, files(id, mimeType, size)",
                        pageSize=100,
                        pageToken=page_token,
                    )
                    .execute()
                )
            except HttpError as e:
                _handle_drive_error(e)

            items = response.get("files", [])
            for item in items:
                mime_type = item.get("mimeType", "unknown")
                size = int(item.get("size", 0))
                if mime_type not in usage_map:
                    usage_map[mime_type] = {"count": 0, "size": 0}
                usage_map[mime_type]["count"] += 1
                usage_map[mime_type]["size"] += size

            page_token = response.get("nextPageToken")
            if not page_token:
                break

        analysis = [
            StorageUsage(mime_type=mt, count=data["count"], total_size=data["size"])
            for mt, data in usage_map.items()
        ]
        analysis.sort(key=lambda x: x.total_size, reverse=True)
        return analysis

    def get_drive_quota(self) -> DriveQuota:
        try:
            response = (
                self.drive.about()
                .get(
                    fields="storageQuota(limit, usage, usageInDrive, usageInDriveTrash)"
                )
                .execute()
            )
        except HttpError as e:
            _handle_drive_error(e)

        quota = response.get("storageQuota", {})
        limit = int(quota.get("limit", 0))
        used = int(quota.get("usageInDrive", quota.get("usage", 0)))
        trash = int(quota.get("usageInDriveTrash", 0))
        return DriveQuota(
            storage_limit=limit,
            storage_used=used,
            storage_remaining=max(limit - used, 0),
            trash_size=trash,
        )

    def get_directory_usage(self, folder_id: str = "root") -> list[DirectoryUsage]:
        items: dict[str, FileNode] = {}
        items[folder_id] = FileNode(id=folder_id, name=folder_id, mime_type="folder")
        self._collect_tree(folder_id, items)
        self._accumulate(folder_id, items)
        return self._top_level_usage(folder_id, items)

    def _collect_tree(
        self, folder_id: str, items: dict[str, FileNode]
    ) -> None:
        page_token: Optional[str] = None
        while True:
            try:
                response = (
                    self.drive.files()
                    .list(
                        q=f"'{folder_id}' in parents and trashed = false",
                        fields="nextPageToken, files(id, name, mimeType, size, parents)",
                        pageSize=100,
                        pageToken=page_token,
                    )
                    .execute()
                )
            except HttpError as e:
                _handle_drive_error(e)

            for item in response.get("files", []):
                node = FileNode(
                    id=item["id"],
                    name=item["name"],
                    mime_type=item["mimeType"],
                    size=int(item.get("size", 0)) if item.get("size") else 0,
                    parents=item.get("parents", []),
                )
                items[node.id] = node
                if node.mime_type == "application/vnd.google-apps.folder":
                    self._collect_tree(node.id, items)

            page_token = response.get("nextPageToken")
            if not page_token:
                break

    def _accumulate(self, folder_id: str, items: dict[str, FileNode]) -> None:
        children_of: dict[str, list[FileNode]] = {}
        for node in items.values():
            for parent in node.parents:
                children_of.setdefault(parent, []).append(node)

        def visit(node_id: str) -> tuple[int, int, int]:
            node = items.get(node_id)
            if node is None:
                return (0, 0, 0)
            size = node.size or 0
            if node.mime_type == "application/vnd.google-apps.folder":
                file_count = 0
                folder_count = 1
            else:
                file_count = 1
                folder_count = 0
            for child in children_of.get(node_id, []):
                c_size, c_files, c_folders = visit(child.id)
                size += c_size
                file_count += c_files
                folder_count += c_folders
            node.size = size
            node.tv = (size, file_count, folder_count)
            return (size, file_count, folder_count)

        visit(folder_id)

    def _top_level_usage(
        self, folder_id: str, items: dict[str, FileNode]
    ) -> list[DirectoryUsage]:
        results: list[DirectoryUsage] = []
        root = items.get(folder_id)
        if root is None:
            return results
        for child in items.values():
            if child.id != folder_id and folder_id in child.parents:
                _, files_n, folders_n = getattr(child, "tv", (0, 0, 0))
                results.append(
                    DirectoryUsage(
                        id=child.id,
                        name=child.name,
                        total_size=child.size or 0,
                        file_count=files_n,
                        folder_count=folders_n,
                    )
                )
            elif child.id != folder_id and not child.parents:
                _, files_n, folders_n = getattr(child, "tv", (0, 0, 0))
                results.append(
                    DirectoryUsage(
                        id=child.id,
                        name=child.name,
                        total_size=child.size or 0,
                        file_count=files_n,
                        folder_count=folders_n,
                    )
                )
        results.sort(key=lambda x: x.total_size, reverse=True)
        return results

    def get_all_permissions(self) -> list[AccessPermission]:
        permissions: list[AccessPermission] = []
        page_token: Optional[str] = None
        while True:
            try:
                response = (
                    self.drive.files()
                    .list(
                        q="trashed = false",
                        fields="nextPageToken, files(id, name)",
                        pageSize=100,
                        pageToken=page_token,
                    )
                    .execute()
                )
            except HttpError as e:
                _handle_drive_error(e)

            items = response.get("files", [])
            for item in items:
                try:
                    perms = self.get_share_settings(item["id"])
                except ApiError:
                    continue
                for p in perms:
                    if p.email_address:
                        permissions.append(
                            AccessPermission(
                                email=p.email_address,
                                role=p.role,
                                type_=p.type_,
                                file_id=item["id"],
                                file_name=item["name"],
                            )
                        )

            page_token = response.get("nextPageToken")
            if not page_token:
                break

        return permissions

    def get_file_versions(self, file_id: str) -> list[FileVersion]:
        try:
            response = (
                self.drive.revisions()
                .list(
                    fileId=file_id,
                    fields="revisions(id, modifiedTime, size, lastModifyingUser)",
                )
                .execute()
            )
        except HttpError as e:
            _handle_drive_error(e)

        revisions = response.get("revisions", [])
        return [
            FileVersion(
                id=rev["id"],
                modified_time=rev.get("modifiedTime"),
                size=int(rev.get("size", 0)) if rev.get("size") else None,
                last_modifying_user=rev.get("lastModifyingUser", {}).get("emailAddress"),
            )
            for rev in revisions
        ]

    def backup_folder(self, folder_id: str, dest_folder_name: str) -> None:
        try:
            backup_folder = (
                self.drive.files()
                .create(
                    body={
                        "name": f"{dest_folder_name}_{datetime.now().strftime('%Y-%m-%d')}",
                        "mimeType": "application/vnd.google-apps.folder",
                    },
                    fields="id",
                )
                .execute()
            )
        except HttpError as e:
            _handle_drive_error(e)

        files = self.get_file_tree(folder_id, depth=1)
        for file_node in files:
            if file_node.mime_type != "application/vnd.google-apps.folder":
                self.copy_file(file_node.id, file_node.name, backup_folder["id"])

        print("バックアップ完了")
