# Regole del manuale

Due lingue, stessa struttura: `it/NN_nome.md` e `en/NN_nome.md`, con gli stessi titoli nello stesso ordine, le stesse tabelle, le stesse figure e gli stessi numeri.
`python -X utf8 tools/make_manual.py` produce i PDF in `mod/OV-10D/Doc/`; `python -X utf8 tools/check_manual.py` li confronta.

## Contenuto
- Il manuale descrive **la mod come si comporta davvero**, letta nel codice, non l'aereo vero. Se la mod semplifica, lo dice.
- Testo nostro. Mai copiare o tradurre frasi, liste o figure dei NATOPS, del manuale tattico, di Eagle Dynamics o di altre mod: si usano i dati, riscritti.
- Un numero del manuale vero porta la fonte in fondo al capitolo ("NAVAIR 01-OV10D-1, pag. 1-62"); un valore stimato e' marcato `(stima)` / `(estimate)`.
- Cio' che non e' stato provato in DCS non si presenta come certo.
- Niente percorsi, nomi o indirizzi personali.

## Scrittura
- Si da' del tu, frasi brevi, una cosa per frase. Prima cosa fare, poi perche'. Niente gergo non spiegato: il glossario e' nel capitolo 13.
- Le scritte dei pannelli restano in inglese e in maiuscolo in tutte e due le lingue, fra apici inversi: `CONDITION`, `T.O./LAND`. Tasti fra apici inversi come nel gioco: `RShift + K`.
- Unita' dell'aereo: nodi, piedi, libbre, gradi Celsius. Conversione solo dove aiuta.
- Procedure: liste numerate, un'azione per riga, "comando - posizione", con il controllo da fare quando serve.
- Avvisi: riga che comincia con `> **ATTENZIONE**` / `> **WARNING**` (danno o perdita dell'aereo) oppure `> **NOTA**` / `> **NOTE**`.
- Figure: `![didascalia](../img/nome.jpg)`, larghezza massima 1600 px, JPEG. Solo immagini nostre.

## Capitoli
| File | Contenuto |
|---|---|
| 01_introduzione / 01_introduction | l'aereo, che cosa simula la mod, che cosa no, avvertenza d'uso solo per simulazione |
| 02_installazione / 02_installation | installazione, primi passi, assi e comandi da assegnare, opzioni |
| 03_abitacolo / 03_cockpit | pannello per pannello, figure con i numeri |
| 04_sistemi / 04_systems | motori ed eliche, carburante, elettrico, idraulico, flap, carrello, trim, luci, aria, avvisi |
| 05_procedure / 05_procedures | dal parcheggio allo spegnimento, notte, pioggia, campo corto |
| 06_volo / 06_flight | caratteristiche di volo, limiti, prestazioni |
| 07_radio_navigazione / 07_radio_navigation | UHF, FM, HF, interfono, SRS, TACAN, BDHI |
| 08_armamento / 08_weapons | armi, pannello, mirino, carichi storici, contromisure |
| 09_sensore / 09_sensor | FLIR e laser |
| 10_emergenze / 10_emergencies | avarie, spie, danni |
| 11_carico / 11_cargo | vano di carico e truppe, porte |
| 12_tasti / 12_controls | elenco dei comandi, generato da `Input/OV-10D/comandi.lua` |
| 13_appendici / 13_appendices | glossario, limiti noti, fonti, licenza |

## Aspetto e consultazione: accattivante, chiaro, facile da consultare
- Identita': verde scuro `#34463A` (quello della kneeboard), sabbia `#ECEAE0`, arancio `#D9772B` solo per richiami e numeri, rosso `#B3261E` per ATTENZIONE, ambra `#C98A00` per NOTA, grigio `#24282A` per il testo. Titoli Bahnschrift, testo Segoe UI, scritte dei pannelli Consolas. Gli stessi colori in grafici, schemi e figure.
- Ogni capitolo ha: apertura a tutta larghezza con una nostra immagine, numero grande e **"In breve"** (3-6 righe: le cose da ricordare); linguetta colorata sul bordo della pagina con il numero del capitolo; testatina con il titolo.
- Dentro il capitolo: un argomento per pagina o per blocco, paragrafi corti, molte figure. Mai piu' di mezza pagina di solo testo di seguito.
- Le procedure sono in riquadri a lista (azione a sinistra, posizione a destra, puntini in mezzo), uguali a quelle della kneeboard.
- Figure di quattro tipi: schermate vere di DCS o rendering, viste dell'abitacolo con i numeri, schemi vettoriali (SVG) dei sistemi e del circuito di volo, grafici di prestazione. SVG quando si disegna, JPEG quando e' un'immagine. Testo dentro le figure almeno 8 pt a stampa.
- Le figure con parole dentro esistono in due versioni: `img/NN_nome_it.svg` e `img/NN_nome_en.svg`; quelle senza parole hanno un file solo.
- In cima al manuale, dopo l'indice: una pagina **"Trova subito"** (che cosa ti serve -> pagina) e in fondo un indice analitico.
- Rimandi con collegamento: `[Sistema elettrico](04_sistemi.md#sistema-elettrico)`; l'impaginatore li trasforma in collegamenti dentro il PDF con il numero di pagina.

### Segni da usare nel Markdown
| Segno | Effetto |
|---|---|
| `> **IN BREVE**` / `> **AT A GLANCE**` seguito da un elenco | riquadro d'apertura |
| `> **ATTENZIONE**`, `> **NOTA**`, `> **SUGGERIMENTO**` / `> **WARNING**`, `> **NOTE**`, `> **TIP**` | riquadri colorati |
| blocco delimitato da tre apici inversi e la parola `checklist` | lista di procedura: prima riga il titolo, poi `azione .. POSIZIONE`; una riga che comincia con `#` e' una nota |
| `![didascalia](../img/x.jpg){.larga}` | figura a tutta larghezza; senza segno meta' pagina, `{.piccola}` un terzo |

## Tavoletta (kneeboard)
Le checklist hanno **una fonte sola**: `docs/manuale/checklist/*.yaml` o equivalente in Python, nelle due lingue. Da li' nascono le pagine in gioco, i riquadri `checklist` del capitolo 05 e 10 e una versione da stampare in A5.

## Strumenti e pannelli: solo immagini vere (vale piu' di ogni altra riga sull'aspetto)
- Uno strumento, un pannello, una spia, una levetta, lo schermo del FLIR, il mirino, la bussola: **sempre** un rendering del nostro abitacolo o una schermata di DCS, mai un disegno. I numeri e i richiami si scrivono sopra l'immagine vera, con `tools/make_manual_figures.py`.
- Le posizioni di una levetta o di una lancetta si mostrano rendendo l'abitacolo in quello stato (argomenti), non disegnandole.
- Restano disegnati solo gli schemi senza un oggetto da fotografare: impianti, circuito di volo, profili d'attacco, zone del laser, tempi, grafici.
- Anche le sagome dell'aereo negli schemi (stazioni, vano, parti dell'aereo) partono da un rendering del nostro modello, quando si puo'.

## Parole
- In italiano si scrive **kneeboard** (la kneeboard, le kneeboard), mai "tavoletta". In generale i termini che i piloti di DCS usano in inglese restano in inglese.

## Kneeboard: 6 pagine al massimo (vale piu' di cio' che e' scritto sopra)
- Nella kneeboard di DCS ci sono **6 pagine** per lingua, sintetiche e schematiche: 1 avviamento, 2 decollo e salita, 3 atterraggio e limiti, 4 armi, 5 sensore, radio e navigazione, 6 emergenze.
- Le liste complete stanno nel manuale e nel PDF A5 da stampare (`mod/OV-10D/Doc/OV-10D_Checklist_A5_*.pdf`), che resta com'e'.
- Le pagine si fanno a parte (`docs/manuale/kneeboard/`, `tools/make_kneeboard.py`), non dai capitoli. Il manuale parla di 6 pagine e non di 48.
