# Cecilia-HybridRAG

**面向专业文档与中文知识库的混合检索、重排序与证据溯源智能问答系统**

Cecilia-HybridRAG 是一套基于 **BM25 + BGE 双路召回、RRF 融合、Cross-Encoder 重排序、结构化切分与邻域回溯、以及可追溯证据链引用** 构建的本地优先（Local-First）RAG 智能问答与文档分析系统，采用分层工程架构并配备完善的自动化测试与 Docker 部署方案。

---

## 核心特性

- **双路混合召回 + RRF 融合**：稀疏检索采用 `jieba` 中文分词 + `rank_bm25`（BM25Okapi），稠密检索采用本地 `BAAI/bge-small-zh-v1.5`（FastEmbed）+ Chroma（内置内存向量库兜底），通过倒数秩融合（Reciprocal Rank Fusion, RRF）对齐异构分数量纲。
- **本地 Cross-Encoder 重排序**：支持在 RRF 粗排候选池上使用 `FlashRank`（`ms-marco-MiniLM-L-12-v2`）精排至 Top-K，并内置 Query 改写/拆分开关与 `RetrievalTrace` 全链路召回追踪。
- **结构化切分与邻域上下文回溯**：基于 PyMuPDF / MarkItDown 解析 PDF 与 Markdown 文档，按标题层级切分并记录 `section_path`、`source_page`、`prev_chunk_id` / `next_chunk_id` 元数据，命中后执行邻域扩展补全完整上下文。
- **可追溯低幻觉证据链**：结构化持久化 `EvidenceItem`（文档名、页码、字符偏移、检索/重排分数、章节/表号、原文片段），对正文 `[1]`、`[2]` 引用角标进行合法性清洗并锚定至下方证据卡片。
- **多模式 Agent 编排与三路工具检索**：基于 LangGraph + SQLite Checkpointer 实现 ReAct / Plan-Act / Multi-Agent 路由，并实现 Regex + BM25 + FastEmbed 三路混合工具注册检索（`ToolRegistry`）。
- **工程化与质量保障**：项目级 SHA1 索引持久化缓存、原子写入与每项目并发构建锁、分批向量入库防 OOM、Streamlit 多页工作台、Docker 一键部署及 **79 个测试/评测文件**（67 单元测试 + 10 端到端集成测试 + 2 评测脚本）。

---

## 系统架构

```mermaid
flowchart LR
    A["PDF / Markdown / DOCX<br/>(PyMuPDF / MarkItDown)"] --> B["结构化切分<br/>section_path + prev/next_chunk_id"]
    B --> C1["BM25 稀疏检索<br/>(jieba + BM25Okapi)"]
    B --> C2["BGE 稠密向量检索<br/>(bge-small-zh-v1.5 + Chroma)"]
    C1 --> D["RRF 倒数秩融合<br/>Top-40 候选池"]
    C2 --> D
    D --> E["Cross-Encoder 重排序<br/>(FlashRank 精排 Top-K)"]
    E --> F["邻域上下文扩展<br/>+ RetrievalTrace 记录"]
    F --> G["LLM 流式生成<br/>行内角标 [1][2] 清洗与证据卡片溯源"]
```

---

## 界面展示

### 1. 可追溯证据链问答（行内引用标注 + 证据详情面板）
![证据链问答界面](docs/screenshots/evidence_trace.png)

### 2. 项目级 RAG 索引复用与 Agent 编排中心
![Agent中心界面](docs/screenshots/agent_center.png)

### 3. 多文档上传与知识库文件管理中心
![文件中心界面](docs/screenshots/file_center.png)

---

## 核心代码目录

| 模块路径 | 核心职责 |
| :--- | :--- |
| [agent/rag/hybrid.py](agent/rag/hybrid.py) | `HybridRetriever`：BM25 + BGE 双路召回、RRF 融合、FlashRank 重排、邻域扩展、`RetrievalTrace`、项目级 SHA1 索引缓存 |
| [agent/rag/chunking.py](agent/rag/chunking.py) | `SemanticAwareSplitter`：Markdown 标题层级切分与 `section_path` / `prev_chunk_id` / `next_chunk_id` 元数据构建 |
| [agent/rag/evidence.py](agent/rag/evidence.py) | `EvidenceItem` / `EvidencePayload` 结构化证据数据契约 |
| [agent/application/citations.py](agent/application/citations.py) | 引用角标提取、无效引用清洗、证据来源归一化与原文定位锚点 |
| [agent/tools/registry.py](agent/tools/registry.py) | Regex + BM25 + FastEmbed 三路混合工具注册检索器 |
| [agent/settings.py](agent/settings.py) | RAG 切分粒度、双路召回 K、RRF、重排、邻域扩展与运行参数配置 |
| [ui/agent_center_page.py](ui/agent_center_page.py) | Streamlit 主交互界面与流式证据卡片渲染 |
| [tests/](tests/) | 67 个单元测试 + 10 个端到端集成测试 + 2 个评测基线脚本 |

---

## 快速启动

### 方式一：使用 `uv` 本地运行（推荐）

```bash
git clone https://github.com/mircecilia/Cecilia-HybridRAG.git
cd Cecilia-HybridRAG

# 安装依赖（含 BM25 与开发测试工具）
uv sync --extra dev

# 启动 Streamlit 应用（默认 http://localhost:8501）
uv run streamlit run main.py
```

启动后在侧边栏 **设置中心** 配置兼容 OpenAI API 的 Base URL 与 API Key 即可使用。

### 方式二：Docker 一键部署

```bash
cp .env.example .env
docker compose up -d --build
```

### 运行测试套件

```bash
uv run pytest tests/unit
```

---

## 技术栈

- **检索与重排**：`rank-bm25`（BM25Okapi）、`jieba`、`FastEmbed`（`BAAI/bge-small-zh-v1.5`）、`ChromaDB`、`FlashRank`
- **框架与编排**：Python 3.10+、LangChain、LangGraph、SQLite Checkpointer、Redis/RQ
- **文档与界面**：PyMuPDF、MarkItDown、Streamlit、PyECharts、Docker

## 许可证

MIT
