import json
from groq import Groq

from agents.retry import chat_with_retry

_SYSTEM = """You are a senior research strategist. Given a research question, produce
3–5 targeted search queries that together cover the topic from different angles
(definitions, recent developments, expert opinions, data/statistics, criticisms).

Return ONLY valid JSON: {"queries": ["query1", "query2", ...]}"""

MODEL = "meta-llama/llama-4-scout-17b-16e-instruct"


def plan_queries(question: str, client: Groq) -> list[str]:
    response = chat_with_retry(
        client,
        model=MODEL,
        messages=[
            {"role": "system", "content": _SYSTEM},
            {"role": "user", "content": f"Research question: {question}"},
        ],
        response_format={"type": "json_object"},
        temperature=0.3,
    )
    data = json.loads(response.choices[0].message.content)
    return data["queries"]
