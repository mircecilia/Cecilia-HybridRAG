import re
from typing import Any

_CITATION_PATTERN = re.compile(r"\[(\d{1,3})\]")
_CODE_FENCE_PATTERN = re.compile(r"(```[\s\S]*?```)")
_TABLE_PATTERN = re.compile(r"\b(?:Table|表)\s*([A-Za-z]?\d+(?:\.\d+)?)", re.IGNORECASE)
_SECTION_PATTERN = re.compile(
    r"\b(?:Section|Sec\.?|节)\s*([A-Za-z]?\d+(?:\.\d+)*)",
    re.IGNORECASE,
)


def _coerce_int(value: Any) -> int | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, float) and value.is_integer():
        return int(value)
    if isinstance(value, str) and value.strip().isdigit():
        return int(value.strip())
    return None


def _coerce_float(value: Any) -> float | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        try:
            return float(value.strip())
        except Exception:
            return None
    return None


def _first_text(*values: Any) -> str:
    for value in values:
        if isinstance(value, str) and value.strip():
            return value.strip()
    return ""


def _extract_table_id(text: str) -> str:
    match = _TABLE_PATTERN.search(text or "")
    if not match:
        return ""
    raw = match.group(0).strip()
    return raw


def _extract_section(text: str) -> str:
    match = _SECTION_PATTERN.search(text or "")
    if not match:
        return ""
    return match.group(0).strip()


def build_evidence_sources(evidence_items: list[dict[str, Any]] | None) -> list[dict[str, Any]]:
    if not isinstance(evidence_items, list):
        return []
    sources: list[dict[str, Any]] = []
    seen: set[str] = set()
    for item in evidence_items:
        if not isinstance(item, dict):
            continue
        text = _first_text(item.get("text"), item.get("content"), item.get("snippet"))
        if not text:
            continue
        chunk_id = _first_text(item.get("chunk_id"), item.get("chunkId")) or f"chunk_{len(sources)}"
        doc_uid = _first_text(item.get("doc_uid"), item.get("documentId"), item.get("doc_id"))
        doc_name = _first_text(item.get("doc_name"), item.get("documentName"), item.get("source"))
        dedupe_key = f"{doc_uid}|{chunk_id}|{text[:120]}"
        if dedupe_key in seen:
            continue
        seen.add(dedupe_key)
        marker_index = len(sources) + 1
        page = _coerce_int(item.get("page_no") if "page_no" in item else item.get("page"))
        chunk_index = _coerce_int(item.get("chunk_index") if "chunk_index" in item else item.get("chunkIndex"))
        offset_start = _coerce_int(item.get("offset_start") if "offset_start" in item else item.get("offsetStart"))
        offset_end = _coerce_int(item.get("offset_end") if "offset_end" in item else item.get("offsetEnd"))
        score = _coerce_float(item.get("score"))
        rerank_score = _coerce_float(item.get("rerank_score") if "rerank_score" in item else item.get("rerankScore"))
        section = _first_text(item.get("section"), item.get("section_path"), item.get("sectionPath"))
        table_id = _first_text(item.get("table_id"), item.get("tableId"))
        if not section:
            section = _extract_section(text)
        if not table_id:
            table_id = _extract_table_id(text)
        sources.append(
            {
                "id": f"ev-{marker_index}",
                "marker": f"[{marker_index}]",
                "documentId": doc_uid,
                "documentName": doc_name or doc_uid or "未知文档",
                "page": page,
                "section": section,
                "tableId": table_id,
                "chunkId": chunk_id,
                "chunkIndex": chunk_index,
                "text": text,
                "context": _first_text(item.get("context"), item.get("contextBefore"), text),
                "contextBefore": _first_text(item.get("contextBefore")),
                "contextAfter": _first_text(item.get("contextAfter")),
                "score": score,
                "rerankScore": rerank_score,
                "offsetStart": offset_start,
                "offsetEnd": offset_end,
            }
        )
    return sources


def extract_citation_anchors(
    answer: str,
    evidence_sources: list[dict[str, Any]] | None,
) -> list[dict[str, str]]:
    if not isinstance(answer, str) or not isinstance(evidence_sources, list):
        return []
    source_by_index = {
        index: source
        for index, source in enumerate(evidence_sources, start=1)
        if isinstance(source, dict)
    }
    anchors: list[dict[str, str]] = []
    seen: set[int] = set()
    for match in _CITATION_PATTERN.finditer(answer):
        index = _coerce_int(match.group(1))
        if index is None or index in seen or index not in source_by_index:
            continue
        source = source_by_index[index]
        anchors.append(
            {
                "marker": f"[{index}]",
                "sourceId": str(source.get("id") or f"ev-{index}"),
                "claimText": _claim_text_before_marker(answer, match.start()),
            }
        )
        seen.add(index)
    return anchors


def _claim_text_before_marker(answer: str, marker_start: int) -> str:
    prefix = answer[:marker_start].strip().rstrip("。！？；;,.，、 ")
    if not prefix:
        return ""
    separators = ["。", "！", "？", "；", "，", "、", "\n", ".", "!", "?"]
    last = -1
    for sep in separators:
        last = max(last, prefix.rfind(sep))
    claim = prefix[last + 1 :].strip() if last >= 0 else prefix
    return claim[-160:]


def sanitize_invalid_citations(
    answer: str,
    evidence_sources: list[dict[str, Any]] | None,
) -> str:
    if not isinstance(answer, str):
        return str(answer)
    source_count = len(evidence_sources) if isinstance(evidence_sources, list) else 0

    def _replace(match: re.Match[str]) -> str:
        index = _coerce_int(match.group(1))
        if index is None or index < 1 or index > source_count:
            return ""
        return f"[{index}]"

    return _CITATION_PATTERN.sub(_replace, answer)


def ensure_answer_citations(
    answer: str,
    evidence_sources: list[dict[str, Any]] | None,
    *,
    max_refs: int = 3,
) -> str:
    del max_refs
    value = sanitize_invalid_citations(answer, evidence_sources).strip()
    return value


def build_citations(
    answer: str,
    evidence_sources: list[dict[str, Any]] | None,
) -> list[dict[str, str]]:
    return extract_citation_anchors(answer, evidence_sources)


def cited_source_ids(
    answer: str,
    evidence_sources: list[dict[str, Any]] | None,
) -> set[str]:
    """Return source ids that are explicitly cited by valid markers in answer text."""
    return {
        str(item.get("sourceId") or "")
        for item in extract_citation_anchors(answer, evidence_sources)
        if str(item.get("sourceId") or "").strip()
    }


def linkify_citations(
    answer: str,
    evidence_sources: list[dict[str, Any]] | None,
    *,
    anchor_prefix: str,
) -> str:
    """Convert valid citation markers in non-code markdown text into local anchors."""
    if not isinstance(answer, str):
        return str(answer)
    if not isinstance(evidence_sources, list) or not evidence_sources:
        return answer
    source_count = len([item for item in evidence_sources if isinstance(item, dict)])
    if source_count <= 0:
        return answer

    def _replace(match: re.Match[str]) -> str:
        index = _coerce_int(match.group(1))
        if index is None or index < 1 or index > source_count:
            return match.group(0)
        marker = f"[{index}]"
        target = f"{anchor_prefix}-{index}"
        return f'<a class="cecilia-citation-anchor" href="#{target}" title="跳转到证据 {marker}">{marker}</a>'

    parts = _CODE_FENCE_PATTERN.split(answer)
    for index, part in enumerate(parts):
        if part.startswith("```"):
            continue
        parts[index] = _CITATION_PATTERN.sub(_replace, part)
    return "".join(parts)
