"""Runs saved test cases against APIs (Owner: Donjan)."""
import json

import analyzer
import client
import validators


def load_suite(path):
    """Read a JSON file holding a list of test cases. Raises ValueError with a clear message."""
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError as err:
        raise ValueError("Suite file not found: %s" % path) from err
    except json.JSONDecodeError as err:
        raise ValueError("Suite file is not valid JSON: %s" % err) from err
    if not isinstance(data, list) or not data:
        raise ValueError("A suite must be a non-empty list of test cases.")
    for number, case in enumerate(data, 1):
        for key in ("name", "url"):
            if not isinstance(case, dict) or key not in case:
                raise ValueError("Test case %d is missing '%s'." % (number, key))
    return data


def run_case(case, send=client.send_request):
    """Run one test case. send can be replaced in tests. Returns a result dictionary."""
    method, error = validators.validate_method(case.get("method", "GET"))
    url = None
    if not error:
        url, error = validators.validate_url(case["url"])
    if error:
        return {"name": case["name"], "method": case.get("method", "GET"), "url": case["url"],
                "status": None, "verdict": "FAIL", "findings": [("FAIL", error)]}
    result = send(method, url, case.get("headers"), case.get("body"))
    findings = analyzer.evaluate(result, case.get("expect_status"), case.get("expect_keys"))
    return {"name": case["name"], "method": method, "url": url, "status": result.status_code,
            "verdict": analyzer.summarize(findings), "findings": findings}


def run_suite(cases, send=client.send_request):
    return [run_case(case, send) for case in cases]


def exit_code(results):
    """0 when nothing failed, 1 otherwise (useful for CI)."""
    return 1 if any(r["verdict"] == "FAIL" for r in results) else 0
