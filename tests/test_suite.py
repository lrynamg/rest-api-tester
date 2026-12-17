import json

import pytest

import suite
from client import ApiResult


def fake_send(status, text='{"id": 1}', content_type="application/json"):
    def send(method, url, headers=None, body=None):
        return ApiResult(method=method, url=url, status_code=status, reason="x",
                         elapsed_ms=10, content_type=content_type, text=text, size=len(text))
    return send


def test_missing_file_gives_clear_error():
    with pytest.raises(ValueError) as info:
        suite.load_suite("does-not-exist.json")
    assert "not found" in str(info.value)


def test_bad_json_file_gives_clear_error(tmp_path):
    f = tmp_path / "bad.json"
    f.write_text("{oops")
    with pytest.raises(ValueError):
        suite.load_suite(str(f))


def test_case_without_url_rejected(tmp_path):
    f = tmp_path / "s.json"
    f.write_text(json.dumps([{"name": "no url"}]))
    with pytest.raises(ValueError) as info:
        suite.load_suite(str(f))
    assert "url" in str(info.value)


def test_valid_suite_loads(tmp_path):
    f = tmp_path / "s.json"
    f.write_text(json.dumps([{"name": "a", "url": "example.com"}]))
    assert suite.load_suite(str(f))[0]["name"] == "a"


def test_case_passes_when_status_matches():
    case = {"name": "a", "url": "example.com", "expect_status": 200}
    assert suite.run_case(case, fake_send(200))["verdict"] == "PASS"


def test_case_fails_when_status_differs():
    case = {"name": "a", "url": "example.com", "expect_status": 200}
    assert suite.run_case(case, fake_send(500))["verdict"] == "FAIL"


def test_case_checks_expected_keys():
    case = {"name": "a", "url": "example.com", "expect_keys": ["id", "title"]}
    assert suite.run_case(case, fake_send(200))["verdict"] == "FAIL"


def test_invalid_method_fails_without_sending():
    case = {"name": "a", "method": "FETCH", "url": "example.com"}
    result = suite.run_case(case, fake_send(200))
    assert result["verdict"] == "FAIL"
    assert result["status"] is None


def test_exit_code_reflects_failures():
    assert suite.exit_code([{"verdict": "PASS"}, {"verdict": "WARN"}]) == 0
    assert suite.exit_code([{"verdict": "PASS"}, {"verdict": "FAIL"}]) == 1
