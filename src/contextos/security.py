from __future__ import annotations

import os
import re
from pathlib import Path

SAFE_ID = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9._-]{0,126})$")

_SECRET_FILENAMES = {
    "credentials.json",
    "credentials.csv",
    "id_rsa",
    "id_dsa",
    "id_ecdsa",
    "id_ed25519",
    ".npmrc",
    ".pypirc",
    ".netrc",
    "htpasswd",
    "authorized_keys",
}

_SECRET_SUFFIXES = {".pem", ".key", ".p12", ".pfx", ".ks", ".jks"}

_SECRET_PATTERNS = [
    re.compile(
        r"(?i)(api[_-]?key|secret|password|passwd|token|authorization)\s*[:=]\s*[^\s,;]{8,}"
    ),
    re.compile(r"\bsk-[A-Za-z0-9_-]{20,}\b"),
    re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b"),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    re.compile(r"(?i)\bbearer\s+[A-Za-z0-9._\-+=/]{16,}"),
    re.compile(
        r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?-----END [A-Z ]*PRIVATE KEY-----",
        re.DOTALL,
    ),
]


class IngestError(ValueError):
    """Rejected ingest input (path, id, or secret file)."""


def safe_id(value: str | None, field: str = "id") -> str:
    text = (value or "").strip()
    if not text or not SAFE_ID.fullmatch(text) or text in {".", ".."}:
        raise IngestError(f"invalid {field}")
    if Path(text).name != text:
        raise IngestError(f"invalid {field}")
    return text


def slug_id(value: str, field: str = "id") -> str:
    text = (value or "").strip()
    if SAFE_ID.fullmatch(text):
        return text
    slug = re.sub(r"[^A-Za-z0-9._-]+", "-", text).strip("-._")
    slug = slug[:128]
    if not slug or not SAFE_ID.fullmatch(slug):
        raise IngestError(f"invalid {field}")
    return slug


def is_secret_filename(path: Path) -> bool:
    name = path.name.lower()
    if name in _SECRET_FILENAMES or name.startswith(".env"):
        return True
    return path.suffix.lower() in _SECRET_SUFFIXES


def redact_secrets(text: str) -> str:
    redacted = text
    for pattern in _SECRET_PATTERNS:
        redacted = pattern.sub("[REDACTED]", redacted)
    return redacted


def workspace_roots(config_root: Path, data_path: Path) -> list[Path]:
    roots = [config_root, Path.cwd(), data_path]
    extra = os.environ.get("CONTEXTOS_WORKSPACE", "").strip()
    if extra:
        roots.append(Path(extra))
    resolved: list[Path] = []
    seen: set[Path] = set()
    for root in roots:
        try:
            path = root.expanduser().resolve()
        except OSError:
            continue
        if path not in seen:
            seen.add(path)
            resolved.append(path)
    return resolved


def resolve_ingest_file(
    path: str | Path,
    *,
    config_root: Path,
    data_path: Path,
    workspace_only: bool,
) -> Path:
    candidate = Path(path).expanduser()
    if not candidate.is_absolute():
        candidate = (Path.cwd() / candidate).resolve()
    else:
        candidate = candidate.resolve()
    if not candidate.is_file():
        raise IngestError("ingest path is not a file")
    if is_secret_filename(candidate):
        raise IngestError("refusing to ingest a secret file")
    if candidate.suffix.lower() != ".json":
        raise IngestError("ingest path must be a JSON file")
    if workspace_only:
        if not any(candidate.is_relative_to(root) for root in workspace_roots(config_root, data_path)):
            raise IngestError("ingest path is outside the workspace")
    return candidate


def assert_under_data_dir(path: Path, data_path: Path) -> Path:
    resolved = path.resolve()
    root = data_path.expanduser().resolve()
    if not resolved.is_relative_to(root):
        raise IngestError("refusing to write outside the data directory")
    return resolved
