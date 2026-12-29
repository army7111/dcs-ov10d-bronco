# OV-10D Updater

[English](#english)

Installa la mod OV-10D Bronco e la tiene aggiornata. Si scarica una volta sola; poi ogni tanto lo apri, e se c'è una versione nuova premi `Aggiorna`. Quando serve, aggiorna anche se stesso.

![La finestra dell'updater](finestra.png)

## Che cosa fa

1. Chiede a GitHub qual è l'ultima versione della mod.
2. Scarica lo zip dalle [Releases](https://github.com/army7111/dcs-ov10d-bronco/releases) di questa repo, e da nessun altro posto.
3. Controlla che l'impronta SHA-256 sia quella pubblicata. Se non torna, si ferma.
4. Mette la mod nuova al posto della vecchia, che resta come copia di riserva. Se qualcosa va storto, rimette la vecchia.

Scrive soltanto qui, dentro `Saved Games\DCS`:

- `Mods\aircraft\OV-10D-Open`: la mod.
- `OV-10D_Aggiorna`: la copia di riserva e i file della mod che avevi aggiunto o cambiato tu.
- `Missions\OV10_*.miz`: le due missioni di prova.
- `Config\Input\OV-10D-Open` e `Liveries\OV-10D-Open`: solo se vieni dalla 0.2.0 o prima, per riportare tasti e livree sul nome nuovo.

In più usa una cartella temporanea, che poi cancella, e sostituisce il proprio file quando ne esce uno nuovo.

## Che cosa non fa

- Non chiede permessi da amministratore, password o account.
- Non manda dati: a GitHub arriva solo una normale richiesta di pagina.
- Non parte da solo, non resta in memoria, non tocca il registro di Windows.
- Non tocca altre mod né la cartella del gioco. Se DCS è aperto si ferma.
- Non usa DLL trovate accanto a sé, per esempio in Download: solo quelle di Windows.

## Windows dice che non lo riconosce

Il programma non ha una firma digitale a pagamento, quindi SmartScreen può avvisare che l'autore è sconosciuto. Prima di decidere, confronta l'impronta con quella scritta nella pagina della release:

```
Get-FileHash .\OV-10D_Updater.exe
```

Se l'antivirus lo blocca non disattivarlo: installa a mano con lo zip e [segnalalo](https://github.com/army7111/dcs-ov10d-bronco/issues).

## Verificare che venga da questo sorgente

La compilazione è ripetibile: con la versione di Go scritta in `go.mod` chiunque ottiene lo stesso file, byte per byte.

```
pwsh -File tools/updater/compila.ps1
```

A ogni release GitHub rifà la stessa prova da solo: l'esito è in [Actions](https://github.com/army7111/dcs-ov10d-bronco/actions/workflows/updater.yml).

Usa solo la libreria standard di Go, senza altri pezzi. Dove guardare:

| File | Contenuto |
|---|---|
| `main.go` | opzioni, passi dell'aggiornamento, aggiornamento di se stesso |
| `github.go` | che cosa si scarica, da dove, e il controllo dell'impronta |
| `installa.go` | controllo dello zip, scambio delle cartelle, copia di riserva |
| `finestra.go`, `win32.go` | la finestra e le chiamate a Windows |
| `testi.go` | i messaggi in italiano e in inglese |
| `prove_test.go` | piccole prove su versioni, proxy e schermi bassi |
| `grafica/` | come nascono icona e testata, dal nostro modello 3D |

Senza finestra: `OV-10D_Updater.exe -silenzioso`, con `-prova` per vedere solo che cosa farebbe. Le prove automatiche sono in `tools/check_updater.py`. Codice GPL-3.0-or-later.

## English

Installs the OV-10D Bronco mod and keeps it up to date. Download it once; after that, open it now and then and press `Update` if there is a new version. It also updates itself when needed.

**What it does**: asks GitHub for the latest version, downloads the zip from this repository's Releases and nowhere else, checks the SHA-256 checksum, then swaps the mod and keeps the old one as a backup. If anything goes wrong it puts the old one back. It only writes to the folders listed above, all inside `Saved Games\DCS`, plus a temporary folder that it deletes, and replaces its own file when a new one is out.

**What it does not do**: no administrator rights, passwords or accounts; no data sent, GitHub only gets a plain page request; it does not start by itself, stay in memory or touch the Windows registry; it leaves other mods and the game folder alone, and stops if DCS is running; it never loads DLLs found next to it, only the Windows ones.

**Windows does not recognise it**: the program has no paid digital signature, so SmartScreen may warn about an unknown publisher. Before you decide, compare `Get-FileHash .\OV-10D_Updater.exe` with the checksum on the release page. If your antivirus blocks it, do not disable it: install by hand from the zip and [report it](https://github.com/army7111/dcs-ov10d-bronco/issues).

**Check that it comes from this source**: the build is reproducible. With the Go version in `go.mod`, `pwsh -File tools/updater/compila.ps1` gives everyone the same file, byte for byte. GitHub repeats the test at every release: see [Actions](https://github.com/army7111/dcs-ov10d-bronco/actions/workflows/updater.yml). It only uses the Go standard library. No window: `OV-10D_Updater.exe -silenzioso -lingua en`; add `-prova` for a dry run. GPL-3.0-or-later.
