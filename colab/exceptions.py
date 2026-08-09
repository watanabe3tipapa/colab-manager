class ColabManagerError(Exception):
    """基底例外"""


class AuthError(ColabManagerError):
    """認証失敗"""


class ApiError(ColabManagerError):
    """Google API エラー"""


class FileNotFoundError(ApiError):
    """ファイル不在（404）"""


class PermissionDeniedError(ApiError):
    """権限不足（403）"""


class ConfigError(ColabManagerError):
    """設定ミス"""
