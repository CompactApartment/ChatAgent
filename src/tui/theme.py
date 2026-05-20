from __future__ import annotations

from dataclasses import dataclass

from rich.style import Style
from rich.color import Color
from rich.theme import Theme as RichTheme


CHATAGENT_THEME = RichTheme({
    "p0": "bold red",
    "p1": "bold yellow",
    "p2": "blue",
    "p3": "dim italic",
    "user": "bold #7bf1a8",
    "agent": "bold #89b4fa",
    "system": "dim #a6adc8",
    "success": "bold #a6e3a1",
    "warning": "bold #f9e2af",
    "error": "bold #f38ba8",
    "muted": "dim #6c7086",
    "accent": "#cba6f7",
    "panel-border": "#45475a",
    "header-bg": "#1e1e2e",
    "chat-bg": "#11111b",
    "panel-bg": "#181825",
    "input-bg": "#1e1e2e",
    "divider": "#313244",
})

COLORS = {
    "bg": "#11111b",
    "surface": "#181825",
    "overlay": "#1e1e2e",
    "text": "#cdd6f4",
    "subtext": "#a6adc8",
    "red": "#f38ba8",
    "yellow": "#f9e2af",
    "green": "#a6e3a1",
    "blue": "#89b4fa",
    "purple": "#cba6f7",
    "teal": "#94e2d5",
    "border": "#45475a",
}


@dataclass
class Theme:
    p0: Style = Style(color=COLORS["red"], bold=True)
    p1: Style = Style(color=COLORS["yellow"], bold=True)
    p2: Style = Style(color=COLORS["blue"])
    p3: Style = Style(color="#6c7086", italic=True)
    user_msg: Style = Style(color=COLORS["green"], bold=True)
    agent_msg: Style = Style(color=COLORS["blue"], bold=True)
    system_msg: Style = Style(color=COLORS["subtext"])
    signal_green: Style = Style(color=COLORS["green"], bold=True)
    signal_yellow: Style = Style(color=COLORS["yellow"])
    signal_red: Style = Style(color=COLORS["red"])
    heatmap_cold: Color = Color.parse(COLORS["border"])
    heatmap_hot: Color = Color.parse(COLORS["red"])
    accent: Style = Style(color=COLORS["purple"])
    success: Style = Style(color=COLORS["green"])

    def severity_style(self, severity: str) -> Style:
        return getattr(self, severity.lower(), self.p3)


DEFAULT_THEME = Theme()
