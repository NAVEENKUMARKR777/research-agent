import os
from dotenv import load_dotenv
load_dotenv()

import pipeline

api_key = os.getenv("GOOGLE_API_KEY", "")
if not api_key:
    api_key = input("Paste your API key: ").strip()

print(f"API key loaded: {'yes' if api_key else 'NO - missing!'}\n")

for event in pipeline.run("What is quantum computing?", api_key, max_sources=2):
    print(event)
