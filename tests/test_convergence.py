import sys
sys.path.insert(0, ".")

import pytest
from src.core.protocol import Criticism, Dimension, RoundOutput, Severity
from src.core.convergence import (
    ConvergenceConfig,
    ConvergenceDetector,
    ConvergenceSignal,
)


def _make_round(round_num: int, p0=0, p1=0, p2=0, p3=0,
                new_count=0, repeat_count=0, remaining=None) -> RoundOutput:
    criticisms = []
    for _ in range(p0):
        criticisms.append(Criticism(Severity.P0, Dimension.USER_VALUE, "x", is_new=True))
    for _ in range(p1):
        criticisms.append(Criticism(Severity.P1, Dimension.FEASIBILITY, "x", is_new=True))
    for _ in range(p2):
        criticisms.append(Criticism(Severity.P2, Dimension.MARKET_FIT, "x", is_new=False))
    for _ in range(p3):
        criticisms.append(Criticism(Severity.P3, Dimension.USER_EXPERIENCE, "x", is_new=False))

    covered = list(Dimension)
    if remaining:
        covered = [d for d in Dimension if d not in remaining]

    return RoundOutput(
        round_num=round_num,
        criticisms=criticisms,
        dimensions_covered=covered,
        dimensions_remaining=remaining or [],
    )


class TestConvergenceDetector:
    def test_insufficient_rounds(self):
        detector = ConvergenceDetector(ConvergenceConfig(min_rounds=3))
        detector.add_round(_make_round(1))
        state = detector.evaluate()
        assert state.signal == ConvergenceSignal.RED
        assert "轮次不足" in state.summary

    def test_full_convergence(self):
        detector = ConvergenceDetector(ConvergenceConfig(
            min_rounds=3,
            no_recent_p0_p1_rounds=2,
            repeat_ratio=0.6,
        ))
        # Round 1: has P0 and P1
        detector.add_round(_make_round(1, p0=2, p1=3, p2=1))
        # Round 2: fewer issues
        detector.add_round(_make_round(2, p1=1, p2=2, p3=1))
        # Round 3: only P2/P3
        detector.add_round(_make_round(3, p2=1, p3=2))
        # Round 4: only P2/P3
        detector.add_round(_make_round(4, p2=1, p3=2))
        # Round 5: only P3 (all repeat)
        detector.add_round(_make_round(5, p2=1, p3=1))

        state = detector.evaluate()
        assert state.signal == ConvergenceSignal.GREEN

    def test_yellow_when_still_blocking(self):
        detector = ConvergenceDetector(ConvergenceConfig(
            min_rounds=3,
            no_recent_p0_p1_rounds=1,
            repeat_ratio=0.6,
        ))
        detector.add_round(_make_round(1, p0=3, p1=2))
        detector.add_round(_make_round(2, p0=1, p1=3))
        detector.add_round(_make_round(3, p1=2, p2=1))

        state = detector.evaluate()
        assert state.signal in (ConvergenceSignal.RED, ConvergenceSignal.YELLOW)

    def test_severity_timeline(self):
        detector = ConvergenceDetector()
        detector.add_round(_make_round(1, p0=2, p1=1))
        detector.add_round(_make_round(2, p1=2, p2=1))
        detector.add_round(_make_round(3, p2=2, p3=1))

        timeline = detector.severity_timeline()
        assert timeline[Severity.P0] == [2, 0, 0]
        assert timeline[Severity.P1] == [1, 2, 0]
        assert timeline[Severity.P2] == [0, 1, 2]
        assert timeline[Severity.P3] == [0, 0, 1]
