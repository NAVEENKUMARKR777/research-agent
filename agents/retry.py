import time
import random


def _is_rate_limit(exc: Exception) -> bool:
    msg = str(exc)
    return "429" in msg or "rate_limit" in msg.lower() or "rate limit" in msg.lower()


def chat_with_retry(client, *, model, messages, response_format=None, temperature=0.3, max_tokens=None, max_attempts=6):
    kwargs = dict(model=model, messages=messages, temperature=temperature)
    if response_format:
        kwargs["response_format"] = response_format
    if max_tokens:
        kwargs["max_tokens"] = max_tokens

    delay = 20
    for attempt in range(max_attempts):
        try:
            return client.chat.completions.create(**kwargs)
        except Exception as e:
            if _is_rate_limit(e) and attempt < max_attempts - 1:
                jitter = random.uniform(0, delay * 0.25)
                time.sleep(delay + jitter)
                delay = min(delay * 2, 120)
            else:
                raise
