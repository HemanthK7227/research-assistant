"""CLI entrypoint for the AI Research Assistant.

Usage:
    python main.py "What are the tradeoffs of vector databases vs. graph databases?"
    python main.py --max-rounds 5 "narrower topic"
"""
import argparse
import logging
import sys

from dotenv import load_dotenv
from rich.console import Console
from rich.markdown import Markdown

from src.agent import AgentError, ResearchAgent
from src.config import Config, ConfigError
from src.logging_config import setup_logging
from src.report import save_report

console = Console()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="AI Research Assistant")
    parser.add_argument("topic", nargs="+", help="Research topic")
    parser.add_argument(
        "--max-rounds", type=int, default=None,
        help="Max tool-call rounds before giving up (default: from config, 8)",
    )
    parser.add_argument(
        "--quiet", action="store_true", help="Suppress info-level logging",
    )
    return parser.parse_args()


def main() -> int:
    load_dotenv()
    args = parse_args()
    setup_logging(level=logging.WARNING if args.quiet else logging.INFO)

    try:
        config = Config.load()
    except ConfigError as exc:
        console.print(f"[bold red]Configuration error:[/bold red] {exc}")
        return 1

    if args.max_rounds:
        config = Config(**{**config.__dict__, "max_tool_rounds": args.max_rounds})

    topic = " ".join(args.topic)
    console.print(f"[bold cyan]Researching:[/bold cyan] {topic}\n")

    agent = ResearchAgent(config=config)
    try:
        result = agent.run(topic)
    except AgentError as exc:
        console.print(f"[bold red]Agent error:[/bold red] {exc}")
        return 1
    except Exception as exc:  # noqa: BLE001 — intentional: outermost CLI boundary,
        # surfaces any unexpected error cleanly instead of a raw traceback
        console.print(f"[bold red]Unexpected error:[/bold red] {exc}")
        return 1

    console.print(Markdown(result["report"]))
    path = save_report(result["title"], result["report"])
    console.print(f"\n[green]Saved report to {path}[/green]")
    return 0


if __name__ == "__main__":
    sys.exit(main())
