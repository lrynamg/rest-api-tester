"""Interactive CLI for REST API testing (Owner: Lauryan).

python main.py                   interactive mode
python main.py --suite FILE      run a saved test suite and exit
"""
import argparse
import sys

import analyzer
import client
import display
import suite
import validators


class QuitRequested(Exception):
    """Raised when the user types q, quit or exit."""


def ask(prompt):
    answer = input(prompt).strip()
    if answer.lower() in ("q", "quit", "exit"):
        raise QuitRequested
    return answer


def ask_valid(prompt, validate):
    """Ask until validate(answer) gives no error. Returns the validated value."""
    while True:
        value, error = validate(ask(prompt))
        if error:
            print(display.error(error))
            continue
        return value


def ask_headers():
    headers = {}
    print("Headers (Name: value). Press Enter when done.")
    while True:
        line = ask("  Header: ")
        if not line:
            return headers
        pair, error = validators.parse_header(line)
        if error:
            print(display.error(error))
            continue
        headers[pair[0]] = pair[1]


def interactive():
    """The prompt loop. Returns 0 when the user quits."""
    print(display.banner())
    try:
        while True:
            method = ask_valid("\nHTTP method [GET]: ", validators.validate_method)
            url = ask_valid("URL: ", validators.validate_url)
            headers = ask_headers()
            body = None
            if method in ("POST", "PUT", "PATCH"):
                body = ask_valid("JSON body (Enter for none): ", validators.parse_json_body)
            expected = ask_valid("Expected status code (Enter to skip): ",
                                 validators.parse_expected_status)
            print("\nSending request...")
            result = client.send_request(method, url, headers, body)
            findings = analyzer.evaluate(result, expected)
            print(display.format_response(result, findings))
    except (QuitRequested, EOFError, KeyboardInterrupt):
        print("\nGoodbye!")
    return 0


def run_suite_mode(path):
    """Run a suite file and print the table. Returns the exit code."""
    try:
        cases = suite.load_suite(path)
    except ValueError as err:
        print(display.error(str(err)))
        return 2
    results = suite.run_suite(cases)
    print(display.format_suite(results))
    return suite.exit_code(results)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Interactive REST API tester.")
    parser.add_argument("--suite", metavar="FILE", help="run the test cases in FILE and exit")
    args = parser.parse_args(argv)
    if args.suite:
        return run_suite_mode(args.suite)
    return interactive()


if __name__ == "__main__":
    sys.exit(main())
