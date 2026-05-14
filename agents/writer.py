import json
from groq import Groq

from agents.retry import chat_with_retry

_SYSTEM = """You are a senior analyst writing a research report. Synthesize the
provided sources into a clear, insightful report. Cite sources using [1], [2], etc.
Be analytical — draw connections, highlight contradictions, and give your own assessment.

Return ONLY valid JSON matching this schema:
{
  "title": "string",
  "executive_summary": "string (2–3 sentences)",
  "key_findings": ["string", ...],
  "sections": [
    {"heading": "string", "content": "string"}
  ],
  "conclusion": "string",
  "limitations": "string"
}"""

MODEL = "meta-llama/llama-4-scout-17b-16e-instruct"


def write_report(question: str, sources: list[dict], client: Groq) -> dict:
    sources_block = "\n\n".join(
        f"[{i+1}] {s['title']}\nURL: {s['url']}\nFindings: {s['findings']}"
        for i, s in enumerate(sources)
    )
    response = chat_with_retry(
        client,
        model=MODEL,
        messages=[
            {"role": "system", "content": _SYSTEM},
            {"role": "user", "content": (
                f"Research question: {question}\n\n"
                f"Sources:\n{sources_block}"
            )},
        ],
        response_format={"type": "json_object"},
        temperature=0.4,
        max_tokens=4096,
    )
    return json.loads(response.choices[0].message.content)
