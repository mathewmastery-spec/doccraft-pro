def test_workspace_requires_verified_account(anon_client):
    assert anon_client.get("/api/workspace").status_code == 401
    assert anon_client.put("/api/workspace", json={"key": "primary", "workspace": {"savedAt": 1}}).status_code == 401


def test_workspace_autosave_round_trip_and_rejects_stale_snapshot(client):
    payload = {"version": 1, "savedAt": 200, "state": {"tool": "resume", "subType": "cv"}, "chat": [
        {"role": "user", "content": "I need a professional CV."},
        {"role": "assistant", "content": "Let's build it step by step."},
    ]}
    saved = client.put("/api/workspace", json={"key": "primary", "workspace": payload})
    assert saved.status_code == 200
    loaded = client.get("/api/workspace?key=primary")
    assert loaded.status_code == 200
    assert loaded.get_json()["workspace"] == payload
    stale = client.put("/api/workspace", json={"key": "primary", "workspace": {"savedAt": 100, "state": {}}})
    assert stale.status_code == 409
    assert stale.get_json()["conflict"] is True


def test_workspace_rejects_invalid_keys_and_oversized_payload(client):
    invalid = client.put("/api/workspace", json={"key": "../wallet", "workspace": {"savedAt": 1}})
    assert invalid.status_code == 400
    oversized = client.put("/api/workspace", json={"key": "primary", "workspace": {"savedAt": 2, "large": "x" * 800_001}})
    assert oversized.status_code == 413
