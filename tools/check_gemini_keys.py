#!/usr/bin/env python3
"""Test all Gemini API keys in .env. Retries dead keys after 30s.
Updates .env with only alive keys. Run: python tools/check_gemini_keys.py"""

import os
import time
import logging
import re
from concurrent.futures import ThreadPoolExecutor, as_completed
from dotenv import load_dotenv

load_dotenv()
logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
logger = logging.getLogger(__name__)


def test_key(key: str) -> tuple[str, bool]:
    try:
        from google import genai
        client = genai.Client(api_key=key, http_options={'timeout': 10})
        client.models.generate_content(model="gemini-2.5-flash", contents="ok")
        return key, True
    except Exception as e:
        logger.warning(f"  Key {key[:8]}... failed: {str(e)[:60]}")
        return key, False


def main():
    raw_keys = [k.strip() for k in os.environ.get("GEMINI_API_KEYS", "").split(",") if k.strip()]
    if not raw_keys:
        print("No Gemini keys in .env")
        return

    print(f"Testing {len(raw_keys)} Gemini keys...")

    alive = []
    dead = list(raw_keys)

    for attempt in range(5):
        if not dead:
            break
        print(f"\nAttempt {attempt + 1}/5 — {len(dead)} keys remaining...")
        batch = dead[:]
        dead = []

        with ThreadPoolExecutor(max_workers=len(batch)) as pool:
            futures = {pool.submit(test_key, k): k for k in batch}
            for future in as_completed(futures):
                key, ok = future.result()
                if ok:
                    alive.append(key)
                else:
                    dead.append(key)

        if dead and attempt < 4:
            wait = min(30 * (attempt + 1), 120)
            print(f"Waiting {wait}s before retrying {len(dead)} dead keys...")
            time.sleep(wait)

    print(f"\nResults: {len(alive)} alive, {len(dead)} dead")

    if alive:
        new_val = ",".join(alive)
        env_path = ".env"
        with open(env_path, "r") as f:
            content = f.read()
        if re.search(r"^GEMINI_API_KEYS=", content, re.MULTILINE):
            content = re.sub(r"^GEMINI_API_KEYS=.*", f"GEMINI_API_KEYS={new_val}", content, flags=re.MULTILINE)
        else:
            content += f"\nGEMINI_API_KEYS={new_val}\n"
        with open(env_path, "w") as f:
            f.write(content)
        print(f"Updated .env with {len(alive)} alive keys")
    else:
        print("No alive Gemini keys found")


if __name__ == "__main__":
    main()
