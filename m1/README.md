# M1 runtime proof

M1 was reopened after the initial integration proof. Fresh cached reconstruction now passes (`rebuild-evidence.json`); stronger network isolation and partial-resumption checks have separate evidence. The earlier acceptance summary is historical proof of its stated checks, not unconditional milestone completion. Read DEVELOPMENT_STATUS.md for the current gate.

`Verify M1 Disconnected.cmd` is an unexecuted manual offline test: disconnect external networking yourself, keep Windows loopback available, then run it. It uses a separate two-photo project and refuses to overwrite an existing proof DB. It makes no network-setting changes. The restricted tool environment cannot substitute for this test because it also blocks the loopback sockets needed by the application.

This directory hosts the unchanged, pinned Facet application through its API. It is not a new customer interface or a replacement intelligence pipeline. Do not use the historical prototype launcher to verify M1.

- `provision.ps1`: hash-checked Python 3.12.10 Windows embeddable runtime and exact package lock. uv is needed only by the provisioner, not the running application.
- `provision_models.py`: upstream commercial models in private storage, with model revisions and SHA-256 evidence.
- `adapter.py`: project-local configuration/database, commercial policy, loopback host, authentication and Windows process ownership.
- `server.py`: existing Facet ASGI application with a mandatory authentication boundary for anonymous upstream read routes.
- `run_proof.py`: actual API scan/cancel/read/restart checks; failures remain visible in JSON evidence.
- `sitecustomize.py`: optional Python socket denial for offline verification. This is not an OS firewall and cannot block arbitrary native DLL networking.

Run commands from the repository root with `.runtime/python/python.exe`; no activation or system Python is needed. `Verify M1.cmd` reads existing results and verifies reopening; it does not provision models or populate an empty database.

Runtime files live in `.runtime`, build cache in `.provision-cache`, initial fixtures/results in `.projects/m1-proof`, and the fresh offline proof in `.projects/m1-offline`. These directories are ignored by Git. Credentials and original photographs must never be committed. Exact runtime independence, analysed results and acceptance limits are recorded in DEVELOPMENT_STATUS.md and `acceptance-summary.json`.

Double-click `Verify M1.cmd` in the project root. It should print PASS, eight analysed photos, two people and two similarity groups, then list the two proposed group keepers. The two ungrouped source PNGs are outside that group-only proposal. The launcher exits its services before waiting for a key. It does not require environment activation, Node, Git or installed Python.

The fresh offline analysis took 1007.7 seconds on this memory-constrained CPU run; read-only verification avoids repeating inference. This is not yet a fast, finished customer product. See BUILD.md to reconstruct the private runtime and TESTING.md for physical-offline, clean-machine and accuracy limitations.

The photo fixture consists of two real source photographs plus six explicitly labelled JPEG brightness variations with constructed timestamps. It tests integration, not identity accuracy, photographic taste, genuine burst detection accuracy or professional-shoot throughput.

The native Angular frontend source is present but no compiled `facet/client/dist` exists. API hosting works without Node. Building and choosing the customer frontend remains outside M1; no UI was redesigned.
