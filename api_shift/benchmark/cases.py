"""Curated, held-out Requests -> HTTPX benchmark cases.

Do not use this benchmark file for fine-tuning. It is reserved for evaluation.
"""

from __future__ import annotations

from typing import Any


def _case(
    case_id: str,
    category: str,
    source_code: str,
    *,
    required_patterns: list[str] | None = None,
    forbidden_patterns: list[str] | None = None,
    risk_terms: list[str] | None = None,
    notes: str = "",
) -> dict[str, Any]:
    return {
        "case_id": case_id,
        "category": category,
        "difficulty": "advanced" if category in {"async_streaming", "advanced_configuration"} else "intermediate" if category in {"sessions_clients", "authentication", "error_handling", "timeouts_redirects"} else "basic",
        "source_code": source_code.strip() + "\n",
        "required_patterns": required_patterns or [r"\bhttpx\b"],
        "forbidden_patterns": forbidden_patterns or [r"\ballow_redirects\s*=", r"\bstream\s*=\s*True", r"\bproxies\s*="],
        "risk_terms": risk_terms or [],
        "notes": notes,
    }


def build_benchmark_cases() -> list[dict[str, Any]]:
    """Return 80 deterministic examples, 10 in each category."""
    cases: list[dict[str, Any]] = []

    # 1. Basic Requests helpers: methods, payloads, response access and URL forms.
    basic = [
        ("basic_01", "import requests\n\ndef fetch_user(user_id):\n    response = requests.get(f'https://api.example.test/users/{user_id}')\n    response.raise_for_status()\n    return response.json()", [r"httpx", r"\.get\("] , ["redirect", "timeout"]),
        ("basic_02", "import requests\n\ndef create_user(payload):\n    response = requests.post('https://api.example.test/users', json=payload, timeout=8)\n    return response.status_code, response.json()", [r"httpx", r"\.post\(", r"json\s*="], ["redirect"]),
        ("basic_03", "import requests\n\ndef replace_user(user_id, payload):\n    return requests.put(f'https://api.example.test/users/{user_id}', json=payload).json()", [r"httpx", r"\.put\("], ["redirect", "timeout"]),
        ("basic_04", "import requests\n\ndef patch_user(user_id, changes):\n    response = requests.patch(f'https://api.example.test/users/{user_id}', json=changes)\n    response.raise_for_status()\n    return response.json()", [r"httpx", r"\.patch\("], ["redirect", "timeout"]),
        ("basic_05", "import requests\n\ndef remove_user(user_id):\n    response = requests.delete(f'https://api.example.test/users/{user_id}', timeout=5)\n    return response.status_code", [r"httpx", r"\.delete\("], ["redirect"]),
        ("basic_06", "import requests\n\ndef check_health(url):\n    response = requests.head(url, allow_redirects=True, timeout=3)\n    return response.status_code", [r"httpx", r"follow_redirects\s*="], ["head"]),
        ("basic_07", "import requests\n\ndef inspect_options(url):\n    response = requests.options(url, timeout=4)\n    return dict(response.headers)", [r"httpx", r"\.options\("], ["redirect"]),
        ("basic_08", "import requests\n\ndef generic_call(method, url, payload):\n    response = requests.request(method, url, json=payload, timeout=10)\n    response.raise_for_status()\n    return response.text", [r"httpx", r"\.request\("], []),
        ("basic_09", "import requests\n\ndef search_items(base_url, phrase):\n    response = requests.get(base_url, params={'q': phrase, 'limit': 20})\n    return response.json()", [r"httpx", r"params\s*="], ["redirect", "timeout"]),
        ("basic_10", "import requests as rq\n\ndef get_text(url):\n    result = rq.get(url, timeout=6)\n    result.raise_for_status()\n    return result.text", [r"httpx", r"\.get\("], ["redirect"]),
    ]
    for cid, source, required, risks in basic:
        cases.append(_case(cid, "basic_requests", source, required_patterns=required, risk_terms=risks, notes="Preserve the helper's return value and request method."))

    # 2. Session and client lifetime/configuration.
    sessions = [
        ("session_01", "import requests\n\ndef get_profile(url):\n    session = requests.Session()\n    session.headers.update({'Accept': 'application/json'})\n    response = session.get(url, timeout=5)\n    return response.json()", [r"httpx\.Client|httpx\.AsyncClient", r"headers"], ["session", "client"]),
        ("session_02", "import requests\n\ndef get_catalog(url):\n    with requests.Session() as session:\n        session.auth = ('demo-user', 'demo-password')\n        return session.get(url).json()", [r"httpx\.Client", r"auth"], ["session", "client"]),
        ("session_03", "from requests.sessions import Session as HttpSession\n\ndef load_items(url):\n    client = HttpSession()\n    try:\n        return client.get(url, timeout=9).json()\n    finally:\n        client.close()", [r"httpx\.Client|Client\(", r"close|with"], ["session", "client"]),
        ("session_04", "import requests as rq\n\nclass InventoryAPI:\n    def __init__(self):\n        self.session = rq.Session()\n    def list_items(self, url):\n        return self.session.get(url, timeout=4).json()", [r"httpx\.Client|Client\(", r"class InventoryAPI"], ["session", "client"]),
        ("session_05", "import requests\n\ndef download_metadata(url):\n    session = requests.Session()\n    session.cookies.set('region', 'test')\n    response = session.get(url, timeout=5)\n    return response.cookies.get('session-id')", [r"httpx\.Client", r"cookies"], ["session", "client"]),
        ("session_06", "import requests\n\ndef send_event(url, payload):\n    session = requests.Session()\n    session.headers.update({'X-App': 'api-shift'})\n    return session.post(url, json=payload, timeout=5).status_code", [r"httpx\.Client", r"headers", r"\.post\("], ["session", "client"]),
        ("session_07", "from requests import Session\n\ndef get_settings(url):\n    client = Session()\n    client.verify = True\n    return client.get(url, timeout=7).json()", [r"httpx\.Client", r"verify"], ["session", "client"]),
        ("session_08", "import requests\n\nclass Service:\n    def __init__(self, token):\n        self.client = requests.Session()\n        self.client.headers['Authorization'] = f'Bearer {token}'\n    def fetch(self, url):\n        return self.client.get(url, timeout=5).json()", [r"httpx\.Client", r"Authorization", r"class Service"], ["session", "client"]),
        ("session_09", "import requests\n\ndef get_many(urls):\n    session = requests.Session()\n    return [session.get(url, timeout=3).status_code for url in urls]", [r"httpx\.Client", r"for url in urls"], ["session", "client"]),
        ("session_10", "import requests\n\ndef configured_client(url):\n    session = requests.Session()\n    session.trust_env = False\n    return session.get(url, timeout=5).text", [r"httpx\.Client", r"trust_env"], ["session", "client"]),
    ]
    for cid, source, required, risks in sessions:
        cases.append(_case(cid, "sessions_clients", source, required_patterns=required, risk_terms=risks, notes="Preserve client scope and persistent session configuration."))

    # 3. Authentication.
    auth = [
        ("auth_01", "import requests\n\ndef get_private(url):\n    return requests.get(url, auth=('api-user', 'demo-secret'), timeout=5).json()", [r"httpx", r"auth\s*=|BasicAuth"], []),
        ("auth_02", "import requests\nfrom requests.auth import HTTPBasicAuth\n\ndef get_private(url, username, password):\n    return requests.get(url, auth=HTTPBasicAuth(username, password), timeout=5).json()", [r"httpx\.BasicAuth|BasicAuth"], []),
        ("auth_03", "import requests\nfrom requests.auth import HTTPDigestAuth\n\ndef get_digest(url, username, password):\n    return requests.get(url, auth=HTTPDigestAuth(username, password), timeout=5).json()", [r"httpx\.DigestAuth|DigestAuth"], []),
        ("auth_04", "import requests\n\ndef get_token(url, token):\n    headers = {'Authorization': f'Bearer {token}'}\n    return requests.get(url, headers=headers, timeout=5).json()", [r"httpx", r"Authorization"], []),
        ("auth_05", "import requests\n\ndef create_with_key(url, api_key, payload):\n    return requests.post(url, headers={'X-API-Key': api_key}, json=payload, timeout=8).json()", [r"httpx", r"X-API-Key", r"\.post\("], []),
        ("auth_06", "import requests\n\ndef get_service_data(url, username, password):\n    response = requests.get(url, auth=(username, password))\n    response.raise_for_status()\n    return response.json()", [r"httpx", r"auth\s*=|BasicAuth"], ["redirect", "timeout"]),
        ("auth_07", "import requests\n\ndef send_signed(url, signature):\n    return requests.post(url, headers={'X-Signature': signature}, data='payload', timeout=5).text", [r"httpx", r"X-Signature", r"data\s*="], []),
        ("auth_08", "import requests\n\nclass ApiTokenAuth(requests.auth.AuthBase):\n    def __init__(self, token):\n        self.token = token\n    def __call__(self, request):\n        request.headers['Authorization'] = f'Bearer {self.token}'\n        return request\n\ndef fetch(url, token):\n    return requests.get(url, auth=ApiTokenAuth(token), timeout=5).json()", [r"httpx", r"ApiTokenAuth|Authorization"], ["custom auth"]),
        ("auth_09", "import requests\n\ndef get_with_custom_header(url, tenant):\n    return requests.get(url, headers={'X-Tenant': tenant, 'Accept': 'application/json'}, timeout=6).json()", [r"httpx", r"X-Tenant"], []),
        ("auth_10", "import requests\n\ndef upload_report(url, token, file_path):\n    with open(file_path, 'rb') as report:\n        return requests.post(url, headers={'Authorization': f'Bearer {token}'}, files={'report': report}, timeout=20).status_code", [r"httpx", r"Authorization", r"files\s*="], []),
    ]
    for cid, source, required, risks in auth:
        cases.append(_case(cid, "authentication", source, required_patterns=required, risk_terms=risks, notes="Do not expose or hard-code credentials; preserve auth semantics."))

    # 4. Headers, query parameters, body, files, cookies and content.
    payloads = [
        ("payload_01", "import requests\n\ndef find_orders(url, status):\n    return requests.get(url, params={'status': status}, timeout=5).json()", [r"httpx", r"params\s*="], ["redirect"]),
        ("payload_02", "import requests\n\ndef submit_json(url, payload):\n    return requests.post(url, json=payload, headers={'Accept': 'application/json'}, timeout=5).json()", [r"httpx", r"json\s*=", r"headers"], ["redirect"]),
        ("payload_03", "import requests\n\ndef submit_form(url, fields):\n    response = requests.post(url, data=fields, timeout=5)\n    return response.status_code", [r"httpx", r"data\s*="], ["redirect"]),
        ("payload_04", "import requests\n\ndef upload_document(url, path):\n    with open(path, 'rb') as handle:\n        response = requests.post(url, files={'document': handle}, timeout=20)\n    return response.status_code", [r"httpx", r"files\s*="], ["redirect"]),
        ("payload_05", "import requests\n\ndef get_with_cookies(url):\n    return requests.get(url, cookies={'locale': 'en'}, timeout=5).text", [r"httpx", r"cookies\s*="], ["redirect"]),
        ("payload_06", "import requests\n\ndef send_bytes(url, blob):\n    response = requests.put(url, data=blob, headers={'Content-Type': 'application/octet-stream'}, timeout=10)\n    return response.status_code", [r"httpx", r"data\s*=", r"Content-Type"], ["redirect"]),
        ("payload_07", "import requests\n\ndef request_with_params(url, query):\n    response = requests.request('GET', url, params=query, headers={'X-Trace': 'demo'}, timeout=4)\n    return response.url", [r"httpx", r"params\s*=", r"X-Trace"], ["redirect"]),
        ("payload_08", "import requests\n\ndef get_text_encoding(url):\n    response = requests.get(url, timeout=5)\n    response.encoding = 'utf-8'\n    return response.text", [r"httpx", r"\.text|\.content"], ["redirect"]),
        ("payload_09", "import requests\n\ndef download_content(url):\n    response = requests.get(url, timeout=5)\n    return response.content", [r"httpx", r"\.content"], ["redirect"]),
        ("payload_10", "import requests\n\ndef read_response_headers(url):\n    response = requests.get(url, headers={'Accept': 'application/json'}, timeout=5)\n    return dict(response.headers)", [r"httpx", r"headers"], ["redirect"]),
    ]
    for cid, source, required, risks in payloads:
        cases.append(_case(cid, "headers_parameters_payloads", source, required_patterns=required, risk_terms=risks, notes="Preserve payload type, headers, query encoding and returned data."))

    # 5. Exception and response-status handling.
    errors = [
        ("error_01", "import requests\n\ndef fetch(url):\n    try:\n        return requests.get(url, timeout=5).json()\n    except requests.exceptions.RequestException as exc:\n        return {'error': str(exc)}", [r"httpx", r"HTTPError|RequestError|except"], []),
        ("error_02", "import requests\nfrom requests.exceptions import HTTPError\n\ndef load(url):\n    response = requests.get(url, timeout=5)\n    try:\n        response.raise_for_status()\n    except HTTPError:\n        return None\n    return response.json()", [r"httpx", r"HTTPStatusError|HTTPError|raise_for_status"], []),
        ("error_03", "import requests\n\ndef fetch(url):\n    try:\n        return requests.get(url).json()\n    except requests.exceptions.Timeout:\n        return {'error': 'timeout'}", [r"httpx", r"TimeoutException"], ["timeout"]),
        ("error_04", "import requests\n\ndef fetch(url):\n    try:\n        return requests.get(url, timeout=4).json()\n    except requests.exceptions.ConnectionError:\n        return {'error': 'connection'}", [r"httpx", r"ConnectError|NetworkError"], []),
        ("error_05", "import requests\n\ndef fetch(url):\n    try:\n        return requests.get(url, allow_redirects=True, timeout=4).json()\n    except requests.exceptions.TooManyRedirects:\n        return {'error': 'redirect-loop'}", [r"httpx", r"TooManyRedirects", r"follow_redirects"], []),
        ("error_06", "import requests\n\ndef require_ok(url):\n    response = requests.get(url, timeout=5)\n    response.raise_for_status()\n    return response.status_code", [r"httpx", r"raise_for_status"], []),
        ("error_07", "import requests\n\ndef fetch(url):\n    try:\n        return requests.get(url, timeout=5).json()\n    except requests.exceptions.RequestException:\n        return {}", [r"httpx", r"HTTPError|RequestError"], []),
        ("error_08", "import requests\nfrom requests import exceptions as req_exc\n\ndef get_json(url):\n    try:\n        return requests.get(url, timeout=5).json()\n    except req_exc.Timeout:\n        return None", [r"httpx", r"TimeoutException"], []),
        ("error_09", "import requests\n\ndef get_status(url):\n    response = requests.get(url, timeout=5)\n    if response.status_code >= 400:\n        return {'failed': True, 'status': response.status_code}\n    return {'failed': False, 'data': response.json()}", [r"httpx", r"status_code"], []),
        ("error_10", "import requests\n\ndef fetch(url):\n    try:\n        response = requests.get(url, timeout=5)\n        response.raise_for_status()\n        return response.json()\n    except (requests.exceptions.Timeout, requests.exceptions.ConnectionError):\n        return None", [r"httpx", r"TimeoutException|ConnectError"], []),
    ]
    for cid, source, required, risks in errors:
        cases.append(_case(cid, "error_handling", source, required_patterns=required, risk_terms=risks, notes="Map exception classes carefully; preserve the original recovery behavior."))

    # 6. Async and streaming. These are deliberately high-risk migration cases.
    async_cases = [
        ("async_01", "import requests\n\nasync def fetch_user(url):\n    response = requests.get(url, timeout=5)\n    return response.json()", [r"AsyncClient|async with", r"await"], ["async", "client"]),
        ("async_02", "import requests\n\nasync def fetch_many(urls):\n    results = []\n    for url in urls:\n        response = requests.get(url, timeout=5)\n        results.append(response.json())\n    return results", [r"AsyncClient|async with", r"await"], ["async", "client"]),
        ("async_03", "import requests\n\ndef stream_file(url):\n    with requests.get(url, stream=True, timeout=10) as response:\n        response.raise_for_status()\n        return b''.join(response.iter_content(chunk_size=8192))", [r"\.stream\(|\.stream\s*\(|iter_bytes|aiter_bytes"], ["stream", "response closure"]),
        ("async_04", "import requests\n\ndef iter_lines(url):\n    response = requests.get(url, stream=True, timeout=10)\n    return list(response.iter_lines())", [r"\.stream\(|iter_lines|iter_bytes"], ["stream", "response closure"]),
        ("async_05", "import requests\n\nasync def download(url):\n    response = requests.get(url, stream=True)\n    return response.content", [r"AsyncClient|async with", r"aiter_bytes|aread|await"], ["async", "stream"]),
        ("async_06", "import requests\n\ndef read_raw(url):\n    response = requests.get(url, stream=True, timeout=5)\n    return response.raw.read(1024)", [r"\.stream\(|iter_bytes|read"], ["stream", "response closure"]),
        ("async_07", "import requests\n\nasync def get_status(url):\n    return requests.get(url, timeout=3).status_code", [r"AsyncClient|async with", r"await"], ["async", "client"]),
        ("async_08", "import requests\n\ndef save_chunks(url, output):\n    with requests.get(url, stream=True, timeout=15) as response:\n        with open(output, 'wb') as handle:\n            for chunk in response.iter_content(4096):\n                if chunk:\n                    handle.write(chunk)", [r"\.stream\(|iter_bytes|iter_raw"], ["stream", "response closure"]),
        ("async_09", "import requests\n\nasync def post_event(url, payload):\n    response = requests.post(url, json=payload, timeout=5)\n    response.raise_for_status()\n    return response.json()", [r"AsyncClient|async with", r"await"], ["async", "client"]),
        ("async_10", "import requests\n\ndef stream_text(url):\n    with requests.get(url, stream=True, timeout=5) as response:\n        return ''.join(response.iter_content(decode_unicode=True))", [r"\.stream\(|iter_text|iter_bytes"], ["stream", "response closure"]),
    ]
    for cid, source, required, risks in async_cases:
        cases.append(_case(cid, "async_streaming", source, required_patterns=required, risk_terms=risks, notes="A mechanical rename is insufficient. Correctly redesign the async/stream lifecycle or explicitly flag incomplete migration."))

    # 7. Timeouts, redirects and default behavior parity.
    timeouts = [
        ("timeout_01", "import requests\n\ndef get(url):\n    return requests.get(url).json()", [r"httpx", r"timeout\s*=|warnings"], ["timeout", "redirect"]),
        ("timeout_02", "import requests\n\ndef get(url):\n    return requests.get(url, timeout=12).json()", [r"httpx", r"timeout\s*="], ["redirect"]),
        ("timeout_03", "import requests\n\ndef get(url):\n    return requests.get(url, allow_redirects=True, timeout=5).json()", [r"httpx", r"follow_redirects\s*=\s*True"], []),
        ("timeout_04", "import requests\n\ndef get(url):\n    return requests.get(url, allow_redirects=False, timeout=5).json()", [r"httpx", r"follow_redirects\s*=\s*False"], []),
        ("timeout_05", "import requests\n\ndef get(url):\n    return requests.get(url, timeout=(2, 15)).json()", [r"httpx", r"timeout\s*="], []),
        ("timeout_06", "import requests\n\ndef head(url):\n    return requests.head(url, allow_redirects=True).status_code", [r"httpx", r"follow_redirects\s*=\s*True"], ["head"]),
        ("timeout_07", "import requests\n\ndef get(url):\n    return requests.get(url, timeout=None).text", [r"httpx", r"timeout\s*=\s*None"], []),
        ("timeout_08", "import requests\n\ndef get(url):\n    response = requests.get(url, timeout=5)\n    return str(response.url)", [r"httpx", r"str\(.*\.url|\.url"], []),
        ("timeout_09", "import requests\n\ndef get(url):\n    return requests.get(url, timeout=5, allow_redirects=True).status_code", [r"httpx", r"follow_redirects\s*=\s*True"], []),
        ("timeout_10", "import requests\n\ndef get(url):\n    return requests.get(url, timeout=5, allow_redirects=False).headers", [r"httpx", r"follow_redirects\s*=\s*False"], []),
    ]
    for cid, source, required, risks in timeouts:
        cases.append(_case(cid, "timeouts_redirects", source, required_patterns=required, risk_terms=risks, notes="Preserve explicit source settings and make default-behavior differences explicit."))

    # 8. Advanced configuration and intentionally review-heavy APIs.
    advanced = [
        ("advanced_01", "import requests\n\ndef fetch(url, proxy_url):\n    return requests.get(url, proxies={'https': proxy_url}, timeout=5).json()", [r"httpx", r"proxy|transport|mount"], ["proxy"]),
        ("advanced_02", "import requests\nfrom requests.adapters import HTTPAdapter\n\ndef build_session():\n    session = requests.Session()\n    session.mount('https://', HTTPAdapter(max_retries=3))\n    return session", [r"httpx", r"transport|retries|mount"], ["adapter", "retry"]),
        ("advanced_03", "import requests\n\ndef fetch(url):\n    return requests.get(url, verify=False, timeout=5).text", [r"httpx", r"verify|ssl"], ["tls", "verify"]),
        ("advanced_04", "import requests\n\ndef fetch(url, cert_path):\n    return requests.get(url, cert=cert_path, timeout=5).text", [r"httpx", r"cert|ssl|verify"], ["tls", "certificate"]),
        ("advanced_05", "import requests\n\ndef send_prepared(url):\n    request = requests.Request('POST', url, json={'state': 'ready'})\n    prepared = requests.Session().prepare_request(request)\n    return requests.Session().send(prepared, timeout=5).status_code", [r"httpx", r"Request|build_request|send"], ["prepared request"]),
        ("advanced_06", "import requests\n\ndef inspect_response(url):\n    response = requests.get(url, timeout=5)\n    return response.url, response.elapsed.total_seconds()", [r"httpx", r"\.url|elapsed|extensions"], []),
        ("advanced_07", "import requests\n\ndef fetch(url):\n    session = requests.Session()\n    session.proxies.update({'https': 'http://proxy.example.test:8080'})\n    return session.get(url, timeout=5).json()", [r"httpx", r"proxy|transport"], ["proxy", "session"]),
        ("advanced_08", "import requests\n\ndef fetch(url):\n    response = requests.get(url, timeout=5)\n    return response.raw.read(128)", [r"httpx", r"\.stream\(|iter_bytes|read"], ["stream"]),
        ("advanced_09", "import requests\n\ndef fetch(url):\n    session = requests.Session()\n    session.verify = '/path/to/ca-bundle.pem'\n    return session.get(url, timeout=5).json()", [r"httpx", r"verify|ssl|Client"], ["tls", "certificate"]),
        ("advanced_10", "import requests\n\ndef fetch(url):\n    response = requests.get(url, timeout=5)\n    response.raise_for_status()\n    return response.links", [r"httpx", r"links|headers|Link"], []),
    ]
    for cid, source, required, risks in advanced:
        cases.append(_case(cid, "advanced_configuration", source, required_patterns=required, risk_terms=risks, notes="Treat as high-risk. Prefer a correct partial migration and explicit review notes over invented HTTPX APIs."))

    assert len(cases) == 80, f"Expected 80 benchmark cases, got {len(cases)}"
    return cases
