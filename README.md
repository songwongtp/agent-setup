# agent-setup

A portable, canonical collection of personal engineering instructions and skills for Codex and Claude Code. Both clients link to the same files, including the two custom workflows.

## Install

On macOS or Linux, install Git, Bash and Python 3.9 or later. The default Caveman hooks also require Node.js. Clone and run the installer as your normal user, with network access to the pinned upstream repositories.

```bash
git clone https://github.com/songwongtp/agent-setup.git ~/agent-setup
cd ~/agent-setup
./install.sh --both
```

Use `--codex` (the default), `--claude`, or `--both`. The default managed installation contains `plan-flow`, `task-flow`, `cleanup`, `archify` and `caveman`. Repeat `--skill NAME` to install individual external skills and `--tool NAME` to install individual tools. `--custom-only` skips the two default external skills and works offline without additional selections. `./install.sh --help` lists all available names.

| Client | Global instructions | Personal skill directory |
| --- | --- | --- |
| Codex | `${CODEX_HOME:-~/.codex}/AGENTS.md` | `~/.agents/skills/` or an existing `${CODEX_HOME:-~/.codex}/skills/` |
| Claude Code | `~/.claude/CLAUDE.md` | `~/.claude/skills/` |

Codex retains an existing skill in the older location when there is no shared copy. If both locations hold the same managed name, the shared location wins and the duplicate is backed up. Existing conflicting files, directories and links are moved to a unique, private directory in `~/.agent-setup-backups/`. Correct links are reused, managed links to older versions are updated, and unrelated skills and client settings stay in place. Restart clients after an installation.

See [Codex skills](https://developers.openai.com/codex/skills) and [Claude Code skills](https://code.claude.com/docs/en/skills) for discovery conventions.

## Managed external skills

[`external-skills.json`](external-skills.json) records the repository, full commit, license, skill path, client compatibility, default selection and supporting skills. The installer fetches exact commits, copies only selected skill directories with their scripts, resources and upstream licenses, and links both clients to the resulting cache under `.managed/skills/`. The cache stays local and outside Git history. Both clients use the same pinned copy.

| Default skill | Use |
| --- | --- |
| `archify` | Explicit, local interactive architecture and workflow diagrams (Node.js 18+) |
| `caveman` | Default concise response mode. Say “normal mode” or “stop caveman” to end it for the session. |

Neither default external skill requires another installed skill for its basic use. Select `--skill ultracave` or `--skill megacave` to enable Caveman's optional aliases individually. The installer copies the pinned upstream Caveman hook scripts and their required local resources. Node.js is required for these hooks. Codex uses the upstream Codex script for SessionStart and SubagentStart, so new subagents also receive the configured default mode. Claude Code uses upstream SessionStart, UserPromptSubmit and SubagentStart hooks, including native Claude session-mode state. Codex does not track mid-session mode changes for its subagents. Trust the new Codex hooks in `/hooks` and restart the client or start a new session after installation. Managed headless Codex and Claude workflow calls use the upstream mode resolver to receive the same concise style instruction without enabling unrelated hooks. Set `CAVEMAN_DEFAULT_MODE=off` or `{"defaultMode":"off"}` in `~/.config/caveman/config.json` to opt out by default. The `--custom-only` install removes only the managed Caveman hooks for selected clients. The optional statusline, statistics hook, proxy, cloud routing and telemetry remain separate. See the [Codex hooks documentation](https://developers.openai.com/codex/hooks) and [Claude Code hooks reference](https://code.claude.com/docs/en/hooks).

The installed copies preserve upstream guidance and resources. The installer strips `allowed-tools` and `effort` frontmatter that could grant tool permissions or alter reasoning effort in Claude Code. Explicit-only skills carry both Claude's `disable-model-invocation` and Codex's `agents/openai.yaml` invocation policy. Archify is explicit-only and its managed instructions use local commands with update checks disabled. Its primary license is Apache-2.0 with MIT and third-party notices included. Addy Osmani and Matt Pocock's skills are MIT, and Caveman's repository includes Apache-2.0 and MIT licenses. See the pinned upstream license files in each installed copy for exact terms.

### Optional individual skills

```bash
./install.sh --both --skill improve-codebase-architecture --skill property-based-testing
```

| Skill | Use |
| --- | --- |
| `code-simplification` | Focused behavior-preserving simplification |
| `source-driven-development` | Verify external technical assumptions against authoritative sources |
| `codebase-design` | Design cohesive modules and small interfaces |
| `domain-modeling` | Clarify domain terminology and invariants |
| `improve-codebase-architecture` | Focused architecture assessment |
| `grill-with-docs`, `grilling` | Deep requirements clarification |
| `diagnosing-bugs` | Reproduce, diagnose and verify difficult bugs |
| `tdd` | Behavior-focused test-driven development |
| `property-based-testing` | Verify important invariants across inputs |
| `context-engineering` | Manage long-session context and handoffs |
| `spec-to-code-compliance` | Compare implementation against approved requirements |
| `security-and-hardening`, `sharp-edges`, `supply-chain-risk-auditor`, `security-audit` | Scoped defensive assessment |
| `ultracave`, `megacave` | Alternate Caveman response modes |
| `token-budget` | TokenOp's reversible context-compression skill and bundled Python CLI |

Each name is individually selectable. The manifest installs required supporting skills automatically and deduplicates shared dependencies. Full architecture assessments, defensive security reviews and deep interviews remain explicitly invoked. Use existing project design records and planning conventions. TDD's optional review-stage guidance uses the current task-flow review process when it is active.

The Trail of Bits specification checker is a portable, read-only adapter with the pinned upstream skill as a reference. The upstream's namespaced Claude plugin workflow is host-specific; the portable entry point checks requirements and can request authorized independent confirmation. The Cloudflare-based `security-audit` entry point uses the pinned upstream threat-model guide for an explicit, scoped static defensive assessment. Its multi-agent vulnerability discovery and reproduction harness is outside this setup. Trail of Bits material is CC-BY-SA-4.0 and Cloudflare material is MIT, with upstream attribution and license files retained. The supply-chain collector requires its documented Python and `uv` tooling, network access for advisory lookups, and optional authenticated `gh` access. Obtain authorization for project data or package names disclosed outside the local client.

Full architecture assessment and defensive security review remain independently requested, within authorized scope. The custom task-flow gates apply to implementation work. Additional reviewer or provider disclosure requires its own authorization where the existing standing grant does not cover it.

## Optional tools and token efficiency

Each tool is separately selectable and version-pinned. The installer downloads checksum-verified release archives for RTK, CodeGraph and Context Mode. Headroom uses a verified upstream wheel in a local virtual environment with [`locks/headroom.txt`](locks/headroom.txt) version constraints. ccusage uses [`locks/ccusage/`](locks/ccusage/) and `npm ci` with lifecycle scripts disabled. All artifacts live under `.managed/`. The optional tool commands are exposed under `.managed/bin/` with process-local telemetry opt-outs where the tools support them. Only the managed Caveman hooks are merged into client settings. Existing settings files are backed up privately before changes. No shell profile, agent plugin, MCP configuration, credentials, permissions or provider routing is rewritten.

```bash
./install.sh --both --tool rtk --tool codegraph --tool ccusage
export PATH="$PWD/.managed/bin:$PATH"  # optional for the current shell
rtk --version
codegraph --version
ccusage --version
```

| Tool or skill | Version | Dependencies and explicit use |
| --- | --- | --- |
| `rtk` | 1.4.0 | `curl` and standalone CLI with output compression engine. Invoke commands such as `rtk git status` and `rtk gain`. Telemetry disabled in the launcher. Apache-2.0 CLI and BUSL-1.1 engine with the upstream additional use grant. |
| `codegraph` | 1.6.7 | `curl` and standalone bundled runtime. Run `codegraph init` in an authorized project, then use its CLI. Telemetry disabled. MIT. |
| `context-mode` | 2.2.24 | `curl`, Node.js 24.15+. Local runtime. Use `context-mode --help` and upstream documentation for deliberate integration. Elastic License 2.0. |
| `headroom` | 0.46.0 | `curl`, Python 3.11–3.14 (3.13 recommended), venv and pip. Local CLI and core compression dependencies. Run `headroom --help`. Proxy, routing and telemetry remain opt-in, with telemetry disabled in the launcher. Apache-2.0. |
| `token-budget` (TokenOp, `--skill`) | pinned Git commit | Python 3.9+. Invoke `token-budget` in your agent for local reversible context compression. MIT. |
| `ccusage` | 20.1.4 | Node.js and npm. `ccusage codex daily --offline` or `ccusage claude daily --offline` on authorized local logs. Telemetry disabled. MIT. |
| `council` | pinned Git commit | Python 3.10+, Git and the chosen authenticated agent CLI. Optional backend for the two custom workflows, with a local Live viewer. MIT. |

The `--tool` option installs CLI tools without activating integrations. For CodeGraph, `codegraph install --print-config codex` displays a proposed configuration without writing it. Inspect the corresponding configuration for your client before enabling anything. Context Mode offers a native plugin and separate setup commands. Review those settings and any hook trust requests before enabling its integration. Headroom and Caveman's optional proxy or provider routing are deliberately separate. Use the selected release's upstream documentation for any separately approved activation. Context Mode, Headroom, and TokenOp are independently selectable, so you can compare them one at a time.

Measure whole-session usage and task success before adopting an optimizer. Establish a baseline with fixed tasks and models, repeat with RTK alone then CodeGraph alone, and use ccusage's local aggregate reports to compare input, cached input, output, time, review rounds and verification outcomes. Measure each context compressor independently. Retain exact original logs, commands, errors, diffs and review evidence, and retrieve originals when findings depend on them. Keep indexes and private reports outside public history.

## Custom workflows

| Skill | Purpose | Independent models |
| --- | --- | --- |
| `plan-flow` | Approved brief and dependency-aware host plan, challenged by configurable independent planners and reviewed against agreed proof | Configurable GPT-6.2 Sol planners and GPT-6.3 Astra plan reviewer, all `xhigh` |
| `task-flow` | Risk-proportionate planning, implementation, proof, independent code review and PR handoff gate | GPT-6.3 Astra plan and code reviewer and GPT-6 Luna human-review gate, all `xhigh` |

In Codex, invoke `$plan-flow` or `$task-flow`. In Claude Code, invoke `/plan-flow` or `/task-flow`. Both clients load the same `SKILL.md` files, with explicit invocation enforced for task-flow by client-specific metadata inside the shared skill. Codex implements task-flow at `xhigh`. Claude Code can implement natively after you explicitly confirm its current model and effort for each run. Both retain the authenticated Codex CLI for the Sol planners, default Astra review and Luna approval, native review limits, explicit brief/plan approval and separate merge approval. An explicitly selected Claude Opus reviewer uses the authenticated Claude CLI at `xhigh`; the owner's standing authorization in `AGENTS.md` covers scoped task-flow review packets for Astra and Opus, without repeated confirmation. Obtain authorization for planning-only or additional material outside that grant.

Both workflows embed the applicable pinned Council Loop phases directly in their `SKILL.md` files. `plan-flow` uses native Phases 0–2. After preflight, `task-flow` begins at its own Phase 0 (native Loop Phase 3) and continues through Luna approval, publication and final report in Phases 1–3. The custom additions cover model selections, brief and task handoff, PR sizing and Luna approval. Native planning, proof, reviewer prompts and review limits apply. The instructions and supporting formats are available offline, and the workflows use local authenticated runners without requiring the optional Council runtime. The host executes the [native agreed proof](workflows/proof.md), then the independent reviewer inspects the candidate and evidence. A separate Luna session makes the human-review gate decision.

Use the [shared tunables](workflows/council.md#tunables) to change the default or override the number of additional planners. Zero uses the host plan alone. All planners use the same native Council plan-writing instructions, with PR-sizing criteria for multi-task plans, and independently draft proposals. The selected reviewer evaluates the host plan and any alternatives in up to five rounds by default before user approval. Native implementation defaults allow two fix attempts and two inspections.

### Council integration and Live

Install the pinned [Council](https://github.com/chaseai-yt/council) runtime using `--tool council` alongside your chosen skills and tools, or run `python3 scripts/council_workflow.py install` to add just the runtime without affecting client links. Council requires Python 3.10 or later. No additional discoverable workflow skill is installed. When installed, native Council `roles` resolves the lineup at the start of each run. The integrated path uses Council's Ask planners, plan-bound review, read-only implementation inspection and optional local browser viewer. The builder executes proof before inspection. Luna remains the independent human-review gate. Default Astra and Sol workflows continue to work without the optional runtime.

The Live viewer displays Council review activity and sanitized host updates, allows user notes and explicitly confirmed challenges, and supports local replay. The workflow uses a private ignored `.managed/council-workflows/` state directory with only Codex and Claude enabled, and does not activate connectors, change client credentials, or modify a separate Council installation. Live rooms may contain sensitive project material. See [workflow integration commands](workflows/council.md) for setup, approval records, reviewer selection and room handling.

TODO: evaluate Gemini as an additional selectable reviewer, including its CLI compatibility, explicit model/effort selection and standing sharing authorization. Gemini is currently outside the supported workflow lineup.

The workflows require the current authenticated Codex CLI and model access, Python 3.9+, Git and authenticated GitHub access (using `gh` when appropriate). Rex and `jq` support the Luna approval tab. The current terminal is the fallback without Rex. Claude Code requires its own authenticated client for native implementation. If a selected model or required permission is unavailable, follow the corresponding workflow's stop or approval procedure.

## Cleanup

Say `cleanup` to close task-owned Rex tabs and agent sessions, remove disposable worktrees and temporary artifacts, and preserve the relevant reports, patches and verification evidence. The shared `cleanup` skill is available to both clients.

## Updates, adding skills and recovery

Retain your chosen skill and tool flags when updating:

```bash
cd ~/agent-setup
git pull --ff-only
./install.sh --both --skill property-based-testing --tool rtk
```

Custom skill contents and global instructions update through existing symlinks immediately. Reinstall to apply a changed manifest or new skill directory. The skill and tool flags describe the desired selection for the clients in this run. The former `--profile` option has been removed; select previously installed skills and tools by name. Run `./install.sh --both` to return both clients to the five default skills. Unselected links pointing into this checkout's managed skill cache and unselected managed tool launchers are removed. Reinstalling also replaces the retired `sample-planning-flow` links from this checkout with `plan-flow`. Their cached contents and unrelated installations are preserved. Select a skill or tool again to enable it. The `.managed/bin/` selection is shared by the checkout. To keep only custom skills, use `./install.sh --both --custom-only`.

To add a custom skill, create `skills/<name>/SKILL.md` with `name` and `description` YAML frontmatter and include its helpers and references. Reinstall and verify discovery. To add or update an external skill, inspect its upstream license, supported clients, resources and permissions, update the pinned source and skill entry in the manifest, then run the installer and tests. Update tool versions together with their release digests and dependency locks. Commit only reviewed configuration and code, and use Conventional Commits. Never commit downloaded skills, tool caches, credentials, machine-specific settings, session history or private project material.

If the checkout moves, rerun the installer from the new location to repair stale links. To restore an earlier configuration, find the backup directory printed during installation. The `codex/`, `agents/` and `claude/` subdirectories mirror install destinations. Check that the current destination is a symlink and the backed-up item exists before removing the symlink and moving the original back. For example, for the default Codex home:

```bash
backup="$HOME/.agent-setup-backups/backup.REPLACE_ME"
if [ -L "$HOME/.codex/AGENTS.md" ] && [ -f "$backup/codex/AGENTS.md" ]; then
    rm "$HOME/.codex/AGENTS.md"
    mv "$backup/codex/AGENTS.md" "$HOME/.codex/AGENTS.md"
fi
```

Use the original `CODEX_HOME` when customized. For skills, restore the entire directory at its original path. Restore a backed-up duplicate only if you intend to re-enable it. Retired custom skill links can be removed manually. Keep the checkout and cache while any installed links use them; after removing the links, the `.managed/` directory can be removed and recreated by reinstalling. Backups are local and never fetched or committed.

## Verification and platform support

```bash
python3 -m unittest discover -s tests -v
```

The tests use isolated homes and local Git upstreams to exercise the exact five-skill default, individual skill and tool selection and dependency resolution, pinned revisions, both client layouts, backup preservation, repeatability, safe pruning of managed links and checksum failure recovery. Workflow fixtures check planner evidence, model arguments, approval-report validation, exact plan approval records, pinned Council installation and concurrent room setup with Astra and Opus selection.

Before the cleanup skill was added, an isolated macOS arm64 installation exposed exactly four default managed skills in both Codex and Claude Code's discovery results. An earlier complete optional skill installation exposed 23 shared skills, and the five previous optional CLI version checks passed. Reinstalling the default removed optional managed links while preserving unrelated directories and cached versions. Earlier live Codex `codebase-design` and Claude Code `/caveman` prompts completed successfully on harmless examples. Archify's architecture guide and TokenOp's bundled command were also exercised. The pinned Council runtime served actual Live rooms on localhost, ran independent Codex reviews and completed an Opus inspection of a synthetic fixture at `xhigh`. The report adapter rejected a changed patch after review. Benchmark runs and private review evidence are kept outside public history.

The installation code supports macOS and Linux on Unix filesystems. Prebuilt tool assets are selected for arm64 and x86-64. Linux Headroom wheels require a compatible manylinux 2.28 runtime and CodeGraph's standalone Linux bundle requires its supported runtime. WSL should use the Linux filesystem and the relevant Linux client and tool prerequisites. Linux and WSL execution remain unverified. Optional upstream integrations and model workflows may have additional requirements documented by those projects.

## Sources and authorization

The custom workflows also adapt selected engineering ideas from [Superpowers](https://github.com/obra/superpowers), [Addy Osmani's agent-skills](https://github.com/addyosmani/agent-skills), [Matt Pocock's skills](https://github.com/mattpocock/skills), [Cursor pstack](https://github.com/cursor/plugins/tree/main/pstack/skills), [Cloudflare security-audit-skill](https://github.com/cloudflare/security-audit-skill), and [Trail of Bits skills](https://github.com/trailofbits/skills). Only the curated upstream paths from the manifest are installed.

Acknowledgement: the embedded Council workflow phases, plan-review and inspection integration and Live viewer use [Council by Chase AI](https://github.com/chaseai-yt/council), copyright 2026 Chase AI, licensed under MIT. The manifest pins the tested upstream revision. The original source snapshots and [upstream license](workflows/native-council/UPSTREAM-LICENSE) support update and attribution checks. The installer retains the license with the managed runtime. When the pin changes, compare the embedded phases and supporting formats against the new original source and review our additions.

The global instructions include the owner's standing reviewer authorization for explicitly requested task-flow runs. Anyone adapting this setup should customize that authorization for their own account.
