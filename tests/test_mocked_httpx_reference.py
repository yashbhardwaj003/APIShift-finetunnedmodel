"""Target-library contract tests using HTTPX MockTransport only.

These validate the reference HTTPX behavior used to review migrations. They do
not execute LLM-generated code or make real network requests.
"""

import httpx


def test_httpx_reference_client_follows_redirects_with_mock_transport():
    seen = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(str(request.url))
        if request.url.path == "/old":
            return httpx.Response(302, headers={"Location": "/new"})
        return httpx.Response(200, json={"ok": True})

    transport = httpx.MockTransport(handler)
    with httpx.Client(transport=transport, follow_redirects=True, timeout=5.0) as client:
        response = client.get("https://api.example.test/old")

    assert response.status_code == 200
    assert response.json() == {"ok": True}
    assert seen == ["https://api.example.test/old", "https://api.example.test/new"]


def test_httpx_reference_client_can_mock_error_status_and_raise():
    transport = httpx.MockTransport(
        lambda request: httpx.Response(503, json={"error": "unavailable"})
    )
    with httpx.Client(transport=transport, timeout=3.0) as client:
        response = client.get("https://api.example.test/status")
        try:
            response.raise_for_status()
        except httpx.HTTPStatusError as exc:
            assert exc.response.status_code == 503
        else:
            raise AssertionError("Expected HTTPStatusError")
