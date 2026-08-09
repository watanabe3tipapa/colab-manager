from colab.utils import format_bytes, mime_type_label, get_file_icon


class TestFormatBytes:
    def test_zero(self):
        assert format_bytes(0) == "0 B"

    def test_bytes(self):
        assert format_bytes(1) == "1.00 B"
        assert format_bytes(512) == "512.00 B"

    def test_kilobytes(self):
        assert format_bytes(1024) == "1.00 KB"
        assert format_bytes(1536) == "1.50 KB"

    def test_megabytes(self):
        assert format_bytes(1048576) == "1.00 MB"
        assert format_bytes(2097152) == "2.00 MB"

    def test_gigabytes(self):
        val = 3 * 1024 ** 3
        assert format_bytes(val) == "3.00 GB"

    def test_terabytes(self):
        val = 5 * 1024 ** 4
        assert format_bytes(val) == "5.00 TB"


class TestMimeTypeLabel:
    def test_folder(self):
        assert mime_type_label("application/vnd.google-apps.folder") == "フォルダ"

    def test_docs(self):
        assert mime_type_label("application/vnd.google-apps.document") == "Google Docs"

    def test_sheets(self):
        assert mime_type_label("application/vnd.google-apps.spreadsheet") == "Google Sheets"

    def test_slides(self):
        assert mime_type_label("application/vnd.google-apps.presentation") == "Google Slides"

    def test_image(self):
        assert mime_type_label("image/png") == "画像"
        assert mime_type_label("image/jpeg") == "画像"

    def test_video(self):
        assert mime_type_label("video/mp4") == "動画"

    def test_audio(self):
        assert mime_type_label("audio/mpeg") == "音声"

    def test_text(self):
        assert mime_type_label("text/plain") == "テキスト"

    def test_pdf(self):
        assert mime_type_label("application/pdf") == "PDF"

    def test_fallback(self):
        assert mime_type_label("application/octet-stream") == "octet-stream"


class TestGetFileIcon:
    def test_folder(self):
        assert get_file_icon("application/vnd.google-apps.folder") == "📁"

    def test_image(self):
        assert get_file_icon("image/png") == "🖼️"

    def test_video(self):
        assert get_file_icon("video/mp4") == "🎬"

    def test_audio(self):
        assert get_file_icon("audio/mpeg") == "🎵"

    def test_other(self):
        assert get_file_icon("text/plain") == "📄"
        assert get_file_icon("application/pdf") == "📄"
