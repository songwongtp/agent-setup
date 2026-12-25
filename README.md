# agent-setup

Canonical personal engineering instructions and custom agent skills for Codex, with optional Claude Code integration. The checkout is the source of truth across computers.

## Installation

On macOS or Linux, clone this repository and run the installer as your normal user.

```bash
git clone https://github.com/songwongtp/agent-setup.git ~/agent-setup
cd ~/agent-setup
./install.sh
```

The default installs Codex. Use `./install.sh --claude` for Claude Code or `./install.sh --both` for both clients.

| Client | Global instructions | Skills |
| --- | --- | --- |
| Codex | `${CODEX_HOME:-~/.codex}/AGENTS.md` | `~/.agents/skills/<name>/` or an existing `${CODEX_HOME:-~/.codex}/skills/<name>/` |
| Claude Code | `~/.claude/CLAUDE.md` | `~/.claude/skills/<name>/` |

The installer creates absolute symlinks to this checkout. For Codex, it retains an existing skill in the older Codex-home location when there is no copy in the shared skills directory. If both locations contain the same managed skill name, it uses the shared location and backs up the duplicate. For Claude Code, `task-flow` uses a small explicit-invocation adapter that delegates to the canonical Codex workflow.

The discovery conventions are documented in [Codex skills](https://developers.openai.com/codex/skills), [Claude Code skills](https://code.claude.com/docs/en/skills) and [Claude Code settings](https://code.claude.com/docs/en/settings). On a fresh session, check that both named skills appear in the client’s skill selector. On Claude Code, check the `/` menu for the skill names without submitting a workflow. Verify that global instructions resolve to this checkout before starting a real task. Linux and WSL support assume a Unix filesystem supporting symlinks and the required CLIs.

Existing files, directories and conflicting symlinks are moved to a unique, private directory under `~/.agent-setup-backups/`. The installer prints the exact paths. Already-correct links are reused on subsequent runs and unrelated configuration, skills and credentials are left in place. Restart the agent session to load the configuration.

## Workflows

| Skill | Purpose | Review models |
| --- | --- | --- |
| `sample-planning-flow` | Approved brief and dependency-aware plan of independently verifiable PRs | Three GPT-6.2 Sol planners and a GPT-6.3 Astra critic, all `xhigh` (smaller handoffs use one of each) |
| `task-flow` | Explicitly invoked implementation, verification, independent review and PR handoff | GPT-6.3 Astra reviewer and GPT-6 Luna approver, both `xhigh` |

In Codex, invoke a skill by name, for example `$sample-planning-flow` or `$task-flow`. In Claude Code, use `/sample-planning-flow` or `/task-flow`. The workflows retain their Codex CLI model choices, user approval gates and review authorization. The task-flow implementer is a Codex session at `xhigh`; the Claude wrapper hands the task off to such a session.

### Dependencies

- Git and Bash (included on macOS and typical Linux installations) for installing and updating.
- Python 3.9+ for the standard-library skill helpers and installer tests.
- A current, authenticated [Codex CLI](https://developers.openai.com/codex/cli/) with access to the models above, including when initiating the workflows from Claude Code.
- Authenticated GitHub access and the `gh` CLI for task-flow publication and PR verification when using the CLI.
- Rex and `jq` for the optional dedicated Luna approval tab. The current terminal remains the fallback without Rex.
- Claude Code only if using the Claude integration.

If a selected model or required permission is unavailable, follow the corresponding skill's existing stop or approval procedure.

## Synchronization and changes

Edit the canonical files here and commit changes using Conventional Commits. Review the diff for private information before pushing. On other computers, update with:

```bash
cd ~/agent-setup
git pull --ff-only
```

Existing symlinks expose the new contents immediately. Run the installer again using the appropriate client option when adding skills or changing installation targets. Restart active agent sessions as needed.

To add a skill, create `skills/<name>/SKILL.md` with `name` and `description` YAML frontmatter. Put any helpers and references inside the skill directory. Add a thin adapter at `claude/skills/<name>/SKILL.md` only when client-specific behavior is necessary. Run the installer for the clients you use, verify discovery, review the added files, and commit them. Remove obsolete symlinks manually when retiring or renaming skills.

Run the installer regression tests with:

```bash
python3 -m unittest discover -s tests -v
```

The tests cover installation into isolated home directories, updates and backups, planning commands and raw evidence capture, and review report validation. They use local fixtures. A live workflow smoke test requires an authorized disposable task, approved brief and plan, and the existing review and publication gates. Keep the PR open for review. Treat fixture results and live model results separately.

## Recovery

If you move the checkout, run `install.sh` from its new location to repair links. Stale links are backed up like other conflicts.

To restore an earlier configuration, locate the backup directory printed during installation. Its `codex/`, `agents/`, and `claude/` subdirectories mirror the respective installation targets. Remove the managed symlink after confirming it is a link, then move the saved item back to its original path. For example, for the default Codex home:

```bash
backup="$HOME/.agent-setup-backups/backup.REPLACE_ME"
if [ -L "$HOME/.codex/AGENTS.md" ] && [ -f "$backup/codex/AGENTS.md" ]; then
    rm "$HOME/.codex/AGENTS.md"
    mv "$backup/codex/AGENTS.md" "$HOME/.codex/AGENTS.md"
fi
```

Use the original `CODEX_HOME` if customized. For skills, follow the same procedure with the entire linked directory. If a conflict was moved from the duplicate Codex-home location, restore it there only if you intend to re-enable that copy. Keep the checkout until you have removed or replaced its installed links.

## Engineering practices and optional tools

The workflows adapt a few practices from these projects, using their existing council and approval process:

- [Superpowers](https://github.com/obra/superpowers) — assess design alternatives and verify assumptions before planning implementation.
- [Addy Osmani's agent-skills](https://github.com/addyosmani/agent-skills) — incremental delivery, concise evidence records and pre-review simplification.
- [Matt Pocock's skills](https://github.com/mattpocock/skills) — behavior-focused verification, domain language, and interfaces with clear responsibility.
- [Cursor pstack](https://github.com/cursor/plugins/tree/main/pstack/skills) — early verification, clear state ownership and correction of underlying design problems.
- [Cloudflare security-audit-skill](https://github.com/cloudflare/security-audit-skill) — independent evidence and explicit coverage gaps.
- [Trail of Bits skills](https://github.com/trailofbits/skills) — scoped defensive review, safe defaults and verification of important invariants.

Full architecture assessments and comprehensive defensive security reviews are opt-in, separately scoped to authorized code. The normal task-flow review evaluates the risks of the changed behavior.

[Archify](https://github.com/tt-a1i/archify) is an optional visualization companion. Its local interactive HTML diagrams can help explain a complex plan, module relationships or architectural changes. The planning skill's top-down graph is still the primary representation. Request Archify when an extra visualization is useful and verify the result against the approved plan. If adopting Archify or other external skills, review a selected version and its license, then install it separately using its upstream instructions.

### Opt-in context efficiency

The default installer only manages the instruction and skill links. For short conversational replies in either client, use this opt-in prompt for the current task or session.

> Use concise response mode. Lead with the result, decision or blocker. Keep progress and handoffs brief. Preserve exact code, commands, errors, paths, tests, caveats and approval questions. Use normal prose for documents, review evidence and anything that needs fuller explanation. Return to normal detail when asked.

Evaluate compression and navigation separately from response style. These upstream projects are candidates, with no claim that any is installed or that its published benchmark transfers to this setup.

| Tool | Evaluation purpose |
| --- | --- |
| [RTK](https://github.com/rtk-ai/rtk) | First trial for repetitive build, test and Git output. Use explicit commands before considering hooks. |
| [CodeGraph](https://github.com/colbymchenry/codegraph) | First navigation trial on larger or repeatedly explored repositories. Verify indexed findings against current source. |
| [ccusage](https://github.com/ccusage/ccusage) | Compare total session usage from authorized local agent logs. |
| [Caveman](https://github.com/JuliusBrussee/caveman) | Compare concise communication separately from its optional output and context compression. |
| [Context Mode](https://github.com/mksglu/context-mode) | Try local searchable tool-output retention when large outputs regularly dominate context. |
| [Headroom](https://github.com/headroomlabs-ai/headroom) | Try compression and retrieval of original logs, files and structured data. |
| [TokenOp](https://github.com/arjunkshah/token-skill) | Try a skill-oriented reversible context compression workflow. |

For an opt-in experiment, select a specific upstream release or commit, review its license, install instructions, dependencies and data handling, and record that version and the installation and removal commands in the private experiment notes. Use the versioned instructions for the selected release. Verify binary checksums or signatures when provided. Start with an isolated workspace and explicit invocations, and enable only integrations and permissions the user has separately approved. Keep indexes and tool logs outside public Git history. For CodeGraph, review the project-local configuration and any proposed permission changes before enabling integration. For compressors, confirm that complete original data is locally retrievable and that exit status, exact patches and errors survive. Evaluate each compressor independently during the initial comparison.

#### Comparative evaluation

1. Pick representative authorized tasks at fixed source revisions, including a navigation-heavy task and a task with noisy build or test output. Record the prompt, client, model, reasoning effort, review configuration and required checks. Establish a baseline with no optional tools in a fresh session and checkout.
2. Repeat the tasks with RTK alone, then CodeGraph alone. Use comparable clean and warm-index conditions where relevant, keep other settings fixed, and repeat enough times to distinguish variability from a change. Test the combination only if the separate results justify it.
3. At the chosen ccusage version, use its documented session reports for Codex and Claude Code. Retain only authorized aggregate results. Record total input, cached input and output usage (including independent review calls), elapsed time, task success, verification results, and review rounds. Record RTK's `rtk gain` separately as estimated command-output savings.
4. Check that findings, errors, raw output, exact diffs and review evidence remain available. Retain the complete evidence privately and use summaries for navigation. Keep a small comparison table with the run configuration, usage, verification and outcome. Mark unsupported measurements as unavailable. Adopt a tool only if it improves the workflow without reducing correctness or changing the existing approval gates.

Evaluate Context Mode, Headroom and TokenOp on the same basis, one at a time, only if large tool outputs remain a real problem. Keep optional visualization, architecture review, defensive security review, and stand-alone simplification independently requested. The tools remain candidates pending separate evaluation and explicit installation. Comparative token savings are unmeasured.

## Public repository

The instructions include the owner's standing reviewer authorization for explicitly requested task-flow runs. Anyone adapting this setup should review and customize that authorization for their own account. Store authentication, machine-specific settings, session history and private project artifacts outside this repository.
