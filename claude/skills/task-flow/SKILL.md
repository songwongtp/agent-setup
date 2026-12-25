---
name: task-flow
description: Explicitly hand off an implementation task to the Codex task-flow workflow, including independent review and PR approval.
disable-model-invocation: true
---

# Task Flow for Claude Code

Resolve this adapter's directory to its physical path (follow symlinks). The canonical Codex workflow is at `../../../skills/task-flow/SKILL.md` relative to that directory. Read it before the handoff.

The implementing session must be Codex at `xhigh` as specified in the canonical workflow. Use the installed, authenticated Codex CLI to hand off the explicitly selected task in the current worktree to a Codex session configured at that effort, retaining the user's Codex model selection. Pass the original task, approved acceptance criteria and absolute path to the canonical skill, explicitly invoke the workflow there, and preserve all reviewer models and approval gates. User decisions and permission requests must reach the user. If the CLI or an interactive decision cannot be handled from this session, report the handoff and have the user resume the task in Codex. Follow the canonical workflow's publication limits.
