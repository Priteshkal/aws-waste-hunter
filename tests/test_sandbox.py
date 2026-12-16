"""End-to-end: the real CLI scans a fake AWS account served by moto. Skipped without moto."""

from __future__ import annotations

import collections
import json
import os
import sys
from pathlib import Path

import pytest

pytest.importorskip("moto.server")
pytest.importorskip("freezegun")

sys.path.insert(0, str(Path(__file__).parent / "sandbox"))
import moto_sandbox as sb  # noqa: E402


def test_scan_env_never_inherits_real_credentials(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("AWS_PROFILE", "prod")
    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "AKIAREALKEY")
    env = sb.scan_env("http://127.0.0.1:1", tmp_path)
    assert "AWS_PROFILE" not in env and env["AWS_ACCESS_KEY_ID"] == "testing"
    assert env["AWS_SHARED_CREDENTIALS_FILE"] == os.devnull


def test_every_seeded_check_is_found_and_decoys_are_not(tmp_path: Path) -> None:
    out = tmp_path / "report.json"
    assert sb.main(["--out", str(out)]) == 0
    report = json.loads(out.read_text())
    counts = collections.Counter(f["check_id"] for f in report["findings"])
    assert dict(counts) == sb.EXPECTED
    assert report["errors"] == []
    names = {f["resource_id"] for f in report["findings"]}
    assert "prod-web-alb" not in names and "/aws/lambda/healthy" not in names
    total = sum(f["estimated_savings_usd"] or 0 for f in report["findings"])
    assert report["total_estimated_monthly_savings_usd"] == pytest.approx(total, abs=0.01)
