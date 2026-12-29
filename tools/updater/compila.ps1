# Compila OV-10D_Updater.exe. Serve solo Go (https://go.dev), nella versione scritta in go.mod: con quella, chiunque ottiene lo stesso file, byte per byte.
#   pwsh -File tools/updater/compila.ps1 [-Out file.exe]
param([string]$Out = "$PSScriptRoot\OV-10D_Updater.exe", [string]$Go = $(if ($env:OV10_GO) { $env:OV10_GO } else { 'go' }))
$ErrorActionPreference = 'Stop'
$Out = [IO.Path]::GetFullPath($Out)
$env:GOTOOLCHAIN = 'auto'; $env:CGO_ENABLED = '0'; $env:GOOS = 'windows'; $env:GOARCH = 'amd64'; $env:GOAMD64 = 'v1'; $env:GOFLAGS = ''; $env:GOWORK = 'off'
Push-Location $PSScriptRoot
try {
    & $Go vet '-unsafeptr=false' . ; if ($LASTEXITCODE) { exit $LASTEXITCODE }
    & $Go build -trimpath -buildvcs=false -ldflags '-H windowsgui -buildid=' -o $Out . ; if ($LASTEXITCODE) { exit $LASTEXITCODE }
} finally { Pop-Location }
"{0}  {1}" -f (Get-FileHash $Out).Hash.ToLower(), $Out
