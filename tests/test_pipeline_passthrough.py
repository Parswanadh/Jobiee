"""Pipeline passthrough: `jobiee pipeline -- <legacy args>` strips one leading `--`."""

from __future__ import annotations

import sys
import types

import pytest

import jobiee


def test_pipeline_double_dash_help_exits_zero(monkeypatch):
    """`jobiee pipeline -- --stages discover-dev --help` delegates to legacy and exits 0."""
    monkeypatch.setattr(sys, "argv", ["jobiee"])
    with pytest.raises(SystemExit) as exc:
        jobiee.main(["pipeline", "--", "--stages", "discover-dev", "--help"])
    assert exc.value.code == 0


def test_cmd_pipeline_forwards_stage_args_without_separator(monkeypatch):
    """cmd_pipeline strips a single leading `--` before delegating to core.cli.main."""
    import core.cli as legacy_cli

    captured: dict = {}

    def fake_main():
        captured["argv"] = list(sys.argv)

    monkeypatch.setattr(legacy_cli, "main", fake_main)
    monkeypatch.setattr(sys, "argv", ["jobiee"])

    args = types.SimpleNamespace(rest=["--", "--stages", "discover-dev", "--limit", "5"])
    assert jobiee.cmd_pipeline(args) == 0
    assert captured["argv"] == ["core.cli", "--stages", "discover-dev", "--limit", "5"]
    assert captured["argv"][1] != "--"


def test_cmd_pipeline_without_leading_dashdash_unchanged(monkeypatch):
    """Args without the `--` separator pass through untouched."""
    import core.cli as legacy_cli

    captured: dict = {}

    def fake_main():
        captured["argv"] = list(sys.argv)

    monkeypatch.setattr(legacy_cli, "main", fake_main)
    monkeypatch.setattr(sys, "argv", ["jobiee"])

    args = types.SimpleNamespace(rest=["--stages", "discover-dev"])
    assert jobiee.cmd_pipeline(args) == 0
    assert captured["argv"] == ["core.cli", "--stages", "discover-dev"]
