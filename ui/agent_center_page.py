def run_agent_center_page() -> None:
    import json
    import logging
    import os
    from functools import partial

    import streamlit as st
    import streamlit.components.v1 as components
    from langgraph.checkpoint.sqlite import SqliteSaver

    DEBUG_MODE = os.getenv("DEBUG", "").lower() in {"1", "true", "yes"}

    from agent.adapters import (
        append_code_research_turn_for_project,
        apply_runtime_tuning_env_for_user,
        count_session_messages_for_project,
        create_chat_model,
        create_leader_session,
        create_project_evidence_retriever,
        create_session_for_project,
        delete_session_for_project,
        ensure_default_session_for_project,
        extract_document_payload,
        list_project_files_for_user,
        list_session_messages_for_project,
        list_session_messages_page_for_project,
        list_sessions_for_project,
        list_user_files,
        list_user_projects,
        load_cached_extraction,
        read_user_api_key,
        read_user_base_url,
        read_user_model_name,
        read_user_policy_router_api_key,
        read_user_policy_router_base_url,
        read_user_policy_router_model_name,
        save_cached_extraction,
        save_output,
        save_session_messages_for_project,
        update_code_research_for_project,
        update_session_for_project,
    )
    from agent.application.agent_center import (
        append_assistant_turn_message,
        append_skill_context_texts,
        apply_turn_result,
        build_hinted_prompt,
        build_routing_context,
        build_runtime_deps_from_session_state,
        build_scope_cache_caption,
        build_session_maps,
        build_session_preview,
        build_turn_execution_context,
        clear_turn_lock,
        create_and_select_session,
        delete_and_select_next_session,
        enqueue_user_turn,
        ensure_project_sessions,
        format_session_option,
        gate_prompt_and_enqueue,
        get_history_paging_state,
        is_default_session_name,
        load_scope_docs_with_text,
        parse_session_summary_payload,
        persist_turn_memory,
        prepare_scope_runtime,
        resolve_active_prompt,
        resolve_archive_target,
        resolve_current_session_uid,
        resolve_policy_or_primary_model_config,
        resolve_runtime_session_id,
        resolve_selected_doc_uid_for_logging,
        resolve_shortcut_model_name,
        sanitize_session_title,
        serialize_output_content,
        should_allow_delete_session,
        store_turn_metrics,
        update_selected_session_map,
        validate_runtime_prerequisites,
        with_language_hint,
    )
    from agent.application.agent_center import (
        clear_project_runtime as clear_project_runtime_state,
    )
    from agent.application.agent_center import (
        conversation_key as build_conversation_key,
    )
    from agent.application.agent_center import (
        drop_agent_session_cache as drop_agent_session_cache_state,
    )
    from agent.application.agent_center import (
        drop_conversation_cache as drop_conversation_cache_state,
    )
    from agent.application.agent_center import (
        ensure_agent_runtime as ensure_agent_runtime_state,
    )
    from agent.application.agent_center import (
        ensure_compact_summary as ensure_compact_summary_state,
    )
    from agent.application.agent_center import (
        ensure_conversation_messages as ensure_conversation_messages_state,
    )
    from agent.application.agent_center import (
        has_cached_agent_session as has_cached_agent_session_state,
    )
    from agent.application.agent_center import (
        load_document_text as load_document_text_state,
    )
    from agent.application.agent_center import (
        load_more_conversation_messages as load_more_conversation_messages_state,
    )
    from agent.application.agent_center import (
        persist_active_conversation as persist_active_conversation_state,
    )
    from agent.application.agent_center import (
        prepare_agent_session as prepare_agent_session_state,
    )
    from agent.application.agent_center import (
        scope_signature as build_scope_signature,
    )
    from agent.application.agent_center import (
        session_key as build_session_key,
    )
    from agent.application.agent_center import (
        update_context_usage as update_context_usage_state,
    )
    from agent.application.agent_center.facade import (
        AgentCenterTurnRequest,
        execute_agent_center_turn,
    )
    from agent.application.knowledge.service import get_shared_knowledge_service
    from agent.application.language import detect_language
    from agent.context_governance import (
        build_context_usage_snapshot,
        extract_skill_context_texts_from_trace,
    )
    from agent.logging_utils import configure_application_logging, logging_context
    from agent.memory.policy import (
        inject_long_term_memory,
    )
    from agent.memory.store import (
        get_project_session_compact_memory,
        search_project_memory_items,
    )
    from agent.metrics import record_query_metrics
    from agent.mindmap_renderer import render_mindmap_html_with_cli
    from agent.output_cleaner import strip_internal_stream_artifacts
    from agent.session_state import initialize_agent_center_session_state
    from agent.ui_helpers import (
        _get_doc_metrics,
        _infer_output_type,
        _normalize_evidence_items,
        _render_chat_history,
        _render_context_usage,
        _render_output_archive,
        _render_workflow_metrics,
    )
    from ui.agent_center.controller import (
        load_files_from_db,
        load_projects_from_db,
        render_chat_history_panel,
        render_project_session_sidebar,
        render_strategy_sidebar,
    )
    from ui.agent_center.state import (
        clear_project_runtime,
        ensure_agent_runtime,
        has_cached_agent_session,
        load_document_text,
        prepare_agent_session,
        update_context_usage,
    )
    from ui.agent_center_sidebar import (
        render_pinned_human_requests_panel,
        render_pinned_plan_panel,
        render_pinned_todo_panel,
    )
    from ui.agent_center_turn_view import render_stream_preview, render_turn_result
    from ui.cecilia_components import (
        append_code_branch_turn,
        fallback_code_research_title,
        inject_agent_center_ui_styles,
        is_default_code_block_research_title,
        render_code_branch_actions_from_text,
        render_code_branch_sidebar,
        render_guidance_card,
        render_session_summary,
        replace_code_branch_thinking_message,
        sanitize_code_research_title,
        show_cecilia_choice_dialog,
        update_code_branch_thread_title,
    )
    from ui.page_bootstrap import bootstrap_page_context
    from ui.project_workspace import (
        build_project_doc_count_map,
        inject_workspace_styles,
        render_project_context_hint,
        render_workspace_status_bar,
        select_project_sidebar,
        select_scope_documents_drawer,
    )
    from ui.theme import inject_global_theme

    configure_application_logging(debug_mode=DEBUG_MODE, default_level="INFO")
    logger = logging.getLogger("llm_app.agent_center")
    MODE_LEADER = "leader"
    knowledge_service = get_shared_knowledge_service()

    st.set_page_config(page_title="Cecilia - 专业 AI 导师", page_icon=":material/school:")
    st.title("Cecilia")
    st.caption("专业 AI 全科导师与研究助手")
    inject_global_theme()
    inject_agent_center_ui_styles()
    bootstrap_page_context(
        session_state=st.session_state,
        db_name="./database.sqlite",
        ensure_default_project=True,
        sync_existing_files=False,
        state_defaults={
            "files": [],
            "projects": [],
        },
    )
    st.session_state.setdefault("is_explaining", False)
    st.session_state.setdefault("user_choice", None)
    st.session_state.setdefault("show_dialog", False)
    st.session_state.setdefault("allow_answer", False)
    st.session_state.setdefault("allow_answer_concept_id", None)
    st.session_state.setdefault("cecilia_code_branch", None)
    st.session_state.setdefault("cecilia_code_branch_messages", [])
    st.session_state.setdefault("cecilia_session_summaries", {})
    st.session_state.setdefault("cecilia_last_matched_concept_id", None)
    st.session_state.setdefault("cecilia_pending_concept_id", None)
    st.session_state.setdefault("pending_concept", None)
    st.session_state.setdefault("cecilia_last_prerequisite_name", None)
    api_key = read_user_api_key()

    def _stream_plain_text(text: str):
        for line in str(text or "").splitlines(keepends=True):
            yield line

    @st.cache_resource(show_spinner=False)
    def _get_fast_shortcut_model(
        resolved_api_key: str,
        resolved_base_url: str | None,
        resolved_model_name: str,
    ):
        return create_chat_model(
            api_key=resolved_api_key,
            model_name=resolved_model_name,
            base_url=resolved_base_url,
            temperature=0.1,
        )

    def _chunk_to_text(chunk) -> str:
        content = getattr(chunk, "content", "")
        if isinstance(content, str):
            return content
        if isinstance(content, list):
            parts: list[str] = []
            for item in content:
                if isinstance(item, dict):
                    text = item.get("text")
                    if isinstance(text, str):
                        parts.append(text)
            return "".join(parts)
        return ""

    def _stream_clean_model_text(chunks):
        buffered = ""
        emitted = ""
        for chunk in chunks:
            piece = _chunk_to_text(chunk)
            if not piece:
                continue
            buffered += piece
            cleaned = strip_internal_stream_artifacts(buffered)
            if not cleaned.startswith(emitted):
                continue
            delta = cleaned[len(emitted) :]
            if not delta:
                continue
            emitted = cleaned
            yield delta

    def _stream_knowledge_answer(*, query: str, concept) -> str:
        from langchain_core.messages import HumanMessage, SystemMessage

        fast_model_name = os.getenv("CECILIA_FAST_MODEL", "gpt-4o-mini")
        fast_model = _get_fast_shortcut_model(
            api_key,
            read_user_base_url(),
            fast_model_name,
        ).bind(max_tokens=800)
        knowledge_context = knowledge_service.build_concept_guidance_context(concept)
        messages = [
            SystemMessage(
                content=(
                    "你是 Cecilia，一位专业的 AI 导师。"
                    "默认使用中文，直接回答问题，不要寒暄。"
                    "请基于提供的知识库材料，输出结构化、准确、简洁的讲解。"
                )
            ),
            HumanMessage(
                content=(
                    f"用户问题：{query}\n\n"
                    f"知识库材料：\n{knowledge_context}\n\n"
                    "请用 Markdown 输出：定义、核心原理、前置知识、相关论文。"
                )
            ),
        ]
        with st.chat_message("assistant"):
            return str(
                st.write_stream(_stream_clean_model_text(fast_model.stream(messages))) or ""
            )

    def _build_knowledge_fallback_answer(*, query: str, concept) -> str:
        papers = knowledge_service.get_recommended_papers_for_concept(concept)
        paper_lines = [f"- {paper.title}" for paper in papers[:3]]
        prerequisite_text = "、".join(concept.prerequisites) if concept.prerequisites else "无"
        sections = [
            f"## {concept.name}",
            f"**定义**\n{concept.formal_definition}",
            f"**直觉理解**\n{concept.intuitive_explanation}",
            f"**前置知识**\n{prerequisite_text}",
        ]
        if paper_lines:
            sections.append("**相关论文**\n" + "\n".join(paper_lines))
        sections.append(f"**用户问题**\n{query}")
        return "\n\n".join(sections)


    def _stream_fast_knowledge_answer(*, query: str, concept) -> str:
        from langchain_core.messages import HumanMessage, SystemMessage

        fast_model_name = os.getenv("CECILIA_FAST_MODEL", "gpt-4o-mini")
        fast_model = _get_fast_shortcut_model(
            api_key,
            read_user_base_url(),
            fast_model_name,
        ).bind(max_tokens=800)
        knowledge_context = knowledge_service.build_concept_guidance_context(concept)
        messages = [
            SystemMessage(
                content=(
                    "你是 Cecilia，一位专业的 AI 导师。"
                    "默认使用中文，直接回答问题，不要寒暄。"
                    "请基于提供的知识库材料，输出结构化、准确、简洁的讲解。"
                )
            ),
            HumanMessage(
                content=(
                    f"用户问题：{query}\n\n"
                    f"知识库材料：\n{knowledge_context}\n\n"
                    "请用 Markdown 输出：定义、核心原理、前置知识、相关论文。"
                )
            ),
        ]
        with st.chat_message("assistant"):
            return str(
                st.write_stream(_stream_clean_model_text(fast_model.stream(messages))) or ""
            )

    def _build_fast_knowledge_fallback_answer(*, query: str, concept) -> str:
        papers = knowledge_service.get_recommended_papers_for_concept(concept)
        paper_lines = [f"- {paper.title}" for paper in papers[:3]]
        prerequisite_text = "、".join(concept.prerequisites) if concept.prerequisites else "无"
        sections = [
            f"## {concept.name}",
            f"**定义**\n{concept.formal_definition}",
            f"**直觉理解**\n{concept.intuitive_explanation}",
            f"**前置知识**\n{prerequisite_text}",
        ]
        if paper_lines:
            sections.append("**相关论文**\n" + "\n".join(paper_lines))
        sections.append(f"**用户问题**\n{query}")
        return "\n\n".join(sections)

    def _build_local_knowledge_fallback_answer(*, query: str, concept) -> str:
        papers = knowledge_service.get_recommended_papers_for_concept(concept)
        paper_lines = [f"- {paper.title}" for paper in papers[:3]]
        prerequisite_text = "、".join(concept.prerequisites) if concept.prerequisites else "暂无"
        sections = [
            f"## {concept.name}",
            f"**定义**\n{concept.formal_definition}",
            f"**直觉解释**\n{concept.intuitive_explanation}",
            f"**前置知识**\n{prerequisite_text}",
        ]
        if paper_lines:
            sections.append("**相关论文**\n" + "\n".join(paper_lines))
        sections.append(f"**当前问题**\n{query}")
        return "\n\n".join(sections)

    def _stream_general_tutor_answer(*, query: str) -> str:
        from langchain_core.messages import HumanMessage, SystemMessage

        fast_model_name = os.getenv("CECILIA_FAST_MODEL", "gpt-4o-mini")
        fast_model = _get_fast_shortcut_model(
            api_key,
            read_user_base_url(),
            fast_model_name,
        ).bind(max_tokens=800)
        messages = [
            SystemMessage(
                content=(
                    "你是 Cecilia，一位专业的 AI 导师。"
                    "请始终使用中文，直接、准确、简洁地回答问题。"
                    "当前概念不在本地教案中。请利用你作为 Cecilia（专业 AI 导师）的通用知识库，"
                    "为用户提供准确、简洁、专业的中文解析。"
                    "严禁说“我不清楚”或“知识库没记录”。"
                )
            ),
            HumanMessage(content=f"请直接回答这个问题：{query}"),
        ]
        with st.chat_message("assistant"):
            return str(
                st.write_stream(_stream_clean_model_text(fast_model.stream(messages))) or ""
            )

    def _message_to_text(message) -> str:
        content = getattr(message, "content", "")
        if isinstance(content, str):
            return content
        if isinstance(content, list):
            parts: list[str] = []
            for item in content:
                if isinstance(item, dict):
                    text = item.get("text")
                    if isinstance(text, str):
                        parts.append(text)
            return "".join(parts)
        return str(content or "")

    def _generate_session_summary(*, chat_messages: list[dict], scope_docs_with_text: list[dict]) -> dict[str, str]:
        from langchain_core.messages import HumanMessage, SystemMessage

        if not chat_messages:
            return {"summary": "", "title": ""}
        summary_config = resolve_policy_or_primary_model_config(
            get_user_api_key_fn=read_user_api_key,
            get_user_base_url_fn=read_user_base_url,
            get_user_model_name_fn=read_user_model_name,
            get_user_policy_router_api_key_fn=read_user_policy_router_api_key,
            get_user_policy_router_base_url_fn=read_user_policy_router_base_url,
            get_user_policy_router_model_name_fn=read_user_policy_router_model_name,
        )
        summary_model = _get_fast_shortcut_model(
            summary_config.api_key,
            summary_config.base_url,
            summary_config.model_name,
        ).bind(max_tokens=220)
        conversation_lines = []
        for item in chat_messages[-10:]:
            role = "用户" if str(item.get("role") or "") == "user" else "助手"
            content = str(item.get("content") or "").strip()
            if content:
                conversation_lines.append(f"{role}: {content[:600]}")
        doc_names = [str(doc.get("doc_name") or "") for doc in scope_docs_with_text[:5] if doc.get("doc_name")]
        messages = (
            [
                SystemMessage(
                    content=(
                        "你是 Cecilia。请只输出 JSON，不要输出 Markdown。"
                        "JSON 字段：summary（200 字以内中文研究摘要），title（不超过 10 个字的中文会话标题）。"
                        "标题需概括本轮研究主题，不要使用“摘要”“会话”等泛称。"
                    )
                ),
                HumanMessage(
                    content=(
                        f"对话记录：\n{chr(10).join(conversation_lines)}\n\n"
                        f"论文范围：{', '.join(doc_names) if doc_names else '无论文上下文'}"
                    )
                ),
            ]
        )
        try:
            response = summary_model.invoke(messages)
        except Exception:
            if summary_config.source != "policy_router":
                raise
            logger.warning(
                "Session summary policy router model failed; retrying with primary model",
                exc_info=True,
            )
            primary_config = resolve_policy_or_primary_model_config(
                get_user_api_key_fn=read_user_api_key,
                get_user_base_url_fn=read_user_base_url,
                get_user_model_name_fn=read_user_model_name,
                get_user_policy_router_api_key_fn=lambda: None,
                get_user_policy_router_base_url_fn=lambda: None,
                get_user_policy_router_model_name_fn=lambda: None,
            )
            response = _get_fast_shortcut_model(
                primary_config.api_key,
                primary_config.base_url,
                primary_config.model_name,
            ).bind(max_tokens=220).invoke(messages)
        payload = parse_session_summary_payload(_message_to_text(response))
        return {"summary": payload.summary, "title": payload.title}

    def _maybe_refresh_session_summary(
        *,
        user_uuid: str,
        project_uid: str,
        session_uid: str,
        current_session_name: str,
        current_is_pinned: int,
        conversation_key: str,
        chat_messages: list[dict],
        scope_docs_with_text: list[dict],
        force: bool = False,
    ) -> tuple[str, bool]:
        summary_map = st.session_state.get("cecilia_session_summaries", {})
        if not isinstance(summary_map, dict):
            summary_map = {}
        user_turns = sum(1 for item in chat_messages if str(item.get("role") or "") == "user")
        existing = summary_map.get(conversation_key, {})
        if (
            not force
            and isinstance(existing, dict)
            and existing.get("message_count") == len(chat_messages)
        ):
            return str(existing.get("summary") or ""), False
        if not force and user_turns < 5:
            return (
                str(existing.get("summary") or "") if isinstance(existing, dict) else "",
                False,
            )
        summary_payload = _generate_session_summary(
            chat_messages=chat_messages,
            scope_docs_with_text=scope_docs_with_text,
        )
        summary_text = str(summary_payload.get("summary") or "").strip()
        generated_title = str(summary_payload.get("title") or "").strip()
        summary_map[conversation_key] = {
            "summary": summary_text,
            "title": generated_title,
            "message_count": len(chat_messages),
        }
        st.session_state["cecilia_session_summaries"] = summary_map
        renamed = False
        if (
            generated_title
            and generated_title != current_session_name
            and is_default_session_name(current_session_name)
            and not is_default_session_name(generated_title)
        ):
            update_session_for_project(
                session_uid=session_uid,
                project_uid=project_uid,
                uuid=user_uuid,
                session_name=generated_title,
                is_pinned=current_is_pinned,
            )
            local_sessions = st.session_state.get("agent_project_sessions")
            if isinstance(local_sessions, list):
                for item in local_sessions:
                    if not isinstance(item, dict):
                        continue
                    if str(item.get("session_uid") or "") == session_uid:
                        item["session_name"] = generated_title
                st.session_state["agent_project_sessions"] = local_sessions
            pending_titles = st.session_state.get("agent_project_session_auto_titles", {})
            if not isinstance(pending_titles, dict):
                pending_titles = {}
            pending_titles[f"{project_uid}:{session_uid}"] = generated_title
            st.session_state["agent_project_session_auto_titles"] = pending_titles
            renamed = True
        return summary_text, renamed

    def _stream_code_branch_answer(
        *,
        code: str,
        language: str,
        question: str,
        history_messages: list[dict],
    ) -> str:
        from langchain_core.messages import HumanMessage, SystemMessage

        shortcut_model = resolve_shortcut_model_name(
            configured_fast_model=os.getenv("CECILIA_FAST_MODEL"),
            primary_model_name=read_user_model_name(),
        )
        branch_model = _get_fast_shortcut_model(
            api_key,
            read_user_base_url(),
            shortcut_model.model_name,
        ).bind(max_tokens=700)
        history_lines = [
            f"{'用户' if str(item.get('role') or '') == 'user' else '助手'}: {str(item.get('content') or '').strip()[:400]}"
            for item in history_messages[-6:]
            if str(item.get("content") or "").strip()
        ]
        messages = [
            SystemMessage(
                content=(
                    "你是 Cecilia。当前处于代码子会话。"
                    "请仅围绕给定代码片段回答，使用中文，保持专业、简洁、可执行。"
                )
            ),
            HumanMessage(
                content=(
                    f"代码语言：{language or 'text'}\n"
                    f"代码片段：\n```{language or 'text'}\n{code}\n```\n\n"
                    f"子会话历史：\n{chr(10).join(history_lines) if history_lines else '无'}\n\n"
                    f"当前问题：{question}"
                )
            ),
        ]
        with st.chat_message("assistant"):
            try:
                return str(
                    st.write_stream(_stream_clean_model_text(branch_model.stream(messages))) or ""
                )
            except Exception as exc:
                logger.warning(
                    "Code branch answer failed: model=%s source=%s",
                    shortcut_model.model_name,
                    shortcut_model.source,
                    exc_info=True,
                )
                detail = str(exc)
                answer = (
                    "**代码研讨暂时无法生成回答。**\n\n"
                    f"当前使用的模型 `{shortcut_model.model_name}` 被服务端拒绝或调用失败。"
                    "请在设置页检查模型代码，或设置一个当前服务商支持的 `CECILIA_FAST_MODEL`。"
                )
                if detail:
                    answer = f"{answer}\n\n错误信息：`{detail[:300]}`"
                st.error("代码研讨调用模型失败，请检查模型配置。")
                st.markdown(answer)
                return answer

    def _generate_code_branch_title(
        *,
        question: str,
        answer: str,
        language: str,
        code: str,
    ) -> str:
        from langchain_core.messages import HumanMessage, SystemMessage

        fallback_title = fallback_code_research_title(question, answer, language=language)
        try:
            title_config = resolve_policy_or_primary_model_config(
                get_user_api_key_fn=read_user_api_key,
                get_user_base_url_fn=read_user_base_url,
                get_user_model_name_fn=read_user_model_name,
                get_user_policy_router_api_key_fn=read_user_policy_router_api_key,
                get_user_policy_router_base_url_fn=read_user_policy_router_base_url,
                get_user_policy_router_model_name_fn=read_user_policy_router_model_name,
            )
            title_model = _get_fast_shortcut_model(
                title_config.api_key,
                title_config.base_url,
                title_config.model_name,
            ).bind(max_tokens=120)
            messages = [
                SystemMessage(
                    content=(
                        "你是 Cecilia。请只输出 JSON，不要输出 Markdown。"
                        "JSON 字段：summary（50字以内），title（20个中文字符以内）。"
                        "标题要具体描述代码讨论主题，不要使用“代码讨论”“深入讨论”“代码分析”等泛称。"
                    )
                ),
                HumanMessage(
                    content=(
                        f"代码语言：{language or 'text'}\n"
                        f"代码片段预览：\n{str(code or '')[:600]}\n\n"
                        f"用户问题：{question}\n\n"
                        f"助手回答：{answer[:1000]}"
                    )
                ),
            ]
            try:
                response = title_model.invoke(messages)
            except Exception:
                if title_config.source != "policy_router":
                    raise
                primary_config = resolve_policy_or_primary_model_config(
                    get_user_api_key_fn=read_user_api_key,
                    get_user_base_url_fn=read_user_base_url,
                    get_user_model_name_fn=read_user_model_name,
                    get_user_policy_router_api_key_fn=lambda: None,
                    get_user_policy_router_base_url_fn=lambda: None,
                    get_user_policy_router_model_name_fn=lambda: None,
                )
                response = _get_fast_shortcut_model(
                    primary_config.api_key,
                    primary_config.base_url,
                    primary_config.model_name,
                ).bind(max_tokens=120).invoke(messages)
            raw_response = _message_to_text(response)
            payload = parse_session_summary_payload(raw_response)
            raw_title = payload.title
            try:
                title_text = raw_response.strip()
                if title_text.startswith("```"):
                    import re

                    title_text = re.sub(r"^```(?:json)?\s*", "", title_text, flags=re.IGNORECASE)
                    title_text = re.sub(r"\s*```$", "", title_text)
                if "{" in title_text and "}" in title_text:
                    title_text = title_text[title_text.find("{") : title_text.rfind("}") + 1]
                title_payload = json.loads(title_text)
                if isinstance(title_payload, dict):
                    raw_title = str(title_payload.get("title") or raw_title)
            except Exception:
                raw_title = payload.title
            generated = sanitize_code_research_title(
                sanitize_session_title(raw_title, max_chars=32),
                fallback=fallback_title,
                max_chars=20,
            )
            generic_titles = {"代码讨论", "代码分析", "深入讨论", "Python代码分析", "文本代码分析"}
            if (
                generated
                and generated not in generic_titles
                and not is_default_code_block_research_title(generated)
            ):
                return generated
        except Exception:
            logger.info("Code branch title generation skipped", exc_info=True)
        return sanitize_code_research_title(fallback_title, fallback="分析代码问题", max_chars=20)

    def _maybe_auto_title_code_research_session(
        *,
        user_uuid: str,
        project_uid: str,
        research_uid: str,
        branch_id: str,
        current_title: str,
        question: str,
        answer: str,
        language: str,
        code: str,
    ) -> None:
        if not research_uid or not project_uid or not is_default_code_block_research_title(current_title):
            return
        generated_title = _generate_code_branch_title(
            question=question,
            answer=answer,
            language=language,
            code=code,
        )
        if not generated_title or is_default_code_block_research_title(generated_title):
            return
        try:
            update_code_research_for_project(
                research_uid=research_uid,
                project_uid=project_uid,
                uuid=user_uuid,
                title=generated_title,
            )
            update_code_branch_thread_title(
                st.session_state,
                branch_id=branch_id,
                title=generated_title,
            )
        except Exception:
            logger.info("Code branch title update skipped", exc_info=True)

    def _consume_code_branch_pending_event(*, user_uuid: str, project_uid: str) -> None:
        pending = st.session_state.get("cecilia_code_branch_pending_event")
        branch = st.session_state.get("cecilia_code_branch")
        if not isinstance(pending, dict) or not isinstance(branch, dict):
            return
        pending_branch_id = str(pending.get("branch_id") or "")
        active_branch_id = str(branch.get("branch_id") or "")
        pending_research_uid = str(pending.get("research_uid") or "")
        active_research_uid = str(branch.get("research_uid") or "")
        if pending_branch_id and active_branch_id and pending_branch_id != active_branch_id:
            return
        if pending_research_uid and active_research_uid and pending_research_uid != active_research_uid:
            return

        question = str(pending.get("question") or "").strip()
        branch_id = active_branch_id or pending_branch_id
        if not question or not branch_id:
            st.session_state["cecilia_code_branch_pending_event"] = None
            st.session_state["cecilia_code_branch_is_thinking"] = False
            return

        generation_failed = False
        try:
            answer = _stream_code_branch_answer(
                code=str(pending.get("code") or branch.get("code") or ""),
                language=str(pending.get("language") or branch.get("language") or "text"),
                question=question,
                history_messages=[
                    item for item in pending.get("history_messages", []) if isinstance(item, dict)
                ],
            )
        except Exception:
            logger.warning("Code branch pending event failed", exc_info=True)
            answer = "生成失败，请稍后重试。"
            generation_failed = True

        replace_code_branch_thinking_message(st.session_state, answer=answer)
        if generation_failed:
            st.session_state["cecilia_code_branch_pending_event"] = None
            st.session_state["cecilia_code_branch_is_thinking"] = False
            st.session_state["cecilia_code_branch_reset_input_pending"] = True
            st.rerun()
            return

        append_code_branch_turn(
            st.session_state,
            branch_id=branch_id,
            prompt=question,
            answer=answer,
        )
        research_uid = active_research_uid or pending_research_uid
        event_uid = str(pending.get("event_id") or pending.get("turn_uid") or "").strip()
        event_project_uid = str(pending.get("project_uid") or project_uid)
        if research_uid and event_project_uid:
            append_code_research_turn_for_project(
                uuid=user_uuid,
                project_uid=event_project_uid,
                research_uid=research_uid,
                prompt=question,
                answer=answer,
                turn_uid=event_uid,
            )
        _maybe_auto_title_code_research_session(
            user_uuid=user_uuid,
            project_uid=event_project_uid,
            research_uid=research_uid,
            branch_id=branch_id,
            current_title=str(branch.get("title") or pending.get("title") or ""),
            question=question,
            answer=answer,
            language=str(pending.get("language") or branch.get("language") or "text"),
            code=str(pending.get("code") or branch.get("code") or ""),
        )
        st.session_state["cecilia_code_branch_pending_event"] = None
        st.session_state["cecilia_code_branch_is_thinking"] = False
        st.session_state["cecilia_code_branch_reset_input_pending"] = True
        st.rerun()

    def _drop_agent_session_cache(project_uid: str, session_uid: str) -> None:
        drop_agent_session_cache_state(
            session_state=st.session_state,
            build_session_key_fn=build_session_key,
            mode_leader=MODE_LEADER,
            project_uid=project_uid,
            session_uid=session_uid,
        )


    def _drop_conversation_cache(project_uid: str, session_uid: str) -> None:
        drop_conversation_cache_state(
            session_state=st.session_state,
            build_conversation_key_fn=build_conversation_key,
            project_uid=project_uid,
            session_uid=session_uid,
        )


    def _persist_active_conversation(
        *,
        user_uuid: str,
        project_uid: str,
        session_uid: str,
        conversation_key: str,
    ) -> None:
        persist_active_conversation_state(
            st=st,
            save_project_session_messages_fn=save_session_messages_for_project,
            list_project_session_messages_fn=list_session_messages_for_project,
            user_uuid=user_uuid,
            project_uid=project_uid,
            session_uid=session_uid,
            conversation_key=conversation_key,
        )


    def _ensure_conversation_messages(
        *,
        user_uuid: str,
        project_uid: str,
        project_name: str,
        session_uid: str,
        conversation_key: str,
        scope_docs_count: int,
    ) -> None:
        ensure_conversation_messages_state(
            st=st,
            list_project_session_messages_fn=list_session_messages_for_project,
            list_project_session_messages_page_fn=list_session_messages_page_for_project,
            count_project_session_messages_fn=count_session_messages_for_project,
            persist_active_conversation_fn=_persist_active_conversation,
            user_uuid=user_uuid,
            project_uid=project_uid,
            project_name=project_name,
            session_uid=session_uid,
            conversation_key=conversation_key,
            scope_docs_count=scope_docs_count,
        )


    def _ensure_compact_summary(
        *,
        user_uuid: str,
        project_uid: str,
        session_uid: str,
        conversation_key: str,
    ) -> None:
        ensure_compact_summary_state(
            st=st,
            get_project_session_compact_memory_fn=get_project_session_compact_memory,
            user_uuid=user_uuid,
            project_uid=project_uid,
            session_uid=session_uid,
            conversation_key=conversation_key,
        )


    has_cached_agent_session_fn = partial(
        has_cached_agent_session,
        session_state=st.session_state,
        build_session_key_fn=build_session_key,
        mode_leader=MODE_LEADER,
        has_cached_agent_session_state_fn=has_cached_agent_session_state,
    )

    clear_project_runtime_fn = partial(
        clear_project_runtime,
        session_state=st.session_state,
        mode_leader=MODE_LEADER,
        clear_project_runtime_state_fn=clear_project_runtime_state,
    )

    ensure_agent_runtime_fn = partial(
        ensure_agent_runtime,
        session_state=st.session_state,
        logger=logger,
        mode_leader=MODE_LEADER,
        build_session_key_fn=build_session_key,
        clear_project_runtime_fn=clear_project_runtime_fn,
        normalize_evidence_items_fn=_normalize_evidence_items,
        get_user_api_key_fn=read_user_api_key,
        get_user_model_name_fn=read_user_model_name,
        get_user_base_url_fn=read_user_base_url,
        get_user_policy_router_model_name_fn=read_user_policy_router_model_name,
        get_user_policy_router_base_url_fn=read_user_policy_router_base_url,
        get_user_policy_router_api_key_fn=read_user_policy_router_api_key,
        create_chat_model_fn=create_chat_model,
        create_project_evidence_retriever_fn=create_project_evidence_retriever,
        create_leader_session_fn=create_leader_session,
        ensure_agent_runtime_state_fn=ensure_agent_runtime_state,
    )

    load_document_text_fn = partial(
        load_document_text,
        st=st,
        logger=logger,
        session_state=st.session_state,
        load_document_text_state_fn=load_document_text_state,
        load_cached_extraction_fn=load_cached_extraction,
        extract_document_payload_fn=extract_document_payload,
        save_cached_extraction_fn=save_cached_extraction,
    )

    prepare_agent_session_fn = partial(
        prepare_agent_session,
        st=st,
        logger=logger,
        has_cached_session_fn=has_cached_agent_session_fn,
        ensure_agent_runtime_fn=ensure_agent_runtime_fn,
        prepare_agent_session_state_fn=prepare_agent_session_state,
    )

    update_context_usage_fn = partial(
        update_context_usage,
        st=st,
        build_context_usage_snapshot_fn=build_context_usage_snapshot,
        extract_skill_context_texts_from_trace_fn=extract_skill_context_texts_from_trace,
        update_context_usage_state_fn=update_context_usage_state,
    )


    def main():
        user_uuid = st.session_state.get("uuid", "local-user")
        applied_runtime_env = apply_runtime_tuning_env_for_user(uuid=user_uuid)
        if applied_runtime_env:
            logger.debug(
                "Applied user runtime env overrides: %s",
                sorted(applied_runtime_env.keys()),
            )
        turn_in_progress = bool(st.session_state.get("agent_turn_in_progress", False))
        pending_turn = st.session_state.get("agent_pending_turn")
        if not turn_in_progress and pending_turn is None:
            st.session_state["show_dialog"] = False
        api_key = read_user_api_key()
        user_model = read_user_model_name()
        prerequisite_error = validate_runtime_prerequisites(
            api_key=api_key,
            model_name=user_model,
        )
        if prerequisite_error == "missing_api_key":
            st.warning("⚠️ 请先在“设置中心”页面配置您的 API Key")
            st.info("请前往“设置中心”完成配置后刷新。")
            logger.warning("Agent center blocked: missing API key")
            return
        if prerequisite_error == "missing_model_name":
            st.warning("⚠️ 请先在“设置中心”页面配置模型名称")
            st.info("请前往“设置中心”完成配置后刷新。")
            logger.warning("Agent center blocked: missing model name")
            return

        try:
            _get_fast_shortcut_model(
                api_key,
                read_user_base_url(),
                os.getenv("CECILIA_FAST_MODEL", "gpt-4o-mini"),
            )
        except Exception as exc:
            logger.debug("Fast shortcut model warmup skipped: %s", exc)

        inject_workspace_styles()
        load_projects_from_db(
            session_state=st.session_state,
            user_uuid=user_uuid,
            list_user_projects_fn=list_user_projects,
        )
        projects = st.session_state.get("projects", [])
        project_doc_count_map = build_project_doc_count_map(projects, user_uuid)
        with st.sidebar:
            st.markdown("## Cecilia")
            st.caption("专业 AI 导师")
            guidance_concept = st.session_state.get("cecilia_guidance_concept")
            if (
                guidance_concept is not None
                and st.session_state.get("user_choice") == "deep_dive"
                and bool(st.session_state.get("is_explaining", False))
            ):
                render_guidance_card(guidance_concept)
            st.markdown("## 项目工作台")
            st.caption("模型/API 配置统一在“设置中心”管理。")
            selected_project = select_project_sidebar(
                projects,
                project_doc_count_map,
                user_uuid=user_uuid,
                disabled=turn_in_progress,
            )
        if selected_project is None:
            st.write("### 暂无项目，请前往“项目中心”创建。")
            return
        selected_project_uid = str(selected_project["project_uid"])
        selected_project_name = str(selected_project["project_name"])
        st.session_state["agent_current_project_uid"] = selected_project_uid
        with st.sidebar:
            st.markdown("### 项目会话")
            selected_session = render_project_session_sidebar(
                st=st,
                user_uuid=user_uuid,
                project_uid=selected_project_uid,
                disabled=turn_in_progress,
                ensure_project_sessions_fn=ensure_project_sessions,
                list_sessions_fn=list_sessions_for_project,
                ensure_default_session_fn=ensure_default_session_for_project,
                build_session_maps_fn=build_session_maps,
                resolve_current_session_uid_fn=resolve_current_session_uid,
                format_session_option_fn=format_session_option,
                update_selected_session_map_fn=update_selected_session_map,
                create_and_select_session_fn=create_and_select_session,
                create_session_fn=create_session_for_project,
                delete_session_fn=delete_session_for_project,
                should_allow_delete_session_fn=should_allow_delete_session,
                delete_and_select_next_session_fn=delete_and_select_next_session,
                drop_agent_session_cache_fn=_drop_agent_session_cache,
                drop_conversation_cache_fn=_drop_conversation_cache,
                update_session_for_project_fn=update_session_for_project,
                build_session_preview_fn=build_session_preview,
            )
        selected_session_uid = str(selected_session.get("session_uid") or "")
        if not selected_session_uid:
            return
        selected_session_name = str(selected_session.get("session_name") or "未命名会话")
        conversation_key = build_conversation_key(selected_project_uid, selected_session_uid)
        st.session_state.agent_current_session_uid = selected_session_uid
        last_conversation_key = str(st.session_state.get("agent_last_conversation_key") or "")
        if last_conversation_key != conversation_key:
            st.session_state["agent_last_conversation_key"] = conversation_key
            st.session_state["agent_history_keep_position"] = False
        scoped_files = list_project_files_for_user(
            project_uid=selected_project_uid,
            uuid=st.session_state["uuid"],
            active_only=True,
        )
        with st.sidebar:
            scope_docs = select_scope_documents_drawer(
                scoped_files,
                selected_project_uid,
                disabled=turn_in_progress,
            )
            render_workspace_status_bar(
                project_name=selected_project_name,
                total_docs=project_doc_count_map.get(selected_project_uid, len(scoped_files)),
                selected_docs=len(scope_docs),
                turn_in_progress=turn_in_progress,
            )

            # Display current plan if exists
            current_plan = None
            if current_plan:
                st.markdown("### 📋 执行计划")
                with st.expander("查看计划详情", expanded=True):
                    goal = current_plan.get("goal", "")
                    description = current_plan.get("description", "")
                    if goal:
                        st.markdown(f"**目标:** {goal}")
                    if description:
                        st.markdown(f"**策略:**\n\n{description}")

            # Display current todos if exists
            current_todos = None
            if current_todos and isinstance(current_todos, list):
                st.markdown("### ✅ 任务列表")
                with st.expander("查看任务详情", expanded=True):
                    for idx, todo in enumerate(current_todos, 1):
                        if isinstance(todo, dict):
                            content = todo.get("content", "")
                            status = todo.get("status", "pending")
                            status_icon = {
                                "pending": "⬜",
                                "in_progress": "🟨",
                                "completed": "✅"
                            }.get(status, "⬜")
                            st.markdown(f"{idx}. {status_icon} {content}")

        concept_only_mode = not bool(scope_docs)
        if concept_only_mode:
            st.info("当前未选择论文，Cecilia 将以 AI 全科导师模式回答通用问题。")

        with logging_context(uid=user_uuid, project_uid=selected_project_uid):
            logger.debug(
                "Selected project: name=%s docs=%s",
                selected_project_name,
                len(scope_docs),
            )

        with logging_context(uid=user_uuid, project_uid=selected_project_uid):
            scope_runtime = prepare_scope_runtime(
                logger=logger,
                user_uuid=user_uuid,
                project_uid=selected_project_uid,
                project_name=selected_project_name,
                session_uid=selected_session_uid,
                conversation_key=conversation_key,
                scope_docs=scope_docs,
                load_scope_docs_with_text_fn=lambda *, scope_docs: load_scope_docs_with_text(
                    scope_docs=scope_docs,
                    load_document_text_fn=load_document_text_fn,
                ),
                build_scope_cache_caption_fn=build_scope_cache_caption,
                build_scope_signature_fn=build_scope_signature,
                has_cached_session_fn=has_cached_agent_session_fn,
                prepare_agent_session_fn=prepare_agent_session_fn,
                ensure_conversation_messages_fn=_ensure_conversation_messages,
                ensure_compact_summary_fn=_ensure_compact_summary,
                update_context_usage_fn=update_context_usage_fn,
            )
            if scope_runtime is None:
                return
            scope_docs_with_text = scope_runtime.scope_docs_with_text
            scope_signature = scope_runtime.scope_signature
            if scope_runtime.cache_caption:
                st.caption(scope_runtime.cache_caption)

        chat_messages = st.session_state.get("agent_messages", [])
        render_strategy_sidebar(
            st=st,
            selected_project_uid=selected_project_uid,
            selected_session_uid=selected_session_uid,
            selected_session_name=selected_session_name,
            conversation_key=conversation_key,
            turn_in_progress=turn_in_progress,
            chat_messages=chat_messages,
            render_output_archive_fn=_render_output_archive,
            render_workflow_metrics_fn=_render_workflow_metrics,
            render_context_usage_fn=_render_context_usage,
            render_pinned_plan_panel_fn=render_pinned_plan_panel,
            render_pinned_todo_panel_fn=render_pinned_todo_panel,
            render_pinned_human_requests_panel_fn=render_pinned_human_requests_panel,
        )
        session_summary, session_renamed = _maybe_refresh_session_summary(
            user_uuid=user_uuid,
            project_uid=selected_project_uid,
            session_uid=selected_session_uid,
            current_session_name=selected_session_name,
            current_is_pinned=int(selected_session.get("is_pinned") or 0),
            conversation_key=conversation_key,
            chat_messages=chat_messages,
            scope_docs_with_text=scope_docs_with_text,
            force=False,
        )
        if session_renamed:
            st.rerun()
        with st.sidebar:
            if session_summary:
                render_session_summary(session_summary)
            if st.button("结束研究", key=f"end_research_{conversation_key}", use_container_width=True):
                session_summary, _session_renamed = _maybe_refresh_session_summary(
                    user_uuid=user_uuid,
                    project_uid=selected_project_uid,
                    session_uid=selected_session_uid,
                    current_session_name=selected_session_name,
                    current_is_pinned=int(selected_session.get("is_pinned") or 0),
                    conversation_key=conversation_key,
                    chat_messages=chat_messages,
                    scope_docs_with_text=scope_docs_with_text,
                    force=True,
                )
                st.rerun()
            render_code_branch_sidebar()
            _consume_code_branch_pending_event(
                user_uuid=user_uuid,
                project_uid=selected_project_uid,
            )

        def _start_prerequisite_guidance(prerequisite_concept, source_concept=None) -> None:
            st.session_state["stop_tutorial"] = False
            st.session_state["cecilia_path_choice_concept_id"] = None
            st.session_state["show_dialog"] = False
            st.session_state["user_choice"] = "deep_dive"
            st.session_state["is_explaining"] = True
            st.session_state["cecilia_guidance_concept"] = prerequisite_concept
            source_name = (
                source_concept.name
                if source_concept is not None and getattr(source_concept, "name", "")
                else "当前主题"
            )
            guidance_context = knowledge_service.build_concept_guidance_context(prerequisite_concept)
            enqueue_user_turn(
                session_state=st.session_state,
                prompt=(
                    f"请详细解析 {prerequisite_concept.name} 这个前置知识。"
                    f"请给出定义、核心原理、关键点，并说明它和 {source_name} 的关系。"
                    f"\n\n参考知识库材料：\n{guidance_context}"
                ),
                project_uid=selected_project_uid,
                session_uid=selected_session_uid,
                conversation_key=conversation_key,
                scope_signature=scope_signature,
            )
            _persist_active_conversation(
                user_uuid=user_uuid,
                project_uid=selected_project_uid,
                session_uid=selected_session_uid,
                conversation_key=conversation_key,
            )

        def _return_to_paper_reading() -> None:
            st.session_state["stop_tutorial"] = True
            st.session_state["cecilia_path_choice_concept_id"] = None
            st.session_state["show_dialog"] = False
            st.session_state["user_choice"] = "back_to_paper"
            st.session_state["is_explaining"] = False
            st.session_state["cecilia_guidance_concept"] = None

        just_made_concept_id = str(st.session_state.get("cecilia_choice_just_made") or "").strip()
        just_made_choice = str(st.session_state.get("cecilia_choice_value_just_made") or "").strip()
        if just_made_concept_id and just_made_choice:
            st.session_state["cecilia_choice_just_made"] = None
            st.session_state["cecilia_choice_value_just_made"] = None
        render_project_context_hint(selected_project_name, scope_docs)
        render_chat_history_panel(
            st=st,
            components=components,
            chat_messages=chat_messages,
            conversation_key=conversation_key,
            turn_in_progress=turn_in_progress,
            user_uuid=user_uuid,
            project_uid=selected_project_uid,
            session_uid=selected_session_uid,
            get_history_paging_state_fn=get_history_paging_state,
            load_more_conversation_messages_fn=lambda **kwargs: load_more_conversation_messages_state(
                **kwargs,
                list_project_session_messages_page_fn=list_session_messages_page_for_project,
            ),
            render_chat_history_fn=lambda messages: _render_chat_history(
                messages,
                code_branch_actions_fn=lambda text, key_prefix: render_code_branch_actions_from_text(
                    text,
                    key_prefix=key_prefix,
                ),
            ),
        )

        prompt_input = st.chat_input("询问代码、调试思路或项目实现细节…", disabled=turn_in_progress)
        if turn_in_progress:
            st.markdown(
                "<div class='llm-chat-input-status'><span class='llm-spinner'></span><span>正在生成回答...</span></div>",
                unsafe_allow_html=True,
            )
        prompt_gate = gate_prompt_and_enqueue(
            session_state=st.session_state,
            turn_in_progress=turn_in_progress,
            pending_turn=pending_turn,
            prompt_input=prompt_input,
            project_uid=selected_project_uid,
            session_uid=selected_session_uid,
            conversation_key=conversation_key,
            scope_signature=scope_signature,
            resolve_active_prompt_fn=resolve_active_prompt,
            clear_turn_lock_fn=clear_turn_lock,
            enqueue_user_turn_fn=enqueue_user_turn,
            persist_active_conversation_fn=_persist_active_conversation,
            user_uuid=user_uuid,
        )
        if prompt_gate.state == "idle":
            return
        if prompt_gate.state == "rerun":
            st.rerun()
            return
        prompt = str(prompt_gate.prompt or "")
        matched_concept = knowledge_service.match_concept_from_query(prompt)
        allow_answer = bool(st.session_state.get("allow_answer", False))
        allow_answer_concept_id = str(st.session_state.get("allow_answer_concept_id") or "").strip()
        if matched_concept is not None:
            if not (allow_answer and allow_answer_concept_id == matched_concept.concept_id):
                st.session_state["show_dialog"] = True
                st.session_state["pending_concept"] = matched_concept
                st.session_state["cecilia_pending_concept_id"] = matched_concept.concept_id
                st.session_state["cecilia_path_choice_concept_id"] = matched_concept.concept_id
                st.session_state["is_explaining"] = False
                st.session_state["cecilia_guidance_concept"] = None
                return
            st.session_state["allow_answer"] = False
            st.session_state["allow_answer_concept_id"] = None
        if (
            matched_concept is not None
            and knowledge_service.should_short_circuit_to_knowledge(prompt, matched_concept)
            and not turn_in_progress
        ):
            logger.info(
                "Knowledge shortcut hit: concept_id=%s",
                matched_concept.concept_id,
            )
            try:
                answer = _stream_fast_knowledge_answer(query=prompt, concept=matched_concept)
            except Exception as exc:
                logger.warning("Fast knowledge response failed, using local fallback: %s", exc)
                answer = _build_local_knowledge_fallback_answer(query=prompt, concept=matched_concept)
                with st.chat_message("assistant"):
                    st.write_stream(knowledge_service.stream_tutor_reply(matched_concept, query=prompt))

            append_assistant_turn_message(
                session_state=st.session_state,
                answer=answer,
                trace_payload=[],
                mindmap_data=None,
                mindmap_html=None,
                mindmap_render_error=None,
                method_compare_data=None,
                ask_human_requests=[],
                evidence_items=[],
                policy_decision={
                    "plan_enabled": False,
                    "team_enabled": False,
                    "source": "knowledge_shortcut",
                    "reason": "local concept match",
                },
                team_execution={"enabled": False, "rounds": 0, "roles": []},
                latency_ms=0.0,
                team_rounds=0,
                phase_path="knowledge_shortcut",
            )
            clear_turn_lock(st.session_state)
            _persist_active_conversation(
                user_uuid=user_uuid,
                project_uid=selected_project_uid,
                session_uid=selected_session_uid,
                conversation_key=conversation_key,
            )
            st.session_state["show_dialog"] = False
            st.session_state["pending_concept"] = None
            st.session_state["cecilia_path_choice_concept_id"] = None
            st.session_state["cecilia_pending_concept_id"] = None
            st.rerun()
            return

        if (
            matched_concept is None
            and not knowledge_service.is_document_detail_query(prompt)
            and not turn_in_progress
        ):
            logger.info("General shortcut hit: prompt_len=%s", len(prompt))
            try:
                answer = _stream_general_tutor_answer(query=prompt)
            except Exception as exc:
                logger.warning("General shortcut failed, using plain fallback: %s", exc)
                answer = (
                    "## 直接解析\n\n"
                    f"**问题**\n{prompt}\n\n"
                    "当前问题未命中本地教案，我已切换到通用 AI 导师模式。"
                    "你可以继续追问定义、原理、应用场景或与其他方法的区别。"
                )
                with st.chat_message("assistant"):
                    st.write_stream(_stream_plain_text(answer))

            append_assistant_turn_message(
                session_state=st.session_state,
                answer=answer,
                trace_payload=[],
                mindmap_data=None,
                mindmap_html=None,
                mindmap_render_error=None,
                method_compare_data=None,
                ask_human_requests=[],
                evidence_items=[],
                policy_decision={
                    "plan_enabled": False,
                    "team_enabled": False,
                    "source": "general_shortcut",
                    "reason": "no local concept match; answer from general tutor knowledge",
                },
                team_execution={"enabled": False, "rounds": 0, "roles": []},
                latency_ms=0.0,
                team_rounds=0,
                phase_path="general_shortcut",
            )
            clear_turn_lock(st.session_state)
            _persist_active_conversation(
                user_uuid=user_uuid,
                project_uid=selected_project_uid,
                session_uid=selected_session_uid,
                conversation_key=conversation_key,
            )
            st.session_state["show_dialog"] = False
            st.session_state["pending_concept"] = None
            st.session_state["cecilia_guidance_concept"] = None
            st.rerun()
            return

        prompt_for_execution = prompt
        if matched_concept is not None:
            knowledge_context = knowledge_service.build_concept_guidance_context(matched_concept)
            prompt_for_execution = (
                f"{prompt}\n\n"
                "[AI 全科导师知识库]\n"
                f"{knowledge_context}\n"
                "如果用户问的是通用 AI 概念，请优先基于上面的知识库内容直接讲解，"
                "不需要依赖论文上下文也可以完成回答。"
            )
        if not bool(st.session_state.get("is_explaining", False)):
            st.session_state["cecilia_guidance_concept"] = None

        # SummarizationMiddleware handles compression automatically
        turn_context = build_turn_execution_context(
            prompt=prompt_for_execution,
            user_uuid=user_uuid,
            project_uid=selected_project_uid,
            session_state=st.session_state,
            build_routing_context_fn=build_routing_context,
            build_hinted_prompt_fn=lambda **kwargs: build_hinted_prompt(
                **kwargs,
                detect_language_fn=detect_language,
                with_language_hint_fn=with_language_hint,
                search_project_memory_items_fn=search_project_memory_items,
                inject_long_term_memory_fn=inject_long_term_memory,
                memory_limit=4,
            ),
            resolve_runtime_session_id_fn=resolve_runtime_session_id,
            resolve_selected_doc_uid_for_logging_fn=resolve_selected_doc_uid_for_logging,
            scope_docs_with_text=scope_docs_with_text,
        )

        try:
            with logging_context(
                uid=user_uuid,
                project_uid=selected_project_uid,
                doc_uid=turn_context.selected_doc_uid_for_logging,
                run_id=turn_context.run_id,
                session_id=turn_context.session_id,
            ):
                logger.info("Agent run started: prompt_len=%s", len(prompt))
                with st.chat_message("assistant"):
                    runtime_deps = build_runtime_deps_from_session_state(st.session_state)
                    streamed_answer_parts: list[str] = []
                    streamed_answer_placeholder = st.empty()

                    def _on_answer_delta(delta: str) -> None:
                        if not isinstance(delta, str) or not delta:
                            return
                        streamed_answer_parts.append(delta)
                        joined = "".join(streamed_answer_parts)
                        render_stream_preview(
                            streamed_answer_placeholder,
                            joined,
                            is_final=False,
                        )

                    turn_result = execute_agent_center_turn(
                        request=AgentCenterTurnRequest(
                            prompt=prompt,
                            hinted_prompt=turn_context.hinted_prompt,
                            routing_context=turn_context.routing_context,
                        ),
                        deps=runtime_deps,
                        on_event=None,
                        on_text_delta=_on_answer_delta,
                    )

                    mindmap_data = turn_result["mindmap_data"]
                    mindmap_html = None
                    mindmap_render_error = None
                    if isinstance(mindmap_data, dict) and mindmap_data:
                        mindmap_html, mindmap_render_error = render_mindmap_html_with_cli(
                            mindmap_data,
                            title="思维导图",
                        )

                    if streamed_answer_parts:
                        render_stream_preview(
                            streamed_answer_placeholder,
                            turn_result["answer"],
                            is_final=True,
                        )

                    render_turn_result(
                        answer=turn_result["answer"],
                        policy_decision=turn_result["policy_decision"],
                        team_execution=turn_result["team_execution"],
                        trace_payload=turn_result["trace_payload"],
                        evidence_items=turn_result["evidence_items"],
                        evidence_sources=turn_result.get("evidence_sources", []),
                        citations=turn_result.get("citations", []),
                        mindmap_data=mindmap_data,
                        mindmap_html=mindmap_html,
                        mindmap_render_error=mindmap_render_error,
                        method_compare_data=turn_result["method_compare_data"],
                        ask_human_requests=turn_result.get("ask_human_requests", []),
                        run_latency_ms=turn_result["run_latency_ms"],
                        phase_path=turn_result["phase_path"],
                        skip_answer_text=bool(streamed_answer_parts),
                    )

                # Store agent_plan data in session state
                agent_plan = turn_result.get("agent_plan")
                if agent_plan:
                    st.session_state["current_agent_plan"] = agent_plan
                    logger.info("Stored agent_plan to session_state: %s", agent_plan)

                # Store todos from turn_result in session state
                todos = turn_result.get("todos")
                if todos:
                    st.session_state["current_todos"] = todos
                    logger.info("Stored todos to session_state: count=%s", len(todos))

                logger.info(
                    "Agent run finished: latency_ms=%.2f trace_events=%s evidence_items=%s team_rounds=%s",
                    float(turn_result["run_latency_ms"]),
                    len(turn_result["trace_payload"]),
                    len(turn_result["evidence_items"]),
                    int(turn_result["team_execution"].get("rounds", 0)),
                )
        finally:
            clear_turn_lock(st.session_state)
        archive_payload = apply_turn_result(
            logger=logger,
            user_uuid=user_uuid,
            project_uid=selected_project_uid,
            session_uid=selected_session_uid,
            project_name=selected_project_name,
            conversation_key=conversation_key,
            prompt=prompt,
            turn_result=turn_result,
            session_state=st.session_state,
            extract_skill_context_texts_from_trace_fn=extract_skill_context_texts_from_trace,
            append_skill_context_texts_fn=append_skill_context_texts,
            get_doc_metrics_fn=_get_doc_metrics,
            record_query_metrics_fn=record_query_metrics,
            store_turn_metrics_fn=store_turn_metrics,
            append_assistant_turn_message_fn=append_assistant_turn_message,
            persist_turn_memory_fn=persist_turn_memory,
            infer_output_type_fn=_infer_output_type,
            serialize_output_content_fn=lambda **kwargs: serialize_output_content(
                **kwargs,
                json_dumps_fn=json.dumps,
            ),
            resolve_archive_target_fn=resolve_archive_target,
            scope_docs_with_text=scope_docs_with_text,
        )

        # Sync messages from checkpointer to UI
        try:
            runtime_config = st.session_state.get("paper_agent_runtime_config", {})
            if runtime_config:
                checkpointer_db_path = os.getenv("CHECKPOINTER_DB_PATH", "./data/checkpoints.db")
                with SqliteSaver.from_conn_string(checkpointer_db_path) as checkpointer:
                    checkpoint = checkpointer.get(runtime_config)
                    if checkpoint and hasattr(checkpoint, "channel_values"):
                        messages = checkpoint.channel_values.get("messages", [])
                        if messages:
                            st.session_state["agent_messages"] = messages
        except Exception as e:
            logger.warning("Failed to sync messages from checkpointer: %s", e)

        save_output(
            uuid=st.session_state.get("uuid", "local-user"),
            project_uid=selected_project_uid,
            session_uid=selected_session_uid,
            doc_uid=archive_payload.doc_uid,
            doc_name=archive_payload.doc_name,
            output_type=archive_payload.output_type,
            content=archive_payload.serialized_content,
        )
        logger.info(
            "Archived agent output: output_type=%s content_len=%s",
            archive_payload.output_type,
            len(archive_payload.serialized_content),
        )

        _persist_active_conversation(
            user_uuid=user_uuid,
            project_uid=selected_project_uid,
            session_uid=selected_session_uid,
            conversation_key=conversation_key,
        )
        update_context_usage_fn(selected_project_uid, conversation_key)
        st.session_state["user_choice"] = None
        st.session_state["is_explaining"] = False
        st.session_state["cecilia_guidance_concept"] = None
        st.session_state["cecilia_path_choice_concept_id"] = None
        st.session_state["cecilia_pending_concept_id"] = None
        st.session_state["pending_concept"] = None
        st.session_state["show_dialog"] = False
        st.session_state["allow_answer"] = False
        st.session_state["allow_answer_concept_id"] = None
        st.rerun()


    initialize_agent_center_session_state()

    load_files_from_db(
        session_state=st.session_state,
        user_uuid=str(st.session_state.get("uuid") or "local-user"),
        list_user_files_fn=list_user_files,
        logger=logger,
    )

    if not st.session_state.files:
        st.write("### 暂无文档，请前往“文件中心”页面上传。")
    else:
        main()
    if st.session_state.get("show_dialog") and st.session_state.get("pending_concept") is not None:
        show_cecilia_choice_dialog(st.session_state["pending_concept"])


if __name__ == "__main__":
    run_agent_center_page()
