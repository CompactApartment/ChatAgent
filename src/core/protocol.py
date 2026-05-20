from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


class Severity(Enum):
    P0 = "P0"
    P1 = "P1"
    P2 = "P2"
    P3 = "P3"

    @property
    def blocks_progress(self) -> bool:
        return self in (Severity.P0, Severity.P1)

    @property
    def label(self) -> str:
        return _SEVERITY_LABELS[self]


_SEVERITY_LABELS = {
    Severity.P0: "方向问题",
    Severity.P1: "场景遗漏",
    Severity.P2: "更好选择",
    Severity.P3: "细节优化",
}


class Dimension(Enum):
    USER_VALUE = "user_value"
    FEASIBILITY = "feasibility"
    BUSINESS_IMPACT = "business_impact"
    MARKET_FIT = "market_fit"
    USER_EXPERIENCE = "user_experience"
    STAKEHOLDER = "stakeholder"

    @property
    def label(self) -> str:
        return _DIMENSION_LABELS[self]


_DIMENSION_LABELS = {
    Dimension.USER_VALUE: "用户价值",
    Dimension.FEASIBILITY: "可行性",
    Dimension.BUSINESS_IMPACT: "业务影响",
    Dimension.MARKET_FIT: "市场匹配",
    Dimension.USER_EXPERIENCE: "用户体验",
    Dimension.STAKEHOLDER: "干系人平衡",
}


class OutputType(Enum):
    ANALYSIS = "analysis"
    COMPARISON = "comparison"
    DESIGN_DOC = "design_doc"
    SUMMARY = "summary"
    VIZ_DATA = "viz_data"

    @classmethod
    def allowed_formats(cls) -> set[str]:
        return {".md", ".yaml", ".json"}

    @classmethod
    def blocked_extensions(cls) -> set[str]:
        return {
            ".py", ".ts", ".tsx", ".js", ".jsx", ".go", ".rs", ".java",
            ".c", ".cpp", ".h", ".hpp", ".rb", ".php", ".swift", ".kt",
            ".scala", ".sh", ".bash", ".zsh", ".fish", ".sql", ".r",
            ".cs", ".fs", ".fsx", ".ps1", ".lua",
        }


@dataclass
class Criticism:
    severity: Severity
    dimension: Dimension
    description: str
    suggestion: Optional[str] = None
    is_new: bool = True

    def to_dict(self) -> dict:
        d = {
            "severity": self.severity.value,
            "dimension": self.dimension.value,
            "description": self.description,
            "is_new": self.is_new,
        }
        if self.suggestion:
            d["suggestion"] = self.suggestion
        return d


@dataclass
class RoundOutput:
    round_num: int
    positives: list[str] = field(default_factory=list)
    criticisms: list[Criticism] = field(default_factory=list)
    dimensions_covered: list[Dimension] = field(default_factory=list)
    dimensions_remaining: list[Dimension] = field(default_factory=list)
    topic: str = ""

    @property
    def blocking_count(self) -> int:
        return sum(1 for c in self.criticisms if c.severity.blocks_progress)

    @property
    def new_criticism_count(self) -> int:
        return sum(1 for c in self.criticisms if c.is_new)

    @property
    def repeated_criticism_count(self) -> int:
        return sum(1 for c in self.criticisms if not c.is_new)

    @property
    def repeat_ratio(self) -> float:
        total = len(self.criticisms)
        if total == 0:
            return 0.0
        return self.repeated_criticism_count / total

    def severity_counts(self) -> dict[Severity, int]:
        counts: dict[Severity, int] = {s: 0 for s in Severity}
        for c in self.criticisms:
            counts[c.severity] += 1
        return counts

    def to_dict(self) -> dict:
        return {
            "round": self.round_num,
            "topic": self.topic,
            "positives": self.positives,
            "criticisms": [c.to_dict() for c in self.criticisms],
            "coverage": {
                "dimensions_covered": [d.value for d in self.dimensions_covered],
                "dimensions_remaining": [d.value for d in self.dimensions_remaining],
            },
        }


@dataclass
class BrainstormOption:
    index: int
    title: str
    description: str
    pros: list[str] = field(default_factory=list)
    cons: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "index": self.index,
            "title": self.title,
            "description": self.description,
            "pros": self.pros,
            "cons": self.cons,
        }


@dataclass
class DiscussionOutput:
    task_id: str
    topic: str
    confirmed_direction: str
    rationale: str
    constraints: list[str] = field(default_factory=list)
    rejected_alternatives: list[dict] = field(default_factory=list)
    open_questions: list[str] = field(default_factory=list)
    iteration_count: int = 0
    convergence_signal: str = "red"
    output_document: str = ""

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
            "output_document": self.output_document,
        }
