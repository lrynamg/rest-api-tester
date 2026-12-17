"""Understands a response: message format, status class, error findings (Owner: Guillana)."""
import json
from xml.dom import minidom

SLOW_MS = 2000

STATUS_HELP = {
    400: "Bad request: the server could not understand the request.",
    401: "Unauthorized: credentials are missing or invalid.",
    403: "Forbidden: you are not allowed to use this resource.",
    404: "Not found: the endpoint or resource does not exist.",
    405: "Method not allowed: try another HTTP method.",
    408: "Request timeout: the server gave up waiting.",
    409: "Conflict with the current state of the resource.",
    415: "Unsupported media type: check the Content-Type header.",
    422: "Unprocessable entity: the data was understood but is invalid.",
    429: "Too many requests: you hit a rate limit. Wait and try again.",
    500: "Internal server error: the problem is on the server.",
    502: "Bad gateway: a server upstream failed.",
    503: "Service unavailable: try again later.",
    504: "Gateway timeout: a server upstream was too slow.",
}


def classify_status(code):
    """Return (category, severity). Severity is ok, info or error."""
    if 200 <= code < 300:
        return "Success", "ok"
    if 300 <= code < 400:
        return "Redirection", "info"
    if 400 <= code < 500:
        return "Client error", "error"
    if 500 <= code < 600:
        return "Server error", "error"
    return "Informational", "info"


def detect_format(content_type, text):
    """Return json, xml, html, text or empty."""
    if not (text or "").strip():
        return "empty"
    ctype = (content_type or "").split(";")[0].strip().lower()
    if ctype.endswith("json"):
        return "json"
    if "xml" in ctype:
        return "xml"
    if ctype == "text/html":
        return "html"
    if ctype.startswith("text/"):
        return "text"
    if text.lstrip()[:1] in ("{", "["):      # no useful Content-Type: guess
        try:
            json.loads(text)
            return "json"
        except ValueError:
            pass
    return "text"


def parse_body(content_type, text):
    """Return (format, parsed, problem). parsed is a Python object for JSON, text otherwise."""
    fmt = detect_format(content_type, text)
    if fmt == "json":
        try:
            return "json", json.loads(text), None
        except ValueError as err:
            return "text", text, "The server says JSON but the body is not valid JSON (%s)." % err
    if fmt == "xml":
        try:
            pretty = minidom.parseString(text.encode("utf-8")).toprettyxml(indent="  ")
            return "xml", "\n".join(line for line in pretty.splitlines() if line.strip()), None
        except Exception as err:
            return "text", text, "The server says XML but the body is not valid XML (%s)." % err
    return fmt, text, None


def evaluate(result, expected_status=None, expected_keys=None):
    """Return a list of findings (level, message). Level is PASS, INFO, WARN or FAIL."""
    if result.error:
        return [("FAIL", result.error)]
    code = result.status_code
    category, severity = classify_status(code)
    findings = []

    if expected_status is not None:
        if code == expected_status:
            findings.append(("PASS", "Status code is %d, as expected." % code))
        else:
            findings.append(("FAIL", "Expected status %d but got %d." % (expected_status, code)))
    elif severity == "error":
        findings.append(("FAIL", "%s (%d)." % (category, code)))
    elif severity == "ok":
        findings.append(("PASS", "Status code %d: %s." % (code, category)))
    else:
        findings.append(("INFO", "%s (%d)." % (category, code)))
    if severity == "error" and code in STATUS_HELP:
        findings.append(("INFO", STATUS_HELP[code]))

    fmt, parsed, problem = parse_body(result.content_type, result.text)
    if problem:
        findings.append(("WARN", problem))

    if expected_keys:
        if fmt != "json":
            findings.append(("FAIL", "Cannot check the keys: the response is not JSON."))
        else:
            data = parsed[0] if isinstance(parsed, list) and parsed else parsed
            missing = [k for k in expected_keys if not isinstance(data, dict) or k not in data]
            if missing:
                findings.append(("FAIL", "Missing key(s) in the JSON: " + ", ".join(missing)))
            else:
                findings.append(("PASS", "All expected keys are present."))

    if result.elapsed_ms > SLOW_MS:
        findings.append(("WARN", "Slow response: %.0f ms (limit %d ms)." % (result.elapsed_ms, SLOW_MS)))
    return findings


def summarize(findings):
    """One verdict for a list of findings: FAIL, WARN or PASS."""
    levels = [level for level, _ in findings]
    if "FAIL" in levels:
        return "FAIL"
    if "WARN" in levels:
        return "WARN"
    return "PASS"
