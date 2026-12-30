# Cosa manca al realismo (28/12/2026)

Controllo sul codice e sui manuali, con una seconda verifica indipendente. "Funziona" vuol dire che il codice legge il comando e fa qualcosa,
non che sia stato visto in DCS. L'ordine e' un giudizio: prima cio' che il pilota nota di piu'.

## Voci confermate

1. **Fatto il 28/12: barra a sforzo e conseguenze oltre il limite di g**. La barra vale come forza e riproduce le curve del costruttore entro il 15%; oltre il limite la cellula scricchiola, poi l'ala resta storta, poi se ne stacca una.
   - Resta: ritorno di forza (OV10_FFB 0, mai provato con una barra vera), alettoni e timoni proporzionali alla corsa fino a una velocita' limite (vedi 30), sforzo coi flap giu' preso uguale a quello senza flap.
   - Dove: fm/src/ov10_core.h (`feel`), ov10_damage.h (`Overstress`), numeri e fonti in fm/README.md.

2. **Fatto il 28/12: radio UHF vera**. Le manopole sintonizzano, la torre risponde solo sulla frequenza giusta e a radio accesa; provata in DCS.
   - ADF con la lancetta 1 fatto il 29/12, provato in DCS (z_adf). Resta: ricevitore di guardia (T/R+G manda BOTH alla radio di DCS, DA PROVARE su 243.00), tre minuti di riscaldamento; volume e fruscio da sentire a orecchio.
   - Dove: Systems/uhf_panel.lua, fm/src/radio.cpp.

3. **Fatto il 28/12: decollo, atterraggio, inversione e vento al traverso provati in DCS**. Velocita', corse e tenuta della prua stanno nelle tolleranze dei diagrammi NATOPS; rifatte la notte del 28/12 col codice unito: w_decollo 16 su 16, x_atterra 16 su 16, y_traverso 15 su 15, z_senza_reverse 10 su 10.
   - Da rifare in DCS dopo il 29/12: al contatto la spinta non sparisce piu' da sola, c'e' portanza da effetto suolo e in inversione ala e timone calano. Al banco le corse restano fra 0.87 e 1.03 del diagramma.
   - Resta: gomma a terra, notte, e il giudizio di chi vola con una barra vera.
   - Dove: tools/dcs_test/scenari (w_decollo, x_atterra, y_traverso, z_senza_reverse, a_terra).

4. **Fatto il 28/12: spie del FLIR e del laser**. NOT READY, COOLING, BIT ON, SYS GO, le spie di guasto e il pannello del laser si accendono; provate in DCS (z_spie). Di giorno erano fioche: alzate da 4 a 10 e riviste in DCS.
   - Il tempo di raffreddamento (480 s) resta quello del manuale: ora la spia lo dice.
   - Dove: Systems/flir.lua, blender/scripts/cockpit_front.py (LAMP_ON, STIMA). NATOPS 8-9 e 8-15.

5. **Fatto il 28/12: bussola magnetica**. Rosa del BDHI su giroscopio asservito (2.5 gradi al minuto, precessione in FREE, PUSH TO SET), annunciatore, bussola di riserva con gli errori di virata e d'accelerazione, rilevamento TACAN magnetico. Provata in DCS (z_bussola).
   - Mancano: deviazione (cartellino sulla console destra, valori non nel manuale) e deriva meccanica del giroscopio (nessuna fonte trovata). STIMA: periodo e smorzamento della riserva, velocita' della manopola, tempo di arresto del giroscopio.
   - Dove: fm/src/ov10_compass.h, Systems/navcom.lua (campo magnetico). NATOPS 7-1.

6. **Fatto il 28/12: stallo non simmetrico**. Le semiali non stallano piu' insieme (differenza fino allo 0.4% e scia staccata, STIMA), in modo diverso a ogni missione e a ogni stallo. In DCS (c_stallo) lo stallo rilasciato subito resta entro 0.3 gradi; quello tenuto non e' stato provato.
   - Resta: a barra tenuta con potenza o flap 40 l'autorotazione e' forse troppo forte per il "mild" di ND 4-3; la caduta d'ala cresce coi flap, al contrario di ND 4-3.
   - Dove: fm/src/ov10_stall.h, fm/test/flight_results_D.txt. ND 3-27, 4-3, 4-5.

7. **Fatto il 28/12: inversione secondo velocita', giri e leva di condizione**. In T.O./LAND regge entro i limiti di ND 1-62; in NORMAL FLIGHT a 100 nodi i giri crollano e il motore si puo' spegnere. Anche una leva sola. In DCS l'atterraggio in T.O./LAND non accende spie e la corsa e' nei diagrammi; il calo di giri in NORMAL FLIGHT e' provato solo al banco.
   - Resta: la potenza sotto il 90% dei giri e' una STIMA che decide se il motore regge; senza inversione la corsa cresce del 39-51% (28-37% prima del 29/12) contro +80% del NATOPS.
   - Dove: fm/src/ov10_reverse.h, fm/test/engine.cpp. ND 1-19, 1-20, 1-62, 3-14, fig. 1-9.

8. **Fatto il 28/12: battimento delle eliche, suoni degli eventi e vibrazioni**. Motorino, candela, accensione, rullaggio, contatto, scuotimento e pioggia; vibrano eliche, motori, cannoni e appoggio. In DCS arrivano alla DLL l'appoggio (1.76 m/s contro 351 ft/min misurati) e la pioggia (da 0 a 1, cambia lungo la rotta).
   - Il 29/12 tarati su registrazioni vere: il timbro delle eliche in cabina e il fischio delle turbine da fuori, sull'audio di OV-10 in volo; le note d'aggancio dell'AIM-9, misurate su un nastro vero. Le note di ricerca dell'AIM-9 restano una STIMA.
   - Resta: da ascoltare. Sono sempre onde sintetiche, nessuna registrazione nella mod; volumi, raggi e ampiezze STIMA, e cosi' avviamento, ruote, scia e pioggia. In T.O./LAND il livello e' costante e la potenza cambia solo il timbro, come dice ND 1-19.
   - Dove: Systems/sound_system.lua, fm/src/ov10_vibration.h, tools/check_sounds.py.

9. **Fatto il 28/12: brandeggio del FLIR con due assi analogici**. Velocita' proporzionale alla corsa [ND 8-7, 8-10]; ogni tasto rilasciato ferma solo la sua direzione. Da provare in DCS con una periferica vera. Zona morta 5% STIMA.
   - Dove: Input/OV-10D/joystick, Systems/flir.lua (10110-10115).

10. **Fatto il 28/12: freni che si scaldano**. Oltre 450 C l'efficacia cala fino al 40%; in un atterraggio normale non succede. In DCS un atterraggio normale non li scalda abbastanza da segnalarlo, come voluto.
   - Dal 29/12 il calore viene dalla forza lungo la ruota che da' DCS e dalla velocita' rispetto al ponte. Che quella forza comprenda la frenata NON e' verificato: riga "RUOTE" del registro.
   - Resta: tappi fusibili e gomma a terra (nessuna fonte trovata). Massa dei dischi e soglie STIMA.
   - Dove: fm/src/ov10_heat.h. ND 3-14, 5-7.

11. **Laser: distanza su terreno piano e nessuna designazione**. La distanza e' calcolata su terreno piano e il laser non illumina per le armi. CODE_2, 3 e 4 si girano ma nessun apparato legge il codice, CODE_1 e' fissa. Il pannello LRD (TST/ON, CODE FAIL, DES FAIL, RANGE FAIL, LOW POWER) non funziona.
   - Perche' conta: Sui rilievi la distanza e' sbagliata, e la designazione era un compito principale dell'OV-10D.
   - Dove: Systems/flir.lua (ground_point); OV10_LASER_CODE letto solo da tools/check_cockpit.py; NATOPS 8-13..8-15. La fattibilita' in DCS va verificata.

12. **Inseguitore incompleto**. L'inseguitore aggancia un punto del terreno, non un oggetto; il riquadro ha solo gli stati 0/1/2. Mancano OFFSET COMD, INITIAL GATE SIZE e BIT ABA/GO/NO-GO. BRT e CTRS del pilota e VIDEO_CON fatti il 28/12.
   - Perche' conta: Un veicolo in movimento esce dal reticolo.
   - Dove: Systems/flir.lua; blender/scripts/cockpit_dials.py.

13. **Fatto il 28/12: VHF-FM, HF e interfono del pilota**. Due VHF-FM (la n. 1 anche dal posto dietro, con TAKE CMD), HF, ICS e i due tasti di trasmissione. Il codice le comanda e SRS le legge; con le torri e le unita' di DCS, e con SRS in rete, non sono ancora provate.
   - Limiti di DCS: RETRAN ripete solo con SRS, HOME non da' la direzione, USB e LSB valgono AM. INT, HM e HOT MIKE dell'interfono valgono solo con SRS; CALL si muove e basta.
   - Resta: interfono dell'osservatore, i due KY-28 e MIC SEL solo disegnati; il riscaldamento prima di trasmettere non e' imposto.
   - Dove: Systems/fm_hf_panel.lua, ics_panel.lua, fm/src/radio.cpp, SRS/autoload.lua, tools/check_srs.py. NATOPS 7-2..7-9.

14. **Fatto il 28/12: FUEL SHUT-OFF distinto da FEATHER, blocchi di passo piatto, avviamento appeso con l'elica in bandiera**. I tasti fanno la procedura da soli; a mano, dopo l'avviamento, serve un colpo d'inversione. In DCS visto solo da tasto.
   - STIMA: tempi di arresto, giri al 45% e 840 C dell'avviamento appeso.
   - Dove: fm/src/ov10_fm.cpp, fm/test/cold_start.py. ND 1-19, 3-8, 5-4.

15. **Pioggia: vetri da verificare**. Il tergicristallo si muove dal 28/12 (argomento 428; FAST 250 cicli al minuto [ND 1-39], SLOW e corsa STIMA). Visto muoversi in DCS dal posto di pilotaggio.
   - Resta: gocce sui vetri non ancora viste: la prova e' stata fatta con l'opzione rainDroplets spenta. I vetri del tettuccio sono di tipo Cockpit dal 28/12.
   - Dove: fm/src/ov10_wiper.h, blender/scripts/details.py.

16. **Fatto il 28/12: notte guardata in DCS** (z_notte). Strumenti e scritte rosse leggibili ai tre livelli, spie e luci esterne accese. Faretti rossi e luce forte erano invisibili: alzati di dieci volte. Lo schermo del FLIR abbagliava anche con BRT al minimo: ora scende quasi a nero.
   - Resta: il giudizio di chi vola; i livelli sono STIMA. Il decollo e l'atterraggio notturni col faro non sono provati.
   - Dove: tools/dcs_test/scenari/z_notte.json, blender/scripts/cockpit_light.py (FLOOD_W, HIGH_W), Systems/flir.lua (`knobs`).

17. **Fatto il 28/12: turbolenza che fa rollare, beccheggiare e imbardare**. Formule di MIL-F-8785C; zero in aria calma, in virata e con vento costante. In DCS con 6 m/s nell'editor il carico oscilla di 0.07 g (in aria calma 0.001) e il rollio di 0.4 gradi. DCS risponde anche punto per punto: valori quasi uguali fra loro, quindi si lasciano solo misurati.
   - Dove: fm/src/ov10_gust.h, fm/test/aria.cpp; interruttori OV10_GUST e OV10_GUST_FIELD in ov10_config.h.

18. **Fatto il 28/12: motori che si possono maltrattare**. La TIT passa 1125 C nel calo di giri; oltre un minuto a 1129 C la turbina perde potenza; il motorino si brucia dopo circa 2 minuti di lavoro. In DCS nessun falso allarme in volo e atterraggio normali; i guasti sono provati solo al banco.
   - Le conseguenze oltre i limiti sono STIMA.
   - Dove: fm/src/ov10_heat.h. ND 1-59, 1-61, fig. 1-28.

19. **Impianto carburante semplificato**. Pompa di alimentazione guasta = solo la spia; un travaso interno bloccato non si puo' vedere. I cinque serbatoi alari servono solo a perdite laterali e squilibrio.
   - Fatto il 29/12: oltre 10 s a g nulli o negativi cala l'olio, poi manca il carburante (ov10_negg.h; tutti i tempi STIMA).
   - Perche' conta: Le spie del carburante non portano a conseguenze da gestire.
   - Dove: ov10_damage.h (boost_fail non usato in health()), ov10_fm.cpp (has_fuel = fuel>0.5), ov10_tanks.h (FEED = min(totale,248)).

20. **Ossigeno e ipossia assenti**. Il regolatore e' disegnato con la lancetta fissa; la DLL non risponde sull'ossigeno e l'impianto di serie e' disattivato.
   - Perche' conta: Sopra 10000 ft non cambia nulla; pesa poco perche' il Bronco vola basso.
   - Dove: mod/OV-10D/entry.lua (disable_built_in_oxygen_system=true); ed_fm_get_param senza il caso ossigeno; cockpit_panels.py; NATOPS 1-39.

21. **Fatto il 28/12: porte dell'abitacolo una per una**. Ogni maniglia apre la sua; Ctrl+C le muove tutte; la maniglia che non puo' muovere la porta torna indietro. Viste aprirsi una per volta in DCS, da fuori.
   - STIMA: 3 s di corsa, limite di 30 kt a terra.
   - Dove: fm/src/ov10_exterior.h, Systems/systems.lua. ND 1-41, 1-43, 5-14.

22. **Cannoni e bombe: selettori che non distinguono (limite di DCS, motivo in weapon_system.lua)**. Basta READY su un lato e sparano tutte e quattro le M60; TAIL non guarda la spoletta montata: arma la CBU-55 e mai le Mk 81 e Mk 82, che hanno la loro nel naso.
   - Perche' conta: Il pilota sceglie un lato e spara con entrambi.
   - Dove: Systems/weapon_system.lua; NATOPS 8-1 e 8-3 (ogni coppia si arma separatamente).

23. **TACAN aria-aria assente**. In A/A non c'e' distanza; manca TCN MONITOR; il TACAN vede le stazioni senza contare i rilievi. ADF UHF fatto il 29/12; le navi si seguono lungo la rotta scritta nella missione, non dove le porta uno script.
   - Perche' conta: Riguarda navigazione e ricongiungimenti.
   - Dove: Systems/navcom.lua; NATOPS 7-6 (ADF sulla lancetta 1 del BDHI).

24. **Avarie mancanti**. Non esistono trim in fuga, guasto NTS, flap asimmetrici, una sola gamba del carrello, pompa idraulica che non si ferma, interruttore di sicurezza a terra, travaso esterno guasto.
   - Perche' conta: Sono emergenze da addestramento, rare nel volo normale.
   - Dove: ov10_damage.h e Failures in mod/OV-10D/OV-10D.lua (32 voci); le tre gambe restituiscono lo stesso model.gear.

25. **Volo con un motore e prestazioni ancora lontane dal manuale**. Vmc ad ali livellate, 10/12/14 mila lb: 82/91/99 kt contro 83.7/90.7/98.6 a flap 0 (prima 100 a ogni peso), 78/82/92.5 contro 71.5/83.4/94 a flap 20. Tangenza con un motore: 17200/12000 ft contro 15100/10700. Planata in bandiera: 6.8-7.0 miglia contro 8.2.
   - Le figg. 11-50 e 11-51 dicono poco sul timone: la minima di controllo e' in pratica lo stallo senza potenza [ND 4-8]. Nel modello il pedale finisce prima dello stallo solo a 10000 lb con flap 20 (78 contro 71.5, col carrello 77 contro 77); a flap 0 e agli altri pesi decide lo stallo, col pedale fra 0.71 e 0.96: quei punti tornano ma non provano la taratura.
   - Le tre cause messe il 29/12 sono un gruppo STIMA. Deriva nella scia: 87%, perche' ND 4-2 dice quasi tutta l'altezza a inizio corsa; la geometria del modello 3D da sola ne darebbe meta', e il contrasto non e' spiegato. Centro di spinta: dal conto a elementi di pala. Scia che gira (0.35): lasciata, perche' a 0.40 la minima con flap 20 migliora di 1.5 kt ma col carrello scende sotto il manuale di 2.5. La tangenza e' peggiorata di 200 ft.
   - Con un motore servono 4-5 gradi d'inclinazione a derapata nulla contro i circa 2 di ND 11-69: nella forza laterale manca ancora qualcosa. Oltre 150 kt la salita e' il 17-60% sotto la fig. 11-21.
   - Perche' conta: L'aereo e' piu' generoso del vero proprio nell'emergenza piu' importante.
   - Dove: fm/src/ov10_core.h (SWIRL, PFAC, FIN_WAKE, CD_FEATHER), fm/test/bench.cpp e propulsione.cpp (sezione mono).

26. **Interruttori automatici, fumogeno e JMR**. Disegnati ma non collegati: sei interruttori automatici, SMOKE GEN, CARGO LTS. CM_JMR non fa nulla e i contatori 5-6 segnano sempre 00.
   - IFF APX-64 fatto il 28/12: codici, IDENT, EMER, modo 4, HOLD e ZERO, EMERGENCY IFF dell'osservatore. Lo vede solo SRS, perche' DCS non ha un trasponditore. LOW vale NORM, il modo C non si trasmette, il codice del modo 2 e' sempre 0; RAD TEST e IFF ANT SEL si muovono e basta; l'eiezione non lo mette in emergenza.
   - Perche' conta: Serve alle procedure complete, poco durante il volo.
   - Dove: blender/scripts/cockpit_trim.py, cockpit_panels.py, cockpit_sight.py; Systems/countermeasures.lua, Systems/iff_panel.lua. NATOPS 7-12..7-16.

27. **Secondo giocatore in multiplayer**. Il posto dell'osservatore non e' occupabile da un altro giocatore (can_be_playable=false).
   - Perche' conta: FLIR e laser sono comandi dell'osservatore. Da soli il posto dietro si usa gia' col tasto 2.
   - Dove: mod/OV-10D/OV-10D.lua. Il posto dietro e' stato visto in DCS.

28. **Fatto il 28/12: missioni pronte e manuale**. Sette missioni sul Caucaso (sei in Instant Action, una in Mission), manuale di volo, checklist A5 e kneeboard di sei pagine, in italiano e in inglese.
   - Resta: le missioni si caricano e partono in DCS, ma nessuno le ha giocate fino in fondo.
   - Dove: mod/OV-10D/Missions, tools/make_missions.py, docs/manuale.

29. **Rifiniture minori**. PITOT HEAT solo carico elettrico, senza ghiaccio; TEMP a due posizioni; sicure del sedile (346) senza geometria; disco dell'elica con trasparenza STIMA.
   - Perche' conta: Dettagli che nota chi conosce l'aereo.
   - Dove: ov10_fm.cpp (VSI), cockpit_dials.py, comandi.lua, exterior_parts.py circa 111; NATOPS 8-9 (300, 700, 2000, 5000, infinito). Connettori dell'EDM: manca solo il 346.

30. **Fatto il 29/12: comandi e volo agli estremi**, provato ai banchi `comandi` ed `estremi` e in DCS col pilota automatico (scenari `j_*`, tutti senza ERR); il ritardo dei comandi solo al banco. Alettoni e timoni arrivano con un ritardo breve; ad alta velocita' la gamba non porta piu' i timoni a fondo; il trim vale 20 libbre; il muso torna giu' da una scivolata di coda; oltre i limiti di velocita' flap, ali e coda si rompono.
   - STIMA, comandi: ritardi 0.15 s (alettoni) e 0.10 s (timoni); pedale pieno fino a 120 KEAS (campo 113-127); trim di 20 lb anche sopra 150 KIAS (il manuale lo da' sotto): tutto indietro, da solo, al banco arriva a 6.2 g a 350 kt.
   - STIMA, limiti: scuotimento oltre la velocita' limite; usura da 1.15 volte, distacco in circa 4 s oltre 1.25, cioe' 437 KIAS: la NASA riporta un flutter calcolato di 432 KEAS, flessione del piano di coda, per un OV-10D senza apparato notturno [TM-109168, pag. 3], quindi la soglia ha un riscontro, tempi e usura no, e quale pezzo cede lo decide la sorte invece della coda; limite in linea retta fra 350 KIAS a quota zero e 315 a 20000 ft, poi fermo; flap che cedono a 1.22 volte la loro velocita', e quale dei due. Il carrello oltre 158 KIAS scuote e basta.
   - STIMA, aria: coefficiente, misure e soglia del corpo di traverso; centro di pressione oltre lo stallo; resistenza d'onda della sola ala, senza gondole, senza calo di portanza e senza perdita alle punte delle eliche a 450-500 KEAS.
   - Rollio: la D si ferma a 125 gradi/s (128 in ND 4-3), l'A a 195 (vicino a 200 in NA 4-3), ma sull'A i g laterali salgono a 0.68 contro 0.5.
   - Vite, scarti aperti: incidenza 42 gradi (20-30 in galleria, TM X-2053) e assetto -46 contro i -60 del manuale; l'alettone contrario rallenta del 3% e non del 20%; la rovescia arriva a 184 gradi/s contro 100-144 ed e' irregolare, causa non trovata; con potenza asimmetrica si esce in 1.2 giri sulla D e in 0.92 sull'A (circa 1.5 in ND 4-6; erano 2.3 prima di scia e centro di spinta delle eliche). I banchi li segnano DIFETTO NOTO e falliscono solo se peggiorano, tranne l'ultimo: sull'A e' FUORI (minimo 1 giro), causa non trovata.
   - Vite in DCS (`j_vite`): 6 giri a 159 gradi/s e 525 ft al giro, uscita in 0.81 giri; rovescia a 170 gradi/s. Per tornare livellati 3400 ft con una richiamata a 2.5 g, e il banco nelle stesse condizioni (6-8 giri da 20000 ft, stessa richiamata) ne da' 3040-3210: tornano entro il 10%. Dopo soli tre giri da 12000 ft, piu' lenta e meno profonda, 1520-1720. ND 4-6 dice circa 2500 senza dire dopo quanti giri.
   - Rimessa dalla vite: con carrello e flap su [ND 4-7] il carico dei flap resta sotto il limite da 10000 a 13000 lb (al massimo 0.96). Lasciati a 40 arriva a 1.45, 1.61 e 1.70 volte a 10000, 11500 e 13000 lb: da 1.5 se ne stacca uno (soglia STIMA).
   - Provato e tolto: l'equilibratore che in vite galleggia in su, con sforzi fino a 115 lb [ND 4-6]. Nessuna fonte dice di quanti gradi, e con una barra senza ritorno di forza sarebbe solo un equilibratore spostato. Mancano per lo stesso motivo l'alleggerimento prima dello stallo [ND 4-3] e i colpi sui comandi nella scivolata di coda [ND 4-6].
   - Approssimazioni lasciate: con l'aria da dietro il profilo non ha portanza attaccata (uno vero ne ha circa 0.77 a 172 gradi, NACA TN 3361) e da 20 gradi d'incidenza l'alettone agisce al contrario; le due correzioni provate peggiorano le viti o il banco. In finale coi flap 40 la velocita' lasciata a se' raddoppia lo scarto in 25 s (al minimo ne servono 6, MIL-F-8785C).
   - Lette in DCS, righe "INERZIE di DCS" del registro: le inerzie cambiano col carburante e quando si stacca un pezzo; coi carichi e' da vedere.
   - Dove: fm/src/ov10_core.h, ov10_damage.h (`FlapOver`, `Overspeed`), ov10_cues.h (`vne`), fm/test/comandi.cpp, fm/test/estremi.cpp.

31. **Fumo in cabina e ferite: calcolati ma non mostrati**. La DLL calcola il fumo (incendio del motore o olio basso, con BLEED AIR di quel lato su NORM) e lo pubblica in OV10_DMG_SMOKE, ma nell'abitacolo niente lo legge: nessun velo, nessun suono, nessun messaggio. BLEED AIR su EMERG OFF quindi non da' riscontro. Entrata in 8 s e uscita in 25 s sono STIMA.
   - La ferita del pilota indebolisce i comandi, senza nessun segnale. Quella dell'osservatore non ha effetti.
   - Perche' conta: la procedura del fumo e' nel manuale come procedura dell'aereo vero, ma nella mod non si puo' ne' riconoscere ne' verificare.
   - Dove: fm/src/ov10_damage.h (`smoke`, `wound`), ov10_fm.cpp (OV10_DMG_SMOKE, PILOT, OBS).

## Propulsione e suolo: stime e mancanze (29/12/2026)

Stime messe con le correzioni del 29/12. In DCS il pilota automatico ha provato i g negativi (`j_rovescio`) e il ruotino libero (`z_senza_reverse`, 29/12); le altre no:

- Soglia di 15 m/s rispetto alla superficie sotto cui la leva al minimo vale GROUND IDLE: con gli assi di DCS il fermo di FLIGHT IDLE non si sente. Il principio e' ND 1-15, 1-16, il numero no.
- Potenza che va nei giri: al massimo l'80%, con 0.12 s di ritardo; il freno delle eliche entra in 0.8 s; inerzia dell'elica 16 kg m2. In NORMAL FLIGHT da minimo a tutta manetta il calo momentaneo di ND 1-19 non si vede (la spinta sta ferma e poi sale), nelle aperture parziali si'.
- Colpo di spinta chiudendo la manetta in NORMAL FLIGHT: ND 1-19 dice che c'e', non quanto. Qui, da militare a minimo di colpo, +12% a 15 C e +9% a -30 C; in mezzo secondo +5% e +1%. Lo strumento di coppia sente solo l'inerzia della turbina (12 parti su 28): +4% di colpo, niente in mezzo secondo. Tutto STIMA.
- Effetto suolo: curva di Wieselsberger [NACA TM 77] con la formula citata a memoria. Portanza +8% a ruote a terra.
- Inversione: l'aria dietro l'elica rallenta della velocita' indotta; quanto ne sentano ala e timoni non e' misurato.
- Pale verso la bandiera: tirano in proporzione a quanto manca alla bandiera e frenano per il resto, col motore acceso o spento. Quando l'olio torna la spinta risale con le pale, in 2 s.
- G negativi: olio a zero dopo 14 e 17 s, carburante dopo 23 e 27. Il manuale da' solo i 10 s [ND 1-62] e che cosa succede [ND 1-20, 4-7].
- Ponte di una nave: la sua velocita' si ricava dall'aereo fermo coi freni, perche' DCS non la da'. In una partenza a caldo su nave vale da subito; appena appontati vale quella rispetto alla Terra fino alla prima fermata.
- Ruotino libero sopra 25 kt e di nuovo coi pedali sotto 20: il principio e' ND 1-33 e 4-2 (sterzo a pulsante, da usare sotto 20 kt), le due soglie no. Avancorsa 0.34 m dal disegno NR70H-570. Martinetto a 40 gradi al secondo: STIMA. A sinistra sterza meno [ND 4-2]: 0.6 e' STIMA.
- Contatto oltre 6.1 m/s di progetto [NR70H-570, tab. A4-2]: danno proporzionale a fusoliera e ruote principali; niente per il ruotino ne' per il carico di lato.

Mancanze lasciate cosi', con il perche':

- **Troppa coppia**: col freddo la coppia a regime e' tagliata a 3250 lb ft e la spia TOR (3282-3318 [ND 1-16]) non si accende tenendo la manetta avanti. Puo' lampeggiare una frazione di secondo solo chiudendo la manetta di colpo in NORMAL FLIGHT col gelo (3312 a -30 C, ampiezza STIMA). Invece ND 6-7 chiede di sorvegliarla al decollo. Togliere il taglio senza un danno regalerebbe potenza, e nessuna fonte trovata dice quanto danno faccia.
- **Mach d'estremita' dell'elica**: oltre 0.95 il rendimento vero cala; qui no. Conta solo nelle picchiate veloci; fino alle velocita' massime e' gia' dentro la taratura.
- **Ghiaccio**: DCS da' densita' della nube e temperatura (`ed_fm_set_clouds_density`), manca la legge. ND 6-1 vieta il volo in ghiaccio noto. Prima va visto se la densita' e' diversa da zero dentro le nubi.
- **Colpo di resistenza all'80% dei giri** riavviando in volo: lo cita solo il NATOPS dell'A (5-7), senza misura.
- **Batteria al freddo**: sotto 0 C puo' non bastare dopo una lunga sosta e sotto -30 C i motori vanno preriscaldati [ND 6-7]. DCS non dice quanto e' durata la sosta e il modello non ha una presa di corrente esterna: a terra la carica torna da sola.
- **Discesa al minimo in NORMAL FLIGHT**: la spinta resta positiva a ogni velocita' (circa 1900 N in tutto a 130 kt). Il manuale non da' ne' una spinta negativa ne' una misura per confrontarla; le discese di ND 11-54 (124-147 kt) tornano entro il 3% al livello del mare e l'8% a 10000 ft. Dichiarata, non dimostrata.
- **Scia di un altro aereo**: col vento di DCS in un punto solo non fa rollare. Coi quattro punti (OV10_GUST_FIELD 2) al banco si', ma il tetto di 0.5 rad/s la taglia. Prima va visto in DCS se i quattro punti sono diversi.
- **Decollo in quota**: a 5000 ft da 12000 a 15000 lb la corsa e' il 7-17% piu' corta della fig. 11-7, piu' pesi piu' scarto. Nessuna costante cambiata.
- **Freni contro potenza militare**: al banco l'aereo scivola fino a 15000 lb, ND 3-17 dice sotto 13500. L'attrito e' quello di DCS: si misura la'.
- **Superficie**: erba, bagnato e neve dipendono solo da DCS; la DLL non usa il tipo di suolo che riceve [ND 6-7 da' indicazioni per le piste scivolose].

### Prima e dopo l'unione dei due lavori, contro i manuali (29/12/2026)

Banco della D, stessa misura sui due nuclei, 189 confronti: 43 migliorano, 31 peggiorano, gli altri sono uguali. Stalli, velocita' massima, salita e tangenza con due motori sono fermi entro 0.2 kt e 6 ft/min.

Meglio: velocita' minima di controllo ad ali livellate (prima 98-101 KIAS a ogni peso, ora 82, 91, 99 contro 83.7, 90.7, 98.6 di ND fig. 11-50); salita con un motore al livello del mare; corsa d'atterraggio da 14000 lb in su e coi flap a 20; atterraggio senza inversione (dal 28-37% al 39-51% in piu', ND dice 80%).

Peggio di oltre 2 punti percentuali, sempre rispetto al manuale:

- salita con un motore a 4000 ft a 10000, 12000 e 14000 lb: +7.7, +6.7 e +4.2% (era +4.8, +2.9, -1.1);
- corsa d'atterraggio a flap 0 a 11000, 12000 e 13000 lb: -10.6, -7.4 e -4.9% (era -8.6, -3.5, -0.2); a flap 20 a 14000 lb -2.1% (era +0.1). Causa probabile: con l'inversione l'aria rallenta sull'ala e le ruote portano piu' peso;
- tangenza con un motore dell'A a 12000 lb: 5700 ft contro 3400 (era 5550); fuori tolleranza da prima. Le altre peggiorano di 1-1.5 punti;
- YOV-10A, scarto quadratico medio complessivo del banco: 1.58 -> 1.63;
- vite: 1520-1730 ft per tornare livellati, il manuale dice circa 2500 (era 1860); si esce troppo in fretta.

Le stime nuove (scia rotante, centro di spinta, inerzia dell'elica, ritardo degli alettoni) stanno in fondo alla graduatoria `fm/test/sensitivity_D.txt`: nel volo normale a due motori quasi non si sentono, contano con un motore solo.

## Comandi dell'abitacolo

L'abitacolo NON e' completamente cliccabile. I comandi definiti sono 202 (contati il 29/12 con tools/count_controls.py, che dice anche come si contano): 158 funzionano, 16 funzionano in parte, 16 hanno effetto solo con SRS, 12 si muovono soltanto. Senza geometria nel modello c'e' solo 346 SEAT_PINS. Altri pannelli sono solo disegnati e non rientrano nei 202.

Le prime cose ancora aperte: avarie mancanti (24), carburante (19), inseguitore del FLIR (12).

FUNZIONANO (158): AIR_START_L, AIR_START_R, START_L, START_R, INST_PWR, BATTERY, GEN_L, GEN_R, GUARD_AIR_L, GUARD_AIR_R, GEAR, COND_L, COND_R, PARK, SEAT_ADJ, RUD_TRIM, ALT_ELEV, ALT_AIL, ALT_FLAPS, YAW_DAMP, ALT_RUD, TRIM_SEL, FLAP, XFER_L, XFER_C, XFER_R, FUEL_SOV_L, FUEL_SOV_R, GAGE_SEL, GAGE_TEST, TACAN_PWR, GYRO_ERECT, LTS_TEST, COMP_SET, RALT_KNOB, RALT_TEST, BARO, G_RESET, MASTER_ARM, LASER_ENABLE, FLIR_CMD, STA_LW, STA_1, STA_2, STA_3, STA_4, STA_5, STA_RW, EMER_REL, EMER_JETT, EXT_MASTER, ANTI_COLL, FORM, WING_TAIL, CONSOLES, INSTRUMENTS, FLT_INSTR, FLOOD, HIGH_INT, STBY_COMP, INDEXER, R_CONSOLES, R_INSTR, R_LTS_TEST, SIGHT_DEPR, SIGHT_BRT, CM_PWR, CM_CHF, CM_FLR, CM_INIT_F, FLIR_MODE, FLIR_FOV, FLIR_POL, FLIR_GRAY, FLIR_POS_AZ, FLIR_POS_EL, FLIR_GAIN, FLIR_LEVEL, FLIR_RTCL, FLIR_FOCUS, LASER_ARM, RANGE_DISP, VIDEO_PWR, VIDEO_BRT, VIDEO_CON, PLT_BRT, PLT_CTRS, FLIR_DEPR, TRACK_SENS, INV3_CB, FLIR_BIT, FLIR_SYSGO, LRD_TST, TCN_TENS, TCN_UNITS, TCN_VOL, UHF_MHZ10, UHF_MHZ1, UHF_KHZ, UHF_PRESET, UHF_MODE, UHF_VOL, UHF_SQ, FM1_MHZ, FM1_KHZ, FM1_SQ, FM1_VOL, RFM1_MHZ, RFM1_KHZ, RFM1_SQ, RFM1_VOL, FM_CMD, RFM_CMD, FM2_MHZ10, FM2_MHZ1, FM2_KHZ100, FM2_KHZ50, FM2_SQ, FM2_VOL, HF_MHZ, HF_K100, HF_K10, HF_K1, HF_SENS, ICS_XMIT, ICS_UHF, ICS_VHF1, ICS_HF, ICS_VHF2, ICS_TCN, ICS_MSL, ICS_UHF_V, ICS_VHF1_V, ICS_HF_V, ICS_VHF2_V, ICS_TCN_V, ICS_MSL_V, ICS_VOL, IFF_MASTER_P, IFF_CODE, IFF_CODE_P, IFF_REPLY_P, IFF_TEST_P, IFF_EMER_G, AM_SEL, BLEED_L, BLEED_R, WIPER, WIPER_FAST, COMP_SLAVE, LOCK_FL, LOCK_FR, LOCK_RL, LOCK_RR, PTT_PUMP, PTT_HYDP, PTT_TRIM_R, PTT_TRIM_A. Riserve: SEAT_ADJ sposta l'occhio e non il sedile; LASER_ENABLE e LASER_ARM abilitano solo la misura di distanza; la maniglia GEAR posteriore puo' solo abbassare, come nell'aereo vero.

IN PARTE (16): GUNS_L (uno solo fa sparare tutti), GUNS_R (uno solo fa sparare tutti), BOMB_ARM (TAIL arma solo la CBU-55, non guarda la spoletta montata), CM_INIT_CJ (CHF si', JMR no), TCN_FUNC (A/A senza distanza), UHF_FUNC (T/R+G manda BOTH alla radio di DCS; che la guardia su 243.00 si senta davvero e' DA PROVARE, con SRS si sente), FM1_MODE (RETRAN solo con SRS, HOME non fa niente), RFM1_MODE (come FM1_MODE), FM2_MODE (RETRAN solo con SRS, HOME non guida), HF_MODE (USB e LSB in AM, DATA e CW mute), IFF_MASTER (LOW uguale a NORM), IFF_AUDIO (accende solo la prova di REPLY), IFF_M2 (il codice e' sempre 0), IFF_MC (solo la prova, la quota non si trasmette), PITOT_HEAT (solo carico elettrico), TEMP (toglie solo coppia, due posizioni).

SOLO CON SRS (16): ICS_INT, ICS_HM, ICS_INT_V, ICS_HM_V, ICS_HOT, IFF_M1, IFF_M3, IFF_IDENT, IFF_M4, IFF_1A, IFF_1B, IFF_3A, IFF_3B, IFF_3C, IFF_3D, IFF_EMER.

SI MUOVONO SOLTANTO (12): SIGHT_FIL, CM_JMR, CODE_1, CODE_2, CODE_3, CODE_4, ICS_CALL, IFF_RAD, IFF_ANT, RAM_AIR, CKPT_AIR, SEAT_PINS. CODE_1 e' fissa e il codice del laser non lo legge nessuno; SEAT_PINS e' senza geometria.

SOLO DISEGNATI, controllati negli script Blender: ICS dell'osservatore; due KY-28; MIC SEL; regolatore dell'ossigeno; CARGO LTS; interruttori UNFEATHER NO.1, UNFEATHER NO.2, FLAP CONT, FLAP CONT ALT, HYD PUMP CONT, ARM MASTER; sul mirino SMOKE GEN, ENABLE/OFF, ON/OFF e due manopoline; OFFSET COMD; BIT ABA GO/NO-GO; INITIAL GATE SIZE; manopola STATUS; regolazione della pedaliera; frizione delle manette; tubo anti-g; luce di servizio.

MANCANO (elenco da ricontrollare): manette cliccabili (si muovono solo con asse o tasti); XMIT/ICS sulla manetta destra; valvola anti-g; sblocco della maniglia del carrello; trim dell'orizzonte; manopola dell'orologio; encoder dell'altimetro; blocco del mirino; anello di espulsione, blocco dell'arrotolatore, sgancio del paracadute, cinture, maniglia del kit di sopravvivenza; pannelli degli interruttori c.c. e fusibili c.a.; pannelli del vano di carico; dietro manette, leve di condizione, flap, SEAT ADJUST, ossigeno, pedane ICS e radio, valvola aria ai piedi, bocchetta laterale, sportello messaggi; blocco del giroscopio MB-1; tasti di prova del codificatore laser. Il pulsante LASER posteriore e il brandeggio esistono solo come tasti o joystick.

