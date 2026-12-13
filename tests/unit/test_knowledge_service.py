from agent.application.knowledge.service import KnowledgeService
from agent.domain.knowledge import Concept, Difficulty, Paper


def _build_service() -> KnowledgeService:
    concept = Concept(
        concept_id="transformer",
        name="Transformer",
        aliases=["transformer model", "Transformer模型"],
        category="model",
        difficulty=Difficulty.BEGINNER,
        summary="summary",
        intuitive_explanation="intuitive",
        analogy="analogy",
        formal_definition="formal",
        prerequisites=["embedding", "attention"],
        common_misunderstandings=[],
        recommended_papers=["vaswani2017_attention"],
    )
    paper = Paper(
        paper_id="vaswani2017_attention",
        title="Attention Is All You Need",
        url="https://arxiv.org/abs/1706.03762",
        difficulty=Difficulty.INTERMEDIATE,
        recommended_stage="core",
        why_read="why",
        reading_tips="tips",
        key_contributions=["c1"],
        reading_focus=["f1"],
        topic_tags=["transformer"],
        year=2017,
    )
    return KnowledgeService(concepts=[concept], papers=[paper])


def test_match_concept_from_query_matches_name_and_alias() -> None:
    service = _build_service()

    assert service.match_concept_from_query("What is a transformer?").concept_id == "transformer"
    assert service.match_concept_from_query("我想了解 Transformer模型") is not None
    assert service.match_concept_from_query("unknown topic") is None


def test_get_recommended_papers_for_concept_returns_full_objects() -> None:
    service = _build_service()
    concept = service.match_concept_from_query("transformer")

    papers = service.get_recommended_papers_for_concept(concept)

    assert len(papers) == 1
    assert papers[0].title == "Attention Is All You Need"


def test_build_concept_guidance_context_returns_full_teaching_payload() -> None:
    service = _build_service()

    context = service.build_concept_guidance_context("transformer")

    assert "当前概念：Transformer" in context
    assert "直觉解释：intuitive" in context
    assert "正式定义：formal" in context


def test_should_short_circuit_to_knowledge_skips_paper_specific_queries() -> None:
    service = _build_service()

    assert service.should_short_circuit_to_knowledge("What is Transformer?") is True
    assert service.should_short_circuit_to_knowledge("这篇论文里的 Transformer 实验怎么看？") is False


def test_is_document_detail_query_detects_paper_signals() -> None:
    service = _build_service()

    assert service.is_document_detail_query("请解释这篇论文里的实验设置") is True
    assert service.is_document_detail_query("什么是量子计算") is False
