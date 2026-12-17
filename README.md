# REST API Tester

An interactive command-line tool for testing REST APIs (Topic 9). You enter an endpoint, and the tool sends the request, detects the reply format (JSON, XML, HTML or plain text), checks for errors, and prints a colored result. It can also run a saved list of test cases.

## Features

- Prompts for method, URL, headers, JSON body and expected status, and asks again after invalid input
- Judges status codes and gives hints for common errors
- Warns about slow responses and bodies that do not match their declared format
- Shows boxed tables and pretty-printed JSON and XML
- Runs saved test suites, with an exit code for CI

## Setup

You need Python and Git. CI uses Python 3.11.

```
git clone https://github.com/lrynamg/rest-api-tester.git
cd rest-api-tester
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
pip install pytest flake8
```

On Mac or Linux, use `python3 -m venv .venv` and `source .venv/bin/activate`.

## Usage

Interactive mode (type `q` at any prompt to quit):

```
python main.py
```

Run a saved test suite:

```
python main.py --suite suites/example.json
```

The exit code is 0 when nothing fails, 1 when a test fails, and 2 when the suite file cannot be loaded. The last case in the example suite fails on purpose to show error detection. The example suite needs internet access.

## Example session

This run used a small local server.

```
HTTP method [GET]:
URL: http://127.0.0.1:8000/post.json
Headers (Name: value). Press Enter when done.
  Header:
Expected status code (Enter to skip): 200

Sending request...

GET http://127.0.0.1:8000/post.json
+--------------+------------------+
| Field        | Value            |
+--------------+------------------+
| Status       | 200 OK           |
| Time         | 3 ms             |
| Size         | 28 bytes         |
| Content-Type | application/json |
+--------------+------------------+

Findings
  [PASS] Status code is 200, as expected.

Body (json)
{
  "id": 1,
  "title": "hello"
}
```

## Tests

```
pytest -v
flake8 .
```

The tests need no internet. The integration tests send real HTTP requests to a server on your own computer. GitHub Actions runs `flake8` and `pytest` on every push.

## Team and roles

| Member | Role | Modules |
|---|---|---|
| Lauryan Amigo | Scrum Leader | `validators.py`, `main.py` |
| Donjan Gabriel Cagurangan | API Integration Specialist | `client.py`, `suite.py` |
| Guillana Domingo | Lead Python Developer | `analyzer.py`, `display.py` |
| Mica Clarisse Ong | QA/Testing Engineer and Recorder | integration tests, example suite, documentation |

## Backlog (future features)

- Authentication helpers (bearer tokens, API keys)
- Response validation against a JSON schema or OpenAPI file
- Request history and report export
- Parallel suite runs and retries
