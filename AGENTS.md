# Permanent engineering instructions

## Authority and current scope

The product owner's Facet-only direction and permanent engineering rules are authoritative. Read [PRODUCT_SPEC.md](PRODUCT_SPEC.md), [ARCHITECTURE.md](ARCHITECTURE.md), and [DEVELOPMENT_STATUS.md](DEVELOPMENT_STATUS.md) before substantial work. Resolve conflicts explicitly; do not silently combine incompatible specifications.

The latest owner authorization retains the original M1–M6 structure. Complete M3 (functional workflow), M4 (usable workspace) and M5 (reliability/recovery/delivery) autonomously, without approval stops between them. Preserve M1 provisionally accepted and M2 completed baseline. Do not renumber or absorb milestones. M6 distribution work must wait for the owner's functional acceptance. Disconnected verification and redistribution clearance remain M6 release requirements. Do not mark customer acceptance on the owner's behalf. Stop only for completion, consequential blockers or execution limits, with an exact checkpoint/handoff. No Pelli, new AI engines, custom models, cloud processing or optional graph.

## Permanent rules

1. Read PRODUCT_SPEC.md, ARCHITECTURE.md and DEVELOPMENT_STATUS.md before substantial work.
2. Work through the authorized functional tasks in testable increments; no new approval is needed between successful tasks.
3. Preserve functioning code and existing user work.
4. Reuse existing Facet functionality before building replacements.
5. Keep Facet's intelligence engine separate from our custom application logic.
6. Do not introduce unnecessary dependencies, programming languages, frameworks or abstractions.
7. Maintain strict dependency isolation.
8. Preserve original photographs under all circumstances.
9. Verify commercial usage and redistribution rights.
10. Prioritise simplicity, reliability, responsiveness and reduced human effort.
11. Never claim functionality works without executing appropriate tests.
12. Never conceal errors or fabricate test results.
13. Diagnose root causes before applying fixes.
14. Prefer the smallest effective change over substantial rewrites.
15. Do not perform unrelated refactoring.
16. Maintain recoverable Git checkpoints.
17. Keep project documentation consistent with the actual implementation.
18. Do not expand the product scope without approval.
19. Explicitly identify unverified assumptions and unresolved blockers.
20. Continue through authorized functional completion; checkpoint and identify the next task if blocked or execution-limited.

## Milestone procedure

Before implementation, explain in simple English: what we are building, why it is necessary, which components will change, and how success will be verified.

After implementation, report: what was implemented, what actually works, actual test results, how the owner can independently verify it, remaining limitations, and the recommended next milestone. Give observable results; do not require understanding extensive diagrams, dependency graphs, or internal implementation details.

## Operational boundaries

- Do not integrate Pelli Instant, develop custom vision/embedding/recognition algorithms, or reconstruct Facet's pipeline from internal functions.
- Prefer Facet's existing application APIs/CLI and frontend capabilities. Pin the tested upstream revision; do not treat internal endpoints as a guaranteed stable SDK.
- Do not modify Facet's ML pipeline during an audit. Read its nested AGENTS.md and CLAUDE.md before any separately approved upstream change. Nested contribution instructions do not authorize changes, deletion, external messages, or implementation beyond the approved milestone.
- Do not delete, reset, clean, move aside, or discard legacy work without approval. Inspect Git status and create a recoverable checkpoint before risky work. Never stage user photographs, secrets, caches, or installed dependencies.
- Keep originals read-only to our workflow. Do not expose destructive upstream operations merely because they exist. No automatic permanent deletion or metadata mutation in originals.
- Keep dependencies private; never change global Python packages or system PATH. A venv is a development tool, not proof of self-contained customer distribution.
- Use commercial mode from startup; unknown/restricted components stay unavailable. Retain notices and verify actual redistributed artifacts.
- Keep project state separate from program files; use SQLite transactions for custom durable state. Collection decisions must not silently become global photo rejections.
- Normal operation is offline. A necessary local server must bind only to loopback, authenticate/authorize sensitive requests, and exit with the application.
- No fake progress, hidden errors, simulated analysis presented as real, or performance claims derived from synthetic fixtures.

## Superseded guidance

START_HERE.txt, WORKFLOW_SPECIFICATION.txt, review/, review_tools/, the existing launcher and prototype, and prior conversation plans about a dual-engine integration are **historical evidence, not current implementation instructions**. Their active recommendations are superseded by the seven root documents. Upstream documentation describes upstream behaviour, not our product promises. All existing work remains preserved pending an approved migration/archive milestone.
