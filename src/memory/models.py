from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


@dataclass
class DecisionRecord:
    task_id: str
    topic: str
    confirmed_direction: str
    rationale: str
    constraints: list[str] = field(default_factory=list)
    rejected_alternatives: list[dict] = field(default_factory=list)
    open_questions: list[str] = field(default_factory=list)
    iteration_count: int = 0
    convergence_signal: str = "red"
    dimensions_covered: list[str] = field(default_factory=list)
    output_document: str = ""
    created_at: str = ""

    def __post_init__(self):
        if not self.created_at:
            self.created_at = datetime.now().isoformat()

    def to_dict(self) -> dict:
        return {
            "task_id": self.task_id,
            "topic": self.topic,
            "confirmed_direction": self.confirmed_direction,
            "rationale": self.rationale,
            "constraints": self.constraints,
            "rejected_alternatives": self.rejected_alternatives,
            "open_questions": self.open_questions,
            "iteration_count": self.iteration_count,
            "convergence_signal": self.convergence_signal,
            "dimensions_covered": self.dimensions_covered,
            "output_document": self.output_document,
            "created_at": self.created_at,
        }

    @classmethod
    def from_dict(cls, data: dict) -> DecisionRecord:
        return cls(
            task_id=data.get("task_id", ""),
            topic=data.get("topic", ""),
            confirmed_direction=data.get("confirmed_direction", ""),
            rationale=data.get("rationale", ""),
            constraints=data.get("constraints", []),
            rejected_alternatives=data.get("rejected_alternatives", []),
            open_questions=data.get("open_questions", []),
            iteration_count=data.get("iteration_count", 0),
            convergence_signal=data.get("convergence_signal", "red"),
            dimensions_covered=data.get("dimensions_covered", []),
            output_document=data.get("output_document", ""),
            created_at=data.get("created_at", ""),
        )


@dataclass
class UserPreference:
    key: str
    value: str
    category: str = "general"
    updated_at: str = ""

    def __post_init__(self):
        if not self.updated_at:
            self.updated_at = datetime.now().isoformat()
