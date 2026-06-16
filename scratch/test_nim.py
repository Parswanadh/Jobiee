import os
import sys
from openai import OpenAI
from env_loader import get_nvidia_api_key, get_nvidia_base_url

nim_key = get_nvidia_api_key()
print(f"Using NVIDIA NIM key: {nim_key[:10]}...")

try:
    client = OpenAI(
        base_url=get_nvidia_base_url(),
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
