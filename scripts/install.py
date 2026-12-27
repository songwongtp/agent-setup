"""Install shared instructions, pinned skills and optional local tool launchers."""

import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import sys

from caveman_hook import config_dir, merged_hooks
from external import prepare_skills, prepare_tools, selected_skills


REPO = Path(__file__).resolve().parents[1]


class Installer:
    def __init__(self, repo, home):
        self.repo = repo
        self.home = home
        self.cache = repo / ".managed"
        self.backups = None

    def backup(self, destination, name, copy=False):
        if not (destination.exists() or destination.is_symlink()):
            return
        if self.backups is None:
            root = self.home / ".agent-setup-backups"
            root.mkdir(mode=0o700, parents=True, exist_ok=True)
            self.backups = Path(tempfile.mkdtemp(prefix="backup.", dir=root))
            print(f"Backups: {self.backups}")
        backup = self.backups / name
        backup.parent.mkdir(parents=True, exist_ok=True)
        if copy:
            shutil.copy2(destination, backup)
        else:
            shutil.move(destination, backup)
        print(f"Backed up {destination} to {backup}")

    def managed_skill(self, destination):
        if not destination.is_symlink():
            return False
        source = Path(os.path.abspath(destination.parent / os.readlink(destination)))
        if destination.name == "sample-planning-flow" and source == self.repo / "skills/sample-planning-flow":
            return True
        return source.is_relative_to(self.cache / "skills" / destination.name)

    def link(self, source, destination, name):
        if not source.exists():
            raise ValueError(f"Missing source: {source}")
        destination.parent.mkdir(parents=True, exist_ok=True)
        if destination.is_symlink() and destination.resolve() == source.resolve():
            print(f"Already linked: {destination}")
            return
        if destination.parent.resolve() / destination.name == source:
            return
        if self.managed_skill(destination):
            destination.unlink()
        else:
            self.backup(destination, name)
        destination.symlink_to(source)
        print(f"Linked {destination} -> {source}")

    def prune(self, directory, names):
        if directory.is_dir():
            for path in directory.iterdir():
                if path.name not in names and self.managed_skill(path):
                    path.unlink()
                    print(f"Unlinked unselected managed skill: {path}")

    def install_client(self, client, skills):
        if client == "codex":
            codex = config_dir(client, self.home)
            shared = self.home / ".agents/skills"
            legacy = codex / "skills"
            self.link(self.repo / "AGENTS.md", codex / "AGENTS.md", "codex/AGENTS.md")
            for name, source in skills.items():
                old, new = legacy / name, shared / name
                if (old.exists() or old.is_symlink()) and not (new.exists() or new.is_symlink()):
                    self.link(source, old, f"codex/skills/{name}")
                else:
                    self.link(source, new, f"agents/skills/{name}")
                    if legacy.resolve() not in (shared.resolve(), (self.repo / "skills").resolve()):
                        self.backup(old, f"codex/skills/{name}")
            self.prune(shared, skills)
            self.prune(legacy, skills)
        else:
            claude = config_dir(client, self.home)
            self.link(self.repo / "AGENTS.md", claude / "CLAUDE.md", "claude/CLAUDE.md")
            for name, source in skills.items():
                self.link(source, claude / "skills" / name, f"claude/skills/{name}")
            self.prune(claude / "skills", skills)
        self.install_caveman_hooks(client, "caveman" in skills)

    def install_caveman_hooks(self, client, enabled):
        filename = "hooks.json" if client == "codex" else "settings.json"
        destination = config_dir(client, self.home) / filename
        target = destination.resolve()
        if not target.exists() and not enabled:
            return
        settings = json.loads(target.read_text()) if target.exists() else {}
        updated = merged_hooks(settings, client, config_dir(client, self.home), enabled)
        if updated == settings:
            return
        mode = target.stat().st_mode & 0o777 if target.exists() else 0o600
        self.backup(target, f"{client}/{filename}", copy=True)
        target.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile("w", dir=target.parent, delete=False) as stream:
            temporary = Path(stream.name)
            os.fchmod(stream.fileno(), mode)
            json.dump(updated, stream, indent=2)
            stream.write("\n")
        try:
            temporary.replace(target)
        finally:
            temporary.unlink(missing_ok=True)
        print(f"{'Enabled' if enabled else 'Removed'} Caveman hooks for {client}")

    def install_commands(self, commands):
        directory = self.cache / "bin"
        directory.mkdir(parents=True, exist_ok=True)
        for path in directory.iterdir():
            if path.name not in commands and path.is_file() and not path.is_symlink():
                if path.read_text().startswith("#!/bin/sh\n# agent-setup managed command\n"):
                    path.unlink()
        for name, content in commands.items():
            target = directory / name
            if target.is_symlink():
                raise ValueError(f"Unmanaged file at {target}")
            if target.exists():
                previous = target.read_text()
                if not previous.startswith("#!/bin/sh\n# agent-setup managed command\n"):
                    raise ValueError(f"Unmanaged file at {target}")
                if previous == content and os.access(target, os.X_OK):
                    continue
            target.write_text(content)
            target.chmod(0o755)
        if commands:
            print(f"Optional tools are available in {directory}. Run explicitly; no client integration was enabled.")


def main():
    manifest = json.loads((REPO / "external-skills.json").read_text())
    skill_names = sorted(entry["name"] for entry in manifest["skills"])
    parser = argparse.ArgumentParser(description=__doc__)
    clients = parser.add_mutually_exclusive_group()
    clients.add_argument("--codex", dest="clients", action="store_const", const=["codex"])
    clients.add_argument("--claude", dest="clients", action="store_const", const=["claude"])
    clients.add_argument("--both", dest="clients", action="store_const", const=["codex", "claude"])
    parser.set_defaults(clients=["codex"])
    parser.add_argument("--skill", choices=skill_names, action="append", default=[], help="Install an individual external skill; repeat as needed")
    parser.add_argument("--tool", choices=sorted(manifest["tools"]), action="append", default=[], help="Install an individual tool; repeat as needed")
    parser.add_argument("--custom-only", action="store_true", help="Skip default external skills (works offline with no additional selections)")
    args = parser.parse_args()
    selected_names = set(args.skill)
    if not args.custom_only:
        selected_names.update(entry["name"] for entry in manifest["skills"] if entry.get("default"))
    installer = Installer(REPO, Path.home())
    installer.cache.mkdir(exist_ok=True)
    selected = selected_skills(manifest, selected_names, args.clients)
    if any("caveman" in skills for skills in selected.values()) and not shutil.which("node"):
        raise ValueError("Node.js is required for the pinned Caveman hooks")
    sources = prepare_skills(REPO, installer.cache, manifest, selected)
    commands = prepare_tools(REPO, installer.cache, manifest, set(args.tool))
    custom = {file.parent.name: file.parent for file in (REPO / "skills").glob("*/SKILL.md")}
    for client in args.clients:
        external = {name: sources[name] for name in selected.get(client, {})}
        if custom.keys() & external.keys():
            raise ValueError(f"External skill conflicts with custom skill: {custom.keys() & external.keys()}")
        installer.install_client(client, {**custom, **external})
    installer.install_commands(commands)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        sys.exit(f"Installation failed: {error}")
