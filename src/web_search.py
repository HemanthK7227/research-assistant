"""Web search tool backed by Tavily. Swap this module out for any other
search provider (SerpAPI, Bing, DuckDuckGo) as long as it returns the same
shape: a list of {title, url, content} dicts.
"""
import logging

from tavily import TavilyClient
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

logger = logging.getLogger("research_assistant.web_search")


class WebSearchError(RuntimeError):
    """Raised when the search provider fails after all retries."""


class WebSearchTool:
    def __init__(self, api_key: str):
        self.client = TavilyClient(api_key=api_key)

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type(Exception),
        reraise=True,
    )
    def search(self, query: str, max_results: int = 5) -> list[dict]:
        """Run a web search and return normalized results.

        Retries transient failures (rate limits, timeouts) with exponential
        backoff up to 3 attempts before raising WebSearchError.
        """
        try:
            response = self.client.search(
                query=query,
                max_results=max_results,
                search_depth="advanced",
                include_answer=False,
            )
        except Exception as exc:
            logger.warning("Search failed for query %r: %s", query, exc)
            raise

        results = [
            {
                "title": r.get("title", ""),
                "url": r.get("url", ""),
                "content": r.get("content", ""),
            }
            for r in response.get("results", [])
        ]
        logger.info("Search %r returned %d result(s)", query, len(results))
        return results
