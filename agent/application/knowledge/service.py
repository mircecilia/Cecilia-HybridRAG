from __future__ import annotations

from typing import Iterator

import streamlit as st

from agent.adapters.knowledge_loader import KnowledgeLoader
from agent.domain.knowledge import Concept, Paper

_DOCUMENT_DETAIL_HINTS = (
    "论文",
    "文中",
    "文里",
    "这篇",
    "pdf",
    "paper",
    "figure",
    "table",
    "section",
    "实验",
    "图",
    "表",
    "页",
    "数据集",
    "作者",
)


@st.cache_resource(show_spinner=False)
def get_shared_knowledge_service() -> "KnowledgeService":
    loader = KnowledgeLoader()
    return KnowledgeService(
        loader=loader,
        concepts=loader.load_concepts(),
        papers=loader.load_papers(),
    )


class KnowledgeService:
    """Application service for Cecilia core knowledge lookups."""

    def __init__(
        self,
        *,
        loader: KnowledgeLoader | None = None,
        concepts: list[Concept] | None = None,
        papers: list[Paper] | None = None,
    ) -> None:
        self._loader = loader or KnowledgeLoader()
        self._concepts = list(concepts) if concepts is not None else self._loader.load_concepts()
        self._papers = list(papers) if papers is not None else self._loader.load_papers()
        self._concepts_by_id = {concept.concept_id: concept for concept in self._concepts}

    def match_concept_from_query(self, query: str) -> Concept | None:
        normalized_query = self._normalize_text(query)
        if not normalized_query:
            return None
        best_match: Concept | None = None
        best_score = -1
        for concept in self._concepts:
            for candidate in self._concept_terms(concept):
                score = self._match_score(normalized_query, candidate)
                if score > best_score:
                    best_score = score
                    best_match = concept
        return best_match if best_score > 0 else None

    def is_document_detail_query(self, query: str) -> bool:
        normalized_query = str(query or "").casefold()
        return any(hint in normalized_query for hint in _DOCUMENT_DETAIL_HINTS)

    def should_short_circuit_to_knowledge(
        self,
        query: str,
        concept: Concept | None = None,
    ) -> bool:
        matched_concept = concept or self.match_concept_from_query(query)
        if matched_concept is None:
            return False
        return not self.is_document_detail_query(query)

    def stream_tutor_reply(
        self,
        concept: Concept,
        *,
        query: str | None = None,
    ) -> Iterator[str]:
        papers = self.get_recommended_papers_for_concept(concept)
        prerequisite_text = "、".join(concept.prerequisites) if concept.prerequisites else "无"
        parts = [
            f"## {concept.name}\n\n",
            f"**定义**\n{concept.formal_definition}\n\n",
            f"**直觉理解**\n{concept.intuitive_explanation}\n\n",
            f"**前置知识**\n{prerequisite_text}\n\n",
        ]
        if papers:
            paper_lines = "\n".join(f"- {paper.title}" for paper in papers[:3])
            parts.append(f"**相关论文**\n{paper_lines}\n\n")
        if query:
            parts.append(f"**用户问题**\n{query}\n")
        for part in parts:
            yield part

    def get_recommended_papers_for_concept(self, concept: Concept) -> list[Paper]:
        paper_map = {paper.paper_id: paper for paper in self._papers}
        ordered: list[Paper] = []
        for paper_id in concept.recommended_papers:
            paper = paper_map.get(paper_id)
            if paper is not None:
                ordered.append(paper)
        return ordered

    def get_concept_by_id(self, concept_id: str) -> Concept | None:
        return self._concepts_by_id.get(str(concept_id or "").strip())

    def get_prerequisite_concepts(self, concept: Concept) -> list[Concept]:
        resolved: list[Concept] = []
        for prerequisite_id in concept.prerequisites:
            prerequisite = self.get_concept_by_id(prerequisite_id)
            if prerequisite is not None:
                resolved.append(prerequisite)
        return resolved

    def build_concept_guidance_context(self, concept: Concept | str) -> str:
        resolved_concept = concept if isinstance(concept, Concept) else self.get_concept_by_id(concept)
        if resolved_concept is None:
            return ""
        prerequisite_names = [item.name for item in self.get_prerequisite_concepts(resolved_concept)]
        lines = [
            f"当前概念：{resolved_concept.name}",
            f"直觉解释：{resolved_concept.intuitive_explanation}",
            f"正式定义：{resolved_concept.formal_definition}",
        ]
        if prerequisite_names:
            lines.append(f"前置知识：{'、'.join(prerequisite_names)}")
        if resolved_concept.summary:
            lines.append(f"概念摘要：{resolved_concept.summary}")
        return "\n".join(lines)

    def get_full_learning_path(self, concept_id: str) -> list[str]:
        ordered_names: list[str] = []
        visiting: set[str] = set()
        visited: set[str] = set()

        def _visit(current_id: str) -> None:
            normalized_id = str(current_id or "").strip()
            if not normalized_id or normalized_id in visited or normalized_id in visiting:
                return
            visiting.add(normalized_id)
            concept = self._concepts_by_id.get(normalized_id)
            if concept is not None:
                for prerequisite_id in concept.prerequisites:
                    _visit(prerequisite_id)
                ordered_names.append(concept.name)
            else:
                ordered_names.append(normalized_id)
            visiting.remove(normalized_id)
            visited.add(normalized_id)

        _visit(concept_id)
        return ordered_names

    @staticmethod
    def _concept_terms(concept: Concept) -> list[str]:
        terms = [concept.name, *concept.aliases]
        return [KnowledgeService._normalize_text(item) for item in terms if item]

    @staticmethod
    def _normalize_text(value: str) -> str:
        return " ".join(str(value).strip().casefold().split())

    @classmethod
    def _match_score(cls, normalized_query: str, normalized_term: str) -> int:
        if not normalized_term:
            return 0
        if normalized_query == normalized_term:
            return 3
        if normalized_term in normalized_query:
            return 2
        if normalized_query in normalized_term:
            return 1
        return 0
