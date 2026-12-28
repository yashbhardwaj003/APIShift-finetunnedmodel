import json
import sys
from pathlib import Path

import pytest

TRAINING_DIR = Path(__file__).resolve().parents[1] / "training"
sys.path.insert(0, str(TRAINING_DIR))
from dataset_utils import read_jsonl, to_prompt_completion, validate_rows  # noqa: E402


class FakeTokenizer:
    eos_token = "<eos>"

    def apply_chat_template(self, messages, tokenize=False, add_generation_prompt=False):
        rendered = "|".join(f"{m['role']}:{m['content']}" for m in messages)
        return rendered + ("|assistant:" if add_generation_prompt else "")


def make_row(split="train"):
    answer = {
        "migrated_code": "import httpx\n",
        "changes": ["requests to httpx"],
        "warnings": [],
        "migration_status": "completed",
    }
    return {
        "id": "sample-1",
        "split": split,
        "source_code": "import requests\n",
        "target_code": "import httpx\n",
        "messages": [
            {"role": "system", "content": "System prompt"},
            {"role": "user", "content": "Migrate code"},
            {"role": "assistant", "content": json.dumps(answer)},
        ],
    }


def test_to_prompt_completion_uses_system_user_prompt_and_assistant_completion():
    result = to_prompt_completion(make_row()["messages"], FakeTokenizer())
    assert result["prompt"].startswith("system:System prompt|user:Migrate code|assistant:")
    assert '"migrated_code"' in result["completion"]
    assert result["completion"].endswith("<eos>")


def test_validate_rows_accepts_valid_row():
    validate_rows([make_row()], "train")


def test_validate_rows_rejects_split_mismatch():
    with pytest.raises(ValueError, match="declares split"):
        validate_rows([make_row("validation")], "train")


def test_validate_rows_rejects_bad_python_target():
    row = make_row()
    row["target_code"] = "def broken(:\n"
    with pytest.raises(ValueError, match="Python syntax error"):
        validate_rows([row], "train")


def test_read_jsonl_reads_rows(tmp_path):
    path = tmp_path / "sample.jsonl"
    path.write_text(json.dumps(make_row()) + "\n", encoding="utf-8")
    assert len(read_jsonl(path)) == 1
