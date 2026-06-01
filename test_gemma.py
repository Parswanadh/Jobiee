from google import genai

key = "REDACTED_API_KEY" # Venkata parswanadh
client = genai.Client(api_key=key)

try:
    print("Listing available models:")
    for model in client.models.list():
        if "gemma" in model.name.lower() or "gemini" in model.name.lower():
            print(f" - {model.name}")
except Exception as e:
    print("Error listing models:", e)
