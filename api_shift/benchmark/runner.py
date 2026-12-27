"""Hosted-model benchmark runner with deterministic static scoring.

The runner never executes uploaded or generated Python source code.
"""

from __future__ import annotations

import ast
import csv
import json
import re
import uuid
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Iterable

from api_shift.benchmark.cases import build_benchmark_cases
from api_shift.migration.analyzer import analyze_python
from api_shift.migration.prompts import SYSTEM_PROMPT, build_user_prompt
from api_shift.migration.validator import check_generated_code, parse_migration_result

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CASES_PATH = PROJECT_ROOT / "data" / "benchmark" / "requests_to_httpx_v1.jsonl"
DEFAULT_OUTPUT_DIR = PROJECT_ROOT / "outputs" / "benchmark"


def load_benchmark_cases(path: str | Path | None = None) -> list[dict[str, Any]]:
    """Load versioned benchmark cases from JSONL; generate only if path is absent."""
    source = Path(path) if path else DEFAULT_CASES_PATH
    if not source.exists():
        return build_benchmark_cases()
    cases: list[dict[str, Any]] = []
    with source.open("r", encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            try:
                item = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"Invalid JSONL at line {line_number}: {exc}") from exc
            required = {"case_id", "category", "source_code", "required_patterns", "forbidden_patterns", "risk_terms"}
            missing = required - item.keys()
            if missing:
                raise ValueError(f"Benchmark case on line {line_number} is missing: {sorted(missing)}")
            cases.append(item)
    ids = [item["case_id"] for item in cases]
    if len(ids) != len(set(ids)):
        raise ValueError("Benchmark case IDs must be unique.")
    return cases


def select_balanced_cases(
    cases: list[dict[str, Any]],
    categories: Iterable[str] | None = None,
    limit: int | None = None,
) -> list[dict[str, Any]]:
    """Select cases round-robin across chosen categories to avoid category bias."""
    chosen_categories = list(dict.fromkeys(categories or [case["category"] for case in cases]))
    grouped = {
        category: [case for case in cases if case["category"] == category]
        for category in chosen_categories
    }
    selected: list[dict[str, Any]] = []
    max_depth = max((len(items) for items in grouped.values()), default=0)
    for depth in range(max_depth):
        for category in chosen_categories:
            if depth < len(grouped[category]):
                selected.append(grouped[category][depth])
                if limit is not None and len(selected) >= limit:
                    return selected
    return selected


def _defined_symbols(source: str) -> set[str]:
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return set()
    return {
        node.name
        for node in ast.walk(tree)
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
    }


def _legacy_requests_imports(source: str) -> list[str]:
    try:
        analysis = analyze_python(source)
    except SyntaxError:
        return []
    return sorted(
        name for name in analysis.imports
        if name == "requests" or name.startswith("requests.")
    )


def score_migration(case: dict[str, Any], raw_response: str) -> dict[str, Any]:
    """Parse and score a single model response. The generated code is not executed."""
    try:
        migration = parse_migration_result(raw_response)
    except Exception as exc:
        return {
            "parsed": False,
            "parse_error": str(exc),
            "syntax_valid": False,
            "legacy_free": False,
            "required_pattern_rate": 0.0,
            "forbidden_pattern_rate": 0.0,
            "symbol_preservation_rate": 0.0,
            "risk_warning_rate": 0.0,
            "target_api_issue_count": None,
            "case_pass": False,
            "score": 0.0,
            "migration_status": None,
            "migrated_code": "",
            "warnings": [],
        }

    code = migration.migrated_code
    checks = check_generated_code(code, original_source_code=case["source_code"])
    legacy_imports = _legacy_requests_imports(code)

    required = case.get("required_patterns", [])
    required_hits = [bool(re.search(pattern, code, flags=re.IGNORECASE | re.MULTILINE)) for pattern in required]
    required_rate = sum(required_hits) / len(required_hits) if required_hits else 1.0

    forbidden = case.get("forbidden_patterns", [])
    forbidden_hits = [bool(re.search(pattern, code, flags=re.IGNORECASE | re.MULTILINE)) for pattern in forbidden]
    forbidden_rate = sum(forbidden_hits) / len(forbidden_hits) if forbidden_hits else 0.0
    forbidden_clean_rate = 1.0 - forbidden_rate

    original_symbols = _defined_symbols(case["source_code"])
    migrated_symbols = _defined_symbols(code)
    symbol_rate = (
        len(original_symbols & migrated_symbols) / len(original_symbols)
        if original_symbols else 1.0
    )

    warning_text = " ".join(migration.warnings).lower()
    risk_terms = case.get("risk_terms", [])
    risk_hits = [term.lower() in warning_text for term in risk_terms]
    risk_rate = sum(risk_hits) / len(risk_hits) if risk_hits else 1.0

    syntax_score = 1.0 if checks.syntax_valid else 0.0
    legacy_free = not legacy_imports
    target_issue_free = not checks.target_api_issues

    # Transparent, fixed weighting. Report the component metrics beside the total.
    score = 100.0 * (
        0.30 * syntax_score
        + 0.20 * (1.0 if legacy_free else 0.0)
        + 0.20 * required_rate
        + 0.10 * forbidden_clean_rate
        + 0.10 * symbol_rate
        + 0.10 * risk_rate
    )
    case_pass = bool(
        checks.syntax_valid
        and legacy_free
        and required_rate == 1.0
        and forbidden_clean_rate == 1.0
        and target_issue_free
        and symbol_rate == 1.0
    )

    return {
        "parsed": True,
        "parse_error": None,
        "syntax_valid": checks.syntax_valid,
        "syntax_error": checks.syntax_error,
        "legacy_free": legacy_free,
        "legacy_imports": legacy_imports,
        "required_pattern_rate": round(required_rate, 4),
        "required_pattern_hits": required_hits,
        "forbidden_pattern_rate": round(forbidden_rate, 4),
        "symbol_preservation_rate": round(symbol_rate, 4),
        "original_symbols": sorted(original_symbols),
        "missing_symbols": sorted(original_symbols - migrated_symbols),
        "risk_warning_rate": round(risk_rate, 4),
        "risk_warning_hits": risk_hits,
        "target_api_issue_count": len(checks.target_api_issues),
        "target_api_issues": checks.target_api_issues,
        "semantic_review_items": checks.semantic_review_items,
        "case_pass": case_pass,
        "score": round(score, 2),
        "migration_status": migration.migration_status,
        "migrated_code": code,
        "warnings": migration.warnings,
    }


def run_benchmark(
    provider_name: str,
    *,
    cases: list[dict[str, Any]] | None = None,
    categories: Iterable[str] | None = None,
    limit: int | None = 8,
    output_dir: str | Path | None = None,
    progress_callback: Callable[[int, int, str], None] | None = None,
) -> dict[str, Any]:
    """Run the same held-out cases through a hosted provider and save reports."""
    all_cases = cases if cases is not None else load_benchmark_cases()
    selected = select_balanced_cases(all_cases, categories=categories, limit=limit)
    if not selected:
        raise ValueError("No benchmark cases selected. Choose at least one category.")

    # Lazy import keeps metric/unit tests independent of provider SDK installation.
    from api_shift.providers.factory import create_provider

    provider = create_provider(provider_name)
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "_" + uuid.uuid4().hex[:6]
    records: list[dict[str, Any]] = []
    total = len(selected)

    for index, case in enumerate(selected, start=1):
        try:
            analysis = analyze_python(case["source_code"])
            prompt = build_user_prompt(
                case["source_code"],
                f"{case['case_id']}.py",
                analysis=analysis,
            )
            response = provider.generate(system_prompt=SYSTEM_PROMPT, user_prompt=prompt)
            scored = score_migration(case, response.text)
            record = {
                "run_id": run_id,
                "case_id": case["case_id"],
                "category": case["category"],
                "difficulty": case.get("difficulty", "unspecified"),
                "provider": response.provider,
                "model": response.model,
                "latency_seconds": round(response.latency_seconds, 4),
                "input_tokens": response.input_tokens,
                "output_tokens": response.output_tokens,
                "error": None,
                **scored,
            }
        except Exception as exc:  # A failed case should not discard the rest of the run.
            record = {
                "run_id": run_id,
                "case_id": case["case_id"],
                "category": case["category"],
                "difficulty": case.get("difficulty", "unspecified"),
                "provider": provider_name,
                "model": getattr(provider, "model", "unknown"),
                "latency_seconds": None,
                "input_tokens": None,
                "output_tokens": None,
                "error": f"{type(exc).__name__}: {exc}",
                "parsed": False,
                "syntax_valid": False,
                "legacy_free": False,
                "required_pattern_rate": 0.0,
                "forbidden_pattern_rate": 0.0,
                "symbol_preservation_rate": 0.0,
                "risk_warning_rate": 0.0,
                "target_api_issue_count": None,
                "case_pass": False,
                "score": 0.0,
                "migration_status": None,
                "migrated_code": "",
                "warnings": [],
            }
        records.append(record)
        if progress_callback:
            progress_callback(index, total, case["case_id"])

    successful = [row for row in records if row.get("parsed")]
    latencies = [row["latency_seconds"] for row in records if row.get("latency_seconds") is not None]
    scores = [row.get("score", 0.0) for row in records]
    category_summaries: dict[str, dict[str, float | int]] = {}
    for category in dict.fromkeys(row["category"] for row in records):
        subset = [row for row in records if row["category"] == category]
        category_summaries[category] = {
            "cases": len(subset),
            "pass_rate": round(sum(bool(row.get("case_pass")) for row in subset) / len(subset), 4),
            "mean_score": round(sum(row.get("score", 0.0) for row in subset) / len(subset), 2),
        }

    input_token_values = [row["input_tokens"] for row in records if isinstance(row.get("input_tokens"), int)]
    output_token_values = [row["output_tokens"] for row in records if isinstance(row.get("output_tokens"), int)]
    summary = {
        "run_id": run_id,
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "provider": provider_name,
        "model": records[0]["model"] if records else "unknown",
        "case_count": len(records),
        "parsed_count": len(successful),
        "total_input_tokens": sum(input_token_values) if input_token_values else None,
        "total_output_tokens": sum(output_token_values) if output_token_values else None,
        "pass_count": sum(bool(row.get("case_pass")) for row in records),
        "pass_rate": round(sum(bool(row.get("case_pass")) for row in records) / len(records), 4),
        "mean_score": round(sum(scores) / len(scores), 2),
        "syntax_pass_rate": round(sum(bool(row.get("syntax_valid")) for row in records) / len(records), 4),
        "legacy_free_rate": round(sum(bool(row.get("legacy_free")) for row in records) / len(records), 4),
        "mean_latency_seconds": round(sum(latencies) / len(latencies), 4) if latencies else None,
        "category_summaries": category_summaries,
        "score_weights": {
            "syntax_validity": 0.30,
            "no_legacy_requests_imports": 0.20,
            "required_target_patterns": 0.20,
            "absence_of_forbidden_patterns": 0.10,
            "symbol_preservation": 0.10,
            "risk_warning_coverage": 0.10,
        },
        "benchmark_notice": "Held-out evaluation data. Do not use these cases for fine-tuning.",
    }

    destination = Path(output_dir) if output_dir else DEFAULT_OUTPUT_DIR
    run_folder = destination / run_id
    run_folder.mkdir(parents=True, exist_ok=True)
    (run_folder / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    (run_folder / "results.json").write_text(json.dumps(records, indent=2), encoding="utf-8")

    csv_fields = [
        "case_id", "category", "provider", "model", "parsed", "syntax_valid",
        "legacy_free", "required_pattern_rate", "forbidden_pattern_rate",
        "symbol_preservation_rate", "risk_warning_rate", "target_api_issue_count",
        "case_pass", "score", "latency_seconds", "input_tokens", "output_tokens", "error",
    ]
    with (run_folder / "results.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=csv_fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(records)

    return {"summary": summary, "records": records, "output_dir": str(run_folder)}
