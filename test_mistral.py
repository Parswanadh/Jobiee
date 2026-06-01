import os
from openai import OpenAI

key_nim = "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"
client = OpenAI(base_url="https://integrate.api.nvidia.com/v1", api_key=key_nim)

prompt = """You are a deeply passionate B.Tech student in Electronics and Computer Engineering.
Write a highly tailored, engaging, and professional cold email to Raghu (founder of Yellow.ai) applying for an 'AI Agents & LangGraph Systems Intern' role.

You must match your project 'Auto-Git – Autonomous Multi-Agentic AI Engineering Pipeline' (live at https://autogit-pgi.vercel.app) to their conversational AI focus.

STRUCTURAL REQUIREMENTS:
1. Greet them as 'Hi Raghu,' or 'Dear Raghu,'.
2. The email body must be rich in technical detail. Describe the architecture of Auto-Git (https://autogit-pgi.vercel.app) - mention a 19-node stateful LangGraph DAG, dynamic event-sourcing reducers, Groq-OpenRouter-Ollama circuit breakers, and semantic caching via ChromaDB. Discuss how this relates to their conversational agent platforms and state machines.
3. Keep the email body strictly between 120 and 150 words. Do not make it short or summarized. Provide actual substance!
4. Strictly do NOT include raw code file names (like kv_page_table.v, SiliconDieCanvas.tsx).
5. Append your signature at the end: Name (Balcha Venkata Parswanadh), Phone (+91 8341717162), Email (venkataparswanadh@gmail.com), GitHub (https://github.com/Parswanadh), LinkedIn (https://www.linkedin.com/in/parswanadh-balcha/), Portfolio (https://parswanadh.netlify.app).

Return your response in a STRICT JSON format with three keys:
- "selected_projects": ["Auto-Git"]
- "subject": An engaging subject line under 8 words.
- "body": The personalized body text (use '\\n' for line breaks).

JSON:"""

models_to_test = [
    "mistralai/mistral-large-3-675b-instruct-2512",
    "meta/llama-3.3-70b-instruct"
]

for model in models_to_test:
    print(f"\n--- Testing model: {model} ---")
    try:
        resp = client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            max_tokens=1024,
            temperature=0.7
        )
        print(resp.choices[0].message.content.strip())
    except Exception as e:
        print(f"Failed with {model}: {e}")
