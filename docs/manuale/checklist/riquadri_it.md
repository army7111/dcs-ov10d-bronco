<!-- Generato da tools/make_kneeboard.py: non si corregge a mano, si corregge la fonte .yaml -->

<!-- freddo_prima -->
## A freddo 1: prima di dare corrente

```checklist
Posto di pilotaggio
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
```

> **ATTENZIONE**
> Mai avviare con la leva di condizione già su `NORMAL FLIGHT`: si sposta solo quando l'elica gira.

> **NOTA**
> A freddo la mod ti consegna l'aereo già così, con le porte aperte. Questa pagina serve a controllare.

<!-- NAVAIR 01-OV10D-1, 3-6 -->

<!-- freddo_primo -->
## A freddo 2: primo motore

```checklist
Un motore alla volta
`BATTERY` .. ON
`TEST`: prima `FIRE DET`, poi `WARN LTS` .. SPIE ACCESE
`START`, un colpo solo .. START
Al 10 % dei giri: leva di condizione .. NORMAL FLIGHT
Accensione entro 15 s: EGT .. SALE
Picco della EGT, per 1 s .. MAX 815 °C
Al 50 %: spia `START IGN ON` .. SPENTA
Minimo a terra .. 65 %
`INST PWR` .. INV NO.1
Spie `BOOST PUMP`, `GEN`, `INST PWR` .. SPENTE
```

> **ATTENZIONE**
> Non si accende entro 15 s, o i giri si fermano sotto il 50 %: leva di condizione `FUEL SHUT-OFF`, poi `START` su `ABORT`.

> **NOTA**
> Fra un tentativo e l'altro aspetta 1, 2, poi 10 minuti. Dopo il quarto, 60.

<!-- NAVAIR 01-OV10D-1, 1-19, 1-59, 3-8 -->

<!-- freddo_secondo -->
## A freddo 3: secondo motore

```checklist
Secondo motore
`AM SEL` sul motore acceso .. NO.1 / NO.2
Amperometro .. < 100 A
`START`, un colpo solo .. START
Al 10 % dei giri: leva di condizione .. NORMAL FLIGHT
Minimo; spie `GEN` .. 65 %; SPENTE
Manette poco avanti, poi inversione `LAlt + R` per un attimo .. ELICHE LIBERE
```

> **ATTENZIONE**
> Senza il colpo d'inversione le eliche restano sui blocchi e l'aereo non si muove. Lo ricorda il messaggio "on the start locks".

```checklist
Accendi il resto
UHF e `TACAN` .. T/R
Radar altimetro, scalda in 3 min .. ON
`FLIR MODE`, raffredda in 8 min `RCtrl + F` .. STBY
`ANTI COLLISION` `LCtrl + L` .. ON
`EXT LTS MASTER` `L` .. EXT LTS
Altimetro .. REGOLATO
```

<!-- NAVAIR 01-OV10D-1, 1-19, 3-8 -->

<!-- automatico -->
## Avviamento automatico

```checklist
Avvia
Tutti e due i motori .. RShift + Home
Solo il sinistro .. RAlt + Home
Solo il destro .. RCtrl + Home
```

> **NOTA**
> Fa da solo: batteria, motori, invertitore, blocchi delle eliche, travasi, smorzatore d'imbardata, radar altimetro, luci esterne. Aspetta il messaggio di fine avviamento.

```checklist
Restano a te
Giri dei due motori .. 65 %
Spie `GEN`, `INST PWR`, `BOOST PUMP` .. SPENTE
Porte `LCtrl + C` .. CHIUSE
UHF e `TACAN` .. T/R
`FLIR MODE`, se serve `RCtrl + F` .. STBY
AN/ALE-39 `LShift + Insert` .. PWR
`MODE SEL`: `CHF` e `FLR` .. S
Mirino, luminosità `RAlt + I` .. REGOLATA
Trim di beccheggio, a picchiare .. ½
```

```checklist
Ferma, a terra o in volo
Tutti e due i motori .. RShift + End
Sinistro / destro .. RAlt + End, RCtrl + End
```

<!-- rullaggio -->
## Rullaggio

```checklist
Prima di muovere
Porte `LCtrl + C` .. CHIUSE
Barra e pedali .. LIBERI
Flap: giù `F`, poi su `LShift + F` .. PROVATI
Leve di condizione .. NORMAL FLIGHT
Premi i freni `W`: la maniglia `PARK` .. RIENTRA
```

```checklist
In movimento
Freni, un tocco .. PROVATI
Sterzo, con i pedali .. PROVATO
Per rallentare: inversione `LAlt + R` .. PREFERITA
Inversione da fermo .. MAX 1 min
```

> **NOTA**
> Lo sterzo segue i pedali fino a circa 25 nodi; sopra, il ruotino è libero e torna ai pedali sotto 20. Dopo `LShift + S` lo sterzo funziona solo mentre tieni premuto `S`, come sull'aereo vero.

<!-- NAVAIR 01-OV10D-1, 1-62, 3-11 -->

<!-- prima_decollo -->
## Prima del decollo

```checklist
Allineato in pista
Porte e `DOOR OPEN` .. CHIUSE; SPENTA
Serbatoio `FEED`, pieno .. 248 lb
Flap `F` .. UP / 20
Trim di rollio e imbardata .. NEUTRO
Trim di beccheggio, a picchiare .. ½
`EXT FUEL TRANS` .. OFF
`MSTR ARM` e `LASER ENABLE` .. OFF
Torretta, se il FLIR è acceso: `FLIR MODE` .. FWD
Leve di condizione `LAlt + P` .. T.O./LAND
Giri .. 94-96 %
Spie rosse e ambra .. SPENTE
```

> **ATTENZIONE**
> In `T.O./LAND` i giri restano alti e la potenza arriva subito. Decolla e atterra sempre così.

<!-- NAVAIR 01-OV10D-1, 1-19, 1-21, 3-11, 4-2 -->

<!-- decollo -->
## Decollo normale

```checklist
Corsa e stacco
Manette avanti: giri .. 101 %
TIT / coppia, entro .. 1108 °C / 3282
A 5 nodi meno della velocità di decollo .. TIRA
Salita positiva: carrello `G` .. SU
Sopra 110 nodi: flap `LShift + F` .. UP
Carrello e flap dentro prima di .. 158 kt
```

**Velocità di decollo, KIAS**

| Peso, lb | flap 0 | flap 20 |
|---|---|---|
| 10 000 | 95 | 80 |
| 11 000 | 99 | 85 |
| 12 000 | 104 | 91 |
| 13 000 | 108 | 98 |
| 14 000 | 113 | 106 |

> **NOTA**
> 3282 è il limite, non il valore da aspettarsi: a 15 °C al mare la coppia piena è 2525.

> **NOTA**
> Vento al traverso: 20 nodi al massimo.

<!-- NAVAIR 01-OV10D-1, 1-59, 1-62, 3-12, fig. 11-6, 11-7 -->

<!-- decollo_corto -->
## Decollo corto

```checklist
Pista corta (STOL)
Flap `F` .. 20
Trim di beccheggio, a picchiare .. 1
Leve di condizione .. T.O./LAND
Freni `W` .. PREMUTI
Manette avanti: giri .. 101 %
Freni .. LASCIA
A 10 nodi meno della velocità STOL: muso .. 20° SU
Carrello su, poi flap sopra .. 110 kt
```

**Velocità con flap 20, KIAS**

| Peso, lb | STOL | massima prestaz. |
|---|---|---|
| 10 000 | 76 | 68 |
| 11 000 | 82 | 72 |
| 12 000 | 88 | 75 |
| 13 000 | 94 | 78 |
| 14 000 | 100 | 82 |

> **ATTENZIONE**
> A piena potenza, sotto 13 500 lb, i freni possono non tenere l'aereo fermo.

> **NOTA**
> Massima prestazione: barra tutta indietro 5 nodi prima. Se un motore si ferma a queste velocità, l'aereo non sale e tende a rovesciarsi.

<!-- NAVAIR 01-OV10D-1, 3-16, 3-17, 4-2, fig. 11-8, 11-9 -->

<!-- salita -->
## Dopo il decollo e salita

```checklist
Dopo il decollo
Carrello e flap .. UP
Trim .. REGOLATO
`YAW DAMPER` `Y` .. ON
`EXT FUEL TRANS`, se hai serbatoi .. ON
Sopra 1000 ft dal suolo: leve di condizione `LAlt + P` .. NORMAL FLIGHT
Potenza militare .. MAX 30 min
Poi potenza continua: TIT / coppia .. 1034 °C / 2625
```

**Velocità di salita, KIAS**

| Quota, ft | militare | continua |
|---|---|---|
| mare | 144 | 135 |
| 5000 | 139 | 133 |
| 10 000 | 133 | 131 |
| 15 000 | 129 | 128 |
| 20 000 | 126 | 126 |

> **NOTA**
> Con un motore solo sali a 114-125 nodi secondo il peso: vedi la pagina "Un motore solo".

<!-- NAVAIR 01-OV10D-1, 1-61, 3-12, 3-14, sez. XI parte 3 -->

<!-- crociera -->
## Crociera e carburante

**Velocità, con 10 000 lb**

|  | mare | 10 000 ft |
|---|---|---|
| Più strada (KCAS) | 160 | 153 |
| Più tempo (KCAS) | 110 | 110 |
| Consumo militare, lb/h | 1218 | 934 |
| Consumo continuo, lb/h | 1033 | 788 |

```checklist
Ogni quarto d'ora
Carburante: `GAGE SEL` su `FEED`, `CTR EXT`, poi .. INT
Spia `AUX FUEL` accesa a serbatoio esterno vuoto: `EXT FUEL TRANS` .. OFF
Pressione dell'olio .. 90-120 psi
Bussola: `COMPASS` .. SLAVED
```

> **NOTA**
> La spia `AUX FUEL` si accende anche a serbatoi interni pieni: il travaso aspetta che si faccia posto.

<!-- NAVAIR 01-OV10D-1, 1-20, fig. 11-32, 11-33, 11-47; soglie delle spie dal codice -->

<!-- circuito -->
## Avvicinamento e circuito

```checklist
Prima dell'atterraggio
`MSTR ARM` `M`, `LASER ENABLE`, AN/ALE-39 .. OFF
`EXT FUEL TRANS` .. OFF
Torretta, se il FLIR è acceso: `FLIR MODE` .. FWD
Leve di condizione `LAlt + P` .. T.O./LAND
Sotto 158 nodi: carrello `G` .. GIÙ
Flap 20 sotto 158, 40 sotto 130 nodi .. 20 / 40
Spia `WHEELS` .. SPENTA
Freni, maniglia `PARK` .. DENTRO
```

<!-- NAVAIR 01-OV10D-1, 1-62, 3-13, 3-14, 3-15 -->

<!-- atterraggio -->
## Atterraggio normale

**Velocità di avvicinamento, KIAS**

| Peso, lb | flap 0 | flap 20 |
|---|---|---|
| 10 000 | 107 | 87 |
| 11 000 | 111 | 94 |
| 12 000 | 117 | 101 |
| 13 000 | 121 | 108 |
| 14 000 | 126 | 115 |

```checklist
Finale e corsa
Discesa al contatto .. MAX 600 ft/min
Ruotino a terra .. GIÙ
Sotto 100 nodi: inversione `LAlt + R` .. PIENA
Sopra 37.8 °C di aria esterna, aspetta .. 75 kt
Freni, a 13 000 lb sotto .. 60 kt
Fuori pista: flap `LShift + F` .. UP
Leve di condizione `LAlt + P` .. NORMAL FLIGHT
```

> **ATTENZIONE**
> Mai inversione in `NORMAL FLIGHT` a velocità di atterraggio: i giri crollano, la TIT sale e il motore si può spegnere.

<!-- NAVAIR 01-OV10D-1, 1-62, 1-64, 3-14, fig. 11-56, 11-57 -->

<!-- atterraggio_corto -->
## Atterraggio corto

**Velocità STOL, KIAS**

| Peso, lb | flap 20 | flap 40 |
|---|---|---|
| 10 000 | 80 | 74 |
| 11 000 | 84 | 78 |
| 12 000 | 88 | 82 |
| 13 000 | 92 | 86 |

```checklist
Pista corta
Peso .. MAX 13 000 lb
Leve di condizione .. T.O./LAND
Sotto 130 nodi: flap .. 40
Velocità della tabella .. TIENI
Discesa: si regola con .. MANETTE
Al contatto: manette .. GROUND IDLE
Ruotino giù, poi inversione `LAlt + R` .. PIENA
Freni sotto 60 nodi .. PREMI
```

> **ATTENZIONE**
> Il flusso delle eliche tiene su l'aereo. Se togli potenza di colpo vicino a terra, cade: riduci poco alla volta.

> **NOTA**
> Con un motore solo non usare queste velocità: l'aereo non tiene la quota.

<!-- NAVAIR 01-OV10D-1, 1-62, 1-64, 3-17, fig. 11-58, 11-59 -->

<!-- riattaccata -->
## Riattaccata

```checklist
Subito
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

<!-- NAVAIR 01-OV10D-1, 3-13, 3-15 -->

<!-- spegnimento -->
## Spegnimento

```checklist
Al parcheggio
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
```

> **NOTA**
> Il tasto `RShift + End` fa da solo leve e inversione.

> **ATTENZIONE**
> A terra non fermare i motori con `FEATHER`: l'elica resta in bandiera e il prossimo avviamento si blocca al 45 %. L'inversione in chiusura rimette le pale sui blocchi.

<!-- NAVAIR 01-OV10D-1, 1-33, 3-16 -->

<!-- limiti_velocita -->
## Limiti: velocità e g

```checklist
Velocità, KIAS
Massima, con o senza carichi .. 350
Massima a 20 000 ft .. 315
Carrello fuori o in movimento .. 158
Flap 20 .. 158
Sgancio dei serbatoi, livellato a 1 g .. 150
Flap 40 .. 130
Inversione, a terra .. 100
Vento al traverso .. 20
```

```checklist
Fattore di carico
Fino a 13 142 lb .. -1.0 / +4.5 g
A 14 444 lb .. -1.0 / +4.0 g
Richiamata in rollio .. 0 / +3.6 g
A zero o sotto zero g .. MAX 10 s
```

> **ATTENZIONE**
> Oltre il limite la cellula scricchiola, poi l'ala resta storta e infine si stacca.

<!-- NAVAIR 01-OV10D-1, 1-62, 1-64, fig. 1-29, 1-30 -->

<!-- limiti_motore -->
## Limiti: motori

**Regimi**

|  | TIT °C | coppia lb-ft | tempo |
|---|---|---|---|
| Continuo | 1034 | 2625 | libero |
| Militare | 1108 | 3282 | 30 min |
| Transitorio | 1129 | 3348 | 1 min / 45 s |
| Inversione | 1129 | 2640 | 5 s |

```checklist
Da ricordare
Giri senza limite di tempo .. 101 %
Differenza di coppia fra i motori .. MAX 200 lb-ft
Olio al minimo .. MIN 48 psi
Olio sopra il 91 % dei giri .. 90-120 psi
EGT in avviamento, per 1 s .. MAX 815 °C
```

> **ATTENZIONE**
> Spia rossa TIT e tono a 1125 °C: riduci subito. Oltre un minuto sopra 1129 °C la turbina perde potenza per sempre (stima).

<!-- NAVAIR 01-OV10D-1, 1-59 - 1-62, fig. 1-27, 1-28 -->

<!-- limiti_pesi -->
## Limiti: pesi e stazioni

```checklist
Pesi, lb
Decollo .. MAX 14 444
Atterraggio .. MAX 13 000
Carichi sulle stazioni 1-5, in tutto .. MAX 3600
Carburante interno .. 1622
Baricentro .. 19.0-28.5 % MAC
```

**Che cosa va dove**

| Carico | 1, 5 | 2, 4 | 3 | ali |
|---|---|---|---|---|
| LAU-68, LAU-10 Zuni | ● | ● |  | ● |
| LAU-61 | ● | ● |  |  |
| Mk 81, Mk 82, CBU-55 | ● | ● | ● |  |
| SUU-25 | ● | ● | ● |  |
| SUU-11 | ● | ● |  |  |
| GPU-2/A, 1, 3 e 5 vuote |  | ● |  |  |
| AIM-9 |  |  |  | ● |
| Serbatoio 150 / 230 gal |  |  | ● |  |
| Serbatoio 100 gal |  |  |  | ● |

<!-- NAVAIR 01-OV10D-1, 1-20, 1-64; carichi ammessi da OV-10D.lua -->

<!-- limiti_carichi -->
## Limiti: carichi esterni

**Velocità massime, KIAS**

| Carico | lancio, sgancio | g al lancio | picchiata | emergenza |
|---|---|---|---|---|
| Mk 81 | 300 | 0.7/1 | 45° | 300 |
| Mk 82 | 350 | 0.7/1 | 45° | 350 |
| CBU-55 | 300 | 0.5/4 | 60° | 300 |
| Razzi, sponsoni | 325 | 0.7/4 | 45° | 150 |
| Razzi, ali | 200-350 | 0.7/1 | 45° | 150, pieno 200 |
| SUU-11 | 350 | 0.5/4 | 70° | 150 |
| GPU-2/A | 350 | 0.5/4 | 60° | 250 |
| SUU-25 | 250 | 1 | 10° | 200 |
| AIM-9 | - | 1/1.5 | - | mai |
| Serbatoi | - | - | - | 150 |

```checklist
Da ricordare
In volo coi carichi .. MAX 350 KIAS
In volo coi carichi; SUU-11 da 0.5 g .. 0 / +4.5 g
Raffica dei cannoni .. 1.5 s, MAX 5 s
Fuoco del GPU-2/A .. MAX 2000 ft
Quota dei bengala .. MAX 3000 ft AGL
```

> **NOTA**
> Emergenza: sempre livellato, a 1 g. La mod non fa rispettare questi limiti.

<!-- NWP 55-6 Vol. I, A-3 - A-8, 3-9, 3-11, 4-18, 4-20; NATOPS 1-69 -->

<!-- stallo -->
## Stallo e vite

**Velocità di stallo a 1 g, KIAS, motori al minimo (manuale vero, fig. 4-1)**

| Flap e carrello | 10 000 lb | 12 000 lb | 14 000 lb |
|---|---|---|---|
| 0, su | 84 | 92 | 99 |
| 0, giù | 91 | 100 | 109 |
| 20, giù | 76 | 88 | 98 |
| 40, giù | 68 | 79 | 90 |

> **NOTA**
> A 60° di inclinazione stalla circa il 40 % più veloce. La pedaliera trema poco prima dello stallo.

```checklist
Uscita dallo stallo
Barra .. AVANTI
Manette avanti insieme .. MILITARY
Ali livellate, con i pedali .. RIPRENDI
```

```checklist
Uscita dalla vite
Manette .. FLIGHT IDLE
Pedale contro la rotazione .. TUTTO
Barra, poco avanti .. ALETTONI AL CENTRO
Carrello e flap .. SU
Rotazione ferma: pedali .. AL CENTRO
Richiama piano .. SOTTO 4.5 g
```

> **ATTENZIONE**
> La vite volontaria è vietata. Per tornare livellati servono fra 1500 e 1750 ft dopo tre giri (al banco), circa 3400 dopo sei (in DCS); il manuale vero dice circa 2500.

<!-- NAVAIR 01-OV10D-1, 4-3 - 4-7, fig. 4-1 -->

<!-- un_motore -->
## Un motore solo

**Velocità con un motore, KIAS**

| Peso, lb | salita, flap 0 | avvicinam. minimo |
|---|---|---|
| 10 000 | 114 | 110 |
| 11 000 | 117 | 115 |
| 12 000 | 120 | 120 |
| 13 000 | 123 | 125 |
| 14 000 | 125 | 130 |

```checklist
Atterraggio con un motore
Sottovento, almeno 1000 ft .. MIN 120 kt
Flap .. UP
Carrello, di fianco alla soglia della pista .. GIÙ
Leva di condizione del motore buono .. T.O./LAND
Finale: velocità della tabella .. TIENI
Inversione, con poca forza .. PEDALI PRONTI
```

> **NOTA**
> La mod perdona più dell'aereo vero: con un motore sale meglio e si controlla qualche nodo più lenta.

<!-- NAVAIR 01-OV10D-1, 5-8, 5-9, 5-16, 11-30, 11-69, fig. 11-15 -->

<!-- armi_stazioni -->
## Armi: preparazione

```checklist
Prima dell'attacco
Carrello .. UP
Almeno una spia `GEN` .. SPENTA
`MSTR ARM` `M` .. ON
Scegli la stazione `N` .. L WING ... R WING
`WPN STA MODE SELECT` `LShift + N` .. FIRE / DROP
Mirino, luminosità `RAlt + I` .. REGOLATA
Mirino, depressione `RAlt + O` `RCtrl + O` .. 0-270 mil
```

**Che cosa spara che cosa**

| Comando | Stazione su | Parte |
|---|---|---|
| Grilletto `Space` | qualsiasi | M60 degli sponsoni |
| Sgancio `RAlt + Space` | `FIRE` | razzi, SUU-11, GPU-2/A, SUU-25, AIM-9 |
| Sgancio `RAlt + Space` | `DROP` | bombe, serbatoi, lanciatori |

> **ATTENZIONE**
> Finito l'attacco: `MSTR ARM` `M` su `OFF`.

<!-- NAVAIR 01-OV10D-1, 8-1 - 8-4 -->

<!-- armi_cannoni -->
## Cannoni: M60C, SUU-11, GPU-2/A

```checklist
M60C, quattro negli sponsoni
`MSTR ARM` `M` .. ON
Mirino (a 30° e 2000 ft: 15) .. 10 mil
`INTL GUNS` LH e RH `LAlt + M` .. READY
Spara `Space` .. TIENI PREMUTO
Fine: `INTL GUNS` .. SAFE
```

> **NOTA**
> 500 colpi per arma, circa 54 secondi di fuoco. Basta un lato su `READY` e sparano tutte e quattro: è un limite di DCS.

```checklist
Pod SUU-11 e GPU-2/A da 20 mm
`MSTR ARM` `M` .. ON
Mirino (a 30° e 2000 ft: 15) .. 10 mil
Stazione del pod `LShift + N` .. FIRE
`BOMB ARM` `B`, solo GPU-2/A .. SAFE
Pulsante di sgancio `RAlt + Space` .. TIENI PREMUTO
Fine: stazione .. SAFE
```

> **NOTA**
> SUU-11 1500 colpi, GPU-2/A 300 (24 secondi). Tutti i pod su `FIRE` sparano insieme.

<!-- NAVAIR 01-OV10D-1, 8-1, 8-3; cadenza e colpi dal codice della mod -->

<!-- armi_razzi -->
## Razzi: 2.75 e Zuni

```checklist
Lancio
`MSTR ARM` `M` .. ON
Stazione dei razzi `N` `LShift + N` .. FIRE
Mirino, a 30° e 2500 ft (Zuni 20) .. 25 mil
Pulsante di sgancio `RAlt + Space` .. PREMI
Fine: stazione .. SAFE
`MSTR ARM` .. OFF
```

**Lanciatori**

| Lanciatore | Razzi | Testate |
|---|---|---|
| LAU-68 | 7 | esplosiva, fosforo, illuminante |
| LAU-61 | 19 | esplosiva |
| LAU-10 Zuni | 4 | esplosiva, fosforo |

```checklist
Raffica
LAU-68, LAU-61: una pressione .. TUTTI
LAU-10: tocco sotto 0,1 s .. UN RAZZO
LAU-10: tieni oltre 0,3 s .. TUTTI
```

> **NOTA**
> Vuoi un razzo per volta? Assegna un tasto al comando "Rocket launchers RIPPLE / SINGLE" e premilo a terra, prima del decollo: in volo non risponde.

<!-- NAVAIR 01-OV10D-1, 8-3, 8-4; intervalli di lancio dal codice della mod -->

<!-- armi_bombe -->
## Bombe: Mk 81, Mk 82, CBU-55

```checklist
Sgancio
`MSTR ARM` `M` .. ON
`BOMB ARM` `B` .. NOSE & TAIL
Stazione delle bombe `N` `LShift + N` .. DROP
Le altre stazioni .. SAFE
Mk 81 e Mk 82, 30° e 3500 ft (45° e 4500 ft: 185) .. 265 mil
CBU-55, livellata a 1000 ft: FLIR `FWD` .. 25°
`SEAT ADJUST`, finché vedi il punto .. UP
Pulsante di sgancio `RAlt + Space` .. PREMI
Stazione, `BOMB ARM` .. SAFE
`MSTR ARM` .. OFF
```

> **ATTENZIONE**
> Con `BOMB ARM` su `SAFE` la bomba cade e non esplode. È così che nasce l'aereo.

> **ATTENZIONE**
> Tutto ciò che è su `DROP` cade alla stessa pressione: anche un serbatoio, anche un lanciarazzi pieno.

> **NOTA**
> Più stazioni su `DROP` escono una dopo l'altra: ali, 1, 5, 2, 4, 3. `TAIL` arma solo le CBU-55: Mk 81 e Mk 82 hanno la spoletta nel naso e cadono inerti.

<!-- NAVAIR 01-OV10D-1, 8-3, 8-4; NWP 55-6-OV10A/D Vol. I, 1-1, 4-35 -->

<!-- armi_aim9 -->
## AIM-9 Sidewinder

```checklist
Lancio
`MSTR ARM` `M` .. ON
`L WING` o `R WING` `N` `LShift + N` .. FIRE
Tono di ricerca in cuffia .. SENTITO
Bersaglio al centro del mirino .. PORTALO
Il tono cambia .. AGGANCIATO
Pulsante di sgancio `RAlt + Space` .. PREMI
Stazione alare .. SAFE
```

> **NOTA**
> Con due missili ogni pressione ne lancia uno: prima il sinistro, poi il destro.

> **ATTENZIONE**
> Il missile non si sgancia: né con `DROP`, né con lo sgancio d'emergenza.

<!-- comportamento letto nel codice della mod (weapon_system.lua) -->

<!-- armi_bengala -->
## Bengala: SUU-25

```checklist
Illuminare la zona
`MSTR ARM` `M` .. ON
Stazione del SUU-25 `N` `LShift + N` .. FIRE
Sopra la zona: sgancio `RAlt + Space` .. UN BENGALA
Per il successivo: sgancio `RAlt + Space` .. RIPETI
Fine: stazione .. SAFE
`MSTR ARM` .. OFF
```

> **NOTA**
> Un SUU-25 porta 8 bengala LUU-2. Scendono con il paracadute.

> **ATTENZIONE**
> Su `DROP` cade tutto il lanciatore, con i bengala dentro.

<!-- comportamento letto nel codice della mod (weapon_system.lua) -->

<!-- contromisure -->
## Contromisure AN/ALE-39

```checklist
Preparazione
Interruttore `PWR` `LShift + Insert` .. ON
`MODE SEL`, manopola `CHF` .. S / P
`MODE SEL`, manopola `FLR` .. S / M / P / G
`PAYLOADS REMAINING` .. 30 / 30
```

> **ATTENZIONE**
> Con partenza a freddo le manopole nascono su `O`: non esce niente finché non le giri.

```checklist
Lancio
Chaff .. Insert
Flare .. Delete
`FLARE SALVO`, solo in volo .. LShift + Delete
```

**Programmi, per ogni comando**

| Posizione | CHF | FLR |
|---|---|---|
| `S` | 1 | 1 |
| `M` |  | 2 |
| `P` | 4 coppie, una ogni 2 s | 4, uno ogni 2 s |
| `G` |  | 4 coppie |

> **NOTA**
> Spegnere con `PWR` ferma il programma in corso.

<!-- NAVAIR 01-OV10D-1, 7-16 - 7-20 -->

<!-- serbatoi_sgancio -->
## Serbatoi e sgancio d'emergenza

```checklist
Travaso dai serbatoi esterni
In volo: `EXT FUEL TRANS` `LAlt + 1` `LAlt + 2` `LAlt + 3` .. ON
Serbatoio vuoto, spia `AUX FUEL` accesa .. OFF
```

```checklist
Sgancio dei serbatoi
Livellato a 1 g, sotto .. 150 kt
`MSTR ARM` `M` .. ON
Stazione del serbatoio `LShift + N` .. DROP
Pulsante di sgancio `RAlt + Space` .. PREMI
```

```checklist
Emergenza: via tutto
`STORES EMER REL`: tutte e sette, solo in volo, non i GPU-2/A .. LCtrl + LShift + J
`EMER ST JETT`: 1, 2, 4, 5, anche senza corrente .. LCtrl + LAlt + J
```

> **ATTENZIONE**
> `EMER ST JETT` funziona anche a terra. AIM-9 e piloni alari restano sempre al loro posto.

> **ATTENZIONE**
> Con `MSTR ARM` su `ON` e carrello su le bombe cadono armate. Prima metti `BOMB ARM` `B` su `SAFE`.

**Quanto carburante**

| Serbatoio | Stazione | lb |
|---|---|---|
| 100 gal | ali | 653 ciascuno |
| 150 gal | 3 | 1020 |
| 230 gal | 3 | 1528 |

<!-- NAVAIR 01-OV10D-1, 1-20 - 1-22, 1-62, 8-1, 8-4; NWP 55-6-OV10A/D Vol. I, 1-5, A-9 -->

<!-- flir_accensione -->
## FLIR: accensione

```checklist
Accensione, meglio se a terra
Una spia `GEN` .. SPENTA
`FLR CMD` `RCtrl + P` .. OPERATOR
`FLIR MODE` `RCtrl + F` .. STBY
Interruttore `PWR` del video, posto dietro .. ON
Spie `NOT READY` e `COOLING`, dopo 8 min .. SPENTE
`FLIR MODE` `RCtrl + F` .. FWD
Schermo del pilota: `BRT` e `CTRS` .. REGOLATI
```

**`FLIR MODE`: che cosa fa la torretta**

| Posizione | Torretta |
|---|---|
| `STBY` | riposta, girata indietro |
| `FWD` | dritta avanti, da 0° a 57° in giù |
| `MAN TRK` | la muovi tu; può agganciare |
| `CPTR TRK` | resta sul punto a terra |
| `POS` | va dove dicono le manopole |

> **NOTA**
> Sopra 15 000 ft il sensore vero non si usa. Il tasto `RCtrl + RShift + F` torna alla posizione precedente.

<!-- NAVAIR 01-OV10D-1, 8-7 - 8-9, 8-15 -->

<!-- flir_aggancio -->
## FLIR: cercare e agganciare

```checklist
Cerca e aggancia
`FLR CMD` `RCtrl + P` .. OPERATOR
`FLIR MODE` `RCtrl + F` .. MAN TRK
Campo largo `RCtrl + V` .. WIDE
Muovi `;` `.` `,` `/` .. SUL BERSAGLIO
Campo stretto `RCtrl + V`, poi `FOCUS` .. NAR
Caldo bianco o nero `RCtrl + RShift + V` .. IL PIÙ CHIARO
Aggancia / lascia `Enter` .. RIQUADRO
```

> **NOTA**
> Aggancia un punto del terreno, non un veicolo: se il bersaglio si muove, esce dal riquadro.

> **ATTENZIONE**
> Il pilota comanda per primo: `FLR CMD` `RCtrl + P` su `NARROW` o `WIDE` riporta la torretta avanti e toglie l'aggancio.

<!-- NAVAIR 01-OV10D-1, 8-7 - 8-10; campi visivi stimati -->

<!-- laser -->
## Laser: misura della distanza

```checklist
Misura
FLIR freddo, bersaglio al centro .. AGGANCIATO
Carrello .. UP
Quota barometrica, sotto .. 15 000 ft
`LASER ENABLE`, pilota `RCtrl + L` .. ON
`LASER`, osservatore `RCtrl + RShift + L` .. ARM
Fuoco `RAlt + L`, tieni premuto .. LASING
Distanza, in metri .. LEGGI
Fine: `LASER` e `LASER ENABLE` .. OFF
```

> **ATTENZIONE**
> Il laser della mod misura soltanto la distanza: non guida bombe né missili, e il codice impostato non ha effetto.

> **NOTA**
> La distanza è giusta sul terreno piano. In collina sbaglia. Massimo 9999 m.

<!-- NAVAIR 01-OV10D-1, 8-8, 8-13, 8-14, 8-17 - 8-19 -->

<!-- uhf -->
## Radio UHF AN/ARC-51

```checklist
Parlare con la torre
Selettore di funzione .. T/R
Selettore di modo .. MAN
Manopole di frequenza, passi di 0,05 MHz .. 225.00-399.95
`VOL` .. REGOLATO
Menu radio di DCS, `RAlt + \` .. CHIAMA
```

```checklist
Con i canali
Selettore di modo .. PRESET
Canale .. 1-20
```

**Canali di serie**

| Canale | MHz | Canale | MHz |
|---|---|---|---|
| 1 | 251 | 5 | 255 |
| 2 | 252 | 10 | 260 |
| 3 | 253 | 15 | 265 |
| 4 | 254 | 20 | 270 |

```checklist
Guardia
Trasmette e riceve: modo `GD XMIT` .. 243.00
```

> **NOTA**
> Le frequenze dei canali le decide la missione; queste sono quelle di partenza: canale più 250. La torre risponde solo sulla sua frequenza.

> **ATTENZIONE**
> Senza generatori la UHF tace: `BATTERY` su `EMERG` la riaccende.

<!-- NAVAIR 01-OV10D-1, 7-5, 7-6 -->

<!-- tacan -->
## TACAN e bussola

```checklist
Verso una stazione
Una spia `GEN` .. SPENTA
`TACAN`, selettore .. T/R
Riscaldamento: prua / distanza .. 90 s / 3 min
`CHAN`, due manopole .. 001-126
Nominativo in Morse, `VOL` .. ASCOLTA
Lancetta 2 del BDHI .. SEGUI
```

**Posizioni**

| Selettore | Che cosa dà |
|---|---|
| `REC` | solo la direzione |
| `T/R` | direzione e distanza |
| `A/A` | niente, nella mod |

```checklist
Bussola
`COMPASS` .. SLAVED
`PUSH TO SET`, indice al centro .. ALLINEATA
```

> **NOTA**
> Se si ferma l'invertitore 2, l'interruttore `TACAN` `NORM`/`ALT` va su `ALT`.

<!-- NAVAIR 01-OV10D-1, 7-1, 7-10 - 7-12 -->

<!-- frequenze -->
## Frequenze del Caucaso

**Torri, UHF in MHz; fra parentesi il TACAN**

| Aeroporto | UHF | Aeroporto | UHF |
|---|---|---|---|
| Anapa | 250 | Senaki-Kolkhi (31) | 261 |
| Krasnodar | 251 | Kobuleti (67) | 262 |
| Novorossiysk | 252 | Kutaisi (44) | 263 |
| Krymsk | 253 | Mineralnye Vody | 264 |
| Khanskaya | 254 | Nalchik | 265 |
| Gelendzhik | 255 | Mozdok | 266 |
| Sochi-Adler | 256 | Tbilisi-Lochini (25) | 267 |
| Pashkovsky | 257 | Soganlug | 268 |
| Sukhumi | 258 | Vaziani (22) | 269 |
| Gudauta | 259 | Beslan | 270 |
| Batumi (16) | 260 |  |  |

**Stazioni TACAN**

| Stazione | Canale | Morse |
|---|---|---|
| Batumi | 16 | BTM |
| Vaziani | 22 | VAS |
| Tbilisi-Lochini | 25 | GTB |
| Senaki-Kolkhi | 31 | TSK |
| Kutaisi | 44 | KTS |
| Kobuleti | 67 | KBL |

> **NOTA**
> Con i canali di serie il numero del canale è la frequenza meno 250: Krymsk è il 3, Batumi il 10. Sulle altre mappe guarda la carta di DCS (F10).

<!-- dati della mappa Caucaso di DCS (torri e radiofari) -->

<!-- notte -->
## Volo di notte

```checklist
Prima del decollo
Prova spie `WARN LTS` `LAlt + LShift + L` .. ACCESE
Luci interne `LCtrl + LAlt + L` .. 35-70 %
`FLOOD` .. DIM
Luce della bussola, `STBY COMPASS` .. ON
Schermo del FLIR, `BRT` .. BASSO
Mirino `RCtrl + I` .. BASSO
`INDEXER` .. DIM
```

```checklist
Luci esterne
`EXT LTS MASTER` `L` .. EXT LTS
`WING` e `TAIL` `LShift + L` .. BRT
`ANTI COLLISION` `LCtrl + L` .. ON
`FORM`, in formazione `LCtrl + LShift + L` .. DIM
Faro, per decollo e atterraggio `L` .. EXT LTS & LDG LTS
Zona di combattimento: `EXT LTS MASTER` .. OFF
```

> **NOTA**
> Con `BRT` al minimo lo schermo del FLIR diventa quasi nero. `L` gira fra spento, luci, luci e faro.

<!-- NAVAIR 01-OV10D-1, 1-35 - 1-37 -->

<!-- pioggia -->
## Pioggia

```checklist
Quando comincia a piovere
Velocità con il tergicristallo, sotto .. 200 kt
`WIPER` .. ON
`WIPER`, velocità .. SLOW / FAST
`PITOT HEAT` .. ON
Luci esterne `L` .. EXT LTS
```

```checklist
Quando smette
`WIPER`, finché la racchetta è a posto .. PARK
Poi `WIPER` .. OFF
`PITOT HEAT` .. OFF
```

> **ATTENZIONE**
> Mai il tergicristallo sul vetro asciutto.

> **NOTA**
> Nella mod il ghiaccio non c'è: `PITOT HEAT` assorbe solo corrente. Gli interruttori del tergicristallo non hanno un tasto di serie.

<!-- NAVAIR 01-OV10D-1, 1-39 -->

<!-- em_fuoco -->
## Fuoco o fumo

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
> Non ci sono estintori. Solo `FUEL EMERG SHUT OFF` chiude il carburante che alimenta il fuoco, e vuole la corrente: usalo prima di spegnere la batteria.

```checklist
Fumo in cabina
`BLEED AIR` del lato danneggiato .. EMERG OFF
Se non cambia: altro lato .. EMERG OFF
```

> **NOTA**
> Procedura dell'aereo vero: nella mod il fumo in cabina è calcolato, ma per ora non si vede.

```checklist
Fuoco a terra
Leve di condizione .. FUEL SHUT-OFF
`FUEL EMERG SHUT OFF` L e R .. SHUT OFF
`BATTERY` .. OFF
```

<!-- NAVAIR 01-OV10D-1, sez. V; effetti letti nel codice della mod (ov10_damage.h) -->

<!-- em_motore -->
## Avaria di un motore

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

```checklist
Tutti e due fermi
Planata, tutte e due in bandiera .. 130 kt
Strada per ogni 5000 ft (stima) .. 7 nm
```

<!-- NAVAIR 01-OV10D-1, 4-8, 5-7 - 5-9, 11-69, fig. 11-15 -->

<!-- em_riavviamento -->
## Riavviamento in volo

```checklist
A mano
Quota, sotto .. 20 000 ft
Fuoco o danni al motore .. NESSUNO
`FUEL EMERG SHUT OFF` .. NORM
Leva di condizione .. FUEL SHUT-OFF
Manetta di quel motore .. FLIGHT IDLE
Guardia `AIR START`: aperta; interruttore .. ON
Elica che gira, 10 % dei giri: leva di condizione .. NORMAL FLIGHT
Accensione: la temperatura .. SALE
Sopra il 50 %: `AIR START` .. AUTO
Spia `GEN` .. SPENTA
```

```checklist
Da tastiera
Motore sinistro .. RAlt + Home
Motore destro .. RCtrl + Home
```

> **ATTENZIONE**
> Mai riaccendere un motore che ha preso fuoco. Con le leve su `FEATHER` il motore non parte.

<!-- NAVAIR 01-OV10D-1, 1-14, 5-10 -->

<!-- em_elettrico -->
## Avarie elettriche

```checklist
Una spia `GEN`
Interruttore del generatore, tieni .. RESET
Se la spia resta accesa .. TRIP
L'altro generatore basta per tutto .. CONTINUA
```

```checklist
Tutte e due le spie `GEN`
Generatori L e R .. RESET
Se non tornano: `BATTERY` .. EMERG
Luci esterne, se puoi .. OFF
Atterra entro .. 20 min
```

**Senza generatori**

| Perdi | Resta con `BATTERY` `EMERG` |
|---|---|
| FLIR e laser | radio UHF |
| TACAN | luci esterne |
| armi e smorzatore | strumenti (`INV NO.1`) |

```checklist
Spia `INST PWR`
`INST PWR` .. INV NO.2
Orizzonte e strumenti .. TORNANO
```

<!-- NAVAIR 01-OV10D-1, 1-23 - 1-27; durata della batteria stimata -->

<!-- em_idraulico -->
## Avaria idraulica e flap

```checklist
Spia `HYD PRESS`
Carrello: vedi pagina seguente .. PER GRAVITÀ
Flap: metodo alternato, qui sotto .. ALT FLAPS
Sterzo del ruotino .. ASSENTE
In pista: pedali, poi freni .. FUNZIONANO
```

> **NOTA**
> La spia si accende solo mentre muovi carrello, flap o sterzo: è lì che manca la pressione.

```checklist
Flap con il sistema alternato
Velocità, 20 / 40 gradi .. < 158 / 130 kt
Leva dei flap .. HOLD
`ALT FLAPS` .. DOWN
Alla posizione voluta: `ALT FLAPS` .. HOLD
Tempo per 40 gradi, fino a .. 60 s
```

> **ATTENZIONE**
> Riattaccata: per ritirarli tieni `ALT FLAPS` su `UP`. Il carrello invece non rientra più.

<!-- NAVAIR 01-OV10D-1, 1-28, 1-31, sez. V -->

<!-- em_carrello -->
## Carrello che non esce

```checklist
Spia `WHEELS` che lampeggia
Velocità, sotto .. 120 kt
Maniglia del carrello `G` .. DOWN
Volo livellato, aspetta che si blocchi .. TIENI 120 kt
Spia `WHEELS` .. SPENTA
Maniglia del carrello .. NON TOCCARE
```

> **NOTA**
> Senza pressione le gambe scendono per gravità. Sopra 120 nodi l'aria le tiene indietro e non si bloccano.

```checklist
Dopo l'uscita per gravità
Sterzo del ruotino .. ASSENTE
Dritto con pedali e freni .. PRONTI
Pista più lunga che puoi .. SCEGLI
```

<!-- NAVAIR 01-OV10D-1, 1-31, 1-32, sez. V -->

<!-- em_olio -->
## Olio e carburante

```checklist
Spia `CHIP` o olio basso
Pressione dell'olio .. < 48 psi
Manetta di quel motore .. FLIGHT IDLE
Leva di condizione, prima che grippi .. FEATHER
Tempo che hai, circa .. 60 s
Poi: pagina "Avaria di un motore" .. SEGUI
```

```checklist
Spia `FUEL LOW`
Restano meno di .. 220 lb
A potenza continua, al mare, circa .. 12 min
Pista più vicina .. ORA
`EXT FUEL TRANS`, se hai ancora serbatoi .. ON
```

```checklist
Spia `FUEL FEED`
Restano meno di .. 50 lb
Atterra o abbandona con i motori accesi .. SUBITO
```

<!-- NAVAIR 01-OV10D-1, 1-12, 1-21, 1-62; tempi di grippaggio e consumo stimati -->

<!-- em_abbandono -->
## Abbandono dell'aereo

```checklist
Eiezione
Tre volte di seguito .. LCtrl + E
```

```checklist
Se hai tempo
Ali .. LIVELLATE
Muso .. IN SALITA
Velocità .. RIDUCI
Zona sotto di te .. LIBERA
`LCtrl + E` `LCtrl + E` `LCtrl + E` .. ABBANDONA
```

> **ATTENZIONE**
> Decidi presto. In picchiata o rovescio serve molta più quota: a 60° di picchiata centinaia di piedi, a volo livellato poche decine.

> **NOTA**
> Nella mod esce solo il pilota. Sull'aereo vero parte prima l'osservatore, come nel disegno.

<!-- NAVAIR 01-OV10D-1, 1-43 - 1-50 -->
