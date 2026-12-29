# OV-10A Bronco — dati reali per il modello di volo

Raccolta di dati pubblici e citabili sul North American Rockwell OV-10A. Ricerca del 2026-12-13.

**Regole usate**

- Ogni numero ha la sua fonte. Nessun valore è inventato o interpolato.
- **P** = fonte primaria (manuale di volo, rapporto NASA/DTIC, dati del costruttore, scheda di museo ufficiale). **S** = fonte secondaria (siti, libri divulgativi, manuali di simulatori).
- "Derivato" = calcolato da me a partire da valori citati; il calcolo è scritto nelle note.
- "Lettura da grafico" = valore letto a occhio su un diagramma, quindi approssimato.
- Raccolta fatta prima di leggere i manuali NATOPS. I dati "da manuale" di questa pagina vengono dalle pagine del manuale reale riprodotte nel manuale AzurPoly (fonte F6): valori letti, nessuna figura copiata. I dati presi dopo dai NATOPS NAVAIR 01-60GCB-1 e 01-OV10D-1 stanno nel codice e in `fm/README.md`, con il numero di pagina, e dove non concordano prevalgono.

**Fonti principali (sigle usate nelle tabelle)**

| Sigla | Documento | URL | Tipo |
|---|---|---|---|
| F1 | North American Rockwell NR70H-570, "An Investigation of Landing Gear – Soft Soil Interaction Utilizing the OV-10A Aircraft", gen. 1971 (DTIC AD0729685). Appendice A3 "OV-10A General Data", pagine A3-3, A3-4, A4-4 | https://archive.org/details/DTIC_AD0729685 (pagina A3-4: https://archive.org/download/DTIC_AD0729685/page/n232.jpg) | P (costruttore) |
| F2 | NASA TM X-62,320, "Takeoff and landing performance and noise measurements of a deflected slipstream STOL airplane…", Ames. Tabella I. **Aereo: YOV-10A modificato** (ala 34 ft, motori T53, flap a cilindro rotante) | https://ntrs.nasa.gov/citations/19740005607 | P, ma aereo diverso dall'OV-10A di serie |
| F3 | NASA TM-109168, "Flutter Clearance Flight Tests of an OV-10A Airplane Modified for Wake Vortex Flight Experiments", 1995 | https://ntrs.nasa.gov/citations/19950019961 | P |
| F4 | NAVAIR 01-60GCB-1T / NWP 55-6-OV10A/D, OV-10A/D Tactical Manual, 1992 (testo OCR, incompleto: manca l'Appendice A) | distribuzione limitata: nessun collegamento (vedi `README.md`) | P |
| F5 | Project CHECO, "OV-10 Operations in SEAsia", 1969 (DTIC ADA487280) | https://archive.org/details/DTIC_ADA487280 | P |
| F6 | AzurPoly "OV-10 Bronco – Flight Manual – Rev.5" (manuale di un add-on per simulatore). Riproduce diagrammi originali del manuale di volo, marcati "Based on: flight test data – Data as of 15 June 1969" | https://downloads.justflight.com/support/manuals/AzurPolyOV10ManualRev5.pdf | S per il testo; i diagrammi sono scansioni di un manuale reale (quale, non è dichiarato) |
| F7 | National Museum of the USAF, scheda OV-10A | https://www.nationalmuseum.af.mil/Visit/Museum-Exhibits/Fact-Sheets/Display/Article/196062 | P (museo) |
| F8 | Hurlburt Field, scheda OV-10 | https://www.hurlburt.af.mil/About-Us/Fact-Sheets/Fact-Sheets/Article/204576/ov-10-bronco/ | P (museo/USAF) |
| F9 | National Naval Aviation Museum (NHHC), scheda OV-10 | https://www.history.navy.mil/content/history/museums/nnam/explore/collections/aircraft/o/ov-10-bronco.html | P (museo) |
| F10 | Wikipedia EN, "North American Rockwell OV-10 Bronco" (specifiche da Jane's 1984-85, **miste A/D**) | https://en.wikipedia.org/wiki/North_American_Rockwell_OV-10_Bronco | S |
| F11 | Greg Goebel, "Rockwell OV-10 Bronco" (da Mesko, *OV-10 Bronco in Action*) | https://gvgoebel.nekoweb.org/av/avbronco.html | S |
| F12 | FlightGear wiki, OV-10A | https://wiki.flightgear.org/North_American_OV-10A_Bronco | S |
| F13 | This Day in Aviation, 16 luglio 1965 | https://www.thisdayinaviation.com/tag/garrett-airesearch-t76-g/ | S |
| F14 | Plane & Pilot, "Flying the Bronco" (Patty Wagstaff, OV-10A Cal Fire) | https://www.planeandpilotmag.com/article/flying-the-bronco/ | S (resoconto di pilota) |
| F15 | aero-web.org, specifiche OV-10A | https://aero-web.org/specs/narock/ov-10a.htm | S |
| F16 | all-aero.com, Garrett TPE331/T76 | https://all-aero.com/2025/01/06/garrett-tpe331-tse331-t76-honeywell-tpe331-alliedsignal-tpe-331/ | S |

---

## 1. Manuali di volo e dati di prestazione

### 1.2 Velocità di decollo, flap 20° (diagramma "Take-off distance", F6 pag. 60)

| Peso | Velocità di decollo | Fonte | P/S | Note |
|---|---|---|---|---|
| 8.000 lb (3.629 kg) | 78 KIAS (144 km/h) | F6 | P riprodotta in S | Tabella stampata sul diagramma, sigla VA-1-158A |
| 9.000 lb (4.082 kg) | 83 KIAS (154 km/h) | F6 | idem | |
| 10.000 lb (4.536 kg) | 87 KIAS (161 km/h) | F6 | idem | |
| 11.000 lb (4.990 kg) | 91 KIAS (169 km/h) | F6 | idem | |
| 12.000 lb (5.443 kg) | 95 KIAS (176 km/h) | F6 | idem | |
| 13.000 lb (5.897 kg) | 99 KIAS (183 km/h) | F6 | idem | |
| 14.000 lb (6.350 kg) | 103 KIAS (191 km/h) | F6 | idem | |

Altre informazioni dello stesso diagramma (F6 pag. 58, 60, 61):

| Parametro | Valore | Fonte | P/S | Note |
|---|---|---|---|---|
| Flap per il decollo | 20° | F6 | idem | Wagstaff (F14) parla di 10° sugli aerei Cal Fire |
| Scala della coppia all'albero elica | da 1.200 a 2.200 lb·ft (1.627–2.983 N·m) | F6 | idem | La "30 minute limit zone" inizia poco sotto 1.900 lb·ft (lettura da grafico) |
| Correzione pendenza pista | +4% di corsa per ogni 1% di pendenza | F6 | idem | |
| Limite di vento al traverso | 20 kt (37 km/h) | F6 pag. 58 | S | Testo AzurPoly |
| Linea limite monomotore | "100 FPM R/C at MIL rated power with flaps and gear up" | F6 pag. 61 | P riprodotta in S | Il diagramma segna la condizione oltre la quale non si salgono 100 ft/min con un motore. La linea è quasi verticale attorno a 2.500 ft di corsa e taglia le curve di peso da circa 10.000 a 13.000 lb secondo il fattore di decollo (lettura da grafico, da rifare ad alta risoluzione) |
| Superfici previste dal diagramma | cemento asciutto, erba corta, erba lunga | F6 pag. 61 | idem | Le distanze vanno lette sul diagramma: non le ho trascritte |

### 1.3 Velocità di avvicinamento e atterraggio, flap 40° (diagramma "Landing distance", F6 pag. 73)

| Peso | Velocità | Fonte | P/S | Note |
|---|---|---|---|---|
| 8.000 lb (3.629 kg) | 69 KIAS (128 km/h) | F6 | P riprodotta in S | Sigla VA-1-146A; piena inversione di spinta, pista dura asciutta |
| 9.000 lb (4.082 kg) | 72 KIAS (133 km/h) | F6 | idem | |
| 10.000 lb (4.536 kg) | 76 KIAS (141 km/h) | F6 | idem | |
| 11.000 lb (4.990 kg) | 80 KIAS (148 km/h) | F6 | idem | |
| 12.000 lb (5.443 kg) | 83,5 KIAS (155 km/h) | F6 | idem | |
| 13.000 lb (5.897 kg) | 87 KIAS (161 km/h) | F6 | idem | |

Note stampate sul diagramma: per superare un ostacolo di 50 ft aumentare la corsa del 70%; ogni nodo in più al contatto aggiunge 25 ft (7,6 m) di corsa; senza inversione di spinta aumentare la corsa del 50%.

### 1.4 Salita a potenza militare (diagramma "Military power climb", F6 pag. 63)

Velocità di salita in KIAS per indice di resistenza (drag index) 0 / 50 / 100:

| Quota | Drag 0 | Drag 50 | Drag 100 | Fonte | P/S |
|---|---|---|---|---|---|
| Livello del mare | 134 (248 km/h) | 127 (235) | 120 (222) | F6 | P riprodotta in S |
| 5.000 ft (1.524 m) | 129 (239) | 123 (228) | 116 (215) | F6 | idem |
| 10.000 ft (3.048 m) | 125 (232) | 119 (220) | 113 (209) | F6 | idem |
| 15.000 ft (4.572 m) | 122 (226) | 117 (217) | 112 (207) | F6 | idem |
| 20.000 ft (6.096 m) | 122 (226) | 117 (217) | 112 (207) | F6 | idem |
| 25.000 ft (7.620 m) | 119 (220) | 115 (213) | 110 (204) | F6 | idem |
| 30.000 ft (9.144 m) | 113 (209) | 109 (202) | 104 (193) | F6 | idem |

I tempi di salita sono sul diagramma (pesi da 8.000 a 14.000 lb): non trascritti. F14 riporta una salita "a Vy di 120 nodi" (aereo Cal Fire alleggerito).

### 1.5 Crociera e discesa

| Parametro | Valore | Fonte | P/S | Note |
|---|---|---|---|---|
| Velocità di massima autonomia chilometrica | fra 120 e 180 KIAS (222–333 km/h) secondo peso, quota e drag index | F6 pag. 67 | P riprodotta in S | È il campo dell'asse del diagramma VA-1-86C; i singoli valori vanno letti sul grafico |
| Consumo chilometrico | asse da 26 a 58 miglia nautiche ogni 100 lb di carburante | F6 pag. 68 | idem | Campo dell'asse del diagramma VA-1-87A |
| Discesa normale (motori al minimo, flap e carrello su), velocità | circa 177 KIAS (328 km/h) al livello del mare, circa 130 KIAS (241 km/h) a 28.000 ft | F6 pag. 70 | idem | Lettura da grafico |
| Discesa normale, rateo al livello del mare | circa 1.250 ft/min (6,4 m/s) a 8.000 lb; circa 1.330 (6,8) a 10.000 lb; circa 1.510 (7,7) a 12.000 lb | F6 pag. 70 | idem | Lettura da grafico, ±50 ft/min |
| "Cruise ceiling" indicato sul diagramma di discesa | fra 24.000 e 28.000 ft secondo il peso | F6 pag. 70 | idem | Lettura da grafico |
| Crociera operativa in Vietnam | 150–180 kt (278–333 km/h) | F5 | P | |
| Velocità nominale di prova NASA | 120 kt (222 km/h) | NASA TM-1999-209552, https://ntrs.nasa.gov/citations/19990107328 | P | |

### 1.6 Velocità di riferimento e limiti

| Parametro | Valore | Fonte | P/S | Note |
|---|---|---|---|---|
| Stallo con flap giù | 70 kt (130 km/h) | F6 pag. 53 | S | "Indicativo", peso non dichiarato |
| Stallo con flap su | 80 kt (148 km/h) | F6 pag. 53 | S | Idem |
| Rotazione | 90 kt (167 km/h) | F6 pag. 53 | S | |
| Salita iniziale | 130 kt (241 km/h) | F6 pag. 53 | S | |
| Avvicinamento | 100 kt (185 km/h) | F6 pag. 53 | S | Più alto dei valori del diagramma al § 1.3 |
| Miglior planata, senza flap | 130 kt (241 km/h) | F6 pag. 53 | S | |
| Velocità massima con flap estesi | 130 kt (241 km/h) | F6 pag. 53 | S | Un utente del forum DCS cita 158 kt per i flap a metà "come nel manuale NAVAIR": https://forum.dcs.world/topic/309107-caucasus-training-missions-for-the-ov-10a-bronco-user-mod/ (pagina non verificata, bloccata) |
| "VNO / velocità massima in aria turbolenta" | 250 kt (463 km/h) | F6 pag. 53 | S | |
| Velocità massima in picchiata | 350 kt (648 km/h) | F12 | S | F4 § 3.3 dice che nello sgancio in volo livellato "la velocità può arrivare a 350 nodi" |
| Picchiata citata nel rapporto CHECO | 400 kt (741 km/h) | F5 | P | In contrasto con i 350 kt sopra |
| Massima velocità in volo livellato misurata (aereo NASA con aste di misura) | 225 KEAS (417 km/h) | F3 | P | |
| Massima velocità provata senza flutter | 330 KEAS (611 km/h) a 5.000 ft, in picchiata | F3 | P | L'indicatore del pilota leggeva circa 2 kt in meno |
| Velocità di flutter calcolata (OV-10D) | 432 KEAS (800 km/h), circa 16 Hz | F3 | P | Dato dell'OV-10D |
| Velocità massima con portello di carico rimosso | 300 KIAS (556 km/h) | F4 § 10.13.4 | P | |
| Fattore di carico di progetto | "fino a 8 g" | F10 (nota 9) | S | Limiti operativi dal manuale: non trovati |
| g usati in addestramento tattico | uscita dalla picchiata 2–3 g; salita "pop-up" 2–4 g; "non più di 3 g" in virata di formazione perché la perdita di velocità è critica | F4 § 3.2.2.5, 3.5.1, 7.3.5 | P | |
| Miglior velocità di manovra contro caccia | 200 KIAS (370 km/h); 170 KIAS (315 km/h) minimi in uscita dall'attacco | F4 § 7.6.2, 3.2.2.5 | P | |
| Velocità di sgancio in picchiata | 220–250 kt, ottimale 240 KTAS (444 km/h); angoli 10°, 20°, 30° (il più usato), 45° | F4 § 3.2 | P | |
| Lancio paracadutisti | 100–110 KIAS; vietato sopra 130 KIAS | F4 § 10.13.5.2 | P | |
| Velocità all'atterraggio misurate (prove su terreno soffice, 1969) | da 53,4 a 79,8 kt (99–148 km/h) al contatto | F1 pag. A4-4 | P | Pesi 9.755–10.547 lb |
| Velocità di discesa al contatto | provata fino a 16,69 ft/s (5,1 m/s); progetto 20 ft/s; rottura forcella anteriore a 20,4 ft/s | F1 pag. A4-2, A4-4 | P | |

---

## 2. Rapporti NASA / NACA / DTIC

| Rapporto | Contenuto utile | URL | P/S | Note |
|---|---|---|---|---|
| NR70H-570 (DTIC AD0729685), 1971 | Tabella "OV-10A General Data", trittico quotato con stazioni di fusoliera, cinematica e inerzie del carrello, curve degli ammortizzatori, modi flessibili | https://archive.org/details/DTIC_AD0729685 | P | **La fonte migliore trovata per la geometria.** 113 MB l'intero elemento |
| NASA TM X-62,320 | Geometria, superfici di comando, momenti d'inerzia del YOV-10A modificato | https://ntrs.nasa.gov/citations/19740005607 | P | 9 MB, 61 pagine. Aereo non di serie |
| NASA CR-2135 (Cichy, Harris, MacKay, 1972) | Prove di volo del YOV-10 con flap a cilindro rotante: qualità di volo a bassa velocità | https://ntrs.nasa.gov/citations/19730004293 | P | Letto il 27/12: vedi «Prove di volo NASA CR-2135» |
| NASA TM X-62,166 | Rumore del YOV-10A STOL, galleria e volo | https://ntrs.nasa.gov/citations/19720019381 | P | Non letto |
| NASA TN D-5142 e 19680009720 | Prove in galleria Ames del concetto di flap a cilindro | https://ntrs.nasa.gov/citations/19700013803 | P | Non letti |
| NASA TM-109168 (1995) | Velocità di prova, frequenze strutturali dell'OV-10A | https://ntrs.nasa.gov/citations/19950019961 | P | Testo letto |
| NASA TM-111259 (1995) e TM-1999-209552 | OV-10A NASA per vortici di scia: strumentazione, tarature dell'angolo d'attacco | https://ntrs.nasa.gov/citations/19960012200 e https://ntrs.nasa.gov/citations/19990107328 | P | Nessun dato aerodinamico di base |
| NASA RP-1187 (1987) | Storia dei programmi Ames, compreso l'OV-10 | https://ntrs.nasa.gov/citations/19880010083 | P | Non letto |
| DTIC ADA111492 | Analisi di tolleranza al danno della forcella del carrello anteriore OV-10A | https://archive.org/details/DTIC_ADA111492 | P | Non letto |
| DTIC ADA053703 e ADA048930 | Rumore dell'OV-10A (in cabina e a terra) | https://archive.org/details/DTIC_ADA053703 | P | Utili per i suoni, non per il volo |

**Attenzione:** NASA TN D-4141 ("Results of a brief flight investigation of a COIN-type STOL aircraft") compare nelle ricerche su "OV-10" ma riguarda il **Convair Model 48 Charger**, non il Bronco. Non usarlo.

Il sito apps.dtic.mil era in manutenzione durante la ricerca: non ho potuto cercare né aprire i rapporti DTIC sulle prove di volo dell'OV-10A. I numeri AD0870260 e AD0876022 sono usciti da una ricerca web sull'OV-10, ma non so nemmeno se riguardino questo aereo (un terzo risultato, ADA109529, riguarda l'OV-1D Mohawk).

### 2.1 Momenti d'inerzia (solo YOV-10A modificato, F2 Tabella I)

| Parametro | Valore | Fonte | P/S | Note |
|---|---|---|---|---|
| Peso lordo di riferimento | 11.582 lb (5.253 kg) | F2 | P | Baricentro al 22,0% della corda |
| Ixx (rollio) | 12.440 slug·ft² (16.866 kg·m²) | F2 | P | La seconda cifra in slug·ft² è poco leggibile; il valore SI stampato conferma |
| Iyy (beccheggio) | 13.740 slug·ft² (18.629 kg·m²) | F2 | P | |
| Izz (imbardata) | 24.240 slug·ft² (32.865 kg·m²) | F2 | P | |
| Ixz | 2.060 slug·ft² (2.793 kg·m²) | F2 | P | |

Questi valori valgono per un aereo con ala di 34 ft, motori Lycoming T53 più pesanti, eliche da 9,42 ft, alberi di interconnessione e carrello fisso. Per l'OV-10A di serie non ho trovato inerzie pubblicate.

---

## 3. Geometria

### 3.1 OV-10A di serie (F1, tabella "OV-10A General Data", pag. A3-4)

| Parametro | Valore | Fonte | P/S | Note |
|---|---|---|---|---|
| Superficie alare totale | 291 sq ft (27,03 m²) | F1 | P | |
| Apertura alare | 40,0 ft (12,19 m) | F1 | P | |
| Corda (costante) | 87,25 in (2,216 m) | F1 | P | Rapporto di rastremazione 1,0 |
| Allungamento | 5,51 | F1 | P | 40²/291 dà 5,50 |
| Freccia al 25% della corda | 0° | F1 | P | |
| Profilo alare | NACA 64(2)A-315 (modificato) | F1 | P | Conferma il "64A315" delle fonti secondarie |
| Diedro | 0° | F1 | P | |
| Calettamento rispetto alla linea di riferimento di fusoliera | +3,0° | F1 | P | |
| Corda media aerodinamica: 25% alla stazione di fusoliera | FS 187,88 in (4,772 m) | F1 | P | Distanza verticale dalla linea di riferimento: 30,4 in (0,772 m) |
| Flap | "NAA double slotted", con deflettore | F1 | P | |
| Superficie flap totale | 38,0 sq ft (3,53 m²) | F1 | P | |
| Deflessione massima flap | 40° | F1 | P | Posizione di decollo 20° (F6) |
| Corda flap | 28,5% della corda alare | F1 | P | Terza cifra poco nitida sulla scansione |
| Alettoni | bilanciamento interno sigillato | F1 | P | |
| Superficie alettoni totale | 14,42 sq ft (1,340 m²) | F1 | P | |
| Apertura di un alettone | 79,25 in (2,013 m) | F1 | P | |
| Corda alettone dietro la cerniera | 15% della corda alare | F1 | P | |
| Deflessione alettoni | 25° su / 25° giù | F1 | P | |
| Aletta a molla (esterna) dell'alettone | apertura 42,75 in, corda 4 in; ±20° | F1 | P | |
| Aletta a ingranaggio (interna) dell'alettone | apertura 36,50 in, corda 4 in; ±25° | F1 | P | |
| Diruttori | a piastra; 49,75 in (1,264 m) per lato | F1 | P | Quattro piastre a ventaglio per semiala (F6 pag. 32, F11) |
| Posizione diruttori in apertura | stazione alare da 104,25 a 154,0 in (2,648–3,912 m) | F1 | P | |
| Posizione diruttori in corda | 58,7% della corda | F1 | P | |
| Sporgenza massima diruttori | 7,625% della corda | F1 | P | |
| Piano orizzontale: superficie | 70,48 sq ft (6,548 m²) | F1 | P | |
| Piano orizzontale: apertura | 175 in (4,445 m) | F1 | P | |
| Piano orizzontale: corda | 58,0 in (1,473 m) | F1 | P | Allungamento 3,02 |
| Piano orizzontale: profilo | NACA 66-012 (modificato) | F1 | P | |
| Piano orizzontale: calettamento | 1° | F1 | P | Con nota di revisione illeggibile |
| Piano orizzontale: 25% della corda media | FS 429,012 in (10,897 m); 93,750 in sopra la linea di riferimento | F1 | P | |
| Braccio di coda (25% ala – 25% piano orizzontale) | 241,13 in (6,125 m) | Derivato da F1 | — | 429,012 − 187,88 |
| Equilibratore: superficie | 18,9 sq ft (1,756 m²) | F1 | P | |
| Equilibratore: apertura | 167,622 in (4,258 m) | F1 | P | |
| Equilibratore: corda dietro la cerniera | 28,0% | F1 | P | Seconda cifra poco nitida |
| Equilibratore: deflessione | 35° su / 25° giù | F1 | P | F2 dà 35° su / 20° giù per il YOV-10A |
| Alette dell'equilibratore | a molla (esterne) e a ingranaggio (interne): apertura 83,8 in, corda 3,75 in ciascuna; alette a molla 20° su / 28° giù; a ingranaggio 75% della corsa dell'equilibratore | F1 | P | |
| Deriva (doppia): superficie per lato | 32,44 sq ft (3,014 m²) | F1 | P | |
| Deriva: freccia del bordo d'attacco | 32° | F1 | P | |
| Deriva: allungamento | 1,37 | F1 | P | |
| Deriva: corda alla radice | 58,4 in (1,483 m) | F1 | P | |
| Deriva: profilo | NACA 64(1)A012 | F1 | P | |
| Deriva: 25% della corda media | FS 400,44 in (10,171 m); 55,5 in sopra la linea di riferimento | F1 | P | |
| Distanza delle derive dalla mezzeria | 87,5 in (2,223 m) | F1 | P | Interasse travi di coda: 175 in (4,445 m), derivato |
| Timone: superficie per lato | 11,16 sq ft (1,037 m²) | F1 | P | |
| Timone: deflessione | 25° destra / 25° sinistra | F1 | P | |
| Lunghezza | 41 ft 7 in (12,67 m) | F7, F8, F9 | P (museo) | F10 e F6 danno 44 ft (13,41 m): è la lunghezza dell'OV-10D |
| Altezza | 15 ft 1 in (4,60 m) | F7, F8 | P (museo) | F9 e F10: 15 ft 2 in (4,62 m) |

### 3.2 Carrello (F1)

| Parametro | Valore | Fonte | P/S | Note |
|---|---|---|---|---|
| Pneumatico principale | Tipo III, 29×11-10, 8 tele | F1 pag. A3-4 | P | |
| Raggio di rotolamento principale | 12,9 in (0,328 m); a terra sgonfio 7,32 in | F1 | P | |
| Pneumatico anteriore | Tipo III, 7.50×10, 8 tele | F1 | P | |
| Raggio di rotolamento anteriore | 11,09 in (0,282 m); sgonfio 7,0 in | F1 | P | |
| Corsa ammortizzatore principale | 9,06 in (230 mm) | F1 App. A2 | P | |
| Corsa ammortizzatore anteriore | 7,05 in (179 mm) | F1 App. A2 | P | La taratura dello strumento arriva a 7,53 in |
| Sterzo ruotino | 55° per lato | F11 | S | |
| Passo e carreggiata | 11 ft 7,5 in (3,545 m) e 4,52 m | NATOPS OV-10D fig. 1-6; F1 pag. A3-3 | P | Quota zero del trittico = bordo d'attacco, FS 166,07 |
| Corsa verticale della ruota principale | 17,4 in (0,442 m) | F1 pag. A3-3, assi esteso/compresso | P (letta sul disegno) | Braccio oscillante: più della corsa dell'ammortizzatore |
| Corsa verticale della ruota anteriore | 16,5 in (0,420 m) | F1 pag. A3-3 | P (letta sul disegno) | |
| Schiacciamento statico usato | 0,317 m principale, 0,309 m naso a 5.315 kg | fotografie e assi statici del trittico | STIMA ±0,06 m | Verificato col banco `fm/test/gear.cpp` |
| Velocità di discesa di progetto del carrello | 20 ft/s (6,1 m/s); 18,8 ft/s su terreno accidentato | F1 pag. A4-2 | P | |
| Assetto massimo di progetto al contatto | 7,5° a cabrare | F1 pag. A4-2 | P | |

### 3.3 Elica

| Parametro | Valore | Fonte | P/S | Note |
|---|---|---|---|---|
| Tipo | Hamilton Standard tripala, velocità costante, messa in bandiera completa, reversibile | F10, F6 pag. 11 | S | Il modello "33LF" non è confermato da nessuna fonte letta |
| Diametro | 8 ft 6 in (2,59 m) | F10, F6 | S | |
| Giri elica | 2.000 giri/min a regime massimo | F6 pag. 5 e 11 | S | |
| Pale | alluminio | F6 pag. 11 | S | |
| Blocchi di avviamento ("start latches") | tengono le pale a passo piatto a motore spento | F6 pag. 11 | S | |
| Senso di rotazione | controrotanti. "Albero motore sinistro in senso orario, destro antiorario" | F6 pag. 11 | S | Il punto di vista non è dichiarato. Vedi contraddizioni |

### 3.4 YOV-10A modificato NASA (F2, Tabella I) — solo per confronto

| Parametro | Valore | Note |
|---|---|---|
| Superficie alare | 244 sq ft (22,67 m²) | Ala corta dei prototipi |
| Apertura | 34 ft (10,36 m) | |
| Corda | 7,27 ft (2,21 m) | Uguale all'aereo di serie |
| Allungamento | 4,74 | |
| Profilo / calettamento | 64(2)A-315 mod. / 3,0° | Uguali all'aereo di serie |
| Piano orizzontale | 70 sq ft (6,50 m²); apertura 13,58 ft; corda 5,18 ft; profilo "64(1)A412 rovesciato"; braccio di coda 19,83 ft (6,04 m); calettamento 4,0° | Profilo e calettamento diversi da F1 |
| Deriva (ciascuna) | 35,69 sq ft (3,31 m²); apertura 7,34 ft; allungamento 1,51; profilo 64(1)A012 | Superficie diversa da F1 (32,44) |
| Equilibratore | apertura 12,97 ft; 35° su / 20° giù; corda 28% | |
| Alettone | apertura 4,02 ft; ±25°; corda 20% | Alettone più corto per i flap speciali |
| Diruttori | apertura 3,82 ft per lato; al 59,56% della corda; sporgenza 8,7% | |
| Timone | apertura 6,01 ft; ±25°; corda 30% | |

---

## 4. Motore

| Parametro | Valore | Fonte | P/S | Note |
|---|---|---|---|---|
| Tipo | Garrett AiResearch T76, versione militare del TPE331; turboelica monoalbero (elica collegata direttamente al generatore di gas) | F6 pag. 11, F16 | S | |
| Sigle per l'OV-10A | T76-G-10 / -12 (F8, F11); T76-G-410 / 412 (F9); T76-G-416 / 417 (F15); "T76-G-410/411" in Wikipedia TPE331 | vedi a lato | P museo / S | Le sigle cambiano con il lotto e con il servizio. Non ho una fonte che spieghi la corrispondenza |
| Potenza | 715 shp (533 kW) ciascuno | F7, F8, F9 | P (museo) | |
| Prototipi YOV-10A | T76-G-6/8, 660 shp (492 kW) | F11 | S | |
| OV-10D | T76-G-420/421, 1.040 shp (775 kW) | F10, F11 | S | Non è il motore dell'A |
| Giri massimi del motore | 41.730 giri/min | F6 pag. 5 e 11 | S | |
| Riduzione | circa 21:1 (2.000 giri elica) | F6 pag. 5 | S | 41.730 / 2.000 = 20,87 |
| Coppia all'albero elica a 715 shp e 2.000 giri | 1.878 lb·ft (2.546 N·m) | Derivato | — | 715 × 5.252 / 2.000. Coerente con la zona limite del diagramma di decollo (§ 1.2) |
| Compressore / turbina | centrifugo a due stadi / assiale a tre stadi | F13, F6 | S | |
| Dimensioni | lunghezza 43,0 in (1,092 m); diametro 27,0 in (0,686 m) | F13 | S | |
| Peso a secco | 341 lb (155 kg) | F13 | S | |
| Temperatura limite | TIT massima circa 1.000 °C; spie a 996 °C | F6 pag. 17 | S | Valori del simulatore, da confermare sul manuale |
| Giri al minimo a terra | circa 60%; leva "T.O./LAND" tiene almeno il 95% | F6 pag. 12 e 16 | S | Idem |
| Avviamento | portare la leva su NORMAL FLIGHT al 10% di giri | F6 pag. 16 | S | |
| Messa in bandiera | automatica allo spegnimento per perdita di pressione olio; manuale con la leva di condizione | F6 pag. 11 e 16 | S | |
| Raffreddamento olio | radiatore sopra ogni motore; sportelli collegati al carrello | F6 pag. 17 | S | |
| Lato dei motori | "-G-10 a sinistra, -G-12 a destra" | F8 | P (museo) | F11 dice il contrario (‑10 a destra, ‑12 a sinistra). Vedi contraddizioni |
| Rotazione | motori "handed", cioè con sensi opposti | F11, F16 | S | |
| Presa d'aria | "presa d'aria a mento" al posto dell'ingresso sopra il riduttore del TPE331 civile | F16 | S | Unica fonte letta; da verificare sulle foto. Vedi "Non trovato" |
| Carburante alternativo | può usare benzina auto ad alto numero di ottano con lieve perdita di potenza | F10 (Burrows) | S | |
| Motore del YOV-10A NASA | Lycoming T53-L-11: 1.100 hp al decollo (5 min), 1.000 hp militare (30 min), 900 hp continui | F2 | P | Non è il motore dell'A |

---

## 5. Pesi, carburante, carichi

| Parametro | Valore | Fonte | P/S | Note |
|---|---|---|---|---|
| Peso a vuoto | 6.893 lb (3.127 kg) | F9, F10, F11 | P (museo) / S | Valore più diffuso |
| Peso a vuoto, altri valori | 6.969 lb (3.161 kg) in F15; 7.190 lb (3.261 kg) in F12 | F15, F12 | S | |
| Peso lordo normale | 9.908 lb (4.494 kg) | F10 | S | Jane's |
| Peso lordo, altro valore | 10.250 lb (4.649 kg) | F13 | S | |
| Peso massimo al decollo (sovraccarico) | 14.444 lb (6.552 kg) | F7, F8, F9 | P (museo) | |
| Pesi delle prove di atterraggio 1969 | da 9.755 a 10.547 lb (4.425–4.784 kg) | F1 pag. A4-4 | P | |
| Baricentro nelle stesse prove | dal 26,1% al 27,0% della corda media | F1 pag. A4-4 | P | Unico dato di baricentro trovato per l'A di serie |
| Peso usato nei calcoli tattici | 11.000 lb (4.990 kg) per l'OV-10A; 13.000 lb per l'OV-10D | F4 § 4.29.1 | P | |
| Pesi operativi USAF, Vietnam | pulito 10.040 lb (4.554 kg); con 4 LAU-59: 10.672 lb (4.841 kg); configurazione più pesante in tabella 12.034 lb (5.459 kg) | F5 | P | |
| Peso operativo OV-10D usato in DCS (`M_empty`) | 4.560 kg = 9.816 lb + 150 lb (quattro M60C) + 40 kg | NATOPS OV-10D FO-5 | P / STIMA | I 40 kg: nastri e bossoli che DCS non conta. Con 736 kg di carburante e 19 kg di colpi: 5.315 kg |
| Baricentro a vuoto usato | 26,1% della corda, quota WP 10,48 | F1 tab. A4-4, carburante tolto | P / STIMA la quota | A pieno 27,7%; limiti NATOPS OV-10D 19,0–28,5% |
| Corazzatura | 328 lb (149 kg) | F5 | P | |
| Carburante interno | 252 US gal (954 L) in cinque celle alari autosigillanti | F10, F12 | S | |
| Ripartizione serbatoi | esterni alari 2 × 40 gal (520 lb in tutto); interni alari 2 × 69 gal (897 lb); centrale 40 gal (260 lb); totale 258 gal (977 L), 1.677 lb (761 kg) | F6 pag. 19 | S | Totale diverso dai 252 gal di Jane's. La densità implicita è 6,5 lb/gal |
| Alimentazione | per gravità verso il serbatoio centrale; il flusso si interrompe dopo 15 s di g negativi | F6 pag. 19, F12 | S | |
| Serbatoio esterno centrale | 150 o 230 US gal (568 o 871 L) | F5, F12 | P / S | 300 gal (1.136 L) in seguito (F11) |
| Carico esterno massimo | 3.600 lb (1.633 kg) | F7, F8, F4 fig. 10-20 | P | 4.600 lb per l'OV-10D |
| Stazioni | 7: quattro sotto le alette di fusoliera (1, 2, 4, 5), una centrale (3), due alari | F4 § 1.1 | P | Gli aerei USAF non avevano i piloni alari (F12) |
| Limite stazioni 1, 2, 4, 5 | 600 lb (272 kg) ciascuna, ganci Aero 65A-1 da 14 in | F4 § 1.2.9.1 | P | |
| Limite stazione 3 | 1.200 lb (544 kg), attacchi da 30 in | F4 § 1.2.9.1 | P | |
| Stazioni alari | 750 lb (340 kg) | F4 § 1.2.9.1 | P | Dichiarato per l'OV-10D |
| Mitragliatrici | 4 × M60C da 7,62 mm, due per aletta | F4, F7 | P | |
| Munizioni | 500 colpi per arma (2.000 in tutto) | F11, F5 | S / P | F5: "1.600–2.000 colpi" a bordo |
| Vano di carico | 3.200 lb (1.451 kg), 110 ft³ (3,12 m³); circa 71 ft³ utili su 22 ft² di pianale secondo la NASA | F7, F11, NASA TM-111259 | P / S | |
| Paracadutisti | contare 225 lb (102 kg) ciascuno | F4 § 10.13.3 | P | |
| Collimatore, depressione | fino a 270 mil | F4 § 1.2.6 | P | Visibilità oltre il muso circa 22,4° |

---

## 6. Prestazioni pubblicate

| Parametro | Valore | Fonte | P/S | Note |
|---|---|---|---|---|
| Velocità massima | 281 mph (244 kt, 452 km/h) | F7, F8, F9 | P (museo) | Quota non dichiarata; F10 la dà al livello del mare |
| Velocità massima, altro valore | 250 kt (463 km/h) al livello del mare | F10, F6 | S | |
| Velocità massima reale in servizio | circa 180 KIAS in giornata molto calda e 220 KIAS in giornata molto fredda, con serbatoio da 230 gal | F12 | S | Testimonianza non attribuita |
| Velocità di crociera | 223 mph (194 kt, 359 km/h) | F7, F8 | P (museo) | |
| Rateo di salita | 3.020 ft/min (15,3 m/s) | F10 | S | Scheda mista A/D |
| Rateo di salita, altro valore | 2.600 ft/min (13,2 m/s) | F15 | S | |
| Quota di tangenza | 26.000 ft (7.925 m) | F7, F8 | P (museo) | |
| Tangenza, altri valori | 24.000 ft (F9, F11); 28.800 ft, limitata a 25.000 ft per mancanza di pressurizzazione (F12); 30.000 ft (F10, F15) | vedi a lato | P museo / S | In Vietnam raggiungeva circa 18.000 ft (F10, Burrows) |
| Autonomia | 1.240 mi (1.078 nmi, 1.996 km) | F7, F8 | P (museo) | Con serbatoio esterno, presumibilmente |
| Autonomia con solo carburante interno | 700 nmi (1.297 km) in F12; circa 500 nmi (926 km) in F11 e F6 | F12, F11 | S | |
| Raggio di combattimento | 198 nmi (367 km) | F10 | S | |
| Trasferimento | 1.200 nmi (2.222 km) con carburante ausiliario | F10, F12 | S | |
| Permanenza in zona | 5,5 ore con serbatoio da 150 gal | F10, F12 | S | |
| Corsa di decollo | 740 ft (226 m) a peso normale | F10 | S | Jane's |
| Decollo su ostacolo di 50 ft | 1.120 ft (341 m) a peso normale; 2.800 ft (853 m) al peso massimo | F10 | S | |
| Corsa di atterraggio | 740 ft (226 m); 1.250 ft (381 m) al peso massimo | F10 | S | |
| Atterraggio da 50 ft | 1.220 ft (372 m) | F10 | S | |
| Requisito LARA di decollo | 800 ft (244 m) | F10, F11 | S | Requisito, non prestazione misurata |
| YOV-10A NASA: decollo e atterraggio su 50 ft | circa 1.200 ft e circa 1.000 ft (calcolati) | F2 | P | Aereo modificato |

---

## 7. Note di pilotaggio

| Argomento | Nota | Fonte | P/S |
|---|---|---|---|
| Monomotore | Se si perde un motore sotto 120 kt (222 km/h) la procedura era il lancio immediato | F11 | S |
| Monomotore | "MSE": sotto questa velocità, dare piena potenza al motore buono provoca beccheggio, rollio e imbardata incontrollabili verso il motore fermo. Gran parte dell'ala è investita dal flusso delle eliche | Bollettino Black Ponies, citato dal motore di ricerca; documento non aperto: https://mail.blackpony.org/bronco-navalaviationnews.pdf (errore 404) | S, non verificata |
| Monomotore | Con pieno carburante "sale tutto il giorno su un motore" (aerei Cal Fire, circa 4.000 lb più leggeri di quelli militari) | F14 | S |
| Monomotore | Il carrello giù equivale a circa 2.000 lb in più: retrarlo subito in caso di avaria | F14 | S |
| Monomotore | 22 avarie motore con atterraggio monomotore vissute dal collaudatore Ed Gillespie, 15 nel primo anno | F14 | S |
| Potenza | Aereo "nettamente sottopotenziato"; causa di incidenti su terreno in salita | F10 (Burrows) | S |
| Decollo | Senza 10° di flap la corsa si allunga molto | F14 | S |
| Atterraggio | Con 40° di flap serve un rateo di discesa alto, molto trim a cabrare e gestione attenta della potenza | F14 | S |
| Atterraggio | Carrello a doppia corsa pensato per atterraggi senza richiamata; freni poco usati, si rallenta con le leve oltre il fermo (campo beta) | F11, F14 | S |
| Stabilità | Stabile; comandi pesanti ad alta velocità, serve trim; senza diedro occorre un po' di piede contrario per tenere le ali livellate in virata | F14 | S |
| Rollio | Rateo di rollio "eccellente" grazie ai diruttori | F11 | S |
| Comandi | Sistemi meccanici reversibili; alettoni ed equilibratore mossi da alette a molla e a ingranaggio; trim elettrici a molla | F6 pag. 32, F2 | S / P |
| Imbardata | Dal decimo esemplare aggiunti raccordi alle derive per migliorare la stabilità direzionale | F11 | S |
| Energia | "Non più di 3 g": la perdita di velocità è critica. Virate a muso basso per tenere 200 KIAS | F4 § 7.3.5, 7.6.2 | P |
| Discesa d'emergenza | Leve di condizione avanti, potenza al minimo, carrello e flap giù: picchiata quasi verticale | F14 | S |
| Avviamento | Il Garrett tende alle partenze calde se le leve sono usate male | F14 | S |
| Ammaraggio | Nessun pilota è sopravvissuto a un ammaraggio | F10 (Burrows) | S |
| YOV-10A NASA a bassa velocità | Avvicinamenti a 55–65 kt con flap a 60–75°; allo stallo scuotimento, tendenza a cabrare, vagabondaggio direzionale; sensibilità al rollio troppo bassa | F2 | P (aereo modificato) |

---

## Contraddizioni fra le fonti

1. **Lato dei motori.** Hurlburt Field (F8): -G-10 a sinistra, -G-12 a destra. Goebel/Mesko (F11): -G-10 a destra, -G-12 a sinistra.
2. **Senso di rotazione.** AzurPoly (F6): albero sinistro orario, destro antiorario, senza dire da dove si guarda. Un forum di modellismo dice che le pale in alto girano verso la fusoliera. Nessuna fonte primaria letta.
3. **Sigle motore dell'A**: -10/-12, -410/412, -410/411, -416/417 secondo la fonte. Wikipedia e AzurPoly attribuiscono all'A le sigle -420/421, che sono dell'OV-10D.
4. **Lunghezza**: 41 ft 7 in (musei) contro 44 ft (Jane's 1984-85 in Wikipedia: è il D con il muso lungo).
5. **Peso a vuoto**: 6.893, 6.969 e 7.190 lb.
6. **Carburante interno**: 252 US gal (Jane's) contro 258 US gal (tabella AzurPoly).
7. **Tangenza**: 24.000, 26.000, 28.800 e 30.000 ft.
8. **Rateo di salita**: 2.600 contro 3.020 ft/min.
9. **Velocità massima in picchiata**: 350 kt (FlightGear, manuale tattico) contro 400 kt (CHECO).
10. **Velocità di avvicinamento**: 100 kt nella tabella AzurPoly contro 69–87 KIAS nel diagramma di atterraggio riprodotto nello stesso manuale.
11. **Flap di decollo**: 20° nel diagramma del manuale contro 10° usati dai piloti Cal Fire.
12. **Deflessione dell'equilibratore a picchiare**: 25° (F1, aereo di serie) contro 20° (F2, YOV-10A).
13. **Impennaggi**: F1 e F2 danno profilo, calettamento e superficie diversi per piano orizzontale e derive. F1 è l'aereo di serie.
14. **Limite flap**: 130 kt (AzurPoly) contro 158 kt per i flap a metà (forum DCS).

---

## Prove di volo NASA CR-2135 (YOV-10A a cilindro rotante)

Aereo diverso dal nostro: ala 34 ft e 244 sq ft, T53, eliche 9,42 ft, coda a calettamento +4° con profilo rovesciato. Letture dei grafici ±0,5°.

| Dato | Valore | Figura |
|---|---|---|
| Equilibratore a flap 0, potenza del livellato, 11.400 lb, 25,4% | −10° a 89 kt, −8,2° a 120, −7,5° a 145 | 10a |
| YOV-10 non modificato, 27,8% | −1,7° a 130 kt, −0,2° a 150 | 10a |
| Equilibratore a flap 30/15, cilindri fermi, 24,6% | circa −2,5…−3° fra 70 e 90 kt, costante | 10b |
| Equilibratore a flap 40/20, cilindri in moto | da +11° a 47 kt a +5,7° a 72 kt (instabile) | 10c |
| Stallo al minimo, flap 0, 10.910 lb | 82 kt; equilibratore da −14,5° a 101 kt a −20° | 23 |
| Deflessione di scia in coda per grado d'incidenza | 0,42 senza spinta e 0,62 a CTs 0,6 (costruttore); 0,68 in galleria; 0,70 in volo | 14a |
| Velocità di beccheggio dopo 1 s, 64 kt, flap 40/20 | 0,82–0,95°/s per grado di equilibratore | 19 |
| Derapata/timone a flap 0 | 1,30 a 100 kt, 1,22 a 125; OV-10A con ala di 30 ft: circa 0,5 a 60–75 kt | 35 |
| Alettone/derapata a flap 0 | 1,75 a 100 kt, 1,27 a 125; OV-10A 30 ft: circa 2,4 | 35 |
| Rollio con 16° di alettone, 112 kt | 26–28°/s | 36a |
| Rollio olandese, 125 kt | 1,42 rad/s, smorzamento 0,10–0,14 | 41a |
| Inerzie a 5.253 kg (stima del costruttore) | Ixx 16.866, Iyy 18.629, Izz 32.865, Ixz 2.793 kg·m² | TM X-62,320 tab. I |

## Fonti usate dal modello di volo dal 29/12/2026

Dove finiscono nel codice (`fm/src`). ND = NAVAIR 01-OV10D-1, NA = NAVAIR 01-60GCB-1. Che cosa resta STIMA: `REALISMO.md`, voce 30 e «Propulsione e suolo».

| Che cosa | Valore | Fonte | Dove |
|---|---|---|---|
| Trim di beccheggio | 20 lb per parte sotto 150 KIAS | ND 4-1 | `feel::TRIM_LB` |
| Rollio ad alta velocità | D 128 °/s; A oltre 160, vicino a 200 da 300 KIAS | ND 4-3, NA 4-3 | `aero::V_ROLL` |
| Forza sui pedali | 180 lb a fondo corsa alla minima di controllo; carichi pilota di 236 e 300 lb per l'intervallo della stima | MIL-F-8785C; 14 CFR 23.397 e 25.397 | `V_RUD` |
| Limite di velocità | 350 KIAS, 315 a 20.000 ft | ND 1-62, fig. 1-29 | `vne` |
| Flutter calcolato, OV-10D senza apparato notturno | 432 KEAS, circa 16 Hz, flessione del piano di coda | NASA TM-109168, pag. 3 (§ 1.6 sopra) | `Overspeed::BREAK` = 437 KIAS |
| Margine di flutter | 1,15 volte la velocità limite | MIL-A-8870, da citazione | `Overspeed::SAFE` |
| Carico ultimo | 1,5 volte il limite | MIL-A-8860 | `FlapOver` |
| Flap asimmetrici | la procedura esiste | ND 5-14 | `FlapOver` |
| Profilo a grandi incidenze | portanza e resistenza fino a 180° | NACA TN 3361 | `aero`, oltre lo stallo |
| Resistenza d'onda | formula di Korn e Mason | manuali di progetto | `aero::M_KORN` |
| Vite | incidenza 20-30°, 2 s al giro; circa 200 °/s con l'alettone nel verso | NASA TM X-2053; ND 4-6, 4-7 | banco `estremi` |
| Minima di controllo | figg. 11-50, 11-51; in pratica lo stallo senza potenza | ND; ND 4-8 | `eng::SWIRL` |
| Deriva nella scia dell’elica | quasi tutta l’altezza, a inizio corsa | ND 4-2 | `geo::FIN_WAKE` |
| Rimessa dalla vite | carrello e flap su | ND 4-7 | banco `estremi` |
| Fermo di FLIGHT IDLE | sotto la leva ci va solo se il pilota la porta dietro il fermo | ND 1-15, 1-16 | `GI_SPEED` |
| Effetto suolo | curva di Wieselsberger | NACA TM 77 | `ground_effect` |
| G nulli o negativi | 10 s | ND 1-62, 1-20, 4-7 | `ov10_negg.h` |
| Velocità verticale di progetto al contatto | 6,1 m/s; limite d'uso 600 ft/min | F1 pag. A4-2 (§ 3.2); ND 1-64 | `ov10_crash.h` |
| Riaccensione in volo | sotto 20.000 ft | ND 5-10 | `eng::AIR_START_P` |

## Volumi e profilo sottile, 27/12 (calcolati, per il momento di fusoliera)

| Dato | Valore | Da dove |
|---|---|---|
| Volume della fusoliera senza tettuccio | 7,2 m³ | sezioni di `build_exterior.py`, ricalcate sulla fig. 1-6 [ND] |
| Volume di ogni gondola con trave | 2,7 m³ | come sopra |
| Momento di corpo snello 2·V·(k2−k1)/(S·c), k2−k1 ≈ 0,92 | 0,39 per rad | Munk; k2−k1 STIMA |
| Spostamento dello stallo negativo coi flap, frazione di quello della portanza nulla | 0,555 | profilo sottile, cerniera al 71,5% della corda |

## Non trovato

- Tabella delle velocità di stallo per peso e posizione dei flap (manuale di volo).
- Velocità minima di controllo monomotore (Vmc / "MSE") con valore numerico da fonte primaria.
- Limiti di velocità ufficiali: massima ammessa, flap, carrello.
- Limiti di fattore di carico operativi (positivi, negativi, con carichi asimmetrici).
- Limiti di peso e di baricentro del manuale (inviluppo completo).
- Rateo di salita monomotore e bimotore dal manuale; quote di tangenza monomotore.
- Consumo orario e consumo specifico del T76; potenza equivalente (eshp); spinta residua; decadimento della potenza con la quota; rapporto di compressione; portata d'aria.
- Limiti motore ufficiali: coppia, EGT/TIT, giri, tempi.
- Modello esatto dell'elica Hamilton Standard (il "33LF" non compare in nessuna fonte letta), angoli di passo, fattore di attività.
- Posizione della presa d'aria rispetto all'ogiva: una sola fonte secondaria parla di presa "a mento". Da controllare su fotografie.
- Senso di rotazione di ciascuna elica da fonte primaria.
- Momenti d'inerzia dell'OV-10A di serie.
- Curva di portanza, polare, derivate di stabilità e di comando dell'OV-10A di serie; rapporti di galleria del vento sull'aereo di serie.
- Prove di vite e comportamento allo stallo da rapporto ufficiale.
- Rateo di rollio in gradi al secondo.
- Passo e carreggiata del carrello in numeri (sono sul trittico di F1, pag. A3-3, da leggere ad alta risoluzione).
- Appendice A del manuale tattico (limiti di trasporto e sgancio dei carichi, tabella delle configurazioni OV-10A): assente dal testo OCR.
- Scheda "Standard Aircraft Characteristics" della Marina per l'OV-10A.
- Rapporti delle prove di accettazione della Marina (NATC Patuxent River) e dell'USAF (Edwards): DTIC non era raggiungibile.
