# Photography Studio — internal M3–M5 build

Double-click **Launch Photography Studio.cmd**. Keep the launcher open; use **Save & exit** when finished. Closing only the browser tab does not shut down processing. Processing stays local in the private runtime.

1. Enter an empty project folder and **Create project**, or **Open project** for a saved shoot.
2. Enter your photograph folder and **Import folder**. Originals stay in place.
3. **Analyse photographs**. Completed work saves automatically. Cancel and analyse again to resume. On reopening, **Load saved analysis** retrieves results/previews without inference.
4. Use **Find RAW/JPEG pairs and sidecars**. Paired files count once. Unreadable files remain visible: retry or explicitly Exclude them before generating a selection.
5. Set gallery size and optional minimum people/scene coverage, then **Generate selection**. Impossible requests show an error and preserve decisions.
6. Use **Needs review** and guided retain/exclude/replace controls. Keep/Exclude lock collection-local choices; Automatic releases a lock. Undo/Redo support Ctrl+Z/Ctrl+Shift+Z outside text fields. Every original remains accessible.
7. Create or clone named collections in the sidebar. Each remembers independent requirements and decisions while reusing analysis.
8. Export the active collection outside the source folders. Verified copies, optional RAW companions/sidecars, new XMP/JSON metadata and a receipt describe delivery. Original hashes are checked.
9. **Save & exit**, then reopen to verify saved collections.

Camera filters and capture-time sorting are available. Clock correction changes only catalogue time/burst groups. Moved-file recovery checks original hashes and requires readable old parent folders. Restore older decisions to a separate project through backup controls.

Taste comparisons reuse the engine learner. Actual training and its effect on selections passed with explicitly controlled test preferences; this does not establish your taste or professional accuracy.

## Saved sample
Open `.projects/m3-acceptance-1796102880241066600/project` under this repository, then Load saved analysis. Test galleries and RAW fixtures are available. One corrupt upstream decoder fixture is retained and explicitly excluded. These are internal test files, not a representative professional shoot or cleared commercial sample pack.

## Limits
Local browser interface, not a packaged native installer. The visible sample workflow has been tested; owner usability acceptance is pending. No 10,000-photo benchmark, GPU validation or professional selection-quality claim. Fully disconnected testing and HEIF/native redistribution remain external/release requirements. Internal use only.

For the prepared practice project and expected results, follow `CUSTOMER_ACCEPTANCE.md` in the repository root. Use the primary next-action button after opening a project. Export cancellation leaves an incomplete receipt; retry creates a new delivery folder.
