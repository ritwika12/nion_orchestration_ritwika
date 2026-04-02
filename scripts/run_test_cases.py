"""
Run all cases in test_cases.json through the orchestration service (no HTTP server).

Usage (from project root):
    python scripts/run_test_cases.py

Optional: write maps to out/ as text files:
    python scripts/run_test_cases.py --write-out
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

# Project root = parent of scripts/
ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Nion test cases from test_cases.json")
    parser.add_argument(
        "--write-out",
        action="store_true",
        help="Write each orchestration map to out/MSG-xxx.txt",
    )
    args = parser.parse_args()

    path = ROOT / "test_cases.json"
    cases = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(cases, list):
        raise SystemExit("test_cases.json must be a JSON array of message objects")

    from app.wiring import build_orchestration_service

    svc = build_orchestration_service()
    out_dir = ROOT / "out"
    if args.write_out:
        out_dir.mkdir(exist_ok=True)

    for i, case in enumerate(cases, start=1):
        mid = case.get("message_id", f"case-{i}")
        banner = f"\n{'=' * 70}\nCASE {i}: {mid}\n{'=' * 70}\n"
        print(banner)
        text = svc.run(case)
        print(text)
        if args.write_out:
            safe = str(mid).replace("/", "-")
            (out_dir / f"{safe}.txt").write_text(text, encoding="utf-8")
            print(f"(wrote {out_dir / (safe + '.txt')})")


if __name__ == "__main__":
    main()
