from api_shift.migration.analyzer import analyze_python


def test_detects_basic_requests_alias_and_calls():
    source = """
import requests as rq


def get_data(url):
    return rq.get(url)
"""
    result = analyze_python(source)
    assert result.imports == ["requests"]
    assert result.requests_aliases == ["rq"]
    assert result.request_calls["requests.get"] == 1
    assert any(item.code == "timeout_default" for item in result.findings)
    assert any(item.code == "redirect_default" for item in result.findings)


def test_detects_from_import_alias_and_session_methods():
    source = """
from requests import get as fetch
from requests.sessions import Session as HttpSession

session = HttpSession()
response = session.post("https://example.test", json={"a": 1})
fetch("https://example.test")
"""
    result = analyze_python(source)
    assert "requests.get" in result.request_calls
    assert "requests.Session.post" in result.request_calls
    assert "session" in result.session_variables


def test_detects_async_and_high_risk_patterns():
    source = """
import requests as r

async def load(url):
    return r.get(url, stream=True, proxies={"https": "http://proxy"})
"""
    result = analyze_python(source)
    codes = {item.code for item in result.findings}
    assert {"streaming_api", "proxy_configuration", "sync_io_in_async"}.issubset(codes)


def test_ignores_string_literals_and_comments():
    source = '''
message = "requests.get(url)"
# requests.Session()
def helper():
    return "requests.post"
'''
    result = analyze_python(source)
    assert result.request_calls == {}
    assert result.has_requests_usage is False
