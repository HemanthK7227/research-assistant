"""Shared logging setup. Human-facing output goes through rich (in main.py);
this logger is for diagnostics — what the agent is doing, retries, errors."""
import logging


def setup_logging(level: int = logging.INFO) -> logging.Logger:
    logging.basicConfig(
        level=level,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%H:%M:%S",
    )
    return logging.getLogger("research_assistant")
