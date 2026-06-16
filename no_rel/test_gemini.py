import os
import sys
from google import genai
from env_loader import get_gemini_key

client = genai.Client(api_key=get_gemini_key())

print("Attempting to call gemini-2.5-flash...")
try:
    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents="Hello, who are you? Reply with one sentence.",
    )
    print("Success with gemini-2.5-flash!")
    print("Response:", response.text)
except Exception as e:
    print("Failed with gemini-2.5-flash:", e)

print("\nAttempting to call gemini-1.5-flash...")
try:
    response = client.models.generate_content(
        model="gemini-1.5-flash",
        contents="Hello, who are you? Reply with one sentence.",
    )
    print("Success with gemini-1.5-flash!")
    print("Response:", response.text)
except Exception as e:
    print("Failed with gemini-1.5-flash:", e)

print("\nAttempting to call gemma-4-31b-it...")
try:
    response = client.models.generate_content(
        model="models/gemma-4-31b-it",
        contents="Hello, who are you? Reply with one sentence.",
    )
    print("Success with gemma-4-31b-it!")
    print("Response:", response.text)
except Exception as e:
    print("Failed with gemma-4-31b-it:", e)
