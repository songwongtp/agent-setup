import hashlib
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import tarfile
import tempfile
import unittest


REPO = Path(__file__).resolve().parents[1]


class InstallTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="agent-setup-test-")
        self.addCleanup(temporary.cleanup)
        self.home = Path(temporary.name) / "home with spaces"
        self.home.mkdir()
        self.repo = Path(temporary.name) / "checkout with spaces"
        self.repo.mkdir()
        for name in ("install.sh", "AGENTS.md"):
            shutil.copy2(REPO / name, self.repo / name)
        for directory in ("skills", "scripts", "external-adapters"):
            shutil.copytree(REPO / directory, self.repo / directory)
        self.manifest = {"sources": {}, "skills": [], "tools": {}}
        self.write_manifest()
        self.env = dict(os.environ, HOME=str(self.home))
        self.env.pop("CODEX_HOME", None)
        self.env.pop("CLAUDE_CONFIG_DIR", None)
        self.env.pop("XDG_CONFIG_HOME", None)
        self.env.pop("CAVEMAN_DEFAULT_MODE", None)

    def install(self, *args):
        result = subprocess.run(
            [str(self.repo / "install.sh"), *args],
            env=self.env, capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def write_manifest(self):
        (self.repo / "external-skills.json").write_text(json.dumps(self.manifest))

    def assert_link(self, path, source):
        self.assertTrue(path.is_symlink(), path)
        self.assertEqual(path.resolve(), (self.repo / source).resolve())

    def commit_fixture(self, upstream):
        subprocess.run(["git", "-C", str(upstream), "add", "."], check=True)
        subprocess.run(["git", "-C", str(upstream), "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid", "commit", "-qm", "fixture"], check=True)
        return subprocess.check_output(["git", "-C", str(upstream), "rev-parse", "HEAD"], text=True).strip()

    def test_fresh_install_and_updates(self):
        self.install()
        instructions = self.home / ".codex/AGENTS.md"
        skills = self.home / ".agents/skills"
        self.assert_link(instructions, "AGENTS.md")
        for name in ("sample-planning-flow", "task-flow", "cleanup"):
            self.assert_link(skills / name, f"skills/{name}")
        self.assertFalse((self.home / ".claude").exists())

        (self.repo / "AGENTS.md").write_text("Updated instructions\n")
        self.assertEqual(instructions.read_text(), "Updated instructions\n")
        new_skill = self.repo / "skills/new-skill"
        new_skill.mkdir()
        (new_skill / "SKILL.md").write_text("---\nname: new-skill\ndescription: Test skill\n---\n")
        self.install()
        self.assert_link(skills / "new-skill", "skills/new-skill")
        self.assertFalse((self.home / ".agent-setup-backups").exists())

    def test_existing_files_duplicates_and_dangling_links(self):
        codex = self.home / "custom codex"
        self.env["CODEX_HOME"] = str(codex)
        legacy = codex / "skills/sample-planning-flow"
        legacy.mkdir(parents=True)
        (legacy / "SKILL.md").write_text("Previous planner")
        (codex / "AGENTS.md").write_text("Previous instructions")
        duplicate = codex / "skills/task-flow"
        duplicate.mkdir()
        (duplicate / "SKILL.md").write_text("Duplicate task flow")
        shared = self.home / ".agents/skills"
        shared.mkdir(parents=True)
        (shared / "task-flow").symlink_to("old-missing-target")
        unrelated = shared / "unrelated"
        unrelated.mkdir()
        (unrelated / "SKILL.md").write_text("Unrelated")
        self.install()

        self.assert_link(codex / "AGENTS.md", "AGENTS.md")
        self.assert_link(legacy, "skills/sample-planning-flow")
        self.assert_link(shared / "task-flow", "skills/task-flow")
        self.assertFalse(duplicate.exists())
        self.assertFalse((shared / "sample-planning-flow").exists())
        self.assertEqual((unrelated / "SKILL.md").read_text(), "Unrelated")

        backups = self.home / ".agent-setup-backups"
        backup, = backups.iterdir()
        self.assertEqual((backup / "codex/AGENTS.md").read_text(), "Previous instructions")
        self.assertEqual((backup / "codex/skills/sample-planning-flow/SKILL.md").read_text(), "Previous planner")
        self.assertEqual((backup / "codex/skills/task-flow/SKILL.md").read_text(), "Duplicate task flow")
        self.assertEqual(os.readlink(backup / "agents/skills/task-flow"), "old-missing-target")
        self.install()
        self.assertEqual(list(backups.iterdir()), [backup])

    def test_claude_and_both(self):
        claude = self.home / ".claude"
        claude.mkdir()
        (claude / "CLAUDE.md").write_text("Previous Claude instructions")
        self.install("--claude")
        self.assertFalse((self.home / ".codex").exists())
        self.assert_link(claude / "CLAUDE.md", "AGENTS.md")
        self.assert_link(claude / "skills/sample-planning-flow", "skills/sample-planning-flow")
        self.assert_link(claude / "skills/task-flow", "skills/task-flow")
        backup, = (self.home / ".agent-setup-backups").iterdir()
        self.assertEqual((backup / "claude/CLAUDE.md").read_text(), "Previous Claude instructions")

        self.install("--both")
        self.assert_link(self.home / ".codex/AGENTS.md", "AGENTS.md")
        self.assert_link(self.home / ".agents/skills/task-flow", "skills/task-flow")
        self.assert_link(claude / "skills/task-flow", "skills/task-flow")
        self.assertEqual(list((self.home / ".agent-setup-backups").iterdir()), [backup])

    def test_pinned_skills_dependencies_selection_and_revision_update(self):
        upstream = self.repo.parent / "fixture upstream"
        upstream.mkdir()
        subprocess.run(["git", "init", "-q", str(upstream)], check=True)
        (upstream / "LICENSE").write_text("Fixture license")
        for name in ("primary", "support", "specialist"):
            directory = upstream / name
            directory.mkdir()
            (directory / "SKILL.md").write_text(f"---\nname: {name}\ndescription: Fixture\nallowed-tools: Bash\n---\nFirst revision\n")
            (directory / "resource.md").write_text("Required resource")

        first = self.commit_fixture(upstream)
        (upstream / "primary/SKILL.md").write_text("---\nname: primary\ndescription: Fixture\n---\nSecond revision\n")
        second = self.commit_fixture(upstream)
        self.manifest["sources"]["fixture"] = {"repository": upstream.as_uri(), "revision": first, "license": "MIT"}
        self.manifest["skills"] = [
            {"name": "primary", "source": "fixture", "path": "primary", "default": True, "clients": ["codex", "claude"], "requires": ["support"], "explicit": True},
            {"name": "support", "source": "fixture", "path": "support", "clients": ["codex", "claude"]},
            {"name": "specialist", "source": "fixture", "path": "specialist", "clients": ["codex"]},
        ]
        self.write_manifest()
        self.install("--both", "--skill", "specialist")
        primary = self.home / ".agents/skills/primary"
        original = primary.resolve()
        self.assertIn(first, str(original))
        self.assertEqual(primary.resolve(), (self.home / ".claude/skills/primary").resolve())
        self.assertIn("First revision", (primary / "SKILL.md").read_text())
        self.assertNotIn("allowed-tools", (primary / "SKILL.md").read_text())
        self.assertIn("disable-model-invocation: true", (primary / "SKILL.md").read_text())
        self.assertIn("allow_implicit_invocation: false", (primary / "agents/openai.yaml").read_text())
        self.assertEqual((primary / "resource.md").read_text(), "Required resource")
        self.assertEqual((primary / "UPSTREAM-LICENSE").read_text(), "Fixture license")
        self.assertTrue((self.home / ".agents/skills/support").is_symlink())
        self.assertTrue((self.home / ".agents/skills/specialist").is_symlink())
        self.assertFalse((self.home / ".claude/skills/specialist").exists())

        self.install("--both", "--skill", "specialist")
        self.assertEqual(primary.resolve(), original)
        self.manifest["sources"]["fixture"]["revision"] = second
        self.write_manifest()
        self.install("--both")
        self.assertIn(second, str(primary.resolve()))
        self.assertIn("Second revision", (primary / "SKILL.md").read_text())
        self.assertEqual(primary.resolve(), (self.home / ".claude/skills/primary").resolve())
        self.assertFalse((self.home / ".agents/skills/specialist").is_symlink())
        self.assertFalse((self.home / ".agent-setup-backups").exists())
        self.install("--both", "--custom-only")
        self.assertFalse(primary.is_symlink())
        self.assertFalse((self.home / ".claude/skills/primary").is_symlink())
        self.assert_link(self.home / ".agents/skills/task-flow", "skills/task-flow")
        self.install("--both", "--custom-only", "--skill", "primary", "--skill", "primary")
        self.assertTrue(primary.is_symlink())
        self.assertTrue((self.home / ".claude/skills/support").is_symlink())
        self.assertFalse((self.home / ".agents/skills/specialist").exists())

    def test_curated_defaults_individual_skills_and_safe_pruning(self):
        self.manifest = json.loads((REPO / "external-skills.json").read_text())
        upstream = self.repo.parent / "curated upstream"
        upstream.mkdir()
        subprocess.run(["git", "init", "-q", str(upstream)], check=True)
        for entry in self.manifest["skills"]:
            path = upstream / entry["path"]
            if path.suffix != ".md":
                path /= "SKILL.md"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(f"---\nname: {entry['name']}\ndescription: Fixture\n---\n")
            for filename in entry.get("hook_files", []):
                hook = upstream / filename
                hook.parent.mkdir(parents=True, exist_ok=True)
                hook.write_text('{}' if filename.endswith(".json") else '// Fixture hook')
        revision = self.commit_fixture(upstream)
        for source in self.manifest["sources"].values():
            source.update(repository=upstream.as_uri(), revision=revision)
        self.write_manifest()

        defaults = {"sample-planning-flow", "task-flow", "cleanup", "archify", "caveman"}
        selections = {
            "code-simplification": {"code-simplification"},
            "source-driven-development": {"source-driven-development", "security-and-hardening"},
            "improve-codebase-architecture": {"improve-codebase-architecture", "codebase-design", "domain-modeling", "grilling"},
            "grill-with-docs": {"grill-with-docs", "grilling", "domain-modeling"},
            "tdd": {"tdd", "codebase-design"},
            "property-based-testing": {"property-based-testing"},
            "security-audit": {"security-audit"},
            "ultracave": {"ultracave"},
            "megacave": {"megacave"},
            "token-budget": {"token-budget"},
        }
        shared = self.home / ".agents/skills"
        claude = self.home / ".claude/skills"
        configs = (self.home / ".codex/hooks.json", self.home / ".claude/settings.json")
        unrelated_hook = {"hooks": [{"type": "command", "command": "unrelated-hook"}]}
        clean_settings = ({"hooks": {"SessionStart": [unrelated_hook]}},
                          {"theme": "dark", "hooks": {"SessionStart": [unrelated_hook]}})
        old_hook = {"hooks": [{"type": "command", "command": f"python3 {shlex.quote(str(self.repo / 'scripts/caveman_hook.py'))} --agent-setup --client codex"}]}
        originals = ({"hooks": {"SessionStart": [unrelated_hook], "UserPromptSubmit": [old_hook]}}, clean_settings[1])
        for config, original in zip(configs, originals):
            config.parent.mkdir(parents=True)
            config.write_text(json.dumps(original))

        self.install("--both")
        for directory in (shared, claude):
            self.assertEqual({path.name for path in directory.iterdir()}, defaults)
            self.assertIn("--skill ultracave", (directory / "caveman/SKILL.md").read_text())
        removed_option = subprocess.run([str(self.repo / "install.sh"), "--both", "--profile", "testing"],
                                        env=self.env, capture_output=True, text=True)
        self.assertNotEqual(removed_option.returncode, 0)
        self.assertIn("unrecognized arguments: --profile testing", removed_option.stderr)
        configured = [json.loads(path.read_text()) for path in configs]
        for provider, settings in zip(("codex", "claude"), configured):
            self.assertEqual(settings["hooks"]["SessionStart"][0], unrelated_hook)
            events = ("SessionStart", "SubagentStart") if provider == "codex" else ("SessionStart", "UserPromptSubmit", "SubagentStart")
            self.assertEqual(set(settings["hooks"]), set(events))
            for event in events:
                handler = settings["hooks"][event][-1]["hooks"][0]
                command = shlex.split(handler["command"])
                self.assertEqual(command[2], "node")
                self.assertTrue(Path(command[3]).is_file())
                self.assertIn("caveman", handler["statusMessage"])
            if provider == "codex":
                session = settings["hooks"]["SessionStart"][-1]
                subagent = settings["hooks"]["SubagentStart"][-1]
                self.assertEqual(session["matcher"], "startup|resume")
                self.assertNotIn("matcher", subagent)
                self.assertEqual(session["hooks"][0]["command"], subagent["hooks"][0]["command"])
            self.assertNotIn("--agent-setup", json.dumps(settings))
        self.assertEqual(configured[1]["theme"], "dark")
        backup, = (self.home / ".agent-setup-backups").iterdir()
        for provider, config, original in zip(("codex", "claude"), configs, originals):
            self.assertEqual(json.loads((backup / provider / config.name).read_text()), original)
        for name, expected in selections.items():
            with self.subTest(skill=name):
                self.install("--both", "--skill", name)
                for directory in (shared, claude):
                    self.assertEqual({path.name for path in directory.iterdir()}, defaults | expected)
                for name in defaults | expected:
                    self.assertEqual((shared / name).resolve(), (claude / name).resolve())

        skill_args = [argument for entry in self.manifest["skills"] for argument in ("--skill", entry["name"])]
        self.install("--both", *skill_args)
        all_skills = defaults | {entry["name"] for entry in self.manifest["skills"]}
        self.assertEqual({path.name for path in shared.iterdir()}, all_skills)
        self.assertEqual({path.name for path in claude.iterdir()}, all_skills)
        cached = {path.resolve() for path in shared.iterdir()}

        legacy = self.home / ".codex/skills"
        legacy.mkdir()
        (shared / "codebase-design").rename(legacy / "codebase-design")
        (legacy / "retired-skill").symlink_to(self.repo.resolve() / ".managed/skills/retired-skill/old-revision")
        unrelated = self.home / "unrelated skill"
        unrelated.mkdir()
        (unrelated / "SKILL.md").write_text("Unrelated installation")
        (shared / "codebase-design").symlink_to(unrelated)
        (claude / "code-simplification").unlink()
        (claude / "code-simplification").mkdir()
        (claude / "code-simplification/SKILL.md").write_text("Unrelated Claude installation")

        self.install("--both")
        self.install("--both")
        self.assertEqual({path.name for path in shared.iterdir()}, defaults | {"codebase-design"})
        self.assertEqual({path.name for path in claude.iterdir()}, defaults | {"code-simplification"})
        self.assertEqual(list(legacy.iterdir()), [])
        self.assertEqual((shared / "codebase-design").resolve(), unrelated.resolve())
        self.assertEqual((claude / "code-simplification/SKILL.md").read_text(), "Unrelated Claude installation")
        self.assertTrue(all((target / "SKILL.md").exists() for target in cached))
        self.assertEqual([json.loads(path.read_text()) for path in configs], configured)
        self.assertEqual(list((self.home / ".agent-setup-backups").iterdir()), [backup])
        self.install("--both", "--custom-only")
        self.assertEqual([json.loads(path.read_text()) for path in configs], list(clean_settings))

    def test_archive_tool_checksum_selection_and_environment(self):
        upstream = self.repo.parent / "releases/download/v1"
        upstream.mkdir(parents=True)
        command = self.repo.parent / "fixture-tool"
        command.write_text('#!/bin/sh\nprintf "%s" "$FIXTURE_TELEMETRY"\n')
        command.chmod(0o755)
        archive = upstream / "fixture.tar.gz"
        with tarfile.open(archive, "w:gz") as bundle:
            bundle.add(command, arcname="fixture-tool")
        checksum = hashlib.sha256(archive.read_bytes()).hexdigest()
        self.manifest["tools"]["fixture"] = {
            "repository": self.repo.parent.as_uri(), "version": "v1", "method": "archive", "entry": "fixture-tool",
            "assets": {"any": {"file": archive.name, "sha256": checksum}}, "environment": {"FIXTURE_TELEMETRY": "off"},
        }
        self.write_manifest()
        self.install("--tool", "fixture")
        launcher = self.repo / ".managed/bin/fixture"
        self.assertEqual(subprocess.check_output([str(launcher)], text=True), "off")
        self.install("--tool", "fixture")
        self.assertEqual(subprocess.check_output([str(launcher)], text=True), "off")
        self.manifest["tools"]["fixture"]["assets"]["any"]["sha256"] = "0" * 64
        self.write_manifest()
        failed = subprocess.run([str(self.repo / "install.sh"), "--tool", "fixture"], env=self.env, capture_output=True, text=True)
        self.assertNotEqual(failed.returncode, 0)
        self.assertIn("Checksum mismatch", failed.stderr)
        self.assertEqual(subprocess.check_output([str(launcher)], text=True), "off")
        self.install()
        self.assertFalse(launcher.exists())

    @unittest.skipIf(sys.version_info < (3, 10), "Council requires Python 3.10+")
    def test_pinned_council_runtime_and_reviewer_selection(self):
        upstream = self.repo.parent / "council upstream"
        subprocess.run(["git", "init", "-q", str(upstream)], check=True)
        scripts = upstream / "skills/council/scripts"
        scripts.mkdir(parents=True)
        (upstream / "LICENSE").write_text("Fixture license")
        (scripts / "runner.py").write_text(
            "import json, os, pathlib, sys\n"
            "class RunError(Exception): pass\n"
            "def validate_review(response): return response\n"
            "def snapshot(repo, base): return {'sha256': 'fixture-snapshot'}\n"
            "if __name__ == '__main__':\n"
            "    config = pathlib.Path(os.environ['COUNCIL_HOME']) / 'config.json'\n"
            "    print(json.dumps({'args': sys.argv[1:], 'config': json.loads(config.read_text())}))\n"
        )
        (scripts / "ask.py").write_text((scripts / "runner.py").read_text())
        (scripts / "watch.py").write_text("# fixture viewer\n")
        revision = self.commit_fixture(upstream)
        self.manifest["tools"]["council"] = {
            "repository": upstream.as_uri(), "version": revision, "method": "git",
            "path": "skills/council", "entry": "scripts/runner.py", "interpreter": "python3",
        }
        self.write_manifest()
        wrapper = [sys.executable, str(self.repo / "scripts/council_workflow.py")]
        result = subprocess.run([*wrapper, "install"], env=self.env, capture_output=True, text=True, check=True)
        runtime = Path(result.stdout.splitlines()[-1])
        self.assertIn(revision, str(runtime))
        self.assertEqual((runtime.parent / "UPSTREAM-LICENSE").read_text(), "Fixture license")
        self.assertTrue((runtime / "watch.py").is_file())
        self.assertFalse((self.home / ".codex").exists())

        self.install("--both", "--tool", "council")
        for directory in (self.home / ".agents/skills", self.home / ".claude/skills"):
            self.assertEqual({path.name for path in directory.iterdir()}, {"sample-planning-flow", "task-flow", "cleanup"})
        self.assertTrue((self.repo / ".managed/bin/council").is_file())
        args = [*wrapper, "review", "--host", "codex", "--repo", str(self.repo),
                "--plan", str(self.repo / "AGENTS.md"), "--artifacts", str(self.repo.parent / "review")]
        selections = (("astra", "codex", "gpt-6.3-astra"), ("opus", "claude", "opus"))
        with ThreadPoolExecutor(max_workers=2) as pool:
            outputs = list(pool.map(lambda selection: subprocess.check_output(
                [*args, "--reviewer", selection[0], "--room", "fixture"], env=self.env, text=True), selections))
        for (reviewer, seat, model), output in zip(selections, outputs):
            with self.subTest(reviewer=reviewer):
                data = json.loads(output)
                self.assertEqual(data["args"][data["args"].index("--reviewer") + 1], seat)
                self.assertEqual(data["args"][data["args"].index("--model") + 1], model)
                self.assertEqual(data["args"][data["args"].index("--effort") + 1], "xhigh")
                self.assertNotIn("--message", data["args"])
                self.assertEqual(data["config"]["seats"], ["codex", "claude"])
                self.assertFalse(data["config"]["build_connectors"])
        roles = json.loads(subprocess.check_output(
            [*wrapper, "roles", "--host", "codex", "--reviewer", "opus", "--inspector", "astra"],
            env=self.env, text=True,
        ))
        self.assertEqual(roles["args"], ["roles", "--host", "codex", "--builder", "codex",
                                         "--reviewer", "claude", "--inspector", "codex"])
        inspection = json.loads(subprocess.check_output(
            [*wrapper, "inspect", "--host", "codex", "--repo", str(self.repo), "--plan", str(self.repo / "AGENTS.md"),
             "--artifacts", str(self.repo.parent / "inspection"), "--base", "fixture-base", "--reviewer", "luna"],
            env=self.env, text=True,
        ))["args"]
        self.assertEqual(inspection[inspection.index("--model") + 1], "gpt-6-luna")
        self.assertEqual(inspection[inspection.index("--inspector") + 1], "codex")
        self.assertNotIn("--message", inspection)
        message = "Check the revised assumption."
        explicit = json.loads(subprocess.check_output([*args, "--message", message], env=self.env, text=True))["args"]
        self.assertEqual(explicit[explicit.index("--message") + 1], message)
        plan = self.repo / "AGENTS.md"
        review = self.repo.parent / "native-review.json"
        review.write_text(json.dumps({
            "status": "completed", "exit_code": 0, "mode": "inspect", "provider": "codex",
            "requested_model": "gpt-6-luna", "requested_effort": "xhigh", "repo": str(self.repo.resolve()),
            "plan": str(plan.resolve()), "plan_sha256": hashlib.sha256(plan.read_bytes()).hexdigest(),
            "snapshot": {"base": "fixture-base", "sha256": "fixture-snapshot"},
            "response": {"verdict": "REVISE", "summary": "Native low-severity revision request",
                         "findings": [{"id": "L1", "severity": "low", "path": "fixture.py",
                                       "evidence": "Fixture finding", "fix": "Fixture correction"}],
                         "coverage": ["Fixture"], "limitations": []},
        }))
        report = subprocess.check_output([*wrapper, "report", str(review), "--reviewer", "luna",
                                          "--repo", str(self.repo), "--plan", str(plan)], env=self.env, text=True)
        self.assertTrue(report.startswith("Verdict: REVISE\n"))
        scratch = self.repo.parent / "planner scratch"
        scratch.mkdir()
        planner = [*wrapper, "planner", "--host", "codex", "--brief", str(self.repo / "AGENTS.md"),
                   "--cwd", str(scratch), "--run-dir", str(self.repo.parent / "planner run")]
        standalone = json.loads(subprocess.check_output(planner, env=self.env, text=True))["args"]
        self.assertIn("--standalone", standalone)
        self.assertNotIn("--room", standalone)
        live = json.loads(subprocess.check_output([*planner, "--room", "fixture"], env=self.env, text=True))["args"]
        self.assertEqual(live[live.index("--room") + 1], "fixture")
        self.assertNotIn("--standalone", live)
        rejected = subprocess.run([*args, "--reviewer", "gemini"], env=self.env, capture_output=True)
        self.assertNotEqual(rejected.returncode, 0)
        self.assertFalse((self.home / ".council").exists())
        self.install("--both")
        self.assertFalse((self.repo / ".managed/bin/council").exists())
        self.assertTrue((runtime / "runner.py").is_file())


if __name__ == "__main__":
    unittest.main()
