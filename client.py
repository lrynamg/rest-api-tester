"""Sends the HTTP request and measures it (Owner: Donjan)."""
from dataclasses import dataclass, field

import requests

DEFAULT_TIMEOUT = 10


@dataclass
class ApiResult:
    """Everything we learned from one request. error is set when no reply arrived."""
    method: str
    url: str
    status_code: int = None
    reason: str = ""
    elapsed_ms: float = 0.0
    headers: dict = field(default_factory=dict)
    content_type: str = ""
    text: str = ""
    size: int = 0
    error: str = None


def send_request(method, url, headers=None, json_body=None, timeout=DEFAULT_TIMEOUT):
    """Send one request. Never raises: problems are returned in result.error."""
    result = ApiResult(method=method, url=url)
    try:
        reply = requests.request(method, url, headers=headers or {},
                                 json=json_body, timeout=timeout)
    except requests.exceptions.Timeout:
        result.error = "The request timed out after %s seconds." % timeout
    except requests.exceptions.SSLError:
        result.error = "The SSL certificate could not be verified."
    except requests.exceptions.ConnectionError:
        result.error = "Could not connect. Check the URL and your internet connection."
    except requests.exceptions.RequestException as err:
        result.error = "The request failed: %s" % err
    else:
        result.status_code = reply.status_code
        result.reason = reply.reason or ""
        result.elapsed_ms = reply.elapsed.total_seconds() * 1000
        result.headers = dict(reply.headers)
        result.content_type = reply.headers.get("Content-Type", "")
        result.text = reply.text
        result.size = len(reply.content)
    return result
