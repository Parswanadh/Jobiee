import requests
import json

url = "https://remotive.com/api/remote-jobs?limit=5"
try:
    resp = requests.get(url, timeout=10)
    print("Status:", resp.status_code)
    if resp.status_code == 200:
        data = resp.json()
        print("Total jobs fetched:", len(data.get("jobs", [])))
        if data.get("jobs"):
            job = data["jobs"][0]
            print("\nKeys in job:", list(job.keys()))
            print("Title:", job.get("title"))
            print("Company:", job.get("company_name"))
            print("Location:", job.get("candidate_required_location"))
            print("Category:", job.get("category"))
except Exception as e:
    print("Error:", e)
