# Armamento

![Le gondole SUU-11 sparano: in basso a sinistra si vedono i traccianti.](../img/08_apertura.jpg){.larga}

> **IN BREVE**
> - Niente spara finché non ci sono tutte e tre: carrello su, un generatore acceso, `MSTR ARM` su `ON`.
> - Il grilletto (`Space`) è solo per le quattro mitragliatrici.
> - Tutto il resto parte col pulsante armi (`RAlt + Space`), dalle stazioni che hai scelto.
> - `FIRE` spara, `DROP` sgancia. Su `DROP` cade anche il lanciarazzi intero.
> - Bombe: `BOMB ARM` su `NOSE & TAIL`, o cadono senza esplodere.
> - Per liberarti dei carichi in volo: `STORES EMER REL`, `LCtrl + LShift + J`. Restano gli AIM-9 e i GPU-2/A. Metti prima `BOMB ARM` su `SAFE`, o le bombe esplodono.

## Le stazioni

![Che cosa può portare ogni stazione, e il suo limite di peso.](../img/08_stazioni_it.svg){.larga}

Le stazioni sono sette: cinque sotto la fusoliera e gli sponsoni, due sotto le ali. Gli sponsoni sono le due alette basse ai lati della fusoliera; dentro ci sono le mitragliatrici.

![I simboli usati in questo capitolo.](../img/08_legenda_it.svg){.larga}

I piloni alari compaiono solo quando carichi qualcosa sotto le ali, e restano montati dopo il lancio. Pesano 132 libbre la coppia.

Il limite di peso nella figura è quello del manuale. La mod non lo fa rispettare: un LAU-61 o un LAU-10 pieno può superare le 600 libbre e si carica lo stesso.

| Carico | 1 e 5 | 2 e 4 | 3 | Ali |
|---|---|---|---|---|
| LAU-68, 7 razzi | sì | sì | no | sì |
| LAU-61, 19 razzi | sì | sì (*) | no | no |
| LAU-10, 4 Zuni | sì | sì (*) | no | sì |
| SUU-25, 8 bengala | sì | sì (*) | sì | no |
| SUU-11, gondola | sì | sì | no (**) | no |
| GPU-2/A, cannone | no | sì (***) | no | no |
| CBU-55 | sì (****) | sì (*) (****) | sì (****) | no |
| Mk 81, Mk 82 | sì | sì | sì | no |
| AIM-9L, AIM-9M | no | no | no | sì |
| Serbatoio 150 o 230 gal | no | no | sì | no |
| Serbatoio 100 gal | no | no | no | sì |

(*) Non quando sulla 3 c'è un serbatoio da 150 o 230 galloni. Per quello da 230 è una stima.

(**) Il manuale la ammette, ma sul D la torretta del FLIR sta sulla linea di tiro.

(***) Solo se le stazioni accanto sono vuote: la 1 e la 3 per la 2, la 3 e la 5 per la 4.

(****) Mai su due stazioni vicine: su 1, 3 e 5, oppure su 2 e 4. Il manuale ne ammette cinque solo con le alette ripiegate, e il nostro modello le ha aperte.

### Quanto pesano e quanto frenano

| Carico | Pieno, lb | Vuoto, lb | Resistenza, da solo |
|---|---|---|---|
| Mk 81 | 260 | - | 4 |
| Mk 82 | 531 | - | 5 |
| LAU-68 | 186 - 258 | 80 | 15 |
| LAU-61 | 458 - 711 | 155 | 29 |
| LAU-10 | 555 - 696 | 142 | 26 |
| SUU-11 | 325 | 245 | 7 |
| GPU-2/A | 586 | 417 | 20 |
| SUU-25 | 490 | 260 | 8 |
| CBU-55 | 519 | - | 13 |
| AIM-9 | 310 | 114 | 16 |
| Serbatoio 150 gal | 1155 | 135 | 14 |
| Serbatoio 230 gal | 1774 | 246 | 12 |
| Due serbatoi da 100 gal | 1538 | 232 | 27 |

La resistenza è un indice: più è alto, più l'aereo è lento. Cresce se la stazione accanto è occupata, e i due piloni alari aggiungono 15. I pesi sono quelli dei manuali: per le armi che DCS ha già, il gioco usa i suoi, poco diversi. Il peso massimo al decollo è 14 444 libbre: guarda il totale nella schermata di rifornimento prima di decollare.

### I limiti dei carichi

La mod non li fa rispettare: li rispetti tu. Le velocità sono in nodi indicati e sono dei massimi, tranne dove è scritto.

| Carico | In volo | Lancio o sgancio | g al lancio | Picchiata | Emergenza |
|---|---|---|---|---|---|
| Mk 81 | 350 | 300 | 0,7 - 1 | 45° | 300 |
| Mk 82 | 350 | 350 | 0,7 - 1 | 45° | 350 |
| CBU-55 | 350 | 300 | 0,5 - 4 | 60° | 300 |
| Razzi dagli sponsoni | 350 | 325 | 0,7 - 4 | 45° | 150 |
| Razzi dalle ali | 350 | **almeno 200**, 350 | 0,7 - 1 | 45° | 150, pieno 200 |
| SUU-11 | 350 | 350 | 0,5 - 4 | 70° | 150 |
| GPU-2/A | 350 | 350 | 0,5 - 4 | 60° | 250 |
| SUU-25 | 350 | 250 | 1 | 10° | 200 |
| AIM-9 | - | - | 1 - 1,5 | - | mai |
| Serbatoi | 350 | - | - | - | 150 |

- L'ultima colonna è lo sgancio d'emergenza: sempre livellato, a 1 g. Per i serbatoi vale anche con `DROP`.
- Coi carichi appesi resta fra 0 e 4,5 g; con la SUU-11 fra 0,5 e 4,5, coi due serbatoi alari fra 1 e 4,5. Sopra le 13 142 libbre vale il limite dell'aereo, che scende.

## Il pannello armi

![I comandi delle armi, in alto sul cruscotto: sopra la parte sinistra, sotto la destra. Tutto è in sicura.](../img/08_pannelli.jpg){.larga}

| N. | Comando | Che cosa fa |
|---|---|---|
| 1 | `MSTR ARM` | Consenso generale delle armi. |
| 2 | `PWR` | Accende le contromisure AN/ALE-39. |
| 3 | `INITIATE` | Lancia chaff e bengala. |
| 4 | `FLR CMD` | Comando del FLIR dal posto del pilota. |
| 5 | `LASER ENABLE` | Consenso del laser. |
| 6 | `INTL GUNS` | Mitragliatrici sinistre e destre. |
| 7 | `BOMB ARM` | Spolette delle bombe. |
| 8 | `WPN STA MODE SELECT` | Una levetta per stazione: `FIRE`, `SAFE`, `DROP`. |

Il pulsante rosso all'estrema sinistra è `STORES EMER REL`. La maniglia `EMER ST JETT` è sul piantone.

### La catena dei consensi

![Tutto quello che serve perché l'arma parta.](../img/08_consensi_it.svg){.larga}

### Quale levetta per quale arma

![La posizione giusta di ogni levetta. Per la stazione si vede la 1.](../img/08_levette_it.jpg){.larga}

### Il pulsante sulla barra

| Comando | Tasto |
|---|---|
| Grilletto, mitragliatrici | `Space` |
| Pulsante armi | `RAlt + Space` |
| `MSTR ARM` | `M` |
| `INTL GUNS`, tutte e due | `LAlt + M` |
| `BOMB ARM`, un passo | `B` |
| Stazione successiva | `N` |
| Modo della stazione scelta | `LShift + N` |

Ogni volta che premi `LShift + N` la stazione passa a `SAFE`, `DROP`, `FIRE` e un messaggio ti dice dov'è. Con il mouse fai prima: clicca la levetta della stazione.

![L'impugnatura della barra. Il pulsante rosso in basso è quello delle armi; quello in alto a destra è lo sterzo del ruotino.](../img/08_impugnatura.jpg){.piccola}

## Il mirino

![Il reticolo nel vetro, in volo. 1: punto centrale, 2 mil. 2: cerchio interno, raggio 25 mil. 3: cerchio esterno, raggio 50 mil.](../img/08_mirino.jpg){.piccola}

Il mirino è un vetro con un reticolo proiettato. Non calcola niente: non conosce la distanza, il vento o l'arma. I numeri li metti tu.

**Per misurare a occhio:** 1 mil è 1 piede a 1000 piedi. Un camion lungo 25 piedi, a 1000 piedi, riempie il raggio del cerchio interno.

| Comando | Che cosa fa | Tasti |
|---|---|---|
| Luminosità | Accende e regola il reticolo. A zero è spento. | `RAlt + I` più, `RCtrl + I` meno |
| `MIL DEPRESSION` | Abbassa il reticolo, da 0 a 270 mil. La ghiera segna le decine: 5 vuol dire 50 mil. | `RAlt + O` +5 mil, `RCtrl + O` -5 mil |
| `FILAMENT` | Nella mod non fa niente. | |

Ad aereo freddo il reticolo è spento: alza la luminosità. Ha bisogno di un generatore acceso. È color ambra, ma contro il cielo di giorno appare quasi bianco. Oltre 40 mil il punto esce dal vetro: alza il sedile, come spiegato più sotto.

### Quanto abbassare il reticolo

Il proiettile, il razzo e soprattutto la bomba cadono sotto l'asse dell'aereo. Per questo il reticolo si abbassa: giri `MIL DEPRESSION` finché il punto indica dove il colpo arriva davvero.

![A sinistra, la geometria. A destra, il punto che sale verso il bersaglio.](../img/08_mil_it.svg){.larga}

I valori valgono per la mod: aereo da 11 500 libbre, flap su, senza vento, ali livellate. Le velocità si leggono sull'anemometro, le quote sono sopra il bersaglio.

| Arma | Picchiata | Velocità | Quota di tiro | `MIL DEPRESSION` |
|---|---|---|---|---|
| M60C, SUU-11, GPU-2/A | 10° | 200 nodi | 500 ft | **10** |
| | 20° | 220 nodi | 1000 ft | **10** |
| | 30° | 240 nodi | 2000 ft | **15** |
| Razzi 2,75", M151 e M156 | 10° | 200 nodi | 1000 ft | **40** |
| | 20° | 220 nodi | 2000 ft | **35** |
| | 30° | 240 nodi | 2500 ft | **25** |
| | 45° | 250 nodi | 4000 ft | **15** |
| Zuni | 10° | 200 nodi | 1000 ft | **35** |
| | 20° | 220 nodi | 2000 ft | **30** |
| | 30° | 240 nodi | 2500 ft | **20** |
| | 45° | 250 nodi | 4000 ft | **15** |
| Mk 81, Mk 82 | 30° | 240 nodi | 3500 ft | **265** |
| | 45° | 250 nodi | 4500 ft | **185** |

In volo livellato le bombe cadono troppo sotto: il mirino arriva a 270 mil e il muso copre il bersaglio. Lì si mira col FLIR.

| Arma | Attacco | Velocità | Quota di tiro | Depressione del FLIR |
|---|---|---|---|---|
| Mk 81, Mk 82 | livellato | 200 nodi | 1500 ft | 450 mil, 26° |
| Mk 81, Mk 82 | livellato | 200 nodi | 2000 ft | 505 mil, 29° |
| CBU-55 | livellato | 180 nodi | 1000 ft | 440 mil, 25° |
| CBU-55 | livellato | 180 nodi | 1500 ft | 520 mil, 30° |
| CBU-55 | livellato | 180 nodi | 2000 ft | 580 mil, 33° |

I bengala SUU-25 e gli AIM-9 non hanno un valore: i primi si sganciano sopra la zona, i secondi si puntano col tono.

> **NOTA**
> Sono numeri nostri. Li abbiamo calcolati con la caduta delle armi in DCS e controllati in volo con 21 bombe e 92 razzi. Le bombe cadono a pochi mil dal punto; i razzi si spargono di 5-8 mil attorno. Per le armi a canna il valore è calcolato: a 20° e 850 metri i colpi sono arrivati da 3 a 6 mil più in alto del punto, soprattutto col GPU-2/A. Le tabelle vere stanno nel Volume II del manuale tattico, che non abbiamo.

**Se non voli i numeri giusti**, correggi così:

| Se al momento del tiro... | Mk 81 e Mk 82, 30° | Mk 81 e Mk 82, 45° | Razzi, 30° |
|---|---|---|---|
| hai 10 nodi in più | 15 mil in meno | 10 in meno | 2 in meno |
| scendi 5° meno ripido | 35 in più | 30 in più | 4 in più |
| sei 500 ft più alto | 20 in più | 10 in più | 2 in più |
| pesi 2000 lb in più | 5 in più | 5 in più | 2 in più |

Con le bombe conta tutto, con i razzi e le mitragliatrici quasi niente: lì conta tenere fermo il punto.

### Alza il sedile

A sedile basso il punto esce dal vetro oltre 40 mil. Per i razzi e le mitragliatrici va bene com'è; per le bombe no.

1. Metti i mil prima di entrare in picchiata.
2. Tieni `SEAT ADJUST` su `UP`, col mouse, e guarda il vetro.
3. Lascia appena il punto compare **in basso** nel vetro.

Non salire oltre: più su il telaio copre il bersaglio mentre il punto gli va incontro. `RShift + Back` rimette il sedile dov'era.

## Come si attacca

![Quattro attacchi. Le quote sono sopra il terreno.](../img/08_profili_it.svg){.larga}

| Fase | Che cosa fai |
|---|---|
| 1 | Prepari tutte le levette prima di entrare. `MSTR ARM` per ultimo. |
| 2 | Ali livellate, palla al centro, angolo fermo. Il punto del mirino sale verso il bersaglio. |
| 3 | Spari o sganci alla quota decisa, non più in basso. |
| 4 | Richiami e giri via di lato: non passare sopra le tue esplosioni. |

### Quale attacco per quale arma

Angoli e quote di tiro sopra il terreno, dal manuale tattico. La velocità di sgancio è 220-250 nodi, la migliore 240.

| Attacco | Quota di tiro, ft | Armi |
|---|---|---|
| Livellato | 200-2500 | CBU-55, razzi. Bengala fino a 3000. |
| Picchiata 10° | 400-600 | Mitragliatrici, CBU. Razzi da 1000. |
| Picchiata 20° | 1000-1500 | Mitragliatrici |
| | 2000-2500 | Razzi, CBU |
| Picchiata 30° | 2000-3500 | Razzi e mitragliatrici. Il cannone da 20 mm a 1500-2500. |
| Picchiata 45° | 4000-5000 | Bombe lisce, razzi, cannone da 20 mm |

Le Mk 81 e Mk 82 della mod sono lisce. Il manuale le mette solo a 45°. A 30° e in volo livellato sono una scelta nostra, sopra le quote minime della tabella più avanti.

### La picchiata, passo per passo

L'esempio è una Mk 82 a 30°, 3500 piedi, 265 mil.

1. **Prepara.** Levette, mil, sedile. Aggiungi la quota del bersaglio a quella di sgancio: è il numero da leggere sull'altimetro.
2. **Entra lento e alto.** 150 nodi, 2700 piedi sopra la quota di sgancio, col bersaglio da 45 a 90 gradi di lato. Vira, butta giù il muso e metti le manette al minimo.
3. **Ferma il muso** a 29-30° sotto l'orizzonte. Ali livellate e palla al centro. Il Bronco prende 5 nodi al secondo: in 18 secondi arriva a 240. A 45° parti 3200 piedi sopra la quota di sgancio, a 20° 2000.
4. **Lascia salire il punto.** All'inizio sta corto, sotto il bersaglio. Non tirarlo su: ci arriva da solo.
5. **Sgancia** quando il punto tocca il bersaglio. Se succede alla quota e alla velocità decise, colpisci. Se a quella quota non c'è ancora, non inseguirlo in basso: richiama e rifai il giro.
6. **Richiama** a 2 o 3 g. Manette avanti quando il muso passa l'orizzonte, e non scendere sotto 170 nodi.

L'abbiamo provata in DCS col pilota automatico, proprio con questi numeri: la bomba è caduta a 7 metri dal bersaglio.

![Il momento dello sgancio in DCS: 265 mil, 30°, il punto è sui camion.](../img/08_bersaglio.jpg){.piccola}

**Come sapere se arriverà al momento giusto.** Il punto deve stare sotto il bersaglio di una parte dei mil che hai messo:

| Quota | Quanto sotto | Mk 82, 265 mil |
|---|---|---|
| 1,5 volte quella di sgancio | poco più di un terzo | a 5200 ft, circa 100 mil |
| 1,25 volte | un quarto | a 4400 ft, circa 65 mil. La croce alta tocca il bersaglio verso 4150 ft |
| quella di sgancio | niente | a 3500 ft, sul bersaglio |

Vale col muso fermo a 29-30°: se sei più ripido il punto sta più in basso. Se a 1,5 volte è già più vicino, arriverà presto: abbassa il muso di poco, o rinuncia e rifai il giro.

### Mitragliare

- Punto fermo sul bersaglio **prima** di premere, e fino all'ultimo colpo. Comincia col punto 10 o 20 mil sotto e fallo salire.
- Dopo la virata ti servono 3-5 secondi per mirare. Il punto arriva sul bersaglio poco prima della quota di tiro: poi una raffica di 1,5 secondi.
- Su una colonna di mezzi comincia da lontano, a raffiche, e correggi guardando dove cadono.
- Lascia il grilletto e scappa di lato, non sopra il bersaglio.

### I razzi

- Risentono di come voli: palla al centro e barra ferma mentre partono.
- Il primo ti dice quanto sbagli. Correggi col secondo.

### Le bombe in volo livellato, col FLIR

Il manuale prevede proprio questo: il sensore in `FWD` fa da mirino. Funziona anche di notte.

1. **Prima dell'attacco** metti `FLR CMD` su `OPERATOR` e il sensore in `FWD`. Batti `RAlt + .` fino ai gradi della tabella, 1° per volta; `RAlt + ;` torna indietro. Li leggi sul triangolo a sinistra dello schermo. Dietro, `MILS` li dà in mil.
2. Passa a `CPTR TRK`, campo largo, porta il sensore sul bersaglio e vola dritto verso di lui.
3. Il triangolo scende mentre ti avvicini. Da 3 a 5 gradi prima del valore della tabella torna in `FWD`: `RCtrl + F` due volte.
4. Tieni quota, velocità e ali livellate. Il bersaglio sta in alto e scende verso il centro.
5. Sgancia quando passa sul centro del reticolo.

A 1500 piedi e 200 nodi, da quando torni in `FWD` passano 2 o 3 secondi: tieni il dito pronto. Se il bersaglio è già sotto il centro, è tardi: rifai il giro.

### Arrivare bassi: il pop-up

Serve quando non puoi farti vedere. Il manuale lo descrive così:

1. Arrivi fra 50 e 500 piedi, puntando di lato al bersaglio, da 20 a 90 gradi.
2. A 1-1,5 miglia tiri su con potenza militare e 2-4 g.
3. Vicino alla cima, fra 500 e 2000 piedi, ti rovesci verso il bersaglio e scendi a 5-20 gradi.
4. Spari subito: razzi o mitragliatrici, coi mil già messi. Il tempo per mirare è poco, non dimenticare l'altimetro.

### Tirare da lontano: i razzi a parabola

Si spara col muso in su per segnare una zona senza avvicinarsi. Il mirino non serve: contano distanza, angolo e velocità.

- Razzi 2,75": 200 piedi sopra la quota del bersaglio, 180 nodi, muso su di 12 gradi. Secondo il manuale arrivano a circa 3 miglia.
- Zuni: da 3 a 5 miglia.
- Nel gioco, sparati da 1100 piedi, col muso a 13 gradi, un 2,75" è caduto a 3,5 miglia nautiche e uno Zuni a 7,9. Lo Zuni va più lontano di quanto scrive il manuale: provalo prima.
- Un secondo di ritardo o un grado di errore spostano il colpo di 100 metri.

### Vento e bersagli in moto

**Il vento** porta via la bomba per tutto il tempo in cui cade. Ogni 10 nodi:

| Arma | Spostamento |
|---|---|
| Mk 82, 30° o 45° | 160 ft |
| CBU-55 livellata, 1000 ft | 135 ft |
| Razzi | 45 ft |

Sposta il punto di quanto serve dalla parte da cui viene il vento.

**Un bersaglio che si muove** va anticipato. Regola del manuale per il tiro con le mitragliatrici: moltiplica la sua velocità in miglia orarie per 1,5 a 10 gradi, per 4,5 a 20-30, per 7,5 a 45. Il risultato sono i piedi davanti al bersaglio. Un camion a 30 miglia orarie, a 30 gradi: 135 piedi.

> **ATTENZIONE**
> Con le bombe non scendere sotto la quota di sgancio. DCS non simula le schegge, ma lo scoppio ti raggiunge lo stesso, e sull'aereo vero ti raggiungerebbero anche quelle.

**Truppe amiche.** A 250 metri da una Mk 82, o a 100 dai razzi da 2,75", un soldato a terra ha ancora una probabilità su dieci di restare fuori combattimento. Per scendere a una su mille servono 425 e 175 metri. I valori sono del manuale: comprendono l'errore di lancio e valgono se attacchi in parallelo alla linea amica.

### Quanto arrivano gli scoppi in DCS

Distanze dal punto di scoppio, misurate nel gioco il 29/12/2026 con file di bersagli fermi e allo scoperto.

| Arma | Soldati uccisi fino a | Camion distrutti / danneggiati fino a | Corazzati distrutti / danneggiati fino a |
|---|---|---|---|
| Mk 82, 500 lb | 121 m | 21 / 120 m | 15 / 39 m |
| Mk 81, 250 lb | 81 m | 21 / 80 m | 15 / 39 m |
| CBU-55 | 108 m | 47 / 120 m | 50 / 54 m |
| Zuni esplosivo | 42 m | nessuno / 50 m | nessuno |
| Razzo M151 | 26 m | nessuno / 40 m | nessuno |
| Razzi al fosforo | nessuno | nessuno | nessuno |

I bersagli stanno a qualche metro l'uno dall'altro, quindi il limite vero può essere poco più in là. Un colpo diretto fa molto di più. I razzi al fosforo fanno solo fumo, anche a 3 metri: è un limite di DCS, quelli veri ustionano.

## Le mitragliatrici M60C

Sono quattro, due per sponsone, da 7,62 mm. Ognuna ha 500 colpi e ne spara 550 al minuto: 54 secondi di fuoco in tutto.

```checklist
Mitragliatrici
Reticolo .. ACCESO
MIL DEPRESSION .. 10, A 30° 15
INTL GUNS LH e RH .. READY
MSTR ARM .. ON
Grilletto (Space) .. TIENI PREMUTO
# Raffiche di 1 o 2 secondi
INTL GUNS LH e RH .. SAFE
MSTR ARM .. OFF
```

> **NOTA**
> Basta un lato su `READY` e sparano tutte e quattro. È un limite di DCS: sull'aereo vero ogni levetta comanda il suo lato.

Il manuale vuole raffiche di 1,5 secondi, 5 al massimo, e non più di 125 colpi: oltre, la canna si consuma. Si spara da 3000 piedi in giù, in picchiata di 30 gradi. Nella mod le canne non si scaldano e non si inceppano.

## I razzi

![I LAU-10 hanno già sparato e restano appesi, vuoti; intanto le gondole SUU-11 fanno fuoco.](../img/08_fronte.jpg)

| Lanciatore | Razzi | Testate | Dal primo all'ultimo razzo |
|---|---|---|---|
| LAU-68 | 7 da 2,75" | M151 esplosiva, M156 fosforo bianco, M257 illuminante | 0,2 s |
| LAU-61 | 19 da 2,75" | M151 esplosiva | 0,7 s |
| LAU-10 | 4 Zuni da 5" | esplosiva, fosforo bianco | 0,3 s |

Il fosforo bianco (WP) fa fumo e serve a segnare il bersaglio per gli altri aerei. È il lavoro del Bronco.

```checklist
Razzi
Reticolo .. ACCESO
MIL DEPRESSION .. 25 A 30° (ZUNI 20)
Stazioni volute .. FIRE
MSTR ARM .. ON
Pulsante armi (RAlt + Space) .. PREMI
# Zuni: tieni premuto più di mezzo secondo
Stazioni .. SAFE
MSTR ARM .. OFF
```

**Uno alla volta o tutti.** I lanciatori hanno due modi. In raffica (RIPPLE) una pressione li svuota; è così che partono (stima). In colpo singolo (SINGLE) parte un razzo per stazione a ogni pressione. Si cambia **solo a terra**, col comando "Rocket launchers RIPPLE / SINGLE", che non ha un tasto: assegnalo tu nella schermata dei comandi. Chi prepara una missione può sceglierlo anche nel Mission Editor, con la casella `Rocket launchers set to SINGLE`: serve soprattutto se parti già in volo.

- Il fumo di uno Zuni WP dura quattro minuti e mezzo.
- Dalle ali spara ad almeno 200 nodi. Dopo i 2,75" richiama subito.
- In raffica il manuale ammette fino a quattro stazioni coi 2,75", una sola con gli Zuni.

> **SUGGERIMENTO**
> Per segnare un bersaglio bastano uno o due razzi. Scegli SINGLE prima di partire.

## Le gondole SUU-11

Una gondola è una mitragliatrice a canne rotanti da 7,62 mm, con 1500 colpi.

```checklist
Gondole SUU-11
Reticolo .. ACCESO
MIL DEPRESSION .. 10, A 30° 15
Stazioni con la gondola .. FIRE
MSTR ARM .. ON
Pulsante armi (RAlt + Space) .. TIENI PREMUTO
Pulsante armi .. LASCIA PER SMETTERE
Stazioni .. SAFE
MSTR ARM .. OFF
```

Attento: spara col pulsante armi, non col grilletto.

## Il cannone GPU-2/A

Il GPU-2/A è un contenitore con dentro un M197, cannone a tre canne da 20 mm, e 300 colpi. La batteria è sua: dall'aereo riceve solo il comando di fuoco.

Si usa come la SUU-11: stazione su `FIRE`, `MSTR ARM` su `ON`, pulsante armi tenuto premuto. Spara 750 colpi al minuto: bastano per 24 secondi. Quello vero può arrivare a 1500, ma il manuale lo permette solo ai contenitori modificati.

> **NOTA**
> Per sparare tieni `BOMB ARM` su `SAFE`. Con `NOSE & TAIL` il cannone è in sicura e non spara. Con `TAIL` quello vero passa a 1500 colpi al minuto; nella mod resta a 750.

- Va solo sulle stazioni 2 e 4. Quando lo carichi, le stazioni accanto si svuotano; se poi ci metti un altro carico, il cannone si toglie.
- Limiti del manuale: 350 nodi, fuoco fra 0,5 e 4 g, sgancio fino a 250 nodi in volo livellato. La mod non li fa rispettare.
- Apri il fuoco entro 2000 piedi dal bersaglio: è la portata utile.

> **ATTENZIONE**
> Il GPU-2/A cade solo con la maniglia `EMER ST JETT`. Con `DROP` e con `STORES EMER REL` resta a bordo.

## Le bombe

```checklist
Bombe Mk 81, Mk 82 e CBU-55
Reticolo .. ACCESO
MIL DEPRESSION .. MK 81-82: 265 A 30°, 185 A 45°
SEAT ADJUST .. UP FINCHÉ VEDI IL PUNTO
# CBU-55 livellata: FLIR FWD, 25° a 1000 ft
BOMB ARM .. NOSE & TAIL
Stazioni volute .. DROP
MSTR ARM .. ON
Pulsante armi (RAlt + Space) .. PREMI
Stazioni .. SAFE
BOMB ARM .. SAFE
MSTR ARM .. OFF
```

Cade una bomba da ogni stazione su `DROP`, una ogni 0,05 secondi (stima). Prima le ali, poi dall'esterno all'interno: 1, 5, 2, 4, 3. Con una CBU-55 sulla 2 o sulla 4 la 3 va prima di loro. L'ordine è documentato per Mk 81 e CBU-55, per il resto è una stima.

Per sganciarne una sola, metti su `DROP` una sola stazione. Il manuale vuole le Mk 81 e Mk 82 una o due alla volta, le CBU-55 una alla volta.

| `BOMB ARM` | Che cosa succede |
|---|---|
| `NOSE & TAIL` | La bomba esplode. |
| `TAIL` | Le Mk 81 e Mk 82 cadono ma non esplodono. La CBU-55 esplode. |
| `SAFE` | La bomba cade ma non esplode. |

`TAIL` arma solo la spoletta di coda, e le nostre Mk 81 e Mk 82 hanno quella nel naso. Se ne monti a mano una di coda, nella mod `TAIL` non la arma lo stesso: usa sempre `NOSE & TAIL`.

La CBU-55 è una bomba aerosol: si apre 1 secondo dopo lo sgancio (stima) e libera tre bombe più piccole, col paracadute. Portala in volo livellato. DCS non ha l'effetto aria-combustibile: ogni bomba è un'esplosione normale, equivalente a 65 kg (stima).

### Quota e spoletta

La bomba si arma mentre cade. Se la sganci troppo bassa arriva a terra e non esplode.

- **Carichi pronti 10 e 11**: spoletta M904E4 a 8 secondi (stima: è la regolazione dei Marines, quella venezuelana e filippina non l'abbiamo trovata). In volo livellato la bomba si arma dopo circa 1015 piedi di caduta.
- **Bomba montata a mano**: DCS mette 4 secondi, circa 260 piedi. Mettine 8 nella schermata di riarmo: il manuale ammette i 4 secondi solo per le bombe frenate, e le nostre sono tutte lisce.
- **CBU-55**: sull'aereo vero le servono almeno 3,2 secondi di caduta, 1 per aprirsi e 2,2 per armare le tre bombe.

Le quote minime del manuale per la Mk 82 con la spoletta a 8 secondi:

| Attacco | A 200 nodi veri, ft | A 250 nodi veri, ft |
|---|---|---|
| Livellato | 1400 | 1229 |
| Picchiata 10° | 1900 | 1861 |
| Picchiata 20° | 2230 | 2473 |
| Picchiata 30° | 2690 | 3047 |
| Picchiata 45° | 3293 | 3798 |

Sono piedi sul livello del mare per un bersaglio a quota zero: aggiungi la quota del bersaglio. Valgono con una richiamata a 2 g dal volo livellato e a 3 g dalla picchiata. Il 1400 e il 1900 non servono ad armare la bomba ma a evitare le schegge: per questo a 200 nodi ci vuole più quota che a 250.

## Gli AIM-9

![Un AIM-9 appena partito: sotto l'ala sinistra resta solo la rotaia.](../img/08_missile_partito.jpg)

Servono a difenderti da un elicottero o da un aereo lento che ti trovi davanti.

```checklist
AIM-9
Stazione alare .. FIRE
MSTR ARM .. ON
# Ora senti il cercatore
Bersaglio .. DAVANTI AL MUSO
Tono .. CAMBIA: AGGANCIATO
Pulsante armi (RAlt + Space) .. PREMI
Stazione alare .. SAFE
MSTR ARM .. OFF
```

- A ogni pressione parte un missile solo, prima il sinistro (stima).
- Il missile parte anche se non ha agganciato. Aspetta il tono.
- Il tono arriva in cuffia solo con carrello su, `MSTR ARM` su `ON` e stazione alare su `FIRE`. Sul pannello ICS il pomello `MSL` dev'essere tirato (lo è già alla partenza); girandolo regoli il volume.
- Il raffreddamento del cercatore non è simulato: sull'aereo vero va acceso almeno 1 minuto prima del lancio. Manca anche il pannello dei missili, con `SELECT`, `TONE VOL` e `COOLANT`.
- Un AIM-9 non si può sganciare, nemmeno in emergenza.

## I bengala SUU-25

Ogni contenitore porta otto LUU-2: luci col paracadute, per vedere il terreno di notte.

```checklist
Bengala SUU-25
Quota .. NON OLTRE 3000 FT SUL TERRENO
Stazioni con il SUU-25 .. FIRE
MSTR ARM .. ON
Pulsante armi (RAlt + Space) .. PREMI
# Una luce per stazione a ogni pressione
Stazioni .. SAFE
MSTR ARM .. OFF
```

La luce deve spegnersi a 1000 piedi dal suolo o più in basso: se sganci più in alto, brucia lontano da ciò che vuoi vedere.

> **ATTENZIONE**
> Se metti la stazione su `DROP`, cade tutto il contenitore con dentro i bengala.

## I serbatoi

Il travaso si fa con le tre levette `EXT FUEL TRANS`: `LAlt + 1` il sinistro, `LAlt + 2` il centrale, `LAlt + 3` il destro. Il resto è in [Sistemi](04_sistemi.md).

```checklist
Sgancio di un serbatoio
EXT FUEL TRANS .. OFF
Stazione del serbatoio .. DROP
MSTR ARM .. ON
Pulsante armi (RAlt + Space) .. PREMI
Stazione .. SAFE
MSTR ARM .. OFF
```

Nello stesso modo sganci un lanciatore, pieno o vuoto. Se provi a sparare con un carico che non spara, un messaggio in inglese ti dice di usare `DROP`.

## Sgancio d'emergenza

![Che cosa sgancia ciascuno dei due comandi.](../img/08_emergenza_it.svg){.larga}

| | `STORES EMER REL` | `EMER ST JETT` |
|---|---|---|
| Dov'è | Pulsante rosso, in alto a sinistra sul cruscotto | Maniglia sul piantone centrale |
| `MSTR ARM` | non serve | non serve |
| Corrente | batteria | nessuna |
| A terra | no | sì |
| Che cosa cade | Le cinque stazioni della fusoliera e le ali. Non gli AIM-9 e i GPU-2/A. | Le stazioni 1, 2, 4 e 5 |

> **ATTENZIONE**
> `EMER ST JETT` funziona anche al parcheggio. Non toccarla per prova.

### Bombe armate o inerti

Con tutti e due i comandi le bombe cadono **armate** se ci sono tutte e tre queste cose:

- `MSTR ARM` su `ON`;
- carrello su e un generatore acceso;
- `BOMB ARM` su `NOSE & TAIL`; per la CBU-55 basta `TAIL`.

Escono una alla volta, 0,05 secondi l'una dall'altra (stima). Se ne manca una cadono inerti, tutte insieme: è il caso della maniglia tirata senza corrente. Tutti gli altri carichi cadono sempre inerti.

> **SUGGERIMENTO**
> Vuoi solo alleggerirti? Prima `BOMB ARM` su `SAFE`, poi sgancia.

> **ATTENZIONE**
> Sull'aereo vero anche una bomba inerte può esplodere all'impatto: si sgancia lontano dalle truppe e sopra la quota minima. La mod non lo simula.

Se uno sponsone è colpito, le sue stazioni non rispondono più ai comandi elettrici, `STORES EMER REL` compreso (stima). La maniglia funziona lo stesso, e le bombe di quel lato cadono inerti.

## Le contromisure AN/ALE-39

L'aereo porta 30 cartucce di chaff, contro i radar, e 30 bengala, contro i missili a guida infrarossa. La divisione a metà è una stima.

```checklist
Prima di entrare in zona
PWR .. ON
CHF .. S
FLR .. S
Contatori .. LEGGI 30 E 30
```

| Comando | Tasto |
|---|---|
| `PWR`, acceso / spento | `LShift + Insert` |
| Lancia chaff | `Insert` |
| Lancia bengala | `Delete` |
| `SALVO FLARE`, avvia e ferma, solo in volo | `LShift + Delete` |

![Che cosa parte, e quando, con ogni programma.](../img/08_ale39_it.svg){.larga}

- Su `O` il canale è spento.
- Su `CHF` il modo `P` lancia 8 cartucce, il modo `S` una.
- L'interruttore su `OFF` ferma un programma già partito.
- Il canale `JMR` non fa niente e segna sempre 00.
- I programmi sono fissi (stima): sull'aereo vero li regola il personale di terra.

Ad aereo freddo tutto nasce spento; ad aereo acceso trovi l'interruttore su `PWR` e i due modi su `S`. `INITIATE` c'è anche al posto posteriore.

## I carichi storici

![Dodici carichi pronti nell'editor e nella schermata di riarmo.](../img/08_carichi_it.svg){.larga}

La mod ha solo armi che un Bronco ha portato davvero in servizio e che un manuale del D ammette. Quando la fonte non dice in quale stazione, la divisione è una stima.

| N. | Carico | Carburante max | Fonte |
|---|---|---|---|
| 1 | Zuni WP (1), razzi 2,75" WP (5), 150 gal, un AIM-9L | pieno | [A] |
| 2 | Zuni WP (1 e 5), 150 gal, due AIM-9M | 69 % | [A] |
| 3 | Zuni WP (1 e 5), razzi illuminanti (4), 150 gal, un AIM-9L | 71 % | [A] |
| 4 | Razzi 2,75" WP (1 e 5) e HE (2 e 4), 150 gal | pieno | [A] [B] |
| 5 | SUU-25 (1 e 5), razzi 2,75" WP (2 e 4) | pieno | [A] |
| 6 | Tre serbatoi, per i trasferimenti | 94 % | [A] |
| 7 | Razzi 2,75" HE, SUU-11, Zuni HE sotto le ali | pieno | [C] [D] |
| 8 | LAU-61, Zuni HE, SUU-11 | 62 % | [C] |
| 9 | Tre CBU-55, Zuni HE sotto le ali | 85 % | [C] |
| 10 | Mk 81, razzi 2,75" HE, 150 gal | pieno | [E] |
| 11 | Quattro Mk 82, razzi 2,75" HE sotto le ali | pieno | [F] |
| 12 | Due GPU-2/A (2 e 4) | pieno | [G] |

La colonna del carburante dice quanto pieno interno caricare per non passare le 14 444 libbre, coi serbatoi esterni pieni. Un carico pronto non può farlo da solo: te lo ricorda il nome, per esempio `fuel max 69%`. Nel carico 3 la fonte ha il serbatoio da 230 galloni; il 150 è una scelta nostra, per il peso.

![Il carico della prova in DCS: Zuni sulle stazioni 1 e 5, SUU-11 sulle 2 e 4, CBU-55 al centro, AIM-9 sotto le ali. È un carico di collaudo, non storico.](../img/08_carico_da_sotto.jpg){.piccola}

Quanto è sicuro che l'arma sia stata usata:

| Certezza | Armi |
|---|---|
| Alta | M60C, Zuni HE, razzi 2,75", SUU-11, AIM-9 (portati; il lancio non risulta), serbatoi |
| Media | Zuni WP, razzi illuminanti, LAU-61, CBU-55, Mk 81, Mk 82 |
| Medio-bassa | GPU-2/A |
| Bassa | SUU-25 |

## Che cosa non è simulato

- **Le schegge** delle bombe: c'è solo lo scoppio.
- **La nube aria-combustibile** della CBU-55.
- **Il raffreddamento degli AIM-9** e il loro pannello.
- **Le spolette elettriche**: la schermata di riarmo di DCS le offre, ma l'OV-10 non può usarle. Lascia la M904E4.
- **La spoletta di coda**: `TAIL` non guarda quale spoletta hai montato.
- **I limiti dei carichi** e il consumo delle canne: li rispetti tu.

## Che cosa è stato provato in DCS

| Provato | Risultato |
|---|---|
| Con `MSTR ARM` su `OFF` | Non spara niente |
| Mitragliatrici, circa 2,5 secondi | 92 colpi in meno |
| LAU-68 da sponsoni e ali, Zuni dagli sponsoni | Raffica completa |
| SUU-11, GPU-2/A, CBU-55, Mk 81, Mk 82, serbatoio centrale | Partono e si fermano come devono |
| Zuni, SUU-25, razzi illuminanti e fumogeni | Scoppio, luce e fumo dove devono |
| Danni sul bersaglio | Vedi la tabella degli scoppi |
| Due AIM-9 | Prima il sinistro, poi il destro |
| `STORES EMER REL` | Stazioni vuote |
| Chaff e bengala, uno per tipo | Contatori da 30 a 29 |

Sganci: con due Mk 82 sia `STORES EMER REL` sia `EMER ST JETT` le buttano armate con `NOSE & TAIL` e inerti con `SAFE`. Una sola pressione fa uscire tutte le bombe selezionate, a circa 0,06 s l’una dall’altra, prima le esterne. Con la spoletta a 8 secondi, in volo livellato, da 700 ft la Mk 82 non esplode e da 1300 ft sì. Anche inerte, DCS fa un po’ di danno a chi è lì vicino.

Non ancora provati: LAU-61; serbatoi da 230 e da 100 galloni; colpo singolo dei razzi e tono dell'AIM-9 a orecchio; `INTL GUNS` da un lato solo e `BOMB ARM` su `TAIL`; i programmi dell'AN/ALE-39.

## Fonti

- Pannelli e comandi delle armi: NAVAIR 01-OV10D-1, pag. da 8-1 a 8-5.
- Limiti e pesi delle stazioni: NAVAIR 01-OV10D-1, pag. da 1-64 a 1-70 e tavola FO-5. Per i piloni alari il manuale dà 750 lb a pag. 1-64 e 600 lb a pag. 8-1: la figura riporta 750.
- AN/ALE-39: NAVAIR 01-OV10D-1, pag. da 7-16 a 7-20.
- Mirino: NWP 55-6-OV10A/D Vol. I, pag. 1-5.
- Mil: nostri, calcolati con la balistica di DCS e controllati in volo il 29/12/2026. Asse del mirino e del FLIR, e bombe col FLIR: NWP 55-6-OV10A/D Vol. I, pag. da 12-9 a 12-11.
- Picchiate, quote, velocità d'attacco, posizione del punto, vento e bersagli in moto: NWP 55-6-OV10A/D Vol. I, pag. da 3-1 a 3-6. Pop-up: pag. 3-9. Razzi a parabola: pag. 3-10. Quota dei bengala: pag. 3-11. Raffiche delle mitragliatrici: pag. 3-8, 3-9 e 4-18.
- Limiti dei carichi: NWP 55-6-OV10A/D Vol. I, pag. da A-3 a A-8; per la SUU-11, che nel 1992 non c'è più, NAVAIR 01-OV10D-1, pag. 1-69. Peso del serbatoio da 230 galloni: pag. A-9, dalla tavola dell'OV-10A. Distanze dalle truppe: pag. 10-72.
- Bombe: ordine di sgancio da NAVAIR 01-OV10D-1, pag. 1-65 e 1-66; spolette da NWP 55-6-OV10A/D Vol. I, pag. 4-28, 4-49, 4-54, 4-59, 4-72, 4-79 e 4-80; quote minime della Mk 82, pag. 4-70; `BOMB ARM`, pag. 1-1 e 4-35; bombe armate in emergenza, pag. 1-5; bombe inerti che possono esplodere, pag. 4-28 e 4-44. La caduta di 1015 e di 260 piedi è un nostro conto.
- Zuni WP: pag. 4-7. Portata del GPU-2/A: pag. 4-20. Raffreddamento degli AIM-9: pag. 1-7. Stesso volume.
- Lanciatori e cadenze: NWP 55-6-OV10A/D Vol. I, pag. da 4-12 a 4-16; mitragliatrici, fig. 4-10.
- [A] dstorm.eu, carichi dell'OV-10 in Desert Storm.
- [B] ov10squadron.com, "Ghost Riders Bronco Revival"; Project CHECO, 1969; NWP 55-6-OV10A/D, appendice A.
- [C] blackpony.org, storia di VAL-4.
- [D] laststandonzombieisland.com, "Black Ponies at 50", 2019.
- [E] fdra-aereo.blogspot.com, Venezuela 1992, 2013.
- [F] key.aero, la battaglia di Marawi.
- [G] OV-10 Bronco Association, VMO-2 in Vietnam dal febbraio 1970: letta solo nel riassunto di un motore di ricerca. Due contenitori per aereo: stima.
- GPU-2/A: stazioni, pesi e sgancio da NWP 55-6-OV10A/D Vol. I, appendice A; limiti e cadenza anche da NAVAIR 01-OV10D-1, pag. 1-69. Lunghezza e diametro da pag. 4-20 dello stesso volume; sicura e cadenza con `BOMB ARM` da pag. 1-1.
