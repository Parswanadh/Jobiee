from google import genai

key = "AIzaSyDegwv4eF07XkrBeJiiVZWYZ6NS0ZV7Pnk" # Venkata parswanadh
client = genai.Client(api_key=key)

try:
    print("Listing available models:")
    for model in client.models.list():
        if "gemma" in model.name.lower() or "gemini" in model.name.lower():
            print(f" - {model.name}")
except Exception as e:
    print("Error listing models:", e)
