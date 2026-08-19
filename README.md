# 🔍 AI Research Assistant

An agent that takes a topic, plans sub-questions, searches the web, reads
across multiple sources, reflects on gaps, and writes a cited markdown
report — inspired by projects like [GPT Researcher](https://github.com/assafelovic/gpt-researcher)
and [Open Deep Research](https://github.com/langchain-ai/open_deep_research).

## How it works

```
topic → plan sub-questions → [search → read → reflect]×N → write cited report
```

The agent uses OpenAI **function calling** with three tools:
- `web_search` — queries the Tavily search API and returns normalized results
- `fetch_page` — fetches and extracts the full text of a specific URL, for
  when a search snippet isn't detailed enough to cite confidently
- `write_report` — called once the model decides it has enough evidence; produces
  a markdown report with inline citations `[1]`, `[2]` and a numbered Sources list

The model itself decides how many search rounds it needs (capped at
`max_tool_rounds`, default 8) — this is what makes it "agentic" rather than a
fixed pipeline.

## Setup

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# fill in OPENAI_API_KEY and TAVILY_API_KEY in .env
```

Get a free Tavily key at [tavily.com](https://tavily.com) (search API built for LLM agents).

## Usage

```bash
python main.py "What are the tradeoffs of vector databases vs. graph databases for RAG?"
```

Output is printed to the terminal and saved as a timestamped `.md` file under `reports/`.

## Project structure

```
research-assistant/
├── main.py              # CLI entrypoint
├── src/
│   ├── agent.py          # plan/search/reflect/report loop (OpenAI function calling)
│   ├── web_search.py      # Tavily search wrapper
│   ├── page_reader.py      # full-page fetch + text extraction
│   └── report.py            # save report to disk
├── requirements.txt
└── .env.example
```

## Extending this project

- Swap `web_search.py` for SerpAPI, Bing Search, or a local DuckDuckGo scraper —
  the agent only cares that it gets back `{title, url, content}` dicts.
- Add a critique/reflection pass: after the draft report, run a second LLM
  call that checks claims against the retrieved sources before finalizing.
- Cache `fetch_page` results by URL so re-researching a topic doesn't
  re-fetch pages the agent already read.

## Skills demonstrated
Agent workflows · tool calling · web search integration · planning · reflection · citation-grounded report generation
