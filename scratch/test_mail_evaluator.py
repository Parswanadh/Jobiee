import sys
import os
import json

# Ensure workspace root is in path
sys.path.append(os.getcwd())

from agentic_outreach_pipeline import agent_evaluate_mail, load_profile, get_gemini_key

def dry_run_evaluator():
    print("=== STARTING MAIL QUALITY EVALUATOR COMPARATIVE DRY RUN ===")
    profile = load_profile()
    key = get_gemini_key(1)
    
    company_name = "Cynlr"
    jd_data = {
        "target_role": "RTL Design Intern",
        "product_focus": "Vision-guided robotic arms and specialized micro-controller hardware acceleration cores.",
        "languages": ["Verilog-2005"],
        "frameworks": ["iverilog", "GTKWave"],
        "concepts": ["RTL Design", "FPGA Acceleration", "Silicon Architecture"]
    }
    
    # Draft 1: Typical low-quality, generic corporate email draft
    generic_draft = {
        "subject": "Internship Inquiry",
        "body": "Dear Cynlr Robotics Founders,\n\nI hope this email finds you well. My name is Balcha Venkata Parswanadh and I am a highly motivated engineering student who wants to delve into robotics and add value to your cutting-edge company. I have built many machine learning projects and am very hardworking. Please review my attached resume. I look forward to your positive response.\n\nSincerely,\nBalcha Venkata Parswanadh"
    }
    
    # Draft 2: High-quality, technically rich, whitelisted links email draft
    technical_draft = {
        "subject": "RTL Acceleration & AI Inference: Balcha Venkata Parswanadh",
        "body": "Dear Cynlr Robotics Founders,\n\nI've been following Cynlr's approach to vision-guided robotics, specifically your focus on specialized micro-controller hardware acceleration cores. This immediately mirrored my work on designing cycle-accurate RTL for raw inference, where I focused on minimizing bottlenecks in digital design pipelines.\n\nMy recent engineering work includes:\n- Architected an AI-accelerated processing unit using Verilog-2005, achieving 5x throughput compared to NVIDIA GPUs for specific inference workloads (https://bitbybit-red.vercel.app).\n- Developed custom algorithms and refined the pipeline architecture to slash processing latency from 270 cycles down to 112 cycles, optimizing for high-frequency throughput.\n\nI am deeply passionate about the intersection of hardware and AI and would love to bring this mindset to your team. Are you currently taking on RTL Hardware Co-Design interns, or would you have 5 minutes for a quick chat?\n\nBest regards,\n\nBalcha Venkata Parswanadh\nLinkedIn: https://www.linkedin.com/in/parswanadh-balcha/\nPortfolio: https://parswanadh.netlify.app"
    }
    
    print("\n--- 1. AUDITING GENERIC EMAIL DRAFT ---")
    scorecard_generic = agent_evaluate_mail(company_name, generic_draft, profile, jd_data, 1, key)
    print(f"\n[AUDIT RESULT] Score: {scorecard_generic.get('quality_score')}/100 | Passed: {scorecard_generic.get('passed')}")
    print(f"Critique: {scorecard_generic.get('critique')}")
    print(f"Actionable Feedback: {scorecard_generic.get('actionable_feedback')}")
    
    print("\n--------------------------------------------------")
    print("--- 2. AUDITING HIGH-QUALITY TECHNICAL EMAIL DRAFT ---")
    scorecard_technical = agent_evaluate_mail(company_name, technical_draft, profile, jd_data, 1, key)
    print(f"\n[AUDIT RESULT] Score: {scorecard_technical.get('quality_score')}/100 | Passed: {scorecard_technical.get('passed')}")
    print(f"Critique: {scorecard_technical.get('critique')}")
    print(f"Actionable Feedback: {scorecard_technical.get('actionable_feedback')}")

if __name__ == "__main__":
    dry_run_evaluator()
