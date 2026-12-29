# Appendici

![L’OV-10D al tramonto](../img/13_apertura.jpg){.apertura}

Qui trovi il significato delle sigle, i limiti della mod, l’origine dei numeri e le condizioni per usarla e modificarla.

> **IN BREVE**
> - [Glossario](#glossario): le sigle dei pannelli, in ordine alfabetico.
> - [Limiti noti](#limiti-noti): semplificazioni e differenze dall’aereo vero.
> - [Che cosa è stato provato](#che-cosa-è-stato-provato): in DCS, al banco, o non ancora.
> - [Licenza](#licenza): la mod è gratuita e modificabile, ma non si può vendere.

## Glossario

### Motori ed eliche

| Sigla | Che cosa vuol dire |
|---|---|
| `AIR START` | Interruttori con guardia per riavviare un motore in volo |
| Bandiera (`FEATHER`) | Pale di taglio al vento: l’elica ferma quasi non frena |
| Blocchi di avviamento | Fermi che tengono le pale piatte mentre il motore parte |
| Coppia (`TOR`) | La forza con cui il motore fa girare l’elica, in lb-ft. 3282 è il limite militare, non il valore da aspettarsi |
| EGT | Temperatura dei gas di scarico |
| `FLIGHT IDLE` | Minimo di volo |
| `GROUND IDLE` | Minimo a terra |
| Inversione (`REVERSE`) | Pale al contrario: l’elica frena. Solo a terra |
| Leva di condizione | Sceglie i giri dell’elica e chiude il carburante |
| MILITARY | Tutta la potenza, per 30 minuti al massimo |
| `NORMAL FLIGHT` | Giri bassi quando chiedi poca potenza: per crociera e rullaggio |
| NTS | Dispositivo che porta verso la bandiera l’elica di un motore fermo, perché non trascini l’aereo |
| TIT | Temperatura all’ingresso della turbina |
| `T.O./LAND` | Giri alti e potenza pronta: per decollo e atterraggio |

### Sensore, armi e difesa

| Sigla | Che cosa vuol dire |
|---|---|
| AN/AAS-37 | Il sensore sotto il muso: FLIR, laser e inseguitore |
| AN/ALE-39 | Il lanciatore di chaff e bengala |
| Chaff | Strisce metalliche che ingannano i radar |
| CHF, FLR | Chaff e bengala, sul pannello dell’AN/ALE-39 |
| FLIR | Telecamera a infrarossi che guarda avanti: vede il calore |
| `FWD` | Torretta ferma in avanti |
| GPU-2/A | Pod con un cannone a tre canne da 20 mm |
| LAU-10, LAU-61, LAU-68 | Lanciarazzi |
| M60C | Mitragliatrice da 7,62 mm. Ce ne sono quattro |
| `MSTR ARM` | Interruttore generale delle armi |
| Sponsoni (sponson) | Le due alette sotto la fusoliera, con armi e quattro stazioni |
| SUU-11, SUU-25 | Pod con minigun; dispenser di bengala illuminanti |
| WP | Fosforo bianco: fa fumo e segna il bersaglio |

### Elettrico, radio e strumenti

| Sigla | Che cosa vuol dire |
|---|---|
| Angolo d’attacco (AOA) | Angolo fra l’ala e l’aria che arriva |
| BDHI | Bussola con due aghi: indica prua, rilevamento e distanza |
| `GEN` | Generatore |
| HF | Radio per grandi distanze |
| ICS | Interfono: sceglie la radio e che cosa ascolti |
| IFF | Transponder: risponde ai radar che chiedono chi sei |
| `INV` | Invertitore: trasforma la corrente continua in alternata per gli strumenti |
| KIAS, KCAS | Nodi letti sullo strumento; nodi corretti per l’errore di posizione |
| SRS | SimpleRadio, programma esterno per parlare via radio |
| TACAN | Radiofaro militare: dà direzione e distanza |
| `T/R` | Trasmette e riceve |
| UHF | La radio per torre e altri aerei |
| VHF-FM | Le due radio per parlare con le truppe |

### Volo

| Sigla | Che cosa vuol dire |
|---|---|
| AFAC | Controllore aereo avanzato: guida gli altri aerei sul bersaglio |
| g | Quante volte pesi più del normale |
| MAC | Corda media dell’ala: serve a dire dov’è il baricentro |
| NATOPS | Il manuale ufficiale di volo degli aerei della marina statunitense |
| nm | Miglio nautico |
| STOL | Decollo e atterraggio corti |
| VMC | Velocità minima a cui l’aereo resta governabile con un motore solo |

## Limiti noti

Questi sono i limiti trovati finora: è meglio conoscerli prima di volare.

**Prestazioni diverse dall’aereo vero**

| Che cosa | Aereo vero | Mod |
|---|---|---|
| Quota massima con un motore, 10 000 lb | 15 100 ft | 17 200 ft |
| Quota massima con un motore, 12 000 lb | 10 700 ft | 12 000 ft |
| VMC a flap 0 e ali livellate, 10 000, 12 000 e 14 000 lb | 84 / 91 / 99 kt | 81 / 89 / 97 kt |
| Planata in bandiera, per 5000 ft | 8,2 nm | 6,8-7,0 nm |
| Corsa di decollo a flap 0, da 10 000 a 14 000 lb | tabelle | 14-16% più corta |
| Atterraggio senza inversione, flap 20 | 80% più lungo | 39-51% più lungo |

I valori della mod vengono dalle prove al banco. In DCS, a 11 000 libbre con flap 40, l’atterraggio con i soli freni ha richiesto 1351 piedi, contro i 736 con l’inversione: quasi il doppio. Sull’aereo vero, con flap 40, la corsa si allunga del 50%.

**Semplificazioni**

- Troppa velocità e troppi g rompono l’aereo, ma le soglie di danno sono stimate. Con il carrello fuori a velocità eccessiva ci sono solo vibrazioni.
- Se la pompa del carburante si ferma si accende la spia, senza altri effetti.
- Oltre 10 secondi a zero g o in volo rovescio calano olio e carburante, ma i tempi sono stimati: il manuale vero dà solo il limite.
- Il fumo in cabina è calcolato, ma per ora non si vede. Un colpo all’osservatore non ha effetti.
- Le gomme non scoppiano se i freni sono troppo caldi.
- Il trim non può muoversi da solo per un’avaria e i flap non possono uscire da una parte sola. Un flap però può staccarsi.
- Il ghiaccio non è simulato: `PITOT HEAT` consuma solo corrente.
- La mod non trasmette gli sforzi ai joystick con ritorno di forza.
- In multiplayer, l’ala piegata da troppi g non si vede sugli altri computer.

**Comandi che funzionano a metà**

| Comando | Che cosa manca |
|---|---|
| Selettore della UHF | Con SRS su `T/R+G` senti anche la frequenza di guardia; con la radio di DCS è ancora da provare |
| VHF-FM | `RETRAN` ripete solo con SRS; `HOME` non dà la direzione |
| HF | `USB` e `LSB` funzionano come `AM` |
| Interfono | `INT`, `HM` e `HOT MIKE` funzionano solo con SRS |
| IFF | Risponde solo a SRS: DCS non ha un transponder. `LOW` funziona come `NORM`, `M-C` non trasmette la quota |
| `INTL GUNS` | Basta un solo interruttore su `READY` per far sparare tutte e quattro le armi |
| `BOMB ARM` | `TAIL` non tiene conto della spoletta montata: arma la CBU-55, mai le Mk 81 e Mk 82 |
| Selettore del TACAN | `A/A` non dà la distanza fra aerei |
| Pannello AN/ALE-39 | La voce dei disturbatori non fa nulla. Il programma `P` non si regola (stima) |
| `PITOT HEAT` | Consuma solo corrente |
| `COCKPIT TEMP` | Toglie un po’ di coppia ai motori. In cabina non cambia nulla |

**Comandi che si muovono senza effetto:** l’interruttore del filamento del mirino, le due prese d’aria, i quattro selettori del codice laser, i disturbatori, `CALL` dell’interfono, `RAD TEST` e `IFF ANT SEL`. Il suggerimento del mouse lo segnala con `(no function)`, tranne che sui quattro selettori del codice.

**Dipendenza da DCS.** L’immagine del FLIR usa interfacce di DCS non documentate. Un aggiornamento del gioco può farla sparire. In quel caso si torna alla sola simbologia, come spiegato nel [capitolo 2](02_installazione.md#se-qualcosa-non-va).

## Che cosa è stato provato

![Provato in DCS, provato al banco, non ancora provato](../img/13_provato_it.svg){.larga}

"Al banco" vuol dire che il modello di volo gira da solo, fuori da DCS, e i suoi numeri vengono confrontati con quelli pubblicati. È una prova seria, ma non sostituisce il volo.

> **SUGGERIMENTO**
> Hai trovato qualcosa che non torna? Annota la versione della mod, il peso, la quota, la velocità e che cosa hai premuto. Con questi dati è possibile riprodurre il difetto, e quindi correggerlo.

## Da dove vengono i numeri

| Documento | A che cosa è servito |
|---|---|
| NAVAIR 01-OV10D-1, manuale di volo dell’OV-10D, 1982 | Abitacolo, sistemi, procedure, limiti, prestazioni |
| NAVAIR 01-60GCB-1, manuale di volo dell’OV-10A, 1980 | Trasporto di truppe, dettagli comuni alle due versioni |
| Manuale tattico, 1992 | Impiego del sensore e delle armi |
| NR70H-570, prove del costruttore | Baricentro, stabilità |
| NASA CR-2135 e TM X-62,320 | Aerodinamica, momenti d’inerzia |
| MIL-F-8785C e MIL-STD-1797A | Qualità di volo, turbolenza |
| MIL-A-8860 | Resistenza della struttura |

Da questi documenti vengono i numeri. Le frasi, i disegni e le liste di questo manuale sono originali.

## Le immagini

Le immagini mostrano la mod, in DCS o nel programma di modellazione. Alcune sono ritagliate e schiarite per la stampa. L’aereo è sempre quello della mod; terreno, edifici e soldati sono quelli di DCS.

## Licenza

Codice, modelli, texture, suoni e questo manuale sono sotto licenza Creative Commons BY-NC-SA 4.0: attribuzione, non commerciale, condividi allo stesso modo.

In breve: puoi usare la mod, modificarla e distribuirla gratis. Devi indicare da dove viene e usare la stessa licenza per quello che ne ricavi. Non puoi venderla, nemmeno modificata.

L’ordine delle interfacce usate per l’immagine del FLIR è descritto dal progetto pubblico DCS-Avionics di P. Jarosz, con licenza GPL-3.0.

La mod non contiene file di Eagle Dynamics né di altre mod. DCS World è un marchio di Eagle Dynamics SA. Questo progetto è indipendente e non è affiliato a Eagle Dynamics.

## Fonti

- Valori dell’aereo vero nella tabella dei limiti: NAVAIR 01-OV10D-1, sezione 11.
- Valori della mod: prove al banco del modello di volo, versione 0.3.0; per l’atterraggio con flap 40, voli automatici in DCS, versione 0.3.0.
