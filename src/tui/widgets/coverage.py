from __future__ import annotations

from rich.text import Text
from textual.widget import Widget


class DimensionCoverage(Widget):
    DEFAULT_CSS = """
    DimensionCoverage {
        width: 100%;
        height: 3;
        padding: 0 1;
    }
    """

    DIMENSION_LABELS = {
        "correctness": "正确性",
        "reliability": "可靠性",
        "performance": "性能",
        "security": "安全性",
        "maintainability": "可维护性",
        "ux": "用户体验",
    }

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._covered: list[str] = []
        self._remaining: list[str] = []

    def update(self, covered: list[str], remaining: list[str]) -> None:
        self._covered = covered
        self._remaining = remaining
        self.refresh()

    def render(self) -> Text:
        text = Text("维度覆盖\n", style="bold")

        for dim in self._covered:
            label = self.DIMENSION_LABELS.get(dim, dim)
            text.append(f"  {label} ✔", style="green")
        for dim in self._remaining:
            label = self.DIMENSION_LABELS.get(dim, dim)
            text.append(f"  {label} ○", style="dim")

        if not self._remaining and self._covered:
            text.append("\n  全部覆盖 ✓", style="green bold")
        return text
