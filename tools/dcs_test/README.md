# Collaudo automatico dentro DCS

Carica una missione creata da zero, fa volare l'OV-10D da solo, misura a 5 Hz, fotografa, chiude DCS e confronta con le attese. Serve PowerShell 7 (`pwsh`), DCS chiuso.

```
python -X utf8 tools/dcs_test/prova_offline.py a_terra b_volo c_stallo d_danni e_incendio   # senza DCS: la DLL vera in un finto DCS (circa 30 s); senza nomi li fa tutti, 8-10 minuti
pwsh tools/dcs_test/run.ps1 -DryRun -Scenario tutti     # controlla percorsi, missioni e consegne; non tocca Saved Games
pwsh tools/dcs_test/run.ps1 -Scenario a_terra           # il primo da lanciare: dice se missione, comandi e foto funzionano
pwsh tools/dcs_test/run.ps1                             # a..e di fila, un avvio di DCS per scenario
pwsh tools/dcs_test/run.ps1 -Scenario b_volo -Via riga  # via di riserva: DCS.exe --restarted --mission
pwsh tools/dcs_test/run.ps1 -Ripulisci                  # dopo una prova uccisa di forza: toglie i nostri resti
python -X utf8 tools/dcs_test/report.py blender/renders/collaudo/b_volo
```

Risultati in `blender/renders/collaudo/<scenario>/`: `rapporto.txt`, `telemetria.csv`, `eventi.txt`, `dcs.log`, `debrief.log`, `ov10_fm_*.log`, foto.

| File | Compito |
|---|---|
| `scenari/*.json` | passi del pilota, foto, scoppi, avarie, attese con la fonte. `f_zu23` e le `v_radio*` sono facoltativi (`v_radio_fm` e `v_radio_hf` provano le FM, la HF e la scelta della radio con l'interfono; negli eventi `RADIO` la UHF non ha nome, le altre si'), e cosi' `v_iff` (pannello IFF: codice, IDENT, prova, EMER, codici azzerati e spia; che cosa vede SRS non si prova qui); `"tipo"` cambia aereo (controlli col Su-25T di serie), `"facili"` accende le comunicazioni facilitate |
| `scenari/l_lancio.json`, `l_smontato.json` | facoltativi: lancio di 3 paracadutisti a portellone smontato (l'azione `truppe` con `quando` aspetta il volo livellato) e casella dell'editor `Cargo Door Removed` (`proprieta`). Nel finto DCS la discesa e' inventata: il lancio si prova solo in DCS. `prova_offline.py l_lancio` rifa' la prova con quattro lanci andati male (nessuno esce, tutti a terra di colpo, caduta libera, tolti dal conto ma ancora sull'aereo) e pretende che le attese li boccino |
| `scenari/l_lancio_tutto.json`, `l_lancio_corto.json`, `l_lancio_paracadute.json` | facoltativi: perche' `disembarking` in volo non lancia nessuno. Il primo prova in un volo due soldati, due quote e cinque chiamate, piu' C-17A, OV-10D e CH-47F dell'IA come confronto; il secondo e' la versione breve per una modifica di `OV-10D.lua` alla volta; il terzo prova il ripiego (carichi `OV10_PARA_*` col paracadute, che OV-10D.lua di oggi NON ha: serve la variante) e fa nascere la squadra dove arrivano. Per ogni uomo una riga `ESITO`. Azioni nuove: `segui`, `sali`, `prova_lancio`, `insegui`; campi nuovi: `altre_truppe`, `ia` |
| `scenari/k_schianto_*.json` | facoltativi, eseguiti in DCS il 28/12/2026 tranne `1b`, `1c` e `3`; l'8 (ala persa) ha un ERR, manca la riga DISTRUTTO: schianti (`reference/dcs/08_danni.md`, cap. 8). Prima `1_fermo`, `1b_solo_82`, `1c_solo_3`: dicono se gli eventi di danno da soli distruggono l'aereo fermo; se `1_fermo` fallisce gli altri non servono. Poi pancia (2, 3, 4), ruote (5, 6), muso (7), ala persa in volo (8). Vogliono la DLL di prova: in Release mancano il registro e `OV10_PROVA_EVENTI`. Pilota `schianto`: `kt` piu' `vs` (m/s) o `muso` (gradi), `ruote`, `punto_m`. `perso_s` e `foto_perso`: quanto si aspetta e che cosa si fotografa dopo aver perso l'aereo. Per vedere che cosa fa DCS da solo: `$env:OV10_PROVA_EVENTI='no'; ./run.ps1 -Scenario k_schianto_4_pancia_distrutto -Nome senza` |
| `scenari/j_*.json` | facoltativi, eseguiti in DCS il 29/12/2026, tutti senza ERR: modello di volo agli estremi, le manovre di `fm/test/comandi.cpp` ed `estremi.cpp`. Ordine: `j_rollio` (rollio e pedale a fondo), `j_trim` (mani ferme, colpi di manetta, flap 20 oltre 193), `j_monomotore`, `j_rovescio` (g negativi), `j_verticale` (scivolata di coda, flap 40 oltre 160), `j_vite`, `j_picchiata` (perso un pezzo puo' cadere: `puo_cadere`). Dove la fonte dice "solo banco" l'attesa viene dal nostro modello, non da un manuale |
| `scenari/z_luci.json`, `z_luci_pista.json` | facoltativi, di notte: luci esterne in volo e in pista. Foto `"vista*8"` = raffica di otto, una ogni 0.75 s (un lampo e un ottavo); `"gregario": {"avanti_m", "destra_m"}` = un OV-10 dell'IA accanto, viste `gregario_*` |
| `scenari/mis1_*.json` ... `mis7_*.json` | facoltativi: le missioni della mod (`mod/OV-10D/Missions`, fatte da `tools/make_missions.py`) caricate cosi' come sono, col campo `miz`. Dicono solo se la missione parte e com'e' la scena |
| `scenari/t_elica.json`, `t_elica_volo.json` | facoltativi: giri e argomenti delle eliche a ogni fotogramma (`elica.csv`, campo `"elica": true`), foto in raffica (`ogni_s`); in volo anche un gregario IA letto con l'azione di missione `argomenti` |
| `scenari/z_adf.json`, `z_tacan_nave.json` | facoltativi: ADF su due radiofari (`faro`), TACAN di Tarawa e portaerei (`navi`) |
| `scenari/i_gpu2.json`, `k_porte_pancia.json`, `z_visori.json`, `z_menu_*.json` | facoltativi: cannone GPU-2/A; porte dopo un atterraggio di pancia; visori notturni; menu radio a terra e in volo, comunicazioni facilitate o vere |
| `scenari/vampa_giorno.json`, `vampa_notte.json` | facoltativi: vampa di M60C, SUU-11 e GPU-2/A in raffiche di foto da vicino (`ogni_s` 0.13: non va in fila coi 0.11 s fra due colpi), cadenza dei due contenitori dai colpi rimasti, e che valori DCS scrive negli argomenti 467-470 a ogni fotogramma (`elica.csv`) |
| `scenari/r_livree.json` | facoltativo: livree viste da fuori. `"livrea"` = nome della cartella in `Liveries/OV-10D-Open` (qui l'esempio del kit, da installare prima con l'updater); vale anche per il `gregario` |
| `scenari/s_*.json` | facoltativi: FLIR. Mezzi (`bersagli`, `marcia`, `mira`), inseguimento, `GAIN` e `LEVEL` di giorno e di notte |
| `scenari/q_maniglie.json`, `x_eiezione.json`, `x_eiezione_volo.json` | facoltativi: le quattro maniglie delle porte con `performClickableAction` (prova il comando, NON che il mouse prenda la scatola); eiezione col comando 83 tre volte, a terra e in volo: eventi `S_EVENT_EJECTION` (nelle attese `"volte"` = quante almeno), argomenti 50 e 472 delle figure, raffica di foto. Nel finto DCS l'eiezione e' inventata |
| `scenari/t_audio.json` + `registra_audio.py` | facoltativi: registra l'uscita audio del PC durante lo scenario e segna l'inizio di ogni fase (vuole `pyaudiowpatch`). Il `.wav` contiene anche suoni di DCS: resta in locale |
| comandi `vero` (`EIEZIONE_TASTI`) | tasti battuti davvero nella finestra di DCS da `run.ps1` (il gancio scrive il file `tasti`): il comando 83 mandato da Lua arriva alla DLL ma non fa eiettare nessun aereo, nemmeno l'A-4E-C |
| `scenari/arm_*.json` | facoltativi, eseguiti in DCS il 29/12/2026: poligono di misura delle armi. Ordine: `arm_riferimento` (esplosioni di `trigger.action.explosion` da 1.4 a 118 kg, senza armi: dice se i bersagli appena nati si danneggiano come quelli vecchi), `arm_bombe` (Mk 82, Mk 81), `arm_cbu55`, `arm_razzi` (2.75 HE e WP), `arm_zuni` (HE e WP), `arm_cannoni` (M60C, SUU-11, GPU-2/A: dispersione), `arm_illum` (M257 e LUU-2, notte), `arm_aim9` |
| `poligono.lua` | accodato a `missione.lua` solo se lo scenario ha `poligono`: segue ogni arma a 50 Hz, calcola dove cade e **posa i bersagli attorno a quel punto pochi secondi prima**, poi legge le vite. Cosi' mira e dispersione non entrano nella misura: la distanza e' dal punto di scoppio visto |
| `effetti.py` | tabelle del poligono: lanci e impatti, distanza -> danno per tipo, raggi, dispersione, illuminanti. `python -X utf8 tools/dcs_test/effetti.py blender/renders/collaudo` mette insieme tutte le `arm_*`; scrive `effetti.txt`, `effetti.csv`, `armi_dichiarate.txt` (quello che DCS dice di ogni arma) |
| `scenari/l_para_terra.json`, `l_para_aria.json`, `l_para_chiuso.json` | facoltativi: lancio standard con lo script della mod (`"script": "Missions/OV10_troops.lua"`, caricato 1 s dopo quello di collaudo). Da terra coi soldati saliti in DCS; in volo sei squadre date dallo script (`squadra`, `salta`), cinque varianti dell'aereo d'appoggio e la discesa calcolata; portellone montato, non deve uscire nessuno. Una riga `ESITO` a testa; `CONTA` cerca doppioni e aerei d'appoggio rimasti. Viste `para1_*`: la telecamera segue un uomo dell'ultima squadra uscita. Attese nuove: `non_evento`, `non_evento_re` (le righe dello script hanno l'ora in mezzo: `OV10TROOPS\|[\d.]+\|ERROR`), `numeri`, `massa_scatti` (quante volte la massa scende; chi sale non conta) |
| `build_mission.py` | scenario -> `.miz` (Caucaso, Krymsk o pianura del Kuban) e `consegna.lua` |
| `missione.lua` | script dentro la missione: scoppi in scala, eventi, vita; scrive in `dcs.log` righe `OV10TEST` |
| `ov10_autotest.lua` | gancio: carica, toglie la pausa, pilota, comandi, misure, foto, uscita |
| `run.ps1` | avvio, attesa con limite, raccolta, ripristino nel `finally` |
| `report.py` | ok / ERR / ?? per ogni attesa; uscita 0, 1, 2 |

## Che cosa tocca
Durante la prova: `Scripts/Hooks/ov10_autotest.lua` e la cartella `ov10_collaudo` in Saved Games, tolti alla fine anche in caso d'errore. Se ci sono gia', si ferma e lo dice: `-Ripulisci`.
`Config/options.lua` e `Tracks/LastMissionTrack.trk` li riscrive DCS: si copiano prima e, se sono cambiati, si rimettono a DCS chiuso. Se DCS e' ancora aperto la copia finisce in `blender/renders/collaudo/_salvati`.
Senza consegna valida (o scaduta) il gancio esce subito. `MissionScripting.lua` mai toccato, credenziali mai lette, nessun server: partita in singolo. `-SenzaAvvisi`, spento di norma, mette un `Config/autoexec.cfg` temporaneo solo se non esiste.
DCS riscrive a ogni avvio i suoi `Logs` e le sue piccole impostazioni (posizioni delle finestre, cache). Tacview, se attivo, registra anche questi voli.
Chiude solo il DCS che ha avviato lui (numero e ora di nascita): prima lo chiede al gancio col file `ferma`, poi alla finestra, poi di forza. Se se ne apre un altro fra due scenari, si ferma.
Lanciarlo in sottofondo: uno scenario puo' durare piu' di 10 minuti, e se `pwsh` viene ucciso DCS resta aperto.
La cartella dei risultati si esclude da git da sola: dentro c'e' `dcs.log`, con percorsi e nomi dell'utente.

## Provato e no
| Passo | Stato |
|---|---|
| `Sim.setPause`, `exitProcess`, `makeScreenShot`, `getLogHistory`, richiami `onSimulation*` | documentati in `API/Sim_ControlAPI.md` |
| `Export.Lo*` dal gancio, comandi 2001-2004, 7, 8, 158 | documentati in `Sim_ControlAPI.md` e `Scripts/Export.lua` |
| trigger `a_do_script_file`, `a_cockpit_perform_clickable_action` | forma letta nelle missioni ufficiali |
| `startMission` dal menu | non documentato da ED; lo usano dal menu i progetti dcsctl (2.9.31) e tslua-dcs (2.9.29). Riserve: `me_mission.play`, poi `--mission` |
| finestra davanti | in singolo il tempo va avanti solo con DCS in primo piano (dcsctl): `run.ps1` ce lo porta. Provato su finestre finte, non su DCS |
| `LoSetCommand` verso un modello di volo esterno | **da vedere**: lo dice la riga `ASSI` di `eventi.txt` e `ov10_fm_input.log` |
| `Export.GetDevice` dal gancio | **da vedere**: riga `AEREO`. Se manca, le leve le muove il trigger di missione |
| nome e cartella delle foto, camera libera con `LoSetCameraPosition` | **da vedere** |
| poligono: sottomunizionamenti visti con `world.searchObjects` | **da vedere**: se mancano, riga `SENZA_FIGLI` e tappeto di fanti sotto la traiettoria (`RIPIEGO`): si vede dove colpisce, non a che distanza dallo scoppio |
| poligono: camera libera a piu' di 1 km dall'aereo, foto a 0.4 s l'una dall'altra | **da vedere** |
| piloti `tuffo` e `sali` | solo nel finto DCS; guadagni STIMA |
| danno per kg e distanza di `trigger.action.explosion` | nessuna fonte: per questo la scala crescente, STIMA |

Piloti `decollo` e `atterraggio`: pista 03 di Krymsk (`"partenza": "terra"`, oppure `"aria"` con `"finale_m"`), velocita' con `"kias"`: un numero o la figura del NATOPS (`"11-7"`, `"11-57"`, `"11-59"`), letta al peso dello scenario e portata a calibrata.
Altri campi: `salita_kias`, `anticipo_kt` (rotazione, 5), `sentiero` (3 gradi), `richiamata_m` (8), `inversione` (false = soli freni), `freno` (0.6). Le misure vanno in `eventi.txt` come `MISURA|nome|valore` e si controllano con l'attesa `{"misura": nome, "min": .., "max": ..}`.
`"vento": [m/s, direzione verso cui va]`, `"turbolenza"`: turbolenza al suolo come nel file di missione, decimi di m/s (`me_weather.lua`: valore dell'editor per 10); nel finto DCS non c'e'. `"nuvole": "RainyPreset4", "nuvole_base_m": 2200`: un cielo di `Config/Effects/clouds.lua`. Il suolo del finto DCS (molle, freni, aderenza) usa `Suspension.lua`; aderenza laterale e ruote bloccate sono STIMA.
Per provare una copia di questa cartella altrove: variabile `OV10_RADICE` = radice del progetto.

`"poligono"`: `raggi` (m), `anticipo_s` (quanto prima dello scoppio si posano i bersagli), `senza` (numeri dei lanci senza bersagli, per una foto pulita), `ripiego`, `lento` (griglia solo sotto quella velocita'), `cerca`, `mire`, `altri`: spiegati in `build_mission.py`. `"foto_scoppio": {"vista", "a_s": [0.1, 0.5, ...], "da": "scoppio" | "colpo" | "passo"}` fotografa a quei secondi dal fatto; viste `scoppio_25` ... `scoppio_500`, `zenit_80`, `zenit_200`.
Piloti `j_*`: `rollata`, `piede`, `trimma` (trim coi comandi 95, 96, 215), `molla` (mani ferme), `manettata`, `picchia`, `rovescio`, `vite`, `verticale_su`, `un_motore`, `rimetti` (torna livellato da qualunque assetto). Scrivono le misure col prefisso `nome`; a manovra finita il campo `fatto` vale 1 e il passo finisce con `"finche"`.
`"minimo_m"` (scenario o passo): sotto quella luce dal suolo, scendendo, la manovra si interrompe, l'aereo si rimette e la prova finisce con ERR (riga `SICUREZZA`), salvo `puo_cadere`. Guadagni STIMA: provati nel finto DCS con 0.02, 0.1 e 0.2 s di ritardo dei comandi e inerzie per 1.4; a 0.2 s `j_picchiata` non sempre arriva al distacco.
Attese in piu': `"in_fase"` con `mai` e `registro_re` guarda solo le righe del registro di quella fase; `{"tra": [re, re], "min_s", "max_s"}` = secondi fra due righe. Il rapporto mostra da solo le righe `INERZIE`, `FLAP`, `VELOCITA'`, `SOVRACCARICO`, `G NEGATIVI`, `RUOTE` e `VENTO`.
Pilota `tuffo`: scende verso una mira con `angolo` costante; `sali`: risale a `quota_ft` tenendo `kt`.
Le vite sono quelle di DCS: dicono che cosa fa il simulatore, non l'arma vera. I danni che DCS non simula (schegge, soffocamento, incendio del fosforo) non compaiono.

Guadagni del pilota: STIMA, tarati nel finto DCS. Il danno del finto DCS non e' la legge di DCS.
Non muovere cloche e manette durante la prova: DCS riceverebbe anche quelle.
