---
name: sample-planning-flow
description: Prepare an approved requirements brief and a dependency-aware implementation plan using the host, configurable independent Sol planners and Astra plan review. Use when the user requests the planning council.
---

# Sample planning flow

Council Loop, Phases 0–2, with our brief approval, independent planners and PR-sized task requirements. Read [the shared integration](../../workflows/council.md) for role selection, authorization, tunables and managed commands. Follow the applicable `AGENTS.md` and project instructions. The native instructions are included below, with the custom requirements in their relevant phases.

| Phase | Who | Result |
|---|---|---|
| 0. Recon | Host | Sourced assumptions |
| 1. Requirements and planning | Host, user and independent planners | Approved brief and independent plans of PR-sized tasks |
| 2. Plan review | Host and selected reviewer | Exact reviewed and user-approved plan |

## Resolve roles once

Resolve the [shared roles](../../workflows/council.md#resolve-roles-once) and [tunables](../../workflows/council.md#tunables). State the selected planner count, models, effort, review limit and file paths before starting the council.

---

## Phase 0: Recon

Before any question to the user, find out what can be found without them.

For existing projects, inspect relevant code, dependencies, callers and writers of shared state. Read existing `CONTEXT.md` / `CONTEXT-MAP.md` and relevant decision records. For new projects there is nothing to read, so research carries the phase: how existing tools solve this, a sensible default stack with one alternative, and the three to five things people building this kind of thing get wrong.

**How much research?** When outside research would help and the user has not said, ask once, with a recommendation based on the stakes:

- `none`: what you know plus the code. Right for medium work on familiar ground.
- `web`: a handful of targeted searches. The usual choice for a new project.
- `deep`: a multi-agent research run, when the host has a tool for one. It is slow and costly, so recommend it only for high stakes or unfamiliar ground. It needs the user's explicit opt-in. Show the three to five specific questions it will answer and get a yes before starting; shape them like "what do teams building X get wrong about auth?", not "research X". Save the resulting brief to a file and link it from the assumptions it sourced and from the plan. Do not require a particular proprietary tool or hard-code a research-agent model; without such a tool, use targeted searches and report the limitation.

Discover relevant skills through the host's catalog and the other seats' documented skill locations when accessible. Record only relevant proposed dependencies. Installed is not the same as usable: a guest runs headless and may not have the host's connectors, browser, credentials or skills. Verify a required build capability with one small real call before the plan relies on it.

Respect the project's conventions and selected committed revision. Include local edits when the user asks. Verify consequential external assumptions against official documentation, release notes or upstream source for the intended versions. Record the sources and limitations with the assumptions.

**End the phase with one assumptions ledger**, with source paths or research links, presented once as a batch:

```markdown
## Assumptions
_Confirm or correct in one pass. Anything you don't mark, I treat as confirmed._
1. <assumption>. Source: <file path / doc / search result / convention>
```

Resolve routine reversible choices yourself when the user has authorized the work; silence is not approval of an action that requires approval.

---

## Phase 1: Settle requirements

Maintain a short visible decision map, in two tiers: decisions that are costly to get wrong (a migration, a rewrite, a security hole, lost trust), and decisions that are cheap to change later.

Ask only about unresolved decisions that change the outcome. For each consequential question give your recommendation (one answer, committed), why it matters, and the cost of guessing wrong. Ask dependent questions one at a time; batch independent and cheap ones with your defaults. If the code can answer, inspect it instead. Offer "accept all remaining recommendations" when a long list would slow the user down, and mark decisions locked that way in the plan.

Respect existing glossary definitions and resolve ambiguous domain language. Maintain glossary-only context lazily using [CONTEXT-FORMAT.md](../../workflows/native-council/formats/CONTEXT-FORMAT.md). Record a decision only for expensive-to-reverse, non-obvious trade-offs using [ADR-FORMAT.md](../../workflows/native-council/formats/ADR-FORMAT.md).

Reuse an approved brief named by the user, or offer relevant existing briefs and the option to start a new one. Save the resolved requirements in the project's planning directory. If the project has no established location, agree on one with the user.

**Then the user approves the brief.** Present its saved path and the resolved scope. Reuse an existing approval while that scope remains valid, and save a separate revision and obtain approval for material changes.

### Draft the plan

Run the [shared planner lineup](../../workflows/council.md#planner-lineup) on the approved brief. Use the following instructions and the task-sizing requirements for every planner.

Write the resolved `PLAN_FILE` with:

- Goal and observable acceptance criteria.
- Concrete approach, key decisions, trade-offs and non-goals. Name the contestable choices, so a reviewer has something to attack.
- Confirmed assumptions with sources, and remaining risks.
- Relevant toolchain requirements per seat, if any.
- Verification: exact proof command(s), expected results, and manual or visual checks when needed. Prove the change on the real output of the program that produces its input, not only on hand-written samples. When code is replaced, run the old and new code on the same inputs and compare.

Derive proof commands from the repository when possible. Ask only when what counts as success remains unclear. Start the append-only `LOG_FILE` with roles, model requests, scope, authorization and round limits. Keep run diagnostics outside the checkout.

### Task sizing and acceptance

- One cohesive, independently verifiable outcome per PR. Record its outcome, scope, exclusions, owning packages or contracts, expected PR impact and rationale, implementation and verification complexity, acceptance criteria, proof commands, expected results and prerequisites.
- Put risky prerequisites first. Introduce and verify shared contracts in their owning PRs. Prefer working vertical slices and incremental integration. Name shared interfaces and their owners. Split high-complexity work along meaningful dependency or acceptance boundaries, or explain why it must stay together.
- Resolve overlapping scope. Identify affected existing behavior, material failure paths, necessary fixtures and external authorization. Follow [native proof](../../workflows/proof.md) and the project's testing rules.

Use the project's task ID convention and keep IDs stable across revisions. Check the dependency graph for cycles and missing prerequisites. Generate a top-down Mermaid diagram from the plan. Refresh it before the next review when task IDs or dependencies change. Use Archify for an additional interactive diagram when requested and available, matching the final approved plan.

With `mode=review`, load the supplied plan and approved brief, fill only material gaps with the user as needed, and go straight to review. Reuse the brief approval when its scope remains valid.

---

## Phase 2: Independent plan review

Check the host plan against the approved brief and task-sizing requirements. Save it beside the brief. Use the [managed plan-bound runner](../../workflows/council.md#plan-review) in `review` mode with the actual `--host`, the resolved `--plan`, and the selected reviewer, model and effort.

The first round creates a session. Further rounds use `--resume <previous-successful-result.json>` with the same seat, model and effort, and a host-authored `--feedback` file containing your dispositions. Never use a guessed session id, `--last`, or a build session as a reviewer.

Each successful response contains a verdict, evidence-backed findings, actual coverage and limitations. Preserve the entire response and the runner result path in `LOG_FILE`.

- **APPROVED:** no unresolved material defects. Approval is bound to the exact plan path and SHA-256. Present remaining low-priority advice and limitations; zero findings is valid and is not proof of exhaustive correctness.
- **REVISE:** you arbitrate each finding; the reviewer advises and you decide. Implement warranted plan changes; reject unsupported suggestions with reasons. Taking every finding defeats the check as surely as ignoring them all. When a change replaces a behaviour, search the whole plan for the replaced condition and change or mark every passage that still states the old behaviour, acceptance criteria included. Record dispositions and send the revised plan to the same reviewer. Avoid relitigating resolved points without new evidence.
- **BLOCKED / failed process / malformed result:** never count this as approval. Explain the actual missing evidence or operational failure. Do not burn remaining rounds on blind retries or switch seats silently. If the reviewing provider is out of quota, tell the user. They can wait or name another supported reviewer.

Stop at `MAX_ROUNDS`. Present unresolved findings and your position instead of manufacturing convergence. A changed plan requires another review. Use the [approved plan handoff](../../workflows/council.md#approved-plan-handoff) to check the independent approval on the final plan before implementation. Planned work requires independent approval and user sign-off.

**Two reviewers (`with both`, only when the user asks).** Round one: both review the same plan at the same time, each in its own session, neither shown the other's review. You revise with what holds from both. Later rounds: each re-reviews the revised plan, and each `--feedback` file includes the other reviewer's open objections, so they can agree or argue with them. It ends when both approve, or at the cap with the open points listed by reviewer. The cap covers the whole review, not each reviewer.

**On-demand challenge.** In Council Live the user can request an independent check at any round. The reviewer weighs a live disagreement or tests a shared claim using the visible context. Check the result when it reaches the host. If the same objection is still open at the cap, report the existing assessment alongside both positions. Do not repeat the call for unchanged evidence. This advice cannot change the plan-bound verdict or extend the review cap.

When a finding changes material requirements, return to the brief for renewed user approval and update the affected inputs. Revise affected task boundaries, acceptance criteria and the dependency graph together before the next review.

**Then the user signs off.** Present the reviewed plan, what the review improved, and remaining limits. Record [the approved plan identity](../../workflows/council.md#approved-plan-handoff). Finish with the approved plan and its tasks. The user can invoke `task-flow` on a selected task.
