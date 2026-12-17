from unittest.mock import patch

import main
from client import ApiResult


def test_missing_suite_file_returns_exit_code_2():
    assert main.main(["--suite", "does-not-exist.json"]) == 2


@patch("main.client.send_request")
@patch("builtins.input", side_effect=["GET", "example.com", "", "", "q"])
def test_interactive_sends_one_request_then_quits(mock_input, mock_send):
    mock_send.return_value = ApiResult(method="GET", url="https://example.com", status_code=200,
                                       reason="OK", elapsed_ms=5, content_type="text/plain",
                                       text="hi", size=2)
    assert main.interactive() == 0
    mock_send.assert_called_once_with("GET", "https://example.com", {}, None)


@patch("builtins.input", side_effect=["FETCH", "q"])
def test_bad_input_is_asked_again(mock_input):
    assert main.interactive() == 0
    assert mock_input.call_count == 2
