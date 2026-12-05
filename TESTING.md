# Testing and verification

Current M1 results: see `m1/acceptance-summary.json` and the M1 section below. The owner verification launcher `Verify M1.cmd` has been executed successfully.

M1 follow-up reopens validation rather than treating that earlier receipt as full milestone completion. Fresh reconstruction is recorded in `m1/rebuild-evidence.json`. `m1/check_partial_resume.py` uses the existing upstream one-photo chunk configuration in a separate project, waits for a real saved result, cancels, restarts and verifies resumption. It does not change the ML pipeline. `--python-offline-only` explicitly does not claim full network isolation.

The native network-denial probe succeeded, but the restricted environment also blocked the loopback socketpair required by asyncio. Startup traces locate the block at `socket.accept` in `_fallback_socketpair`; therefore the application offline test **did not pass** in that environment. See `m1/native-isolation-evidence.json`. `Verify M1 Disconnected.cmd` is prepared for an operator to disconnect external networking while retaining Windows loopback; it checks a native connection failure before running real analysis. This manual launcher has not yet been executed disconnected, so it is not acceptance evidence.

## Evidence from the reconciliation (29 November 2026)

Executed from the workspace with the existing private environment:

```powershell
.venv\Scripts\python.exe -m unittest discover -s tests -v
```

**Result: 17 tests passed; process exit code 0; 11.491 seconds for this run.** This is test duration, not a photographic processing benchmark. Full output: `.checkpoints/2026-11-29-before-reconciliation/test-results.txt`.

Coverage: synthetic EXIF sequence grouping; missing capture metadata; approval retention; native Tk import/preparation/keeper/export-preview flow; JSON validation and traversal rejection; explicit-approved-only export; missing/changed sources; incomplete receipts on cancellation; optional numerical-worker caching/invalidation; corrupt/unsupported inputs; subprocess failure/cancellation; missing engine error; a mocked Pelli command contract.

Additional temporary-fixture characterization, saved in `smoke-results.json` alongside that log:

- ZIP backend: archived exactly one approved generated JPEG; archive contents and unchanged original bytes verified.
- Existing isolated face worker: actual installed detector/recognizer loaded and returned one face from the source checkout's bundled `family-kiss.webp` fixture. No people names/accuracy claim, full Facet application claim, or representative shoot benchmark follows from this.
- Checkpoint ZIP passed integrity checks and per-file SHA-256 verification; both upstream HEAD Git bundles passed `git bundle verify`.

## What is NOT validated

The revised product, full Facet startup/API contracts, all commercial models, named-person matching quality/corrections, coverage selection, independent collections, SQLite recovery, complete undo/redo, RAW companion delivery, standalone installer, network-disabled normal operation, 10,000-photo speed/RAM, or human-time savings. The compiled obsolete native CLI was not exercised on a real shoot during reconciliation. Passing mocked contract tests is not native-engine execution.

Facet's upstream test suite was not run: its runtime/test dependencies are absent. Source inspection and presence of upstream tests are evidence of implementation intent, not successful execution on this machine. No repair or extra dependency installation was performed to make the audit green.

## Rules for future tests

- Test the one approved milestone. Start with observable acceptance criteria in DEVELOPMENT_STATUS.md.
- Use temporary project databases and generated or appropriately licensed fixtures; never a user's live photo catalogue or originals for destructive/failure tests.
- Verify source bytes, actual output files, process exit status, persisted decisions and job receipts. Distinguish mocks, source inspection and real model/runtime tests.
- Cover success, failure, cancellation, restart and cache invalidation where the changed behaviour requires them. Do not hide unsupported analysis behind zeros or fabricated recommendations.
- For engine integration, pin the revision/config/models and test actual auth, pagination, capped/truncated responses and missing data. Do not bypass edition/auth dependencies in tests.
- For collection selection, use small hand-checkable cases: hard keeps/excludes, contradictory requests, overlapping coverage, insufficient candidates, all-null measurements and shared photos across independent collections.
- For packaging, test a clean account without developer tools, loopback-only binding, denied unauthorized requests, offline processing and no child service after exit.
- Synthetic throughput and sample face detection cannot establish real-world selection quality. Record hardware, models, cold/warm cache, decode resolution and scope with any future measurements.

## Independent owner verification

M1 provides `Verify M1.cmd` and a compact acceptance report: fixture count, actual capabilities, restart reuse, originals unchanged and clean exit. Later milestones should provide similarly observable scenarios. The existing `Start Workbench.cmd` runs only the preserved legacy prototype, not the revised product.

## M1 integration verification

The M1 scripts use real Facet processes, models, photographs, database and API responses. They do not replace analysis with mocks. Current execution status and limitations are in DEVELOPMENT_STATUS.md; historical prototype tests above establish only their original scope.

- `m1/run_proof.py --offline --cancel-first --project m1-offline`: separate database, cancel a running scan, start it again, analyse eight fixtures, run upstream incremental face clustering, retrieve scores/ranks/people/groups and a strictness-100 non-applying culling proposal, restart, compare photo responses and check originals/process cleanup.
- `m1/run_proof.py --read-only --offline --project m1-offline`: independently repeat retrieval and restart without inference. Anonymous access and out-of-scope mutations must be denied; listener must be loopback-only.
- `m1/check_lifecycle.py`: start a real server and scan in a separate disposable project, forcibly end the owning host, and verify both descendants exit. This tests application crash cleanup, not recovery from every possible disk/power failure.
- `m1/provision_fixtures.py`: verify original and derived fixture SHA-256 hashes without overwriting existing files.

Evidence: per-project `offline-results.json`, `results.json`, `server.log`, `cli.log`; committed compact evidence under `m1/`. A nonzero process exit or an empty API response does not count as successful inference. The initial empty-database API smoke is superseded by populated-record tests. An initial run lacked ExifTool and used upstream fallback metadata readers; the private executable was subsequently provisioned for the fresh offline run. Initial people results were empty until the supported clustering step was invoked.

Offline verification combines upstream cache-only flags and a Python socket audit hook that demonstrably rejects external DNS/connect calls. Loopback remains permitted. This exercises fresh inference without Python-network access; it is **not** an OS-wide network disconnection test and does not prove arbitrary native DLLs cannot connect. Physically disconnected, clean-machine validation remains a release test.

The corpus contains two real source photos plus six disclosed brightness variants with constructed EXIF times. There is no representative wedding/event/RAW collection, identity-accuracy study or 10,000-photo benchmark. Personal taste is untrained, and group-only proposals do not decide ungrouped photos or implement the future collection optimizer. The initial proof cancelled during initialization; the follow-up also cancelled after a real saved chunk and verified only the remaining photo was scored. Incremental resume means starting another upstream scan against saved state, not resuming a neural-network instruction halfway through execution. Every possible interruption boundary is not tested.


## M2 verification

` .runtime/python/python.exe studio/test_studio.py ` tests application constraints, project locking, persistence and export integrity using deliberately non-photographic unit fixtures. These are not evidence of successful inference.

` .runtime/python/python.exe studio/check_integration.py ` starts the real local application, creates a new project, imports the existing eight photographic fixtures, executes actual commercial analysis, selects/reviews/overrides/exports, reopens and checks process cleanup. Requires local loopback access; use ordinary Windows execution, not the restricted runner which blocks asyncio. Receipts are saved under `.projects/m2-acceptance-*/results.json`.

Options: `--project <existing-project> --cached` tests saved real analysis without repeating inference. `--source <photo-folder>` imports another actual source. `--cancel-first` exercises application cancellation before the complete resumed scan. Four additional photographic subjects and their upstream URLs/hashes are recorded in `studio/fixture-sources.json`; this is broader integration coverage, not a representative professional shoot or speed benchmark.

M1's stronger disconnected test remains pending external verification, not passed and not retried during M2.

### Executed M2 results — 30 November 2026

- `studio/test_studio.py`: **4 tests passed**, exit 0; latest run 1.380 seconds. Covers manual constraints, ungrouped inclusion, truncated-plan refusal, persistence, safe export, changed sources, exclusive project lock and selection invalidation.
- Initial fresh eight-photo HTTP journey: functional checks passed; immediate process-cleanup assertion failed. Diagnosis: Windows child teardown completed just after parent exit. Failed receipt preserved.
- Expanded run: `studio/check_integration.py --project .projects/m2-acceptance-1796055054962104500/project --source .projects/m2-additional-photos --cancel-first`: **15 checks passed**, exit 0. Twelve genuine records, two people, two proposals; only four newly imported photos required inference. Evidence: `.projects/m2-acceptance-1796055625176981700/results.json` and `studio/acceptance-evidence.json`.
- Real training invocation reported insufficient comparisons (2 < 30). This validates honest gating, not personalised ranking accuracy.
- Actual launcher/browser walkthrough: open, saved-analysis retrieval, full preview, related three-shot filter, manual keeper change, export four copies, Save & exit. Export hashes checked independently; launcher exited 0. Final short HTTP smoke passed for action status, rejection of cancellation when idle, saved-project opening and shutdown after the control fix.
- `compileall` and `git diff --check` passed. Upstream Facet checkout stayed clean. No GPU, physical disconnection, RAW companion or professional-scale acceptance claim.

## M3 executed tests (1 December 2026)
- `.runtime/python/python.exe -m unittest discover -s studio -p 'test_*.py'`: 11 passed, including unreadable-primary exclusion, independent collections, overlap/conflicts, review, undo/reopen, paired export and backup restore. Logic fixtures do not prove inference.
- `studio/check_m3.py --project <saved-project>`: 16 genuine cached workflow checks passed; fresh inference evidence is separately retained. Cached mode never claims fresh inference.
- `studio/check_professional.py <saved-project> --cached`: camera-clock/reversal and backup checks passed before an upstream relink refusal; receipt is retained as failed, not rewritten.
- `studio/check_recovery_resume.py`: five actual recovery checks passed after the exact SQLite-statistics compatibility correction. This one-shot test expects its recorded pending journal; do not rerun on unrelated projects.
- JavaScript `node --check` passed for workflow.js and the extracted inline script (build-time syntax tool only).
- Private ExifTool read exported XMP Label=Selected and Subject. Native ExifTool required unrestricted process execution in this test environment; the restricted runner's DLL launch error is not evidence of corrupt metadata.
- Browser UI automation could not attach its webview; no visible customer journey pass is claimed.

Fresh small-set scan: 556.43 seconds, observed peak 5.25 GiB. Additional RAW scan: 476.02 seconds, observed peak 4,876,468,224 bytes; one Nikon analysed and one corrupt Canon refused. No 10,000-photo extrapolation. Failed receipts and original files remain preserved.

Crash/reopen acceptance also passed all three checks (`.projects/m3-crash-1796106819683476000/results.json`): abruptly terminated app-owned host leaves no engine children, all collection/photo/requirement/pair state survives reopening, and normal shutdown exits successfully.

## M3–M5 completion verification
New integrated tests: `studio/check_learning.py` passes five checks using actual engine scores and 66 declared controlled test preferences in a separate copy; `studio/check_delivery.py` passes six real-photo cancellation/retry/hash/shutdown checks. Browser walkthrough now succeeded, superseding the earlier webview attachment failure. Actual UI observations and bounded performance are recorded in DEVELOPMENT_STATUS.md and `studio/m345-evidence.json`. Browser checks are engineering verification, not owner acceptance. Follow CUSTOMER_ACCEPTANCE.md for the latter.
