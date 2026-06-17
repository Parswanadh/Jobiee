"""ponytail: fast discovery for dashboard — github + github_orgs only, no slow sources."""
import json, os, sys, time
sys.path.insert(0, '.')
pf = os.environ.get("PIPELINE_PROGRESS_FILE", "")
def log(s, m=""):
    if pf:
        with open(pf, "a") as f: f.write(json.dumps({"stage": s, "status": "running", "message": m, "ts": time.time()}) + "\n")
try:
    log("pipeline", "starting fast discovery")
    from dev_discovery.sources import github, github_orgs
    from dev_discovery.dedup import dedup
    from db import DB
    log("discover-dev", "github..."); g = github.discover(limit=3)
    log("discover-dev", "github_orgs..."); o = github_orgs.discover(limit=3)
    devs = dedup(g + o)
    db = DB()
    for d in devs:
        dev_id = db.upsert_dev(d)
        if dev_id and d.get('company'):
            try: db.link_dev_to_company(dev_id, d['company'])
            except Exception: pass
    db.close()
    log("discover-dev", f"done ({len(devs)} devs)")
    log("pipeline", "done")
    print(f'Imported {len(devs)} devs')
except Exception as e:
    log("pipeline", f"error: {e}")
    print(f'Error: {e}', file=sys.stderr)
