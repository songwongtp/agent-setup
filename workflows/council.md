# Shared Council integration

The existing planning and task skills own the workflow, requirements, reviewer convergence and user approvals. Council's pinned runner provides plan-bound reviews, fresh inspections and the optional local Live room. The default workflow continues to work with the custom skills alone. Select `astra` (GPT-6.3 Astra using Codex) by default or `opus` (Claude Opus using Claude Code) when the user asks. Both use `xhigh`. Luna remains the independent final approval gate in task-flow. Pass the actual host (`codex` or `claude`) explicitly. Record the requested and observed model and effort; a failed or mismatched call cannot approve anything.

The task-flow standing authorization in `AGENTS.md` covers its scoped Astra and Opus review packets, including follow-ups, and Luna approval. Apply it without repeated confirmation. For planning-only work or additional data outside that grant, obtain the required sharing authorization before sending a packet. A user note or Live challenge is advisory; a new provider, widened sharing scope, material change or user approval gate still follows the applicable authorization. Gemini is deferred. Never include credentials, private account data, unrelated files or unapproved project material in a packet or room. Reviewers are read-only, with no connector setup or delegated writes.

## Setup and room

Resolve the shared repository from the canonical skill path (follow the installed symlink). For either skill:

```sh
repo_dir=$(cd -P "$skill_dir/../.." && pwd)
workflow="$repo_dir/scripts/council_workflow.py"
```

Council requires Python 3.10+, Git and the authenticated selected CLI. Install the pinned runtime with `./install.sh --tool council` alongside the desired client, skill and tool flags, or add only the runtime without touching current installation selections:

```sh
python3 "$workflow" install
```

When the pinned runtime is installed, resolve provider roles once at the start of planning or implementation, including runs without Live:

```sh
python3 "$workflow" roles --host "$host" --reviewer "$reviewer"
```

The wrapper calls Council's original `runner.py roles` with the current host as builder and the selected reviewer as both plan reviewer and inspector. If the user explicitly selects a different inspector for the task, pass `--inspector astra`, `--inspector opus` or `--inspector luna`. Retain the returned role assignments in the task record and disclose same-family roles. Role resolution chooses provider seats; the formal calls still use the explicitly selected model and effort. Report the additional Sol planner calls and separate Luna approval gate alongside the Council lineup.

When the user requests Live, choose one unique, short lowercase room name (up to 40 characters) and use it across stages, including handoff from planning to task-flow if desired. Create the room with a sanitized host update, then launch the local viewer in a background process or terminal and report its URL:

```sh
python3 "$workflow" say --host "$host" --room "$room" --file "$summary"
python3 "$workflow" watch --room "$room" --no-open
```

Omit `--no-open` when the user wants it opened automatically. The upstream viewer binds to localhost. The wrapper uses private, ignored `.managed/council-workflows/` state and its own configuration with Codex and Claude seats, explicit reviewer models and no connector activation. It leaves `~/.council` and client configuration alone. Room messages, artifacts and replay may contain project information. Keep them local and check the visible excerpts and selected provider before confirming a Live challenge. A challenge can inform a decision but cannot grant approval or extend a review limit.

Use the same `--room` on formal review and inspection calls. Collect `user_notes` from their completed stdout JSON, or run `notes --host "$host" --room "$room"` after a long host-only step. Post concise sanitized updates with `say` at key decisions, implementation, verification and Luna approval. The host performs builds directly using its normal client and permissions. Live displays host updates on those phases and live Council guest activity on routed calls. Luna's existing independent tab and saved report remain authoritative.

## Planning

### Planner lineup

Default `additional_planners = 2`. The current host drafts the simplest viable plan. Use this default for council planning, or honor the user's explicit nonnegative count for the run. Record the selected count. To change the persistent default, change this value.

Run the host and all additional GPT-6.2 Sol planners at `xhigh` (the Claude host uses its authorized current model and effort) in parallel where available. Give each independent planner the same approved brief and relevant evidence, with a short task-adaptive focus. With one additional planner, challenge both design complexity and concrete failure risks. With two, assign design and simplification to one and failure paths, ordering and interacting behaviors to the other. With more, choose complementary material perspectives based on the task. With zero, the host covers both. Every additional planner returns a compact independent proposal and supporting evidence.

Save the host's draft and send it, together with any alternative proposals, to the selected plan reviewer. The host owns the plan and addresses material review findings; use the same review and approval gate for every planner count.

When Council is installed, dispatch each independent Sol planner through its Ask interface using a separate private working directory and run directory. The brief file contains that planner's approved brief, evidence and task-adaptive role prompt. The optional room is for display; initial drafts remain independent.

```sh
python3 "$workflow" planner --host "$host" --room "$room" \
  --brief "$planner_prompt" --cwd "$empty_private_dir" --run-dir "$planner_run"
```

Omit `--room` for a fresh standalone planning call. Wait for exit zero and JSON `ok: true`; verify the actual `model` (Sol) and requested effort in the saved run record, retain the raw artifacts and use the returned answer path. Handle room notes only at the host. Without the installed runtime, use the existing local planner runner.

When Council is installed, use its formal review of the saved host plan with the approved brief, alternative proposals, source references and relevant evidence. Check the plan's [agreed proof commands](proof.md), expected results and feasible verification for material risks. Save detailed evidence and dispositions in a private feedback file. The plan remains the one human-readable implementation contract. Without Council, the default Astra critic reviews that same exact proposed plan through the existing runner.

```sh
python3 "$workflow" review --host "$host" --repo "$task_repo" \
  --reviewer "$reviewer" --plan "$plan" --artifacts "$review_dir" \
  --feedback "$review_evidence" --room "$room"
```

Omit `--room` for non-Live review. `--feedback` carries the approved brief, relevant alternatives and findings/dispositions, with unrelated private data excluded. Save stdout, stderr and the process exit. Each invocation creates a private result subdirectory under the chosen artifacts directory; use its actual `result.json`. Check the completed result, requested/observed models, verdict, findings, coverage and limitations. `BLOCKED` or invalid results cannot approve. In follow-up formal plan review, pass `--resume "$prior_result" --feedback "$dispositions"` with the same role, plan path and model. Update the exact plan before each review. Keep the original skill's three-round planning limit and explicit user approval. Never proceed based on a stale review.

### Approved plan handoff

Before a review, calculate the SHA-256 of the exact saved plan, for example with `python3 -c 'import hashlib,sys; print(hashlib.sha256(open(sys.argv[1],"rb").read()).hexdigest())' "$plan"`. Save that value with the independent review. For a formal Council approval, verify the exact plan against the upstream `APPROVED` result:

```sh
python3 "$workflow" check --host "$host" --repo "$task_repo" --plan "$plan" --approval "$result"
```

Give the user the final reviewed plan and its disposition summary. After explicit human approval, record the identity in the private evidence directory (use a new record for each changed plan). The `--evidence` argument is the saved successful independent review.

```sh
python3 "$workflow" record-plan --plan "$plan" --record "$approval_record" \
  --reviewed-sha "$reviewed_sha" --evidence "$result"
python3 "$workflow" check-plan --plan "$plan" --record "$approval_record"
```

The record checks exact bytes and path; it documents an approval already given by the user. The helper works without the optional runtime. In a task invocation, reuse an independently reviewed, approved task from this plan. Verify the record and Council result when appropriate. If a previously approved plan predates identity records, confirm its approved revision from the existing evidence before recording it. A changed plan or new material scope needs renewed review and approval.

## Implementation inspection

Use the approved task plan (or scoped task brief for a routine standalone task), exact base commit and complete task-only patch including new files. If unrelated work requires isolation, prepare a disposable checkout at the base, apply the scoped patch and verify that its baseline-relative diff and new-file identity match the original candidate. Exclude unrelated work and private configuration. Verify the candidate and review snapshot identities when the review finishes; a source change invalidates approval.

The host builder executes the [agreed proof](proof.md) and required broader verification, capturing actual command receipts and the tested patch. Use Council's native read-only inspector to independently examine the implementation and the proof evidence, returning `APPROVED`, `REVISE` or `BLOCKED`. Supply the evidence, relevant repository instructions and any prior finding dispositions in the feedback file. For concrete evidence gaps, the reviewer identifies targeted checks for the builder. Post sanitized progress in Live when requested. Luna remains a separate final gate.

When Council is installed, run:

```sh
python3 "$workflow" inspect --host "$host" --repo "$task_repo" \
  --reviewer "$reviewer" --plan "$plan" --base "$base" \
  --artifacts "$review_dir" --feedback "$verification_and_dispositions" --room "$room"
python3 "$workflow" report "$result" --reviewer "$reviewer" --repo "$task_repo" --plan "$plan"
```

Omit the room for a non-Live static reviewer. The upstream runner hashes its complete inspection snapshot and rejects changes during inspection; the report adapter rechecks that snapshot and plan identity before handoff. Save `result.json`, raw output, reviewed patch identity, and the validated report. A blocked inspection cannot approve. Follow task-flow convergence, scoped fixes and builder re-verification. Recheck the exact approved patch before Luna and publication. Separate Luna and user merge gates remain mandatory.
