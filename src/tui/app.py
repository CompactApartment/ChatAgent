from __future__ import annotations

import asyncio
import os

from textual.app import App, ComposeResult
from textual.widgets import Header, Footer, Input, Static
from textual.containers import Horizontal, Vertical, Container, ScrollableContainer
from textual.binding import Binding
from rich.markdown import Markdown

from .widgets.heatmap import SeverityHeatmap
from .widgets.progress_bar import RepeatRatioBar
from .widgets.coverage import DimensionCoverage
from .widgets.signal_light import ConvergenceSignalLight
from .widgets.converge_dialog import ConvergenceDialog
from ..core import (
    DiscussionAgent,
    ConvergenceSignal,
    RoundOutput,
    Severity,
    BrainstormOption,
)
from ..agent.llm_client import LLMClient


HELP_TEXT = """\
[bold #cba6f7]ChatAgent — 产品思考伙伴[/]

[bold]输入命令:[/]
  [bold]/brainstorm[/] 或 [bold]/b[/]    — 生成多个产品方向供选择
  [bold]/pick <编号>[/]              — 选定一个方向深入讨论
  [bold]/load <路径>[/]             — 加载参考资料（文档、需求等）
  [bold]/context[/]                 — 查看已加载的参考资料摘要
  [bold]/help[/] 或 [bold]/h[/]      — 显示帮助
  [bold]/doc[/]                     — 产出产品设计文档
  [bold]/quit[/] 或 [bold]/q[/]      — 退出

[bold]快捷键:[/]
  [bold]Ctrl+T[/] — 终止讨论    [bold]Ctrl+S[/] — 调整严重度
  [bold]Ctrl+D[/] — 产出文档    [bold]Ctrl+P[/] — 面板显隐
  [bold]Ctrl+H[/] — 帮助       [bold]Ctrl+Q[/] — 退出

[bold]讨论流程:[/]
  1. 输入产品话题开始讨论
  2. （可选）用 [bold]/load 文件路径[/] 加载参考资料
  3. 没方向时用 [bold]/brainstorm[/] 获取产品方向
  4. 选择方向后用 [bold]/pick <编号>[/] 进入深度讨论
  5. 收敛后可产出 PRD/产品设计文档
"""

WELCOME_TEXT = """\
[bold #cba6f7]ChatAgent — 产品思考伙伴[/]

我是你的虚拟产品经理 + 业务分析师。我可以帮你：
- 梳理业务目标和用户需求
- 生成和评估多个产品方向
- 挑战你的产品假设
- 产出结构化的产品设计文档

[bold]开始方式:[/]
1. 直接输入你的产品话题或方案
2. [bold]/load 文件路径[/] 加载参考资料再开始
3. [bold]/brainstorm[/] 让我提供产品方向供你选择
"""


class ChatAgentApp(App[str | None]):

    CSS = """
    Screen { background: #11111b; }
    Header { background: #1e1e2e; color: #cdd6f4; text-style: bold; }
    Footer { background: #1e1e2e; color: #6c7086; }

    #main-layout { width: 100%; height: 100%; }

    #chat-pane {
        width: 2fr; height: 100%;
        background: #11111b;
        border-right: heavy #313244;
    }
    #chat-header {
        dock: top; height: 3; padding: 0 2;
        background: #1e1e2e; border-bottom: solid #313244;
        content-align: left middle; color: #cdd6f4; text-style: bold;
    }
    #chat-scroll { height: 1fr; overflow-y: auto; padding: 0 2; }
    #chat-input-area {
        dock: bottom; height: auto; min-height: 3;
        background: #1e1e2e; border-top: solid #313244; padding: 1 2;
    }
    #chat-input {
        width: 100%; background: #313244; color: #cdd6f4;
        border: none; padding: 0 1;
    }
    #chat-input:focus { border: tall #89b4fa; }

    /* ── messages ─────────────────────── */
    .msg-system { padding: 1 0; margin: 1 0; color: #a6adc8; }
    .msg-user {
        padding: 1 2; margin: 1 0;
        border-left: thick #7bf1a8; background: #181825;
    }
    .msg-agent {
        padding: 1 2; margin: 1 0;
        border-left: thick #89b4fa; background: #181825;
    }
    .msg-thinking {
        padding: 1 2; margin: 1 0;
        border-left: thick #cba6f7; background: #181825;
        color: #cba6f7;
    }

    /* ── panel ────────────────────────── */
    #panel-pane {
        width: 1fr; height: 100%;
        background: #181825; border-left: solid #313244;
    }
    #panel-header {
        dock: top; height: 3; background: #1e1e2e;
        border-bottom: solid #313244;
        content-align: center middle; color: #cdd6f4; text-style: bold;
    }
    #panel-scroll { height: 1fr; overflow-y: auto; padding: 1 2; }
    """

    BINDINGS = [
        Binding("ctrl+t", "terminate", "终止"),
        Binding("ctrl+s", "adjust_severity", "调整严重度"),
        Binding("ctrl+d", "produce_document", "产出文档"),
        Binding("ctrl+p", "toggle_panel", "面板"),
        Binding("ctrl+h", "show_help", "帮助"),
        Binding("ctrl+q", "quit", "退出"),
    ]

    def __init__(self, llm_client: LLMClient, topic: str, output_dir: str = "./output",
                 input_files: list[str] | None = None):
        super().__init__()
        self.agent = DiscussionAgent(llm_client, output_dir=output_dir)
        self.topic = topic
        self._panel_visible = True
        self._brainstorm_options: list[BrainstormOption] = []
        self._input_files = input_files or []

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        with Horizontal(id="main-layout"):
            with Vertical(id="chat-pane"):
                yield Static(f"  {self.topic or '产品讨论'}", id="chat-header")
                yield ScrollableContainer(id="chat-scroll")
                with Container(id="chat-input-area"):
                    yield Input(
                        placeholder="输入你的想法，/brainstorm 获取方向，/help 帮助...",
                        id="chat-input",
                    )
            with Vertical(id="panel-pane"):
                yield Static("收敛面板", id="panel-header")
                yield ScrollableContainer(
                    SeverityHeatmap(), RepeatRatioBar(),
                    DimensionCoverage(), ConvergenceSignalLight(),
                    id="panel-scroll",
                )
        yield Footer()

    async def on_mount(self) -> None:
        self.query_one("#chat-input", Input).focus()

        # load input files if provided
        if self._input_files:
            self._add_msg("system", f"加载资料中 ({len(self._input_files)} 个文件)...")
            summary = self.agent.load_input_files(self._input_files)
            chars = len(self.agent._full_context)
            if chars > 6000:
                self._add_msg("system",
                    f"已加载资料 ({chars} 字符，超过限制已截断)。"
                    "核心要点已保留，完整内容存于记忆中。")
            else:
                self._add_msg("system", f"已加载资料 ({chars} 字符)。")

        self._add_msg("system", WELCOME_TEXT)

    # ── input handling ──────────────────

    async def on_input_submitted(self, event: Input.Submitted) -> None:
        text = event.value.strip()
        if not text:
            return
        event.input.clear()
        event.input.disabled = True

        cmd = text.lower()

        # ── commands ──
        if cmd in ("/help", "/h"):
            self._add_msg("system", HELP_TEXT)
            event.input.disabled = False; event.input.focus(); return

        if cmd in ("/brainstorm", "/b"):
            await self._do_streaming(
                lambda ot: self.agent.brainstorm(self.topic, on_token=ot),
                thinking="生成产品方向中",
                on_done=self._show_brainstorm,
            )
            event.input.disabled = False; event.input.focus(); return

        if self._brainstorm_options and cmd.startswith("/pick"):
            parts = text.split()
            if len(parts) >= 2:
                try:
                    idx = int(parts[1]) - 1
                    if 0 <= idx < len(self._brainstorm_options):
                        chosen = self._brainstorm_options[idx]
                        self._brainstorm_options = []
                        full_proposal = f"方向: {chosen.title}\n\n{chosen.description}\n\n优势: {', '.join(chosen.pros)}\n风险: {', '.join(chosen.cons)}"
                        self._add_msg("user", f"选择方向: {chosen.title}")
                        self._add_msg("system", f"已选定: [bold]{chosen.title}[/]\n{chosen.description}")
                        await self._do_streaming(
                            lambda ot: self.agent.start(f"{self.topic}\n\n{full_proposal}", on_token=ot),
                            thinking=f"分析方向: {chosen.title}",
                            on_done=self._show_round,
                        )
                        event.input.disabled = False; event.input.focus(); return
                except ValueError:
                    pass
            self._add_msg("system", "用法: /pick <编号>  例如 /pick 1")
            event.input.disabled = False; event.input.focus(); return

        if cmd.startswith("/load"):
            parts = text.split(maxsplit=1)
            if len(parts) >= 2:
                path = os.path.expanduser(parts[1])
                if os.path.exists(path):
                    summary = self.agent.load_input_files([path])
                    self._add_msg("system",
                        f"已加载: [bold]{path}[/]\n"
                        f"({len(self.agent._full_context)} 字符)")
                else:
                    self._add_msg("system", f"文件不存在: {path}")
            else:
                self._add_msg("system", "用法: /load <文件路径>")
            event.input.disabled = False; event.input.focus(); return

        if cmd == "/context":
            ctx = self.agent._full_context
            if ctx:
                self._add_msg("system", f"已加载资料 ({len(ctx)} 字符):\n\n{ctx[:2000]}...")
            else:
                self._add_msg("system", "尚未加载任何资料。使用 /load <路径> 加载。")
            event.input.disabled = False; event.input.focus(); return

        if cmd in ("/doc",):
            await self._do_streaming(
                lambda ot: self.agent.produce_document(on_token=ot),
                thinking="生成产品文档中",
                on_done=lambda doc: self._show_document(doc),
            )
            event.input.disabled = False; event.input.focus(); return

        if cmd in ("/quit", "/q"):
            self.exit(); return

        # ── normal discussion ──
        self._add_msg("user", text)
        if self.agent.detector.round_count == 0:
            await self._do_streaming(
                lambda ot: self.agent.start(text, on_token=ot),
                thinking="分析中",
                on_done=self._show_round,
            )
        else:
            await self._do_streaming(
                lambda ot: self.agent.next_round(text, on_token=ot),
                thinking=f"第 {self.agent.detector.round_count + 1} 轮分析中",
                on_done=self._show_round,
            )
        event.input.disabled = False
        event.input.focus()

    # ── streaming (hides raw JSON) ──────

    async def _do_streaming(self, agent_fn, thinking: str = "思考中", on_done=None) -> None:
        # create a live-updating message for streaming output
        stream_msg = self._add_think_msg("◎ ...")
        buffer = [""]

        def on_token(t: str):
            buffer[0] += t
            # throttle UI updates to every 8 tokens
            if len(buffer[0]) % 8 < len(t):
                self.call_from_thread(self._update_stream_msg, stream_msg, buffer[0])

        def run_in_thread():
            return agent_fn(on_token)

        result = await asyncio.to_thread(run_in_thread)
        # final render: remove streaming placeholder, show parsed result
        stream_msg.remove()
        if on_done:
            on_done(result)
        self._update_panel()
        self._check_convergence()

    def _update_stream_msg(self, msg, text):
        # show last 2000 chars to avoid performance issues
        short = text[-2000:] if len(text) > 2000 else text
        msg.update(short)
        self._scroll_bottom()

    def _add_think_msg(self, text: str) -> Static:
        msg = Static(text, classes="msg-thinking")
        self.query_one("#chat-scroll").mount(msg)
        self._scroll_bottom()
        return msg

    # ── result display ──────────────────

    def _show_brainstorm(self, options: list[BrainstormOption]) -> None:
        self._brainstorm_options = options
        lines = ["[bold #cba6f7]产品方向建议[/]\n"]
        for i, opt in enumerate(options, 1):
            pros = "、".join(opt.pros[:2]) if opt.pros else ""
            cons = "、".join(opt.cons[:2]) if opt.cons else ""
            lines.append(f"[bold #cba6f7]{i}.[/] [bold]{opt.title}[/]")
            lines.append(f"   {opt.description}")
            if pros:
                lines.append(f"   [green]优势[/]: {pros}")
            if cons:
                lines.append(f"   [yellow]风险[/]: {cons}")
            lines.append("")
        lines.append("输入 [bold]/pick <编号>[/] 选择方向深入讨论")
        self._add_msg("agent", "\n".join(lines))

    def _show_round(self, output: RoundOutput) -> None:
        self._add_round_msg(output)

    def _show_document(self, doc) -> None:
        self._add_msg("system",
            f"[bold #a6e3a1]产品设计文档已产出[/]\n\n"
            f"保存路径: [bold]{doc.output_document}[/]\n\n"
            f"{self._format_doc(doc)}"
        )

    def _check_convergence(self) -> None:
        state = self.agent.evaluate_convergence()
        if state.signal == ConvergenceSignal.GREEN:
            self.push_screen(
                ConvergenceDialog(state.signal.value, state.summary, self.agent.detector.round_count),
                self._on_dialog_result,
            )

    # ── message rendering ───────────────

    def _add_msg(self, role: str, content: str) -> Static:
        css = {"user": "msg-user", "agent": "msg-agent", "system": "msg-system"}.get(role, "msg-system")
        msg = Static(Markdown(content), classes=css)
        self.query_one("#chat-scroll").mount(msg)
        self._scroll_bottom()
        return msg

    def _add_round_msg(self, output: RoundOutput) -> None:
        lines = [f"[bold]Round {output.round_num} 分析[/]"]
        if output.positives:
            lines.append("\n[bold #a6e3a1]肯定的方向[/]")
            for p in output.positives:
                lines.append(f"  ✓ {p}")
        if output.criticisms:
            lines.append("\n[bold #f9e2af]需要思考的问题[/]")
            for c in output.criticisms:
                color = {"P0": "#f38ba8", "P1": "#f9e2af", "P2": "#89b4fa", "P3": "#6c7086"}.get(c.severity.value, "dim")
                dl = {
                    "user_value": "用户价值", "feasibility": "可行性",
                    "business_impact": "业务影响", "market_fit": "市场匹配",
                    "user_experience": "用户体验", "stakeholder": "干系人",
                }.get(c.dimension.value, c.dimension.value)
                tag = "[bold #cba6f7]新[/]" if c.is_new else "[dim]复[/]"
                lines.append(f"  {tag} [{color}][{c.severity.value} {dl}][/] {c.description}")
                if c.suggestion:
                    lines.append(f"     [dim]→ {c.suggestion}[/]")
        self._add_msg("agent", "\n".join(lines))

    def _scroll_bottom(self) -> None:
        self.query_one("#chat-scroll").scroll_end(animate=False)

    # ── panel ────────────────────────────

    def _update_panel(self) -> None:
        if self.agent.detector.round_count == 0:
            return
        state = self.agent.evaluate_convergence()
        timeline = self.agent.detector.severity_timeline()
        last = self.agent.session.last_round
        rounds = list(range(1, self.agent.detector.round_count + 1))

        self.query_one(SeverityHeatmap).update(
            timeline[Severity.P0], timeline[Severity.P1],
            timeline[Severity.P2], timeline[Severity.P3], rounds,
        )
        if last:
            self.query_one(RepeatRatioBar).update(
                last.new_criticism_count, last.repeated_criticism_count,
            )
            self.query_one(DimensionCoverage).update(
                [d.value for d in last.dimensions_covered],
                [d.value for d in last.dimensions_remaining],
            )
        self.query_one(ConvergenceSignalLight).update(state.signal.value, state.summary)

    # ── convergence dialog ───────────────

    async def _on_dialog_result(self, result: str | None) -> None:
        if result == "accept":
            await self._do_streaming(
                lambda ot: self.agent.produce_document(on_token=ot),
                thinking="生成产品文档中",
                on_done=self._show_document,
            )
        elif result == "continue":
            self._add_msg("system", "继续讨论...请提出新的角度或顾虑。")
        elif result == "adjust":
            self._add_msg("system", "输入 '编号 新严重度' 调整，如 '1 P0'")

    # ── actions ──────────────────────────

    def action_terminate(self) -> None:
        state = self.agent.evaluate_convergence()
        self.push_screen(
            ConvergenceDialog(state.signal.value, state.summary, self.agent.detector.round_count),
            self._on_dialog_result,
        )

    def action_adjust_severity(self) -> None:
        last = self.agent.session.last_round
        if not last or not last.criticisms:
            self._add_msg("system", "没有可调整的批评条目。")
            return
        lines = ["[bold]调整严重度[/]\n输入 '编号 新严重度' (如 '1 P0'):"]
        for i, c in enumerate(last.criticisms):
            lines.append(f"  {i + 1}: [{c.severity.value}] {c.description[:60]}")
        self._add_msg("system", "\n".join(lines))

    def action_produce_document(self) -> None:
        asyncio.create_task(self._async_produce_doc())

    async def _async_produce_doc(self) -> None:
        await self._do_streaming(
            lambda ot: self.agent.produce_document(on_token=ot),
            thinking="生成产品文档中",
            on_done=self._show_document,
        )

    def action_toggle_panel(self) -> None:
        self._panel_visible = not self._panel_visible
        self.query_one("#panel-pane").display = self._panel_visible

    def action_show_help(self) -> None:
        self._add_msg("system", HELP_TEXT)

    @staticmethod
    def _format_doc(doc) -> str:
        lines = [
            f"## {doc.topic}",
            f"**方向**: {doc.confirmed_direction}",
            f"**理由**: {doc.rationale}",
        ]
        if doc.constraints:
            lines.append(f"**约束**: {', '.join(doc.constraints)}")
        if doc.rejected_alternatives:
            lines.append("**已排除**:")
            for alt in doc.rejected_alternatives:
                for k, v in alt.items():
                    lines.append(f"  - {k}: {v}")
        if doc.open_questions:
            lines.append(f"**待定**: {', '.join(doc.open_questions)}")
        return "\n".join(lines)


def run_app(llm_client: LLMClient, topic: str, output_dir: str = "./output",
            input_files: list[str] | None = None) -> None:
    app = ChatAgentApp(llm_client, topic, output_dir=output_dir, input_files=input_files)
    app.run()
