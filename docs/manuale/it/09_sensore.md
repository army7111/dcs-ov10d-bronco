# Il sensore

![Lo schermo del FLIR al centro del cruscotto, davanti al pilota.](../img/09_apertura.jpg){.larga}

> **IN BREVE**
> - Il FLIR AN/AAS-37 sta nella torretta sotto il muso: vede il calore, di giorno e di notte.
> - Lo comanda l'osservatore. Il pilota può accenderlo o prenderne il comando con `FLR CMD`.
> - Da spento impiega 8 minuti a raffreddarsi: accendilo subito dopo i motori.
> - Con `CPTR TRK` e `Enter` il sensore resta fermo su un punto del terreno.
> - Il laser misura solo la distanza. **Non illumina il bersaglio per nessuna arma.**

## Che cosa è e chi lo comanda

![Il posto dell'osservatore: a sinistra lo schermo, accanto il pannello FLIR, sotto il pannello LASER.](../img/09_posto_osservatore.jpg){.larga}

La stessa immagine arriva a due schermi: quello grande dell'osservatore e quello piccolo del pilota. I comandi completi sono al posto dell'osservatore.

**Se voli da solo** puoi passare dietro con `2` e tornare davanti con `1`. Oppure puoi restare davanti: i tasti del sensore funzionano da tutti e due i posti.

## I pannelli

I numeri della tabella sono quelli della figura che segue.

| N. | Comando | Che cosa fa |
|---|---|---|
| 1 | `MODE` | Il modo del sensore. |
| 2 | `ELEVATION` | Elevazione, solo in `POS`. |
| 3 | `AZIMUTH` | Azimut, solo in `POS`. |
| 4 | Spie di stato | `SYS GO` si accende a fine prova. |
| 5 | `BIT ON` | Prova automatica. |
| 6 | `FOV` | Campo largo o stretto. |
| 7 | `POL` | Caldo bianco o caldo nero. |
| 8 | `FOCUS` | Fuoco: conta solo in `NAR`. |
| 9 | `LASER` | Consenso dell'osservatore: `ARM`, `OFF`. |
| 10 | `LASER RANGE` | La distanza, in metri. |

Lo schermo ha i suoi comandi: `PWR`, `BRIGHTNESS` e `CONTRAST` dietro, `BRT` e `CTRS` davanti. `PWR` spegne solo lo schermo dell'osservatore.

![I due pannelli dell'osservatore, col sensore appena acceso: `NOT READY` e `COOLING` sono gialle.](../img/09_pannelli.jpg)

## Accenderlo

![Che cosa succede dopo l'accensione.](../img/09_tempi_it.svg){.larga}

```checklist
FLIR, accensione
Generatori .. IN FUNZIONE
Interruttore NO.3 INV .. DENTRO
MODE .. STBY
FLR CMD (pilota) .. OPERATOR
PWR dello schermo .. ON
NOT READY .. SPENTA DOPO 100 S
COOLING .. SPENTA DOPO 8 MIN
BIT ON .. PREMI
SYS GO .. ACCESA DOPO 40 S
SYS GO .. PREMI PER SPEGNERE
MODE .. CPTR TRK
```

- La prova BIT non è obbligatoria. Il tasto non risponde finché `NOT READY` e `COOLING` sono accese, né quando comanda il pilota.
- Se cominci in volo o a motori accesi il sensore è già freddo e su `STBY`.
- Su `STBY` non c'è immagine. Lo schermo del pilota mostra `SENSOR ON STANDBY` e spiega come accendere il sensore.
- Se passi a `CPTR TRK` prima degli 8 minuti compaiono i simboli verdi, ma non l'immagine: non è un guasto. L'immagine comincia ad affiorare dal nero dopo 7 min 12 s (stima) ed è completa a 8 minuti. `NOT TIMED OUT` dice quanti minuti e secondi mancano.
- Se lo spegni, il sensore si riscalda: dopo 5 minuti (stima) devi ripetere tutto il raffreddamento.

> **SUGGERIMENTO**
> Quando non ti serve, lascialo su `STBY`, non su `OFF`: la lente è protetta e il freddo si conserva.

## I modi

![La manopola `MODE` nei cinque modi, oltre a `OFF`.](../img/09_modi.jpg){.larga}

| N. | Modo | Che cosa fa il sensore | Usalo per |
|---|---|---|---|
| 1 | `STBY` | Riposa con la lente protetta: 200° a sinistra, 15° su. Il freddo si conserva. | Rullaggio, decollo, atterraggio e attese. |
| 2 | `MAN TRK` | Lo muovi tu, fisso sull'aereo: se viri, l'immagine scorre. | Cercare in volo diritto. |
| 3 | `CPTR TRK` | Lo muovi tu, fisso sul terreno: se viri, il punto resta lì. | Quasi tutto: guardare un punto mentre l'aereo gira. |
| 4 | `POS` | Va dove dicono le manopole `AZIMUTH` ed `ELEVATION`. | Puntare in una direzione precisa, per esempio 90° a destra. |
| 5 | `FWD` | Guarda dritto avanti, da 0 a 57° sotto. | Guardare avanti, di notte, e mirare con le bombe in volo livellato: vedi il capitolo 8. La depressione si legge in `MILS`. |

`RCtrl + F` passa al modo successivo, `RCtrl + RShift + F` torna indietro.

## Dove guarda

![I limiti della torretta.](../img/09_torretta_it.svg){.larga}

| | Campo largo, `WIDE` | Campo stretto, `NAR` |
|---|---|---|
| Quanto vede | 20° (stima) | 6,7° (stima) |
| Velocità con i tasti | 20° al secondo (stima) | 5° al secondo (stima) |
| Fuoco | non serve | `FOCUS`: di solito sull'infinito |

La manopola `TRACKING SENSITIVITY` rallenta il movimento: più alto è il numero, più il sensore è lento. È utile nel campo stretto.

## Che cosa si vede

![Lo schermo del pilota in DCS. A destra, in una prova senza immagine, il sensore cerca e `GRAY SCALE` è acceso.](../img/09_schermo.jpg){.larga}

| N. | Segno | Che cosa dice |
|---|---|---|
| 1 | Triangolo in alto | Azimut della torretta: qui dritto avanti. |
| 2 | Triangolo a sinistra | Elevazione: qui 30° sotto l'asse dell'aereo, non sotto l'orizzonte. |
| 3 | Reticolo | Dove punta il sensore. |
| 4 | Riquadro | `MAN TRK` o `CPTR TRK`: pronto ad agganciare. |
| 5 | Scala dei grigi | Serve solo a regolare lo schermo. |

In basso a destra leggi il modo: `STBY`, `MAN TRK`, `CPTR TRK`, `POS`, `FWD`, oppure `PILOT` se comanda il pilota. È un aiuto aggiunto dalla mod, come il tempo di raffreddamento: l'apparato vero non mostra queste scritte. La distanza si legge sul pannello `LASER RANGE`.

![A sinistra caldo bianco, a destra caldo nero: la stessa campagna con i colori scambiati.](../img/09_polarita.jpg){.larga}

- `POL` scambia i colori: su `WHT HOT` il caldo è chiaro, su `BLK HOT` è scuro. Prova tutti e due.
- `GAIN` regola il contrasto: più alto è, più il caldo risalta sul freddo.
- `LEVEL` regola la luminosità della sola immagine, non dei simboli. Di notte, se lo schermo abbaglia, abbassalo: i mezzi risaltano meglio.
- `BRIGHTNESS` e `BRT` regolano tutto lo schermo, simboli compresi. Se la missione comincia fra le 19 e le 7 partono già abbassati.
- `CONTRAST` e `CTRS` schiariscono o scuriscono solo l'immagine.
- `RTCL BRT` regola la luminosità del solo reticolo.
- `GRAY SCALE` mostra la striscia dei grigi: regola lo schermo finché non distingui tutti i grigi, poi spegnila.

## Agganciare un punto

![A sinistra i quattro punti: agganciato. A destra il riquadro: il sensore cerca ancora.](../img/09_aggancio.jpg){.larga}

```checklist
Aggancio
MODE .. CPTR TRK
FOV .. WIDE
Reticolo .. SUL BERSAGLIO
FOV .. NAR
Reticolo .. CORREGGI
Enter .. PREMI
Riquadro .. DIVENTA QUATTRO PUNTI
# Enter di nuovo per lasciare
```

`Enter` aggancia solo se il reticolo è sul terreno e `FLR CMD` è su `OPERATOR`. L'aggancio regge anche con l'aereo inclinato: provato in DCS fino a circa 20° di inclinazione. Lo perdi se:

- la torretta arriva a fine corsa;
- cambi `MODE`;
- il pilota prende il comando;
- manca la corrente, o la torretta va in avaria.

> **NOTA**
> La mod aggancia un punto del terreno, non un oggetto. Un camion fermo resta nel reticolo; se parte, ne esce. Seguilo con i tasti in `CPTR TRK`.

## Quando comanda il pilota

| `FLR CMD` | Che cosa succede |
|---|---|
| `OPERATOR` | Comanda l'osservatore. È la posizione normale. |
| `WIDE` | Comanda il pilota: torretta diritta in avanti, campo largo. |
| `NARROW` | Comanda il pilota: torretta diritta in avanti, campo stretto. |

Il tasto è `RCtrl + P`. Quando il pilota prende il comando l'aggancio cade, i comandi dietro non rispondono e all'osservatore si accende `PILOT CONTROL`.

> **NOTA**
> Il centro dello schermo non è il punto dove vanno i colpi. Per mirare usa il [mirino](08_armamento.md#il-mirino).

## Il laser

> **ATTENZIONE**
> Il laser della mod serve **solo a misurare la distanza**. Non illumina il bersaglio per le bombe o i missili a guida laser, tuoi o di altri. Il codice sul pannello `LRD CODE GENERATOR` si può cambiare, ma non lo legge nessuno.

![Le condizioni perché il laser spari.](../img/09_laser_catena_it.svg){.larga}

```checklist
Misurare una distanza
LASER ENABLE (pilota) .. ON
LASER (osservatore) .. ARM
Reticolo .. SUL BERSAGLIO
LRD INHIB .. SPENTA
Tasto LASER (RAlt + L) .. TIENI PREMUTO
LASING .. ACCESA
LASER RANGE .. LEGGI I METRI
Tasto LASER .. LASCIA
LASER .. OFF
```

- La distanza è in metri, con quattro cifre: al massimo 9999.
- Quando lasci il tasto, l'ultimo numero resta scritto finché non misuri di nuovo o metti `LASER` su `OFF`. Se `LASING` è spenta, stai leggendo un valore vecchio.
- Il sensore deve guardare in basso: verso l'orizzonte, o troppo lontano, leggi 0000.
- `FOV` su `NAR` aiuta a mirare, ma non è obbligatorio.

![Le direzioni in cui il laser è bloccato.](../img/09_laser_zone_it.svg){.larga}

La quota massima, 15 000 piedi, è quella barometrica, non quella sul terreno.

### La prova del laser

Il pannello `LRD CODE GENERATOR` ha un tasto `TST`. In prova il laser spara davvero: servono tutte le condizioni indicate sopra, compreso il carrello su.

1. `TST` - premi: si illumina `ON`.
2. Tasto `LASER` - tieni premuto per 20 secondi.
3. Leggi 9985 in `LASER RANGE`, poi `GO` acceso.
4. `TST` - premi di nuovo: si illumina `OFF`. Finché è su `ON` il laser non misura distanze vere.

## Se non funziona

| Che cosa vedi | Che cosa vuol dire |
|---|---|
| Schermo nero, niente simboli | `PWR` spento, `MODE` su `OFF`, oppure manca corrente. |
| `SENSOR ON STANDBY` | `MODE` è su `STBY`: scegli un altro modo, o metti `FLR CMD` su `WIDE` o `NARROW`. |
| `FLIR OFF: CARGO DOOR REMOVED` | Il portellone di carico è smontato: rimontalo a terra. Vedi il [capitolo 11](11_carico.md#lancio-dei-paracadutisti). |
| Simboli sì, immagine no, `NOT TIMED OUT` | Il sensore si sta raffreddando: aspetta il tempo scritto sotto. |
| I comandi dietro non rispondono | `PILOT CONTROL` accesa: il pilota deve tornare su `OPERATOR`. |
| `Enter` non aggancia | Serve `MAN TRK` o `CPTR TRK`, il sensore freddo, `FLR CMD` su `OPERATOR` e il reticolo sul terreno. |
| `LRD INHIB` accesa | Stai puntando in una zona vietata: gira l'aereo o il sensore. |
| `NOT READY`, `RCVR CONV FAIL` e `LRD FAIL` insieme | Torretta in avaria: niente immagine e niente laser. |
| Tutto spento insieme | Manca il generatore, l'invertitore 3 è in avaria, o il suo interruttore è tirato fuori. |
| Il punto in `CPTR TRK` scivola | Sei sopra un terreno in pendenza, o il giroscopio di assetto è in avaria. |

## Che cosa la mod non fa

- Il laser non illumina per le armi.
- L'aggancio non segue gli oggetti in movimento.
- La distanza e il punto fermo a terra sono calcolati su un terreno piatto, alto come quello sotto l'aereo. In montagna la distanza è sbagliata e il punto scivola.
- `OFFSET COMD`, `INITIAL GATE SIZE` e `BIT ABA` sono solo disegnati.
- Le spie `RCVR O TEMP`, `CONTROL SERVO FAIL`, `POWER SUPPLY FAIL`, `CODE FAIL`, `RANGE FAIL` e `LOW POWER` si accendono solo nella prova luci.
- L'immagine è quella che DCS disegna dalla torretta: quanto è caldo un oggetto lo decide il gioco.

> **NOTA**
> L'immagine arriva da un file separato, `OV10_AV.dll`. Per farne a meno, scrivi `FLIR_DLL = false` in `entry.lua`: restano i simboli. Non cancellare soltanto il file, altrimenti DCS non ti lascia più volare con l'aereo.

## I tasti

| Tasto | Che cosa fa |
|---|---|
| `RCtrl + F` / `RCtrl + RShift + F` | Modo successivo / precedente |
| `RCtrl + C` | Subito `CPTR TRK`, con `FLR CMD` su `OPERATOR` |
| `;` `.` `,` `/` | Muove su, giù, a sinistra, a destra |
| `Enter` | Aggancia e lascia |
| `RCtrl + V` | Campo largo o stretto |
| `RCtrl + RShift + V` | Caldo bianco o caldo nero |
| `RAlt + ;` / `RAlt + .` | Meno / più depressione, in `FWD` |
| `RCtrl + P` | `FLR CMD` del pilota |
| `RCtrl + L` | `LASER ENABLE` del pilota |
| `RCtrl + RShift + L` | `LASER` dell'osservatore, `OFF` / `ARM` |
| `RAlt + L` | Laser, finché tieni premuto |

> **SUGGERIMENTO**
> Su una tastiera italiana i quattro tasti di movimento cadono in posti scomodi. Assegna i due assi del sensore a un mini-joystick: il movimento diventa anche più dolce. Tutti i comandi sono in [Tasti e comandi](12_tasti.md).

## Che cosa è stato provato in DCS

| Provato | Non ancora provato |
|---|---|
| Immagine su tutti e due gli schermi | Laser e distanza su un bersaglio vero |
| Caldo bianco e caldo nero, campo stretto | Assi analogici |
| Aggancio che regge con l'aereo inclinato | Aggancio su montagne |
| Prova BIT fino a `SYS GO` | Riscaldamento e nuovo raffreddamento |

## Fonti

- Sensore, modi, tempi e limiti della torretta: NAVAIR 01-OV10D-1, pag. da 8-7 a 8-19. Il manuale dà 2 e 10 minuti come tempi massimi per `NOT READY` e `COOLING`: la mod usa valori più brevi, dentro quei limiti.
- Zone vietate del laser: NAVAIR 01-OV10D-1, fig. 8-12.
- Comando del pilota: NAVAIR 01-OV10D-1, pag. 8-7 e fig. 8-8.
