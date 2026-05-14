"""
Orchestrates the three-agent pipeline and yields progress events.

Event shape:
  {"stage": str, ...extra keys...}

Stages:
  planning        — planner is running
  planning_done   — {"queries": [...]}
  query           — {"query": str, "index": int, "total": int}
  scraping        — {"url": str, "title": str}
  skip            — {"title": str, "reason": str}
  analyzing       — {"title": str}
  source_added    — {"count": int, "title": str, "url": str}
  writing         — {"total_sources": int}
  done            — {"report": dict, "sources": list}
  error           — {"message": str}
"""

from groq import Groq

from agents.planner import plan_queries
from agents.researcher import extract_findings
from agents.writer import write_report
from tools.scraper import fetch_page
from tools.search import search as web_search


def run(question: str, api_key: str, max_sources: int = 10):
    client = Groq(api_key=api_key)

    # ── Stage 1: Planning ────────────────────────────────────────────────
    yield {"stage": "planning"}
    try:
        queries = plan_queries(question, client)
    except Exception as e:
        yield {"stage": "error", "message": f"Planner failed: {e}"}
        return
    yield {"stage": "planning_done", "queries": queries}

    # ── Stage 2: Research ────────────────────────────────────────────────
    sources: list[dict] = []
    seen_urls: set[str] = set()

    for idx, query in enumerate(queries):
        if len(sources) >= max_sources:
            break

        yield {"stage": "query", "query": query, "index": idx + 1, "total": len(queries)}

        try:
            results = web_search(query, max_results=4)
        except Exception as e:
            yield {"stage": "skip", "title": query, "reason": f"Search error: {e}"}
            continue

        for result in results:
            if len(sources) >= max_sources:
                break
            url = result["url"]
            if not url or url in seen_urls:
                continue
            seen_urls.add(url)

            yield {"stage": "scraping", "url": url, "title": result["title"]}
            content = fetch_page(url)

            if content.startswith("FETCH_ERROR") or len(content) < 300:
                yield {"stage": "skip", "title": result["title"], "reason": "no usable content"}
                continue

            yield {"stage": "analyzing", "title": result["title"]}
            try:
                findings = extract_findings(question, result["title"], content, client)
            except Exception as e:
                yield {"stage": "skip", "title": result["title"], "reason": f"LLM error: {e}"}
                continue

            if not findings or len(findings) < 60:
                yield {"stage": "skip", "title": result["title"], "reason": "not relevant"}
                continue

            sources.append({"url": url, "title": result["title"], "findings": findings})
            yield {"stage": "source_added", "count": len(sources), "title": result["title"], "url": url}

    # ── Stage 3: Writing ─────────────────────────────────────────────────
    yield {"stage": "writing", "total_sources": len(sources)}
    try:
        report = write_report(question, sources, client)
    except Exception as e:
        yield {"stage": "error", "message": f"Writer failed: {e}"}
        return

    yield {"stage": "done", "report": report, "sources": sources}
