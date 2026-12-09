"""Google Drive connector account scoping, bounds, and validation tests."""
import pytest
from fastapi import HTTPException
import connectors_drive_api as drive


def test_search_rejects_control_characters(monkeypatch):
    monkeypatch.setattr(drive, "_account", lambda authorization: {"user_id": "acct-a"})
    req = drive.DriveSearchRequest(query="hello\\nworld")
    with pytest.raises(HTTPException) as error:
        drive.search_files(req, authorization="token")
    assert error.value.status_code == 422


def test_search_uses_account_scope_and_bounds(monkeypatch):
    monkeypatch.setattr(drive, "_account", lambda authorization: {"user_id": "acct-a"})
    class Files:
        def list(self, **kwargs):
            assert kwargs["pageSize"] == 3
            assert kwargs["q"] == "trashed = false and name contains 'report'"
            class Result:
                def execute(self):
                    return {"files": [{"id": "f1", "name": "report", "mimeType": "text/plain", "size": "42"}]}
            return Result()
    class Service:
        def files(self): return Files()
    monkeypatch.setattr(drive, "_drive_service", lambda user_id: (assert_account(user_id) or Service()))
    result = drive.search_files(drive.DriveSearchRequest(query="report", count=3), authorization="token")
    assert result["account_id"] == "acct-a"
    assert result["files"][0]["size"] == 42


def assert_account(user_id):
    assert user_id == "acct-a"


def test_metadata_rejects_invalid_file_id(monkeypatch):
    monkeypatch.setattr(drive, "_account", lambda authorization: {"user_id": "acct-a"})
    with pytest.raises(HTTPException) as error:
        drive.read_file_metadata("../secret", authorization="token")
    assert error.value.status_code == 422
