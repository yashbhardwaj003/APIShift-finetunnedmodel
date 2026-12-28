"""Dataset validation and prompt/completion formatting for API Shift SFT."""
from __future__ import annotations

import ast
import json
from pathlib import Path
from typing import Any, Iterable


REQUIRED_ROLES = ["system", "user", "assistant"]


def read_jsonl(path: str | Path) -> list[dict[str, Any]]:
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(f"Dataset file not found: {path}")
    rows: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as handle:
        for line_no, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"Invalid JSON at {path}:{line_no}: {exc}") from exc
            if not isinstance(row, dict):
                raise ValueError(f"Expected a JSON object at {path}:{line_no}")
            rows.append(row)
    return rows


def validate_rows(rows: Iterable[dict[str, Any]], expected_split: str) -> None:
    rows = list(rows)
    if not rows:
        raise ValueError(f"The {expected_split} split is empty.")

    seen_ids: set[str] = set()
    for index, row in enumerate(rows, start=1):
        row_id = str(row.get("id", ""))
        if not row_id:
            raise ValueError(f"Row {index} has no id.")
        if row_id in seen_ids:
            raise ValueError(f"Duplicate row id: {row_id}")
        seen_ids.add(row_id)

        if row.get("split") != expected_split:
            raise ValueError(
                f"Row {row_id} declares split={row.get('split')!r}; "
                f"expected {expected_split!r}."
            )

        messages = row.get("messages")
        if not isinstance(messages, list) or len(messages) != 3:
            raise ValueError(f"Row {row_id} must contain exactly 3 messages.")
        roles = [message.get("role") for message in messages if isinstance(message, dict)]
        if roles != REQUIRED_ROLES:
            raise ValueError(
                f"Row {row_id} must have roles {REQUIRED_ROLES}; found {roles}."
            )
        for message in messages:
            if not isinstance(message.get("content"), str) or not message["content"].strip():
                raise ValueError(f"Row {row_id} contains an empty/non-text message.")

        source = row.get("source_code", "")
        target = row.get("target_code", "")
        if not isinstance(source, str) or not isinstance(target, str):
            raise ValueError(f"Row {row_id} is missing source_code or target_code.")
        try:
            ast.parse(source)
            ast.parse(target)
        except SyntaxError as exc:
            raise ValueError(f"Python syntax error in row {row_id}: {exc}") from exc

        # Check that the assistant target is valid JSON with the expected app contract.
        try:
            answer = json.loads(messages[-1]["content"])
        except json.JSONDecodeError as exc:
            raise ValueError(f"Assistant response is not valid JSON in {row_id}: {exc}") from exc
        required = {"migrated_code", "changes", "warnings", "migration_status"}
        if not required.issubset(answer):
            raise ValueError(f"Assistant response in {row_id} is missing contract keys.")
        if not isinstance(answer["migrated_code"], str):
            raise ValueError(f"migrated_code must be a string in {row_id}.")


def to_prompt_completion(messages: list[dict[str, str]], tokenizer: Any) -> dict[str, str]:
    """Render system+user as prompt and assistant as completion, so SFT loss
    is applied to the assistant migration rather than the instruction text.
    """
    if [m.get("role") for m in messages] != REQUIRED_ROLES:
        raise ValueError("Each sample must contain system, user, assistant messages.")
    prompt = tokenizer.apply_chat_template(
        messages[:-1],
        tokenize=False,
        add_generation_prompt=True,
    )
    completion = messages[-1]["content"]
    eos = getattr(tokenizer, "eos_token", None)
    if eos and not completion.endswith(eos):
        completion += eos
    return {"prompt": prompt, "completion": completion}


def ensure_sequence_lengths(
    samples: Iterable[dict[str, str]], tokenizer: Any, max_seq_length: int
) -> list[tuple[int, int]]:
    """Fail rather than silently truncate any prompt/target pair."""
    lengths: list[tuple[int, int]] = []
    for index, sample in enumerate(samples, start=1):
        encoded = tokenizer(
            sample["prompt"] + sample["completion"],
            add_special_tokens=False,
            truncation=False,
        )
        token_count = len(encoded["input_ids"])
        if token_count > max_seq_length:
            raise ValueError(
                f"Example {index} requires {token_count} tokens, above "
                f"max_seq_length={max_seq_length}. Increase the sequence length "
                "or review the example; it will not be silently truncated."
            )
        lengths.append((len(tokenizer(sample["prompt"], add_special_tokens=False)["input_ids"]), token_count))
    return lengths
