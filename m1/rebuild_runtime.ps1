$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
Set-Location $root
$target = Join-Path $root '.runtime-rebuild/python'
if (Test-Path $target) { throw 'Rebuild directory already exists; preserved. Choose a fresh target.' }
$archive = Join-Path $root '.provision-cache/python-3.12.10-embed-amd64.zip'
if ((Get-FileHash $archive).Hash -ne '4ACBED6DD1C744B0376E3B1CF57CE906F9DC9E95E68824584C8099A63025A3C3') { throw 'Interpreter hash mismatch' }
New-Item -ItemType Directory -Force $target | Out-Null
Expand-Archive $archive $target
Set-Content "$target/python312._pth" "python312.zip`n.`nLib/site-packages`n../../facet`n../../m1`nimport site"
$uv = Join-Path $env:USERPROFILE '.local/bin/uv.exe'
& $uv pip install --python "$target/python.exe" --offline --link-mode copy --cache-dir "$root/.provision-cache/uv" -r m1/requirements.lock.txt --extra-index-url https://download.pytorch.org/whl/cpu --index-strategy unsafe-best-match
if ($LASTEXITCODE) { throw 'Fresh offline reconstruction failed; existing runtime untouched' }
& "$target/python.exe" -u m1/check_rebuilt_runtime.py
if ($LASTEXITCODE) { throw 'Rebuilt runtime acceptance failed' }
