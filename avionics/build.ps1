# Compila OV10_AV.dll: l'immagine vera del FLIR (src/flir_camera.cpp). Separata dal modello di volo, si puo' togliere: la mod resta con la sola simbologia.
# /MD come DCS: la fabbrica passa una std::list fra le due DLL. Nessuna libreria di DCS da collegare: le funzioni si cercano per nome all'avvio.
param([string]$Dcs = $(if ($env:DCS_DIR) { $env:DCS_DIR } else { "F:\DCS World OpenBeta" }), [switch]$Release, [string]$Out = "$PSScriptRoot\..\mod\OV-10D\bin\OV10_AV.dll")
if (-not (Test-Path "$Dcs\API\include")) { "Non trovo DCS World in $Dcs (serve la cartella API\include): imposta la variabile d'ambiente DCS_DIR o usa -Dcs."; exit 1 }
$vs = & "${env:ProgramFiles(x86)}\Microsoft Visual Studio\Installer\vswhere.exe" -latest -products * -property installationPath
if (-not $vs) { "Non trovo Visual Studio Build Tools con il compilatore C++ (vedi docs/COMPILARE.md)."; exit 1 }
$obj = Join-Path $PSScriptRoot "obj"
New-Item -ItemType Directory -Force $obj | Out-Null
$def = if ($Release) { "/DOV10_DEBUG=0" } else { "" }
$cl = "cl /nologo /std:c++17 /O2 /W4 /EHsc /MD /LD /D_CRT_SECURE_NO_WARNINGS $def /external:W0 /external:I `"$Dcs\API\include`" /Fo`"$obj\\`" `"$PSScriptRoot\src\flir_camera.cpp`" /link /OUT:`"$Out`" /IMPLIB:`"$obj\OV10_AV.lib`""
cmd /c "`"$vs\VC\Auxiliary\Build\vcvars64.bat`" >nul 2>nul && $cl"
exit $LASTEXITCODE
