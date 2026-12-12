#!/usr/bin/env python3
"""One command that runs every automated parity/schema gate.

    python tools/run_gates.py          # full gate set (needs data/*.db)
    python tools/run_gates.py --fast   # skip the real-DB audit harness

Steps (order matters: suites first, byte-level checks after):
  1. pytest app suite             (includes tests/test_schema_gate.py:
                                   fixture fidelity, dataset subset-of-
                                   production, every query fn on production
                                   shape)
  2. pytest parity harness        (regenerates the baseline, then it is
                                   diffed in step 4)
  3. committed-baseline diff      (the parity capture must not change — a
                                   diff means an intentional contract change
                                   that must be reviewed + committed)
  4. PRD scope gate              (PRD structure invariants; always runs,
                                 including hosted CI without data/*.db)
  5. production query audit       (Python harness on COPIES of the real
                                 data/*.db, every query branch;
                                 auto-skipped with a warning when data/
                                 is absent, e.g. hosted CI)

Exit 0 only when everything ran (or explicitly skipped) clean.
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
BASELINE = REPO / "tests" / "parity" / "baseline" / "python.json"


def run(cmd: list[str], cwd: Path | None = None, env: dict | None = None) -> int:
    merged = dict(os.environ)
    merged.setdefault("PYTHONIOENCODING", "utf-8")
    if env:
        merged.update(env)
    printable = " ".join(str(c) for c in cmd)
    print(f"\n==> {printable}" + (f"   (cwd: {cwd.name})" if cwd else ""))
    result = subprocess.run(cmd, cwd=cwd, env=merged)
    if result.returncode != 0:
        print(f"FAILED (exit {result.returncode}): {printable}")
    return result.returncode


def main() -> int:
    parser = argparse.ArgumentParser(description="Run all parity/schema gates.")
    parser.add_argument("--fast", action="store_true",
                        help="skip the real-DB production audit harness")
    args = parser.parse_args()

    failures: list[str] = []
    skips: list[str] = []
    passed: list[str] = []

    def check(name: str, code: int) -> None:
        if code != 0:
            failures.append(name)
        else:
            passed.append(name)

    # Snapshot the baseline BEFORE the parity run (the harness regenerates it
    # in place in step 2); step 3 fails if the fresh capture differs.
    baseline_before = BASELINE.read_bytes() if BASELINE.exists() else None

    # ── 1. Python app suite (schema gates included) ────────────────────────
    check("pytest app suite",
          run([sys.executable, "-m", "pytest", "tests/", "-q",
               "--ignore=tests/parity"], cwd=REPO))

    # ── 2. Parity harness (regenerates the baseline) ───────────────────────
    check("pytest parity harness",
          run([sys.executable, "-m", "pytest", "tests/parity", "-q"], cwd=REPO))

    # ── 3. Committed baseline must equal the fresh capture ─────────────────
    if baseline_before is None:
        failures.append("baseline diff (tests/parity/baseline/python.json missing)")
    elif BASELINE.read_bytes() != baseline_before:
        failures.append(
            "baseline diff (parity capture changed — review + `make test-parity` "
            "+ commit the new tests/parity/baseline/python.json intentionally)"
        )

    # ── 4. PRD scope gate (doc gate; runs in CI even without data/*.db) ────
    check("PRD scope gate",
          run([sys.executable, "tools/check_prd_scope.py"], cwd=REPO))

    # ── 5. Production query audit on real DB copies ────────────────────────
    if args.fast:
        skips.append("production audit (--fast)")
    else:
        has_real_dbs = any((REPO / "data").glob("*.db"))
        if not has_real_dbs:
            skips.append("production audit (no data/*.db in this checkout)")
        else:
            check("python production audit",
                  run([sys.executable, "tools/audit_production_queries.py"], cwd=REPO))

    # ── Summary ─────────────────────────────────────────────────────────────
    print("\n" + "=" * 64)
    for p in passed:
        print(f"PASSED: {p}")
    for s in skips:
        print(f"SKIPPED: {s}")
    if failures:
        print(f"GATES FAILED: {', '.join(failures)}")
        return 1
    print("ALL GATES PASSED" + (" (with skips)" if skips else ""))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
