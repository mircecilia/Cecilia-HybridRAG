from typing import Any

import streamlit as st

from agent.adapters import (
    create_code_research_for_project,
    delete_code_research_for_project,
    list_code_research_for_project,
    list_project_files_for_user,
    update_code_research_for_project,
)
from ui.cecilia_components import open_code_branch_from_research_session


def reconcile_scope_selection(
    *,
    all_uids: list[str],
    persisted_selected: list[str] | None,
    known_uids: list[str] | None,
) -> tuple[list[str], list[str]]:
    normalized_all = [str(uid) for uid in all_uids if str(uid)]
    all_set = set(normalized_all)

    normalized_selected: list[str] = []
    if isinstance(persisted_selected, list):
        for uid in persisted_selected:
            value = str(uid)
            if value and value not in normalized_selected:
                normalized_selected.append(value)

    normalized_known: list[str] = []
    if isinstance(known_uids, list):
        for uid in known_uids:
            value = str(uid)
            if value and value not in normalized_known:
                normalized_known.append(value)
    else:
        normalized_known = list(normalized_all)

    known_set = set(normalized_known)
    selected_set = set(normalized_selected)
    had_full_selection = bool(known_set) and selected_set.issuperset(known_set)

    new_uids = [uid for uid in normalized_all if uid not in known_set]
    if had_full_selection and new_uids:
        normalized_selected.extend(new_uids)

    reconciled_selected = [uid for uid in normalized_selected if uid in all_set]
    if not reconciled_selected:
        reconciled_selected = list(normalized_all)
    return reconciled_selected, list(normalized_all)


def toggle_project_research_drawer_state(
    session_state: dict[str, Any],
    project_uid: str,
) -> str:
    key = "agent_project_research_drawer_open_uid"
    current = str(session_state.get(key) or "")
    next_value = "" if current == project_uid else project_uid
    session_state[key] = next_value
    return next_value


def code_research_status_label(status: str) -> str:
    return {
        "idle": "未开始",
        "running": "进行中",
        "completed": "已完成",
        "failed": "失败",
    }.get(str(status or "idle").strip().lower(), "未开始")


def code_research_display_title(item: dict[str, Any]) -> str:
    title = str(item.get("title") or "").strip()
    scope = item.get("context_scope")
    if isinstance(scope, dict) and scope.get("type") == "code-block":
        language = str(scope.get("language") or "text").strip() or "text"
        display_language = "文本" if language.lower() == "text" else language
        try:
            block_number = int(scope.get("sourceCodeBlockIndex") or 0) + 1
        except Exception:
            block_number = 1
        if not title or "code block" in title.lower():
            return f"{display_language}代码块 #{block_number}"
        return title
    return title or "代码深入研讨"


def current_project_session_uid_for_drawer(project_uid: str) -> str:
    selected_map = st.session_state.get("agent_project_selected_sessions", {})
    if isinstance(selected_map, dict):
        selected_uid = str(selected_map.get(project_uid) or "").strip()
        if selected_uid:
            return selected_uid
    if str(st.session_state.get("agent_current_project_uid") or "") == project_uid:
        return str(st.session_state.get("agent_current_session_uid") or "").strip()
    return ""


def inject_workspace_styles() -> None:
    st.markdown(
        """
        <style>
        .workspace-status {
            background: linear-gradient(
                120deg,
                var(--workspace-grad-start) 0%,
                var(--workspace-grad-end) 100%
            );
            border: 1px solid var(--line-soft);
            border-radius: 8px;
            padding: 12px 14px;
            margin: 8px 0 12px 0;
            box-shadow: 0 12px 28px rgba(23, 32, 51, 0.06);
        }
        .workspace-status .title {
            font-weight: 700;
            color: var(--workspace-title);
            margin-bottom: 6px;
        }
        .workspace-status .chips {
            display: flex;
            gap: 8px;
            flex-wrap: wrap;
            font-size: 12px;
        }
        .workspace-status .chip {
            background: var(--workspace-chip-bg);
            border: 1px solid var(--workspace-chip-line);
            color: var(--ink-700);
            border-radius: 999px;
            padding: 2px 10px;
        }
        .workspace-hint {
            border-left: 4px solid #14b8a6;
            background: var(--workspace-hint-bg);
            padding: 10px 12px;
            border-radius: 8px;
            margin: 8px 0 10px 0;
            color: var(--ink-700);
            font-size: 13px;
        }
        .project-card-title {
            font-weight: 700;
            color: var(--workspace-card-title);
            font-size: 15px;
            margin-bottom: 4px;
        }
        .project-card-sub {
            color: var(--workspace-card-sub);
            font-size: 12px;
            margin-bottom: 8px;
        }
        @media (max-width: 768px) {
            .workspace-status {
                padding: 9px 10px;
            }
            .workspace-status .chips {
                gap: 6px;
            }
            .workspace-status .chip {
                font-size: 11px;
                padding: 2px 8px;
            }
            .project-card-title {
                font-size: 14px;
            }
        }
        </style>
    """,
        unsafe_allow_html=True,
    )


def build_project_doc_count_map(
    projects: list[dict[str, Any]],
    user_uuid: str,
) -> dict[str, int]:
    counts: dict[str, int] = {}
    for project in projects:
        project_uid = str(project.get("project_uid") or "")
        if not project_uid:
            continue
        files = list_project_files_for_user(
            project_uid=project_uid,
            uuid=user_uuid,
            active_only=False,
        )
        counts[project_uid] = len(files)
    return counts


def select_project_card(
    projects: list[dict[str, Any]],
    doc_count_map: dict[str, int],
    *,
    disabled: bool = False,
) -> dict[str, Any] | None:
    if not projects:
        return None
    options = [
        str(item.get("project_uid") or "")
        for item in projects
        if item.get("project_uid")
    ]
    if not options:
        return None

    project_by_uid = {
        str(item["project_uid"]): item for item in projects if item.get("project_uid")
    }
    selected_key = "agent_project_selected_uid"
    if st.session_state.get(selected_key) not in options:
        st.session_state[selected_key] = options[0]
    selected_uid = str(st.session_state[selected_key])

    st.markdown("### 项目")
    grid_cols = st.columns(2)
    for idx, project_uid in enumerate(options):
        project = project_by_uid[project_uid]
        project_name = str(project.get("project_name") or "未命名项目")
        updated_at = str(project.get("updated_at") or "")
        project_docs = int(doc_count_map.get(project_uid, 0))
        active = project_uid == selected_uid
        badge = "当前项目" if active else "切换项目"
        with grid_cols[idx % 2]:
            with st.container(border=True):
                st.markdown(f"<div class='project-card-title'>{project_name}</div>", unsafe_allow_html=True)
                st.markdown(
                    (
                        "<div class='project-card-sub'>"
                        f"文档 {project_docs} | 更新: {updated_at or '-'}"
                        "</div>"
                    ),
                    unsafe_allow_html=True,
                )
                if st.button(
                    badge,
                    key=f"agent_project_pick_{project_uid}",
                    disabled=disabled,
                    use_container_width=True,
                    type="primary" if active else "secondary",
                ):
                    st.session_state[selected_key] = project_uid
                    selected_uid = project_uid
                    st.rerun()

    return project_by_uid.get(selected_uid)


def _render_code_research_drawer(
    *,
    project_uid: str,
    project_session_uid: str,
    user_uuid: str,
    disabled: bool,
) -> None:
    sessions = (
        list_code_research_for_project(
            project_uid=project_uid,
            uuid=user_uuid,
            project_session_uid=project_session_uid,
        )
        if project_session_uid
        else []
    )
    legacy_sessions = list_code_research_for_project(
        project_uid=project_uid,
        uuid=user_uuid,
        project_session_uid="",
    )
    st.markdown("**代码深入研讨**")
    st.caption("当前项目会话下的代码块讨论。")

    if st.button(
        "新建深入研讨",
        key=f"code_research_new_{project_uid}",
        disabled=disabled or not project_session_uid,
        use_container_width=True,
    ):
        selected_files = st.session_state.get(f"agent_project_scope_{project_uid}", [])
        selected_file_uids = (
            [str(uid) for uid in selected_files if str(uid)]
            if isinstance(selected_files, list)
            else []
        )
        create_code_research_for_project(
            project_uid=project_uid,
            uuid=user_uuid,
            project_session_uid=project_session_uid,
            title=f"代码深入研讨 {len(sessions) + 1}",
            status="idle",
            context_scope={
                "selectedFiles": selected_file_uids,
                "projectSessionUid": project_session_uid,
            },
        )
        st.rerun()

    if not project_session_uid:
        st.caption("请先选择项目会话。")
    elif not sessions:
        st.caption("当前会话暂无代码深入研讨。")

    def _render_session_item(item: dict[str, Any], *, legacy: bool = False) -> None:
        research_uid = str(item.get("research_uid") or "")
        title = code_research_display_title(item)
        status = str(item.get("status") or "idle")
        updated_at = str(item.get("updated_at") or item.get("created_at") or "-")
        item_session_uid = str(item.get("project_session_uid") or "").strip()
        with st.container(border=True):
            st.markdown(f"**{title}**")
            st.caption(f"{code_research_status_label(status)} | 更新：{updated_at}")
            if legacy:
                st.caption("旧数据：未绑定项目会话")
            if st.session_state.get("active_code_research_uid") == research_uid:
                st.caption("当前打开")
            action_cols = st.columns([0.34, 0.33, 0.33])
            if action_cols[0].button(
                "打开",
                key=f"code_research_open_{research_uid}",
                disabled=disabled,
                use_container_width=True,
            ):
                if item_session_uid and project_session_uid and item_session_uid != project_session_uid:
                    st.warning("该代码讨论属于另一个项目会话。")
                else:
                    open_code_branch_from_research_session(item, project_uid)
                    st.rerun()
            if action_cols[1].button(
                "重命名",
                key=f"code_research_rename_{research_uid}",
                disabled=disabled,
                use_container_width=True,
            ):
                st.session_state["code_research_editing_uid"] = research_uid
                st.session_state[f"code_research_edit_value_{research_uid}"] = title
                st.rerun()
            if st.session_state.get("code_research_editing_uid") == research_uid:
                rename_key = f"code_research_edit_value_{research_uid}"
                st.text_input(
                    "名称",
                    key=rename_key,
                    disabled=disabled,
                    label_visibility="collapsed",
                )
                edit_cols = st.columns(2)
                if edit_cols[0].button(
                    "保存",
                    key=f"code_research_save_rename_{research_uid}",
                    disabled=disabled,
                    use_container_width=True,
                ):
                    update_code_research_for_project(
                        research_uid=research_uid,
                        project_uid=project_uid,
                        uuid=user_uuid,
                        title=str(st.session_state.get(rename_key) or title),
                    )
                    st.session_state["code_research_editing_uid"] = ""
                    st.rerun()
                if edit_cols[1].button(
                    "取消",
                    key=f"code_research_cancel_rename_{research_uid}",
                    disabled=disabled,
                    use_container_width=True,
                ):
                    st.session_state["code_research_editing_uid"] = ""
                    st.rerun()
            if action_cols[2].button(
                "删除",
                key=f"code_research_delete_{research_uid}",
                disabled=disabled,
                use_container_width=True,
            ):
                delete_code_research_for_project(
                    research_uid=research_uid,
                    project_uid=project_uid,
                    uuid=user_uuid,
                )
                if st.session_state.get("active_code_research_uid") == research_uid:
                    st.session_state["active_code_research_uid"] = ""
                    st.session_state["active_code_research_project_uid"] = ""
                    st.session_state["active_code_research_project_session_uid"] = ""
                st.rerun()

    for item in sessions:
        _render_session_item(item)

    if legacy_sessions:
        with st.expander("未绑定会话的旧讨论", expanded=False):
            for item in legacy_sessions:
                _render_session_item(item, legacy=True)


def select_project_sidebar(
    projects: list[dict[str, Any]],
    doc_count_map: dict[str, int],
    *,
    user_uuid: str = "local-user",
    disabled: bool = False,
) -> dict[str, Any] | None:
    if not projects:
        return None
    options = [
        str(item.get("project_uid") or "")
        for item in projects
        if item.get("project_uid")
    ]
    if not options:
        return None

    project_by_uid = {
        str(item["project_uid"]): item for item in projects if item.get("project_uid")
    }
    selected_key = "agent_project_selected_uid"
    selected_uid = str(st.session_state.get(selected_key) or "")
    if selected_uid not in options:
        selected_uid = options[0]
        st.session_state[selected_key] = selected_uid

    st.markdown("### 项目")
    open_drawer_uid = str(st.session_state.get("agent_project_research_drawer_open_uid") or "")
    for project_uid in options:
        project = project_by_uid[project_uid]
        project_name = str(project.get("project_name") or "未命名项目")
        project_docs = int(doc_count_map.get(project_uid, 0))
        active = project_uid == selected_uid
        row_cols = st.columns([0.82, 0.18], gap="small")
        if row_cols[0].button(
            project_name,
            key=f"agent_project_pick_sidebar_{project_uid}",
            disabled=disabled,
            use_container_width=True,
            type="primary" if active else "secondary",
        ):
            st.session_state[selected_key] = project_uid
            selected_uid = project_uid
            st.rerun()
        drawer_open = open_drawer_uid == project_uid
        if row_cols[1].button(
            "▲" if drawer_open else "▼",
            key=f"agent_project_research_toggle_{project_uid}",
            disabled=disabled,
            use_container_width=True,
        ):
            toggle_project_research_drawer_state(st.session_state, project_uid)
            st.rerun()
        st.caption(f"文档 {project_docs} | 更新 {str(project.get('updated_at') or '-')}")
        if drawer_open:
            _render_code_research_drawer(
                project_uid=project_uid,
                project_session_uid=current_project_session_uid_for_drawer(project_uid),
                user_uuid=user_uuid,
                disabled=disabled,
            )

    st.session_state[selected_key] = selected_uid
    selected = project_by_uid.get(selected_uid)
    if selected is None:
        return None

    selected_name = str(selected.get("project_name") or "未命名项目")
    selected_docs = int(doc_count_map.get(selected_uid, 0))
    updated_at = str(selected.get("updated_at") or "-")
    st.markdown(
        (
            '<div class="workspace-hint">'
            f"当前项目：<b>{selected_name}</b><br>"
            f"文档数：{selected_docs} | 更新时间：{updated_at}"
            "</div>"
        ),
        unsafe_allow_html=True,
    )
    return selected


def select_scope_documents_drawer(
    scoped_files: list[dict[str, Any]],
    project_uid: str,
    *,
    disabled: bool = False,
) -> list[dict[str, Any]]:
    if not scoped_files:
        return []
    scope_key = f"agent_project_scope_{project_uid}"
    scope_widget_key = f"{scope_key}_widget"
    scope_known_uids_key = f"{scope_key}_known_uids"
    all_uids = [str(item["uid"]) for item in scoped_files]
    if scope_key not in st.session_state:
        st.session_state[scope_key] = all_uids
    selected_uids, known_uids = reconcile_scope_selection(
        all_uids=all_uids,
        persisted_selected=st.session_state.get(scope_key),
        known_uids=st.session_state.get(scope_known_uids_key),
    )
    st.session_state[scope_key] = selected_uids
    st.session_state[scope_known_uids_key] = known_uids

    with st.expander("项目文档范围", expanded=False):
        query = st.text_input(
            "搜索文档",
            value="",
            key=f"agent_scope_search_{project_uid}",
            disabled=disabled,
            placeholder="输入文件名关键字",
        )
        filtered = scoped_files
        if isinstance(query, str) and query.strip():
            q = query.strip().lower()
            filtered = [
                item
                for item in scoped_files
                if q in str(item.get("file_name") or "").lower()
            ]
        action_cols = st.columns(3)
        if action_cols[0].button("全选", key=f"agent_scope_all_{project_uid}", disabled=disabled):
            st.session_state[scope_key] = [str(item["uid"]) for item in filtered]
        if action_cols[1].button("清空", key=f"agent_scope_none_{project_uid}", disabled=disabled):
            st.session_state[scope_key] = []
        if action_cols[2].button("最近10个", key=f"agent_scope_recent_{project_uid}", disabled=disabled):
            st.session_state[scope_key] = [str(item["uid"]) for item in filtered[:10]]
        options = [str(item["uid"]) for item in filtered]
        persisted_selected = st.session_state.get(scope_key, [])
        if not isinstance(persisted_selected, list):
            persisted_selected = []
        persisted_selected = [uid for uid in persisted_selected if uid in all_uids]
        visible_selected = [uid for uid in persisted_selected if uid in options]
        if not visible_selected and options:
            visible_selected = options
        st.session_state[scope_widget_key] = visible_selected
        label_map = {
            str(item["uid"]): f"{item['file_name']} ({str(item['uid'])[:8]})"
            for item in filtered
        }
        selected_visible_uids = st.multiselect(
            "选择参与本轮上下文的文档",
            options=options,
            format_func=lambda uid: label_map.get(uid, uid),
            key=scope_widget_key,
            disabled=disabled,
        )
        hidden_selected = [uid for uid in persisted_selected if uid not in options]
        st.session_state[scope_key] = hidden_selected + [
            str(uid) for uid in selected_visible_uids if str(uid) in options
        ]
    selected_uid_set = {str(uid) for uid in st.session_state.get(scope_key, [])}
    return [item for item in scoped_files if str(item["uid"]) in selected_uid_set]


def render_workspace_status_bar(
    *,
    project_name: str,
    total_docs: int,
    selected_docs: int,
    turn_in_progress: bool,
) -> None:
    status_text = "运行中" if turn_in_progress else "就绪"
    scope_ratio = 0 if total_docs <= 0 else int((selected_docs / total_docs) * 100)
    st.markdown(
        f"""
        <div class="workspace-status">
            <div class="title">项目上下文：{project_name}</div>
            <div class="chips">
                <span class="chip">总文档 {total_docs}</span>
                <span class="chip">已选择 {selected_docs}</span>
                <span class="chip">覆盖 {scope_ratio}%</span>
                <span class="chip">状态 {status_text}</span>
            </div>
        </div>
    """,
        unsafe_allow_html=True,
    )


def render_project_context_hint(
    project_name: str,
    scope_docs: list[dict[str, Any]],
) -> None:
    scope_names = [str(item.get("file_name") or "") for item in scope_docs]
    preview = "、".join(name for name in scope_names[:4] if name)
    if len(scope_names) > 4:
        preview = f"{preview} 等 {len(scope_names)} 个"
    st.markdown(
        (
            '<div class="workspace-hint">'
            f"当前项目：<b>{project_name}</b>；上下文文档：{preview or '未选择'}"
            "</div>"
        ),
        unsafe_allow_html=True,
    )
