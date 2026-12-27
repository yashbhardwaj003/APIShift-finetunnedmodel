"""Validate model response shape, Python syntax and common HTTPX migration hazards."""

import ast
import json
import re
from dataclasses import dataclass, field

from pydantic import ValidationError

from api_shift.migration.analyzer import analyze_python
from api_shift.schemas import MigrationResult


@dataclass
class GeneratedCodeChecks:
    # Original Stage 2 attributes remain available.
    syntax_valid: bool
    syntax_error: str | None
    legacy_requests_imports: list[str]
    target_api_issues: list[str] = field(default_factory=list)
    semantic_review_items: list[str] = field(default_factory=list)

    @property
    def migration_check_passed(self) -> bool:
        return self.syntax_valid and not self.legacy_requests_imports and not self.target_api_issues


def _strip_json_fence(raw_text: str) -> str:
    text = raw_text.strip()
    match = re.fullmatch(r"```(?:json)?\s*(.*?)\s*```", text, flags=re.IGNORECASE | re.DOTALL)
    return match.group(1).strip() if match else text


def parse_migration_result(raw_text: str) -> MigrationResult:
    cleaned = _strip_json_fence(raw_text)
    try:
        payload = json.loads(cleaned)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Model response was not valid JSON: {exc}") from exc
    try:
        result = MigrationResult.model_validate(payload)
    except ValidationError as exc:
        raise ValueError(f"Model response did not match MigrationResult: {exc}") from exc
    if not result.migrated_code.strip():
        raise ValueError("The model returned an empty migrated_code field.")
    return result


def _target_api_issues(source_code: str) -> list[str]:
    try:
        tree = ast.parse(source_code)
    except SyntaxError:
        return []
    issues: list[str] = []
    seen: set[tuple[str, int]] = set()
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        function_name = None
        if isinstance(node.func, ast.Name):
            function_name = node.func.id
        elif isinstance(node.func, ast.Attribute):
            function_name = node.func.attr
        keywords = {kw.arg for kw in node.keywords if kw.arg}
        line = getattr(node, "lineno", 0)
        if "allow_redirects" in keywords:
            key = ("allow_redirects", line)
            if key not in seen:
                seen.add(key)
                issues.append(
                    f"Line {line}: allow_redirects is a Requests-style argument; review HTTPX follow_redirects."
                )
        if "stream" in keywords and any(
            kw.arg == "stream" and isinstance(kw.value, ast.Constant) and kw.value.value is True
            for kw in node.keywords
        ):
            key = ("stream", line)
            if key not in seen:
                seen.add(key)
                issues.append(
                    f"Line {line}: stream=True is not the HTTPX streaming interface; use a stream context."
                )
        if "proxies" in keywords:
            key = ("proxies", line)
            if key not in seen:
                seen.add(key)
                issues.append(
                    f"Line {line}: proxies= requires HTTPX proxy/transport configuration review."
                )
        if keywords.intersection({"verify", "cert"}):
            key = ("tls", line)
            if key not in seen:
                seen.add(key)
                issues.append(
                    f"Line {line}: per-request verify/cert may not be valid HTTPX usage; configure the Client/transport."
                )
    return issues


def check_generated_code(
    source_code: str,
    original_source_code: str | None = None,
) -> GeneratedCodeChecks:
    try:
        ast.parse(source_code)
    except SyntaxError as exc:
        return GeneratedCodeChecks(
            syntax_valid=False,
            syntax_error=f"Line {exc.lineno}: {exc.msg}",
            legacy_requests_imports=[],
        )

    analysis = analyze_python(source_code)
    legacy_imports = sorted(
        name for name in analysis.imports
        if name == "requests" or name.startswith("requests.")
    )
    target_issues = _target_api_issues(source_code)
    semantic_items: list[str] = []

    if original_source_code:
        try:
            original_analysis = analyze_python(original_source_code)
        except SyntaxError:
            original_analysis = None
        if original_analysis and original_analysis.request_calls:
            if "redirect_default" in {item.code for item in original_analysis.findings}:
                semantic_items.append(
                    "Original Requests calls rely on default redirect behavior. Confirm the migrated HTTPX calls set follow_redirects=True where required."
                )
            if "timeout_default" in {item.code for item in original_analysis.findings}:
                semantic_items.append(
                    "Original Requests calls omit timeouts. HTTPX has a default timeout; confirm whether timeout=None is required for strict legacy parity or choose a finite timeout deliberately."
                )
            original_high = [item for item in original_analysis.findings if item.severity == "high"]
            if original_high:
                semantic_items.append(
                    f"The source contained {len(original_high)} high-risk migration finding(s). Verify every one is addressed or explicitly documented in the model warnings."
                )

    return GeneratedCodeChecks(
        syntax_valid=True,
        syntax_error=None,
        legacy_requests_imports=legacy_imports,
        target_api_issues=target_issues,
        semantic_review_items=semantic_items,
    )
