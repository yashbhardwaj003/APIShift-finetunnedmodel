"""Validate the Stage 5 training and validation JSONL files before upload."""
from __future__ import annotations
import argparse
from pathlib import Path
from dataset_utils import read_jsonl, validate_rows


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir", type=Path, default=Path("data/finetune/v1"))
    args = parser.parse_args()
    train = read_jsonl(args.data_dir / "train.jsonl")
    validation = read_jsonl(args.data_dir / "validation.jsonl")
    validate_rows(train, "train")
    validate_rows(validation, "validation")
    if len(train) != 90 or len(validation) != 30:
        raise SystemExit(f"Unexpected split sizes: train={len(train)}, validation={len(validation)}")
    print("Dataset validation passed: 90 train, 30 validation examples.")

if __name__ == "__main__":
    main()
