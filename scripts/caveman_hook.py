"""Managed registration of pinned Caveman hooks and headless style context."""

import argparse
import os
from pathlib import Path
import shlex
import subprocess


MODES = {"caveman", "ultracave", "megacave"}
EVENTS = ("SessionStart", "UserPromptSubmit", "SubagentStart")
UPSTREAM_HOOKS = {
    "codex": {
        "SessionStart": (".codex/codex-sessionstart.js", [], "Loading caveman mode", 5),
        "SubagentStart": (".codex/codex-sessionstart.js", [], "Loading caveman mode for subagent", 5),
    },
    "claude": {
        "SessionStart": ("src/hooks/caveman-activate.js", [], "Loading caveman mode", 30),
        "UserPromptSubmit": ("src/hooks/caveman-mode-tracker.js", [], "Tracking caveman mode", 30),
        "SubagentStart": ("src/hooks/caveman-activate.js", ["--subagent"], "Loading caveman mode for subagent", 30),
    },
}


def config_dir(client, home=None):
    variable = "CODEX_HOME" if client == "codex" else "CLAUDE_CONFIG_DIR"
    return Path(os.environ.get(variable) or (home or Path.home()) / f".{client}").absolute()


def skill_path(client, directory, mode):
    roots = [directory / "skills"]
    if client == "codex":
        roots.insert(0, Path.home() / ".agents/skills")
    return next((root / mode / "SKILL.md" for root in roots if (root / mode / "SKILL.md").is_file()), None)


def style_context(mode):
    return (
        f"Caveman mode: {mode}. Follow the installed Caveman skill for concise conversational prose. "
        "Answer first, remove filler, preserve technical facts, code, commands, exact errors, "
        "approval gates and required structured output. Use normal prose when clarity or safety requires it."
    )


def headless_style(client, cwd=None):
    """Use the pinned native config resolver for isolated CLI calls that disable hooks."""
    providers = (client, "claude" if client == "codex" else "codex")
    skill = next((path for provider in providers if (path := skill_path(provider, config_dir(provider), "caveman"))), None)
    if skill is None:
        return ""
    resolver = skill.parent / "hook-runtime/src/hooks/caveman-config.js"
    if not resolver.is_file():
        return ""
    try:
        result = subprocess.run(
            ["node", "-e", "process.stdout.write(require(process.argv[1]).getDefaultMode(process.argv[2]))", str(resolver), str(cwd or Path.cwd())],
            capture_output=True, text=True, timeout=5, check=True,
        )
    except (OSError, subprocess.SubprocessError):
        return ""
    mode = result.stdout.strip()
    if mode in MODES and any(skill_path(provider, config_dir(provider), mode) for provider in providers):
        return style_context(mode)
    return ""


def managed_handler(handler):
    if handler.get("type") != "command":
        return False
    try:
        command = shlex.split(handler.get("command", ""))
    except ValueError:
        return False
    # Migrate the earlier agent-setup Python hook without touching external plugins.
    if len(command) == 5 and Path(command[1]).name == "caveman_hook.py" and command[2:4] == ["--agent-setup", "--client"]:
        return True
    if len(command) not in (4, 5) or command[0] != "env" or not command[1].startswith("CLAUDE_PLUGIN_ROOT=") or command[2] != "node":
        return False
    path = Path(command[3])
    return "/.managed/skills/caveman/" in str(path) and "/hook-runtime/" in str(path) and path.name in ("codex-sessionstart.js", "caveman-activate.js", "caveman-mode-tracker.js")


def native_hooks(client, directory):
    skill = skill_path(client, directory, "caveman")
    if skill is None:
        raise ValueError(f"Missing installed Caveman skill for {client}")
    runtime = skill.resolve().parent / "hook-runtime"
    commands = {}
    for event, (filename, arguments, label, timeout) in UPSTREAM_HOOKS[client].items():
        script = runtime / filename
        if not script.is_file():
            raise ValueError(f"Missing pinned Caveman hook: {script}; reinstall Caveman")
        command = shlex.join(["env", f"CLAUDE_PLUGIN_ROOT={skill.parents[2]}", "node", str(script), *arguments])
        group = {"hooks": [{"type": "command", "command": command, "timeout": timeout, "statusMessage": label}]}
        if client == "codex" and event == "SessionStart":
            group["matcher"] = "startup|resume"
        commands[event] = group
    return commands


def merged_hooks(settings, client, directory, enabled):
    """Replace only agent-setup-managed handlers, preserving unrelated groups."""
    hooks = settings.get("hooks", {})
    expected = native_hooks(client, directory) if enabled else {}
    updated = dict(hooks)
    for event in EVENTS:
        groups = hooks.get(event, [])
        remaining = []
        for group in groups:
            handlers = group.get("hooks", [])
            kept = [handler for handler in handlers if not managed_handler(handler)]
            if kept or not handlers:
                remaining.append({**group, "hooks": kept} if kept != handlers else group)
        if event in expected:
            remaining.append(expected[event])
        if remaining:
            updated[event] = remaining
        else:
            updated.pop(event, None)
    return {**settings, "hooks": updated} if updated or "hooks" in settings else settings


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--client", choices=("codex", "claude"), required=True)
    parser.add_argument("--style", action="store_true", help="Print concise context for isolated headless callers")
    parser.add_argument("--agent-setup", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.style:
        print(headless_style(args.client))


if __name__ == "__main__":
    main()
