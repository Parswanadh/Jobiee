"""jobiee — single-command entry point for the job product.

Usage:
  jobiee onboard        # tell about yourself (interactive + resume PDF)
  jobiee jobs --top 20  # fetch + rank relevant jobs
  jobiee tailor --jd job.txt --out tailored.md
  jobiee dashboard      # launch web UI (profile upload + approvals)
  jobiee pipeline        # legacy full pipeline (scrape/enrich/export)
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

RICH_OK = False
try:
    from rich.console import Console
    from rich.panel import Panel
    from rich.progress import Progress, SpinnerColumn, TextColumn
    from rich.table import Table

    RICH_OK = True
    console = Console()
except Exception:  # offline / minimal env still works
    console = None  # type: ignore


def _print(msg: str):
    if RICH_OK:
        console.print(msg)
    else:
        print(msg)


def cmd_onboard(args) -> int:
    from profile_store import (
        extract_text_from_pdf,
        load_profile,
        naive_skills_from_text,
        save_profile,
    )

    p = load_profile()
    _print(
        "[bold cyan]Tell about yourself[/bold cyan] (Enter to keep shown default)"
        if RICH_OK
        else "Tell about yourself"
    )

    def ask(label: str, default: str = "") -> str:
        try:
            v = input(f"{label} [{default}]: ").strip()
        except (EOFError, StopIteration):
            v = ""
        return v or default

    p.full_name = ask("Full name", p.full_name)
    p.email = ask("Email", p.email)
    roles = ask("Target roles (comma separated)", ", ".join(p.target_roles))
    p.target_roles = [r.strip() for r in roles.split(",") if r.strip()]
    skills = ask("Skills (comma separated)", ", ".join(p.skills))
    p.skills = [s.strip() for s in skills.split(",") if s.strip()]
    interests = ask("Interests (comma separated)", ", ".join(p.interests))
    p.interests = [s.strip() for s in interests.split(",") if s.strip()]
    p.location = ask("Location", p.location or "Bengaluru")
    p.college = ask("College", getattr(p, "college", "") or "")
    p.major = ask("Major", getattr(p, "major", "") or "")
    p.phone = ask("Phone", getattr(p, "phone", "") or "")
    p.github_url = ask("GitHub URL", getattr(p, "github_url", "") or "")
    p.linkedin_url = ask("LinkedIn URL", getattr(p, "linkedin_url", "") or "")
    pdf = ask("Resume PDF path (optional)", "")
    if pdf and Path(pdf).exists():
        text = extract_text_from_pdf(pdf)
        if text:
            p.resume_text = text[:15000]
            auto = naive_skills_from_text(text)
            merged = sorted(set(p.skills) | set(auto))[:40]
            p.skills = merged
            _print(
                f"[green]Parsed resume: {len(text)} chars, skills now: {', '.join(merged[:10])}[/green]"
                if RICH_OK
                else f"Parsed {len(text)} chars"
            )
        else:
            _print(
                "[yellow]Could not read PDF (pypdf missing?). Skipping.[/yellow]"
                if RICH_OK
                else "Could not read PDF"
            )
    save_profile(p)
    _print("[green]Saved profile.[/green]" if RICH_OK else "Saved profile.")
    if RICH_OK:
        console.print(Panel(json.dumps(p.to_dict(), indent=2)[:2000], title="profile"))
    return 0


def _sample_jobs() -> list[dict]:
    # Offline-friendly sample; live scrapers plug in via --live
    return [
        {
            "title": "AI/ML Intern",
            "company": "Sarvam AI",
            "location": "Bengaluru",
            "description": "LLM NLP Python PyTorch internship",
            "tags": "llm nlp python",
            "url": "https://www.sarvam.ai",
        },
        {
            "title": "Computer Vision Intern",
            "company": "Uncanny Vision",
            "location": "Bengaluru",
            "description": "OpenCV Python edge-ai cameras",
            "tags": "computer vision opencv python",
            "url": "",
        },
        {
            "title": "RTL Design Intern",
            "company": "Ati Motors",
            "location": "Bengaluru",
            "description": "Verilog RTL embedded robotics",
            "tags": "verilog rtl embedded",
            "url": "",
        },
        {
            "title": "Backend Intern (FastAPI)",
            "company": "Postman",
            "location": "Bengaluru / Remote",
            "description": "Python FastAPI Docker APIs",
            "tags": "python fastapi docker",
            "url": "",
        },
        {
            "title": "Data Science Intern",
            "company": "Fractal",
            "location": "Mumbai / Remote",
            "description": "Pandas SQL ML models",
            "tags": "pandas sql",
            "url": "",
        },
    ]


def cmd_jobs(args) -> int:
    from job_matcher import dedupe_jobs, rank_jobs, score_job, strip_html
    from profile_store import load_profile

    profile = load_profile().to_dict()
    try:
        live_timeout = float(getattr(args, "live_timeout", 25) or 25)
    except (TypeError, ValueError):
        live_timeout = 25.0
    try:
        per_source_cap = int(getattr(args, "live_per_source_cap", 30) or 30)
    except (TypeError, ValueError):
        per_source_cap = 30
    cheap_min_raw = getattr(args, "cheap_min", 20)
    try:
        cheap_min = int(cheap_min_raw) if cheap_min_raw is not None else 20
    except (TypeError, ValueError):
        cheap_min = 20

    samples = _sample_jobs()
    live_jobs: list[dict] = []
    if getattr(args, "live", False):
        # Best-effort live augmentation with deadline; partial results used.
        # Never fails the command: falls back to samples.
        try:
            from pipeline.scraper import run_all_scrapers

            live_jobs = run_all_scrapers(timeout=live_timeout, per_source_cap=per_source_cap) or []
        except Exception as e:
            _print(f"Live scrape skipped: {e}")
            live_jobs = []
    try:
        # Order: live+sample -> strip_html -> dedupe_jobs (-> cheap score filter on live only)
        combined = list(live_jobs) + list(samples)
        stripped = []
        for j in combined:
            jj = dict(j)
            jj["description"] = strip_html(str(jj.get("description", "")))
            stripped.append(jj)
        uniq = dedupe_jobs(stripped)
        if getattr(args, "live", False):
            jobs = []
            for j in uniq:
                try:
                    s, _m = score_job(profile, j)
                except Exception:
                    s = 0
                if s >= cheap_min:
                    jobs.append(j)
        else:
            jobs = uniq
    except Exception as e:
        _print(f"Live filter skipped: {e}")
        jobs = dedupe_jobs(samples)
    ranked = rank_jobs(profile, jobs, top_n=args.top)
    if RICH_OK:
        table = Table(title=f"Top {len(ranked)} jobs for {profile.get('full_name') or 'you'}")
        table.add_column("Score", justify="right")
        table.add_column("Title")
        table.add_column("Company")
        table.add_column("Location")
        table.add_column("Matched")
        for j in ranked:
            table.add_row(
                str(j["match_score"]),
                j["title"],
                j["company"],
                j.get("location", ""),
                ", ".join(j.get("matched", [])[:5]),
            )
        console.print(table)
    else:
        for j in ranked:
            print(
                f"{j['match_score']:3d} | {j['title']} @ {j['company']} ({j.get('location', '')})"
            )
    out = (getattr(args, "out", "") or "").strip()
    if out:
        Path(out).write_text(json.dumps(ranked, indent=2, ensure_ascii=False), encoding="utf-8")
        _print(f"Saved {len(ranked)} jobs -> {out}")
    return 0


def cmd_tailor(args) -> int:
    from profile_store import load_profile
    from resume_tailor import tailor_resume

    jd = (
        Path(args.jd).read_text(encoding="utf-8")
        if args.jd and Path(args.jd).exists()
        else (args.jd or "")
    )
    if not jd.strip():
        # read stdin
        if not sys.stdin.isatty():
            jd = sys.stdin.read()
    if not jd.strip():
        _print("Provide --jd path-or-text or pipe JD on stdin")
        return 2
    profile = load_profile().to_dict()
    with_progress = RICH_OK and sys.stdout.isatty()
    res = None
    if with_progress:
        with Progress(
            SpinnerColumn(), TextColumn("[progress.description]{task.description}"), transient=True
        ) as prog:
            prog.add_task("Tailoring resume…", total=None)
            res = tailor_resume(profile, jd)
    else:
        res = tailor_resume(profile, jd)
    _print(
        f"[bold green]Match score: {res['match_score']}[/bold green] ({res.get('mode', '')})"
        if RICH_OK
        else f"Match score: {res['match_score']}"
    )
    if res.get("missing_skills"):
        _print(f"Missing: {', '.join(res['missing_skills'][:10])}")
    if args.out:
        Path(args.out).write_text(res["markdown"], encoding="utf-8")
        _print(f"Saved -> {args.out}")
    else:
        print(res["markdown"][:4000])
    return 0


def cmd_outreach(args) -> int:
    import re

    from outreach import render_outreach
    from profile_store import load_profile

    profile = load_profile()
    company = (getattr(args, "company", "") or "").strip()
    if not company:
        _print("Provide --company")
        return 2
    to = (getattr(args, "to", "") or "Hiring Team").strip() or "Hiring Team"
    role = (getattr(args, "role", "") or "").strip()
    if not role and profile.target_roles:
        role = profile.target_roles[0]
    jd_raw = (getattr(args, "jd", "") or "").strip()
    if jd_raw and Path(jd_raw).exists():
        try:
            jd_text = Path(jd_raw).read_text(encoding="utf-8")
        except Exception:
            jd_text = jd_raw
    else:
        jd_text = jd_raw
    res = render_outreach(profile, company, to, role, jd_text)
    out = (getattr(args, "out", "") or "").strip()
    if not out:
        slug = re.sub(r"[^a-z0-9]+", "-", company.lower()).strip("-") or "company"
        out = f"outreach-{slug}.md"
    doc = f"# Outreach — {company}\n\nTo: {to}\nSubject: {res['subject']}\n\n{res['body']}\n"
    Path(out).write_text(doc, encoding="utf-8")
    _print(f"Saved outreach -> {out}")
    if res.get("placeholders"):
        _print(f"Fill in: {', '.join(res['placeholders'])}")
    return 0


def cmd_dashboard(args) -> int:
    import uvicorn

    port = int(getattr(args, "port", 8000) or 8000)
    _print(
        f"Starting UI at http://127.0.0.1:{port}"
        if not RICH_OK
        else f"[green]Starting UI at http://127.0.0.1:{port}[/green]"
    )
    uvicorn.run("app.main:app", host="127.0.0.1", port=port, reload=False)
    return 0


def cmd_pipeline(args) -> int:
    from core.cli import main as legacy

    rest = list(args.rest or [])
    # `jobiee pipeline -- <legacy args>`: argparse REMAINDER keeps the
    # leading `--` separator, but legacy core/cli.py has no positionals
    # so it would fail with `unrecognized arguments: -- ...`. Strip one
    # leading `--` before delegating; legacy behavior unchanged.
    if rest[:1] == ["--"]:
        rest = rest[1:]
    sys.argv = ["core.cli"] + rest
    legacy()
    return 0


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(
        prog="jobiee", description="Find relevant jobs, tailor resume, apply with approval."
    )
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("onboard", help="Tell about yourself (interactive)")
    s.set_defaults(fn=cmd_onboard)
    s = sub.add_parser("jobs", help="Fetch + rank relevant jobs")
    s.add_argument("--top", type=int, default=20)
    s.add_argument("--live", action="store_true", help="Also run live scrapers (slow)")
    s.add_argument("--live-timeout", type=float, default=25, help="Global live-scrape deadline in seconds")
    s.add_argument("--live-per-source-cap", type=int, default=30, help="Max live jobs kept per source")
    s.add_argument("--cheap-min", type=int, default=20, help="Min cheap score_job to keep")
    s.add_argument("--out", default="", help="Save ranked JSON")
    s.set_defaults(fn=cmd_jobs)
    s = sub.add_parser("tailor", help="Customize resume for a JD")
    s.add_argument("--jd", default="", help="JD file path or raw text (or stdin)")
    s.add_argument("--out", default="tailored_resume.md")
    s.set_defaults(fn=cmd_tailor)
    s = sub.add_parser("outreach", help="Generate outreach email (never sends)")
    s.add_argument("--company", required=True, help="Target company")
    s.add_argument("--to", default="Hiring Team", help="Recipient name/team")
    s.add_argument("--role", default="", help="Target role (default: first profile role)")
    s.add_argument("--jd", default="", help="JD file path or raw text (optional)")
    s.add_argument("--out", default="", help="Output markdown (default outreach-<company>.md)")
    s.set_defaults(fn=cmd_outreach)
    s = sub.add_parser("dashboard", help="Launch web UI")
    s.add_argument("--port", type=int, default=8000)
    s.set_defaults(fn=cmd_dashboard)
    s = sub.add_parser("tui", help="Interactive approve screen (OpenTUI; needs .[tui] + TTY)")
    s.add_argument("--top", type=int, default=20)
    s.add_argument("--save", default="", help="Where approved JSON goes (default ~/.jobiee/approved.json)")
    s.set_defaults(fn=cmd_tui)
    s = sub.add_parser("pipeline", help="Legacy full pipeline passthrough")
    s.add_argument("rest", nargs=argparse.REMAINDER)
    s.set_defaults(fn=cmd_pipeline)
    return ap


def cmd_tui(args) -> int:
    try:
        import opentui  # noqa: F401
    except Exception:
        print(
            'TUI needs `pip install -e ".[tui]"` (requires Python >=3.12); '
            "plain `jobiee jobs` works without it. Falling back to `jobiee jobs`:"
        )
        return int(cmd_jobs(args) or 0)
    if not sys.stdout.isatty() or not sys.stdin.isatty():
        print(
            "TUI needs a real terminal (not a pipe/redirect); "
            "run in a real terminal or use `jobiee jobs` instead. Falling back:"
        )
        return int(cmd_jobs(args) or 0)
    from job_matcher import rank_jobs
    from jobiee_tui import run_tui
    from profile_store import load_profile

    profile = load_profile().to_dict()
    jobs = rank_jobs(profile, _sample_jobs(), top_n=args.top)
    try:
        return int(run_tui(profile, jobs, save_path=args.save) or 0)
    except RuntimeError as e:
        msg = str(e)
        if "opentui" in msg.lower():
            print(
                'TUI needs `pip install -e ".[tui]"` (requires Python >=3.12); '
                f"plain `jobiee jobs` works without it. Falling back ({msg}):"
            )
        elif "tty" in msg.lower():
            print(
                f"TUI needs a real terminal ({msg}); "
                "run in a real terminal or use `jobiee jobs` instead. Falling back:"
            )
        else:
            _print(f"[yellow]{msg}. Falling back:[/yellow]" if RICH_OK else f"{msg}. Falling back:")
        return int(cmd_jobs(args) or 0)


def main(argv=None) -> int:
    ap = build_parser()
    args = ap.parse_args(argv)
    return int(args.fn(args) or 0)


if __name__ == "__main__":
    raise SystemExit(main())
