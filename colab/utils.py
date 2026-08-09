def format_bytes(bytes_: int) -> str:
    if bytes_ == 0:
        return "0 B"
    k = 1024
    sizes = ["B", "KB", "MB", "GB", "TB"]
    i = int(__import__("math").floor(__import__("math").log(bytes_) / __import__("math").log(k)))
    return f"{bytes_ / (k ** i):.2f} {sizes[i]}"


def mime_type_label(mime_type: str) -> str:
    if mime_type == "application/vnd.google-apps.folder":
        return "フォルダ"
    if mime_type == "application/vnd.google-apps.document":
        return "Google Docs"
    if mime_type == "application/vnd.google-apps.spreadsheet":
        return "Google Sheets"
    if mime_type == "application/vnd.google-apps.presentation":
        return "Google Slides"
    if mime_type.startswith("image/"):
        return "画像"
    if mime_type.startswith("video/"):
        return "動画"
    if mime_type.startswith("audio/"):
        return "音声"
    if mime_type.startswith("text/"):
        return "テキスト"
    if mime_type == "application/pdf":
        return "PDF"
    return mime_type.split("/")[-1] if "/" in mime_type else mime_type


def get_file_icon(mime_type: str) -> str:
    if mime_type == "application/vnd.google-apps.folder":
        return "📁"
    if mime_type.startswith("image/"):
        return "🖼️"
    if mime_type.startswith("video/"):
        return "🎬"
    if mime_type.startswith("audio/"):
        return "🎵"
    return "📄"
