# Installazione e primi passi

![L’OV-10D in controluce](../img/02_apertura.jpg){.apertura}

Scarichi l’updater, installi la mod e assegni gli assi: in dieci minuti sei pronto a volare.

L’unica particolarità sono le due leve di condizione: se hai un asse libero le comandi dal joystick, altrimenti basta un tasto.

> **IN BREVE**
> - Scarica `OV-10D_Updater.exe`, aprilo e premi `Installa`. Per gli aggiornamenti basta riaprirlo.
> - Barra, pedali e manette sono assi. I tasti di serie coprono i comandi che servono più spesso; gli altri si cliccano con il mouse o si assegnano.
> - Hai due manette? Togli l’asse da `Throttles (both)` e usa `Throttle Left` e `Throttle Right`.
> - Senza asse di condizione usa `LAlt + P`.
> - L’inversione è un tasto da tenere premuto: `LAlt + R`.

## Installare la mod

1. Dalla pagina `Releases` del progetto, su GitHub, scarica `OV-10D_Updater.exe`.
2. Chiudi DCS e apri il programma, che trova da solo la cartella di DCS. Con `Cambia` puoi sceglierne un’altra.
3. Premi `Installa`. Il programma mette anche due missioni di prova, `OV10_PRIMO_VOLO` e `OV10_PROVA_COMPLETA`, nella cartella `Missions` di DCS. Le [missioni pronte](#missioni-pronte) sono invece già dentro la mod.
4. Avvia DCS.

![L’updater trova la versione nuova](../img/02_updater_it.jpg)

L’aereo si chiama `OV-10D Bronco (open)`. Lo trovi nell’editor di missione fra gli aerei.

Non serve tornare su GitHub: tieni il programma e aprilo ogni tanto. Se c’è una versione nuova, premi `Aggiorna`.

> **NOTA**
> Il programma non è firmato, quindi Windows può avvisarti. Il codice è aperto: in `tools/updater`, su GitHub, trovi che cosa fa e come verificarlo. Se l’antivirus blocca il programma, non disattivarlo: installa la mod a mano.

### A mano

![Quale cartella copiare e dove metterla](../img/02_cartelle_it.svg){.larga}

1. Scarica lo zip `OV-10D_Bronco_` con il numero della versione, estrailo tutto e chiudi DCS.
2. Apri la cartella dei salvataggi di DCS. Si trova in `Saved Games` e si chiama `DCS` oppure `DCS.openbeta`.
3. Entra in `Mods`, poi in `aircraft`. Se queste cartelle non ci sono, creale.
4. Copia qui dentro la cartella `OV-10D-Open` che trovi nello zip.
5. Controlla che dentro `OV-10D-Open` ci sia subito il file `entry.lua`, non un’altra cartella.
6. Avvia DCS.

> **NOTA**
> La cartella `mod/OV-10D` del progetto su GitHub è solo per chi sviluppa: scrive log diagnostici. Non va copiata, ma collegata con lo script `tools/install_mod.ps1`. La guida è in `docs/COMPILARE.md`.

## Se qualcosa non va

| Che cosa vedi | Che cosa fare |
|---|---|
| L’aereo non compare nell’editor | C’è una cartella di troppo: `entry.lua` deve stare direttamente in `OV-10D-Open`. |
| L’aereo c’è ma non puoi pilotarlo | Manca un file nella cartella `bin`. Copiala di nuovo per intero: devono esserci `OV10D_FM.dll` e `OV10_AV.dll`. |
| Vuoi volare senza l’immagine del FLIR | In `entry.lua` imposta `FLIR_DLL = false`. Resta visibile solo la simbologia. |
| Hai cancellato `OV10_AV.dll` | Imposta anche `FLIR_DLL = false`, altrimenti DCS non ti fa salire a bordo. |
| Non riesci a sostituire i file | DCS li sta usando. Chiudilo e riprova. |
| Compare un problema dopo un aggiornamento di DCS | La mod usa interfacce di DCS non documentate, che possono cambiare. Controlla se c’è una versione nuova. |

## Il primo volo in cinque minuti

1. Nell’editor di missione metti un `OV-10D Bronco (open)` su una pista, con partenza a motori accesi.
2. Imposta il pilota su `Player` e avvia.
3. Assegna gli assi, come spiegato qui sotto.
4. Abbassa i flap di uno scatto con `F`.
5. Controlla che le leve di condizione siano su `T.O./LAND`. A motori accesi lo sono già.
6. Porta avanti le manette. A 80 nodi tira la barra con dolcezza.
7. Sopra 110 nodi: carrello su con `G`, flap su con `LShift + F`.

Per rientrare segui il [circuito d’atterraggio](05_procedure.md#discesa-e-avvicinamento).

## Missioni pronte

La mod comprende sette missioni nel Caucaso, la mappa gratuita. Usano solo mezzi inclusi in DCS e hanno i testi in inglese e in italiano.

Nel menu principale apri `INSTANT ACTION`, scegli l’aereo e la mappa `Caucasus`:

| Missione | Come comincia | Che cosa fai |
|---|---|---|
| Volo libero | In volo, 4000 ft | Sorvoli la pianura di Kutaisi |
| Avviamento a freddo | Kutaisi, parcheggio 5 | Avvii, rulli e decolli |
| Decollo | In pista, motori accesi | Sali sopra i 1000 ft |
| Atterraggio | In finale, 4 miglia | Atterri e ti fermi |
| Attacco al suolo | In volo, 2500 ft | Colpisci cinque veicoli con razzi e mitragliatrici |
| FLIR di notte | In volo, sensore già freddo | Cerchi un convoglio fermo e uno in movimento |

In `MISSION`, alla voce dell’aereo, trovi **Controllore aereo avanzato**: decolli da Kutaisi, trovi un deposito, lo segni con il fosforo bianco, distruggi i camion e torni ad atterrare.

> **NOTA**
> Le sette missioni si caricano e partono in DCS, ma nessuno le ha ancora giocate fino in fondo.

## Assi da assegnare

In DCS apri le opzioni, poi i comandi, e scegli il profilo `OV-10D Bronco (open)`. Passa alla categoria degli assi.

| Asse nel gioco | Assegnato di serie | A che cosa serve |
|---|---|---|
| `Roll`, `Pitch`, `Rudder` | sì | Barra e pedali |
| `Throttles (both)` | sì | Le due manette insieme |
| `Throttle Left`, `Throttle Right` | no | Una manetta per motore |
| `Condition Levers (both)` | no | Le due leve di condizione insieme |
| `Condition Lever Left`, `Condition Lever Right` | no | Una leva di condizione per motore |
| `Wheel Brakes (both)` | no | Freni su un asse solo |
| `Wheel Brake Left`, `Wheel Brake Right` | no | Freni differenziali, sulle punte dei pedali |
| `Target tracking sight: slew horizontal`, `slew vertical` | no | Muove la torretta del FLIR |

> **NOTA**
> La barra simula lo sforzo del pilota. Ad alta velocità la stessa corsa del joystick sposta meno l’equilibratore; a bassa velocità lo sposta di più. Se il beccheggio ti sembra nervoso, prova prima una curva leggera sull’asse `Pitch`.

## Due manette e due leve di condizione

![Le due manette davanti, le due leve di condizione accanto](../img/02_manette.jpg)

Per ogni motore ci sono due leve. La manetta regola la potenza. La leva di condizione sceglie come lavora l’elica e chiude il carburante.

Con un comando a due manette:

1. Cancella l’asse da `Throttles (both)`. Se resta, interferisce con gli altri due.
2. Assegna `Throttle Left` e `Throttle Right`.

Con altri due assi liberi:

1. Assegna `Condition Lever Left` e `Condition Lever Right`, oppure un asse solo a `Condition Levers (both)`.
2. Leva avanti: `T.O./LAND`. Leva indietro: `NORMAL FLIGHT`. Se è al contrario, inverti l’asse.

![Le zone della corsa di manette e leve di condizione](../img/02_assi_it.svg){.larga}

Senza assi liberi, `LAlt + P` scambia le due posizioni. Per spegnere o mettere in bandiera usa il mouse sulla leva, o i tasti di arresto.

> **NOTA**
> A terra il primo 8% della corsa va dal minimo a terra (`GROUND IDLE`) al minimo di volo (`FLIGHT IDLE`). Sopra 30 nodi circa questo vale solo se hai già chiesto l’inversione (stima). In volo la manetta tutta indietro corrisponde già al minimo di volo.

## Inversione, freni e sterzo

**Inversione.** Tieni premuto `LAlt + R`: la manetta ora comanda l’inversione, e più la porti avanti più freni. Funziona solo con le ruote a terra. Ci sono anche i comandi `Propeller Reverse LEFT only` e `RIGHT only`, senza tasto di serie, comodi se hai due manette.

**Freni.** `W` li preme tutti e due a fondo. Con un asse puoi dosarli.

**Freno di parcheggio.** Tieni `W`, premi `RCtrl + B`, lascia `W`. Per toglierlo basta premere di nuovo i freni a fondo.

**Sterzo.** Il ruotino segue i pedali fino a circa 25 nodi. A velocità più alta è libero: per restare in pista usa i timoni e i freni. Sull’aereo vero sterza solo a pulsante premuto: con `LShift + S` scegli questo modo, poi tieni premuto `S` per sterzare.

> **SUGGERIMENTO**
> Assegna `LAlt + R` a un pulsante della manetta che riesci a tenere premuto mentre la muovi: in atterraggio ti serviranno insieme.

## Opzioni utili

- **Comunicazioni facilitate.** Con l’opzione attiva il menu radio sintonizza la UHF da solo.
- **Specchi.** `LCtrl + M` li accende e li spegne. Quando sono accesi riducono i fotogrammi al secondo.
- **Carburante illimitato e invulnerabilità.** La mod rispetta le due opzioni di DCS.
- **Kneeboard.** `RShift + K` apre in volo un riassunto di 6 pagine. Le checklist complete sono in questo manuale e nel PDF A5 da stampare, nella cartella `Doc` della mod.
- **Mouse.** Gli interruttori dell’abitacolo si cliccano, tranne quelli termici, che sono quasi tutti solo disegnati. Molti interruttori hanno anche comandi da assegnare, uno per ogni posizione.

L’elenco completo dei comandi è nel [capitolo 12](12_tasti.md).

## Aggiornare e togliere

Per aggiornare usa `OV-10D_Updater.exe`: sostituisce la cartella intera e non tocca i tasti assegnati. La versione precedente resta in `OV-10D_Aggiorna`, accanto a `Mods`.

La pagina `Livree` dello stesso programma mostra quelle del catalogo: `Installa` le mette in DCS, `Togli` le sposta nel Cestino. Con `+` ne aggiungi una che hai già. Le livree nuove si vedono dal prossimo avvio di DCS.

![La pagina delle livree](../img/02_livree_it.jpg)

Se vuoi dipingerne una, c’è un kit nella cartella `livree` del progetto su GitHub.

Per aggiornare a mano, cancella `OV-10D-Open` e copia la cartella nuova. Non mescolare le due versioni.

Fino alla 0.2.0 la mod si chiamava `OV-10A-Open`. L’updater toglie quella cartella e riporta tasti e livree sul nome nuovo. Se aggiorni a mano, salva prima le livree che avevi messo dentro la mod, poi cancella tu la cartella: con due copie DCS carica due Bronco. Infine copia il contenuto di `Config\Input\OV-10A-Open` dentro `Config\Input\OV-10D-Open`, creando la cartella se non c’è. Nelle missioni che avevi salvato devi inserire di nuovo l’aereo.

Per togliere la mod basta cancellare la cartella. I comandi che hai assegnato restano fra i salvataggi di DCS: se reinstalli la mod, li ritrovi.

## Fonti

- Nomi degli assi, zone delle corse, opzioni: file di comando e modello di volo della mod, versione 0.3.3.
- Posizioni delle leve di condizione: NAVAIR 01-OV10D-1, sezione 1.
