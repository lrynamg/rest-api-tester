"""Input validation for the interactive prompts (Owner: Lauryan).

Every function returns (value, error_message). Exactly one of the two is None,
except that an empty optional answer returns (None, None).
"""
import json
from urllib.parse import urlparse

METHODS = ("GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS")


def validate_method(text):
    """Blank means GET. Returns (METHOD, None) or (None, error)."""
    method = (text or "").strip().upper() or "GET"
    if method not in METHODS:
        return None, "'%s' is not a supported method. Choose from: %s." % (method, ", ".join(METHODS))
    return method, None


def validate_url(text):
    """Adds https:// when the scheme is missing. Returns (url, None) or (None, error)."""
    url = (text or "").strip()
    if not url:
        return None, "The URL cannot be empty."
    if "://" not in url:
        url = "https://" + url
    parts = urlparse(url)
    if parts.scheme not in ("http", "https"):
        return None, "Only http and https URLs are supported."
    if not parts.netloc or " " in url:
        return None, "'%s' does not look like a valid URL." % (text or "").strip()
    return url, None


def parse_header(line):
    """'Accept: application/json' -> (('Accept', 'application/json'), None)."""
    name, separator, value = (line or "").partition(":")
    name = name.strip()
    if not separator or not name or " " in name:
        return None, "A header must look like  Name: value"
    return (name, value.strip()), None


def parse_json_body(text):
    """Empty -> (None, None). Valid JSON -> (object, None). Otherwise (None, error)."""
    text = (text or "").strip()
    if not text:
        return None, None
    try:
        return json.loads(text), None
    except ValueError as err:
        return None, "The body is not valid JSON: %s" % err


def parse_expected_status(text):
    """Empty -> (None, None). A number from 100 to 599 -> (number, None)."""
    text = (text or "").strip()
    if not text:
        return None, None
    if not text.isdigit() or not 100 <= int(text) <= 599:
        return None, "The expected status must be a number from 100 to 599."
    return int(text), None
