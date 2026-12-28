"""Hand-authored Requests -> HTTPX examples for the API Shift learning dataset.

These are independently authored teaching examples. Do not import or derive
examples from data/benchmark (the Stage 4 held-out benchmark).
"""

from __future__ import annotations

from typing import Any


def _seed(
    group: str,
    category: str,
    source: str,
    target: str,
    *,
    changes: list[str],
    warnings: list[str] | None = None,
    status: str = "completed",
    difficulty: str = "intermediate",
) -> dict[str, Any]:
    return {
        "pattern_group": group,
        "category": category,
        "source_template": source.strip() + "\n",
        "target_template": target.strip() + "\n",
        "changes": changes,
        "warnings": warnings or [],
        "migration_status": status,
        "difficulty": difficulty,
    }


# Each family is expanded into three controlled identifier/fixture variants.
# Family-level splitting keeps sibling variants together and prevents leakage.
SEEDS: list[dict[str, Any]] = [
    # ---------------------------------------------------------------------
    # 1. Basic request methods (5 families)
    # ---------------------------------------------------------------------
    _seed("basic_get_json", "basic_methods", """
import requests


def __FN__(record_id):
    response = requests.get(
        f"https://__HOST__/__RESOURCE__/{record_id}",
        timeout=8,
    )
    response.raise_for_status()
    return response.json()
""", """
import httpx


def __FN__(record_id):
    response = httpx.get(
        f"https://__HOST__/__RESOURCE__/{record_id}",
        timeout=8,
        follow_redirects=True,
    )
    response.raise_for_status()
    return response.json()
""", changes=["Replaced requests.get with httpx.get.", "Enabled redirects to preserve Requests helper behavior.", "Preserved the explicit timeout and JSON response handling."]),
    _seed("basic_post_json", "basic_methods", """
import requests


def __FN__(payload):
    response = requests.post(
        "https://__HOST__/__RESOURCE__",
        json=payload,
        headers={"Accept": "application/json"},
        timeout=12,
    )
    response.raise_for_status()
    return response.status_code, response.json()
""", """
import httpx


def __FN__(payload):
    response = httpx.post(
        "https://__HOST__/__RESOURCE__",
        json=payload,
        headers={"Accept": "application/json"},
        timeout=12,
        follow_redirects=True,
    )
    response.raise_for_status()
    return response.status_code, response.json()
""", changes=["Replaced requests.post with httpx.post.", "Preserved JSON payload, headers, timeout, and returned values.", "Enabled redirects to preserve Requests helper behavior."]),
    _seed("basic_put_form", "basic_methods", """
import requests


def __FN__(record_id, fields):
    response = requests.put(
        f"https://__HOST__/__RESOURCE__/{record_id}",
        data=fields,
        timeout=9,
    )
    response.raise_for_status()
    return response.text
""", """
import httpx


def __FN__(record_id, fields):
    response = httpx.put(
        f"https://__HOST__/__RESOURCE__/{record_id}",
        data=fields,
        timeout=9,
        follow_redirects=True,
    )
    response.raise_for_status()
    return response.text
""", changes=["Replaced requests.put with httpx.put.", "Preserved form data, timeout, status handling, and text result.", "Enabled redirects to preserve Requests helper behavior."]),
    _seed("basic_patch_json", "basic_methods", """
import requests


def __FN__(record_id, patch):
    response = requests.patch(
        f"https://__HOST__/__RESOURCE__/{record_id}",
        json=patch,
        timeout=6,
    )
    response.raise_for_status()
    return response.json()
""", """
import httpx


def __FN__(record_id, patch):
    response = httpx.patch(
        f"https://__HOST__/__RESOURCE__/{record_id}",
        json=patch,
        timeout=6,
        follow_redirects=True,
    )
    response.raise_for_status()
    return response.json()
""", changes=["Replaced requests.patch with httpx.patch.", "Preserved JSON patch body and response handling.", "Enabled redirects to preserve Requests helper behavior."]),
    _seed("basic_delete_status", "basic_methods", """
import requests


def __FN__(record_id):
    response = requests.delete(
        f"https://__HOST__/__RESOURCE__/{record_id}",
        timeout=5,
    )
    response.raise_for_status()
    return response.status_code
""", """
import httpx


def __FN__(record_id):
    response = httpx.delete(
        f"https://__HOST__/__RESOURCE__/{record_id}",
        timeout=5,
        follow_redirects=True,
    )
    response.raise_for_status()
    return response.status_code
""", changes=["Replaced requests.delete with httpx.delete.", "Preserved timeout and status-code return value.", "Enabled redirects to preserve Requests helper behavior."]),

    # ---------------------------------------------------------------------
    # 2. Client/session lifetime (5 families)
    # ---------------------------------------------------------------------
    _seed("session_context_headers", "session_lifecycle", """
import requests


def __FN__(url):
    with requests.Session() as session:
        session.headers.update({"Accept": "application/json"})
        response = session.get(url, timeout=7)
        response.raise_for_status()
        return response.json()
""", """
import httpx


def __FN__(url):
    with httpx.Client(headers={"Accept": "application/json"}) as client:
        response = client.get(url, timeout=7, follow_redirects=True)
        response.raise_for_status()
        return response.json()
""", changes=["Replaced requests.Session with httpx.Client.", "Moved persistent headers to Client construction.", "Preserved context-managed client lifetime and enabled redirects."]),
    _seed("session_persistent_cookies", "session_lifecycle", """
import requests


def __FN__(url):
    with requests.Session() as session:
        session.cookies.set("region", "north")
        response = session.get(url, timeout=5)
        return response.cookies.get("session_id")
""", """
import httpx


def __FN__(url):
    with httpx.Client(cookies={"region": "north"}) as client:
        response = client.get(url, timeout=5, follow_redirects=True)
        return response.cookies.get("session_id")
""", changes=["Replaced requests.Session with httpx.Client.", "Configured persistent cookies on the HTTPX client.", "Preserved the response cookie lookup and client lifecycle."]),
    _seed("session_persistent_auth", "session_lifecycle", """
import requests


def __FN__(url, username, password):
    with requests.Session() as session:
        session.auth = (username, password)
        session.headers["X-Client"] = "api-shift"
        response = session.get(url, timeout=5)
        response.raise_for_status()
        return response.json()
""", """
import httpx


def __FN__(url, username, password):
    with httpx.Client(
        auth=(username, password),
        headers={"X-Client": "api-shift"},
    ) as client:
        response = client.get(url, timeout=5, follow_redirects=True)
        response.raise_for_status()
        return response.json()
""", changes=["Replaced requests.Session with httpx.Client.", "Moved session authentication and default headers to Client construction.", "Preserved client context management and redirect behavior."]),
    _seed("session_class_owned_client", "session_lifecycle", """
import requests


class __FN__:
    def __init__(self, token):
        self.session = requests.Session()
        self.session.headers["Authorization"] = f"Bearer {token}"

    def close(self):
        self.session.close()

    def get_items(self, url):
        response = self.session.get(url, timeout=6)
        response.raise_for_status()
        return response.json()
""", """
import httpx


class __FN__:
    def __init__(self, token):
        self.client = httpx.Client(
            headers={"Authorization": f"Bearer {token}"}
        )

    def close(self):
        self.client.close()

    def get_items(self, url):
        response = self.client.get(
            url, timeout=6, follow_redirects=True
        )
        response.raise_for_status()
        return response.json()
""", changes=["Replaced the owned Requests session with an HTTPX client.", "Preserved explicit close lifecycle and bearer header.", "Enabled redirects on the client request."]),
    _seed("session_disable_env_proxies", "session_lifecycle", """
import requests


def __FN__(url):
    with requests.Session() as session:
        session.trust_env = False
        return session.get(url, timeout=4).text
""", """
import httpx


def __FN__(url):
    with httpx.Client(trust_env=False) as client:
        return client.get(
            url, timeout=4, follow_redirects=True
        ).text
""", changes=["Replaced requests.Session with httpx.Client.", "Preserved trust_env=False on the HTTPX client.", "Enabled redirects to preserve Requests helper behavior."]),

    # ---------------------------------------------------------------------
    # 3. Authentication (5 families)
    # ---------------------------------------------------------------------
    _seed("auth_basic_tuple", "authentication", """
import requests


def __FN__(url, username, password):
    response = requests.get(
        url,
        auth=(username, password),
        timeout=5,
    )
    response.raise_for_status()
    return response.json()
""", """
import httpx


def __FN__(url, username, password):
    response = httpx.get(
        url,
        auth=(username, password),
        timeout=5,
        follow_redirects=True,
    )
    response.raise_for_status()
    return response.json()
""", changes=["Preserved tuple-based HTTP Basic authentication.", "Replaced requests.get with httpx.get and enabled redirects."]),
    _seed("auth_basic_class", "authentication", """
import requests
from requests.auth import HTTPBasicAuth


def __FN__(url, username, password):
    return requests.get(
        url,
        auth=HTTPBasicAuth(username, password),
        timeout=5,
    ).json()
""", """
import httpx


def __FN__(url, username, password):
    return httpx.get(
        url,
        auth=httpx.BasicAuth(username, password),
        timeout=5,
        follow_redirects=True,
    ).json()
""", changes=["Replaced requests.auth.HTTPBasicAuth with httpx.BasicAuth.", "Preserved credentials and request behavior."]),
    _seed("auth_digest_class", "authentication", """
import requests
from requests.auth import HTTPDigestAuth


def __FN__(url, username, password):
    response = requests.get(
        url,
        auth=HTTPDigestAuth(username, password),
        timeout=5,
    )
    response.raise_for_status()
    return response.text
""", """
import httpx


def __FN__(url, username, password):
    response = httpx.get(
        url,
        auth=httpx.DigestAuth(username, password),
        timeout=5,
        follow_redirects=True,
    )
    response.raise_for_status()
    return response.text
""", changes=["Replaced requests.auth.HTTPDigestAuth with httpx.DigestAuth.", "Preserved timeout and text response handling."]),
    _seed("auth_bearer_header", "authentication", """
import requests


def __FN__(url, token):
    headers = {"Authorization": f"Bearer {token}"}
    response = requests.get(url, headers=headers, timeout=5)
    response.raise_for_status()
    return response.json()
""", """
import httpx


def __FN__(url, token):
    headers = {"Authorization": f"Bearer {token}"}
    response = httpx.get(
        url, headers=headers, timeout=5, follow_redirects=True
    )
    response.raise_for_status()
    return response.json()
""", changes=["Replaced requests.get with httpx.get.", "Preserved bearer authorization header and JSON handling."]),
    _seed("auth_custom_flow", "authentication", """
import requests


class __FN__Auth(requests.auth.AuthBase):
    def __init__(self, token):
        self.token = token

    def __call__(self, request):
        request.headers["Authorization"] = f"Bearer {self.token}"
        return request


def fetch(url, token):
    auth = __FN__Auth(token)
    return requests.get(url, auth=auth, timeout=5).json()
""", """
import httpx


class __FN__Auth(httpx.Auth):
    def __init__(self, token):
        self.token = token

    def auth_flow(self, request):
        request.headers["Authorization"] = f"Bearer {self.token}"
        yield request


def fetch(url, token):
    auth = __FN__Auth(token)
    return httpx.get(
        url, auth=auth, timeout=5, follow_redirects=True
    ).json()
""", changes=["Reimplemented the custom authentication class using httpx.Auth.auth_flow.", "Preserved the bearer header injection.", "Replaced requests.get with httpx.get."], difficulty="advanced"),

    # ---------------------------------------------------------------------
    # 4. Headers and query parameters (5 families)
    # ---------------------------------------------------------------------
    _seed("query_params_dict", "headers_query_params", """
import requests


def __FN__(url, phrase, page):
    response = requests.get(
        url,
        params={"q": phrase, "page": page, "active": True},
        timeout=6,
    )
    response.raise_for_status()
    return response.json()
""", """
import httpx


def __FN__(url, phrase, page):
    response = httpx.get(
        url,
        params={"q": phrase, "page": page, "active": True},
        timeout=6,
        follow_redirects=True,
    )
    response.raise_for_status()
    return response.json()
""", changes=["Preserved query parameter mapping and value types.", "Replaced requests.get with httpx.get and enabled redirects."]),
    _seed("headers_per_request", "headers_query_params", """
import requests


def __FN__(url, tenant_id):
    response = requests.get(
        url,
        headers={"X-Tenant": tenant_id, "Accept": "application/json"},
        timeout=6,
    )
    return dict(response.headers)
""", """
import httpx


def __FN__(url, tenant_id):
    response = httpx.get(
        url,
        headers={"X-Tenant": tenant_id, "Accept": "application/json"},
        timeout=6,
        follow_redirects=True,
    )
    return dict(response.headers)
""", changes=["Preserved per-request headers and response header conversion.", "Replaced requests.get with httpx.get."]),
    _seed("headers_default_client", "headers_query_params", """
import requests


def __FN__(url):
    with requests.Session() as session:
        session.headers.update({"User-Agent": "api-shift-client/1.0"})
        session.headers.update({"Accept": "application/json"})
        return session.get(url, timeout=5).json()
""", """
import httpx


def __FN__(url):
    headers = {
        "User-Agent": "api-shift-client/1.0",
        "Accept": "application/json",
    }
    with httpx.Client(headers=headers) as client:
        return client.get(
            url, timeout=5, follow_redirects=True
        ).json()
""", changes=["Moved persistent Requests session headers into httpx.Client(headers=...).", "Preserved context-managed client and JSON result."]),
    _seed("query_repeated_values", "headers_query_params", """
import requests


def __FN__(url, labels):
    params = [("label", label) for label in labels]
    response = requests.get(url, params=params, timeout=4)
    return response.json()
""", """
import httpx


def __FN__(url, labels):
    params = [("label", label) for label in labels]
    response = httpx.get(
        url, params=params, timeout=4, follow_redirects=True
    )
    return response.json()
""", changes=["Preserved repeated query parameter pairs as a list of tuples.", "Replaced requests.get with httpx.get."]),
    _seed("response_url_string", "headers_query_params", """
import requests


def __FN__(url):
    response = requests.get(url, timeout=5)
    response.raise_for_status()
    return response.url
""", """
import httpx


def __FN__(url):
    response = httpx.get(
        url, timeout=5, follow_redirects=True
    )
    response.raise_for_status()
    return str(response.url)
""", changes=["Replaced requests.get with httpx.get.", "Converted HTTPX URL object to str to preserve the original string return type."]),

    # ---------------------------------------------------------------------
    # 5. Payloads, upload and download (5 families)
    # ---------------------------------------------------------------------
    _seed("payload_json_post", "payloads_upload_download", """
import requests


def __FN__(url, payload):
    response = requests.post(
        url,
        json=payload,
        timeout=10,
    )
    response.raise_for_status()
    return response.json()
""", """
import httpx


def __FN__(url, payload):
    response = httpx.post(
        url,
        json=payload,
        timeout=10,
        follow_redirects=True,
    )
    response.raise_for_status()
    return response.json()
""", changes=["Preserved JSON request body and response parsing.", "Enabled redirects while preserving explicit timeout."]),
    _seed("payload_form_post", "payloads_upload_download", """
import requests


def __FN__(url, fields):
    response = requests.post(
        url,
        data=fields,
        timeout=10,
    )
    response.raise_for_status()
    return response.status_code
""", """
import httpx


def __FN__(url, fields):
    response = httpx.post(
        url,
        data=fields,
        timeout=10,
        follow_redirects=True,
    )
    response.raise_for_status()
    return response.status_code
""", changes=["Preserved form-encoded request body.", "Preserved status-code output and redirect behavior."]),
    _seed("payload_file_upload", "payloads_upload_download", """
import requests


def __FN__(url, file_path):
    with open(file_path, "rb") as file_handle:
        response = requests.post(
            url,
            files={"document": file_handle},
            timeout=20,
        )
    response.raise_for_status()
    return response.json()
""", """
import httpx


def __FN__(url, file_path):
    with open(file_path, "rb") as file_handle:
        response = httpx.post(
            url,
            files={"document": file_handle},
            timeout=20,
            follow_redirects=True,
        )
    response.raise_for_status()
    return response.json()
""", changes=["Preserved the binary file context manager and multipart files mapping.", "Replaced requests.post with httpx.post."]),
    _seed("download_content_to_path", "payloads_upload_download", """
import requests


def __FN__(url, destination):
    response = requests.get(url, timeout=15)
    response.raise_for_status()
    with open(destination, "wb") as output_file:
        output_file.write(response.content)
    return destination
""", """
import httpx


def __FN__(url, destination):
    response = httpx.get(
        url, timeout=15, follow_redirects=True
    )
    response.raise_for_status()
    with open(destination, "wb") as output_file:
        output_file.write(response.content)
    return destination
""", changes=["Replaced requests.get with httpx.get.", "Preserved buffered response content and destination file writing."]),
    _seed("download_binary_chunks", "payloads_upload_download", """
import requests


def __FN__(url, destination):
    response = requests.get(url, stream=True, timeout=15)
    response.raise_for_status()
    with open(destination, "wb") as output_file:
        for chunk in response.iter_content(chunk_size=8192):
            if chunk:
                output_file.write(chunk)
    return destination
""", """
import httpx


def __FN__(url, destination):
    with httpx.stream(
        "GET", url, timeout=15, follow_redirects=True
    ) as response:
        response.raise_for_status()
        with open(destination, "wb") as output_file:
            for chunk in response.iter_bytes(chunk_size=8192):
                if chunk:
                    output_file.write(chunk)
    return destination
""", changes=["Replaced stream=True with the HTTPX streaming context manager.", "Replaced iter_content with iter_bytes.", "Ensured response closure through the context manager."], difficulty="advanced"),

    # ---------------------------------------------------------------------
    # 6. Exceptions and status handling (5 families)
    # ---------------------------------------------------------------------
    _seed("error_http_status", "error_handling", """
import requests
from requests.exceptions import HTTPError


def __FN__(url):
    try:
        response = requests.get(url, timeout=5)
        response.raise_for_status()
        return response.json()
    except HTTPError as error:
        return {"error": str(error)}
""", """
import httpx


def __FN__(url):
    try:
        response = httpx.get(
            url, timeout=5, follow_redirects=True
        )
        response.raise_for_status()
        return response.json()
    except httpx.HTTPStatusError as error:
        return {"error": str(error)}
""", changes=["Replaced Requests HTTPError with httpx.HTTPStatusError.", "Preserved status checking and error response shape."]),
    _seed("error_timeout", "error_handling", """
import requests
from requests.exceptions import Timeout


def __FN__(url):
    try:
        return requests.get(url, timeout=3).text
    except Timeout:
        return "request timed out"
""", """
import httpx


def __FN__(url):
    try:
        return httpx.get(
            url, timeout=3, follow_redirects=True
        ).text
    except httpx.TimeoutException:
        return "request timed out"
""", changes=["Mapped Requests Timeout to httpx.TimeoutException.", "Preserved timeout handling and fallback value."]),
    _seed("error_connection", "error_handling", """
import requests
from requests.exceptions import ConnectionError


def __FN__(url):
    try:
        response = requests.get(url, timeout=4)
        return response.status_code
    except ConnectionError:
        return None
""", """
import httpx


def __FN__(url):
    try:
        response = httpx.get(
            url, timeout=4, follow_redirects=True
        )
        return response.status_code
    except httpx.ConnectError:
        return None
""", changes=["Mapped Requests ConnectionError to httpx.ConnectError.", "Preserved the None fallback for connection failures."]),
    _seed("error_request_base", "error_handling", """
import requests
from requests.exceptions import RequestException


def __FN__(url):
    try:
        response = requests.get(url, timeout=5)
        response.raise_for_status()
        return response.text
    except RequestException as error:
        return f"request failed: {error}"
""", """
import httpx


def __FN__(url):
    try:
        response = httpx.get(
            url, timeout=5, follow_redirects=True
        )
        response.raise_for_status()
        return response.text
    except httpx.HTTPError as error:
        return f"request failed: {error}"
""", changes=["Mapped Requests RequestException to the HTTPX HTTPError base class.", "Preserved response text and error message behavior."]),
    _seed("error_redirect_limit", "error_handling", """
import requests
from requests.exceptions import TooManyRedirects


def __FN__(url):
    try:
        return requests.get(url, timeout=5).status_code
    except TooManyRedirects:
        return 310
""", """
import httpx


def __FN__(url):
    try:
        with httpx.Client(
            max_redirects=30,
            follow_redirects=True,
        ) as client:
            return client.get(url, timeout=5).status_code
    except httpx.TooManyRedirects:
        return 310
""", changes=["Mapped TooManyRedirects to httpx.TooManyRedirects.", "Set the HTTPX client redirect limit to 30 to match the Requests Session default."], warnings=["The HTTPX redirect limit is configured on the client; keep this setting if the default policy changes."], status="completed"),

    # ---------------------------------------------------------------------
    # 7. Timeouts and redirects (5 families)
    # ---------------------------------------------------------------------
    _seed("timeout_tuple", "timeouts_redirects", """
import requests


def __FN__(url):
    response = requests.get(url, timeout=(2.0, 9.0))
    response.raise_for_status()
    return response.text
""", """
import httpx


def __FN__(url):
    timeout = httpx.Timeout(9.0, connect=2.0)
    response = httpx.get(
        url, timeout=timeout, follow_redirects=True
    )
    response.raise_for_status()
    return response.text
""", changes=["Converted the Requests connect/read timeout tuple to httpx.Timeout.", "Preserved redirect behavior and response handling."]),
    _seed("timeout_none_preserve", "timeouts_redirects", """
import requests


def __FN__(url):
    response = requests.get(url)
    response.raise_for_status()
    return response.json()
""", """
import httpx


def __FN__(url):
    response = httpx.get(
        url, timeout=None, follow_redirects=True
    )
    response.raise_for_status()
    return response.json()
""", changes=["Added timeout=None to preserve Requests' no-timeout behavior.", "Enabled redirects to preserve Requests convenience-helper behavior."], warnings=["timeout=None permits an unbounded wait. Consider a finite timeout after reviewing the application's reliability requirements."], status="partial"),
    _seed("redirects_disabled", "timeouts_redirects", """
import requests


def __FN__(url):
    response = requests.get(
        url, allow_redirects=False, timeout=5
    )
    return response.status_code, response.headers.get("Location")
""", """
import httpx


def __FN__(url):
    response = httpx.get(
        url, follow_redirects=False, timeout=5
    )
    return response.status_code, response.headers.get("Location")
""", changes=["Mapped allow_redirects=False to follow_redirects=False.", "Preserved status and Location header outputs."]),
    _seed("redirects_custom_client", "timeouts_redirects", """
import requests


def __FN__(url):
    with requests.Session() as session:
        session.max_redirects = 4
        return session.get(url, timeout=5).status_code
""", """
import httpx


def __FN__(url):
    with httpx.Client(max_redirects=4) as client:
        return client.get(
            url, timeout=5, follow_redirects=True
        ).status_code
""", changes=["Mapped the session redirect limit to httpx.Client(max_redirects=4).", "Enabled redirect following for the request."]),
    _seed("timeout_client_default", "timeouts_redirects", """
import requests


def __FN__(url):
    with requests.Session() as session:
        response = session.get(url, timeout=11)
        response.raise_for_status()
        return response.json()
""", """
import httpx


def __FN__(url):
    timeout = httpx.Timeout(11.0)
    with httpx.Client(timeout=timeout, follow_redirects=True) as client:
        response = client.get(url)
        response.raise_for_status()
        return response.json()
""", changes=["Moved the request timeout to an HTTPX client-level Timeout configuration.", "Preserved the session lifetime and redirect behavior."]),

    # ---------------------------------------------------------------------
    # 8. Streaming (5 families)
    # ---------------------------------------------------------------------
    _seed("stream_iter_bytes", "streaming", """
import requests


def __FN__(url):
    response = requests.get(url, stream=True, timeout=12)
    response.raise_for_status()
    try:
        for chunk in response.iter_content(chunk_size=4096):
            if chunk:
                yield chunk
    finally:
        response.close()
""", """
import httpx


def __FN__(url):
    with httpx.stream(
        "GET", url, timeout=12, follow_redirects=True
    ) as response:
        response.raise_for_status()
        for chunk in response.iter_bytes(chunk_size=4096):
            if chunk:
                yield chunk
""", changes=["Replaced stream=True and iter_content with httpx.stream and iter_bytes.", "Preserved chunk size and generator output.", "Used a context manager to close the response deterministically."], difficulty="advanced"),
    _seed("stream_iter_lines", "streaming", """
import requests


def __FN__(url):
    response = requests.get(url, stream=True, timeout=10)
    response.raise_for_status()
    try:
        for line in response.iter_lines(decode_unicode=True):
            if line:
                yield line
    finally:
        response.close()
""", """
import httpx


def __FN__(url):
    with httpx.stream(
        "GET", url, timeout=10, follow_redirects=True
    ) as response:
        response.raise_for_status()
        for line in response.iter_lines():
            if line:
                yield line
""", changes=["Replaced Requests iter_lines with HTTPX iter_lines inside a streaming context.", "Preserved non-empty line filtering and response cleanup."], difficulty="advanced"),
    _seed("stream_iter_text", "streaming", """
import requests


def __FN__(url):
    response = requests.get(url, stream=True, timeout=10)
    response.raise_for_status()
    try:
        for text_chunk in response.iter_content(
            chunk_size=2048, decode_unicode=True
        ):
            if text_chunk:
                yield text_chunk
    finally:
        response.close()
""", """
import httpx


def __FN__(url):
    with httpx.stream(
        "GET", url, timeout=10, follow_redirects=True
    ) as response:
        response.raise_for_status()
        for text_chunk in response.iter_text(chunk_size=2048):
            if text_chunk:
                yield text_chunk
""", changes=["Replaced decoded Requests chunks with HTTPX iter_text.", "Preserved chunk size and deterministic response closure."], difficulty="advanced"),
    _seed("stream_client_context", "streaming", """
import requests


def __FN__(url, output_path):
    with requests.Session() as session:
        with session.get(url, stream=True, timeout=20) as response:
            response.raise_for_status()
            with open(output_path, "wb") as output_file:
                for chunk in response.iter_content(8192):
                    if chunk:
                        output_file.write(chunk)
    return output_path
""", """
import httpx


def __FN__(url, output_path):
    with httpx.Client() as client:
        with client.stream(
            "GET", url, timeout=20, follow_redirects=True
        ) as response:
            response.raise_for_status()
            with open(output_path, "wb") as output_file:
                for chunk in response.iter_bytes(8192):
                    if chunk:
                        output_file.write(chunk)
    return output_path
""", changes=["Replaced Session with Client and streamed GET with Client.stream.", "Replaced iter_content with iter_bytes.", "Preserved nested resource management and output path."], difficulty="advanced"),
    _seed("stream_context_download", "streaming", """
import requests


def __FN__(url):
    with requests.get(url, stream=True, timeout=10) as response:
        response.raise_for_status()
        return b"".join(response.iter_content(chunk_size=1024))
""", """
import httpx


def __FN__(url):
    with httpx.stream(
        "GET", url, timeout=10, follow_redirects=True
    ) as response:
        response.raise_for_status()
        return b"".join(response.iter_bytes(chunk_size=1024))
""", changes=["Mapped Requests streamed context usage to httpx.stream.", "Mapped iter_content to iter_bytes and retained buffered return value."], difficulty="advanced"),

    # ---------------------------------------------------------------------
    # 9. Async conversion (5 families)
    # ---------------------------------------------------------------------
    _seed("async_single_get", "async_patterns", """
import requests


async def __FN__(url):
    response = requests.get(url, timeout=8)
    response.raise_for_status()
    return response.json()
""", """
import httpx


async def __FN__(url):
    async with httpx.AsyncClient() as client:
        response = await client.get(
            url, timeout=8, follow_redirects=True
        )
        response.raise_for_status()
        return response.json()
""", changes=["Replaced blocking Requests I/O inside the async function with AsyncClient.", "Added await to the HTTPX request and preserved the async function interface.", "Enabled redirects and preserved timeout."], warnings=["The request is now asynchronous. Review callers and surrounding concurrency behavior."], status="partial", difficulty="advanced"),
    _seed("async_post_json", "async_patterns", """
import requests


async def __FN__(url, payload):
    response = requests.post(url, json=payload, timeout=10)
    response.raise_for_status()
    return response.status_code
""", """
import httpx


async def __FN__(url, payload):
    async with httpx.AsyncClient() as client:
        response = await client.post(
            url,
            json=payload,
            timeout=10,
            follow_redirects=True,
        )
        response.raise_for_status()
        return response.status_code
""", changes=["Migrated blocking POST to awaited AsyncClient.post.", "Preserved JSON body, timeout, redirect behavior, and status return."]),
    _seed("async_reuse_client", "async_patterns", """
import requests


async def __FN__(client, url):
    response = requests.get(url, timeout=5)
    response.raise_for_status()
    return response.json()
""", """
import httpx


async def __FN__(client: httpx.AsyncClient, url):
    response = await client.get(
        url, timeout=5, follow_redirects=True
    )
    response.raise_for_status()
    return response.json()
""", changes=["Changed the injected client type to httpx.AsyncClient.", "Awaited the client request and preserved response handling."], warnings=["The caller must construct and close the AsyncClient and await this function."], status="partial", difficulty="advanced"),
    _seed("async_concurrent_fetch", "async_patterns", """
import asyncio
import requests


async def __FN__(urls):
    tasks = [asyncio.to_thread(requests.get, url, timeout=5) for url in urls]
    responses = await asyncio.gather(*tasks)
    return [response.json() for response in responses]
""", """
import asyncio
import httpx


async def __FN__(urls):
    async with httpx.AsyncClient(
        timeout=5, follow_redirects=True
    ) as client:
        tasks = [client.get(url) for url in urls]
        responses = await asyncio.gather(*tasks)
        return [response.json() for response in responses]
""", changes=["Replaced thread-offloaded Requests calls with native AsyncClient requests.", "Reused one AsyncClient for concurrent requests.", "Preserved asyncio.gather result ordering."], warnings=["Concurrency now uses HTTPX connection pooling. Confirm desired connection limits for large URL collections."], status="partial", difficulty="advanced"),
    _seed("async_post_client_injected", "async_patterns", """
import requests


async def __FN__(client, url, payload):
    response = requests.post(url, json=payload, timeout=7)
    response.raise_for_status()
    return response.json()
""", """
import httpx


async def __FN__(client: httpx.AsyncClient, url, payload):
    response = await client.post(
        url, json=payload, timeout=7, follow_redirects=True
    )
    response.raise_for_status()
    return response.json()
""", changes=["Migrated the function to an injected AsyncClient.", "Awaited the POST request and preserved JSON response behavior."], warnings=["Update the caller to supply an open AsyncClient and await this coroutine."], status="partial", difficulty="advanced"),

    # ---------------------------------------------------------------------
    # 10. TLS, proxy and transport configuration (5 families)
    # ---------------------------------------------------------------------
    _seed("proxy_single_endpoint", "tls_proxy_transport", """
import requests


def __FN__(url, proxy_url):
    proxies = {"http": proxy_url, "https": proxy_url}
    response = requests.get(
        url, proxies=proxies, timeout=8
    )
    response.raise_for_status()
    return response.text
""", """
import httpx


def __FN__(url, proxy_url):
    with httpx.Client(proxy=proxy_url) as client:
        response = client.get(
            url, timeout=8, follow_redirects=True
        )
        response.raise_for_status()
        return response.text
""", changes=["Consolidated same-endpoint HTTP/HTTPS proxy configuration into httpx.Client(proxy=...).", "Preserved timeout and response text."], warnings=["The example assumes both schemes intentionally use the same proxy. Different per-scheme proxies require explicit HTTPX mounts."], status="partial", difficulty="advanced"),
    _seed("tls_custom_ca_context", "tls_proxy_transport", """
import requests


def __FN__(url, ca_bundle):
    response = requests.get(
        url, verify=ca_bundle, timeout=8
    )
    response.raise_for_status()
    return response.json()
""", """
import httpx
import ssl


def __FN__(url, ca_bundle):
    ssl_context = ssl.create_default_context(cafile=ca_bundle)
    with httpx.Client(verify=ssl_context) as client:
        response = client.get(
            url, timeout=8, follow_redirects=True
        )
        response.raise_for_status()
        return response.json()
""", changes=["Created a default SSL context using the supplied CA bundle.", "Configured TLS verification on the HTTPX client.", "Preserved the request timeout and JSON response."], difficulty="advanced"),
    _seed("tls_insecure_source", "tls_proxy_transport", """
import requests


def __FN__(url):
    response = requests.get(
        url, verify=False, timeout=8
    )
    response.raise_for_status()
    return response.text
""", """
import httpx


def __FN__(url):
    response = httpx.get(
        url, timeout=8, follow_redirects=True
    )
    response.raise_for_status()
    return response.text
""", changes=["Migrated the request to HTTPX while retaining certificate verification defaults."], warnings=["The source explicitly disabled TLS certificate verification. This migration does not preserve that insecure setting; configure a trusted CA or obtain a security-approved exception before deployment."], status="needs_review", difficulty="advanced"),
    _seed("tls_client_certificate", "tls_proxy_transport", """
import requests


def __FN__(url, cert_file, key_file):
    response = requests.get(
        url, cert=(cert_file, key_file), timeout=8
    )
    response.raise_for_status()
    return response.json()
""", """
import httpx
import ssl


def __FN__(url, cert_file, key_file):
    ssl_context = ssl.create_default_context()
    ssl_context.load_cert_chain(certfile=cert_file, keyfile=key_file)
    with httpx.Client(verify=ssl_context) as client:
        response = client.get(
            url, timeout=8, follow_redirects=True
        )
        response.raise_for_status()
        return response.json()
""", changes=["Created an SSL context and loaded the client certificate/key pair.", "Configured the context on the HTTPX client.", "Preserved response handling."], warnings=["Confirm certificate/key file permissions and test the target server's mutual-TLS requirements."], status="partial", difficulty="advanced"),
    _seed("transport_retries", "tls_proxy_transport", """
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry


def __FN__(url):
    retry_policy = Retry(total=3, backoff_factor=0.2)
    adapter = HTTPAdapter(max_retries=retry_policy)
    with requests.Session() as session:
        session.mount("https://", adapter)
        response = session.get(url, timeout=8)
        response.raise_for_status()
        return response.json()
""", """
import httpx


def __FN__(url):
    transport = httpx.HTTPTransport(retries=3)
    with httpx.Client(transport=transport) as client:
        response = client.get(
            url, timeout=8, follow_redirects=True
        )
        response.raise_for_status()
        return response.json()
""", changes=["Replaced the Requests adapter with HTTPX HTTPTransport(retries=3).", "Preserved the client lifecycle and response handling."], warnings=["HTTPX transport retries cover connection errors only and do not reproduce urllib3 Retry status-code rules or backoff_factor. Review and implement application-level retry policy if required."], status="partial", difficulty="advanced"),
]


def get_seed_cases() -> list[dict[str, Any]]:
    """Return defensive copies of the authored seed patterns."""
    import copy

    return copy.deepcopy(SEEDS)
