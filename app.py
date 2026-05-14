import os
import time

import streamlit as st
from dotenv import load_dotenv

import pipeline

load_dotenv()


def _to_markdown(report: dict, sources: list[dict], question: str) -> str:
    lines = [
        f"# {report.get('title', 'Research Report')}",
        f"\n**Research question:** {question}\n",
        "## Executive Summary",
        report.get("executive_summary", ""),
        "\n## Key Findings",
    ]
    for f in report.get("key_findings", []):
        lines.append(f"- {f}")
    for section in report.get("sections", []):
        lines += [f"\n## {section['heading']}", section["content"]]
    lines += ["\n## Conclusion", report.get("conclusion", "")]
    lines += ["\n## Limitations", report.get("limitations", "")]
    lines.append("\n## Sources")
    for i, src in enumerate(sources, 1):
        lines.append(f"{i}. [{src['title']}]({src['url']})")
    return "\n".join(lines)

# ── Page config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Multi-Agent Research Pipeline",
    page_icon="🔬",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.title("⚙️ Settings")

    api_key = st.text_input(
        "Groq API Key",
        value=os.getenv("GROQ_API_KEY", ""),
        type="password",
        help="Get your free key at console.groq.com",
    )

    max_sources = st.slider(
        "Max sources to read",
        min_value=3,
        max_value=15,
        value=8,
        help="More sources = richer report but slower.",
    )

    show_trace = st.toggle("Show agent reasoning trace", value=True)

    st.divider()
    st.markdown("**Architecture**")
    st.markdown(
        """
- **Planner** → decomposes question into queries
- **Researcher** → searches + scrapes + extracts
- **Writer** → synthesizes structured report
- Model: `llama-4-scout-17b` (Groq)
- Search: DuckDuckGo (no API key needed)
"""
    )

# ── Header ────────────────────────────────────────────────────────────────────
st.title("🔬 Multi-Agent Research Pipeline")
st.caption(
    "Autonomous agents plan, search, read, analyze, and synthesize "
    "a structured report from live web sources."
)

# ── Input ─────────────────────────────────────────────────────────────────────
question = st.text_area(
    "Research question",
    placeholder=(
        "e.g. What are the key technical challenges in deploying large language "
        "models at production scale?"
    ),
    height=90,
)

col1, col2 = st.columns([1, 5])
with col1:
    run_btn = st.button("🚀 Research", type="primary", disabled=not api_key or not question)
with col2:
    if not api_key:
        st.warning("Add your Groq API key in the sidebar to start.")

# ── Pipeline ──────────────────────────────────────────────────────────────────
if run_btn and api_key and question:

    start_time = time.time()

    # containers we'll fill progressively
    trace_container = st.empty()
    report_container = st.empty()

    trace_lines: list[str] = []
    final_sources: list[dict] = []
    final_report: dict = {}

    def append_trace(line: str):
        trace_lines.append(line)
        if show_trace:
            with trace_container.expander("🧠 Agent Reasoning Trace", expanded=True):
                st.markdown("\n".join(trace_lines))

    # ── Stream events ──────────────────────────────────────────────────────
    with st.status("Running research pipeline…", expanded=True) as status:

        for event in pipeline.run(question, api_key, max_sources):
            stage = event["stage"]

            if stage == "planning":
                st.write("🗺️ **Planner** — decomposing your question into search queries…")
                append_trace("**[Planner]** Generating targeted search queries…")

            elif stage == "planning_done":
                queries = event["queries"]
                st.write(f"✅ **Plan ready** — {len(queries)} search queries generated")
                append_trace(
                    "**[Planner → done]** Queries:\n"
                    + "\n".join(f"  {i+1}. {q}" for i, q in enumerate(queries))
                )

            elif stage == "query":
                q, idx, total = event["query"], event["index"], event["total"]
                st.write(f"🔍 **Query {idx}/{total}:** {q}")
                append_trace(f"\n**[Researcher]** Query {idx}/{total}: `{q}`")

            elif stage == "scraping":
                title = event["title"][:70]
                st.write(f"   📄 Fetching: *{title}*")
                append_trace(f"  → Scraping: {title}")

            elif stage == "skip":
                append_trace(f"  ↷ Skipped ({event['reason']}): {event['title'][:60]}")

            elif stage == "analyzing":
                title = event["title"][:70]
                st.write(f"   🧪 Analyzing: *{title}*")
                append_trace(f"  → Extracting findings from: {title}")

            elif stage == "source_added":
                count, title = event["count"], event["title"][:60]
                st.write(f"   ✅ Source {count} added: *{title}*")
                append_trace(f"  ✓ Source {count}: {title}")

            elif stage == "writing":
                n = event["total_sources"]
                st.write(f"✍️ **Writer** — synthesizing {n} sources into a report…")
                append_trace(f"\n**[Writer]** Synthesizing {n} sources…")

            elif stage == "done":
                final_report = event["report"]
                final_sources = event["sources"]
                elapsed = round(time.time() - start_time, 1)
                status.update(
                    label=f"Research complete in {elapsed}s — {len(final_sources)} sources",
                    state="complete",
                    expanded=False,
                )
                append_trace(f"\n**[Done]** Report generated in {elapsed}s.")

            elif stage == "error":
                st.error(f"Pipeline error: {event['message']}")
                status.update(label="Pipeline failed", state="error")
                append_trace(f"\n**[ERROR]** {event['message']}")
                break

    # ── Render Report ──────────────────────────────────────────────────────
    if final_report:
        st.divider()
        st.header(final_report.get("title", "Research Report"))

        # Executive summary
        with st.container(border=True):
            st.subheader("Executive Summary")
            st.write(final_report.get("executive_summary", ""))

        # Key findings
        findings = final_report.get("key_findings", [])
        if findings:
            st.subheader("Key Findings")
            for f in findings:
                st.markdown(f"- {f}")

        # Sections
        for section in final_report.get("sections", []):
            st.subheader(section.get("heading", ""))
            st.write(section.get("content", ""))

        # Conclusion
        if final_report.get("conclusion"):
            st.subheader("Conclusion")
            st.write(final_report["conclusion"])

        # Limitations
        if final_report.get("limitations"):
            with st.expander("Limitations & Gaps"):
                st.write(final_report["limitations"])

        # Sources
        st.divider()
        st.subheader(f"Sources ({len(final_sources)})")
        for i, src in enumerate(final_sources, 1):
            st.markdown(f"**[{i}]** [{src['title']}]({src['url']})")

        # Export
        st.download_button(
            label="⬇️ Download report (markdown)",
            data=_to_markdown(final_report, final_sources, question),
            file_name="research_report.md",
            mime="text/markdown",
        )
