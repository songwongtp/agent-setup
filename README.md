# agent-setup

A portable, canonical collection of personal engineering instructions and skills for Codex and Claude Code. Both clients link to the same files, including the two custom workflows.

## Install

On macOS or Linux, install Git, Bash and Python 3.9 or later. Clone and run the installer as your normal user, with network access to the pinned upstream repositories.

```bash
git clone https://github.com/songwongtp/agent-setup.git ~/agent-setup
cd ~/agent-setup
./install.sh --both
```

Use `--codex` (the default), `--claude`, or `--both`. The default managed installation contains only `sample-planning-flow`, `task-flow`, `archify` and `caveman`. Repeat `--profile NAME` to opt into additional skills or tools. `--custom-only` skips the two default external skills and works offline if no optional profiles are selected.

| Client | Global instructions | Personal skill directory |
| --- | --- | --- |
| Codex | `${CODEX_HOME:-~/.codex}/AGENTS.md` | `~/.agents/skills/` or an existing `${CODEX_HOME:-~/.codex}/skills/` |
| Claude Code | `~/.claude/CLAUDE.md` | `~/.claude/skills/` |

Codex retains an existing skill in the older location when there is no shared copy. If both locations hold the same managed name, the shared location wins and the duplicate is backed up. Existing conflicting files, directories and links are moved to a unique, private directory in `~/.agent-setup-backups/`. Correct links are reused, managed links to older versions are updated, and unrelated skills and client settings stay in place. Restart clients after an installation.

See [Codex skills](https://developers.openai.com/codex/skills) and [Claude Code skills](https://code.claude.com/docs/en/skills) for discovery conventions.

## Managed external skills

[`external-skills.json`](external-skills.json) records the repository, full commit, license, skill path, client compatibility, profile and supporting skills. The installer fetches exact commits, copies only selected skill directories with their scripts, resources and upstream licenses, and links both clients to the resulting cache under `.managed/skills/`. The cache stays local and outside Git history. Both clients use the same pinned copy.

| Default skill | Use |
| --- | --- |
| `archify` | Explicit, local interactive architecture and workflow diagrams (Node.js 18+) |
| `caveman` | Explicit concise response mode. Say “normal mode” or “stop caveman” to end it. |

Neither default external skill requires another installed skill for its basic use. The `caveman-modes` profile enables Caveman's optional `ultracave` and `megacave` aliases. Normal communication is the default. Caveman's proxy, cloud routing, hooks and telemetry are separate upstream capabilities.

The installed copies preserve upstream guidance and resources. The installer strips `allowed-tools` and `effort` frontmatter that could grant tool permissions or alter reasoning effort in Claude Code. Explicit-only skills carry both Claude's `disable-model-invocation` and Codex's `agents/openai.yaml` invocation policy. Archify is explicit-only and its managed instructions use local commands with update checks disabled. Its primary license is Apache-2.0 with MIT and third-party notices included. Addy Osmani and Matt Pocock's skills are MIT, and Caveman's repository includes Apache-2.0 and MIT licenses. See the pinned upstream license files in each installed copy for exact terms.

### Optional specialist profiles

```bash
./install.sh --both --profile testing --profile architecture --profile security
```

| Profile | Skills |
| --- | --- |
| `development` | `code-simplification`, `source-driven-development`, and its required `security-and-hardening` support |
| `architecture` | `codebase-design`, `domain-modeling`, `improve-codebase-architecture`, `grill-with-docs`, and their shared `grilling` support |
| `debugging` | `diagnosing-bugs` |
| `testing` | `tdd`, `property-based-testing`, and the `codebase-design` dependency |
| `specialists` | `development`, `architecture`, `debugging` and `testing` plus `context-engineering` and `spec-to-code-compliance` |
| `security` | `security-and-hardening`, `sharp-edges`, `supply-chain-risk-auditor`, and a bounded defensive `security-audit` entry point |
| `caveman-modes` | Caveman's alternate `ultracave` and `megacave` response modes |
| `tokenop` | TokenOp's `token-budget` skill and bundled Python CLI |

The manifest installs required supporting skills automatically and deduplicates skills shared across profiles. Full architecture assessments, defensive security reviews and deep interviews remain explicitly invoked. Use an existing project design record or planning convention where appropriate. `tdd`'s optional review-stage guidance uses the current task-flow review process when it is active.

The Trail of Bits specification checker is a portable, read-only adapter with the pinned upstream skill as a reference. The upstream's namespaced Claude plugin workflow is host-specific; the portable entry point checks requirements and can request authorized independent confirmation. The Cloudflare-based `security-audit` entry point uses the pinned upstream threat-model guide for an explicit, scoped static defensive assessment. Its multi-agent vulnerability discovery and reproduction harness is outside this setup. Trail of Bits material is CC-BY-SA-4.0 and Cloudflare material is MIT, with upstream attribution and license files retained. The supply-chain collector requires its documented Python and `uv` tooling, network access for advisory lookups, and optional authenticated `gh` access. Obtain authorization for project data or package names disclosed outside the local client.

Full architecture assessment and defensive security review remain independently requested, within authorized scope. The custom task-flow gates apply to implementation work. Additional reviewer or provider disclosure requires its own authorization where the existing standing grant does not cover it.

## Optional tools and token efficiency

Each tool is separately selectable and version-pinned. The installer downloads checksum-verified release archives for RTK, CodeGraph and Context Mode. Headroom uses a verified upstream wheel in a local virtual environment with [`locks/headroom.txt`](locks/headroom.txt) version constraints. ccusage uses [`locks/ccusage/`](locks/ccusage/) and `npm ci` with lifecycle scripts disabled. All artifacts live under `.managed/`. The optional tool commands are exposed under `.managed/bin/` with process-local telemetry opt-outs where the tools support them. No shell profile, agent plugin, hook, MCP configuration, credentials, permissions or provider setting is rewritten.

```bash
./install.sh --both --profile rtk --profile codegraph --profile ccusage
export PATH="$PWD/.managed/bin:$PATH"  # optional for the current shell
rtk --version
codegraph --version
ccusage --version
```

| Profile | Version | Dependencies and explicit use |
| --- | --- | --- |
| `rtk` | 1.4.0 | `curl` and standalone CLI with output compression engine. Invoke commands such as `rtk git status` and `rtk gain`. Telemetry disabled in the launcher. Apache-2.0 CLI and BUSL-1.1 engine with the upstream additional use grant. |
| `codegraph` | 1.6.7 | `curl` and standalone bundled runtime. Run `codegraph init` in an authorized project, then use its CLI. Telemetry disabled. MIT. |
| `context-mode` | 2.2.24 | `curl`, Node.js 24.15+. Local runtime. Use `context-mode --help` and upstream documentation for deliberate integration. Elastic License 2.0. |
| `headroom` | 0.46.0 | `curl`, Python 3.11–3.14 (3.13 recommended), venv and pip. Local CLI and core compression dependencies. Run `headroom --help`. Proxy, routing and telemetry remain opt-in, with telemetry disabled in the launcher. Apache-2.0. |
| `tokenop` | pinned Git commit | Python 3.9+. Invoke `token-budget` in your agent for local reversible context compression. MIT. |
| `ccusage` | 20.1.4 | Node.js and npm. `ccusage codex daily --offline` or `ccusage claude daily --offline` on authorized local logs. Telemetry disabled. MIT. |

The CLI profiles install the tools without activating integrations. For CodeGraph, `codegraph install --print-config codex` displays a proposed configuration without writing it. Inspect the corresponding configuration for your client before enabling anything. Context Mode offers a native plugin and separate setup commands. Review those settings and any hook trust requests before enabling its integration. Headroom and Caveman's optional proxy or provider routing are deliberately separate. Use the selected release's upstream documentation for any separately approved activation. Context Mode, Headroom, and TokenOp are independently selectable, so you can compare them one at a time.

Measure whole-session usage and task success before adopting an optimizer. Establish a baseline with fixed tasks and models, repeat with RTK alone then CodeGraph alone, and use ccusage's local aggregate reports to compare input, cached input, output, time, review rounds and verification outcomes. Measure each context compressor independently. Retain exact original logs, commands, errors, diffs and review evidence, and retrieve originals when findings depend on them. Keep indexes and private reports outside public history.

## Custom workflows

| Skill | Purpose | Independent models |
| --- | --- | --- |
| `sample-planning-flow` | Approved brief and dependency-aware plan of independently verifiable PRs for the current project | Three GPT-6.2 Sol planners and GPT-6.3 Astra critic, all `xhigh` (smaller handoffs use one of each) |
| `task-flow` | Explicit implementation, verification, independent review and PR handoff | GPT-6.3 Astra reviewer and GPT-6 Luna approver, both `xhigh` |

In Codex, invoke `$sample-planning-flow` or `$task-flow`. In Claude Code, invoke `/sample-planning-flow` or `/task-flow`. Both clients load the same `SKILL.md` files, with explicit invocation enforced for task-flow by client-specific metadata inside the shared skill. Codex implements task-flow at `xhigh`. Claude Code can implement natively after you explicitly confirm its current model and effort for each run. Both retain the authenticated Codex CLI for the council, independent Astra review, Luna approval, review convergence, explicit brief/plan approval and separate merge approval. The owner's standing reviewer authorization remains in `AGENTS.md`.

Both workflows include their own source-verification, risk and evidence guidance. Task-flow includes bug reproduction, root-cause diagnosis, regression verification and simplification before review. They work with the two custom skills alone.

The workflows require the current authenticated Codex CLI and model access, Python 3.9+, Git and authenticated GitHub access (using `gh` when appropriate). Rex and `jq` support the Luna approval tab. The current terminal is the fallback without Rex. Claude Code requires its own authenticated client for native implementation. If a selected model or required permission is unavailable, follow the corresponding workflow's stop or approval procedure.

## Updates, adding skills and recovery

Retain your chosen profile flags when updating:

```bash
cd ~/agent-setup
git pull --ff-only
./install.sh --both --profile testing --profile rtk
```

Custom skill contents and global instructions update through existing symlinks immediately. Reinstall to apply a changed manifest or new skill directory. The profile flags describe the desired selection for the clients in this run. Run `./install.sh --both` to return both clients to the four default skills. Only unselected links pointing into this checkout's managed skill cache and unselected managed tool launchers are removed. Their cached contents and unrelated installations are preserved. Re-select a profile to enable it again. The `.managed/bin/` selection is shared by the checkout. To keep only custom skills, use `./install.sh --both --custom-only`.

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

The tests use isolated homes and local Git upstreams to exercise the exact four-skill default, optional profile selection and dependency resolution, pinned revisions, both client layouts, backup preservation, repeatability, safe pruning of managed links and checksum failure recovery. Workflow fixtures check planner evidence, model arguments and approval-report validation.

On macOS arm64, an isolated installation exposed exactly four default managed skills in both Codex and Claude Code's discovery results. Installing all optional profiles exposed 23 shared skills, and all five optional CLI version checks passed. Reinstalling the default removed optional managed links while preserving unrelated directories and cached versions. Earlier live Codex `codebase-design` and Claude Code `/caveman` prompts completed successfully on harmless examples. Archify's architecture guide and TokenOp's bundled command were also exercised. Full live planning and task-flow acceptance runs still require an approved disposable task with the normal approval gates.

The installation code supports macOS and Linux on Unix filesystems. Prebuilt tool assets are selected for arm64 and x86-64. Linux Headroom wheels require a compatible manylinux 2.28 runtime and CodeGraph's standalone Linux bundle requires its supported runtime. WSL should use the Linux filesystem and the relevant Linux client and tool prerequisites. Linux and WSL execution remain unverified. Optional upstream integrations and model workflows may have additional requirements documented by those projects.

## Sources and authorization

The custom workflows also adapt selected engineering ideas from [Superpowers](https://github.com/obra/superpowers), [Addy Osmani's agent-skills](https://github.com/addyosmani/agent-skills), [Matt Pocock's skills](https://github.com/mattpocock/skills), [Cursor pstack](https://github.com/cursor/plugins/tree/main/pstack/skills), [Cloudflare security-audit-skill](https://github.com/cloudflare/security-audit-skill), and [Trail of Bits skills](https://github.com/trailofbits/skills). Only the curated upstream paths from the manifest are installed.

The global instructions include the owner's standing reviewer authorization for explicitly requested task-flow runs. Anyone adapting this setup should customize that authorization for their own account.
