from __future__ import annotations

import os
from dataclasses import dataclass, field
from enum import Enum


class PolicyDecision(Enum):
    ALLOW = "allow"
    DENY = "deny"


@dataclass
class ToolPolicy:
    read: bool = True
    write_md: bool = True
    write_yaml: bool = True
    write_json: bool = True
    write_code: bool = False
    shell: bool = False
    spawn_agent: bool = False

    _allowed_extensions: set[str] = field(default_factory=lambda: {".md", ".yaml", ".yml", ".json"})
    _blocked_extensions: set[str] = field(default_factory=lambda: {
        ".py", ".ts", ".tsx", ".js", ".jsx", ".go", ".rs", ".java",
        ".c", ".cpp", ".h", ".hpp", ".rb", ".php", ".swift", ".kt",
        ".scala", ".sh", ".bash", ".zsh", ".fish", ".sql", ".r",
        ".cs", ".fs", ".fsx", ".ps1", ".lua",
    })

    def check_file_write(self, path: str) -> PolicyDecision:
        if not self.write_code:
            ext = os.path.splitext(path)[1].lower()
            if ext in self._blocked_extensions:
                return PolicyDecision.DENY
        return PolicyDecision.ALLOW

    def check_shell(self) -> PolicyDecision:
        return PolicyDecision.ALLOW if self.shell else PolicyDecision.DENY

    def check_spawn_agent(self) -> PolicyDecision:
        return PolicyDecision.ALLOW if self.spawn_agent else PolicyDecision.DENY

    def tighten(self, other: ToolPolicy) -> ToolPolicy:
        return ToolPolicy(
            read=self.read and other.read,
            write_md=self.write_md and other.write_md,
            write_yaml=self.write_yaml and other.write_yaml,
            write_json=self.write_json and other.write_json,
            write_code=self.write_code and other.write_code,
            shell=self.shell and other.shell,
            spawn_agent=self.spawn_agent and other.spawn_agent,
        )

    def to_dict(self) -> dict:
        return {
            "read": self.read,
            "write_md": self.write_md,
            "write_yaml": self.write_yaml,
            "write_json": self.write_json,
            "write_code": self.write_code,
            "shell": self.shell,
            "spawn_agent": self.spawn_agent,
        }

    @classmethod
    def from_dict(cls, data: dict) -> ToolPolicy:
        return cls(
            read=data.get("read", True),
            write_md=data.get("write_md", True),
            write_yaml=data.get("write_yaml", True),
            write_json=data.get("write_json", True),
            write_code=data.get("write_code", False),
            shell=data.get("shell", False),
            spawn_agent=data.get("spawn_agent", False),
        )
