"""Pluggable pipeline framework. Stage ABC + Pipeline runner with live progress."""

import json
import os
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any

PROGRESS_FILE = os.environ.get("PIPELINE_PROGRESS_FILE", "")


def _write_progress(stage: str, status: str, message: str = ""):
    if not PROGRESS_FILE:
        return
    try:
        with open(PROGRESS_FILE, "a") as f:
            f.write(json.dumps({"stage": stage, "status": status, "message": message, "ts": time.time()}) + "\n")
    except Exception:
        pass


def write_progress(stage: str, status: str, message: str = ""):
    """Public helper for non-Pipeline code to report progress."""
    _write_progress(stage, status, message)


@dataclass
class Context:
    """Shared state passed between stages. Stages read/write data dict."""
    config: dict = field(default_factory=dict)
    data: dict = field(default_factory=dict)


class Stage(ABC):
    """A pipeline stage. Override should_run() for conditional activation."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Short CLI name, e.g. 'discover-dev', 'export'."""
        ...

    def should_run(self, config: dict) -> bool:
        """Return True if this stage should run. Default: runs if name in config.stages."""
        stages = config.get("stages", [])
        return not stages or self.name in stages

    @abstractmethod
    def run(self, ctx: Context) -> None:
        """Execute this stage. Read/write ctx.data for cross-stage communication."""
        ...


class Pipeline:
    """Ordered list of stages. Runs each stage that should_run(). Writes progress to PIPELINE_PROGRESS_FILE."""

    def __init__(self, stages: list[Stage], config: dict):
        self._stages = [s for s in stages if s.should_run(config)]
        self._config = config

    def run(self) -> Context:
        """Run all stages sequentially. Returns Context with collected data."""
        ctx = Context(config=self._config)
        _write_progress("pipeline", "started", f"Running {len(self._stages)} stages")
        for stage in self._stages:
            print(f"[Pipeline] {stage.name}")
            _write_progress(stage.name, "running")
            try:
                stage.run(ctx)
                _write_progress(stage.name, "done")
            except Exception as e:
                _write_progress(stage.name, "error", str(e))
                print(f"  ERROR: {e}")
        _write_progress("pipeline", "done")
        return ctx
