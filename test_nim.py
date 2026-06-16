import os
from openai import OpenAI
from env_loader import get_nvidia_api_key, get_nvidia_base_url

client = OpenAI(base_url=get_nvidia_base_url(), api_key=get_nvidia_api_key())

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
