#Requires -Version 7
# Compila ed esegue il banco di prova del modello di volo (DCS non si apre, ma i suoi file servono: DCS_DIR). Le prove girano insieme, ognuna col suo registro in obj; -Only sceglie quali.
param([string]$Variant = "D", [string]$Dll = "$PSScriptRoot\..\mod\OV-10D\bin\OV10D_FM.dll", [string[]]$Only = @())
$def = if ($Variant -eq "A") { "/DOV10_VARIANT_A" } else { "" }
$vswhere = "${env:ProgramFiles(x86)}\Microsoft Visual Studio\Installer\vswhere.exe"
$vs = & $vswhere -latest -products * -property installationPath
if (-not $vs) { "Non trovo Visual Studio Build Tools con il compilatore C++ (vedi docs/COMPILARE.md)."; exit 1 }
$vcvars = Join-Path $vs "VC\Auxiliary\Build\vcvars64.bat"
$obj = Join-Path $PSScriptRoot $(if ($Variant -eq "A") { "obj\A" } else { "obj" })      # D e A possono girare insieme
New-Item -ItemType Directory -Force $obj | Out-Null
$root = $PSScriptRoot
$mod = "$root\..\mod\OV-10D"
python -X utf8 "$root\test\tunable.py" "$obj\core_t.h"      # copia del nucleo a costanti modificabili
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
$tests = @(
    @{ n = "bench" }, @{ n = "lights" }, @{ n = "gear"; a = $mod }      # gear legge Suspension.lua, OV-10D.lua, entry.lua
    @{ n = "systems" }, @{ n = "engine" }, @{ n = "cabin" }, @{ n = "flight"; a = $mod }   # flight: pilota simulato
    @{ n = "comandi" }                                                  # modi propri, trim, sforzi, rollio, energia, simmetria, passo di tempo
    @{ n = "estremi" }                                                  # tutto l'angolo giro, viti, campanata, rovescio, picchiate
    @{ n = "aria" }                                                     # raffiche distribuite e variometro
    @{ n = "suolo"; a = $mod }, @{ n = "propulsione" }                  # corse, ponte, vento, effetto suolo, urti; motori ed eliche a tappeto
)
if ($Variant -ne "A") { $tests += @{ n = "yov10" } }                    # l'aereo di prova della NASA con le stesse costanti
if (Test-Path $Dll) { $tests += @{ n = "dll" }, @{ n = "cold" }, @{ n = "opzioni" } }     # la DLL compilata, caricata senza DCS con un abitacolo finto
$Only = @($Only -split ",")           # da riga di comando arriva "bench,flight" in un pezzo solo
if ($Only[0]) { $tests = $tests | Where-Object { $_.n -in $Only } }
if ($tests | Where-Object { $_.n -in "dll", "cold", "opzioni" }) {
    New-Item -ItemType Directory -Force "$obj\fake" | Out-Null
    cmd /c "`"$vcvars`" >nul 2>nul && cl /nologo /std:c++17 /O2 /EHsc /LD /Fo`"$obj\fake\\`" `"$root\test\fake_cockpit.cpp`" /link /OUT:`"$root\obj\CockpitBase.dll`" /IMPLIB:`"$obj\fake\CockpitBase.lib`"" | Out-Null
}
$res = $tests | ForEach-Object -ThrottleLimit 10 -Parallel {
    $t = $_; $obj = $using:obj; $root = $using:root; $log = "$obj\$($t.n).log"; $Dll = $using:Dll; $code = 0
    if ($t.n -eq "dll") { python "$root\test\dll.py" $Dll *> $log; $code = $LASTEXITCODE }
    elseif ($t.n -eq "cold") { python -X utf8 "$root\test\cold_start.py" $Dll *> $log; $code = $LASTEXITCODE }      # i dispositivi Lua veri insieme alla DLL vera
    elseif ($t.n -eq "opzioni") {                          # le opzioni che nascono spente si provano su una DLL a parte, in obj
        & "$root\build.ps1" -Variant $using:Variant -Define "/DOV10_FFB=1 /DOV10_OVERSTRESS=1 /DOV10_GUST_FIELD=2" -Out "$obj\opzioni.dll" | Out-Null
        python "$root\test\dll.py" "$obj\opzioni.dll" --opzioni *> $log; $code = $LASTEXITCODE
    } else {
        $d = "$obj\o_$($t.n)"; New-Item -ItemType Directory -Force $d | Out-Null
        cmd /c "`"$($using:vcvars)`" >nul 2>nul && cl /nologo $($using:def) /std:c++17 /O2 /W3 /EHsc /D_CRT_SECURE_NO_WARNINGS /I`"$obj`" /Fo`"$d\\`" /Fe`"$obj\$($t.n).exe`" `"$root\test\$($t.n).cpp`"" *> $log
        $code = $LASTEXITCODE
        if ($code -eq 0) { if ($t.a) { & "$obj\$($t.n).exe" $t.a *>> $log } else { & "$obj\$($t.n).exe" *>> $log }; $code = $LASTEXITCODE }
    }
    [pscustomobject]@{ prova = $t.n; codice = $code; log = $log }
}
foreach ($r in $res) { "######## $($r.prova)  (codice $($r.codice))"; Get-Content $r.log }
"######## RIEPILOGO $Variant"; $res | Sort-Object prova | ForEach-Object { "{0,-10} {1}" -f $_.prova, $(if ($_.codice) { "FUORI ($($_.codice))" } else { "ok" }) }
exit ($res.codice | Measure-Object -Maximum).Maximum
