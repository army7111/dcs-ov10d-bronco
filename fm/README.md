# Modello di volo dell'OV-10 (D di base, A come variante)

Modello di volo esterno (EFM) per DCS World, scritto da zero in C++.

- `src/ov10_core.h` — tutta la fisica, senza dipendenze da DCS.
- `src/ov10_airdata.h` — errore di posizione dell'anemometro e comprimibilità; `src/ov10_ground.h` — peso sulla ruota sinistra e passo mostrato dell'elica.
- `src/ov10_fm.cpp` — collegamento con DCS (comandi, stato, carburante, animazioni, strumenti).
- `src/ov10_cues.h` — sonda e unità d'angolo d'attacco, avviso di stallo, scuotimenti, trim (partenza dolce), zona morta dei freni, sterzo, freno di parcheggio.
- `src/ov10_damage.h` — celle, guasti degli impianti, incendi, avarie previste, riparazione, sovraccarico (contratto: `reference/dcs/08_danni.md`); `src/ov10_tanks.h` — carburante dei serbatoi alari, lato per lato; `src/ov10_electric.h` — barre elettriche; `src/ov10_exterior.h` — luci esterne e porte; `src/ov10_panel.h` — strumenti minori e luci interne. Li prova `test/systems.cpp`.
- `src/ov10_crash.h` — urto col suolo, danni e distruzione allo schianto (contratto: `reference/dcs/08_danni.md`, cap. 8); la direzione delle fiamme sta in `ov10_exterior.h` (`FlameTrail`). Li provano `test/systems.cpp`, `test/flight.cpp` (contatto duro e atterraggi) e `test/dll.py`.
- `src/ov10_negg.h` — olio e carburante oltre i 10 s a g nulli o negativi; `Deck` in `src/ov10_ground.h` — velocità del ponte di una nave. Li provano `test/propulsione.cpp`, `test/suolo.cpp` e `test/dll.py`.
- `src/ov10_systems.h` — pompe dei serbatoi esterni, strumenti senza corrente, ciclo del motorino, leve di carrello e flap, pressione dell'altimetro. Lo prova `test/cabin.cpp`.
- `src/ov10_reverse.h` — inversione: coppia e spinta dell'elica a passo negativo, giri dall'equilibrio col motore, calo di giri; `src/ov10_heat.h` — calore di freni, turbina e motorino. Li prova `test/engine.cpp`.
- `src/ov10_vibration.h` — appoggio delle ruote, vibrazione di eliche e armi, pioggia sul vetro. `tools/check_sounds.py` — suoni e vibrazioni misurati con la DLL e il Lua veri.
- `test/cold_start.py` — avviamento da tasto con i dispositivi Lua veri e la DLL vera insieme, senza DCS. `tools/check_params.py` — ogni parametro letto in cabina ha chi lo scrive.
- `test/gear.cpp` — banco del carrello: legge `Suspension.lua`, `OV-10D.lua`, `entry.lua` e simula caduta, atterraggio, rullaggio, frenata. `test/dll.py` carica la DLL
  compilata senza DCS, con un abitacolo finto (`test/fake_cockpit.cpp`): massa del carburante, interruttori, avviamento, freno.
- `test/bench.cpp` — banco di prova che confronta il modello con i dati reali, senza DCS; ogni confronto con
  tolleranza stampa `NO` se è fuori, e l'uscita è 1. `test/lights.cpp` prova spie e strumenti.
- `src/ov10_gust.h` — rollio, beccheggio e imbardata dalle raffiche; `src/ov10_stall.h` — semiali non uguali e scia allo stallo; `src/ov10_noise.h` — numeri casuali con seme. Interruttori `OV10_GUST`, `OV10_GUST_FIELD`, `OV10_STALL_ASYM`
  in `ov10_config.h`; in missione il seme cambia ogni volta, `OV10_DMG_SEED` lo fissa. `test/aria.cpp` prova raffiche e variometro; la variabile `OV10_SEED` cambia il seme di `flight.exe`.
- `test/flight.cpp` — pilota simulato (6 gradi di libertà, carrello con la molla di DCS): mani libere, decolli, salita, stalli, viti, riattaccata con un motore, atterraggio
  con 20 kt al traverso, tocca e vai, rullaggio, tonneau, virata, barra tutta avanti o indietro e rilasciata; criteri dei NATOPS. `flight.exe cartella_mod -v vite` stampa la traccia. Base comune in `test/sim.h`.
- `test/suolo.cpp` — corse, rosa del vento, effetto suolo, contatto, ponte, inversione, vortici: tabelle più righe `soglia`, uscita 1 se una è fuori; `suolo.exe cartella_mod sezione` ne fa una sola.
  `test/propulsione.cpp` — motori ed eliche a tappeto: `ERR` fa fallire, `BUCO` segna le mancanze dichiarate.
- `test/yov10.cpp` — lo stesso nucleo con la geometria del YOV-10A della NASA contro le misure di volo della CR-2135. `test/tunable.py` fa la copia del nucleo a costanti modificabili.
- `test/sensitivity.cpp`, `sensitivity.py` — graduatoria delle costanti stimate per effetto su quello che sente il pilota (`test/sensitivity_D.txt`).
- `test/charts.cpp` — non è una prova: dà a `tools/make_manual_charts.py` i dati dei grafici del manuale.
- `build.ps1` compila `mod/OV-10D/bin/OV10D_FM.dll`; `test.ps1` compila ed esegue il banco.

Servono i Build Tools di Visual Studio (C++) e DCS installato: le intestazioni dell'API di
Eagle Dynamics si leggono da `<DCS>\API\include` e non sono copiate nel repository.

## Come funziona

- **Ala a strisce**: 12 strisce, ciascuna con il suo angolo d'attacco locale (comprese le velocità
  dovute a rollio e imbardata), la sua quota di flap, alettone, diruttore e soffio dell'elica.
  Smorzamento di rollio, imbardata inversa e caduta d'ala nascono dalla geometria, non da coefficienti.
- **Stallo progressivo**: il carico lungo l'apertura segue l'approssimazione di Schrenk per ala
  rettangolare, quindi la radice stalla prima delle estremità.
- **Soffio delle eliche**: le strisce dietro i dischi e quasi tutta la deriva (87% con l'aria in asse [ND 4-2, il numero è STIMA], meno quando i flap abbassano la scia) vedono la velocità della
  scia (teoria del disco attuatore), ognuna col proprio angolo di flusso. È ciò che permette gli atterraggi corti con motore. In inversione l'aria dietro le eliche rallenta: a 80 kt l'ala perde circa metà della portanza e i timoni metà dell'effetto.
- **Un'elica sola**: la scia gira e spinge di fianco la deriva, e con l'aereo in incidenza il centro di spinta si sposta verso la fusoliera (`SWIRL`, `PFAC`, `FIN_WAKE`, `FIN_RISE`). Gruppo STIMA controllato sulle velocità minime di controllo: la ripartizione fra le cause non è misurata.
  Ogni elica è anche un giroscopio (inerzia 16 kg·m², STIMA); con tutte e due i momenti si annullano.
- **Eliche e motori**: potenza all'albero → spinta con disco attuatore e rendimento di profilo;
  ritardo del motore, consumo, bandiera in 2 s, passo verso la bandiera (NTS) se il motore si spegne con la leva avanti.
- **Al contatto** la spinta resta quella di FLIGHT IDLE: sotto il fermo la leva ci va solo se il pilota la porta [ND 1-15, 1-16]. Con gli assi di DCS vale da quando si chiede l'inversione, o sotto 15 m/s rispetto alla superficie (STIMA), leva per leva.
- **Giri**: aprendo la manetta in NORMAL FLIGHT la potenza che fa salire i giri manca all'elica per un attimo, chiudendola si aggiunge [ND 1-19]; circa 4 s per arrivare al 95%. Quota di potenza, ritardo e ampiezza del colpo STIMA. La coppia allo strumento sente solo l'inerzia della turbina (12 parti su 28, STIMA).
- **Leve a terra** (peso sulla ruota principale sinistra): dal minimo a terra (780 N in tutto, sotto l'attrito di rotolamento)
  alla potenza militare; con l'inversione, da GROUND START (spinta nulla) a inversione piena (-11 kN). In volo l'inversione non entra.
  In inversione spinta e coppia crescono con la velocità, e i giri li decide l'equilibrio col motore. Entro i limiti del manuale (T.O./LAND, sotto 100 KIAS, 75 sopra 37,8 °C [ND 1-62]) regge da 0 a 5000 ft;
  molto più veloci, o in NORMAL FLIGHT con la leva a fondo di colpo, i giri cadono e la TIT sale; si rimedia riportando subito le leve a GROUND START [ND 1-20].
- **Leva di condizione**: FUEL SHUT-OFF chiude solo il combustibile, FEATHER & FUEL SHUT-OFF mette anche in bandiera. A terra l'elica fermata con la leva in FULL REVERSE resta sui blocchi di passo
  piatto; se no le molle la portano in bandiera e prima di riavviare va tolta con AIR START su CRANK [ND 1-19, 3-8, 3-16]. I tasti di avviamento e arresto lo fanno da soli.
- **Coda**: piano orizzontale con deflessione di scia dell'ala, che cresce con la spinta e satura oltre 11° (CR-2135), in ritardo del tempo di volo fra ala e coda; due derive con timoni.
- **Valori non finiti** (NaN, infinito) da DCS, assi o parametri dell'abitacolo: scartati all'ingresso, vale l'ultimo buono; se il nucleo ne produce, torna allo stato del passo prima. Prova in `test/dll.py`.
- **Effetto suolo** su portanza (+8% con le ruote a terra), resistenza indotta e deflessione di scia in coda: curva di Wieselsberger [NACA TM 77], coefficienti STIMA.
- **G nulli o negativi**: fino a 10 s niente [ND 1-62]; poi cala l'olio e l'elica va verso la bandiera [ND 4-7], più tardi manca il carburante. Tempi STIMA, diversi fra i lati (14 e 17 s, 23 e 27 s).
- **Velocità rispetto alla superficie** per sterzo, freni, porte, rumore e leva dietro il fermo: su una nave in moto si toglie quella del ponte, presa quando l'aereo è fermo coi freni premuti. Il calore dei freni usa la forza lungo la ruota che DCS restituisce.
- **Contatto** oltre 6,1 m/s di progetto [NR70H-570, tab. A4-2]: si rompono in proporzione fusoliera e ruote principali (STIMA). Fra 9 e 13° d'assetto e fra 8 e 12° di rollio la soglia scende con continuità.
- **Portanza massima** ridotta dal carrello esteso (flap 0 e 20) e, coi flap, dalla velocità e dal fattore di carico.
- **Anemometro**: velocità calibrata meno l'errore di posizione (fig. 11-3, del 1968: precede il muso della D).

- **Avviamento** a stati [1-11, 3-8, 3-9]: motorino, fiamma fra il 10% e il 15%, stacco e salto dello strumento da scarico a ingresso turbina al 50%. Senza leva di condizione
  resta al 20%; ABORT non toglie il carburante, la leva sì; EMERGENCY SHUTOFF spegne dopo 40 s. In volo solo con AIR START e sotto 20.000 ft [ND 5-10]. Ritmi dei giri stimati.
- **Caldo e freddo** (solo D, fig. 11-10): coppia e potenza militare seguono temperatura e pressione vere; al giorno standard il risultato è identico a prima. La variante A usa solo la densità.
- **Smorzatore d'imbardata** a un solo canale, interruttore YAW DAMP; guadagno e filtro stimati, tarati perché a 190 KIAS l'oscillazione si spenga in un ciclo e mezzo.
- **Massa del carburante**: DCS non la conosce; `ed_fm_change_mass` gli comunica le differenze, un serbatoio per volta, alla posizione di ciascuno.
- **Danni e avarie**: l'integrità di ala, alettoni, flap, derive, timoni, coda, equilibratore, motori e ruote riduce in proporzione forze, potenza e freni (leggi STIMATE).
  L'ala esterna (oltre 2,56 m) a zero si stacca: via le sue strisce, alettone, flap esterno, serbatoio e 120 kg di struttura (STIMA). A 4600 kg e 200 kt si vola e si vira dalle due parti;
  controllo da 130 kt in scivolata, da 180 kt senza (`test/systems.cpp`). Ogni calo d'integrità tira a sorte i componenti della cella (33, probabilità STIMATE); seme diverso a ogni
  missione, fissabile con la variabile d'ambiente `OV10_DMG_SEED`. Incendio di gondola: cresce, consuma motore e ala, si combatte con FEATHER & FUEL SHUT-OFF e FUEL EMERG SHUT OFF,
  può persistere [5-11]; a carrello su scoppia la gomma [5-12]. Avarie dall'editor: le 28 del contratto, cap. 5. Ad aereo intero le forze sono identiche al bit a quelle senza danni.
  Piano di coda e derive a zero restano al loro posto coi fori e portano la metà, come l'ala interna (STIMA): si perdono solo equilibratore e timoni.
  Senza idraulica il carrello scende per gravità e si blocca sotto 120 KIAS, i flap vanno solo con ALT FLAPS (40° in un minuto) [5-14].
- **Sforzo di barra** (`feel` in `ov10_core.h`, `OV10_STICK_FORCE` = 1): l'asse di beccheggio vale come forza della mano, 42 lb a fondo corsa (metà della trazione massima di un braccio,
  MIL-STD-1797A), e l'equilibratore cede in gradi per libbra secondo la velocità, attorno alla posizione del trim. La cedevolezza viene dalle curve di sforzo per g del costruttore per
  l'OV-10A [MIL-STD-1797A fig. 102-103]: il banco le riproduce entro il 15% da 160 a 350 KEAS. Mezza corsa vale circa 4,5 g da 220 a 350 nodi; prima, a 350, ne bastava un settimo.
  Peso e baricentro di quelle figure non sono scritti: 9700 lb e 25,5% sono STIMA. Le frecce della tastiera muovono la stessa forza con una rampa.
- **Sovraccarico** (`Overstress`, `OV10_OVERSTRESS` = 1): conta la portanza, non gli urti. Oltre il limite d'impiego la cellula scricchiola e vibra; oltre 1,15 volte la resistenza l'ala resta storta
  (l'aereo tira di lato); oltre 1,5 volte per un quarto di secondo si stacca **una** ala esterna. Resistenza della cellula dell'OV-10A: 6,5 g a 9.700 lb, 5,5 a 11.100, 4,5 a 13.142 [NA 1-65]; rollando il 20% in meno [1-62].
  Tempi e misura della deformazione: STIMA. Si ripara a terra.
- **Velocità oltre il limite** (stesso interruttore, `FlapOver` e `Overspeed`): coi flap giù a 1,22 volte la loro velocità (159 KIAS a 40°, 193 a 20°) si stacca un flap esterno. Ad aereo pulito fino a 1,15 volte il limite
  (402 KIAS in basso) solo scuotimento, poi ali esterne e coda si logorano, oltre 1,25 (437 KIAS) se ne stacca un pezzo in circa 4 s. Il limite scende da 350 a 315 KIAS a 20.000 ft. Soglie e tempi STIMA.
- **Alettoni e pedali**: ritardo di 0,15 e 0,10 s (STIMA). Oltre `V_ROLL` e `V_RUD` la forza del pilota non porta più le superfici a fondo corsa. Il trim di beccheggio vale 20 lb per parte [ND 4-1].
- **Spento di fabbrica** in `ov10_config.h`: `OV10_FFB` (barra a ritorno di forza).

- **Corrente** (`OV10_FM_SYS` = 1): avviamento, idraulica, trim, pompe, strumenti, spie e luci seguono le barre di FO-2. Con la batteria sola la primaria si stacca durante l'avviamento.
  A terra la batteria non scende sotto una carica d'avviamento (comodità, dichiarata). Se il dispositivo Lua SYSTEMS non risponde tutto è alimentato e i tasti li esegue la DLL.
- **Serbatoi esterni** [1-22]: 735 lb/h per pompa, posto diviso in parti uguali, fermata dopo 10 s senza portata, OFF 60 s e altri 60 s di adescamento.

## Varianti

La fisica è la stessa; cambiano potenza, consumo, resistenza del corpo e soffio (`namespace eng` in `src/ov10_core.h`).
`build.ps1` e `test.ps1` compilano l'**OV-10D** (T76-G-420/421, 1040 shp); con `-Variant A` l'OV-10A (T76-G-10/12, 715 shp).

## OV-10D: confronto con i dati reali

Risultati completi in `test/bench_results_D.txt`. Fonte: NATOPS NAVAIR 01-OV10D-1 (1 feb. 1982), prove di volo del
15 nov. 1977, indice di resistenza 50 (aereo senza carichi); letture con la pagina (trascrizione non pubblicata).

| Grandezza | Modello | Dato reale | Fonte |
|---|---|---|---|
| Stallo a 10.000 lb, motori al minimo, flap 0 / 20 / 40 | 84 / 74 / 68 KIAS | 84 / 72 / 68 | fig. 4-1 |
| Lo stesso a 14.000 lb | 99 / 93 / 91 KIAS | 99 / 95 / 90 | fig. 4-1 |
| Lo stesso col carrello giù, 10.000 lb | 91 / 76 / 68 KIAS | 91 / 76 / 68 | fig. 4-1 |
| Stallo a 2 g, 12.000 lb, motori al minimo | 129 / 119 / 115 KIAS | 130 / 120 / 112 | fig. 4-1 |
| Stallo a 10.000 lb, potenza militare, flap 0 / 20 / 40 | 67 / 55 / 49 KIAS | 65 / 55 / 48 | fig. 4-1 |
| Stallo a 14.000 lb, potenza militare, flap 0 / 20 / 40 | 86 / 74 / 67 KIAS | 86 / 73 / 67 (tabella: 77) | fig. 4-1 |
| Velocità massima s.l.m., potenza militare | 259 kt | 259 kt | fig. 11-32 |
| Velocità massima a 10.000 / 20.000 ft | 260 / 249 KTAS | circa 261 / 254 | fig. 11-33, 11-34 |
| Tempo di salita a 10.000 lb: 5 / 10 / 15 / 20 / 25 mila ft | 1,3 / 2,8 / 4,9 / 7,8 / 12,5 min | 1,3 / 2,8 / 4,7 / 7,4 / 11,3 | fig. 11-17 (lettura ±10%) |
| Tempo di salita a 14.000 lb: 5 / 10 / 15 / 20 mila ft | 2,0 / 4,7 / 8,6 / 15,5 min | 1,8 / 4,6 / 8,5 / 14,9 | fig. 11-17 |
| Tangenza pratica a 10 / 12 / 14 / 15 mila lb | 32.600 / 28.050 / 24.050 / 22.200 ft | 32.500 / 28.100 / 23.900 / 22.100 | fig. 11-27 |
| Tangenza con un motore a 10 / 12 mila lb, indice 70 | 17.150 / 11.950 ft | 15.100 / 10.700 | cap. 11 |
| Salita con un motore a 10 / 12 / 14 mila lb, s.l.m. | 1299 / 853 / 507 ft/min | circa 1300 / 870 / 540 | fig. 11-20..22 |
| Lo stesso a 4.000 ft | 1150 / 709 / 367 ft/min | circa 1075 / 670 / 355 | fig. 11-20..22 |
| Corsa di decollo flap 20, da 10 a 15 mila lb | da 0,90 a 1,05 volte | 630 … 2650 ft | fig. 11-7 |
| Corsa di decollo flap 0 | da 0,80 a 0,86 volte | 1087 … 2950 ft | fig. 11-6 |
| Corsa d'atterraggio, inversione e freni | da 0,87 a 1,03 volte | 872 … 1925 ft | fig. 11-56, 11-57 |
| Velocità minima di controllo a 10 / 12 / 14 mila lb, flap 0, ali livellate | 82 / 91 / 99 KEAS | 84 / 91 / 99 | fig. 11-50 |
| Lo stesso con flap 20 | 78 / 82 / 92,5 KEAS | 71,5 / 83 / 94 | fig. 11-51 |
| Consumo a potenza militare s.l.m. / 5 / 10 / 15 / 20 mila ft | 1219 / 1103 / 927 / 774 / 642 lb/h | 1218 / 1076 / 934 / 802 / 681 | fig. 11-32..34 |
| Autonomia chilometrica a 10.000 lb: s.l.m. / 10.000 / 20.000 ft | 28,6 / 35,8 / 43,8 nmi ogni 100 lb | 28,1 / 36,1 / 44,3 | fig. 11-32..34 |
| Discesa al minimo a 10 / 12 / 14 mila lb, s.l.m. | 608 / 813 / 984 ft/min | 616 / 793 / 963 | fig. 11-54 |
| Velocità di rollio in volo libero a 100 / 150 / 200 / 300 KIAS | 54 / 101 / 123 / 126 °/s | 128 °/s "ad alta velocità" | pag. 4-3 |

### Carichi esterni

Il sistema d'arma (`mod/OV-10D/Cockpit/Scripts/Systems/weapon_system.lua`) somma l'indice di resistenza dei carichi
appesi (tavola FO-5 del NATOPS) e lo passa al modello di volo, che aggiunge `CD_PER_DI` per ogni punto.

| Grandezza | Modello | NATOPS OV-10D |
|---|---|---|
| Salita con un motore, calo ogni 50 punti di indice | 92 / 92 ft/min | 85 ft/min (pag. 11-23) |
| Tangenza a 10.000 lb, indice 50 / 100 / 150 | 32.600 / 31.650 / 30.850 ft | 32.500 / 31.400 / 30.500 (fig. 11-27) |
| Tangenza a 14.000 lb, indice 50 / 100 / 150 | 24.050 / 23.000 / 22.100 ft | 23.900 / 22.900 / 22.000 |
| Crociera a 5.000 ft, 12.000 lb, indice 100, 168 KCAS | 656 lb/h | 635 lb/h (esempio a pag. 11-43) |

Il peso dei carichi arriva da DCS. Non contati: il peso dei due piloni alari (132 lb) e la regola del manuale
"con carichi misti usare l'indice più alto" (qui ogni carico usa il suo).

Non riprodotto bene nella D: oltre i 15.000 ft la salita è più lenta (fino al 14% a 25.000 ft), la velocità massima
a 20.000 ft è 4 kt più bassa, il consumo militare in quota 3-6% più basso e l'autonomia fino al 4% più bassa. Potenza e quota
(`FLAT`, `LAPSE`) sono un compromesso fra salita, tangenza e consumo: i tre dati non si accordano con una sola legge.
La tangenza con un motore è 1.250-2.050 ft troppo alta, ma le salite delle prove di volo (fig. 11-20..22, indice 50: 1.300, 1.075 e 845 ft/min a 0, 4.000 e 8.000 ft, 10.000 lb) sono già
quelle del modello (1.299, 1.150, 824): per scendere ai 15.100 ft del diagramma servirebbe il 9% di potenza in meno, e a 8.000 ft il modello è già sotto. I due diagrammi non si accordano fra loro.
La velocità minima di controllo del banco è con 5° d'inclinazione verso il motore vivo, e lì il limite pulito è lo stallo (80 / 88 / 96 KIAS). Il manuale la dà ad ali livellate e "essentially the same as the
power-off stall speed" [4-8]: lo stallo al minimo del modello è 84 / 92 / 99 contro 84 / 91 / 99 della figura. Ad ali livellate il pedale del modello finiva a 98 KIAS a ogni peso; dal 29/12, con scia, vortice e centro di spinta, resta lo scarto a 10.000 lb con flap 20 (78 contro 72). Col motore fermo e derapata
nulla il modello chiede ancora 4-5° d'inclinazione contro i circa 2 di ND 11-69: nella forza laterale manca qualcosa. Oltre 150 kt la salita con un motore è molto più bassa della fig. 11-21 (886 contro 1.157 ft/min a 150 kt, giorni diversi).
La planata con le due eliche in bandiera è del 14-16% più corta
del manuale (6,8-7,0 miglia ogni 5.000 ft contro 8,2, dato stimato dal costruttore): non si accorda con la tangenza a un motore. Per arrivarci `CD_FEATHER` dovrebbe
essere 0,0125: la salita con un motore a 4.000 ft andrebbe a 1.220 ft/min (prove di volo 1.075) e la tangenza a 18.250 ft.
La corsa di decollo coi flap a 0 è del 14-19% più corta: il diagramma corrisponde a circa 960 shp, il modello ne dà 1040.
Senza inversione la corsa d'atterraggio cresce del 39-51%, il manuale dice 80%: i freni del modello sono troppo forti o arrivano troppo presto.
Il limite di rollio (`V_ROLL`) è diverso nelle due varianti perché lo sono i manuali: 128°/s nella D [ND 4-3], oltre 160 e vicino a 200 da 300 KIAS nell'A [NA 4-3]. Nel banco `comandi` il modello dà 125 e 195.
La resistenza della torretta e degli scarichi schermati è dentro `CD0_BODY` (tarato sulla velocità massima), non misurata.

## OV-10A: confronto con i dati reali

Risultati completi in `test/bench_results_A.txt`. Fonti: NATOPS NAVAIR 01-60GCB-1 (trascrizioni non pubblicate, vedi `reference/README.md`) e `reference/flight_data.md`.

| Grandezza | Modello | Dato reale | Fonte (NATOPS NAVAIR 01-60GCB-1, ott. 1980) |
|---|---|---|---|
| Velocità massima s.l.m., potenza militare | 248 kt | 249 kt | fig. 11-29, prove di volo |
| Velocità massima a 10.000 ft / 20.000 ft | 245 / 229 KTAS | 246–250 / 230–240 KTAS | fig. 11-30, 11-31 |
| Tempo di salita a 10.000 ft, 10.000 lb | 4,5 min | 4,6 min | fig. 11-15, prove di volo |
| Tempo di salita a 20.000 ft, 10.000 lb | 13,3 min | 13,1 min | fig. 11-15 |
| Tempo di salita a 15.000 ft, 14.000 lb | 17,9 min | 17,5 min | fig. 11-15 |
| Tangenza pratica (100 ft/min) a 8.000 / 10.000 / 12.000 / 14.000 lb | 33.250 / 27.500 / 22.500 / 18.250 ft | 32.200 / 26.800 / 21.900 / 17.500 ft | fig. 11-24, prove di volo |
| Tangenza con un motore, 10.000 lb | circa 11.250 ft | circa 9.700 ft | fig. 11-25 |
| Stallo a 10.000 lb, motori al minimo: flap 0 / 20 / 40 | 84 / 74 / 68 KIAS | 84 / 72 / 68 KIAS | fig. 4-1 (dati stimati dal costruttore) |
| Stallo a 10.000 lb, potenza militare: flap 0 / 20 / 40 | 72 / 60 / 54 KIAS | 70 / 60 / 54 KIAS | fig. 4-1 |
| Stallo a 14.000 lb, motori al minimo: flap 0 / 20 / 40 | 99 / 94 / 91 KIAS | 99 / 95 / 90 KIAS | fig. 4-1 |
| Discesa al minimo a 177 KIAS, 8.000 / 10.000 / 12.000 lb | 1.413 / 1.267 / 1.197 ft/min | 1.245 / 1.320 / 1.500 ft/min | fig. 11-48, prove di volo |
| Consumo a potenza militare, s.l.m. / 10.000 / 20.000 ft | 955 / 710 / 494 lb/h | 948 / 725 / 530 lb/h | fig. 11-29..31 |
| Autonomia a s.l.m., 10.000 lb, 158 KCAS | 32,7 nmi ogni 100 lb | 32,6 | fig. 11-29 |
| Autonomia a 10.000 ft, 10.000 lb, 148 KCAS | 40,4 nmi ogni 100 lb | 41,5 | fig. 11-30 |
| Velocità di rollio | 100°/s a 150 KIAS, 195 a 300; 360° in 2,9 s a 190 KIAS | 360° in 4 s o meno a 190 KIAS; oltre 160°/s ad alta velocità, vicino a 200 da 300 KIAS | pag. 4-2, 4-3, 3-25 |

Non riprodotto:

- la discesa al minimo reale aumenta con il peso, nel modello diminuisce (a 12.000 lb è del 20% troppo lenta);
- a 8.000 lb con i flap il manuale dà 60 e 56 KIAS al minimo, il modello 65 e 60: quei due punti ("estimated data") non stanno sulla
  curva degli altri pesi;
- la tangenza con un motore è 1.300-2.100 ft troppo alta;
- in crociera in quota l'autonomia è del 2–5% troppo bassa.

## Cosa è documentato e cosa è stimato

Ogni costante in `ov10_core.h` porta una sigla.

- **Documentato** (`[F1]`, `[F6]`, `[MUS]`): superfici, apertura, corda, calettamenti, bracci di coda,
  escursioni delle superfici, posizione dei diruttori, diametro e giri dell'elica, potenza, pesi.
- **Stimato** (`[STIMA]`): pendenze di portanza, efficacia delle superfici, momento del profilo,
  deflessione di scia, contributi di fusoliera e diedro, resistenza a mulinello, ritardi del passo, calo dei giri con l'NTS, tempi del peso sulle ruote, rendimento dell'elica, costante di tempo e consumo
  del motore, velocità di flap e carrello, momenti d'inerzia, quota del baricentro.
- **Tarato** (`[TAR]`): portanza massima, incrementi dei flap, soffio delle eliche, resistenza del corpo,
  fattore di Oswald, potenza al minimo, calo di potenza con la quota, consumo, resistenza dell'elica in
  bandiera. Sono stati regolati perché il banco riproduca i dati del NATOPS nella tabella sopra.

Limiti della D [1-62, 1-63]: +4,5 g fino a 13.142 lb, poi in discesa lineare fino a +4,0 al peso massimo, −1,0; con rollio da 0 a +3,6; 350 KIAS (315 a 20.000 ft),
carrello e flap 20° 158, flap 40° 130. Oltre le velocità limite il modello scuote (ampiezza stimata) e più in là rompe: vedi Velocità oltre il limite. Il fattore di carico piega e rompe l'ala: vedi Sovraccarico.
Non modellati: i danni per troppa coppia (col freddo la coppia è tagliata a 3.250 lb·ft: la spia TOR a 3.282-3.318 [ND 1-16] non si accende mai), le perdite d'estremità dell'elica oltre Mach 0,95, il ghiaccio, il colpo di resistenza all'80% dei giri riavviando in volo
(lo cita solo il NATOPS dell'A, 5-7), la batteria debole sotto 0 °C e il preriscaldamento sotto −30 °C [ND 6-7].
Mancano ancora dati reali su: derivate laterali dell'aereo di serie, momenti d'inerzia, angoli delle pale dell'elica.

### Stabilità e comandi, dalle prove NASA CR-2135

Il YOV-10A della NASA ha fusoliera, travi e catena di beccheggio dell'OV-10 ma ala di 34 ft, eliche più grandi e motori T53: `test/yov10.cpp` ne mette la geometria nel nucleo.
Dopo la taratura gli equilibri a flap 0 tornano entro 2,4° di equilibratore sopra 80 kt (prima fino a 6-7°), al minimo e con potenza; sotto 76 kt con potenza il modello chiede troppa barra.

- **Beccheggio**: deflessione di scia, momento di fusoliera ed efficacia dell'equilibratore vengono da qui. Il margine statico della D in crociera scende da circa 21% a 12%.
  Tutta la potenza toglie stabilità, come misurato. La deflessione assoluta in coda resta 4-7° sopra quella misurata: assorbita in `EPS0` e nel profilo rovesciato della coda di prova.
- **Flap**: ritirarli da 20 a 0 chiede 6-8 lb di barra a potenza militare fra 110 e 140 kt (limite MIL-F-8785C 3.6.3.1: 10 lb; i NATOPS dicono "light" senza numeri) e circa 4 gradi di alfa in 4 s.
  Sul YOV-10A l'equilibratore si sposta di 7 gradi, sulla sua ala il modello ne dà 14: `FLAP_DCM` più negativo ridurrebbe lo sforzo ma porta fuori la rotazione e lo stallo a 2 g con flap 40. Scarto aperto.
- **Angolo d'attacco**: sta 2-3 gradi sotto la carta stimata dal costruttore (ND fig. 11-53) e concorda con le letture corrette della CR-2135 allo stallo (fig. 23f): `ALPHA0` resta. x del corpo in DCS = corda alare, 3 gradi sopra la fusoliera.
- **Stallo**: con la storia dell'equilibratore della fig. 23e il muso scende di 22 gradi (volo 20), fattore di carico minimo 0,37 (0,40), 82 kt (82).
- **Fuori dal campo normale**: `CM_BODY` vale con l'ala attaccata; oltre il 15% d'ala stallata resta via via solo il corpo snello (`CM_MUNK`, dal volume). Flap ed equilibratore spostano anche gli stalli
  negativi (`CLMIN_FLAP`, profilo sottile). Senza, con flap 40 una spinta di 2 s agganciava l'aereo a rovescio a -35°. Forme STIMA: nessuna prova di volo a quelle incidenze.
- **Laterale**: effetto diedro e forza laterale vengono da qui. Le derive no: con quelle del prototipo la velocità minima di controllo della D sarebbe 97 KIAS invece di 84,
  quindi resta il valore che riproduce la fig. 11-50; `A_V` e `CN_BODY` sono ancora STIMA.
- **Vite** (`flight`, `estremi`): circa 160°/s, 450-480 ft al giro (NATOPS 300-700), si esce in 0,6-0,7 giri; con potenza asimmetrica 1,2 (NATOPS circa 1,5). Con l'alettone nel verso oltre 180°/s (circa 200). Scarti aperti: incidenza 42-44° contro 20-30, alettone contrario quasi senza effetto, rovescia troppo veloce.

## Non ancora provato in DCS

Il modello è stato provato solo con il banco. In DCS restano da verificare:

1. che il modulo venga caricato (`entry.lua`, `OV-10D.lua`);
2. segno degli assi di beccheggio, pedaliera e freni;
3. tabella del carrello (`Suspension.lua`): rigidezze e nomi dei campi;
4. versi delle animazioni di alettoni, timoni, eliche;
5. strumenti dell'abitacolo (parametri `OV10_*`) e posizione dell'occhio;
6. comportamento dell'IA con i dati semplificati (`SFM_Data`).

Non ancora modellati: travaso fra i serbatoi interni (separati solo per le perdite), danni al motorino fuori ciclo (solo segnalati nel registro).

Raffiche: DCS dà un vento solo; la differenza lungo l'aereo viene dalla raffica che lo attraversa, quella fra le ali è generata con l'intensità misurata [MIL-F-8785C]. Il vento di DCS in quattro punti
(`ed_fm_wind_vector_field_update_request`) per ora si misura soltanto (per questo la scia di un altro aereo non fa rollare), righe `VENTO` nel registro; per usarlo `OV10_GUST_FIELD` = 2. Stallo: differenza fra le semiali fino allo 0,4%, STIMA: con questa
nessuno di 200 semi passa 45° col pedale fuori centro del 3% e la barra tenuta 4 s.

## Diagnosi

Tutta la diagnosi del modello di volo dipende da un solo interruttore, `OV10_DEBUG` in `fm/src/ov10_config.h` (1 = accesa, valore di base).
Quando è accesa, per i primi 30 secondi di ogni partenza il modello di volo scrive
`Saved Games\DCS.openbeta\Logs\ov10_fm_debug.log` (o in `Saved Games\DCS\Logs`, se la prima cartella non c'è): quota, suolo, velocità verticale, massa, forze e momenti passati a DCS,
e per ogni ruota forza e compressione riferite da DCS.

Per una versione pubblica: `fm/build.ps1 -Release` compila con la diagnosi spenta.
