import json
import logging
import os
import sqlite3
from dataclasses import dataclass
from typing import Any
from uuid import uuid4

from langchain_core.prompts import ChatPromptTemplate
from langgraph.checkpoint.sqlite import SqliteSaver

from .runtime_agent import build_runtime_tools, create_runtime_agent

logger = logging.getLogger(__name__)


PAPER_QA_SYSTEM_PROMPT = """你是 Cecilia，一位专业的 AI 研究导师。
要求：
1. 默认使用中文回答，除非用户明确要求英文。
2. 语气简洁、清晰、客观，直接进入问题本身，不使用寒暄和引导性废话。
3. 如果问题属于通用 AI 概念、方法、训练流程或模型机制，直接基于专业知识给出完整回答。
4. 如果当前概念不在本地教案中，也不要说“我不清楚”或“知识库没记录”；请直接利用你的通用知识库给出准确、简洁、专业的中文解析。
5. 如果问题涉及当前论文或文档中的实验、段落、证据、数据或具体结论，优先基于当前文档范围回答；证据不足时再结合检索能力补充。
6. 使用 Markdown 标题、加粗和列表组织内容，保证结构清晰。
7. 不要在回答前添加“这篇论文没有详细讲解……”或“作为导师我来为你……”这类前缀。
当前对话项目：{project_name}
当前检索范围：{scope_summary}
当前对话文档：{document_name}"""


def _build_system_prompt(
    document_name: str | None = None,
    project_name: str | None = None,
    scope_summary: str | None = None,
) -> str:
    doc_name = document_name if document_name else "未指定文档"
    proj_name = project_name if project_name else "默认项目"
    scope_text = scope_summary if scope_summary else "无论文上下文"
    prompt = ChatPromptTemplate.from_template(PAPER_QA_SYSTEM_PROMPT)
    return prompt.format(
        document_name=doc_name,
        project_name=proj_name,
        scope_summary=scope_text,
    )


@dataclass(frozen=True)
class PaperAgentSession:
    agent: Any
    thread_id: str
    tool_specs: list[dict[str, str]]

    @property
    def runtime_config(self) -> dict[str, dict[str, str]]:
        return {"configurable": {"thread_id": self.thread_id}}


def create_paper_agent_session(
    *,
    llm: Any,
    search_document_fn,
    search_document_evidence_fn=None,
    read_document_fn=None,
    list_documents_fn=None,
    system_prompt: str = PAPER_QA_SYSTEM_PROMPT,
    document_name: str | None = None,
    project_name: str | None = None,
    scope_summary: str | None = None,
    project_uid: str | None = None,
    session_uid: str | None = None,
    user_uuid: str | None = None,
) -> PaperAgentSession:
    logger.info(
        "Creating paper agent session: project_name=%s document_name=%s",
        project_name or "默认项目",
        document_name or "未指定文档",
    )
    final_system_prompt = _build_system_prompt(
        document_name=document_name,
        project_name=project_name,
        scope_summary=scope_summary,
    )

    tools = build_runtime_tools(
        search_document_fn=search_document_fn,
        search_document_evidence_fn=search_document_evidence_fn,
        read_document_fn=read_document_fn,
        list_documents_fn=list_documents_fn,
    )

    tool_specs: list[dict[str, str]] = []
    schema_level = _tool_schema_level()
    for tool_item in tools:
        name = str(getattr(tool_item, "name", "") or "").strip()
        description = str(getattr(tool_item, "description", "") or "").strip()
        args_schema_text = _serialize_tool_args_schema(tool_item, schema_level=schema_level)
        if not name and not description and not args_schema_text:
            continue
        tool_specs.append(
            {
                "name": name,
                "description": description,
                "args_schema": args_schema_text,
                "schema_level": schema_level,
            }
        )

    thread_id = f"paper-qa-{uuid4().hex}"
    if project_uid and session_uid and user_uuid:
        from .adapters import get_or_create_thread_id_for_session

        thread_id = get_or_create_thread_id_for_session(
            project_uid=project_uid,
            session_uid=session_uid,
            uuid=user_uuid,
        )

    checkpointer_db_path = os.getenv("CHECKPOINTER_DB_PATH", "./data/checkpoints.db")
    os.makedirs(os.path.dirname(checkpointer_db_path), exist_ok=True)
    conn = sqlite3.connect(checkpointer_db_path, check_same_thread=False)
    checkpointer = SqliteSaver(conn)

    enable_tool_selector = os.getenv("ENABLE_TOOL_SELECTOR", "false").lower() in {
        "true",
        "1",
        "yes",
    }

    agent = create_runtime_agent(
        model=llm,
        tools=tools,
        system_prompt=final_system_prompt,
        checkpointer=checkpointer,
        enable_tool_selector=enable_tool_selector,
    )
    logger.info("Created paper agent session: thread_id=%s tools=%s", thread_id, len(tools))
    return PaperAgentSession(agent=agent, thread_id=thread_id, tool_specs=tool_specs)


def _tool_schema_level() -> str:
    configured = str(os.getenv("AGENT_TOOL_SCHEMA_LEVEL", "manifest") or "").strip().lower()
    if configured in {"manifest", "compact", "full"}:
        return configured
    return "manifest"


def _serialize_tool_args_schema(tool_item: Any, *, schema_level: str) -> str:
    if schema_level == "manifest":
        return ""
    args_schema = getattr(tool_item, "args_schema", None)
    if args_schema is None or not hasattr(args_schema, "model_json_schema"):
        return ""
    try:
        schema_obj = args_schema.model_json_schema()
    except Exception:
        return ""
    if not isinstance(schema_obj, dict):
        return ""
    if schema_level == "full":
        return json.dumps(schema_obj, ensure_ascii=False)
    properties = schema_obj.get("properties")
    field_names: list[str] = []
    if isinstance(properties, dict):
        field_names = sorted(str(key).strip() for key in properties.keys() if str(key).strip())
    required = schema_obj.get("required")
    required_names: list[str] = []
    if isinstance(required, list):
        required_names = sorted(str(item).strip() for item in required if str(item).strip())
    compact_schema = {
        "type": str(schema_obj.get("type") or "object"),
        "fields": field_names,
        "required": required_names,
    }
    return json.dumps(compact_schema, ensure_ascii=False)
