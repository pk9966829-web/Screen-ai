from __future__ import annotations

from pathlib import Path

import pytest

from desktop.file_access import FileAccessError, list_known_folder, resolve_known_folder


def _make_roots(tmp_path: Path, monkeypatch):
    for folder in ("Desktop", "Documents", "Downloads"):
        (tmp_path / folder).mkdir()
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: tmp_path))


def test_lists_only_names_and_basic_metadata_in_known_folder(tmp_path, monkeypatch):
    _make_roots(tmp_path, monkeypatch)
    docs = tmp_path / "Documents"
    (docs / "notes.txt").write_text("private contents must not be returned", encoding="utf-8")
    (docs / "Projects").mkdir()

    result = list_known_folder("documents")

    assert result["root"] == "documents"
    assert result["entry_count"] == 2
    assert result["entries"] == [
        {"name": "notes.txt", "kind": "file", "size_bytes": len("private contents must not be returned")},
        {"name": "Projects", "kind": "folder", "size_bytes": None},
    ]
    assert "private contents" not in repr(result)


def test_rejects_absolute_paths_parent_traversal_and_unknown_roots(tmp_path, monkeypatch):
    _make_roots(tmp_path, monkeypatch)
    for root, relative in (
        ("documents", "../Desktop"),
        ("documents", "C:Windows\\\\System32"),
        ("documents", str(tmp_path / "Desktop")),
        ("system", "."),
    ):
        with pytest.raises(FileAccessError):
            resolve_known_folder(root, relative)


def test_listing_is_bounded_to_one_hundred_entries(tmp_path, monkeypatch):
    _make_roots(tmp_path, monkeypatch)
    docs = tmp_path / "Documents"
    for index in range(105):
        (docs / f"file-{index:03}.txt").touch()

    result = list_known_folder("documents")

    assert result["entry_count"] == 30
    assert result["truncated"] is True
