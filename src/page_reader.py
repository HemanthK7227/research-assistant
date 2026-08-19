"""Fetches a URL and extracts readable text — for when a search snippet
isn't enough and the agent needs the full article to answer confidently."""
import logging

import requests
from bs4 import BeautifulSoup
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

logger = logging.getLogger("research_assistant.page_reader")

MAX_CHARS = 6000  # keep page content bounded so it doesn't blow the context window
TIMEOUT_SECONDS = 10
USER_AGENT = "Mozilla/5.0 (compatible; ResearchAssistantBot/1.0)"


class PageFetchError(RuntimeError):
    """Raised when a page can't be fetched or parsed."""


class PageReaderTool:
    @retry(
        stop=stop_after_attempt(2),
        wait=wait_exponential(multiplier=1, min=1, max=5),
        retry=retry_if_exception_type(requests.RequestException),
        reraise=True,
    )
    def fetch(self, url: str) -> dict:
        if not url.startswith(("http://", "https://")):
            raise ValueError(f"Invalid URL: {url!r}")

        try:
            response = requests.get(
                url, timeout=TIMEOUT_SECONDS, headers={"User-Agent": USER_AGENT}
            )
            response.raise_for_status()
        except requests.RequestException as exc:
            logger.warning("Failed to fetch %s: %s", url, exc)
            raise PageFetchError(f"Could not fetch {url}: {exc}") from exc

        soup = BeautifulSoup(response.text, "html.parser")
        for tag in soup(["script", "style", "nav", "footer", "header", "aside"]):
            tag.decompose()

        text = " ".join(soup.get_text(separator=" ").split())
        if not text:
            raise PageFetchError(f"No readable text extracted from {url}")

        truncated = text[:MAX_CHARS]
        logger.info("Fetched %s (%d chars, truncated to %d)", url, len(text), len(truncated))
        return {"url": url, "text": truncated, "truncated": len(text) > MAX_CHARS}
