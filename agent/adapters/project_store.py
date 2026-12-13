from agent.adapters.sqlite.project_repository import (
    append_code_research_turn,
    count_project_session_messages,
    create_code_research_session,
    create_project_session,
    delete_code_research_session,
    delete_project_session,
    ensure_default_project_session,
    get_or_create_thread_id,
    list_code_research_messages,
    list_code_research_sessions,
    list_project_files,
    list_project_session_messages,
    list_project_session_messages_page,
    list_project_sessions,
    list_projects,
    save_project_session_messages,
    update_code_research_session,
    update_project_session,
)


def list_user_projects(*, uuid: str, include_archived: bool = False):
    return list_projects(uuid, include_archived=include_archived)


def list_project_files_for_user(*, project_uid: str, uuid: str, active_only: bool = True):
    return list_project_files(project_uid=project_uid, uuid=uuid, active_only=active_only)


def list_sessions_for_project(*, project_uid: str, uuid: str):
    return list_project_sessions(project_uid=project_uid, uuid=uuid)


def ensure_default_session_for_project(*, project_uid: str, uuid: str) -> None:
    ensure_default_project_session(project_uid=project_uid, uuid=uuid)


def create_session_for_project(*, project_uid: str, uuid: str, session_name: str):
    return create_project_session(
        project_uid=project_uid,
        uuid=uuid,
        session_name=session_name,
    )


def delete_session_for_project(*, session_uid: str, project_uid: str, uuid: str) -> None:
    delete_project_session(
        session_uid=session_uid,
        project_uid=project_uid,
        uuid=uuid,
    )


def update_session_for_project(
    *,
    session_uid: str,
    project_uid: str,
    uuid: str,
    session_name: str,
    is_pinned: int,
) -> None:
    update_project_session(
        session_uid=session_uid,
        project_uid=project_uid,
        uuid=uuid,
        session_name=session_name,
        is_pinned=is_pinned,
    )


def list_session_messages_for_project(*, session_uid: str, project_uid: str, uuid: str):
    return list_project_session_messages(
        session_uid=session_uid,
        project_uid=project_uid,
        uuid=uuid,
    )


def count_session_messages_for_project(*, session_uid: str, project_uid: str, uuid: str) -> int:
    return count_project_session_messages(
        session_uid=session_uid,
        project_uid=project_uid,
        uuid=uuid,
    )


def list_session_messages_page_for_project(
    *,
    session_uid: str,
    project_uid: str,
    uuid: str,
    offset: int,
    limit: int,
):
    return list_project_session_messages_page(
        session_uid=session_uid,
        project_uid=project_uid,
        uuid=uuid,
        offset=offset,
        limit=limit,
    )


def save_session_messages_for_project(
    *,
    session_uid: str,
    project_uid: str,
    uuid: str,
    messages: list[dict],
) -> None:
    save_project_session_messages(
        session_uid=session_uid,
        project_uid=project_uid,
        uuid=uuid,
        messages=messages,
    )


def get_or_create_thread_id_for_session(
    *,
    project_uid: str,
    session_uid: str,
    uuid: str,
) -> str:
    return get_or_create_thread_id(
        project_uid=project_uid,
        session_uid=session_uid,
        uuid=uuid,
    )


def create_code_research_for_project(
    *,
    project_uid: str,
    uuid: str,
    project_session_uid: str = "",
    title: str = "",
    status: str = "idle",
    context_scope: dict | None = None,
):
    return create_code_research_session(
        project_uid=project_uid,
        uuid=uuid,
        project_session_uid=project_session_uid,
        title=title,
        status=status,
        context_scope=context_scope,
    )


def list_code_research_for_project(
    *,
    project_uid: str,
    uuid: str,
    project_session_uid: str | None = None,
):
    return list_code_research_sessions(
        project_uid=project_uid,
        uuid=uuid,
        project_session_uid=project_session_uid,
    )


def list_code_research_messages_for_project(
    *,
    research_uid: str,
    project_uid: str,
    uuid: str,
):
    return list_code_research_messages(
        research_uid=research_uid,
        project_uid=project_uid,
        uuid=uuid,
    )


def append_code_research_turn_for_project(
    *,
    research_uid: str,
    project_uid: str,
    uuid: str,
    prompt: str,
    answer: str,
    turn_uid: str = "",
) -> bool:
    return append_code_research_turn(
        research_uid=research_uid,
        project_uid=project_uid,
        uuid=uuid,
        prompt=prompt,
        answer=answer,
        turn_uid=turn_uid,
    )


def update_code_research_for_project(
    *,
    research_uid: str,
    project_uid: str,
    uuid: str,
    title: str | None = None,
    status: str | None = None,
    context_scope: dict | None = None,
) -> bool:
    return update_code_research_session(
        research_uid=research_uid,
        project_uid=project_uid,
        uuid=uuid,
        title=title,
        status=status,
        context_scope=context_scope,
    )


def delete_code_research_for_project(
    *,
    research_uid: str,
    project_uid: str,
    uuid: str,
) -> bool:
    return delete_code_research_session(
        research_uid=research_uid,
        project_uid=project_uid,
        uuid=uuid,
    )
