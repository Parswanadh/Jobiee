from google import genai

key = "REDACTED_API_KEY" # Venkata
client = genai.Client(api_key=key)

try:
    print("Testing gemma-4-31b-it generation...")
    response = client.models.generate_content(
        model="gemma-4-31b-it",
        contents="Hi, say hello in one sentence!"
    )
    print("[SUCCESS] Response:")
    print(response.text)
except Exception as e:
    print("[FAILED] Gemma 4 failed:", e)
