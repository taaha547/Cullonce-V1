# Reconciled architecture

Status: M1 implements the private engine host and thin adapter in `m1/`. Approved M2 adds `studio/`: Python project/selection/export services, SQLite state and a dependency-free HTML/JavaScript interface served locally by Python. See DEVELOPMENT_STATUS.md for executed evidence and approval gates.

M1 follow-up keeps the engine unchanged. The adapter now accepts an explicit private interpreter path so fresh reconstruction can be tested independently of the original runtime. Runtime/model isolation is not network isolation: the available restricted runner blocks required loopback connections, so stronger offline acceptance needs a suitable disconnected environment. Distribution also has a concrete codec-license decision; see `m1/licensing-followup.md`.

## Simplest viable boundaries

1. **Facet runtime:** one managed process for the active project, its own configured database/cache/models and existing analysis/job machinery. Commercial policy enforced at startup. No custom model pipeline or direct imports masquerading as an independent engine.
2. **Thin Python adapter:** start/stop and readiness; authenticated, version-pinned requests; map photo identity, measurements, missing values, people, groups, ranks and job receipts into small structured records. Check paging/truncation and stale-plan digests. Never write directly into Facet's database from the app.
3. **Project store (SQLite):** project metadata, source associations, collection memberships/requirements, collection-scoped manual locks, review decisions, action history/undo, job/export receipts and remembered workflow settings. Keep immutable analysis references/provenance rather than duplicate inference implementations.
4. **Selection service:** consume existing rankings and culling proposals. Apply collection-scoped hard decisions and assess coverage/redundancy. Start with ordinary Python; introduce OR-Tools only for verified overlapping constraints. Report infeasibility; do not convert an unselected photo into a library-wide rejection.
5. **Review workflow:** four category projections for the active collection. Prioritize uncertainty that could change delivery/coverage. Prefer upstream keeper hints and comparisons. Persist changes transactionally and recompute memberships without rerunning inference.
6. **Interface:** M2 uses Python-served local HTML/JavaScript without a new framework, reusing engine thumbnail/full-image APIs. The Angular client has no built output in this checkout; full frontend reuse is not required for this minimum slice. Current Tk UI remains a preserved historical prototype.

Only the active project needs a running engine initially. Start a fresh project-scoped process when switching vaults rather than assuming Facet's module-level DB/config can be safely hot-swapped. Authentication, lifecycle and filesystem restrictions are mandatory even on loopback.

## Facet interface audit

M1 has executed photo, person, similarity/burst group, ranker-status, scan and culling-plan interfaces. Other rows remain source-confirmed only. `m1/server.py` wraps the unchanged application with mandatory authentication because upstream gallery routes accept an optional user. Mutating requests are restricted to login, scan start/cancel, culling preview and (added in M2) explicit comparison submission. The server binds explicitly to loopback. Windows Job Objects close the engine process tree when the owning application exits, including an abrupt exit.

Face detection during scanning does not automatically create people. The adapter invokes Facet's existing `--cluster-faces-incremental` CLI after scanning. This preserves the upstream algorithm and database ownership. The application does not invent identity clusters or write Facet tables.

The proof uses upstream commercial CPU defaults with optional saliency disabled. It is not the complete future feature configuration. Native Q-ReAlign, CLIP and YuNet/SFace remain bundled operations; no ML source changes were made. Personal ranking is correctly unavailable until upstream learning gates have enough real preferences.

Pinned revision: `283259b76d84e8a0e7bdbfa75a6b37896b21b29e`, package 1.31.0. These are existing application interfaces, not a promised stable external SDK. M1 tested the subset listed above on this revision; later feature interfaces still require execution.

| Requirement | Existing interface / source | Reuse boundary and qualification |
|---|---|---|
| Import/background analysis/recovery | `facet.py` documented CLI; `/api/scan/start`, `/status`, `/cancel`, `/runs`, `/jobs/{job_id}`, `/stream`; `api/routers/scan.py` | Reuse jobs, progress and receipts. Stream tokens and access controls exist; verify process cancellation and crash resumption. |
| Photos, measurements, ranks, decisions | `/api/photos`, `/api/photo`, `/api/photos/review_progress`; `api/routers/gallery.py` | Paged query results and kept/rejected fields; verify learned-score availability and nulls. Never equate missing analysis with low quality. |
| People and correction | `/api/persons`, rename, merge, assign_faces, split; `/api/scan/faces/*` | Reuse identity database/lifecycle and existing UI. Commercial mode uses a different embedding space from restricted models. |
| Grouping and comparisons | `/api/burst-groups`, `/api/similar-groups`, `/api/culling-groups`, `/api/culling-group/faces`, `/subjects` | Reuse group membership and previews; group caps and request limits matter. |
| Automatic culling/review | `/api/culling/plan`, `/api/culling/auto`, `/api/photos/keeper_hints`, profiles and group confirmation | Plan is non-writing in the handler, with digests and truncation indicators. Auto defaults to dry-run but apply mutates decisions. Use proposals before considering writes. |
| Personalized ranking/learning | `/api/ranker/status`; CLI `--train-ranker`, `--train-keeper`; `optimization/personal_ranker.py` | Status is not a training endpoint. Training has evidence/quality gates; retain upstream ranking and learning. |
| Scenes/semantics | `/api/scenes`; `api/routers/search.py` | Existing scene summaries and compatible embedding-backed search. Event/location labels are not guaranteed ground truth. |
| Virtual collections | `/api/albums`, album membership/photos/export; `api/routers/albums.py` | Many-to-many album membership already exists. Evaluate reuse before duplicating it; do not assume per-collection manual culling locks exist. |
| RAW/JPEG and correction history | `/api/logical_assets/preview`, `/apply`, `/by-photo`, `/review`; `/api/organization_history` and revert | Existing association/review/history mechanisms. General undo/redo, camera clock correction and all relinking cases are not established by these routes. |
| Export | `/api/albums/{album_id}/export`; `/api/export/sidecar_jobs` and receipts | Copy/symlink/sidecar paths exist. Reuse safe copy path after testing; never expose delete/move/source-write operations automatically. |

## Important existing overlap

Facet already generates auto-cull plans, ranks within groups, provides keeper hints, remembers comparison-derived preferences, and has manual/smart albums. Rebuilding those is not our first task. `api/models/culling.py: CullPlanRequest` exposes scope, strictness, minimum keeps per group, profiles, preserve/replace decision policy and explicit overrides. It does **not** expose the proposed arbitrary exact total with overlapping people/scene coverage constraints. This is a verified gap in this interface, not proof that every possible upstream route lacks related functionality.

The plan response can be truncated and groups oversized; reading a single response as the entire shoot would silently lose candidates. Collection exclusions must remain collection-local: upstream ordinary rejection/Keep fields may be library/user-wide. Establish explicit translation rules before applying them.

## Persistence and installation layout (proposed)

- Program directory: private interpreter, packages, static frontend and native binaries; no project writes.
- Managed application data: permitted shared model files, settings, logs and bounded temporary data.
- Each project directory: custom SQLite store, separate Facet database/config, analysis cache and durable receipts. Originals may remain elsewhere and be relinked through verified associations.
- No runtime Node/Git/compiler tooling required by customers. Development build tools remain isolated. A normal directory installer is preferred to a one-file executable.

## Decisions still gated

Full Facet runtime/model footprint and CPU viability; Windows private packaging; reuse cost of Angular frontend versus existing Tk shell; authentication/origin rules and loopback lifecycle; native RAW/ExifTool requirements; independent collection decisions; exact gallery-count and review-queue semantics; clock correction and missing-file recovery. Investigate these in the ordered milestones—do not solve them by adding a second intelligence engine.

## M2 implementation boundary

`Launch Photography Studio.cmd` -> private embedded Python -> `studio/main.py` (authenticated loopback HTTP) -> `studio/service.py` -> existing `m1/adapter.py` -> unchanged engine. `studio/store.py` owns only `project.sqlite`. Engine database/config/logs live in the project's `engine/` subfolder. Original folders are referenced, never moved. Engine API thumbnails are proxied with credentials held only in Python. Local API token is supplied via the launcher URL fragment and held in browser memory, never sent to external services.

One gallery per project is deliberate for this minimum slice. The engine's album export does not provide our original-import hash contract and collection-local manual locks; the small custom copy exporter uses exclusive destination files, checksum verification and durable receipts. No direct engine-table writes. Facet's compiled Angular UI is absent; building its full frontend would add unnecessary build work for this internal slice. The browser interface adds no packages, Node or customer Python requirement.

The selection service combines strict group keeper proposals with available learned/aggregate rankings and a soft preference for distinct groups. It refuses truncated/oversized plans rather than silently losing candidates. Ungrouped photos remain candidates. No hard overlapping coverage quotas are exposed, so OR-Tools is not justified yet. Comparisons use the existing engine submission API and ranker CLI; manual gallery exclusions remain local and do not masquerade as global training labels.

## M3 implementation
`studio/store.py` owns independent collections, transactional decisions/undo, online backups and automatic saving. `selection.py` uses OR-Tools CP-SAT: exact gallery count, manual locks and requested minimum coverage are hard constraints; ranking and group variety are preferences. Unanalysed primaries require explicit exclusion. Paired companions count once.

`service.py` coordinates engine jobs, paged reads, measured memory, pairing and journalled clock changes. `recovery.py` verifies hashes before the official relink transaction. `m1/relink_cli.py` registers the exact SQLite ANALYZE statistics columns missing from the pinned upstream schema inventory; unknown tables still fail. No ML source changes or direct application writes to engine tables. Old source parent folders must remain readable. Backup restoration combines earlier application decisions with current engine analysis in a separate project.

`metadata_export.py` writes XMP and JSON beside verified export copies only. `workflow.js` extends the existing browser interface: collections, categories, coverage, guided review and maintenance controls. Thumbnail pages contain 24 images; complete metadata is still in memory. Professional-scale responsiveness is unverified.

M4 extends the existing browser workspace with contextual next-action guidance and paired review images; M5 cancellation applies to analysis and export. Partial-export receipts include the active filename and error. Actual preference-learning integration passed without forcing engine training gates or adding a model. M1–M6 numbering remains unchanged; release/distribution work is gated on owner acceptance.
