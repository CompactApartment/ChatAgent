from __future__ import annotations

from rich.text import Text
from textual.widget import Widget


class RepeatRatioBar(Widget):
    DEFAULT_CSS = """
    RepeatRatioBar {
        width: 100%;
        height: 3;
        padding: 0 1;
    }
    """

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._new_count = 0
        self._repeat_count = 0
        self._threshold = 0.6

    def update(self, new_count: int, repeat_count: int, threshold: float = 0.6) -> None:
        self._new_count = new_count
        self._repeat_count = repeat_count
        self._threshold = threshold
        self.refresh()

    def render(self) -> Text:
        total = self._new_count + self._repeat_count
        if total == 0:
            return Text("新增 vs 重复\n  无数据", style="dim")

        new_pct = self._new_count / total
        repeat_pct = self._repeat_count / total

        bar_width = 20
        new_blocks = int(new_pct * bar_width)
        repeat_blocks = bar_width - new_blocks

        color = "yellow" if repeat_pct > self._threshold else "dim"

        text = Text("新增 vs 重复\n")
        text.append("  ")
        text.append("█" * new_blocks, style="cyan")
        text.append("░" * repeat_blocks, style=color)
        text.append(f"\n  新增 {self._new_count}  重复 {self._repeat_count}")
        if repeat_pct > self._threshold:
            text.append(" ⚠ 趋于饱和", style="yellow")
        return text
