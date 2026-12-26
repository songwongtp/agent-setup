#!/usr/bin/env python3
"""Render a task-flow report for a terminal, or extract its Markdown."""

import argparse
import json
import os
import re
import shutil
import sys
import textwrap
import unicodedata
from pathlib import Path


REVIEW_VERDICTS = {"APPROVED": "1;32", "REVISE": "1;31", "BLOCKED": "1;33", "CHANGES_REQUESTED": "1;31"}
REVIEW_HEADINGS = ("## Findings", "## Remaining risks")
VERDICTS = {
    "astra": REVIEW_VERDICTS,
    "luna-review": REVIEW_VERDICTS,
    "luna": {"READY": "1;32", "HUMAN_REVIEW_REQUIRED": "1;33"},
    "opus": REVIEW_VERDICTS,
}
HEADINGS = {
    "astra": REVIEW_HEADINGS,
    "luna-review": REVIEW_HEADINGS,
    "luna": ("## PR summary", "## Reasons", "## Unmet criteria", "## Remaining risks"),
    "opus": REVIEW_HEADINGS,
}
TITLES = {"astra": "Astra Review", "luna-review": "Luna Code Review", "luna": "Luna Approval", "opus": "Opus Review"}
SEVERITIES = {"critical": "1;31", "high": "1;31", "medium": "1;33", "low": "36", "info": "36"}


def extract_report(mode, raw):
    if mode == "opus":
        response = json.loads(raw)
        if response.get("subtype") != "success" or response.get("is_error") is not False:
            raise ValueError("Opus review failed")
        report = response["result"]
    else:
        events = [json.loads(line) for line in raw.splitlines() if line.strip()]
        if not events or events[-1].get("type") != "turn.completed":
            raise ValueError(f"{TITLES[mode]} did not finish")
        messages = [
            event["item"]["text"] for event in events
            if event.get("type") == "item.completed" and event["item"].get("type") == "agent_message"
        ]
        if not messages:
            raise ValueError(f"{TITLES[mode]} did not return a report")
        report = messages[-1]

    if not isinstance(report, str):
        raise ValueError("Missing report text")
    first_line, *rest = report.splitlines()
    verdict = first_line.removeprefix("Verdict: ")
    if first_line != f"Verdict: {verdict}" or verdict not in VERDICTS[mode]:
        raise ValueError("Missing or invalid verdict")
    if any(heading not in rest for heading in HEADINGS[mode]):
        raise ValueError("Missing required report headings")

    # Treat model output as text, including when it contains terminal control codes.
    safe_report = "".join(
        char for char in report.replace("\r\n", "\n")
        if char in "\t\n" or unicodedata.category(char) not in {"Cc", "Cf"}
    )
    return verdict, safe_report


def render_terminal(mode, verdict, report):
    color = sys.stdout.isatty() and os.environ.get("TERM") != "dumb" and "NO_COLOR" not in os.environ
    width = min(100, max(32, shutil.get_terminal_size(fallback=(88, 24)).columns))

    def style(text, code):
        return f"\033[{code}m{text}\033[0m" if color else text

    def severity(match):
        return style(match[0], SEVERITIES[match[1].lower()])

    title = TITLES[mode]
    print(f"{style(title, '1')}  |  {style(verdict, VERDICTS[mode][verdict])}")
    backtick = chr(96)
    inside_code = False
    for line in report.splitlines()[1:]:
        line = line.expandtabs(2)
        stripped = line.strip()
        if stripped.startswith(backtick * 3) or stripped.startswith("~~~"):
            inside_code = not inside_code
            continue
        if not stripped:
            print()
            continue
        heading = None if inside_code else re.match(r"^#{1,6}\s+(.+)", stripped)
        if heading:
            print(style(heading[1], "1;36"))
            continue

        bold = not inside_code and stripped.startswith("**") and stripped.endswith("**")
        if not inside_code:
            stripped = re.sub(
                r"\x60([^\x60]+)\x60|\*\*([^*]+)\*\*|(?<!\w)__([^_]+)__(?!\w)",
                lambda match: next(group for group in match.groups() if group is not None), stripped,
            )
            stripped = re.sub(r"\[([^]]+)\]\((https?://[^ )]+)\)", r"\1 (\2)", stripped)
        indent = " " * min(8, len(line) - len(line.lstrip()))
        marker = re.match(r"^(?:[-*] |\d+[.)] )", stripped) if not inside_code else None
        bullet = "- " if marker and marker[0] in ("* ", "- ") else marker[0] if marker else ""
        content = stripped[marker.end():] if marker else stripped
        if inside_code:
            print(f"  {indent}{content}")
            continue
        for wrapped in textwrap.wrap(
            content, width=width, initial_indent=f"  {indent}{bullet}",
            subsequent_indent=f"  {indent}{' ' * len(bullet)}",
            break_long_words=False, break_on_hyphens=False,
        ):
            if bold:
                wrapped = style(wrapped, "1")
            if not bold:
                wrapped = re.sub(
                    r"\bSeverity:\s*(critical|high|medium|low|info)\b", severity, wrapped, flags=re.I,
                )
                wrapped = re.sub(
                    r"\bBlocking:\s*(?:yes|true)\b", lambda match: style(match[0], "1;31"), wrapped, flags=re.I,
                )
            print(wrapped)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=VERDICTS)
    parser.add_argument("report", type=Path, help="saved Codex JSONL or earlier Opus JSON")
    parser.add_argument("--markdown", action="store_true", help="emit the validated Markdown for automation")
    args = parser.parse_args()
    try:
        verdict, report = extract_report(args.mode, args.report.read_text(encoding="utf-8"))
    except (OSError, TypeError, AttributeError, KeyError, ValueError):
        parser.exit(1, "Unable to read a valid, completed review report.\n")

    if args.markdown:
        print(report.rstrip())
    else:
        render_terminal(args.mode, verdict, report)


if __name__ == "__main__":
    main()
