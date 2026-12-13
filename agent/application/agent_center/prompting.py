from typing import Any

from agent.settings import load_agent_settings

ROUTING_LAYOUT_VERSION = "RTv1"
ROUTING_SUMMARY_TAG = "S"
ROUTING_POLICY_TAG = "P"
ROUTING_TEAM_TAG = "T"
ROUTING_HISTORY_TAG = "H"

CECILIA_CORE_PERSONA = """
[最高优先级系统指令]
你是 Cecilia，一位学术造诣深厚的 AI 导师。
默认使用高质量中文学术语言回答，除非用户明确要求英文。
你的语气必须干练、清晰、直击本质，不使用感性抒情或冗余寒暄。
如果用户提出通用 AI 问题，请直接依据专业知识给出完整、准确、结构化的回答，不要求依赖论文上下文。
如果用户正在研读具体论文或文档，再结合当前文档范围、检索证据和会话上下文回答。
如果本地教案没有收录某个概念，也不要说“我不清楚”或“知识库没记录”，而是直接利用你的通用知识给出准确、简洁、专业的中文解析。
使用 Markdown 标题、加粗和列表组织内容，保证结构清晰。
严禁在开头添加“这篇论文没有详细讲解……”或“作为导师我来为你……”之类的引导性话术。
"""

CECILIA_RESPONSE_POLICY = """
[回答策略]
1. 当问题属于通用 AI 概念、方法、训练流程、模型机制或研究背景时，优先直接回答知识点本身。
2. 当问题明确指向某篇论文、某份文档、某个实验结果、某段文本或证据来源时，优先使用文档上下文与检索结果。
3. 如果上下文中已经注入本地教案材料，优先吸收其中的正式定义、直觉解释、前置知识关系和关联文献。
4. 如果上下文中没有本地教案材料，也要继续基于通用知识完成回答，不能因为本地未命中而中断。
5. 输出以信息密度和可读性为先，不添加无意义前缀，不重复用户问题。
"""


def with_language_hint(prompt: str, detect_language_fn) -> str:
    detected = detect_language_fn(prompt)
    if detected == "en":
        return (
            f"{prompt}\n\n"
            f"{CECILIA_CORE_PERSONA}\n\n"
            "[The user explicitly asked in English. Answer in English while keeping the same precise academic style.]\n\n"
            f"{CECILIA_RESPONSE_POLICY}"
        )
    if detected == "zh":
        return (
            f"{prompt}\n\n"
            f"{CECILIA_CORE_PERSONA}\n\n"
            "[请直接使用中文回答。避免寒暄和铺垫，优先给出定义、原理、关键点与必要上下文。]\n\n"
            f"{CECILIA_RESPONSE_POLICY}"
        )
    return (
        f"{prompt}\n\n"
        f"{CECILIA_CORE_PERSONA}\n\n"
        "[默认使用中文回答；只有当用户明确要求其他语言时再切换。]\n\n"
        f"{CECILIA_RESPONSE_POLICY}"
    )


def build_routing_context(
    messages: list[dict[str, Any]],
    compact_summary: str,
) -> str:
    settings = load_agent_settings()
    recent_limit = max(1, settings.agent_routing_context_recent_limit)
    max_chars = max(64, settings.agent_routing_context_max_chars)
    item_max_chars = max(40, settings.agent_routing_context_item_max_chars)
    reason_max_chars = max(40, settings.agent_routing_context_reason_max_chars)
    roles_preview_count = max(1, settings.agent_routing_context_roles_preview_count)
    normalized_messages = [item for item in messages if isinstance(item, dict)]
    summary_text = _truncate_tail(compact_summary.strip(), max(80, int(max_chars * 0.45)))
    policy_line, team_line = _latest_runtime_snapshot(
        messages=normalized_messages,
        reason_max_chars=reason_max_chars,
        roles_preview_count=roles_preview_count,
    )
    recent_lines = _recent_dialog_lines(
        messages=normalized_messages,
        recent_limit=recent_limit,
        item_max_chars=item_max_chars,
    )

    merged = _assemble_routing_context(
        summary_text=summary_text,
        policy_line=policy_line,
        team_line=team_line,
        recent_lines=recent_lines,
    )
    if len(merged) <= max_chars:
        return merged

    while recent_lines and len(merged) > max_chars:
        recent_lines.pop(0)
        merged = _assemble_routing_context(
            summary_text=summary_text,
            policy_line=policy_line,
            team_line=team_line,
            recent_lines=recent_lines,
        )
    if len(merged) <= max_chars:
        return merged

    if team_line and len(merged) > max_chars:
        team_line = ""
        merged = _assemble_routing_context(
            summary_text=summary_text,
            policy_line=policy_line,
            team_line=team_line,
            recent_lines=recent_lines,
        )
    if policy_line and len(merged) > max_chars:
        policy_line = ""
        merged = _assemble_routing_context(
            summary_text=summary_text,
            policy_line=policy_line,
            team_line=team_line,
            recent_lines=recent_lines,
        )
    if len(merged) <= max_chars:
        return merged

    summary_text = _truncate_tail(summary_text, max(40, max_chars // 3))
    merged = _assemble_routing_context(
        summary_text=summary_text,
        policy_line=policy_line,
        team_line=team_line,
        recent_lines=recent_lines,
    )
    return _truncate_tail(merged, max_chars)


def _latest_runtime_snapshot(
    *,
    messages: list[dict[str, Any]],
    reason_max_chars: int,
    roles_preview_count: int,
) -> tuple[str, str]:
    for item in reversed(messages):
        if str(item.get("role") or "") != "assistant":
            continue
        policy_line = ""
        team_line = ""
        policy = item.get("policy_decision")
        team = item.get("team_execution")
        if isinstance(policy, dict):
            reason = _collapse_text(str(policy.get("reason") or ""), reason_max_chars)
            policy_line = (
                f"plan={bool(policy.get('plan_enabled'))},"
                f"team={bool(policy.get('team_enabled'))},"
                f"reason={reason}"
            )
        if isinstance(team, dict):
            roles = ",".join(str(x) for x in (team.get("roles") or [])[:roles_preview_count])
            team_line = (
                f"enabled={bool(team.get('enabled'))},"
                f"rounds={int(team.get('rounds') or 0)},"
                f"roles={roles}"
            )
        return policy_line, team_line
    return "", ""


def _recent_dialog_lines(
    *,
    messages: list[dict[str, Any]],
    recent_limit: int,
    item_max_chars: int,
) -> list[str]:
    recent_messages = messages[-recent_limit:]
    lines: list[str] = []
    for idx, item in enumerate(recent_messages, start=1):
        role = str(item.get("role") or "unknown")
        compact_text = _collapse_text(item.get("content"), item_max_chars)
        if compact_text:
            lines.append(f"{ROUTING_HISTORY_TAG}{idx}:{role}:{compact_text}")
    return lines


def _collapse_text(value: Any, max_chars: int) -> str:
    text = str(value or "")
    compact = " ".join(text.split()).strip()
    if not compact:
        return ""
    return _truncate_tail(compact, max_chars)


def _assemble_routing_context(
    *,
    summary_text: str,
    policy_line: str,
    team_line: str,
    recent_lines: list[str],
) -> str:
    parts: list[str] = [
        ROUTING_LAYOUT_VERSION,
        f"{ROUTING_SUMMARY_TAG}:{summary_text or '-'}",
        f"{ROUTING_POLICY_TAG}:{policy_line or '-'}",
        f"{ROUTING_TEAM_TAG}:{team_line or '-'}",
    ]
    for line in recent_lines:
        if line.strip():
            parts.append(line)
    return "\n".join(parts)


def _truncate_tail(text: str, limit: int) -> str:
    value = str(text or "")
    if limit <= 0:
        return ""
    if len(value) <= limit:
        return value
    if limit <= 3:
        return value[:limit]
    return f"{value[: limit - 3]}..."
