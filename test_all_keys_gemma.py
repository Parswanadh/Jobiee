from google import genai

GEMINI_KEYS_POOL = [
    "REDACTED_API_KEY", # Venkata parswanadh
    "REDACTED_API_KEY", # balcha parshu
    "REDACTED_API_KEY", # king
    "REDACTED_API_KEY", # orange parshu
    "REDACTED_API_KEY", # parshu replies
    "REDACTED_API_KEY", # thunder
    "REDACTED_API_KEY"  # Venkata
]

names = ["Venkata parswanadh", "balcha parshu", "king", "orange parshu", "parshu replies", "thunder", "Venkata"]

for idx, (key, name) in enumerate(zip(GEMINI_KEYS_POOL, names)):
    key_masked = key[:6] + "..." + key[-6:]
    print(f"\n[{idx}] Testing key: {name} ({key_masked})...")
    client = genai.Client(api_key=key)
    try:
        response = client.models.generate_content(
            model="gemma-4-31b-it",
            contents="Say hello!"
        )
        print("  [SUCCESS] Response:", response.text.strip())
    except Exception as e:
        print("  [FAILED]:", e)
