import json
from google import genai

key = "AIzaSyDegwv4eF07XkrBeJiiVZWYZ6NS0ZV7Pnk" # Venkata parswanadh
client = genai.Client(api_key=key)

profile = {
  "personal_info": {
    "full_name": "Balcha Venkata Parswanadh",
    "email": "venkataparswanadh@gmail.com",
    "phone": "+91 8341717162",
    "linkedin_url": "https://www.linkedin.com/in/parswanadh-balcha/",
    "github_url": "https://github.com/Parswanadh",
    "portfolio_url": "https://parswanadh.netlify.app",
    "college": "Amrita Vishwa Vidyapeetham, Bengaluru",
    "degree": "B.Tech",
    "specialization": "Electronics and Computer Engineering",
    "gpa": "8.75/10",
    "graduation_year": "2028"
  },
  "target_role": "AI/ML & RTL Hardware Co-Design Intern",
  "skills": {
    "languages": ["C/C++", "Python", "Verilog-2005", "Tcl/Bash", "SQL"],
    "frameworks": ["PyTorch", "HuggingFace", "LangGraph", "LangChain", "FastAPI", "Docker", "ONNX Runtime"],
    "concepts": ["Silicon Architecture", "RTL Design", "Digital Circuit Design", "Generative AI", "LLMs", "RAG Pipelines", "Ternary Quantization", "Linear Attention", "CUDA", "AXI4-Lite"]
  },
  "projects": [
    {
      "title": "BitByBit – Custom LLM Silicon Accelerator",
      "description": "Architected a cycle-accurate custom SoC in Verilog-2005 for edge LLMs. 6-stage pipeline, multiplier-free ternary MAC units, tiled FlashAttention sequencer, online softmax normalization, virtualized page allocator MMU.",
      "tech_stack": ["Verilog-2005", "Python", "PyTorch"],
      "github_url": "https://github.com/Parswanadh/bitbybit",
      "live_url": "https://bitbybit-red.vercel.app"
    },
    {
      "title": "Auto-Git – Autonomous Multi-Agentic AI Engineering Pipeline",
      "description": "Engineered stateful DAG using LangGraph. 19-node pipeline, event-sourcing reducers, circuit breakers, semantic ChromaDB caching.",
      "tech_stack": ["Python", "LangGraph", "ChromaDB"],
      "github_url": "https://github.com/Parswanadh/auto-git",
      "live_url": "https://autogit-pgi.vercel.app"
    }
  ]
}

company = {
    "Company Name": "Ati Motors",
    "Type": "Robotics & Edge Hardware",
    "Description": "AI-powered autonomous ground vehicles. RTL digital design, edge hardware accelerators for industrial settings.",
    "AI Domain / Tags": "Robotics, RTL design, Embedded Systems",
    "Website": "https://www.atimotors.com",
    "Target Role": "Robotics Hardware & RTL Design Intern"
}

# The compose prompt from send_clean_test_mails.py
from send_clean_test_mails import compose_prompt

prompt = compose_prompt(profile, company, "Saurabh")

print("Sending compose prompt to gemma-4-31b-it...")
try:
    response = client.models.generate_content(
        model="gemma-4-31b-it",
        contents=prompt
    )
    print("\n--- RESPONSE ---")
    print(response.text)
except Exception as e:
    print("\n--- FAILED ---")
    print(e)
