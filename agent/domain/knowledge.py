from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field


class Difficulty(str, Enum):
    BEGINNER = "beginner"
    INTERMEDIATE = "intermediate"
    ADVANCED = "advanced"


class Concept(BaseModel):
    concept_id: str
    name: str
    aliases: list[str] = Field(default_factory=list)
    category: str
    difficulty: Difficulty
    summary: str
    intuitive_explanation: str
    analogy: str
    formal_definition: str
    prerequisites: list[str] = Field(default_factory=list)
    common_misunderstandings: list[str] = Field(default_factory=list)
    recommended_papers: list[str] = Field(default_factory=list)


class Paper(BaseModel):
    paper_id: str
    title: str
    url: str
    difficulty: Difficulty
    recommended_stage: str
    why_read: str
    reading_tips: str
    key_contributions: list[str] = Field(default_factory=list)
    reading_focus: list[str] = Field(default_factory=list)
    topic_tags: list[str] = Field(default_factory=list)
    year: int
