from __future__ import annotations

import json
import os
import uuid
from typing import Optional, Callable

from .protocol import (
    BrainstormOption,
    Criticism,
    Dimension,
    DiscussionOutput,
    RoundOutput,
    Severity,
)
from .convergence import ConvergenceConfig, ConvergenceDetector, ConvergenceSignal
from ..agent.llm_client import LLMClient
from ..agent.prompts import (
    SYSTEM_PROMPT,
    BRAINSTORM_PROMPT,
    build_round_prompt,
    build_brainstorm_prompt,
    build_document_prompt,
)
from ..memory.session import SessionMemory
from ..memory.store import LongTermStore

MAX_CONTEXT_CHARS = 6000


class DiscussionAgent:
    def __init__(
        self,
        llm_client: LLMClient,
        convergence_config: ConvergenceConfig | None = None,
        memory_path: str = "~/.chatagent/memory/",
        output_dir: str = "./output",
    ):
        self.llm = llm_client
        self.detector = ConvergenceDetector(convergence_config)
        self.session = SessionMemory()
        self.store = LongTermStore(memory_path)
        self.output_dir = os.path.expanduser(output_dir)
        self._topic = ""
        self._task_id = ""
        self._context = ""
        self._full_context = ""

    # ── context loading ──────────────────

    def load_input_files(self, paths: list[str]) -> str:
        parts = []
        total_chars = 0
        for p in paths:
            if not os.path.exists(p):
                continue
            try:
                with open(p, encoding="utf-8") as f:
                    content = f.read()
            except Exception:
                continue
            total_chars += len(content)
            label = os.path.basename(p)
            parts.append(f"--- {label} ---\n{content}")
        self._full_context = "\n\n".join(parts)
        self._context = self._prepare_context(self._full_context, total_chars)
        return self._context

    def set_context(self, text: str) -> None:
        self._full_context = text
        self._context = self._prepare_context(text, len(text))

    def _prepare_context(self, full_text: str, total_chars: int) -> str:
        if total_chars <= MAX_CONTEXT_CHARS:
            return full_text
        # keep first + last portion for large inputs, note truncation
        half = MAX_CONTEXT_CHARS // 2
        return (
            full_text[:half]
            + f"\n\n... (原文共 {total_chars} 字符，已截断中间部分，完整内容已保存) ...\n\n"
            + full_text[-half:]
        )

    @property
    def context(self) -> str:
        return self._context

    # ── agent methods ────────────────────

    def start(self, topic: str, on_token: Callable[[str], None] | None = None) -> RoundOutput:
        self._topic = topic
        self._task_id = str(uuid.uuid4())[:8]
        self.session.clear()
        self.detector = ConvergenceDetector(self.detector.config)

        ctx = self._context or topic
        system_prompt = SYSTEM_PROMPT.format(context=ctx)
        user_prompt = build_round_prompt(
            topic=topic, round_num=1, task_description=topic,
            context=self._context,
        )
        response = self._call_llm(system_prompt, user_prompt, on_token)
        output = self._parse_round_output(response, round_num=1)
        self._record_round(output)
        return output

    def brainstorm(
        self, topic: str = "", num_options: int = 3,
        on_token: Callable[[str], None] | None = None,
    ) -> list[BrainstormOption]:
        t = topic or self._topic
        sp = BRAINSTORM_PROMPT.format(topic=t, num_options=num_options, context=self._context)
        up = build_brainstorm_prompt(t, num_options, self._context)
        response = self._call_llm(sp, up, on_token)
        try:
            data = json.loads(response)
            return [
                BrainstormOption(
                    index=opt.get("index", i + 1),
                    title=opt.get("title", ""),
                    description=opt.get("description", ""),
                    pros=opt.get("pros", []),
                    cons=opt.get("cons", []),
                )
                for i, opt in enumerate(data.get("options", []))
            ]
        except (json.JSONDecodeError, KeyError):
            return [BrainstormOption(index=1, title="解析失败", description=response[:200])]

    def next_round(
        self, user_response: str,
        severity_adjustments: dict[int, Severity] | None = None,
        on_token: Callable[[str], None] | None = None,
    ) -> RoundOutput:
        round_num = self.detector.round_count + 1
        if severity_adjustments:
            last = self.session.last_round
            if last:
                for idx, new_severity in severity_adjustments.items():
                    if 0 <= idx < len(last.criticisms):
                        last.criticisms[idx].severity = new_severity
                self.detector._history[-1] = last

        previous_rounds = self.session.format_for_context()
        system_prompt = SYSTEM_PROMPT.format(context=self._context)
        user_prompt = build_round_prompt(
            topic=self._topic, round_num=round_num,
            task_description=self._topic,
            previous_rounds=previous_rounds, user_feedback=user_response,
            context=self._context,
        )
        response = self._call_llm(system_prompt, user_prompt, on_token)
        output = self._parse_round_output(response, round_num=round_num)
        self._record_round(output)
        return output

    def evaluate_convergence(self):
        return self.detector.evaluate()

    def produce_document(
        self, output_path: str | None = None,
        on_token: Callable[[str], None] | None = None,
    ) -> DiscussionOutput:
        state = self.detector.evaluate()
        all_rounds = self.session.format_for_context()
        system_prompt = SYSTEM_PROMPT.format(context=self._context)
        user_prompt = build_document_prompt(
            topic=self._topic, rounds=all_rounds,
            convergence_state=state, context=self._context,
        )
        response = self._call_llm(system_prompt, user_prompt, on_token)
        doc = self._parse_document_output(response)
        self.store.save(self._task_id, doc.to_dict())

        path = output_path or os.path.join(
            self.output_dir,
            f"{self._safe_filename(self._topic)}_{self._task_id}.md",
        )
        doc.output_document = self._write_markdown(doc, path)
        return doc

    # ── internal ─────────────────────────

    def _call_llm(self, system_prompt: str, user_message: str,
                  on_token: Callable[[str], None] | None = None) -> str:
        if on_token is None:
            return self.llm.chat(system_prompt, user_message)
        full = []
        for token in self.llm.chat_stream(system_prompt, user_message):
            full.append(token)
            on_token(token)
        return "".join(full)

    def _safe_filename(self, name: str) -> str:
        safe = "".join(c if c.isalnum() or c in "._- " else "_" for c in name)
        return safe.strip().replace(" ", "_")[:60]

    def _write_markdown(self, doc: DiscussionOutput, path: str) -> str:
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        lines = [
            f"# {doc.topic}", "",
            f"> 讨论轮次: {doc.iteration_count}  |  收敛信号: {doc.convergence_signal}",
            "", "## 最终方案", "", f"**{doc.confirmed_direction}**",
            "", "### 选择理由", "", doc.rationale, "",
        ]
        if doc.constraints:
            lines.extend(["### 约束条件", ""] + [f"- {c}" for c in doc.constraints] + [""])
        if doc.rejected_alternatives:
            lines.append("### 已排除方案"); lines.append("")
            for alt in doc.rejected_alternatives:
                for k, v in alt.items():
                    lines.append(f"- **{k}**: {v}")
            lines.append("")
        if doc.open_questions:
            lines.extend(["### 待定问题", ""] + [f"- {q}" for q in doc.open_questions] + [""])
        lines.extend(["---", "", "### 讨论过程"])
        for r in self.session._rounds:
            lines.append(f"\n**Round {r.round_num}**")
            for c in r.criticisms:
                lines.append(f"- [{c.severity.value}] [{c.dimension.value}] {c.description}")

        content = "\n".join(lines)
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)
        return path

    def _record_round(self, output: RoundOutput) -> None:
        self.detector.add_round(output)
        self.session.add_round(output)

    def _parse_round_output(self, raw: str, round_num: int) -> RoundOutput:
        return _parse_md_round(raw, round_num, self._topic)

    def _parse_document_output(self, raw: str) -> DiscussionOutput:
        first_line = raw.strip().split("\n")[0] if raw.strip() else ""
        title = first_line.replace("#", "").strip() or self._topic
        return DiscussionOutput(
            task_id=self._task_id, topic=title,
            confirmed_direction=title, rationale=raw[:500],
            iteration_count=self.detector.round_count,
            convergence_signal=self.detector.evaluate().signal.value,
        )


# ── markdown parser ──────────────────

import re

_DIM_MAP = {
    "用户价值": Dimension.USER_VALUE,
    "可行性": Dimension.FEASIBILITY,
    "业务影响": Dimension.BUSINESS_IMPACT,
    "市场匹配": Dimension.MARKET_FIT,
    "用户体验": Dimension.USER_EXPERIENCE,
    "干系人平衡": Dimension.STAKEHOLDER,
    "干系人": Dimension.STAKEHOLDER,
}


def _parse_md_round(raw: str, round_num: int, topic: str) -> RoundOutput:
    positives: list[str] = []
    criticisms: list[Criticism] = []
    covered: list[Dimension] = []
    remaining: list[Dimension] = []

    # Split into sections
    pos_section = ""
    crit_section = ""
    cov_section = ""

    # Find sections
    pos_match = re.search(r'##\s*肯定的方向\s*\n(.*?)(?=##\s*需要思考|$)', raw, re.DOTALL)
    crit_match = re.search(r'##\s*需要思考的问题\s*\n(.*?)(?=##\s*覆盖|$)', raw, re.DOTALL)
    cov_match = re.search(r'##\s*覆盖情况\s*\n(.*?)$', raw, re.DOTALL)

    if pos_match:
        pos_section = pos_match.group(1)
    if crit_match:
        crit_section = crit_match.group(1)
    if cov_match:
        cov_section = cov_match.group(1)

    # Parse positives
    for line in pos_section.split("\n"):
        line = line.strip()
        if line.startswith("- ") or line.startswith("* "):
            positives.append(line[2:].strip())

    # Parse criticisms
    # Pattern: ### [P0] [维度名] 标题\n描述\n→ suggestion
    crit_blocks = re.split(r'(?=###\s*\[P\d\])', crit_section)
    for block in crit_blocks:
        block = block.strip()
        if not block:
            continue
        sev_dim_title = re.match(r'###\s*\[(P\d)\]\s*\[([^\]]+)\]\s*(.+)', block)
        if not sev_dim_title:
            continue
        sev_str = sev_dim_title.group(1)
        dim_str = sev_dim_title.group(2).strip()
        title = sev_dim_title.group(3).strip()

        body = block[sev_dim_title.end():].strip()
        suggestion = None
        sug_match = re.search(r'→\s*(.+)', body)
        if sug_match:
            suggestion = sug_match.group(1).strip()
            body = body[:sug_match.start()].strip()

        description = f"{title}\n{body}".strip() if body else title

        try:
            severity = Severity(sev_str)
        except ValueError:
            severity = Severity.P2
        dimension = _DIM_MAP.get(dim_str, Dimension.USER_VALUE)

        criticisms.append(Criticism(
            severity=severity, dimension=dimension,
            description=description, suggestion=suggestion, is_new=True,
        ))

    # Parse coverage
    cov_done_match = re.search(r'已覆盖[：:]\s*(.+)', cov_section)
    cov_rem_match = re.search(r'待讨论[：:]\s*(.+)', cov_section)

    if cov_done_match:
        for name in re.split(r'[,，、\s]+', cov_done_match.group(1)):
            name = name.strip()
            if name and name in _DIM_MAP:
                covered.append(_DIM_MAP[name])
    if cov_rem_match:
        for name in re.split(r'[,，、\s]+', cov_rem_match.group(1)):
            name = name.strip()
            if name and name in _DIM_MAP:
                remaining.append(_DIM_MAP[name])

    if not criticisms:
        criticisms.append(Criticism(
            Severity.P2, Dimension.USER_VALUE, "Markdown 解析失败，无法提取批评条目", is_new=True,
        ))

    return RoundOutput(
        round_num=round_num, topic=topic,
        positives=positives, criticisms=criticisms,
        dimensions_covered=covered, dimensions_remaining=remaining,
    )
