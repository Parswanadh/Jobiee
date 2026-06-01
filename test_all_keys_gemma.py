from google import genai

GEMINI_KEYS_POOL = [
    "AIzaSyDegwv4eF07XkrBeJiiVZWYZ6NS0ZV7Pnk", # Venkata parswanadh
    "AIzaSyBu4nmY9qjs6GxaV0Gx9dNhKEKqMDA_KlM", # balcha parshu
    "AIzaSyCsVEQQZQDCTtDpHwxualG0UqIIk1DJLfg", # king
    "AIzaSyCgdgMEHk51PFKQ2Qn_4yOQ_gO6LugTLTw", # orange parshu
    "AIzaSyBEsgRnihOCQmE8bxD_oUSa-2OAuXCg8Qw", # parshu replies
    "AIzaSyCFK8ILELiLPRrcAxrjtmwcaqjL4_Fy5p4", # thunder
    "AIzaSyBn_4twFoS-EDdkgpqYDybtpnJtzQ_z2lM"  # Venkata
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
