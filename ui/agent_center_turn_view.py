import re
from typing import Any

import streamlit as st

from agent.output_cleaner import strip_internal_stream_artifacts
from agent.ui_helpers import (
    _phase_label_from_performative,
    _preview_text,
    _render_ask_human_requests,
    _render_evidence_panel,
    _render_method_compare_if_any,
    _render_mindmap_if_any,
    render_answer_with_citation_links,
)
from ui.cecilia_components import render_markdown_with_code_branch_actions


def _stream_text_chunks(text: str):
    for line in str(text or "").splitlines(keepends=True):
        yield line


def build_stream_preview_text(answer: str) -> str:
    cleaned = re.sub(
        r"<report>.*?</report>",
        "",
        re.sub(
            r"<mindmap>\s*\{.*?\}\s*</mindmap>",
            "",
            str(answer or ""),
            flags=re.DOTALL | re.IGNORECASE,
        ),
        flags=re.DOTALL | re.IGNORECASE,
    )
    cleaned = re.sub(r"<report>.*$", "", cleaned, flags=re.DOTALL | re.IGNORECASE)
    cleaned = re.sub(r"<mindmap>.*$", "", cleaned, flags=re.DOTALL | re.IGNORECASE)
    cleaned = re.sub(r"</?report>", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"</?mindmap>", "", cleaned, flags=re.IGNORECASE)
    cleaned = strip_internal_stream_artifacts(cleaned)
    if not cleaned:
        return ""
    lowered = cleaned.lower()
    if '"is_complex"' in lowered or "'is_complex'" in lowered:
        cleaned = re.sub(
            r'^\s*\{[\s\S]*?"is_complex"[\s\S]*?\}\s*',
            "",
            cleaned,
            count=1,
            flags=re.IGNORECASE,
        ).strip()
        if cleaned.lstrip().startswith("{") and (
            '"is_complex"' in cleaned.lower() or "'is_complex'" in cleaned.lower()
        ):
            return ""
    return cleaned


def _is_structural_markdown_line(line: str) -> bool:
    stripped = str(line or "").lstrip()
    if not stripped:
        return False
    if stripped.startswith("#"):
        return True
    if stripped.startswith(("- ", "* ", "+ ")):
        return True
    if re.match(r"^\d+\.\s", stripped):
        return True
    if stripped.startswith(">"):
        return True
    return False


def _stabilize_stream_preview_text(text: str, *, is_final: bool) -> str:
    value = str(text or "")
    if is_final or not value or value.endswith("\n"):
        return value.strip()

    last_newline = value.rfind("\n")
    if last_newline < 0:
        return "" if _is_structural_markdown_line(value) else value.strip()

    stable_prefix = value[:last_newline]
    trailing_line = value[last_newline + 1 :]
    if _is_structural_markdown_line(trailing_line):
        return stable_prefix.strip()
    return value.strip()


def render_stream_preview(container: Any, answer_text: str, *, is_final: bool = False) -> None:
    preview_text = build_stream_preview_text(answer_text)
    preview_text = _stabilize_stream_preview_text(preview_text, is_final=is_final)
    if not preview_text:
        container.empty()
        return
    container.markdown(preview_text)


def render_agent_turn(answer: str, *, key_prefix: str, skip_answer_text: bool = False) -> None:
    summary_text = build_stream_preview_text(answer)
    if summary_text and not skip_answer_text:
        if "```" in summary_text:
            render_markdown_with_code_branch_actions(summary_text, key_prefix=key_prefix)
        else:
            st.markdown(summary_text)


def _render_answer_text(
    text: str,
    *,
    key_prefix: str,
    stream: bool,
    evidence_sources: list[dict] | None = None,
) -> None:
    value = str(text or "")
    linked_text = render_answer_with_citation_links(
        value,
        evidence_sources=evidence_sources,
        key_prefix=key_prefix,
    )
    has_citations = bool(evidence_sources)
    if "```" in value:
        render_markdown_with_code_branch_actions(linked_text, key_prefix=key_prefix)
    elif stream and not has_citations:
        st.write_stream(_stream_text_chunks(str(text or "")))
    else:
        st.markdown(linked_text, unsafe_allow_html=has_citations)


def build_status_event_line(*, event_index: int, item: dict[str, str]) -> tuple[str, str]:
    phase = _phase_label_from_performative(str(item.get("performative", "")))
    label = f"Trace Event [{phase}]"
    line = (
        f"{event_index}. "
        f"`{item.get('sender', 'unknown')} -> {item.get('receiver', 'unknown')}` | "
        f"`{item.get('performative', 'message')}` | "
        f"{phase} | {_preview_text(str(item.get('content', '')))}"
    )
    return label, line


def render_turn_result(
    *,
    answer: str,
    policy_decision: dict[str, Any],
    team_execution: dict[str, Any],
    trace_payload: list[dict[str, str]],
    evidence_items: list[dict],
    mindmap_data: dict | None,
    method_compare_data: dict | None,
    ask_human_requests: list[dict[str, str]] | None,
    run_latency_ms: float,
    phase_path: str,
    mindmap_html: str | None = None,
    mindmap_render_error: str | None = None,
    skip_answer_text: bool = False,
    evidence_sources: list[dict] | None = None,
    citations: list[dict] | None = None,
) -> None:
    del team_execution, trace_payload, run_latency_ms, phase_path

    summary_text = build_stream_preview_text(answer)
    normalized_evidence_sources = evidence_sources if isinstance(evidence_sources, list) else []
    if str(policy_decision.get("source") or "").strip() in {"knowledge_shortcut", "general_shortcut"}:
        if summary_text and not skip_answer_text:
            _render_answer_text(
                summary_text,
                key_prefix="turn_shortcut",
                stream=True,
                evidence_sources=normalized_evidence_sources,
            )
        _render_evidence_panel(
            evidence_items,
            key_prefix="turn_shortcut",
            evidence_sources=evidence_sources,
            citations=citations,
            answer=answer,
        )
        return

    report_match = re.search(r"<report>(.*?)</report>", str(answer or ""), flags=re.DOTALL | re.IGNORECASE)
    report_content = report_match.group(1).strip() if report_match else None

    if mindmap_data:
        if summary_text and not skip_answer_text:
            _render_answer_text(
                summary_text,
                key_prefix="turn_mindmap",
                stream=True,
                evidence_sources=normalized_evidence_sources,
            )
        _render_mindmap_if_any(
            mindmap_data,
            mindmap_html=mindmap_html,
            render_error=mindmap_render_error,
        )
    else:
        if report_content:
            if summary_text and not skip_answer_text:
                _render_answer_text(
                    summary_text,
                    key_prefix="turn_report",
                    stream=True,
                    evidence_sources=normalized_evidence_sources,
                )
            st.markdown(report_content)
        elif summary_text and not skip_answer_text:
            _render_answer_text(
                summary_text,
                key_prefix="turn_answer",
                stream=True,
                evidence_sources=normalized_evidence_sources,
            )

    _render_method_compare_if_any(method_compare_data, key_prefix="live")
    _render_ask_human_requests(ask_human_requests, key_prefix="live")
    _render_evidence_panel(
        evidence_items,
        key_prefix="live",
        evidence_sources=evidence_sources,
        citations=citations,
        answer=answer,
    )
