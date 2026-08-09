from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest
from google.oauth2.credentials import Credentials

from colab.drive_service import DriveService


@pytest.fixture
def mock_credentials() -> Credentials:
    creds = MagicMock(spec=Credentials)
    creds.token = "mock-token"
    creds.valid = True
    creds.expired = False
    creds.refresh_token = "mock-refresh"
    return creds


@pytest.fixture
def mock_drive_service(mock_credentials) -> DriveService:
    with patch("googleapiclient.discovery.build") as mock_build:
        mock_drive = MagicMock()
        mock_build.return_value = mock_drive
        service = DriveService(mock_credentials)
        service.drive = mock_drive
        yield service


def _make_file_response(
    file_id: str = "file_1",
    name: str = "test.txt",
    mime_type: str = "text/plain",
    size: int = 1024,
    modified_time: str = "2026-01-01T00:00:00.000Z",
    parents: list[str] | None = None,
    md5_checksum: str | None = None,
) -> dict:
    result = {
        "id": file_id,
        "name": name,
        "mimeType": mime_type,
        "size": str(size),
        "modifiedTime": modified_time,
        "parents": parents or [],
    }
    if md5_checksum:
        result["md5Checksum"] = md5_checksum
    return result


@pytest.fixture
def make_file():
    return _make_file_response
