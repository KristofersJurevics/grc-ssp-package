#!/usr/bin/env python3
"""Regenerate the package and run every check CI runs, in one command.

    python tools/verify.py

Steps, in order:
  1. tools/build_oscal.py      data/controls.json -> oscal/ssp.json
  2. tools/render_docs.py      data/controls.json -> generated sections of SSP.md and the SAR
  3. tools/render_heatmap.py   --check: docs/demo/coverage-heatmap.svg matches the data
  4. tools/check_oscal.py      OSCAL structural checks (not a schema validation)
  5. tools/check_consistency.py control IDs, POA&M, risk register, CSV agreement
  6. tools/check_links.py      relative Markdown files and heading fragments resolve
  7. tools/test_check_links.py offline link-checker regressions

The generators rewrite files in place. If either one changes a committed file,
that file was stale, and this script fails the same way CI's `git diff --exit-code`
step does. Exit code 0 means everything passed. Standard library only.
"""
from __future__ import annotations

import hashlib
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GENERATED = ["oscal/ssp.json", "ssp/SSP.md", "assessment/SAP-and-SAR.md"]
STEPS = [
    ["build_oscal.py"],
    ["render_docs.py"],
    ["render_heatmap.py", "--check"],
    ["check_oscal.py"],
    ["check_consistency.py"],
    ["check_links.py"],
    ["test_check_links.py"],
]


def digest(paths: list[str]) -> dict[str, str]:
    return {p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest() for p in paths}


def main() -> int:
    t0 = time.perf_counter()
    before = digest(GENERATED)
    failed = []
    for step in STEPS:
        print(f"--- {' '.join(step)}", flush=True)
        rc = subprocess.run([sys.executable, str(ROOT / "tools" / step[0]), *step[1:]], cwd=ROOT).returncode
        if rc != 0:
            failed.append(step[0])
    stale = [p for p, h in digest(GENERATED).items() if before[p] != h]
    if stale:
        print("--- generated files changed (they were stale; review and commit them):")
        for p in stale:
            print(f"    {p}")
        failed.append("stale generated files")
    secs = time.perf_counter() - t0
    if failed:
        print(f"FAIL {len(failed)} problem(s): {', '.join(failed)} ({secs:.1f}s)")
        return 1
    print(f"PASS {len(STEPS)} steps, generated files up to date ({secs:.1f}s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
