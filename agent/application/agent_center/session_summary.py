from __future__ import annotations

import json
import re
from dataclasses import dataclass


_DEFAULT_SESSION_NAME_RE = re.compile(
    r"^(?:新会话|默认会话|未命名会话|会话\s*\d+(?:\.\d+)?(?:\s*条)?)$"
)


@dataclass(frozen=True)
class SessionSummaryPayload:
    summary: str
    title: str


def is_default_session_name(session_name: str) -> bool:
    normalized = str(session_name or "").strip()
    if not normalized:
        return True
    return bool(_DEFAULT_SESSION_NAME_RE.fullmatch(normalized))


def sanitize_session_title(title: str, *, max_chars: int = 10) -> str:
    normalized = re.sub(r"\s+", "", str(title or "").strip())
    normalized = normalized.strip("`'\"“”‘’[]()（）{}")
    if not normalized:
        return ""
    return normalized[:max_chars]


def parse_session_summary_payload(raw_text: str) -> SessionSummaryPayload:
    text = str(raw_text or "").strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text, flags=re.IGNORECASE)
        text = re.sub(r"\s*```$", "", text)

    json_text = text
    if "{" in text and "}" in text:
        json_text = text[text.find("{") : text.rfind("}") + 1]

    try:
        payload = json.loads(json_text)
    except json.JSONDecodeError:
        return SessionSummaryPayload(summary=text, title="")

    if not isinstance(payload, dict):
        return SessionSummaryPayload(summary=text, title="")

    summary = str(payload.get("summary") or "").strip()
    title = sanitize_session_title(str(payload.get("title") or ""))
    return SessionSummaryPayload(summary=summary, title=title)
