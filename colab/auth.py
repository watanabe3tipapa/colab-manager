import json
import os
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow

from colab.exceptions import AuthError, ConfigError

SCOPES = [
    "https://www.googleapis.com/auth/drive",
    "https://www.googleapis.com/auth/drive.file",
    "https://www.googleapis.com/auth/drive.metadata.readonly",
]

TOKEN_DIR = Path.home() / ".colab-manager"
TOKEN_PATH = TOKEN_DIR / "token.json"


def _is_colab() -> bool:
    try:
        import google.colab  # noqa: F401
        return True
    except ImportError:
        return False


def _authenticate_colab() -> Credentials:
    from google.colab import auth
    auth.authenticate_user()
    import google.auth
    credentials, _ = google.auth.default()
    return credentials


def _authenticate_local() -> Credentials:
    credentials = None

    if TOKEN_PATH.exists():
        with open(TOKEN_PATH) as f:
            credentials = Credentials.from_authorized_user_info(json.load(f), SCOPES)

    if credentials and credentials.valid:
        return credentials

    if credentials and credentials.expired and credentials.refresh_token:
        credentials.refresh(Request())
        _save_token(credentials)
        return credentials

    CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID", "")
    CLIENT_SECRET = os.getenv("GOOGLE_CLIENT_SECRET", "")
    if not CLIENT_ID or not CLIENT_SECRET:
        raise ConfigError(
            "ローカル認証には GOOGLE_CLIENT_ID と GOOGLE_CLIENT_SECRET が必要です。\n"
            "export GOOGLE_CLIENT_ID=xxx\n"
            "export GOOGLE_CLIENT_SECRET=yyy"
        )

    flow = InstalledAppFlow.from_client_config(
        {
            "installed": {
                "client_id": CLIENT_ID,
                "client_secret": CLIENT_SECRET,
                "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                "token_uri": "https://oauth2.googleapis.com/token",
                "redirect_uris": ["http://localhost"],
            }
        },
        SCOPES,
    )
    credentials = flow.run_local_server(port=0, open_browser=True)
    _save_token(credentials)
    return credentials


def _save_token(credentials: Credentials) -> None:
    TOKEN_DIR.mkdir(parents=True, exist_ok=True)
    token_data = {
        "token": credentials.token,
        "refresh_token": credentials.refresh_token,
        "token_uri": credentials.token_uri,
        "client_id": credentials.client_id,
        "client_secret": credentials.client_secret,
        "scopes": credentials.scopes,
    }
    with open(TOKEN_PATH, "w") as f:
        json.dump(token_data, f, indent=2)


def authenticate() -> Credentials:
    if _is_colab():
        try:
            return _authenticate_colab()
        except Exception as e:
            raise AuthError(f"Colab 認証に失敗しました: {e}") from e
    try:
        return _authenticate_local()
    except AuthError:
        raise
    except Exception as e:
        raise AuthError(f"ローカル認証に失敗しました: {e}") from e
