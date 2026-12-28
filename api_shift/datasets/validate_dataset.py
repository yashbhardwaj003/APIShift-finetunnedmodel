"""Validate generated API Shift SFT JSONL splits."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from api_shift.datasets.builder import validate_records


def _load_jsonl(path: Path) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    with path.open(encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            try:
                records.append(json.loads(line))
            except json.JSONDecodeError as exc:
                raise ValueError(f"{path}:{line_number}: invalid JSON: {exc}") from exc
    return records


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate API Shift dataset files")
    parser.add_argument("--dataset-dir", default="data/finetune/v1")
    parser.add_argument("--benchmark-jsonl", default=None)
    args = parser.parse_args()
    dataset_dir = Path(args.dataset_dir)
    records = _load_jsonl(dataset_dir / "all.jsonl")
    report = validate_records(records, benchmark_path=args.benchmark_jsonl)
    (dataset_dir / "validation_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    if not report["valid"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
