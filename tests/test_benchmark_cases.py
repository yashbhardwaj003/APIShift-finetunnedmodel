import ast
from collections import Counter

from api_shift.benchmark.cases import build_benchmark_cases
from api_shift.benchmark.runner import select_balanced_cases


def test_benchmark_contains_80_unique_syntactically_valid_cases():
    cases = build_benchmark_cases()
    assert len(cases) == 80
    assert len({case["case_id"] for case in cases}) == 80
    for case in cases:
        ast.parse(case["source_code"])


def test_benchmark_has_ten_cases_per_category():
    counts = Counter(case["category"] for case in build_benchmark_cases())
    assert len(counts) == 8
    assert set(counts.values()) == {10}


def test_balanced_selection_round_robins_categories():
    cases = build_benchmark_cases()
    selected = select_balanced_cases(cases, limit=8)
    assert len(selected) == 8
    assert len({case["category"] for case in selected}) == 8


def test_category_filter_is_respected():
    cases = build_benchmark_cases()
    selected = select_balanced_cases(cases, categories=["basic_requests", "sessions_clients"], limit=5)
    assert len(selected) == 5
    assert {case["category"] for case in selected} <= {"basic_requests", "sessions_clients"}
