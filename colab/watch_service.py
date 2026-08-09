from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any, Generator, Optional

from googleapiclient.errors import HttpError

from colab.drive_service import DriveService
from colab.exceptions import ApiError


@dataclass
class ChangeEvent:
    type_: str
    file_id: str
    file_name: Optional[str] = None
    trashed: bool = False
    mime_type: Optional[str] = None
    time: Optional[str] = None


class WatchService:
    def __init__(self, drive_service: DriveService) -> None:
        self.drive = drive_service.drive
        self.drive_service = drive_service

    def get_start_page_token(self) -> str:
        try:
            response = self.drive.changes().getStartPageToken().execute()
            return response.get("startPageToken", "1")
        except HttpError as e:
            raise ApiError(f"開始トークン取得失敗: {e}") from e

    def watch_changes(
        self,
        page_token: str,
        interval: int = 60,
        max_polls: Optional[int] = None,
    ) -> Generator[list[ChangeEvent], None, None]:
        poll_count = 0
        while max_polls is None or poll_count < max_polls:
            try:
                response = (
                    self.drive.changes()
                    .list(
                        pageToken=page_token,
                        spaces="drive",
                        fields="changes(fileId, file(name, mimeType), trashed, time), newStartPageToken",
                        pageSize=100,
                    )
                    .execute()
                )
            except HttpError as e:
                raise ApiError(f"変更検知エラー: {e}") from e

            events: list[ChangeEvent] = []
            for change in response.get("changes", []):
                file_data = change.get("file", {})
                events.append(
                    ChangeEvent(
                        type_="deleted" if change.get("trashed", False) else "modified",
                        file_id=change["fileId"],
                        file_name=file_data.get("name"),
                        trashed=change.get("trashed", False),
                        mime_type=file_data.get("mimeType"),
                        time=change.get("time"),
                    )
                )

            if events:
                yield events

            page_token = response.get("newStartPageToken", page_token)
            poll_count += 1

            if max_polls is not None and poll_count >= max_polls:
                break

            time.sleep(interval)

    def watch_folder(
        self,
        folder_id: str,
        page_token: str,
        interval: int = 60,
        max_polls: Optional[int] = None,
    ) -> Generator[list[ChangeEvent], None, None]:
        poll_count = 0
        folder_children: set[str] = set()
        try:
            initial = self.drive_service.get_file_tree(folder_id, 1)
            for node in initial:
                folder_children.add(node.id)
        except Exception:
            pass

        while max_polls is None or poll_count < max_polls:
            try:
                response = (
                    self.drive.changes()
                    .list(
                        pageToken=page_token,
                        spaces="drive",
                        fields="changes(fileId, file(name, mimeType, parents), trashed, time), newStartPageToken",
                        pageSize=100,
                    )
                    .execute()
                )
            except HttpError as e:
                raise ApiError(f"変更検知エラー: {e}") from e

            events: list[ChangeEvent] = []
            for change in response.get("changes", []):
                file_data = change.get("file", {})
                parents = file_data.get("parents", [])

                in_folder = folder_id in parents or change["fileId"] in folder_children

                if change.get("trashed", False):
                    if change["fileId"] in folder_children:
                        in_folder = True
                        folder_children.discard(change["fileId"])

                if in_folder:
                    events.append(
                        ChangeEvent(
                            type_="deleted" if change.get("trashed", False) else "modified",
                            file_id=change["fileId"],
                            file_name=file_data.get("name"),
                            trashed=change.get("trashed", False),
                            mime_type=file_data.get("mimeType"),
                            time=change.get("time"),
                        )
                    )
                    if not change.get("trashed", False) and not change["fileId"] in folder_children:
                        folder_children.add(change["fileId"])

            if events:
                yield events

            page_token = response.get("newStartPageToken", page_token)
            poll_count += 1

            if max_polls is not None and poll_count >= max_polls:
                break

            time.sleep(interval)
