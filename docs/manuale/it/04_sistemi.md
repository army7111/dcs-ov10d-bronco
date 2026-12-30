# Sistemi

![Due turboeliche da 1040 cavalli l’una](../img/04_apertura.jpg){.larga}

Questo capitolo spiega come funzionano gli impianti nella mod e come rispondono ai comandi. Le liste da seguire sono nel [capitolo 5](05_procedure.md), le avarie nel [capitolo 10](10_emergenze.md).

> **IN BREVE**
> - La **manetta** regola la potenza, la **leva di condizione** i giri dell’elica.
> - In `T.O./LAND` i giri restano fra il 96 e il 101%, anche a manetta chiusa: è normale. La potenza si legge sulla coppia.
> - Se hai avviato a mano e la manetta non dà spinta, le eliche sono ancora sui blocchi: porta la manetta un po’ avanti e tieni premuto `LAlt + R` per un attimo.
> - I serbatoi esterni non si svuotano da soli: controlla che `EXT FUEL TRANS` sia su `ON`.
> - L’idraulica muove carrello, flap e ruotino. Freni e comandi di volo funzionano anche senza.

## La console sinistra

![La console sinistra del pilota](../img/04_quadro_manette.jpg){.larga}

| N. | Comando | A che serve |
|---|---|---|
| 1 | Manette | Potenza e, a terra, inversione |
| 2 | Leve di condizione | Giri dell’elica, taglio del carburante, bandiera |
| 3 | Leva `FLAP` | Flap a 0, 20 e 40 gradi, e `HOLD` |
| 4 | `ALT FLAPS` | Flap col motore elettrico di riserva |
| 5 | `YAW DAMPER` | Smorzatore d’imbardata |
| 6 | `EXT LTS MASTER` | Interruttore generale delle luci esterne |
| 7 | Pannello dei motori | Avviamento, batteria, generatori, invertitori |

## Motori ed eliche

### Leva di condizione

È la leva meno familiare per chi viene dai jet. Ha quattro posizioni.

![Le quattro posizioni della leva di condizione. Le manette sono state tolte per far vedere le leve](../img/04_leva_condizione.jpg){.larga}

| N. | Posizione | Carburante | Che cosa succede | Quando |
|---|---|---|---|---|
| 1 | `T.O./LAND` | aperto | Giri fissi, quasi al 100% (circa 96% al minimo, da fermo). La spinta arriva subito; a manetta chiusa l’elica frena. | Decollo e atterraggio |
| 2 | `NORMAL FLIGHT` | aperto | I giri seguono la manetta, dal 79 al 101%. A terra il minimo è 65%. | Salita, crociera, rullaggio |
| 3 | `FUEL SHUT-OFF` | chiuso | Chiude solo il carburante: il motore si spegne. | Spegnere a terra |
| 4 | `FEATHER` | chiuso | Chiude il carburante e in 2 secondi mette le pale di taglio al vento. | Motore perso in volo |

- **Col tasto:** `LAlt + P` passa da `T.O./LAND` a `NORMAL FLIGHT` e viceversa, per tutti e due i motori.
- **Con un asse:** "Condition Levers" copre solo quelle due posizioni, così non puoi spegnere un motore per sbaglio.
- **Per spegnere:** usa `RAlt + End` (sinistro) e `RCtrl + End` (destro), oppure il mouse sulle leve.

> **ATTENZIONE**
> In volo un motore fermo va in `FEATHER`, non in `FUEL SHUT-OFF`. Le pale fuori bandiera frenano e tirano il muso dalla parte del motore fermo.

![Motore sinistro spento in DCS: pale di taglio al vento](../img/04_elica_bandiera.jpg)

### Perché i giri non scendono

Il motore ha un solo albero: turbina ed elica girano insieme. Un regolatore tiene i giri e cambia il passo delle pale. Se muovi la manetta cambia la coppia, non i giri.

![Giri e coppia secondo la manetta. Coppia misurata da fermo, livello del mare](../img/04_giri_manetta_it.svg){.larga}

In `NORMAL FLIGHT` i giri seguono la manetta, con meno rumore e meno consumo in crociera. Al minimo, a terra, sono al 65%.

Con i giri al 100% la potenza è già pronta: dal minimo al massimo la coppia arriva al 95% in 4 secondi.

> **SUGGERIMENTO**
> **L’elica come freno.** Per rallentare in fretta porta le manette al minimo e le leve su `T.O./LAND`. In DCS, per passare da 170 a 120 nodi sono serviti 23 secondi invece di 42.

### Inversione

![La stessa leva spinge avanti o indietro](../img/04_manetta_terra_it.svg){.larga}

1. Condizioni: ruote a terra, leve su `T.O./LAND`, sotto 100 nodi (75 se fuori ci sono più di 37,8 °C).
2. Porta le manette al minimo.
3. Tieni premuto `LAlt + R`.
4. Manda avanti la manetta: ora fa crescere l’inversione.
5. Riporta la manetta indietro, poi lascia il tasto.

In volo l’inversione non si inserisce. Da fermo, usala per un minuto al massimo.

> **ATTENZIONE**
> Mai inversione piena e brusca in `NORMAL FLIGHT` ad alta velocità: al banco, a 100 nodi, i giri crollano e il motore si spegne. Se succede, riporta subito indietro la manetta: hai circa 2 secondi.

### Blocchi di passo

![Dallo spegnimento alla prima spinta: l’elica sinistra vista da sopra, con una pala di punta e il muso a destra. La freccia indica il verso della spinta](../img/04_blocchi_passo.jpg){.larga}

| N. | Momento | Che cosa fai | Le pale |
|---|---|---|---|
| 1 | Spegnimento | Spegni con l’inversione inserita. | Si fermano quasi piatte, sul blocco. |
| 2 | Avviamento | Avvia a mano. | Sono piatte: il motore parte bene e con poco sforzo, ma l’elica non tira. |
| 3 | Sblocco | Porta la manetta un po’ avanti e premi `LAlt + R` per un attimo. | Vanno in inversione e il blocco si libera. |
| 4 | Pronto | Lascia il tasto. | Prendono passo: ora la manetta dà spinta. |

È il "guasto" più comune, ma non è un guasto: con le eliche ancora sui blocchi i giri ci sono, la manetta va avanti e l’aereo resta fermo. Appena superi un quarto di manetta, un messaggio te lo ricorda.

- **Sblocco:** porta la manetta poco avanti, premi `LAlt + R` per un attimo e lascia.
- **Se hai spento senza inversione,** le pale restano verso la bandiera: l’avviamento si ferma al 45% dei giri e il motore scalda. L’avviamento automatico rimedia da solo.

### Avviamento

![Che cosa si vede sugli strumenti durante l’avviamento](../img/04_avviamento_it.svg){.larga}

Il motorino d’avviamento gira solo con l’aereo sulle ruote, `AIR START` su `AUTO` e la corrente inserita. Si avvia un motore alla volta.

| Che cosa vedi | Che cosa vuol dire | Che cosa fai |
|---|---|---|
| Giri fermi al 20%, circa 450 °C | Leva di condizione dimenticata | Leva su `NORMAL FLIGHT` |
| Temperatura oltre 815 °C prima del 50% | Avviamento caldo: la turbina si rovina | Taglia: leva su `FUEL SHUT-OFF` |
| Salto della temperatura al 50% | Lo strumento cambia sonda | Niente, è normale |
| Si spengono spie e strumenti | Il motorino assorbe tutta la batteria | Niente, tornano da soli |

> **ATTENZIONE**
> `ABORT` ferma il motorino e l’accensione, ma non chiude il carburante: lo chiude solo la leva di condizione.

Il motorino si brucia dopo circa 2 minuti di uso quasi continuo (stima). La regola dell’aereo vero è più prudente: 15 secondi per volta, con pause di 1, 2 e 10 minuti, e un’ora dopo il quarto tentativo.

### Limiti del motore

| Regime | TIT, °C | Coppia, lb·ft | Per quanto |
|---|---:|---:|---:|
| Continuo | 1034 | 2625 | senza limite |
| Militare | 1108 | 3282 | 30 min |
| Transitorio | 1129 | 3348 | 1 min la TIT, 45 s la coppia |
| Avviamento | 815 (EGT) | – | 1 s |

- **Giri:** 101% senza limite, fino a 103% per 1 minuto, fino a 105% per 5 secondi.
- **All’avviamento** il limite è sulla temperatura di scarico (EGT): sotto il 50% dei giri lo strumento mostra quella.
- **Spia `TIT`:** si accende a 1125 °C, insieme a un tono.
- **Spia `TOR`:** si accende a 3282 lb·ft.
- **Olio:** da 48 a 120 psi. Nella mod vedrai 58 psi al minimo e 100 a pieni giri.

> **ATTENZIONE**
> I danni alla turbina si accumulano. Il primo minuto a 1129 °C non lascia segni; ogni minuto in più toglie il 10% di potenza, finché ne resta il 40% (stima). Più la turbina è calda, più il danno è rapido. Si ripara solo a terra.

### Caldo e quota

![La coppia da aspettarsi con la manetta tutta avanti](../img/04_coppia_caldo_it.svg){.larga}

**3282 lb·ft è il limite, non il valore da aspettarsi.** Il motore ci arriva solo con il gelo. Con la manetta tutta avanti la coppia reale è più bassa, e cala con il caldo e con la quota:

| Temperatura al livello del mare | 0 °C | 15 °C | 30 °C | 40 °C |
|---|---:|---:|---:|---:|
| Coppia, lb·ft | 2780 | 2525 | 2240 | 2040 |

A parità di temperatura togli circa 95 lb·ft ogni 1000 piedi, fino a 6000. Se in decollo leggi 2500 in una giornata mite, il motore sta bene.

Prima del decollo confronta la coppia con il grafico. Se è molto più bassa, il motore è rovinato oppure la manopola `TEMP` dell’aria di cabina è tirata: in quel caso l’impianto prende aria dal motore e costa fino a 150 lb·ft.

## Sistema elettrico

![Dai generatori alle barre, dalle barre agli strumenti](../img/04_elettrico_it.svg){.larga}

### Che cosa resta con la sola batteria

| Funziona | Non funziona |
|---|---|
| Carrello, flap, trim | Smorzatore d’imbardata |
| Coppia, orizzonte, bussola, carburante | TACAN, HF, mirino, sensore, armi |
| Quasi tutte le spie | Radio UHF e VHF-FM e luci esterne, finché non metti `BATTERY` su `EMERG` o abbassi la leva del carrello |

La batteria da sola dura 20 minuti e basta per 4 avviamenti. Con i generatori in linea si ricarica in 20 minuti. A terra non scende mai sotto il 35%: è una comodità della mod.

### Generatori

Ogni generatore entra in linea da solo quando il motore supera il 50% dei giri, e la spia `L GEN` o `R GEN` si spegne. Se resta accesa, porta l’interruttore su `RESET`.

> **SUGGERIMENTO**
> Con un solo generatore funziona tutto. Prima di avviare il secondo motore aspetta che l’amperometro scenda sotto 100 A.

### Che cosa fanno gli strumenti senza corrente

- Coppia e angolo d’attacco vanno a **zero**.
- Carburante, flap e trim restano **fermi all’ultimo valore**: non fidarti di quello che indicano.
- Le finestrelle del carrello mostrano le **strisce**.
- L’orizzonte mostra la bandierina.

## Carburante

![Serbatoi interni ed esterni, visti da sopra](../img/04_carburante_it.svg){.larga}

Al centro puoi montare anche un serbatoio da 230 galloni. La capacità interna è di 1622 lb: in crociera economica, con due motori a 10 000 piedi, basta per circa tre ore di volo, senza riserva.

### Travaso dei serbatoi esterni

1. Dopo il decollo controlla che `EXT FUEL TRANS` sia su `ON`. Lo trovi già acceso se hai usato l’avviamento automatico o se inizi la missione a motori accesi o in volo; dopo un avviamento a mano lo accendi tu: sinistro `LAlt + 1`, centrale `LAlt + 2`, destro `LAlt + 3`.
2. Verifica il travaso con `GAGE SEL` su `INT`: l’indicatore resta pieno.
3. La spia `AUX FUEL` si accende quando non passa più carburante: il serbatoio esterno è vuoto, oppure gli interni sono ancora pieni.
4. A serbatoio vuoto, o prima di atterrare, rimetti l’interruttore su `OFF`.

> **NOTA**
> Dopo 10 secondi a secco la pompa si ferma. Per farla ripartire tieni l’interruttore su `OFF` per 60 secondi, poi mettilo su `ON`: dopo altri 60 secondi riprende.

### Leggere l’indicatore

| `GAGE SEL` | Che cosa misura | Pieno |
|---|---|---|
| `FEED` | Serbatoio centrale, quello che alimenta i motori | 248 lb |
| `INT` | Tutti i serbatoi interni | circa 1750, e circa 50 da vuoto |
| `CTR EXT` | Serbatoio esterno centrale | secondo il serbatoio |

In `INT` l’indicatore è volutamente un po’ impreciso, come quello vero: a pieno segna 1750 lb, ma le utilizzabili sono 1622. I serbatoi esterni alari non hanno un indicatore: quando sono vuoti lo segnala la spia `AUX FUEL`.

> **ATTENZIONE**
> `FUEL LOW` si accende con 220 lb nel serbatoio centrale, `FUEL FEED` con 50 lb: a quel punto i motori stanno per spegnersi.

## Impianto idraulico

![Una pompa, tre utenze e le tre alternative](../img/04_idraulico_it.svg){.larga}

La pompa parte quando muovi carrello, flap o ruotino, poi si ferma. È normale che la spia verde `HYD PUMP` si accenda per qualche secondo. `HYD PRESS`, invece, segnala un’avaria.

## Flap e carrello

![Flap su, a 20 e a 40 gradi. Sotto, lo strumento: la lancetta segna i flap, le tre finestrelle il carrello](../img/04_flap_carrello.jpg){.larga}

| N. | Leva dei flap | Flap | Velocità massima | Finestrelle del carrello |
|---|---|---|---|---|
| 1 | `UP`, crociera | 0° | 350 kt | `UP`: su e bloccato |
| 2 | `T/O`, decollo e finale normale | 20° | 158 kt | Strisce: in moto, o senza corrente. Luce rossa nella leva |
| 3 | `DOWN`, atterraggio corto | 40° | 130 kt | `DN`: giù e bloccato |

Il carrello scende in 7 secondi e sale in 10. Il suo limite è 158 nodi. Se superi uno di questi limiti, l’aereo vibra per avvisarti.

### Flap

- `F` abbassa i flap di uno scatto, `LShift + F` li alza.
- `HOLD`, fra `UP` e `T/O`, ferma i flap dove sono: si raggiunge solo col mouse.
- Senza idraulica: leva su `HOLD`, poi `ALT FLAPS` su `DOWN`. Per arrivare a 40 gradi servono sessanta secondi.

### Carrello

- `G` muove la leva, ma non a terra. Se a terra alzi la leva col mouse, il carrello rientra appena le ruote si staccano.
- Gli sportelli si aprono per far passare le gambe, poi si richiudono.
- Senza idraulica: leva giù sotto 120 nodi. Il carrello cade e si blocca, ma poi non risale.

> **NOTA**
> **La spia `WHEELS`** lampeggia se il carrello non è bloccato, almeno una leva di condizione è su `T.O./LAND` e le manette sono sotto metà corsa (o i flap sono a 30° o più). In `NORMAL FLIGHT` **non ti avvisa**.

### Freni e sterzo

- **Freni:** `W`. Sotto sforzo si scaldano e a caldo frenano sempre meno: nel caso peggiore resta il 40% della forza (stima).
- **Freno di parcheggio:** premi i freni, poi `RCtrl + B`, e lascia i freni. Per toglierlo premi forte i freni.
- **Ruotino:** segue i pedali, con un angolo di 55° da fermo e minore in velocità. Sopra circa 25 nodi è libero e si orienta da solo; torna a seguire i pedali sotto 20.
- **Sterzo come nell’aereo vero:** si attiva con `LShift + S`. Da quel momento il ruotino sterza solo con `S` premuto.

## Comandi di volo

### Trim

| Asse | Tasti | Riserva |
|---|---|---|
| Beccheggio | `RCtrl + .` / `RCtrl + ;` | `ALT ELEV & AIL TRIM` |
| Rollio | `RCtrl + ,` / `RCtrl + /` | `ALT ELEV & AIL TRIM` |
| Imbardata | `RCtrl + Z` / `RCtrl + X` | `ALT RUD TRIM` |

Una corsa intera dura 10 secondi, quindi dai colpi brevi. Il trim di beccheggio toglie fino a 20 libbre di sforzo per parte (sopra 150 nodi è una stima). Ad alta velocità sono tante: a 300 nodi il trim tutto indietro basta da solo a superare il limite di g. Se il trim normale si guasta, porta `TRIM SELECT` su `ALT`: da quel momento comandano gli interruttori di riserva e il cappello della barra è escluso.

`LCtrl + T` riporta tutti i trim al centro. Nell’aereo vero questo comando non esiste.

> **NOTA**
> La barra simula lo sforzo del pilota: una corsa intera vale 42 libbre, e più vai veloce più devi tirare per lo stesso angolo. Per questo a 300 nodi i comandi sembrano duri.

### Smorzatore d’imbardata

![Stesso colpo di pedale, con e senza smorzatore](../img/04_smorzatore_it.svg){.larga}

Il tasto è `Y`. Lo smorzatore lavora solo in volo e richiede almeno un generatore. Senza smorzatore l’aereo resta stabile, ma la coda ondeggia di più: si nota quando miri.

### Avviso di stallo e luci d’angolo d’attacco

![Per ogni caso, l’indicatore accanto al mirino e le luci sulla gamba del ruotino, che si vedono da terra](../img/04_luci_aoa.jpg){.larga}

| N. | Angolo d’attacco | Indicatore | Da terra | Che cosa fai |
|---|---|---|---|---|
| 1 | oltre 16 unità: troppo lento | lettera in alto | verde | Abbassa il muso o dai potenza. |
| 2 | da 14 a 16 unità: giusto | cerchio al centro | ambra | Tieni così. Il centro è 15. |
| 3 | sotto 14 unità: troppo veloce | lettera in basso | rossa | Togli potenza o alza il muso. |

L’indicatore e le luci si accendono solo in volo, con il carrello bloccato giù.

I pedali vibrano circa 4 nodi prima dello stallo. L’avviso richiede la barra elettrica primaria e a terra non interviene.

## Luci

| Luci | Tasto | Posizioni |
|---|---|---|
| Interruttore generale e faro | `L` | `OFF` / `EXT LTS` / `EXT LTS & LDG LTS` |
| Ali e coda | `LShift + L` | `OFF` / `DIM` / `BRT` |
| Anticollisione | `LCtrl + L` | `OFF` / `ON` |
| Formazione | `LCtrl + LShift + L` | `OFF` / `DIM` / `BRT` |
| Scritte e strumenti in abitacolo | `LCtrl + LAlt + L` | Quattro livelli, uno a ogni pressione |
| Prova delle spie | `LAlt + LShift + L` | Tieni premuto |

> **NOTA**
> Per usare le luci esterne accendi prima l’interruttore generale. Con la manopola `INSTRUMENTS` accesa le spie ambra e verdi scendono al 25% (stima): di giorno tienila spenta, o non le vedrai. Le rosse restano a piena luminosità.

### Visori notturni

`RShift + H` mette e toglie i visori notturni. `RShift + RCtrl + H` e `RShift + RAlt + H` ne alzano e abbassano la luminosità.

Sull’OV-10D di VMO-2, a metà degli anni Ottanta, li usava il pilota per vedere il terreno, mentre l’osservatore cercava i bersagli col sensore. Nella mod si accendono anche dal posto dietro: è una semplificazione.

> **SUGGERIMENTO**
> Le luci dell’abitacolo abbagliano i visori. Prima di metterli abbassa le luci di strumenti e console, il mirino e lo schermo del sensore.

## Aria, tergicristallo e porte

| Comando | Nella mod |
|---|---|
| `TEMP` | Se è tirata toglie coppia al motore, fino a 150 lb·ft |
| `BLEED AIR` `EMERG OFF` | Ferma il fumo in cabina, che nella mod per ora non si vede |
| `RAM AIR`, `CKPT AIR/DEFR` | Si muovono, senza effetto |
| `PITOT HEAT` | In volo assorbe corrente. Il ghiaccio non è simulato |
| Tergicristallo | `FAST` 250 battute al minuto, `SLOW` la metà (stima). Chiudi con `PARK` |
| Porte `LCtrl + C` | A terra, sotto 30 nodi |
| Portellone `RAlt + C` | A terra, da fermo. Vedi il [capitolo 11](11_carico.md) |
| Ossigeno | Non simulato |
| Interruttori termici | Solo disegnati, tranne `NO. 3 INV` al posto dietro |

## Spie

![Le spie del pilota, tutte accese per la prova](../img/04_spie.jpg){.larga}

| N. | Spia | Si accende quando |
|---|---|---|
| 1 | `WHEELS` | L’aereo è configurato per atterrare, ma il carrello non è bloccato |
| 2 | `FIRE` | Incendio al motore indicato dalla freccia |
| 3 | `TOR`, `TIT` | Coppia oltre 3282 lb·ft; temperatura oltre 1125 °C |
| 4 | `LOW` | Sei sotto la quota scelta sul radar altimetro |
| 5 | `BOOST PUMP` | Pompa di alimentazione ferma. Si spegne col primo generatore |
| 6 | `START IGN ON` | Accensione inserita, in avviamento |
| 7 | `FUEL FEED` | Meno di 50 lb nel serbatoio centrale |
| 8 | `L GEN`, `R GEN` | Generatore non in linea |
| 9 | `FUEL LOW` | Meno di 220 lb nel serbatoio centrale |
| 10 | `L CHIP`, `R CHIP` | Metallo nell’olio: il motore si consuma, di solito perché l’olio è finito |
| 11 | `INST PWR` | Manca la corrente alternata agli strumenti: prova `INV NO.2` |
| 12 | `MTV FUEL` | Motore sotto il 50% dei giri: spia normale in avviamento |
| 13 | `AUX FUEL` | Travaso acceso, ma non passa carburante |
| 14 | `DOOR OPEN` | Portellone di carico aperto |

La spia `IFF` segnala che i codici del modo 4 sono andati persi o che l’IFF è guasto: vedi il [capitolo 7](07_radio_navigazione.md#il-modo-4). `HYD PUMP` e `HYD PRESS` sono sul piantone e sono spiegate nella sezione sull’impianto idraulico.

## Che cosa è semplificato

- La batteria a terra non si scarica mai del tutto.
- Con la pompa di alimentazione guasta si accende la spia, ma il motore continua a girare.
- Oltre 10 secondi a zero g o in volo rovescio manca l’olio: dopo 14-17 secondi l’elica va verso la bandiera, dopo 23-27 il motore si spegne. I tempi sono stime; il limite di 10 secondi è quello vero.
- Un flap non può bloccarsi da un lato solo, ma può staccarsi se vai troppo veloce con i flap giù.
- I guasti lenti (turbina, freni, motorino) usano soglie scelte per la mod, segnate come stime.

## Fonti

- Funzionamento degli impianti: il codice della mod, versione 0.3.3.
- Limiti dei motori, tempi del motorino e impianto elettrico: NAVAIR 01-OV10D-1, da pag. 1-19 a 1-31, da 1-59 a 1-61, tavola FO-2.
- Coppia con il caldo: NAVAIR 01-OV10D-1, fig. 11-10, pag. 11-15.
- Curve di avviamento, giri, spinta e smorzatore: prova al banco del modello di volo.
- Rallentamento da 170 a 120 nodi: volo automatico in DCS.
