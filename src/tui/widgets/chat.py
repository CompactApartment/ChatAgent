from __future__ import annotations

from rich.markdown import Markdown
from rich.panel import Panel
from rich.text import Text
from textual.widgets import Static
from textual.widget import Widget


class ChatMessage(Widget):
    DEFAULT_CSS = """
    ChatMessage {
        width: 100%;
        padding: 0 1;
    }
    ChatMessage.user {
        border-left: solid green;
    }
    ChatMessage.agent {
        border-left: solid cyan;
    }
    """

    def __init__(self, role: str, content: str, **kwargs):
        super().__init__(**kwargs)
        self.role = role
        self.content = content
        if role == "user":
            self.add_class("user")
        else:
            self.add_class("agent")

    def render(self) -> Panel:
        label = "User" if self.role == "user" else "Agent"
        style = "green" if self.role == "user" else "cyan"
        md = Markdown(self.content)
        return Panel(
            md,
            title=f"[{style} bold]{label}[/]",
            border_style=style,
        )


class ChatStream(Widget):
    DEFAULT_CSS = """
    ChatStream {
        width: 100%;
        height: 100%;
        overflow-y: auto;
    }
    """

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._messages: list[dict] = []

    def add_message(self, role: str, content: str) -> None:
        self._messages.append({"role": role, "content": content})
        self.refresh()

    def clear(self) -> None:
        self._messages.clear()
        self.refresh()

    def render(self) -> str:
        lines = []
        for msg in self._messages:
            role = msg["role"]
            prefix = "[green bold]User:[/]" if role == "user" else "[cyan bold]Agent:[/]"
            lines.append(prefix)
            content = msg["content"]
            for line in content.split("\n"):
                lines.append(f"  {line}")
            lines.append("")
        return "\n".join(lines)
