---
name: security-audit
description: Perform a scoped, read-only defensive review of authorized local code and document security assumptions, control gaps, and remediation priorities.
disable-model-invocation: true
---

# Defensive security review

Agree on the repository, revision, changed behavior and allowed review scope. Use the pinned Cloudflare threat-model guide as a reference for documenting the system, principals, assets, control expectations and evidence gaps.

- Read the relevant source, existing threat model, and tests. Review whether trust boundaries, permissions, input validation, safe defaults, data handling and dependency controls meet the stated security requirements.
- Document concrete code evidence for control gaps, their likely impact, and defensive remediation. Distinguish confirmed findings from assumptions needing validation. Use existing safe local tests to verify intended controls where authorized.
- Report what was reviewed, what remains unverified, and prioritized fixes. Keep evidence local. Additional reviewers or external dependency lookups require authorization for the scope and information disclosed.

Read `THREAT-MODEL.md` as a reference. This skill is a bounded static assessment. Task-flow's existing approval and publication gates apply to subsequent implementation.
