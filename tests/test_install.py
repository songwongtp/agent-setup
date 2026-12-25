import os
from pathlib import Path
import shutil
import subprocess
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
        for directory in ("skills", "claude"):
            shutil.copytree(REPO / directory, self.repo / directory)
        self.env = dict(os.environ, HOME=str(self.home))
        self.env.pop("CODEX_HOME", None)

    def install(self, *args):
        result = subprocess.run(
            [str(self.repo / "install.sh"), *args],
            env=self.env, capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def assert_link(self, path, source):
        self.assertTrue(path.is_symlink(), path)
        self.assertEqual(path.resolve(), (self.repo / source).resolve())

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
        self.assert_link(claude / "skills/task-flow", "claude/skills/task-flow")
        backup, = (self.home / ".agent-setup-backups").iterdir()
        self.assertEqual((backup / "claude/CLAUDE.md").read_text(), "Previous Claude instructions")

        self.install("--both")
        self.assert_link(self.home / ".codex/AGENTS.md", "AGENTS.md")
        self.assert_link(self.home / ".agents/skills/task-flow", "skills/task-flow")
        self.assert_link(claude / "skills/task-flow", "claude/skills/task-flow")
        self.assertEqual(list((self.home / ".agent-setup-backups").iterdir()), [backup])


if __name__ == "__main__":
    unittest.main()
