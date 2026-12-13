import ui.agent_center_turn_view as turn_view
from ui.agent_center_turn_view import (
    _stabilize_stream_preview_text,
    build_status_event_line,
    build_stream_preview_text,
)


def test_build_status_event_line_formats_trace_row():
    label, line = build_status_event_line(
        event_index=2,
        item={
            "sender": "planner",
            "receiver": "reader",
            "performative": "delegate",
            "content": "analyze paper contributions",
        },
    )
    assert label.startswith("Trace Event")
    assert line.startswith("2.")
    assert "planner" in line
    assert "reader" in line
    assert "delegate" in line


def test_build_stream_preview_text_strips_structured_tags():
    answer = 'summary<report># report body</report><mindmap>{"name":"x"}</mindmap>'
    assert build_stream_preview_text(answer) == "summary"


def test_build_stream_preview_text_hides_internal_json_prefix():
    answer = '{"is_complex": false, "reason": "simple"}\n\nBody'
    assert build_stream_preview_text(answer) == "Body"


def test_build_stream_preview_text_hides_partial_internal_router_object():
    answer = '{\n"is_complex": false,\n"reason": "simple"'
    assert build_stream_preview_text(answer) == ""


def test_stabilize_stream_preview_text_hides_incomplete_heading_during_streaming():
    assert _stabilize_stream_preview_text("# Heading", is_final=False) == ""
    assert _stabilize_stream_preview_text("# Heading", is_final=True) == "# Heading"


def test_stabilize_stream_preview_text_hides_incomplete_list_item_during_streaming():
    assert _stabilize_stream_preview_text("Intro\n- item", is_final=False) == "Intro"
    assert _stabilize_stream_preview_text("Intro\n- item", is_final=True) == "Intro\n- item"


def test_stabilize_stream_preview_text_keeps_normal_paragraph_progress():
    assert (
        _stabilize_stream_preview_text("Normal text still growing", is_final=False)
        == "Normal text still growing"
    )


def test_render_stream_preview_uses_markdown_in_final_mode():
    calls: list[tuple[str, bool]] = []

    class _Container:
        def markdown(self, content, unsafe_allow_html=False):
            calls.append((content, unsafe_allow_html))

        def empty(self):
            calls.append(("", False))

    turn_view.render_stream_preview(_Container(), "# Preview title\n- item", is_final=True)

    assert calls
    assert calls[0][0] == "# Preview title\n- item"
    assert calls[0][1] is False


def test_render_stream_preview_hides_incomplete_structural_line():
    calls: list[tuple[str, bool]] = []

    class _Container:
        def markdown(self, content, unsafe_allow_html=False):
            calls.append((content, unsafe_allow_html))

        def empty(self):
            calls.append(("", False))

    turn_view.render_stream_preview(_Container(), "# Preview title", is_final=False)

    assert calls == [("", False)]


def test_render_turn_result_skips_duplicate_answer_when_already_streamed(monkeypatch):
    write_stream_calls: list[str] = []
    markdown_calls: list[str] = []

    monkeypatch.setattr(turn_view.st, "write_stream", lambda payload: write_stream_calls.append("called"))
    monkeypatch.setattr(turn_view.st, "markdown", lambda *args, **kwargs: markdown_calls.append(str(args[0])))
    monkeypatch.setattr(turn_view, "_render_method_compare_if_any", lambda *args, **kwargs: None)
    monkeypatch.setattr(turn_view, "_render_ask_human_requests", lambda *args, **kwargs: None)
    monkeypatch.setattr(turn_view, "_render_mindmap_if_any", lambda *args, **kwargs: None)
    monkeypatch.setattr(turn_view, "_render_evidence_panel", lambda *args, **kwargs: None)

    turn_view.render_turn_result(
        answer="streamed answer",
        policy_decision={"plan_enabled": False, "team_enabled": False, "source": "agent_tools"},
        team_execution={"enabled": False, "rounds": 0},
        trace_payload=[],
        evidence_items=[],
        mindmap_data=None,
        method_compare_data=None,
        ask_human_requests=[],
        run_latency_ms=10.0,
        phase_path="leader",
        skip_answer_text=True,
    )

    assert write_stream_calls == []
    assert markdown_calls == []


def test_render_turn_result_renders_evidence_panel(monkeypatch):
    evidence_calls: list[dict] = []

    monkeypatch.setattr(turn_view.st, "write_stream", lambda payload: None)
    monkeypatch.setattr(turn_view, "_render_method_compare_if_any", lambda *args, **kwargs: None)
    monkeypatch.setattr(turn_view, "_render_ask_human_requests", lambda *args, **kwargs: None)
    monkeypatch.setattr(turn_view, "_render_mindmap_if_any", lambda *args, **kwargs: None)
    monkeypatch.setattr(
        turn_view,
        "_render_evidence_panel",
        lambda *args, **kwargs: evidence_calls.append({"args": args, "kwargs": kwargs}),
    )

    turn_view.render_turn_result(
        answer="answer [1]",
        policy_decision={"plan_enabled": False, "team_enabled": False, "source": "agent_tools"},
        team_execution={"enabled": False, "rounds": 0},
        trace_payload=[],
        evidence_items=[{"text": "raw"}],
        evidence_sources=[{"id": "ev-1", "marker": "[1]", "text": "source"}],
        citations=[{"marker": "[1]", "sourceId": "ev-1"}],
        mindmap_data=None,
        method_compare_data=None,
        ask_human_requests=[],
        run_latency_ms=10.0,
        phase_path="leader",
        skip_answer_text=True,
    )

    assert evidence_calls
    assert evidence_calls[0]["args"][0] == [{"text": "raw"}]
    assert evidence_calls[0]["kwargs"]["evidence_sources"][0]["id"] == "ev-1"


def test_render_turn_result_linkifies_answer_citations(monkeypatch):
    markdown_calls: list[tuple[str, dict]] = []
    write_stream_calls: list[str] = []

    monkeypatch.setattr(turn_view.st, "write_stream", lambda payload: write_stream_calls.append("called"))
    monkeypatch.setattr(
        turn_view.st,
        "markdown",
        lambda content, **kwargs: markdown_calls.append((str(content), kwargs)),
    )
    monkeypatch.setattr(turn_view, "_render_method_compare_if_any", lambda *args, **kwargs: None)
    monkeypatch.setattr(turn_view, "_render_ask_human_requests", lambda *args, **kwargs: None)
    monkeypatch.setattr(turn_view, "_render_mindmap_if_any", lambda *args, **kwargs: None)
    monkeypatch.setattr(turn_view, "_render_evidence_panel", lambda *args, **kwargs: None)

    turn_view.render_turn_result(
        answer="answer [1]",
        policy_decision={"plan_enabled": False, "team_enabled": False, "source": "agent_tools"},
        team_execution={"enabled": False, "rounds": 0},
        trace_payload=[],
        evidence_items=[{"text": "raw"}],
        evidence_sources=[{"id": "ev-1", "marker": "[1]", "text": "source"}],
        citations=[{"marker": "[1]", "sourceId": "ev-1"}],
        mindmap_data=None,
        method_compare_data=None,
        ask_human_requests=[],
        run_latency_ms=10.0,
        phase_path="leader",
    )

    assert write_stream_calls == []
    assert markdown_calls
    assert 'href="#evidence-turn_answer-1"' in markdown_calls[0][0]
    assert markdown_calls[0][1]["unsafe_allow_html"] is True
