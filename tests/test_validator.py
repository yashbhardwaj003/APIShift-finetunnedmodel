from api_shift.migration.validator import check_generated_code, parse_migration_result


def test_parses_valid_migration_result():
    raw = '''{"migrated_code":"import httpx\\nhttpx.get('https://example.test')","changes":["Updated import"],"warnings":[],"migration_status":"completed"}'''
    result = parse_migration_result(raw)
    assert "httpx" in result.migrated_code


def test_rejects_invalid_json():
    try:
        parse_migration_result("not json")
    except ValueError as exc:
        assert "valid JSON" in str(exc)
    else:
        raise AssertionError("Expected ValueError")


def test_detects_legacy_imports_and_target_mismatches():
    generated = "import requests\nimport httpx\nhttpx.get('https://example.test', allow_redirects=True, stream=True)\n"
    checks = check_generated_code(generated)
    assert checks.syntax_valid
    assert checks.legacy_requests_imports == ["requests"]
    assert any("follow_redirects" in item for item in checks.target_api_issues)
    assert any("stream context" in item for item in checks.target_api_issues)


def test_compares_source_semantic_defaults():
    original = "import requests\nrequests.get('https://example.test')\n"
    generated = "import httpx\nhttpx.get('https://example.test')\n"
    checks = check_generated_code(generated, original_source_code=original)
    assert any("redirect" in item.lower() for item in checks.semantic_review_items)
    assert any("timeout" in item.lower() for item in checks.semantic_review_items)
