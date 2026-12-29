# Banco dell'immagine FLIR (test/bench.cpp): non apre DCS, usa solo le sue librerie.
param([string]$Dcs = $(if ($env:DCS_DIR) { $env:DCS_DIR } else { "F:\DCS World OpenBeta" }))
if (-not (Test-Path "$Dcs\API\include")) { "Non trovo DCS World in $Dcs (serve la cartella API\include): imposta la variabile d'ambiente DCS_DIR o usa -Dcs."; exit 1 }
$vs = & "${env:ProgramFiles(x86)}\Microsoft Visual Studio\Installer\vswhere.exe" -latest -products * -property installationPath
if (-not $vs) { "Non trovo Visual Studio Build Tools con il compilatore C++ (vedi docs/COMPILARE.md)."; exit 1 }
$obj = Join-Path $PSScriptRoot "obj"; New-Item -ItemType Directory -Force $obj | Out-Null
cmd /c "`"$vs\VC\Auxiliary\Build\vcvars64.bat`" >nul 2>nul && cl /nologo /std:c++17 /O2 /W3 /EHsc /MD /D_CRT_SECURE_NO_WARNINGS /external:W0 /external:I `"$Dcs\API\include`" /Fo`"$obj\\`" /Fe`"$obj\bench.exe`" `"$PSScriptRoot\test\bench.cpp`""
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
$env:OV10_AV_LOG = "$obj\ov10_av.log"
& "$obj\bench.exe" "$Dcs\bin"; $c = $LASTEXITCODE
Get-Content $env:OV10_AV_LOG -TotalCount 12
exit $c
