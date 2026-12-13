from __future__ import annotations

import re
from hashlib import sha1
from html import escape
from typing import Any
from uuid import uuid4

import streamlit as st

from agent.adapters import (
    create_code_research_for_project,
    list_code_research_for_project,
    list_code_research_messages_for_project,
)
from agent.application.knowledge.service import get_shared_knowledge_service
from agent.domain.knowledge import Concept

_CODE_BLOCK_RE = re.compile(r"```(?P<lang>[^\n`]*)\n(?P<code>.*?)```", re.DOTALL)
_CODE_BRANCH_THREADS_KEY = "cecilia_code_branch_threads"
_DEFAULT_CODE_BRANCH_TITLE_RE = re.compile(
    r"^(?:(?:[\w.+#-]+|文本)?代码块\s*#\d+|(?:[\w.+#-]+\s*)?code\s+block\s*#\d+)$",
    re.IGNORECASE,
)


def _extract_code_blocks(text: str) -> list[tuple[str, str]]:
    blocks: list[tuple[str, str]] = []
    for match in _CODE_BLOCK_RE.finditer(str(text or "")):
        language = str(match.group("lang") or "").strip()
        code = str(match.group("code") or "").strip()
        if code:
            blocks.append((language or "text", code))
    if blocks or "```" not in str(text or ""):
        return blocks

    parts = str(text or "").split("```", 2)
    if len(parts) < 2:
        return blocks
    raw_block = parts[1]
    first_line, separator, rest = raw_block.partition("\n")
    language = first_line.strip() if separator else "text"
    code = rest.strip() if separator else first_line.strip()
    if code:
        blocks.append((language or "text", code))
    return blocks


def _split_markdown_code_segments(text: str) -> list[dict[str, str]]:
    segments: list[dict[str, str]] = []
    cursor = 0
    value = str(text or "")
    for match in _CODE_BLOCK_RE.finditer(value):
        before = value[cursor : match.start()]
        if before.strip():
            segments.append({"type": "markdown", "content": before})
        language = str(match.group("lang") or "").strip() or "text"
        code = str(match.group("code") or "").strip()
        if code:
            segments.append({"type": "code", "language": language, "content": code})
        cursor = match.end()

    tail = value[cursor:]
    if tail.strip():
        segments.append({"type": "markdown", "content": tail})
    if not segments:
        segments.append({"type": "markdown", "content": value})
    return segments


def _preview_branch_text(text: str, *, limit: int = 72) -> str:
    compact = re.sub(r"\s+", " ", str(text or "")).strip()
    if len(compact) <= limit:
        return compact or "问题"
    return f"{compact[: limit - 1]}..."


def _display_code_language(language: str) -> str:
    normalized = str(language or "").strip()
    if not normalized or normalized.lower() == "text":
        return "文本"
    return normalized


def _format_code_branch_title(language: str, block_index: int) -> str:
    return f"{_display_code_language(language)}代码块 #{block_index + 1}"


_UNNATURAL_TITLE_SUFFIXES = tuple("与和及或的中了：:-—,，、")
_GENERIC_CODE_RESEARCH_TITLES = {
    "代码讨论",
    "代码分析",
    "深入讨论",
    "代码块分析",
    "Python代码分析",
    "文本代码分析",
}


def sanitize_code_research_title(title: str, *, fallback: str = "", max_chars: int = 20) -> str:
    value = re.sub(r"\s+", "", str(title or "").strip())
    value = re.sub(r"^(?:标题|总结|主题)[:：]", "", value)
    value = value.strip("`'\"“”‘’[]()（）{}<>《》")
    if len(value) > max_chars:
        candidate = value[:max_chars]
        for separator in ("，", "、", ",", "；", ";", " "):
            if separator in candidate:
                prefix = candidate.rsplit(separator, 1)[0]
                if len(prefix) >= 6:
                    candidate = prefix
                    break
        value = candidate
    value = value.rstrip("".join(_UNNATURAL_TITLE_SUFFIXES)).strip()
    if value in _GENERIC_CODE_RESEARCH_TITLES or len(value) < 4:
        value = str(fallback or "").strip()
        if value and value != title:
            return sanitize_code_research_title(value, max_chars=max_chars)
    return value[:max_chars].rstrip("".join(_UNNATURAL_TITLE_SUFFIXES)).strip()


def _localize_code_branch_title(title: str, *, language: str, block_index: int) -> str:
    value = str(title or "").strip()
    if not value or "code block" in value.lower():
        return _format_code_branch_title(language, block_index)
    return value


def is_default_code_block_research_title(title: str) -> bool:
    normalized = re.sub(r"\s+", " ", str(title or "").strip())
    if not normalized:
        return True
    return bool(_DEFAULT_CODE_BRANCH_TITLE_RE.fullmatch(normalized))


def fallback_code_research_title(
    user_question: str,
    assistant_answer: str = "",
    *,
    language: str = "",
) -> str:
    text = re.sub(r"\s+", " ", f"{user_question} {assistant_answer}".strip())
    lowered = text.lower()
    subject = re.sub(
        r"[^\w\u4e00-\u9fff]+",
        "",
        str(user_question or assistant_answer or "").strip(),
    )[:12]
    lang = _display_code_language(language)
    if any(token in lowered for token in ("bug", "报错", "错误", "没反应", "没效果", "失败")):
        candidate = f"排查{subject or lang}问题"
    elif any(token in lowered for token in ("优化", "重构", "refactor", "性能", "改进")):
        candidate = f"优化{subject or lang}"
    elif any(token in lowered for token in ("类型", "type", "typing")):
        candidate = "分析类型问题"
    elif any(token in lowered for token in ("边界", "boundary", "edge case", "越界")):
        candidate = "检查边界条件"
    elif any(token in lowered for token in ("状态", "打开", "切换", "session")):
        candidate = f"排查{subject or '状态'}"
    elif subject:
        candidate = subject
    else:
        candidate = f"分析{lang}代码"
    return sanitize_code_research_title(candidate, fallback=f"分析{lang}代码", max_chars=20)


def _build_code_branch_id(*, origin_key: str, block_index: int, code: str) -> str:
    digest = sha1(f"{origin_key}\n{block_index}\n{code}".encode("utf-8")).hexdigest()[:12]
    return f"{origin_key}_{block_index}_{digest}"


def _normalize_code_branch_threads(session_state: dict[str, Any]) -> dict[str, dict[str, Any]]:
    threads = session_state.get(_CODE_BRANCH_THREADS_KEY)
    if not isinstance(threads, dict):
        threads = {}
        session_state[_CODE_BRANCH_THREADS_KEY] = threads
    return threads


def _messages_from_turns(turns: list[dict[str, str]]) -> list[dict[str, str]]:
    messages: list[dict[str, str]] = []
    for turn in turns:
        prompt = str(turn.get("prompt") or "").strip()
        answer = str(turn.get("answer") or "").strip()
        if prompt:
            messages.append({"role": "user", "content": prompt})
        if answer:
            messages.append({"role": "assistant", "content": answer})
    return messages


def _turns_from_messages(messages: list[dict[str, Any]]) -> list[dict[str, str]]:
    turns: list[dict[str, str]] = []
    pending_prompt = ""
    for message in messages:
        if not isinstance(message, dict) or message.get("temporary") or message.get("status") == "thinking":
            continue
        role = str(message.get("role") or "").strip().lower()
        content = str(message.get("content") or "").strip()
        if not content:
            continue
        if role == "user":
            if pending_prompt:
                turns.append({"prompt": pending_prompt, "answer": ""})
            pending_prompt = content
            continue
        if role == "assistant":
            if pending_prompt:
                turns.append({"prompt": pending_prompt, "answer": content})
                pending_prompt = ""
    if pending_prompt:
        turns.append({"prompt": pending_prompt, "answer": ""})
    return turns


def _official_code_branch_messages(messages: list[dict[str, Any]]) -> list[dict[str, str]]:
    official: list[dict[str, str]] = []
    for message in messages:
        if not isinstance(message, dict) or message.get("temporary") or message.get("status") == "thinking":
            continue
        role = str(message.get("role") or "").strip().lower()
        if role not in {"user", "assistant", "system"}:
            continue
        content = str(message.get("content") or "").strip()
        if content:
            official.append({"role": role, "content": content})
    return official


def _coerce_code_block_index(value: Any) -> int:
    try:
        return max(int(value), 0)
    except Exception:
        return 0


def _find_code_branch_thread(
    session_state: dict[str, Any],
    *,
    branch_id: str,
    research_uid: str,
) -> dict[str, Any] | None:
    threads = _normalize_code_branch_threads(session_state)
    if branch_id and isinstance(threads.get(branch_id), dict):
        return threads[branch_id]
    if research_uid:
        for thread in threads.values():
            if isinstance(thread, dict) and str(thread.get("research_uid") or "") == research_uid:
                return thread
    return None


def _ensure_code_branch_thread(
    session_state: dict[str, Any],
    *,
    branch_id: str,
    code: str,
    language: str,
    origin_key: str,
    block_index: int,
) -> dict[str, Any]:
    threads = _normalize_code_branch_threads(session_state)
    thread = threads.get(branch_id)
    if not isinstance(thread, dict):
        thread = {
            "branch_id": branch_id,
            "code": code,
            "language": language or "text",
            "origin_key": origin_key,
            "block_index": block_index,
            "title": _format_code_branch_title(language, block_index),
            "turns": [],
        }
        threads[branch_id] = thread
    return thread


def append_code_branch_turn(
    session_state: dict[str, Any],
    *,
    branch_id: str,
    prompt: str,
    answer: str,
) -> None:
    threads = _normalize_code_branch_threads(session_state)
    thread = threads.get(branch_id)
    if not isinstance(thread, dict):
        return
    turns = thread.get("turns")
    if not isinstance(turns, list):
        turns = []
        thread["turns"] = turns
    turns.append({"prompt": str(prompt or "").strip(), "answer": str(answer or "").strip()})


def update_code_branch_thread_title(
    session_state: dict[str, Any],
    *,
    branch_id: str,
    title: str,
) -> None:
    threads = _normalize_code_branch_threads(session_state)
    thread = threads.get(branch_id)
    if isinstance(thread, dict):
        thread["title"] = str(title or "").strip()
    branch = session_state.get("cecilia_code_branch")
    if isinstance(branch, dict) and str(branch.get("branch_id") or "") == branch_id:
        branch["title"] = str(title or "").strip()


def queue_code_branch_question(
    session_state: dict[str, Any],
    *,
    branch: dict[str, Any],
    question: str,
) -> bool:
    value = str(question or "").strip()
    if not value or bool(session_state.get("cecilia_code_branch_is_thinking", False)):
        return False

    messages = session_state.get("cecilia_code_branch_messages", [])
    if not isinstance(messages, list):
        messages = []
    history_messages = [item for item in messages if isinstance(item, dict)]
    messages.append({"role": "user", "content": value})
    session_state["cecilia_code_branch_messages"] = messages
    session_state["cecilia_code_branch_is_thinking"] = True
    session_state["cecilia_code_branch_pending_event"] = {
        "event_id": str(uuid4()),
        "question": value,
        "branch_id": str(branch.get("branch_id") or ""),
        "code": str(branch.get("code") or ""),
        "language": str(branch.get("language") or "text"),
        "research_uid": str(branch.get("research_uid") or ""),
        "project_uid": str(session_state.get("active_code_research_project_uid") or ""),
        "project_session_uid": str(
            branch.get("project_session_uid")
            or session_state.get("active_code_research_project_session_uid")
            or ""
        ),
        "title": str(branch.get("title") or ""),
        "history_messages": history_messages,
    }
    session_state["cecilia_code_branch_reset_input_pending"] = True
    return True


def replace_code_branch_thinking_message(
    session_state: dict[str, Any],
    *,
    answer: str,
) -> None:
    messages = session_state.get("cecilia_code_branch_messages", [])
    if not isinstance(messages, list):
        messages = []
    replacement = {"role": "assistant", "content": str(answer or "").strip()}
    messages = [
        item
        for item in messages
        if not (
            isinstance(item, dict)
            and (item.get("temporary") or item.get("status") == "thinking")
        )
    ]
    messages.append(replacement)
    session_state["cecilia_code_branch_messages"] = messages


def _build_code_block_context_scope(
    *,
    branch_id: str,
    code: str,
    language: str,
    origin_key: str,
    block_index: int,
    project_session_uid: str,
) -> dict[str, Any]:
    return {
        "type": "code-block",
        "branchId": branch_id,
        "sourceMessageId": origin_key,
        "sourceCodeBlockIndex": block_index,
        "projectSessionUid": project_session_uid,
        "language": language or "text",
        "code": code,
    }


def _ensure_code_block_research_session(
    *,
    branch_id: str,
    code: str,
    language: str,
    origin_key: str,
    block_index: int,
) -> str:
    project_uid = str(
        st.session_state.get("agent_project_selected_uid")
        or st.session_state.get("agent_current_project_uid")
        or ""
    ).strip()
    user_uuid = str(st.session_state.get("uuid") or "local-user").strip()
    project_session_uid = str(st.session_state.get("agent_current_session_uid") or "").strip()
    if not project_uid:
        return ""

    context_scope = _build_code_block_context_scope(
        branch_id=branch_id,
        code=code,
        language=language,
        origin_key=origin_key,
        block_index=block_index,
        project_session_uid=project_session_uid,
    )
    sessions = list_code_research_for_project(
        project_uid=project_uid,
        uuid=user_uuid,
        project_session_uid=project_session_uid,
    )
    for item in sessions:
        scope = item.get("context_scope")
        if not isinstance(scope, dict):
            continue
        if scope.get("type") == "code-block" and scope.get("branchId") == branch_id:
            return str(item.get("research_uid") or "")

    created = create_code_research_for_project(
        project_uid=project_uid,
        uuid=user_uuid,
        project_session_uid=project_session_uid,
        title=_format_code_branch_title(language, block_index),
        status="idle",
        context_scope=context_scope,
    )
    return str(created.get("research_uid") or "")


def inject_agent_center_ui_styles() -> None:
    st.markdown(
        """
        <style>
        header[data-testid="stHeader"] {
            background: transparent !important;
            height: 0 !important;
        }
        div[data-testid="stDecoration"] {
            display: none !important;
        }
        footer {
            display: none !important;
        }
        .block-container {
            padding-top: 1.4rem !important;
            padding-bottom: 1.5rem !important;
        }
        div[data-testid="stChatMessage"] {
            max-width: 860px;
            margin-left: auto;
            margin-right: auto;
        }
        div[data-testid="stChatMessage"] div[data-testid="stChatMessageContent"] {
            border-radius: 8px !important;
            padding: 0.95rem 1.05rem !important;
            box-shadow: 0 12px 28px rgba(23, 32, 51, 0.06) !important;
        }
        div[data-testid="stChatMessage"]:has(div[data-testid="stChatMessageAvatarUser"]) div[data-testid="stChatMessageContent"] {
            background: #ffffff !important;
            border: 1px solid #d8e0ec !important;
        }
        div[data-testid="stChatMessage"]:has(div[data-testid="stChatMessageAvatarAssistant"]) div[data-testid="stChatMessageContent"] {
            background: #f6f9fe !important;
            border: 1px solid #d8e0ec !important;
        }
        div[data-testid="stChatInput"] {
            max-width: 900px !important;
            margin: 16px auto 20px auto !important;
            padding: 0 !important;
            background: transparent !important;
            font-family: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", "Microsoft YaHei", sans-serif !important;
        }
        div[data-testid="stChatInput"] > div {
            position: relative !important;
            min-height: 62px !important;
            padding: 9px 12px !important;
            border: 1px solid rgba(148, 163, 184, 0.24) !important;
            border-radius: 22px !important;
            background: rgba(255, 255, 255, 0.96) !important;
            box-shadow: 0 14px 34px rgba(15, 23, 42, 0.08) !important;
            transition: border-color 160ms ease, box-shadow 160ms ease, background 160ms ease !important;
        }
        div[data-testid="stChatInput"]:focus-within > div {
            border-color: rgba(71, 104, 181, 0.46) !important;
            box-shadow: 0 16px 38px rgba(15, 23, 42, 0.1), 0 0 0 3px rgba(71, 104, 181, 0.12) !important;
            background: #ffffff !important;
        }
        div[data-testid="stChatInput"] div[data-baseweb="textarea"],
        div[data-testid="stChatInput"] div[data-baseweb="input"] {
            border: 0 !important;
            background: transparent !important;
            box-shadow: none !important;
        }
        div[data-testid="stChatInput"] div[data-baseweb="textarea"]:focus-within,
        div[data-testid="stChatInput"] div[data-baseweb="input"]:focus-within {
            border: 0 !important;
            box-shadow: none !important;
        }
        div[data-testid="stChatInput"] textarea,
        div[data-testid="stChatInput"] input {
            min-height: 44px !important;
            padding: 10px 58px 10px 14px !important;
            border: 0 !important;
            border-radius: 18px !important;
            outline: none !important;
            background: transparent !important;
            box-shadow: none !important;
            color: #172033 !important;
            font-family: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", "Microsoft YaHei", sans-serif !important;
            font-size: 15.5px !important;
            line-height: 1.5 !important;
            resize: none !important;
        }
        div[data-testid="stChatInput"] textarea::placeholder,
        div[data-testid="stChatInput"] input::placeholder {
            color: rgba(82, 97, 116, 0.7) !important;
            font-weight: 400 !important;
        }
        div[data-testid="stChatInput"] div[data-testid="stChatInputSubmitButton"] {
            position: absolute !important;
            right: 14px !important;
            bottom: 12px !important;
            z-index: 2 !important;
        }
        div[data-testid="stChatInput"] div[data-testid="stChatInputSubmitButton"] button {
            width: 38px !important;
            height: 38px !important;
            min-width: 38px !important;
            min-height: 38px !important;
            padding: 0 !important;
            border: 1px solid rgba(15, 23, 42, 0.1) !important;
            border-radius: 14px !important;
            background: #172033 !important;
            color: #ffffff !important;
            box-shadow: 0 9px 20px rgba(23, 32, 51, 0.18) !important;
            transform: none !important;
            transition: transform 150ms ease, box-shadow 150ms ease, background 150ms ease, opacity 150ms ease !important;
        }
        div[data-testid="stChatInput"] div[data-testid="stChatInputSubmitButton"] button:hover:not(:disabled) {
            background: #24364f !important;
            border-color: rgba(15, 23, 42, 0.16) !important;
            box-shadow: 0 12px 24px rgba(23, 32, 51, 0.22) !important;
            transform: translateY(-1px) !important;
        }
        div[data-testid="stChatInput"] div[data-testid="stChatInputSubmitButton"] button:active:not(:disabled) {
            transform: translateY(0) scale(0.98) !important;
            box-shadow: 0 7px 16px rgba(23, 32, 51, 0.2) !important;
        }
        div[data-testid="stChatInput"] div[data-testid="stChatInputSubmitButton"] button:disabled {
            background: #94a3b8 !important;
            border-color: rgba(148, 163, 184, 0.34) !important;
            color: rgba(255, 255, 255, 0.82) !important;
            opacity: 0.48 !important;
            cursor: not-allowed !important;
            box-shadow: none !important;
            transform: none !important;
        }
        div[data-testid="stChatInput"] div[data-testid="stChatInputSubmitButton"] button[disabled]::after {
            display: none !important;
        }
        div[data-testid="stChatInput"] div[data-testid="stChatInputSubmitButton"] button svg {
            width: 18px !important;
            height: 18px !important;
            color: currentColor !important;
            stroke-width: 2.2 !important;
        }
        .cecilia-summary-card {
            border: 1px solid #d8e0ec;
            border-radius: 8px;
            background: #ffffff;
            padding: 12px 14px;
            margin-bottom: 12px;
            box-shadow: 0 10px 24px rgba(23, 32, 51, 0.05);
        }
        .cecilia-code-action-row {
            margin: 0.5rem 0 1rem 0;
        }
        .cecilia-code-branch-panel {
            border: 1px solid #d8e0ec;
            border-radius: 8px;
            background: #ffffff;
            padding: 0.65rem;
            margin-top: 0.15rem;
        }
        .cecilia-code-branch-panel-title {
            color: #172033;
            font-size: 0.82rem;
            font-weight: 700;
            margin-bottom: 0.45rem;
        }
        .cecilia-code-tree {
            border-left: 2px solid #14b8a6;
            margin: 0.6rem 0 0.9rem 0.35rem;
            padding-left: 0.8rem;
        }
        .cecilia-code-tree-node {
            border: 1px solid #d8e0ec;
            border-radius: 6px;
            background: #ffffff;
            margin: 0.35rem 0;
            padding: 0.45rem 0.55rem;
        }
        .cecilia-code-tree-root {
            color: #3557a5;
            font-weight: 700;
        }
        .cecilia-code-tree-meta {
            color: #52657f;
            font-size: 0.78rem;
        }
        .cecilia-code-thinking {
            border: 1px solid #d8e0ec;
            border-radius: 8px;
            background: #f8fbff;
            color: #526174;
            font-size: 0.9rem;
            padding: 0.7rem 0.8rem;
            margin: 0.55rem 0;
        }
        .cecilia-code-thinking::before {
            content: "";
            display: inline-block;
            width: 0.55rem;
            height: 0.55rem;
            margin-right: 0.45rem;
            border-radius: 999px;
            background: #14b8a6;
            box-shadow: 0 0 0 rgba(20, 184, 166, 0.45);
            animation: cecilia-code-pulse 1.15s ease-in-out infinite;
            vertical-align: 0.02rem;
        }
        @keyframes cecilia-code-pulse {
            0% { transform: scale(0.9); opacity: 0.55; }
            50% { transform: scale(1.12); opacity: 1; }
            100% { transform: scale(0.9); opacity: 0.55; }
        }
        .cecilia-code-composer {
            border: 1px solid #d8e0ec;
            border-radius: 8px;
            background: linear-gradient(180deg, #ffffff 0%, #f8fbff 100%);
            padding: 0.7rem;
            margin-top: 0.85rem;
            box-shadow: 0 10px 24px rgba(23, 32, 51, 0.05);
        }
        .cecilia-code-composer-hint {
            color: #526174;
            font-size: 0.78rem;
            margin-bottom: 0.35rem;
        }
        .cecilia-code-composer textarea {
            border: 0 !important;
            background: transparent !important;
            box-shadow: none !important;
            resize: vertical;
        }
        textarea[aria-label="代码块讨论输入"] {
            border: 1px solid #d8e0ec !important;
            border-radius: 8px !important;
            background: #ffffff !important;
            box-shadow: 0 8px 18px rgba(23, 32, 51, 0.04) !important;
            resize: vertical;
        }
        textarea[aria-label="代码块讨论输入"]:focus {
            border-color: #8fa6cc !important;
            box-shadow: 0 0 0 3px rgba(71, 104, 181, 0.14) !important;
        }
        .cecilia-code-composer [data-testid="stTextArea"] label {
            display: none;
        }
        .cecilia-code-composer-actions {
            display: flex;
            justify-content: flex-end;
            align-items: center;
            gap: 0.45rem;
            color: #526174;
            font-size: 0.78rem;
            margin-top: 0.2rem;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_guidance_card(concept: Concept) -> None:
    service = get_shared_knowledge_service()
    papers = service.get_recommended_papers_for_concept(concept)
    learning_path = service.get_full_learning_path(concept.concept_id)

    with st.container(border=True):
        st.markdown(f"### Cecilia | {concept.name}")
        st.markdown("**直观解释**")
        st.write(concept.intuitive_explanation)

        st.markdown("**形式定义**")
        st.write(concept.formal_definition)

        st.markdown("**前置概念**")
        if concept.prerequisites:
            st.markdown(" -> ".join(f"`{item}`" for item in concept.prerequisites))
        else:
            st.caption("暂无前置概念。")

        st.markdown("**学习路径**")
        if learning_path:
            st.markdown(" -> ".join(f"**{item}**" for item in learning_path))
        else:
            st.caption("暂无学习路径。")

        st.markdown("**推荐论文**")
        if papers:
            for paper in papers:
                st.markdown(f"- **{paper.title}**")
                st.caption(paper.reading_tips)
        else:
            st.caption("暂无推荐论文。")


def render_session_summary(summary_text: str) -> None:
    if not str(summary_text or "").strip():
        return
    st.markdown(
        f"<div class='cecilia-summary-card'><strong>会话摘要</strong><br>{escape(str(summary_text))}</div>",
        unsafe_allow_html=True,
    )
def _open_code_branch(
    *,
    code: str,
    language: str,
    origin_key: str,
    block_index: int,
) -> None:
    branch_id = _build_code_branch_id(origin_key=origin_key, block_index=block_index, code=code)
    thread = _ensure_code_branch_thread(
        st.session_state,
        branch_id=branch_id,
        code=code,
        language=language,
        origin_key=origin_key,
        block_index=block_index,
    )
    research_uid = _ensure_code_block_research_session(
        branch_id=branch_id,
        code=code,
        language=language,
        origin_key=origin_key,
        block_index=block_index,
    )
    project_session_uid = str(st.session_state.get("agent_current_session_uid") or "").strip()
    if research_uid:
        thread["research_uid"] = research_uid
    thread["project_session_uid"] = project_session_uid
    st.session_state["cecilia_code_branch"] = {
        "open": True,
        "branch_id": branch_id,
        "code": code,
        "language": language or "text",
        "origin_key": origin_key,
        "block_index": block_index,
        "title": str(thread.get("title") or _format_code_branch_title(language, block_index)),
        "research_uid": research_uid,
        "project_session_uid": project_session_uid,
    }
    if research_uid:
        st.session_state["active_code_research_uid"] = research_uid
        st.session_state["active_code_research_project_uid"] = str(
            st.session_state.get("agent_project_selected_uid")
            or st.session_state.get("agent_current_project_uid")
            or ""
        )
        st.session_state["active_code_research_project_session_uid"] = project_session_uid
    persisted_messages: list[dict[str, str]] = []
    project_uid = str(st.session_state.get("active_code_research_project_uid") or "")
    user_uuid = str(st.session_state.get("uuid") or "local-user")
    if research_uid and project_uid and user_uuid:
        try:
            persisted_messages = _official_code_branch_messages(
                list_code_research_messages_for_project(
                    research_uid=research_uid,
                    project_uid=project_uid,
                    uuid=user_uuid,
                )
            )
        except Exception:
            persisted_messages = []
    if persisted_messages:
        thread["turns"] = _turns_from_messages(persisted_messages)
    st.session_state["cecilia_code_branch_messages"] = persisted_messages or _messages_from_turns(thread.get("turns", []))
    st.session_state["cecilia_code_branch_reset_input_pending"] = True
    st.rerun()


def open_code_branch_from_research_session(
    item: dict[str, Any],
    project_uid: str,
    *,
    session_state: dict[str, Any] | None = None,
    list_messages_fn: Any | None = None,
) -> None:
    """Restore the code-block discussion panel from a project research session."""
    state = st.session_state if session_state is None else session_state
    research_uid = str(item.get("research_uid") or item.get("uid") or item.get("id") or "").strip()
    title = str(item.get("title") or "").strip() or "代码深入研讨"
    scope = item.get("context_scope")
    context_scope = scope if isinstance(scope, dict) else {}
    project_session_uid = str(
        item.get("project_session_uid")
        or context_scope.get("projectSessionUid")
        or context_scope.get("project_session_uid")
        or ""
    ).strip()

    scope_code = str(context_scope.get("code") or "")
    code = scope_code
    language = str(context_scope.get("language") or "text").strip() or "text"
    origin_key = str(
        context_scope.get("sourceMessageId")
        or context_scope.get("source_message_id")
        or context_scope.get("origin_key")
        or research_uid
        or title
    )
    block_index = _coerce_code_block_index(
        context_scope.get("sourceCodeBlockIndex")
        if "sourceCodeBlockIndex" in context_scope
        else context_scope.get("block_index")
    )
    branch_id = str(context_scope.get("branchId") or context_scope.get("branch_id") or "").strip()
    if not branch_id and code:
        branch_id = _build_code_branch_id(origin_key=origin_key, block_index=block_index, code=code)
    if not branch_id:
        branch_id = research_uid or _build_code_branch_id(origin_key=origin_key, block_index=block_index, code=title)

    thread = _find_code_branch_thread(state, branch_id=branch_id, research_uid=research_uid)
    if isinstance(thread, dict):
        if not code:
            code = str(thread.get("code") or "")
        if language == "text" and thread.get("language"):
            language = str(thread.get("language") or "text")
        if origin_key in {research_uid, title, ""} and thread.get("origin_key"):
            origin_key = str(thread.get("origin_key") or origin_key)
        if "sourceCodeBlockIndex" not in context_scope and "block_index" not in context_scope:
            block_index = _coerce_code_block_index(thread.get("block_index"))
    if not isinstance(thread, dict):
        thread = _ensure_code_branch_thread(
            state,
            branch_id=branch_id,
            code=code,
            language=language,
            origin_key=origin_key,
            block_index=block_index,
        )
    thread["research_uid"] = research_uid
    thread["title"] = title
    thread["code"] = code
    thread["language"] = language
    thread["origin_key"] = origin_key
    thread["block_index"] = block_index
    thread["project_session_uid"] = project_session_uid
    user_uuid = str(state.get("uuid") or "").strip()
    if not user_uuid and session_state is None:
        user_uuid = "local-user"
    persisted_messages: list[dict[str, str]] = []
    if research_uid and project_uid and user_uuid:
        loader = list_messages_fn or list_code_research_messages_for_project
        try:
            raw_messages = loader(
                research_uid=research_uid,
                project_uid=str(project_uid or ""),
                uuid=user_uuid,
            )
        except Exception:
            raw_messages = []
        if isinstance(raw_messages, list):
            persisted_messages = _official_code_branch_messages(raw_messages)
    if persisted_messages:
        thread["turns"] = _turns_from_messages(persisted_messages)

    warning = ""
    if not isinstance(scope, dict) or not scope_code:
        warning = "该讨论缺少来源代码块上下文，可能是旧数据或创建时未保存完整信息。"

    state["active_code_research_uid"] = research_uid
    state["active_code_research_project_uid"] = str(project_uid or "")
    state["active_code_research_project_session_uid"] = project_session_uid
    state["cecilia_code_branch"] = {
        "open": True,
        "branch_id": branch_id,
        "code": code,
        "language": language,
        "origin_key": origin_key,
        "block_index": block_index,
        "research_uid": research_uid,
        "project_session_uid": project_session_uid,
        "title": title,
        "context_warning": warning,
    }
    state["cecilia_code_branch_messages"] = persisted_messages or _messages_from_turns(thread.get("turns", []))
    state["cecilia_code_branch_reset_input_pending"] = True


def _render_code_branch_button(
    *,
    code: str,
    language: str,
    key_prefix: str,
    block_index: int,
) -> None:
    st.markdown(
        "<div class='cecilia-code-branch-panel'>"
        "<div class='cecilia-code-branch-panel-title'>代码块深入讨论</div>"
        "</div>",
        unsafe_allow_html=True,
    )
    if st.button(
        "深入讨论这段代码",
        key=f"{key_prefix}_code_branch_{block_index}",
        use_container_width=True,
    ):
        _open_code_branch(
            code=code,
            language=language,
            origin_key=key_prefix,
            block_index=block_index,
        )


def render_markdown_with_code_branch_actions(text: str, *, key_prefix: str) -> None:
    unsafe_markdown = "cecilia-citation-anchor" in str(text or "")
    if "```" not in str(text or ""):
        st.markdown(str(text or ""), unsafe_allow_html=unsafe_markdown)
        return

    code_block_index = 0
    for segment in _split_markdown_code_segments(str(text or "")):
        if segment["type"] == "markdown":
            st.markdown(segment["content"], unsafe_allow_html=unsafe_markdown)
            continue

        language = segment.get("language", "text")
        code = segment.get("content", "")
        st.code(code, language=language)
        _render_code_branch_button(
            code=code,
            language=language,
            key_prefix=key_prefix,
            block_index=code_block_index,
        )
        code_block_index += 1


def render_code_branch_actions_from_text(text: str, *, key_prefix: str) -> None:
    render_markdown_with_code_branch_actions(text, key_prefix=key_prefix)


def _render_code_branch_tree(threads: dict[str, dict[str, Any]], active_branch_id: str) -> None:
    if not threads:
        return
    st.markdown("### 代码块讨论")
    st.caption("讨论分支按来源代码块和问题轮次整理。")
    for branch_id, thread in threads.items():
        turns = thread.get("turns") if isinstance(thread.get("turns"), list) else []
        language = str(thread.get("language") or "text")
        block_index = int(thread.get("block_index") or 0)
        title = _localize_code_branch_title(
            str(thread.get("title") or ""),
            language=language,
            block_index=block_index,
        )
        expanded = branch_id == active_branch_id
        with st.expander(f"{title}（{len(turns)} 个问题）", expanded=expanded):
            st.markdown(
                "<div class='cecilia-code-tree'>"
                f"<div class='cecilia-code-tree-root'>{escape(title)}</div>"
                f"<div class='cecilia-code-tree-meta'>语言：{escape(_display_code_language(language))}</div>"
                "</div>",
                unsafe_allow_html=True,
            )
            if not turns:
                st.caption("还没有问题。")
            for turn_index, turn in enumerate(turns, start=1):
                prompt_preview = _preview_branch_text(str(turn.get("prompt") or ""))
                with st.container(border=True):
                    st.markdown(f"**第 {turn_index} 个问题：{prompt_preview}**")
                    st.markdown("**问题**")
                    st.markdown(str(turn.get("prompt") or ""))
                    st.markdown("**回答**")
                    answer = str(turn.get("answer") or "")
                    st.markdown(answer)
            if branch_id != active_branch_id:
                if st.button("继续讨论这段代码", key=f"resume_code_branch_{branch_id}", use_container_width=True):
                    _open_code_branch(
                        code=str(thread.get("code") or ""),
                        language=str(thread.get("language") or "text"),
                        origin_key=str(thread.get("origin_key") or branch_id),
                        block_index=int(thread.get("block_index") or 1),
                    )


def render_code_branch_sidebar() -> dict[str, Any] | None:
    branch = st.session_state.get("cecilia_code_branch")
    threads = _normalize_code_branch_threads(st.session_state)
    active_branch_id = str(branch.get("branch_id") or "") if isinstance(branch, dict) else ""
    _render_code_branch_tree(threads, active_branch_id)

    if not isinstance(branch, dict) or not branch.get("open"):
        return None

    messages = st.session_state.get("cecilia_code_branch_messages", [])
    if not isinstance(messages, list):
        messages = []
        st.session_state["cecilia_code_branch_messages"] = messages

    title = str(branch.get("title") or "代码块深入讨论")
    st.markdown(f"### {title}")
    st.caption("围绕选中的代码块继续提问，不会启动全局代码研究流程。")
    warning = str(branch.get("context_warning") or "").strip()
    if warning:
        st.warning(warning)
    with st.expander("来源代码块", expanded=False):
        source_code = str(branch.get("code") or "")
        if source_code:
            st.code(source_code, language=str(branch.get("language") or "text"))
        else:
            st.caption("暂无来源代码。")

    for message in _official_code_branch_messages([item for item in messages if isinstance(item, dict)]):
        role = str(message.get("role") or "assistant")
        with st.chat_message(role):
            content = str(message.get("content") or "")
            st.markdown(content)

    if bool(st.session_state.get("cecilia_code_branch_reset_input_pending", False)):
        st.session_state["cecilia_code_branch_input"] = ""
        st.session_state["cecilia_code_branch_reset_input_pending"] = False

    is_thinking = bool(st.session_state.get("cecilia_code_branch_is_thinking", False))
    with st.container(border=True):
        st.markdown("<div class='cecilia-code-composer-hint'>继续围绕这段代码追问</div>", unsafe_allow_html=True)
        prompt = st.text_area(
            "代码块讨论输入",
            key="cecilia_code_branch_input",
            height=92,
            placeholder="继续追问这段代码的 bug、边界条件、重构方式或项目适配性…",
            label_visibility="collapsed",
            disabled=is_thinking,
        )
        close_col, spacer_col, send_col = st.columns([0.28, 0.28, 0.44])
        close_clicked = close_col.button("关闭", use_container_width=True, disabled=is_thinking)
        send_clicked = send_col.button(
            "发送",
            use_container_width=True,
            type="primary",
            disabled=is_thinking or not str(prompt or "").strip(),
        )
        if is_thinking:
            spacer_col.caption("正在分析…")

    if close_clicked:
        st.session_state["cecilia_code_branch"] = None
        st.session_state["cecilia_code_branch_reset_input_pending"] = True
        st.rerun()

    if send_clicked and queue_code_branch_question(st.session_state, branch=branch, question=str(prompt or "")):
        st.rerun()
    return None


def apply_cecilia_choice(
    *,
    session_state: dict[str, Any],
    concept: Concept,
    choice: str,
) -> None:
    is_deep_dive = choice == "deep_dive"
    session_state["user_choice"] = choice
    session_state["allow_answer"] = True
    session_state["allow_answer_concept_id"] = concept.concept_id
    session_state["is_explaining"] = is_deep_dive
    session_state["pending_concept"] = None
    session_state["cecilia_pending_concept_id"] = None
    session_state["cecilia_path_choice_concept_id"] = None
    session_state["cecilia_guidance_concept"] = concept if is_deep_dive else None
    session_state["cecilia_choice_just_made"] = concept.concept_id
    session_state["cecilia_choice_value_just_made"] = choice
    session_state["show_dialog"] = False


@st.dialog("Cecilia 学习路径")
def show_cecilia_choice_dialog(concept: Concept) -> None:
    st.markdown(
        """
        <style>
        div[role="dialog"] {
            background-color: #FFFFFF !important;
            color: #111111 !important;
        }
        div[data-testid="stDialog"] {
            background-color: rgba(0, 0, 0, 0.5) !important;
        }
        div[role="dialog"] .stButton > button {
            background: #0b57d0 !important;
            color: #ffffff !important;
            border: 1px solid #0b57d0 !important;
            border-radius: 6px !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )
    st.write(f"我注意到这个问题可能涉及 **{concept.name}**。要先学习这个概念吗？")

    left_col, right_col = st.columns(2)
    with left_col:
        if st.button("深入学习", key=f"cecilia_yes_{concept.concept_id}", use_container_width=True):
            apply_cecilia_choice(session_state=st.session_state, concept=concept, choice="deep_dive")
            st.rerun()

    with right_col:
        if st.button("继续回答", key=f"cecilia_skip_{concept.concept_id}", use_container_width=True):
            apply_cecilia_choice(session_state=st.session_state, concept=concept, choice="back_to_paper")
            st.rerun()
