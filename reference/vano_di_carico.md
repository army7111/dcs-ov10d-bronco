# Vano di carico dell'OV-10D: scheda per il modello

Compilata il 28/12/2026. Appunti a parole nostre. Le foto si guardano ai link, non si copiano nel progetto.

**Sigle delle fonti**

- **D** = NATOPS OV-10D 1982, `manuals/natops_ov10d/pages/pNNN.png`. **A** = NATOPS OV-10A 1980, `manuals/natops/pages/pNNN.png`.
- **T** = manuale tattico 1992, par. 10.13 (testo OCR).
- **MIS** = misura mia sul disegno. **LET** = lettura mia di un disegno senza quote. **DED** = deduzione. **STIMA** = scelta mia.
- **F1...F9** = foto, elenco in fondo. Nessuna mostra l'interno di un OV-10D dei Marines in servizio.
- Allestimento: **N** = normale (portellone montato), **P** = lancio, **N+P** = tutti e due.
- s = stazione del modello in metri; soglia a s 6.62. Sinistra e destra dell'aereo, guardando avanti.

## 0. Com'e' il vero vano, rispetto al modello semplice di `cargo.py`

Nel modello visto da vicino (LOD 0) questi quattro punti sono fatti, in `cargo_bay.py` (cap. 8); `cargo.py` resta per i LOD lontani.

1. **Davanti non c'e' una parete.** Il vano si apre sull'abitacolo posteriore: si vedono lo schienale del sedile dell'osservatore e i vetri [F1, F4, F5, F6; A fig. 1-23, p060]. Il modello chiude a s 4.29.
2. **Le ordinate sono circa 12-15 per lato, non 5**, profonde e coi fori di alleggerimento [F1, F2]. Conteggio a occhio, OV-10B.
3. **Le cerniere stanno agli angoli alto e basso del portellone**, non a h 1.50 e 1.95 [F3, F7].
4. **Pavimento e soffitto sono paralleli alla fusoliera, non al suolo.** Nella fig. 1-1 [D p014] il suolo e' inclinato di circa 3 gradi rispetto al vano [MIS]. Se il modello e' in assetto a terra, il pavimento sale verso coda di circa 12 cm sui 2.33 m del vano [DED: verificare il riferimento prima di toccarlo].

## 1. Struttura (N+P)

| Oggetto | Posizione | Misura | Colore e materiale | Prova |
|---|---|---|---|---|
| Vano | dalla soglia in avanti, posto dell'osservatore montato, portellone escluso | 30 x 39 x 105 in (0.76 x 0.99 x 2.67 m), 76 cu ft, 22 sq ft | - | D 1-47, p059 |
| Ordinate a C | pareti, tutta l'altezza | passo 15-20 cm [STIMA]; profonde 8-10 cm [DED: mezza larghezza esterna 0.485 meno 0.381] | verde-giallo cromato, metallo rivettato | F1, F2, F4 |
| Fori di alleggerimento | in fila verticale; i piu' grandi sulle ordinate vicine alla soglia | circa 5 cm [STIMA] | bordo vivo, buio dietro | F2 |
| Rivestimento fra le ordinate | pareti | - | pelle a vista in cromato; negli ultimi due campi a sinistra pannelli neri zigrinati | F2 (B tedesco: sul D non confermato) |
| Soffitto | sotto l'ala, lamiera chiusa e rivettata; verso la soglia struttura aperta con cavi e tubi | due fasce longitudinali larghe circa 10 cm [STIMA] | cromato piu' scuro | F1, F8 |
| Traversa di protezione | soffitto, sotto il gruppo idraulico | larga quasi quanto il vano, alta circa 12 cm [STIMA] | arancio con matricola sul B; chiara o giallastra sul D civile | F8, F3 |
| Gruppo idraulico | sopra il soffitto, s 5.82-6.05 [MIS] | circa 0.22 x 0.25 m | pompa nera, tubi | D 1-1 n. 10, p014 |

**Tinta interna.** Verde-giallo cromato su tutti gli aerei fotografati: B tedesco [F1, F2], D civile ex militare [F3], fusoliera di prova [F9]. Per il D dei Marines e' DED, ma solida.
Campioni dalle foto: al sole circa #DCDB78, in ombra circa #96852F. Tinta di base proposta: #A8A03A, opaca, un po' sporca [STIMA].

**Isolamento.** Nessuna trapunta nelle foto viste. Un modellista scrive che in certi casi c'era ("when present") [largescaleplanes, aid=3686]. Non modellata.

## 2. Pavimento e ancoraggi

| Oggetto | Posizione | Misura | Colore e materiale | All. | Prova |
|---|---|---|---|---|---|
| Pavimento di carico | in tre pezzi | regge 200 lb/sq ft, 3200 lb in tutto | lamiera nuda, lucida e graffiata; pezzo davanti con file di rivetti | N+P | A 1-50, p059; F1 |
| Nervature | longitudinali, due coppie di linee | - | come il pavimento | N+P | A fig. 1-23, p060 [LET] |
| Bordi laterali | angolare lungo i due lati | alto circa 8-10 cm [STIMA] | grigio-verde scuro | N+P | F1, F2 |
| Anelli ribaltabili | lungo i due bordi, circa 7-8 per lato | circa 4 cm [STIMA] | acciaio [STIMA] | N+P | A 1-50 e fig. 1-23 |

Distanze degli anelli dalla soglia [LET, errore circa 15 cm, se il pavimento intero e' lungo 3.87 m]: 0.5 - 1.0 - 1.65 - 1.95 - 2.35 - 2.65 - 3.15 m.
I 3.87 m sono DED: 105 in x 110/75, i due volumi (con e senza posto posteriore) citati dalla Marine Corps Gazette, nov. 2019, p. 3 del PDF.
Le due guide del modello a y +/-0.20 non hanno conferma: nel LOD 0 ci sono nervature basse.

## 3. Impianti nel vano

| Oggetto | Posizione | Misura | Aspetto | All. | Prova |
|---|---|---|---|---|---|
| Due bombole d'ossigeno | soffitto, dietro l'osservatore, affiancate, asse longitudinale, valvole verso coda; s 3.86-4.28 [MIS] | 514 cu in l'una; circa 0.42 x diam. 0.19 m [MIS] | scure nella foto in bianco e nero; verde [DED]; due fascette metalliche ciascuna, tubicini verso l'alto | N+P, "may be installed" | D 1-39, p051; fig. 1-1 n. 8; fig. 1-24 E, p066 |
| Presa di carica ossigeno | parete sinistra, in fondo | staffa a omega, circa 8 cm [STIMA] | tappo con catenella; targhetta "1800 PSI BREATHING OXYGEN" | N+P | D fig. 1-24 F, p066 |
| Due plafoniere | lato destro; stazione ignota | diam. circa 12 cm [STIMA] | cupola, luce rossa o bianca | N+P | D 1-35, p047 |
| Terza plafoniera | soffitto, estremita' posteriore, sopra la soglia | come sopra | cupola bianca ovale o tonda; serve alla manutenzione del FLIR | N+P | D 1-35; F3, F8 |
| Interruttore di manutenzione luci | parete sinistra | levetta | RED / OFF / WHITE; la luce si spegne chiudendo il portellone | N+P | D 1-37, p049 |
| Maniglia interna | parete destra, poco prima della soglia | circa 15 cm [STIMA] | leva rossa (sul B); giu' = UNLOCK | N+P | D 1-47; F4 |
| Presa elettrica esterna | cassetta che sporge dentro, parete destra, s 6.22-6.39 [MIS] | alta 0.27 m [MIS] | cromato | N+P | D fig. 1-1 n. 19; F4 |
| Pannello "special systems" | vano anteriore, in alto dietro l'abitacolo | circa 0.18 x 0.10 m [STIMA dal passo degli interruttori] | 2 file: 4 interruttori + 3 fori vuoti, poi 7 | N+P | D fig. 1-12, p038 |
| Quattro pannelli in corrente continua | stessa zona, affiancati | insieme circa 0.48 x 0.29 m [STIMA] | 7 file; scritte in `natops_ov10d_aircraft.md`, 4.6 | N+P | D fig. 1-12, p038 |
| Giroscopio MD-1 e accelerometro ABU-13A | estremita' anteriore, s 3.74-4.01, 0.49-0.70 m sotto il soffitto [MIS]; lato ignoto | circa 0.27 x 0.21 m | scatole scure su staffa [STIMA] | N+P | D fig. 1-1 n. 21 e 56; 1-33, p045 |
| Inverter statico, valvola di spurgo acqua | nel vano, posto ignoto | - | - | N+P | D 1-23/1-25; 1-53, p065 |
| Fasci di cavi | verticali lungo le ordinate posteriori, trasversali al soffitto della soglia, attraverso i fori | diam. 2-4 cm [STIMA] | bianco sporco, legati, fascette nere; connettori a vite | N+P | F2, F8 |
| Tubi | fra le ordinate, parete sinistra | diam. circa 1 cm [STIMA] | cromato, raccordi blu | N+P | F2 |

I fusibili in corrente alternata **non** sono nel vano: stanno nella trave destra [D 1-25]. Le batterie sono nelle travi [D fig. 1-1 n. 46].

## 4. Portellone con l'elettronica del FLIR (N)

Quote dalla fig. 1-1 [D p014], tutte MIS. "Sotto" = distanza dal soffitto del vano, misurata ad angolo retto col pavimento.

| Apparato | s | Sotto | Lungo x alto | Lato |
|---|---|---|---|---|
| 12 Inseguitore video | 6.64-7.18 | 0.06-0.31 | 0.55 x 0.25 | non detto |
| 13 Radio HF AN/ARC-120 | 6.64-7.25, frontale da 6.56 | 0.35-0.57 | 0.62 x 0.22 | **sinistra** |
| 14 Posto per il videoregistratore | 7.18-7.31 e intorno alla radio | 0.33-0.59 | - | non detto |
| 17 Alimentatore del FLIR / servocomando | 6.64-7.18 | 0.64-0.84 | 0.54 x 0.21 | **alimentatore a sinistra, servocomando a destra** |
| 18 Indicatore di guasto BIT | 6.64-6.70 | 0.88-1.00 | 0.06 x 0.11 | non detto |
| 16 Interruttori FLIR/LRD/AVT | 7.25-7.34 | 0.63-0.79 | 0.08 x 0.16 | non detto |
| 15 Inverter n. 3 (2500 VA) | 7.38-7.61 | 0.51-0.79 | 0.23 x 0.28 | non detto |

- **Attenzione alle altezze.** Le scatole di `cargo.py` sono circa 9-17 cm piu' alte di queste, se si allinea il fondo della fusoliera a s 6.60. Il cono del modello sale verso coda piu' di quello della figura: stessa causa del punto 0.4. Posizionare in proporzione al guscio, poi controllare che nulla lo buchi.
- **Pannello interruttori** [D fig. 1-12, p039]: circa 0.18 x 0.18 m, 3 file da 3 (fasi A, B, C: FLIR HEATER, FLIR POWER, VIDEO TRACKER), poi FLIR COMPT FAN e ACCEL.
- **Ventola del vano FLIR**: esiste [voce FLIR COMPT FAN]. Griglia a feritoie verso la punta, lato sinistro, sul 155492 dei Marines [F7b]; sul 155494 li' c'e' uno sportello liscio [F7].
- **Guscio**: vetroresina ambra o marrone a vista all'interno, circa #B17E53 [F3, D civile, svuotato degli apparati].
- **Cerniere**: due, piastre bullonate in alto e in basso a sinistra [F3, F7].
- **Cavi**: escono dal vano dal lato cerniere ed entrano nelle scatole con larghe anse, per seguire l'apertura. Prova diretta solo dal kit ResKit [M1]; il manuale avverte che oltre 108 gradi si danneggiano "components and wiring" [D 1-47].
- **Altro**: asta telescopica nella punta e corda elastica [D 1-47]; borsa di tela coi piastrini per i martinetti [D 1-56, p068].
- **Colore delle scatole**: nessuna foto vera. Nero o grigio avionica [STIMA].

## 5. Allestimento per il lancio (P)

Il disegno migliore e' **A fig. 1-23, p060** ("Paratroop configuration"); il testo e' A 1-50, p059. T conferma lo stesso corredo nel 1992 per OV-10A e D.

| Oggetto | Posizione | Aspetto | Prova |
|---|---|---|---|
| Schienale dell'addetto alla sicurezza | estremita' anteriore, rivolto verso coda | due montanti tubolari con cinghie avvolte e un telo rettangolare | A fig. 1-23; T |
| Cinture | A: cinque in tutto. T: una per chi sta sulla porta, piu' la "gunner's belt" dell'addetto | nastro largo circa 5 cm, da bordo a bordo sul pavimento; verde oliva [STIMA] | A 1-50; T |
| Punto della cintura posteriore | **secondo ancoraggio dalla soglia**, circa 1 m | - | T, controllo 6; torna col disegno A |
| Cavo per le funi di vincolo | da una staffa sulla parete **sinistra** presso la soglia, circa 0.17 m sotto il soffitto, sale in diagonale fino al centro del soffitto davanti | cavo d'acciaio, circa 6 mm [STIMA] | A fig. 1-23 [LET] |
| Pannelli laterali | tre per lato: circa 27, 35 e 38 per cento della lunghezza coperta, dalla soglia in avanti | vetroresina; feritoie verticali, tacche sopra gli anelli e in alto; colore ignoto, avorio o verde chiaro [STIMA] | A 1-50 ("fiber glass side panels") e fig. 1-23 |
| Pannello segnali | parete sinistra, in alto, primo pannello dalla soglia | luce verde DROP/JUMP e ambra READY, premi-per-provare | A 1-50 e fig. 1-23 |
| Sirena | angolo posteriore sinistro | - | A 1-50 |
| Interfono | lato sinistro vicino all'ingresso, accanto al pannello segnali | scatola con manopola del volume; A dice microtelefono, T cuffia | A 1-50; T; F5 (cuffia nera) |
| Bordi | porta, pannelli e pavimento **coperti di nastro** | nastro telato verde o grigio [STIMA] | T, controllo 7; F5 (forse, angolo basso) |
| Cavi del FLIR | riposti, solo aerei con AFC 96 o 97 | fascio legato alla parete sinistra, connettori coperti [STIMA] | T, controllo 8 |

- **Persone**: T dice quattro paracadutisti piu' l'addetto; A cinque paracadutisti. La mod: tre piu' l'addetto. Tutti seduti sul pavimento, rivolti verso coda; l'addetto sale per primo, il capo lancio per ultimo e porta la cuffia [T].
- **Niente sedili per la truppa**: il disegno mostra solo pavimento, cinture e schienale [A fig. 1-23].
- **Quello sulla porta** siede sulla soglia con le gambe fuori [F5]. In F5 il serbatoio ventrale non ha impennaggio e l'apertura e' coperta da un telo: torna con T.
- **Posto dell'osservatore**: il disegno A mostra il pavimento fino in fondo e lo schienale al posto del sedile. Per il carico A dice che il sedile si toglie; per i paracadutisti non lo dice.

**Bordo senza portellone.** Cornice piatta rivettata larga circa 10 cm, angoli bassi raccordati, tinta esterna o cromato secondo l'aereo [F3, F5, F6]. Restano le due mezze cerniere a sinistra e i fori dei chiavistelli a destra. Sotto la soglia del B c'e' un profilo forato orizzontale [F6]: sul D non confermato. Sopra sporge il tetto della carenatura.

**Barelle** (solo A, non servono): due sovrapposte su quattro montanti, piu' schienale per il sanitario [A 1-50, fig. 1-23].
**Barriera di carico** (solo A, trasporto merci): telaio tubolare con rete davanti [A 1-50, fig. 1-23]. ResKit la mette anche sul D [M1].

## 6. Foto e modelli da guardare

| Sigla | Che cosa si vede | Link |
|---|---|---|
| F1 | **La migliore**: tutto il vano verso prua, OV-10B tedesco 99+24 | https://fanakit.fr/docphoto/Bronco/interieur/verticale/IMG_7514.JPG |
| F2 | Parete sinistra: ordinate, fori, cavi, tubi | https://fanakit.fr/docphoto/Bronco/interieur/IMG_7515.JPG |
| F8 | Soffitto presso la soglia, plafoniera, traversa | https://fanakit.fr/docphoto/Bronco/interieur/IMG_7516.JPG |
| F4 | Parete destra, maniglia rossa. Il quadro grigio con lampade e' probabilmente per il traino bersagli tedesco: non copiarlo | https://fanakit.fr/docphoto/Bronco/interieur/IMG_7517.JPG |
| F3 | **OV-10D vero**, civile, portellone aperto; il serbatoio non e' di serie | https://web.archive.org/web/20000903145811/http://www.ov-10bronco.net:80/pix/oba/bf99_airshow_ov10d_cargobay_669-617-19.jpg |
| F5 | **Paracadutista seduto sulla soglia**, portellone smontato; didascalia assente | https://www.ov10squadron.com/wp-content/uploads/2019/09/preview-full-bl2186phskg0nbczw1kx.jpg (pagina: https://www.ov10squadron.com/ov-10-rear-cargo-bay/) |
| F6 | Cornice e soglia, OV-10B in colori USMC; foto 13, 14, 32, 36 | https://www.net-maquettes.com/wp-content/uploads/photo-gallery/North_American_OV-10A_Bronco_54/North-American-OV-10A-Bronco-00014.jpg |
| F7 | OV-10D 155494, esterno del portellone, cerniere; foto 66, 67, 74 | https://www.net-maquettes.com/wp-content/uploads/photo-gallery/North_American_OV-10D_Bronco_96/North-American-OV-10D-Bronco-00074.jpg |
| F7b | OV-10D 155492 VMO-1, 1989, griglia sul portellone | https://web.archive.org/web/20031016044849/http://www.ov-10bronco.net:80/Pix/USMC/usmc_ov10d_rear_door_detail_hoskin_12.jpg |
| F9 | Fusoliera di prova: pareti e pavimento nudi | https://web.archive.org/web/20060111011250/http://www.ov-10bronco.net:80/Pix/OBA/Events/BF3/bf3_museum_mockup_cargo_bay.jpg |
| M1 | Kit ResKit RSU48-0187, vano e portellone del **D** con scatole e cavi. Prodotto commerciale: solo per confronto, fedelta' non verificata | https://plastic-models-store.com/reskit-rsu48-0187-1-48-ov-10d-bronco-cargo-bay-for-icm-kit-3d-printed-rsu48-0187 |

Non viste perche' il sito rifiuta gli accessi automatici, da aprire a mano: album Flickr da 230 foto (https://www.flickr.com/photos/194385713@N02/sets/72177720310188984); negativi dello YOV-10D NOGS con gli apparati nel vano (https://www.worthpoint.com/worthopedia/ov-10d-bronco-nogs-original-camera-1920198357); discussione sulle tinte interne USMC (https://www.britmodeller.com/forums/index.php?/topic/235160250-vietnam-era-usmc-ov-10a-bronco-interior-colours/).

## 7. Che cosa nessuna fonte vista chiarisce

1. L'aspetto vero degli apparati nel portellone del D: frontali, colori, larghezze, percorso dei cavi.
2. Il lato di inseguitore video, inverter, interruttori e indicatore BIT.
3. La tinta interna del D dei Marines in servizio, prima e dopo lo SLEP.
4. Se il D avesse rivestimento, isolamento o pannelli laterali nell'allestimento normale.
5. La stazione esatta delle due plafoniere di destra, dell'interruttore di sinistra e della presa ossigeno.
6. L'orientamento dei pannelli interruttori davanti e come ci si arriva.
7. Numero e passo esatti di ordinate e anelli sul D.
8. Colore e materiale di schienale, cinture e pannelli laterali; marca e forma della sirena.
9. Se nel lancio col D il sedile dell'osservatore restava montato, e dove stava l'addetto in quel caso.
10. Dove si riponevano i cavi del FLIR.
11. Data, reparto e matricola della foto F5.

## 8. Che cosa c'e' nel modello, 28/12

Fatto in `cargo_bay.py`; ogni quota non presa da questa scheda e' marcata STIMA nel codice. Spostati rispetto al vero: bombole (+0.45 m verso coda), giroscopio e accelerometro (+0.33 m), un anello (2.65 -> 2.55 m dalla soglia); l'anello a 3.15 m manca.
Mancano perche' la posizione e' ignota: inverter statico, valvola di spurgo dell'acqua. Mancano perche' non confermati sul D: rivestimento e pannelli neri ondulati a sinistra. Le scritte illeggibili degli interruttori sono lasciate in bianco.
La base cromata #A8A03A veniva troppo limone accanto alla foto F1: usata #9A993B [STIMA]. Nessuna foto di questa scheda e' entrata nelle texture.
Dopo la revisione: riscontri dei fermi a destra (il numero, tre, e la forma sono STIMA), retro del sedile dell'osservatore come in F1 (misure STIMA), attacco del cavo delle funi a 0.28 m dalla soglia [STIMA]. Le targhette senza fonte sono elencate in `cargo_bay.py` sopra `text`.
