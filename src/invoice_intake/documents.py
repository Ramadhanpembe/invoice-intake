import base64
from pathlib import Path

MEDIA_TYPES = {
    ".pdf": "application/pdf",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png"
}


def content_block(path: Path) -> dict:
    media_type = MEDIA_TYPES.get(path.suffix.lower())
    if media_type is None:
        raise ValueError(f"{path.name}: unsupported file type {path.suffix}")

    block_type = "document" if media_type == "application/pdf" else "image"
    data = base64.standard_b64encode(path.read_bytes()).decode("utf-8")

    return {
        "type": block_type,
        "source": {"type": "base64", "media_type": media_type, "data": data}
    }
