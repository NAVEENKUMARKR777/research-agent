# Multi-Agent Research Pipeline

An autonomous research system that decomposes a question into search queries, reads live web sources, extracts findings per source, and synthesizes a structured report — all with a real-time reasoning trace in the UI.

Built with **Llama 4 Scout** (via Groq) + **Streamlit**. No paid search API required.

---

## Demo

1. Enter a research question
2. Watch three agents work in real time — plan, search, scrape, analyze, synthesize
3. Get a structured report with citations and a one-click markdown export

---

## Architecture

```
User Question
     │
     ▼
┌─────────────┐
│   Planner   │  Llama 4 Scout (Groq) — decomposes question into 3–5 targeted queries
└──────┬──────┘
       │ queries[]
       ▼
┌─────────────┐    ┌──────────────┐    ┌──────────────┐
│  Searcher   │───▶│   Scraper    │───▶│   Analyst    │  (per source)
│ DuckDuckGo  │    │ httpx + BS4  │    │  Llama 4     │
└─────────────┘    └──────────────┘    └──────────────┘
       │ findings[]
       ▼
┌─────────────┐
│   Writer    │  Llama 4 Scout (Groq) — synthesizes structured report with citations
└─────────────┘
       │
       ▼
  Markdown Report
```

### Agent responsibilities

| Agent | Input | Output |
|---|---|---|
| **Planner** | Research question | 3–5 search queries covering different angles |
| **Researcher** | Query + scraped page | Key findings relevant to the question |
| **Writer** | All findings + sources | Structured report (summary, sections, conclusion) |

### Tool layer

| Tool | Purpose |
|---|---|
| `tools/search.py` | DuckDuckGo full-text search — no API key, no cost |
| `tools/scraper.py` | HTTP fetch + BeautifulSoup — removes nav/ads/scripts, truncates to 10k chars |

---

## Setup

### Prerequisites

- Python 3.10+
- [Groq API key](https://console.groq.com) (free tier available)

### Install

```bash
git clone <repo-url>
cd research_agent
pip install -r requirements.txt
```

### Configure

```bash
cp .env.example .env
# Edit .env and paste your Groq API key
```

`.env` format:
```
GROQ_API_KEY=gsk_...
```

Or paste the key directly in the sidebar when the app loads.

### Run

```bash
python -m streamlit run app.py --browser.gatherUsageStats false
```

Open `http://localhost:8501`.

---

## Usage

1. Paste your Groq API key in the sidebar (or set `GROQ_API_KEY` in `.env`)
2. Adjust **Max sources** (3–15) — more sources = richer report, longer wait
3. Toggle **Agent reasoning trace** to see every agent decision live
4. Type a research question and click **Research**
5. Download the final report as markdown

**Example questions:**
- *What are the key technical challenges in deploying LLMs at production scale?*
- *How does retrieval-augmented generation compare to fine-tuning for domain adaptation?*
- *What is the current state of AI regulation in the EU and US?*

---

## Project structure

```
research_agent/
├── app.py              # Streamlit UI — live trace, report render, export
├── pipeline.py         # Orchestrator — generator that yields progress events
├── agents/
│   ├── planner.py      # Query decomposition agent
│   ├── researcher.py   # Per-source extraction agent
│   ├── writer.py       # Report synthesis agent
│   └── retry.py        # Exponential backoff for rate limit errors
├── tools/
│   ├── search.py       # DuckDuckGo search wrapper
│   └── scraper.py      # Web page fetcher + cleaner
├── requirements.txt
└── .env.example
```

---

## Key design decisions

**Why three separate agents instead of one big prompt?**
Each agent has a narrow, verifiable job. The planner can be evaluated independently of the writer. Failures are isolated — if scraping returns garbage, the analyst returns an empty string and the source is dropped before it pollutes the report.

**Why Groq + Llama 4 Scout?**
Groq's inference hardware delivers very low latency even for large models. Llama 4 Scout's 10M token context window handles long scraped pages without truncation concerns, and the free tier is generous enough for heavy use.

**Why DuckDuckGo over Tavily/SerpAPI?**
Zero cost, no API key. The tradeoff is occasional rate limiting and less control over result ranking. For a production system, Tavily's structured results and relevance scores would be worth the cost.

**Why a generator-based pipeline?**
Streamlit consumes the generator and renders each event as it arrives, giving a live reasoning trace without threads or queues. The UI stays responsive and the pipeline stays simple.

**Latency vs. depth tradeoff**
Each source requires a Groq API call to extract findings. 8 sources ≈ 9 total API calls. Groq's speed makes this noticeably faster than most hosted LLM APIs. Reducing `max_sources` cuts latency linearly.

---

## Limitations

- **Scraping brittleness** — sites with heavy JavaScript (SPAs) or aggressive bot detection return little or no content. The pipeline skips these automatically.
- **No persistent memory** — each run starts fresh. Adding a vector store would enable follow-up questions over the same sources.
- **DuckDuckGo rate limits** — running many queries in rapid succession can trigger temporary blocks.
- **Context window per call** — pages are truncated to 10,000 characters. Long technical documents may lose tail content.

---

## What I'd change if rebuilding today

- **Parallel source analysis** — run the analyst agent concurrently across sources using `asyncio` to cut total latency by ~60%
- **Streaming writer output** — stream the writer's tokens directly into the UI instead of waiting for the full JSON response
- **Source caching** — embed and store scraped content so repeated queries on the same topic skip re-fetching
- **Reranker** — score scraped content relevance before sending to the analyst to avoid wasting API calls on tangential sources
- **Structured search** — replace DuckDuckGo with Tavily for higher reliability and relevance-ranked results

---

## Tech stack

| Layer | Technology |
|---|---|
| LLM | Llama 4 Scout (`meta-llama/llama-4-scout-17b-16e-instruct`) via Groq |
| Search | DuckDuckGo (`ddgs`) |
| Scraping | `httpx` + `BeautifulSoup4` + `lxml` |
| UI | Streamlit |
| Config | `python-dotenv` |
