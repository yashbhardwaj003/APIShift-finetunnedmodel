"""Alias-aware static inspection of Requests usage. Uploaded code is never executed."""

import ast
from collections import Counter
from dataclasses import asdict, dataclass, field


REQUEST_METHODS = {"get", "post", "put", "patch", "delete", "head", "options", "request"}
SESSION_CONSTRUCTORS = {"requests.Session", "requests.sessions.Session"}


@dataclass
class AnalysisFinding:
    code: str
    severity: str
    message: str
    line: int | None = None
    recommendation: str | None = None

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class CodeAnalysis:
    # The original Stage 2 fields are retained for backwards compatibility.
    imports: list[str]
    request_calls: dict[str, int]
    function_count: int
    class_count: int
    async_function_count: int
    findings: list[AnalysisFinding] = field(default_factory=list)
    requests_aliases: list[str] = field(default_factory=list)
    session_variables: list[str] = field(default_factory=list)
    migration_complexity: str = "low"
    has_requests_usage: bool = False

    def to_dict(self) -> dict:
        payload = asdict(self)
        return payload


def _dotted_name(node: ast.AST) -> str | None:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        parent = _dotted_name(node.value)
        return f"{parent}.{node.attr}" if parent else None
    return None


def _target_names(target: ast.AST) -> list[str]:
    if isinstance(target, ast.Name):
        return [target.id]
    if isinstance(target, (ast.Tuple, ast.List)):
        names: list[str] = []
        for elt in target.elts:
            names.extend(_target_names(elt))
        return names
    return []


def analyze_python(source_code: str) -> CodeAnalysis:
    """Analyze imports, calls, common migration hazards and alias usage."""
    tree = ast.parse(source_code)
    imports: set[str] = set()
    module_aliases: dict[str, str] = {}
    imported_names: dict[str, str] = {}

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                imports.add(alias.name)
                if alias.name == "requests":
                    module_aliases[alias.asname or "requests"] = "requests"
        elif isinstance(node, ast.ImportFrom) and node.module:
            imports.add(node.module)
            if node.module == "requests" or node.module.startswith("requests."):
                for alias in node.names:
                    if alias.name != "*":
                        imported_names[alias.asname or alias.name] = f"{node.module}.{alias.name}"

    def resolve(node: ast.AST) -> str | None:
        name = _dotted_name(node)
        if not name:
            return None
        first, dot, rest = name.partition(".")
        if first in module_aliases:
            return module_aliases[first] + (dot + rest if dot else "")
        if first in imported_names:
            return imported_names[first] + (dot + rest if dot else "")
        return name

    # Track the simplest common Session assignment form so client.get(...) can be counted.
    session_variables: set[str] = set()
    for node in ast.walk(tree):
        value = None
        targets: list[ast.AST] = []
        if isinstance(node, ast.Assign):
            value, targets = node.value, node.targets
        elif isinstance(node, ast.AnnAssign):
            value, targets = node.value, [node.target]
        if isinstance(value, ast.Call) and resolve(value.func) in SESSION_CONSTRUCTORS:
            for target in targets:
                session_variables.update(_target_names(target))

    request_calls: Counter[str] = Counter()
    findings: list[AnalysisFinding] = []
    seen_finding_keys: set[tuple[str, int | None]] = set()

    def add_finding(code: str, severity: str, message: str, node: ast.AST, recommendation: str) -> None:
        line = getattr(node, "lineno", None)
        key = (code, line)
        if key not in seen_finding_keys:
            seen_finding_keys.add(key)
            findings.append(AnalysisFinding(code, severity, message, line, recommendation))

    parents: dict[ast.AST, ast.AST] = {}
    for parent in ast.walk(tree):
        for child in ast.iter_child_nodes(parent):
            parents[child] = parent

    def inside_async_function(node: ast.AST) -> bool:
        current = parents.get(node)
        while current is not None:
            if isinstance(current, ast.AsyncFunctionDef):
                return True
            if isinstance(current, (ast.FunctionDef, ast.Lambda)):
                return False
            current = parents.get(current)
        return False

    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        resolved = resolve(node.func)
        method_name = None
        if resolved and resolved.startswith("requests."):
            method_name = resolved.rsplit(".", 1)[-1]
            if method_name in REQUEST_METHODS:
                request_calls[resolved] += 1
            elif resolved in SESSION_CONSTRUCTORS:
                request_calls[resolved] += 1
        elif (
            isinstance(node.func, ast.Attribute)
            and isinstance(node.func.value, ast.Name)
            and node.func.value.id in session_variables
            and node.func.attr in REQUEST_METHODS
        ):
            resolved = f"requests.Session.{node.func.attr}"
            method_name = node.func.attr
            request_calls[resolved] += 1

        if not resolved or not (resolved.startswith("requests.") or resolved.startswith("requests.Session.")):
            continue

        keyword_names = {kw.arg for kw in node.keywords if kw.arg}
        if any(kw.arg == "stream" and isinstance(kw.value, ast.Constant) and kw.value.value is True for kw in node.keywords):
            add_finding(
                "streaming_api", "high",
                "This call uses stream=True, which has no direct HTTPX request-argument equivalent.",
                node,
                "Use an HTTPX streaming context and review response closure and iterator behavior.",
            )
        if "proxies" in keyword_names:
            add_finding(
                "proxy_configuration", "high",
                "This call configures Requests proxies; HTTPX proxy/transport configuration differs.",
                node,
                "Move proxy configuration to a compatible HTTPX Client/transport setup.",
            )
        if keyword_names.intersection({"verify", "cert"}):
            add_finding(
                "tls_configuration", "high",
                "Per-request TLS configuration may not map directly to HTTPX.",
                node,
                "Configure SSL verification/certificates on the HTTPX Client or transport; do not weaken verification.",
            )
        if "timeout" not in keyword_names and method_name in REQUEST_METHODS:
            add_finding(
                "timeout_default", "medium",
                "No timeout is specified. Requests has no timeout by default, while HTTPX has a default timeout.",
                node,
                "Decide explicitly whether to preserve the old unbounded wait with timeout=None or adopt a finite timeout.",
            )
        if "allow_redirects" not in keyword_names and method_name in REQUEST_METHODS and method_name != "head":
            add_finding(
                "redirect_default", "medium",
                "No redirect policy is specified. Requests generally follows redirects by default; HTTPX does not.",
                node,
                "Use follow_redirects=True when the original Requests behavior must be preserved.",
            )
        if inside_async_function(node):
            add_finding(
                "sync_io_in_async", "high",
                "Synchronous Requests usage occurs inside an async function.",
                node,
                "Review whether this should become an HTTPX AsyncClient call with await; check surrounding control flow.",
            )

    # API surfaces that commonly need more than an import rename.
    for node in ast.walk(tree):
        if isinstance(node, ast.Attribute):
            resolved = resolve(node)
            if resolved in {"requests.adapters.HTTPAdapter", "requests.adapters"}:
                add_finding(
                    "transport_adapter", "high",
                    "Requests HTTPAdapter/adapter configuration was detected.",
                    node,
                    "Design an HTTPX transport or mount equivalent; do not rename this mechanically.",
                )
            if resolved in {"requests.Request", "requests.PreparedRequest"}:
                add_finding(
                    "prepared_request", "high",
                    "Low-level Requests request preparation was detected.",
                    node,
                    "Review HTTPX Request construction and send semantics manually.",
                )
            if node.attr in {"iter_content", "raw"}:
                add_finding(
                    "response_streaming", "high",
                    f"Potential Requests streaming response API '{node.attr}' was detected.",
                    node,
                    "Use HTTPX stream contexts and the corresponding iterator/read methods.",
                )

    findings.sort(key=lambda item: (item.line or 0, item.code))
    complexity_points = len(request_calls) + sum(
        2 if item.severity == "high" else 1 for item in findings
    )
    complexity = "low" if complexity_points <= 3 else "medium" if complexity_points <= 9 else "high"

    return CodeAnalysis(
        imports=sorted(imports),
        request_calls=dict(sorted(request_calls.items())),
        function_count=sum(isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) for node in ast.walk(tree)),
        class_count=sum(isinstance(node, ast.ClassDef) for node in ast.walk(tree)),
        async_function_count=sum(isinstance(node, ast.AsyncFunctionDef) for node in ast.walk(tree)),
        findings=findings,
        requests_aliases=sorted(module_aliases),
        session_variables=sorted(session_variables),
        migration_complexity=complexity,
        has_requests_usage=bool(
            any(name == "requests" or name.startswith("requests.") for name in imports)
            or request_calls
        ),
    )
