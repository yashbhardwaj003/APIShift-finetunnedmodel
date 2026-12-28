"""Small command-line dataset inspector."""

from __future__ import annotations

import argparse
import json
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser(description="Inspect API Shift SFT examples")
    parser.add_argument("--file", default="data/finetune/v1/train.jsonl")
    parser.add_argument("--count", type=int, default=3)
    args = parser.parse_args()
    path = Path(args.file)
    with path.open(encoding="utf-8") as handle:
        for index, line in enumerate(handle):
            if index >= args.count:
                break
            row = json.loads(line)
            answer = json.loads(row["messages"][2]["content"])
            print(f"\n[{row['id']}] category={row['category']} split={row['split']} status={answer['migration_status']}")
            print("SOURCE:\n" + row["source_code"])
            print("TARGET:\n" + answer["migrated_code"])
            print("WARNINGS:", answer["warnings"])


if __name__ == "__main__":
    main()
