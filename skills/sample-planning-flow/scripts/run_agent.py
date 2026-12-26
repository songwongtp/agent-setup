#!/usr/bin/env python3
"""Run one independent planning or review call using a signed-in local CLI."""

import argparse
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "scripts"))
from caveman_hook import headless_style


def command_for(provider, model, reply_path, reasoning_effort=None):
    if provider == "claude":
        return [
            "claude", "--restricted", "--strict-mcp-config", "--mcp-config",
            '{"mcpServers":{}}', "--tools", "", "--disable-slash-commands",
            "--no-session-persistence", "--model", model,
            "--output-format", "json", "-p",
        ]
    command = ["codex", "--no-daemon", "-a", "never", "exec"]
    if reasoning_effort:
        command.extend(["--effort", reasoning_effort])
    return [
        *command, "--ignore-user-config",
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


def run(provider, model, prompt, timeout, reasoning_effort=None, evidence_dir=None):
    style = headless_style(provider)
    if style:
        prompt = style + "\n\n" + prompt
    if evidence_dir is not None:
        evidence_dir.mkdir(mode=0o700)
    with TemporaryDirectory(prefix="sample-planning-agent-") as scratch:
        reply_path = Path(scratch) / "reply.md"
        artifacts = evidence_dir or Path(scratch)
        command = command_for(provider, model, reply_path, reasoning_effort)
        status = {"command": command, "exit_code": None}
        stdout_path = artifacts / "stdout.log"
        stderr_path = artifacts / "stderr.log"
        try:
            with stdout_path.open("wb") as stdout, stderr_path.open("wb") as stderr:
                result = subprocess.run(
                    command, cwd=scratch, input=prompt, stdout=stdout, stderr=stderr,
                    text=True, timeout=timeout,
                )
            status["exit_code"] = result.returncode
        except (OSError, subprocess.TimeoutExpired) as error:
            status["failure"] = type(error).__name__
            raise
        finally:
            (artifacts / "process.json").write_text(json.dumps(status, indent=2) + "\n", encoding="utf-8")
            if evidence_dir is not None and reply_path.exists():
                shutil.copyfile(reply_path, evidence_dir / "reply.md")
        if result.returncode:
            diagnostic = stderr_path.read_text(encoding="utf-8", errors="replace") + stdout_path.read_text(encoding="utf-8", errors="replace")
            raise RuntimeError(reported_failure(provider, model, diagnostic))
        if provider == "claude":
            response = json.loads(stdout_path.read_text(encoding="utf-8"))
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
    parser.add_argument("--evidence-dir", type=Path, help="New directory inside an existing private artifact folder for raw output and process status.")
    args = parser.parse_args()
    prompt = sys.stdin.read()
    if not prompt.strip():
        parser.error("supply the role prompt on standard input")
    if args.timeout < 1:
        parser.error("--timeout must be positive")
    if args.reasoning_effort and args.provider != "codex":
        parser.error("--reasoning-effort requires the Codex provider")
    try:
        print(run(args.provider, args.model, prompt, args.timeout, args.reasoning_effort, args.evidence_dir))
    except subprocess.TimeoutExpired:
        parser.exit(1, f"{args.provider} ({args.model}) timed out after {args.timeout} seconds.\n")
    except FileNotFoundError:
        if args.evidence_dir is not None and not args.evidence_dir.is_dir():
            parser.exit(1, "Create the private parent directory for --evidence-dir first.\n")
        parser.exit(1, f"Install {args.provider} and make it available on PATH.\n")
    except FileExistsError:
        parser.exit(1, "Use a new --evidence-dir for each call.\n")
    except (RuntimeError, json.JSONDecodeError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
