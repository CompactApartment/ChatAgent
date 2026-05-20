from __future__ import annotations

from textual.app import ComposeResult
from textual.screen import ModalScreen
from textual.widgets import Static, Button


class ConvergenceDialog(ModalScreen[str]):
    DEFAULT_CSS = """
    ConvergenceDialog {
        align: center middle;
    }
    #dialog-box {
        width: 50;
        height: auto;
        border: solid green;
        background: #1a1a2e;
        padding: 1 2;
    }
    """

    BINDINGS = [
        ("escape", "cancel", "取消"),
    ]

    def __init__(self, signal: str, summary: str, round_count: int):
        super().__init__()
        self._signal = signal
        self._summary = summary
        self._round_count = round_count

    def compose(self) -> ComposeResult:
        yield Static(f"讨论收敛 — Round {self._round_count}\n\n{self._summary}\n", id="dialog-box")
        yield Button("接受并产出文档", id="accept", variant="success")
        yield Button("继续讨论一轮", id="continue", variant="default")
        yield Button("调整严重度评估", id="adjust", variant="warning")
        yield Button("取消", id="cancel", variant="primary")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id:
            self.dismiss(event.button.id)

    def action_cancel(self) -> None:
        self.dismiss("cancel")
