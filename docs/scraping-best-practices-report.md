# Scraping Best Practices — Research Report

Generated: 16 Jun 2026. See research task output for full detail.

## Key takeaways for this project

### Career pages
- **Firecrawl** (cloud free tier 1k/mo) best for JS-heavy pages. Already implemented Playwright fallback.
- For 1000+ companies, different domains = naturally distributed = low block risk.
- Career page URLs: probe `/careers`, `/jobs`, `/team`, sitemap.xml. CMS detection helps (Greenhouse/Lever paths).

### Email discovery
- GitHub commit emails = best free source (~40-60% hit rate).
- Pattern guessing: `first.last@company.com`, `f.last@company.com` — 40-60% with verification.
- SMTP handshake verification: accurate, doesn't send real email, but rate-limited by recipient servers.
- Hunter.io (25 free/mo) or NeverBounce for paid verification at scale.

### LinkedIn — AVOID
- hiQ Labs won: scraping public data is legal in 9th Circuit.
- But LinkedIn still bans accounts aggressively. Not worth the risk.
- Alternatives: Google dorking, GitHub seniority signals, company team pages.

### GitHub optimization
- GraphQL: 1 query fetches user + repos + orgs + followers. Much faster than REST.
- Commit emails: most reliable contact method. Add commit search to pipeline.
- Rate limits: 5000/hr authenticated, 30 search/min. GitHub token already added.

### NIM optimization
- Batch 5-10 items per prompt (40% throughput gain vs individual calls).
- Post-process JSON extraction with regex fallback (already done).
- Free models: Llama 3.1 405B (best), Nemotron-4 340B, Mistral 7B.
- 40 RPM. Implement async batching to maximize.

### Anti-blocking
- Respect robots.txt. 1 req/3s per domain. Jitter on retry.
- Different domains = natural distribution = rarely blocked.
- Cloudflare: Firecrawl handles it. Playwright + undetected-chromedriver as fallback.

### Legal (2025-2026)
- Scraping public data: protected under hiQ v LinkedIn in 9th Circuit.
- CAN-SPAM: unsubscribe link + physical address mandatory. Up to $50k/violation.
- GDPR: right to erasure, legitimate interest basis for B2B outreach.
- Keep opt-out records forever. Delete personal data on request.
