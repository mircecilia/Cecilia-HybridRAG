from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import streamlit as st

from agent.domain.knowledge import Concept, Paper


@st.cache_data(show_spinner=False)
def _load_json_payload(path_str: str) -> Any:
    with Path(path_str).open("r", encoding="utf-8") as handle:
        return json.load(handle)


class KnowledgeLoader:
    """Load Cecilia knowledge seeds from local JSON files."""

    def __init__(self, knowledge_dir: str | Path | None = None) -> None:
        if knowledge_dir is None:
            knowledge_dir = Path(__file__).resolve().parents[2] / "data" / "knowledge"
        self._knowledge_dir = Path(knowledge_dir)

    @property
    def knowledge_dir(self) -> Path:
        return self._knowledge_dir

    def load_concepts(self) -> list[Concept]:
        payload = self._load_json_file("concepts.json")
        if not isinstance(payload, list):
            raise ValueError("concepts.json must contain a list payload")
        return [Concept.model_validate(item) for item in payload]

    def load_papers(self) -> list[Paper]:
        payload = self._load_json_file("papers.json")
        if not isinstance(payload, list):
            raise ValueError("papers.json must contain a list payload")
        return [Paper.model_validate(item) for item in payload]

    def _load_json_file(self, filename: str) -> Any:
        path = self._knowledge_dir / filename
        return _load_json_payload(str(path.resolve()))
