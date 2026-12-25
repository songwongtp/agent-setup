---
name: spec-to-code-compliance
description: Compare an authorized implementation with its approved specification and document evidence for each material requirement.
disable-model-invocation: true
---

# Specification compliance review

Use the approved specification and a fixed source revision. This portable entry point uses the pinned Trail of Bits skill as a reference. Its upstream plugin's namespaced workflow requires a separate host-specific installation.

- Inventory the requirements relevant to the requested scope, including explicit failure and recovery behavior.
- Check each requirement through the implementation's public entry points, callers, state changes, and existing tests. Cite the specification and files or test evidence.
- Record each as satisfied, contradicted, missing, or unverified. Explain disagreements between specification sources and distinguish documented requirements from inferred behavior.
- Report scope and evidence gaps. Seek an independent read-only confirmation of material findings only when the user authorizes the reviewer and evidence packet. For task-flow, keep its existing Astra and Luna gates authoritative.

Read `UPSTREAM-SKILL.md` for the upstream rationale and provenance. Keep reports private until the user approves sharing them.
