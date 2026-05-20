import sys
import pytest
sys.path.insert(0, ".")

from src.core.protocol import Severity, Dimension, OutputType, Criticism, RoundOutput


class TestSeverity:
    def test_blocks_progress(self):
        assert Severity.P0.blocks_progress is True
        assert Severity.P1.blocks_progress is True
        assert Severity.P2.blocks_progress is False
        assert Severity.P3.blocks_progress is False

    def test_labels(self):
        assert Severity.P0.label == "方向问题"
        assert Severity.P3.label == "细节优化"


class TestDimension:
    def test_all_dimensions_exist(self):
        dims = list(Dimension)
        assert len(dims) == 6


class TestOutputType:
    def test_blocked_extensions(self):
        blocked = OutputType.blocked_extensions()
        assert ".py" in blocked
        assert ".ts" in blocked
        assert ".go" in blocked

    def test_allowed_formats(self):
        allowed = OutputType.allowed_formats()
        assert ".md" in allowed
        assert ".json" in allowed


class TestRoundOutput:
    def test_blocking_count(self):
        r = RoundOutput(
            round_num=1,
            criticisms=[
                Criticism(Severity.P0, Dimension.USER_VALUE, "bad"),
                Criticism(Severity.P1, Dimension.FEASIBILITY, "risky"),
                Criticism(Severity.P2, Dimension.USER_EXPERIENCE, "meh"),
            ],
        )
        assert r.blocking_count == 2

    def test_repeat_ratio(self):
        r = RoundOutput(
            round_num=1,
            criticisms=[
                Criticism(Severity.P0, Dimension.USER_VALUE, "a", is_new=True),
                Criticism(Severity.P1, Dimension.BUSINESS_IMPACT, "b", is_new=False),
                Criticism(Severity.P2, Dimension.MARKET_FIT, "c", is_new=False),
            ],
        )
        assert r.repeat_ratio == pytest.approx(2 / 3)

    def test_empty_criticisms(self):
        r = RoundOutput(round_num=1)
        assert r.repeat_ratio == 0.0
        assert r.blocking_count == 0
