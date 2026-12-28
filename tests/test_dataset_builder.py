from __future__ import annotations

import json

from api_shift.datasets.builder import build_records, validate_records


def test_builds_150_examples_with_expected_splits():
    records = build_records()
    report = validate_records(records)
    assert report["valid"], report["errors"]
    assert report["record_count"] == 150
    assert report["split_counts"] == {
        "train": 90,
        "validation": 30,
        "internal_test": 30,
    }
    assert report["pattern_family_count"] == 50


def test_each_category_is_balanced_across_splits():
    records = build_records()
    for category in {row["category"] for row in records}:
        subset = [row for row in records if row["category"] == category]
        counts = {split: sum(row["split"] == split for row in subset)
                  for split in ("train", "validation", "internal_test")}
        assert counts == {"train": 9, "validation": 3, "internal_test": 3}


def test_assistant_response_matches_target_code():
    records = build_records()
    for row in records:
        answer = json.loads(row["messages"][2]["content"])
        assert answer["migrated_code"] == row["target_code"]
        assert answer["migration_status"] in {"completed", "partial", "needs_review"}


def test_pattern_families_do_not_leak_between_splits():
    records = build_records()
    groups = {}
    for row in records:
        groups.setdefault(row["pattern_group"], set()).add(row["split"])
    assert all(len(splits) == 1 for splits in groups.values())


def test_client_only_max_redirects_is_not_passed_to_top_level_helpers():
    import ast

    records = build_records()
    for row in records:
        tree = ast.parse(row["target_code"])
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            func = node.func
            if (
                isinstance(func, ast.Attribute)
                and isinstance(func.value, ast.Name)
                and func.value.id == "httpx"
                and func.attr in {"get", "post", "put", "patch", "delete", "head", "options", "request", "stream"}
            ):
                assert "max_redirects" not in {kw.arg for kw in node.keywords}, row["id"]


def test_httpx_call_keywords_match_supported_api_signatures():
    import ast
    import inspect
    import pytest

    httpx = pytest.importorskip("httpx")
    api_objects = {
        "httpx.get": httpx.get,
        "httpx.post": httpx.post,
        "httpx.put": httpx.put,
        "httpx.patch": httpx.patch,
        "httpx.delete": httpx.delete,
        "httpx.stream": httpx.stream,
        "httpx.Client": httpx.Client,
        "httpx.AsyncClient": httpx.AsyncClient,
        "httpx.HTTPTransport": httpx.HTTPTransport,
        "httpx.Timeout": httpx.Timeout,
        "httpx.BasicAuth": httpx.BasicAuth,
        "httpx.DigestAuth": httpx.DigestAuth,
    }
    # Client methods share their public keyword surface with AsyncClient methods.
    for method_name in ("get", "post", "put", "patch", "delete"):
        api_objects[f"client.{method_name}"] = getattr(httpx.Client, method_name)

    def dotted_name(node):
        if isinstance(node, ast.Name):
            return node.id
        if isinstance(node, ast.Attribute):
            prefix = dotted_name(node.value)
            return f"{prefix}.{node.attr}" if prefix else node.attr
        return ""

    for row in build_records():
        tree = ast.parse(row["target_code"])
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            name = dotted_name(node.func)
            signature_key = name
            if name.startswith("client."):
                signature_key = name
            if signature_key not in api_objects:
                continue
            accepted = set(inspect.signature(api_objects[signature_key]).parameters)
            supplied = {kw.arg for kw in node.keywords if kw.arg is not None}
            assert supplied <= accepted, (
                row["id"], signature_key, sorted(supplied - accepted)
            )
