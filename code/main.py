#!/usr/bin/env python3
"""Ghost Data Still Exists — deletion audit agent entry point."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from graph import run_case, uses_langgraph
from io_csv import load_deletion_requests, write_output_csv
from paths import DELETION_REQUESTS_PATH, OUTPUT_PATH, REPO_ROOT


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Audit deletion requests and write output.csv")
    parser.add_argument(
        "--requests",
        type=Path,
        default=DELETION_REQUESTS_PATH,
        help="Path to deletion_requests.csv",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=OUTPUT_PATH,
        help="Path to write output.csv (repository root by default)",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    requests_path = args.requests if args.requests.is_absolute() else REPO_ROOT / args.requests
    output_path = args.output if args.output.is_absolute() else REPO_ROOT / args.output

    requests = load_deletion_requests(requests_path)
    rows = [run_case(row) for row in requests]
    written = write_output_csv(output_path, rows)

    backend = "langgraph" if uses_langgraph() else "stdlib-stub"
    print(f"Wrote {written} rows to {output_path} (supervisor={backend})")
    if written != 518:
        print(f"warning: expected 518 evaluation rows, wrote {written}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
