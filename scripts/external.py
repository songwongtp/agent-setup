"""Fetch pinned external skills and install optional tools into the checkout cache."""

import hashlib
import json
import os
from pathlib import Path
import platform
import re
import shlex
import shutil
import subprocess
import tarfile
import tempfile


FORMAT_VERSION = 1


def run(*args, **kwargs):
    subprocess.run([str(arg) for arg in args], check=True, **kwargs)


def selected_skills(manifest, names, clients):
    entries = {entry["name"]: entry for entry in manifest["skills"]}
    selected = {}

    def include(name, client):
        entry = entries[name]
        if client not in entry["clients"]:
            raise ValueError(f"{name} is required but unavailable for {client}")
        if name in selected.setdefault(client, {}):
            return
        selected[client][name] = entry
        for dependency in entry.get("requires", []):
            include(dependency, client)

    for client in clients:
        for entry in entries.values():
            if entry["name"] in names and client in entry["clients"]:
                include(entry["name"], client)
    return selected


def checkout_source(source, directory):
    revision = source["revision"]
    if not re.fullmatch(r"[0-9a-f]{40}", revision):
        raise ValueError(f"Expected a full Git commit, got {revision}")
    print(f"Fetching {source['repository']} at {revision[:12]}", flush=True)
    run("git", "init", "-q", directory)
    run("git", "-C", directory, "fetch", "--quiet", "--no-tags", "--depth=1", source["repository"], revision)
    run("git", "-C", directory, "checkout", "--quiet", "--detach", "FETCH_HEAD")
    actual = subprocess.check_output(["git", "-C", str(directory), "rev-parse", "HEAD"], text=True).strip()
    if actual != revision:
        raise ValueError(f"Fetched revision {actual}, expected {revision}")


def normalize_skill(directory, explicit):
    """Keep client permissions at their existing defaults and enforce manual entry points."""
    skill = directory / "SKILL.md"
    text = skill.read_text()
    if not text.startswith("---\n"):
        raise ValueError(f"Missing frontmatter: {skill}")
    header, body = text[4:].split("\n---\n", 1)
    header = re.sub(r"(?m)^(?:allowed-tools|effort):[^\n]*(?:\n[ \t]+[^\n]*)*\n?", "", header)
    explicit = explicit or bool(re.search(r"(?m)^disable-model-invocation:\s*true\s*$", header))
    if explicit:
        header = re.sub(r"(?m)^disable-model-invocation:[^\n]*\n?", "", header).rstrip()
        header += "\ndisable-model-invocation: true"
        metadata = directory / "agents/openai.yaml"
        metadata.parent.mkdir(exist_ok=True)
        policy = metadata.read_text() if metadata.exists() else ""
        if re.search(r"(?m)^\s+allow_implicit_invocation:", policy):
            policy = re.sub(r"(?m)^(\s+allow_implicit_invocation:).*", r"\1 false", policy)
        elif re.search(r"(?m)^policy:\s*$", policy):
            policy = re.sub(r"(?m)^policy:\s*$", "policy:\n  allow_implicit_invocation: false", policy)
        else:
            policy = policy.rstrip() + "\npolicy:\n  allow_implicit_invocation: false\n"
        metadata.write_text(policy.lstrip("\n"))
    if directory.name == "archify":
        body = ("\nFor local managed use, set `ARCHIFY_UPDATE_CHECK_DISABLED=1` and "
                "`ARCHIFY_UPDATE_NOTICE_DISABLED=1` on Archify commands. Use local diagrams "
                "on request. Ask before enabling external integrations or publishing artifacts.\n" + body)
    elif directory.name == "caveman":
        body = ("\nThe `ultracave` and `megacave` aliases are optional. If the requested alias is "
                "unavailable, explain how to install it with `--skill ultracave` or `--skill megacave` and retain the current mode.\n" + body)
    skill.write_text("---\n" + header.rstrip() + "\n---\n" + body)


def prepare_skills(repo, cache, manifest, selected):
    entries = {name: entry for skills in selected.values() for name, entry in skills.items()}
    paths = {}
    with tempfile.TemporaryDirectory(prefix="skill-sources-", dir=cache) as temporary:
        sources = {}
        for name, entry in entries.items():
            source = manifest["sources"][entry["source"]]
            adapter = (repo / entry["adapter"]).read_bytes() if "adapter" in entry else b""
            identity = json.dumps([FORMAT_VERSION, entry, source], sort_keys=True).encode() + adapter
            key = source["revision"] + "-" + hashlib.sha256(identity).hexdigest()[:12]
            destination = cache / "skills" / name / key
            paths[name] = destination
            if (destination / "SKILL.md").is_file():
                continue
            if entry["source"] not in sources:
                checkout = Path(temporary) / entry["source"]
                checkout_source(source, checkout)
                sources[entry["source"]] = checkout
            checkout = sources[entry["source"]]
            upstream = checkout / entry["path"]
            if not upstream.resolve().is_relative_to(checkout.resolve()):
                raise ValueError(f"Invalid skill path: {entry['path']}")
            destination.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryDirectory(prefix="skill-", dir=destination.parent) as staging:
                skill_dir = Path(staging) / name
                if upstream.is_dir():
                    shutil.copytree(upstream, skill_dir, symlinks=True)
                    if adapter:
                        (skill_dir / "SKILL.md").rename(skill_dir / "UPSTREAM-SKILL.md")
                elif upstream.is_file() and adapter:
                    skill_dir.mkdir()
                    shutil.copy2(upstream, skill_dir / upstream.name)
                else:
                    raise ValueError(f"Missing skill directory: {entry['path']}")
                if adapter:
                    (skill_dir / "SKILL.md").write_bytes(adapter)
                for license_file in [*checkout.glob("LICENSE*"), checkout / "NOTICE", checkout / "LICENSING.md", checkout / "THIRD_PARTY_NOTICES.md"]:
                    if license_file.is_file():
                        shutil.copy2(license_file, skill_dir / ("UPSTREAM-" + license_file.name))
                normalize_skill(skill_dir, entry.get("explicit", False))
                if entry.get("hook_files"):
                    runtime = skill_dir / "hook-runtime"
                    for filename in entry["hook_files"]:
                        source_file = checkout / filename
                        target = runtime / filename
                        if (not source_file.is_file() or not source_file.resolve().is_relative_to(checkout.resolve())
                                or not target.resolve().is_relative_to(runtime.resolve())):
                            raise ValueError(f"Missing or invalid upstream hook: {filename}")
                        target.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copy2(source_file, target)
                    rules = runtime / "skills" / name / "SKILL.md"
                    rules.parent.mkdir(parents=True, exist_ok=True)
                    rules.symlink_to("../../../SKILL.md")
                skill_dir.rename(destination)
                print(f"Prepared {name} at {source['revision'][:12]}", flush=True)
    return paths


def platform_key():
    os_name = {"Darwin": "darwin", "Linux": "linux"}.get(platform.system())
    machine = {"arm64": "arm64", "aarch64": "arm64", "x86_64": "x64", "amd64": "x64"}.get(platform.machine().lower())
    if not os_name or not machine:
        raise ValueError("Tool archives support macOS and Linux on arm64 or x86-64")
    return f"{os_name}-{machine}"


def verify_checksum(archive, expected):
    digest = hashlib.sha256()
    with archive.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    if digest.hexdigest() != expected:
        raise ValueError(f"Checksum mismatch for {archive.name}")


def download_asset(tool, system, directory):
    asset = tool["assets"].get(system, tool["assets"].get("any"))
    if not asset:
        raise ValueError(f"No release asset for {system}")
    tag = tool.get("tag", tool["version"])
    url = f"{tool['repository']}/releases/download/{tag}/{asset['file']}"
    archive = directory / asset["file"]
    run("curl", "--fail", "--silent", "--show-error", "--location", "--retry", "2", url, "-o", archive)
    verify_checksum(archive, asset["sha256"])
    return archive


def extract_archive(archive, destination):
    with tarfile.open(archive, "r:gz") as bundle:
        for member in bundle.getmembers():
            path = Path(member.name)
            if path.is_absolute() or ".." in path.parts or not (member.isfile() or member.isdir()):
                raise ValueError(f"Unexpected archive member: {member.name}")
        if hasattr(tarfile, "data_filter"):
            bundle.extractall(destination, filter="data")
        else:
            bundle.extractall(destination)


def tool_entry(repo, cache, name, tool):
    system = platform_key()
    identity = hashlib.sha256(json.dumps(tool, sort_keys=True).encode())
    lock = repo / tool["lock"] if "lock" in tool else None
    if lock:
        for file in sorted(lock.iterdir()) if lock.is_dir() else [lock]:
            identity.update(file.read_bytes())
    identity = identity.hexdigest()[:12]
    destination = cache / "tools" / name / f"{tool['version']}-{system}-{identity}"
    return destination, destination / tool["entry"].format(platform=system)


def install_tool(repo, cache, name, tool):
    destination, entry = tool_entry(repo, cache, name, tool)
    system = platform_key()
    lock = repo / tool["lock"] if "lock" in tool else None
    if (destination / ".complete").is_file() and entry.is_file():
        return entry
    if destination.exists():
        shutil.rmtree(destination)
    destination.mkdir(parents=True)
    print(f"Installing {name} {tool['version']} in the managed cache", flush=True)
    method = tool["method"]
    if method == "archive":
        with tempfile.TemporaryDirectory(prefix="tool-download-", dir=cache) as temporary:
            archive = download_asset(tool, system, Path(temporary))
            extract_archive(archive, destination)
    elif method == "npm":
        for file in ("package.json", "package-lock.json"):
            shutil.copy2(lock / file, destination / file)
        run("npm", "ci", "--prefix", destination, "--ignore-scripts", "--no-audit", "--no-fund",
            env=dict(os.environ, npm_config_cache=str(cache / "npm-cache")))
        package = json.loads((destination / "node_modules" / tool["package"] / "package.json").read_text())
        if package["version"] != tool["version"]:
            raise ValueError(f"Installed wrong version of {name}")
    elif method == "pip":
        python = next(filter(None, (shutil.which(f"python{version}") for version in ("3.13", "3.12", "3.11", "3.14"))), None)
        if not python:
            raise ValueError("Headroom requires Python 3.11–3.14; install Python 3.13 for the upstream-recommended runtime")
        run(python, "-m", "venv", destination / "venv")
        with tempfile.TemporaryDirectory(prefix="tool-download-", dir=cache) as temporary:
            wheel = download_asset(tool, system, Path(temporary))
            run(destination / "venv/bin/python", "-m", "pip", "--disable-pip-version-check", "install", "--only-binary=:all:",
                "--constraint", lock, wheel, env=dict(os.environ, PIP_CACHE_DIR=str(cache / "pip-cache"), PIP_NO_INPUT="1"))
    elif method == "git":
        with tempfile.TemporaryDirectory(prefix="tool-source-", dir=cache) as temporary:
            checkout = Path(temporary) / "source"
            checkout_source({"repository": tool["repository"], "revision": tool["version"]}, checkout)
            upstream = checkout / tool["path"]
            if not upstream.is_dir() or not upstream.resolve().is_relative_to(checkout.resolve()):
                raise ValueError(f"Invalid tool path: {tool['path']}")
            shutil.copytree(upstream, destination, symlinks=True, dirs_exist_ok=True)
            for license_file in checkout.glob("LICENSE*"):
                if license_file.is_file():
                    shutil.copy2(license_file, destination / ("UPSTREAM-" + license_file.name))
    else:
        raise ValueError(f"Unknown tool installation method: {method}")
    if not entry.is_file():
        raise ValueError(f"Expected executable missing: {entry}")
    (destination / ".complete").touch()
    return entry


def prepare_tools(repo, cache, manifest, names):
    commands = {}
    for name, tool in manifest["tools"].items():
        if name not in names:
            continue
        if tool.get("interpreter") == "node":
            version = subprocess.check_output(["node", "--version"], text=True).strip().lstrip("v")
            if tuple(int(part) for part in version.split(".")[:2]) < (24, 15):
                raise ValueError("Context Mode requires Node.js 24.15 or later")
        entry = install_tool(repo, cache, name, tool)
        command = [tool["interpreter"], str(entry)] if "interpreter" in tool else [str(entry)]
        environment = [f"{key}={shlex.quote(value)}" for key, value in tool.get("environment", {}).items()]
        commands[name] = "#!/bin/sh\n# agent-setup managed command\nexec " + " ".join(["env", *environment, *map(shlex.quote, command)]) + ' "$@"\n'
    return commands
