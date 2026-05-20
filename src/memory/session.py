from __future__ import annotations

import json
from typing import Optional

from ..core.protocol import RoundOutput


class SessionMemory:
    def __init__(self, max_rounds: int = 10):
        self.max_rounds = max_rounds
        self._rounds: list[RoundOutput] = []

    def add_round(self, output: RoundOutput) -> None:
        self._rounds.append(output)
        if len(self._rounds) > self.max_rounds:
            self._rounds = self._rounds[-self.max_rounds:]

    @property
    def last_round(self) -> Optional[RoundOutput]:
        return self._rounds[-1] if self._rounds else None

    def format_for_context(self) -> str:
        lines = []
        for r in self._rounds:
            lines.append(f"## Round {r.round_num}")
            for p in r.positives:
                lines.append(f"  + {p}")
            for c in r.criticisms:
                lines.append(f"  [{c.severity.value}] [{c.dimension.value}] {c.description}")
            lines.append("")
        return "\n".join(lines)

    def to_json(self) -> str:
        return json.dumps([r.to_dict() for r in self._rounds], ensure_ascii=False, indent=2)

    def clear(self) -> None:
        self._rounds.clear()

    def timeline_data(self) -> dict:
        data: dict = {"rounds": [], "p0": [], "p1": [], "p2": [], "p3": []}
        for r in self._rounds:
            data["rounds"].append(r.round_num)
            counts = r.severity_counts()
            from ..core.protocol import Severity
            data["p0"].append(counts[Severity.P0])
            data["p1"].append(counts[Severity.P1])
            data["p2"].append(counts[Severity.P2])
            data["p3"].append(counts[Severity.P3])
        return data
