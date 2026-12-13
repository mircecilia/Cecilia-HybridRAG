from agent.output_cleaner import (
    is_internal_json_payload,
    replace_evidence_placeholders,
    sanitize_public_answer,
    split_public_answer_and_reasoning,
    strip_internal_stream_artifacts,
)


def test_sanitize_extracts_answer_tag_block() -> None:
    raw = "analysis...\n<answer>Final answer content</answer>\nmore"
    assert sanitize_public_answer(raw) == "Final answer content"


def test_sanitize_keeps_valid_json() -> None:
    raw = '{"name":"topic","children":[{"name":"child","children":[]}]}'
    assert sanitize_public_answer(raw) == raw


def test_sanitize_removes_internal_router_json_payload() -> None:
    raw = '{"is_complex": false, "reason": "simple"}'
    assert sanitize_public_answer(raw) == ""


def test_sanitize_removes_reasoning_preface_paragraph() -> None:
    raw = (
        "Okay, let's see. The user asked a vague question.\n"
        "I should clarify scope first.\n\n"
        "Please clarify what content you want summarized."
    )
    assert sanitize_public_answer(raw) == "Please clarify what content you want summarized."


def test_split_extracts_reasoning_and_final_answer_for_preface() -> None:
    raw = (
        "The user asked for a summary.\n"
        "I should search_document first.\n\n"
        "Here is the final answer."
    )
    answer, reasoning = split_public_answer_and_reasoning(raw)
    assert answer == "Here is the final answer."
    assert "The user asked" in reasoning


def test_replace_evidence_placeholders_with_specific_refs() -> None:
    answer = "The method improves recall [document evidence] and reduces false positives [evidence]."
    evidences = [
        {"chunk_id": "chunk_12", "page_no": 4, "offset_start": 100, "offset_end": 168},
        {"chunk_id": "chunk_33", "page_no": 8},
    ]
    updated = replace_evidence_placeholders(answer, evidences)
    assert "[chunk_12|p4|o100-168]" in updated
    assert "[document evidence]" not in updated


def test_replace_evidence_placeholders_keeps_json_unchanged() -> None:
    answer = '{"name":"topic","children":[]}'
    evidences = [{"chunk_id": "chunk_1", "page_no": 1}]
    assert replace_evidence_placeholders(answer, evidences) == answer


def test_replace_evidence_placeholders_without_evidence_keeps_answer() -> None:
    answer = "Conclusion [document evidence]."
    assert replace_evidence_placeholders(answer, []) == answer


def test_is_internal_json_payload_detects_router_payloads() -> None:
    assert is_internal_json_payload('{"is_complex": false, "reason": "simple"}') is True
    assert is_internal_json_payload('{"mode": "react", "reason": "simple"}') is True
    assert is_internal_json_payload('{"name": "topic", "children": []}') is False


def test_strip_internal_stream_artifacts_removes_internal_json_prefix() -> None:
    raw = '{"is_complex": false, "reason": "simple"}\n\n## Body\nExplanation'
    assert strip_internal_stream_artifacts(raw) == "## Body\nExplanation"


def test_strip_internal_stream_artifacts_hides_partial_internal_json_prefix() -> None:
    raw = '{"is_complex": false, "reason": "simple"'
    assert strip_internal_stream_artifacts(raw) == ""


def test_strip_internal_stream_artifacts_removes_leading_internal_json_without_blank_line() -> None:
    raw = '{"is_complex": false, "reason": "simple"}\n## Body\nExplanation'
    assert strip_internal_stream_artifacts(raw) == "## Body\nExplanation"
