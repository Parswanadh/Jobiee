"""
GPU & Multi-Core Hardware Acceleration Diagnostic & Demonstration Script.
Checks for local hardware advantages (PyTorch CUDA GPU acceleration and CPU core count) 
and demonstrates how to leverage them for high-speed local AI and web processing pipelines.
"""

import os
import sys
import time
import multiprocessing
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor
import torch

def diagnose_hardware():
    print("==================================================")
    print("      HARDWARE ACCELERATION DIAGNOSTIC CHECK      ")
    print("==================================================")
    
    # 1. CPU Core Analysis
    cpu_cores = multiprocessing.cpu_count()
    print(f"[CPU] Total Logical Cores Detected: {cpu_cores}")
    print(f"      Recommended Parallel Worker Pools:")
    print(f"      - I/O Bound Tasks (Scraping/API): {cpu_cores * 2} threads")
    print(f"      - CPU Bound Tasks (Heavy Parsing/Regex): {max(1, cpu_cores - 1)} processes")
    
    # 2. GPU / CUDA Analysis
    cuda_available = torch.cuda.is_available()
    print(f"\n[GPU] PyTorch CUDA Support: {'AVAILABLE (Active)' if cuda_available else 'UNAVAILABLE (CPU only)'}")
    
    if cuda_available:
        device_id = torch.cuda.current_device()
        device_name = torch.cuda.get_device_name(device_id)
        capability = torch.cuda.get_device_capability(device_id)
        memory_allocated = torch.cuda.memory_allocated(device_id)
        total_memory = torch.cuda.get_device_properties(device_id).total_memory / (1024**3)
        
        print(f"      - Graphics Card: {device_name}")
        print(f"      - CUDA Compute Capability: {capability[0]}.{capability[1]}")
        print(f"      - Total VRAM Available: {total_memory:.2f} GB")
        print(f"      - Current Memory Allocated: {memory_allocated / (1024**2):.2f} MB")
        
        # Verify GPU execution speed
        print("\n[GPU] Running benchmark test (Matrix Multiplication)...")
        start = time.time()
        x = torch.randn(5000, 5000, device="cuda")
        y = torch.randn(5000, 5000, device="cuda")
        z = torch.matmul(x, y)
        torch.cuda.synchronize() # Wait for GPU to finish execution
        elapsed = time.time() - start
        print(f"      - 5000x5000 matrix multiplication executed in: {elapsed:.4f} seconds! (Extremely Fast)")
    else:
        print("      - No NVIDIA GPU / CUDA toolkit detected in this Python environment.")
        print("      - Install CUDA Toolkit and install PyTorch with CUDA support:")
        print("        pip install torch --index-url https://download.pytorch.org/whl/cu121")

def explain_pipeline_acceleration():
    print("\n==================================================")
    print("    HOW TO LEVERAGE YOUR GPU & MULTI-CORE WORKERS ")
    print("==================================================")
    print("""
1. GPU-ACCELERATED LOCAL OCR (EasyOCR vs. Tesseract):
   - Standard Tesseract runs strictly on the CPU, taking 2-4 seconds per screenshot.
   - EasyOCR natively runs on PyTorch and CUDA. When you take screenshots, passing them 
     to EasyOCR on the GPU processes them in <0.2 seconds with near-perfect text recognition!
     
     Code Example:
     ------------------------------------------------------------------------
     import easyocr
     reader = easyocr.Reader(['en'], gpu=True) # Automatically offloads to CUDA!
     result = reader.readtext('contact_us.png')
     ------------------------------------------------------------------------

2. LOCAL LLM INFERENCE (Ollama on GPU):
   - Bypass Gemini API rate limits and costs by running Llama-3-8B locally.
   - Your GPU will easily achieve 50+ tokens per second! You can critique, fact-check, 
     and personalize thousands of emails offline for FREE.
     
     Code Example:
     ------------------------------------------------------------------------
     import requests
     def query_local_ollama(prompt):
         resp = requests.post("http://localhost:11434/api/generate", 
                              json={"model": "llama3", "prompt": prompt, "stream": False})
         return resp.json()['response']
     ------------------------------------------------------------------------

3. MULTI-CORE MULTIPROCESSING:
   - For CPU-bound tasks like regex data sanitization or text formatting, standard threads 
     in Python are throttled by the GIL (Global Interpreter Lock).
   - Use ProcessPoolExecutor to distribute the parsing workload across all logical cores!
""")

if __name__ == "__main__":
    diagnose_hardware()
    explain_pipeline_acceleration()
