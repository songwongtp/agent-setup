#!/usr/bin/env python3
"""Run one independent planning or review call using a signed-in local CLI."""

import argparse
import json
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory


def command_for(provider, model, reply_path, reasoning_effort=None):
    if provider == "claude":
        return [
            "claude", "--restricted", "--strict-mcp-config", "--mcp-config",
            '{"mcpServers":{}}', "--tools", "", "--disable-slash-commands",
            "--no-session-persistence", "--model", model,
            "--output-format", "json", "-p",
        ]
    command = ["codex", "--no-daemon", "-a", "never"]
    if reasoning_effort:
        command.extend(["--config", f"model_reasoning_effort={json.dumps(reasoning_effort)}"])
    return [
        *command, "exec", "--ignore-user-config",
        "--disable", "hooks", "--sandbox", "read-only", "--ephemeral",
        "--skip-git-repo-check", "--color", "never", "--model", model,
        "--output-last-message", str(reply_path), "-",
    ]


def reported_failure(provider, model, diagnostic):
    context = f"{provider} ({model})"
    if re.search(r"quota|usage limit|rate[_ -]limit|hit your limit|out of extra usage", diagnostic, re.I):
        return f"{context} reported a quota or rate limit."
    if re.search(r"not logged in|unauthorized|invalid api key|authentication", diagnostic, re.I):
        return f"{context} needs an active CLI sign-in."
    if re.search(r"unsupported model|model.not.found|model.+not supported", diagnostic, re.I):
        return f"{context} is unavailable through this CLI."
    return f"{context} failed. Check its local CLI setup before retrying."


def run(provider, model, prompt, timeout, reasoning_effort=None):
    with TemporaryDirectory(prefix="sample-planning-agent-") as scratch:
        reply_path = Path(scratch) / "reply.md"
        result = subprocess.run(
            command_for(provider, model, reply_path, reasoning_effort),
            cwd=scratch,
            input=prompt,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        if result.returncode:
            raise RuntimeError(reported_failure(provider, model, result.stderr + result.stdout))
        if provider == "claude":
            response = json.loads(result.stdout)
            if response.get("is_error"):
                raise RuntimeError(reported_failure(provider, model, str(response.get("result", ""))))
            reply = response.get("result", "")
        else:
            reply = reply_path.read_text(encoding="utf-8") if reply_path.exists() else ""
        if not isinstance(reply, str) or not reply.strip():
            raise RuntimeError(f"{provider} ({model}) returned no planning text.")
        return reply.strip()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("provider", choices=("claude", "codex"))
    parser.add_argument("--model", required=True)
    parser.add_argument("--reasoning-effort", help="Codex model reasoning effort, such as xhigh.")
    parser.add_argument("--timeout", type=int, default=300, help="Maximum seconds for this call.")
    args = parser.parse_args()
    prompt = sys.stdin.read()
    if not prompt.strip():
        parser.error("supply the role prompt on standard input")
    if args.timeout < 1:
        parser.error("--timeout must be positive")
    if args.reasoning_effort and args.provider != "codex":
        parser.error("--reasoning-effort requires the Codex provider")
    try:
        print(run(args.provider, args.model, prompt, args.timeout, args.reasoning_effort))
    except subprocess.TimeoutExpired:
        parser.exit(1, f"{args.provider} ({args.model}) timed out after {args.timeout} seconds.\n")
    except FileNotFoundError:
        parser.exit(1, f"Install {args.provider} and make it available on PATH.\n")
    except (RuntimeError, json.JSONDecodeError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
