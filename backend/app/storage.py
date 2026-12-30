import hashlib
from pathlib import Path
from typing import BinaryIO

from app.config import settings

CHUNK = 1024 * 1024  # read uploads 1 MB at a time


class NotAPdf(Exception):
    pass


class UploadTooLarge(Exception):
    pass


def upload_root() -> Path:
    root = Path(settings.upload_dir)
    root.mkdir(parents=True, exist_ok=True)
    return root


def resolve_path(relative_path: str) -> Path:
    return upload_root() / relative_path


def delete_file(relative_path: str) -> None:
    resolve_path(relative_path).unlink(missing_ok=True)


def save_pdf(stream: BinaryIO, user_id, doc_id) -> tuple[str, int, str]:
    """Stream an upload to disk. Returns (relative_path, size_bytes, sha256)."""
    head = stream.read(5)
    if head != b"%PDF-":  # check the real file signature, not the filename
        raise NotAPdf

    relative = f"{user_id}/{doc_id}.pdf"  # we choose the name, never the user
    dest = resolve_path(relative)
    dest.parent.mkdir(parents=True, exist_ok=True)

    limit = settings.max_upload_mb * 1024 * 1024
    sha = hashlib.sha256(head)
    size = len(head)
    try:
        with open(dest, "wb") as out:
            out.write(head)
            while chunk := stream.read(CHUNK):
                size += len(chunk)
                if size > limit:
                    raise UploadTooLarge
                sha.update(chunk)
                out.write(chunk)
    except Exception:
        dest.unlink(missing_ok=True)  # never leave half-written files
        raise
    return relative, size, sha.hexdigest()