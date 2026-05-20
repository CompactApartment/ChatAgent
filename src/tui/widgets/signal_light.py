from __future__ import annotations

from rich.text import Text
from textual.widget import Widget


class ConvergenceSignalLight(Widget):
    DEFAULT_CSS = """
    ConvergenceSignalLight {
        width: 100%;
        height: 3;
        padding: 0 1;
    }
    """

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._signal = "red"
        self._summary = ""

    def update(self, signal: str, summary: str) -> None:
        self._signal = signal
        self._summary = summary
        self.refresh()

    def render(self) -> Text:
        lights = {"green": "●", "yellow": "◐", "red": "○"}
        colors = {"green": "green", "yellow": "yellow", "red": "red"}
        labels = {"green": "已达到收敛标准", "yellow": "接近收敛", "red": "讨论中"}

        icon = lights.get(self._signal, "○")
        color = colors.get(self._signal, "dim")
        label = labels.get(self._signal, self._signal)

        text = Text("收敛状态\n", style="bold")
        text.append(f"  {icon} ", style=color)
        text.append(label, style=color + " bold")
        if self._summary:
            text.append(f"\n  {self._summary}", style="dim")
        return text
