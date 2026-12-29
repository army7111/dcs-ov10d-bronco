# Compilare e modificare la mod

[English summary](#english-summary)

La repo contiene già tutto il risultato: DLL, modelli EDM, texture DDS, suoni, PDF. Si rifà solo il pezzo che si cambia. Quattro percorsi separati: scegli il tuo.

| Vuoi cambiare | Percorso | Serve |
|---|---|---|
| Comandi, dispositivi, armi, luci | [1. Solo Lua](#1-solo-lua) | DCS, Python |
| Modello di volo, immagine del FLIR | [2. DLL](#2-dll) | anche compilatore C++ e PowerShell 7 |
| Aereo, abitacolo, texture | [3. Modello](#3-modello-e-texture) | anche Blender e l'esportatore EDM |
| Manuale, kneeboard, missioni, suoni | [4. Manuale e resto](#4-manuale-kneeboard-missioni-suoni) | Python, Microsoft Edge per i PDF |

## Preparare il PC

- Windows, con DCS World installato e avviato almeno una volta.
- [Python 3.12](https://www.python.org), poi `python -m pip install -r requirements.txt`.
- `git clone --depth 1 https://github.com/army7111/dcs-ov10d-bronco.git`: la repo è grande, così si scarica solo l'ultima versione.

Gli script trovano i programmi con due variabili d'ambiente:

| Variabile | Che cosa contiene | Esempio in PowerShell |
|---|---|---|
| `DCS_DIR` | la cartella del gioco, quella con `bin` e `API` | `$env:DCS_DIR = "D:\DCS World"` |
| `BLENDER` | il percorso di `blender.exe`, se non è in quello normale | `$env:BLENDER = "D:\Blender\blender.exe"` |

Per vedere le modifiche nel gioco, collega la cartella della mod invece di copiarla:

```
powershell -ExecutionPolicy Bypass -File tools\install_mod.ps1            # -Remove toglie il collegamento
```

Lo script sceglie da solo fra `Saved Games\DCS` e `Saved Games\DCS.openbeta`; con `-SavedGames` la indichi tu. Prima togli la versione installata dallo zip.
La versione di sviluppo scrive registri di diagnosi (`ov10_fm_debug.log`, `ov10_fm_input.log`, `ov10_av.log`) in `Saved Games\DCS.openbeta\Logs` o, se quella cartella non c'è, in `Saved Games\DCS\Logs`. Scrive anche righe in `dcs.log`. Il pacchetto pubblico no.

## 1. Solo Lua

Non c'è niente da compilare: si modificano i file in `mod/OV-10D` e si riavvia la missione. Poi:

```
python -X utf8 tools/check_lua.py          # sintassi
python -X utf8 tools/check_module.py       # carica il modulo senza DCS e cerca i file nominati
python -X utf8 tools/check_input.py        # comandi: conflitti, nomi, contratto
python -X utf8 tools/check_cockpit.py      # comandi cliccabili
```

Numeri di argomenti, comandi e parametri sono nel contratto, `reference/dcs/07_contratto.md`: prima si cambia lì.

## 2. DLL

Servono i [Build Tools di Visual Studio](https://visualstudio.microsoft.com/downloads/) con "Sviluppo di applicazioni desktop con C++" e [PowerShell 7](https://learn.microsoft.com/powershell/) (`pwsh`).
Le intestazioni dell'API di Eagle Dynamics si leggono da `DCS_DIR\API\include`: non sono nella repo.

```
pwsh -File fm/build.ps1                    # mod/OV-10D/bin/OV10D_FM.dll      (-Variant A per l'OV-10A)
pwsh -File fm/test.ps1                     # banco di prova, senza aprire DCS; -Only bench,flight ne sceglie alcuni
python -X utf8 tools/check_params.py       # parametri fra DLL e abitacolo (vuole fm/test.ps1 lanciato almeno una volta)
python -X utf8 tools/check_sounds.py       # suoni e vibrazioni con la DLL vera (come sopra)
pwsh -File avionics/build.ps1              # mod/OV-10D/bin/OV10_AV.dll
pwsh -File avionics/test.ps1               # la prova con le librerie di DCS, senza aprire il gioco
```

DCS tiene aperte le DLL: chiudilo prima di compilare. Come funziona il modello di volo è in [fm/README.md](../fm/README.md).

## 3. Modello e texture

Servono Blender 4.5 LTS e il [Blender EDM Exporter](https://github.com/EagleDynamics/Blender-EDM-Exporter) di Eagle Dynamics, installato in Blender. Qui sotto `blender` è il percorso di `blender.exe`.

**Si parte dai `.blend` della repo**, `blender/ov10d_exterior.blend` e `blender/ov10d_cockpit.blend`. Prima di sovrascriverli tienine una copia.

```
blender -b blender/ov10d_exterior.blend --python blender/scripts/export_edm.py         # modello esterno e livelli di dettaglio
blender -b blender/ov10d_exterior.blend --python blender/scripts/make_collision.py     # modello di collisione
blender -b --python blender/scripts/build_stores.py                                    # serbatoi e contenitori
blender -b blender/ov10d_exterior.blend --python blender/scripts/build_cockpit.py -- --render      # abitacolo
blender -b blender/ov10d_exterior.blend --python blender/scripts/paint_liveries.py     # livree
python tools/make_dds.py                                                               # blender/textures/*.png -> DDS della mod
blender -b blender/ov10d_exterior.blend --python blender/scripts/render_ui.py          # rendering per l'interfaccia
python tools/make_images.py                                                            # icone, scheda, enciclopedia
```

Controlli: `python -X utf8 tools/check_textures.py`, `python -X utf8 tools/check_positions.py` e quelli per Blender elencati in [tools/README.md](../tools/README.md).

**Rifare l'esterno da zero** con `build_exterior.py -- --save` non è possibile da questa repo: manca il file di partenza dell'equipaggio, e lo script si ferma dicendolo.
Lo stesso vale per i `prep_*.py`, che preparano sedile, leve, pedali e impugnatura dagli originali ad alta risoluzione: i pezzi finiti sono già in `blender/import/*/*.blend`.
Anche con gli originali, la ricostruzione completa non è stata riprovata di recente: il `.blend` ha ricevuto pezzi anche dagli script `patch_*.py`.

## 4. Manuale, kneeboard, missioni, suoni

```
python -X utf8 tools/check_manual.py       # italiano e inglese a confronto; prima di stampare
python -X utf8 tools/make_manual_charts.py # grafici del capitolo 6 dal modello di volo, dopo ogni modifica al volo; vuole il compilatore C++
python -X utf8 tools/make_manual.py        # docs/manuale -> PDF in mod/OV-10D/Doc; vuole Microsoft Edge e DCS_DIR
python -X utf8 tools/make_kneeboard.py     # le 6 pagine; con --a5 le checklist da stampare
python -X utf8 tools/make_missions.py      # le sette missioni; poi tools/check_missions.py. Da rilanciare quando cambiano le foto in docs/manuale/img: sono nel briefing
python tools/make_sounds.py                # suoni sintetici
```

Come si scrive il manuale: [manuale/REGOLE.md](manuale/REGOLE.md). I PDF usano caratteri di Windows (Segoe UI, Bahnschrift, Consolas): su un altro sistema vengono diversi.

## Provare dentro DCS

`tools/dcs_test/run.ps1` fa volare l'aereo da solo, misura e confronta con le attese: [istruzioni](../tools/dcs_test/README.md). Si avvia con DCS chiuso e usa il gioco vero.

## 5. L'updater

Basta [Go](https://go.dev), nella versione scritta in `tools/updater/go.mod`, e PowerShell 7. Il file viene uguale byte per byte a quello della release: [come funziona](../tools/updater/README.md).

```
pwsh -File tools/updater/compila.ps1       # tools/updater/OV-10D_Updater.exe
python -X utf8 tools/check_updater.py      # tutte le prove, con un GitHub finto su questo PC
```

## Il pacchetto per chi gioca

`python -X utf8 tools/pacchetto.py --out CARTELLA` compila le DLL senza diagnosi e crea lo zip delle Releases e l'updater, col numero di versione di `mod/OV-10D/entry.lua`. Per funzionare vuole il file `~/.ov10/parole_vietate.txt`: una parola personale per riga
(nome, cognome) che non deve finire nello zip. Senza quel file si ferma.

---

## English summary

The repository already holds every finished file: DLLs, EDM models, DDS textures, sounds, PDFs. Rebuild only what you change.

**Set up.** Windows, DCS World, Python 3.12 with `python -m pip install -r requirements.txt`. Set `DCS_DIR` to the DCS folder that contains `bin` and `API`, and `BLENDER` to `blender.exe` if it is not in the usual place.
`tools\install_mod.ps1` links `mod/OV-10D` into your DCS saved games (`-Remove` undoes it). The development version writes diagnostic logs in `Saved Games\DCS.openbeta\Logs` or, if that folder does not exist, in `Saved Games\DCS\Logs`.

1. **Lua only** (controls, devices, weapons): nothing to build. Run `check_lua.py`, `check_module.py`, `check_input.py` and `check_cockpit.py` in `tools/`.
2. **DLLs**: Visual Studio Build Tools (C++) and PowerShell 7. `pwsh -File fm/build.ps1` and `pwsh -File fm/test.ps1` for the flight model, `pwsh -File avionics/build.ps1` and `pwsh -File avionics/test.ps1` for the FLIR picture. The Eagle Dynamics API headers are read from your DCS installation.
3. **Model and textures**: Blender 4.5 LTS and the Blender EDM Exporter by Eagle Dynamics. Start from the `.blend` files in the repository and use the commands in section 3. Rebuilding the exterior from scratch is not possible here, because the crew's source file is not included; the script says so and stops.
4. **Manual, kneeboard, missions, sounds**: the `make_*.py` scripts in `tools/`. PDFs need Microsoft Edge.
5. **Updater**: Go and PowerShell 7, `pwsh -File tools/updater/compila.ps1`. The build is reproducible.
