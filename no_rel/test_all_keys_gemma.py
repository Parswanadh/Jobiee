from google import genai
from env_loader import get_gemini_keys

keys = get_gemini_keys()
names = [f"key-{i}" for i in range(len(keys))]

for idx, key in enumerate(keys):
    key_masked = key[:6] + "..." + key[-6:]
    print(f"\n[{idx}] Testing key: {names[idx]} ({key_masked})...")
    client = genai.Client(api_key=key)
    try:
        response = client.models.generate_content(
            model="gemma-4-31b-it",
            contents="Say hello!"
        )
        print("  [SUCCESS] Response:", response.text.strip())
    except Exception as e:
        print("  [FAILED]:", e)
