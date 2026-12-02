"""Least-privilege access to known Windows user folders.

Only directory metadata is returned. The helper never reads file contents,
follows a symlink outside the selected root, or accepts arbitrary absolute paths.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any


KNOWN_FOLDERS = {
    "desktop": "Desktop",
    "documents": "Documents",
    "downloads": "Downloads",
}
MAX_ENTRIES = 100


class FileAccessError(ValueError):
    """Raised when a requested folder is outside the supported safe boundary."""


def resolve_known_folder(root: str, relative_path: str = ".") -> Path:
    if not isinstance(root, str) or root not in KNOWN_FOLDERS:
        raise FileAccessError("Choose Desktop, Documents, or Downloads as the folder root.")
    if not isinstance(relative_path, str) or len(relative_path) > 512:
        raise FileAccessError("Folder path must be a short relative path.")
    from pathlib import PureWindowsPath
    windows_candidate = PureWindowsPath(relative_path)
    candidate = Path(relative_path)
    if windows_candidate.is_absolute() or windows_candidate.drive or candidate.is_absolute() or any(part in {"..", ""} for part in candidate.parts):
        if relative_path not in {"", "."}:
            raise FileAccessError("Absolute paths and parent-folder traversal are not allowed.")
    try:
        base = (Path.home() / KNOWN_FOLDERS[root]).resolve(strict=True)
        if not base.is_dir():
            raise FileAccessError("The selected known folder is not a directory.")
        target = (base if relative_path in {"", "."} else base.joinpath(candidate)).resolve(strict=True)
    except OSError as exc:
        raise FileAccessError("The selected known folder or subfolder does not exist or cannot be accessed.") from exc
    try:
        target.relative_to(base)
    except ValueError as exc:
        raise FileAccessError("The requested folder resolves outside the selected known folder.") from exc
    if not target.is_dir():
        raise FileAccessError("The selected path is not a directory.")
    return target


def list_known_folder(root: str, relative_path: str = ".") -> dict[str, Any]:
    target = resolve_known_folder(root, relative_path)
    entries: list[dict[str, Any]] = []
    try:
        children = sorted(target.iterdir(), key=lambda item: item.name.casefold())
    except OSError as exc:
        raise FileAccessError("Windows could not list the selected folder.") from exc

    for item in children[:MAX_ENTRIES]:
        try:
            if item.is_symlink():
                kind = "symlink"
                size = None
            elif item.is_dir():
                kind = "folder"
                size = None
            elif item.is_file():
                kind = "file"
                size = item.stat(follow_symlinks=False).st_size
            else:
                kind = "other"
                size = None
            entries.append({"name": item.name[:255], "kind": kind, "size_bytes": size})
        except OSError:
            entries.append({"name": item.name[:255], "kind": "unavailable", "size_bytes": None})

    return {
        "root": root,
        "relative_path": relative_path if relative_path not in {"", "."} else ".",
        "entry_count": len(entries),
        "truncated": len(children) > MAX_ENTRIES,
        "entries": entries,
    }
