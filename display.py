"""Formatted output: colors, tables, pretty JSON (Owner: Guillana)."""
import json
import re

from colorama import Fore, Style, init

import analyzer

init(autoreset=True)

ANSI = re.compile(r"\x1b\[[0-9;]*m")
VERDICT = re.compile(r"\b(PASS|INFO|WARN|FAIL)\b")
JSON_TOKEN = re.compile(
    r'("(?:[^"\\]|\\.)*")(\s*:)?|\b(true|false|null)\b|(-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?)')
LEVEL_COLORS = {"PASS": Fore.GREEN, "INFO": Fore.CYAN, "WARN": Fore.YELLOW, "FAIL": Fore.RED}
SEVERITY_COLORS = {"ok": Fore.GREEN, "info": Fore.CYAN, "error": Fore.RED}


def strip_ansi(text):
    """Remove color codes (used by the tests)."""
    return ANSI.sub("", text)


def paint(text, color):
    return color + text + Style.RESET_ALL


def error(message):
    return paint("Error: " + message, Fore.RED)


def banner():
    line = "=" * 60
    return "\n".join([paint(line, Fore.CYAN),
                      paint("  REST API Tester - type q at any prompt to quit", Fore.CYAN + Style.BRIGHT),
                      paint(line, Fore.CYAN)])


def format_table(headers, rows):
    """Return a box-drawn plain-text table."""
    table = [[str(c) for c in headers]] + [[str(c) for c in row] for row in rows]
    widths = [max(len(row[i]) for row in table) for i in range(len(headers))]
    rule = "+" + "+".join("-" * (w + 2) for w in widths) + "+"

    def line(cells):
        return "| " + " | ".join(c.ljust(w) for c, w in zip(cells, widths)) + " |"

    return "\n".join([rule, line(table[0]), rule] + [line(r) for r in table[1:]] + [rule])


def colorize_verdicts(text):
    """Color the words PASS, INFO, WARN and FAIL wherever they appear."""
    return VERDICT.sub(lambda m: paint(m.group(1), LEVEL_COLORS[m.group(1)]), text)


def colorize_json(text):
    """Color keys, strings, numbers and true/false/null in pretty-printed JSON."""
    def paint_token(match):
        if match.group(1):
            color = Fore.CYAN if match.group(2) else Fore.GREEN
            return paint(match.group(1), color) + (match.group(2) or "")
        if match.group(3):
            return paint(match.group(3), Fore.MAGENTA)
        return paint(match.group(4), Fore.YELLOW)
    return JSON_TOKEN.sub(paint_token, text)


def shorten(text, limit):
    text = str(text)
    return text if len(text) <= limit else text[:limit - 3] + "..."


def format_response(result, findings, max_lines=30):
    """Build the full screen for one response."""
    lines = ["", paint("%s %s" % (result.method, result.url), Fore.CYAN + Style.BRIGHT)]
    if result.error:
        lines.append(error(result.error))
    else:
        severity = analyzer.classify_status(result.status_code)[1]
        rows = [("Status", "%d %s" % (result.status_code, result.reason)),
                ("Time", "%.0f ms" % result.elapsed_ms),
                ("Size", "%d bytes" % result.size),
                ("Content-Type", result.content_type or "(none)")]
        lines.append(paint(format_table(("Field", "Value"), rows), SEVERITY_COLORS[severity]))

    lines.append("")
    lines.append(paint("Findings", Style.BRIGHT))
    for level, message in findings:
        lines.append("  [%s] %s" % (paint(level, LEVEL_COLORS[level]), message))

    if not result.error:
        fmt, parsed, _ = analyzer.parse_body(result.content_type, result.text)
        lines.append("")
        lines.append(paint("Body (%s)" % fmt, Style.BRIGHT))
        if fmt == "empty":
            lines.append("  (empty body)")
        else:
            body = json.dumps(parsed, indent=2, ensure_ascii=False) if fmt == "json" else parsed
            body_lines = body.splitlines()
            shown = body_lines[:max_lines]
            text = "\n".join(shown)
            lines.append(colorize_json(text) if fmt == "json" else text)
            if len(body_lines) > max_lines:
                lines.append(paint("... %d more lines not shown" % (len(body_lines) - max_lines), Fore.YELLOW))
    return "\n".join(lines)


def format_suite(results):
    """Table of suite results with a summary line."""
    rows = [(r["name"], r["method"], shorten(r["url"], 38),
             r["status"] if r["status"] is not None else "-", r["verdict"]) for r in results]
    table = colorize_verdicts(format_table(("Test", "Method", "URL", "Status", "Result"), rows))
    counts = {v: sum(1 for r in results if r["verdict"] == v) for v in ("PASS", "WARN", "FAIL")}
    summary = "%d passed, %d with warnings, %d failed" % (counts["PASS"], counts["WARN"], counts["FAIL"])
    return table + "\n" + paint(summary, Fore.RED if counts["FAIL"] else Fore.GREEN)
