from agent.domain.knowledge import Concept, Difficulty
from ui.cecilia_components import (
    apply_cecilia_choice,
    fallback_code_research_title,
    is_default_code_block_research_title,
    open_code_branch_from_research_session,
    queue_code_branch_question,
    render_markdown_with_code_branch_actions,
    sanitize_code_research_title,
)


def _build_concept() -> Concept:
    return Concept(
        concept_id="transformer",
        name="Transformer",
        aliases=[],
        category="model",
        difficulty=Difficulty.BEGINNER,
        summary="summary",
        intuitive_explanation="intuitive",
        analogy="analogy",
        formal_definition="formal",
        prerequisites=[],
        common_misunderstandings=[],
        recommended_papers=[],
    )


def test_apply_cecilia_choice_deep_dive_clears_dialog_state() -> None:
    session_state: dict[str, object] = {
        "show_dialog": True,
        "pending_concept": _build_concept(),
        "cecilia_pending_concept_id": "transformer",
    }

    apply_cecilia_choice(
        session_state=session_state,
        concept=_build_concept(),
        choice="deep_dive",
    )

    assert session_state["user_choice"] == "deep_dive"
    assert session_state["allow_answer"] is True
    assert session_state["allow_answer_concept_id"] == "transformer"
    assert session_state["pending_concept"] is None
    assert session_state["cecilia_pending_concept_id"] is None
    assert session_state["show_dialog"] is False


def test_apply_cecilia_choice_skip_clears_dialog_state() -> None:
    session_state: dict[str, object] = {
        "show_dialog": True,
        "pending_concept": _build_concept(),
        "cecilia_pending_concept_id": "transformer",
    }

    apply_cecilia_choice(
        session_state=session_state,
        concept=_build_concept(),
        choice="back_to_paper",
    )

    assert session_state["user_choice"] == "back_to_paper"
    assert session_state["allow_answer"] is True
    assert session_state["allow_answer_concept_id"] == "transformer"
    assert session_state["pending_concept"] is None
    assert session_state["cecilia_pending_concept_id"] is None
    assert session_state["show_dialog"] is False


def test_code_block_discussion_action_not_rendered_without_code(monkeypatch) -> None:
    button_calls: list[str] = []

    monkeypatch.setattr("ui.cecilia_components.st.markdown", lambda *args, **kwargs: None)
    monkeypatch.setattr(
        "ui.cecilia_components.st.button",
        lambda label, **kwargs: button_calls.append(str(label)) or False,
    )

    render_markdown_with_code_branch_actions("plain answer", key_prefix="msg")

    assert button_calls == []


def test_code_block_discussion_action_rendered_per_code_block(monkeypatch) -> None:
    code_calls: list[tuple[str, str]] = []
    button_calls: list[str] = []

    monkeypatch.setattr("ui.cecilia_components.st.markdown", lambda *args, **kwargs: None)
    monkeypatch.setattr(
        "ui.cecilia_components.st.code",
        lambda code, language=None: code_calls.append((code, language)),
    )
    monkeypatch.setattr(
        "ui.cecilia_components.st.button",
        lambda label, **kwargs: button_calls.append(str(kwargs.get("key") or "")) or False,
    )

    render_markdown_with_code_branch_actions(
        "A\n```python\nprint('a')\n```\nB\n```ts\nconst b = 1\n```",
        key_prefix="history_1",
    )

    assert code_calls == [("print('a')", "python"), ("const b = 1", "ts")]
    assert button_calls == ["history_1_code_branch_0", "history_1_code_branch_1"]


def test_open_code_branch_from_research_session_restores_context() -> None:
    session_state: dict[str, object] = {}

    open_code_branch_from_research_session(
        {
            "research_uid": "research-1",
            "title": "python代码块 #5",
            "context_scope": {
                "type": "code-block",
                "branchId": "branch-1",
                "code": "print('hello')",
                "language": "python",
                "sourceMessageId": "msg-1",
                "sourceCodeBlockIndex": 4,
                "projectSessionUid": "session-1",
            },
        },
        "project-1",
        session_state=session_state,
    )

    assert session_state["active_code_research_uid"] == "research-1"
    assert session_state["active_code_research_project_uid"] == "project-1"
    assert session_state["active_code_research_project_session_uid"] == "session-1"
    branch = session_state["cecilia_code_branch"]
    assert isinstance(branch, dict)
    assert branch["open"] is True
    assert branch["branch_id"] == "branch-1"
    assert branch["code"] == "print('hello')"
    assert branch["language"] == "python"
    assert branch["origin_key"] == "msg-1"
    assert branch["block_index"] == 4
    assert branch["project_session_uid"] == "session-1"
    assert branch["title"] == "python代码块 #5"
    assert branch["context_warning"] == ""
    assert session_state["cecilia_code_branch_messages"] == []


def test_open_code_branch_from_research_session_restores_persisted_messages() -> None:
    session_state: dict[str, object] = {"uuid": "local-user"}
    item = {
        "research_uid": "research-1",
        "project_session_uid": "session-1",
        "title": "pythonä»£ç å— #5",
        "context_scope": {
            "type": "code-block",
            "branchId": "branch-1",
            "code": "print('hello')",
            "language": "python",
            "sourceMessageId": "msg-1",
            "sourceCodeBlockIndex": 4,
        },
    }

    def _loader(**kwargs):
        assert kwargs == {
            "research_uid": "research-1",
            "project_uid": "project-1",
            "uuid": "local-user",
        }
        return [
            {"role": "user", "content": "è¿™æ®µä»£ç æœ‰ bug å—ï¼Ÿ", "turn_uid": "turn-1"},
            {"role": "assistant", "content": "æ²¡æœ‰æ˜Žæ˜¾ bugã€‚", "turn_uid": "turn-1"},
            {"role": "assistant", "content": "æ­£åœ¨åˆ†æžè¿™æ®µä»£ç â€¦", "temporary": True},
        ]

    open_code_branch_from_research_session(
        item,
        "project-1",
        session_state=session_state,
        list_messages_fn=_loader,
    )

    assert session_state["cecilia_code_branch_messages"] == [
        {"role": "user", "content": "è¿™æ®µä»£ç æœ‰ bug å—ï¼Ÿ"},
        {"role": "assistant", "content": "æ²¡æœ‰æ˜Žæ˜¾ bugã€‚"},
    ]
    threads = session_state["cecilia_code_branch_threads"]
    assert isinstance(threads, dict)
    assert threads["branch-1"]["turns"] == [
        {"prompt": "è¿™æ®µä»£ç æœ‰ bug å—ï¼Ÿ", "answer": "æ²¡æœ‰æ˜Žæ˜¾ bugã€‚"}
    ]


def test_open_code_branch_from_research_session_recovers_after_session_state_reset() -> None:
    item = {
        "research_uid": "research-1",
        "title": "pythonä»£ç å— #5",
        "context_scope": {
            "type": "code-block",
            "branchId": "branch-1",
            "code": "print('hello')",
            "language": "python",
        },
    }
    reloaded_state: dict[str, object] = {"uuid": "local-user"}

    open_code_branch_from_research_session(
        item,
        "project-1",
        session_state=reloaded_state,
        list_messages_fn=lambda **_kwargs: [
            {"role": "user", "content": "é‡å¯åŽè¿˜åœ¨å—ï¼Ÿ"},
            {"role": "assistant", "content": "åœ¨ï¼Œå·²ä»ŽæŒä¹…åŒ–æ¢å¤ã€‚"},
        ],
    )

    assert reloaded_state["cecilia_code_branch_messages"] == [
        {"role": "user", "content": "é‡å¯åŽè¿˜åœ¨å—ï¼Ÿ"},
        {"role": "assistant", "content": "åœ¨ï¼Œå·²ä»ŽæŒä¹…åŒ–æ¢å¤ã€‚"},
    ]


def test_open_code_branch_from_research_session_falls_back_to_thread_when_no_persisted_messages() -> None:
    session_state: dict[str, object] = {
        "uuid": "local-user",
        "cecilia_code_branch_threads": {
            "branch-1": {
                "branch_id": "branch-1",
                "research_uid": "research-1",
                "code": "print('hello')",
                "language": "python",
                "origin_key": "msg-1",
                "block_index": 0,
                "turns": [{"prompt": "æ—§é—®é¢˜", "answer": "æ—§å›žç­”"}],
            }
        },
    }

    open_code_branch_from_research_session(
        {
            "research_uid": "research-1",
            "title": "pythonä»£ç å— #1",
            "context_scope": {
                "type": "code-block",
                "branchId": "branch-1",
                "code": "print('hello')",
                "language": "python",
            },
        },
        "project-1",
        session_state=session_state,
        list_messages_fn=lambda **_kwargs: [],
    )

    assert session_state["cecilia_code_branch_messages"] == [
        {"role": "user", "content": "æ—§é—®é¢˜"},
        {"role": "assistant", "content": "æ—§å›žç­”"},
    ]


def test_open_code_branch_from_research_session_handles_missing_context() -> None:
    session_state: dict[str, object] = {}

    open_code_branch_from_research_session(
        {
            "research_uid": "research-legacy",
            "title": "旧讨论",
            "context_scope": {},
        },
        "project-1",
        session_state=session_state,
    )

    branch = session_state["cecilia_code_branch"]
    assert isinstance(branch, dict)
    assert branch["open"] is True
    assert branch["research_uid"] == "research-legacy"
    assert branch["title"] == "旧讨论"
    assert branch["code"] == ""
    assert branch["language"] == "text"
    assert "缺少来源代码块上下文" in branch["context_warning"]
    assert session_state["cecilia_code_branch_messages"] == []


def test_is_default_code_block_research_title_detects_mechanical_titles() -> None:
    assert is_default_code_block_research_title("python代码块 #5") is True
    assert is_default_code_block_research_title("文本代码块 #1") is True
    assert is_default_code_block_research_title("code block #3") is True
    assert is_default_code_block_research_title("python code block #5") is True
    assert is_default_code_block_research_title("排查代码块打开状态") is False
    assert is_default_code_block_research_title("用户自定义标题") is False


def test_queue_code_branch_question_sets_pending_and_thinking_message() -> None:
    question = "why no output?"
    old_answer = "previous answer"
    session_state: dict[str, object] = {
        "active_code_research_project_uid": "project-1",
        "active_code_research_project_session_uid": "session-1",
        "cecilia_code_branch_messages": [{"role": "assistant", "content": old_answer}],
    }
    branch = {
        "branch_id": "branch-1",
        "code": "print('x')",
        "language": "python",
        "research_uid": "research-1",
        "project_session_uid": "session-1",
        "title": "python code block #2",
    }

    queued = queue_code_branch_question(
        session_state,
        branch=branch,
        question=question,
    )

    assert queued is True
    assert session_state["cecilia_code_branch_is_thinking"] is True
    messages = session_state["cecilia_code_branch_messages"]
    assert isinstance(messages, list)
    assert messages == [
        {"role": "assistant", "content": old_answer},
        {"role": "user", "content": question},
    ]
    assert all(not item.get("temporary") for item in messages if isinstance(item, dict))
    assert all(item.get("status") != "thinking" for item in messages if isinstance(item, dict))
    pending = session_state["cecilia_code_branch_pending_event"]
    assert isinstance(pending, dict)
    assert pending["question"] == question
    assert pending["branch_id"] == "branch-1"
    assert pending["research_uid"] == "research-1"
    assert pending["project_session_uid"] == "session-1"
    assert pending["history_messages"] == [{"role": "assistant", "content": old_answer}]


def test_sanitize_code_research_title_trims_unnatural_suffix() -> None:
    title = sanitize_code_research_title("DPO\u7b97\u6cd5\u6570\u636e\u5904\u7406\u4e0e", fallback="DPO\u6570\u636e\u5904\u7406\u6d41\u7a0b")

    assert title
    assert title != "DPO\u7b97\u6cd5\u6570\u636e\u5904\u7406\u4e0e"
    assert not title.endswith(("\u4e0e", "\u548c", "\u7684", "\u53ca", "\u6216", "\uff1a", "\uff0c"))


def test_sanitize_code_research_title_rejects_generic_title() -> None:
    assert sanitize_code_research_title("\u4ee3\u7801\u8ba8\u8bba", fallback="\u6392\u67e5\u4ee3\u7801\u5757\u72b6\u6001") == "\u6392\u67e5\u4ee3\u7801\u5757\u72b6\u6001"


def test_fallback_code_research_title_is_specific_and_short() -> None:
    title = fallback_code_research_title(
        "这个打开按钮为什么没效果，状态是不是没有切换？",
        language="python",
    )

    assert title
    assert len(title) <= 20
    assert title != "代码讨论"
    assert "排查" in title
