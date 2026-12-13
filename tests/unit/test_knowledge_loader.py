from pathlib import Path

from agent.adapters.knowledge_loader import KnowledgeLoader


def test_knowledge_loader_loads_seed_files() -> None:
    loader = KnowledgeLoader(
        knowledge_dir=Path(__file__).resolve().parents[2] / "data" / "knowledge"
    )

    concepts = loader.load_concepts()
    papers = loader.load_papers()

    assert concepts
    assert papers

    transformer = next(item for item in concepts if item.concept_id == "transformer")
    vaswani = next(item for item in papers if item.paper_id == "vaswani2017_attention")

    assert "vaswani2017_attention" in transformer.recommended_papers
    assert vaswani.title
