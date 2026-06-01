import os
import json
from google import genai
from openai import OpenAI

key_gemini = "AIzaSyCsVEQQZQDCTtDpHwxualG0UqIIk1DJLfg"
key_nim = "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"

# 1. Test gemini-2.5-pro
print("Testing gemini-2.5-pro...")
try:
    client = genai.Client(api_key=key_gemini)
    resp = client.models.generate_content(
        model="gemini-2.5-pro",
        contents="Hi, who are you? Reply in one sentence."
    )
    print("  [SUCCESS] Gemini 2.5 Pro works!")
    print("  Response:", resp.text.strip())
except Exception as e:
    print("  [FAILED] Gemini 2.5 Pro failed:", e)

# 2. Test gemini-1.5-pro
print("\nTesting gemini-1.5-pro...")
try:
    client = genai.Client(api_key=key_gemini)
    resp = client.models.generate_content(
        model="gemini-1.5-pro",
        contents="Hi, who are you? Reply in one sentence."
    )
    print("  [SUCCESS] Gemini 1.5 Pro works!")
    print("  Response:", resp.text.strip())
except Exception as e:
    print("  [FAILED] Gemini 1.5 Pro failed:", e)

# 3. Test NIM Llama 3.3 with rich technical instructions
print("\nTesting NIM Llama 3.3 with structural prompt...")
client_nim = OpenAI(base_url="https://integrate.api.nvidia.com/v1", api_key=key_nim)

prompt = """You are an enthusiastic, passionate college student.
Write a highly detailed, technically competent, polite, and requesting cold email to Raghu (founder of Yellow.ai) applying for an 'AI Agents & LangGraph Systems Intern' role.
You must match your project 'Auto-Git – Autonomous Multi-Agentic AI Engineering Pipeline' (live at https://autogit-pgi.vercel.app) to their conversational AI focus.

STRUCTURAL REQUIREMENTS:
1. Greet them as 'Hi Raghu,' or 'Dear Raghu,'. Never use placeholders.
2. Structure the email body into exactly 2 technical paragraphs:
   - Paragraph 1: State your ECE background at Amrita and express genuine excitement for Yellow.ai's conversational state machine orchestration.
   - Paragraph 2: Describe your project Auto-Git (https://autogit-pgi.vercel.app) with deep technical mechanics—mention a 19-node stateful LangGraph DAG, appendix-only event sourcing, Groq-OpenRouter-Ollama circuit breakers, semantic caching via ChromaDB, and a custom mutation testing engine. Highlight how this solves reliability.
3. Keep the body text between 110 and 140 words. Make it sound highly enthusiastic, ambitious, technically rigorous, and 100% human-written. No corporate boilerplate.
4. Strictly do NOT include raw code file names (like kv_page_table.v, SiliconDieCanvas.tsx).
5. Append your signature at the end: Name (Balcha Venkata Parswanadh), Phone, Email, GitHub (https://github.com/Parswanadh), LinkedIn (https://www.linkedin.com/in/parswanadh-balcha/), Portfolio (https://parswanadh.netlify.app).

Return your response in a STRICT JSON format with three keys:
- "selected_projects": ["Auto-Git"]
- "subject": An engaging subject line under 8 words.
- "body": The personalized body text (use '\\n' for line breaks).

JSON:"""

try:
    resp = client_nim.chat.completions.create(
        model="meta/llama-3.3-70b-instruct",
        messages=[{"role": "user", "content": prompt}],
        max_tokens=1024,
        temperature=0.7
    )
    print("  [SUCCESS] NIM Llama 3.3 generated response!")
    print(resp.choices[0].message.content.strip())
except Exception as e:
    print("  [FAILED] NIM Llama 3.3 failed:", e)
