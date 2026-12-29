# Vano di carico, truppe e porte

![Il portellone posteriore aperto](../img/11_apertura.jpg){.apertura}

Dietro l’osservatore c’è un vano lungo circa due metri e mezzo, che può ospitare sei soldati o fino a 600 kg di cassette.

Il portellone è la coda della fusoliera: si apre di lato, in un pezzo solo, con un tasto.

> **IN BREVE**
> - Portellone: `RAlt + C`, solo con l’aereo fermo a terra. Il movimento dura cinque secondi.
> - Porte dell’abitacolo: `LCtrl + C` le chiude o le apre tutte e quattro.
> - Imbarco e sbarco: menu radio, voce `Airborne Troops`, a portellone aperto.
> - Cinque soldati pesano 450 kg: ricalcola la velocità di decollo.
> - Per smontare il portellone a terra: `RAlt + RShift + C`. Senza portellone il FLIR resta spento.
> - Il lancio in volo dei paracadutisti **non funziona ancora**: è in sviluppo.
> - Il lancio di casse e rifornimenti non è disponibile.

## Il vano

![1, il vano. 2, il portellone: nella vista di fianco è chiuso, in quella da sopra è aperto, contro la trave sinistra](../img/11_vano.jpg){.larga}

| Dato | Valore |
|---|---|
| Misure utili, dal manuale vero | 105 x 30 x 39 in |
| Lunghezza nel modello | 92 in |
| Carico massimo nella mod | 600 kg |
| Soldati | 6 |
| Peso di un soldato in DCS | 90 kg |

![Quanto ci sta](../img/11_capienza_it.svg){.larga}

L’aereo vero poteva portare molto di più, fino a 3200 libbre. Il limite della mod è più basso: 600 kg, cioè sei uomini da 100 kg, il peso a testa con cui fa i conti l’editor di DCS. In gioco un soldato ne pesa 90, quindi sei uomini arrivano a 540 kg.

## Aprire e chiudere il portellone

```checklist
Portellone di carico
Aereo .. FERMO
Freno di parcheggio .. TIRATO
Motore sinistro, se le truppe sono vicine .. SPENTO
`RAlt + C` .. APRE
Spia `DOOR OPEN` .. ACCESA
Truppe o carico .. A BORDO
`RAlt + C` .. CHIUDE
Spia `DOOR OPEN` .. SPENTA
```

Il portellone ruota di 90 gradi verso sinistra in circa 5 secondi (stima). Si muove solo con le ruote a terra e l’aereo fermo. Se parti mentre il portellone si muove, resta dov’è e la spia te lo ricorda.

![Chiuso](../img/11_chiuso.jpg)

![Aperto, a terra](../img/11_aperto.jpg)

> **ATTENZIONE**
> Non decollare con `DOOR OPEN` accesa. L’aereo vibra e i flap possono danneggiarsi. Se te ne accorgi in volo, segui [questa procedura](10_emergenze.md#portellone-aperto-in-volo).

## Truppe

Nell’editor di missione metti le truppe vicino all’aereo e dai loro il compito di imbarcarsi. Al tuo aereo assegna il compito `Transport`.

Poi, a terra e vicino alle truppe:

1. Fermati e tira il freno di parcheggio.
2. Apri il portellone con `RAlt + C`.
3. Apri il menu radio con `RAlt + \`.
4. Scegli `Airborne Troops`, poi `Embark` e `Embarking` per l’imbarco, oppure `Disembark` e `Disembark` per lo sbarco. Infine scegli il gruppo.
5. Aspetta che finiscano.
6. Chiudi il portellone.

Si sale e si scende solo a portellone aperto. Allo sbarco i soldati si dispongono in fila sulla destra dell’aereo.

![Cinque soldati appena sbarcati](../img/11_sbarco.jpg)

> **NOTA**
> L’imbarco e lo sbarco di cinque soldati sono stati provati in DCS con comandi automatici, sempre con l’aereo fermo a terra: il peso è salito di 449 kg e poi è tornato quello di prima. Il volo con i soldati a bordo, il compito nell’editor e il menu `Airborne Troops` usati a mano devono ancora essere provati. I soldati a bordo non si vedono.

## Lancio dei paracadutisti

> **ATTENZIONE**
> Il lancio in volo **non funziona ancora**. Come si è visto nelle prove, DCS non fa uscire nessuno dall’aereo del giocatore e gli uomini restano a bordo. A terra, da fermo, scendono regolarmente. È in preparazione un sistema proprio della mod per lanciare qualunque squadra. Quella che segue è la procedura vera, che servirà quando il lancio sarà disponibile.

Si lancia **senza portellone**: va smontato a terra, prima di partire. Aprirlo in volo è un’emergenza, non un modo per lanciare.

```checklist
Preparazione al lancio, a terra
Serbatoio ventrale .. SMONTATO
Aereo .. FERMO
Freno di parcheggio .. TIRATO
`RAlt + RShift + C` .. SMONTA
Messaggio di portellone smontato .. LETTO
Paracadutisti .. A BORDO
Decollo, se la pista basta .. FLAP 0
```

Lo smontaggio richiede circa 15 secondi (stima): il portellone prima si apre, poi sparisce. Lo stesso tasto lo rimonta, sempre da fermo. In alternativa, nell’editor di missione spunta `Cargo Door Removed` fra le proprietà dell’aereo.

| In volo senza portellone | Valore |
|---|---|
| Velocità massima | 300 nodi |
| Velocità di lancio | 100-110 nodi, livellato |
| Con fune di vincolo, mai lanciare sopra | 130 nodi |
| Quota minima con fune di vincolo | 700 ft dal suolo |
| Quota minima in caduta libera | 1500 ft dal suolo |

**Il FLIR non funziona.** Il suo convertitore, l’inseguitore video e gli interruttori stanno nel portellone: quando manca, sullo schermo compare `FLIR OFF: CARGO DOOR REMOVED`. Il FLIR torna a funzionare quando rimonti il portellone, ma il sensore deve raffreddarsi di nuovo.

La spia `DOOR OPEN` resta accesa (stima). Peso, baricentro e resistenza senza portellone non cambiano nella mod, perché non sono stati trovati dati.

> **NOTA**
> Nella mod la squadra da lancio è di tre paracadutisti, per scelta: il manuale tattico ne dà quattro più un accompagnatore.
>
> L’OV-10D di questa mod probabilmente non lanciava paracadutisti. Il suo manuale parla solo di carico. La procedura viene dal manuale tattico del 1992, che copre OV-10A e OV-10D e, sugli aerei rimodernati, di solito chiamati D+, fa riporre i cavi del FLIR. Se il lancio arriverà nella mod, sarà una libertà rispetto all’aereo vero.

## Peso e decollo

Cinque soldati aggiungono circa 1000 libbre. Nella prova a terra il baricentro non si è quasi spostato. Controlla due cose:

- **Peso.** Con il pieno e le armi puoi superare le 14 444 libbre: in quel caso togli carburante o carichi.
- **Velocità.** Ogni 1000 libbre in più alzano la velocità di decollo di 5-8 nodi con flap 20. Usa le tabelle del [capitolo 5](05_procedure.md#decollo-normale).

Sul beccheggio aspettati poco effetto: se serve, correggi con il trim.

## Le porte dell’abitacolo

Le porte sono quattro: due per il pilota, due per l’osservatore. Ognuna ha la sua maniglia: con il mouse, il clic destro apre la porta e il sinistro la chiude. `LCtrl + C` le chiude tutte se almeno una è aperta; altrimenti le apre tutte.

![Le quattro maniglie, viste da sopra. 1 e 2: davanti, sinistra e destra. 3 e 4: dietro, sinistra e destra](../img/11_porte_quando.jpg)

| Dove sei | Aprire | Chiudere |
|---|---|---|
| A terra, sotto 30 nodi | sì | sì |
| A terra, più veloce | no | sì |
| In volo, fino a 90 nodi | no | sì |
| In volo, più veloce | no | no |

Se una porta non può muoversi, la maniglia torna al suo posto da sola.

![Le quattro porte aperte](../img/11_porte.jpg)

![La porta anteriore destra vista in DCS](../img/11_porta_dcs.jpg)

Con la partenza a freddo trovi le porte già aperte. L’avviamento automatico le chiude quando i due motori sono in moto. Se avvii a mano, chiudile tu prima di rullare.

> **NOTA**
> La spia `DOOR OPEN` riguarda solo il portellone di carico. Le porte dell’abitacolo si controllano a occhio.

## Fonti

- Misure del vano, portellone, spia: NAVAIR 01-OV10D-1, pagine 1-47 e 5-14.
- Trasporto di truppe: NAVAIR 01-60GCB-1, per l’OV-10A, pagina 1-4.
- FLIR nel portellone: NAVAIR 01-OV10D-1, pagine 1-25, 1-27 e 8-7.
- Lancio dei paracadutisti: NWP 55-6-OV10A/D del 1992, pagine da 10-95 a 10-100.
- Tempi, limiti di velocità delle porte e capienza: codice della mod 0.3.2. Peso dei soldati: prova in DCS e editor di missione.
