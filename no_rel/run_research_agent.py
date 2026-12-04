"""Standalone research agent. Usage: python run_research_agent.py <category_key>"""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from openai import OpenAI
from dotenv import load_dotenv
load_dotenv()

CATEGORIES = {
    "free_hardware": "List companies giving free hardware/dev kits/boards to students. Include: Raspberry Pi, Arduino, STM32, TI, Intel FPGA, Xilinx, NVIDIA Jetson, Google Coral, Digi-Key, Mouser education programs.",
    "cloud_credits": "List companies giving free cloud credits/SaaS to students. Include: AWS Educate, Google Cloud, Azure, GitHub Education Pack, DigitalOcean, Vercel, MongoDB, Supabase. Exact credit amounts.",
    "software_tools": "List companies giving free software/tools/licenses to students. Include: JetBrains, GitHub Copilot, Altium, MATLAB, Cadence, Autodesk, Figma, Unity, Docker, Postman.",
    "courses_certs": "List companies giving free courses/certifications to students. Include: NVIDIA DLI, AWS, Google Cloud, Microsoft, Cisco, IBM, Linux Foundation, MongoDB, DataCamp, Coursera.",
    "apis_services": "List companies giving free APIs/services/platform credits to students. Include: OpenAI, Twilio, Stripe, Algolia, Pinecone, Supabase, Cloudflare, Vercel, Netlify, ElevenLabs.",
    "mentorship_grants": "List companies/organizations giving mentorship/grants/fellowships to students. Include: GSoC, MLH, Outreachy, GitHub Campus Experts, GDSC, NVIDIA Developer, Intel Ambassador.",
}

def main():
    key = sys.argv[1] if len(sys.argv) > 1 else "free_hardware"
    instruction = CATEGORIES.get(key, "List companies giving free resources to students.")
    
    from env_loader import get_deepseek_api_key, get_deepseek_base_url, get_nvidia_api_key, get_nvidia_base_url
    use_deepseek = os.environ.get("USE_DEEPSEEK", "0") == "1"
    if use_deepseek:
        client = OpenAI(base_url=get_deepseek_base_url(), api_key=get_deepseek_api_key(), timeout=120)
        model = "deepseek-v4-flash"
    else:
        client = OpenAI(base_url=get_nvidia_base_url(), api_key=get_nvidia_api_key(), timeout=60)
        model = "meta/llama-3.1-8b-instruct"
    
    prompt = f"""Research: {instruction}

Return a JSON array where every object has these exact keys:
- "name": Company/program name
- "free_stuff": EXACTLY what is free (specific items, amounts, durations)
- "proven_giveaways": Specific proof or known examples of what they've given to students
- "website": URL if known
- "how_to_apply": Brief application process
- "category": "{key}"

Be specific with numbers and amounts. Include both global and India-accessible programs.
Return ONLY valid JSON array. No markdown."""

    resp = client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": prompt}],
        max_tokens=8192,
        temperature=0.15,
    )
    text = resp.choices[0].message.content.strip()
    text = re.sub(r"```(?:json)?\s*", "", text)
    text = re.sub(r"```", "", text).strip()
    end = text.rfind("]")
    if end > 0:
        text = text[:end+1]
    data = json.loads(text)
    if isinstance(data, dict):
        data = [data]
    print(json.dumps(data, indent=2))

if __name__ == "__main__":
    main()
