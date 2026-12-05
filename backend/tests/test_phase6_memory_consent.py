import json
from types import SimpleNamespace

import companion_brain as brain


def _fake_provider(monkeypatch, captured):
    monkeypatch.setattr(brain, "_provider_candidates", lambda: [{
        "name": "test", "api_key": "test-key",
        "base_url": "https://example.invalid/v1", "model": "test-model",
    }])

    class FakeCompletions:
        def create(self, **kwargs):
            captured.update(kwargs)
            payload = {
                "answer": "I will respect your memory setting.",
                "memory_candidates": [{
                    "key": "preferred_response_style",
                    "category": "preference",
                    "content": "Prefers concise, practical answers",
                }],
                "task_plan": None,
            }
            return SimpleNamespace(choices=[SimpleNamespace(
                message=SimpleNamespace(content=json.dumps(payload))
            )])

    class FakeClient:
        def __init__(self, **kwargs):
            self.chat = SimpleNamespace(completions=FakeCompletions())

    monkeypatch.setattr(brain, "OpenAI", FakeClient)


def test_automatic_memory_capture_and_recall_are_off_by_default(tmp_path, monkeypatch):
    monkeypatch.setattr(brain, "MEMORY_DB", tmp_path / "memory.sqlite3")
    captured = {}
    _fake_provider(monkeypatch, captured)

    result = brain.answer_companion(
        "I prefer concise, practical answers.",
        recent_interactions=[],
        user_id="account-a",
    )

    assert result["success"] is True
    assert result["memories_updated"] == 0
    assert brain.get_companion_memories(user_id="account-a") == []
    prompt = captured["messages"][0]["content"]
    payload = json.loads(captured["messages"][1]["content"])
    assert "memory_enabled is False" in prompt
    assert payload["stored_memories"] == []


def test_explicit_opt_in_enables_memory_capture_and_recall(tmp_path, monkeypatch):
    monkeypatch.setattr(brain, "MEMORY_DB", tmp_path / "memory.sqlite3")
    brain.set_memory_enabled("account-a", True)
    captured = {}
    _fake_provider(monkeypatch, captured)

    result = brain.answer_companion(
        "I prefer concise, practical answers.",
        recent_interactions=[],
        user_id="account-a",
    )

    memories = brain.get_companion_memories(user_id="account-a")
    assert result["success"] is True
    assert result["memories_updated"] == 1
    assert len(memories) == 1
    assert memories[0]["content"] == "Prefers concise, practical answers"
    assert "memory_enabled is True" in captured["messages"][0]["content"]


def test_disabling_memory_preserves_saved_items_but_stops_recall_and_capture(tmp_path, monkeypatch):
    monkeypatch.setattr(brain, "MEMORY_DB", tmp_path / "memory.sqlite3")
    brain.set_memory_enabled("account-a", True)
    brain._save_memory_candidates([{
        "key": "existing_preference",
        "category": "preference",
        "content": "Prefers dark interface themes",
    }], user_id="account-a")
    brain.set_memory_enabled("account-a", False)

    captured = {}
    _fake_provider(monkeypatch, captured)
    result = brain.answer_companion(
        "I also prefer concise answers.",
        recent_interactions=[],
        user_id="account-a",
    )

    assert result["memories_updated"] == 0
    assert len(brain.get_companion_memories(user_id="account-a")) == 1
    payload = json.loads(captured["messages"][1]["content"])
    assert payload["stored_memories"] == []


def test_memory_metadata_and_expiry_are_account_scoped_and_applied(tmp_path, monkeypatch):
    monkeypatch.setattr(brain, "MEMORY_DB", tmp_path / "memory.sqlite3")
    brain._save_memory_candidates([{
        "key": "manual_note",
        "category": "preference",
        "content": "Prefers dark interface themes",
        "source": "manual",
        "confidence": 0.98,
    }], user_id="account-a")
    active = brain.get_companion_memories(user_id="account-a")
    assert len(active) == 1
    assert active[0]["source"] == "manual"
    assert active[0]["confidence"] == 0.98
    assert active[0]["expires_at"] is None

    brain._save_memory_candidates([{
        "key": "expired_note",
        "category": "other",
        "content": "Old temporary note",
        "source": "conversation",
        "confidence": 0.4,
        "expires_at": "2000-01-01T00:00:00+00:00",
    }], user_id="account-a")
    active = brain.get_companion_memories(user_id="account-a")
    assert {item["memory_key"] for item in active} == {"manual_note"}
    assert brain.get_companion_memories(user_id="account-b") == []


def test_exact_content_duplicates_are_deduplicated_per_account(tmp_path, monkeypatch):
    monkeypatch.setattr(brain, "MEMORY_DB", tmp_path / "memory.sqlite3")
    first = brain._save_memory_candidates([{
        "key": "pref_a", "category": "preference",
        "content": "Prefers concise answers",
    }], user_id="account-a")
    duplicate = brain._save_memory_candidates([{
        "key": "model_generated_other_key", "category": "preference",
        "content": "  PREFERS   concise answers  ",
    }], user_id="account-a")
    isolated = brain._save_memory_candidates([{
        "key": "pref_b", "category": "preference",
        "content": "Prefers concise answers",
    }], user_id="account-b")

    assert first == duplicate == isolated == 1
    assert len(brain.get_companion_memories(user_id="account-a")) == 1
    assert len(brain.get_companion_memories(user_id="account-b")) == 1


def test_same_stable_key_updates_existing_memory_without_duplicate(tmp_path, monkeypatch):
    monkeypatch.setattr(brain, "MEMORY_DB", tmp_path / "memory.sqlite3")
    brain._save_memory_candidates([{
        "key": "preferred_response_style", "category": "preference",
        "content": "Prefers concise answers",
    }], user_id="account-a")
    brain._save_memory_candidates([{
        "key": "preferred_response_style", "category": "preference",
        "content": "Prefers detailed explanations",
    }], user_id="account-a")

    memories = brain.get_companion_memories(user_id="account-a")
    assert len(memories) == 1
    assert memories[0]["content"] == "Prefers detailed explanations"



def test_manual_memory_is_protected_from_automatic_conflicting_candidates(tmp_path, monkeypatch):
    monkeypatch.setattr(brain, "MEMORY_DB", tmp_path / "memory.sqlite3")
    brain._save_memory_candidates([{
        "key": "preferred_style", "category": "preference",
        "content": "Prefers concise answers", "source": "manual", "confidence": 1.0,
    }], user_id="account-a")

    handled = brain._save_memory_candidates([{
        "key": "preferred_style", "category": "preference",
        "content": "Prefers long detailed answers", "source": "model", "confidence": 0.7,
    }], user_id="account-a")

    memories = brain.get_companion_memories(user_id="account-a")
    assert handled == 1
    assert len(memories) == 1
    assert memories[0]["content"] == "Prefers concise answers"
    assert memories[0]["source"] == "manual"
    assert memories[0]["confidence"] == 1.0


def test_manual_candidate_can_explicitly_replace_prior_automatic_memory(tmp_path, monkeypatch):
    monkeypatch.setattr(brain, "MEMORY_DB", tmp_path / "memory.sqlite3")
    brain._save_memory_candidates([{
        "key": "preferred_style", "category": "preference",
        "content": "Prefers concise answers", "source": "model", "confidence": 0.7,
    }], user_id="account-a")
    brain._save_memory_candidates([{
        "key": "preferred_style", "category": "preference",
        "content": "Prefers detailed answers", "source": "manual", "confidence": 1.0,
    }], user_id="account-a")

    memories = brain.get_companion_memories(user_id="account-a")
    assert len(memories) == 1
    assert memories[0]["content"] == "Prefers detailed answers"
    assert memories[0]["source"] == "manual"
    assert memories[0]["confidence"] == 1.0
