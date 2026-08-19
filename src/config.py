"""Centralized, validated configuration. Fail fast with a clear error at
startup rather than a confusing traceback three calls deep."""
import os
from dataclasses import dataclass


class ConfigError(RuntimeError):
    """Raised when required configuration is missing or invalid."""


@dataclass(frozen=True)
class Config:
    openai_api_key: str
    tavily_api_key: str
    openai_model: str = "gpt-4o-mini"
    max_tool_rounds: int = 8

    @classmethod
    def load(cls) -> "Config":
        missing = [
            var for var in ("OPENAI_API_KEY", "TAVILY_API_KEY")
            if not os.environ.get(var)
        ]
        if missing:
            raise ConfigError(
                f"Missing required environment variable(s): {', '.join(missing)}. "
                "Copy .env.example to .env and fill them in."
            )
        return cls(
            openai_api_key=os.environ["OPENAI_API_KEY"],
            tavily_api_key=os.environ["TAVILY_API_KEY"],
            openai_model=os.environ.get("OPENAI_MODEL", "gpt-4o-mini"),
            max_tool_rounds=int(os.environ.get("MAX_TOOL_ROUNDS", "8")),
        )
