from groq import Groq

from agents.retry import chat_with_retry

_SYSTEM = """You are a research analyst. Extract only the facts, statistics,
and insights from the provided web page content that are directly relevant to the
research question. Be concise and specific. If the content is irrelevant, return
an empty string."""

MODEL = "meta-llama/llama-4-scout-17b-16e-instruct"


def extract_findings(question: str, title: str, content: str, client: Groq) -> str:
    response = chat_with_retry(
        client,
        model=MODEL,
        messages=[
            {"role": "system", "content": _SYSTEM},
            {"role": "user", "content": (
                f"Research question: {question}\n\n"
                f"Page title: {title}\n\n"
                f"Page content:\n{content}"
            )},
        ],
        temperature=0.1,
        max_tokens=600,
    )
    return response.choices[0].message.content.strip()
