$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
Set-Location $root
$cache = Join-Path $root '.provision-cache'
$runtime = Join-Path $root '.runtime/python'
New-Item -ItemType Directory -Force $cache, $runtime | Out-Null
$archive = Join-Path $cache 'python-3.12.10-embed-amd64.zip'
$expected = '4ACBED6DD1C744B0376E3B1CF57CE906F9DC9E95E68824584C8099A63025A3C3'
if (!(Test-Path $archive)) {
    Invoke-WebRequest 'https://www.python.org/ftp/python/3.12.10/python-3.12.10-embed-amd64.zip' -OutFile $archive
}
if ((Get-FileHash $archive).Hash -ne $expected) { throw 'Interpreter archive checksum mismatch' }
if (!(Test-Path "$runtime/python.exe")) { Expand-Archive $archive $runtime }
# Explicit, relative search paths: neither system Python nor user site-packages.
Set-Content "$runtime/python312._pth" "python312.zip`n.`nLib/site-packages`n../../facet`n../../m1`nimport site"
$uv = Join-Path $env:USERPROFILE '.local/bin/uv.exe'
if (!(Test-Path $uv)) { throw 'Provisioning requires uv (build tool only); the provisioned application does not.' }
& $uv pip install --python "$runtime/python.exe" --cache-dir "$cache/uv" -r m1/requirements.lock.txt --extra-index-url https://download.pytorch.org/whl/cpu --index-strategy unsafe-best-match
if ($LASTEXITCODE) { throw 'Facet dependencies could not be resolved; see console error' }
$exifArchive = Join-Path $cache 'exiftool-portable.zip'
if (!(Test-Path $exifArchive)) {
    Invoke-WebRequest 'https://oliverbetz.de/cms/files/Artikel/ExifTool-for-Windows/exiftool-13.64_64.zip' -OutFile $exifArchive
}
if ((Get-FileHash $exifArchive).Hash -ne '2E958AB143CF9F4A1AF660CBFDEAC90A7D61C588804B92B8C98283C1E5CEB438') { throw 'ExifTool checksum mismatch' }
if (!(Test-Path '.runtime/exiftool/ExifTool.exe')) {
    & "$runtime/python.exe" -c "import zipfile; zipfile.ZipFile('.provision-cache/exiftool-portable.zip').extractall('.runtime/exiftool')"
    if ($LASTEXITCODE) { throw 'ExifTool extraction failed' }
}
