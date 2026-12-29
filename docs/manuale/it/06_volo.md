# Volo e prestazioni

![Lento, stabile, e gira in poco spazio](../img/06_apertura.jpg){.larga}

Che cosa sa fare l’aereo, a quali velocità, e che cosa succede se esageri. I numeri vengono dal modello di volo della mod. Accanto, dove esiste, trovi il dato dell’aereo vero.

> **IN BREVE**
> - Salita: **130 nodi**. Crociera a 10 000 piedi: **160**. Massima livellata: **259**, da pulito a 10 000 lb, al livello del mare.
> - Carrello e flap 20 sotto **158** nodi, flap 40 sotto **130**. Mai oltre **350**.
> - Il peso conta: fra 10 000 e 14 000 lb lo stallo sale di 15 nodi.
> - Con un motore solo: **110 nodi almeno** (130 a 14 000 lb), flap su, via i carichi.
> - Fino a **+4,5 g** tirando dritto, **3,6 g** se intanto rolli.

## Velocità

![Il campo utile in ogni configurazione, a 12 000 lb](../img/06_velocita_it.svg){.larga}

### Le tue velocità secondo il peso

Nodi indicati. Prendi la riga del tuo peso, o quella più pesante se sei a metà.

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

- **Oltre 350 nodi** l’aereo scuote, sempre di più. In alto il limite scende: 315 a 20 000 piedi.
- **Oltre 402** ali esterne e coda si logorano. In quota succede prima: conta il 15% oltre il limite.
- **Oltre 437** se ne stacca un pezzo in circa 4 secondi.
- **Con un flap in meno** l’aereo rolla da quella parte. Rallenta con dolcezza e tienilo diritto con la barra.

> **NOTA**
> Limiti veri, soglie di danno stimate. Tutto si ripara a terra; con l’invulnerabilità di DCS non succede niente. In DCS il pilota automatico ha perso un flap esterno a 195 nodi con flap 20 e a 161 con flap 40, e in picchiata le ali esterne e l’equilibratore. Riparazione e invulnerabilità, per questi danni, non sono ancora provate in DCS.

## Stallo

![Velocità di stallo secondo peso, flap e potenza](../img/06_stallo_it.svg){.larga}

L’aria delle eliche investe l’ala. Con potenza lo stallo scende molto: a 10 000 lb, flap 40, da 68 a 48 nodi. È il segreto delle piste corte, ed è una trappola: se togli potenza, quella portanza sparisce.

| Peso, lb | Pulito | Flap 20, carrello giù | Flap 40, carrello giù |
|---|---:|---:|---:|
| 8000 | 75 | 67 | 60 |
| 10 000 | 84 | 77 | 68 |
| 12 000 | 92 | 90 | 79 |
| 14 000 | 99 | 97 | 91 |

Nodi indicati, motori al minimo, misurati nella mod. I valori del manuale vero sono nel [capitolo 10](10_emergenze.md#stallo-e-vite).

### Come si riconosce e come se ne esce

- **Prima:** i pedali vibrano circa 4 nodi sopra lo stallo.
- **Durante:** il muso scende. A motori al minimo l’ala resta quasi livellata.
- **Esci così:** barra avanti, manette avanti, ali livellate. Da pulito perdi circa 85 piedi.

> **ATTENZIONE**
> Tenere la barra indietro con potenza e flap 40 fa rovesciare l’aereo. Se la molli, al banco riprende il controllo entro 3,5 secondi.

### Lo stallo in virata

![Più g, più velocità per restare in volo](../img/06_stallo_virata_it.svg){.larga}

A 60 gradi d’inclinazione sei a 2 g: a 10 000 lb pulito lo stallo passa da 84 a 117 nodi.

### Vite

1. Manette al minimo.
2. Pedale tutto contrario alla rotazione.
3. Barra poco avanti, alettoni al centro.
4. Carrello e flap su.
5. Quando si ferma: pedali al centro e richiama con dolcezza.

> **ATTENZIONE**
> Se lasci fuori i flap, nella picchiata d’uscita superi la loro velocità. A 11 500 lb o più un flap esterno si stacca, soprattutto a 40; a 10 000 lb ci arrivi vicino.

Al banco un giro costa circa 460 piedi e l’aereo smette di girare in meno di un giro. Per tornare livellati, dall’inizio della rimessa, servono fra 1500 e 1750 piedi dopo tre giri, circa 3200 dopo sei o più: il manuale vero dice circa 2500. Con un motore al massimo esce più tardi.

In DCS il pilota automatico ha provato una vite diritta di sei giri e una rovescia di tre: ne esce in meno di un giro. Per tornare livellato, con una richiamata a 2,5 g, ha usato circa 3400 piedi dalla prima e 3700 dalla seconda. Tieni margine.

## Quanti g

![Il campo dei g, e che cosa succede oltre](../img/06_inviluppo_g_it.svg){.larga}

| Peso, lb | Limite | Oltre, l’ala può piegarsi | Oltre, l’ala si stacca |
|---|---:|---:|---:|
| 10 000 | 4,5 | 7,2 | 9,4 |
| 12 000 | 4,5 | 5,8 | 7,6 |
| 14 000 | 4,2 | 4,8 | 6,3 |

- **Oltre il limite** la cellula scricchiola e l’aereo trema.
- **Molto oltre** un’ala resta storta: perdi portanza da quel lato, fino al 20%.
- **Al massimo** si stacca una semiala esterna.

> **NOTA**
> I limiti d’uso sono quelli veri. Le soglie di danno sono una stima, e con i rollii calano di un quinto. Tutto si ripara a terra; con l’invulnerabilità di DCS non succede niente.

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

Livello del mare, 15 °C, senza vento, pista dura e asciutta. Con caldo e quota allunga: il motore rende meno.

> **NOTA**
> Senza flap la mod decolla in una corsa più corta del 14-16% rispetto all’aereo vero. Con flap 20 lo scarto resta entro il 6%, più breve o più lunga.

## Salita e quota

![Quanto sali, e in quanto tempo](../img/06_salita_it.svg){.larga}

| Peso, lb | Rateo al mare, ft/min | Velocità migliore, KIAS | Tempo a 10 000 ft, min | Tangenza, ft | Tangenza vera, ft |
|---|---:|---:|---:|---:|---:|
| 10 000 | 4127 | 126 | 2,8 | 32 600 | 32 500 |
| 12 000 | 3238 | 130 | 3,7 | 28 050 | 28 100 |
| 14 000 | 2577 | 134 | 4,7 | 24 050 | 23 900 |

In pratica sali fra 130 e 145 nodi: il rateo cambia poco e il muso basso lascia vedere davanti. Ricorda i 30 minuti a potenza militare.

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
> Hai poco carburante? Sali. A 20 000 piedi fai il 54% di strada in più che al livello del mare. Se invece devi solo aspettare, vola a 110 nodi.

### Velocità massima

![Quota e carichi costano nodi](../img/06_velocita_massima_it.svg){.larga}

### Resistenza

![Dove l’aereo vola con meno sforzo](../img/06_resistenza_it.svg){.larga}

Il punto migliore, da pulito a 10 000 lb, è 113 nodi. Sotto, la resistenza torna a salire: per volare più piano serve più potenza. Con flap 40 la curva sale di colpo.

## Discesa

| Leve, a 10 500 lb e manette al minimo | Velocità, KIAS | Discesa, ft/min |
|---|---:|---:|
| `T.O./LAND` | 130 | 1802 |
| `T.O./LAND` | 225 | 4389 |
| `NORMAL FLIGHT` | 225 | 3282 |

Per scendere in fretta: leve su `T.O./LAND`, manette al minimo, 225 nodi. Le eliche fanno da aerofreno.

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

Inversione piena e freni, dal contatto all’arresto, 15 °C e senza vento. Si comincia a frenare 2 secondi dopo il contatto (stima).

### Dopo il contatto

Toccare terra non basta a togliere la spinta: con la manetta tutta indietro le eliche tirano ancora come in volo. Se non usi l’inversione l’aereo rotola a lungo, e solo sotto 30 nodi circa la mod porta le pale a `GROUND IDLE` (soglia stimata). L’inversione piena toglie anche portanza e timone: tieni dritto coi pedali e, se non bastano, col freno di un lato.

### Se ti manca qualcosa

| Flap 20 | Nella mod | Aereo vero |
|---|---:|---:|
| Solo freni, senza inversione | dal 39 al 51% in più | 80% in più |
| Solo inversione, senza freni | dal 76 al 118% in più | 80% in più |

> **NOTA**
> Qui la mod si scosta dal vero: senza inversione frena troppo bene, senza freni e pesante frena troppo poco. In DCS, a 11 000 lb con flap 40, inversione e freni hanno chiesto 736 piedi. Coi soli freni 1351.

## Un motore solo

![Quanto sali e quanto pedale ti serve](../img/06_un_motore_it.svg){.larga}

1. Tieni la velocità: 110 nodi a 10 000 lb, 5 in più ogni 1000 lb.
2. Pedale verso il motore buono, ala inclinata di circa 5 gradi dallo stesso lato.
3. Manetta buona tutta avanti, motore fermo in `FEATHER`.
4. Flap e carrello su. Se non sali, sgancia i carichi.

| Peso, lb | Salita al mare, ft/min | Aereo vero | Salita a 4000 ft | Aereo vero |
|---|---:|---:|---:|---:|
| 10 000 | 1307 | 1300 | 1158 | 1075 |
| 12 000 | 858 | 870 | 715 | 670 |
| 14 000 | 511 | 540 | 370 | 355 |

> **ATTENZIONE**
> Ad ali livellate, a piena potenza e a 10 000 lb, il pedale finisce verso 82 nodi senza flap e 78 con flap 20: quasi allo stallo. In DCS il pilota automatico ha trovato 82 e 77. Sotto, l’aereo gira e si rovescia. Riduci la potenza del motore buono e abbassa il muso.

### Nessun motore

Eliche in bandiera, tutto pulito, 130 nodi: fai circa 7 miglia ogni 5000 piedi. Col carrello giù, circa 5. La procedura è nel [capitolo 10](10_emergenze.md).

## Vento e turbolenza

![Finale in DCS con 15 nodi al traverso](../img/06_traverso.jpg){.larga}

| Traverso | Pedale | Alettoni | Prova |
|---|---:|---:|---:|
| 15 nodi | 61% | 40% | Volo in DCS, 95 nodi |
| 20 nodi | 67% | 68% | Banco |

Tieni un po’ bassa l’ala dalla parte del vento e usa i pedali per tenere il muso in asse con la pista.

In turbolenza rallenta: 160 nodi, o 150 se stai aspettando in zona. Sono le velocità dell’OV-10A; per il D non abbiamo un dato. In DCS, con turbolenza di 6 m/s, l’aereo ballonzola ma resta docile: bastano piccoli tocchi.

## Come si comanda

| Velocità, KIAS | Rollio massimo, °/s |
|---|---:|
| 100 | 54 |
| 150 | 101 |
| 200 | 123 |
| 250 | 126 |
| 300 | 126 |

- Un giro completo di rollio a 190 nodi dura circa 3,4 secondi a quota zero. In DCS, a 7800 piedi, 3,1.
- Alettoni e timoni arrivano un attimo dopo la mano (stima). In finale muovi poco la barra e aspetta.
- Sopra 120 nodi circa il pedale a fondo muove i timoni sempre meno: la gamba non vince più l’aria (stima).
- Le eliche girano in versi opposti: a potenza pari non serve pedale.
- Oltre il 10% di barra laterale escono gli spoiler sull’ala che scende. Il rollio diventa vivace di colpo.
- In virata stretta la velocità cala in fretta. Entra a 200 nodi e non scendere sotto 140.

## Quanto è fedele

La mod è confrontata coi grafici del manuale vero. Quasi ovunque lo scarto è di pochi punti. Ecco dove è maggiore.

| Caso | Mod | Aereo vero |
|---|---|---|
| Corsa di decollo senza flap, 12 000 lb | 1411 ft | 1650 ft |
| Atterraggio senza inversione, flap 20 | +39-51% | +80% |
| Tangenza con un motore, 10 000 lb | 17 200 ft | 15 100 ft |
| Planata senza motori, ogni 5000 ft | 7,0 miglia | 8,2 miglia |
| Velocità minima di controllo, 10 000 lb | 80-82 nodi | 84 nodi |
| Velocità a cui l’ala regge 4,5 g | 174 nodi | circa 155 nodi |

> **NOTA**
> Provati in DCS dal pilota automatico: vite, velocità minime con un motore, rollio, pedale a fondo, trim, scivolata di coda, motori a g negativi, danni da troppi g e da troppa velocità. I valori tornano col banco, tranne i piedi per rimettersi dalla vite, che in DCS sono di più.
>
> Provati solo al banco: velocità massima, vibrazioni oltre i limiti e allo stallo, ritardo dei comandi, freni surriscaldati.

## Fonti

- Prestazioni della mod: prova al banco del modello di volo, versione 0.3.0, giorno standard.
- Decollo, atterraggi, traverso, turbolenza, vite, un motore, g negativi e danni: voli automatici in DCS.
- Limiti: NAVAIR 01-OV10D-1, da pag. 1-59 a 1-64. Stallo e vite: pag. 4-4 e 11-71.
- Decollo: pag. da 11-11 a 11-14. Salita: 11-24, da 11-33 a 11-35. Tangenza: 11-40 e 11-41. Autonomia: da 11-49 a 11-51.
- Atterraggio: pag. da 11-82 a 11-85. Un motore: 5-16, 11-72 e 11-73. Planata: 5-9 e 5-10, che è già una stima del costruttore.
- Velocità in turbolenza: manuale dell’OV-10A, pag. 6-2.
