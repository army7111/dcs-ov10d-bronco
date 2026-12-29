# OV-10D Bronco per DCS World

[English](README.en.md) · [Scarica](https://github.com/army7111/dcs-ov10d-bronco/releases) · [Segnala un problema](https://github.com/army7111/dcs-ov10d-bronco/issues) · [Novità](CHANGELOG.md)

Mod gratuita e open source: un OV-10D Bronco dei Marines da pilotare in DCS World, costruito **da zero**. Nessun file viene da altre mod o da Eagle Dynamics.

![In virata (rendering del modello)](blender/renders/amici/3_virata.jpg)

**A che punto è: versione di prova.** Si vola, si combatte e si atterra, ma mancano delle cose e qualcosa non funzionerà. È stata provata su pochissimi PC, con DCS 2.9.34,
in gran parte con voli automatici. I [limiti](#limiti-noti) sono scritti qui sotto.

## Che cosa c'è

- **Modello di volo** nostro, in C++, tarato sui dati dei manuali dell'aereo: stallo progressivo, soffio delle eliche, due turboelica T76 con inversione, danni e avarie.
- **Abitacolo cliccabile** per pilota e osservatore: tasti `1` e `2`. Dei 202 comandi 158 funzionano; gli altri in parte, solo con SRS, o si muovono e basta.
- **Sensore AN/AAS-37**: torretta con immagine infrarossa, inseguitore e distanza laser.
- **Armi portate davvero dal Bronco**, ognuna con la sua fonte in [`reference/armamento_storico.md`](reference/armamento_storico.md): quattro M60C, razzi, bombe, contenitori di cannoni, AIM-9, bengala.
- **Radio** UHF, FM e HF, TACAN, ADF e IFF, con supporto per SRS.
- **Sette missioni** sul Caucaso, kneeboard, manuale di volo e checklist in italiano e in inglese.

![Il posto del pilota (rendering del modello)](blender/renders/amici/5_abitacolo.jpg)

## Installare

Serve Windows con DCS World 2.9, e circa 3 GB liberi. Le missioni usano la mappa Caucaso, gratuita.

1. Dalla pagina [Releases](https://github.com/army7111/dcs-ov10d-bronco/releases/latest) scarica `OV-10D_Updater.exe`.
2. Chiudi DCS, apri il programma e premi `Installa`.

Fatto: su GitHub non devi più tornare. Per aggiornare apri lo stesso programma e premi `Aggiorna`. Tasti assegnati e altre mod non si toccano.

Nella pagina `Livree` dello stesso programma installi e togli le livree con un clic. Vuoi farne una? C'è il [kit](livree/README.md).

![L'updater](tools/updater/finestra.png)

Non è firmato, quindi Windows può avvisarti. Il [codice è aperto](tools/updater/README.md): lì c'è scritto che cosa fa, che cosa non fa, e come verificare che il file venga da questo sorgente.

**A mano:** se c'è già una versione, cancella prima la sua cartella. Scarica `OV-10D_Bronco_<versione>.zip`, estrailo e copia la cartella `OV-10D-Open` dello zip in `Saved Games\DCS\Mods\aircraft` (su alcuni PC la prima cartella si chiama `DCS.openbeta`). Aprendola devi vedere subito `entry.lua`.

In DCS l'aereo si chiama `OV-10D Bronco (open)`. Prima di volare controlla gli assi, e leggi il [capitolo sull'installazione](docs/manuale/it/02_installazione.md) se qualcosa non va.
Per togliere la mod basta cancellare la cartella.

> Non copiare `mod/OV-10D` da questa repo per giocare: è la versione di sviluppo, che scrive registri di diagnosi.

## Manuali

- [Manuale di volo (PDF)](mod/OV-10D/Doc/OV-10D_Manuale_IT.pdf) e [checklist A5 da stampare (PDF)](mod/OV-10D/Doc/OV-10D_Checklist_A5_IT.pdf). Sono anche nello zip, nella cartella `Doc`.
- In gioco: kneeboard di sei pagine, `RShift + K`.

## Limiti noti

- Il multigiocatore non è stato provato. Il posto dell'osservatore non può essere occupato da un secondo giocatore.
- Il laser misura la distanza come se il terreno fosse piano e non illumina bersagli per le armi. L'inseguitore aggancia un punto del terreno, non un oggetto.
- L'immagine del FLIR usa interfacce di DCS non documentate: un aggiornamento del gioco può spegnerla. Si può escludere, e resta la simbologia.
- Con un motore solo l'aereo va meglio del vero.
- Il lancio di paracadutisti in volo non funziona. A terra i soldati salgono e scendono.
- L'IFF lo vede solo SRS, perché DCS non ha un trasponditore.
- Una parte dei dati è stimata: nel codice è marcata `STIMA`.

L'elenco completo, voce per voce, è in [REALISMO.md](REALISMO.md); quello per chi vola è nel [capitolo 13 del manuale](docs/manuale/it/13_appendici.md#limiti-noti).

## Segnalare un problema

Apri una [segnalazione](https://github.com/army7111/dcs-ov10d-bronco/issues), in italiano o in inglese: una per problema, con le versioni della mod e di DCS e il file `Saved Games\DCS\Logs\dcs.log`.
Il registro può contenere il tuo nome utente di Windows: controllalo prima. Per i problemi di sicurezza vedi [SECURITY.md](SECURITY.md).

## Per chi sviluppa

| Cartella | Contenuto |
|---|---|
| `mod/OV-10D/` | la mod: Lua, modelli EDM, texture, suoni, DLL |
| `fm/` | modello di volo in C++ e banco di prova ([README](fm/README.md)) |
| `avionics/` | immagine del FLIR in C++, DLL separata |
| `blender/` | modello esterno e abitacolo, con gli script che li generano |
| `tools/` | controlli, suoni, manuale, missioni, pacchetto ([README](tools/README.md)) |
| `docs/` | sorgenti del manuale e [guida alla compilazione](docs/COMPILARE.md) |
| `reference/` | appunti tecnici e [fonti](reference/README.md) |

La repo è grande: `git clone --depth 1` scarica solo l'ultima versione. Per contribuire leggi [CONTRIBUTING.md](CONTRIBUTING.md).
Il modello di volo si compila anche nella variante `OV-10A`, con `fm/build.ps1 -Variant A`.

## Licenza e marchi

Codice GPL-3.0-or-later; modelli, texture, suoni e documenti CC BY-SA 4.0; alcuni pezzi CC BY 4.0. Dettagli in [LICENSE.md](LICENSE.md).

THIS MATERIAL IS NOT MADE OR SUPPORTED BY EAGLE DYNAMICS SA.
DCS World è un marchio di Eagle Dynamics SA. Nomi e marchi di Boeing, North American, Rockwell e U.S. Marine Corps sono dei rispettivi titolari e servono solo a descrivere
l'aereo storico. Progetto indipendente, senza affiliazione né approvazione da parte loro. Solo per simulazione, mai per volare davvero.
