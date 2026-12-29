# Volo e prestazioni

![Il Bronco è lento, stabile e vira in poco spazio](../img/06_apertura.jpg){.larga}

Questo capitolo spiega che cosa sa fare l’aereo, a quali velocità e che cosa succede oltre i limiti. I numeri vengono dal modello di volo della mod; accanto, dove esiste, trovi il dato dell’aereo vero.

> **IN BREVE**
> - Salita: **130 nodi**. Crociera a 10 000 piedi: **160**. Massima in volo livellato: **259**, con l’aereo pulito a 10 000 lb, al livello del mare.
> - Carrello e flap 20 sotto **158** nodi, flap 40 sotto **130**. Mai oltre **350**.
> - Il peso conta: fra 10 000 e 14 000 lb lo stallo sale di 15 nodi.
> - Con un motore solo: **almeno 110 nodi** (130 a 14 000 lb) e flap su. Se non sali, sgancia i carichi.
> - Fino a **+4,5 g** in una richiamata diritta, **3,6 g** se nel frattempo rolli. Sopra 13 000 lb il primo limite cala: 4,2 g a 14 000.

## Velocità

![Il campo utile in ogni configurazione, a 12 000 lb](../img/06_velocita_it.svg){.larga}

### Le tue velocità secondo il peso

Le velocità sono in nodi indicati. Usa la riga del tuo peso o, se sei a metà fra due, quella più pesante.

| Peso, lb | Decollo, flap 20 | Decollo corto, flap 20 | Finale, flap 20 | Finale corto, flap 40 | Un motore, minima |
|---|---:|---:|---:|---:|---:|
| 10 000 | 80 | 76 | 87 | 74 | 110 |
| 11 000 | 85 | 82 | 94 | 78 | 115 |
| 12 000 | 91 | 88 | 101 | 82 | 120 |
| 13 000 | 98 | 94 | 108 | 86 | 125 |
| 14 000 | 106 | 100 | 115 | 89 | 130 |

> **NOTA**
> Sopra 13 000 lb l’aereo vero non dovrebbe atterrare: la riga 14 000 serve se devi rientrare subito.

### I limiti

| Limite | Valore | Se lo superi, nella mod |
|---|---|---|
| Velocità massima | 350 KIAS, 315 a 20 000 ft | Vibra. Dal 15% oltre ala e coda si logorano, dal 25% se ne stacca un pezzo (vedi sotto) |
| Carrello | 158 KIAS | Vibrazione. Nessun danno |
| Flap 20 | 158 KIAS | Vibrazione. Verso 193 un flap esterno si stacca (stima) |
| Flap 40 | 130 KIAS | Vibrazione. Verso 159 un flap esterno si stacca (stima) |
| Vento al traverso | 20 nodi | Resta sempre meno pedale |
| Peso al decollo | 14 444 lb | Corsa lunga, salita scarsa |
| Peso all’atterraggio | 13 000 lb | – |
| Discesa al contatto | 600 ft/min | Oltre 1200 si rovinano ruote e fusoliera; anche prima, se tocchi storto (stima) |
| Zero g o g negativi | 10 s | Cala l’olio, l’elica va verso la bandiera, poi il motore si spegne (tempi stimati) |
| Sgancio dei serbatoi | 150 KIAS, livellato | – |

### Se vai troppo veloce

- **Oltre 350 nodi** l’aereo vibra sempre di più. In quota il limite scende: 315 a 20 000 piedi.
- **Oltre 402** ali esterne e coda si logorano. In quota succede prima, perché la soglia è il 15% oltre il limite.
- **Oltre 437** si stacca un pezzo dell’ala o della coda in circa 4 secondi.
- **Con un flap in meno** l’aereo rolla da quella parte. Rallenta con dolcezza e tienilo diritto con la barra.

> **NOTA**
> I limiti sono quelli veri, le soglie di danno sono stimate. Tutto si ripara a terra; con l’invulnerabilità di DCS non succede niente. Nelle prove in DCS il pilota automatico usato per i collaudi (la mod non ne ha uno) ha perso un flap esterno a 195 nodi con flap 20 e a 161 con flap 40; in picchiata ha perso le ali esterne e l’equilibratore. Per questi danni, riparazione e invulnerabilità non sono ancora state provate in DCS.

## Stallo

![Velocità di stallo secondo peso, flap e potenza](../img/06_stallo_it.svg){.larga}

Il flusso delle eliche investe l’ala, quindi con potenza la velocità di stallo scende molto: a 10 000 lb e flap 40 passa da 68 a 48 nodi. È ciò che permette di usare piste corte, ma richiede attenzione: se togli potenza, quella portanza sparisce.

| Peso, lb | Pulito | Flap 20, carrello giù | Flap 40, carrello giù |
|---|---:|---:|---:|
| 8000 | 75 | 67 | 60 |
| 10 000 | 84 | 77 | 68 |
| 12 000 | 92 | 90 | 79 |
| 14 000 | 99 | 97 | 91 |

Le velocità sono in nodi indicati, con i motori al minimo, e sono misurate nella mod. I valori del manuale vero sono nel [capitolo 10](10_emergenze.md#stallo-e-vite).

### Come si riconosce e come se ne esce

- **Prima:** i pedali vibrano circa 4 nodi sopra lo stallo.
- **Durante:** il muso scende. Con i motori al minimo le ali restano quasi livellate.
- **Esci così:** barra avanti, manette avanti, ali livellate. Al banco, a 10 000 lb, si perdono circa 85 piedi con l’aereo pulito e circa 100 con flap 40.

> **ATTENZIONE**
> Con potenza e flap 40, tenere la barra indietro fa rovesciare l’aereo. Al banco, se la molli, l’aereo torna sotto controllo entro 3,5 secondi.

### Lo stallo in virata

![Più g tiri, più velocità serve per restare in volo](../img/06_stallo_virata_it.svg){.larga}

A 60 gradi d’inclinazione sei a 2 g: a 10 000 lb, con l’aereo pulito, lo stallo passa da 84 a 117 nodi.

### Vite

1. Manette al minimo.
2. Pedale tutto contrario alla rotazione.
3. Barra poco avanti, alettoni al centro.
4. Carrello e flap su.
5. Quando si ferma: pedali al centro e richiama con dolcezza.

> **ATTENZIONE**
> Se lasci fuori i flap, nella picchiata d’uscita superi la loro velocità limite. A 11 500 lb o più un flap esterno si stacca, soprattutto a 40; a 10 000 lb ci vai vicino.

Al banco ogni giro costa circa 460 piedi e, con questa manovra, l’aereo smette di girare in meno di un giro. Per tornare livellati, dall’inizio della rimessa, servono fra 1500 e 1750 piedi dopo tre giri e fra 3050 e 3200 dopo sei o più; il manuale vero dice circa 2500, senza precisare dopo quanti giri. Con un motore al massimo l’aereo esce più tardi.

In DCS il pilota automatico delle prove ha fatto una vite diritta di sei giri e una rovescia di tre, ed è uscito da entrambe in meno di un giro. Per tornare livellato, con una richiamata a 2,5 g, ha usato circa 3400 piedi dopo la prima e 3700 dopo la seconda. Tieni un margine di quota.

## Quanti g

![I limiti di g e che cosa succede oltre](../img/06_inviluppo_g_it.svg){.larga}

| Peso, lb | Limite | Oltre, l’ala può piegarsi | Oltre, l’ala si stacca |
|---|---:|---:|---:|
| 10 000 | 4,5 | 7,2 | 9,4 |
| 12 000 | 4,5 | 5,8 | 7,6 |
| 14 000 | 4,2 | 4,8 | 6,3 |

- **Oltre il limite** la cellula scricchiola e l’aereo trema.
- **Molto oltre** un’ala resta storta: perdi portanza da quel lato, fino al 20%.
- **Ancora oltre** si stacca una semiala esterna.

> **NOTA**
> I limiti d’uso sono quelli veri. Le soglie di danno sono una stima e, se stai rollando, calano di un quinto. Tutto si ripara a terra; con l’invulnerabilità di DCS non succede niente.

## Decollo

![Stacco in DCS: 84 nodi dopo 814 piedi, a 11 000 lb con flap 20](../img/06_stacco.jpg){.larga}

![Corsa e velocità secondo il peso](../img/06_decollo_it.svg){.larga}

| Peso, lb | Corsa, flap 0, ft | Aereo vero | Corsa, flap 20, ft | Aereo vero |
|---|---:|---:|---:|---:|
| 10 000 | 932 | 1087 | 640 | 630 |
| 11 000 | 1156 | 1350 | 820 | 785 |
| 12 000 | 1411 | 1650 | 1069 | 1070 |
| 13 000 | 1699 | 2015 | 1407 | 1443 |
| 14 000 | 2048 | 2430 | 1854 | 1970 |

I dati valgono al livello del mare, a 15 °C, senza vento e su pista dura e asciutta. Con il caldo e in quota la corsa si allunga, perché il motore rende meno.

> **NOTA**
> Senza flap la mod decolla in una corsa più corta del 14-16% rispetto all’aereo vero. Con flap 20 lo scarto resta entro il 6%, in più o in meno.

## Salita e quota

![Quanto sali e in quanto tempo](../img/06_salita_it.svg){.larga}

| Peso, lb | Rateo al mare, ft/min | Velocità migliore, KIAS | Tempo a 10 000 ft, min | Tangenza, ft | Tangenza vera, ft |
|---|---:|---:|---:|---:|---:|
| 10 000 | 4127 | 126 | 2,8 | 32 600 | 32 500 |
| 12 000 | 3238 | 130 | 3,7 | 28 050 | 28 100 |
| 14 000 | 2577 | 134 | 4,7 | 24 050 | 23 900 |

In pratica conviene salire fra 130 e 145 nodi: il rateo cambia poco e, con il muso più basso, vedi meglio davanti. Ricorda il limite di 30 minuti a potenza militare.

## Crociera

![Miglia per ogni 100 libbre di carburante](../img/06_crociera_it.svg){.larga}

| Quota, ft | Peso, lb | Velocità, KCAS | Consumo, lb/h | Miglia per 100 lb | Aereo vero |
|---|---:|---:|---:|---:|---:|
| mare | 10 000 | 160 | 561 | 28,5 | 28,1 |
| mare | 15 000 | 188 | 756 | 24,9 | 25,7 |
| 10 000 | 10 000 | 153 | 497 | 35,8 | 36,1 |
| 10 000 | 12 000 | 162 | 568 | 33,2 | 34,2 |
| 10 000 | 15 000 | 174 | 681 | 29,7 | 30,9 |
| 20 000 | 10 000 | 136 | 426 | 43,8 | 44,3 |
| 20 000 | 12 000 | 149 | 517 | 39,5 | 39,8 |
| 20 000 | 14 000 | 161 | 617 | 35,8 | 36,3 |

> **SUGGERIMENTO**
> Se hai poco carburante, sali: a 20 000 piedi fai il 54% di strada in più che al livello del mare. Se invece devi solo aspettare, vola a 110 nodi.

### Velocità massima

![Quota e carichi riducono la velocità massima](../img/06_velocita_massima_it.svg){.larga}

### Resistenza

![A quale velocità l’aereo incontra meno resistenza](../img/06_resistenza_it.svg){.larga}

Con l’aereo pulito a 10 000 lb la resistenza è minima a 113 nodi. Sotto questa velocità torna a salire: per volare più piano serve più potenza. Con flap 40 la curva sale di colpo.

## Discesa

| Leve, a 10 500 lb e manette al minimo | Velocità, KIAS | Discesa, ft/min |
|---|---:|---:|
| `T.O./LAND` | 130 | 1802 |
| `T.O./LAND` | 225 | 4389 |
| `NORMAL FLIGHT` | 225 | 3282 |

Per scendere in fretta metti le leve su `T.O./LAND` e le manette al minimo, e tieni 225 nodi: le eliche fanno da aerofreno.

## Atterraggio

![Finale corto in DCS, flap 40: contatto a 78 nodi, arresto in 736 piedi](../img/06_finale.jpg){.larga}

![Corsa con e senza inversione](../img/06_atterraggio_it.svg){.larga}

| Peso, lb | Corsa, flap 0, ft | Aereo vero | Corsa, flap 20, ft | Aereo vero |
|---|---:|---:|---:|---:|
| 10 000 | 1048 | 1200 | 782 | 872 |
| 11 000 | 1175 | 1315 | 919 | 1015 |
| 12 000 | 1357 | 1465 | 1059 | 1173 |
| 13 000 | 1522 | 1600 | 1242 | 1330 |
| 14 000 | 1731 | 1750 | 1445 | 1475 |

La corsa va dal contatto all’arresto, con inversione piena e freni, a 15 °C e senza vento. La frenata comincia 2 secondi dopo il contatto (stima).

### Dopo il contatto

Toccare terra non basta a togliere la spinta: con la manetta tutta indietro le eliche tirano ancora come in volo. Se non usi l’inversione l’aereo rotola a lungo, e solo sotto 30 nodi circa la mod porta le pale a `GROUND IDLE` (soglia stimata). L’inversione piena toglie anche portanza all’ala ed efficacia al timone: tieni la direzione con i pedali e, se non bastano, con il freno di un lato.

### Se ti manca qualcosa

| Corsa con flap 20 | Nella mod | Aereo vero |
|---|---:|---:|
| Solo freni, senza inversione | dal 39 al 51% in più | 80% in più |
| Solo inversione, senza freni | dal 76 al 118% in più | 80% in più |

> **NOTA**
> Qui la mod si scosta dall’aereo vero: senza inversione frena troppo bene; senza freni, quando è pesante, frena troppo poco. In DCS, a 11 000 lb con flap 40, la corsa è stata di 736 piedi con inversione e freni e di 1351 con i soli freni.

## Un motore solo

![Con un motore solo: quanto sali e quanto pedale ti serve](../img/06_un_motore_it.svg){.larga}

1. Tieni la velocità: 110 nodi a 10 000 lb, 5 in più ogni 1000 lb.
2. Pedale verso il motore buono, ala inclinata di circa 5 gradi dallo stesso lato.
3. Manetta del motore buono tutta avanti, leva di condizione dell’altro su `FEATHER`.
4. Flap e carrello su. Se non sali, sgancia i carichi.

| Peso, lb | Salita al mare, ft/min | Aereo vero | Salita a 4000 ft | Aereo vero |
|---|---:|---:|---:|---:|
| 10 000 | 1307 | 1300 | 1158 | 1075 |
| 12 000 | 858 | 870 | 715 | 670 |
| 14 000 | 511 | 540 | 370 | 355 |

> **ATTENZIONE**
> Ad ali livellate, a piena potenza e a 10 000 lb, la velocità minima di controllo è di 81 nodi senza flap e 77 con flap 20. Senza flap arriva prima lo stallo, con il pedale quasi a fondo corsa; con flap 20 finisce prima il pedale. In DCS il pilota automatico delle prove ha trovato 82 e 77, misurati senza l’errore di posizione dell’anemometro. Sotto queste velocità l’aereo imbarda e si rovescia: riduci la potenza del motore buono e abbassa il muso.

### Nessun motore

Con le eliche in bandiera e l’aereo pulito, a 130 nodi percorri circa 7 miglia ogni 5000 piedi; con il carrello giù, circa 5. La procedura è nel [capitolo 10](10_emergenze.md).

## Vento e turbolenza

![Finale in DCS con 15 nodi al traverso](../img/06_traverso.jpg){.larga}

| Traverso | Pedale | Alettoni | Prova |
|---|---:|---:|---:|
| 15 nodi | 61% | 40% | Volo in DCS, 95 nodi |
| 20 nodi | 67% | 68% | Banco |

Tieni un po’ bassa l’ala dalla parte del vento e usa i pedali per tenere il muso in asse con la pista.

In turbolenza rallenta: 160 nodi, o 150 se stai aspettando in zona. Sono le velocità dell’OV-10A; per il D manca un dato. In DCS, con turbolenza di 6 m/s, l’aereo sobbalza ma resta docile: bastano piccole correzioni.

## Come si comanda

| Velocità, KIAS | Rollio massimo, °/s |
|---|---:|
| 100 | 54 |
| 150 | 101 |
| 200 | 123 |
| 250 | 126 |
| 300 | 126 |

- Un giro completo di rollio a 190 nodi dura circa 3,4 secondi al livello del mare; in DCS, a 7800 piedi, 3,1.
- Alettoni e timoni rispondono con un piccolo ritardo (stima). In finale muovi poco la barra e aspetta.
- Sopra 120 nodi circa, anche con il pedale a fondo i timoni si muovono sempre meno, perché la gamba non vince più la forza dell’aria (stima).
- Le eliche girano in versi opposti: a potenza pari non serve pedale.
- Oltre il 10% di barra laterale escono gli spoiler sull’ala che scende e il rollio diventa di colpo più rapido.
- In virata stretta la velocità cala in fretta. Entra a 200 nodi e non scendere sotto 140.

## Quanto è fedele

La mod è stata confrontata con i grafici del manuale vero. Quasi ovunque lo scarto è di pochi punti percentuali; la tabella mostra i casi in cui è maggiore.

| Caso | Mod | Aereo vero |
|---|---|---|
| Corsa di decollo senza flap, 12 000 lb | 1411 ft | 1650 ft |
| Atterraggio senza inversione, flap 20 | +39-51% | +80% |
| Tangenza con un motore, 10 000 lb | 17 200 ft | 15 100 ft |
| Planata senza motori, ogni 5000 ft | 7,0 miglia | 8,2 miglia |
| Velocità minima di controllo ad ali livellate, 10 000 lb | 81 nodi | 84 nodi |
| Velocità a cui l’ala regge 4,5 g | 174 nodi | circa 155 nodi |

> **NOTA**
> Provati in DCS dal pilota automatico delle prove: vite, velocità minime con un motore, rollio, pedale a fondo, trim, scivolata di coda, motori a g negativi, danni da troppi g e da troppa velocità. I valori corrispondono a quelli del banco. Per rimettersi dalla vite, a pari numero di giri, in DCS serve circa il 10% di quota in più.
>
> Provati solo al banco: velocità massima, vibrazioni oltre i limiti e allo stallo, ritardo dei comandi, freni surriscaldati.

## Fonti

- Prestazioni della mod: prova al banco del modello di volo, versione 0.3.0, giorno standard.
- Decollo, atterraggi, traverso, turbolenza, vite, un motore, g negativi e danni: voli automatici in DCS.
- Limiti: NAVAIR 01-OV10D-1, da pag. 1-59 a 1-64. Stallo e vite: pag. 4-4 e 11-71.
- Decollo: pag. da 11-11 a 11-14. Salita: 11-24, da 11-33 a 11-35. Tangenza: 11-40 e 11-41. Autonomia: da 11-49 a 11-51.
- Atterraggio: pag. da 11-82 a 11-85. Un motore: 5-16, 11-72 e 11-73. Planata: 5-9 e 5-10; il dato è già una stima del costruttore.
- Velocità in turbolenza: manuale dell’OV-10A, pag. 6-2.
