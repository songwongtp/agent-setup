#!/usr/bin/env python3
"""Open a named Rex review tab in an explicitly chosen session."""

import argparse
import json
import subprocess
from pathlib import Path


RUN_REVIEW_THEN_SHELL = r'''
status_file=$1
shift
"$@"
result=$?
(
    umask 077
    printf '%s\n' "$result" > "$status_file.tmp" &&
        mv -f "$status_file.tmp" "$status_file"
)
printf '\nLuna command finished with exit status %s. Type exit to close this shell.\n' "$result"
exec /bin/sh -i
'''


def rex_json(*args):
    return json.loads(subprocess.check_output(["rex", *args], text=True))


def window_label(session, window_id):
    windows = rex_json("window", "ls", "-s", session, "--json")["windows"]
    return next((window["label"] for window in windows if window["window_id"] == window_id), None)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("session_id", help="full session ID from rex ls --json")
    parser.add_argument("label", help="Rex tab title")
    parser.add_argument("review_dir", help="reviewer's working directory")
    parser.add_argument("command", nargs=argparse.REMAINDER, help="review command and its arguments")
    args = parser.parse_args()

    if not args.session_id.startswith("session:") or not args.label.strip() or not args.command:
        parser.error("Provide a full Rex session ID, a tab label and a review command.")

    status_file = Path(args.review_dir).resolve() / "luna-tab.exit"
    status_file.unlink(missing_ok=True)
    tab = rex_json(
        "window", "new", "-s", args.session_id, args.label, "-c", str(status_file.parent),
        "--keep-open", "--focus=false", "--json", "--shell=none", "--",
        "/bin/sh", "-c", RUN_REVIEW_THEN_SHELL, "task-flow-luna", str(status_file), *args.command,
    )
    window_id = tab["window_id"]
    actual = window_label(args.session_id, window_id)
    if actual is None:
        parser.exit(1, f"Rex created tab {window_id}, but it was not listed in the selected session.\n")
    if actual != args.label:
        subprocess.run(
            ["rex", "window", "rename", "-s", args.session_id, window_id, args.label],
            stdout=subprocess.DEVNULL, check=True,
        )
        if window_label(args.session_id, window_id) != args.label:
            parser.exit(1, f"Could not verify the label of Rex tab {window_id}.\n")

    print(json.dumps({**tab, "label": args.label}))


if __name__ == "__main__":
    main()
