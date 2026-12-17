import analyzer
from client import ApiResult


def result(status=200, text='{"id": 1, "title": "x"}', content_type="application/json", ms=50, error=None):
    return ApiResult(method="GET", url="https://example.com", status_code=status, reason="x",
                     elapsed_ms=ms, content_type=content_type, text=text, size=len(text), error=error)


def test_status_classes():
    assert analyzer.classify_status(200) == ("Success", "ok")
    assert analyzer.classify_status(302) == ("Redirection", "info")
    assert analyzer.classify_status(404) == ("Client error", "error")
    assert analyzer.classify_status(503) == ("Server error", "error")
    assert analyzer.classify_status(101) == ("Informational", "info")


def test_format_detection():
    assert analyzer.detect_format("application/json; charset=utf-8", "{}") == "json"
    assert analyzer.detect_format("application/vnd.api+json", "{}") == "json"
    assert analyzer.detect_format("text/xml", "<a/>") == "xml"
    assert analyzer.detect_format("text/html", "<p>hi</p>") == "html"
    assert analyzer.detect_format("text/plain", "hello") == "text"
    assert analyzer.detect_format("application/json", "   ") == "empty"


def test_json_guessed_when_content_type_missing():
    assert analyzer.detect_format("", '{"a": 1}') == "json"
    assert analyzer.detect_format("", "{not json") == "text"


def test_parse_json_body():
    fmt, parsed, problem = analyzer.parse_body("application/json", '{"a": 1}')
    assert (fmt, parsed, problem) == ("json", {"a": 1}, None)


def test_invalid_json_is_reported_as_problem():
    fmt, parsed, problem = analyzer.parse_body("application/json", "{oops")
    assert fmt == "text"
    assert "not valid JSON" in problem


def test_xml_is_pretty_printed():
    fmt, parsed, problem = analyzer.parse_body("application/xml", "<a><b>1</b></a>")
    assert fmt == "xml"
    assert len(parsed.splitlines()) >= 3


def test_invalid_xml_is_reported_as_problem():
    assert "not valid XML" in analyzer.parse_body("text/xml", "<a>")[2]


def test_success_passes():
    assert analyzer.summarize(analyzer.evaluate(result())) == "PASS"


def test_not_found_fails_with_a_hint():
    findings = analyzer.evaluate(result(status=404))
    assert analyzer.summarize(findings) == "FAIL"
    assert any("does not exist" in message for _, message in findings)


def test_expected_404_counts_as_pass():
    assert analyzer.summarize(analyzer.evaluate(result(status=404), expected_status=404)) == "PASS"


def test_wrong_expected_status_fails():
    findings = analyzer.evaluate(result(status=200), expected_status=201)
    assert ("FAIL", "Expected status 201 but got 200.") in findings


def test_network_error_fails():
    assert analyzer.evaluate(result(status=None, error="Could not connect."))[0][0] == "FAIL"


def test_expected_keys_present_and_missing():
    assert analyzer.summarize(analyzer.evaluate(result(), expected_keys=["id", "title"])) == "PASS"
    findings = analyzer.evaluate(result(), expected_keys=["id", "nope"])
    assert ("FAIL", "Missing key(s) in the JSON: nope") in findings


def test_keys_are_read_from_the_first_item_of_a_list():
    assert analyzer.summarize(analyzer.evaluate(result(text='[{"id": 1}]'), expected_keys=["id"])) == "PASS"


def test_slow_response_warns():
    assert analyzer.summarize(analyzer.evaluate(result(ms=5000))) == "WARN"


def test_summarize_picks_the_worst_level():
    assert analyzer.summarize([("PASS", "a"), ("WARN", "b"), ("FAIL", "c")]) == "FAIL"
    assert analyzer.summarize([("PASS", "a"), ("WARN", "b")]) == "WARN"
