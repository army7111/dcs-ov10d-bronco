# 08 - Modello dei danni: contratto fra DLL, 3D e abitacolo

Fonti: ND = NATOPS OV-10D (pagina manuale), DMG = `Scripts/Aircrafts/_Common/Damage.lua`, API = `wHumanCustomPhysicsAPI.h`.
Tutto cio' che non ha fonte e' **STIMA** e va scritto accanto al numero. Assi: modello Blender x avanti, y sinistra, z alto; DCS x avanti, y alto, z destra.

## 1. Celle, gusci di collisione, argomenti

Ogni riga e' un guscio nell'EDM di collisione **e** una voce di `Damage` (uno a uno, altrimenti "Corrupt damage model"). Gli argomenti sono quelli piu' usati
nei moduli ED. DCS scrive da solo argomento = danno (0 intatto .. 1 distrutto); la DLL non li scrive mai. Nessuno sta in `net_animation`.

| Cella | id | Pezzo (metri Blender) | Arg | A 1 |
|---|---|---|---|---|
| NOSE_CENTER | 0 | fusoliera x > 4.15 con torretta, pitot | 146 | fori |
| CABIN | 3 | fusoliera 0.75 < x < 4.15 | 65 | fori |
| FUSELAGE_BOTTOM | 82 | fusoliera x < 0.75, portellone, vano di carico, gobba dorsale, carenature alla radice dell'ala | 152 | fori |
| FUSELAGE_TOP | 99 | tettuccio e porte | 151 | vetri rotti |
| FUSELAGE_LEFT_SIDE / _RIGHT_SIDE | 9 / 10 | sponsoni | 154 / 153 | fori |
| CREW_1 / CREW_2 | 90 / 91 | sagome dei due occupanti (scatole attorno a pilota e osservatore) | - | - |
| ENGINE / ENGINE_R | 11 / 12 | trave x > -0.65: motore, ogiva, scarico | 167 / 161 | fori e fuliggine |
| TAIL_LEFT_SIDE / TAIL_RIGHT_SIDE | 56 / 57 | trave x < -0.65 | 158 / 157 | fori |
| WING_L / WING_R | 35 / 36 | ala, fino a abs(y) = 2.56 | 225 / 215 | fori |
| WING_L_OUT / WING_R_OUT | 23 / 24 | ala oltre abs(y) = 2.56 | 223 / 213 | **si stacca** |
| FLAP_L / FLAP_R (interni) | 37 / 38 | | 227 / 217 | **si stacca** |
| FLAP_L_OUT / FLAP_R_OUT | 31 / 32 | | 228 / 218 | **si stacca** |
| AILERON_L / AILERON_R | 25 / 26 | | 226 / 216 | **si stacca** |
| FIN_L_TOP / FIN_R_TOP | 39 / 40 | | 244 / 241 | fori (regge il piano di coda) |
| RUDDER_L / RUDDER_R | 53 / 54 | | 248 / 247 | **si stacca** |
| TAIL | 55 | piano orizzontale | 159 | fori |
| ELEVATOR_L | 51 | equilibratore, pezzo unico | 240 | **si stacca** |
| WHEEL_F / WHEEL_L / WHEEL_R | 83 / 84 / 85 | | 134 / 136 / 135 | gomma a terra |

`deps_cells`: WING_L -> WING_L_OUT, FLAP_L, FLAP_L_OUT, AILERON_L; WING_L_OUT -> FLAP_L_OUT, AILERON_L; FIN -> RUDDER; TAIL -> ELEVATOR_L; stessa cosa a destra.
La trave non trascina la coda: i due piani verticali reggono insieme il piano orizzontale.

Quando si stacca un pezzo spariscono anche i suoi figli (con l'ala esterna: alettone, flap esterno, diruttori, luce d'estremita', scaricatore, pilone alare).

## 2. Impianti per cella (li decide la DLL)

A ogni calo d'integrita' `D` di una cella ogni componente intatto li' dentro si guasta con probabilita' `1 - (1 - D)^k` (k = esposizione, **STIMA**). Il generatore
casuale e' della DLL, con seme fisso nelle prove. Nessun guasto se la cella non e' stata colpita. Dove c'e' un fatto del manuale e' citato.

| Cella | Componenti |
|---|---|
| NOSE_CENTER | tubo di Pitot (ND fig. 1-1 n. 1), torretta FLIR (27), faro, sterzo del ruotino |
| CABIN | sonda dell'incidenza (24), vano elettrico (7): invertitore 1, invertitore 2; ossigeno (8) |
| FUSELAGE_BOTTOM | centralina idraulica sopra il vano di carico (ND 1-28), radio HF (13), giroscopio MD-1 (21), invertitore 3 e alimentazione FLIR (15-17) |
| ENGINE, ENGINE_R | motore, olio (ND 5-11: messa in bandiera da sola con temperatura che sale), generatore, tubo del carburante, incendio di gondola |
| TAIL_LEFT_SIDE | meta' sinistra dei comandi di coda (ND FO-4: "empennage dual control system"), vano radio (48): UHF, TACAN, FM 2, bussola; batteria (46, lato da confermare sulla figura) |
| TAIL_RIGHT_SIDE | meta' destra dei comandi di coda, vano elettronico (57): FM 1, IFF, invertitori; batteria |
| WING_L, WING_R | serbatoio interno (67 gal l'uno, ND fig. 1-10), centrale di alimentazione (meta' e meta'), cavo degli alettoni di quel lato |
| WING_L_OUT, WING_R_OUT | serbatoio esterno (38 gal l'uno) |
| CREW_1, CREW_2 | pilota, osservatore |

Regole che vengono dal manuale:
- **Comandi di coda doppi**: con una trave colpita restano equilibratore e timoni; si perdono solo se sono tagliate tutte e due le vie.
- **Serbatoi autosigillanti con schiuma** (ND 1-20): foro piccolo = perdita che cala da sola; foro grande = perdita che resta. La schiuma rende raro l'incendio dei serbatoi.
- **Nessun estintore** (ND 5-11): l'incendio di motore si combatte con CONDITION LEVER su FEATHER & FUEL SHUT-OFF e FUEL EMERG SHUT OFF. "If fire persists: EJECT".
- **Gomma che scoppia nella gondola** (ND 5-12): con incendio e carrello su il danno cresce; abbassare il carrello lo evita.
- **Olio perso** (ND 5-11): pressione che oscilla e cala, giri e coppia che pendolano, poi bandiera automatica.
- **Generatore**: spia GEN; restano l'altro e le batterie. Tutti e due fuori: 20 minuti di batteria (ND 1-23).
- **Invertitore 1**: spia INST PWR, si rimedia con INV NO. 2 (ND 5-13). Invertitore 2: si perde il TACAN salvo interruttore su ALT.
- **Idraulica**: perdita = carrello solo per gravita' sotto i 120 KIAS circa, flap solo col comando alterno, niente sterzo.
- **Flap asimmetrici**: ND 5-14.

## 3. Dalla DLL all'abitacolo: parametri

La DLL pubblica a ogni passo (0 = sano, 1 = guasto; sfumato dove detto):
`OV10_DMG_PITOT`, `OV10_DMG_AOA`, `OV10_DMG_GYRO`, `OV10_DMG_FLIR`, `OV10_DMG_UHF`, `OV10_DMG_TACAN`, `OV10_DMG_COMPASS`, `OV10_DMG_INV3`,
`OV10_DMG_FM1`, `OV10_DMG_FM2`, `OV10_DMG_HF`, `OV10_DMG_IFF`,
`OV10_DMG_OXY`, `OV10_DMG_LAMP` (faro), `OV10_DMG_GUN_L`, `OV10_DMG_GUN_R` (sponsoni), `OV10_DMG_PILOT`, `OV10_DMG_OBS` (sfumati 0..1), `OV10_DMG_SMOKE` (fumo in cabina 0..1).
Quello che la DLL calcola gia' (lancette, spie, barre elettriche) lo guasta la DLL; il Lua guasta solo i suoi dispositivi (radio, TACAN, FLIR, armi) leggendo questi parametri.
**Un parametro assente o non leggibile vale 0**: senza DLL nuova l'abitacolo si comporta come prima.

## 4. Eventi verso DCS (API)

- `ED_FM_EVENT_STRUCTURE_DAMAGE`: cella e **danno totale = 1 - integrita'**, per danno che cresce da solo (incendio, sovraccarico). **[misurato in DCS 2.9.34 il 27/12, scenario `g_eventi`]**
  l'header dice "integrity factor like in ed_fm_on_damage", ma mandando 0.95 torna integrita' 0.052. Vale il massimo (0.2 e 0.2: resta 0.80; 0.3 poi 0.5: 0.50), 0 non fa niente, l'eco arriva a scatti di circa 1/252.
- `ED_FM_EVENT_FIRE`: indice, posizione, direzione, velocita', scala; scala 0 spegne. Indici: 1 gondola sinistra, 2 gondola destra, 3 ala sinistra, 4 ala destra.
  **[misurato il 27/12]** DCS lo accetta ma non disegna niente: provati scale 0.3-12, velocita' 0-30, cinque direzioni, indici 0-23, con e senza messaggio, una volta o ripetuto a ogni passo.
  Le fiamme stanno quindi nel modello (`blender/scripts/fire.py`, rifatte il 28/12), livelli 0-3. Argomenti scritti dalla DLL, nessuno in `net_animation` (mai aggiunti): in rete gli altri non le vedono.
  | Arg | Significato |
  |---|---|
  | 480, 481, 482, 483 | grandezza 0..1: gondola sinistra, destra, ala sinistra, destra; sotto 0.02 non si disegna niente |
  | 484 | fotogramma delle fiamme, k/8 |
  | 485 | angolo della scia dalla coda: 0 indietro, 0.5 = 90 gradi, 1 avanti |
  | 486 | piano della scia attorno a X: -1..1 = +-180 gradi, 0 in su, + a destra |
  | 487 | allungamento: 0 fermo, 1 in volo |
  | 488 | fase del fumo 0..1, continua |

  Sbuffi piatti a bordi sfumati (due facce opposte, `ALPHA_BLENDING`, `Opacity Fresnel` che li spegne visti di taglio), base nera ed emissivo: il sole non li illumina. Emissivo 9, misure e colori sono STIME.
  Perche' non i Fake Omni, che pure guardano sempre la camera: `fake_lights_common.hlsl` moltiplica il disegno per un profilo d'alone con un peso (`scatteringWeight`) deciso dal motore e scritto in nessun file.
  Con peso 1 fuori dal centro resta meno dell'1% della luce [calcolato dalla tabella `haloIntensityE954.dds`]: il fuoco sparirebbe. Le carte ALPHA_BLENDING emissive invece in DCS si vedono (foto del 27 e 28/12).
  Texture: `ov10d_open_flame_diff` (nera, forma nell'opacita', 2048x1024), `ov10d_open_flame_glow` (colore, 1024x512), `ov10d_open_firesmoke` (256x256). Bordo dei riquadri a opacita' zero fino a 8 pixel
  per riquadro (mip 5): si possono dimezzare cinque volte senza che i fotogrammi si mescolino. **L'aspetto nuovo non e' ancora stato visto in DCS.**
- Fuoco messo da DCS: con `FUSELAGE_BOTTOM` a danno 0.8 l'aereo brucia da solo in `fires_pos[1]`, conta come perso e dopo circa 10 s esplode. Non si comanda e non si spegne.
- `ED_FM_EVENT_FAILURE`: solo se serve far vedere un'avaria a DCS.

## 5. Avarie dell'editor di missione

Restano `L_ENGINE`, `R_ENGINE`, `BOOST_PUMP`, `FLAPS`, `HYD`. Si aggiungono, con lo stesso effetto del componente colpito: `L_OIL`, `R_OIL`, `L_GEN`, `R_GEN`, `L_FIRE`,
`R_FIRE`, `INV1`, `INV2`, `INV3`, `PITOT`, `GYRO`, `AOA`, `FLIR`, `UHF`, `TACAN`, `COMPASS`, `FM1`, `FM2`, `HF`, `IFF`, `L_FUEL_LEAK`, `R_FUEL_LEAK`, `NWS`, `L_AIL_CABLE`, `R_AIL_CABLE`, `L_TAIL_CABLE`, `R_TAIL_CABLE`.

## 6. Chi possiede i file

- **FM**: `fm/**`.
- **3D**: `blender/**`, `tools/make_dds.py`, `tools/check_damage.py`, `mod/OV-10D/Shapes`, `mod/OV-10D/Textures`; tabelle `Damage` e `DamageParts` di `OV-10D.lua`; `arg_wheel_damage` in `Suspension.lua`.
- **ABITACOLO**: `mod/OV-10D/Cockpit/Scripts/**`; tabella `Failures` di `OV-10D.lua`.
- **COLLAUDO**: `tools/dcs_test/**`.
- La DLL installata e `git` li tocca solo chi coordina.

## 7. Scostamenti accettati (27/12)
- Le due batterie [FO-1, voce 46] stanno nelle travi a x -0.44..-0.66: celle ENGINE / ENGINE_R, non TAIL_*_SIDE.
- Gli invertitori 1 e 2 [FO-1, voce 57] stanno nella trave destra: TAIL_RIGHT_SIDE, non CABIN.
- La bussola guasta la ferma la DLL (OV10_HSI, fm/src/ov10_compass.h); riparata si riallinea. La bussola di riserva non si guasta.
- Sotto meta' integrita' il motore perde carburante anche a tubo sano, da zero in su: 0.05 (1 - 2D') kg/s [STIMA].
- FM 1, FM 2, HF e IFF si guastano dal 28/12, con le radio che li leggono. L'FM 1 (AN/ARC-54) e l'IFF-SIF stanno nella trave destra [FO-1, voce 57], l'FM 2 nella sinistra [48], l'HF in fusoliera dietro [13]. Probabilita' STIMA.

## 8. Schianto (28/12) - provato in DCS su pista; pendii, ponti e rete mai

Codice: `fm/src/ov10_crash.h`, chiamato da `crash_update` in `ov10_fm.cpp`. DCS non dice alla DLL quando tocca la fusoliera e l'API non ha un evento che distrugge l'aereo:
l'urto si ricava da quota sul suolo, normale, assetto e velocita', e la distruzione si chiede azzerando le celle che DCS ha azzerato negli impatti veri [f_zu23 e d_danni, 27/12].
**DCS fa il CRASH quando le azzera la DLL** [visto il 28/12: `k_schianto_1_fermo`, `4`, `6`, `7`: S_EVENT_CRASH, esplosione, relitto].
Da rifinire: `level` si misura sull'orizzonte, non sul suolo, quindi in salita oltre i 5-6 gradi la soglia si dimezza; nei primi 0.3 s dal tocco una normale a 20 gradi distrugge anche a 1.5 m/s [banco, 28/12].

- Forza dell'urto: `S = max(vn^2 - vc^2, 0) / 6.1^2`. `vn` = velocita' contro il suolo (massimo degli ultimi 0.05 s, STIMA; se nell'ultimo secondo hanno portato le ruote vale quella del momento).
  `vc` = quanto regge il carrello: 6.1 m/s = 20 ft/s, affondata di progetto [NR70H-570, tab. A4-2], con carrello bloccato, beccheggio -3..+10 e rollio sotto 10 gradi (STIMA); ruote a terra in un altro assetto 3.05 m/s = 600 ft/min
  [ND 1-64, 3-17]; pancia 0.
- La normale del suolo e' smorzata su 0.1 s, e dopo 0.3 s di ruote a terra conta solo la velocita' verticale (STIME): prima un ciglio o un cambio di pendenza di 12 gradi sotto un aereo sano in corsa a 90 kt lo distruggeva [prova a tavolino del 28/12].
  Oltre 37 gradi di pendenza la luce si misura sulla verticale, la velocita' sulla normale. Dritto sulle ruote la cellula non puo' toccare: un oggetto basso sotto l'aereo non ferma le eliche.
- La cellula tocca quando il punto piu' basso della sagoma (torretta, muso, ventre, sponsoni, derive, tettuccio, ali finche' ci sono; misurati su `ov10d_exterior.blend`) sta a meno di 0.15 m dal suolo (STIMA). Sotto 1 m/s striscia e basta (STIMA).

| Caso | Che cosa succede | Soglie |
|---|---|---|
| ruote entro 6.1 m/s | niente | fonti sopra |
| S < 1: pancia fino a 6.1 m/s, ruote fino a 8.6 | `FUSELAGE_BOTTOM` e sponsoni a danno S / 2 | STIMA |
| 1 <= S < 2: pancia fino a 8.6, ruote fino a 10.6 | le stesse celle a danno 0.7, equipaggio a 0.3. Mai 0.8: li' DCS mette il suo fuoco (cap. 4) | STIMA |
| S >= 2 | distrutto | STIMA |
| pancia a terra oltre 3.05 m/s con ala esterna, ala o coda gia' persa da 0.3 s | distrutto | STIMA |
| ali strappate da DCS entro 1 s da un urto oltre 3.05 m/s e 20 m/s di corsa | distrutto | STIMA |
| capovolto o oltre 60 gradi, cellula a terra, piu' di 15 m/s | distrutto | STIMA |
| pancia a terra con l'elica che gira e le pale nel suolo | motore bloccato, cella a danno 0.4 | STIMA |

- Distrutto: nello stesso passo, una volta sola, a danno 1 le celle 0, 3, 9, 10, 11, 12, 82, 90, 91. Se dopo 1 s DCS chiama ancora la DLL, una volta anche 35, 36, 55, 56, 57.
- Primo secondo di missione: niente. Immortale: niente. Riparazione, rinascita e missione nuova azzerano tutto. Suolo che salta in su (tetti, ponti): non e' un urto.
- Ostacoli verticali (alberi, case): la DLL non li vede. Il registro scrive `COLPO` quando una forza esterna da' piu' di 8.6 m/s in 0.1 s: serve a decidere la regola dopo averla misurata in DCS.
- Fiamme: argomenti esterni 485 (angolo dalla coda), 486 (piano), 487 (allungamento), 488 (fase del fumo), da `FlameTrail` in `ov10_exterior.h`: indietro in volo, in su da fermo (gas a 4 m/s, ritardo 0.3 s, tutta distesa a 40 m/s: STIMA).
  Con la cella 82 a danno 0.8 o piu' le nostre fiamme (480-483) si spengono in 1 s: c'e' il fuoco di DCS.
- Prove: `fm/test/systems.cpp`, `flight.cpp`, `dll.py`; in DCS gli scenari `k_schianto_*`, con la DLL di prova (in Release non c'e' il registro).
