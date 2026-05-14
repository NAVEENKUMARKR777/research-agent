from ddgs import DDGS


def search(query: str, max_results: int = 5) -> list[dict]:
    try:
        with DDGS() as ddgs:
            raw = list(ddgs.text(query, max_results=max_results))
        return [
            {"url": r["href"], "title": r["title"], "snippet": r["body"]}
            for r in raw
            if r.get("href")
        ]
    except Exception as e:
        return [{"url": "", "title": f"Search failed: {e}", "snippet": ""}]
