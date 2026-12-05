# Private runtime and distribution plan

Status: M1 private runtime provisionally accepted; M2 local application implemented and acceptance-tested; acceptance evidence is in DEVELOPMENT_STATUS.md. No customer installer or release clearance exists. Do not run the old native-engine setup scripts.

## Implemented M1 build

Follow-up reconstruction: `m1/rebuild_runtime.ps1` extracted the hash-checked interpreter into fresh `.runtime-rebuild/python`, installed all 102 locked packages from the local uv cache with `--offline --link-mode copy`, and `m1/check_rebuilt_runtime.py` verified matching versions/private imports plus actual Facet photo/person/proposal reads. Evidence: `m1/rebuild-evidence.json`. Models, private ExifTool and Facet source were deliberately reused; installed Python packages were not copied from the working interpreter. This proves fresh interpreter/package reconstruction on this host, not a clean-machine installation or reconstruction of every artifact.

The package installation ran inside restricted execution; application validation needed ordinary execution because the restriction blocks asyncio's loopback socketpair. No global dependencies or network/firewall settings were changed. The additional rebuild directory is test storage, not an increase in the intended shipped application footprint.

Application-owned CPython 3.12.10 Windows embeddable distribution lives in `.runtime/python`, including its interpreter, DLLs and standard library. This is **not a venv**. Its `_pth` permits only private packages plus this checkout's Facet and adapter source. CPU torch 2.15.0 and torchvision 0.29.2, and 100 other distributions, are version-pinned in `m1/requirements.lock.txt`. Runtime does not invoke uv, system Python, Git or Node. uv is a provisioning tool only.

`m1/provision.ps1` checks the interpreter/archive hashes and installs the locked packages. Portable ExifTool 13.64 includes its own Perl runtime; it lives under `.runtime/exiftool`. Only child process PATH is replaced with private runtime and Windows directories. User/system PATH and existing Python installations are not modified.

Rebuild from this pinned checkout, in order:

1. Run `powershell -ExecutionPolicy Bypass -File m1/provision.ps1` (online; an existing uv build tool is required).
2. Run `.runtime/python/python.exe m1/provision_models.py` (online; pinned commercial model revisions).
3. Run `.runtime/python/python.exe m1/provision_fixtures.py` (online only if the two source images are absent).
4. Run `.runtime/python/python.exe -u m1/run_proof.py --offline --cancel-first --project m1-offline`.

The flags on this single PowerShell invocation do not change the machine's execution-policy setting. Do not run two proof jobs against the same project simultaneously. Models and caches are private; each proof project has its own config, credentials, database and logs. Exact versions, package notice locations and native archive hashes are in `m1/runtime-inventory.json`; model file hashes are in `m1/models-manifest.json`.

`Verify M1.cmd` is the owner-facing verification entry point. It reads saved analysis, checks a genuine proposal, restarts and checks persistence. A clean-machine installer, signed binaries, package wheel hashes and comprehensive native redistribution notices remain M6 work; interpreter independence on this machine is not a claim that every Windows machine has been tested.

## Historical environment at M0 (preserved)

- `.venv` uses Python 3.13.5 with `include-system-site-packages = false`.
- Installed Python distributions: pillow 13.0.0, psutil 7.2.2, numpy 2.5.5, opencv-python-headless 5.1.0.95. Package imports resolve inside `.venv`.
- `pyvenv.cfg` points to `C:\Users\Taaha Zaidi\AppData\Roaming\uv\python\cpython-3.13.5-windows-x86_64-none`. The environment is isolated but **not a self-contained runtime**.
- FastAPI, uvicorn, torch, rawpy, hdbscan and OR-Tools are absent. The root requirements file describes only the legacy prototype, not a complete Facet environment.
- `.venv/toolchains`, `.venv/native-build` and `.venv/models/culling` are abandoned-integration development artifacts. The CLI binary exists; the scanner helper does not. Retain until archive/removal is approved; never ship compilers or caches as customer dependencies.
- `.venv/models/faces` contains previously downloaded identity weights. Presence/checksum validation is not a substitute for a distribution rights review.
- `.uv-cache` is project-local download storage. `.workbench` is legacy JSON/cache state under the workspace; this is not the approved project-vault layout.

## M1 private-runtime proof

1. Audit the pinned Facet non-restricted requirements and locks before choosing a compatible Python/CPU runtime. Do not install `requirements.restricted.txt` or reuse a mismatched default research configuration.
2. Resolve one private OpenCV distribution. The prototype's headless package and Facet's declared opencv-python share the `cv2` namespace; do not layer conflicting distributions blindly. Check PyTorch/native wheel compatibility as well.
3. Use an application-owned interpreter/package directory, not a venv that assumes customer Python. All build/download caches, model homes and temporary files have explicit managed locations. Record interpreter/native-library redistribution notices.
4. Configure commercial policy at launch, with unknown components disallowed, and a private models directory. Provision and verify chosen models before an offline trial; do not let first inference silently download missing artifacts.
5. Give the engine a temporary project-specific DB/config/cache. `db/connection.py` uses `DB_PATH`; other paths and subprocess inheritance must also be verified. Avoid hidden writes to program files or the user's unrelated home/config directories.
6. Launch the existing viewer in production mode with an explicit loopback bind. `facet/viewer.py` defaults to **0.0.0.0**, so its defaults are unacceptable for our desktop host. Verify authentication, editing authorization, origins/tokens and shutdown; do not assume loopback alone secures the API.
7. Evaluate Facet's existing static Angular build as the UI substrate. Node is a development build tool only; do not require it on customer machines. Select a lightweight desktop host only after this feasibility check.

## Distribution target

Directory-based private runtime + dependencies/native libraries + compiled frontend + licensed model pack, installed by a normal installer. Projects and caches stay separate from program files; standard-user operation, offline inference, no PATH or global-package changes, no customer Docker/Git/Node/Python, no lingering services. Keep an artifact/version/checksum/license manifest and retain attribution. Do not force a single executable.

Facet's `docs/INSTALLATION.md`, `macos/` bootstrap/lock tooling and existing installation scripts provide references, not proof of a compliant Windows package. Do not reuse scripts that modify global environments or download components during normal offline use without adaptation and verification.

## Release gates

- Clean-machine launch without external Python, compiler or developer utilities.
- Launch/analyze/reopen/export/exit with network disabled after provisioning.
- Actual RAW/ExifTool/native dependency resolution and permitted model capabilities reported.
- No modifications to originals, global packages, system PATH or other application settings.
- Project migrations/backups, interruption recovery, log/cache boundaries and service cleanup tested.
- Complete notices and artifact-specific commercial/redistribution clearance.

Package size, RAM requirements, CPU-only responsiveness, GPU options, native-library support and code-signing/installer choice remain unverified. Do not promise that “lightweight UI” means a small ML runtime.

## Recovery of the audit checkpoint

Root commit `fc3b540` preserves legacy tracked source. The backup ZIP and manifest additionally preserve `.workbench` state. Upstream `facet-head.bundle` and `pelli-head.bundle` contain their HEAD histories. Validate bundles with `git bundle verify`; recover into a new directory/checkout, never reset or overwrite the working project without approval. Installed toolchains/caches can be reconstructed and are deliberately excluded from the ZIP.

## M2 launcher

Double-click `Launch Photography Studio.cmd`; it invokes `.runtime/python/python.exe studio/main.py`. No new packages or global settings are required. See `studio/README.md` for the complete user workflow. The page runs on a random loopback port with a per-launch secret; the engine remains separately authenticated. The launcher console is the application process; use Save & exit to stop it and its engine tree. Closing only the browser tab is not a shutdown command.

Project folders contain `project.sqlite`, a separate `engine/` database/config/cache and a project lock. Do not copy a live project database as a backup; close the application first. The earlier prototype launcher is preserved but is not the M2 entry point.

## M3 private dependencies and backups
After M1 private interpreter/model provisioning, use build-only uv to install `studio/requirements.lock.txt` into `.runtime/python/python.exe`, with cache `.provision-cache/uv`, `--constraint m1/requirements.lock.txt`, `--extra-index-url https://download.pytorch.org/whl/cpu` and `--index-strategy unsafe-best-match`. Seven distributions are added; the 102 M1 versions are unchanged. Added notices are recorded in `studio/solver-inventory.json`. This is private provisioning, not a completed installer.

M3 creates SQLite online backups before consequential changes. Restore through the app into a new empty folder; current engine analysis is reused. Close the app before making a whole-project archival copy.

## Internal RTX 3050 runtime

The launcher remains on the private embedded CPU interpreter. Only the analysis host uses the private CUDA interpreter when the local verification marker exists. To select CPU explicitly, set STUDIO_ENGINE_DEVICE=cpu in the launcher process environment.

To reproduce the tested GPU overlay, copy the embedded interpreter's top-level runtime files from .runtime/python into .runtime/gpu, retaining the originals. In the GPU interpreter's python312._pth, use python312.zip, ., Lib/site-packages, ../python/Lib/site-packages, ../../facet, ../../m1 and import site on separate lines, in that order. Use the private provisioning uv with pip install --target .runtime/gpu/Lib/site-packages --no-deps --index-url https://download.pytorch.org/whl/cu130 against the private interpreter. Pin torch==2.14.1+cu130 and torchvision==0.29.1+cu130. The existing private CPU packages supply common dependencies.

Verify the GPU interpreter can allocate and compute a tensor on CUDA and run the normal commercial-mode analysis with STUDIO_ENGINE_DEVICE=cuda before creating .runtime/gpu/verified-local.txt. This marker applies only to the tested installation. No driver installation is part of this procedure. The overlay is an internal development runtime and has no redistribution clearance.
