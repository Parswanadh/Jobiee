"""Jobiee interactive TUI (OpenTUI) — approve jobs with the keyboard.

Progressive enhancement: needs `pip install -e ".[tui]"` (opentui, Python 3.12+)
and a TTY. Without either, `jobiee tui` prints a fallback pointing at
`jobiee jobs` (Rich table / plain text). Pure helpers stay import-safe.
"""

from __future__ import annotations


def format_job_row(job: dict, selected: bool, approved: bool) -> str:
    """One plain-text row. Pure — unit-tested without opentui."""
    cursor = ">" if selected else " "
    check = "[x]" if approved else "[ ]"
    score = job.get("match_score", job.get("final_score", 0))
    title = str(job.get("title", "?"))[:34]
    company = str(job.get("company", "?"))[:22]
    matched = ",".join(job.get("matched", [])[:3])
    return f"{cursor} {check} {score:>3} {title:<34} {company:<22} {matched}"


def toggle_approved(approved: set[int], idx: int) -> set[int]:
    """Toggle membership. Pure — unit-tested without opentui."""
    out = set(approved)
    if idx in out:
        out.discard(idx)
    else:
        out.add(idx)
    return out


def build_app(
    profile: dict,
    jobs: list[dict],
    approved: set[int] | None = None,
    save_path: str = "",
):
    """Build the OpenTUI App component without needing a TTY.

    Headless-testable: render the returned ``App`` with opentui's
    ``test_render`` (never the real ``render()``). ``run_tui`` reuses this
    so the tested tree is the shipped tree.

    Returns ``(App, state)`` where ``state`` holds the signals/key-handler
    used by ``run_tui``.
    """
    from opentui import Box, Signal, Text, component

    name = profile.get("full_name") or "you"
    selected = Signal(0, name="selected")
    approved_set: set[int] = set(approved or ())
    tick = Signal(0, name="tick")
    status = Signal("space=approve  enter=save+quit  q=quit", name="status")

    def rows() -> str:
        tick()  # subscribe: re-render on approve/save
        lines = []
        for i, j in enumerate(jobs):
            lines.append(format_job_row(j, i == selected(), i in approved_set))
        return "\n".join(lines)

    def header() -> str:
        tick()  # subscribe
        return f"Jobiee for {name} — {len(approved_set)}/{len(jobs)} approved"

    @component
    def App():
        return Box(
            Text(header),
            Text(rows),
            Text(lambda: status()),
            padding=1,
            border=True,
            gap=1,
        )

    def on_key(event):
        from opentui import use_renderer

        key = getattr(event, "name", "") or ""
        if key in ("q", "escape"):
            use_renderer().stop()
        elif key in ("up", "k"):
            selected.set(max(0, selected() - 1))
        elif key in ("down", "j"):
            selected.set(min(max(0, len(jobs) - 1), selected() + 1))
        elif key in (" ", "space"):
            approved_set.symmetric_difference_update({selected()})
            tick.set(tick() + 1)
        elif key in ("enter", "return"):
            try:
                import json

                from profile_store import home_dir

                out = str(save_path or (home_dir() / "approved.json"))
                picked = [jobs[i] for i in sorted(approved_set)] or jobs[:1]
                with open(out, "w", encoding="utf-8") as f:
                    json.dump(picked, f, indent=2, ensure_ascii=False)
                status.set(f"saved {len(picked)} approved -> {out}")
            except Exception as e:
                status.set(f"save failed: {e}")
            tick.set(tick() + 1)

    state = {
        "selected": selected,
        "approved": approved_set,
        "tick": tick,
        "status": status,
        "on_key": on_key,
    }
    return App, state


def run_tui(profile: dict, jobs: list[dict], save_path: str = "") -> int:
    """Open the OpenTUI screen. Returns 0 on clean quit. Raises RuntimeError without TTY/opentui."""
    import sys

    if not sys.stdin.isatty():
        raise RuntimeError("no TTY — use `jobiee jobs` instead")
    try:
        from opentui import render, use_keyboard
    except Exception as e:
        raise RuntimeError(f"opentui not installed — `pip install -e \".[tui]\"` ({e})")

    import asyncio

    App, state = build_app(profile, jobs, save_path=save_path)

    async def _main():
        use_keyboard(state["on_key"])
        await render(App)

    asyncio.run(_main())
    return 0
