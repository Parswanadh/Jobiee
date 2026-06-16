import os
from google import genai
from env_loader import get_gemini_key

client = genai.Client(api_key=get_gemini_key())

companies = ["Ati Motors", "Sarvam AI", "Yellow.ai"]
for c in companies:
    prompt = f"""You are an expert on the Indian startup ecosystem.
Who is the founder, co-founder, or prominent leader of the Bangalore AI startup '{c}'?
Provide ONLY their first name (e.g. 'Saurabh' for Ati Motors, 'Vivek' or 'Pratyush' for Sarvam AI, 'Raghu' for Yellow.ai).
If not highly confident of a specific person, return the company name followed by 'Team' (e.g. 'Ati Motors Team').
Do not output any other text, punctuation, or explanations. Just the name.

Name:"""
    try:
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt
        )
        print(f"Company: {c} | Response: {response.text.strip()}")
    except Exception as e:
        print(f"Failed for {c}: {e}")
