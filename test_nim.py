import os
from openai import OpenAI

key = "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"
client = OpenAI(base_url="https://integrate.api.nvidia.com/v1", api_key=key)

models = [
    "meta/llama-3.3-70b-instruct",
    "meta/llama-3.1-405b-instruct",
    "nvidia/llama-3.1-nemotron-ultra-253b-v1",
    "mistralai/mistral-large-3-675b-instruct-2512",
    "nvidia/nemotron-4-340b-instruct",
    "sarvamai/sarvam-m"
]

for m in models:
    print(f"Testing {m}...")
    try:
        resp = client.chat.completions.create(
            model=m,
            messages=[{"role": "user", "content": "Hello! Reply with one short sentence."}],
            max_tokens=30,
            timeout=10
        )
        print(f"  [SUCCESS] Response: {resp.choices[0].message.content.strip()}")
    except Exception as e:
        print(f"  [FAILED] Error: {e}")
