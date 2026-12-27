import sys
import types
from types import SimpleNamespace

from api_shift.benchmark.cases import build_benchmark_cases
from api_shift.benchmark.runner import run_benchmark


class FakeProvider:
    model = "fake-test-model"

    def generate(self, system_prompt: str, user_prompt: str):
        return SimpleNamespace(
            text='''{
              "migrated_code": "import httpx\\n\\ndef fetch_user(user_id):\\n    response = httpx.get(f'https://api.example.test/users/{user_id}', timeout=5, follow_redirects=True)\\n    response.raise_for_status()\\n    return response.json()",
              "changes": ["Migrated Requests to HTTPX"],
              "warnings": ["Reviewed the timeout and redirect defaults."],
              "migration_status": "completed"
            }''',
            provider="fake",
            model=self.model,
            latency_seconds=0.01,
            input_tokens=100,
            output_tokens=50,
        )


def test_runner_saves_summary_and_csv_without_provider_sdk(monkeypatch, tmp_path):
    factory = types.ModuleType("api_shift.providers.factory")
    factory.create_provider = lambda provider_name: FakeProvider()
    monkeypatch.setitem(sys.modules, "api_shift.providers.factory", factory)

    first_case = build_benchmark_cases()[0]
    result = run_benchmark(
        "fake",
        cases=[first_case],
        categories=[first_case["category"]],
        limit=1,
        output_dir=tmp_path,
    )

    assert result["summary"]["case_count"] == 1
    assert result["summary"]["parsed_count"] == 1
    assert result["summary"]["total_input_tokens"] == 100
    assert result["summary"]["total_output_tokens"] == 50
    assert (tmp_path / result["summary"]["run_id"] / "summary.json").exists()
    assert (tmp_path / result["summary"]["run_id"] / "results.csv").exists()
