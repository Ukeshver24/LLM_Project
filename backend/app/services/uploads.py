"""Saving and validating uploaded astronomy files.

Rules:
- Only known extensions are accepted (FITS images/tables and text catalogues).
- Files are streamed to disk in chunks and rejected if they exceed MAX_UPLOAD_MB.
- The content must match the extension (FITS must start with "SIMPLE  =",
  text tables must be readable UTF-8 text).
- Files are stored under a random id, never under the user's file name, so a
  name like "../../secret.txt" cannot escape the uploads folder.
- A small JSON "metadata" file is saved next to each upload.
"""

from __future__ import annotations

import json
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import BinaryIO, Literal

from pydantic import BaseModel

from app.config import get_settings

# extension -> kind of file
ALLOWED_EXTENSIONS: dict[str, str] = {
    ".fits": "fits",
    ".fit": "fits",
    ".fts": "fits",
    ".csv": "table",
    ".tsv": "table",
    ".txt": "table",
}

FITS_MAGIC = b"SIMPLE  ="  # every valid FITS file starts with this header card
FITS_BLOCK = 2880  # FITS files are made of 2880-byte blocks
CHUNK_SIZE = 1024 * 1024  # read 1 MB at a time
HEAD_SIZE = 64 * 1024  # bytes kept in memory for content checks
_ID_PATTERN = re.compile(r"[0-9a-f]{32}")

LogLevel = Literal["INFO", "SUCCESS", "WARNING", "ERROR"]


class UploadError(Exception):
    """A problem with an upload that should be shown to the user."""

    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


class LogEntry(BaseModel):
    time: datetime
    level: LogLevel
    message: str


class UploadRecord(BaseModel):
    id: str
    original_name: str
    stored_name: str
    kind: Literal["fits", "table"]
    size_bytes: int
    uploaded_at: datetime


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _human_size(size: int) -> str:
    if size < 1024:
        return f"{size} B"
    if size < 1024 * 1024:
        return f"{size / 1024:.1f} KB"
    return f"{size / 1024 / 1024:.1f} MB"


def upload_dir() -> Path:
    settings = get_settings()
    folder = settings.resolve(Path(settings.upload_dir))
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def clean_file_name(name: str) -> str:
    """Keep only the last part of a path and trim it to a sensible length."""
    base = name.replace("\\", "/").split("/")[-1].strip()
    return base[:200] or "unnamed"


def _check_fits(head: bytes, size: int, log: list[LogEntry]) -> None:
    if not head.startswith(FITS_MAGIC):
        raise UploadError(
            "This does not look like a FITS file: a FITS file must start with 'SIMPLE  ='."
        )
    log.append(LogEntry(time=_now(), level="SUCCESS", message="FITS signature found (SIMPLE)."))
    if size % FITS_BLOCK != 0:
        log.append(
            LogEntry(
                time=_now(),
                level="WARNING",
                message=(
                    f"File size is not a multiple of {FITS_BLOCK} bytes; "
                    "the FITS file may be incomplete."
                ),
            )
        )


def _check_text_table(head: bytes, full: bool, log: list[LogEntry]) -> None:
    if b"\x00" in head:
        raise UploadError("This file contains binary data; expected a text table (CSV/TSV/TXT).")
    # If we only kept the start of a big file, the last few bytes may be half of
    # a multi-byte character, so leave them out of the check.
    sample = head if full else head[:-4]
    try:
        text = sample.decode("utf-8")
    except UnicodeDecodeError:
        raise UploadError("This file is not readable UTF-8 text.") from None
    lines = [ln for ln in text.splitlines() if ln.strip() and not ln.lstrip().startswith("#")]
    if not lines:
        raise UploadError("The file has no data lines (only blank or '#' comment lines).")
    log.append(LogEntry(time=_now(), level="SUCCESS", message="Readable text table."))


def save_upload(file: BinaryIO, filename: str) -> tuple[UploadRecord, list[LogEntry]]:
    """Validate and store an uploaded file. Raises UploadError on any problem."""
    settings = get_settings()
    log: list[LogEntry] = []

    name = clean_file_name(filename)
    ext = Path(name).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        allowed = ", ".join(ALLOWED_EXTENSIONS)
        raise UploadError(f"File type '{ext or 'none'}' is not supported. Allowed: {allowed}.")
    kind = ALLOWED_EXTENSIONS[ext]
    log.append(LogEntry(time=_now(), level="INFO", message=f"Received '{name}'."))

    max_bytes = settings.max_upload_mb * 1024 * 1024
    file_id = uuid.uuid4().hex
    folder = upload_dir()
    dest = folder / f"{file_id}{ext}"
    partial = folder / f"{file_id}{ext}.part"

    size = 0
    head = b""
    try:
        with partial.open("wb") as out:
            while chunk := file.read(CHUNK_SIZE):
                size += len(chunk)
                if size > max_bytes:
                    raise UploadError(
                        f"File is larger than the {settings.max_upload_mb} MB limit.", 413
                    )
                if len(head) < HEAD_SIZE:
                    head += chunk[: HEAD_SIZE - len(head)]
                out.write(chunk)

        if size == 0:
            raise UploadError("The file is empty.")
        log.append(LogEntry(time=_now(), level="INFO", message=f"Size: {_human_size(size)}."))

        if kind == "fits":
            _check_fits(head, size, log)
        else:
            _check_text_table(head, full=size <= HEAD_SIZE, log=log)

        partial.replace(dest)
    except BaseException:
        partial.unlink(missing_ok=True)
        raise

    record = UploadRecord(
        id=file_id,
        original_name=name,
        stored_name=dest.name,
        kind=kind,  # type: ignore[arg-type]
        size_bytes=size,
        uploaded_at=_now(),
    )
    (folder / f"{file_id}.json").write_text(record.model_dump_json(indent=2), encoding="utf-8")
    log.append(LogEntry(time=_now(), level="SUCCESS", message="Upload saved."))
    return record, log


def list_uploads() -> list[UploadRecord]:
    """All saved uploads, newest first. Broken metadata files are skipped."""
    records = []
    for meta in upload_dir().glob("*.json"):
        try:
            record = UploadRecord.model_validate(json.loads(meta.read_text(encoding="utf-8")))
        except (ValueError, OSError):
            continue
        if (upload_dir() / record.stored_name).exists():
            records.append(record)
    return sorted(records, key=lambda r: r.uploaded_at, reverse=True)


def get_upload(file_id: str) -> UploadRecord:
    if not _ID_PATTERN.fullmatch(file_id):
        raise UploadError("Upload not found.", 404)
    meta = upload_dir() / f"{file_id}.json"
    if not meta.exists():
        raise UploadError("Upload not found.", 404)
    return UploadRecord.model_validate(json.loads(meta.read_text(encoding="utf-8")))


def upload_path(record: UploadRecord) -> Path:
    return upload_dir() / record.stored_name


def delete_upload(file_id: str) -> None:
    record = get_upload(file_id)
    upload_path(record).unlink(missing_ok=True)
    (upload_dir() / f"{file_id}.json").unlink(missing_ok=True)
