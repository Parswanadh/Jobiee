import os
import sys
from openai import OpenAI

# Insert user_profile path relative to workspace
sys.path.append(os.path.abspath("."))
from agentic_outreach_pipeline import load_profile

profile = load_profile()
nim_key = profile.get("api_keys", {}).get("nvidia_api_key")
print(f"Using NVIDIA NIM key: {nim_key[:10]}...")

try:
    client = OpenAI(
        base_url="https://integrate.api.nvidia.com/v1",
        api_key=nim_key
    )
    print("Sending request...")
    resp = client.chat.completions.create(
        model="meta/llama-3.3-70b-instruct",
        messages=[{"role": "user", "content": "Hello, reply in one word."}],
        max_tokens=10,
        temperature=0.7,
        timeout=15.0
    )
    print("Response received:")
    print(resp.choices[0].message.content.strip())
except Exception as e:
    print(f"Error calling NVIDIA NIM: {e}")
