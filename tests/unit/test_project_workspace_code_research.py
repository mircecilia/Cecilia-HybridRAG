import pytest

from ui import project_workspace
from ui.project_workspace import code_research_display_title


def test_code_research_display_title_uses_code_block_context():
    assert (
        code_research_display_title(
            {
                "title": "",
                "context_scope": {
                    "type": "code-block",
                    "language": "python",
                    "sourceCodeBlockIndex": 1,
                },
            }
        )
        == "python\u4ee3\u7801\u5757 #2"
    )


def test_code_research_drawer_open_calls_code_branch_helper(monkeypatch: pytest.MonkeyPatch) -> None:
    session = {
        "research_uid": "research-1",
        "title": "python\u4ee3\u7801\u5757 #2",
        "status": "idle",
        "updated_at": "2026-05-19",
        "project_session_uid": "session-1",
        "context_scope": {
            "type": "code-block",
            "code": "print('x')",
            "language": "python",
            "sourceMessageId": "msg-1",
            "sourceCodeBlockIndex": 1,
            "projectSessionUid": "session-1",
        },
    }
    opened: list[tuple[dict, str]] = []
    rerun_called = False

    class _Container:
        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

    class _Column:
        def button(self, label: str, **kwargs):
            return label == "\u6253\u5f00"

    def _list_sessions(**kwargs):
        assert kwargs["project_uid"] == "project-1"
        assert kwargs["uuid"] == "user-1"
        return [session] if kwargs.get("project_session_uid") == "session-1" else []

    monkeypatch.setattr(project_workspace, "list_code_research_for_project", _list_sessions)
    monkeypatch.setattr(
        project_workspace,
        "open_code_branch_from_research_session",
        lambda item, project_uid: opened.append((item, project_uid)),
    )
    monkeypatch.setattr(project_workspace.st, "markdown", lambda *args, **kwargs: None)
    monkeypatch.setattr(project_workspace.st, "caption", lambda *args, **kwargs: None)
    monkeypatch.setattr(project_workspace.st, "button", lambda *args, **kwargs: False)
    monkeypatch.setattr(project_workspace.st, "container", lambda **kwargs: _Container())
    monkeypatch.setattr(project_workspace.st, "columns", lambda *args, **kwargs: [_Column(), _Column(), _Column()])
    monkeypatch.setattr(project_workspace.st, "text_input", lambda *args, **kwargs: "")

    def _rerun() -> None:
        nonlocal rerun_called
        rerun_called = True

    monkeypatch.setattr(project_workspace.st, "rerun", _rerun)

    project_workspace._render_code_research_drawer(
        project_uid="project-1",
        project_session_uid="session-1",
        user_uuid="user-1",
        disabled=False,
    )

    assert opened == [(session, "project-1")]
    assert rerun_called is True


def test_code_research_drawer_rename_input_only_in_edit_mode(monkeypatch: pytest.MonkeyPatch) -> None:
    session = {
        "research_uid": "research-1",
        "title": "latest title",
        "status": "idle",
        "updated_at": "2026-05-19",
        "project_session_uid": "session-1",
        "context_scope": {"type": "code-block", "projectSessionUid": "session-1"},
    }
    text_inputs: list[dict] = []

    class _Container:
        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

    class _Column:
        def button(self, label: str, **kwargs):
            return False

    monkeypatch.setattr(
        project_workspace,
        "list_code_research_for_project",
        lambda **kwargs: [session] if kwargs.get("project_session_uid") == "session-1" else [],
    )
    monkeypatch.setattr(project_workspace.st, "markdown", lambda *args, **kwargs: None)
    monkeypatch.setattr(project_workspace.st, "caption", lambda *args, **kwargs: None)
    monkeypatch.setattr(project_workspace.st, "button", lambda *args, **kwargs: False)
    monkeypatch.setattr(project_workspace.st, "container", lambda **kwargs: _Container())
    monkeypatch.setattr(project_workspace.st, "columns", lambda *args, **kwargs: [_Column(), _Column(), _Column()])
    monkeypatch.setattr(
        project_workspace.st,
        "text_input",
        lambda *args, **kwargs: text_inputs.append({"args": args, "kwargs": kwargs}) or "",
    )

    project_workspace.st.session_state["code_research_editing_uid"] = ""
    project_workspace._render_code_research_drawer(
        project_uid="project-1",
        project_session_uid="session-1",
        user_uuid="user-1",
        disabled=False,
    )
    assert text_inputs == []

    project_workspace.st.session_state["code_research_editing_uid"] = "research-1"
    project_workspace.st.session_state["code_research_edit_value_research-1"] = "latest title"
    project_workspace._render_code_research_drawer(
        project_uid="project-1",
        project_session_uid="session-1",
        user_uuid="user-1",
        disabled=False,
    )

    assert len(text_inputs) == 1
    assert text_inputs[0]["kwargs"]["key"] == "code_research_edit_value_research-1"
    assert project_workspace.st.session_state["code_research_edit_value_research-1"] == "latest title"
