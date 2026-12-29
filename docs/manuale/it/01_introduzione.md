# Introduzione

![L’OV-10D in virata](../img/01_apertura.jpg){.apertura}

L’OV-10D Bronco vola basso e lento, vede di notte e atterra dove altri non arrivano. Ha due turboeliche, due posti e un sensore a infrarossi sotto il muso.

Questa mod lo porta in DCS World. Modello 3D, abitacolo, modello di volo e suoni sono stati realizzati da zero.

> **IN BREVE**
> - È un OV-10D dei Marines, con FLIR e telemetro laser.
> - Si pilota dal posto davanti. Con `2` passi al posto dietro, dove però non può salire un altro giocatore.
> - Le leve di condizione sono la novità principale da imparare: `T.O./LAND` per decollare e atterrare, `NORMAL FLIGHT` per tutto il resto.
> - Dei 202 comandi dell’abitacolo, 158 funzionano davvero, 16 in parte, 16 solo con SRS, 12 si muovono soltanto.
> - È una versione di prova, la 0.3.1. I limiti noti sono in questo capitolo e nel capitolo 13.

<!-- Il conteggio dei comandi non si scrive a mano: python -X utf8 tools/count_controls.py --scrivi rifà la riga qui sopra, quella inglese e le figure 01_stato. -->

> **ATTENZIONE**
> Solo per simulazione. I numeri vengono in parte da manuali veri, ma il testo descrive una mod per un gioco: non usarlo mai su un aereo vero.

## L’aereo in due parole

Il Bronco è nato per stare sopra le truppe a terra: trova il bersaglio, lo segna, chiama gli altri aerei e intanto si difende.

Per lavorare anche al buio, la versione D aggiunge una torretta girevole con telecamera a infrarossi e laser. Ha inoltre motori più potenti e scarichi schermati contro i missili a guida termica.

![Parcheggiato, con le eliche ferme. La torretta è la sfera scura sotto il muso](../img/01_a_terra.jpg)

![In volo in DCS](../img/01_in_dcs.jpg)

## Com’è fatto

| Dato | Valore |
|---|---|
| Equipaggio | pilota e osservatore |
| Motori | due T76-G-420/421, 1040 shp l’uno |
| Apertura alare | 40 ft |
| Lunghezza, senza tubo di Pitot | 42 ft 3 in |
| Peso massimo al decollo | 14 444 lb |
| Carburante interno | 1622 lb, in cinque serbatoi alari |
| Velocità massima, con o senza carichi | 350 kt indicati |
| Armi fisse | quattro M60C, 500 colpi l’una |
| Punti d’attacco | sette: `L`, 1, 2, 3, 4, 5, `R` |

![Le parti principali, viste di fianco, di fronte e dall'alto. La lunghezza non comprende il tubo di Pitot](../img/01_anatomia.jpg){.larga}

| N. | Parte | N. | Parte |
|---|---|---|---|
| 1 | Torretta AN/AAS-37, con FLIR e laser | 6 | Due T76-G da 1040 shp, eliche controrotanti |
| 2 | Posto del pilota | 7 | Due travi e due derive |
| 3 | Posto dell'osservatore | 8 | Ala: due piloni esterni e cinque serbatoi |
| 4 | Sponsoni: quattro M60C e le stazioni 1, 2, 4 e 5 | 9 | Stazione 3, al centro sotto la fusoliera |
| 5 | Vano di carico; il portellone è il cono di coda | 10 | Piano di coda fra le due derive |

Le prestazioni complete sono nel [capitolo 6](06_volo.md).

## Che cosa simula la mod

![Che cosa funziona, che cosa è semplificato, che cosa manca](../img/01_stato_it.svg){.larga}

Il principio è semplice: se un interruttore fa qualcosa sull’aereo vero, deve farlo anche qui. Se nella mod non ha effetto, di solito il suggerimento del mouse lo segnala con `(no function)`. L’elenco completo è nel [capitolo 13](13_appendici.md#limiti-noti).

Il modello di volo è stato confrontato con i dati pubblicati. Quando un dato non esiste, la mod usa una stima, indicata nel manuale con "(stima)".

## Che cosa la mod non simula

- **Il secondo giocatore.** Il posto dietro è completo, ma puoi usarlo solo tu, cambiando posto.
- **Le interrogazioni dell’IFF.** Il pannello funziona, ma DCS non ha un transponder: i codici li vede solo [SRS](07_radio_navigazione.md#iff).
- **Il cifratore vocale.** I due pannelli `KY 28` sono solo disegnati.
- **Il laser come guida per le bombe.** Serve solo a misurare la distanza, e il calcolo suppone un terreno piano.
- **L’inseguimento di un veicolo.** Il sensore resta fisso su un punto del suolo, non su un oggetto che si muove.
- **Ghiaccio e mancanza di ossigeno.** Puoi salire in quota senza maschera: non ha conseguenze.
- **Gli interruttori termici.** Sono solo disegnati, tranne `NO. 3 INV`, che alimenta il sensore.
- **I flap asimmetrici e l’avaria di una sola gamba del carrello.**
- **Le spine di sicurezza dei sedili e il generatore di fumo.**

> **NOTA**
> Con un motore solo la mod è più generosa dell’aereo vero: sale meglio e resta governabile anche a qualche nodo in meno. I confronti sono nel [capitolo 13](13_appendici.md).

## I due posti

Premi `1` per il posto del pilota e `2` per quello dell’osservatore. Il cambio è immediato.

Dietro trovi lo schermo grande del FLIR, i comandi del sensore e gli strumenti di base. Se voli da solo non sei obbligato ad andarci: dal suo pannello il pilota può puntare la torretta diritta in avanti.

![Il posto dell’osservatore, con lo schermo del FLIR a sinistra](../img/01_osservatore.jpg)

## Livree, compiti e carichi

La mod comprende due livree: la mimetica a tre toni dei Marines e un grigio uniforme. Puoi installarne altre dalla pagina `Livree` dell’updater.

Nell’editor di missione l’aereo accetta cinque compiti: controllore aereo avanzato, ricognizione, appoggio ravvicinato, attacco al suolo e trasporto. Trovi già pronti 12 carichi storici, descritti nel [capitolo 8](08_armamento.md).

![La livrea grigia](../img/01_livrea_grigia.jpg)

## Come si legge questo manuale

- I testi dei pannelli sono in inglese e in maiuscolo, come nell’abitacolo: `CONDITION`, `T.O./LAND`.
- I tasti sono scritti come nel gioco: `RShift + K`.
- Le procedure sono in riquadri a lista. In volo ne trovi un riassunto di 6 pagine nella kneeboard: `RShift + K`.
- Le velocità sono in nodi indicati, le quote in piedi, i pesi in libbre e le temperature in gradi Celsius.
- Ogni sigla è spiegata nel glossario del [capitolo 13](13_appendici.md#glossario).

> **SUGGERIMENTO**
> È il tuo primo volo? Leggi il [capitolo 2](02_installazione.md) per assegnare gli assi, poi [avviamento automatico](05_procedure.md#avviamento-automatico) e [atterraggio normale](05_procedure.md#atterraggio-normale). Il resto può aspettare.

## Fonti

- Dimensioni, pesi, motori, velocità massima: NAVAIR 01-OV10D-1, sezione 1.
- Conteggio dei comandi: codice della mod, con `tools/count_controls.py`.
