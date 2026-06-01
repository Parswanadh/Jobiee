import os
from google import genai

try:
    client = genai.Client(api_key="TEST", http_options={'timeout': 1.5})
    print("1.5 float is valid!")
except Exception as e:
    print(f"1.5 float failed: {e}")

try:
    client = genai.Client(api_key="TEST", http_options={'timeout': 2})
    print("2 int is valid!")
except Exception as e:
    print(f"2 int failed: {e}")

try:
    client = genai.Client(api_key="TEST", http_options={'timeout': 12.0})
    print("12.0 float is valid!")
except Exception as e:
    print(f"12.0 float failed: {e}")
