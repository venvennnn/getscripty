from pathlib import Path

ALLOWED_EXTENSIONS: dict[str, set[str]] = {
    "video": {".mp4", ".mov", ".webm", ".mkv"},
    "image": {".png", ".jpg", ".jpeg", ".webp"},
    "script": {".txt", ".md", ".srt", ".vtt"},
    "brief": {".txt", ".md"},
    "product_photo": {".png", ".jpg", ".jpeg", ".webp"},
    "logo": {".png", ".jpg", ".jpeg", ".webp"},
}

ALLOWED_CONTENT_TYPES: dict[str, set[str]] = {
    "video": {"video/mp4", "video/quicktime", "video/webm", "video/x-matroska"},
    "image": {"image/png", "image/jpeg", "image/webp"},
    "script": {"text/plain", "text/markdown", "application/x-subrip", "text/vtt"},
    "brief": {"text/plain", "text/markdown"},
    "product_photo": {"image/png", "image/jpeg", "image/webp"},
    "logo": {"image/png", "image/jpeg", "image/webp"},
}


def clean_filename(filename: str) -> str:
    name = Path(filename).name.strip()
    if not name or name in {".", ".."}:
        raise ValueError("Choose a file name.")
    if len(name) > 200:
        raise ValueError("That file name is too long.")
    return name


def extension_for(kind: str, filename: str, content_type: str) -> str:
    ext = Path(filename).suffix.lower()
    allowed = ALLOWED_EXTENSIONS.get(kind)
    if allowed is None or ext not in allowed:
        raise ValueError("This file type is not accepted for this asset.")
    if content_type in {"", "application/octet-stream"}:
        return ext
    if content_type not in ALLOWED_CONTENT_TYPES[kind]:
        raise ValueError("This content type is not accepted for this asset.")
    return ext
