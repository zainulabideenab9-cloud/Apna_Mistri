#!/usr/bin/env python3
"""Validate the Apna Mistri seed directory and print a JSON report."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def main() -> int:
    repository_root = Path(__file__).resolve().parents[1]
    server_dir = repository_root / "server"
    if str(server_dir) not in sys.path:
        sys.path.insert(0, str(server_dir))

    from app.database.csv_validation import validate_seed_directory

    parser = argparse.ArgumentParser(description="Validate Apna Mistri seed CSV files.")
    parser.add_argument(
        "--seed-dir",
        default=str(Path("server") / "data" / "seed"),
        help="Directory containing job_categories.csv and lahore_areas.csv.",
    )
    args = parser.parse_args()
    report = validate_seed_directory(args.seed_dir)
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
