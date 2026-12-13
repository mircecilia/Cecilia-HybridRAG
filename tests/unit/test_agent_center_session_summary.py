from agent.application.agent_center.session_summary import (
    is_default_session_name,
    parse_session_summary_payload,
    sanitize_session_title,
)


def test_is_default_session_name_matches_only_auto_names():
    assert is_default_session_name("")
    assert is_default_session_name("新会话")
    assert is_default_session_name("默认会话")
    assert is_default_session_name("未命名会话")
    assert is_default_session_name("会话 3")
    assert is_default_session_name("会话3.2条")

    assert not is_default_session_name("强化学习综述")
    assert not is_default_session_name("重点会话")


def test_sanitize_session_title_removes_spacing_and_limits_length():
    assert sanitize_session_title("  因果 推断 论文  ") == "因果推断论文"
    assert sanitize_session_title("超长研究主题自动标题名") == "超长研究主题自动标题"


def test_parse_session_summary_payload_reads_json_and_markdown_fence():
    payload = parse_session_summary_payload(
        '```json\n{"summary": "讨论了注意力机制。", "title": "注意力机制研究"}\n```'
    )

    assert payload.summary == "讨论了注意力机制。"
    assert payload.title == "注意力机制研究"


def test_parse_session_summary_payload_extracts_json_from_surrounding_text():
    payload = parse_session_summary_payload(
        '结果如下：{"summary": "讨论了图神经网络。", "title": "图网络研究"}'
    )

    assert payload.summary == "讨论了图神经网络。"
    assert payload.title == "图网络研究"


def test_parse_session_summary_payload_falls_back_to_raw_summary():
    payload = parse_session_summary_payload("普通摘要文本")

    assert payload.summary == "普通摘要文本"
    assert payload.title == ""
