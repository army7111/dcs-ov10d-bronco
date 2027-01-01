# OV-10D per DCS World

[English](README.md) · [Scarica](https://github.com/army7111/dcs-ov10d-bronco/releases) · [Segnala un problema](https://github.com/army7111/dcs-ov10d-bronco/issues) · [Novità](CHANGELOG.md) · [Discord](https://discord.gg/kyygh55HP9)

Un OV-10D da pilotare in DCS World: gratuito, con il codice aperto a tutti e costruito **da zero**, senza file presi da altre mod o da Eagle Dynamics. Lo faccio nel tempo libero, per la community.

![In virata (rendering del modello)](blender/renders/esterno/virata.jpg)

**È una versione di prova.** Si vola, si combatte e si atterra, ma alcune cose mancano e altre non funzioneranno. Finora è stata provata su pochissimi PC, con DCS 2.9.34 e in gran parte con voli automatici. Prima di scaricarla dai un'occhiata ai [limiti noti](#limiti-noti).

## Che cosa c'è

- **Modello di volo** in C++, tarato sui manuali dell'aereo: stallo progressivo, flusso delle eliche, due turboeliche T76 con inversione di spinta, danni e avarie.
- **Abitacolo cliccabile** per pilota e osservatore (tasti `1` e `2`). Dei 202 comandi, 158 funzionano; gli altri solo in parte o solo con SRS, oppure si muovono senza effetto.
- **Sensore FLIR AN/AAS-37**: torretta a infrarossi con inseguitore e telemetro laser.
- **Armi che l'OV-10 ha portato davvero**: quattro mitragliatrici M60C, razzi, bombe, pod con mitragliatrici o cannone, AIM-9 e bengala. Per ognuna è indicata [la fonte](reference/armamento_storico.md).
- **Radio** UHF, FM e HF, TACAN, ADF e IFF, con supporto per SRS.
- **Sette missioni** nel Caucaso, kneeboard, manuale di volo e checklist in italiano e in inglese.

![Il posto del pilota (rendering del modello)](blender/renders/abitacolo/in_volo.jpg)

## Installazione

Servono Windows, DCS World 2.9 e circa 3 GB liberi. La mappa del Caucaso, usata dalle missioni, è gratuita.

1. Scarica `OV-10D_Updater.exe` dalla [pagina delle release](https://github.com/army7111/dcs-ov10d-bronco/releases/latest).
2. Chiudi DCS, apri il programma e premi `Installa`.

Per aggiornare la mod riapri lo stesso programma e premi `Aggiorna`: non serve tornare su GitHub. I tasti assegnati e le altre mod non vengono toccati.

Dalla pagina `Livree` puoi installare e togliere quelle disponibili. Se vuoi dipingerne una, c'è un [kit](livree/README.md).

![L'updater](tools/updater/finestra.png)

Il programma non è firmato, quindi Windows potrebbe avvisarti. Se vuoi controllarlo prima di aprirlo, [qui](tools/updater/README.md) trovi il codice, che cosa fa e che cosa non fa, e come verificare che l'eseguibile venga da questi sorgenti.

Se preferisci installare a mano, i passaggi sono nel [capitolo 2 del manuale](docs/manuale/it/02_installazione.md#a-mano). Serve lo zip della release, non la cartella `mod/OV-10D` di questo repository: quella è la versione di sviluppo e scrive log diagnostici.

In DCS l'aereo si chiama `OV-10D Bronco (open)`. Prima del primo volo controlla gli assi: le leve di condizione e i freni, per esempio, vanno assegnati a mano.

Per togliere la mod cancella `Saved Games\DCS\Mods\aircraft\OV-10D-Open` (su alcuni PC `DCS` è `DCS.openbeta`). I tasti assegnati e le livree aggiunte restano dove sono.

## Manuali

- [Manuale di volo (PDF)](mod/OV-10D/Doc/OV-10D_Manuale_IT.pdf) e [checklist A5 da stampare (PDF)](mod/OV-10D/Doc/OV-10D_Checklist_A5_IT.pdf). Sono anche nella cartella `Doc` della mod.
- In gioco c'è una kneeboard di sei pagine: `RShift + K`.

## Limiti noti

- Il multiplayer è stato provato molto poco. Un secondo giocatore non può occupare il posto dell'osservatore.
- Il laser misura la distanza come se il terreno fosse piatto e non illumina bersagli per le armi. L'inseguitore resta fisso su un punto del terreno, non su un oggetto: se un veicolo si muove, esce dal reticolo.
- L'immagine del FLIR usa funzioni di DCS non documentate: un aggiornamento del gioco potrebbe farla sparire. Si può disattivare, e la simbologia resta visibile.
- Con un solo motore l'aereo è più generoso di quello vero: per esempio, arriva a una quota più alta.
- Il lancio dei paracadutisti è stato provato in giocatore singolo e solo per poco su un server. Serve uno script nella missione: lo trovi nella cartella `Missions` della mod.
- I codici dell'IFF li vede solo SRS, perché DCS non simula il transponder.
- Una parte dei dati è stimata: nel codice è contrassegnata con `STIMA`.

L'elenco completo è in [REALISMO.md](REALISMO.md); i limiti che contano in volo sono nel [capitolo 13 del manuale](docs/manuale/it/13_appendici.md#limiti-noti).

## Segnalazioni

Se trovi un problema, segnalalo: mi aiuta molto. Apri una [segnalazione](https://github.com/army7111/dcs-ov10d-bronco/issues) per ogni problema, in italiano o in inglese, con le versioni della mod e di DCS e con il file `Saved Games\DCS\Logs\dcs.log`. Controllalo prima di allegarlo: può contenere il tuo nome utente di Windows.

Per una domanda, o anche solo per parlare della mod, c'è il [server Discord](https://discord.gg/kyygh55HP9).

Per i problemi di sicurezza c'è [SECURITY.md](SECURITY.md).

## Per chi sviluppa

| Cartella | Contenuto |
|---|---|
| `mod/OV-10D/` | la mod: Lua, modelli EDM, texture, suoni, DLL |
| `fm/` | modello di volo in C++ e banco di prova ([README](fm/README.md)) |
| `avionics/` | immagine del FLIR in C++, DLL separata |
| `blender/` | modello esterno e abitacolo, con gli script che li generano |
| `tools/` | strumenti per verifiche, suoni, manuale, missioni e pacchetto ([README](tools/README.md)) |
| `docs/` | sorgenti del manuale e [guida alla compilazione](docs/COMPILARE.md) |
| `reference/` | appunti tecnici e [fonti](reference/README.md) |

I contributi sono benvenuti. Le regole sono in [CONTRIBUTING.md](CONTRIBUTING.md).

Il repository è grande: `git clone --depth 1` scarica solo l'ultima versione. Il modello di volo si compila anche nella variante `OV-10A`, con `fm/build.ps1 -Variant A`.

## Licenza e marchi

Tutto il progetto è sotto licenza [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/deed.it). Puoi usarlo, modificarlo e pubblicare gratis la tua versione, citando questo progetto e con la stessa licenza. Non puoi venderlo, nemmeno modificato. I dettagli sono in [LICENSE.md](LICENSE.md).

THIS MATERIAL IS NOT MADE OR SUPPORTED BY EAGLE DYNAMICS SA.

DCS World è un marchio di Eagle Dynamics SA. Nomi e marchi di Boeing, North American, Rockwell e U.S. Marine Corps appartengono ai rispettivi titolari e servono solo a descrivere l'aereo storico. Questo è un progetto indipendente, non affiliato ai titolari né approvato da loro. Serve solo per la simulazione: non usarlo mai come riferimento per pilotare un aereo vero.
