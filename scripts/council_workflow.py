#!/usr/bin/env python3
"""Use the pinned Council runtime inside the shared workflows."""

import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unicodedata

from caveman_hook import headless_style
from external import install_tool, tool_entry


REPO = Path(__file__).resolve().parents[1]
CACHE = REPO / ".managed"
STATE = CACHE / "council-workflows"
REVIEWERS = {"astra": ("codex", "gpt-6.3-astra"), "opus": ("claude", "opus")}
INSPECTORS = {**REVIEWERS, "luna": ("codex", "gpt-6-luna")}
EFFORT = "xhigh"
CONFIG = {
    "version": 1,
    "seats": ["codex", "claude"],
    "default_guest": {"codex": "codex", "claude": "claude"},
    "models": {provider: {"model": model, "effort": EFFORT} for provider, model in REVIEWERS.values()},
    "build_connectors": False,
}


def runtime(install=False):
    if sys.version_info < (3, 10):
        raise ValueError("Council requires Python 3.10 or later")
    tool = json.loads((REPO / "external-skills.json").read_text())["tools"]["council"]
    if install:
        CACHE.mkdir(exist_ok=True)
        return install_tool(REPO, CACHE, "council", tool).parent
    destination, entry = tool_entry(REPO, CACHE, "council", tool)
    if not (destination / ".complete").is_file() or not entry.is_file():
        raise ValueError("Install the pinned Council runtime with scripts/council_workflow.py install or --tool council")
    return entry.parent


def environment():
    STATE.mkdir(mode=0o700, parents=True, exist_ok=True)
    if STATE.stat().st_mode & 0o077:
        raise ValueError(f"Council workflow state must be private: {STATE}")
    config = STATE / "config.json"
    if not config.exists():
        # Publish the complete config atomically when independent planners start together.
        with tempfile.NamedTemporaryFile("w", dir=STATE, delete=False, encoding="utf-8") as stream:
            temporary = Path(stream.name)
            json.dump(CONFIG, stream, indent=2)
        try:
            os.link(temporary, config)
        except FileExistsError:
            pass
        finally:
            temporary.unlink()
    if json.loads(config.read_text()) != CONFIG:
        raise ValueError(f"Unexpected Council workflow configuration at {config}; review before proceeding")
    return dict(os.environ, COUNCIL_HOME=str(STATE))


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def plan_identity(plan, record, reviewed_sha=None, evidence=None):
    plan, record = Path(plan).resolve(), Path(record)
    identity = {"plan": str(plan), "sha256": digest(plan)}
    if reviewed_sha is not None:
        if reviewed_sha != identity["sha256"]:
            raise ValueError("Plan changed after review; review the current plan again")
        evidence = Path(evidence).resolve(strict=True)
        if not evidence.is_file():
            raise ValueError("Plan review evidence must be a file")
        identity["review_evidence"] = str(evidence)
        if record.exists():
            if json.loads(record.read_text()) != identity:
                raise ValueError("Existing plan approval belongs to a different review; use a new record")
        else:
            with record.open("x", encoding="utf-8") as stream:
                json.dump(identity, stream, indent=2)
    else:
        saved = json.loads(record.read_text())
        if any(saved.get(key) != value for key, value in identity.items()):
            raise ValueError("Plan changed after approval; review and approve the current plan")
        if not Path(saved["review_evidence"]).is_file():
            raise ValueError("Approved plan review evidence is missing")
    print(identity["sha256"])


def council_call(args):
    scripts = runtime()
    action = args.action
    if action == "roles":
        reviewer, _ = REVIEWERS[args.reviewer]
        inspector, _ = INSPECTORS[args.inspector or args.reviewer]
        command = [scripts / "runner.py", "roles", "--host", args.host, "--builder", args.host,
                   "--reviewer", reviewer, "--inspector", inspector]
    elif action in ("review", "inspect", "check"):
        command = [scripts / "runner.py", action, "--host", args.host, "--repo", args.repo,
                   "--plan", args.plan]
        if action == "check":
            command += ["--approval", args.approval]
        else:
            provider, model = (REVIEWERS if action == "review" else INSPECTORS)[args.reviewer]
            message = "\n\n".join(filter(None, (args.message, headless_style(provider, args.repo))))
            command += ["--model", model, "--effort", EFFORT, "--artifacts", args.artifacts,
                        "--timeout", str(args.timeout), "--message", message]
            if action == "review":
                command += ["--reviewer", provider]
                if args.resume:
                    command += ["--resume", args.resume]
            else:
                command += ["--builder", args.host, "--inspector", provider, "--base", args.base]
            if args.feedback:
                command += ["--feedback", args.feedback]
            if args.room:
                command += ["--room", args.room]
    elif action == "planner":
        with tempfile.TemporaryDirectory(prefix="council-brief-") as temporary:
            brief = Path(args.brief)
            style = headless_style("codex", args.cwd)
            if style:
                managed_brief = Path(temporary) / "brief.md"
                managed_brief.write_text(style + "\n\n" + brief.read_text())
                brief = managed_brief
            command = [scripts / "ask.py", "codex", "--host", args.host, "--model", "gpt-6.2-sol",
                       "--effort", EFFORT, "--brief", brief,
                       "--run-dir", args.run_dir, "--cwd", args.cwd, "--timeout", str(args.timeout)]
            command += ["--room", args.room] if args.room else ["--standalone"]
            return subprocess.run([sys.executable, *map(str, command)], env=environment()).returncode
    elif action == "watch":
        command = [scripts / "watch.py", "--room", args.room, "--port", str(args.port)]
        if args.no_open:
            command += ["--no-open"]
    else:
        command = [scripts / "ask.py", "--host", args.host, "--room", args.room]
        command += ["--say", args.file] if action == "say" else ["--notes"]
    return subprocess.run([sys.executable, *map(str, command)], env=environment()).returncode


def report(path, reviewer, repo, plan):
    """Translate a successful structured review to task-flow's report contract."""
    result = json.loads(Path(path).read_text())
    provider, model = INSPECTORS[reviewer]
    if (result.get("status") != "completed" or result.get("exit_code") != 0
            or result.get("mode") != "inspect" or result.get("provider") != provider
            or result.get("requested_model") != model or result.get("requested_effort") != EFFORT):
        raise ValueError("Missing completed inspection using the selected reviewer")
    if result.get("effective_model") not in (None, model) or result.get("effective_effort") not in (None, EFFORT):
        raise ValueError("Inspection reported a different model or effort")
    observed = result.get("observed_models") or []
    if provider == "claude" and any("opus" not in name.lower() for name in observed):
        raise ValueError("Inspection reported a non-Opus model")
    repo, plan = Path(repo).resolve(), Path(plan).resolve()
    if result.get("repo") != str(repo) or result.get("plan") != str(plan) or result.get("plan_sha256") != digest(plan):
        raise ValueError("Inspection belongs to a different repository or plan revision")
    # Reuse the pinned runner's schema and snapshot calculation at handoff, too.
    spec = importlib.util.spec_from_file_location("council_runner", runtime() / "runner.py")
    runner = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(runner)
    try:
        response = runner.validate_review(result["response"])
        snapshot = result["snapshot"]
        if runner.snapshot(repo, snapshot["base"])["sha256"] != snapshot["sha256"]:
            raise ValueError("Code changed after inspection; inspect the current patch again")
    except runner.RunError as error:
        raise ValueError(str(error)) from error
    findings = response["findings"]
    verdict = response["verdict"]
    blocking = any(finding["severity"] in ("high", "medium") for finding in findings)
    if verdict != "BLOCKED" and (verdict == "REVISE") != blocking:
        raise ValueError("Inspection verdict conflicts with the material findings; request clarification")
    lines = [f"Verdict: {verdict}", "", "## Summary", response["summary"], "", "## Findings"]
    for finding in findings:
        severity = finding["severity"]
        lines.append(f"- {finding['id']} · Severity: {severity} · Blocking: {'yes' if severity != 'low' else 'no'} · {finding['path']}")
        lines.append(f"  Evidence: {finding['evidence']}")
        lines.append(f"  Suggested fix: {finding['fix']}")
    if not findings:
        lines.append("None.")
    lines.extend(["", "## Remaining risks", *[f"- {text}" for text in response["limitations"] or ["None reported."]],
                  "", "## Coverage", *[f"- {text}" for text in response["coverage"]]])
    print("".join(char for char in "\n".join(lines)
                  if char in "\t\n" or unicodedata.category(char) not in {"Cc", "Cf"}))


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("install", help="Fetch only the pinned runtime; do not change installed client links")
    roles = commands.add_parser("roles", help="Resolve Council provider roles for the selected reviewers")
    roles.add_argument("--host", required=True, choices=("codex", "claude"))
    roles.add_argument("--reviewer", choices=REVIEWERS, default="astra")
    roles.add_argument("--inspector", choices=INSPECTORS)
    for action in ("review", "inspect", "check"):
        command = commands.add_parser(action)
        command.add_argument("--host", required=True, choices=("codex", "claude"))
        command.add_argument("--repo", required=True, type=Path)
        command.add_argument("--plan", required=True, type=Path)
        if action == "check":
            command.add_argument("--approval", required=True, type=Path)
            continue
        command.add_argument("--reviewer", choices=REVIEWERS if action == "review" else INSPECTORS, default="astra")
        command.add_argument("--artifacts", required=True, type=Path)
        command.add_argument("--timeout", type=int, default=600)
        command.add_argument("--room")
        command.add_argument("--feedback", type=Path)
        command.add_argument("--message", default=(
            "Review the exact plan and agreed proof commands, expected results, baseline and equivalent-path behavior, "
            "including implicit aliases and formerly rejected inputs. Check material proof gaps, shared decisions, "
            "clear effect boundaries and proportionate scope. Turn concrete risks, including interactions and "
            "failure paths, into feasible proof. Reuse existing fixtures and valid evidence."
            if action == "review" else
            "Check the exact implementation against the agreed proof results, baseline and equivalent-path behavior, "
            "side effects, and affected accepted and rejected inputs. Check avoidable branching, conditional state, "
            "interface churn and redundant fixtures. Trace interacting operations, ordering, failure paths and shared state. "
            "For a concrete material evidence gap, identify the reachable case and smallest meaningful check. "
            "Reuse valid evidence and suggest simplifications that preserve behavior. "
            "High/medium findings are blocking; low findings are advisory. Focus follow-ups on changes and prior blockers."))
        if action == "review":
            command.add_argument("--resume", type=Path)
        else:
            command.add_argument("--base", required=True)
    planner = commands.add_parser("planner", help="Run an independent Sol planner, optionally in a Live room")
    planner.add_argument("--host", required=True, choices=("codex", "claude"))
    planner.add_argument("--room")
    planner.add_argument("--brief", required=True, type=Path)
    planner.add_argument("--run-dir", required=True, type=Path)
    planner.add_argument("--cwd", required=True, type=Path)
    planner.add_argument("--timeout", type=int, default=600)
    for action in ("say", "notes"):
        command = commands.add_parser(action)
        command.add_argument("--host", required=True, choices=("codex", "claude"))
        command.add_argument("--room", required=True)
        if action == "say":
            command.add_argument("--file", required=True, type=Path)
    watch = commands.add_parser("watch")
    watch.add_argument("--room", required=True)
    watch.add_argument("--port", type=int, default=5879)
    watch.add_argument("--no-open", action="store_true")
    for action in ("record-plan", "check-plan"):
        command = commands.add_parser(action)
        command.add_argument("--plan", required=True, type=Path)
        command.add_argument("--record", required=True, type=Path)
        if action == "record-plan":
            command.add_argument("--reviewed-sha", required=True)
            command.add_argument("--evidence", required=True, type=Path)
    render = commands.add_parser("report")
    render.add_argument("result", type=Path)
    render.add_argument("--reviewer", choices=INSPECTORS, default="astra")
    render.add_argument("--repo", required=True, type=Path)
    render.add_argument("--plan", required=True, type=Path)
    args = parser.parse_args()
    try:
        if args.action == "install":
            print(runtime(install=True))
        elif args.action == "record-plan":
            plan_identity(args.plan, args.record, args.reviewed_sha, args.evidence)
        elif args.action == "check-plan":
            plan_identity(args.plan, args.record)
        elif args.action == "report":
            report(args.result, args.reviewer, args.repo, args.plan)
        else:
            return council_call(args)
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"Workflow Council: {error}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
