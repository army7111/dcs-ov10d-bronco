# Radio e navigazione

![La radio UHF è nella metà sinistra del cruscotto; il BDHI è lo strumento rotondo con gli aghi, in basso al centro.](../img/07_apertura.jpg){.larga}

> **IN BREVE**
> - Per parlare usi la radio UHF AN/ARC-51, da 225.00 a 399.95 MHz a passi di 0,05.
> - Per usarla metti la manopola di destra su `T/R` e componi la frequenza esatta.
> - Il menu radio si apre con `RAlt + \`. La torre è alla voce F5, il personale di terra alla F8.
> - Hai anche due VHF-FM e una HF: la radio su cui parli si sceglie con l'interfono.
> - SRS riconosce da solo le radio e l'IFF: non devi copiare file.
> - Il TACAN dà la direzione e la distanza di una stazione. Le leggi sul BDHI: la direzione è quella dell'ago doppio.
> - Ad aereo freddo il TACAN impiega 90 secondi per dare la rotta e 180 per la distanza.
> - Con la radio su `ADF` l'ago singolo del BDHI indica chi trasmette sulla tua frequenza.

## La radio UHF

![Il pannello della radio com'è ad aereo acceso: `T/R`, `MAN`, 305.00, canale 1.](../img/07_uhf.jpg){.larga}

La radio è sul cruscotto, davanti al pilota. Con i motori spenti basta la batteria accesa, perché a terra la maniglia del carrello è giù e la barra `SECONDARY` è alimentata. L'uso ad aereo freddo non è ancora stato provato in DCS. Le barre sono spiegate in [Sistemi](04_sistemi.md).

| N. | Comando | Posizioni | Che cosa fa |
|---|---|---|---|
| 1 | Funzione | `OFF` / `T/R` / `T/R+G` / `ADF` | Su `OFF` la radio è spenta. Nelle altre tre posizioni ricevi e trasmetti; su `ADF`, in più, l'ago 1 del BDHI [punta la stazione](#ladf-lago-singolo). |
| 2 | Modo | `PRESET CHAN` / `MAN` / `GD XMIT` | Sceglie da dove viene la frequenza: dal canale, dalle tre manopole o dalla guardia (243.00). |
| 3 | `PRESET CHAN` | 1 - 20 | Sceglie il canale memorizzato. Vale solo col modo su `PRESET CHAN`. |
| 4, 5, 6 | Tre manopole in basso | decine, unità, decimali | Compongono la frequenza. Valgono solo col modo su `MAN`. |
| 7 | `VOL` | da 0 a 100% | Volume. All'avvio sta a metà. |
| 8 | `SQ DISABLE` | `OFF` / `ON` | Su `ON` toglie il silenziamento: senti il fruscio e i segnali deboli. |
| 9 | Finestra `MC` | 225.00 - 399.95 | Mostra solo la frequenza composta con le tre manopole, a scatti di 0,05 MHz. |
| 10 | Finestra del canale | 1 - 20 | Il canale scelto con `PRESET CHAN`. |

> **NOTA**
> Le manopole scendono fino a 220.00, ma sotto 225.00 la radio non funziona. Se sembra che non risponda, controlla prima le cifre.

### Mettere una frequenza a mano

```checklist
Radio UHF, frequenza a mano
Funzione .. T/R
Modo .. MAN
Decine di MHz .. COME SERVE
Unità di MHz .. COME SERVE
Decimali .. COME SERVE
Finestra .. LEGGI LA FREQUENZA
VOL .. A PIACERE
# Per la torre di Krymsk, nella prova in DCS: 253.00
```

![La radio accordata su 253.00, nella prova in DCS.](../img/07_radio_nel_cruscotto.jpg)

### Usare i canali

1. Modo - `PRESET CHAN`.
2. `PRESET CHAN` - il numero che ti serve; lo leggi nella finestra rotonda.

La finestra `MC` **non** segue il canale: continua a mostrare la frequenza messa a mano. Lo stesso vale su `GD XMIT`: la radio è su 243.00, ma le cifre non cambiano.

I 20 canali li decide la missione, nella scheda radio dell'editor. Se la missione non li imposta, il canale 1 è 251.00, il canale 2 è 252.00 e così via fino al 20, che è 270.00.

### Che cosa trovi all'avvio

| | Aereo freddo | Aereo acceso o in volo |
|---|---|---|
| Funzione | `OFF` | `T/R` |
| Modo | `MAN` | `MAN` |
| Frequenza | 305.00 | 305.00 |
| Canale | 1 | 1 |
| `SQ DISABLE` | `OFF` | `OFF` |

La frequenza impostata per l'aereo nell'editor non arriva alla radio: all'avvio trovi sempre 305.00. Nelle tue missioni usa i canali.

## Parlare con la torre e con chi sta a terra

1. Metti la frequenza della torre.
2. Premi `RAlt + \`: si apre il menu radio.
3. Premi F5 per la torre o F8 per il personale di terra.
4. Scegli la richiesta e aspetta la risposta.

![Krymsk risponde: prua, distanza, pressione e pista.](../img/07_torre_risponde.jpg){.larga}

Il tasto di DCS `\`, da solo, funziona a terra o con le comunicazioni facilitate. In volo, con quelle realistiche, non apre il menu.

Se la frequenza è sbagliata, la torre non risponde. Nelle prove sono bastati 0,05 MHz di errore: a 253.05 la torre taceva, a 253.00 ha risposto.

Il personale di terra ha risposto anche usando la radio dell'aereo, con le comunicazioni facilitate spente.

> **NOTA**
> Nel menu non c'è l'aerocisterna, perché il Bronco non si rifornisce in volo.

### Con le comunicazioni facilitate

Se nelle opzioni di DCS hai acceso le comunicazioni facilitate, alla frequenza pensa il gioco: scegli la torre nel menu e la radio si accorda da sola.

- Le cifre sul pannello **non** seguono: continuano a mostrare la frequenza che avevi messo tu.
- Appena cambi frequenza, canale o modo, la radio torna a seguire il pannello.

### Se la radio non va

| Che cosa vedi | Che cosa controllare |
|---|---|
| Nessuno risponde | Funzione su `T/R`? Modo giusto? Frequenza esatta fino all'ultima cifra? |
| Non senti niente | `VOL` alzato? Batteria o generatori accesi? |
| Le cifre ci sono, ma la radio è muta | È un'avaria, o la frequenza è sotto 225.00. |
| Le cifre non sono quelle della torre, ma la torre risponde | Sei su `PRESET CHAN`, o sono accese le comunicazioni facilitate. |

## Parlare: il microfono sulla manetta

Sull'aereo vero il microfono è una levetta sulla manetta destra: in su (`XMIT`) parli via radio, in giù (`ICS`) con l'altro posto. Trasmette sempre la radio scelta con la manopola dell'interfono. In DCS trovi tre comandi, nella categoria `Communications`.

| Comando | Tastiera | Che cosa fa |
|---|---|---|
| `Throttle MIC switch - XMIT (call radio menu)` | `RAlt + \` | Apre il menu radio di DCS: torre, JTAC, gregari. |
| `Throttle MIC switch - XMIT, push to talk (VOIP, SRS)` | `RCtrl + \` | Tieni premuto per parlare con altre persone sulla radio scelta. |
| `Throttle MIC switch - ICS, push to talk (SRS)` | `RShift + \` | Tieni premuto per parlare sull'interfono di SRS. |

Assegna il secondo a un pulsante della manetta: è il tuo PTT. Se la radio scelta è spenta, o la manopola è su `INT`, la voce di DCS non parte.

> **NOTA**
> Lo stesso tasto comanda sia la voce di DCS sia SRS. Se li usi insieme parli su tutti e due: spegnine uno. SRS risponde al tasto se nel suo profilo è attiva l'opzione `Allow INCOCKPIT DCS Controlled PTT` (di norma lo è già).

## VHF-FM, HF e interfono

Oltre alla UHF hai due radio VHF-FM e una HF. L'interfono sceglie su quale parli.

| Radio | Dove | Frequenze, MHz | Accesa su | Sull'interfono |
|---|---|---|---|---|
| UHF AN/ARC-51 | cruscotto | 225.00 - 399.95 | `T/R` | `UHF` |
| VHF-FM n. 1 AN/ARC-54 | console sinistra, e dietro | 30.00 - 75.95 | `PTT` | `VHF#1` |
| VHF-FM n. 2 AN/ARC-131 | console destra | 30.00 - 75.95 | `T/R` | `VHF#2` |
| HF AN/ARC-120 | console sinistra | 2.000 - 29.999 | `AM` | `HF` |

A motori accesi le trovi accese; ad aereo freddo sono su `OFF`.

```checklist
Parlare su un'altra radio
Radio .. ACCESA
Frequenza .. COMPOSTA
Selettore dell'interfono .. SULLA RADIO
Pomello della radio .. TIRATO
`RCtrl + \` .. TIENI E PARLA
# Per il menu radio di DCS usa RAlt + \
```

### L'interfono

![Il pannello C-6533 sulla console sinistra, com'è a motori accesi.](../img/07_interfono.jpg){.larga}

| N. | Comando | Che cosa fa |
|---|---|---|
| 1 | Selettore | La radio su cui parli: `INT`, `UHF`, `VHF#1`, `HF`, `VHF#2`. All'avvio è su `UHF`. |
| 2, 3, 4, 5 | `UHF`, `VHF#1`, `HF`, `VHF#2` | Tirato, fa sentire quella radio. Girato, ne regola il volume. |
| 6 | `TCN` | Il nominativo Morse del TACAN. |
| 7 | `MSL` | Il tono degli AIM-9. Se non senti il Sidewinder, controlla qui. |
| 8 | `VOL` | Volume generale. |
| 9, 10, 11 | `INT`, `HM`, `HOT MIKE` | Servono a parlare con l'altro posto. Funzionano solo [con SRS](#srs). |
| 12 | `CALL` | Si preme, ma non ha effetto. |

- **Clic destro** tira il pomello, **clic sinistro** lo spinge, **rotella** gira il volume.
- La radio scelta col selettore si sente sempre, anche a pomello spinto.
- Ogni radio ha due volumi, il suo e quello dell'interfono: se non senti, controllali tutti e due.
- Su `INT` nessuna radio trasmette.

Per il selettore ci sono anche due comandi da assegnare: `ICS transmit select: next` e `previous`.

### Le due VHF-FM

![VHF-FM n. 1, console sinistra. L'osservatore ne ha una copia nella fila in basso.](../img/07_fm1.jpg)

![VHF-FM n. 2, console destra.](../img/07_fm2.jpg)

| N. 1 | N. 2 | Comando | Che cosa fa |
|---|---|---|---|
| 1 | 1 | Modo | `OFF`; `PTT` o `T/R` per ricevere e trasmettere; `RETRAN`; `HOME`. |
| 2, 3 | 2, 3, 4, 5 | Frequenza | Passi di 0,05 MHz. All'avvio 30.00. |
| 4 | 6 | `VOL` | Volume. All'avvio sta a metà. |
| 5 | 7 | Squelch | `CARR` è normale. `DIS` lascia passare fruscio e segnali deboli. |

- **Dopo ogni cambio di frequenza aspetta 5 secondi.** Senti un tono: finché dura, la radio non riceve e non trasmette.
- **`RETRAN`** in DCS equivale a `T/R`. Con SRS ritrasmette davvero.
- **`HOME`** non ti guida verso chi trasmette, perché DCS non dice da dove arriva il segnale. Sulla n. 2 toglie anche il rilevamento del TACAN, e l'ago doppio resta fermo.
- Sulla n. 2 puoi comporre anche frequenze oltre 75.95, ma lì la radio è muta.

**Chi comanda la n. 1.** Ogni posto ha un interruttore `VHF-FM TAKE CMD`; il tuo è sulla parete destra. Spostalo e il comando passa a te: la spia verde accesa accanto all'interruttore indica chi ce l'ha. Se la n. 1 non risponde alle tue manopole, il comando è al posto dietro.

### La HF

![La HF, console sinistra, com'è all'avvio: `AM`, 3.900 MHz.](../img/07_hf.jpg)

| N. | Comando | Che cosa fa |
|---|---|---|
| 1 | Modo | Usa `AM`. `USB` e `LSB` ricevono e trasmettono come `AM`. `DATA` e `CW` sono muti. |
| 2, 3, 4, 5 | Frequenza | MHz, poi centinaia, decine e unità di kHz. |
| 6 | `RF SENS` | Fa da volume (stima). |

La HF non ha squelch, quindi il fruscio di fondo resta. Ha bisogno di più corrente delle altre: con i generatori fermi, o senza l'invertitore 2, è muta.

> **NOTA**
> Le torri di DCS trasmettono in AM: chiamale in UHF o in HF. Le VHF-FM servono per parlare con le persone, o con le unità che la missione imposta in FM.

## SRS

SRS, o SimpleRadio Standalone, è il programma esterno che molti server usano per parlare via radio. La mod lo supporta già: non devi copiare niente.

1. Installa SRS dal suo sito e segui la sua guida.
2. Avvia SRS e collegalo al server.
3. Entra in volo: le radio del Bronco compaiono da sole, con i loro nomi.
4. Parla con `RCtrl + \` o con il tasto che hai scelto in SRS.

| In SRS | Radio del Bronco | Modulazione |
|---|---|---|
| Interfono | AN/AIC-18 | interfono |
| 1 | UHF AN/ARC-51 | AM, con la guardia 243.00 |
| 2 | VHF-FM n. 1 AN/ARC-54 | FM |
| 3 | VHF-FM n. 2 AN/ARC-131 | FM |
| 4 | HF AN/ARC-120 | AM |

**Comanda l'abitacolo.** SRS prende dai pannelli frequenza, accensione, volume e radio scelta. Se una radio è spenta, o manca corrente, tace anche in SRS.

Con SRS funzionano anche alcuni comandi che in DCS non hanno un effetto proprio:

| Comando | Con SRS |
|---|---|
| `T/R+G` della UHF | Ascolti davvero anche 243.00. |
| `INT` e `HM` | Volume dell'interfono: vale il più alto dei due. |
| `HOT MIKE` tirato | Interfono sempre aperto, senza tasto. Non vale col selettore su `INT`. |
| `RETRAN` su tutte e due le FM | Quello che arriva su una viene ritrasmesso sull'altra. Servono almeno 5 MHz fra le due e un server con `Retransmit Node Limit` ad almeno 1. |
| IFF | Codici e `IDENT` arrivano a SRS: vedi [IFF](#iff). |

- SRS non ha la banda laterale: `USB` e `LSB` funzionano in AM.
- A motori accesi SRS aggiunge alla tua voce il rumore dell'abitacolo, più forte con una porta aperta (stima).
- Il nominativo del TACAN e il tono dei missili si sentono in DCS, non in SRS.

> **ATTENZIONE**
> La voce di DCS e SRS rispondono allo stesso tasto. Se sono accesi insieme parli su tutti e due: spegnine uno.

> **NOTA**
> Il collegamento è stato controllato con SRS 2.5.0.1, ma fuori da DCS. Manca ancora una prova in multiplayer con altre persone. Se trovi un difetto, segnalalo.

## IFF

L'IFF AN/APX-64 risponde ai radar che chiedono chi sei. DCS non simula un transponder di questo tipo: il pannello funziona, ma i tuoi codici li vedono solo SRS e chi li legge da lì. Gli aerei e i radar del gioco non ne tengono conto.

![Il pannello IFF sulla console destra, com'è a motori accesi.](../img/07_iff.jpg)

| N. | Comando | Che cosa fa |
|---|---|---|
| 1 | `MASTER` | `OFF`, `STBY`, `LOW`, `NORM`, `EMER`. Risponde da `LOW` in poi. `LOW` equivale a `NORM`. |
| 2 | `CODE` | Modo 4: **A** o **B**. `ZERO` cancella i codici, `HOLD` li conserva. |
| 3 | `MODE 4` | Modo 4 acceso, leva in su, o spento. |
| 4 | `AUDIO` / `OUT` / `LIGHT` | Segnalazione del modo 4. Nella mod nessuno interroga, quindi non si attiva. |
| 5, 6 | `REPLY`, `TEST` | Spie. Premile per provare la lampada. |
| 7, 8, 9, 10 | `M-1`, `M-2`, `M-3/A`, `M-C` | `ON` risponde, `OUT` no; `TEST`, a molla, fa la prova. |
| 11 | `IDENT` / `OUT` / `MIC` | Ti fa riconoscere dal controllore. |
| 12 | `MODE 1` | Due cifre: la prima da 0 a 7, la seconda da 0 a 3. |
| 13 | `MODE 3/A` | Quattro cifre da 0 a 7. All'avvio 1200 (stima). |
| 14 | `RAD TEST` / `MON` | Si muove, ma non ha effetto. |

Le manopole 1 e 2 si girano con i clic. Con la **rotella** le tiri fuori o le spingi dentro.

```checklist
Rispondere all'IFF
MASTER .. STBY
Riscaldamento .. 2 MIN
MODE 3/A .. IL TUO CODICE
M-3/A .. ON
MASTER .. NORM
# A motori accesi è già caldo e su NORM
```

### IDENT, EMER e prova

- **`IDENT`:** tieni la levetta in su per un momento. L'identificazione dura 30 secondi. Con la levetta su `MIC` parte da sola quando parli alla radio col tasto `XMIT`.
- **`EMER`:** tira la manopola `MASTER` con la rotella, poi girala. L'IFF risponde su tutti i modi, anche con le levette su `OUT`, e il 3/A diventa 7700. Se non tiri la manopola, torna su `NORM`. C'è anche un comando da assegnare che fa tutto: `IFF MASTER knob: pull and EMER / back to NORM`.
- **Dal posto dietro:** apri la guardia di `EMERGENCY IFF` e metti `ON`. Funziona anche con `MASTER` su `STBY` (stima). Chiudendo la guardia torna su `NORMAL`.
- **Prova:** con `MASTER` su `NORM` tieni una levetta da `M-1` a `M-C` su `TEST`. Dopo un secondo (stima) si accende `TEST`. Il modo 4 non ha prova.

### Il modo 4

È il modo cifrato. Richiede `MODE 4` su `ON`, `CODE` su **A** o **B**, `MASTER` da `LOW` in su e i codici ancora in memoria.

> **ATTENZIONE**
> I codici si perdono se metti `MASTER` su `OFF`, se manca corrente o se giri `CODE` su `ZERO`. In missione non si ricaricano: si accende la spia `IFF` e il modo 4 non è più utilizzabile.

Per spegnere l'aereo a terra senza perdere i codici:

1. `CODE` - un clic su `HOLD`, da fermo e con corrente. Dopo 3 secondi la manopola torna da sola su **A**.
2. Aspetta altri 15 secondi prima di togliere corrente.
3. I codici restano fino al prossimo decollo.

Per arrivare a `ZERO` devi tirare la manopola, come per `EMER`: così non ci finisci per sbaglio.

### Che cosa manca

- `REPLY` non si accende mai da sola e il tono di `AUDIO` non c'è, perché nessuno interroga davvero.
- `M-C`, la quota, si può accendere e provare, ma SRS non la trasmette. Il codice del modo 2 non si sceglie: SRS riceve 0.
- `IFF ANT SEL`, `RAD TEST` e `MON` si muovono, ma non hanno effetto.
- Sull'aereo vero, quando il pilota si lancia, il suo sedile mette l'IFF in emergenza. Nella mod non succede.

## Il TACAN

![Il pannello del TACAN, sul piantone centrale: canale 16, funzione `T/R`.](../img/07_tacan.jpg)

| N. | Comando | Che cosa fa |
|---|---|---|
| 1 | Ghiera esterna | Le decine del canale, da 0 a 12. |
| 2 | Manopola interna | Le unità, da 0 a 9. |
| 3 | Funzione | `OFF`, `REC`, `T/R`, `A/A`. |
| 4 | `VOL` | Il volume del nominativo Morse. All'avvio sta a metà. |
| 5 | Finestra | Il canale. |

Il TACAN è un radiofaro: la stazione a terra dice al tuo aereo in che direzione si trova e a che distanza. Ogni stazione ha un canale. All'avvio trovi il canale 1, con la funzione su `OFF` ad aereo freddo e su `T/R` ad aereo acceso.

```checklist
TACAN
TACAN PWR .. NORM
Funzione .. T/R
Canale, decine .. COME SERVE
Canale, unità .. COME SERVE
VOL .. A PIACERE
Nominativo Morse .. ASCOLTA E CONFRONTA
Ago 2 del BDHI .. FERMO
Distanza .. SCOPERTA
# Ad aereo freddo: 90 s per la rotta, 180 s per la distanza
```

| Funzione | Che cosa ottieni |
|---|---|
| `OFF` | Spento. |
| `REC` | Solo la rotta verso la stazione. |
| `T/R` | Rotta e distanza. È la posizione normale. |
| `A/A` | Nella mod non dà né rotta né distanza, perché non ci sono altri aerei con cui misurare. |

Al TACAN serve almeno un generatore in funzione: con la sola batteria resta spento. `TACAN PWR` è una levetta sul cruscotto: `NORM` è la posizione normale, `ALT` prende la corrente da un'altra barra se la prima è in avaria.

Il nominativo Morse si ripete ogni 30 secondi. Serve a sapere che stai ascoltando la stazione giusta: Batumi, canale 16, trasmette BTM (`-... - --`). Kobuleti è sul canale 67.

> **NOTA**
> Oltre alle stazioni della mappa senti le navi e i mezzi a cui la missione accende un TACAN in modo X. La mod li segue lungo la rotta scritta nella missione: se uno script o un trigger sposta la nave, l'ago punta dove la nave doveva essere. Le aerocisterne non si sentono. I canali vanno da 1 a 126; la manopola arriva a 129, ma oltre quel limite non c'è nessuna stazione.

### Fin dove arriva

![Portata del TACAN secondo la quota (stima).](../img/07_portata_it.svg){.larga}

Più sali, più lontano ricevi: la mod calcola la portata in base all'orizzonte radio (stima). Oltre 300 miglia nautiche non ricevi comunque nulla. La mod non tiene conto delle montagne: in una valle il segnale vero si perderebbe prima.

Quando il segnale sparisce, il TACAN tiene a memoria la rotta per 5 secondi e la distanza per 10: così una virata stretta non te lo fa perdere subito. Quando il segnale torna, l'aggancio richiede circa 3 secondi (stima).

## Leggere il BDHI

![Il BDHI con prua 060° e una stazione TACAN a 095° e 24 miglia; accanto, la stessa situazione vista dall'alto.](../img/07_bdhi.jpg){.larga}

| N. | Che cosa leggi | Nella figura |
|---|---|---|
| 1 | Indice in alto: la tua prua | 060° |
| 2 | Ago doppio, il 2: rotta verso la stazione | 095° |
| 3 | Finestra: distanza in miglia nautiche | 24 |
| 4 | Ago singolo, l'1: UHF/ADF | Fermo in alto: la radio non è su `ADF` |
| 5 | Rosa mobile | Girata dalla bussola |

Il BDHI mette insieme bussola e TACAN. In alto leggi la tua prua, la punta dell'ago doppio indica la rotta verso la stazione e la finestra dà la distanza.

**Andare alla stazione**

1. Leggi la punta dell'ago 2.
2. Vira finché la punta non è sotto l'indice in alto.
3. Tieni la prua: la distanza deve calare.
4. Quando passi sopra la stazione l'ago si gira e indica dietro.

> **SUGGERIMENTO**
> La distanza è in linea d'aria, dall'aereo alla stazione. Sopra la stazione, a 6000 piedi, la finestra segna ancora 1 miglio: è la tua quota.

![I tre casi che puoi incontrare.](../img/07_bdhi_casi.jpg){.larga}

| N. | Che cosa vedi | Che cosa vuol dire |
|---|---|---|
| 1 | Ago 2 fermo, distanza in vista | Agganciato. |
| 2 | Ago 2 fermo, distanza coperta | Solo rotta: sei su `REC`, o in `T/R` l'apparato è ancora freddo. Oppure il TACAN è spento, e l'ago è rimasto dov'era: non fidarti. |
| 3 | Ago 2 che gira piano, distanza coperta | Nessun segnale: fuori portata, canale sbagliato, `A/A`, apparato in avaria, o acceso da meno di 90 secondi. |

### L'ADF: l'ago singolo

L'ADF usa la radio UHF per dirti da che parte arriva una trasmissione. Serve a trovare un radiofaro UHF, un aereo o una squadra a terra che trasmette.

```checklist
ADF
Frequenza UHF .. COME SERVE
Funzione della UHF .. ADF
Ago 1 del BDHI .. FERMO
# Ad aereo freddo: un minuto di riscaldamento
```

La punta dell'ago 1 indica la rotta verso chi trasmette. L'ADF dà solo la direzione, non la distanza. Quando la trasmissione finisce l'ago resta dov'era (stima): anche dopo un messaggio breve puoi leggere l'ultima direzione. Fuori da `ADF` l'ago non si muove.

L'osservatore ha lo stesso strumento, che ripete quello del pilota.

## La bussola

![Il pannello COMPASS. 1: annunciatore, qui su `+`. 2: `SLAVED` / `FREE`. 3: `PUSH TO SET`.](../img/07_bussola.jpg){.piccola}

La rosa del BDHI è mossa da un giroscopio che, se non viene corretto, a poco a poco deriva. Per questo c'è l'interruttore `SLAVED` / `FREE`.

| Posizione | Quando | Che cosa succede |
|---|---|---|
| `SLAVED` | sempre | Il giroscopio si corregge da solo sul nord magnetico, di 2,5° al minuto. |
| `FREE` | se la correzione è in avaria | La rosa non si corregge. Deriva di 15° all'ora moltiplicati per il seno della latitudine: a 42° sono 10° all'ora. |

**Rimettere in pari la rosa**

1. `SLAVED` / `FREE` - `SLAVED`.
2. Guarda l'annunciatore: se l'indice sta su `+` o sul punto, la rosa non è in pari.
3. `PUSH TO SET` - premi e gira verso il segno indicato.
4. Lascia quando l'indice è al centro. La rosa si muove di 5° al secondo (stima).

Se l'errore è piccolo puoi non fare niente: in `SLAVED` si corregge da solo. L'annunciatore vale solo in `SLAVED`.

### La bussola di riserva

![La bussola di riserva, a sinistra del mirino.](../img/07_bussola_magnetica.jpg)

Non ha bisogno di corrente. Leggila solo in volo diritto, livellato e a velocità costante: in virata e in accelerazione sbaglia, come quella vera. In una prova, accelerando verso est, ha sbagliato di 20°.

> **ATTENZIONE**
> Senza corrente la rosa del BDHI si ferma subito e non è più valida: vola con la bussola di riserva. Dopo 60 secondi (stima) il giroscopio perde anche il riferimento: tornata la corrente, rimetti in pari la rosa.

## Che cosa è stato provato in DCS

| Provato | Non ancora provato |
|---|---|
| Torre che risponde solo sulla frequenza giusta | Volume e fruscio, a orecchio |
| Radio spenta su `OFF` | Canali cambiati dall'editor |
| Comunicazioni facilitate: la radio va da sola sulla torre | Gregari e JTAC via radio |
| Personale di terra dal menu radio | Radio usata ad aereo freddo |
| Bussola in `SLAVED`, in `FREE` e bussola di riserva | Aggancio del TACAN su Batumi e Kobuleti |
| `ADF` su due radiofari | VHF-FM e HF: torri, unità e voce in multiplayer |
| TACAN di Kutaisi, della Tarawa e di una portaerei | SRS in volo, con altre persone; IFF letto da un controllore |

## Fonti

- Bussola: NAVAIR 01-OV10D-1, pag. 7-1.
- Interfono e microfono: NAVAIR 01-OV10D-1, pag. da 7-2 a 7-5.
- Radio UHF: NAVAIR 01-OV10D-1, pag. 7-5 e 7-6.
- VHF-FM: NAVAIR 01-OV10D-1, pag. da 7-6 a 7-8. HF: pag. 7-8 e 7-9.
- IFF: NAVAIR 01-OV10D-1, pag. da 7-12 a 7-16. Per il riscaldamento il manuale dà 2 minuti a pag. 7-16 e 5 a pag. 7-14: la mod usa 2. Sedile e IFF: pag. 1-46.
- SRS: file `SRS/autoload.lua` della mod, controllato con SRS 2.5.0.1.
- TACAN e BDHI: NAVAIR 01-OV10D-1, pag. da 7-10 a 7-12.
- Barre elettriche: NAVAIR 01-OV10D-1, pag. da 1-23 a 1-25.
