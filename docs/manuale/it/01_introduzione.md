# Introduzione

![L’OV-10D in virata](../img/01_apertura.jpg){.apertura}

L’OV-10D Bronco vola basso e lento, vede di notte e atterra dove altri non arrivano. Due turboeliche, due posti, un sensore a infrarossi sotto il muso.

Questa mod lo porta in DCS World scritto da zero: modello 3D, abitacolo, modello di volo e suoni sono nostri.

> **IN BREVE**
> - È un OV-10D dei Marines, con FLIR e telemetro laser.
> - Voli tu al posto davanti. Al posto dietro puoi passare con `2`, ma non può salirci un altro giocatore.
> - Le leve di condizione sono la cosa nuova da imparare: `T.O./LAND` per decollare e atterrare, `NORMAL FLIGHT` per tutto il resto.
> - Dei 202 comandi dell’abitacolo, 158 funzionano davvero, 16 in parte, 16 solo con SRS, 12 si muovono soltanto.
> - È una versione di prova, la 0.3.1. I limiti noti sono scritti qui e nel capitolo 13.

<!-- Il conteggio dei comandi non si scrive a mano: python -X utf8 tools/count_controls.py --scrivi rifà la riga qui sopra, quella inglese e le figure 01_stato. -->

> **ATTENZIONE**
> Solo per simulazione. I numeri vengono in parte da manuali veri, ma il testo descrive una mod per un gioco: non usarlo mai su un aereo vero.

## L’aereo in due parole

Il Bronco nasce per stare sopra le truppe a terra. Trova il bersaglio, lo segna, chiama gli altri aerei e intanto si difende.

La versione D aggiunge quello che serve al buio: una torretta girevole con telecamera a infrarossi e laser, motori più potenti e scarichi schermati contro i missili a guida termica.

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
| 4 | Sponson: quattro M60C e le stazioni 1, 2, 4 e 5 | 9 | Stazione 3, al centro sotto la fusoliera |
| 5 | Vano di carico; il portellone è il cono di coda | 10 | Piano di coda fra le due derive |

Le prestazioni complete sono nel [capitolo 6](06_volo.md).

## Che cosa simula la mod

![Che cosa funziona, che cosa è semplificato, che cosa manca](../img/01_stato_it.svg){.larga}

Il principio è semplice: se un interruttore fa qualcosa sull’aereo vero, deve farlo anche qui. Dove non ci siamo riusciti, di solito il suggerimento del mouse lo dice con `(no function)`. L’elenco completo è nel [capitolo 13](13_appendici.md#limiti-noti).

Il modello di volo è confrontato con i dati pubblicati. Dove un dato non esiste c’è una stima, e nel manuale la riconosci dalla parola "(stima)".

## Che cosa la mod non simula

- **Il secondo giocatore.** Il posto dietro è completo, ma lo usi solo tu, cambiando posto.
- **Chi ti interroga con l’IFF.** Il pannello lavora, ma DCS non ha un trasponditore: i codici li vede solo [SRS](07_radio_navigazione.md#iff).
- **Il cifratore vocale.** I due pannelli `KY 28` sono solo disegnati.
- **Il laser come guida per le bombe.** Misura la distanza e basta. La misura suppone un terreno piano.
- **L’inseguimento di un veicolo.** Il sensore tiene un punto del suolo, non un oggetto che si muove.
- **Ghiaccio e mancanza di ossigeno.** Puoi salire senza maschera: non succede nulla.
- **Gli interruttori termici.** Sono disegnati. Fa eccezione `NO. 3 INV`, che alimenta il sensore.
- **I guasti di flap asimmetrici e di una gamba sola del carrello.**
- **Le spine di sicurezza dei sedili e il generatore di fumo.**

> **NOTA**
> Con un motore solo la mod perdona più dell’aereo vero: sale meglio e resta governabile qualche nodo più lenta. I confronti sono nel [capitolo 13](13_appendici.md).

## I due posti

Premi `1` per il posto del pilota e `2` per quello dell’osservatore. Il cambio è immediato.

Dietro trovi lo schermo grande del FLIR, i comandi del sensore e gli strumenti di base. Per un volo da solo non sei obbligato ad andarci: il pilota può comandare la torretta in avanti dal suo pannello.

![Il posto dell’osservatore, con lo schermo del FLIR a sinistra](../img/01_osservatore.jpg)

## Livree, compiti e carichi

Nella mod ci sono due livree: la mimetica a tre toni dei Marines e un grigio uniforme. Altre si installano dalla pagina `Livree` dell’updater.

Nell’editor di missione l’aereo accetta cinque compiti: controllore aereo avanzato, ricognizione, appoggio ravvicinato, attacco al suolo e trasporto. Trovi già pronti 12 carichi storici, descritti nel [capitolo 8](08_armamento.md).

![La livrea grigia](../img/01_livrea_grigia.jpg)

## Come si legge questo manuale

- I testi dei pannelli sono in inglese e in maiuscolo, come nell’abitacolo: `CONDITION`, `T.O./LAND`.
- I tasti sono scritti come nel gioco: `RShift + K`.
- Le procedure stanno in riquadri a lista. In volo la kneeboard li riassume in 6 pagine: `RShift + K`.
- Velocità in nodi indicati, quote in piedi, pesi in libbre, temperature in gradi Celsius.
- Ogni sigla è spiegata nel glossario del [capitolo 13](13_appendici.md#glossario).

> **SUGGERIMENTO**
> Primo volo? Leggi il [capitolo 2](02_installazione.md) per gli assi, poi [avviamento automatico](05_procedure.md#avviamento-automatico) e [atterraggio normale](05_procedure.md#atterraggio-normale). Il resto può aspettare.

## Fonti

- Dimensioni, pesi, motori, velocità massima: NAVAIR 01-OV10D-1, sezione 1.
- Conteggio dei comandi: codice della mod, con `tools/count_controls.py`.
