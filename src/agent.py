"""Core research agent loop: plan -> search -> read -> reflect -> report.

The agent uses OpenAI function calling so the model itself decides when to
search, when it has enough information, and when to write the final report.
"""
import json
import logging
from dataclasses import dataclass

from openai import APIError, OpenAI
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from .config import Config
from .page_reader import PageFetchError, PageReaderTool
from .web_search import WebSearchTool

logger = logging.getLogger("research_assistant.agent")

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "web_search",
            "description": "Search the web for information on a topic or sub-question.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Search query"},
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "fetch_page",
            "description": (
                "Fetch and read the full text of a specific URL — use this when a "
                "search result snippet doesn't have enough detail to answer confidently."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "url": {"type": "string", "description": "The URL to fetch, from a prior search result"},
                },
                "required": ["url"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "write_report",
            "description": (
                "Write the final research report once you have gathered enough "
                "evidence. Call this exactly once, at the end."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "title": {"type": "string"},
                    "markdown_report": {
                        "type": "string",
                        "description": (
                            "Full report in markdown, with inline citations like "
                            "[1], [2] that map to a numbered Sources section at the end."
                        ),
                    },
                },
                "required": ["title", "markdown_report"],
            },
        },
    },
]

SYSTEM_PROMPT = """You are a meticulous research assistant. Given a topic:
1. Break it into 2-4 sub-questions (plan).
2. Use the web_search tool to investigate each sub-question. Prefer several
   targeted searches over one broad search.
3. If a search result's snippet isn't detailed enough to cite confidently,
   use fetch_page on that result's URL to read the full article before
   relying on it.
4. Track every source you use (title + url) so you can cite it later.
5. Reflect after each round: what's missing? search or fetch again if needed.
6. When you have enough evidence (usually after 3-6 tool calls), call
   write_report with a well-structured markdown report that cites sources
   inline as [1], [2], etc., and ends with a numbered Sources list of
   (title, url) pairs.
Do not fabricate sources or facts. Only cite things you actually retrieved.
"""


class AgentError(RuntimeError):
    """Raised when the agent cannot produce a report."""


@dataclass
class ResearchAgent:
    config: Config
    verbose: bool = True

    def __post_init__(self):
        self.client = OpenAI(api_key=self.config.openai_api_key)
        self.search_tool = WebSearchTool(api_key=self.config.tavily_api_key)
        self.page_reader = PageReaderTool()

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=15),
        retry=retry_if_exception_type(APIError),
        reraise=True,
    )
    def _call_model(self, messages: list[dict]):
        return self.client.chat.completions.create(
            model=self.config.openai_model,
            messages=messages,
            tools=TOOLS,
            tool_choice="auto",
        )

    def run(self, topic: str) -> dict:
        if not topic or not topic.strip():
            raise ValueError("topic must be a non-empty string")

        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f"Research topic: {topic}"},
        ]

        for round_num in range(self.config.max_tool_rounds):
            response = self._call_model(messages)
            msg = response.choices[0].message
            messages.append(msg.model_dump(exclude_unset=True))

            if not msg.tool_calls:
                logger.debug("Model responded without a tool call; nudging.")
                messages.append(
                    {
                        "role": "user",
                        "content": "Please call write_report when ready, or keep researching.",
                    }
                )
                continue

            for call in msg.tool_calls:
                try:
                    args = json.loads(call.function.arguments or "{}")
                except json.JSONDecodeError as exc:
                    logger.error("Model returned malformed tool arguments: %s", exc)
                    messages.append(
                        {
                            "role": "tool",
                            "tool_call_id": call.id,
                            "content": json.dumps({"error": "malformed arguments, please retry"}),
                        }
                    )
                    continue

                if call.function.name == "web_search":
                    logger.info("[round %d] searching: %s", round_num + 1, args.get("query"))
                    try:
                        results = self.search_tool.search(args["query"])
                    except Exception as exc:  # noqa: BLE001 — intentional: keep the
                        # agent loop alive on a single failed search rather than crashing
                        logger.error("Search failed after retries: %s", exc)
                        results = {"error": f"search failed: {exc}"}
                    messages.append(
                        {"role": "tool", "tool_call_id": call.id, "content": json.dumps(results)}
                    )

                elif call.function.name == "fetch_page":
                    logger.info("[round %d] fetching page: %s", round_num + 1, args.get("url"))
                    try:
                        page = self.page_reader.fetch(args["url"])
                    except (PageFetchError, ValueError) as exc:
                        logger.warning("Page fetch failed: %s", exc)
                        page = {"error": str(exc)}
                    messages.append(
                        {"role": "tool", "tool_call_id": call.id, "content": json.dumps(page)}
                    )

                elif call.function.name == "write_report":
                    logger.info("Writing final report.")
                    return {"title": args["title"], "report": args["markdown_report"]}

                else:
                    logger.warning("Unknown tool requested: %s", call.function.name)

        raise AgentError(
            f"Agent did not produce a report within {self.config.max_tool_rounds} tool-call rounds."
        )
