"""Observed live token measurement: 10 JDs via model_router, score-task only.

Reuses the 10 JD fixtures from measure_tokens.py (plain + HTML-heavy + long).
Calls model_router.generate(prompt, task="score") once per JD (cap 300
enforced by the router). Catches all exceptions per-JD (mode=error, continue).
Estimates tokens as chars//4. Prints jd,mode,in_est,out_est,ms + summary means.

CHEAP by design: score-task only, no tailor calls, no discovery.

Run: python scripts/measure_tokens_live.py
"""

from __future__ import annotations

import statistics
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
sys.path.insert(0, str(Path(__file__).parent))

from measure_tokens import JDS  # noqa: E402 reuse 10 fixtures (plain + HTML-heavy)

import model_router  # noqa: E402
from job_matcher import strip_html  # noqa: E402


def est(chars: int) -> int:
    return chars // 4


def main() -> int:
    assert len(JDS) == 10, f"expected 10 JDs, got {len(JDS)}"
    print(f"cap score={model_router.cap_for_task('score')} mode={model_router.resolve_mode()}")
    print(f"{'jd':>3} {'mode':>12} {'in_est':>7} {'out_est':>7} {'ms':>8}")
    rows = []
    for i, jd in enumerate(JDS):
        prompt = f"Rate 0-100 fit: {strip_html(jd)[:1500]}"
        in_est = est(len(prompt))
        t0 = time.monotonic()
        try:
            out, mode = model_router.generate(prompt, task="score")
            ms = int((time.monotonic() - t0) * 1000)
            out_est = est(len(out))
        except Exception as e:
            ms = int((time.monotonic() - t0) * 1000)
            mode = "error"
            out_est = 0
            print(f"{i:>3} {mode:>12} {in_est:>7} {out_est:>7} {ms:>8}  ({str(e)[:100]})")
            rows.append({"mode": mode, "in_est": in_est, "out_est": out_est, "ms": ms})
            continue
        print(f"{i:>3} {mode:>12} {in_est:>7} {out_est:>7} {ms:>8}")
        rows.append({"mode": mode, "in_est": in_est, "out_est": out_est, "ms": ms})
    ok = [r for r in rows if r["mode"] != "error"]
    print(f"\nn={len(rows)} ok={len(ok)} err={len(rows) - len(ok)}")
    if rows:
        print(
            f"mean in_est={statistics.mean(r['in_est'] for r in rows):.1f} "
            f"out_est={statistics.mean(r['out_est'] for r in rows):.1f} "
            f"ms={statistics.mean(r['ms'] for r in rows):.0f}"
        )
    if ok:
        print(
            f"ok-only mean in_est={statistics.mean(r['in_est'] for r in ok):.1f} "
            f"out_est={statistics.mean(r['out_est'] for r in ok):.1f} "
            f"ms={statistics.mean(r['ms'] for r in ok):.0f}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
