import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


REPO = Path(__file__).resolve().parents[1]
RUNNER = REPO / "skills/sample-planning-flow/scripts/run_agent.py"
RENDERER = REPO / "skills/task-flow/scripts/render_report.py"


class PlanningEvidenceTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="agent-setup-workflow-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        cli = self.root / "codex"
        cli.write_text(
            "#!/usr/bin/env python3\n"
            "import os, pathlib, sys, time\n"
            "assert sys.stdin.read() == 'Plan this fixture.'\n"
            "sys.stdout.buffer.write(b'Raw output\\r\\n')\n"
            "sys.stdout.buffer.flush()\n"
            "sys.stderr.write('Diagnostic detail\\n')\n"
            "sys.stderr.flush()\n"
            "mode = os.environ['FIXTURE_MODE']\n"
            "if mode == 'timeout': time.sleep(5)\n"
            "if mode == 'failure': sys.exit(7)\n"
            "pathlib.Path(sys.argv[sys.argv.index('--output-last-message') + 1]).write_text('A plan.\\n')\n"
        )
        cli.chmod(0o700)
        self.evidence = self.root / "call"

    def run_planner(self, mode="success", model="gpt-6.2-sol", timeout="10"):
        env = dict(os.environ, PATH=f"{self.root}{os.pathsep}{os.environ['PATH']}", FIXTURE_MODE=mode)
        return subprocess.run(
            [sys.executable, str(RUNNER), "codex", "--model", model,
             "--reasoning-effort", "xhigh", "--timeout", timeout,
             "--evidence-dir", str(self.evidence)],
            input="Plan this fixture.", env=env, capture_output=True, text=True,
        )

    def status(self):
        return json.loads((self.evidence / "process.json").read_text())

    def test_success_retains_raw_evidence_and_model_configuration(self):
        result = self.run_planner()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "A plan.\n")
        self.assertEqual((self.evidence / "stdout.log").read_bytes(), b"Raw output\r\n")
        self.assertEqual((self.evidence / "stderr.log").read_text(), "Diagnostic detail\n")
        self.assertEqual((self.evidence / "reply.md").read_text(), "A plan.\n")
        status = self.status()
        self.assertEqual(status["exit_code"], 0)
        args = status["command"]
        self.assertEqual(args[args.index("--model") + 1], "gpt-6.2-sol")
        self.assertEqual(args[args.index("--config") + 1], 'model_reasoning_effort="xhigh"')
        self.assertEqual(args[args.index("--sandbox") + 1], "read-only")
        self.assertEqual(args[args.index("-a") + 1], "never")
        self.assertNotIn("Plan this fixture.", args)
        repeated = self.run_planner()
        self.assertNotEqual(repeated.returncode, 0)
        self.assertEqual(self.status(), status)

    def test_failed_critic_retains_raw_evidence_without_claiming_success(self):
        result = self.run_planner("failure", "gpt-6.3-astra")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "")
        self.assertEqual(self.status()["exit_code"], 7)
        self.assertEqual((self.evidence / "stdout.log").read_bytes(), b"Raw output\r\n")
        self.assertEqual((self.evidence / "stderr.log").read_text(), "Diagnostic detail\n")

    def test_timeout_retains_partial_output_and_records_failure(self):
        result = self.run_planner("timeout", timeout="1")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.status()["failure"], "TimeoutExpired")
        self.assertIsNone(self.status()["exit_code"])
        self.assertEqual((self.evidence / "stdout.log").read_bytes(), b"Raw output\r\n")


class ReviewReportTests(unittest.TestCase):
    def render(self, mode, report, completed=True):
        with tempfile.TemporaryDirectory(prefix="agent-setup-review-") as temporary:
            path = Path(temporary) / "review.jsonl"
            events = [{"type": "item.completed", "item": {"type": "agent_message", "text": report}}]
            if completed:
                events.append({"type": "turn.completed"})
            path.write_text("\n".join(json.dumps(event) for event in events) + "\n")
            return subprocess.run([sys.executable, str(RENDERER), mode, str(path), "--markdown"],
                                  capture_output=True, text=True)

    def test_review_verdicts_and_incomplete_output(self):
        findings = "\n## Findings\n- Blocking: yes\n## Remaining risks\nNone\n"
        result = self.render("astra", "Verdict: CHANGES_REQUESTED" + findings)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(result.stdout.startswith("Verdict: CHANGES_REQUESTED\n"))
        approved = "Verdict: APPROVED\n## Findings\nNone\n## Remaining risks\nNone\n"
        self.assertNotEqual(self.render("astra", approved, completed=False).returncode, 0)
        self.assertEqual(self.render("astra", approved).stdout, approved)

    def test_luna_requires_complete_handoff_for_either_verdict(self):
        sections = "\n## PR summary\nFixture PR\n## Reasons\nVerified\n## Unmet criteria\nNone\n## Remaining risks\nNone\n"
        for verdict in ("READY", "HUMAN_REVIEW_REQUIRED"):
            report = "Verdict: " + verdict + sections
            result = self.render("luna", report)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout, report)
            self.assertNotEqual(self.render("luna", report.replace("## PR summary", "## Summary")).returncode, 0)


if __name__ == "__main__":
    unittest.main()
