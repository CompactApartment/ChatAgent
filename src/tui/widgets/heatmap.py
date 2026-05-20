from __future__ import annotations

from rich.text import Text
from textual.widget import Widget


class SeverityHeatmap(Widget):
    DEFAULT_CSS = """
    SeverityHeatmap {
        width: 100%;
        height: 6;
        padding: 0 1;
    }
    """

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._data: dict[str, list[int]] = {"P0": [], "P1": [], "P2": [], "P3": []}
        self._rounds: list[int] = []

    def update(self, p0: list[int], p1: list[int], p2: list[int], p3: list[int],
              rounds: list[int]) -> None:
        self._data = {"P0": p0, "P1": p1, "P2": p2, "P3": p3}
        self._rounds = rounds
        self.refresh()

    def render(self) -> Text:
        if not self._rounds:
            return Text("等待数据...", style="dim")

        text = Text("严重度时序\n\n", style="bold")
        colors = {"P0": "red", "P1": "yellow", "P2": "blue", "P3": "dim"}
        blocks = ["□", "░", "▒", "▓", "█"]

        all_values = [v for lst in self._data.values() for v in lst]
        max_val = max(all_values) if all_values else 1

        for severity in ["P0", "P1", "P2", "P3"]:
            values = self._data[severity]
            color = colors[severity]
            text.append(f"  {severity} ", style=f"bold {color}")
            for v in values:
                if max_val == 0:
                    idx = 0
                else:
                    ratio = v / max_val
                    idx = min(int(ratio * 4), 4)
                text.append(blocks[idx], style=color)
            text.append("\n")

        if self._rounds:
            text.append("    " + " ".join(str(r) for r in self._rounds), style="dim")
        return text
