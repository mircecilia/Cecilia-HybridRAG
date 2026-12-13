from agent.application.citations import (
    build_citations,
    build_evidence_sources,
    ensure_answer_citations,
    linkify_citations,
    sanitize_invalid_citations,
)


def test_build_evidence_sources_normalizes_metadata_and_extracts_location() -> None:
    sources = build_evidence_sources(
        [
            {
                "doc_uid": "doc-1",
                "doc_name": "Attention is All You Need",
                "chunk_id": "chunk-1",
                "text": "Table 3 shows the base and big model differences.",
                "score": 0.87,
                "page_no": 7,
                "offset_start": 10,
                "offset_end": 90,
            }
        ]
    )

    assert sources == [
        {
            "id": "ev-1",
            "marker": "[1]",
            "documentId": "doc-1",
            "documentName": "Attention is All You Need",
            "page": 7,
            "section": "",
            "tableId": "Table 3",
            "chunkId": "chunk-1",
            "chunkIndex": None,
            "text": "Table 3 shows the base and big model differences.",
            "context": "Table 3 shows the base and big model differences.",
            "contextBefore": "",
            "contextAfter": "",
            "score": 0.87,
            "rerankScore": None,
            "offsetStart": 10,
            "offsetEnd": 90,
        }
    ]


def test_build_evidence_sources_falls_back_when_metadata_missing() -> None:
    sources = build_evidence_sources([{"chunk_id": "c1", "text": "Evidence text"}])

    assert sources[0]["documentName"] == "未知文档"
    assert sources[0]["page"] is None
    assert sources[0]["tableId"] == ""
    assert sources[0]["section"] == ""


def test_sanitize_invalid_citations_removes_missing_source_marker() -> None:
    sources = build_evidence_sources([{"chunk_id": "c1", "text": "Evidence"}])

    assert sanitize_invalid_citations("A [1] B [9]", sources) == "A [1] B "


def test_ensure_answer_citations_keeps_inline_citations_without_suffix() -> None:
    sources = build_evidence_sources(
        [
            {"chunk_id": "c1", "text": "Evidence one"},
            {"chunk_id": "c2", "text": "Evidence two"},
        ]
    )

    answer = ensure_answer_citations("结论一。[1]\n\n结论二。[2]", sources)

    assert "证据来源：" not in answer
    assert answer == "结论一。[1]\n\n结论二。[2]"
    assert build_citations(answer, sources) == [
        {"marker": "[1]", "sourceId": "ev-1", "claimText": "结论一"},
        {"marker": "[2]", "sourceId": "ev-2", "claimText": "结论二"},
    ]


def test_ensure_answer_citations_does_not_append_source_suffix_when_missing() -> None:
    sources = build_evidence_sources(
        [
            {"chunk_id": "c1", "text": "Evidence one"},
            {"chunk_id": "c2", "text": "Evidence two"},
        ]
    )

    answer = ensure_answer_citations("结论。", sources)

    assert answer == "结论。"
    assert "证据来源：" not in answer
    assert build_citations(answer, sources) == []


def test_ensure_answer_citations_removes_invalid_marker_without_fallback() -> None:
    sources = build_evidence_sources([{"chunk_id": "c1", "text": "Evidence one"}])

    answer = ensure_answer_citations("有效 [1] 无效 [9]", sources)

    assert answer == "有效 [1] 无效"
    assert "证据来源：" not in answer
    assert build_citations(answer, sources) == [
        {"marker": "[1]", "sourceId": "ev-1", "claimText": "有效"}
    ]


def test_linkify_citations_links_valid_markers_and_skips_invalid() -> None:
    sources = build_evidence_sources([{"chunk_id": "c1", "text": "Evidence"}])

    html = linkify_citations("A [1] B [9]", sources, anchor_prefix="evidence-msg")

    assert 'href="#evidence-msg-1"' in html
    assert 'href="#evidence-msg-9"' not in html
    assert "[9]" in html


def test_linkify_citations_keeps_code_block_markers_plain() -> None:
    sources = build_evidence_sources([{"chunk_id": "c1", "text": "Evidence"}])

    html = linkify_citations("A [1]\n```python\nx = [1]\n```", sources, anchor_prefix="evidence-msg")

    assert html.count('href="#evidence-msg-1"') == 1
    assert "x = [1]" in html


def test_linkify_citations_repeated_markers_share_same_target() -> None:
    sources = build_evidence_sources([{"chunk_id": "c1", "text": "Evidence"}])

    html = linkify_citations("[1] repeated [1]", sources, anchor_prefix="evidence-msg")

    assert html.count('href="#evidence-msg-1"') == 2
