<# Collaudo automatico dell'OV-10 dentro DCS, senza nessuno alla cloche.
   ./run.ps1 -DryRun                      prepara missione e consegna in una cartella temporanea, controlla tutto, NON tocca Saved Games e NON avvia DCS
   ./run.ps1 -Scenario b_volo             uno scenario;  -Scenario base = a..e di fila (default);  -Scenario tutti = anche i facoltativi
   ./run.ps1 -Scenario c_stallo -Via riga via di riserva: DCS.exe --restarted --mission file.miz.  -Via menu = solo Sim.startMission.  auto = menu, poi riga
   Tocca solo: Scripts\Hooks\ov10_autotest.lua e la cartella ov10_collaudo in Saved Games (tolti nel finally) e le foto nuove con prefisso ov10_collaudo_.
   -SenzaAvvisi (SPENTO di norma) mette per la durata della prova un Config\autoexec.cfg con do_not_emit_modal_warnings; se il file esiste gia' non fa niente.
   ./run.ps1 -Ripulisci                   dopo una prova uccisa di forza: toglie i nostri resti da Saved Games (solo a DCS chiuso) e finisce li'
   Mai scritti dalla prova: MissionScripting.lua, network.vault. Config\options.lua e Tracks\LastMissionTrack.trk li riscrive DCS: se cambiano durante la prova si rimettono com'erano.
   Chiude solo i processi di DCS nati da questo avvio: prima lo chiede al gancio (file "ferma"), poi alla finestra, poi di forza. #>
param([string]$Scenario = 'base', [ValidateSet('auto', 'menu', 'riga')][string]$Via = 'auto', [switch]$DryRun, [switch]$SenzaAvvisi, [switch]$Ripulisci, [int]$AvvioMaxS = 300, [string]$Nome,
    [string]$Dcs = $(if ($env:DCS_DIR) { $env:DCS_DIR } else { 'F:\DCS World OpenBeta' }), [string]$Saved,       # senza -Saved: fra Saved Games\DCS e DCS.openbeta quella che esiste; se ci sono tutte e due, quella usata per ultima
    [string]$Prova)                                             # -Prova: eseguibile finto al posto di DCS.exe, solo per prova_offline.py; vuole anche un -Saved finto
$ErrorActionPreference = 'Stop'
$qui = $PSScriptRoot; $radice = (Resolve-Path (Join-Path $qui '..\..')).Path; $py = (Get-Command python).Source
$exe = if ($Prova) { $Prova } else { Join-Path $Dcs 'bin\DCS.exe' }
$veri = @('DCS', 'DCS.openbeta' | ForEach-Object { Join-Path $env:USERPROFILE "Saved Games\$_" })
if (-not $Saved) {
    $Saved = $veri | Where-Object { Test-Path $_ } | Sort-Object { (Get-Item "$_\Logs\dcs.log" -ErrorAction SilentlyContinue).LastWriteTime } -Descending | Select-Object -First 1
    if (-not $Saved) { throw 'Non trovo la cartella di DCS nei salvataggi: avvia DCS una volta, oppure indica la cartella con -Saved' }
}
if ($Prova -and ($veri | Where-Object { [IO.Path]::GetFullPath($Saved) -eq [IO.Path]::GetFullPath($_) })) { throw '-Prova vuole un -Saved diverso da quello vero' }
$hook = Join-Path $Saved 'Scripts\Hooks\ov10_autotest.lua'; $cons = Join-Path $Saved 'ov10_collaudo'; $auto = Join-Path $Saved 'Config\autoexec.cfg'
$ferma = Join-Path $cons 'ferma'; $tasti = Join-Path $cons 'tasti'; $salva = Join-Path $cons 'salva'; $daSalvare = 'Config\options.lua', 'Tracks\LastMissionTrack.trk'
$firma = '-- messo da OV-10 tools/dcs_test/run.ps1 per una prova: si puo'' cancellare'        # prima riga dell'autoexec.cfg temporaneo: solo quello con la firma si toglie
if ($Nome -and $Nome -notmatch '^[\w-]+$') { throw '-Nome: solo lettere, cifre, _ e -' }
$tutti = @(Get-ChildItem (Join-Path $qui 'scenari') -Filter *.json | Sort-Object Name)
$lista = @(switch ($Scenario) {
    'tutti' { $tutti }
    'base' { $tutti | Where-Object { -not (Get-Content $_.FullName -Raw -Encoding utf8 | ConvertFrom-Json).facoltativo } }
    default { if (Test-Path $Scenario) { Get-Item $Scenario } else { $tutti | Where-Object BaseName -eq $Scenario } }
})
if (-not $lista) { throw "scenario $Scenario non trovato; ci sono: $($tutti.BaseName -join ', ')" }

function Aperti { @(Get-Process DCS, DCS_server, DCS_updater -ErrorAction SilentlyContinue) }
# i processi nati da quello che abbiamo avviato: DCS puo' riavviarsi da solo cambiando numero. Windows riusa i numeri: un processo e' nostro solo se torna anche l'ora di nascita
function Nostri([string]$nomi = 'DCS.exe') {
    $tutto = @(Get-CimInstance Win32_Process | Select-Object ProcessId, ParentProcessId, Name, CreationDate)
    do { $prima = $script:nati.Count
        foreach ($x in $tutto) { $k = [int]$x.ParentProcessId; if ($script:nati.ContainsKey($k) -and -not $script:nati.ContainsKey([int]$x.ProcessId) -and ($Prova -or $x.Name -eq 'DCS.exe') -and $x.CreationDate -ge $script:nati[$k].AddSeconds(-1)) { $script:nati[[int]$x.ProcessId] = $x.CreationDate } }
    } while ($script:nati.Count -ne $prima)
    if ($nomi -ne 'DCS.exe') { return @($tutto | Where-Object { $_.Name -like $nomi -and $script:nati.ContainsKey([int]$_.ParentProcessId) -and $_.CreationDate -ge $script:nati[[int]$_.ParentProcessId] } | ForEach-Object { [int]$_.ProcessId }) }
    @($tutto | Where-Object { $script:nati.ContainsKey([int]$_.ProcessId) -and [math]::Abs(($_.CreationDate - $script:nati[[int]$_.ProcessId]).TotalSeconds) -lt 1 } | ForEach-Object { [int]$_.ProcessId })
}
function Attendi([int]$secondi) { $t0 = Get-Date; while (($v = @(Nostri)) -and ((Get-Date) - $t0).TotalSeconds -lt $secondi) { Start-Sleep 1 }; -not $v }
function Chiudi {                                               # con le buone finche' si puo': ucciso mentre scrive, DCS puo' lasciare a meta' un file dell'utente
    if (-not (Nostri)) { return }
    try { Set-Content $ferma 'run.ps1' -Encoding ascii } catch {}
    if (-not (Attendi 25)) {
        foreach ($id in (Nostri)) { $q = Get-Process -Id $id -ErrorAction SilentlyContinue; if ($q) { [void]$q.CloseMainWindow() } }
        if (-not (Attendi 15)) { foreach ($id in (Nostri)) { Write-Warning "chiudo a forza il processo $id"; Stop-Process -Id $id -Force -ErrorAction SilentlyContinue }; [void](Attendi 10) }
    }
    Remove-Item $ferma -Force -ErrorAction SilentlyContinue
    foreach ($id in (Nostri 'edCef*')) { Stop-Process -Id $id -Force -ErrorAction SilentlyContinue }      # le finestrelle web di DCS, se restano orfane
}
Add-Type -Namespace Ov10 -Name Finestra -MemberDefinition @'
[DllImport("user32.dll")] public static extern bool SetForegroundWindow(System.IntPtr h); [DllImport("user32.dll")] public static extern System.IntPtr GetForegroundWindow();
[DllImport("user32.dll")] public static extern bool ShowWindowAsync(System.IntPtr h, int c); [DllImport("user32.dll")] public static extern bool IsIconic(System.IntPtr h);
[DllImport("user32.dll")] public static extern void keybd_event(byte vk, byte scan, uint f, System.UIntPtr x);
[StructLayout(LayoutKind.Sequential)] public struct Tasto { public uint tipo; public uint vuoto; public ushort vk; public ushort scan; public uint f; public uint ora; public System.UIntPtr x; public ulong coda; }
[DllImport("user32.dll", SetLastError = true)] public static extern uint SendInput(uint n, Tasto[] t, int size);
public static uint Batti(ushort vk, ushort scan, bool su) { var t = new Tasto[1]; t[0].tipo = 1; t[0].vk = vk; t[0].scan = scan; t[0].f = (vk == 0 ? 8u : 0u) | (su ? 2u : 0u); return SendInput(1, t, Marshal.SizeOf(typeof(Tasto))); }
'@ -ErrorAction SilentlyContinue
# Windows lascia passare avanti solo chi ha dato l'ultimo ingresso: si manda un tasto che non esiste (0xE8, "unassigned" nell'elenco dei tasti virtuali di Windows), poi si chiede il primo piano
function PrimoPiano($h) {
    if ([Ov10.Finestra]::GetForegroundWindow() -eq $h) { return $true }
    if ([Ov10.Finestra]::IsIconic($h)) { [void][Ov10.Finestra]::ShowWindowAsync($h, 9) }
    [Ov10.Finestra]::keybd_event(0xE8, 0, 0, [UIntPtr]::Zero); [Ov10.Finestra]::keybd_event(0xE8, 0, 2, [UIntPtr]::Zero)
    [void][Ov10.Finestra]::SetForegroundWindow($h); Start-Sleep -Milliseconds 300; [Ov10.Finestra]::GetForegroundWindow() -eq $h
}
# tasti veri chiesti dal gancio (file "tasti"): pressioni divise da ;  tasti insieme divisi da +  ognuno "tasto virtuale,codice di scansione". Mai verso una finestra che non sia il nostro DCS
function Premi([string]$testo, $h) {
    foreach ($colpo in $testo.Trim() -split ';') {
        if (-not (PrimoPiano $h)) { Write-Warning 'tasti non mandati: DCS non e'' in primo piano'; return }
        # "xN" in fondo = come una mano: gli altri tasti restano giu' e l'ultimo si batte N volte, svelto (70 ms giu', 90 su)
        $volte = 0; if ($colpo -match 'x(\d+)$') { $volte = [int]$Matches[1]; $colpo = $colpo -replace 'x\d+$', '' }
        $k = @($colpo -split '\+' | ForEach-Object { , [byte[]]($_ -split ',') })
        if ($volte) {
            $n = 0; $u = $k[-1]; $altri = @($k | Select-Object -SkipLast 1)
            foreach ($x in $altri) { $n += [Ov10.Finestra]::Batti($x[0], $x[1], $false); Start-Sleep -Milliseconds 150 }
            for ($i = 0; $i -lt $volte; $i++) { $n += [Ov10.Finestra]::Batti($u[0], $u[1], $false); Start-Sleep -Milliseconds 70; $n += [Ov10.Finestra]::Batti($u[0], $u[1], $true); Start-Sleep -Milliseconds 90 }
            foreach ($x in $altri) { $n += [Ov10.Finestra]::Batti($x[0], $x[1], $true) }
            Start-Sleep -Milliseconds 200; continue
        }
        $n = 0; foreach ($x in $k) { $n += [Ov10.Finestra]::Batti($x[0], $x[1], $false); Start-Sleep -Milliseconds 120 }          # tasto virtuale 0 = solo codice di scansione
        Start-Sleep -Milliseconds 250          # come un dito: DCS puo' girare a pochi fotogrammi al secondo
        for ($i = $k.Count - 1; $i -ge 0; $i--) { $n += [Ov10.Finestra]::Batti($k[$i][0], $k[$i][1], $true); Start-Sleep -Milliseconds 80 }
        Start-Sleep -Milliseconds 200
    }
    Write-Host "   tasti premuti: $testo (ultimo: $n eventi accettati da Windows, davanti DCS: $([Ov10.Finestra]::GetForegroundWindow() -eq $h))"
}
# un ripristino che sbaglia non deve fermare gli altri: ogni cosa per conto suo, riprovando finche' DCS molla i file
function Togli($x, [int]$secondi = 20) {
    $t0 = Get-Date
    while (Test-Path $x) { try { Remove-Item $x -Recurse -Force -ErrorAction Stop } catch { if (((Get-Date) - $t0).TotalSeconds -gt $secondi) { Write-Warning "NON TOLTO $x : $($_.Exception.Message)"; return }; Start-Sleep 1 } }
}
function Uguali($a, $b) { (Test-Path $a) -and (Test-Path $b) -and (Get-FileHash $a).Hash -eq (Get-FileHash $b).Hash }
function Conserva($copia, $f) { $d = Join-Path $radice "blender\renders\collaudo\_salvati\$(Get-Date -Format yyyyMMdd_HHmmss)"; New-Item -ItemType Directory -Force $d | Out-Null; Copy-Item $copia $d; Write-Warning "$f e' diverso da prima della prova: la copia di prima e' in $d" }
function TogliAutoexec { if ((Test-Path $auto) -and (Get-Content $auto -TotalCount 1) -eq $firma) { Togli $auto } }

function Prepara($file, $out, [bool]$riga, $dove) {
    New-Item -ItemType Directory -Force $out, $dove | Out-Null
    $a = @('-X', 'utf8', (Join-Path $qui 'build_mission.py'), $file, '--out', $dove, '--uscita', $out, '--scade', ($AvvioMaxS + 600)); if ($riga) { $a += '--riga' }
    & $py @a | ForEach-Object { Write-Host "   $_" }; if ($LASTEXITCODE) { throw "build_mission.py: errore $LASTEXITCODE" }
    Copy-Item $file (Join-Path $out 'scenario.json') -Force
}

function Avvia($file, $out, [bool]$riga) {                      # un avvio di DCS; ritorna lo stato finale letto da stato.txt
    $nome = $file.BaseName; $stato = Join-Path $out 'stato.txt'
    if ($a = Aperti) { throw "c'e' un DCS aperto che non e' nostro, o un aggiornamento in corso ($($a.Name -join ', ')): mi fermo" }      # a ogni avvio: fra uno scenario e l'altro l'utente puo' averlo aperto
    Remove-Item $stato, $ferma -Force -ErrorAction SilentlyContinue
    Prepara $file.FullName $out $riga $cons
    Copy-Item (Join-Path $qui 'ov10_autotest.lua') $hook -Force
    $arg = @('--restarted'); if ($riga) { $arg += '--mission', "`"$(Join-Path $cons "ov10_$nome.miz")`"" }
    $script:nascita = Get-Date
    $amb = (Get-Content (Join-Path $out 'scenario.json') -Raw -Encoding utf8 | ConvertFrom-Json).ambiente                # variabili d'ambiente solo per questo DCS
    foreach ($v in @($amb.PSObject.Properties | Where-Object { $_ })) { Set-Item "env:$($v.Name)" $v.Value }
    $p = Start-Process $exe -ArgumentList $arg -WorkingDirectory (Split-Path $exe) -PassThru
    foreach ($v in @($amb.PSObject.Properties | Where-Object { $_ })) { Remove-Item "env:$($v.Name)" }
    $script:nati = @{ [int]$p.Id = $(try { [datetime]$p.StartTime } catch { $script:nascita }) }
    Write-Host "   avviato $exe $arg (processo $($p.Id))"
    $lim = (Get-Content (Join-Path $out 'scenario.json') -Raw -Encoding utf8 | ConvertFrom-Json).limite_s; if (-not $lim) { $lim = 300 }
    $max = $AvvioMaxS + 2 * $lim + 300; $ultimo = ''; $fermoDa = Get-Date; $avviso = 0; $fineDa = $null; $s = @('nessuno stato')
    try {
        while ($true) {
            Start-Sleep 2; $eta = ((Get-Date) - $script:nascita).TotalSeconds; $vivi = @(Nostri)
            if (Test-Path $stato) { try { $r = (Get-Content $stato -Raw).Trim(); if ($r) { $s = $r -split '\|' } } catch {} }
            if (-not $vivi) { Write-Host "   DCS chiuso dopo $([int]$eta) s, stato: $($s -join ' ')"; break }
            if (Test-Path $tasti) { $q = Get-Content $tasti -Raw; Remove-Item $tasti -Force -ErrorAction SilentlyContinue; foreach ($id in $vivi) { $h = (Get-Process -Id $id -ErrorAction SilentlyContinue).MainWindowHandle; if ($h -and $h -ne 0 -and $q) { Premi $q $h; break } } }
            if ($s[0] -eq 'nessuno stato' -and $eta -gt $AvvioMaxS) { Write-Warning "il gancio non parte entro $AvvioMaxS s"; break }
            if ($eta -gt $max) { Write-Warning "limite totale di $max s"; break }
            if ($s[0] -in 'finito', 'esco', 'missione non caricata') { if (-not $fineDa) { $fineDa = Get-Date } elseif (((Get-Date) - $fineDa).TotalSeconds -gt 60) { Write-Warning 'DCS non si chiude da solo'; break } }
            # in volo guarda il tempo del modello, al menu il battito: senza primo piano DCS in singolo ferma il tempo (visto anche da dcsctl)
            $ora = if ($s[0] -in 'partita', 'in volo') { "$($s[1])" } else { $s -join '|' }
            if ($ora -ne $ultimo) { $ultimo = $ora; $fermoDa = Get-Date }
            elseif ($s[0] -in 'partita', 'in volo', 'gancio attivo' -and ((Get-Date) - $fermoDa).TotalSeconds -gt 15) {
                $fermoDa = Get-Date
                foreach ($id in $vivi) { $h = (Get-Process -Id $id -ErrorAction SilentlyContinue).MainWindowHandle; if ($h -and $h -ne 0) { $su = PrimoPiano $h; if ($avviso++ -lt 5) { Write-Host "   tempo fermo: porto DCS in primo piano, $(if ($su) { 'riuscito' } else { 'NON RIUSCITO' })" } } }
            }
        }
    } finally { Chiudi }
    $s[0]
}

function Raccogli($out) {
    $logs = Join-Path $Saved 'Logs'
    foreach ($f in 'dcs.log', 'debrief.log', 'ov10_fm_debug.log', 'ov10_fm_input.log') {
        $q = Join-Path $logs $f; if ((Test-Path $q) -and (Get-Item $q).LastWriteTime -ge $script:inizio) { Copy-Item $q $out -Force } else { Write-Host "   $f non aggiornato: non copiato" }
    }
    # nome dato a makeScreenShot: dove DCS lo scriva non e' documentato. Col prefisso si spostano, le altre nate durante la prova si copiano e restano dove sono
    $foto = @(Get-ChildItem (Join-Path $Saved 'ScreenShots') -File -Recurse -ErrorAction SilentlyContinue | Where-Object LastWriteTime -ge $script:inizio)
    foreach ($f in $foto) { if ($f.Name -like 'ov10_collaudo_*') { Move-Item $f.FullName $out -Force } else { Copy-Item $f.FullName $out -Force } }
    Write-Host "   foto raccolte: $($foto.Count)"
}

$base = Join-Path $radice 'blender\renders\collaudo'; if ($Nome) { $base = Join-Path $base $Nome }
$aperti = Aperti
if ($Ripulisci) {
    if ($aperti) { throw "DCS e' aperto ($($aperti.Name -join ', ')): chiuderlo prima" }
    # qui non si rimette niente al suo posto: dopo la prova interrotta l'utente puo' aver cambiato le opzioni di sua mano. Se sono diverse si conserva la copia
    foreach ($f in $daSalvare) { $c = Join-Path $salva $f; $o = Join-Path $Saved $f; if ((Test-Path $c) -and -not (Uguali $c $o)) { Conserva $c $o } }
    if ((Test-Path $hook) -and (Get-Content $hook -TotalCount 1) -notlike '-- Gancio di collaudo dell''OV-10*') { Write-Warning "$hook non e' il nostro: lo lascio" } else { Togli $hook }
    Togli $cons; TogliAutoexec
    Write-Host "resti: gancio $(Test-Path $hook), consegna $(Test-Path $cons), autoexec.cfg $(Test-Path $auto)"; exit ([int]((Test-Path $hook) -or (Test-Path $cons)))
}
if ($DryRun) {
    $tmp = Join-Path ([IO.Path]::GetTempPath()) "ov10_collaudo_prova_$PID"
    Write-Host "PROVA A VUOTO: DCS non si avvia e Saved Games non si tocca. Aperti ora: $(if ($aperti) { $aperti.Name -join ', ' } else { 'nessun DCS' })"
    foreach ($c in ('eseguibile', $exe), ('Saved Games', $Saved), ('cartella dei ganci', (Split-Path $hook)), ('modulo installato', (Join-Path $Saved 'Mods\aircraft\OV-10D-Open\entry.lua'))) {
        $e = if (Test-Path $c[1]) { 'ok' } else { 'ERR' }; Write-Host "   $e  $($c[0]): $($c[1])"
    }
    Write-Host "   gancio gia' presente: $(Test-Path $hook); consegna gia' presente: $(Test-Path $cons); autoexec.cfg presente: $(Test-Path $auto)"
    try { foreach ($f in $lista) { Write-Host "-- $($f.BaseName) -> $(Join-Path $base $f.BaseName)"; Prepara $f.FullName (Join-Path $tmp $f.BaseName) ($Via -eq 'riga') (Join-Path $tmp 'consegna')
            $coda = if ($Via -eq 'riga') { " --mission " + (Join-Path $cons "ov10_$($f.BaseName).miz") } else { '' }
            Write-Host "   comando: $exe --restarted$coda" } }
    finally { Remove-Item $tmp -Recurse -Force -ErrorAction SilentlyContinue }
    exit 0
}
if ($aperti) { throw "DCS e' gia' aperto ($($aperti.Name -join ', ')): chiuderlo prima. Non lo chiudo io." }
if (-not (Test-Path $exe)) { throw "manca $exe" }
if (Test-Path $hook) { throw "$hook esiste gia': resto di una prova interrotta? Toglierlo con -Ripulisci" }
if (Test-Path $cons) { throw "$cons esiste gia': resto di una prova interrotta? Toglierlo con -Ripulisci" }
$cartellaHook = Split-Path $hook; $hookNuova = -not (Test-Path $cartellaHook); $esiti = @(); $script:nati = @{}
try {
    New-Item -ItemType Directory -Force $cartellaHook, $cons | Out-Null
    foreach ($f in $daSalvare) { $o = Join-Path $Saved $f; if (Test-Path $o) { $c = Join-Path $salva $f; New-Item -ItemType Directory -Force (Split-Path $c) | Out-Null; Copy-Item $o $c } }
    # dentro ci sono dcs.log e percorsi dell'utente: la cartella dei risultati si esclude da sola da git
    $ris = Join-Path $radice 'blender\renders\collaudo'; New-Item -ItemType Directory -Force $ris | Out-Null; if (-not (Test-Path "$ris\.gitignore")) { Set-Content "$ris\.gitignore" '*' -Encoding ascii }
    if ($SenzaAvvisi) {
        if (Test-Path $auto) { Write-Warning 'autoexec.cfg esiste gia'': lo lascio com''e''' }
        else { New-Item -ItemType Directory -Force (Split-Path $auto) | Out-Null; Set-Content $auto $firma, 'do_not_emit_modal_warnings = true' -Encoding ascii; Write-Host 'autoexec.cfg temporaneo messo: si toglie alla fine' }
    }
    foreach ($f in $lista) {
        $out = Join-Path $base $f.BaseName; Write-Host "== $($f.BaseName) -> $out"
        New-Item -ItemType Directory -Force $out | Out-Null
        # si butta solo quello che ha scritto una prova precedente in questa cartella
        Get-ChildItem $out -File | Where-Object { $_.Name -in 'eventi.txt', 'telemetria.csv', 'elica.csv', 'stato.txt', 'rapporto.txt', 'effetti.txt', 'effetti.csv', 'armi_dichiarate.txt', 'scenario.json', 'dcs.log', 'debrief.log', 'ov10_fm_debug.log', 'ov10_fm_input.log' -or $_.Name -like 'ov10_collaudo_*' -or $_.Name -like 'Screen_*' } | Remove-Item
        $script:inizio = Get-Date
        $r = Avvia $f $out ($Via -eq 'riga')
        if ($Via -eq 'auto' -and $r -in 'missione non caricata', 'gancio attivo') { Write-Warning "dal menu non parte ($r): via di riserva, --mission"; $r = Avvia $f $out $true }
        Raccogli $out
        & $py -X utf8 (Join-Path $qui 'report.py') $out | Out-Host; $esiti += [pscustomobject]@{ Scenario = $f.BaseName; Stato = $r; Rapporto = $LASTEXITCODE }
        if ($r -notin 'finito', 'esco') { Write-Warning "prova interrotta ($r): non passo agli altri scenari"; break }
    }
} finally {
    $rimessi = @(); $vivo = (Nostri) -or (Aperti); if ($vivo) { Write-Warning 'c''e'' ancora un DCS aperto: i file che ha cambiato non si rimettono, le copie si conservano' }
    foreach ($f in $daSalvare) {
        $c = Join-Path $salva $f; $o = Join-Path $Saved $f; if (-not (Test-Path $c) -or (Uguali $c $o)) { continue }
        try { if ($vivo) { throw 'DCS aperto' }; Copy-Item $c $o -Force -ErrorAction Stop; $rimessi += $f } catch { try { Conserva $c $o } catch { Write-Warning "$_" } }
    }
    Togli $hook; Togli $cons; TogliAutoexec
    if ($hookNuova -and -not (Get-ChildItem $cartellaHook -Force -ErrorAction SilentlyContinue)) { Remove-Item $cartellaHook -ErrorAction SilentlyContinue }
    Write-Host "rimesso a posto: gancio $(if (Test-Path $hook) { 'ANCORA PRESENTE' } else { 'tolto' }), consegna $(if (Test-Path $cons) { 'ANCORA PRESENTE' } else { 'tolta' })$(if ($rimessi) { ", com'erano prima: $($rimessi -join ', ')" })"
}
$esiti | Format-Table | Out-Host
exit ([int](@($esiti | Where-Object { $_.Rapporto -ne 0 -or $_.Stato -notin 'finito', 'esco' }).Count -gt 0))
