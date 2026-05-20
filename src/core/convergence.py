from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Callable

from .protocol import Dimension, RoundOutput, Severity


class ConvergenceSignal(Enum):
    RED = "red"
    YELLOW = "yellow"
    GREEN = "green"


@dataclass
class ConvergenceState:
    signal: ConvergenceSignal = ConvergenceSignal.RED
    no_recent_blocking: bool = False
    severity_downtrend: bool = False
    high_repeat_ratio: bool = False
    all_dimensions_covered: bool = False
    summary: str = ""

    @property
    def is_terminated(self) -> bool:
        return self.signal == ConvergenceSignal.GREEN


@dataclass
class ConvergenceConfig:
    no_recent_p0_p1_rounds: int = 2
    repeat_ratio: float = 0.6
    all_dimensions_covered: bool = True
    min_rounds: int = 3
    trend_window: int = 3


class ConvergenceDetector:
    def __init__(self, config: ConvergenceConfig | None = None):
        self.config = config or ConvergenceConfig()
        self._history: list[RoundOutput] = []

    def add_round(self, output: RoundOutput) -> None:
        self._history.append(output)

    def evaluate(self) -> ConvergenceState:
        if len(self._history) < self.config.min_rounds:
            return ConvergenceState(
                signal=ConvergenceSignal.RED,
                summary=f"讨论轮次不足 (当前 {len(self._history)}，至少需要 {self.config.min_rounds})",
            )

        no_blocking = self._check_no_recent_blocking()
        downtrend = self._check_severity_downtrend()
        high_repeat = self._check_repeat_ratio()
        all_covered = self._check_dimensions_covered()

        conditions_met = sum([no_blocking, downtrend, high_repeat, all_covered])

        if no_blocking and downtrend and high_repeat and all_covered:
            signal = ConvergenceSignal.GREEN
            summary = "所有收敛条件已满足"
        elif conditions_met >= 3:
            signal = ConvergenceSignal.YELLOW
            missing = []
            if not no_blocking:
                missing.append("仍有新增 P0/P1 问题")
            if not downtrend:
                missing.append("严重度下降趋势不明显")
            if not high_repeat:
                missing.append("新增问题占比偏高")
            if not all_covered:
                missing.append("部分维度未覆盖")
            summary = "接近收敛，" + "；".join(missing)
        else:
            signal = ConvergenceSignal.RED
            summary = "讨论尚未充分收敛"

        return ConvergenceState(
            signal=signal,
            no_recent_blocking=no_blocking,
            severity_downtrend=downtrend,
            high_repeat_ratio=high_repeat,
            all_dimensions_covered=all_covered,
            summary=summary,
        )

    def _check_no_recent_blocking(self) -> bool:
        n = self.config.no_recent_p0_p1_rounds
        if len(self._history) < n:
            return False
        recent = self._history[-n:]
        return all(r.blocking_count == 0 for r in recent)

    def _check_severity_downtrend(self) -> bool:
        window = min(self.config.trend_window, len(self._history))
        recent = self._history[-window:]
        if len(recent) < 2:
            return False

        def _severity_score(r: RoundOutput) -> int:
            counts = r.severity_counts()
            return (
                counts[Severity.P0] * 8
                + counts[Severity.P1] * 4
                + counts[Severity.P2] * 2
                + counts[Severity.P3] * 1
            )

        scores = [_severity_score(r) for r in recent]
        return all(scores[i] >= scores[i + 1] for i in range(len(scores) - 1))

    def _check_repeat_ratio(self) -> bool:
        recent = self._history[-1]
        return recent.repeat_ratio > self.config.repeat_ratio

    def _check_dimensions_covered(self) -> bool:
        if not self.config.all_dimensions_covered:
            return True
        recent = self._history[-1]
        return len(recent.dimensions_remaining) == 0

    def severity_timeline(self) -> dict[Severity, list[int]]:
        timeline: dict[Severity, list[int]] = {s: [] for s in Severity}
        for r in self._history:
            counts = r.severity_counts()
            for s in Severity:
                timeline[s].append(counts[s])
        return timeline

    @property
    def round_count(self) -> int:
        return len(self._history)
