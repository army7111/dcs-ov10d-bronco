# Strumenti

Come preparare il PC: [docs/COMPILARE.md](../docs/COMPILARE.md). `DCS` = serve la cartella del gioco (`DCS_DIR`), senza aprirlo. `fm/obj` = serve `pwsh -File fm/test.ps1` lanciato almeno una volta.

## Controlli senza Blender

Si lanciano con `python -X utf8 tools/NOME.py`. Uscita 1 se qualcosa non va.

| Controllo | Che cosa prova | Serve |
|---|---|---|
| `check_lua` | sintassi di tutti i file Lua | DCS |
| `check_module` | il modulo si carica e ogni file nominato esiste | DCS |
| `check_carichi` | carichi pronti: peso al decollo e carburante massimo scritto nel nome. Lo richiama anche `check_module` | DCS |
| `check_ejection` | oggetti dell'eiezione: file, argomenti, assi e misure | |
| `check_input` | tasti e assi: conflitti, comandi inesistenti, voci doppie | DCS |
| `check_cockpit` | comandi cliccabili: connettore, argomento, dispositivo, parametro | DCS |
| `check_params` | ogni parametro letto in cabina ha chi lo scrive | DCS, `fm/obj` |
| `check_damage`, `check_dmg_lua` | danni visibili e guasti nell'abitacolo | DCS; il secondo anche `fm/obj` |
| `check_missions` | le missioni: tabelle, trigger, carichi, posizioni | DCS |
| `check_srs` | supporto a SRS; se SRS è installato usa anche il suo script | DCS |
| `check_sounds` | livelli dei suoni e vibrazioni con la DLL vera | DCS, `fm/obj` |
| `check_positions` | piloni, cannoni e luci contro il modello 3D | DCS, Blender (`BLENDER`) |
| `check_textures` | mipmap delle DDS | |
| `check_manual` | manuale italiano e inglese a confronto | |
| `check_updater` | l'updater con zip finti e un server locale | Go, PowerShell 7 |

## Controlli con Blender

`blender -b blender/ov10d_cockpit.blend --python tools/NOME.py`, tranne dove è scritto *esterno*: lì il file è `blender/ov10d_exterior.blend`.

| Controllo | Che cosa prova |
|---|---|
| `check_clicks` | comandi cliccabili sul modello: connettori, visibilità, sovrapposizioni (vuole anche `DCS_DIR`) |
| `check_lamps`, `check_drums`, `check_scales`, `check_compass` | spie, contatori, scale degli strumenti, BDHI |
| `check_panel`, `check_normals` | strumenti incassati; facce viste da dietro |
| `check_levers`, `check_grip`, `check_pedals`, `check_rear_left` | verso, corsa e urti di leve, impugnatura, pedali |
| `check_canopy` | cupolino (anche sull'esterno) |
| `check_gear`, `check_lod` | *esterno*: carrello, livelli di dettaglio |
| `check_cargo`, `check_ext_lights` | *esterno*: vano di carico, luci esterne |
| `check_regressioni` | difetti già corretti che non devono tornare. Vuole `blender/pannelli_disegno.json`, che scrive `build_cockpit.py` |

## Chi crea i file

`make_dds` (texture), `make_images` (interfaccia), `make_sounds`, `make_missions`, `make_kneeboard`, `make_manual`, `make_manual_figures`, `make_manual_photos`, `kit_livree` (kit per chi dipinge livree: pagina in `livree/`, zip da allegare a una release). Ogni script dice in testa come si usa.

**Rifare le immagini dopo una modifica al modello**, in quest'ordine: `blender/scripts/render_photos.py` (rendering per README e manuale), `render_ui.py` e `make_images` (interfaccia di DCS), `render_damage.py -- medio_0.5 ala_staccata`,
`make_manual_photos --rendering`, `make_manual_figures`, `strip_png`. Le foto prese in DCS vogliono i voli del collaudo: `make_manual_photos --elenco` dice quali scenari e quali file, poi `make_manual_photos --dcs` le ritaglia.

`make_manual_charts` rifà i grafici del capitolo 6 del manuale, e lo smorzatore del 4, dal modello di volo: `python -X utf8 tools/make_manual_charts.py`, italiano e inglese insieme.
Va rilanciato dopo ogni modifica a `fm/src/ov10_core.h`. Vuole il compilatore C++; dati e anteprime PNG finiscono in `fm/obj/grafici`.

## Il resto

| File | Compito |
|---|---|
| `install_mod.ps1` | collega `mod/OV-10D` a DCS; `-Remove` toglie il collegamento |
| `dcs_test/` | voli automatici dentro DCS ([README](dcs_test/README.md)) |
| `updater/` | `OV-10D_Updater.exe`, che installa e aggiorna la mod ([README](updater/README.md)) |
| `pacchetto.py`, `tester/` | lo zip delle Releases e i testi che contiene |
| `pubblica.sh`, `parole.py` | solo per chi pubblica: carica l'albero su GitHub dopo aver cercato chiavi, email, nomi e percorsi personali |
| `count_controls.py` | quanti comandi dell'abitacolo funzionano davvero |
| `edm_names.py`, `edm_segments.py`, `edm_lights.py`, `edm_visibility.py` | leggono i file EDM |
| `tacview_live.py` | segue un volo dalla telemetria di Tacview |
