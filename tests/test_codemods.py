import pytest

libcst = pytest.importorskip("libcst")

from api_shift.migration.codemods import create_safe_codemod_preview


def test_rewrites_module_alias_and_session_reference():
    source = "import requests as rq\nclient = rq.Session()\n"
    preview = create_safe_codemod_preview(source)
    assert "import httpx as rq" in preview.code
    assert "rq.Client()" in preview.code
    assert preview.changed
    assert any("Partial mechanical preview" in warning for warning in preview.warnings)


def test_rewrites_from_import_and_preserves_local_name():
    source = "from requests.sessions import Session as LegacySession\nclient = LegacySession()\n"
    preview = create_safe_codemod_preview(source)
    assert "from httpx import Client as LegacySession" in preview.code
    assert "LegacySession()" in preview.code


def test_maps_requests_exception_attribute():
    source = "import requests\ntry:\n    pass\nexcept requests.exceptions.Timeout:\n    pass\n"
    preview = create_safe_codemod_preview(source)
    assert "except requests.TimeoutException" in preview.code
