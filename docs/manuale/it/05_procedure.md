# Procedure

![Parcheggiato, con le porte aperte](../img/05_apertura.jpg){.apertura}

Qui trovi le procedure nell’ordine in cui le userai, dal primo interruttore allo spegnimento. Ognuna ha una lista da seguire e, sotto, le spiegazioni.

In volo la kneeboard ne mostra un riassunto in 6 pagine: aprila con `RShift + K`. Le liste complete, da stampare, sono nel PDF A5 della cartella `Doc`.

> **IN BREVE**
> - Se hai fretta, `RShift + Home` avvia tutto da solo e, a terra, chiude anche le porte.
> - Avviamento a mano: premi `START`, al 10% dei giri porta la leva di condizione su `NORMAL FLIGHT`, poi sblocca le eliche con un colpo d’inversione.
> - Decollo e atterraggio: sempre con le leve di condizione su `T.O./LAND`.
> - Carrello sotto 158 nodi, flap 20 sotto 158, flap 40 sotto 130.
> - Inversione solo a terra, sotto 100 nodi e in `T.O./LAND`.

## Avviamento automatico

È il modo più rapido: l’aereo muove da solo leve e interruttori e avvia un motore dopo l’altro.

```checklist
Avviamento automatico
## Avvia
Tutti e due i motori .. `RShift + Home`
Solo il sinistro .. `RAlt + Home`
Solo il destro .. `RCtrl + Home`
# Fa da solo: batteria, motori, invertitore, blocchi delle eliche, travasi, smorzatore d’imbardata, radar altimetro, luci esterne. Aspetta il messaggio di fine avviamento.
## Restano a te
Giri dei due motori .. 65 %
Spie `GEN`, `INST PWR`, `BOOST PUMP` .. SPENTE
Porte `LCtrl + C` .. CHIUSE
UHF e `TACAN` .. T/R
`FLIR MODE`, se serve `RCtrl + F` .. STBY
AN/ALE-39 `LShift + Insert` .. PWR
`MODE SEL`: `CHF` e `FLR` .. S
Mirino, luminosità `RAlt + I` .. REGOLATA
Trim di beccheggio, a picchiare .. ½
## Ferma, a terra o in volo
Tutti e due i motori .. `RShift + End`
Sinistro / destro .. `RAlt + End` / `RCtrl + End`
```

1. Premi `RShift + Home` una volta.
2. Leggi i messaggi: `Starting engine No. 1`, poi `No. 2`.
3. Aspetta `Engine start complete`.
4. Completa le voci che la lista lascia a te.

Prima del secondo motore la sequenza aspetta che la batteria si riprenda. Se un motore non arriva al 10% dei giri entro 15 secondi, o al 52% nel minuto dopo, la sequenza si interrompe e chiude il carburante. Per fermarla tu, premi `RShift + End`.

> **NOTA**
> Se hai un asse per le leve di condizione, è l’asse a comandare appena la leva lascia `FUEL SHUT-OFF`, cioè al 10% dei giri. Tienilo su `NORMAL FLIGHT`.

## Avviamento a freddo

L’avviamento si fa in tre passi: controlli, primo motore, secondo motore. Le prime volte tieni le liste davanti; dopo un po’ le farai a memoria.

![Come si muovono giri e temperatura in un avviamento riuscito](../img/05_avviamento_it.svg){.larga}

> **NOTA**
> L’avviamento, a mano e automatico, è stato provato al banco. In DCS sono stati provati solo lo spegnimento e la riaccensione di un motore con i tasti, a terra. Se qualcosa non corrisponde a quello che leggi qui, segnalalo.

### Prima di dare corrente

```checklist
A freddo 1: prima di dare corrente
Porte, quattro maniglie `LCtrl + C` .. CHIUSE
Freno di parcheggio .. TIRATO
Manette .. GROUND IDLE
Leve di condizione .. FUEL SHUT-OFF
Leva dei flap .. UP
`TRIM SELECT` .. NORM
`AIR START` L e R, guardie chiuse .. AUTO
`FUEL EMERG SHUT OFF` L e R .. NORM
`EXT FUEL TRANS`, tre interruttori .. OFF
`GAGE SEL` .. INT
`MSTR ARM` e `LASER ENABLE` .. OFF
`FLR CMD` .. OPERATOR
`INST PWR` .. OFF
# A freddo la mod ti consegna l’aereo già così, con le porte aperte. Questa pagina serve a controllare.
```

> **NOTA**
> Sposta la leva di condizione solo quando l’elica gira, mai prima. È una regola dell’aereo vero: nella mod partire con la leva già su `NORMAL FLIGHT` non fa danni.

### Primo motore

```checklist
A freddo 2: primo motore
`BATTERY` .. ON
`TEST`: prima `FIRE DET`, poi `WARN LTS` .. SPIE ACCESE
`START`, un colpo solo .. START
Al 10 % dei giri: leva di condizione .. NORMAL FLIGHT
Accensione entro 15 s: EGT .. SALE
Picco della EGT, per 1 s .. MAX 815 °C
Al 50 %: spia `START IGN ON` .. SPENTA
Minimo a terra .. 65 %
`INST PWR` .. INV NO.1
Spie `BOOST PUMP`, `INST PWR` e `GEN` di quel motore .. SPENTE
# Fra un tentativo e l’altro aspetta 1, 2, poi 10 minuti. Dopo il quarto, 60.
```

> **ATTENZIONE**
> Se il motore non si accende entro 15 s, o i giri si fermano sotto il 50 %: leva di condizione su `FUEL SHUT-OFF`, poi `START` su `ABORT`.

![Quattro momenti da riconoscere sugli strumenti dei motori. Nel tondo in alto a destra, il voltmetro](../img/05_strumenti_it.jpg){.larga}

| N. | Momento | Giri | Temperatura | Voltmetro | Spie accese |
|---|---|---|---|---|---|
| 1 | `BATTERY` su `ON` | 0% | 15 °C | 24 V | `L GEN`, `R GEN`, `BOOST PUMP`, `INST PWR`, `L MTV FUEL`, `R MTV FUEL` |
| 2 | Il motorino gira | dal 10 al 50% | fino a 700 °C | 0 V | `START IGN ON`, `BOOST PUMP`, `L MTV FUEL`, `R MTV FUEL` |
| 3 | Il primo motore passa il 50% | 52% | circa 650 °C, poi sale di 200 con `INST PWR` | 28 V | `R GEN`, `INST PWR`, `R MTV FUEL` |
| 4 | Tutti e due al minimo | 65% | circa 650 °C | 28 V | nessuna |

#### Che cosa vedi, e perché

- **Appena premi `START`** il voltmetro va a zero e alcune spie si spengono. È normale: allo spunto il motorino assorbe tutta la batteria.
- **Al 10%** la spia `START IGN ON` si accende. Sposta ora la leva di condizione, che apre il carburante.
- **Dopo l’accensione** la temperatura sale fino a circa 700 °C e poi scende.
- **Al 50%** il motorino si stacca, il generatore entra in linea e il voltmetro va a 28 V.
- **Quando metti `INST PWR` su `INV NO.1`** la temperatura indicata sale di colpo di circa 200 °C. Non è un guasto: senza corrente alternata lo strumento legge lo scarico, con la corrente legge la turbina.

> **SUGGERIMENTO**
> Se dimentichi la leva di condizione, i giri si fermano intorno al 20%. Se il motore non si accende entro 15 secondi, interrompi e ricomincia.

### Secondo motore

```checklist
A freddo 3: secondo motore
## Secondo motore
`AM SEL` sul motore acceso .. NO.1 / NO.2
Amperometro .. < 100 A
`START`, un colpo solo .. START
Al 10 % dei giri: leva di condizione .. NORMAL FLIGHT
Minimo; spie `GEN` .. 65 %; SPENTE
Manette poco avanti, poi inversione `LAlt + R` per un attimo .. ELICHE LIBERE
## Accendi il resto
UHF e `TACAN` .. T/R
Radar altimetro, scalda in 3 min .. ON
`FLIR MODE`, raffredda in 8 min `RCtrl + F` .. STBY
`ANTI COLLISION` `LCtrl + L` .. ON
`EXT LTS MASTER`, tasto `L` .. EXT LTS
Altimetro .. REGOLATO
```

> **ATTENZIONE**
> Senza il colpo d’inversione le eliche restano sui blocchi e l’aereo non si muove. Se dai manetta lo stesso, compare il messaggio "on the start locks".

![La prova delle spie: rosse e ambra tutte accese](../img/05_spie.jpg)

![I blocchi di avviamento: l'elica sinistra vista da sopra, con una pala di punta e il muso a destra. 1: sul blocco, pale piatte, nessuna spinta. 2: un attimo d'inversione. 3: libera, l'elica tira](../img/05_blocchi.jpg){.larga}

A motore spento due blocchi tengono le pale quasi piatte, così all’avviamento l’elica gira con poco sforzo. A motori accesi le pale vanno liberate: porta le manette a circa un quarto della corsa, tieni premuto `LAlt + R` per un attimo e lascia.

L’avviamento automatico lo fa da solo; dopo quello a mano devi pensarci tu. Se te ne dimentichi, il messaggio arriva solo quando porti le manette oltre un quarto della corsa.

## Rullaggio

```checklist
Rullaggio
## Prima di muovere
Porte `LCtrl + C` .. CHIUSE
Barra e pedali .. LIBERI
Flap: giù `F`, poi su `LShift + F` .. PROVATI
Leve di condizione .. NORMAL FLIGHT
Premi i freni `W`: la maniglia `PARK` .. RIENTRA
## In movimento
Freni, un tocco .. PROVATI
Sterzo, con i pedali .. PROVATO
Per rallentare: inversione `LAlt + R` .. PREFERITA
Inversione da fermo .. MAX 1 min
# Lo sterzo segue i pedali fino a circa 25 nodi; sopra, il ruotino è libero e torna ai pedali sotto 20. Dopo `LShift + S` lo sterzo funziona solo mentre tieni premuto `S`, come sull’aereo vero.
```

Con le leve su `NORMAL FLIGHT` i giri sono bassi e l’aereo è docile. Se accelera troppo non tenere premuti i freni, che da caldi frenano meno: usa un po’ d’inversione.

![Al parcheggio, con le eliche in moto](../img/05_parcheggio.jpg)

> **SUGGERIMENTO**
> Per girare stretto usa insieme pedale tutto a fondo, freno interno e più potenza sul motore esterno.

## Decollo normale

```checklist
Prima del decollo
Porte e `DOOR OPEN` .. CHIUSE; SPENTA
Serbatoio `FEED`, pieno .. 248 lb
Flap `F` .. UP / 20
Trim di rollio e imbardata .. NEUTRO
Trim di beccheggio, a picchiare .. ½
`EXT FUEL TRANS` .. OFF
`MSTR ARM` e `LASER ENABLE` .. OFF
Torretta, se il FLIR è acceso: `FLIR MODE` .. FWD
Leve di condizione `LAlt + P` .. T.O./LAND
Giri .. 94-96 %
Spie rosse e ambra .. SPENTE
```

> **ATTENZIONE**
> In `T.O./LAND` i giri restano alti e la potenza arriva subito. Decolla e atterra sempre così.

```checklist
Decollo normale
Manette avanti: giri .. 101 %
TIT / coppia, entro .. 1108 °C / 3282
A 5 nodi meno della velocità di decollo .. TIRA
Salita positiva: carrello `G` .. SU
Sopra 110 nodi: flap `LShift + F` .. UP
Carrello e flap dentro prima di .. 158 kt
# 3282 è il limite, non il valore da aspettarsi: a 15 °C al mare la coppia piena è 2525.
# Vento al traverso: 20 nodi al massimo.
```

#### Velocità di decollo, KIAS

| Peso, lb | flap 0 | flap 20 |
|---|---|---|
| 10 000 | 95 | 80 |
| 11 000 | 99 | 85 |
| 12 000 | 104 | 91 |
| 13 000 | 108 | 98 |
| 14 000 | 113 | 106 |

Le eliche girano in versi opposti: con i due motori alla pari l’aereo corre dritto. In una prova in DCS, con 11 000 libbre e flap 20, l’aereo si è staccato a 85 nodi dopo 837 piedi ed è arrivato a 50 piedi di quota a 1461 piedi dall’inizio della corsa.

![Appena staccato, con il carrello ancora fuori](../img/05_stacco.jpg)

> **ATTENZIONE**
> Se un motore si ferma mentre le ruote sono a terra, togli potenza a tutti e due e frena. Se sei già in aria vai al [capitolo 10](10_emergenze.md#avaria-di-un-motore).

## Decollo corto

```checklist
Decollo corto
Flap `F` .. 20
Trim di beccheggio, a picchiare .. 1
Leve di condizione .. T.O./LAND
Freni `W` .. PREMUTI
Manette avanti: giri .. 101 %
Freni .. LASCIA
A 10 nodi meno della velocità STOL: muso .. 20° SU
Carrello su, poi flap sopra .. 110 kt
# Massima prestazione: barra tutta indietro 5 nodi prima. Se un motore si ferma a queste velocità, l’aereo non sale e tende a rovesciarsi.
```

#### Velocità con flap 20, KIAS

| Peso, lb | STOL | massima prestaz. |
|---|---|---|
| 10 000 | 76 | 68 |
| 11 000 | 82 | 72 |
| 12 000 | 88 | 75 |
| 13 000 | 94 | 78 |
| 14 000 | 100 | 82 |

> **ATTENZIONE**
> A piena potenza, sotto 13 500 lb, i freni possono non tenere l’aereo fermo.

![Decollo normale e decollo corto a confronto, dalle prove al banco](../img/05_decollo_it.svg){.larga}

Il guadagno viene dal flusso delle eliche sull’ala: più potenza, più portanza. Per questo i motori vanno portati al massimo prima di lasciare i freni.

In cambio il margine si riduce: sotto la velocità minima con un motore, un’avaria non si recupera. Usa il decollo corto solo quando la pista lo richiede.

## Salita e crociera

```checklist
Dopo il decollo e salita
Carrello e flap .. UP
Trim .. REGOLATO
`YAW DAMPER` `Y` .. ON
`EXT FUEL TRANS`, se hai serbatoi .. ON
Sopra 1000 ft dal suolo: leve di condizione `LAlt + P` .. NORMAL FLIGHT
Potenza militare .. MAX 30 min
Poi potenza continua: TIT / coppia .. 1034 °C / 2625
# Con un motore solo sali a 114-125 nodi secondo il peso: vedi il capitolo 10.
```

#### Velocità di salita, KIAS

| Quota, ft | militare | continua |
|---|---|---|
| mare | 144 | 135 |
| 5 000 | 139 | 133 |
| 10 000 | 133 | 131 |
| 15 000 | 129 | 128 |
| 20 000 | 126 | 126 |

```checklist
Crociera e carburante
Carburante: `GAGE SEL` su `FEED`, `CTR EXT`, poi .. INT
Spia `AUX FUEL` accesa a serbatoio esterno vuoto: `EXT FUEL TRANS` .. OFF
Pressione dell’olio .. 90-120 psi
Bussola: `COMPASS` .. SLAVED
# La spia `AUX FUEL` si accende anche a serbatoi interni pieni: il travaso aspetta che si faccia posto.
```

#### Velocità, con 10 000 lb

|   | mare | 10 000 ft |
|---|---|---|
| Più strada (KCAS) | 160 | 153 |
| Più tempo (KCAS) | 110 | 110 |
| Consumo militare, lb/h | 1218 | 934 |
| Consumo continuo, lb/h | 1033 | 788 |

`NORMAL FLIGHT` abbassa i giri quando riduci la potenza: l’aereo fa meno rumore, consuma meno e le eliche frenano meno. Se devi rallentare in fretta torna a `T.O./LAND`: in DCS, con le manette indietro, per passare da 170 a 120 nodi sono serviti 23 secondi invece di 42.

Le tabelle complete di autonomia sono nel [capitolo 6](06_volo.md#crociera).

## Discesa e avvicinamento

```checklist
Avvicinamento e circuito
`MSTR ARM` `M`, `LASER ENABLE`, AN/ALE-39 .. OFF
`EXT FUEL TRANS` .. OFF
Torretta, se il FLIR è acceso: `FLIR MODE` .. FWD
Leve di condizione `LAlt + P` .. T.O./LAND
Sotto 158 nodi: carrello `G` .. GIÙ
Flap 20 sotto 158, 40 sotto 130 nodi .. 20 / 40
Spia `WHEELS` .. SPENTA
Freni, maniglia `PARK` .. DENTRO
```

![Il circuito, con velocità e configurazione in ogni punto](../img/05_circuito_it.svg){.larga}

Le quote e la velocità in base del disegno sono valori comodi scelti per la mod (stima). Le velocità in finale vengono dalle tabelle qui sotto. I 120 nodi in sottovento sono quelli che il manuale vero dà per i touch-and-go.

![Carrello e flap fuori](../img/05_configura.jpg)

La spia `WHEELS` lampeggia se le ruote non sono bloccate giù, una leva di condizione è su `T.O./LAND` e hai le manette sotto metà corsa o i flap a 30° o più. Se la vedi, non continuare. Con le leve su `NORMAL FLIGHT` non avvisa: guarda sempre le tre finestrelle del carrello.

> **NOTA**
> Abbassa prima il carrello, poi gli ultimi 20 gradi di flap. Sull’aereo vero il carrello non si muove con i flap a 40; nella mod, se lo fai, non si rompe niente.

## Atterraggio normale

```checklist
Atterraggio normale
Discesa al contatto .. MAX 600 ft/min
Ruotino a terra .. GIÙ
Sotto 100 nodi: inversione `LAlt + R` .. PIENA
Sopra 37,8 °C di aria esterna, aspetta .. 75 kt
Freni, a 13 000 lb sotto .. 60 kt
Fuori pista: flap `LShift + F` .. UP
Leve di condizione `LAlt + P` .. NORMAL FLIGHT
```

#### Velocità di avvicinamento, KIAS

| Peso, lb | flap 0 | flap 20 |
|---|---|---|
| 10 000 | 107 | 87 |
| 11 000 | 111 | 94 |
| 12 000 | 117 | 101 |
| 13 000 | 121 | 108 |
| 14 000 | 126 | 115 |

> **ATTENZIONE**
> Mai inversione in `NORMAL FLIGHT` a velocità di atterraggio: i giri crollano, la TIT sale e il motore si può spegnere.

![A sinistra dello schermo del FLIR, in alto: 1, l'indicatore d'avvicinamento, qui su "giusto". Sul cruscotto: 2, l'angolo d'attacco in unità, qui 15](../img/05_angolo.jpg)

L’indicatore ti dice se sei lento o veloce a qualunque peso, senza guardare l’anemometro. Si accende in volo, con il carrello bloccato giù. Se vedi il cerchio al centro, tieni così.

| Acceso | Angolo (stima) | Che cosa fai |
|---|---|---|
| `V` in alto | oltre 16: lento | Abbassa il muso |
| cerchio | da 14 a 16 | Tieni così |
| `V` rovesciata in basso | sotto 14: veloce | Alza il muso |

![In finale](../img/05_finale.jpg)

![La corsa con l’inversione](../img/05_corsa.jpg)

Non serve cercare il contatto morbido: il carrello è fatto per piste corte e dissestate. Mantieni l’assetto, lascia che l’aereo si posi, poi abbassa il muso.

**Con vento al traverso** usa flap 20 e la velocità più alta della tabella. Tieni l’ala sopravvento un po’ bassa e il muso in asse con il pedale. In DCS, con 15 nodi al traverso, sono bastati circa 6 decimi di pedale e 4 decimi di barra.

![Vento al traverso: ala bassa e pedale contrario](../img/05_traverso.jpg)

## Atterraggio corto

```checklist
Atterraggio corto
Peso .. MAX 13 000 lb
Leve di condizione .. T.O./LAND
Sotto 130 nodi: flap .. 40
Velocità della tabella .. TIENI
Discesa: si regola con .. MANETTE
Al contatto: manette .. GROUND IDLE
Ruotino giù, poi inversione `LAlt + R` .. PIENA
Freni sotto 60 nodi .. PREMI
# Con un motore solo non usare queste velocità: l’aereo non tiene la quota.
```

#### Velocità STOL, KIAS

| Peso, lb | flap 20 | flap 40 |
|---|---|---|
| 10 000 | 80 | 74 |
| 11 000 | 84 | 78 |
| 12 000 | 88 | 82 |
| 13 000 | 92 | 86 |

> **ATTENZIONE**
> Il flusso delle eliche sostiene l’aereo. Se togli potenza di colpo vicino a terra, l’aereo cade: riducila poco alla volta.

![Quanta pista serve, dalle prove in DCS](../img/05_corsa_atterraggio_it.svg){.larga}

In finale la potenza regola la discesa e il muso regola la velocità. I ruoli sembrano invertiti, ma a questa velocità funziona così.

Al contatto non inserire subito l’inversione: prima porta a terra il ruotino, poi dai inversione piena. Tieni l’aereo dritto con i pedali e, se non bastano, con il freno di un solo lato: sopra i 20 nodi il ruotino è libero.

## Riattaccata

```checklist
Riattaccata
Manette avanti .. MILITARY
Assetto, ferma la discesa .. MUSO SU
Salita positiva: carrello `G` .. SU
Se erano a 40: flap `LShift + F` .. 20
Sopra 110 nodi: flap `LShift + F` .. UP
Trim .. REGOLATO
Per rifare il circuito, sottovento a .. 120 kt
```

> **ATTENZIONE**
> Leve di condizione sempre in `T.O./LAND` fino a 1000 ft dal suolo.

Decidi presto e muovi le manette senza strappi. Con flap 40 l’aereo sale ma accelera poco: ritira i flap uno scatto alla volta.

## Spegnimento

```checklist
Spegnimento
Freni `W` premuti, maniglia `RCtrl + B` .. TIRATA
Flap .. UP
`FLIR MODE`, laser, AN/ALE-39 .. OFF
UHF e `TACAN` .. OFF
Leve di condizione .. FUEL SHUT-OFF
Subito manette, fino a eliche ferme .. FULL REVERSE
Poi manette .. GROUND IDLE
Luci esterne .. OFF
`INST PWR` .. OFF
`BATTERY` .. OFF
Porte `LCtrl + C` .. APERTE
# Il tasto `RShift + End` fa da solo leve e inversione.
```

> **ATTENZIONE**
> A terra non fermare i motori con `FEATHER`: l’elica resta in bandiera e il prossimo avviamento a mano si blocca al 45 %. Succede lo stesso se salti l’inversione. Per rimediare usa l’avviamento automatico, che toglie la bandiera da solo.

L’inversione durante lo spegnimento non serve a frenare: riporta le pale sui blocchi, pronte per l’avviamento successivo.

## Notte

```checklist
Volo di notte
## Prima del decollo
Prova spie `WARN LTS` `LAlt + LShift + L` .. ACCESE
Luci interne `LCtrl + LAlt + L` .. 35-70 %
`FLOOD` .. DIM
Luce della bussola, `STBY COMPASS` .. ON
Schermo del FLIR, `BRT` .. BASSO
Mirino `RCtrl + I` .. BASSO
`INDEXER` .. DIM
## Luci esterne
`EXT LTS MASTER`, tasto `L` .. EXT LTS
`WING` e `TAIL` `LShift + L` .. BRT
`ANTI COLLISION` `LCtrl + L` .. ON
`FORM`, in formazione `LCtrl + LShift + L` .. DIM
Faro, per decollo e atterraggio, tasto `L` .. EXT LTS & LDG LTS
Zona di combattimento: `EXT LTS MASTER` .. OFF
# Con `BRT` al minimo lo schermo del FLIR diventa quasi nero. Il tasto `L` gira fra spento, luci, luci e faro.
```

![Il pannello delle luci interne, sulla console destra, e la manopola dello schermo del FLIR](../img/05_luci_notte.jpg){.larga}

| N. | Comando | Che cosa accende |
|---|---|---|
| 1 | `FLT INSTR` | Gli strumenti di volo. |
| 2 | `INSTRUMENTS` | Gli altri strumenti. Accesa, attenua le spie ambra e verdi. |
| 3 | `CONSOLES` | I pannelli laterali. Regola anche i fari rossi. |
| 4 | `FLOOD` | I fari rossi sul pannello: `BRT`, `OFF`, `DIM`. |
| 5 | `HIGH INTENSITY` | La luce bianca forte. |
| 6 | `STBY COMPASS` | La bussola di riserva. |
| 7 | `INDEXER` | Luminosità dell'indicatore d'avvicinamento: `MDM`, `DIM`. |
| 8 | `BRT` | Lo schermo del FLIR. Al minimo è quasi nero. |

![Luce rossa piena](../img/05_notte.jpg)

![Luce bianca di `HIGH INTENSITY`](../img/05_notte_forte.jpg)

La luce rossa conserva l’adattamento degli occhi al buio. Quella bianca serve se un lampo ti ha abbagliato, o per leggere una carta.

`LCtrl + LAlt + L` muove insieme le prime tre manopole: spente, 35%, 70%, piene. Con le luci degli strumenti accese le spie ambra e verdi si abbassano; le rosse no.

> **NOTA**
> In DCS le luci sono state provate di notte, in volo. Decollo e atterraggio notturni con il solo faro non sono ancora stati provati.

## Pioggia

```checklist
Pioggia
## Quando comincia a piovere
Velocità con il tergicristallo, sotto .. 200 kt
`WIPER` .. ON
`WIPER`, velocità .. SLOW / FAST
`PITOT HEAT` .. ON
Luci esterne, tasto `L` .. EXT LTS
## Quando smette
`WIPER`, finché la racchetta è a posto .. PARK
Poi `WIPER` .. OFF
`PITOT HEAT` .. OFF
# Nella mod il ghiaccio non c’è: `PITOT HEAT` assorbe solo corrente. Gli interruttori del tergicristallo non hanno un tasto di serie.
```

> **NOTA**
> Sull’aereo vero il tergicristallo non si usa sul vetro asciutto né oltre 200 nodi. Nella mod non si rovina niente, ma conviene prendere l’abitudine giusta.

![La racchetta pulisce solo il pannello centrale. A: a riposo, a destra del pilota. B: l'altro capo della corsa. Accanto, i due interruttori](../img/05_tergicristallo.jpg){.larga}

| N. | Interruttore | Posizione | Che cosa fa |
|---|---|---|---|
| 1 | `WIPER` | `ON` | Va avanti e indietro. |
| 1 | `WIPER` | `OFF` | Si ferma dov'è. |
| 1 | `WIPER` | `PARK` | Finisce la corsa e si ferma a destra. |
| 2 | Velocità | `FAST` | 250 battute al minuto. |
| 2 | Velocità | `SLOW` | 125 battute al minuto (stima). |

![Nuvole basse e pioggia](../img/05_pioggia.jpg)

![Il pannello centrale con la racchetta in movimento](../img/05_pioggia_cabina.jpg)

Quando smette di piovere usa sempre `PARK`, poi `OFF`.

Le gocce sul vetro dipendono dalle opzioni grafiche di DCS. Su quest’aereo non sono ancora state verificate.

## Fonti

- Procedure, limiti e velocità: NAVAIR 01-OV10D-1, pagine da 1-19 a 1-64, da 3-6 a 3-17, 4-2; figure da 11-6 a 11-9 e da 11-56 a 11-59.
- Tempi e valori dell’avviamento: prova al banco del modello di volo della mod.
- Corse, velocità di stacco e di contatto: voli automatici in DCS con la mod 0.3.0.
