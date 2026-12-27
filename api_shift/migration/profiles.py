"""Declarative migration profiles used by analysis and prompt construction."""

from dataclasses import dataclass


@dataclass(frozen=True)
class MigrationProfile:
    key: str
    source_library: str
    target_library: str
    summary: str
    api_mappings: tuple[tuple[str, str], ...]
    semantic_differences: tuple[str, ...]
    manual_review_patterns: tuple[tuple[str, str], ...]


REQUESTS_TO_HTTPX = MigrationProfile(
    key="requests_to_httpx",
    source_library="Requests",
    target_library="HTTPX",
    summary="Migrate synchronous and asynchronous Python HTTP client usage from Requests to HTTPX.",
    api_mappings=(
        ("requests.Session", "httpx.Client"),
        ("requests.sessions.Session", "httpx.Client"),
        ("requests.auth.HTTPBasicAuth", "httpx.BasicAuth"),
        ("requests.auth.HTTPDigestAuth", "httpx.DigestAuth"),
        ("requests.exceptions.RequestException", "httpx.HTTPError"),
        ("requests.exceptions.Timeout", "httpx.TimeoutException"),
        ("requests.exceptions.ConnectionError", "httpx.ConnectError"),
        ("requests.exceptions.HTTPError", "httpx.HTTPStatusError"),
        ("requests.exceptions.TooManyRedirects", "httpx.TooManyRedirects"),
    ),
    semantic_differences=(
        "Redirects: Requests follows redirects by default for most request helpers; HTTPX does not. Use follow_redirects=True when preserving that behavior is required.",
        "Timeouts: Requests has no timeout by default; HTTPX applies a default timeout. Use timeout=None only when exact legacy behavior is required, and flag it for review because an unbounded wait may be undesirable.",
        "Sessions: requests.Session maps conceptually to httpx.Client. A Client reuses connections and owns persistent configuration.",
        "Streaming: stream=True and Response.iter_content are not direct HTTPX equivalents. Use Client.stream()/httpx.stream() and iter_bytes()/iter_text()/iter_lines() with correct response closure.",
        "Proxies: Requests' proxies dictionary is not a drop-in match for HTTPX proxy/transport configuration.",
        "TLS: HTTPX SSL verification and certificate configuration belongs on the Client/transport rather than arbitrary per-request arguments.",
        "Async: Requests is synchronous. Code inside async functions may need an AsyncClient and awaited calls; do not mechanically add await without checking the surrounding control flow.",
        "URLs: HTTPX response.url is a URL object; use str(response.url) if downstream code requires a string.",
        "Redirect settings and cookie persistence can differ when moving from top-level helpers to Client instances; review these when a Client is introduced.",
    ),
    manual_review_patterns=(
        ("stream=True", "Convert to an HTTPX streaming context and review response lifecycle/closure."),
        ("proxies=", "Rework proxy configuration using HTTPX-supported client/transport configuration."),
        ("verify= or cert=", "Move TLS configuration to an HTTPX Client or transport and preserve verification; never disable TLS verification as a shortcut."),
        ("HTTPAdapter or mount()", "Requests transport adapters require a deliberate HTTPX transport/mount redesign."),
        ("PreparedRequest or requests.Request", "Low-level request preparation requires a manual semantic review."),
        ("iter_content() or response.raw", "Rewrite streaming/body access and ensure the response is closed correctly."),
        ("Requests calls inside async functions", "Consider AsyncClient and awaited requests; this is a control-flow migration, not just an import rename."),
    ),
)


PROFILES = {REQUESTS_TO_HTTPX.key: REQUESTS_TO_HTTPX}
