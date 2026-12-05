# Development status and milestone gates

## Current decision � 2 December 2026

**M3 functional workflow, M4 workspace usability and M5 reliability all remain FAILED CUSTOMER ACCEPTANCE / PENDING RETEST.** The owner could not get beyond analysis. Earlier engineering passes below are dated evidence for specific cases. M1 remains provisionally accepted, M2 is the baseline and M6 is on hold. Checkpoint cc95001 is preserved.

### Follow-up on choosing people and inspecting recommendations

The person picker now displays Facet's actual representative face thumbnails using a project-scoped authenticated route. Ticking a portrait asks the existing selection engine for at least one photo of the chosen group. Existing higher quotas remain editable. Moments and subjects are optional. The **Show** control above the grid exposes both selected and omitted photos. Review allows comparing a recommended frame with another; changing the alternative updates its preview.

Verified in Edge on an isolated database snapshot of the 105-photo shoot: chose a visible portrait, selected three photos, verified the chosen group in the result, inspected 102 omitted photos through the grid control and switched back to the saved ten-photo selection. Sixteen regression tests passed. These observations establish the workflow and inclusion rule. Identity accuracy, photographic taste and independent usability still need owner evaluation.

### Follow-up on missing previews and first-use navigation

The owner reported smoother processing but missing pictures and unclear navigation. The preview route previously required a running engine, and reopening a saved project required a second click to start it. Saved projects now load cached analysis automatically. During import the inventory becomes visible once registered. If the engine is unavailable, the existing private Pillow library renders supported ordinary images read-only, with two concurrent decodes. RAW still depends on the engine. No change to scoring or selection policy.

The first selection now exposes the keep count and **Find my best photos** directly. The grid switches to the resulting shortlist. Secondary filters, per-photo choices and optional independent shortlists sit behind contextual disclosures. Edge verification on real files passed: thumbnails before engine startup, automatic reopening of a 105-item shoot, grid and large preview, a new three-photo shortlist, switching back to ten saved choices, and a populated review comparison. Screenshot and local evidence in .projects/remediation-browser-E4Ivn2. Sixteen regression tests passed. Owner usability acceptance remains outstanding.

### Failed session and corrections

Read-only backups of the failed catalogue, engine DB and server log are under .projects/remediation-evidence. The application had imported 98 entries, the engine had discovered 106, and the scan reached 20 attempts (19 saved and one decoding failure). The last recorded heartbeat was over 37 minutes after launch. The recorded job still appeared active despite no corresponding worker observed later. The terminal cause of the original interruption is unknown. The later reproduction used the current 105-file source, including eight GIFs. It is not exactly the historical input.

The old engine environment used CPU-only torch and expensive quality inference. GPU operation was confirmed on this RTX 3050 Laptop. The app and engine disagreed on GIF inventory. Preview authorization also loaded the whole catalogue for each image. These defects have been corrected. New projects can use a populated parent. Folder selection starts analysis, retry preserves the open project, and cancellation is acknowledged while the engine stops. The workspace exposes progress counts, an engine-provided scoring-stage estimate when available, and a warning after five minutes without a changed progress event. Startup and postprocessing have no reliable ETA. Last project, review, collection and export controls are available through the same launcher.

### Measurements on this computer

| Test | Observed result |
|---|---|
| Earlier CPU run, 13 primary test items | 556.43 s. Different inputs from the 105-file run. |
| Same two real screenshots, CPU vs GPU through the integration | CPU still unfinished at bounded cancellation (282.98 s, 4.03 GiB observed process-tree peak). GPU completed both in 148.51 s, 5.07 GiB. Both GPU aggregate scores were within 0.004 of the stored CPU results. No exact CPU speedup established. |
| Same pair, direct unmodified Facet CLI on GPU | 114.31 s. The integrated run includes additional startup, retrieval and project work. |
| 105 screenshots and images, fresh GPU analysis through application HTTP | 105 saved, 358.80 s, 17.56 photos/min, 5.33 GiB peak sampled process-tree RSS. GPU monitoring saw 3,348 MiB whole-device usage; dedicated process peak VRAM was not isolated. |
| Facet scanner, same 105 | 317.8 s wall; startup 75 s, scoring 237.6 s, postprocessing 5.2 s. Diagnostic totals: decode 19.0 s, model loading 87.0 s across eight chunks (Facet automatically reduced chunk size from 32 to 10), inference 121.4 s (Q-ReAlign 98 s, CLIP 16.5 s, face pass 6.8 s), aggregation 1.8 s, save 0.7 s, bursts 0.1 s, moments 4.5 s. Some stages overlap. Ranking, recognition, IPC and preview decoding were not separately timed. |
| Two camera originals | 128.03 s, 5.56 GiB. Nikon NEF produced an analysis record. Canon CR2 produced a decoder error. Both originals remained catalogued. This fixture does not establish broad RAW support. |
| Reopen and selection | 105-item saved catalogue opened in 0.03�0.04 s; starting engine and retrieving cached records took 6.85�7.60 s. Three-photo selection 0.24 s. Ten exported copies matched both originals and receipt hashes on an independent check. |
| Recovery | One running app accepted another folder after an invalid import. In an active scan, cancellation acknowledged in 0.031 s and stopped in 4.031 s. The same app then opened a different project. A separate startup cancellation exited in 0.03 s and reloaded the 105 records. After deliberately stopping only an idle test engine, the same app started a replacement and recovered all 105 records in 7.45 s. Timing varies by processing stage. |

Private runtime details are in BUILD.md. Local evidence includes .projects/remediation-shoot-1796187784973621900/result.json and its project and delivery receipt, plus the separate remediation-raw run. The actual Windows picker was inspected. A separate Edge exercise loaded real thumbnails, selected three photographs in a new collection and restored the original ten-photo selection. The latest browser exercise opened a populated comparison and measured 3.90 ms for grid DOM construction, excluding image fetch and decode. Sixteen regression tests passed, including low-storage preflight with simulated free space, inventory cancellation, retry, locking and last-project persistence. API and browser evidence cover different parts of the customer journey.

### Outstanding remediation

The 1,000-photo/30-minute goal requires 33.3 photos/min; the real 105-file run achieved 17.56. No suitable independent 500/1,000-photo event shoot was benchmarked. Next engineering task: compare Facet's supported chunk/model-residency configuration on a bounded representative camera shoot with identical quality settings and measure GPU memory pressure. Then repeat the complete customer journey using native folder selections, cancellation during each expensive stage, worker interruption and low storage. Human acceptance is the owner's decision. Offline external verification and commercial redistribution clearance remain deferred release gates.

## Prior milestone history


Updated: 1 December 2026. **M1 is provisionally accepted for continued internal development. M2 minimum workflow is complete; M3 functional completion is now authorized and in progress (1 December).** Fully disconnected operation remains pending external verification; not all M1 acceptance criteria passed. HEIF/native redistribution remains an unresolved commercial release requirement. Preserve checkpoint `3a70ea9` and all earlier checkpoints.

## M2 completed — minimum end-to-end slice

Launcher: **Launch Photography Studio.cmd**. User steps: `studio/README.md`. Implementation checkpoint: `3a26aad`; M1 checkpoint `3a70ea9` and earlier history preserved. Final evidence is in `studio/acceptance-evidence.json`.

Confirmed through the actual local application API: create/open project, import, private commercial-mode analysis, 12 genuine records with quality/ranking data, two person groups and two group proposals, exact feasible gallery count, local manual overrides, comparison submission, gated training attempt, verified copies, reopen, thumbnails, cancellation/resumption, unchanged originals and owned-process teardown. Expanded acceptance: **15 checks passed**, exit 0. Four application unit tests passed separately. Final HTTP control check passed after restricting Cancel to active analysis.

The first eight-photo run passed functional checks but its immediate child-PID check raced Windows Job Object teardown. All reported children were gone on inspection; the test now waits up to 15 seconds. The subsequent expanded run passed cleanup. Preserve both original receipts under `.projects/m2-acceptance-*` rather than rewriting the failed result.

Direct browser walkthrough confirmed the launcher, reopening 12 saved photos, related-shot filtering, a full image preview, manual keeper change, four verified exported copies and Save & exit. The launcher process exited 0. No new packages, global configuration changes, Pelli integration, custom models or upstream ML modifications. The existing self-contained embedded interpreter remains the runtime; this is not a new clean-machine distribution test.

Fixture scope: six source subjects, 12 files (the original two photographs plus six labelled brightness variants, and four additional real subjects). Only the four new files were processed on the second full scan. This is modest integration coverage, not a representative event shoot or a 10,000-image benchmark. Personal ranking remains **untrained**: the engine reported two comparisons versus its minimum of 30; aggregate ranking works. Commercial-mode expression/saliency/VLM and unprovided measurements remain unavailable/unverified.

Limitations: one gallery per project; no hard people/scene quotas, four-category focused review, undo/redo, relinking, paired RAW/sidecar delivery, GPU validation or installer. Oversized/truncated engine plans stop selection explicitly. Current UI pages thumbnails but still loads the project's metadata; professional-scale responsiveness is unverified. Existing SQLite file lock prevents simultaneous project owners. A browser tab close alone is not application shutdown; use Save & exit or close the launcher process.

Historical M2 recommendation (superseded): M3, independent collections and coverage-aware selection/review, retaining manual locks and existing analysis. Add OR-Tools only for concrete overlapping requirements. Offline and redistribution gates remain deferred as authorized; no commercial distribution.

## M1 follow-up results

- **PASS — fresh interpreter/package reconstruction:** extracted the pinned interpreter into `.runtime-rebuild/python` and installed 102 matching distributions offline from cached packages (copy mode). Rebuilt imports resolve to that interpreter; the actual API returned eight photos, two people and two proposal groups. Models, private ExifTool and source were reused. This is same-host reconstruction, not a clean-machine test. See `m1/rebuild-evidence.json`.
- **PASS — cancellation with partial saved work:** upstream one-photo chunk configuration, separate two-photo project; cancel after one real photo was saved; restart preserved that record; resume logged `Found 2 total, processing 1 new files` and `Scored: 1`. The saved quality/ranking values and timestamps remained unchanged; both input hashes matched; owned processes stopped. See `m1/partial-resume-evidence.json` and `.projects/m1-partial-local/results.json`.
- **NOT PASSED — stronger offline application test:** native curl was denied in restricted execution and reached the same endpoint outside it, but the restriction also blocked asyncio's loopback socketpair. The server could not start. The successful partial-resume test therefore used Python-level offline protection and is not stronger offline evidence. No Windows Sandbox executable was available through the current command environment. `Verify M1 Disconnected.cmd` is prepared, but has not been run with external networking disconnected. No network or firewall settings were changed.
- **FOUND — concrete redistribution obligations/blockers:** installed pillow-heif wheel declares GPLv2/x265 despite BSD Python source; LibRaw carries LGPL; reverse-geocoder has missing installed license notices; native codec contents need reconciliation. See `m1/licensing-followup.md`. These findings do not prohibit private execution or selling GPL-compliant software, but do prevent claiming that the current bundle is cleared for closed-source redistribution.

The owner will arrange external disconnected testing. Preserve `Verify M1 Disconnected.cmd` and its instructions; do not repeat the restricted-environment attempt. Continue internal development with the existing runtime. No commercial distribution is authorized.

## M1 execution status

Recovery checkpoint `b75dde8` preserves the private runtime/adapter implementation and initial evidence. Previous checkpoints and both upstream checkouts remain preserved. Facet source is unchanged.

Confirmed: private embeddable interpreter and 102 locked packages; commercial policy enforced with unclear components refused; authenticated loopback API; eight real photographic fixtures analysed; actual aesthetic/quality/aggregate measurements, two similarity groups and two burst groups retrieved; supported incremental clustering produced two person groups; a strictness-100 culling preview proposed two group keepers without applying decisions. Two ungrouped photos remain outside this group proposal. Personalised ranking is untrained; aggregate ranking is available.

Confirmed: populated records identical after server restart; all eight SHA-256 originals unchanged; scan cancellation during initialization followed by a successful scan; normal process cleanup and abrupt host-exit cleanup of a real server/scan tree. Fresh inference into `.projects/m1-offline` with offline denial and private ExifTool passed, followed by clustering and restart/readback. External Python DNS/connect denial is separately tested. This is application-level offline evidence, not an OS-wide disconnection or native-network sandbox claim.

Initial full scan: 579.9 seconds; fresh offline scan: 1007.7 seconds for eight fixtures on this CPU/memory-constrained machine. Offline run reported only about 1.8 GB spare RAM at planning time and used roughly 4.9 GB peak working memory in an observed process snapshot. Optional saliency was disabled; no GPU benchmark. These are integration measurements, not representative photographic quality or throughput. Some actual semantic tags/categories are implausible; do not equate integration success with selection accuracy. Runtime plus model/cache files measured approximately 8.7 GB. The first scan lacked ExifTool; the fresh offline run used private ExifTool with zero fallback metadata-reader time. No Pelli, OR-Tools or UI work was performed.

The runtime is a complete application-owned interpreter, not the old venv. Clean child PATH and Python import paths exclude installed development environments. Exact dependency-lock verification reported 102 packages checked and no changes required. `Verify M1.cmd` reopens the offline proof project and reports observable photo/person/group counts and proposed group keepers. `m1/acceptance-summary.json` and the project receipts record the actual results. The full offline inference receipt is preserved as `.projects/m1-offline/fresh-offline-analysis.json`; later verification does not replace it.

Remaining release gates: physically disconnected clean-machine trial, complete native redistribution review/notices, installer, representative shoot/RAW testing, personalised learning, optional expression/saliency/VLM metrics and professional-scale responsiveness. These must remain explicit even when M1's bounded integration checks pass.

## Recoverable state

- Workspace previously had no root Git history; Facet and Pelli were independent clean Git checkouts. Root checkpoint `fc3b540` preserves the existing custom prototype before documentation reconciliation.
- `.checkpoints/2026-11-29-before-reconciliation/project-before.zip`: 379 files, including custom source, older reports and `.workbench` state. ZIP integrity and every archived file's SHA-256 were verified; manifest is alongside it. Does not contain installed environments/download caches.
- Verified standalone HEAD bundles preserve the full reachable histories of both upstream heads. Facet: `283259b76d84e8a0e7bdbfa75a6b37896b21b29e`; Pelli: `34b380731c20354d96462692093d4fef28794ecf`. Local branch refs remain in their original repos; bundles snapshot HEAD history, not every remote branch ref.
- No source implementation was deleted or repaired during reconciliation. No full Facet installation or model downloads were performed during this audit. Historical instructions are explicitly superseded, not silently removed.

## Historical M0 implementation condition (before M1)

| Area | Status | Evidence / limit |
|---|---|---|
| Tk guided interface, inventory, keeper persistence | Confirmed prototype functionality | Native widget journey test passes; not a production usability or 10,000-image test. Uses JSON state and paths, not revised SQLite vaults. |
| Timestamp grouping | Confirmed but obsolete as primary approach | EXIF/camera/gap tests pass. Custom heuristic is not visual similarity; no reason to replace Facet with it. |
| Copy export, explicit approval, changed-file refusal, cancellation | Confirmed under tests | Temporary fixtures; useful safeguards to retain when evaluating upstream export. Not whole-product crash recovery. |
| ZIP backend | Smoke-tested, partially integrated | Separate audit smoke archived one approved synthetic JPEG and verified unchanged originals. Current UI does not expose ZIP. No new ZIP scope is authorized by the pivot. |
| RAW companion bridge/export | Partial, unverified | Rust scanner source exists; `photo-assets.exe` absent at audit. Paired export cannot be claimed end-to-end. |
| Standalone Facet numerical worker/cache | Confirmed prototype function | Existing tests execute sharpness/histogram functions and invalidation; full Facet engine is not running. Direct internal extraction is not the revised architectural basis. |
| Reference-person worker/UI | Partial, characterization only | Audit executed actual downloaded detector/recognizer and detected one face in a bundled fixture. No named-person accuracy, UI end-to-end, ambiguous-match or corrected-research validation. Custom matching thresholds and namespace injection should be replaced by Facet interfaces. |
| Pelli CLI | Built, obsolete | Build log reports release compilation; 40,146,432-byte `pelli-cull.exe` exists. No evidence of a successful full shoot run. Do not continue integration. |
| Full Facet application | Not installed/verified here | FastAPI, uvicorn, torch, rawpy and hdbscan absent in current environment. Source/API audit only. |
| Revised collections, coverage optimization, four review categories | Not implemented | OR-Tools absent; target field in old UI is advisory only. No current coverage-aware selector. |
| Professional recovery, undo/redo, timestamp correction, relinking | Not established | Atomic JSON and partial export receipts are useful but not sufficient. Upstream has relevant building blocks to test. |
| Self-contained installer | Not implemented | `.venv` depends on a uv-managed interpreter outside this project. A customer cannot be assumed to have it. |

M0 test result: **17 tests passed, exit 0**, plus separate ZIP and real-face-worker smoke checks. Details/commands are in TESTING.md. Do not interpret these as validation of the revised product. M1's separate executed evidence is recorded at the top of this document.

## Reuse and retirement decisions

Reuse candidates: non-destructive export tests and checks, original-file fingerprints, cancellation/progress patterns, thumbnail lazy-loading experience, diagnostic receipts and selected UI interactions. Adapt them only within approved milestones and prefer existing Facet capabilities.

Retire from the approved architecture, without deleting now: `Pelli-Instant/`, `native_bridge/`, `tools/setup_native.py`, `tools/build_engine.py`, native toolchains/old models, Pelli orchestration in `engines.py`/`journey.py`, custom timestamp grouping, bespoke identity matcher in `people.py`, and namespace-injected worker imports. Historical source stays recoverable until archive/removal is explicitly approved.

Old reports in `review/` and generation tools describe the abandoned dual-engine investigation. START_HERE.txt and WORKFLOW_SPECIFICATION.txt are historical. Seven root Markdown documents now govern work. Upstream nested contribution instructions remain scoped to their checkout and do not override the product owner's scope.

## Historical milestone sequence — superseded by M3 autonomous authorization

### M1 — Private commercial-mode Facet runtime and adapter proof (reopened for validation)
- **Objective:** demonstrate that the chosen engine can safely do the real work through usable interfaces in our isolated environment.
- **Changes:** private runtime manifest/launcher/config, minimal adapter, contract tests and build/license evidence; no new customer UI, solver or ML modifications.
- **Dependencies:** approved M1; this audit; rights and availability checks for the exact minimal CPU model set and native packages.
- **Acceptance:** separate temporary project DB; commercial policy enforced; private interpreter (not customer Python); explicit loopback host and secured access; import a small licensed fixture set; actual analysis + photo/group/person/score reads; non-applying culling proposal; cancel/restart/resume; existing results readable after restart; originals unchanged; frontend-reuse feasibility recorded. Known unsupported capabilities must be explicit.
- **Independent verification:** one documented launcher, a fixture run/report showing actual model capabilities and analysis job IDs, restart without re-inference, shutdown with no child service left. Normal-use smoke with network disabled after provisioning. No performance extrapolation.

### M2 — Minimum functional end-to-end application (approved 30 November)
This replaces the earlier foundation-only M2. Deliver one saved project and gallery with real import, private commercial analysis, records/people/groups/ranking, target-size selection, review, manual keep/exclude overrides, reopening and verified copy export. Reuse the existing engine's comparison learning; no new AI. A simple local browser interface is acceptable for this internal milestone. Ordinary Python handles count and soft variety preferences; introduce OR-Tools only when approved overlapping constraints require it.

Acceptance: execute the whole journey through the application API with actual photographs; check persisted decisions, exact feasible count, manual locks, genuine previews and analysis, unchanged originals, verified copies, authentication and owned-process shutdown. Test conflicts, missing/changed sources and incomplete engine plans independently. Provide an executable launcher. Do not claim learned accuracy, professional-scale quality, full RAW workflows or external offline verification from this test.

The M3–M6 headings below retain the remaining product goals. Basic UI/export work moves into M2; advanced collection, review, recovery and release requirements remain pending rather than being implicitly completed.

### M3 — Automatic coverage-aware selection and consequential review
- **Objective:** proposed galleries meet delivery priorities with less manual inspection.
- **Changes:** translate existing culling/rank/hint results into collection selection and four category projections; ordinary Python first, OR-Tools only if justified; hard-lock and infeasibility handling.
- **Dependencies:** M2; validated availability of people/scenes/ranking signals.
- **Acceptance:** predictable collection sizes under documented count policy, hard decisions preserved, soft coverage trade-offs explained, conflicts surfaced, all photos accessible, uncapped candidate enumeration and no forced re-analysis on count changes.
- **Independent verification:** small hand-checkable fixtures covering overlapping people/scenes, redundancy, missing measurements, contradictory locks and changed target counts; manually inspect expected selections and focused review queue.

### M4 — Minimal project workspace and guided one-pass review
- **Objective:** a photographer completes the workflow without engine terminology or technical setup.
- **Changes:** reuse chosen Facet frontend/gallery/comparison pieces where practical; persistent project/category/people/collection sidebar and contextual controls; lazy/virtualized rendering; basic shortcuts.
- **Dependencies:** M1 frontend feasibility and M3 selection contracts.
- **Acceptance:** import -> proposed gallery -> focused review -> second collection; automatic saving; no need to inspect every category; responsive thumbnail navigation, including failures/cancellation and collection switches.
- **Independent verification:** scripted customer journey plus owner walkthrough, bounded synthetic load check (not photographic quality evidence), no cross-project/collection state leakage.

### M5 — File recovery and safe delivery completion
- **Objective:** dependable export of the selected logical photographs and recovery from file changes.
- **Changes:** adapt existing Facet export/association/history mechanisms; destination preflight/receipts; missing-file recovery and camera time correction where upstream support is insufficient. Preserve proven custom safeguards only where needed.
- **Dependencies:** M2 identities and M4 review; relevant upstream contract tests.
- **Acceptance:** source bytes unchanged; correct RAW/JPEG/sidecar associations under approved export policy; collision/partial-failure reporting; cancelled operations recover; clock corrections affect project organization, not original files.
- **Independent verification:** paired files, duplicate basenames, moved/missing sources, read-only originals, cancelled export and retry; compare source hashes and delivery receipts.

### M6 — Self-contained release candidate and pilot evidence
- **Objective:** normal offline installation for the initial ten-customer product.
- **Changes:** directory-based installer/private runtime, model manifest and notices, bounded caches, lifecycle, update/recovery checks and release documentation.
- **Dependencies:** M1 packaging proof and M2–M5 acceptance; artifact-specific licensing clearance.
- **Acceptance:** clean Windows account/machine without Python/Node/Git/Docker; normal use without admin or network; no PATH/global changes or orphaned processes; all mandatory fundamentals exercised. Record real photographer quality/time feedback before any speed claims.
- **Independent verification:** install, import, cull, create multiple collections, resume and export offline; inspect processes/files after exit and uninstall. Pilot feedback does not substitute for functional/recovery tests.

## Historical blockers before M3 (current results below supersede this list)

M1 measured runtime footprint and proved core engine/API operation; CPU responsiveness remains unsuitable for promising large-shoot throughput. Still unresolved: clean-machine distribution and native-library notices; untested interfaces beyond M1; compatibility of albums with collection-scoped decisions; general undo, timestamp correction and relinking; representative photo quality and human-time benefit; artifact-level redistribution clearance. No solver or new UI framework should be selected to conceal these gaps. M2 now implements a minimal whole workflow under the new authorization; M3 now authorizes autonomous functional completion.

## M3 current evidence
Implemented: independent virtual collections, OR-Tools overlapping people/scene minimums and exact counts, hard manual locks, four categories, guided consequential review, undo/redo, cached recalculation, RAW/JPEG physical-identity pairing, camera filtering/clock correction, backup restoration, journalled moved-file recovery and verified photograph/XMP/JSON delivery. No ML pipeline changes. A small compatibility wrapper registers SQLite's own statistics table with the pinned relink schema inventory; all other safety checks remain.

Executed: 16 genuine-photo workflow checks passed in `.projects/m3-acceptance-1796105763580034000/results.json`. Fresh 14-file/13-primary analysis took 556.43 seconds with sampled process-tree peak 5,634,568,192 bytes (5.25 GiB). Cached selections/review/exports were sub-second on this tiny fixture set; these are not large-shoot predictions.

Additional real-camera run: Nikon RAW analysis, multiple genuine camera metadata values, reversible catalogue clock correction, unchanged quality scores, separate backup restore and preservation of the source project passed. One Canon decoder-test fixture is corrupt (LibRawDataError), not a successful analysis. It remains preserved and explicitly excluded; automatic selection refuses unanalysed primaries unless excluded. The scan originally reported success despite missing data; the app now explicitly reports incomplete analysis.

The first relink attempt exposed an upstream sqlite_stat1 schema-inventory omission. The compatibility fix and interrupted recovery passed five checks in `.projects/m3-recovery-resume-1796106675005875100.json`: resumed journal, retained genuine quality, relinked back, original hashes unchanged, journal cleared. Failed receipts remain preserved. No originals were moved by the app; only owned test fixtures were moved externally by the test harness.

11 application logic/regression tests pass. Both JavaScript syntax checks pass. Private ExifTool reads generated XMP Label and Subject correctly; no broad editor interoperability claim.

Unverified/incomplete: browser visual walkthrough (automation webview twice failed to attach), 10,000-photo responsiveness, professional selection accuracy and actual trained personal ranking (insufficient real preference evidence). Existing M1 cancellation/partial-resume evidence remains valid; no new inference/model substitution. The local browser workspace is not a completed native installer. Missing-file recovery inherits the readable-old-parent requirement. Full disconnected testing and commercial/native redistribution remain deferred release gates. M3 must not be described as completely accepted while the visible workflow remains unverified.

Next exact task: execute the visible import/review/collection/export journey when browser automation attaches, correct any observed UI failures, and obtain representative shoot validation. No new approval is needed for authorized functional corrections. GPU and commercial installer work are not established by these tests.

Crash/reopen acceptance also passed all three checks (`.projects/m3-crash-1796106819683476000/results.json`): abruptly terminated app-owned host leaves no engine children, all collection/photo/requirement/pair state survives reopening, and normal shutdown exits successfully.

## Current M3–M5 authorization
Retain M1–M6 numbering and boundaries. M3 functional verification, M4 workspace usability and M5 reliability/delivery are authorized without intermediate approval. M6 distribution is not authorized before owner acceptance. Customer acceptance remains pending. Current next checks: genuine learned-score propagation, visible workspace journey, realistic reliability/performance evidence.

## M3–M5 verification delivery — 1 December 2026

**Engineering verification passes within the small-fixture scope below. Owner acceptance is pending. No M6 work started.** Older statements that browser automation and learned-score propagation are unverified are superseded by these executed results, not by assumptions.

| Milestone/check | Result | Scope/evidence |
|---|---|---|
| M3 real analysis, coverage/OR-Tools, adjustable counts, four categories, manual locks, collections, reuse and export | PASS | Existing 16-check genuine workflow receipt; no repeat inference needed. |
| M3 actual preference training and downstream selection | PASS | `studio/check_learning.py`, `.projects/m3-learning-1796128249090199500/results.json`: 66 explicitly controlled test comparisons, unchanged engine gates, 12 actual learned scores, selections changed at sizes 1–11, original quality preserved, clean exit. These preferences are test inputs, not the owner's taste; CV results are not professional accuracy evidence. |
| M4 visible review/workspace | PASS in tested sample | Browser walkthrough: saved analysis, related-shot filtering, retain/undo/redo, independent cloned collection, changed target, verified four-photo export, original collection still five, preview and Save & exit. Final primary-next-action and side-by-side review verified on Customer Demo. |
| M5 save/reopen/crash, original protection, clock/RAW pairing, backup/relink | PASS in bounded tested cases | Prior M3 evidence retained; old parent folders must remain readable for upstream relinking. |
| M5 export cancellation/retry | PASS | `studio/check_delivery.py`, `.projects/m5-delivery-1796128526535870500/results.json`: six checks, incomplete receipt, visible cancellation, retry complete, copies/original hashes and shutdown. |
| Human usefulness, independent usability acceptance | AWAITING OWNER | Follow CUSTOMER_ACCEPTANCE.md; agent does not accept on owner's behalf. |
| Representative event-shoot / 10,000-photo scale / broad RAW/editor compatibility | UNVERIFIED | Available fixture collections are small and not representative. No support or quality claim beyond tested formats/workloads. |
| GPU operation | UNVERIFIED; capability evaluated | Intel UHD + RTX 3050 Laptop detected, approx 4 GB reported GPU memory. Private torch 2.15.0+cpu, CUDA unavailable. Upstream supports CUDA/MPS selection, but adapter intentionally remains CPU. No driver/global changes or GPU performance claim. |

M4 changes reuse the existing interface: collapse setup/import after opening a populated shoot, a single contextual next-action button, two-image guided comparison, honest preview errors. M5 exposes export cancellation and records the partial filename/error. No framework or model added.

Measured: actual ranker training 16.72s, observed process-tree peak 532,160,512 bytes (~507.5 MiB); cached load 17–22s; test selections ~0.22s; browser-export four photos 0.63s. Gallery DOM construction measured 14.50ms for 12 cards and 6.30ms for two review cards, excluding image decoding/network. Delivery test HTTP state response max 158.7ms. Prior fresh 13-primary scan 556.43s / 5.25 GiB remains the inference measurement. No extrapolation.

Delivery: one existing launcher, CUSTOMER_ACCEPTANCE.md, and `.projects/Customer Demo` (12 genuine analysed files, Practice gallery=4, Album=2; no artificial learning-test preferences). Original M2 project and recovery checkpoints preserved. Functional owner acceptance remains pending; M6 installer, offline external test, redistribution notices/clearance and clean-machine lifecycle/update/uninstall verification wait for that acceptance.
