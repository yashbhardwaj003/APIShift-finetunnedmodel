"""Conservative LibCST preview for import and selected symbol rewrites only.

This is intentionally NOT a complete migration. It does not rewrite request
arguments, streaming lifecycles, proxy/TLS configuration, or program semantics.
"""

from dataclasses import dataclass

import libcst as cst


@dataclass
class CodemodPreview:
    code: str
    changes: list[str]
    warnings: list[str]

    @property
    def changed(self) -> bool:
        return bool(self.changes)


def _dotted_cst(node: cst.CSTNode) -> str | None:
    if isinstance(node, cst.Name):
        return node.value
    if isinstance(node, cst.Attribute):
        left = _dotted_cst(node.value)
        return f"{left}.{node.attr.value}" if left else None
    return None


class _AliasCollector(cst.CSTVisitor):
    def __init__(self):
        self.module_aliases: set[str] = set()

    def visit_Import(self, node: cst.Import) -> None:
        for alias in node.names:
            if _dotted_cst(alias.name) == "requests":
                local = alias.asname.name.value if alias.asname else "requests"
                self.module_aliases.add(local)


_SYMBOL_MAP = {
    "Session": "Client",
    "HTTPBasicAuth": "BasicAuth",
    "HTTPDigestAuth": "DigestAuth",
    "RequestException": "HTTPError",
    "Timeout": "TimeoutException",
    "ConnectionError": "ConnectError",
    "HTTPError": "HTTPStatusError",
}
_SUPPORTED_FROM_MODULES = {
    "requests",
    "requests.sessions",
    "requests.auth",
    "requests.exceptions",
    "requests.models",
}


class _RequestsToHTTPXTransformer(cst.CSTTransformer):
    def __init__(self, module_aliases: set[str]):
        self.module_aliases = module_aliases
        self.changes: list[str] = []
        self.warnings: list[str] = []

    def leave_Import(self, original_node: cst.Import, updated_node: cst.Import):
        new_aliases = []
        changed = False
        for alias in updated_node.names:
            if _dotted_cst(alias.name) == "requests":
                new_aliases.append(alias.with_changes(name=cst.Name("httpx")))
                changed = True
            else:
                new_aliases.append(alias)
        if changed:
            self.changes.append("Changed Requests module import to HTTPX.")
            return updated_node.with_changes(names=tuple(new_aliases))
        return updated_node

    def leave_ImportFrom(self, original_node: cst.ImportFrom, updated_node: cst.ImportFrom):
        module_name = _dotted_cst(original_node.module) if original_node.module else None
        if module_name not in _SUPPORTED_FROM_MODULES:
            if module_name and module_name.startswith("requests."):
                self.warnings.append(
                    f"Import '{module_name}' was not rewritten automatically; review its HTTPX equivalent."
                )
            return updated_node

        if isinstance(updated_node.names, cst.ImportStar):
            self.changes.append(f"Changed import module '{module_name}' to 'httpx'.")
            return updated_node.with_changes(module=cst.Name("httpx"))

        new_names = []
        changed_symbols: list[str] = []
        for alias in updated_node.names:
            old_name = _dotted_cst(alias.name)
            if old_name and "." not in old_name and old_name in _SYMBOL_MAP:
                new_name = _SYMBOL_MAP[old_name]
                # Preserve the original local identifier even when the exported symbol changes.
                local_name = alias.asname.name.value if alias.asname else old_name
                asname = alias.asname
                if asname is None and new_name != old_name:
                    asname = cst.AsName(name=cst.Name(local_name))
                new_names.append(alias.with_changes(name=cst.Name(new_name), asname=asname))
                changed_symbols.append(f"{old_name} -> {new_name}")
            else:
                new_names.append(alias)

        self.changes.append(f"Changed import module '{module_name}' to 'httpx'.")
        self.changes.extend(f"Mapped imported symbol {item}." for item in changed_symbols)
        return updated_node.with_changes(
            module=cst.Name("httpx"),
            names=tuple(new_names),
        )

    def leave_Attribute(self, original_node: cst.Attribute, updated_node: cst.Attribute):
        original_name = _dotted_cst(original_node)
        if not original_name:
            return updated_node
        parts = original_name.split(".")
        root = parts[0]
        if root not in self.module_aliases:
            return updated_node
        suffix = ".".join(parts[1:])
        target = None
        if suffix in {"Session", "sessions.Session"}:
            target = "Client"
        elif suffix == "auth.HTTPBasicAuth":
            target = "BasicAuth"
        elif suffix == "auth.HTTPDigestAuth":
            target = "DigestAuth"
        elif suffix.startswith("exceptions."):
            target = _SYMBOL_MAP.get(suffix.split(".", 1)[1])
        if target:
            self.changes.append(f"Mapped {original_name} to {root}.{target}.")
            target_root = "httpx" if root == "requests" else root
            return cst.Attribute(value=cst.Name(target_root), attr=cst.Name(target))
        return updated_node


def create_safe_codemod_preview(source_code: str) -> CodemodPreview:
    """Rewrite only safe import/type references and return a clearly partial preview."""
    module = cst.parse_module(source_code)
    collector = _AliasCollector()
    module.visit(collector)
    transformer = _RequestsToHTTPXTransformer(collector.module_aliases)
    updated = module.visit(transformer)
    warnings = list(dict.fromkeys(transformer.warnings))
    if transformer.changes:
        warnings.append(
            "Partial mechanical preview only: request arguments, redirect/timeout semantics, "
            "streaming, proxies, TLS, client lifecycle, and runtime behavior are not migrated. "
            "Do not use this preview as a completed migration."
        )
    return CodemodPreview(
        code=updated.code,
        changes=list(dict.fromkeys(transformer.changes)),
        warnings=warnings,
    )
