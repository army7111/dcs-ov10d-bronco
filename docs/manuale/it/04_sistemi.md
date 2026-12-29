# Sistemi

![Due turboeliche da 1040 cavalli l’una](../img/04_apertura.jpg){.larga}

Come funzionano gli impianti nella mod, e che cosa fanno quando li tocchi. Qui trovi il perché; le liste da seguire sono nel [capitolo 5](05_procedure.md), le avarie nel [capitolo 10](10_emergenze.md).

> **IN BREVE**
> - La **manetta** decide la potenza. La **leva di condizione** decide i giri dell’elica.
> - In `T.O./LAND` i giri restano quasi al 100%, anche a manetta chiusa: è giusto. La potenza si legge sulla coppia.
> - Hai avviato a mano e la manetta non spinge? Le eliche sono sui blocchi: tieni `LAlt + R` un attimo.
> - I serbatoi esterni non si svuotano da soli: controlla che `EXT FUEL TRANS` sia su `ON`.
> - L’idraulica muove carrello, flap e ruotino. Freni e comandi di volo ne fanno a meno.

## Dove metti la mano sinistra

![La console sinistra del pilota](../img/04_quadro_manette.jpg){.larga}

| N. | Comando | A che serve |
|---|---|---|
| 1 | Manette | Potenza, e a terra inversione |
| 2 | Leve di condizione | Giri dell’elica, taglio del carburante, bandiera |
| 3 | Leva `FLAP` | Flap a 0, 20 e 40 gradi, e `HOLD` |
| 4 | `ALT FLAPS` | Flap col motore elettrico di riserva |
| 5 | `YAW DAMPER` | Smorzatore d’imbardata |
| 6 | `EXT LTS MASTER` | Interruttore generale delle luci esterne |
| 7 | Pannello dei motori | Avviamento, batteria, generatori, invertitori |

## Motori ed eliche

### Leva di condizione

È la leva che sorprende chi viene dai jet. Ha quattro posizioni.

![Le quattro posizioni della leva di condizione. Le manette sono tolte, per far vedere le leve](../img/04_leva_condizione.jpg){.larga}

| N. | Posizione | Carburante | Che cosa succede | Quando |
|---|---|---|---|---|
| 1 | `T.O./LAND` | aperto | Giri fissi, quasi al 100%. La spinta arriva subito; a manetta chiusa l’elica frena. | Decollo e atterraggio |
| 2 | `NORMAL FLIGHT` | aperto | I giri seguono la manetta, dal 79 al 101%. A terra il minimo è 65%. | Salita, crociera, rullaggio |
| 3 | `FUEL SHUT-OFF` | chiuso | Chiude solo il carburante: il motore si spegne. | Spegnere a terra |
| 4 | `FEATHER` | chiuso | Chiude il carburante e in 2 secondi mette le pale di taglio al vento. | Motore perso in volo |

- **Col tasto:** `LAlt + P` passa da `T.O./LAND` a `NORMAL FLIGHT` e ritorno, per tutti e due i motori.
- **Con un asse:** "Condition Levers" copre solo quelle due posizioni. Così non spegni un motore per sbaglio.
- **Per spegnere:** usa `RAlt + End` (sinistro) e `RCtrl + End` (destro), oppure il mouse sulle leve.

> **ATTENZIONE**
> In volo un motore fermo va in `FEATHER`, non in `FUEL SHUT-OFF`. Le pale fuori bandiera frenano e tirano il muso da quella parte.

![Motore sinistro spento in DCS: pale di taglio al vento](../img/04_elica_bandiera.jpg)

### Perché i giri non scendono

Il motore ha un solo albero: turbina ed elica girano insieme. Un regolatore tiene i giri e cambia il passo delle pale. Se muovi la manetta cambia la coppia, non i giri.

![Giri e coppia secondo la manetta. Coppia misurata da fermo, livello del mare](../img/04_giri_manetta_it.svg){.larga}

In `NORMAL FLIGHT` i giri seguono la manetta: meno rumore e meno consumo in crociera. Al minimo a terra sono al 65%.

Con giri al 100% la potenza è già pronta. Da minimo a massimo la coppia arriva al 95% in 4 secondi.

> **SUGGERIMENTO**
> **L’elica come freno.** Vuoi rallentare in fretta? Manette al minimo e leve su `T.O./LAND`. In DCS, da 170 a 120 nodi: 23 secondi invece di 42.

### Inversione

![La stessa leva spinge avanti o indietro](../img/04_manetta_terra_it.svg){.larga}

1. Ruote a terra, leve su `T.O./LAND`, sotto 100 nodi (75 se fuori ci sono più di 37,8 °C).
2. Manette al minimo.
3. Tieni premuto `LAlt + R`.
4. Manda avanti la manetta: adesso è l’inversione che cresce.
5. Riporta la manetta indietro, poi lascia il tasto.

In volo l’inversione non entra. Da fermo, usala per un minuto al massimo.

> **ATTENZIONE**
> Mai inversione piena e brusca in `NORMAL FLIGHT` ad alta velocità. Al banco, a 100 nodi, i giri crollano e il motore si spegne. Se succede, torna subito indietro con la manetta: hai circa 2 secondi.

### Blocchi di passo

![Dallo spegnimento alla prima spinta: l’elica sinistra vista da sopra, con una pala di punta e il muso a destra. La freccia è il verso della spinta](../img/04_blocchi_passo.jpg){.larga}

| N. | Momento | Che cosa fai | Le pale |
|---|---|---|---|
| 1 | Spegnimento | Spegni con l’inversione inserita. | Si fermano quasi piatte, sul blocco. |
| 2 | Avviamento | Avvia a mano. | Piatte: poco sforzo, il motore parte bene. Ma non tirano. |
| 3 | Sblocco | Manetta un po’ avanti, `LAlt + R` per un attimo. | Vanno in inversione e il blocco si libera. |
| 4 | Pronto | Lascia il tasto. | Prendono passo: ora la manetta dà spinta. |

È il "guasto" più comune, e non è un guasto. I giri ci sono, la manetta va avanti, l’aereo sta fermo. Appena superi un quarto di manetta un messaggio te lo ricorda.

- **Sblocco:** manetta poco avanti, `LAlt + R` per un attimo, lascia.
- **Se hai spento senza inversione,** le pale restano verso la bandiera. L’avviamento si ferma al 45% dei giri e scalda. L’avviamento automatico rimedia da solo.

### Avviamento

![Che cosa vedere sugli strumenti durante l’avviamento](../img/04_avviamento_it.svg){.larga}

Il motorino chiede i pesi sulle ruote, `AIR START` su `AUTO` e corrente. Si avvia un motore alla volta.

| Che cosa vedi | Che cosa vuol dire | Che cosa fai |
|---|---|---|
| Giri fermi al 20%, circa 450 °C | Leva di condizione dimenticata | Leva su `NORMAL FLIGHT` |
| Temperatura oltre 815 °C prima del 50% | Avviamento caldo: la turbina si rovina | Taglia: leva su `FUEL SHUT-OFF` |
| Salto della temperatura al 50% | Lo strumento cambia sonda | Niente, è normale |
| Si spengono spie e strumenti | La batteria pensa al motorino | Niente, tornano da soli |

> **ATTENZIONE**
> `ABORT` ferma motorino e accensione. Il carburante lo chiude solo la leva di condizione.

Il motorino si brucia dopo circa 2 minuti di uso quasi continuo (stima). La regola vera è più prudente: 15 secondi per volta, con pause di 1, 2 e 10 minuti, e un’ora dopo il quarto tentativo.

### Limiti del motore

| Regime | TIT, °C | Coppia, lb·ft | Per quanto |
|---|---:|---:|---:|
| Continuo | 1034 | 2625 | senza limite |
| Militare | 1108 | 3282 | 30 min |
| Transitorio | 1129 | 3348 | 1 min la TIT, 45 s la coppia |
| Avviamento | 815 | – | mai oltre |

- **Giri:** 101% senza limite, fino a 103% per 1 minuto, fino a 105% per 5 secondi.
- **Spia `TIT`,** con un tono: si accende a 1125 °C.
- **Spia `TOR`:** si accende a 3282 lb·ft.
- **Olio:** da 48 a 120 psi. Nella mod vedrai 58 psi al minimo e 100 a pieni giri.

> **ATTENZIONE**
> La turbina ricorda. Il primo minuto a 1129 °C non lascia segni; ogni minuto in più toglie il 10% di potenza, finché ne resta il 40% (stima). Più è calda, più fa in fretta. Si ripara solo a terra.

### Caldo e quota

![La coppia che ti aspetta a manetta tutta avanti](../img/04_coppia_caldo_it.svg){.larga}

**3282 lb·ft è il limite, non il valore da aspettarsi.** Il motore ci arriva solo col gelo. A manetta tutta avanti la coppia vera è più bassa, e cala col caldo e con la quota:

| Temperatura al livello del mare | 0 °C | 15 °C | 30 °C | 40 °C |
|---|---:|---:|---:|---:|
| Coppia, lb·ft | 2780 | 2525 | 2240 | 2040 |

A pari temperatura togli circa 95 lb·ft ogni 1000 piedi, fino a 6000. Se in decollo leggi 2500 in una giornata mite, il motore sta bene.

Prima del decollo confronta la coppia con il grafico. Se è molto più bassa, il motore è rovinato oppure hai la manopola `TEMP` dell’aria di cabina tirata: prende aria al motore e costa fino a 150 lb·ft.

## Sistema elettrico

![Dai generatori alle barre, dalle barre agli strumenti](../img/04_elettrico_it.svg){.larga}

### Che cosa resta con la sola batteria

| Funziona | Non funziona |
|---|---|
| Carrello, flap, trim | Smorzatore d’imbardata |
| Coppia, orizzonte, bussola, carburante | TACAN, HF, mirino, sensore, armi |
| Quasi tutte le spie | Radio UHF e VHF-FM, luci esterne, finché non metti `BATTERY` su `EMERG` o la leva del carrello giù |

La batteria da sola dura 20 minuti e basta per 4 avviamenti. Coi generatori in linea si ricarica in 20 minuti. A terra non scende mai sotto il 35%: è una comodità della mod.

### Generatori

Ogni generatore entra in linea da solo quando il motore passa il 50% dei giri. La spia `L GEN` o `R GEN` si spegne. Se resta accesa, porta l’interruttore su `RESET`.

> **SUGGERIMENTO**
> Con un generatore solo funziona tutto. Prima di avviare il secondo motore aspetta che l’amperometro scenda sotto 100 A.

### Che cosa fanno gli strumenti senza corrente

- Coppia e angolo d’attacco vanno a **zero**.
- Carburante, flap e trim restano **fermi all’ultimo valore**: non fidarti.
- Le finestrelle del carrello mostrano le **strisce**.
- L’orizzonte mostra la bandierina.

## Carburante

![Serbatoi interni ed esterni, visti da sopra](../img/04_carburante_it.svg){.larga}

Al centro puoi montare anche un serbatoio da 230 galloni. La capacità interna è 1622 lb: con due motori a 10 000 piedi, in crociera economica, sono circa tre ore di volo, senza riserva.

### Travaso dei serbatoi esterni

1. Dopo il decollo controlla che `EXT FUEL TRANS` sia su `ON`. Lo trovi già acceso con l’avviamento automatico, a motori accesi o in volo; dopo un avviamento a mano lo accendi tu: sinistro `LAlt + 1`, centrale `LAlt + 2`, destro `LAlt + 3`.
2. Controlla: con `GAGE SEL` su `INT` l’indicatore resta pieno.
3. La spia `AUX FUEL` si accende quando non passa più carburante: serbatoio vuoto, oppure interni ancora pieni.
4. A serbatoio vuoto, o prima di atterrare, rimetti su `OFF`.

> **NOTA**
> Dopo 10 secondi a secco la pompa si ferma. Per farla ripartire tienila su `OFF` 60 secondi, poi su `ON`: dopo altri 60 secondi riprende.

### Leggere l’indicatore

| `GAGE SEL` | Che cosa misura | Pieno |
|---|---|---|
| `FEED` | Serbatoio centrale, quello che nutre i motori | 248 lb |
| `INT` | Tutti gli interni | circa 1750, e circa 50 da vuoto |
| `CTR EXT` | Serbatoio esterno centrale | secondo il serbatoio |

L’indicatore `INT` sbaglia un po’ di proposito, come quello vero. Per i serbatoi alari non c’è misura: te lo dice la spia `AUX FUEL`.

> **ATTENZIONE**
> `FUEL LOW` si accende con 220 lb nel serbatoio centrale. `FUEL FEED` con 50 lb: i motori stanno per spegnersi.

## Impianto idraulico

![Una pompa, tre utenze e le tre alternative](../img/04_idraulico_it.svg){.larga}

La pompa parte quando chiedi qualcosa e poi si ferma. La spia verde `HYD PUMP` accesa per qualche secondo è normale. `HYD PRESS` invece è un’avaria.

## Flap e carrello

![Flap su, a 20 e a 40 gradi. Sotto, lo strumento: la lancetta segna i flap, le tre finestrelle il carrello](../img/04_flap_carrello.jpg){.larga}

| N. | Leva dei flap | Flap | Velocità massima | Finestrelle del carrello |
|---|---|---|---|---|
| 1 | `UP`, crociera | 0° | 350 kt | `UP`: su e bloccato |
| 2 | `T/O`, decollo e finale normale | 20° | 158 kt | Strisce: in moto, o senza corrente. Luce rossa nella leva |
| 3 | `DOWN`, atterraggio corto | 40° | 130 kt | `DN`: giù e bloccato |

Il carrello scende in 7 secondi e sale in 10. Il suo limite è 158 nodi. Oltre un limite l’aereo vibra per avvisarti.

### Flap

- `F` abbassa di uno scatto, `LShift + F` alza.
- `HOLD`, fra `UP` e `T/O`, ferma i flap dove sono: si raggiunge solo col mouse.
- Se l’idraulica è morta: leva su `HOLD`, poi `ALT FLAPS` su `DOWN`. Sessanta secondi per 40 gradi.

### Carrello

- `G` muove la leva, ma non a terra. Se a terra alzi la leva col mouse, il carrello rientra appena le ruote si staccano.
- Gli sportelli si aprono, le gambe passano, gli sportelli si richiudono.
- Senza idraulica: leva giù sotto 120 nodi. Il carrello cade e si blocca. Poi non risale.

> **NOTA**
> **La spia `WHEELS`** lampeggia se il carrello non è bloccato, almeno una leva di condizione è su `T.O./LAND` e le manette sono sotto metà corsa (o i flap a 30° e più). In `NORMAL FLIGHT` **non ti avvisa**.

### Freni e sterzo

- **Freni:** `W`. Sotto sforzo si scaldano e a caldo frenano meno, fino al 40% (stima).
- **Freno di parcheggio:** premi i freni, `RCtrl + B`, lascia i freni. Per toglierlo premi forte i freni.
- **Ruotino:** segue i pedali, 55° da fermo e meno in velocità. Sopra circa 25 nodi è libero e si orienta da solo; torna ai pedali sotto 20.
- **Sterzo come nell’aereo vero:** `LShift + S`. Da lì il ruotino sterza solo con `S` premuto.

## Comandi di volo

### Trim

| Asse | Tasti | Riserva |
|---|---|---|
| Beccheggio | `RCtrl + .` / `RCtrl + ;` | `ALT ELEV & AIL TRIM` |
| Rollio | `RCtrl + ,` / `RCtrl + /` | `ALT ELEV & AIL TRIM` |
| Imbardata | `RCtrl + Z` / `RCtrl + X` | `ALT RUD TRIM` |

Una corsa intera dura 10 secondi: dai colpi brevi. Il trim di beccheggio toglie fino a 20 libbre di sforzo per parte (sopra 150 nodi è una stima). Ad alta velocità sono tante: tutto indietro a 300 nodi porta da solo oltre il limite di g. Se il trim normale si guasta, porta `TRIM SELECT` su `ALT`: da quel momento comandano gli interruttori di riserva e il cappello della barra è escluso.

`LCtrl + T` riporta tutto al centro. Nell’aereo vero non esiste.

> **NOTA**
> La barra è a forza. Più vai veloce, più devi tirare per lo stesso angolo: una corsa intera vale 42 libbre. Per questo a 300 nodi i comandi sembrano duri.

### Smorzatore d’imbardata

![Stesso colpo di pedale, con e senza smorzatore](../img/04_smorzatore_it.svg){.larga}

Tasto `Y`. Lavora solo in volo e vuole almeno un generatore. Senza, l’aereo resta stabile ma la coda ondeggia di più: si sente mirando.

### Avviso di stallo e luci d’angolo d’attacco

![Per ogni caso, l’indicatore accanto al mirino e le luci sulla gamba del ruotino, che si vedono da terra](../img/04_luci_aoa.jpg){.larga}

| N. | Angolo d’attacco | Indicatore | Da terra | Che cosa fai |
|---|---|---|---|---|
| 1 | oltre 16 unità: troppo lento | lettera in alto | verde | Abbassa il muso o dai potenza. |
| 2 | da 14 a 16 unità: giusto | cerchio al centro | ambra | Tieni così. Il centro è 15. |
| 3 | sotto 14 unità: troppo veloce | lettera in basso | rossa | Togli potenza o alza il muso. |

Si accendono solo in volo, col carrello bloccato giù.

I pedali vibrano circa 4 nodi prima dello stallo. L’avviso vuole la barra primaria e tace a terra.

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
> Le luci esterne vogliono prima l’interruttore generale. Con la manopola `INSTRUMENTS` accesa le spie ambra e verdi scendono al 25% (stima): di giorno tienila spenta, o non le vedrai. Le rosse restano piene.

### Visori notturni

`RShift + H` mette e toglie i visori notturni. `RShift + RCtrl + H` e `RShift + RAlt + H` ne alzano e abbassano la luminosità.

Sull’OV-10D di VMO-2, a metà degli anni Ottanta, li usava il pilota per vedere il terreno, mentre l’osservatore cercava i bersagli col sensore. Nella mod si accendono anche dal posto dietro: è una semplificazione.

> **SUGGERIMENTO**
> Le luci dell’abitacolo abbagliano i visori. Prima di metterli abbassa strumenti, consoles, mirino e schermo del sensore.

## Aria, tergicristallo e porte

| Comando | Nella mod |
|---|---|
| `TEMP` | Costa coppia al motore se tirata, fino a 150 lb·ft |
| `BLEED AIR` `EMERG OFF` | Ferma il fumo in cabina, che nella mod per ora non si vede |
| `RAM AIR`, `CKPT AIR/DEFR` | Si muovono, senza effetto |
| `PITOT HEAT` | In volo assorbe corrente. Il ghiaccio non è simulato |
| Tergicristallo | `FAST` 250 battute al minuto, `SLOW` la metà (stima). Chiudi con `PARK` |
| Porte `LCtrl + C` | A terra, sotto 30 nodi |
| Portellone `RAlt + C` | A terra, da fermo. Vedi il [capitolo 11](11_carico.md) |
| Ossigeno | Non simulato |
| Interruttori termici | Solo disegnati, tranne `NO. 3 INV` dietro |

## Spie

![Le spie del pilota, tutte accese per la prova](../img/04_spie.jpg){.larga}

| N. | Spia | Si accende quando |
|---|---|---|
| 1 | `WHEELS` | Sembra che stai atterrando e il carrello non è bloccato |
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

La spia `IFF` dice che i codici del modo 4 sono persi o che l’IFF è guasto: vedi il [capitolo 7](07_radio_navigazione.md#il-modo-4). `HYD PUMP` e `HYD PRESS` stanno altrove sul cruscotto: le trovi spiegate con l’idraulica.

## Che cosa è semplificato

- La batteria a terra non si scarica mai del tutto.
- Con la pompa di alimentazione guasta si accende la spia, ma il motore va avanti.
- A zero g o a rovescio, oltre 10 secondi, manca l’olio: dopo 14-17 secondi l’elica va verso la bandiera, dopo 23-27 il motore si spegne. I tempi sono stime; il limite di 10 secondi è vero.
- Un flap non può bloccarsi da un lato solo. Può staccarsi, se vai troppo veloce coi flap giù.
- I guasti lenti (turbina, freni, motorino) usano soglie nostre, segnate come stime.

## Fonti

- Funzionamento degli impianti: il codice della mod, versione 0.1.0.
- Limiti dei motori, tempi del motorino e impianto elettrico: NAVAIR 01-OV10D-1, da pag. 1-19 a 1-31, da 1-59 a 1-61, tavola FO-2.
- Coppia col caldo: NAVAIR 01-OV10D-1, fig. 11-10, pag. 11-15.
- Curve di avviamento, giri, spinta e smorzatore: prova al banco del modello di volo.
- Rallentamento da 170 a 120 nodi: volo automatico in DCS.
