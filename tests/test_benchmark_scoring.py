from api_shift.benchmark.cases import build_benchmark_cases
from api_shift.benchmark.runner import score_migration


def test_scores_valid_httpx_migration_and_preserved_symbol():
    case = next(item for item in build_benchmark_cases() if item["case_id"] == "basic_01")
    response = '''{
      "migrated_code": "import httpx\\n\\ndef fetch_user(user_id):\\n    response = httpx.get(f'https://api.example.test/users/{user_id}', timeout=5, follow_redirects=True)\\n    response.raise_for_status()\\n    return response.json()",
      "changes": ["Migrated request helper"],
      "warnings": ["Configured timeout and redirect behavior"],
      "migration_status": "completed"
    }'''
    result = score_migration(case, response)
    assert result["parsed"] is True
    assert result["syntax_valid"] is True
    assert result["legacy_free"] is True
    assert result["symbol_preservation_rate"] == 1.0
    assert result["score"] > 70


def test_invalid_json_returns_zero_score_without_raising():
    case = build_benchmark_cases()[0]
    result = score_migration(case, "this is not JSON")
    assert result["parsed"] is False
    assert result["score"] == 0.0
    assert result["case_pass"] is False


def test_legacy_import_is_detected():
    case = build_benchmark_cases()[0]
    response = '''{"migrated_code":"import requests\\ndef fetch_user(user_id):\\n    return requests.get('https://api.example.test').json()", "changes":[], "warnings":[], "migration_status":"completed"}'''
    result = score_migration(case, response)
    assert result["legacy_free"] is False
    assert result["case_pass"] is False
