from __future__ import annotations

import re
from dataclasses import dataclass, field
from enum import Enum

from ..core.protocol import OutputType


class ValidationResult(Enum):
    PASS = "pass"
    BLOCK = "block"
    WARN = "warn"


@dataclass
class ValidationMessage:
    result: ValidationResult
    reason: str = ""


@dataclass
class OutputValidator:
    code_patterns: list[str] = field(default_factory=lambda: [
        r"^```(python|typescript|javascript|go|rust|java|cpp|csharp|bash|sh|sql|swift|kotlin)",
        r"^```\s*$",
        r"<script\b",
        r"import\s+\{.*\}\s+from\s+['\"]",
        r"from\s+\S+\s+import\s+",
        r"func\s+\w+\s*\(.*\)\s*\{",
        r"def\s+\w+\s*\(.*\):\s*$",
        r"class\s+\w+.*:\s*$",
    ])
    allowed_line_references: str = r"(src/|lib/|\.(py|ts|go|rs):\d+)"

    def validate(self, text: str, output_type: OutputType) -> ValidationMessage:
        if output_type in (OutputType.ANALYSIS, OutputType.VIZ_DATA):
            return self._validate_structured(text)
        elif output_type in (OutputType.DESIGN_DOC, OutputType.SUMMARY, OutputType.COMPARISON):
            return self._validate_document(text)
        return ValidationMessage(ValidationResult.BLOCK, f"未知输出类型: {output_type}")

    def _validate_structured(self, text: str) -> ValidationMessage:
        for pattern in self.code_patterns:
            if re.search(pattern, text, re.MULTILINE):
                return ValidationMessage(
                    ValidationResult.BLOCK,
                    f"结构化输出中检测到代码块 (匹配: {pattern})",
                )
        return ValidationMessage(ValidationResult.PASS)

    def _validate_document(self, text: str) -> ValidationMessage:
        code_blocks = re.findall(r"^```(\w*)", text, re.MULTILINE)
        if code_blocks:
            non_ref = [lang for lang in code_blocks if lang and lang not in ("yaml", "json")]
            if non_ref:
                return ValidationMessage(
                    ValidationResult.WARN,
                    f"文档中包含非配置格式的代码块: {non_ref}",
                )
        for pattern in self.code_patterns:
            if re.search(pattern, text, re.MULTILINE):
                return ValidationMessage(
                    ValidationResult.WARN,
                    f"文档中检测到代码模式 (匹配: {pattern})",
                )
        return ValidationMessage(ValidationResult.PASS)
