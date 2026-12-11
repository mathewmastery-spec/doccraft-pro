def test_care_is_embedded_in_main_workspace(client):
    response = client.get("/")
    assert response.status_code == 200
    assert b"DocCraft Care" in response.data
    assert b"AI assistance" in response.data
    assert b'id="carePopupBackdrop"' in response.data
    assert b'id="careOpen"' in response.data
    assert b'role="dialog"' in response.data


def test_care_has_no_standalone_page(client):
    response = client.get("/care")
    assert response.status_code == 404


def test_care_rejects_empty_message(client):
    response = client.post("/api/care/chat", json={"message": "   "})
    assert response.status_code == 400
    assert response.get_json()["success"] is False


def test_care_rejects_oversized_message(client):
    response = client.post("/api/care/chat", json={"message": "x" * 5001})
    assert response.status_code == 413


def test_care_rejects_invalid_history(client):
    response = client.post(
        "/api/care/chat",
        json={"message": "Can you help?", "history": "not-a-list"},
    )
    assert response.status_code == 400


def test_care_returns_ai_reply_without_wallet_dependency(client, app, monkeypatch):
    from types import SimpleNamespace
    import care_routes

    class FakeCompletions:
        @staticmethod
        def create(**kwargs):
            assert kwargs["messages"][-1]["content"] == "Please help me organise my experience."
            return SimpleNamespace(
                choices=[SimpleNamespace(message=SimpleNamespace(content="Let's organise it step by step."))]
            )

    class FakeOpenAI:
        def __init__(self, **kwargs):
            self.chat = SimpleNamespace(completions=FakeCompletions())

    monkeypatch.setattr(care_routes, "OpenAI", FakeOpenAI)
    app.config.update({"AI_PROVIDER": "openai", "OPENAI_API_KEY": "test-key"})

    response = client.post(
        "/api/care/chat",
        json={"message": "Please help me organise my experience.", "history": [], "context": {}},
    )

    assert response.status_code == 200
    assert response.get_json() == {
        "success": True,
        "reply": "Let's organise it step by step.",
    }


def test_career_mode_switch_is_home_level_and_preserves_document_studio(client):
    response = client.get("/")
    assert response.status_code == 200
    page = response.data
    assert b'class="nav-workspaces"' in page
    assert b'data-mode-choice="documents"' in page
    assert b'data-mode-choice="career"' in page
    assert b'DOCUMENT STUDIO' in page
    assert b'SMART POTENTIAL LAB' in page
    assert b'id="documentStudioHome"' in page
    assert b'id="careerLaunchHome"' in page
    assert b'id="appScreen"' in page
    assert b"function switchProductMode(mode)" in page
    assert b"function startCareerResume()" in page
    assert b"function startCareerCoverLetter()" in page
    assert b"career_opportunity" in page


def test_career_opportunity_context_is_bounded_and_not_applicant_fact(client, app, monkeypatch):
    from types import SimpleNamespace
    import care_routes

    captured = {}

    class FakeCompletions:
        @staticmethod
        def create(**kwargs):
            captured["messages"] = kwargs["messages"]
            return SimpleNamespace(
                choices=[SimpleNamespace(message=SimpleNamespace(content="Please tell me which requirements match your actual experience."))]
            )

    class FakeOpenAI:
        def __init__(self, **kwargs):
            self.chat = SimpleNamespace(completions=FakeCompletions())

    monkeypatch.setattr(care_routes, "OpenAI", FakeOpenAI)
    app.config.update({"AI_PROVIDER": "openai", "OPENAI_API_KEY": "test-key"})
    response = client.post(
        "/api/care/chat",
        json={
            "message": "Help me compare my experience.",
            "history": [],
            "context": {
                "document_type": "resume",
                "career_opportunity": {
                    "opportunityType": "job",
                    "role": "Network Technician",
                    "organisation": "Example Ltd",
                    "description": "Requires TCP/IP and fibre experience.",
                },
            },
        },
    )
    assert response.status_code == 200
    prompt = captured["messages"][0]["content"]
    assert "Network Technician" in prompt
    assert "Example Ltd" in prompt
    assert "not evidence" in prompt
    assert "Never" in prompt



def test_document_builder_uses_encouraging_structured_guidance(client, app, monkeypatch):
    from types import SimpleNamespace
    import json
    import care_routes

    captured = {}

    class FakeCompletions:
        @staticmethod
        def create(**kwargs):
            captured["kwargs"] = kwargs
            return SimpleNamespace(
                choices=[SimpleNamespace(message=SimpleNamespace(content=json.dumps({
                    "message": "Great, we have a useful starting point. What kind of opportunity is this for?",
                    "options": ["A full-time role", "An internship", "A scholarship", "Something else"],
                    "ready_to_generate": False,
                }))) ]
            )

    class FakeOpenAI:
        def __init__(self, **kwargs):
            self.chat = SimpleNamespace(completions=FakeCompletions())

    monkeypatch.setattr(care_routes, "OpenAI", FakeOpenAI)
    app.config.update({"AI_PROVIDER": "openai", "OPENAI_API_KEY": "test-key"})

    response = client.post(
        "/api/care/chat",
        json={
            "message": "I need a professional CV.",
            "history": [],
            "context": {"document_type": "resume", "workflow": "document_builder"},
        },
    )

    assert response.status_code == 200
    body = response.get_json()
    assert body["guided"] is True
    assert body["ready_to_generate"] is False
    assert len(body["options"]) == 4
    assert captured["kwargs"]["response_format"] == {"type": "json_object"}
    system_prompt = captured["kwargs"]["messages"][0]["content"]
    assert "Ask one simple question per turn" in system_prompt
    assert "Never invent personal facts" in system_prompt


def test_document_builder_accepts_ready_to_generate_signal(client, app, monkeypatch):
    from types import SimpleNamespace
    import json
    import care_routes

    class FakeCompletions:
        @staticmethod
        def create(**kwargs):
            return SimpleNamespace(
                choices=[SimpleNamespace(message=SimpleNamespace(content=json.dumps({
                    "message": "That's enough to create a strong first draft. You can review and refine it afterwards.",
                    "options": [],
                    "ready_to_generate": True,
                }))) ]
            )

    class FakeOpenAI:
        def __init__(self, **kwargs):
            self.chat = SimpleNamespace(completions=FakeCompletions())

    monkeypatch.setattr(care_routes, "OpenAI", FakeOpenAI)
    app.config.update({"AI_PROVIDER": "openai", "OPENAI_API_KEY": "test-key"})
    response = client.post(
        "/api/care/chat",
        json={"message": "Draft with what I have.", "context": {"document_type": "portfolio", "workflow": "document_builder"}},
    )
    assert response.status_code == 200
    assert response.get_json()["ready_to_generate"] is True


def test_guided_document_builder_returns_validated_editable_fields(client, app, monkeypatch):
    from types import SimpleNamespace
    import json
    import care_routes

    class FakeCompletions:
        @staticmethod
        def create(**kwargs):
            return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=json.dumps({
                "message": "A few details will help shape your document.",
                "options": ["Full-time role", "Internship"],
                "fields": [
                    {"id": "target", "label": "Target role", "type": "text", "placeholder": "e.g. Network Technician"},
                    {"id": "sector", "label": "Sector", "type": "select", "options": ["Telecommunications", "IT"]},
                    {"id": "unsafe", "label": "Unsafe field", "type": "password"},
                ],
                "ready_to_generate": False,
            })))])
    class FakeOpenAI:
        def __init__(self, **kwargs):
            self.chat = SimpleNamespace(completions=FakeCompletions())
    monkeypatch.setattr(care_routes, "OpenAI", FakeOpenAI)
    app.config.update({"AI_PROVIDER": "openai", "OPENAI_API_KEY": "test-key"})
    response = client.post("/api/care/chat", json={
        "message": "I want a professional CV.",
        "history": [{"role": "user", "content": "My goal is a CV for a telecom role."}],
        "context": {"workflow": "document_builder", "document_type": "cv"},
    })
    assert response.status_code == 200
    body = response.get_json()
    assert len(body["fields"]) == 2
    assert body["fields"][0]["placeholder"] == "e.g. Network Technician"
    assert all(field["type"] != "password" for field in body["fields"])
