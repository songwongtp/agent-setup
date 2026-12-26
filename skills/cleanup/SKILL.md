---
name: cleanup
description: Clean up task-owned Rex tabs and sessions, agent processes, temporary files and disposable Git worktrees. Use when the user says "cleanup" or asks to close and remove resources from completed work. Excludes code refactoring and unrelated workspace cleanup.
---

# Cleanup

Scope cleanup to the task or benchmark the user identified. A standalone `cleanup` means the current task's resources. Inventory exact session, pane, process and worktree identifiers from the task record, saved artifacts and live listings. Ask if ownership or scope is materially ambiguous.

1. Preserve final reports, approval records, verification results and relevant raw output. Save the base revision and exact binary patch for disposable dirty worktrees, including staged and unstaged changes and any relevant untracked files. Verify the archive before removal. Keep evidence local and exclude credentials and unrelated data.
2. Stop task-owned running agents, local viewers, watchers and background commands. Use the Rex skill and explicit session/pane targets for Rex resources. Close only owned tabs; end a whole session only when all its windows belong to the task. Preserve unrelated user sessions and the current conversation. Do not delete persisted Codex or Claude conversation history unless the user explicitly requests that history cleanup.
3. Inventory Git worktrees with `git worktree list --porcelain` and inspect their status, including untracked files. Remove completed, clearly disposable task worktrees through `git worktree remove`. Force removal only when the worktree is disposable, cleanup is authorized and the exact changes have been archived and verified. Preserve the main checkout, active work and unmerged or unarchived user changes. Ask before discarding ordinary dirty worktrees. Remove stale registrations only when their ownership and orphaned state are established.
4. Delete owned temporary test fixtures, scratch clones, proof harnesses, temporary logs already archived, and disposable task caches by exact path. Preserve source documents, shared installed skills and tool caches, backups, client configurations, credentials and unrelated files.
5. Verify that the targeted resources are gone and the retained evidence still exists. Report counts, archive locations, and any items deliberately left because ownership, activity or unpreserved changes prevented removal.
