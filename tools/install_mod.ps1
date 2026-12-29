# Collega il modulo nella cartella dei mod di DCS (collegamento di cartella: nessuna copia).
# Uso: powershell -ExecutionPolicy Bypass -File tools\install_mod.ps1 [-Remove] [-SavedGames "...\Saved Games\DCS"]
# Senza -SavedGames sceglie fra Saved Games\DCS e Saved Games\DCS.openbeta quella che esiste; se ci sono tutte e due, quella usata per ultima.
param([string]$SavedGames, [switch]$Remove)
if (-not $SavedGames) { $SavedGames = (@('DCS', 'DCS.openbeta') | ForEach-Object { Join-Path $env:USERPROFILE "Saved Games\$_" } | Where-Object { Test-Path $_ } |
        Sort-Object { (Get-Item "$_\Logs\dcs.log" -ErrorAction SilentlyContinue).LastWriteTime } -Descending | Select-Object -First 1) }
if (-not $SavedGames -or -not (Test-Path $SavedGames)) { "Non trovo la cartella di DCS nei salvataggi: avvia DCS una volta, oppure indica la cartella con -SavedGames."; exit 1 }
$link = Join-Path $SavedGames "Mods\aircraft\OV-10D-Open"
$target = (Resolve-Path "$PSScriptRoot\..\mod\OV-10D").Path
if ($Remove) {
    if (Test-Path $link) { (Get-Item $link).Delete(); "Rimosso $link" } else { "Niente da rimuovere" }
    exit 0
}
$prima = Join-Path $SavedGames "Mods\aircraft\OV-10A-Open"          # il nome fino alla 0.2.0: con tutti e due DCS caricherebbe due Bronco
if (Test-Path $prima) { $g = Get-Item $prima; if ($g.LinkType) { $g.Delete(); "Tolto il collegamento vecchio $prima" } else { "ATTENZIONE: togli la cartella vecchia $prima" } }
if (Test-Path $link) { "Esiste gia': $link"; exit 0 }
New-Item -ItemType Directory -Force (Split-Path $link) | Out-Null
New-Item -ItemType Junction -Path $link -Target $target | Out-Null
"Collegato $link -> $target"
