from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path


def load_config(config_path: str | None = None) -> dict:
    import yaml

    paths = [
        config_path,
        os.path.join(os.getcwd(), "config", "default.yaml"),
        os.path.join(os.path.dirname(__file__), "..", "config", "default.yaml"),
    ]
    for p in paths:
        if p and os.path.exists(p):
            with open(p, encoding="utf-8") as f:
                return yaml.safe_load(f)

    return {}


def build_llm_client(config: dict, args: argparse.Namespace):
    from .agent.llm_client import LLMClient

    llm_cfg = config.get("llm", {})
    return LLMClient(
        provider=llm_cfg.get("provider", "anthropic"),
        model=args.model or llm_cfg.get("model"),
        api_key=llm_cfg.get("api_key"),
        base_url=llm_cfg.get("base_url"),
        max_tokens=args.max_tokens or llm_cfg.get("max_tokens", 4096),
        temperature=(
            args.temperature if args.temperature is not None
            else llm_cfg.get("temperature", 0.3)
        ),
        timeout=llm_cfg.get("timeout", 300.0),
    )


def main():
    parser = argparse.ArgumentParser(
        description="ChatAgent — 产品思考伙伴 (Product Thinking Partner)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  chatagent --topic "我们要做企业知识库产品"
  chatagent -t "SaaS 产品定价策略" -i requirements.md market_analysis.md
  chatagent -t "新功能优先级排序" -i backlog.md --model claude-opus-4-7
        """,
    )
    parser.add_argument("--topic", "-t", help="讨论话题（可选，可在 TUI 中输入）")
    parser.add_argument("--input", "-i", nargs="+", help="参考资料文件（文档、需求、分析报告等）")
    parser.add_argument("--config", "-c", help="配置文件路径")
    parser.add_argument("--model", "-m", help="LLM 模型名称")
    parser.add_argument("--max-tokens", type=int, help="最大 token 数")
    parser.add_argument("--temperature", type=float, help="LLM temperature")
    parser.add_argument("--no-tui", action="store_true", help="纯文本模式 (不使用 TUI)")
    parser.add_argument("--output", "-o", help="输出文档路径")

    args = parser.parse_args()
    config = load_config(args.config)
    llm_client = build_llm_client(config, args)

    output_dir = config.get("output_dir", "./output")
    memory_path = config.get("memory", {}).get("long_term", {}).get("storage_path", "~/.chatagent/memory/")
    input_files = args.input or []

    if args.no_tui:
        from .core.discussant import DiscussionAgent
        from .core.convergence import ConvergenceSignal

        agent = DiscussionAgent(llm_client, memory_path=memory_path, output_dir=output_dir)

        if input_files:
            agent.load_input_files(input_files)

        topic = args.topic or input("请输入讨论话题: ").strip()
        if not topic:
            print("需要提供讨论话题。"); sys.exit(1)

        print(f"\n{'='*60}")
        print(f"  ChatAgent — {topic}")
        print(f"{'='*60}\n")

        output = agent.start(args.topic)
        _print_round(output)

        while True:
            try:
                user_input = input("\n你的反馈 (输入 /quit 退出, /doc 产出文档): ").strip()
            except (EOFError, KeyboardInterrupt):
                break

            if not user_input:
                continue
            if user_input == "/quit":
                break
            if user_input == "/doc":
                doc = agent.produce_document(output_path=args.output)
                _print_document(doc)
                break

            output = agent.next_round(user_input)
            _print_round(output)

            state = agent.evaluate_convergence()
            if state.signal == ConvergenceSignal.GREEN:
                print(f"\n{state.summary}")
                ans = input("是否终止并产出文档? [Y/n/c(继续)]: ").strip().lower()
                if ans in ("", "y", "yes"):
                    doc = agent.produce_document(output_path=args.output)
                    _print_document(doc)
                    break
                elif ans == "c":
                    continue
    else:
        from .tui import run_app
        topic = args.topic or ""
        run_app(llm_client, topic, output_dir=output_dir, input_files=input_files)


def _print_round(output) -> None:
    from .core.protocol import RoundOutput
    print(f"\n--- Round {output.round_num} ---")
    if output.positives:
        print("\n方案优点:")
        for p in output.positives:
            print(f"  + {p}")
    if output.criticisms:
        print("\n批评意见:")
        for c in output.criticisms:
            print(f"  [{c.severity.value}] [{c.dimension.value}] {c.description}")
            if c.suggestion:
                print(f"    → {c.suggestion}")


def _print_document(doc) -> None:
    lines = [
        f"\n{'='*60}",
        f"  设计文档: {doc.topic}",
        f"{'='*60}",
        f"方向: {doc.confirmed_direction}",
        f"理由: {doc.rationale}",
    ]
    if doc.constraints:
        lines.append(f"约束: {', '.join(doc.constraints)}")
    if doc.open_questions:
        lines.append(f"待定: {', '.join(doc.open_questions)}")
    if doc.output_document:
        lines.append(f"保存路径: {doc.output_document}")
    lines.append(f"{'='*60}")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
