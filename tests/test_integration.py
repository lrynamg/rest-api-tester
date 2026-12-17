"""Real HTTP round trips against a tiny local server (Owner: Mica). No internet needed."""
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import analyzer
import client
import suite

SERVER = None
BASE = ""


class Handler(BaseHTTPRequestHandler):
    def _send(self, status, content_type, body):
        data = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == "/json":
            self._send(200, "application/json", '{"id": 1, "title": "hello"}')
        elif self.path == "/xml":
            self._send(200, "application/xml", "<post><id>1</id></post>")
        elif self.path == "/badjson":
            self._send(200, "application/json", "{not json")
        elif self.path == "/slow":
            time.sleep(1)
            self._send(200, "text/plain", "late")
        else:
            self._send(404, "application/json", '{"error": "not found"}')

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        self._send(201, "application/json", self.rfile.read(length).decode("utf-8"))

    def log_message(self, *args):
        pass


def setup_module(module):
    global SERVER, BASE
    SERVER = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    BASE = "http://127.0.0.1:%d" % SERVER.server_address[1]
    threading.Thread(target=SERVER.serve_forever, daemon=True).start()


def teardown_module(module):
    SERVER.shutdown()
    SERVER.server_close()


def test_json_endpoint_passes_all_checks():
    result = client.send_request("GET", BASE + "/json")
    findings = analyzer.evaluate(result, 200, ["id", "title"])
    assert result.status_code == 200
    assert analyzer.summarize(findings) == "PASS"


def test_missing_endpoint_is_detected_as_an_error():
    result = client.send_request("GET", BASE + "/nope")
    assert result.status_code == 404
    assert analyzer.summarize(analyzer.evaluate(result)) == "FAIL"


def test_xml_response_is_recognised():
    result = client.send_request("GET", BASE + "/xml")
    assert analyzer.parse_body(result.content_type, result.text)[0] == "xml"


def test_broken_json_gives_a_warning():
    result = client.send_request("GET", BASE + "/badjson")
    assert analyzer.summarize(analyzer.evaluate(result)) == "WARN"


def test_post_body_reaches_the_server():
    result = client.send_request("POST", BASE + "/echo", json_body={"a": 1})
    assert result.status_code == 201
    assert analyzer.parse_body(result.content_type, result.text)[1] == {"a": 1}


def test_slow_server_causes_a_timeout_message():
    result = client.send_request("GET", BASE + "/slow", timeout=0.3)
    assert "timed out" in result.error


def test_closed_port_causes_a_connection_message():
    result = client.send_request("GET", "http://127.0.0.1:1/")
    assert "Could not connect" in result.error


def test_suite_runs_against_the_local_server():
    cases = [{"name": "ok", "url": BASE + "/json", "expect_status": 200},
             {"name": "404 expected", "url": BASE + "/nope", "expect_status": 404},
             {"name": "wrong expectation", "url": BASE + "/json", "expect_status": 500}]
    results = suite.run_suite(cases)
    assert [r["verdict"] for r in results] == ["PASS", "PASS", "FAIL"]
    assert suite.exit_code(results) == 1
