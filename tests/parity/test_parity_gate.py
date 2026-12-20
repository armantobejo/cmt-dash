"""P5 parity-gate mechanism tests.

Wires ``parity_gate.py`` into ``pytest tests/parity`` so every run exercises:
  * self-compare determinism (identical artifacts → no diff),
  * a doctored field that breaks checksum → exit 1,
  * a doctored + rehashed field → baseline diff → exit 3.
Independent of route-level parity (a separate, ongoing effort): these assert the
*mechanism* catches tampering and enforces the gate contract.
"""
from __future__ import annotations

import copy
import hashlib
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from compare_parity import compare  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
# Doctor the Laravel artifact and compare it against *itself*: the gate's
# mechanism must be testable independently of route-level parity (121 diffs vs
# the Python baseline are a separate, ongoing effort).
CAPTURE = REPO / "laravel" / "storage" / "app" / "parity" / "laravel.json"
GATE = REPO / "tools" / "parity_gate.py"


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _write(obj: dict, path: Path) -> None:
    path.write_text(json.dumps(obj, ensure_ascii=False), encoding="utf-8")


def _canon_hash(domains: dict) -> str:
    canonical = json.dumps(domains, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _first_status_path(domains: dict) -> tuple[str, str]:
    for domain, cases in domains.items():
        for case, sig in cases.items():
            if isinstance(sig, dict) and isinstance(sig.get("status"), int):
                return domain, case
    raise AssertionError("no status field found to doctor")


@pytest.mark.skipif(not CAPTURE.exists(), reason="parity:capture artifact not present")
def test_self_compare_identical_artifact_yields_no_diff(tmp_path: Path):
    """Two consecutive captures must be byte-for-byte identical (determinism)."""
    base = _load(CAPTURE)
    cand = tmp_path / "identical.json"
    _write(base, cand)
    assert compare(CAPTURE, cand) == []


@pytest.mark.skipif(not CAPTURE.exists(), reason="parity:capture artifact not present")
def test_doctored_field_breaks_checksum_gate_exit_1(
    tmp_path: Path,
):
    """Tamper one field without touching content_hash -> gate exits 1 (checksum mismatch)."""
    cand_obj = copy.deepcopy(_load(CAPTURE))
    domain, case = _first_status_path(cand_obj["domains"])
    cand_obj["domains"][domain][case]["status"] = 599
    # Keep captured_at within TTL so semantic invariants don't fire.
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    cand_obj["meta"]["captured_at"] = now
    cand = tmp_path / "doctored.json"
    _write(cand_obj, cand)

    proc = subprocess.run(
        ["python", str(GATE), str(cand), "--baseline", str(CAPTURE)],
        cwd=REPO, capture_output=True, text=True,
    )
    assert proc.returncode == 1, proc.stdout + proc.stderr
    assert "checksum mismatch" in proc.stdout


@pytest.mark.skipif(not CAPTURE.exists(), reason="parity:capture artifact not present")
def test_doctored_field_with_rehashed_checksum_gate_exit_3(
    tmp_path: Path,
):
    """Rehash after tampering -> checksum passes but baseline diff still bites (exit 3)."""
    cand_obj = copy.deepcopy(_load(CAPTURE))
    domain, case = _first_status_path(cand_obj["domains"])
    cand_obj["domains"][domain][case]["status"] = 599
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    cand_obj["meta"]["captured_at"] = now
    cand_obj["meta"]["content_hash"] = _canon_hash(cand_obj["domains"])
    cand = tmp_path / "doctored_rehashed.json"
    _write(cand_obj, cand)

    assert compare(CAPTURE, cand)  # non-empty diff list proves the diff mechanism works

    proc = subprocess.run(
        ["python", str(GATE), str(cand), "--baseline", str(CAPTURE)],
        cwd=REPO, capture_output=True, text=True,
    )
    assert proc.returncode == 3, proc.stdout + proc.stderr
    assert "baseline diff detected" in proc.stdout


if __name__ == "__main__":
    pytest.main([str(REPO / "tests" / "parity") + "/test_parity_gate.py", "-v"])
