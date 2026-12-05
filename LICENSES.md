# Licensing and attribution ledger

This is an **incomplete audit ledger**, not release clearance or legal advice. No commercial distribution has been approved by this reconciliation. Verify exact artifacts and their upstream terms before bundling; source-code licenses do not automatically license model weights, training data or sample media.

**M1 follow-up found a concrete packaging blocker:** the installed pillow-heif Windows wheel declares GPLv2 because it bundles x265. Its BSD Python-source label does not describe the wheel. See [the artifact-level follow-up](m1/licensing-followup.md) for this finding, LibRaw/LGPL obligations, missing reverse-geocoder notices and unresolved native codec contents. Commercial model mode does not clear these dependencies for redistribution.

## Current evidence

M1 exact inventory: `m1/runtime-inventory.json` (102 distributions and notice-file locations), `m1/models-manifest.json` (pinned repositories and file hashes), `m1/fixtures-manifest.json` (photographic fixture hashes). These are provenance evidence, not blanket redistribution clearance.

- Interpreter: official CPython 3.12.10 embeddable archive; retain its bundled `LICENSE.txt` and native notices. Archive hash is verified by the provisioner.
- Actually provisioned model cards declare Q-ReAlign Mini Apache-2.0 and CLIP ViT-L-14 LAION-2B MIT. YuNet/SFace artifacts use Facet's commit-pinned URLs and verified SHA-256 hashes; source registry records MIT/Apache-2.0. Preserve upstream notices and model cards. Training-data and identity-use limitations are not resolved by a weight license alone.
- ExifTool 13.64 portable package comes from [its Windows launcher author](https://oliverbetz.de/pages/Artikel/ExifTool-for-Windows). Its bundled README offers Perl Artistic License or GPL terms; launcher author material is CC0. The archive contains `Licenses_Strawberry_Perl.zip` and a GPL license text; preserve these and review the complete native bundle before distribution. No installer was executed.
- The fixtures come from [scikit-image v0.25.2](https://github.com/scikit-image/scikit-image/blob/v0.25.2/skimage/data/_fetchers.py): astronaut is a NASA public-domain image; camera is Lav Varshney's CC0 photograph. Six brightness variations have constructed test timestamps. These are test data, not promotional endorsements or representative shoots.
- No `pyiqa` or InsightFace package is installed in the private runtime. Commercial mode with unclear components forbidden is inherited by server and CLI workers. Restricted/unclear scoring components remain unavailable; optional MediaPipe blendshapes, OFIQ, saliency and VLM tagging are not established by this proof.

Local commercial-mode execution is verified separately from release redistribution. The full native/transitive notice and source-offer review remains mandatory before M6 shipment; do not advertise every installed package as individually cleared merely because installation succeeded.

| Component | Evidence at the local revision | Required action |
|---|---|---|
| Facet source | `facet/LICENSE`: MIT; Nicolas Coevoet; pinned commit in ARCHITECTURE.md | Preserve copyright/license and attribution. Review any differing component licenses and the exact release contents. |
| Facet commercial policy | `facet/licensing.py`; non-restricted and restricted requirement files | Launch in commercial mode; disallow unclear components. Registry is useful enforcement evidence, not independent legal clearance. |
| Legacy prototype Python packages | Four historical versions listed in BUILD.md; separate from the 102-package M1 runtime | Preserved, not shipped as the new runtime. Current root requirements are not the release bill of materials. |
| OR-Tools | Not installed or used yet | If justified by selection requirements, verify the selected release and transitive native licenses before adding it. Do not label it shipped. |
| Private Python/native runtime/desktop host | Not selected for release | Verify interpreter, native libraries, packaging tools, frontend dependencies and model delivery rights. |
| Pelli source/models/build tools | Preserved legacy artifacts only | Excluded from proposed product. Retain their existing notices while preserving the checkout; do not redistribute as part of the new release by accident. |
| Bundled/sample photographs and media | Synthetic local fixtures plus upstream media with separate credits | Check each redistributed asset. Audit smoke use of an existing fixture does not authorize including that photograph in a commercial installer. |

## Source-confirmed commercial-mode differences

The following are declarations/enforcement rules in the pinned Facet registry, not newly performed independent artifact reviews:

- `FACET_LICENSING_MODE=commercial` forces commercial policy. Verify propagation to all child jobs and configuration overrides. Unknown/unclear entries must remain disallowed.
- `pyiqa` is marked non-commercial; its backed TOPIQ/HyperIQA/DBCNN/MUSIQ/CLIPIQA scorers are not available through that package in commercial mode. Q-ReAlign native is the registered alternative for applicable quality scoring.
- Supplementary TOPIQ IAA and LIQE have no permissive replacement registered; do not promise them in this product.
- InsightFace buffalo_l weights are marked non-commercial. The registered commercial identity alternative uses YuNet and SFace; embedding spaces are incompatible. Do not mix existing ArcFace vectors with SFace.
- OFIQ is an optional replacement for a face-quality metric; its Python-wheel availability on Windows is not established and must not be assumed.
- SAMP-Net/U2-Net-P and the legacy CLIP aesthetic head are marked unclear; commercial mode uses alternatives/fallbacks where implemented. The resulting feature set differs from a default unrestricted setup.
- Extended aesthetic-v2.5 is marked unavailable by the upstream policy because of its copyleft terms. This is an upstream product-policy choice, not a general assertion that copyleft software can never be used commercially.

## Release rules

Record component name/version/source, artifact hash, code license, weight license, redistribution rights, obligations, attribution text and unresolved issues. Retain the upstream notices in the installer and an accessible third-party notices view. Do not bypass edition/auth/paid-feature controls. Keep restricted research dependencies out of the release environment. Any uncertain component blocks that component's inclusion until resolved; it must not silently downgrade analysis or be advertised as available.

Commercial configuration must be exercised during M1. Full artifact-level review is still open and is a release gate in M6.

## Owner decision — 30 November 2026
Internal development may continue with the existing runtime. HEIF/native licensing is an unresolved **commercial release** gate, not an M2 implementation blocker. Investigate compatible binaries or remove optional HEIF and restricted codecs before distribution; do not redesign the app for HEIF. Charging is not equivalent to proprietary redistribution rights. No commercial distribution has been authorized.

## M3 solver dependency
OR-Tools 9.15.6755 and six supporting distributions are installed only inside the private runtime, with M1 versions constrained unchanged. Exact versions and installed notice paths are in `studio/solver-inventory.json`; the expanded package lock is `studio/requirements.lock.txt`. OR-Tools declares Apache-2.0; preserve its native notices and review all actual shipped artifacts before release. This does not resolve HEIF or the existing native redistribution gates. Test-only NEF provenance is recorded in `studio/m3-fixtures.json`; fixtures are not approved commercial sample content.
