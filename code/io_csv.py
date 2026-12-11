"""Load deletion requests and write output.csv in the grader contract."""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

OUTPUT_FIELDNAMES = ("case_id", "deletion_status", "steps_json")
REQUEST_FIELDNAMES = (
    "case_id",
    "email",
    "requested_at",
    "reported_status",
    "reported_at",
    "audit_at",
    "request_text",
)


def load_deletion_requests(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        missing = [name for name in REQUEST_FIELDNAMES if name not in (reader.fieldnames or [])]
        if missing:
            raise ValueError(f"deletion_requests.csv missing columns: {missing}")
        rows = [dict(row) for row in reader]
    if not rows:
        raise ValueError("deletion_requests.csv has no data rows")
    return rows


def encode_steps_json(steps: Sequence[Mapping[str, Any]] | None) -> str:
    payload = [] if steps is None else list(steps)
    return json.dumps(payload, separators=(",", ":"), ensure_ascii=False)


def write_output_csv(path: Path, rows: Iterable[Mapping[str, Any]]) -> int:
    ordered = sorted(rows, key=lambda row: str(row["case_id"]))
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=list(OUTPUT_FIELDNAMES),
            extrasaction="ignore",
            quoting=csv.QUOTE_MINIMAL,
        )
        writer.writeheader()
        count = 0
        for row in ordered:
            writer.writerow(
                {
                    "case_id": row["case_id"],
                    "deletion_status": row["deletion_status"],
                    "steps_json": row["steps_json"]
                    if isinstance(row.get("steps_json"), str)
                    else encode_steps_json(row.get("steps_json")),
                }
            )
            count += 1
    return count
