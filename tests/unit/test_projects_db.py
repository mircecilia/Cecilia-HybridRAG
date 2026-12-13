import sqlite3
from pathlib import Path

from agent.adapters.sqlite import project_repository
from agent.adapters.sqlite.project_repository import (
    append_code_research_turn,
    create_code_research_session,
    create_project,
    delete_code_research_session,
    ensure_default_project_for_user,
    list_code_research_messages,
    list_code_research_sessions,
    list_projects,
    update_code_research_session,
    update_project,
)
from utils.utils import (
    ensure_local_user,
    init_database,
)


def test_default_project_created_for_local_user(tmp_path: Path) -> None:
    db_path = tmp_path / "database.sqlite"
    init_database(str(db_path))
    ensure_local_user("local-user", db_name=str(db_path))

    projects = list_projects("local-user", db_name=str(db_path))
    assert len(projects) >= 1
    assert projects[0]["project_uid"]


def test_create_and_archive_project(tmp_path: Path) -> None:
    db_path = tmp_path / "database.sqlite"
    init_database(str(db_path))
    ensure_local_user("local-user", db_name=str(db_path))

    created = create_project(
        uuid="local-user",
        project_name="my project",
        description="demo",
        db_name=str(db_path),
    )
    assert created["project_name"] == "my project"

    updated = update_project(
        project_uid=created["project_uid"],
        uuid="local-user",
        archived=1,
        db_name=str(db_path),
    )
    assert updated

    active_projects = list_projects("local-user", db_name=str(db_path))
    assert all(item["project_uid"] != created["project_uid"] for item in active_projects)


def test_ensure_default_project_is_idempotent(tmp_path: Path) -> None:
    db_path = tmp_path / "database.sqlite"
    init_database(str(db_path))
    ensure_local_user("local-user", db_name=str(db_path))

    uid_first = ensure_default_project_for_user("local-user", db_name=str(db_path))
    uid_second = ensure_default_project_for_user("local-user", db_name=str(db_path))

    assert uid_first == uid_second


def test_code_research_session_lifecycle(tmp_path: Path) -> None:
    db_path = tmp_path / "database.sqlite"
    init_database(str(db_path))
    ensure_local_user("local-user", db_name=str(db_path))
    project = create_project(
        uuid="local-user",
        project_name="code project",
        db_name=str(db_path),
    )
    project_uid = str(project["project_uid"])

    created = create_code_research_session(
        project_uid=project_uid,
        uuid="local-user",
        project_session_uid="session-1",
        title="initial research",
        status="running",
        context_scope={"selectedFiles": ["app.py"]},
        db_name=str(db_path),
    )

    listed = list_code_research_sessions(
        project_uid=project_uid,
        uuid="local-user",
        project_session_uid="session-1",
        db_name=str(db_path),
    )
    assert [item["research_uid"] for item in listed] == [created["research_uid"]]
    assert listed[0]["project_session_uid"] == "session-1"
    assert listed[0]["status"] == "running"
    assert listed[0]["context_scope"] == {"selectedFiles": ["app.py"]}

    updated = update_code_research_session(
        research_uid=created["research_uid"],
        project_uid=project_uid,
        uuid="local-user",
        title="renamed research",
        status="completed",
        db_name=str(db_path),
    )
    assert updated
    listed = list_code_research_sessions(
        project_uid=project_uid,
        uuid="local-user",
        project_session_uid="session-1",
        db_name=str(db_path),
    )
    assert listed[0]["title"] == "renamed research"
    assert listed[0]["status"] == "completed"

    deleted = delete_code_research_session(
        research_uid=created["research_uid"],
        project_uid=project_uid,
        uuid="local-user",
        db_name=str(db_path),
    )
    assert deleted
    assert (
        list_code_research_sessions(
            project_uid=project_uid,
            uuid="local-user",
            project_session_uid="session-1",
            db_name=str(db_path),
        )
        == []
    )


def test_code_research_sessions_are_filtered_by_project_session(tmp_path: Path) -> None:
    db_path = tmp_path / "database.sqlite"
    init_database(str(db_path))
    ensure_local_user("local-user", db_name=str(db_path))
    project = create_project(
        uuid="local-user",
        project_name="code project",
        db_name=str(db_path),
    )
    project_uid = str(project["project_uid"])

    session_1 = create_code_research_session(
        project_uid=project_uid,
        uuid="local-user",
        project_session_uid="session-1",
        title="session one",
        db_name=str(db_path),
    )
    session_2 = create_code_research_session(
        project_uid=project_uid,
        uuid="local-user",
        project_session_uid="session-2",
        title="session two",
        db_name=str(db_path),
    )
    legacy = create_code_research_session(
        project_uid=project_uid,
        uuid="local-user",
        title="legacy",
        db_name=str(db_path),
    )

    assert [
        item["research_uid"]
        for item in list_code_research_sessions(
            project_uid=project_uid,
            uuid="local-user",
            project_session_uid="session-1",
            db_name=str(db_path),
        )
    ] == [session_1["research_uid"]]
    assert [
        item["research_uid"]
        for item in list_code_research_sessions(
            project_uid=project_uid,
            uuid="local-user",
            project_session_uid="session-2",
            db_name=str(db_path),
        )
    ] == [session_2["research_uid"]]
    assert [
        item["research_uid"]
        for item in list_code_research_sessions(
            project_uid=project_uid,
            uuid="local-user",
            project_session_uid="",
            db_name=str(db_path),
        )
    ] == [legacy["research_uid"]]
    assert {
        item["research_uid"]
        for item in list_code_research_sessions(
            project_uid=project_uid,
            uuid="local-user",
            db_name=str(db_path),
        )
    } == {session_1["research_uid"], session_2["research_uid"], legacy["research_uid"]}


def test_code_research_messages_persist_and_dedupe(tmp_path: Path, monkeypatch) -> None:
    db_path = tmp_path / "database.sqlite"
    init_database(str(db_path))
    ensure_local_user("local-user", db_name=str(db_path))
    project = create_project(
        uuid="local-user",
        project_name="code project",
        db_name=str(db_path),
    )
    project_uid = str(project["project_uid"])
    created = create_code_research_session(
        project_uid=project_uid,
        uuid="local-user",
        title="python代码块 #1",
        context_scope={"type": "code-block", "code": "print(1)", "language": "python"},
        db_name=str(db_path),
    )
    research_uid = str(created["research_uid"])

    with sqlite3.connect(str(db_path)) as conn:
        row = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='code_research_messages'"
        ).fetchone()
    assert row is not None

    monkeypatch.setattr(project_repository, "_now_str", lambda: "2030-01-02 03:04:05")
    written = append_code_research_turn(
        research_uid=research_uid,
        project_uid=project_uid,
        uuid="local-user",
        prompt="这段代码有什么 bug？",
        answer="它只是打印数字，没有明显 bug。",
        turn_uid="turn-1",
        db_name=str(db_path),
    )
    duplicate = append_code_research_turn(
        research_uid=research_uid,
        project_uid=project_uid,
        uuid="local-user",
        prompt="这段代码有什么 bug？",
        answer="它只是打印数字，没有明显 bug。",
        turn_uid="turn-1",
        db_name=str(db_path),
    )

    assert written is True
    assert duplicate is False
    messages = list_code_research_messages(
        research_uid=research_uid,
        project_uid=project_uid,
        uuid="local-user",
        db_name=str(db_path),
    )
    assert [(item["role"], item["content"]) for item in messages] == [
        ("user", "这段代码有什么 bug？"),
        ("assistant", "它只是打印数字，没有明显 bug。"),
    ]
    assert {item["turn_uid"] for item in messages} == {"turn-1"}

    listed = list_code_research_sessions(
        project_uid=project_uid,
        uuid="local-user",
        db_name=str(db_path),
    )
    assert listed[0]["updated_at"] == "2030-01-02 03:04:05"
    projects = list_projects("local-user", db_name=str(db_path), include_archived=True)
    assert next(item for item in projects if item["project_uid"] == project_uid)["updated_at"] == "2030-01-02 03:04:05"
