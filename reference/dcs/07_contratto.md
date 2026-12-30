# 07 - Contratto fra le catene di lavoro: argomenti, comandi, parametri, connettori

Unica fonte dei numeri condivisi. Chi ha bisogno di un numero nuovo lo aggiunge **in fondo, nella sezione della propria catena**
(cap. 9), con una modifica mirata; i numeri gia' scritti non si cambiano.

Sigle: `R` = `<DCS>`, la cartella del gioco; `A4` = mod A-4E-C installata (solo come esempio di meccanismo); [1-37] = pagina del NATOPS
NAVAIR 01-OV10D-1. **STIMA** = valore non trovato in una fonte. **DA PROVARE** = si vede solo in DCS.
Catene: **VOLO** (`fm/`), **DCS** (`OV-10D.lua`, `entry.lua`, `Suspension.lua`, `Weapons.lua`, `comm.lua`, `Input`, `Sounds`, `Liveries`),
**ABITACOLO** (`build_cockpit.py`, `cockpit_*.py`, `Cockpit/Scripts`), **ASPETTO** (`build_exterior.py`, `gear.py`, `canopy.py`, `livery.py`,
`texture_paint.py`, `export_edm.py`, `build_stores.py`).

## 1. Architettura

```
leva 3D (arg mosso solo dall'elemento) -> device_commands 3000+arg -> SetCommand del dispositivo Lua (valore pulito)
   -> parametro OV10_SW_<ID> -> il modello di volo lo legge a ogni passo -> logica in C++ -> parametri OV10_* -> gauge() -> lancette e spie
```

1. **La logica dei sistemi sta nel modello di volo**, in header senza dipendenze da DCS come `ov10_lights.h`, provati da `fm/test`:
   impianto elettrico, avviamento, carburante, idraulica, trim, spie, luci esterne e interne, avviso di stallo. Il Lua inoltra i clic e
   tiene solo cio' che si puo' fare soltanto da li': armamento, FLIR, contromisure, TACAN, radio, suoni.
2. **I clic arrivano al modello di volo?** Si', per due strade. (a) Grezza: `ed_fm_set_command` riceve anche i comandi 3000-3999, ma con il
   dispositivo impacchettato nel valore; l'A-4E-C lo decodifica (`Scooter.cpp`, `decodeClick`) con una formula ricavata per tentativi e non
   scritta nell'header ED: **non si usa**, il nostro `ed_fm_set_command` ignora 3000-3999. (b) Pulita: un `avLuaDevice` riceve il valore
   in `SetCommand` (`clickable_def_doc.txt` del C-130J: il dispositivo indicato "will receive all actions", con il valore dell'argomento) e lo
   pubblica con `get_param_handle(..):set()`; la DLL lo legge con `ed_cockpit_parameter_value_to_number`, canale che usiamo gia' per `OV10_STORES_DI` e `OV10_FLIR_*`. **Si usa questa.**
3. **Un solo padrone per argomento.** Un argomento mosso da un elemento cliccabile non ha `gauge()`. In `mainpanel_init.lua` si tolgono quindi le
   righe 130, 136 e 137, ma **solo nella stessa consegna** in cui esistono i loro elementi. La DLL continua a scrivere
   `OV10_GEAR_LEVER`: lo legge `flir.lua`. 134 e 135 (manette) restano strumenti, mossi dall'asse, non cliccabili.
4. **Un solo gestore per tasto** (cap. 4). Un tasto che passa al Lua esce da `ed_fm_set_command` quando `OV10_SW_ALIVE` vale 1, nella stessa
   consegna, tastiera e joystick. Il dispositivo fa `listen_command` e poi `performClickableAction(comando, valore, false)`: la leva si muove e
   `SetCommand` rientra con il valore (`R\Scripts\Export.lua:1260-1262`: "runs clickable animation/sound and then calls `SetCommand` if the action is
   allowed"; negli elementi `relative` il valore e' un incremento). Schema: `A4` `Systems/gear.lua:92-130`, che ascolta cosi' anche il comando di DCS 68.
   Terzo argomento sempre `false`: con `true` l'A-4E-C segnala errori di suoni non ancora caricati (`weapon_system.lua:439`).
   Il gestore del tasto pubblica **sempre anche da se'** il parametro, con lo stesso valore: cosi' il tasto funziona pure se l'elemento 3D non c'e' ancora.
   309 e 310 arrivano a `listen_command`: lo fa DCS stesso (`R\Scripts\Aircrafts\_Common\Cockpit\Macro_handler.lua:4-13`). 311-314 per analogia, DA PROVARE:
   la DLL, quando ALIVE vale 1, li annota nel registro e non fa altro. I comandi 3000-3999 invece non si annotano: una manopola trascinata riempirebbe il registro.
   Un tasto che ha solo la pressione (10025, 10076, 10077) e muove un pulsante a molla: il dispositivo manda 1 e dopo 0.2 s manda 0. Ogni impulso a molla,
   sequenza compresa, dura almeno 0.2 s (STIMA), perche' la DLL legge il parametro a passi e non riceve l'evento.
5. **Rete di sicurezza: `OV10_SW_ALIVE`.** Il dispositivo SYSTEMS lo mette a 1 alla fine di `post_initialize` **e lo riscrive a ogni `update()`**. Finche' la DLL legge meno di 0.5
   usa la colonna "caldo" della tabella 3.2 e i tasti diretti di oggi, avviamento compreso: se il Lua non si carica, l'aereo resta volabile.
   La DLL lo azzera in `cockpit_init` (in `reset_common` le maniglie sono gia' nulle): l'ordine rispetto a `post_initialize` non e' noto, per questo va riscritto.
   Prima di mettere ALIVE a 1, SYSTEMS deve pubblicare **tutti** i suoi `OV10_SW_*`, anche quelli senza elemento 3D, e gestire **tutti** i tasti SYS del cap. 4:
   un parametro mai scritto vale 0, cioe' INST PWR spento.
   **Verso opposto, `OV10_FM_SYS`**: la DLL lo mette a 1 quando calcola davvero barre, WOW e posizione del carrello. Finche' vale 0 il Lua considera
   alimentate tutte le barre, calcola da se' ARM = MASTER ARM e `OV10_GEAR_LEVER` < .5, legge il peso sulle ruote con
   `get_base_data():getWOW_LeftMainLandingGear()` e non fa partire la sequenza d'avviamento (la DLL vecchia avvia da sola). Cosi' DLL e Lua si possono aggiornare in momenti diversi.
6. **Stato di nascita**: `LockOn_Options.init_conditions.birth_place`; GROUND_COLD usa la colonna "freddo", GROUND_HOT e AIR_HOT "caldo".
   In `post_initialize` si pubblicano i parametri **direttamente** e si chiama anche `performClickableAction` per muovere la leva, come fanno
   `A-10C` `FuelSystem_init.lua:3-7` e `A4` `RADAR/apg53a.lua:218`. Non si chiama per gli elementi E (BARO): li' il valore e' un incremento.
   **Prima che l'elemento esista** (nessuna voce `PNT_N` in `clickabledata.lua`), un comando senza tasto (4.1, 4.2) e fuori dalla sequenza d'avviamento
   parte sul valore "caldo" anche a freddo: altrimenti il pilota non potrebbe piu' cambiarlo.

Dispositivi (`devices.lua`, mai rinumerare; i nuovi in coda):

| N. | Nome | File in `Systems/` | Tipo | Compito |
|---|---|---|---|---|
| 1 | WEAPON_SYSTEM | `weapon_system.lua` | esistente | armamento |
| 2 | FLIR | `flir.lua` | esistente | FLIR, laser, codice laser |
| 3 | SYSTEMS | `systems.lua` | avLuaDevice | inoltro di tutti gli altri comandi, sequenza d'avviamento da tasto |
| 4 | NAVCOM | `navcom.lua` | avLuaDevice | TACAN, BDHI, cifre UHF, pressione, orologio, bussola |
| 5 | COUNTERMEASURES | `countermeasures.lua` | avSimpleWeaponSystem | AN/ALE-39 |
| 6 | SOUND_SYSTEM | `sound_system.lua` | avLuaDevice | suoni in cabina |
| 7-9 | ELECTRIC_SYSTEM, INTERCOM, UHF_RADIO | | | riservati alla radio vera (cap. 8), dietro un interruttore, per ultimi |

I sei numeri si scrivono tutti subito in `devices.lua`; il `creators[...]` si aggiunge quando il file esiste. **Niente `devices.KNEEBOARD`**: i
tasti comuni di DCS usano il valore predefinito 100. Un dispositivo LIGHTS non si fa: inoltra SYSTEMS, calcola la DLL.

## 2. Argomenti del modello esterno

Esterno e abitacolo sono due EDM con **numerazioni separate**: lo stesso numero puo' comparire in entrambi. Un oggetto porta un solo
argomento; per il secondo serve un Empty padre. "Scrive" = chi da' il valore in volo; "anima" = chi fa la geometria.

| Arg | Campo e significato | Anima | Scrive | Rete |
|---|---|---|---|---|
| 0, 3, 5 | gambe: anteriore, destra, sinistra; 0 su, 1 giu' (esistente). 3 e 5 aprono anche il portello del radiatore olio sul dorso della gondola dello stesso lato [NATOPS 1-12] | gear.py, nacelle.py | DCS da `Suspension.lua` | si' |
| 1, 4, 6 | ammortizzatori, stesso ordine (esistente) | gear.py | DCS da `Suspension.lua` | no |
| 101, 102, 103 | rotazione ruote (esistente) | gear.py | DCS da `Suspension.lua` | no |
| **2** | sterzo del ruotino, -1..1 = +-55 gradi, +1 = ruota a sinistra. Nodo `NoseSteer` attorno al solo `to` (`NoseTorque`). Verso misurato in DCS (z_rullaggio, 29/12/2026) | ASPETTO | DCS, `arg_wheel_yaw = 2` solo davanti | si' |
| 9, 10 | flap, 0..1 = 0..40 gradi (esistente) | build_exterior | DLL | si' |
| 11, 12 | alettone destro, sinistro, +1 = bordo d'uscita su, 25 gradi (chiavi da 20 a 25) | build_exterior | DLL | si' |
| 15 | equilibratore: +1 = 35 gradi su, -1 = 25 giu' (chiavi da correggere, la DLL no) | build_exterior | DLL | si' |
| 17, 18 | timoni (esistente) | build_exterior | DLL | si' |
| **38** | porta **destra anteriore** del tettuccio, 0 chiusa .. 0.9 aperta | ASPETTO | DLL (IA: `mechanimations`) | si' |
| **86** | portellone di carico: 0 chiuso .. 1 aperto a 90 gradi | ASPETTO | DLL, `cargo.pos` (comando 10089); `CargoBayGates` in `mechanimations` lo dichiara soltanto. Portellone smontato: resta a 1 | si |
| **437** | portellone di carico smontato per i lanci [TACMAN 10-98]: 0 montato, 1 via (soglia 0.5) | ASPETTO | DLL, `cargo.removed` (comando 10107, o casella `CargoDoorRemoved` dell'editor) | si |
| **467-470** | vampa dei quattro M60C, da sinistra a destra (`CONN_Gun_L_2`, `L_1`, `R_1`, `R_2`): 0 spenta; otto forme si alternano fra 0.01 e 1 (`blender/scripts/muzzle_flash.py`) | ASPETTO | DCS, `FireEffect` di `Guns` in `OV-10D.lua` | si, solo esterno |
| **438** | luce di lancio: 0 spenta, 0.5 ambra, 1 verde. Niente nel modello: serve agli script di missione (`Missions/OV10_troops.lua`). DA PROVARE che DCS lo dia; intanto con la verde il 437 va a 0.75 | nessuno | DLL, `OV10_JUMP` | si |
| **87** | porta **sinistra anteriore**, 0 chiusa .. 0.9 aperta a meta' | ASPETTO | DLL, `canopy.d[1]` | si |
| **426, 427** | porte **posteriori**, destra e sinistra, come sopra | ASPETTO | DLL, `canopy.d[2]`, `d[3]` | si |
| **428** | tergicristallo: 0 a riposo a destra .. 1 tutto a sinistra (22 gradi, STIMA dal vetro) | ASPETTO | DLL, `ov10_wiper.h` | si |
| **50** | pilota: figura fino a 0.5, **sedile** fino a 0.99 (`SeatOff_front`), da 0.99 le guide della catapulta (`SeatRail_front`). Come C-101 e MB-339 | ASPETTO | DCS, `pilot_body_arg` | si' |
| **472** | osservatore: come 50 | ASPETTO | DCS, `pilot_body_arg` | si' |
| **440, 441** | eiezione, pannello superiore del tettuccio del **pilota** (440) e dell'**osservatore** (441): 0 intero; sopra 0.004 il vetro sparisce, resta l'orlo coi denti e volano i frammenti; 1 finito. Da percorrere in 0.9 s [STIMA]. Stessi numeri nell'abitacolo | canopy_break | DCS, `Bailout` di `Door0` e `Door1` | si', con `Bailout` |
| 114 | nascosto in prima persona (esistente). Mai scritto da DLL o Lua, mai in rete | export_edm | DCS | **no** |
| **120, 123** | diruttori destro, sinistro: 0 = 10 gradi sotto il dorso, 1 = 86 gradi fuori | ASPETTO | DLL, `model.spoiler[1]`, `[0]` | si' |
| 134, 135, 136 | riservati: gomme a terra anteriore, destra, sinistra (non si fanno) | | | no |
| **190, 191, 192** | luci di posizione: rossa sinistra, verde destra, bianca di coda. 0, 0.3 DIM (STIMA), 1 BRT; 0 se l'ala esterna e' staccata | ASPETTO | DLL | si' |
| **193, 194** | anticollisione superiore, inferiore, 0..1: il lampo lo scrive la DLL, 1.5 Hz alternate (`ExtLights::beacon`) | ASPETTO | DLL | si' |
| **195, 196, 197** | luci d'avvicinamento sulla gamba anteriore: rossa veloce, ambra giusta, verde lenta. 0, 0.3 (STIMA), 1 | ASPETTO | DLL | no |
| **200** | luci di formazione, travi e muso. 0, 0.3, 1. **Non 194** | ASPETTO | DLL | si' |
| **208** | faro d'atterraggio e rullaggio nel muso, 0/1 | ASPETTO | DLL | si' |
| 407, 408 | rotazione eliche sinistra, destra, 0..1 = un giro (esistente) | build_exterior | DLL | si' |
| **413, 414** | passo eliche sinistra, destra: -1 inversione, 0 volo, +1 bandiera | ASPETTO | DLL | si' |
| **475, 476** | elica veloce sinistra, destra = clamp((giri elica - 300)/400, 0, 1). Pale visibili -1..0.5, disco 0.4..1.1 (soglie STIMA) | ASPETTO | DLL | si' |
| **490..498** | eliche nostre (sx, dx): 490/491 giro, 492/493 passo, 494/495 scia in volo, 496/497 scia in bandiera, 498 = 1 mostra queste e nasconde la serie 407-476, che resta per l'IA. DCS scrive di suo su 407/413: per questo le pale scattavano da ferme (29/12) | prop_blur | DLL | si' |
| 420 | 1 = piloni alari nascosti (esistente) | build_exterior | DLL | si' |
| 421, 422 | torretta: azimut/200, elevazione/90 (esistente). Il corpo gira tutto in azimut (421); 422 muove solo il nodo Turret_el, vuoto: il sensore sta dietro i vetri piani e da fuori non si vede | build_exterior | DLL | si' |
| 65, 159, 161, 167, 215, 225 | gia' citati nella tabella `Damage` di `OV-10D.lua`; nessuna geometria | | DCS | no |

`net_animation` (DCS): `{0,86,87,2,3,5,9,10,11,12,15,17,18,38,50,120,123,190,191,192,193,194,200,208,407,408,413,414,420,421,422,426,427,428,437,438,440,441,472,475,476,490,491,492,493,494,495,496,497,498}`, 50 voci. Il 32 di prima era il
limite prudente citato da `A4` `A-4E-C.lua:518`; altri moduli installati ne dichiarano di piu' (FA-18C 34, AH-64D 41, CH-47F 52). **Da provare con due computer**. Un argomento entra nella lista solo quando esiste nell'EDM esportato.
La DLL scrive con il `set()` di oggi, che controlla la dimensione dell'array.

**Verifica con gli elenchi ufficiali su disco.**
- `R\Scripts\Aircrafts\_Common\Lights.lua:48-111`: 190 rossa, 191 verde, 192 bianca, 193 e 194 `RED_BEACON` e `RED_BEACON_2`, 200-203 (e 88) formazione. Qui coincidono.
- `R\Scripts\Aircrafts\_Common\Damage.lua`: cercati uno per uno in tutte le liste `args = {..}`. 2, 38, 50, 190-197, 200, 208, 407, 408, 413, 414, 420-422, 472, 475, 476 non
  compaiono mai. Compaiono solo 120 e 123 (righe 2286 e 2289), danni delle pale di un elicottero, tabella che non usiamo. 134-136 sono riservati proprio alle ruote.
- 2 sterzo: `C-101.lua:159`, `F-4E.lua:1386`. 38 tettuccio: `F-15E.lua:800`, `F-4E.lua:1371`, `A-6E.lua:561`. 120 e 123 diruttori: `F-104.lua:265-266`, `F-4E.lua:1398-1399`
  (danni delle pale anche in AH-64D e CH-47F: non ci riguarda). 50 e 472: `F-15E.lua:892,910`, `AH-64D.lua:749,762`. 407 e 413: `Eagle_II.lua:306`.
- 195-197 non hanno un significato unico: A-10A, A-6E e AH-64D li usano per luci anticollisione, il C-130J 195 per altre luci. Sono sempre **luci**, mai danni o superfici: uso accettato.
- 208 e' il faro in A-10A, C-101, AV-8B. 420-422 e 475/476 non hanno un significato comune in `_Common`.

## 3. Argomenti dell'abitacolo

### 3.1 Regola unica

Per ogni comando con argomento `N` e sigla `ID`: comando = **3000 + N**, connettore `PNT_N`, oggetto mobile `SW_ID` (o quello esistente indicato), perno Empty
`PIV_ID`, voce `device_commands.ID`, parametro `OV10_SW_ID`. Nessun contatore. **Levette a molla (S+, S-, S3)**: il secondo lato, quello a molla, usa il comando **3400 + N** (rilascio compreso; blocco 3600-3999 riservato, i comandi oltre 3999 non arrivano ai dispositivi),
perche' DCS ritrova l'elemento dal comando e applica i limiti della prima azione che lo porta: con un comando solo il clic destro su START si fermava a 0 (volo del 28/12/2026; causa dedotta, DA PROVARE). Il dispositivo accetta i due numeri; tasti e pulsanti usano 3000 + N. Il gemello posteriore usa lo stesso argomento e lo stesso comando, con connettore `PNT_NR`.
Che due elementi con lo stesso comando si muovano insieme e che `performClickableAction` scelga quello giusto e' DA PROVARE: la funzione resta salva perche' il parametro si pubblica comunque.
Leva a quattro vie (216/217 e 364/365): due scatole **separate** sulla stessa leva, `PNT_216` e `PNT_364` in punta, `PNT_217` e `PNT_365` alla base; se si sovrappongono il clic e' ambiguo.
Il connettore e' figlio dell'oggetto mobile, con scala propria (mai 1); mezza misura o misura intera: DA PROVARE.

| Tipo | Elemento | `arg_lim` |
|---|---|---|
| T2, G | interruttore o guardia a 2 posizioni, resta (`class_type.TUMB`) | {0,1} |
| T3 | 3 posizioni, resta | {-1,1}, `cycle=false` |
| S3 | 3 posizioni, molla da entrambi i lati, 0 al rilascio: `arg_value` {-1,1}, `arg_lim` {{-1,0},{0,1}}, `stop_value` {0,0} (`A-10C` `clickabledata.lua:1378-1382`) | {-1,1} |
| S+ / S- | molla **solo** da +1 / **solo** da -1; l'altro lato resta: `class` TUMB + BTN, `stop_action` e `stop_value` 0 sul solo BTN (`A-10C` `clickabledata.lua:971-990`) | {-1,1}, un lato per azione |
| Rn | selettore a n posizioni, passo 1/(n-1) salvo indicazione; si legge con `floor(v/passo+0.5)` | {0, passo*(n-1)} |
| K | manopola 0..1 (`LEV`), in senso orario cresce | {0,1} |
| E | manopola senza fine (`LEV`, `relative`) | |
| B | pulsante, 1 premuto, 0 al rilascio | {0,1} |
| P | tira e spingi, 0 dentro, 1 fuori | {0,1} |

**Clic, regola unica (28/12/2026)**: destro = leva su, oppure avanti, a destra, in senso orario, fuori; sinistro = il contrario; ai fermi il clic non fa niente. `flip = true` in `controls.lua` dove la leva sale quando il valore scende. Il verso si misura sul modello: `tools/check_clicks.py`.
Animazione: levette asse 0, +1 = -20 gradi (in alto), -1 = +20; laterali asse 1, +1 = +20; manopole asse 2, orario = **negativo**; due assi = due nodi annidati.
Verso di volo "in alto" = verso il bordo alto del pannello, come nelle figure. I `class_type` li definisce DCS (`R\Scripts\Aircrafts\_Common\Cockpit\clickable_common.lua:14-24`): non ridefinirli.
Dispositivi: SYS = SYSTEMS, NAV = NAVCOM, WPN = WEAPON_SYSTEM, CM = COUNTERMEASURES.

### 3.2 Comandi cliccabili


**Avviamento, elettrico**

| Arg | ID | Disp. | Com. | Tipo | Posizioni | Freddo | Caldo |
|---|---|---|---|---|---|---|---|
| 200 | AIR_START_L | SYS | 3200 | T3 | +1 ON, 0 AUTO, -1 CRANK. Con la guardia 208 < 0.5 SYS pubblica 0 e rimette la leva a 0 | 0 | 0 |
| 201 | AIR_START_R | SYS | 3201 | T3 | come 200, guardia 209 | 0 | 0 |
| 202 | START_L | SYS | 3202 | S+ | +1 START (torna a 0), 0 RUN, -1 ABORT (resta) | 0 | 0 |
| 203 | START_R | SYS | 3203 | S+ | come 202 | 0 | 0 |
| 204 | INST_PWR | SYS | 3204 | T3 | +1 INV NO.1, 0 OFF, -1 INV NO.2 | 0 | 1 |
| 205 | BATTERY | SYS | 3205 | T3 | +1 EMERG, 0 ON, -1 OFF | -1 | 0 |
| 206 | GEN_L | SYS | 3206 | S3 | +1 RESET, 0 NORM, -1 TRIP (molla da entrambi i lati) | 0 | 0 |
| 207 | GEN_R | SYS | 3207 | S3 | come 206 | 0 | 0 |
| 208 | GUARD_AIR_L | SYS | 3208 | G | 0 chiusa, 1 aperta (0..90 gradi) | 0 | 0 |
| 209 | GUARD_AIR_R | SYS | 3209 | G | come 208 | 0 | 0 |

**Leve, carrello, flap, trim**

| Arg | ID | Disp. | Com. | Tipo | Posizioni | Freddo | Caldo |
|---|---|---|---|---|---|---|---|
| 130 | GEAR | SYS | 3130 | T2 | 1 giu', 0 su. Oggetti `Gear_lever`, `Gear_lever_rear`; dietro PNT_130R solo giu': `arg_value` {1,1}, `cycle=false` (il comando e' lo stesso, il dispositivo non puo' distinguerli) | 1 | 1 a terra, 0 in volo |
| 136 | COND_L | SYS | 3136 | R4 | 1 T.O./LAND, .667 NORMAL FLIGHT, .333 FUEL SHUT-OFF, 0 FEATHER. Oggetti `Condition_L_front/_rear` | .333 | 1 |
| 137 | COND_R | SYS | 3137 | R4 | come 136, `Condition_R_*` | .333 | 1 |
| 210 | PARK | SYS | 3210 | P | maniglia: 0 dentro, 1 tirata (0.05 m STIMA). Oggetto `Park_brake` | 1 | 0 |
| 211 | SEAT_ADJ | SYS | 3211 | S3 | +1 su, -1 giu' (nessun effetto sul punto di vista) | 0 | 0 |
| 215 | RUD_TRIM | SYS | 3215 | S3 | -1 NL, +1 NR; asse 1 (laterale) | 0 | 0 |
| 216 | ALT_ELEV | SYS | 3216 | S3 | +1 ND (in alto), -1 NU; Empty esterno, asse 0 | 0 | 0 |
| 217 | ALT_AIL | SYS | 3217 | S3 | -1 LWD, +1 RWD; leva figlia di 216, asse 1 | 0 | 0 |
| 218 | ALT_FLAPS | SYS | 3218 | S+ | +1 UP (torna), 0 HOLD, -1 DOWN (resta) | 0 | 0 |
| 219 | YAW_DAMP | SYS | 3219 | S- | +1 ON, 0 OFF, -1 TEST (torna); a terra si esclude da solo [1-29] | 0 | 1 |
| 220 | ALT_RUD | SYS | 3220 | S3 | -1 NL, +1 NR | 0 | 0 |
| 221 | TRIM_SEL | SYS | 3221 | T2 | 1 NORM, 0 ALT | 1 | 1 |
| 222 | FLAP | SYS | 3222 | R4 | 0 UP, .333 HOLD, .667 T/O, 1 DOWN. Oggetti `Flap_handle_front/_rear` (che siano collegate: STIMA) | 0 | 0 |
| 590 | STICK_HIDE_F | SYS | 3590 | T2 | barra davanti: 0 visibile, 1 nascosta (visibilita' nell'EDM). `PNT_590` sta dove si clicca la barra e **non** si nasconde con lei; l'argomento non lo muove | 0 | 0 |
| 591 | STICK_HIDE_R | SYS | 3591 | T2 | come 590, barra dietro, `PNT_591` | 0 | 0 |

**Carburante**

| Arg | ID | Disp. | Com. | Tipo | Posizioni | Freddo | Caldo |
|---|---|---|---|---|---|---|---|
| 223 | XFER_L | SYS | 3223 | T2 | 1 ON, 0 OFF | 0 | 1 |
| 224 | XFER_C | SYS | 3224 | T2 | 1 ON, 0 OFF | 0 | 1 |
| 225 | XFER_R | SYS | 3225 | T2 | 1 ON, 0 OFF | 0 | 1 |
| 226 | FUEL_SOV_L | SYS | 3226 | T2 | 1 SHUT OFF, 0 normale | 0 | 0 |
| 227 | FUEL_SOV_R | SYS | 3227 | T2 | come 226 | 0 | 0 |
| 228 | GAGE_SEL | SYS | 3228 | R3 | 0 FEED, .5 INT, 1 CTR EXT | .5 | .5 |
| 229 | GAGE_TEST | SYS | 3229 | B | 1 premuto | 0 | 0 |

**Cruscotto e prove**

| Arg | ID | Disp. | Com. | Tipo | Posizioni | Freddo | Caldo |
|---|---|---|---|---|---|---|---|
| 230 | TACAN_PWR | SYS | 3230 | T2 | 1 NORM, 0 ALT (sorgente c.a.) | 1 | 1 |
| 231 | GYRO_ERECT | SYS | 3231 | B | 1 premuto | 0 | 0 |
| 232 | LTS_TEST | SYS | 3232 | S3 | +1 WARN LTS, -1 FIRE DET (verso NON TROVATO: STIMA) | 0 | 0 |
| 343 | COMP_SET | NAV | 3343 | S3 | PUSH TO SET premuta e girata: +1 verso il segno + (orario, la prua cala), -1 verso il punto. Il modello si muove solo a +1 | 0 | 0 |
| 344 | RALT_KNOB | SYS | 3344 | K | 0 OFF, >0 acceso e altezza dell'indice | 0 | .05 |
| 425 | RALT_TEST | SYS | 3425 | B | PUSH TO TEST [7-2], sulla stessa manopola e sullo stesso connettore `PNT_344` | 0 | 0 |
| 298 | BARO | NAV | 3298 | E | il comando porta un incremento v: pressione + v/.05*.01 inHg (gain .05), limiti 28.10..31.00; dietro PNT_298R, stesso comando (una sola regolazione, dichiarato) | 29.92 | 29.92 |
| 300 | G_RESET | SYS | 3300 | B | 1 premuto | 0 | 0 |

**Armamento, sensore lato pilota**

| Arg | ID | Disp. | Com. | Tipo | Posizioni | Freddo | Caldo |
|---|---|---|---|---|---|---|---|
| 233 | MASTER_ARM | WPN | 3233 | T2 | 1 ON, 0 OFF | 0 | 0 |
| 234 | LASER_ENABLE | FLIR | 3234 | T2 | 1 ON, 0 OFF | 0 | 0 |
| 235 | FLIR_CMD | FLIR | 3235 | T3 | +1 NARROW, 0 WIDE, -1 OPERATOR | -1 | -1 |
| 236 | GUNS_L | WPN | 3236 | T2 | 1 READY, 0 SAFE | 0 | 0 |
| 237 | GUNS_R | WPN | 3237 | T2 | 1 READY, 0 SAFE | 0 | 0 |
| 238 | BOMB_ARM | WPN | 3238 | T3 | +1 NOSE & TAIL, 0 SAFE, -1 TAIL | 0 | 0 |
| 239 | STA_LW | WPN | 3239 | T3 | +1 FIRE, 0 SAFE, -1 DROP; stazione di progetto 6 | 0 | 0 |
| 240 | STA_1 | WPN | 3240 | T3 | come 239; stazione 1 | 0 | 0 |
| 241 | STA_2 | WPN | 3241 | T3 | come 239; stazione 2 | 0 | 0 |
| 242 | STA_3 | WPN | 3242 | T3 | come 239; stazione 3 | 0 | 0 |
| 243 | STA_4 | WPN | 3243 | T3 | come 239; stazione 4 | 0 | 0 |
| 244 | STA_5 | WPN | 3244 | T3 | come 239; stazione 5 | 0 | 0 |
| 245 | STA_RW | WPN | 3245 | T3 | come 239; stazione 7 | 0 | 0 |
| 246 | EMER_REL | WPN | 3246 | B | STORES EMER REL, 1 premuto | 0 | 0 |
| 247 | EMER_JETT | WPN | 3247 | P | EMER ST JETT, corsa 0.076 m [8-4]. Oggetto `Emer_jettison` | 0 | 0 |

**Luci**

| Arg | ID | Disp. | Com. | Tipo | Posizioni | Freddo | Caldo |
|---|---|---|---|---|---|---|---|
| 214 | EXT_MASTER | SYS | 3214 | T3 | +1 EXT LTS & LDG LTS, 0 EXT LTS, -1 OFF | -1 | 0 |
| 252 | ANTI_COLL | SYS | 3252 | T2 | 1 ON, 0 OFF | 0 | 1 |
| 253 | FORM | SYS | 3253 | T3 | +1 BRT, 0 OFF, -1 DIM | 0 | 0 |
| 254 | WING_TAIL | SYS | 3254 | T3 | +1 BRT, 0 OFF, -1 DIM | 0 | 1 |
| 255 | CONSOLES | SYS | 3255 | K | 0 OFF .. 1 | 0 | 0 |
| 256 | INSTRUMENTS | SYS | 3256 | K | 0 OFF .. 1 | 0 | 0 |
| 257 | FLT_INSTR | SYS | 3257 | K | 0 OFF .. 1 | 0 | 0 |
| 258 | FLOOD | SYS | 3258 | T3 | +1 BRT, 0 OFF, -1 DIM | 0 | 0 |
| 259 | HIGH_INT | SYS | 3259 | T2 | 1 ON, 0 OFF | 0 | 0 |
| 260 | STBY_COMP | SYS | 3260 | T2 | 1 ON, 0 OFF | 0 | 0 |
| 261 | INDEXER | SYS | 3261 | T2 | 1 MDM, 0 DIM | 1 | 1 |
| 338 | R_CONSOLES | SYS | 3338 | K | posto dietro, CONSOLE PANEL | 0 | 0 |
| 339 | R_INSTR | SYS | 3339 | K | posto dietro, INST PANEL | 0 | 0 |
| 288 | R_LTS_TEST | SYS | 3288 | B | WARN LTS TEST posteriore | 0 | 0 |

**Visore di mira**

| Arg | ID | Disp. | Com. | Tipo | Posizioni | Freddo | Caldo |
|---|---|---|---|---|---|---|---|
| 355 | SIGHT_DEPR | SYS | 3355 | K | 0..1 = 0..270 mil | 0 | 0 |
| 356 | SIGHT_BRT | SYS | 3356 | K | 0 OFF .. 1 | 0 | .7 |
| 357 | SIGHT_FIL | SYS | 3357 | T2 | 1 NO.1, 0 NO.2 | 1 | 1 |

**Contromisure AN/ALE-39 [7-17]**

| Arg | ID | Disp. | Com. | Tipo | Posizioni | Freddo | Caldo |
|---|---|---|---|---|---|---|---|
| 360 | CM_PWR | CM | 3360 | T3 | +1 FLARE SALVO, 0 ON, -1 OFF. A caldo ON: scelta di comodita' | -1 | 0 |
| 361 | CM_CHF | CM | 3361 | R4 | passo .333: O, S, P, R | 0 | .333 |
| 362 | CM_FLR | CM | 3362 | R8 | passo 1/7: O, S, M, O, P, G, O, R | 0 | .143 |
| 363 | CM_JMR | CM | 3363 | R4 | passo .333: O, S, P, R (nessun effetto: DCS non ha il carico) | 0 | 0 |
| 364 | CM_INIT_F | CM | 3364 | B | INITIATE FLARE (in alto); Empty esterno, asse 0; dietro PNT_364R | 0 | 0 |
| 365 | CM_INIT_CJ | CM | 3365 | S3 | -1 CHF, +1 JMR; leva figlia di 364, asse 1; dietro PNT_365R | 0 | 0 |

**Posto dietro, sensore**

| Arg | ID | Disp. | Com. | Tipo | Posizioni | Freddo | Caldo |
|---|---|---|---|---|---|---|---|
| 270 | FLIR_MODE | FLIR | 3270 | R6 | passo .2: OFF, STBY, MAN TRK, CPTR TRK, POS, FWD. A caldo STBY gia' raffreddato, come oggi in `flir.lua` | 0 | .2 |
| 271 | FLIR_FOV | FLIR | 3271 | T2 | 1 WIDE, 0 NAR | 1 | 1 |
| 272 | FLIR_POL | FLIR | 3272 | T2 | 1 WHT HOT, 0 BLK HOT | 1 | 1 |
| 273 | FLIR_GRAY | FLIR | 3273 | T2 | 1 ON, 0 OFF | 0 | 0 |
| 274 | FLIR_POS_AZ | FLIR | 3274 | K | az = (2v-1)*200 gradi | .5 | .5 |
| 275 | FLIR_POS_EL | FLIR | 3275 | K | el = 15 - 99v gradi | .15 | .15 |
| 276 | FLIR_GAIN | FLIR | 3276 | K | 0..1 | .5 | .5 |
| 277 | FLIR_LEVEL | FLIR | 3277 | K | 0..1 | .5 | .5 |
| 278 | FLIR_RTCL | FLIR | 3278 | K | 0..1 | .5 | .5 |
| 279 | FLIR_FOCUS | FLIR | 3279 | R5 | passo .25; vale solo con FOV NAR [8-16] | 0 | 1 |
| 280 | LASER_ARM | FLIR | 3280 | T2 | 1 ARM, 0 OFF | 0 | 0 |
| 281 | RANGE_DISP | FLIR | 3281 | K | luminosita' delle cifre | .7 | .7 |
| 282 | VIDEO_PWR | FLIR | 3282 | T2 | 1 ON, 0 OFF | 0 | 1 |
| 283 | VIDEO_BRT | FLIR | 3283 | K | 0..1 | .7 | .7 |
| 284 | VIDEO_CON | FLIR | 3284 | K | 0..1 | .7 | .7 |
| 423 | PLT_BRT | FLIR | 3423 | K | schermo del pilota, BRT [8-12] | .7 | .7 |
| 424 | PLT_CTRS | FLIR | 3424 | K | schermo del pilota, CTRS [8-12] | .7 | .7 |
| 285 | FLIR_DEPR | FLIR | 3285 | K | 0..1 = 0..57 gradi (995 mils) | 0 | 0 |
| 286 | TRACK_SENS | FLIR | 3286 | R10 | passo 1/9: 0,4,5,6,7,8,9,10,11,12 | 0 | 0 |
| 287 | INV3_CB | FLIR | 3287 | P | interruttore NO.3 INV: 0 dentro, 1 tirato | 0 | 0 |
| 385 | FLIR_BIT | FLIR | 3385 | B | BIT ON, prova dell'impianto [8-9]; la spia e' la faccia del tasto (394) | 0 | 0 |
| 386 | FLIR_SYSGO | FLIR | 3386 | B | SYS GO, premuto si spegne [8-9] (spia 395) | 0 | 0 |
| 387 | LRD_TST | FLIR | 3387 | B | TST dell'LRD CODE GENERATOR: ogni pressione ON / OFF [8-15] (spie 401-404) | 0 | 0 |
| 325 | CODE_1 | FLIR | 3325 | R10 | passo .1; il valore e' la cifra; prima cifra fissa a 1 | .1 | .1 |
| 326 | CODE_2 | FLIR | 3326 | R10 | passo .1 | .6 | .6 |
| 327 | CODE_3 | FLIR | 3327 | R10 | passo .1 | .8 | .8 |
| 328 | CODE_4 | FLIR | 3328 | R10 | passo .1 | .8 | .8 |

**TACAN e UHF**

| Arg | ID | Disp. | Com. | Tipo | Posizioni | Freddo | Caldo |
|---|---|---|---|---|---|---|---|
| 307 | TCN_TENS | NAV | 3307 | R13 | passo 1/12: decine 0..12 | 0 | 0 |
| 308 | TCN_UNITS | NAV | 3308 | R10 | passo .1: unita' 0..9 | .1 | .1 |
| 309 | TCN_FUNC | NAV | 3309 | R4 | 0 OFF, .333 REC, .667 T/R, 1 A/A | 0 | .667 |
| 310 | TCN_VOL | NAV | 3310 | K | 0..1 | .5 | .5 |
| 316 | UHF_MHZ10 | NAV | 3316 | R18 | passo 1/17: 22..39 | .471 | .471 |
| 317 | UHF_MHZ1 | NAV | 3317 | R10 | passo .1: 0..9 | .5 | .5 |
| 318 | UHF_KHZ | NAV | 3318 | R20 | passo 1/19: .00...95 | 0 | 0 |
| 319 | UHF_PRESET | NAV | 3319 | R20 | passo 1/19: canale 1..20 | 0 | 0 |
| 321 | UHF_MODE | NAV | 3321 | R3 | 0 PRESET, .5 MAN, 1 GD XMIT | .5 | .5 |
| 322 | UHF_FUNC | NAV | 3322 | R4 | 0 OFF, .333 T/R, .667 T/R+G, 1 ADF | 0 | .333 |
| 323 | UHF_VOL | NAV | 3323 | K | 0..1 | .5 | .5 |
| 324 | UHF_SQ | NAV | 3324 | T2 | 1 ON, 0 OFF | 0 | 0 |

**Minori: per ultimi. "nf" = nessuna funzione, l'hint finisce con "(no function)"**

| Arg | ID | Disp. | Com. | Tipo | Posizioni | Freddo | Caldo |
|---|---|---|---|---|---|---|---|
| 248 | AM_SEL | SYS | 3248 | T2 | amperometro: 1 NO.1 GEN (sinistro), 0 NO.2 GEN | 1 | 1 |
| 249 | BLEED_L | SYS | 3249 | T2 | 1 NORM, 0 EMERG OFF | 1 | 1 |
| 250 | BLEED_R | SYS | 3250 | T2 | 1 NORM, 0 EMERG OFF | 1 | 1 |
| 251 | PITOT_HEAT | SYS | 3251 | T2 | 1 ON, 0 OFF (solo carico elettrico) | 0 | 0 |
| 262 | TEMP | SYS | 3262 | P | 0 dentro .. 1 fuori: toglie coppia [1-37] | 0 | 0 |
| 263 | RAM_AIR | SYS | 3263 | P | nf | 0 | 0 |
| 264 | CKPT_AIR | SYS | 3264 | P | nf | 0 | 0 |
| 265 | WIPER | SYS | 3265 | T3 | +1 ON, 0 OFF, -1 PARK | 0 | 0 |
| 266 | WIPER_FAST | SYS | 3266 | T2 | 1 FAST, 0 SLOW | 0 | 0 |
| 289 | COMP_SLAVE | NAV | 3289 | T2 | 1 SLAVED, 0 FREE (precessione terrestre; deriva meccanica NON TROVATA: 0) | 1 | 1 |
| 346 | SEAT_PINS | SYS | 3346 | T2 | 0 inserite, 1 tolte; solo estetica | 0 | 1 |
| 347 | LOCK_FL | SYS | 3347 | T2 | maniglia porta: 0 chiusa, 1 aperta; apre la sua porta | 1 | 0 |
| 348 | LOCK_FR | SYS | 3348 | T2 | come 347 | 1 | 0 |
| 349 | LOCK_RL | SYS | 3349 | T2 | come 347 | 1 | 0 |
| 350 | LOCK_RR | SYS | 3350 | T2 | come 347 | 1 | 0 |
| 374 | PTT_PUMP | SYS | 3374 | B | spia da premere: HYD PUMP [3-8] | 0 | 0 |
| 375 | PTT_HYDP | SYS | 3375 | B | spia da premere: HYD PRESS | 0 | 0 |
| 376 | PTT_TRIM_R | SYS | 3376 | B | spia da premere: trim neutro RUD [1-31] | 0 | 0 |
| 377 | PTT_TRIM_A | SYS | 3377 | B | spia da premere: trim neutro AIL | 0 | 0 |

Eccezione: `BARO` pubblica `OV10_BARO` in inHg e non `OV10_SW_BARO`.

### 3.3 Strumenti e luci nuovi (`gauge()` in `mainpanel_init.lua`)

| Arg | Parametro | Campo | Scrive | Significato |
|---|---|---|---|---|
| 38, 87 | OV10_DOOR_FR, _FL | 0..0.9 | DLL | porte davanti, destra e sinistra: stessi numeri e valori dell'esterno |
| 426, 427 | OV10_DOOR_RR, _RL | 0..0.9 | DLL | porte dietro, destra e sinistra |
| 108 | OV10_VOLT | 0..1 | DLL | voltmetro, V/30 (barra primaria) |
| 109 | OV10_AMP | 0..1 | DLL | amperometro, 0..400 A (scala STIMA), generatore scelto da AM_SEL |
| 116 | OV10_OAT | 0..1 | DLL | aria esterna, (T+70)/110, T in C |
| 117 | OV10_GMAX | 0..1 | DLL | lancetta massima, (g+4)/14 |
| 122 | OV10_BDHI_1 | 0..1 | NAV | lancetta 1 (ADF), relativa alla prua, 0..360 |
| 123 | OV10_BDHI_2 | 0..1 | NAV | lancetta 2 (TACAN), relativa |
| 124 | OV10_CLK_H | 0..1 | NAV | ore (la lancetta esiste gia') |
| 125 | OV10_CLK_M | 0..1 | NAV | minuti (esiste gia') |
| 127 | OV10_GMIN | 0..1 | DLL | lancetta minima |
| 131 | OV10_BDHI_FLAG | 0..1 | NAV | 1 = distanza valida, bandierina scostata |
| 142 | OV10_NWS | 0..1 | DLL | pulsante STEER dell'impugnatura (`Grip_nws`, esiste gia') |
| 290-293 | OV10_BARO_D1..D4 | 0..1 | NAV | tamburi della pressione, dalla cifra piu' alta. Servono entrambi i posti |
| 301-303 | OV10_DME_1..3 | 0..1 | NAV | distanza TACAN, centinaia, decine, unita' (nmi) |
| 304-306 | OV10_TCN_D1..D3 | 0..1 | NAV | canale, centinaia, decine, unita' |
| 311-315 | OV10_UHF_D1..D5 | 0..1 | NAV | frequenza, 5 cifre |
| 320 | OV10_UHF_CH | 0..1 | NAV | finestrella del canale preselezionato, (n-1)/19 |
| 330 | OV10_LT_CONS | 0..1 | DLL | EMISSIVE: console davanti |
| 331 | OV10_LT_INST | 0..1 | DLL | EMISSIVE: strumenti motore e scritte |
| 332 | OV10_LT_FLT | 0..1 | DLL | EMISSIVE: strumenti di volo |
| 333 | OV10_LT_FLOOD | 0..1 | DLL | LIGHT_POWER: riflettori rossi |
| 334 | OV10_LT_HIGH | 0..1 | DLL | LIGHT_POWER: luci bianche |
| 335 | OV10_LT_RCONS | 0..1 | DLL | EMISSIVE: console dietro, FLIR, laser |
| 336 | OV10_LT_RINST | 0..1 | DLL | EMISSIVE: strumenti dietro |
| 340 | OV10_IDX_SLOW | 0..1 | DLL | indicatore d'avvicinamento, lampada alta (ordine STIMA) |
| 341 | OV10_IDX_ON | 0..1 | DLL | lampada centrale |
| 342 | OV10_IDX_FAST | 0..1 | DLL | lampada bassa |
| 345 | OV10_RALT_BUG | 0..1 | DLL | indice della quota minima, stessa scala dell'arg 107 |
| 351-353 | OV10_MILS_1..3 | 0..1 | FLIR | contatore MILS posteriore |
| 409 | OV10_COMP_ANN | -1..1 | DLL | annunciatore della bussola: +1 = indice sul +, la rosa segna troppo. Serve l'EDM con la parte mobile (blender/scripts/cockpit_controls.py, `ringlet`) | bussola |
| 384 | OV10_SLIP | -1..1 | DLL | palline dello sbandamento (cruscotto, mirino, posto dietro): +1 = a destra, 14 gradi di verticale apparente |
| 354 | OV10_STBY_COMP | 0..1 | DLL | rosa della bussola di riserva, prua magnetica 0..360, cogli errori di virata e d'accelerazione |
| 366-371 | OV10_CM_D1..D6 | 0..1 | CM | PAYLOADS REMAINING: CHF, FLR, JMR, due cifre ciascuno |
| 378 | OV10_ADI_FLAG | 0..1 | DLL | bandierina OFF dell'orizzonte, 1 = visibile |
| 379 | OV10_RALT_FLAG | 0..1 | DLL | bandierina del radar altimetro, 1 = visibile |
| 380 | OV10_AOA_FLAG | 0..1 | DLL | bandierina dell'indicatore AOA, 1 = visibile |
| 381 | OV10_L_RALT | 0..1 | DLL | EMISSIVE: spia LOW del radar altimetro |
| 382 | OV10_LT_SCOMP | 0..1 | DLL | EMISSIVE: luce rossa della bussola di riserva, da STBY_COMP (260) [1-37] |
| 388-395 | OV10_L_NOTRDY, _COOL, _RCVR, _OTEMP, _SERVO, _PSFAIL, _BIT, _SYSGO | 0..1 | FLIR | EMISSIVE: spie del pannello FLIR [8-9, 8-10] |
| 396 | OV10_L_LRDF | 0..1 | FLIR | EMISSIVE: LRD FAIL del pannello laser [8-13] |
| 397-404 | OV10_L_DES, _LOWP, _CODEF, _RNGF, _TST, _TOFF, _TON, _TGO | 0..1 | FLIR | EMISSIVE: LRD CODE GENERATOR [8-15] |
| 405, 406 | OV10_L_STAT, OV10_L_STAT_P | 0..1 | FLIR | EMISSIVE: STATUS verde dello schermo dell'osservatore e del pilota [8-10, 8-12] |

Riservati: 294-297 (altimetro posteriore con regolazione propria, oggi non si fa), 299, 337 (luce di servizio), 372, 373. Primo numero libero: vedi in fondo.
Connettori senza argomento, solo per le pagine: `PNT_SIGHT_CENTER`, `PNT_SIGHT_DOWN`, `PNT_SIGHT_RIGHT` (visore), piu' i nove `PNT_FLIR_*` e
`PNT_LASER_RANGE_*` di oggi.

### 3.4 Argomenti gia' in uso, invariati

| Arg | Parametro | Campo |
|---|---|---|
| 100, 101, 102, 179 | OV10_ASI (40..400 kt), ALT100, ALT1000, ALT10K | 0..1 |
| 103, 104, 105, 106, 107 | OV10_VSI (+-6000 ft/min), ADI_PITCH, ADI_BANK, HSI, RALT | -1..1 le prime tre, poi 0..1 |
| 110-115 | OV10_TQ_L/R, RPM_L/R (0..120 %), EGT_L/R (0..1200 C) | 0..1 |
| 118, 119, 120 | OV10_OIL_L/R (0..200 psi), OV10_FUEL (oggi 0..1600 lb; previsto 0..1800 lb, STIMA, scala e DLL insieme) | 0..1 |
| 121, 126, 128, 129, 139 | OV10_TURN, OV10_G ((g+4)/14), OV10_FLAPS, OV10_AOA (0..30 unita'), OV10_TRIM_E | TURN e TRIM_E -1..1 |
| 132-135, 138 | OV10_STICK_PITCH/ROLL, THROTTLE_L/R, PEDALS (qui si somma il tremito dell'avviso di stallo) | |
| 140, 141, 143-147 | OV10_TRIGGER, PICKLE, HAT_PITCH, HAT_ROLL, BRAKE_L, BRAKE_R, OV10_FLIR_FIRE | |
| 148-178 | spie `OV10_L_<nome>`, ordine di `OV10_LAMPS` in `ov10_lights.h` | 0..1; con le luci interne accese le ambra e verdi scendono a OV10_LT_DIM |
| 440, 441 | OV10_BREAK_F, OV10_BREAK_R: vetro del tetto rotto, copia degli argomenti esterni (`systems.lua`); con 441 oltre 0.05 sparisce anche il sedile dell'osservatore | 0..1 |
| 180, 181, 182 | OV10_RPM1_L/R, OV10_GEAR_IND (0 su, .5 barrato, 1 giu') | 0..1 |

**136 e 137 cambiano chiavi**: da 0/.5/1 a 0/.333/.667/1. Modello, elementi, DLL e `tools/check_levers.py` nella stessa consegna.

## 4. Comandi

### 4.1 Tasti gia' esistenti (numeri fissi) e gestore dopo il passaggio

| Comandi | Gestore con `OV10_SW_ALIVE` = 1 | Con ALIVE = 0 |
|---|---|---|
| 10001-10004 manette e inversione, 10005 TrimReset | DLL | DLL |
| 10006, 10007, 10008; iCommand 72, 145, 146 (flap) | SYS -> 222 (0, .667, 1; i passi saltano HOLD) | DLL |
| iCommand 68, 430, 431 (carrello) | SYS -> 130; "su" ignorato con WOW, come oggi | DLL |
| 10057, 10058, 10059 (condizione) | SYS -> 136 e 137 | DLL |
| 10060, 10061 (LTS TEST) | SYS -> 232 | DLL |
| iCommand 309-314 (avvia e spegni) | SYS: sequenza automatica (cap. 6.4) | DLL, come oggi |
| 10020 MasterArm | WPN -> 233 | WPN |
| 10021-10024 grilletto e sgancio | WPN; la DLL li legge **solo** per muovere 140 e 141 (unica doppia lettura ammessa) | uguale |
| 10025 JettisonStores | WPN -> 246 | WPN |
| 10040-10056 FLIR e laser | FLIR, muovendo 234, 235, 270-272, 274, 275, 280, 285 | FLIR |
| iCommand 93-96, 98, 99 e TrimStop (215, `A-10C` `command_defs.lua:199`) | DLL, con passo proporzionale al tempo; attivi solo con TRIM_SEL = 1 | DLL |
| iCommand 74, 75, assi 2001-2006, 2101, 2112, 2113 | DLL | DLL |
| iCommandPlaneEject | DCS; si aggiunge solo l'assegnazione `defaultDeviceAssignmentFor("plane_eject")` | DCS |

### 4.2 Tasti nuovi

| N. | `Keys.` | Gestore | Effetto |
|---|---|---|---|
| 10062 | SteerOn | DLL | premuto: sterzo del ruotino; scrive OV10_NWS (arg 142) |
| 10063 | SteerOff | DLL | rilasciato |
| 10064 | StationNext | WPN | sceglie la stazione successiva (solo selezione, messaggio a schermo) |
| 10065 | StationMode | WPN | sulla stazione scelta: SAFE, DROP, FIRE -> 239..245 |
| 10066 | ExtLtsMaster | SYS | ciclo -1, 0, +1 -> 214 |
| 10067 | WingTailLts | SYS | ciclo 0, -1, +1 -> 254 |
| 10068 | AntiColl | SYS | commuta -> 252 |
| 10069 | FormLts | SYS | ciclo 0, -1, +1 -> 253 |
| 10070 | XferL | SYS | commuta -> 223 |
| 10071 | XferC | SYS | commuta -> 224 |
| 10072 | XferR | SYS | commuta -> 225 |
| 10073 | ParkingBrake | SYS | commuta -> 210 |
| 10074 | Canopy | SYS | muove le quattro maniglie 347-350: chiude se una porta e' aperta, altrimenti le apre tutte. Senza SYSTEMS lo esegue la DLL |
| 10075 | EmerJettHandle | WPN | -> 247 |
| 10076 | DispenseChaff | CM | come INITIATE CHF -> 365 a -1 |
| 10077 | DispenseFlare | CM | come INITIATE FLARE -> 364 |
| 10078 | FlareSalvo | CM | -> 360 a +1 |
| 10079 | IntLtsCycle | SYS | 0, .35, .7, 1 -> 255, 256, 257 insieme |
| 10080 | SightBrightUp | SYS | +.1 -> 356 |
| 10081 | SightBrightDown | SYS | -.1 -> 356 |
| 10082 | SightDepressUp | SYS | +5 mil -> 355 |
| 10083 | SightDepressDown | SYS | -5 mil -> 355 |
| 10084 | YawDamper | SYS | commuta ON/OFF -> 219 |
| 10085 | SteerMode | DLL | sterzo solo col pulsante / coi pedali fino a 25 kt (sotto 20 riprende) |
| 10086 | GunsReady | WPN | commuta insieme -> 236 e 237 (nascono SAFE: senza tasto le armi non sparerebbero finche' manca il 3D) |
| 10087 | BombArm | WPN | ciclo 0, +1, -1 -> 238 |
| 10088 | CmPower | CM | commuta OFF/ON (-1, 0) -> 360 |
| 10094, 10095 | ReverseOnL, ReverseOnR | DLL | inversione di una leva sola (tenuto); la manetta di quel motore fa da leva d'inversione [ND 3-14] |
| 10096, 10097 | ReverseOffL, ReverseOffR | DLL | rilascio dei due sopra |
| 10098, 10099 | IcsXmitNext, IcsXmitPrev | NAV | ICS_XMIT alla posizione dopo o prima, coi fermi |
| 10107 | CargoDoorOff | DLL | smonta e rimonta il portellone di carico, solo a terra da fermi |
| 10108 | JumpSignal | WPN | luce verde di lancio -> OV10_JUMP = 1; si spegne da sola dopo 15 s [STIMA]; mai a terra, a portellone montato o senza batteria |
| 10109 | JumpReady | WPN | luce ambra -> OV10_JUMP = 0.5 |
| 10110 | FlirSlewUpOff | FLIR | toglie il solo tasto su; 10046 `FlirSlewStop` li toglie tutti |
| 10111 | FlirSlewDownOff | FLIR | toglie il solo tasto giu'; 10046 `FlirSlewStop` li toglie tutti |
| 10112 | FlirSlewLeftOff | FLIR | toglie il solo tasto sinistra; 10046 `FlirSlewStop` li toglie tutti |
| 10113 | FlirSlewRightOff | FLIR | toglie il solo tasto destra; 10046 `FlirSlewStop` li toglie tutti |
| 10100 | IffMasterNext | NAV | posizione dopo -> 564; con la manopola spinta si ferma su NORM |
| 10101 | IffMasterPrev | NAV | posizione prima -> 564 |
| 10102 | IffIdentOn | NAV | IDENT finche' il tasto e' premuto -> 574 |
| 10103 | IffIdentOff | NAV | lascia IDENT |
| 10104 | IffEmer | NAV | tira MASTER e lo porta su EMER -> 565, 564; ripremuto torna su NORM |
| 10105 | IffMode4 | NAV | commuta MODE 4 -> 575 |
| 10106 | FlirCptrTrk | FLIR | MODE su CPTR TRK e FLR CMD su OPERATOR -> 270, 235 |
| 10120, 10121 | MicXmitOn, MicXmitOff | NAV | microfono sulla manetta su XMIT finche' il tasto e' premuto [ND 7-4] -> `OV10_MIC` 1: voce di DCS (`fm/src/radio.cpp`) e SRS |
| 10122, 10123 | MicIcsOn, MicIcsOff | NAV | microfono su ICS finche' il tasto e' premuto -> `OV10_MIC` 2: interfono di SRS |
| 10125 | SeatDefault | SYS | riporta l'occhio alla posizione di partenza (491) |
| 10124 | MicMenu | NAV | apre il menu radio di DCS: `OV10_MENU` = 1 a `fm/src/radio.cpp`, che preme il microfono dell'interfono; `dispatch_action(nil, 179)` solo di riserva, se `OV10_MENU_OK` non e' 1 |
| 10116 | StickHide | SYS | nasconde o mostra le due barre -> 590, 591 |
| 10117 | ReverseToggle | SYS | inversione a scatto: manda alla DLL 10003, alla pressione dopo (o al distacco) 10004. Comando nostro mandato con `dispatch_action`: DA PROVARE in DCS |

Assi (joystick, dispositivo SYSTEMS): **10090** `CondAxis`, **10091** `CondAxisL`, **10092** `CondAxisR`, -1 (avanti) = T.O./LAND, +1 = NORMAL FLIGHT; non arrivano mai a FUEL SHUT-OFF. Assi del FLIR (joystick, dispositivo FLIR): **10114** `FlirSlewAxisH`, + a destra, e **10115** `FlirSlewAxisV`, -1 (avanti) = in su. I dispositivi li ascoltano tutti (`listen_command`) e li leggono solo con `axis_value(comando, valore)` di `switches.lua`: alla DLL arrivano come **dispositivo + 0.25 + x/8**, e cosi' anche alla Lua (dedotto dal volo del 28/12/2026: a levetta ferma la torretta correva a comando pieno, 20 gradi/s; da confermare con le righe `OV-10 ASSE` di dcs.log); un valore entro -1..1 vale com'e'. Primo libero: **10107**, tranne 10110-10117. Il registro degli ingressi della DLL copre 10000-10199. Combinazioni gia' controllate libere: `L` ExtLtsMaster, `S` tenuto
SteerOn/SteerOff, `RCtrl+B` ParkingBrake, `LCtrl+C` Canopy, `LAlt+LShift+L` LTS TEST (oggi `LAlt+L`, in conflitto con la torcia dei tasti comuni).
Ogni tasto nuovo va in tastiera e joystick. Chi: DCS scrive `Input`, ABITACOLO `command_defs.lua` e i dispositivi, VOLO la DLL.
Un `Keys.X` assente in `command_defs.lua` diventa nil nei profili: chi arriva per primo fra DCS e ABITACOLO vi copia **l'intera** tabella 4.2.

### 4.3 `device_commands`

Tabella in `command_defs.lua`: `device_commands.<ID> = 3000 + arg`, scritta per esteso con le voci di 3.2, senza contatore. Campo usato 3130-3377.
`dev:listen_command` serve solo per i `Keys`: i comandi degli elementi arrivano da soli al dispositivo indicato (`A4` `Systems/engine.lua` ne gestisce sei senza ascoltarli).

## 5. Parametri dell'abitacolo

Tutti numeri, prefisso `OV10_`. Restano validi quelli di oggi (3.4) e `OV10_GEAR_LEVER`, `OV10_COND_L/R`, che la DLL continua a scrivere anche senza `gauge()`.

| Parametro | Scrive | Legge | Unita' e campo |
|---|---|---|---|
| OV10_SW_ALIVE | SYS, a ogni `update()` | DLL | 0/1 |
| OV10_FM_SYS | DLL | tutti i dispositivi (cap. 1.5) | 0/1 |
| OV10_RPM_L, _R (esistenti) | DLL | sequenza d'avviamento, suoni | giri/1.2: 10 % = .0833, 50 % = .4167 |
| OV10_TONE_TIT | DLL | suoni | 0/1: tono di sovratemperatura sopra 1125 C, spento 6 C sotto, e con WARN LTS; barra MAIN [1-15, 3-8] |
| OV10_SW_`<ID>` | il dispositivo di 3.2, per **tutti** i suoi ID | DLL, pagine, altri dispositivi | valore dell'argomento |
| OV10_BUS_BAT, _MAIN, _PRI, _SEC, _MON | DLL | FLIR, WPN, NAV, CM, pagine | 0/1, barre in c.c. |
| OV10_BUS_ACP, _ACM | DLL | NAV, pagine | 0/1, c.a. primaria e monitor |
| OV10_BUS_ARM | DLL | WPN | 0/1 = MON e SW_MASTER_ARM e leva carrello su |
| OV10_VOLT, OV10_AMP | DLL | strumenti; SYS legge AMP | V/30, A/400 |
| OV10_WOW | DLL | WPN, CM, NAV, suoni | 0/1, ruota principale **sinistra** a terra |
| OV10_GEAR_POS | DLL | FLIR (laser: carrello su **e bloccato**), suoni | 0 su e bloccato .. 1 giu' e bloccato |
| OV10_CANOPY | DLL | suoni | 0..0.9, la porta piu' aperta delle quattro |
| OV10_NWS | DLL | arg 142 | 0/1 |
| OV10_PARK_SET | DLL | SYS: **solo sul passaggio da 1 a 0** rimette dentro la maniglia 210 (alla nascita vale ancora 0) | 0/1 |
| OV10_AOA_UNITS | DLL | pagine, suoni | unita' 0..30 |
| OV10_PROP_L, _PROP_R | DLL | SYS | elica: 0 libera, 1 sui blocchi di passo piatto, 2 in bandiera a motore spento [ND 1-19] |
| OV10_SW_PROPS_L, _SW_PROPS_R | SYS | DLL | 1 = porta tu la leva di potenza in inversione (solo a terra): sblocco dopo l'avviamento da tasto, bandiera da togliere, arresto da tasto |
| OV10_SHAKER | DLL | suoni | 0/1 |
| OV10_CREAK | DLL | suoni | 0..1, scricchiolio oltre il limite di g d'impiego |
| OV10_CRACK | DLL | suoni | conta gli schianti (ala storta o staccata) |
| OV10_SND_ROLL | DLL | suoni | velocita' al suolo in centinaia di nodi, 0 senza ruote a terra |
| OV10_SND_TOUCH, OV10_SND_TOUCH_V | DLL | suoni | conta degli appoggi, una per gamba; forza dell'ultimo, 0.04..1 = velocita' verticale / 5.73 m/s |
| OV10_SND_START_L, OV10_SND_START_R | DLL | suoni | 0/1, motorino inserito |
| OV10_SND_IGN_L, OV10_SND_IGN_R | DLL | suoni | 0/1, candela |
| OV10_SND_LIT_L, OV10_SND_LIT_R | DLL | suoni | 0/1, fiamma |
| OV10_SND_BUFFET | DLL | suoni | 0..1, scuotimento dell'aria (scia, oltre i limiti, porte) / 0.4 |
| OV10_SND_RAIN | DLL | suoni | 0..1, `precipation` di `ed_fm_set_clouds_density`; 0 sotto zero, se DCS non la manda o dopo 2 s senza un dato valido |
| OV10_SND_GUNS | WPN | DLL: vibrazione | 0 = nessun fuoco, 1 = M60C, + 1.8 per ogni SUU-11, + 4.3 per ogni GPU-2/A (STIMA) |
| OV10_SND_ROCKETS | WPN | DLL: vibrazione | conta dei razzi e dei missili partiti |
| OV10_IDX_SLOW, _ON, _FAST | DLL | lampade 340-342 | 0..1 |
| OV10_LT_CONS, _INST, _FLT, _FLOOD, _HIGH, _RCONS, _RINST, _SCOMP | DLL | arg 330-336 e 382 | 0..1 |
| OV10_LT_DIM | DLL | pagine (le spie le scala gia' la DLL) | 0.25 STIMA .. 1 |
| OV10_SLIP, OV10_OAT, _GMAX, _GMIN, _RALT_BUG, _STBY_COMP, _COMP_ANN, _ADI_FLAG, _RALT_FLAG, _AOA_FLAG, _L_RALT | DLL | strumenti | 3.3 |
| OV10_MAG_OK, _VAR, _DIP, _LAT | NAV, ogni secondo | DLL: bussole | 1 = i tre valori valgono (la DLL lo azzera alla partenza); gradi: griglia - magnetica, + a est; inclinazione del campo; latitudine |
| OV10_BARO | NAV | DLL: la quota indicata usa questa pressione | **inHg**, 28.10..31.00; se < 1 la DLL usa 29.92 |
| OV10_BARO_D1..4, _CLK_H, _CLK_M, _BDHI_*, _DME_*, _TCN_D*, _UHF_* | NAV | strumenti | 3.3 |
| OV10_ALT_FLAG | DLL | arg 589 | 1 = bandierina OFF dell'altimetro davanti: encoder senza c.a. [7-15]. Barra PRIMARIA c.a. STIMA: FO-2 e l'elenco dei fusibili non nominano l'encoder |
| OV10_DOOR_OFF | DLL | FLIR, SYS | 1 = portellone di carico smontato per i lanci (argomento esterno 437): FLIR spento |
| OV10_DOOR_GROUND | DLL | SYS | 1 = le porte si possono aprire: peso sulle ruote, oppure fermo a terra di pancia |
| OV10_JUMP | WPN | DLL: argomento 438 | 0 spente, 0.5 ambra, 1 verde |
| OV10_PROP_DOOR_OFF | SYS | DLL | 1 = casella `CargoDoorRemoved` dell'editor; vale una volta, alla partenza |
| OV10_STA_DOOR | WPN | DLL | 1 = `{OV10_DOOR_OFF}` sulla stazione 8 (finestra di riarmo): la DLL smonta o rimonta il portellone quando cambia; si rimonta solo a terra |
| OV10_IFF_CAUT | NAV | DLL: spia IFF | 0/1 |
| OV10_LASER_CODE | FLIR | armi, pagine | 1000..1999, nascita 1688 |
| OV10_MILS_1..3 | FLIR | arg 351-353 | 0..1 |
| OV10_CM_D1..6 | CM | arg 366-371 | 0..1 |
| OV10_CM_CHAFF, OV10_CM_FLARE | CM | messaggi | cartucce rimaste |
| OV10_TANK_L, _C, _R | WPN | DLL | 1 se sul pilone 6, 3, 7 c'e' un serbatoio (anche vuoto), 0 se sganciato |
| OV10_STORES_DI, OV10_WING_PYLONS | WPN (esistenti) | DLL | indice di resistenza, 0/1 |
| OV10_STORES_DI_Y | WPN | DLL | somma di indice x distanza laterale in metri, + a destra: momento d'imbardata, + = muso a destra |
| OV10_AIM9_TONE | WPN | SOUND_SYSTEM | 0 muto, 1 cercatore acceso, 2 bersaglio agganciato (da WS_IR_MISSILE_LOCK di DCS) |
| OV10_MASTER_ARM | WPN (esistente) | per compatibilita'; uguale a OV10_SW_MASTER_ARM | 0/1 |
| OV10_FLIR_* | FLIR (esistenti) | DLL, pagine | come oggi |
| OV10_FLIR_TAG, _TAG_OBS | FLIR | pagine | scritta del modo, aiuto nostro: 0 niente, 1 STBY, 2 MAN TRK, 3 CPTR TRK, 4 POS, 5 FWD, 6 PILOT (comando al pilota) |
| OV10_FLIR_WAIT_M, _WAIT_S | FLIR | pagine | minuti e secondi alla fine di COOLING, sotto NOT TIMED OUT; aiuto nostro |

La DLL cerca i parametri **per nome e per ID**, una volta sola; se una maniglia manca usa il valore "caldo".

## 6. Conflitti fra gli ordini di lavoro: decisione e meta' di ciascuno

**6.1 Luci esterne.** ABITACOLO: interruttori 214, 252, 253, 254 e loro tasti. VOLO: calcolo e scrittura di 190-197, 200, 208 in
`ed_fm_set_draw_args_v2`. ASPETTO: per ogni lampada tre cose nell'EDM sullo stesso argomento: vetro emissivo, alone (Fake Omni o Fake Spot) e luce vera (Omni o Spot), costruiti
all'esportazione da `blender/scripts/exterior_lights.py` sui vetri misurati. DCS: `lights_data` solo con `argumentlight` e `argnatostrobelight`, per l'IA. **Rivisto il 28/12**: prima
era il contrario (niente luci nell'EDM, `omnilight` nel Lua), ma `lights_data` per l'aereo del giocatore non disegna niente e di notte si vedevano solo i vetri, come puntini.
Un `omnilight` o `spotlight` in piu' darebbe all'IA la luce doppia. Il lampo del 193 e 194 lo scrive la DLL; per l'IA il periodo sta in `lights_data` e deve essere lo stesso.
Alla nascita a caldo ANTI COLL e WING & TAIL sono accese (BRT), faro e formazione spenti; a freddo tutto spento; il tasto d'avviamento le accende, l'arresto le spegne.
Le luci vere non fanno ombra: la portata si ferma prima dell'abitacolo. Controllo: `tools/check_ext_lights.py` (Blender), lettore `tools/edm_lights.py`.
Logica [1-35, 1-37, FO-2]: tutto richiede SEC e EXT_MASTER >= 0; faro solo con EXT_MASTER = +1, **senza condizione sul carrello**. Le tre luci d'avvicinamento fanno
eccezione: barra PRI, carrello giu' e bloccato, WOW 0, accese anche con EXT_MASTER = -1, attenuate quando e' >= 0.

**6.2 Luci interne.** Calcola la DLL, non un dispositivo LIGHTS. CONSOLES, INSTRUMENTS e FLT INSTR su MAIN; FLOOD e HIGH INTENSITY su PRI.
STBY COMPASS su MAIN (STIMA: FO-2 elenca solo "instrument lights").

**6.3 Tettuccio.** Una porta per argomento: 38 e 87 davanti (destra, sinistra), 426 e 427 dietro (destra, sinistra). ASPETTO: geometria esterna; il nome `Canopy` deve restare su un oggetto; le parti nuove si chiamano
`CanopyDoor_*` e vanno in `HIDE_IN_COCKPIT` con l'Empty padre per il 114. VOLO: stato da `Keys.Canopy`, 0..0.9, solo a terra e a bassa velocita', scrive 38 e OV10_CANOPY.
ABITACOLO: porta interna su 38, se si fa; le maniglie 347-350 aprono ognuna la sua porta. DCS: `Door0` con Open, Close e un Bailout vuoto, `Door1` uguale per il secondo uomo. **Nessuno sgancio del tettuccio**: i sedili
sfondano i pannelli superiori [1-41]. La spia DOOR OPEN e' il portellone di carico [5-14]: **mai** collegata al tettuccio. Accesa quando il portellone non e' tutto chiuso (`cargo.pos` > 0).

**6.4 Avviamento.** Una sola macchina a stati nella DLL: con giri, temperatura e olio. VOLO la scrive e la
prova; ABITACOLO fa la sequenza da tasto in `systems.lua`, che muove le leve vere: BATTERY 0, START_L, a 10 % COND_L .667, generatore in linea, INST_PWR +1, **attesa di
`OV10_AMP` < 0.25 (100 A) [3-9]**, oppure di un amperometro fermo entro 1 A/s e sotto 200 A (ricarica del picco finita: deroga STIMA), poi il destro. I giri si leggono da `OV10_RPM_L/R`; "generatore in linea" = `OV10_BUS_MON` a 1 per il sinistro, giri >= 50 % per il destro.
Prima dell'attesa AM_SEL va a 1 (L), altrimenti si legge l'altro generatore. L'attesa dura al massimo 60 s (STIMA), poi si prosegue: ricarica della batteria e
FLIR (carichi STIMA) possono tenere la corrente sopra 100 A e la sequenza non finirebbe mai. Ogni 5 s un messaggio dice a che punto e' e quanto manca; alla fine, a terra, si chiudono le porte. Dopo l'arresto dei due motori da tasto SYS riporta a freddo travaso, luci, INST PWR e BATTERY [3-16]. Spegnimento: COND a .333 a terra (con OV10_SW_PROPS = 1 fino a eliche ferme), a 0 in volo. Elica in bandiera a terra (OV10_PROP = 2): prima AIR START su CRANK per 4 s. A fine avviamento OV10_SW_PROPS = 1 finche' OV10_PROP lascia 1, piu' 1.5 s: libera i blocchi. Avviamento premuto durante l'arresto: aspetta che l'elica si fermi. ABORT da solo non toglie il carburante principale. In partenza a caldo impostare `lit` = vero.

**6.5 Sterzo.** ASPETTO: nodo arg 2. DCS: `arg_wheel_yaw` e tasti. VOLO: `SteerOn/Off`, WHEEL_YAW, SELF_ATTITUDE, OV10_NWS.
Nascita: `NWS_NEEDS_BUTTON = 0`, sterzo coi pedali fino a 25 kt (sotto 20 riprende); `SteerMode` passa al modo vero (pulsante tenuto, WOW sinistro, PRI). L'effetto di SELF_ATTITUDE e'
DA PROVARE: per questo il modo vero non e' il predefinito. WHEEL_YAW = 0 con carrello non del tutto giu'.

**6.6 Freno di parcheggio.** Pressione intrappolata: maniglia tirata con i pedali premuti (> 0.3, STIMA), freno = max(pedale, intrappolata); la libera un
pedale che, dopo essere stato rilasciato, supera quella pressione [1-33]. Logica DLL, maniglia SYS. Nascita a freddo: inserito.

**6.7 Avviso di stallo.** Un solo segnale dalla DLL, `cl_ratio` > 0.90, spento con WOW, barra PRI, attivo anche con WARN LTS: muove 138, `OV10_SHAKER`
(suono) e lo scuotimento. Il buffet e' un'altra cosa e ha soglie proprie (0.85 a 1 g, 0.57 da 2 g). Nessun secondo calcolo in Lua.

**6.8 Contromisure.** ASPETTO: moduli nelle travi, alla posizione del cap. 7. DCS: `passivCounterm` 60 in tutto, 30/30 (STIMA), `chaff_flare_dispenser`, tasti.
ABITACOLO: `countermeasures.lua` con `drop_chaff(1,n)` e `drop_flare(1,n)`, `n` da 0, e i comandi 360-365. Alimentazione PRI [7-17]. FLARE SALVO solo in volo.

**6.9 Mirino.** ABITACOLO: mirino e bussola di riserva **quadrata** nell'EDM interno, tre `PNT_SIGHT_*`, pagina `COLLIMATOR` in MILLYRADIANS, spenta senza `OV10_BUS_MON` [FO-2: gunsight sul MONITOR]. ASPETTO: toglie i pezzi
`Cp_sight_*` attuali dall'esterno e ne mette uno semplice, nascosto dal 114. Prima i tasti 10080-10083, poi le manopole.

**6.10 Carburante esterno.** Interruttori OFF a freddo, ON a caldo (scelta di comodita', dichiarata: il manuale li vuole OFF prima dell'avviamento e
all'atterraggio). Presenza del serbatoio da `OV10_TANK_*`; massa e travaso solo nella DLL.

**6.11 Armamento.** `OV10_BUS_ARM` obbligatoria per cannoni e sganci normali. FIRE = razzi, gondole, SUU-25; DROP = qualunque carico, lanciatori vuoti compresi [8-3, 8-4].
**Quale manuale vale (27/12)**: dove il NATOPS del 1982 e il TACMAN NWP 55-6 del 1992 si contraddicono prevale il 1992, app. A (LAU-10 in fuoco dagli sponsoni, niente LAU-61 sulle ali, AIM-9 con AFC-90, GPU-2/A solo su 2 e 4). Tabella in `reference/carichi_ov10d_1992.md`.
BOMB ARM su SAFE: la bomba cade inerte; su TAIL si arma solo la CBU-55, Mk 81 e Mk 82 cadono inerti (spoletta nel naso) [TACMAN 1-1, 4-35]. RIPPLE/SINGLE dei lanciatori col comando **10093** `RocketMode`, solo a terra; 40 ms fra i razzi, 95 per il LAU-10. **STORES EMER REL (246)**: tutte e sette, solo in volo, barra BAT.
**EMER ST JETT (247)**: stazioni 1, 2, 4, 5, meccanica, **anche a terra** e senza corrente: NATOPS [5-14] lo dice esplicitamente e prevale su [1-32].
**Bombe in emergenza (29/12)**, per 246 e 247: armate (`launch_station`, una ogni 0.05 s) solo con `OV10_BUS_ARM` viva e BOMB ARM che le arma, come sopra [TACMAN 1-1, 1-5; NATOPS 8-1]; se no inerti (`emergency_jettison`), come tutti gli altri carichi. Ordine di sgancio:
6, 7, 1, 5, 2, 4, 3; con una CBU-55 sulla 2 o sulla 4: 6, 7, 1, 5, 3, 2, 4 [NATOPS 1-65, 1-66; STIMA per la Mk 82 e le ali].
Nella vista di oggi, senza elementi cliccabili, `StationNext` e `StationMode` devono bastare a selezionare le stazioni, `GunsReady` e `BombArm` ad armare.

**6.12 Massa e carrello.** DCS e VOLO consegnano insieme: M_empty 4560 kg; attesi 5315 kg in piazzola. Il carrello (VOLO calcola, ASPETTO
costruisce, DCS scrive il Lua) si sposta in **una sola consegna** con gli stessi numeri in `gear.py`, `make_collision.py`, `OV-10D.lua`, `Suspension.lua`: x 2.82 e -0.729,
y = -(1.90 + cedimento) con il cedimento ricalcolato alla massa nuova; corsa della ruota 0.420 m (ruotino) e 0.442 m (principali), non quella dell'ammortizzatore [NR70H-570].
Assi in `gear.py`: s 2.18 e 5.729. Si aggiorna anche `tools/check_gear.py`. Se manca una parte, non si muove nulla.

`external_model_canopy_arg = 38` in `mainpanel_init.lua` si aggiunge **solo** nella consegna in cui l'esterno ha il tettuccio animato su 38 (`06_pilota_in_abitacolo.md:192`).

## 7. Posizioni condivise fra 3D e Lua

Assi: P(s, y, h) del 3D -> DCS x = 5.00 - s, y = h - 1.90, z = -y (sinistra = z negativa). **Il 3D pubblica, il Lua copia**; `tools/check_positions.py` confronta a 1 cm.
"Oggi" = valori gia' coerenti; gli altri si cambiano nella stessa consegna del pezzo 3D.

| Che cosa | DCS {x, y, z} | Pubblica | Stato |
|---|---|---|---|
| Cannoni | {1.40, -0.875, -+0.845}, {1.40, -0.820, -+0.725} | ASPETTO, `CONN_Gun_*` | oggi |
| Stazioni 1-5 | {.020,-1.100,-.90} {.160,-1.050,-.46} {0,-1.040,0} {.160,-1.050,.46} {.020,-1.100,.90} | ASPETTO, `CONN_Pylon_*` | oggi |
| Stazioni 6, 7 (ali) | {-0.05, 0.05, -+4.216} | ASPETTO, `CONN_WingPylon_*` | nuovo, W.S. 166; oggi -+3.30 |
| Scarichi | {-0.56, 0.06, -+2.775} | ASPETTO | bocca posteriore del soppressore infrarosso, diametro equivalente 0.264 (`nacelle.py`, NOZZLE) |
| Luci d'estremita' alare | {0.35, 0.62, -+6.03} | ASPETTO, sul tondo dell'estremita' sopra la linea media | 29/12 [155494 n. 52, 89; +-3 cm] |
| Luce di coda, **solo deriva sinistra** | {-7.20, 2.37, -2.20} | ASPETTO | nuovo [fig. 1-1 n. 52] |
| Anticollisione superiore | {-6.05, 2.5, 0}; quota esatta dal 3D | ASPETTO | nuovo [n. 42] |
| Anticollisione inferiore | {1.32, -1.13, 0} | ASPETTO | nuovo [n. 53] |
| Faro nel muso | {5.72, -0.80, 0} | ASPETTO | nuovo [n. 29] |
| Formazione, travi | {-3.36, 0.27, -+(fianco)} | ASPETTO | nuovo [n. 49]; solo vetri, nessuna luce Lua |
| Lanciatori ALE-39 | {-2.78, 0.31, -+2.47} | ASPETTO | nuovo, vedi sotto |
| Asse eliche | x 1.20, y -0.01, z -+2.20 | ASPETTO; copia VOLO (`PROP_X` 1.28 -> 1.20) | nuovo |
| Occhio del pilota | {2.64, 0.29, 0} | ABITACOLO; copie in `Views.lua` e `mainpanel_init.lua` | oggi, **non si muove** |

**Lanciatori ALE-39, disaccordo risolto misurando** `reference/manuals/natops_ov10d/pages/p015.png` (fig. 1-1 foglio 2, n. 55, trave sinistra). Scala orizzontale 117.6 px/m fra
piano dell'elica (s 3.80) e luce di coda (s 12.20): griglia dei tubi centrata a s 7.78, larga 0.23 e alta 0.27 m, cornice larga 0.37 m. In altezza la figura non e' in scala con
il modello, quindi vale la quota **relativa alla trave**: centro al 48 % sotto il dorso, cioe' h 2.21 con le sezioni di `BOOM` (dorso 2.537, ventre 1.862 a s 7.78). Fianco a
2.20 + 0.27. Errore +-0.03 m. Direzione {0, -0.3, -+1} (STIMA).

## 8. Da non fare, o per ultimo

| Voce | Decisione | Motivo |
|---|---|---|
| Sgancio del tettuccio, transizione Bailout con `JettisonCanopy` | no | non esiste sull'aereo [1-41] |
| Spia DOOR OPEN sul tettuccio | no | e' il portellone di carico [5-14] |
| Leggere 3000-3999 nella DLL | no | codifica non documentata |
| `devices.KNEEBOARD` | no | romperebbe i tasti comuni del kneeboard |
| `propellorShapeType = 3ARG_PROC_BLUR` | no | richiede un modello di pala a parte; basta il disco su 475/476 |
| Cannoni e piloni letti dai connettori nel Lua | no | nessun guadagno; basta il controllo a 1 cm |
| Argomenti delle gomme a terra 134-136, palette d'avviso sull'ala | no | senza geometria o senza fonte |
| Scritte e targhette senza fonte leggibile | no | regola del progetto: niente inventato |
| Coppia e fattore P con segno non provato | no finche' non c'e' una prova | un segno sbagliato rovina il volo di oggi |
| Radio UHF vera (dispositivi 7-9) | ultima, dietro un interruttore spento | un dispositivo a meta' toglie il menu radio che con `comm.lua` funziona; prima solo cifre e manopole |
| Ritorno di forza (FFB) | dietro un interruttore spento | il trim conterebbe due volte |
| Danni strutturali, seconda parte | dopo le celle di danno | dipende dalle celle di danno |
| Portellone di carico, spilli dei sedili, specchi veri | se avanza tempo | nessun effetto sul volo; gli specchi costano una seconda resa |
| Tergicristallo, RAM AIR, CKPT AIR, IFF, HF, KY-28, ICS, FM, ossigeno | movibili solo dopo tutto il resto, "(no function)" | nessuna simulazione dietro; quelli senza numero in 3.2 restano disegnati |
| Comandi posteriori 270-287, 325-328, 338, 339 | dopo quelli davanti | oggi il giocatore non puo' sedersi dietro (`OV-10D.lua:146`, `can_be_playable = false`), cambiarlo e' DA PROVARE; FLIR_CMD e LASER_ENABLE bastano al pilota |

## 9. Regole di consegna e aggiunte

- Ordine: pannelli ridisegnati, oggetti e connettori, Lua. Senza questi tre nessun comando si muove; la DLL puo' nascere prima, provata con `OV10_SW_*` finti.
- `tools/check_clicks.py` deve fallire su: elemento senza connettore e viceversa, scala 1, argomento con `gauge()` e con elemento, comando diverso da 3000 + arg, tasto gestito in due posti,
  numero assente da questo file.
- Le righe segnate DA PROVARE vanno dette a chi fa le prove in DCS da chi le realizza.

### Aggiunte VOLO

- `OV10_WOW` e gli argomenti 413/414 sono scritti dalla DLL dal 27/12. `OV10_FM_SYS` resta 0 finche' la DLL non calcola le barre.
- 413/414: GROUND START = 0 gradi (-0.68), minimo a terra -0.57, volo 0, inversione piena -1, elica ferma o in bandiera +1. 475/476 NON ancora scritti.
- Leve a terra: con `OvReverseOn` la corsa 0..1 va da GROUND START a inversione piena, senza va da minimo a terra a militare. In volo l'inversione e' ignorata.
- **27/12, seconda parte.** La DLL legge OV10_SW_START, AIR_START, COND, FUEL_SOV, XFER, YAW_DAMP, PARK, TRIM_SEL, RUD_TRIM, ALT_* e OV10_TANK_* quando ALIVE = 1. **`OV10_FM_SYS` resta 0**:
  maniglie di carrello e flap, LTS TEST e i tasti 309-314 arrivano ancora coi comandi vecchi; chi scrivera' le barre lo mettera' a 1 e togliera' quei casi da `ed_fm_set_command`.
- Scrive OV10_AOA_UNITS, NWS, SHAKER, PARK_SET, gli argomenti 475/476 (pale sotto 300 giri, disco da 700, STIMA), 120 e 123. OV10_FUEL = lb / 1800. ARG 138 trema a 12 Hz con l'avviso.
- `aoa_units` = 10.83 + 0.884 (alfa di corda - 3) [ND fig. 11-53]: l'avvicinamento a 101 KIAS da' 14.4 unita', il quadrante e' girato per 15.0 (5 gradi di lancetta).
- Carrello nuovo: assi ruota estesi x 3.010 (naso) e -0.473 (principali), statici 2.82 e -0.729; luci d'avvicinamento a carrello giu' {3.24, -1.15, -0.05 / 0 / +0.05}.
  Chi tocca corse o assi lancia `fm/test.ps1` (banco del carrello) e `tools/check_gear.py`.
- `OV10_ASI` e' velocita' indicata vera: calibrata meno errore di posizione [ND fig. 11-3].

- **27/12, terza parte.** La DLL legge anche SW_BATTERY, GEN_L/R, INST_PWR, MASTER_ARM, EXT_MASTER, ANTI_COLL, FORM, WING_TAIL, FLAP (solo la tacca HOLD) e ALT_FLAPS. Scrive OV10_BUS_*, VOLT, CANOPY,
  GEAR_POS, TONE_TIT, BRAKE_L/R (prima mai scritti per un errore) e gli argomenti esterni 38, 190-197, 200, 208. **`OV10_AMP` non c'e'** e **`OV10_FM_SYS` resta 0**: le barre comandano solo luci esterne,
  scuotitore, smorzatore, sterzo e ALT FLAPS; strumenti, spie e avviamento da tastiera non le guardano ancora.
- Luci d'avvicinamento 195-197: soglia 15.0 +-1 unita', STIMA. Non stanno in `net_animation` (32 voci, piena): gli altri giocatori non le vedono.
- Danni: celle di `Damage` -> `Damage::health()` in `ov10_damage.h`. Una cella nuova che deve toccare il volo si aggiunge li'. Avarie: gli `id` della tabella `Failures` sono quelli di `Damage::fail`.
- `OV10_FFB` e `OV10_OVERSTRESS` in `ov10_config.h` nascono a 0; `fm/test.ps1` li prova su una DLL a parte in `fm/obj`.
- **27/12, quarta parte: `OV10_FM_SYS` = 1.** Le righe qui sopra che lo danno a 0 sono superate. Con ALIVE = 1 la DLL ignora 68, 72, 145, 146, 309-314, 430, 431, 10006-10008, 10057-10061: li esegue `systems.lua`.
  Con ALIVE = 0 li esegue lei, e tutte le barre valgono 1 (ARM solo con MASTER ARM e carrello su). La DLL tiene sempre 10001-10005, 10021-10024, 10062, 10063, 10074, 10085, trim, freni e assi.
- Legge in piu' SW_GEAR, FLAP (tutte le tacche), LTS_TEST, BLEED_L/R, TEMP, PITOT_HEAT e OV10_BARO. TEMP tirata toglie coppia (150 lb*ft a militare) se almeno un BLEED AIR e' su NORM; PITOT HEAT e' solo carico elettrico.
  Le scritte di questi quattro in `controls.lua` dicono ancora "(no function)".
- `OV10_GEAR_LEVER` e' la maniglia: a terra puo' valere 0 col carrello giu' (`OV10_GEAR_POS` = 1).
- Spie AUX FUEL: portata sotto 1 gal/min con interruttore ON e serbatoio appeso. WARN LTS accende tutte le spie meno PUMP, HYDP, TRIM_R, TRIM_A.
- Chi aggiunge un parametro lancia `tools/check_params.py` (lettori e scrittori veri, Lua e DLL in moto).

### Aggiunte DCS

- Comandi: un solo elenco, `Input/OV-10D/comandi.lua`; i due profili lo caricano. Contiene gia' tutti i `Keys` 10001-10088 e una voce per ogni posizione delle
  levette di 3.2 (comando 3000+arg, dispositivo indicato), da assegnare a pulsanti veri. Un comando nuovo si aggiunge li' e si prova con `tools/check_input.py`.
- Suoni (`Systems/sound_system.lua`, dispositivo 6): il **clic** parte da solo quando un `OV10_SW_*` cambia valore. Negli elementi cliccabili non mettere il campo `sound`:
  suonerebbero due volte. Gli ID ascoltati sono la lista `CLICKS` in quel file: un ID nuovo va aggiunto. Parametri letti: RPM, TQ, ASI, FLAPS, CANOPY, GEAR_POS, NWS, SHAKER, TONE_TIT.
- **28/12, suoni e vibrazioni.** Parametri `OV10_SND_*` (cap. 5), logica in `fm/src/ov10_vibration.h`. Il battimento delle eliche e' solo nell'altezza dei suoni (`GOVERNOR`, `DROOP` in `sound_system.lua`
  e in `OV10_T76.lua`, gli stessi numeri): giri, lancette e trazione non cambiano. L'elica destra ha onde sue (`_b`). `python -X utf8 tools/check_sounds.py` misura tutto; `--onda cartella` scrive i WAV da ascoltare.
  Il volume che sale con la potenza in T.O./LAND (circa 10 dB) e' una scelta nostra: per ND 1-19 e NA 1-19 li' il livello non cambia.
- `devices.lua` ha gia' i sei numeri del cap. 1; `device_init.lua` dichiara SOUND_SYSTEM, tavoletta e lucchetto. Mancano i `creators` di SYSTEMS, NAVCOM, COUNTERMEASURES.
- `net_animation` ha i 26 argomenti che esistono nel modello del 27/12: chi esporta 2, 38, 50, 120, 123 o 472 lo aggiunge in `OV-10D.lua`.
- Dopo ogni `build_exterior.py`: `paint_liveries.py` (le UV possono cambiare), poi `render_ui.py` e `tools/make_images.py`.
- **Radio vera** (cap. 8): interruttore `UHF_REAL` in `controls.lua`, `true` dal 28/12. ELECTRIC_SYSTEM 7 (`avSimpleElectricSystem`), INTERCOM 8 (`avIntercom`), UHF_RADIO 9
  (`avUHF_ARC_164`). Le manopole restano di NAVCOM (`uhf_panel.lua`), che scrive `OV10_UHF_DEV`, `_ELEC`, `_ON`, `_VOL`, `_SQ`; la DLL li legge e da' corrente, volume e silenziamento.
  Le scritte di 321-324 perdono "(no function)" solo con l'interruttore acceso.
- Canali della missione: `panelRadio` in `OV-10D.lua`, 20 canali AM, di serie 251..270 MHz; `uhf_radio.lua` ripete gli stessi numeri: cambiarli insieme.
- Parametro nuovo `OV10_TCN_ID`, scrive NAVCOM, legge SOUND_SYSTEM: 0..1, nominativo TACAN in Morse per il volume di TCN_VOL (310), che ora ha effetto.
- SEAT_ADJ (211) ora muove l'occhio del pilota (corregge "nessun effetto" di 3.2): SYSTEMS manda i comandi DCS 484 (su), 485 (giu') e 490 (fermo), solo con `OV10_BUS_PRI`; 10125 SeatDefault manda 491 (centro), sempre. Numeri letti nella tabella di `bin/Input.dll`: il 483 usato prima era una voce del navigatore del Ka-50.

### Aggiunte ABITACOLO

Modello del 27/12 (`cockpit_controls.py`, tabella `CT`; `cockpit_light.py`; `cockpit_sight.py`). `tools/check_clicks.py` confronta EDM, blend, questo file e il Lua.

- Esistono 131 connettori `PNT_N` per 127 comandi: tutti quelli di 3.2 tranne **346 SEAT_PINS** (niente geometria: non scrivere l'elemento). Gemelli dietro: 130R, 298R, 364R, 365R.
- La scala dei connettori e' la **mezza misura** della scatola in metri (STIMA). Le levette protette 200/201 stanno dentro la scatola della protezione chiusa 208/209.
- Leve a due assi: 217 e' figlia di 216, 365 di 364.
- Versi: le manopole crescono in senso orario; 275 (elevazione POS CONTROL) segue la scala stampata, in senso **antiorario**. 285 e 355 fanno tre giri (STIMA). 210 PARK 1 = tirata 50 mm, 247 = 76 mm.
  Protezioni 208/209: 0 chiusa, 1 aperta. Maniglie 347-350: 1 = 120 gradi verso l'alto. Spie da premere 374-377: 1 = premuta.
- Tamburi: valore = cifra / 10. Eccezioni: 320 = (canale - 1)/19; 325-328 (LRD CODE) sono rotelle, valore = cifra / 10, un connettore ciascuna.
- 131 = 1 scosta la bandierina arancio della distanza. 340 (SLOW) e' la lampada alta, 342 (FAST) la bassa.
- 330-336 e 382 accendono scritte, quadranti e fari; massimo `GLOW_ON`, `FLOOD_W`, `HIGH_W` in `cockpit_light.py`. I fari sono sei: quattro sul 333, due sul 334.
- **383** = `mirrors_draw` (solo `mainpanel_init.lua`, nessuna geometria). **384** = palline. **409** = annunciatore della bussola.
- `mainpanel_init.lua` ha tutti i `gauge()` di 3.3, comprese le bandierine 378, 379, 380 (1 = visibile). 130, 136 e 137 non hanno piu' `gauge()`: li muovono gli elementi.
- Mirino: `SIGHT/sight_page.lua` legge OV10_SW_SIGHT_BRT, OV10_SW_SIGHT_DEPR, OV10_SW_ALIVE, OV10_FM_SYS, OV10_BUS_MON. Senza ALIVE resta acceso a 0.7, senza abbassamento.
- **Lua dei comandi.** `Cockpit/Scripts/controls.lua` e' l'unica tabella: ID, dispositivo, tipo, nascita a freddo e a caldo, scritta. Un comando nuovo si aggiunge li' e in
  `command_defs.lua`; `clickable_defs.lua` ne fa gli elementi, `Systems/switches.lua` pubblica `OV10_SW_<ID>`. `DEBUG_CLICK` in cima a `controls.lua` mostra le scatole e scrive i comandi nel log.
- Dispositivi: `systems.lua` (leve, tasti, avviamento), `navcom.lua`, `countermeasures.lua`, `weapon_system.lua`, `flir.lua`. `tools/check_cockpit.py` li esegue fuori da DCS con `cockpit_stub.lua`.
- **Tasti.** Li ascoltano solo i dispositivi Lua, tranne quelli segnati DLL in cap. 4 (oggi 10001-10005, 10062, 10063, 10085; 10074 Canopy lo esegue la DLL solo senza SYSTEMS).
  Finche' `OV10_FM_SYS` = 0 `systems.lua` rimanda leve e tasti ai comandi vecchi della DLL (tabella `OLD`); da 1 in poi manda solo `OV10_SW_*`. La DLL non deve gestire gli stessi numeri da FM_SYS = 1.
- **Carburante (120)**: quadrante 0..18 x 100 lb, `OV10_FUEL` = indicazione / 1800 (fondo scala STIMA).
- **AOA (129)**: valore invariato, unita' / 30. Il quadrante e' girato (0 a -45 gradi, 270 per 30 unita') perche' **15.0 unita'** cadano sull'indice a ore 3 [1-34]: e' l'angolo del modello a 101 KIAS,
  12000 lb, flap 20, carrello, discesa 3 gradi (`AOA_ON` in `cockpit_dials.py`, STIMA). Lampade dell'indicatore attorno allo stesso 15.0. Se la formula `aoa_units` cambia va rifatto il quadrante.
- OAT: -70 a -120 gradi, +40 a +120, lineare: `OV10_OAT` = (T + 70) / 110.
- **27/12, revisione.** `fm/src/ov10_panel.h` calcola nella DLL i parametri che nessuno scriveva: SLIP, OAT, GMAX, GMIN, AMP, STBY_COMP, RALT (con OFF e bandierina), RALT_BUG, L_RALT, ADI_FLAG, AOA_FLAG, IDX_*,
  LT_*, LT_DIM e FUEL secondo GAGE_SEL e GAGE_TEST. Legge le manopole delle luci, R_LTS_TEST, PTT_* e la prova FIRE DET. Restano mosse senza effetto, e lo dice la scritta: BLEED_L/R, PITOT_HEAT, TEMP.
  `OV10_FM_SYS` resta 0. Il fondo scala della pallina e' `SLIP_FULL` in quel file e `SLIP_DEG` in `cockpit_dials.py`: vanno cambiati insieme.
- `systems.lua`: un comando che il dispositivo manda alla DLL puo' tornargli indietro, percio' `send()` lo segna e `SetCommand` lo ignora una volta. Le leve di condizione non passano piu' dai comandi vecchi.
  Maniglia del carrello su a terra: il carrello resta giu'; il comando si rimanda quando le ruote si staccano (`gear_sync`).
- Texture dell'abitacolo: PNG sorgenti in `blender/textures`, DDS nella mod con `tools/make_dds.py`. `tools/check_textures.py` (in Blender) controlla percorsi e DDS.
- Occhio dell'osservatore {1.39, 0.39, 0}: quello del pilota spostato quanto i due sedili del modello.
- CODE_1 (325) resta su 1: la prima cifra del codice laser e' fissa.
- Parametri nuovi, solo fra `flir.lua` e le pagine: OV10_FLIR_VIDEO_OBS, _GRAY, _BRT, _BRT_OBS, _RTCL, _RTCL_OBS, _RANGE_BRT.
- Armi: una stazione parte solo se il suo selettore e' su FIRE o DROP. OV10_TANK_L/C/R = 0 quando il serbatoio e' stato sganciato.
- `systems.lua` da solo (tasto d'avviamento) lascia le leve di condizione su NORMAL FLIGHT, come la lista [3-9]: T.O./LAND lo mette il pilota.

- **27/12, scale della fig. 1-27.** 100, 110-115, 118, 119, 126, 117 e 127 restano lineari nel parametro (stessi estremi); la scala non lineare e' nelle chiavi dell'animazione, tabella `SCALES` in `cockpit_dials.py`.
  Sotto 50 kt la lancetta del 100 va verso lo zero. Nessun argomento, comando o connettore nuovo. `tools/check_scales.py` confronta lancette e numeri.

- **28/12, seconda aggiunta.** Blocco riservato all'abitacolo: **423-471**. Usati: 423 PLT_BRT, 424 PLT_CTRS, 425 RALT_TEST (corsa del pulsante, sullo stesso perno del 344: `PNT_344` porta due comandi), 426 e 427
  porte posteriori. Nell'esterno 426 e 427 sono le stesse porte, 428 il tergicristallo; nessuno dei tre sta nelle liste `args` di `Damage.lua` di DCS (429-436 e 452-466 invece si'). Primo libero del blocco: **428** dentro, 439 fuori (437 = portellone smontato, 438 = luce di lancio).
- **29/12, vampa delle armi.** Nell'esterno presi 467-470, nessun uso negli script di DCS. Lasciati liberi 439-451 per i lavori in corso. Sono numeri del modello **esterno**: il blocco 423-471 resta dell'abitacolo.
  Nei modelli a parte `ov10_suu11` e `ov10_gpu2a` la vampa e' il 436 (`Weapons.lua`).
  Maniglie 347-350: a freddo 1. La DLL legge OV10_SW_LOCK_* e apre solo a terra sotto 30 kt; `systems.lua` rimette al suo posto la maniglia che non puo' muovere la porta.
- **28/12, spie del sensore.** 385-387 tasti, 388-406 spie: le accende `flir.lua` (non la DLL), con OV10_LT_DIM e la prova luci di SW_LTS_TEST e SW_R_LTS_TEST. Primo numero libero: **410** (407 e 408 sono le eliche).

### Aggiunte ASPETTO

Modello del 27/12 (`blender/scripts/exterior_parts.py`). Posizioni DCS (x, y, z), misurate sul blend; `tools/check_positions.py` le confronta col Lua.

- Passo dell'elica, argomenti 413 (sinistra) e 414 (destra), lineare a tratti. Angolo della pala a 0.75 R, tutto STIMA perche' il NATOPS non da' angoli:
  -1 = -12 gradi (inversione), 0 = +25 (volo), +1 = +87 (bandiera). Formula per la DLL: `beta >= 25 ? (beta - 25) / 62 : (beta - 25) / 37`.
- Verso di 407/408 invariato: argomento crescente = sinistra oraria vista da dietro, destra antioraria. Le pale della sinistra erano montate al contrario
  (bordo d'attacco dietro): ora le due eliche sono speculari.
- 475/476: pale visibili da -1 a 0.5, disco da 0.4 a 1.1, come in cap. 2.
- Centri dei vetri: ali {0.350, 0.617, -/+6.027} (dal 29/12, sull'estremita' tonda), coda {-7.21, 2.37, -2.20},
  anticollisione sopra {-6.05, 2.55, 0} e sotto {1.32, -1.08, 0}, faro {5.72, -0.80, 0}, avvicinamento {3.43, -1.16, -0.05 / 0 / +0.05} a carrello giu' (195 / 196 / 197).
- Bocca posteriore dei soppressori infrarossi {-0.56, 0.06, -/+2.775}, rivolta indietro [quota dell'asse STIMA +-5 cm, dalle foto].
- Stazioni 6 e 7 {-0.05, 0.05, -/+4.216}. Il serbatoio da 100 galloni ha gia' i 3 gradi a muso basso nel suo EDM: il pilone nel Lua resta senza rotazione.
- Vetri: oggetti `Lamp_*` e `Nose_lamp_lens`, materiale `OV10_Lamps`; intensita' `LAMP_ON` = 6 in `export_edm.py` [STIMA]. Aloni e luci vere: `exterior_lights.py`, posizioni lette dai vetri.
- Superfici (`surfaces.py`, `details.py`): fondo corsa alettoni +/-25 (11/12), equilibratore +1 = 35 su e -1 = 25 giu' (15), timoni +/-25, flap 40. Versi invariati.
- 120 diruttori destri, 123 sinistri, quattro piastre per ala: 0 = tutte dentro l'ala, 1 = 86 gradi fuori. Nel modello ci sono, la DLL non li scrive ancora.
- 2 (`NoseSteer`): +/-1 = +/-55 gradi, +1 = ruota a sinistra. Lo scrive DCS dal Suspension.lua, negativo quando si gira a destra [z_rullaggio, 29/12/2026].
- 38 porte destre (`CanopyDoor_R_front_open`, `CanopyDoor_R_rear_open`): 0 chiuse, 0.9 = 80 gradi [STIMA], fermo da 0.9 a 1. Stesso argomento nell'EDM
  dell'abitacolo, dove le chiusure `Canopy_lock_*R` seguono la porta. Vetro, telaio e aste hanno il 114; animati sono i vuoti.
- `external_model_canopy_arg = 38` e il gauge `CANOPY` sono in `mainpanel_init.lua`; 2, 38, 120 e 123 in `net_animation`.
- **Posizioni finali per il Lua (27/12)**: nessuna e' cambiata, valgono la tabella del cap. 7 e le righe qui sopra. Rimisurate sul blend:
  cannoni {1.400, -0.820, -/+0.725} e {1.400, -0.875, -/+0.845}, stazioni {0.020, -1.100, -/+0.900} {0.160, -1.050, -/+0.460} {0, -1.040, 0}, ali {-0.050, 0.050, -/+4.216}.
- 50 e 472: Empty `Crew_front` e `Crew_rear` (visibili -1..0.5), creati da `export_edm.py`; le figure `Pilot_front` e `Pilot_rear` sotto portano il 114.
  In `OV-10D.lua`: `pilot_body_arg` = 50 e 472, e i due numeri in `net_animation` (32 voci, lista piena).
- **Eiezione** (`canopy_break.py`, `patch_ejection.py`; prova per fasi `render_ejection.py`): nel .blend `Canopy` resta un pezzo solo, i due pannelli `CanopyTop_*` si staccano
  all'esportazione (`split`), dopo i danni; livelli 0-1 orlo e frammenti, 2 solo l'orlo, 3-4 tettuccio intero. Vuoti: `CanopyTop_*_on`, `CanopyBreak_*`, `SeatOff_*`, `SeatRail_*_on`; tutti col 114.
  Un pezzo nuovo montato sui pannelli del tetto va appeso a `CanopyTop_*_on`, altrimenti resta per aria. STIME: vetro 6 mm, disegno della rottura, moto (100 nodi), forma delle guide.
  Traverse del tetto: una sola, a s 2.88 [NATOPS fig. 1-1, 1-6]; quelle a s 3.54 e 3.90 non esistevano ed erano sulla corsa del sedile dell'osservatore.
- Osservatore: anca a P(3.47, 0, 1.675) = DCS {1.53, -0.225, 0}; testa girata 15 gradi a sinistra [STIMA].
- LOD: `ov10d_open.edm` fino a 100 m, `_lod1` 300, `_lod2` 1000, `_lod3` 5000, `_lod4` 50000 [distanze STIMA]. Tutti i connettori ci sono in ogni livello;
  50 e 472 fino a `_lod2`, 420 fino a `_lod3`, 1, 4 e 6 in tutti (le ruote restano a terra). Un argomento o un oggetto nuovo va previsto in `blender/scripts/lod.py`.
- Tre atlanti da 4096: materiali `OV10_Paint` (fusoliera, `ov10d_open_*`), `OV10_Paint_B` (ala, `ov10d_open_b_*`), `OV10_Paint_C` (travi e coda, `ov10d_open_c_*`).
  Una livrea deve nominarli tutti e tre in `description.lua`.
- Sorgenti PNG in `blender/textures/`, nella mod solo i DDS di `tools/make_dds.py`: BC1, BC3 con alfa, BC5 per i `_normal`. Le normali sono **DirectX** (verde in giu').
  L'EDM cita il nome senza estensione, quindi l'abitacolo ritrova i DDS senza cambiare nulla. Le texture `ov10d_cpt_*`, grip, levers e pedal restano PNG.
- Ordine: build_exterior, export_edm, make_collision, build_stores, paint_liveries, make_dds, render_ui, make_images; poi build_cockpit.
- **86** portellone di carico (`cargo.py`) [NATOPS 1-47, fig. 1-1 n. 12, 13, 17]: 0..0.08 la maniglia di destra gira, 0.08..0.92 il cono ruota di 90 gradi verso sinistra,
  0.92..1 l'asta telescopica esce fino all'anello sulla trave sinistra. Numero libero nel contratto; il significato e' quello di Mi-24P, C-130J e CH-47F.
  Va aperto **solo da fermi**. Flap giu' e portellone aperto insieme non si toccano (provato).
- **87** e **427** porte sinistre, davanti e dietro (`CanopyDoor_L_front_open`, `CanopyDoor_L_rear_open`): il manuale fa aprire tutte e quattro [1-41, 1-43], l'asta sinistra tiene a circa meta'.
  0.9 = 40 gradi [STIMA], fermo da 0.9 a 1. A destra 38 davanti e 426 dietro. Stesso argomento nell'EDM dell'abitacolo: serve un gauge accanto a `CANOPY`.
- Maniglie delle quattro porte (`CanopyDoor_*_lever`): girano di 120 gradi [1-41] nel primo 0.12 dell'argomento della loro porta (38, 87, 426, 427), poi la porta si alza. Aste davanti da tutti e due i lati.
- 86 e 87 li scrive la DLL dal 27/12. Con 426, 427 e 428 stanno in `net_animation`: in rete si vedono.
- Carrello principale (`DOORS_FIRST` = 0.10 in `gear.py`) [STIMA]: la gamba parte quando i portelli lunghi sono gia' aperti. Argomenti 3 e 5 e loro verso invariati.
- `CockpitHood` (copricruscotto visto da fuori) ha il 114 e sta in `HIDE_IN_COCKPIT`; `Shoulder_L` e `Shoulder_R` (raccordo dietro il tettuccio) si vedono sempre.
- **Aggiunta VANO, 28/12** (`cargo_bay.py`): il **437** nasconde anche le anse dei cavi (`BayLoop_off`) e fa comparire il corredo da lancio (`BayPara_on`); le mezze cerniere restano sul telaio.
  Connettori nuovi nell'EDM (in tutti i LOD): `SIT_POINT_0_0` ... `SIT_POINT_0_5` (origine sul pavimento, X verso coda, Y su) e `CARGO_VOLUME`, citati da `InternalCargo` (`seat_connector`, `deck_connector`): DA PROVARE IN DCS.
  `Bay_seat` (retro del sedile dell'osservatore) ha il 114 e sta in `HIDE_IN_COCKPIT`.
  Le tre plafoniere sono modellate spente: nessun argomento esterno le comanda.
- **Aggiunta CARRELLO, 29/12** (`gear.py`). Argomenti 0-6, 101-103 e versi invariati; nessun argomento nuovo, nessun numero del Lua o del modello di volo cambiato.
  Ruote: `R` (0.330 e 0.290) e' il raggio schiacciato dal peso, quello di `Suspension.lua`, della DLL e della collisione; `RV` (0.368 e 0.307) e' il raggio disegnato, della gomma scarica.
  A terra la gomma disegnata entra nel suolo di 3.8 e 1.7 cm: e' lo schiacciamento, non un errore. `make_collision.py`, `damage.py` e `check_lod.py` ne tengono conto.
  Vetri d'avvicinamento a carrello giu' {3.224, -1.195 / -1.159 / -1.195, 0.049 / 0 / -0.049} (195 / 196 / 197): valgono al posto delle posizioni scritte qui sopra.
  Vano principale da s 4.9575 a 6.80 (`BOOM_CUT`): portellino sul controvento fino a 5.35, poi i due lunghi, aperti di 108 gradi [STIMA]. Chi tocca perni, portelli o vani lancia `tools/check_gear.py`: prova ogni 0.05 della corsa.
- LOD: 86 e 87 vivi fino a `_lod2`; da `_lod3` portellone e porte sono chiusi e uniti. `GearWhite_post`, `GearWhite_nose_post` e `GearWhite_lever` ora anche in `_lod4`.
- **Aggiunta UNIONE, 29/12**. Pezzi spariti dal modello, da non citare piu': `CowlLip_*`, `ExhaustShield_*`, `ExhaustIn_*_cap`, `FinTip_*`, `GearChrome_brace_*`, `HF_post_fwd`, `Turret_drum`, `Turret_trunnion_*`, `Turret_window` e `Turret_window_laser` da soli, `Turret_bezel_laser`. I vetri della torretta sono `Turret_window_1`..`_4`.
  Le bocchette `CanopyFrame_vent_*` e `CanopyFrame_ventin_*` stanno appese a `CanopyTop_*_on`: spariscono col vetro (440, 441).
  `build_exterior.py -- --solo-geometria --blend=file` costruisce in un minuto senza dipingere: per le prove; il .blend buono si rifa' intero con `--save`.
- **Aggiunta VOLO, 27/12**: comando **10089** `CargoDoor` [DLL], commuta il portellone (86): vale solo col peso sulle ruote e sotto 1 m/s, 5 s per la corsa [STIMA], chiuso a ogni partenza.
  Dal 28/12 le quattro porte sono separate (cap. 2): `OV10_CANOPY` resta la piu' aperta.
- **Aggiunta VOLO, 27/12, vano di carico**: DOOR OPEN segue il portellone (barra primaria). In volo col portellone aperto [ND 5-14] imbardata alterna a 2 Hz e scuotimento (STIME, `CargoOpen` in `ov10_exterior.h`);
  se i flap scendono in volo, una probabilita' su due per corsa intera di rovinare il flap interno sinistro, cella 37 (STIMA: il manuale dice "may"). Nessun limite di velocita': il manuale non ne da'.
  `InternalCargo`, compito Transport e `CargoBayGates` in `OV-10D.lua`: 6 uomini [NATOPS OV-10A 1-4] o 3 para' (scelta della mod; il manuale dice 5), 105 x 30 x 39 in [ND 1-47]. Padrone dell'86 e' la DLL.
  Massa e baricentro: la DLL usa gia' i totali di DCS (`ed_fm_set_current_mass_state`), quindi niente voce per il carico; un salto oltre 50 kg scrive "MASSA di colpo" nel registro.
- **Aggiunta LANCI, 28/12**: i paracadutisti si lanciano col portellone SMONTATO a terra [TACMAN 10-95, 10-98..10-101]. Comando **10107** `CargoDoorOff` [DLL]: apre (5 s) e smonta in 10 s [STIMA], ripremuto rimonta;
  col peso sulle ruote e sotto 1 m/s. Smontato: **437** = 1, **86** resta a 1 (per DCS il vano e' aperto), DOOR OPEN accesa [STIMA], niente imbardata, scuotimento ne' danni ai flap, limite 300 KIAS [TACMAN 10-99].
  Resistenza, peso e baricentro del portellone: NON TROVATI, quindi nessun effetto. Il 437 nasconde il vuoto `CargoDoor_off` (`export_edm.py`); da `_lod3` (oltre 1000 m) e nelle collisioni il portellone resta.
  Parametri: **OV10_DOOR_OFF** [DLL] 0/1, letto da `flir.lua` (FLIR tutto spento, OV10_FLIR_TAG = 7) e `systems.lua` (avviso); **OV10_PROP_DOOR_OFF** [`systems.lua`] = casella `CargoDoorRemoved`, che la DLL prende
  anche da `ed_fm_set_property_numeric` se DCS la manda (DA VERIFICARE: righe PROPRIETA' nel registro). `deployable` guarda `CargoBayGates` (86): che DCS lanci dal menu e' DA PROVARE (scenario `l_lancio`).
  Riletto nei file di DCS: il menu (`RadioCommandDialogsPanel.lua:1102-1155`) offre Disembark ogni volta che c'e' una squadra a bordo e chiama `unit:disembarking(id)`; in Lua nessun controllo di portellone,
  quota o velocita', decide il motore. Nel motore il paracadute dei soldati esiste (nomi in `bin/Transport.dll`: `procStartParachuting`, `waParachute`), le condizioni non si leggono. C-130J e CH-47F hanno lo stesso
  `out_door.cargo_generic` con `deployable`; in piu' dichiarano `unit_block` (ingombro di un paracadutista: 0.76 x 0.775 e 0.706 x 0.74 m), che noi abbiamo dal 28/12 (0.50 x 0.38 m, STIMA, DA PROVARE): senza, a terra si imbarca lo stesso, ma se in volo non esce
  nessuno e' la prima cosa da provare. A terra DCS toglie i cinque uomini in un colpo solo, 450 kg (registro di `l_truppe`, 27/12).

- **Aggiunta LANCI STANDARD, 28/12, da confermare in DCS**: il lancio non e' un carico della mod. `Missions/OV10_troops.lua` (script di missione) lancia chiunque sia a bordo: menu di DCS, CTLD, MOOSE, script del server.
  Dall'aereo di un giocatore DCS non lancia nessuno [provato il 28/12]: lo fa per pochi secondi un aereo dell'IA, tipo **OV-10A-Jump** (copia di OV10A senza armi, luci, suoni; forma `ov10_jump`, un triangolo di 1 cm, `blender/scripts/build_jump_helper.py`),
  col compito `ParatroopersDrop`. Per quel compito `InternalCargo` vuole l'uscita `rampa` e `unit_block` 0.44 x 0.74 m [provati il 28/12]: senza l'uscita gli uomini spariscono. Ripiego: discesa calcolata dallo script. Prove: `tools/check_troops.py`, scenari `l_para_*`.

### Aggiunte RADIO (28/12/2026): VHF-FM n. 1 e n. 2, HF, interfono, SRS

Fonte: NATOPS NAVAIR 01-OV10D-1, 7-2..7-9, trascrizione non pubblicata. Blocco riservato all'abitacolo: **500-639**. Comando = 3000 + argomento, connettore = `PNT_<argomento>`, parametro `OV10_SW_<ID>`.
Tutti i comandi sono del dispositivo NAV. Dispositivi nuovi, in coda: **10** FM1_RADIO, **11** FM2_RADIO, **12** HF_RADIO.

| Arg | ID | Tipo | Freddo | Caldo | Significato |
|---|---|---|---|---|---|
| 500 | FM1_MHZ | R 46, passo 1/45 | 0 | 0 | 30..75 MHz, AN/ARC-54 console sinistra davanti |
| 501 | FM1_KHZ | R 20, passo 1/19 | 0 | 0 | .00...95 |
| 502 | FM1_MODE | R 4, passo 1/3 | 0 | 1/3 | OFF, PTT, RETRAN, HOME (HOME non fa niente sul n. 1 [7-7]) |
| 503 | FM1_SQ | T2 | 0 | 0 | 0 CARR (normale), 1 DIS |
| 504 | FM1_VOL | K | .5 | .5 | volume |
| 505-509 | RFM1_MHZ, RFM1_KHZ, RFM1_MODE, RFM1_SQ, RFM1_VOL | come 500-504 | come 500-504 | come 500-504 | seconda testata del n. 1, fila bassa dell'osservatore |
| 510 | FM_CMD | T2 | 0 | 0 | VHF-FM TAKE CMD del pilota, console destra |
| 511 | RFM_CMD | T2 | 0 | 0 | FM TAKE CMD dell'osservatore |
| 512, 513 | OV10_L_FM_CMD, OV10_L_RFM_CMD | 0..1 | | | EMISSIVE verdi: chi comanda il n. 1. Comanda il pilota se i due interruttori sono uguali, se no l'osservatore: spostando il proprio si prende sempre il comando [7-7] |
| 514 | FM2_MHZ10 | R 5, passo 1/4 | 0 | 0 | 3..7, AN/ARC-131 console destra |
| 515 | FM2_MHZ1 | R 10, passo 1/10 | 0 | 0 | 0..9, valore = cifra / 10 |
| 516 | FM2_KHZ100 | R 10, passo 1/10 | 0 | 0 | decimi |
| 517 | FM2_KHZ50 | T2 | 0 | 0 | .00 / .05 |
| 518 | FM2_MODE | R 4, passo 1/3 | 0 | 1/3 | OFF, T/R, RETRAN, HOME |
| 519 | FM2_SQ | T2 | 0 | 0 | 0 CARR, 1 DIS |
| 520 | FM2_VOL | K | .5 | .5 | volume |
| 521-524 | OV10_FM2_D1.._D4 | tamburi | | | cifre del n. 2, cifra / 10; l'ultima .0 o .5 |
| 525-528 | OV10_FM1_D1.._D4 | tamburi | | | cifre della testata davanti del n. 1 |
| 529-532 | OV10_RFM1_D1.._D4 | tamburi | | | cifre della testata dietro del n. 1 |
| 533 | HF_MHZ | R 28, passo 1/27 | 1/27 | 1/27 | 2..29 MHz, AN/ARC-120 console sinistra davanti. Nasce a 03.900 |
| 534 | HF_K100 | R 10, passo 1/10 | .9 | .9 | centinaia di kHz |
| 535 | HF_K10 | R 10, passo 1/10 | 0 | 0 | decine di kHz |
| 536 | HF_K1 | R 10, passo 1/10 | 0 | 0 | kHz |
| 537 | HF_MODE | R 6, passo 1/5 | 0 | 3/5 | OFF, USB, LSB, AM, DATA, CW (DATA e CW non usati [7-9]) |
| 538 | HF_SENS | K | .5 | .5 | RF SENS |
| 539-543 | OV10_HF_D1.._D5 | tamburi | | | cifre HF |
| 544 | ICS_XMIT | R 5, passo 1/4 | 1/4 | 1/4 | scelta della radio su cui si trasmette, ordine della foto 7-4: INT, UHF, VHF n. 1, HF, VHF n. 2 |
| 545-552 | ICS_INT, ICS_UHF, ICS_VHF1, ICS_HF, ICS_HM, ICS_VHF2, ICS_TCN, ICS_MSL | P | 1 (HM 0) | 1 (HM 0) | pomelli d'ascolto: 1 tirato = si ascolta. L'apparato scelto con ICS_XMIT si sente comunque [7-4] |
| 553-560 | ICS_INT_V .. ICS_MSL_V, stesso ordine | K | .8 | .8 | girando gli stessi pomelli: volume di quel segnale. Stesso connettore del pomello, come 344 e 425 |
| 561 | ICS_HOT | P | 0 | 0 | HOT MIKE (TALK) |
| 562 | ICS_VOL | K | .8 | .8 | volume generale |
| 563 | ICS_CALL | B | 0 | 0 | CALL |
| 564-589 | | | | | IFF, vedi "Aggiunte IFF". L'interfono dell'osservatore, per ora solo disegnato, ha i numeri **592-611** (590 e 591 sono le barre nascondibili, 3.2); il primo libero e' 612 |

**Classi di DCS** (provate il 28/12/2026): UHF `avUHF_ARC_164`, che accetta **solo** la banda 225-400 qualunque cosa dica il suo script; FM e HF `avDefaultLuaRadio`, la radio generica: banda (`push_frequency_range`),
corrente (`set_on_off`) e volume (`set_volume`) si danno da Lua. Il silenziamento lo da' la DLL, perche' `set_squelch_present` da Lua non c'e'. La DLL sceglie per tutte chi trasmette.

Parametri `<R>` = UHF, FM1, FM2, HF: `OV10_<R>_DEV` numero del dispositivo (0 = spenta in controls.lua), `_ON` accesa e alimentata, `_VOL` 0..1 (apparato x pomello x volume generale, mai oltre 1), `_SQ` silenziamento.
Li scrive NAVCOM (`ics_panel.lua`), li legge `fm/src/radio.cpp`. `OV10_RADIO_SEL` = numero del dispositivo scelto con ICS_XMIT, 0 = nessuno. `OV10_FM_TONE` e `OV10_ICS_MSL` 0..1: tono fuori frequenza delle FM e volume del tono del Sidewinder, per SOUND_SYSTEM.
**Microfono** (28/12/2026): `OV10_MIC` 0 lasciato, 1 XMIT, 2 ICS (0 senza barra PRINCIPALE), lo scrive `ics_panel.lua`. La DLL chiama `ed_cockpit_voip_start_stop_transmission(dispositivo, premuto)` di CockpitBase.dll per la radio
scelta e accesa, e risponde in `OV10_VOICE` (numero della radio, -1 = non registrata). DCS registra da solo le nostre quattro radio per la voce (dcs.log, "WebRTC VOIP init"). `avIntercom` ascolta solo il comando 179, il menu.
Corrente: UHF e FM barra SECONDARIA c.c.; HF MONITOR c.c. **e** MONITOR c.a. [FO-2]; interfono PRINCIPALE. Nei 5 s fuori frequenza la FM e' spenta anche per DCS e per SRS.
Il disco di ICS_XMIT gira al contrario del valore: `reverse = true` in `controls.lua` scambia il verso del clic.

### Aggiunte IFF (28/12/2026): AN/APX-64(V)

Fonte: NATOPS NAVAIR 01-OV10D-1, 7-12..7-14 (immagini p170-p174), fig. 1-4 e 1-5, 1-46 per l'eiezione, FO-2 per le barre. Dispositivo NAV, comando = 3000 + argomento, connettore = `PNT_<argomento>`, parametro `OV10_SW_<ID>`.
Le classi di DCS (`avIFF_APX_72`, `avTransponder`) non si possono creare da Lua e non fanno niente fuori dalla cabina: la logica e' nostra, `Systems/iff_panel.lua`, caricata da `navcom.lua`.

| Arg | ID | Tipo | Freddo | Caldo | Significato |
|---|---|---|---|---|---|
| 564 | IFF_MASTER | R 5, passo 1/4 | 0 | 3/4 | OFF, STBY, LOW, NORM, EMER. Il disco con le scritte gira sotto l'indice fisso, 45 gradi orari per scatto. EMER solo se tirata |
| 565 | IFF_MASTER_P | P | 0 | 0 | la stessa manopola tirata, stesso connettore 564: due clic girano, la rotella tira e spinge |
| 566 | IFF_CODE | R 4, passo 1/3 | 2/3 | 2/3 | ZERO, B, A, HOLD: disco che gira di 45 gradi antiorari per scatto (scritte ZERO 0, B +45, A +90, HOLD +135). HOLD torna da sola su A. ZERO solo se tirata |
| 567 | IFF_CODE_P | P | 0 | 0 | la stessa manopola tirata, connettore 566 |
| 568 | IFF_AUDIO | T3 | 0 | -1 | +1 AUDIO, 0 OUT, -1 LIGHT |
| 569, 570, 571 | IFF_M1, IFF_M2, IFF_M3 | S+ | 0 | 0 | +1 TEST (molla), 0 ON, -1 OUT. M-1, M-2, M-3/A |
| 572 | IFF_MC | S+ | -1 | 0 | M-C, come sopra |
| 573 | IFF_RAD | S+ | 0 | 0 | +1 RAD TEST (molla [STIMA]), 0 OUT, -1 MON: senza effetto |
| 574 | IFF_IDENT | S+ | 0 | 0 | +1 IDENT (molla), 0 OUT, -1 MIC |
| 575 | IFF_M4 | T2 | 0 | 1 | MODE 4: 1 ON, 0 OUT |
| 576 | IFF_1A | R 8, passo 1/10 | 0 | 0 | MODE 1, prima cifra 0-7, valore = cifra / 10 |
| 577 | IFF_1B | R 4, passo 1/10 | 0 | 0 | MODE 1, seconda cifra 0-3 |
| 578, 579, 580, 581 | IFF_3A, IFF_3B, IFF_3C, IFF_3D | R 8, passo 1/10 | .1, .2, 0, 0 | come a freddo | MODE 3/A, 1200 alla nascita [STIMA: codice VFR USA] |
| 582, 583 | IFF_REPLY_P, IFF_TEST_P | B | 0 | 0 | spie da premere, prova della lampada |
| 584, 585 | OV10_L_IFF_REPLY, OV10_L_IFF_TEST | 0..1 | | | EMISSIVE delle due spie: REPLY verde, TEST come sulla foto |
| 586 | IFF_ANT | T3 | 0 | 0 | IFF ANT SEL: +1 TOP, 0 BOTH, -1 BOTTOM. Senza effetto |
| 587 | IFF_EMER_G | T2 | 0 | 0 | osservatore, guardia dell'EMERGENCY IFF: 1 aperta. Chiudendola l'interruttore torna su NORMAL |
| 588 | IFF_EMER | T2 | 0 | 0 | osservatore, EMERGENCY IFF: 1 ON, 0 NORMAL; si muove solo con la guardia aperta, stesso schema delle altre guardie |
| 589 | OV10_ALT_FLAG | 0..1 | | | bandierina OFF in alto a sinistra dell'altimetro AAU-21/A davanti (l'encoder del modo C): 1 = visibile, cioe' encoder senza corrente alternata [7-15]. Non dice niente del trasponditore. Oggi e' dipinta e si vede sempre: va tolta dal quadrante |

Le rotelle 576-581 sono i tamburi stessi: la cifra che si legge e' il valore x 10. La spia IFF del pannello avvisi c'e' gia': argomento 163, `OV10_L_IFF`, della DLL.

Parametri nuovi, scrive NAVCOM: `OV10_IFF_ON` 1 = pannello vivo; `OV10_IFF_STATUS` 0 spento o in attesa, 1 risponde, 2 IDENT; `OV10_IFF_M1`, `OV10_IFF_M2`, `OV10_IFF_M3` codice come numero decimale (7700), -1 = modo spento; `OV10_IFF_M4` 0/1, sempre 0 con MASTER su OFF o STBY, anche con l'EMERGENCY IFF dell'osservatore [7-15];
`OV10_IFF_MIC` numero della radio di SRS il cui tasto fa partire IDENT, contato come `selected` (letto nel programma di SRS 2.4.1.0), -1 = nessuna; `OV10_IFF_CAUT` 1 = spia IFF accesa (la legge la DLL e la passa per prova luci e attenuazione come le altre). Li legge `SRS/autoload.lua`.
Spia IFF: lettura fedele di 7-15, cioe' corrente e MASTER non su OFF, con i codici azzerati (o l'apparato guasto [STIMA]). MODE 4 su ON **non** serve: il manuale lo fa controllare a spia gia' accesa.
Riscaldamento 2 minuti [7-16]; la nota di 7-14 dice 5. HOLD: tenuto 2 s a terra con corrente, poi 15 s di corrente. Eiezione del pilota [1-46]: **non fatta**, DCS non la dice all'abitacolo.
- Fiamme, argomenti esterni 480-488 scritti dalla DLL, solo locali: 480-483 quanto brucia ciascuno dei quattro attacchi, 484 fotogramma, 485 angolo della scia dalla coda (0 indietro, 0.5 = 90 gradi, 1 avanti), 486 piano della scia attorno a X (-1..1 = +-180 gradi, 0 in su), 487 allungamento (0 fermo, 1 in volo), 488 fase del fumo. Dettagli in `08_danni.md`, cap. 4 e 8.
