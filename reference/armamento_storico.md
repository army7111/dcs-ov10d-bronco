# Armamento storico dell'OV-10 Bronco (ricerca del 27/12/2026)

Regola della mod: un'arma c'e' solo se **un Bronco l'ha portata davvero in servizio** e **un manuale dell'OV-10D la ammette**, stazione per stazione.
"Portata" non vuol dire "sparata in guerra": dove il lancio non risulta e' scritto. Manuali: NATOPS NAVAIR 01-OV10D-1 (1982, "NATOPS"),
NWP 55-6-OV10A/D Vol. I Rev. E (giugno 1992, "TACMAN"). Dove si contraddicono vale il 1992, salvo il SUU-11, che nel 1992 non c'e' piu'.

## Nella mod

| Arma | Chi e quando | Stazioni | Certezza dell'uso | Fonti |
|---|---|---|---|---|
| 4 M60C da 7.62, 500 colpi l'una, 550 colpi/min | tutti; nel Golfo VMO-2 le tolse dopo pochi giorni | sponsoni | alta | NATOPS 8-1, FO-5; TACMAN fig. 4-10; [1] |
| Zuni WP in LAU-10 | Marines in Vietnam; OV-10D+ nel Golfo, il carico tipico. Lancio nel Golfo non trovato | 1 2 4 5 L R | media | [1]; TACMAN A-4 |
| Zuni HE in LAU-10 | VAL-4, Vietnam | 1 2 4 5 L R | alta | [2] [3]; TACMAN A-4 |
| 2.75 WP in LAU-68 | USAF, Marines, VAL-4; OV-10D+ nel Golfo | 1 2 4 5 L R | alta / media nel Golfo | [1]; Project CHECO 1969 |
| 2.75 HE in LAU-68 | USAF, Marines, VAL-4; nel Golfo medio-bassa | 1 2 4 5 L R | alta | Project CHECO 1969; [1] [4] |
| 2.75 illuminanti in LAU-68 | VMO-2 nel Golfo, un solo testimone; la sigla M257 e' dedotta dal TACMAN | 1 2 4 5 L R | media | [1]; TACMAN 4-5 |
| 2.75 HE da 19 tubi (LAU-61) | VAL-4, Vietnam | 1 2 4 5 | media | [2]; TACMAN A-4 |
| LUU-2 in SUU-25 | Golfo, note generali della fonte | 1-5 | bassa | [1]; TACMAN A-7. Ali: il TACMAN si contraddice (1-14, A-7), escluse |
| SUU-11 da 7.62 | VAL-4, Vietnam | 1 2 4 5 (al centro no: sul D sparerebbe sulla torretta del FLIR; sull'A di VAL-4 si') | alta | [2] [3]; NATOPS 1-69, 8-4 |
| GPU-2/A da 20 mm, M197 a tre canne, 300 colpi, 586 lb | VMO-2, Vietnam, dal febbraio 1970 (OV-10A, secondo la fonte) | 2 4, con 1, 3 e 5 vuote; si sgancia solo con la maniglia | medio-bassa: il documento dell'OV-10 Bronco Association e' stato visto solo nel riassunto di un motore di ricerca | blackpony.org/vsky-paper.pdf (il 29/12/2026 non risponde); TACMAN fig. A-1; NATOPS 1-69, 8-4. Prova a terra o in volo, non impiego: OV-10A a China Lake, 29/6/1972 [Wikimedia Commons] |
| CBU-55/B aria-combustibile | VAL-4, maggio 1971 - marzo 1972 | 1-5 | media | [2]; TACMAN A-5 |
| Mk 81 | Venezuela, 27 novembre 1992 | 1-5 | media | [5]; TACMAN A-3 |
| Mk 82 | Filippine, Marawi 2017 | 1-5 | media | [6]; TACMAN A-3 |
| AIM-9L, AIM-9M su LAU-7 | OV-10D+ e A dei Marines nel Golfo: prima due, poi uno; lancio non trovato | L R | alta | [1]; TACMAN A-4 |
| Serbatoio 150 gal | USAF, Marines | 3 | alta | [1]; TACMAN A-6 |
| Serbatoio USAF 230 gal | USAF in Vietnam; Golfo | 3 | alta | [1]; TACMAN A-6 |
| Serbatoi 100 gal | OV-10D, solo trasferimenti | L R | alta | [1]; TACMAN A-6 |

Carichi pronti del Golfo, dalla tabella di [1], configurazioni 10, 11 e 13. La tabella e' vista **da davanti** [deduzione dalle pagine dell'A-10 e dell'F-15E dello stesso sito]: la colonna di destra e' l'ala sinistra. Nella 13 la fonte ha il serbatoio da 230 galloni, noi il 150 per il peso.

## Fuori dalla mod

- **Solo autorizzati, nessun impiego trovato**: Mk 82 e Mk 81 Snakeye, Mk 83, Mk 77, 2.75 controcarro (Mk 5) e a freccette, SUU-44/A, serbatoio Aero 1D da 300 galloni.
- **Mk 4 HIPEG da 20 mm**: usato da VAL-4 ma nessun manuale del D lo ammette.
- **APKWS**: solo i due OV-10G+ di Combat Dragon II (Iraq 2015), non il D.
- **Mk 24, B-37K**: bengala dell'USAF in Vietnam; al loro posto i LUU-2.

## Come sono fatti in DCS

- Razzi da 2.75: DCS ha il motore Mk 66, il Vietnam aveva il Mk 40/Mk 4. Restano quelli di serie.
- Zuni WP: razzo di DCS con testata fumogena. Mk 34 Mod 0: 51 lb, fumo per 4-5 minuti, qui 270 s [TACMAN 4-7]; razzo 130.6 lb contro i 130.4 di 4-14, LAU-10 pieno 664 lb. Lunghezza, calibro e intensita' del fumo sono STIME.
- CBU-55: DCS non ha l'effetto aria-combustibile, ogni BLU-73 e' un'esplosione da 65 kg equivalenti [STIMA].
- SUU-11: cannone M134 di DCS a 4000 colpi/min, la piu' alta delle due del SUU-11A/A (2000 o 4000: en.wikipedia.org/wiki/List_of_U.S._aircraft_gun_pods); le canne non girano.
- Vampa di volata: M60C piccola (parafiamma a fessure), SUU-11 a palla, GPU-2/A a goccia. Colore e durata vera dalla prova dell'XM197 del 1971 [DTIC ADA194986]; misure e intensita' sono STIME, spiegate in
  `blender/scripts/muzzle_flash.py`. Niente vampa per bombe, serbatoi e SUU-25 (bengala espulsi, non sparati); razzi e AIM-9 usano i motori di DCS.
- GPU-2/A: DCS non ha l'M197 fra i cannoni dei contenitori. E' l'M61 di serie con le sue munizioni 20x102 mm, a 750 colpi/min: NATOPS (1-69) e TACMAN (A-6) vietano la cadenza alta (1500) senza la modifica AAC-716.
  Un tracciante ogni cinque colpi, resistenza Cx, vibrazione e raffica minima sono STIME. Foto di VMO-1 del 1970 su Commons col nome GPU-2: il contenitore ha una canna sola e lunga e sembra un Mk 4, non usata come prova.
- AIM-9L sul D: il NATOPS 1982 dice impianto missili non funzionante; nel 1992 e' ammesso sugli aerei con AFC-90. Il tono e' sintetico, tarato su misure (29/12/2026, solo ascolto in rete, nessuna registrazione copiata):
  aggancio = righe a 1125-1750 Hz distanti 125 Hz, dal nastro degli F-14 del 4 gennaio 1989 (AIM-9M, YouTube PIUowqD0uY8, 7:38-7:48); ricerca = righe a 600-980 Hz distanti 62 Hz, da una raccolta senza origine
  dichiarata (YouTube DzsIBqYYJHA) il cui tono d'aggancio coincide col nastro, quindi STIMA. Stima anche il passaggio dall'uno all'altro.
- Serbatoio da 230 galloni: misure ricavate da una foto e dal volume [STIMA]. Pesi: 1774 lb pieno, 246 vuoto, 1528 di carburante [TACMAN A-9, tavola dell'OV-10A; quella del D, A-12, non da' il pieno].
- AIM-9M: missile di serie sul nostro attacco `{OV10_AIM9M}`, 310 lb e 114 dopo il lancio [TACMAN A-12]. Quello di serie, `{AIM-9M-ON-ADAPTER}`, pesa 279 e 90: resta ammesso per le missioni gia' salvate.
  Non simulati: raffreddamento del cercatore, almeno 1 minuto prima del lancio, e il suo pannello con SELECT, TONE VOL e COOLANT [TACMAN 1-7].
- CBU-55: 90.5 in di lunghezza [TACMAN 4-34], apertura a 1.0 s, il minimo della FMU-83/B [4-59]; ne servono altri 2.2 perche' le tre bombe si armino [4-59]. Mai due su stazioni vicine: 1-3-5 oppure 2-4 [A-5].
  Con le alette ripiegate A-5 ne ammette cinque, ma il nostro modello le ha aperte. Lo sgancio e' singolo per il TACMAN (A-5); il NATOPS del 1982 ammette anche coppia e salva (1-66).
- Mk 81 e Mk 82, spolette: la vera dei Bronco venezuelani e filippini e' NON TROVATA. Nei carichi pronti: M904E4 nel naso a 8 s, coda chiusa, come per l'OV-10D dei Marines [TACMAN 4-49, 4-79, 4-80; STIMA per gli altri due]. Le spolette
  elettriche sull'OV-10 non ci sono [4-28]. I 4 s di serie di DCS il manuale li ammette solo per le bombe frenate [4-49], e la mod ha solo le lisce: per quelle, sull'OV-10D con richiamata a 2-3 g, parte da 8 s [4-79, 4-80].
  Quote minime della Mk 82 liscia a 8 s [4-70]: livellata 1400 ft a 200 KTAS e 1229 a 250, a -20 gradi 2230 a 200. Il 1400 e' segnato F, il limite per evitare le schegge, non per l'armamento: vale uguale anche a 4 s. DCS conta 8 s giusti, il manuale 8.8 con la tolleranza [4-72]: in caduta livellata la bomba si arma dopo circa 1015 ft [conto]. Le schegge DCS non le simula.
- Ordine di sgancio: ali, 1, 5, 2, 4, 3. Dall'esterno all'interno e' scritto per la Mk 81 [NATOPS 1-65] e per la CBU-55 su 1-3-5 [1-66]; per la Mk 82 e per le ali e' una STIMA. Con una CBU-55 sulla 2 o sulla 4 la 3 va prima di loro.
- BOMB ARM su TAIL alimenta solo il solenoide di coda [TACMAN 1-1]: con la sola M904E4 nel naso la bomba cade inerte [deduzione], e cosi' fanno Mk 81 e Mk 82 nella mod. Il codice non sa quale spoletta e' montata: chi ne mette a mano
  una di coda non la arma con TAIL. L'unica di coda che il TACMAN ammette sulle lisce e' la Mk 346, a ritardo da 30 minuti a 33 ore [4-54], che nei Lua in chiaro di DCS non c'e'. La CBU-55 si arma nelle due posizioni, come dice la procedura [4-35].
- Una bomba sganciata in sicura puo' esplodere lo stesso all'impatto [TACMAN 4-28, 4-44]: anche in emergenza valgono quote minime e distanze. Non simulato.
- Distanze dalle truppe [TACMAN 10-72], errore di lancio compreso, attacco parallelo alla linea amica: Mk 82 liscia 250 m e razzi da 2.75 100 m per il 10% di probabilita' di mettere fuori combattimento un soldato sdraiato; 425 e 175 m per lo 0.1%.
- Sgancio d'emergenza: bombe inerti con MASTER ARM su OFF o BOMB ARM su SAFE [TACMAN 1-5]. A impianto spento o a carrello giu' cadono inerti, perche' la barra d'armamento e' morta [NATOPS 8-1; deduzione]. 0.05 s fra una e l'altra [STIMA].
- Nastro dei traccianti: uno ogni cinque colpi sugli M60C dell'OV-10A dell'USAF, Misty Bronco, aprile 1969 [Project CHECO, DTIC ADA487280, pag. 13]. Per i Marines nel 1991 e per il SUU-11 e' una STIMA per analogia. Nella mod dal 29/12/2026, M60C a 550 colpi/min [TACMAN 4-18, 4-19]; la SUU-11 ricomincia il nastro a ogni raffica di 12, quindi puo' darne 2 su 12.
- Pesi al decollo dei carichi pronti: `tools/check_carichi.py`. Dove col pieno interno si passano i 14444 lb [NATOPS 1-64] il nome dice il carburante massimo. Come i Marines ci stessero dentro nel 1991 e' NON TROVATO.

## Pagine lette

[1] https://dstorm.eu/pages/loadout/ov-10.html · [2] https://blackpony.org/intro.htm ·
[3] https://laststandonzombieisland.com/2019/01/03/black-ponies-at-50/ · [4] https://www.ov10squadron.com/ghost-riders-bronco-revival/ ·
[5] http://fdra-aereo.blogspot.com/2013/04/guerra-aerea-intento-de-golpe-de.html · [6] https://www.key.aero/article/battle-marawi

Misure dei modelli: Aero 1C dal disegno Douglas in tailspintopics.blogspot.com (31/7/2011); SUU-11 dal T.O. dell'O-2 su chancefac.net; CBU-55 da aviationsmilitaires.net; GPU-2/A 127.6 x 19.0 in [TACMAN 1992, 4-20], forma da una foto dell'Hill Aerospace Museum (flickr.com/photos/rocbolt/52733033607, solo guardata).
Non lette, perche' chiuse o a pagamento: USNI Proceedings aprile 1988, storia ufficiale di VMO-6, libri Osprey.
