import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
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
        for name in ("sample-planning-flow", "task-flow"):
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

    def test_pinned_skills_dependencies_profiles_and_revision_update(self):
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
            {"name": "primary", "source": "fixture", "path": "primary", "profile": "default", "clients": ["codex", "claude"], "requires": ["support"], "explicit": True},
            {"name": "support", "source": "fixture", "path": "support", "clients": ["codex", "claude"]},
            {"name": "specialist", "source": "fixture", "path": "specialist", "profile": "specialists", "clients": ["codex"]},
        ]
        self.write_manifest()
        self.install("--both", "--profile", "specialists")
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

        self.install("--both", "--profile", "specialists")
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

    def test_curated_defaults_profiles_and_safe_pruning(self):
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
        revision = self.commit_fixture(upstream)
        for source in self.manifest["sources"].values():
            source.update(repository=upstream.as_uri(), revision=revision)
        self.write_manifest()

        defaults = {"sample-planning-flow", "task-flow", "archify", "caveman"}
        profiles = {
            "development": {"code-simplification", "source-driven-development", "security-and-hardening"},
            "architecture": {"codebase-design", "domain-modeling", "improve-codebase-architecture", "grill-with-docs", "grilling"},
            "debugging": {"diagnosing-bugs"},
            "testing": {"tdd", "property-based-testing", "codebase-design"},
            "security": {"security-and-hardening", "sharp-edges", "supply-chain-risk-auditor", "security-audit"},
            "caveman-modes": {"ultracave", "megacave"},
            "tokenop": {"token-budget"},
        }
        profiles["specialists"] = (
            profiles["development"] | profiles["architecture"] | profiles["debugging"] | profiles["testing"]
            | {"context-engineering", "spec-to-code-compliance"}
        )
        shared = self.home / ".agents/skills"
        claude = self.home / ".claude/skills"

        self.install("--both")
        for directory in (shared, claude):
            self.assertEqual({path.name for path in directory.iterdir()}, defaults)
            self.assertIn("caveman-modes", (directory / "caveman/SKILL.md").read_text())
        for profile, expected in profiles.items():
            with self.subTest(profile=profile):
                self.install("--both", "--profile", profile)
                for directory in (shared, claude):
                    self.assertEqual({path.name for path in directory.iterdir()}, defaults | expected)
                for name in defaults | expected:
                    self.assertEqual((shared / name).resolve(), (claude / name).resolve())

        self.install("--both", "--profile", "specialists", "--profile", "security", "--profile", "tokenop", "--profile", "caveman-modes")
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
        self.assertFalse((self.home / ".agent-setup-backups").exists())

    def test_archive_tool_checksum_profile_and_environment(self):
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
        self.install("--profile", "fixture")
        launcher = self.repo / ".managed/bin/fixture"
        self.assertEqual(subprocess.check_output([str(launcher)], text=True), "off")
        self.install("--profile", "fixture")
        self.assertEqual(subprocess.check_output([str(launcher)], text=True), "off")
        self.manifest["tools"]["fixture"]["assets"]["any"]["sha256"] = "0" * 64
        self.write_manifest()
        failed = subprocess.run([str(self.repo / "install.sh"), "--profile", "fixture"], env=self.env, capture_output=True, text=True)
        self.assertNotEqual(failed.returncode, 0)
        self.assertIn("Checksum mismatch", failed.stderr)
        self.assertEqual(subprocess.check_output([str(launcher)], text=True), "off")
        self.install()
        self.assertFalse(launcher.exists())


if __name__ == "__main__":
    unittest.main()
