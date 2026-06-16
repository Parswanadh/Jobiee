from google import genai
from env_loader import get_gemini_key

client = genai.Client(api_key=get_gemini_key())

try:
    print("Listing available models:")
    for model in client.models.list():
        if "gemma" in model.name.lower() or "gemini" in model.name.lower():
            print(f" - {model.name}")
except Exception as e:
    print("Error listing models:", e)
