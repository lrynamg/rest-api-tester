import json

import analyzer
import display
from client import ApiResult


def make_result(text='{"id": 1, "name": "A"}', status=200):
    return ApiResult(method="GET", url="https://example.com/x", status_code=status, reason="OK",
                     elapsed_ms=120, content_type="application/json", text=text, size=len(text))


def test_table_lines_all_have_the_same_width():
    lines = display.format_table(("A", "Long header"), [("x", "y"), ("longer value", "z")]).splitlines()
    assert len({len(line) for line in lines}) == 1


def test_json_coloring_keeps_the_text_unchanged():
    text = json.dumps({"id": 1, "name": "A 5", "ok": True, "none": None}, indent=2)
    assert display.strip_ansi(display.colorize_json(text)) == text
    assert display.colorize_json(text) != text


def test_response_screen_shows_status_findings_and_body():
    result = make_result()
    screen = display.strip_ansi(display.format_response(result, analyzer.evaluate(result)))
    assert "200 OK" in screen
    assert "[PASS]" in screen
    assert '"name": "A"' in screen


def test_error_response_shows_the_message():
    result = ApiResult(method="GET", url="https://example.com", error="Could not connect.")
    screen = display.strip_ansi(display.format_response(result, analyzer.evaluate(result)))
    assert "Could not connect." in screen


def test_long_body_is_cut_and_reported():
    result = make_result(text=json.dumps(list(range(100))))
    screen = display.strip_ansi(display.format_response(result, analyzer.evaluate(result), max_lines=10))
    assert "more lines not shown" in screen


def test_suite_table_counts_results():
    results = [{"name": "a", "method": "GET", "url": "https://example.com", "status": 200, "verdict": "PASS"},
               {"name": "b", "method": "GET", "url": "https://example.com", "status": None, "verdict": "FAIL"}]
    screen = display.strip_ansi(display.format_suite(results))
    assert "1 passed, 0 with warnings, 1 failed" in screen


def test_shorten_adds_dots():
    assert display.shorten("abcdefghij", 6) == "abc..."
    assert display.shorten("abc", 6) == "abc"
