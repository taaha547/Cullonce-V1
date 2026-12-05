# Product specification

Authoritative direction: product-owner pivot and permanent rules, reconciled 29 November 2026. This supersedes incompatible earlier specifications. Requirements below are targets, not claims about the existing prototype.

## Product and commercial objective

A professional, fully offline photography culling desktop application. Initial objective: ten customers at $50 per perpetual licence ($500 gross). Compete on simplicity, reduced active human effort, guided one-pass culling, coverage-aware selections, multiple collections from one analysis, and reliable installation—not proprietary AI or exhaustive competitor parity.

**Analyse once. Cull once. Create every gallery you need.**

## Approved foundation and responsibilities

- **Facet:** primary independent intelligence engine. Reuse discovery, RAW processing, quality/facial analysis, identity/clustering, semantic understanding, similarity/burst groups, personalised rankings, preference learning, automated culling, previews, comparison and exports wherever available in the commercial configuration. Verify actual capabilities; do not promise the restricted configuration's feature set.
- **Python application:** project management, delivery requirements, gallery sizes, coverage, consequential uncertainty review, virtual collections, remembered preferences, persistence/recovery and simplified desktop experience.
- **SQLite:** persistent custom project/application state. Facet retains ownership of its own state.
- **OR-Tools:** optional gallery optimization over structured engine results when ordinary Python is insufficient. No custom embeddings, neural networks, computer vision or face recognition. No Pelli integration.
- Reuse Facet's frontend infrastructure when it reduces complexity without compromising the experience. Do not add another major stack unnecessarily.

## Customer journey

1. Create/open an independent shoot project.
2. Import the entire shoot, preserving originals and file relationships.
3. Analyze in the background through Facet.
4. Specify desired gallery size and optional important people/subjects/scenes, with minimal configuration and remembered choices.
5. Receive an automatically proposed selection.
6. Resolve consequential uncertainties and potentially important omissions in focused review.
7. Adjust selection without unnecessarily repeating analysis.
8. Generate additional collections with different requirements.
9. Export the chosen photographs reliably.

Analysis is reused when valid. Changed sources, requested capabilities or model versions may require explicit invalidation; “analyse once” must not conceal stale results.

## Selection and collections

Four primary categories: **Recommended**, **Needs review**, **Other usable photographs**, **Likely unsuitable**. All photos remain accessible; nobody must inspect all categories. Reuse upstream review/classification mechanisms before adding logic. Needs review means consequential uncertainty, not all low-confidence measurements.

Collections are virtual memberships, not duplicate originals: e.g. full gallery 800, album 100, sneak peeks 30, portfolio 10. Each has independent requirements and appropriately scoped manual decisions; a photo may belong to several.

Manual keep/exclude decisions are hard constraints. Ordinary coverage, quality and redundancy preferences are flexible where appropriate. Report conflicting/impossible requests rather than silently violating them (e.g. 110 mandatory keeps in a requested 100-photo gallery). Never discard images merely to hit a count. Decide and expose target-count semantics during the selection milestone.

## Mandatory professional fundamentals

Automatic save, project resumption, crash recovery, background processing, responsive interface, RAW/JPEG pairing, multi-camera organization, timestamp correction when necessary, non-destructive handling, undo/redo, cached analysis, safe interruption/cancellation, reliable export, missing-file recovery and remembered workflow preferences. Basic keyboard shortcuts where inexpensive; elaborate shortcut configuration is not a priority. Reuse existing face previews/comparison tools.

## Interface

Obsidian-inspired project/vault workspace: persistent sidebar for project, categories, people and collections; central photographs; contextual controls. Restrained and consistent, with photographs dominating. No decorative dashboards, excessive cards/animation, engine jargon or elaborate setup. Use virtualized/lazy thumbnail rendering where appropriate for thousands of images. A relationship graph is explicitly post-release and not approved now.

## Isolation, distribution and licensing

Ordinary self-contained desktop installation; customers install no Python, pip, Docker, Node, Git, PyTorch or OR-Tools. Bundle/private-provision runtimes, native dependencies and commercially permitted models. No dependence on customer Python, global package changes, PATH changes, interference with other software, normal-operation administrator requirement, uploads/external inference, or orphaned services. Managed install/model/cache/temp directories; project data separate from program files. Prefer directory-based distribution with a normal installer. Normal use must work offline; a required local server is secured, loopback-only and lifecycle-managed. Dependency isolation is not an OS security sandbox.

Use Facet's commercial configuration from the beginning. Verify code, weights, dependencies and redistribution rights individually; preserve attribution. Identify unavailable capabilities, never bypass paid restrictions, and do not claim reused technology as proprietary invention.

## Success and scope

Reduced active human culling time without unacceptable selection-quality loss. Do not advertise measured improvements until demonstrated with representative shoots. No additional features or major rewrites without approval. Existing work is preserved; M3 authorizes autonomous completion of remaining functional tasks.

## Approved M2 delivery slice — 30 November 2026

Deliver a minimum complete import-to-export workflow with one gallery per project, automatic persistence, genuine engine analysis and previews, target size, review of alternatives, manual keep/exclude locks and verified copy export. A simple authenticated local browser interface is an internal-development step toward the desktop product. Existing comparison learning is reused, without promising learned rankings before its evidence gates pass. No new ML engines.

Target size is an exact count when feasible; manual locks are mandatory. Variety across engine groups and available ranking are preferences, not guaranteed people/scene coverage quotas. All photographs remain accessible. The full four-category review, multiple collections, RAW/JPEG delivery policy, undo/redo and relinking remain product requirements for later milestones.

M1 is provisionally accepted. Fully disconnected operation is pending external verification. Current HEIF/runtime use is approved internally; before commercial release resolve redistribution terms, use compatible alternatives or remove optional HEIF and restricted binaries. The owner accepts open-source components but wants to charge for the application without obligations to allow unrestricted redistribution of the entire product. Commercial use and commercial redistribution must be assessed separately.

## M3 authorization — 1 December 2026
All remaining core functional requirements above are approved for autonomous implementation and testing. Prioritize completeness, selection correctness, preservation, reduced human effort, isolation, responsiveness, then appearance. Extend the existing interface with persistent navigation, four categories, guided review, coverage requirements, multiple collections, undo/redo, pairing, camera organization, recovery and metadata delivery. Use OR-Tools for overlapping constraints; no new AI models. The one-gallery M2 slice is historical, not the new product scope. Complete the real-photograph acceptance journey; report measured time/memory and unverified capabilities honestly. No new approval is required between successful functional tasks.

## Latest M3–M5 authorization
Retain the original M1–M6 milestone structure. M3 covers complete functional workflow, M4 usable workspace, M5 reliability/recovery/delivery. Complete these autonomously without intermediate approvals; do not absorb or renumber them. M1 remains provisionally accepted and M2 the preserved baseline. Fully disconnected verification and redistribution clearance remain M6 requirements. Do not begin M6 distribution work until the owner accepts the functional application. Never mark customer acceptance on the owner's behalf.
