# TOKEN_BUDGET — measure every change

## Caps (enforced)

- `score`: `max_tokens=300` — JSON `{match_score, missing_skills}` only
- `tailor`: `max_tokens=1200` — strict JSON resume fields, `markdown[:12000]`
- `discovery/enrichment`: OFF by default — never in apply loop

```bash
$ grep -rn "max_tokens" model_router.py resume_tailor.py llm.py
model_router.py: MAX_TOKENS = {"score": 300, "tailor": 1200, "default": 800}
model_router.py: def cap_for_task(task: str) -> int:
resume_tailor.py: raw, mode = generate(compose_resume_prompt(profile, jd_text), task="tailor", model=model)
resume_tailor.py: raw = client.generate(..., max_tokens=1200)
llm.py: def generate(self, prompt: str, model: str = "", max_tokens: int = 2048, ...
```

## Token math / job (caps, worst case)

- Score IN: profile ~400 + JD stripped `[:3500 chars]` ~800 → ~1200; OUT ≤300 → ≤1500
- Tailor IN: profile+projects ~700 + JD ~800 → ~1500; OUT ≤1200 → ≤2700
- Total / job: IN ~2700 + OUT ~1500 = **~4200 tokens**
- x100 jobs: IN 270k + OUT 150k = **420k tokens**

## Measured (n=10, `scripts/measure_tokens.py`, offline, 2026-12-04)

```
 jd    raw stripped shrink% scoreIN tailorIN tailorOUT score
   0    101      101    0.0%     117      583       611    40
   5   3972     1164   70.7%    1180     1646       649    30
   6   3848     1040   73.0%    1056     1522       649    20
   7   3726      918   75.4%     934     1400       649    10
   8   4185     3500   16.4%    1516     4482       649    20
   9   4815     3500   27.3%    1516     4482       649    20

HTML-heavy mean shrink: 73.0% (target >=70%) pass
score IN est tokens: mean 167, max 379 (router cap: max_tokens=300 on generation)
tailor IN est tokens: mean 408, max 1120 (router cap: max_tokens=1200) pass
tailor OUT est tokens: mean 152, max 162
dedupe: 10 duplicated jobs -> 1 (duplicates never hit LLM)
```

Recomputed cost / 100 jobs from measured means (score IN 167 + OUT ~50; tailor IN 408 + OUT 152 ≈ 777 tokens/job → ~78k / 100 jobs):

| Model | In / 1M | Out / 1M | 100 jobs (measured ~78k) |
|---|---|---|---|
| Gemini-2.5-Flash | $0.30 | $2.50 | ~$0.07 |
| DeepSeek-V3-Flash | $0.27 | $1.10 | ~$0.04 |
| NIM Mistral-Large | $0.50 | $1.50 | ~$0.06 |

Old ~420k-token worst case → measured ~78k tokens / 100 jobs. Offline fallback: $0. Never retry fallback with LLM.

Savings applied: `strip_html()` before LLM (30–60k HTML → 2–3.5k text), `dedupe_jobs()` before cheap filter, cheap-filter → LLM-last (`two_stage_score`, `llm_top_k=10`), batch + frozen prompt prefix, session reuse (`get_session_id()` → `x-opencode-session`), skip tailor if `score < threshold`.

## Pytest evidence

```bash
$ python -m pytest -q
16 passed (matcher, tailor, profile, router/strip/dedupe/caps, approve-tailor e2e)
```

- `test_strip_html_shrinks`: `<` gone, `ML Intern` kept, len < 0.3x input
- `test_dedupe_same_url` / `test_dedupe_normalized`: utm/case/punct collapse to 1
- `test_two_stage_llm_called_only_on_survivors`: `len(calls) <= llm_top_k`, prompt has no `<`
- `test_token_caps`: fake `generate` asserts `max_tokens <= 1200` for tailor, `<=300` for score path
- `test_router_offline_never_requires_keys`: with clean env + no CLIs, `resolve_mode() == "offline"`, `tailor_resume` still returns markdown
