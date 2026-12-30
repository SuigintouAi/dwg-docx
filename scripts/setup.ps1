# Windows x64, CPython 3.12. No global installs or configuration changes.
[CmdletBinding()]
param([string] $Python = 'python', [switch] $Online)
$ErrorActionPreference='Stop'
$Root = Split-Path -Parent $PSScriptRoot
$HomePath = Join-Path $Root '.venv'
$Exe = Join-Path $HomePath 'Scripts\python.exe'
$Cache = Join-Path $Root '_private\offline'
$Pins = Join-Path $Root 'requirements\baseline.txt'
function Invoke-CheckedPython {
    param([string]$Executable, [string[]]$Arguments)
    & $Executable @Arguments
    if ($LASTEXITCODE -ne 0) { throw "Python failed with exit code $LASTEXITCODE" }
}
$Check = "import sys,struct;sys.exit(0 if sys.platform=='win32' and sys.version_info[:2]==(3,12) and struct.calcsize('P')==8 else 'Requires Windows x64, Python 3.12')"
Invoke-CheckedPython $Python @('-I','-c',$Check)
$Options = @()
if (-not $Online) {
    $Manifest = Join-Path $Cache 'manifest.json'
    if (-not (Test-Path -LiteralPath $Manifest)) {throw 'Local wheels missing. Use -Online for the configured Python index.'}
    $Items = (Get-Content -LiteralPath $Manifest -Raw -Encoding UTF8 | ConvertFrom-Json).PSObject.Properties
    $Names = @()
    foreach ($Item in $Items) {
        if ($Item.Name -notmatch '^[a-zA-Z0-9._-]+\.whl$') { throw 'Invalid wheel name' }
        $Names += $Item.Name
        $Path = Join-Path $Cache $Item.Name
        if ((Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash -ne $Item.Value.sha256) {
            throw "Unexpected local package hash for $($Item.Name)"
        }
    }
    if (@(Get-ChildItem -LiteralPath $Cache -File | Where-Object { $_.Name -notin ($Names + 'manifest.json') }).Count) {
        throw 'Unexpected file in local wheel cache'
    }
    $BuildWheel = Join-Path $Cache 'build\maturin-1.10.2-py3-none-win_amd64.whl'
    if ((Get-FileHash -LiteralPath $BuildWheel -Algorithm SHA256).Hash -ne 'DA777766FD584440DC9FECD30059A94F85E4983F58B09E438AE38EE4B494024C') {
        throw 'Unexpected maturin build wheel'
    }
    $Options = @('--no-index','--find-links',$Cache,'--find-links',(Split-Path -Parent $BuildWheel))
}
if (-not (Get-Command cargo -ErrorAction SilentlyContinue)) {throw 'Building from source requires Rust and Cargo.'}
if (-not (Test-Path -LiteralPath $HomePath)) {
    Invoke-CheckedPython $Python @('-I','-m','venv',$HomePath)
}
if (-not (Test-Path -LiteralPath (Join-Path $HomePath 'pyvenv.cfg'))) {throw 'Unexpected .venv directory'}
Invoke-CheckedPython $Exe @('-I','-c',$Check)
Invoke-CheckedPython $Exe @('-I','-c','import sys; assert sys.prefix!=sys.base_prefix')
$PipArgs = @('-I','-m','pip','--disable-pip-version-check','install') + $Options
Invoke-CheckedPython $Exe ($PipArgs + @('-r',$Pins,'maturin==1.10.2'))
$OldTemp = $env:TEMP
$OldTmp = $env:TMP
$OldOffline = $env:CARGO_NET_OFFLINE
$OldPath = $env:PATH
try {
    if (-not $Online) { $env:CARGO_NET_OFFLINE = 'true' }
    $env:PATH = (Join-Path $HomePath 'Scripts') + ';' + $OldPath
    $BuildTemp = Join-Path $HomePath 'build-temp'
    [void][IO.Directory]::CreateDirectory($BuildTemp)
    $env:TEMP = $BuildTemp
    $env:TMP = $BuildTemp
    Invoke-CheckedPython $Exe ($PipArgs + @('--no-build-isolation','--no-deps','--editable',$Root))
} finally {
    $env:TEMP = $OldTemp
    $env:TMP = $OldTmp
    $env:CARGO_NET_OFFLINE = $OldOffline
    $env:PATH = $OldPath
}
Invoke-CheckedPython $Exe @('-I','-m','pip','--disable-pip-version-check','check')
Invoke-CheckedPython $Exe @('-I','-B','-X','utf8',(Join-Path $PSScriptRoot 'verify.py'))
Write-Output "Ready: $Exe"
