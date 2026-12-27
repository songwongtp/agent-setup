---
name: task-flow
description: Implement, verify, and independently review changes, then open a pull request after Luna returns a verdict. Flag pull requests that need human review. Use only when explicitly requested.
disable-model-invocation: true
---

# Task flow

Task flow starts with the build and inspection instructions from native Council Loop Phase 3, followed by our Luna approval and PR handoff. Read [the shared integration](../../workflows/council.md) for the selected roles, tunables, authorization and managed commands. Follow the applicable `AGENTS.md` and project instructions. For complex standalone tasks, use the planning phases in `sample-planning-flow` during preflight.

| Phase | Who | Result |
|---|---|---|
| Preflight | Host and selected reviewer when needed | Verified approved scope or plan |
| 0. Build and inspect | Host and independent inspector | Verified, independently approved patch |
| 1. Luna approval | Fresh Luna session | Ready or human review required |
| 2. Publish | Host | Verified PR |
| 3. Final report | Host | Outcome and remaining decisions |

## Resolve roles once

| Role | Default | Selection |
|---|---|---|
| Builder | Current host | Codex at `xhigh`, or Claude Code with explicit approval of its current model and effort for this run |
| Plan reviewer | shared `reviewer` | [Shared reviewer selections](../../workflows/council.md#resolve-roles-once) |
| Inspector | shared `inspector` | [Shared inspector selections](../../workflows/council.md#tunables) |
| Approver | Luna `xhigh` | Always a separate fresh Codex session |

Resolve the [shared roles and tunables](../../workflows/council.md#resolve-roles-once) and state the line-up before starting. If Codex requires an effort change, have the user select Extra high with `/model`. If the Claude model or effort changes, obtain approval again.

Use the current worktree unless the user instructs otherwise. Preserve unrelated work. Follow the [shared authorization and review boundaries](../../workflows/council.md#native-baseline). Run the independent reviewers in the background. Use Rex for the Luna approval tab.

**Invoking task-flow authorizes the PR handoff.** Commit and push the reviewed task branch and open the PR after a valid Luna verdict, subject to the user's and repository's limits. Obtain separate explicit approval before merging or deploying. Retain exact plan and patch identities, raw review evidence and actual proof results privately.

## Preflight: Approved plan and task scope

Reuse the approved plan and selected task from `sample-planning-flow` when supplied. Verify its [approved identity](../../workflows/council.md#approved-plan-handoff), scope, prerequisites and current assumptions. Record the selected task ID and directly relevant shared contracts in the task record. Material changes require renewed review and human approval.

For standalone work that materially affects lifecycle, shared state, migrations, external trust boundaries or public compatibility contracts, use [recon, requirements and plan review](../sample-planning-flow/SKILL.md#phase-0-recon) with the selected task scope. Use the approved task scope as the requirements input, and obtain renewed approval for material requirements changes. Use the native planning instructions and shared planner lineup. Complete the [approved plan handoff](../../workflows/council.md#approved-plan-handoff). Routine bounded tasks can proceed from their approved scope and a reproduction when applicable. Save a scoped work order with the task, acceptance criteria and agreed proof for the inspector. Reuse an approved plan when one exists.

## Phase 0: Build and inspect

Use the host as builder. The host can implement directly with its normal tools. Preserve user-selected toolchains and carry exact acceptance criteria and proof commands into the build.

### Preparation

Capture the pre-build commit before changing code. For a new project, establish an initial Git baseline with the user's authorization; never claim a full Git diff without one. A host build may preserve and account for existing changes. Use a worktree for unrelated or live changes instead of stashing another session's work. Do not create commits merely to satisfy the gate without authorization.

When moving to a worktree, re-review the copied plan in that worktree before using its approval there; approval is bound to the repository path. Resolve source paths against the build worktree so the builder cannot accidentally target the original checkout. A worktree is isolation for diffs, not an operating-system sandbox.

**For bugs**, establish the smallest reliable reproduction where feasible, check plausible causes, fix the confirmed root cause and verify the corrected behavior. Record uncertainty if reproduction is impractical. Verify consequential external capability and API assumptions against official documentation, release notes or upstream source for the intended versions. Implement through existing interfaces.

### Verify and inspect

Read all changes relative to the pre-build commit, including staged changes, deletions, binary assets and untracked files. For changed tests, check that assertions express the acceptance criteria or valid regressions rather than merely confirming whatever the implementation happens to do. Existing necessary regression tests need not correspond to a new spec sentence. Run the agreed proof commands yourself, and add relevant manual/visual verification when the deliverable calls for it.

Apply `AGENTS.md` and project simplification and testing guidance during the changed-file review. Follow the [shared proof evidence requirements](../../workflows/proof.md) and resolve known material implementation failures before inspection.

Have the result inspected by a seat that did not build it, in a **fresh** `inspect` session. Use the [managed inspection commands](../../workflows/council.md#implementation-inspection).

Pass the inspector from the line-up you announced, on the first inspection and on every reinspection, so the seat that runs is the seat you named. If authorship changed since then (for example you took over the build), resolve the roles again first; the inspector must not have written any of the code.

The runner supplies the tracked diff plus a manifest of all changed and untracked files. The reviewer must open added files. It fingerprints the inspected state and refuses approval if code changes during inspection. Ignored files are not enumerated by Git: inspect any ignored build deliverables separately. Changed submodules require an explicit inspection path rather than a silently incomplete diff.

Reinspection after accepted fixes also uses a fresh session. The inspection is advice you arbitrate, as in the plan review: fix each finding and rerun the affected proof checks, or reject it with a reason. Log findings and dispositions. When a change requires a material plan or requirements change, obtain renewed independent review and human approval before relying on changed acceptance criteria.

**Convergence checkpoint.** Our checkpoint replaces the native fixed inspection and fix budgets. After every three unsuccessful code-review rounds, compare the unresolved findings and progress. Continue if a focused correction can make meaningful progress. If progress has stalled, the task needs a material scope change, or it needs splitting, present the evidence and the decision to the user.

A checkpoint cannot grant approval. An inspection applies to the recorded snapshot only. Later edits invalidate it. Proceed to Phase 1 when its conditions hold.

---

## Phase 1: Luna approval

Proceed when the following conditions hold.

- Required verification checks pass.
- The exact final implementation has comprehensive approval from the selected independent reviewer.
- No unresolved blocking findings remain. Deferred nonblocking findings and their follow-ups are recorded.
- The implementation has not changed since approval.

State the intended PR branches, base revision, and exact patch approved by the selected reviewer. Tell Luna which snapshot it is reviewing.

- Before publication, have Luna evaluate the local patch, whether staged or committed. An absent PR or a remote branch at an earlier commit is expected at this stage. Base the verdict on the local patch and verification evidence. The orchestrator verifies the published head after pushing in Phase 2.
- For a follow-up on a published PR, first verify its number, head and base revisions, and that its patch matches the independently approved patch. Give Luna those verified revisions and any new verification evidence.

Provide the approver with the following evidence.

- Original task and acceptance criteria.
- The PR title, using the planned title if the PR is new.
- Implementation summary.
- Current diff and changed files.
- Review verdict and findings ledger.
- Verification results.
- Known limitations and remaining risks.

Luna's gate decides whether the exact independently reviewed and verified patch is ready for handoff or requires human review. Require the approver to evaluate the following.

- Whether acceptance criteria are satisfied.
- Whether sufficient verification evidence exists.
- Whether changes remain within scope.
- Whether the independent review and proof adequately address material risks, and whether remaining risks or unmet criteria require human intervention.

Require a concise Markdown report. Begin with the exact line `Verdict: READY` or `Verdict: HUMAN_REVIEW_REQUIRED`. Follow with `## PR summary`. Include the PR title and two to four bullets in plain language covering what the PR changes, why, and the main verification result. Identify any decision the user needs to make. Then use `## Reasons`, `## Unmet criteria`, and `## Remaining risks`. Write “None” when there are no unmet criteria.

Launch a fresh Luna session in the single [approval tab](#luna-approval-tab-and-reports).

```sh
codex exec \
  --model gpt-6-luna \
  --effort xhigh \
  --sandbox read-only \
  --json \
  "$GATE_PROMPT"
```

Keep Codex’s raw JSONL, stderr and process exit status. After a successful turn and process exit, render the report in the Luna tab. The gate is read-only and depends on passing verification and independent approval of the same implementation.

### Luna approval tab and reports

When Rex is available, identify the intended session with `rex ls --json` and pass its full session ID. Set `SKILL_DIR` to this skill’s directory. Use [open-review-tab.py](scripts/open-review-tab.py) to create and verify the Luna tab. Save its returned window and block IDs for capture and renaming.

Set `SHORT_TASK_NAME` to a brief, recognizable name such as “Interbank FX.” Keep the same name when renaming the tab. Set `PR_NUMBER` before launch only if an open PR is verified for the task branch and base.

```sh
LUNA_LABEL="[Pending] $SHORT_TASK_NAME"
if [ -n "${PR_NUMBER:-}" ]; then
    LUNA_LABEL="[PR#$PR_NUMBER] $SHORT_TASK_NAME"
fi

python3 "$SKILL_DIR/scripts/open-review-tab.py" "$SESSION_ID" "$LUNA_LABEL" "$REVIEW_DIR" -- /bin/sh "$RUN_LUNA" > "$REVIEW_DIR/luna-tab.json"
```

The launcher runs the review wrapper, records its exit status in `$REVIEW_DIR/luna-tab.exit`, and leaves an interactive shell in the same tab. Wait for that file to contain the wrapper's exit status. Proceed only when it reports success and Luna's saved process status and rendered verdict pass validation.

When a new PR has a verified number, use the saved window ID to rename the same tab and verify the new label in `rex window ls -s "$SESSION_ID" --json`. The approval report stays in that tab.

```sh
LUNA_WINDOW_ID=$(jq -er '.window_id' "$REVIEW_DIR/luna-tab.json")
rex window rename -s "$SESSION_ID" "$LUNA_WINDOW_ID" "[PR#$PR_NUMBER] $SHORT_TASK_NAME"
```

Use [render_report.py](scripts/render_report.py) to validate the saved direct code-review report (`astra`, `luna-review` or `opus`), or the Council report adapter for native inspection. After Luna exits successfully, render its gate report from the wrapper so the summary and verdict are visible in its tab. When Rex is unavailable, use the current terminal for the approval report.

```sh
python3 "$SKILL_DIR/scripts/render_report.py" astra "$RAW_ASTRA_JSONL" --markdown
python3 "$SKILL_DIR/scripts/render_report.py" luna "$RAW_JSONL"
```

The renderer validates the report and displays readable text with distinct verdict, section, and severity colors on a compatible terminal. It honors `NO_COLOR` and prints plain text when redirected. Use `--markdown` for clean Markdown extraction when passing a validated report between stages. Read the verdict from the first line of the extracted Markdown. Keep the raw output and process status for gate verification.

## Phase 2: Publish or request human review

- After either valid Luna verdict, confirm the intended GitHub base. Commit only the reviewed changes. Confirm that the branch diff matches the patch Luna evaluated, then push the task branch.
- After pushing, verify that the published head and base produce the reviewed patch. A match completes publication verification with the existing verdict. If the patch has changed, run review and approval again before opening or updating the PR.
- Open or reuse the PR for those branches, verify its head and base, and report its link.
- If Luna returns `HUMAN_REVIEW_REQUIRED`, start the PR description with this level-three heading. GitHub renders the heading text in red. Below it, summarize the unresolved criteria and the decision the reviewer needs to make, followed by the normal PR description. For an existing PR, replace any prior review notice at the top.

  ```markdown
  ### $\color{red}{\textbf{Human review required}}$
  ```
- If the workflow stops before a valid Luna verdict, explain the blocker and give the location of any local changes or existing PR.
- If a required command or publication fails after reasonable recovery, report `EXECUTION_FAILED`. Identify the blocker and any completed commit, push, or PR step.

## Phase 3: Final report

Start with the verified PR number, title, and clickable link. Summarize what changed and why using the PR summary from Luna’s report. If publication is blocked, lead with that status. Report:
- Final workflow status.
- Verification results.
- Number of review rounds.
- Findings resolved.
- Findings deferred, their impact and follow-up, and findings rejected with supporting evidence.
- Independent reviewer verdict.
- Luna approval verdict.
- Remaining risks.

| Status | Meaning |
|---|---|
| `READY` | Required checks passed and the authorized PR is open. |
| `HUMAN_REVIEW_REQUIRED` | Report the open PR and decision the reviewer needs to make. |
| `EXECUTION_FAILED` | Report the blocker and any completed commit, push or PR step. |

If a publication limit applies, report the review status, local changes and limit.

## What holds throughout

Stop and report in any of the following cases.

- Required permissions cannot be obtained.
- Requirements are materially ambiguous.
- An external agent cannot execute successfully.
- Required verification cannot pass.
- A convergence reassessment establishes that meaningful progress has stalled or a material split or scope decision is needed.
- Luna requires human intervention and the PR handoff in Phase 2 is complete.
