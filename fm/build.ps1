# Compila il modello di volo esterno (EFM) dell'OV-10 (variante D di base; -Variant A per l'OV-10A).
# Richiede: Visual Studio Build Tools (C++) e DCS World installato (per le intestazioni dell'API, che non copiamo nel repo).
param(
    [string]$Dcs = $(if ($env:DCS_DIR) { $env:DCS_DIR } else { "F:\DCS World OpenBeta" }),      # cartella di DCS World: variabile DCS_DIR, se c'e'
    [string]$Variant = "D",      # "A" compila l'OV-10A (T76-G-10/12, 715 shp)
    [switch]$Release,            # versione pubblica: spegne tutta la diagnosi (OV10_DEBUG=0)
    [string]$Define = "",        # definizioni in piu' per le prove, es. "/DOV10_FFB=1"
    [string]$Out = "$PSScriptRoot\..\mod\OV-10D\bin\OV10D_FM.dll"
)
if (-not (Test-Path "$Dcs\API\include")) { "Non trovo DCS World in $Dcs (serve la cartella API\include): imposta la variabile d'ambiente DCS_DIR o usa -Dcs."; exit 1 }
$vswhere = "${env:ProgramFiles(x86)}\Microsoft Visual Studio\Installer\vswhere.exe"
$vs = & $vswhere -latest -products * -property installationPath
if (-not $vs) { "Non trovo Visual Studio Build Tools con il compilatore C++ (vedi docs/COMPILARE.md)."; exit 1 }
$vcvars = Join-Path $vs "VC\Auxiliary\Build\vcvars64.bat"
$obj = Join-Path $PSScriptRoot ("obj\o_" + [IO.Path]::GetFileNameWithoutExtension($Out) + $Variant)
New-Item -ItemType Directory -Force $obj | Out-Null
New-Item -ItemType Directory -Force (Split-Path $Out) | Out-Null
$src = (Get-ChildItem "$PSScriptRoot\src\*.cpp" | ForEach-Object { '"' + $_.FullName + '"' }) -join " "
$def = if ($Variant -eq "A") { "/DOV10_VARIANT_A" } else { "" }
if ($Release) { $def += " /DOV10_DEBUG=0" }
$def += " $Define /D_CRT_SECURE_NO_WARNINGS"
$cl = "cl /nologo $def /std:c++17 /O2 /W3 /EHsc /MT /LD /I `"$Dcs\API\include`" /Fo`"$obj\\`" $src /link /OUT:`"$Out`" /IMPLIB:`"$obj\OV10D_FM.lib`""
cmd /c "`"$vcvars`" >nul 2>nul && $cl"
exit $LASTEXITCODE
