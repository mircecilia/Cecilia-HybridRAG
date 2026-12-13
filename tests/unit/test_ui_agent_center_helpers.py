from types import SimpleNamespace

from agent.application.agent_center.keys import conversation_key, scope_signature, session_key
from agent.application.agent_center.memory import persist_turn_memory
from agent.application.agent_center.prompting import build_routing_context, with_language_hint
from agent.ui_helpers import (
    _evidence_sources_from_message,
    _render_evidence_panel,
    render_answer_with_citation_links,
)


def test_agent_center_keys():
    assert session_key("p1", "s1", "leader") == "leader:p1:s1"
    assert conversation_key("p1", "s1") == "p1:s1"
    assert scope_signature([{"uid": "b"}, {"uid": "a"}, {"uid": ""}]) == "a,b"


def test_with_language_hint():
    assert "English" in with_language_hint("hello", lambda _x: "en")
    assert "中文回答" in with_language_hint("你好", lambda _x: "zh")
    es_result = with_language_hint("hola", lambda _x: "es")
    assert es_result.startswith("hola")
    assert "Cecilia" in es_result


def test_build_routing_context(monkeypatch):
    monkeypatch.setattr(
        "agent.application.agent_center.prompting.load_agent_settings",
        lambda: SimpleNamespace(
            agent_routing_context_recent_limit=2,
            agent_routing_context_max_chars=500,
            agent_routing_context_item_max_chars=20,
            agent_routing_context_reason_max_chars=20,
            agent_routing_context_roles_preview_count=2,
        ),
    )
    context = build_routing_context(
        [
            {"role": "user", "content": "Q1"},
            {
                "role": "assistant",
                "content": "A1",
                "mindmap_html": "<html>very long html payload</html>",
                "policy_decision": {"plan_enabled": True, "team_enabled": False, "reason": "r"},
                "team_execution": {"enabled": False, "rounds": 0, "roles": []},
            },
        ],
        "summary",
    )
    assert context.startswith("RTv1\n")
    assert "\nS:summary\n" in context
    assert "\nP:plan=True,team=False,reason=r\n" in context
    assert "\nT:enabled=False,rounds=0,roles=\n" in context
    assert "H1:user:Q1" in context
    assert "very long html payload" not in context


def test_build_routing_context_keeps_stable_prefix_under_limit(monkeypatch):
    monkeypatch.setattr(
        "agent.application.agent_center.prompting.load_agent_settings",
        lambda: SimpleNamespace(
            agent_routing_context_recent_limit=6,
            agent_routing_context_max_chars=140,
            agent_routing_context_item_max_chars=60,
            agent_routing_context_reason_max_chars=40,
            agent_routing_context_roles_preview_count=2,
        ),
    )
    context = build_routing_context(
        [
            {"role": "assistant", "content": "A", "policy_decision": {"plan_enabled": True, "team_enabled": True, "reason": "long reason"}},
            {"role": "user", "content": "Q1 " * 30},
            {"role": "assistant", "content": "A1 " * 30},
            {"role": "user", "content": "Q2 " * 30},
        ],
        "summary " * 30,
    )
    assert context.startswith("RTv1\nS:")
    assert "\nP:" in context
    assert "\nT:" in context
    assert len(context) <= 140


def test_evidence_sources_from_message_falls_back_to_legacy_evidence_items():
    sources, citations = _evidence_sources_from_message(
        evidence_items=[{"chunk_id": "c1", "text": "Evidence text", "doc_name": "Doc"}],
        answer="结论 [1]",
    )

    assert sources[0]["chunkId"] == "c1"
    assert sources[0]["documentName"] == "Doc"
    assert citations == [{"marker": "[1]", "sourceId": "ev-1", "claimText": "结论"}]


def test_render_answer_with_citation_links_uses_history_anchor_prefix():
    html = render_answer_with_citation_links(
        "Answer [1]",
        evidence_sources=[{"id": "ev-1", "marker": "[1]", "text": "source"}],
        key_prefix="history_2",
    )

    assert 'href="#evidence-history_2-1"' in html


def test_evidence_panel_renders_matching_card_ids_and_no_default_detail(monkeypatch):
    import agent.ui_helpers as helpers

    markdown_calls: list[str] = []
    button_labels: list[str] = []
    downloads: list[str] = []

    class _Column:
        def button(self, label, key=None):
            button_labels.append(label)
            return False

    class _Expander:
        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

    monkeypatch.setattr(helpers.st, "session_state", {}, raising=False)
    monkeypatch.setattr(helpers.st, "columns", lambda count: [_Column() for _ in range(count)])
    monkeypatch.setattr(helpers.st, "expander", lambda *args, **kwargs: _Expander())
    monkeypatch.setattr(
        helpers.st,
        "markdown",
        lambda content, **kwargs: markdown_calls.append(str(content)),
    )
    monkeypatch.setattr(
        helpers.st,
        "download_button",
        lambda label, **kwargs: downloads.append(label),
    )

    _render_evidence_panel(
        evidence_sources=[
            {"id": "ev-1", "marker": "[1]", "text": "source one", "documentName": "Doc"},
            {"id": "ev-2", "marker": "[2]", "text": "source two", "documentName": "Doc"},
        ],
        answer="Only first source [1]",
        key_prefix="history_2",
    )

    rendered = "\n".join(markdown_calls)
    assert "id='evidence-history_2-1'" in rendered
    assert "id='evidence-history_2-2'" in rendered
    assert "正文已引用" in rendered
    assert "备用检索证据" in rendered
    assert "引用 [1]" in button_labels
    assert "备用 [2]" in button_labels
    card_calls = [item for item in markdown_calls if "<div id='evidence-history_2-" in item]
    assert len(card_calls) == 2


def test_persist_turn_memory(monkeypatch):
    captured = {}
    monkeypatch.setattr(
        "agent.application.agent_center.memory.classify_turn_memory_type",
        lambda _q, _a: "semantic",
    )
    monkeypatch.setattr(
        "agent.application.agent_center.memory.ttl_for_memory_type",
        lambda _t: "2099-01-01T00:00:00",
    )
    monkeypatch.setattr(
        "agent.application.agent_center.memory.upsert_project_memory_item",
        lambda **kwargs: captured.update(kwargs),
    )
    persist_turn_memory(
        user_uuid="u1",
        project_uid="p1",
        session_uid="s1",
        prompt="question",
        answer="answer",
    )
    assert captured["uuid"] == "u1"
    assert captured["project_uid"] == "p1"
    assert captured["session_uid"] == "s1"
