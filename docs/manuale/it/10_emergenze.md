# Emergenze

![Fuoco nella gondola sinistra](../img/10_apertura.jpg){.apertura}

Le emergenze di questo capitolo possono capitare nella mod per un colpo ricevuto, per un tuo errore o per un guasto impostato nell’editor di missione.

Prima vola l’aereo, poi leggi la spia, infine muovi una leva sola: quella giusta.

> **IN BREVE**
> - `FIRE` accesa: leva di condizione su `FEATHER`, poi `FUEL EMERG SHUT OFF` dello stesso lato. Non ci sono estintori.
> - Motore fermo: potenza all’altro, pedale, bandiera, 120 nodi.
> - Un generatore basta per tutto. Se li perdi tutti e due hai circa 20 minuti di batteria (stima).
> - Carrello senza pressione: maniglia giù, sotto 120 nodi, e aspetta.
> - Per lanciarti: `LCtrl + E` tre volte.

## Che cosa vuol dire una spia

![Le spie accese per la prova. `WHEELS` è al centro del cruscotto, `HYD PRESS` sul piantone.](../img/10_spie_mappa.jpg){.larga}

| N. | Spia | Si accende quando | Che cosa fai |
|---|---|---|---|
| 1 | `FIRE` | c’è fuoco nella gondola | [Incendio](#incendio) |
| 2 | `TIT` | la turbina supera 1125 °C | Riduci la manetta |
| 3 | `TOR` | la coppia supera 3282 lb-ft | Riduci la manetta |
| 4 | `CHIP` | c’è limatura nell’olio | [Olio](#olio-e-carburante) |
| 5 | `GEN` | il generatore non è in linea | [Guasto elettrico](#guasto-elettrico) |
| 6 | `INST PWR` | manca la corrente agli strumenti | `INST PWR` su `INV NO.2` |
| 7 | `HYD PRESS` | chiedi pressione e non arriva | [Guasto idraulico](#guasto-idraulico) |
| 8 | `WHEELS` | stai per atterrare a carrello non bloccato | [Carrello](#il-carrello-non-esce) |
| 9 | `BOOST PUMP` | pompa ferma, o nessun generatore | Atterra. Nella mod il motore gira lo stesso |
| 10 | `FUEL LOW` | restano meno di 220 lb | Atterra |
| 11 | `FUEL FEED` | restano meno di 50 lb | Atterra subito |
| 12 | `AUX FUEL` | il serbatoio esterno non dà più carburante | `EXT FUEL TRANS` su `OFF` |
| 13 | `DOOR OPEN` | il portellone di carico non è chiuso | [Portellone](#portellone-aperto-in-volo) |
| – | `IFF` | l’IFF ha perso i codici del modo 4, o è guasto | Niente: [IFF](07_radio_navigazione.md#il-modo-4) |

![Le spie di notte, in DCS](../img/10_spie_notte.jpg)

> **NOTA**
> Le spie funzionano anche con la sola batteria. Quando la batteria è scarica restano buie: a quel punto una spia spenta non vuol dire che va tutto bene. Provale con `LAlt + LShift + L`; `HYD PRESS` non fa parte della prova.

## Incendio

**Lo riconosci da:** spia rossa `FIRE` e fumo dalla gondola. Sull’aereo vero, a volte, c’è anche fumo in cabina.

```checklist
Spia `FIRE` in volo
Manetta del motore in fiamme .. FLIGHT IDLE
Leva di condizione di quel motore .. FEATHER
`FUEL EMERG SHUT OFF`, stesso lato .. SHUT OFF
Motore buono .. MILITARY
Se brucia ancora, sotto 158 nodi: carrello .. GIÙ
Se non si spegne .. ABBANDONA
```

> **ATTENZIONE**
> Non ci sono estintori. Solo `FUEL EMERG SHUT OFF` chiude il carburante che alimenta il fuoco, e ha bisogno di corrente: usalo prima di spegnere la batteria.

![Che cosa succede se aspetti](../img/10_incendio_it.svg){.larga}

La leva di condizione chiude il carburante al motore. `FUEL EMERG SHUT OFF` lo chiude più a monte, così l’incendio non è più alimentato. Servono tutti e due.

Anche così il fuoco può non spegnersi. Se dopo la procedura la spia resta accesa, preparati a lanciarti: prima perdi il motore, poi l’ala.

Abbassare il carrello protegge la gomma, che altrimenti scoppia dentro la gondola in fiamme.

### Fumo in cabina e fuoco a terra

```checklist
Fuoco o fumo
## Fumo in cabina
`BLEED AIR` del lato danneggiato .. EMERG OFF
Se non cambia: altro lato .. EMERG OFF
## Fuoco a terra
Leve di condizione .. FUEL SHUT-OFF
`FUEL EMERG SHUT OFF` L e R .. SHUT OFF
`BATTERY` .. OFF
```

> **NOTA**
> La checklist del fumo è quella dell’aereo vero. La mod calcola il fumo in cabina, ma per ora non lo mostra: non lo vedi né entrare né uscire.

A terra, dopo la checklist, apri le porte con `LCtrl + C`.

## Avaria di un motore

**Lo riconosci da:** muso che scappa da una parte, giri che calano, coppia a zero.

```checklist
Subito
Motore buono .. MILITARY
Pedale e barra verso il motore buono .. DRITTO
Carrello `G` .. SU
Motore fermo in bandiera: sinistro `RAlt + End`, destro `RCtrl + End` .. FEATHER
Sopra 110 nodi: flap `LShift + F` .. UP
Accelera fino a .. 120 kt
`FUEL EMERG SHUT OFF` del motore fermo .. SHUT OFF
Carichi, se non sali `LCtrl + LShift + J` .. SGANCIA
```

> **ATTENZIONE**
> Durante la corsa di decollo: manette indietro, freni, inversione con poca forza. In aria sotto 120 nodi: muso giù, sali dritto fino a 1000 ft.

![Un motore solo: che cosa fare e a quale velocità](../img/10_un_motore_it.svg){.larga}

L’elica di un motore fermo frena molto. Un dispositivo automatico la porta subito verso la bandiera, ma non del tutto: completa tu il movimento con la leva di condizione. In due secondi l’elica è ferma.

![L’elica sinistra ferma in bandiera](../img/10_elica_ferma.jpg)

```checklist
Tutti e due fermi
Planata, tutte e due in bandiera .. 130 kt
Strada per ogni 5000 ft (stima) .. 7 nm
```

### Atterrare con un motore solo

```checklist
Atterraggio con un motore
Sottovento, almeno 1000 ft .. MIN 120 kt
Flap .. UP
Carrello, di fianco alla soglia della pista .. GIÙ
Leva di condizione del motore buono .. T.O./LAND
Finale: velocità della tabella .. TIENI
Inversione, con poca forza .. PEDALI PRONTI
# La mod perdona più dell’aereo vero: con un motore sale meglio e si controlla qualche nodo più lenta.
```

#### Velocità con un motore, KIAS

| Peso, lb | blue line, flap 0 | blue line, flap 20 | avvicinam. minimo |
|---|---|---|---|
| 10 000 | 114 | 105 | 110 |
| 11 000 | 117 | 108 | 115 |
| 12 000 | 120 | 112 | 120 |
| 13 000 | 123 | 115 | 125 |
| 14 000 | 125 | 119 | 130 |

La **blue line** è la velocità a cui si sale di più con un motore solo. Se un motore si ferma al decollo: carrello su, elica in bandiera e tieni la blue line. Con flap 20 sali meno: ritirali sopra i 110 kt e passa alla prima colonna.

Abbassa il carrello per ultimo: con carrello e flap fuori si sale poco. Una volta deciso di atterrare, non cambiare idea sotto i 300 piedi. Al banco, a 10 000 libbre, in una riattaccata iniziata a 300 piedi l’aereo ne ha persi 77.

## Riavviare in volo

Riavvia solo se il motore si è spento senza danni e senza fuoco.

```checklist
Riavviamento in volo
## A mano
Quota, sotto .. 20 000 ft
Fuoco o danni al motore .. NESSUNO
`FUEL EMERG SHUT OFF` .. NORM
Leva di condizione .. FUEL SHUT-OFF
Manetta di quel motore .. FLIGHT IDLE
Guardia `AIR START`: aperta; interruttore .. ON
Elica che gira, 10 % dei giri: leva di condizione .. NORMAL FLIGHT
Accensione: la temperatura .. SALE
Sopra il 50 %: `AIR START` .. AUTO
Spia `GEN` .. SPENTA
## Da tastiera
Motore sinistro .. `RAlt + Home`
Motore destro .. `RCtrl + Home`
```

> **ATTENZIONE**
> Mai riaccendere un motore che ha preso fuoco. Con le leve su `FEATHER` il motore non parte. Sopra 20 000 piedi non si riaccende: scendi prima.

Il modo più semplice è usare il tasto, che apre la guardia, aspetta che l’elica giri e muove la leva per te. Nelle prove al banco, a mano, la fiamma arriva dopo 2-3 secondi e in circa 16 il motore supera di nuovo il 50% dei giri.

## Guasto elettrico

**Lo riconosci da:** spie `GEN`, voltmetro sotto 28 V, sensore o TACAN spenti.

```checklist
Avarie elettriche
## Una spia `GEN`
Interruttore del generatore, tieni .. RESET
Se la spia resta accesa .. TRIP
L’altro generatore basta per tutto .. CONTINUA
## Tutte e due le spie `GEN`
Generatori L e R .. RESET
Se non tornano: `BATTERY` .. EMERG
Luci esterne, se puoi .. OFF
Atterra entro (stima) .. 20 min
## Spia `INST PWR`
`INST PWR` .. INV NO.2
Orizzonte e strumenti .. TORNANO
```

#### Senza generatori

| Perdi | Resta con `BATTERY` `EMERG` |
|---|---|
| FLIR e laser | radio UHF |
| TACAN | luci esterne |
| armi e smorzatore | strumenti (`INV NO.1`) |

Il [capitolo 4](04_sistemi.md#sistema-elettrico) spiega quali utenze alimenta ogni barra.

Abbassare la maniglia del carrello ha lo stesso effetto di `BATTERY` su `EMERG`: riaccende le utenze secondarie. Se perdi il secondo invertitore, metti `TACAN PWR` su `ALT` per riavere il TACAN.

## Guasto idraulico

**Lo riconosci da:** spia `HYD PRESS` mentre muovi carrello, flap o ruotino.

L’impianto idraulico muove solo carrello, flap e sterzo. Barra, pedali e freni funzionano sempre.

```checklist
Avaria idraulica e flap
## Spia `HYD PRESS`
Carrello: vedi la sezione seguente .. PER GRAVITÀ
Flap: metodo alternato, qui sotto .. ALT FLAPS
Sterzo del ruotino .. ASSENTE
In pista: pedali, poi freni .. FUNZIONANO
# La spia si accende solo mentre muovi carrello, flap o sterzo: è lì che manca la pressione.
## Flap con il sistema alternato
Velocità, 20 / 40 gradi .. < 158 / 130 kt
Leva dei flap .. HOLD
`ALT FLAPS` .. DOWN
Alla posizione voluta: `ALT FLAPS` .. HOLD
Tempo per 40 gradi, fino a .. 60 s
```

> **ATTENZIONE**
> In riattaccata, per ritirare i flap tieni `ALT FLAPS` su `UP`. Il carrello invece non rientra più.

## Il carrello non esce

```checklist
Carrello che non esce
## Spia `WHEELS` che lampeggia
Velocità, sotto .. 120 kt
Maniglia del carrello `G` .. DOWN
Volo livellato, aspetta che si blocchi .. TIENI 120 kt
Spia `WHEELS` spenta; tre finestrelle .. DN
Maniglia del carrello .. NON TOCCARE
# Senza pressione le gambe scendono per gravità. Sopra 120 nodi l’aria le tiene indietro e non si bloccano.
## Dopo l’uscita per gravità
Sterzo del ruotino .. ASSENTE
Dritto con pedali e freni .. PRONTI
Pista più lunga che puoi .. SCEGLI
```

Senza pressione conta soprattutto la velocità. Rallenta sotto 120 nodi, resta livellato e lascia al carrello il tempo di scendere: circa 7 secondi (stima).

> **ATTENZIONE**
> Dopo l’uscita per gravità il carrello non rientra più. In caso di riattaccata volerai con le ruote fuori.

## Olio e carburante

```checklist
Olio e carburante
## Spia `CHIP` o olio basso
Pressione dell’olio .. < 48 psi
Manetta di quel motore .. FLIGHT IDLE
Leva di condizione, prima che grippi .. FEATHER
Tempo che hai, circa (stima) .. 60 s
Poi: sezione "Avaria di un motore" .. SEGUI
## Spia `FUEL LOW`
Restano meno di .. 220 lb
A potenza continua, al mare, circa .. 12 min
Pista più vicina .. ORA
`EXT FUEL TRANS`, se hai ancora serbatoi .. ON
## Spia `FUEL FEED`
Restano meno di .. 50 lb
Atterra o abbandona con i motori accesi .. SUBITO
```

I serbatoi si richiudono da soli se il foro è piccolo, ma ci mettono un paio di minuti (stima). Se la perdita continua, l’ala più leggera sale: correggi con il trim di rollio.

## Troppi g

![Quanti g regge l’aereo secondo il peso](../img/10_carico_g_it.svg){.larga}

La struttura avvisa prima di cedere: scricchiola, poi un’ala resta storta e l’aereo tira da una parte. Ancora oltre, un’ala esterna si stacca. Se stai rollando, i margini calano di un quinto.

![Ala esterna persa](../img/10_ala_persa.jpg)

Se dopo una richiamata l’aereo tira da una parte, non caricare altri g. Rallenta e rientra con virate dolci.

## Stallo e vite

#### Velocità di stallo a 1 g, KIAS, motori al minimo (manuale vero, fig. 4-1)

| Flap e carrello | 10 000 lb | 12 000 lb | 14 000 lb |
|---|---|---|---|
| 0, su | 84 | 92 | 99 |
| 0, giù | 91 | 100 | 109 |
| 20, giù | 76 | 88 | 98 |
| 40, giù | 68 | 79 | 90 |

```checklist
Stallo e vite
## Uscita dallo stallo
Barra .. AVANTI
Manette avanti insieme .. MILITARY
Ali livellate, con i pedali .. RIPRENDI
## Uscita dalla vite
Manette .. FLIGHT IDLE
Pedale contro la rotazione .. TUTTO
Barra, poco avanti .. ALETTONI AL CENTRO
Carrello e flap .. SU
Rotazione ferma: pedali .. AL CENTRO
Richiama piano .. SOTTO 4.5 g
```

> **ATTENZIONE**
> La vite volontaria è vietata. Per tornare livellati, al banco servono fra 1500 e 1750 ft dopo tre giri e fra 3050 e 3200 dopo sei; in DCS, dopo sei giri, circa 3400. Il manuale vero dice circa 2500.

Prima dello stallo la pedaliera trema e la cellula vibra. Rilascia subito la barra: al banco, a 10 000 lb, si perdono circa 85 piedi con l’aereo pulito e circa 100 con flap 40.

## Danni in combattimento

I colpi danneggiano pezzi precisi: motori, serbatoi, cavi dei comandi, ali, coda, strumenti.

| Che cosa è colpito | Come te ne accorgi | Che cosa fai |
|---|---|---|
| Cavo di un alettone | rollio debole da una parte | virate larghe, più velocità |
| Un cavo di coda | quasi niente: ce n’è un altro | rientra |
| Tutti e due i cavi di coda | beccheggio e imbardata assenti | lanciati |
| Una deriva | muso che scivola | si vola ancora, piano con i pedali |
| Piano di coda | l’aereo non risponde | lanciati |
| Tubo di Pitot | velocità falsa o ferma | usa l’angolo d’attacco e la potenza |
| Giroscopio | orizzonte che si inclina piano, senza bandierina | fidati dell’orizzonte vero |
| Pilota ferito | comandi più pesanti | rientra |

![Una deriva persa: l’aereo vola ancora](../img/10_deriva.jpg)

![Fori e bruciature](../img/10_colpi.jpg)

![Il moncone di un’ala](../img/10_moncone.jpg)

**Prova di controllo.** Prima di atterrare con un aereo danneggiato sali, se puoi, ed estrai carrello e flap. Rallenta poco alla volta finché i comandi rispondono appena, poi aggiungi 10 nodi: è la tua velocità in finale.

A terra la riparazione di DCS rimette tutto a nuovo.

## Portellone aperto in volo

**Lo riconosci da:** spia `DOOR OPEN` e una vibrazione regolare. Se il portellone è [smontato per i lanci](11_carico.md#lancio-dei-paracadutisti) la spia è accesa lo stesso: non è un’emergenza.

```checklist
Portellone di carico aperto in volo
Velocità .. RIDUCI
Flap .. LASCIA DOVE SONO
Avvicinamento e atterraggio .. FLAP 0
Fermo, a terra: `RAlt + C` .. CHIUSO
```

I flap possono urtare il portellone. Se sei costretto ad abbassarli, quello interno sinistro può restare danneggiato (stima).

## Sganciare i carichi

`LCtrl + LShift + J` funziona solo in volo e sgancia tutti i carichi tranne gli AIM-9 e i GPU-2/A. `LCtrl + LAlt + J` tira la maniglia che libera le stazioni sotto gli sponsoni, GPU-2/A compresi. Metti prima `BOMB ARM` su `SAFE`, altrimenti le bombe possono cadere armate. Se sganci i serbatoi, resta livellato e sotto 150 nodi.

I dettagli sono nel [capitolo 8](08_armamento.md).

## Lanciarsi

```checklist
Abbandono dell’aereo
## Eiezione
Tre volte di seguito .. `LCtrl + E`
## Se hai tempo
Ali .. LIVELLATE
Muso .. IN SALITA
Velocità .. RIDUCI
Zona sotto di te .. LIBERA
`LCtrl + E` `LCtrl + E` `LCtrl + E` .. ABBANDONA
# Nella mod esce solo il pilota. Sull’aereo vero parte prima l’osservatore.
```

> **ATTENZIONE**
> Decidi presto. In picchiata o rovescio serve molta più quota: a 60° di picchiata centinaia di piedi, in volo livellato poche decine.

![La sequenza di eiezione](../img/10_lancio_it.svg){.larga}

Non aspettare l’ultimo momento: ogni secondo in picchiata ti toglie la quota che ti serve.

| Sull’aereo vero, dopo il comando | Che cosa succede |
|---|---|
| 0,4 s | Esce l’osservatore |
| 0,8 s | Esce il pilota, anche se il sedile dietro è vuoto |
| Fuori dalla cabina, sotto 10 000 ft e 200 kt | Il paracadute si apre subito |
| Fuori dalla cabina, più in alto o più veloce | Il paracadute aspetta 2 s |

Non si può saltare fuori senza il sedile, perché il paracadute è montato lì.

> **NOTA**
> Tieni premuto `LCtrl` e batti `E` tre volte in fretta. Se sei troppo lento, DCS non riconosce il comando.
>
> In DCS il lancio è stato provato da fermo sulla pista e a 1500 ft e 150 kt. Il vetro sopra la testa si rompe, il sedile parte con il suo razzo, poi il pilota si stacca e scende appeso al paracadute. Esce solo il pilota e l’osservatore resta a bordo: DCS fa lo stesso con gli altri due biposto provati, C-101 e MB-339.
>
> Nella mod mancano le spine di sicurezza, la maniglia da tirare con il mouse e il lancio del solo osservatore.

## Allenarsi

Nell’editor di missione puoi programmare 32 guasti: motori, olio, incendi, perdite, generatori, invertitori, idraulica, flap, sterzo, cavi, strumenti, radio, IFF e sensore. Scegline uno, imposta un orario e una probabilità, poi vola come al solito.

Di questi 32, in DCS ne sono stati provati due: l’incendio del motore sinistro e la perdita di carburante a sinistra. Sono stati provati anche i danni alle ali e alla coda. Tutto il resto, per ora, è stato provato solo al banco o è ancora da provare.

## Fonti

- Azioni, spie e limiti: NAVAIR 01-OV10D-1, sezione 5; pagine 1-12, 1-14, da 1-21 a 1-32, da 1-43 a 1-50, 1-62, da 4-3 a 4-8, 11-69.
- Tempi del fuoco, dei serbatoi, del grippaggio, della batteria e della caduta del carrello: stime scritte nel codice della mod.
- Effetti dei danni: voli automatici in DCS e prove al banco, mod 0.1.0. Vite e riattaccata con un motore: rifatte con la mod 0.3.0.
