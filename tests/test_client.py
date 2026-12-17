from unittest.mock import MagicMock, patch

import requests

import client


def fake_reply():
    reply = MagicMock()
    reply.status_code = 200
    reply.reason = "OK"
    reply.elapsed.total_seconds.return_value = 0.25
    reply.headers = {"Content-Type": "application/json"}
    reply.text = '{"id": 1}'
    reply.content = b'{"id": 1}'
    return reply


@patch("client.requests.request")
def test_successful_request_is_summarised(mock_request):
    mock_request.return_value = fake_reply()
    result = client.send_request("GET", "https://example.com/x")
    assert result.status_code == 200
    assert result.elapsed_ms == 250
    assert result.content_type == "application/json"
    assert result.size == 9
    assert result.error is None


@patch("client.requests.request")
def test_headers_body_and_timeout_are_passed_on(mock_request):
    mock_request.return_value = fake_reply()
    client.send_request("POST", "https://example.com/x", {"X-Id": "5"}, {"a": 1}, timeout=3)
    args, kwargs = mock_request.call_args
    assert args == ("POST", "https://example.com/x")
    assert kwargs["headers"] == {"X-Id": "5"}
    assert kwargs["json"] == {"a": 1}
    assert kwargs["timeout"] == 3


@patch("client.requests.request", side_effect=requests.exceptions.Timeout())
def test_timeout_becomes_a_message(mock_request):
    result = client.send_request("GET", "https://example.com", timeout=2)
    assert result.status_code is None
    assert "timed out after 2" in result.error


@patch("client.requests.request", side_effect=requests.exceptions.ConnectionError())
def test_connection_error_becomes_a_message(mock_request):
    assert "Could not connect" in client.send_request("GET", "https://example.com").error


@patch("client.requests.request", side_effect=requests.exceptions.SSLError())
def test_ssl_error_becomes_a_message(mock_request):
    assert "SSL" in client.send_request("GET", "https://example.com").error


@patch("client.requests.request", side_effect=requests.exceptions.InvalidURL("bad"))
def test_other_request_errors_are_reported(mock_request):
    assert "failed" in client.send_request("GET", "https://example.com").error
