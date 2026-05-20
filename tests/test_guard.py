import sys
sys.path.insert(0, ".")

from src.guard.tool_policy import ToolPolicy, PolicyDecision
from src.guard.output_validator import OutputValidator, ValidationResult
from src.core.protocol import OutputType


class TestToolPolicy:
    def test_blocks_code_files(self):
        policy = ToolPolicy()
        assert policy.check_file_write("main.py") == PolicyDecision.DENY
        assert policy.check_file_write("index.ts") == PolicyDecision.DENY
        assert policy.check_file_write("lib.go") == PolicyDecision.DENY

    def test_allows_doc_files(self):
        policy = ToolPolicy()
        assert policy.check_file_write("design.md") == PolicyDecision.ALLOW
        assert policy.check_file_write("config.yaml") == PolicyDecision.ALLOW
        assert policy.check_file_write("data.json") == PolicyDecision.ALLOW

    def test_blocks_shell(self):
        policy = ToolPolicy()
        assert policy.check_shell() == PolicyDecision.DENY

    def test_blocks_spawn_agent(self):
        policy = ToolPolicy()
        assert policy.check_spawn_agent() == PolicyDecision.DENY

    def test_tighten_only_restricts(self):
        p1 = ToolPolicy(write_md=True, write_code=False)
        p2 = ToolPolicy(write_md=False, write_code=True)
        p3 = p1.tighten(p2)
        assert p3.write_md is False
        assert p3.write_code is False


class TestOutputValidator:
    def test_pass_clean_analysis(self):
        v = OutputValidator()
        result = v.validate('{"criticisms": []}', OutputType.ANALYSIS)
        assert result.result == ValidationResult.PASS

    def test_block_code_in_analysis(self):
        v = OutputValidator()
        result = v.validate("```python\nprint(1)\n```", OutputType.ANALYSIS)
        assert result.result == ValidationResult.BLOCK

    def test_warn_code_in_document(self):
        v = OutputValidator()
        result = v.validate("```python\nprint(1)\n```", OutputType.DESIGN_DOC)
        assert result.result == ValidationResult.WARN
