"""Crea da zero le missioni di collaudo (.miz) e la consegna per il gancio, a partire dagli scenari JSON.
Uso: python -X utf8 build_mission.py scenari/b_volo.json --out CARTELLA [--uscita CARTELLA_DATI] [--scade SECONDI]
     python -X utf8 build_mission.py tutti --out CARTELLA
Formato del .miz letto dalle missioni ufficiali (tabelle mission, options, warehouses, theatre, l10n): qui si scrive tutto, non si copia niente."""
import argparse, json, math, os, pathlib, re, sys, time, zipfile
QUI = pathlib.Path(__file__).resolve().parent
RAD = pathlib.Path(os.environ.get("OV10_RADICE") or QUI.parents[1])          # radice del progetto; la variabile serve a chi prova una copia di questa cartella altrove
MOD = RAD / "mod" / "OV-10D"
TIPO, NOME = "OV-10D-Open", "OV10TEST"
FT, KT = .3048, .514444
# Pianura del Kuban: Krymsk e' l'aeroporto 15 (Radio.lua del Caucaso), posizione della partenza dalla pista come nelle missioni ufficiali
KRYMSK, PISTA = 15, (-6577.0, 294388.0)
SOGLIA, PRUA_PISTA = (-7345.0, 293754.2), 39.52                    # dove DCS mette davvero l'aereo con "From Runway", 990 m prima di PISTA [telemetria di h_vano, 27/12]
# La prua e' vera: 39.5198 anche in Beacons.lua del Caucaso (localizzatori airfield15_*, tutti sull'asse entro 0.5 m). Pista 2600 x 60 m, quota 20 m [carta 16_GND_URKW, Kneeboard]:
# la testata 03 sta 308 m prima di SOGLIA e l'altra 2284 m dopo. SOGLIA e' anche il punto di mira: a 3 gradi si passa la testata a 16 m, circa 50 ft.
QUOTA_PISTA = 20.01                                               # suolo letto dalla DLL a terra [a_terra/ov10_fm_debug.log: surf 20.010]
ARIA, ROTTA = (10000.0, 300000.0), 90.0                 # x nord, y est; verso est la pianura continua per oltre 60 km
VISTE = {"esterna", "cabina", "sinistra", "destra", "davanti", "dietro", "sopra", "sotto", "tre_quarti_sx", "tre_quarti_dx", "lato_lontano", "fronte_lontano", "tre_quarti_lontano", "motore_sx", "cannoni_sx", "gondola_sx", "motore_dx", "vano", "coda_alta",
         "sinistra_100", "destra_100", "davanti_100", "dietro_100", "sinistra_300", "davanti_300", "pista", "pista_avanti", "gregario_sx", "gregario_dietro", "gregario_100", "para1_vicino", "para1_lontano", "para1_sotto", "para1_fila", "para1_terra"}
VISTE_SCOPPIO = {"scoppio_25", "scoppio_50", "scoppio_100", "scoppio_200", "scoppio_500", "zenit_80", "zenit_200"}      # attorno al punto di scoppio, solo per "foto_scoppio" (poligono)
VISTA = re.compile(r"(\w+?)(?:\*(\d+))?$")                         # "sinistra*8" = otto foto dalla stessa vista, una ogni 0.75 s (raffica)
PILOTI = {"fermo", "livella", "stallo", "recupero", "prova_assi", "tira", "mani_libere", "rulla", "decollo", "atterraggio", "schianto", "tuffo", "bombarda", "sali",
          "rimetti", "picchia", "rollata", "piede", "trimma", "molla", "manettata", "vite", "verticale_su", "rovescio", "un_motore"}      # manovre agli estremi (j_*)
VOGLIONO = {"picchia": ("angolo",), "bombarda": ("angolo", "mira"), "rollata": ("nome", "gradi"), "piede": ("nome",), "trimma": ("nome",), "molla": ("nome",), "manettata": ("nome", "da", "a", "prepara_s"), "vite": ("nome",), "verticale_su": ("nome", "lascia_kt"), "rovescio": ("nome", "negativi_s"), "un_motore": ("nome",)}
# Velocita' KIAS da 10000 a 15000 lb, stampate sui diagrammi delle distanze del NATOPS OV-10D: 11-7 decollo normale flap 20 (p234), 11-57 atterraggio normale flap 20 (p305), 11-59 STOL flap 40 (p307)
VELOCITA = {"11-7": (80, 85, 91, 98, 106, 114), "11-57": (87, 94, 101, 108, 115, 122), "11-59": (74, 78, 82, 86, 89, 94)}
# errore di posizione dell'anemometro [ND fig. 11-3]: DCS da' al gancio la calibrata, il manuale parla di indicata. Stessa tabella di fm/src/ov10_airdata.h
ERRORE = ((65, 0.0), (70, .1), (75, .4), (80, .8), (85, 1.2), (90, 1.7), (95, 2.2), (100, 2.6), (105, 2.8), (110, 2.8), (115, 2.65), (120, 2.5), (130, 2.1), (140, 1.8), (150, 1.5))
VUOTO = 4579                                                      # kg senza carburante, equipaggio compreso [massa data da DCS alla DLL, ov10_fm_debug.log]
# Comando -> vie da provare in ordine e verifica. tasto = LoSetCommand; leve = performClickableAction sul dispositivo SYSTEMS (3), comando 3000 + argomento;
# int = argomento dell'abitacolo, est = argomento del modello esterno, val = valore atteso, dopo = secondi prima di guardare.
# I numeri 10xxx sono confrontati con command_defs.lua qui sotto; 311, 313, 430, 431 sono i tasti di DCS (ov10_fm.cpp).
COMANDI = {
    "COND_TOL":       dict(tasto=10057, nome="CondTOL", leve=[[3136, 1], [3137, 1]], int=136, val=1, dopo=2),
    "COND_NORMALE":   dict(tasto=10058, nome="CondNormal", leve=[[3136, 2 / 3], [3137, 2 / 3]], int=136, val=2 / 3, dopo=2),
    "COND_SX_BANDIERA": dict(tasto=313, prima="leve", leve=[[3136, 0]], int=136, val=0, dopo=3),       # ND 5-11: FEATHER & FUEL SHUT-OFF
    "CHIUDI_CARB_SX": dict(leve=[[3226, 1]], int=226, val=1, dopo=2),                                 # ND 5-11: FUEL EMERG SHUT OFF
    "ARRESTO_SX":     dict(tasto=313, dopo=2), "AVVIA_SX": dict(tasto=311, dopo=2),
    "FLAP0":          dict(tasto=10006, nome="Flaps0", leve=[[3222, 0]], int=222, val=0, dopo=2),
    "FLAP20":         dict(tasto=10007, nome="Flaps20", leve=[[3222, 2 / 3]], est=9, val=.5, dopo=8),
    "FLAP40":         dict(tasto=10008, nome="Flaps40", leve=[[3222, 1]], est=9, val=1, dopo=8),
    "CARRELLO_SU":    dict(tasto=430, leve=[[3130, 0]], int=130, val=0, dopo=2),
    "CARRELLO_GIU":   dict(tasto=431, leve=[[3130, 1]], int=130, val=1, dopo=2),
    "KNEEBOARD":      dict(tasto=1587, dopo=1), "KNEEBOARD_AVANTI": dict(tasto=3001, dopo=1),               # iCommandPlane_ShowKneeboard, iCommandPlane_Kneeboard_NextPage
    "STERZO_MODO": dict(tasto=10085, nome="SteerMode", dopo=1), "STERZO_ON": dict(tasto=10062, nome="SteerOn", dopo=1), "STERZO_OFF": dict(tasto=10063, nome="SteerOff", dopo=1),
    "PORTE":          dict(tasto=10074, nome="Canopy", est=38, val=.9, dopo=5), "PORTE_CHIUDI": dict(tasto=10074, nome="Canopy", est=38, val=0, dopo=5),
    # maniglie 347-350 (disp 3 = SYSTEMS), 1 = aperta: ognuna muove la sua porta, argomenti esterni 87, 38, 427, 426. Tergicristallo: esterno 428, 0 = PARK
    **{f"PORTA_{n}{m}": dict(disp=3, leve=[[c, v]], est=e, val=.9 * v, dopo=5) for n, c, e in (("AV_SX", 3347, 87), ("AV_DX", 3348, 38), ("DI_SX", 3349, 427), ("DI_DX", 3350, 426)) for m, v in (("", 1), ("_CHIUDI", 0))},
    "TASTO_F2":       dict(vero="113,60", dopo=1), "TASTO_F2_CTRL": dict(vero="162,29+113,60", dopo=1),                    # viste esterne vere, coi tasti: nella camera libera il gioco non passa l'eiezione
    "EIEZIONE_MANO":  dict(vero="162,29+69,18x3", dopo=1),                                                    # LCtrl tenuto, E tre volte svelte
    "EIEZIONE_TASTI": dict(vero="162,29+69,18;162,29+69,18;162,29+69,18", dopo=1),                             # LCtrl + E tre volte sulla tastiera vera: LoSetCommand(83) non fa uscire nemmeno l'A-4E-C [xe_a_controllo, 29/12/2026]
    "TASTO_F":        dict(vero="70,33", dopo=1), "TASTO_F_SCAN": dict(vero="0,33", dopo=1), "TASTO_F_SHIFT": dict(vero="160,42+70,33", dopo=1), "TASTO_CTRL_C": dict(vero="162,29+67,46", dopo=1), "EIEZIONE_SCAN": dict(vero="0,29+0,18;0,29+0,18;0,29+0,18", dopo=1),      # prova della via dei tasti veri: F = flap giu'
    "EIEZIONE":       dict(tasto=83, dopo=1),                                                                 # Eject [Scripts/Export.lua]: nello scenario tre volte di fila, a mezzo secondo l'una dall'altra
    "TERGI":          dict(disp=3, leve=[[3265, 1]], int=265, val=1, dopo=1), "TERGI_VELOCE": dict(disp=3, leve=[[3265, 1], [3266, 1]], int=266, val=1, dopo=1),
    "TERGI_PARK":     dict(disp=3, leve=[[3265, -1]], est=428, val=0, dopo=3),
    # portellone di carico (DLL) e armi: disp 1 = WEAPON_SYSTEM, 5 = COUNTERMEASURES [devices.lua]; stazioni 1 = FIRE, -1 = DROP, 0 = SAFE [weapon_system.lua]
    "PORTELLONE":     dict(tasto=10089, nome="CargoDoor", est=86, val=1, dopo=7), "PORTELLONE_CHIUDI": dict(tasto=10089, nome="CargoDoor", est=86, val=0, dopo=7),
    "PORTELLONE_VIA": dict(tasto=10107, nome="CargoDoorOff", est=437, val=1, dopo=17),      # 5 s per aprirlo e 10 per smontarlo [CargoDoor, ov10_exterior.h]
    "PARA_PRONTI":    dict(tasto=10109, nome="JumpReady", dopo=.2), "PARA_SALTA": dict(tasto=10108, nome="JumpSignal", dopo=.2),      # luci di lancio [weapon_system.lua]
    "MASTER_ARM":     dict(disp=1, leve=[[3233, 1]], int=233, val=1, dopo=1), "BOMB_ARM": dict(disp=1, leve=[[3238, 1]], int=238, val=1, dopo=1),
    "BOMB_ARM_SAFE":  dict(disp=1, leve=[[3238, 0]], int=238, val=0, dopo=1),
    "CANNONI":        dict(disp=1, leve=[[3236, 1], [3237, 1]], int=237, val=1, dopo=1),
    **{f"STA_{n}_{m}": dict(disp=1, leve=[[c, v]], int=c - 3000, val=v, dopo=1) for n, c in dict(LW=3239, **{str(i): 3239 + i for i in range(1, 6)}, RW=3245).items() for m, v in dict(FUOCO=1, SGANCIO=-1, SICURA=0).items()},
    "GRILLETTO":      dict(tasto=10021, nome="TriggerOn", dopo=.2), "GRILLETTO_VIA": dict(tasto=10022, nome="TriggerOff", dopo=.2),
    "SGANCIO":        dict(tasto=10023, nome="PickleOn", dopo=.2), "SGANCIO_VIA": dict(tasto=10024, nome="PickleOff", dopo=.2),
    "EMERGENZA":      dict(tasto=10025, nome="JettisonStores", dopo=1), "MANIGLIA_JETT": dict(tasto=10075, nome="EmerJettHandle", int=247, val=1, dopo=1),
    "CM_ACCESE":      dict(disp=5, leve=[[3360, 0]], int=360, val=0, dopo=1), "CHAFF": dict(tasto=10076, nome="DispenseChaff", dopo=1), "BENGALA": dict(tasto=10077, nome="DispenseFlare", dopo=1), "BENGALA_MOLLA": dict(tasto=10077, nome="DispenseFlare", int=364, val=0, dopo=3),
    # FLIR: disp 2 [devices.lua]; selettore a 0.8 = POS, 0.4 = MAN TRK [flir.lua]. SPECCHI: iCommandToggleMirrors, 1625
    "FLIR_POS":       dict(disp=2, leve=[[3270, .8]], int=270, val=.8, dopo=1), "FLIR_MANTRK": dict(disp=2, leve=[[3270, .4]], int=270, val=.4, dopo=1),
    "FLIR_STRETTO":   dict(disp=2, leve=[[3271, 0]], int=271, val=0, dopo=1), "FLIR_LARGO": dict(disp=2, leve=[[3271, 1]], int=271, val=1, dopo=1), "FLIR_GUADAGNO": dict(disp=2, leve=[[3276, .8]], int=276, val=.8, dopo=1), **{f"FLIR_LIVELLO{n}": dict(disp=2, leve=[[3277, n / 100]], int=277, val=n / 100, dopo=1) for n in (0, 30, 50, 70, 90, 100)}, **{f"FLIR_GUAD{n}": dict(disp=2, leve=[[3276, n / 100]], int=276, val=n / 100, dopo=1) for n in (0, 5, 20, 30, 33, 35, 40, 45, 50, 55, 60, 65, 67, 70, 75, 80, 85, 100)},
    "SPECCHI": dict(tasto=1625, dopo=1),
    "MIRINO_50MIL":   dict(disp=3, leve=[[3355, .185]], int=355, val=.185, dopo=1), "MIRINO_SPENTO": dict(disp=3, leve=[[3356, 0]], int=356, val=0, dopo=1), **{f"MIRINO_{n}": dict(disp=3, leve=[[3355, n / 270]], int=355, val=n / 270, dopo=1) for n in (0, 60, 100, 150, 185, 200, 240, 265)},
    "FLIR_GIU":       dict(disp=2, leve=[[3275, .45]], int=275, val=.45, dopo=1), "FLIR_SINISTRA": dict(disp=2, leve=[[3274, .4]], int=274, val=.4, dopo=1),   # -30 e -40 gradi
    "FLIR_NERO":      dict(disp=2, leve=[[3272, 0]], int=272, val=0, dopo=1), "FLIR_BIANCO": dict(disp=2, leve=[[3272, 1]], int=272, val=1, dopo=1),
    "SPIE_PROVA":     dict(leve=[[3288, 1]], int=288, val=1, dopo=1), "SPIE_LASCIA": dict(leve=[[3288, 0, 1]], int=288, val=0, dopo=1),               # WARN LTS TEST del posto dietro
    "FLIR_BIT":       dict(disp=2, leve=[[3385, 1]], int=385, val=1, dopo=1), "FLIR_BIT_SU": dict(disp=2, leve=[[3385, 0, 1]], int=385, val=0, dopo=1),              # premuto e lasciato in due tempi: insieme nessun update() lo vede
    "FLIR_SYSGO":     dict(disp=2, leve=[[3386, 1]], int=386, val=1, dopo=1), "FLIR_SYSGO_SU": dict(disp=2, leve=[[3386, 0, 1]], int=386, val=0, dopo=1),
    "FLIR_OFF":       dict(disp=2, leve=[[3270, 0]], int=270, val=0, dopo=1), "FLIR_AGGANCIA": dict(tasto=10047, nome="FlirTrigger", dopo=1),
    "SEDILE_SU":      dict(disp=3, leve=[[3211, 1]], dopo=1), "SEDILE_LASCIA": dict(disp=3, leve=[[3211, 0]], dopo=1), "SEDILE_GIU": dict(disp=3, leve=[[3611, -1]], dopo=1), "SEDILE_GIU_LASCIA": dict(disp=3, leve=[[3611, 0]], dopo=1), "SEDILE_GIU_VECCHIO": dict(disp=3, leve=[[3211, -1]], dopo=1), "SEDILE_BASE": dict(tasto=10125, valore=1, dopo=1),
    "MIC_MENU":       dict(tasto=10124, valore=1, dopo=1), "MIC_XMIT": dict(tasto=10120, valore=1, dopo=1), "MIC_LASCIA": dict(tasto=10121, valore=1, dopo=1),
    "POSTO_DIETRO":   dict(tasto=1602, valore=2, dopo=1), "POSTO_DAVANTI": dict(tasto=1602, valore=1, dopo=1),      # iCommandViewCockpitChangeSeat
    "SCALA_GRIGI":    dict(disp=2, leve=[[3273, 1]], int=273, val=1, dopo=1),
    **{f"TACAN_U{n}": dict(disp=4, leve=[[3308, n / 10]], int=308, val=n / 10, dopo=1) for n in range(10)}, **{f"TACAN_D{n}": dict(disp=4, leve=[[3307, n / 12]], int=307, val=n / 12, dopo=1) for n in range(13)},
    # radio UHF: manopole sul dispositivo NAVCOM (4); menu radio coi nomi di DCS (Config/Input/CommandMenu)
    **{f"UHF_{n}": dict(disp=4, leve=[[3000 + c, v]], int=c, val=v, dopo=1) for n, c, v in (("OFF", 322, 0), ("TR", 322, 1 / 3), ("GUARDIA", 322, 2 / 3), ("PRESET", 321, 0), ("MAN", 321, .5), ("ADF", 322, 1), ("GD", 321, 1), ("CH1", 319, 0), ("CH3", 319, 2 / 19), ("MHZ25", 316, 3 / 17), ("MHZ3", 317, 3 / 10), ("KHZ05", 318, 1 / 19), ("KHZ00", 318, 0))},
    # VHF-FM n. 1 (testata davanti) e n. 2, HF, scelta della radio con l'interfono: stesso dispositivo [07_contratto.md, Aggiunte RADIO]
    **{n: dict(disp=4, leve=[[3000 + c, v]], int=c, val=v, dopo=1) for n, c, v in (
        ("FM1_OFF", 502, 0), ("FM1_PTT", 502, 1 / 3), ("FM1_MHZ39", 500, 9 / 45), ("FM1_KHZ00", 501, 0), ("FM1_KHZ05", 501, 1 / 19),
        ("FM2_OFF", 518, 0), ("FM2_TR", 518, 1 / 3), ("FM2_30", 514, 0), ("FM2_9", 515, .9), ("FM2_KHZ05", 517, 1), ("FM2_KHZ00", 517, 0),
        ("HF_OFF", 537, 0), ("HF_USB", 537, .2), ("HF_AM", 537, .6), ("HF_MHZ3", 533, 1 / 27), ("HF_900", 534, .9), ("HF_50", 535, .5), ("HF_00", 535, 0),
        ("ICS_INT", 544, 0), ("ICS_UHF", 544, .25), ("ICS_VHF1", 544, .5), ("ICS_HF", 544, .75), ("ICS_VHF2", 544, 1))},
    # IFF: stesso dispositivo [07_contratto.md, Aggiunte IFF]. EMER e ZERO vogliono la manopola tirata (3565, 3567); IFF_ZERO si guarda sulla spia del pannello avvisi, argomento 163
    "IFF_4321":       dict(disp=4, leve=[[3578, .4], [3579, .3], [3580, .2], [3581, .1]], int=581, val=.1, dopo=1),
    "IFF_IDENT":      dict(disp=4, leve=[[3974, 1]], int=574, val=1, dopo=1), "IFF_IDENT_VIA": dict(disp=4, leve=[[3974, 0]], int=574, val=0, dopo=1),
    "IFF_EMER":       dict(disp=4, leve=[[3565, 1], [3564, 1]], int=564, val=1, dopo=1), "IFF_NORM": dict(disp=4, leve=[[3564, .75], [3565, 0]], int=564, val=.75, dopo=1),
    "IFF_PROVA":      dict(disp=4, leve=[[3971, 1]], int=585, val=1, dopo=2), "IFF_PROVA_VIA": dict(disp=4, leve=[[3971, 0]], int=585, val=0, dopo=1),      # M-3/A su TEST: spia TEST dopo 1 s
    "IFF_ZERO":       dict(disp=4, leve=[[3567, 1], [3566, 0]], int=163, val=1, dopo=1), "IFF_CODE_A": dict(disp=4, leve=[[3566, 2 / 3], [3567, 0]], int=566, val=2 / 3, dopo=1),
    "IFF_OFF":        dict(disp=4, leve=[[3564, 0]], int=163, val=0, dopo=1),
    # bussola, sul dispositivo NAVCOM (4): PUSH TO SET premuta verso + finche' non si lascia
    "BUSSOLA_FREE":   dict(disp=4, leve=[[3289, 0]], int=289, val=0, dopo=1), "BUSSOLA_SLAVED": dict(disp=4, leve=[[3289, 1]], int=289, val=1, dopo=1),
    "BUSSOLA_SET":    dict(disp=4, leve=[[3343, 1]], dopo=.2), "BUSSOLA_SET_VIA": dict(disp=4, leve=[[3343, 0]], dopo=.2),
    "VISORI":         dict(azione="iCommandViewNightVisionGogglesOn", dopo=1),
    "MENU":           dict(azione="iCommandToggleCommandMenu", dopo=.5), **{f"MENU_F{i}": dict(azione=f"ICommandMenuItem{i}", dopo=.5) for i in (1, 2, 3, 5, 8, 9, 11, 12)},
    # frecce della tastiera, coi numeri di DCS (iCommandPlaneUpStart 193 .. RightRudderStop 204)
    **{f"FRECCIA_{n}{m}": dict(tasto=c + k, dopo=.2) for n, c in dict(SU=193, GIU=195, SINISTRA=197, DESTRA=199).items() for k, m in enumerate(("", "_VIA"))},
    # luci dell'abitacolo (manopole 255-257 davanti, 338-339 dietro) ed esterne; livelli 0..1 [controls.lua]
    **{f"LUCI_{n}": dict(disp=3, leve=[[c, v] for c in (3255, 3256, 3257, 3338, 3339)], int=255, val=v, dopo=1) for n, v in (("SPENTE", 0), ("BASSE", .3), ("MEDIE", .6), ("PIENE", 1))},
    **{f"VIDEO_{n}": dict(disp=2, leve=[[3423, v]], int=423, val=v, dopo=1) for n, v in (("MIN", 0), ("BASSO", .3))}, **{f"VIDEO_{n}": dict(disp=2, leve=[[3423, n / 100], [3283, n / 100]], int=423, val=n / 100, dopo=1) for n in (15, 20, 25, 35, 50)},      # BRT dello schermo del pilota
    "FARETTI":        dict(disp=3, leve=[[3258, 1]], int=258, val=1, dopo=1), "FARETTI_NO": dict(disp=3, leve=[[3258, 0]], int=258, val=0, dopo=1),
    "LUCE_FORTE":     dict(disp=3, leve=[[3259, 1]], int=259, val=1, dopo=1), "LUCE_FORTE_NO": dict(disp=3, leve=[[3259, 0]], int=259, val=0, dopo=1),
    "LUCI_FUORI":     dict(disp=3, leve=[[3214, 0], [3253, 1], [3254, 1]], est=190, val=1, dopo=1), "FARI": dict(disp=3, leve=[[3214, 1]], est=208, val=1, dopo=1),
    "LUCI_FUORI_NO":  dict(disp=3, leve=[[3214, -1]], est=190, val=0, dopo=1), "POSIZIONE_DIM": dict(disp=3, leve=[[3254, -1]], est=190, val=.3, dopo=1), "FORMAZIONE": dict(disp=3, leve=[[3253, 1]], est=200, val=1, dopo=1),
    "LEGGI_COPPIA":   dict(leve=[], int=110, val=.62, dopo=.2),                                                # non muove niente: scrive in eventi.txt lo strumento della coppia sinistra, 1 = 3500 lb*ft
    "SPIE_ON":        dict(tasto=10060, nome="LightsTestOn", dopo=1), "SPIE_OFF": dict(tasto=10061, nome="LightsTestOff", dopo=1),
}

def lua(v, n=0):
    """tabella Lua dal valore Python; liste da 1"""
    if v is None: return "nil"
    if isinstance(v, bool): return "true" if v else "false"
    if isinstance(v, (int, float)): return repr(v)
    if isinstance(v, str): return '"' + v.replace("\\", "\\\\").replace('"', '\\"').replace("\r", "").replace("\n", "\\n") + '"'
    it = v.items() if isinstance(v, dict) else enumerate(v, 1)
    t = "\t" * n
    return "{\n" + "".join(f'{t}\t[{lua(k)}] = {lua(x, n + 1)},\n' for k, x in it) + t + "}"

def interpola(t, x):
    for (a, u), (b, v) in zip(t, t[1:]):
        if x <= b: return u + (v - u) * (x - a) / (b - a)
    raise SystemExit(f"{x} fuori tabella")

def calibrata(kias, s):
    """numero, oppure la figura del NATOPS: allora la velocita' viene dal peso (peso_lb dello scenario, o vuoto piu' carburante)"""
    if isinstance(kias, str): kias = interpola([(10000 + 1000 * i, v) for i, v in enumerate(VELOCITA[kias])], s.get("peso_lb") or (VUOTO + s.get("carburante_kg", 600)) / .45359237)
    return round(kias + interpola(ERRORE, kias), 2)

def leggi(p):
    s = json.loads(pathlib.Path(p).read_text(encoding="utf-8")); s["nome"] = s.get("nome", pathlib.Path(p).stem); err = []
    if not re.fullmatch(r"\w+", s["nome"]): err.append("nome: solo lettere, cifre e _")
    if s.get("partenza") not in ("terra", "aria"): err.append("partenza: terra o aria")
    t = 0.0
    for i, q in enumerate(s["passi"], 1):
        q["t_max"] = t                                                # istante piu' tardo a cui puo' cominciare
        if not q.get("fase") or q.get("durata", 0) <= 0: err.append(f"passo {i}: servono fase e durata")
        for k in ("kias", "salita_kias"):
            if k in q: q[k[:-4] + "kt"] = calibrata(q[k], s)
        if q.get("pilota") in ("decollo", "atterraggio") and "kt" not in q: err.append(f"passo {i}: il pilota {q['pilota']} vuole kias")
        if q.get("pilota") == "schianto" and ("kt" not in q or ("vs" in q) == ("muso" in q)): err.append(f"passo {i}: il pilota schianto vuole kt e uno fra vs e muso")
        if q.get("pilota") not in PILOTI: err.append(f"passo {i}: pilota {q.get('pilota')} sconosciuto")
        if m := [k for k in VOGLIONO.get(q.get("pilota"), ()) if k not in q]: err.append(f"passo {i}: il pilota {q['pilota']} vuole {', '.join(m)}")
        err += [f"passo {i}: comando {c} sconosciuto" for c in q.get("comandi", []) if c not in COMANDI]
        err += [f"passo {i}: vista {v} sconosciuta" for v in q.get("foto", []) + s.get("foto_perso", []) if not (m := VISTA.match(v)) or m[1] not in VISTE]
        tempo = sum(3 + q.get("ogni_s", .75) * (int(v.partition("*")[2] or 1) - 1) for v in q.get("foto", []))
        if tempo > q["durata"]: err.append(f"passo {i}: {len(q['foto'])} foto vogliono almeno {tempo} s")
        if any(v.startswith("gregario") for v in q.get("foto", [])) and not s.get("gregario"): err.append(f"passo {i}: la vista del gregario vuole \"gregario\" nello scenario")
        mire = len(s.get("poligono", {}).get("mire", []))
        if z := q.get("foto_scoppio"):
            if z.get("vista") not in VISTE_SCOPPIO or not z.get("a_s") or z["a_s"] != sorted(z["a_s"]) or z.get("da", "scoppio") not in ("scoppio", "colpo", "passo") or z.get("mira", 1) > max(mire, 1): err.append(f"passo {i}: foto_scoppio vuole vista, a_s in ordine, da = scoppio, colpo o passo, e una mira che c'e'")
            if not s.get("poligono"): err.append(f"passo {i}: foto_scoppio vuole \"poligono\" nello scenario")
            if q.get("foto"): err.append(f"passo {i}: foto e foto_scoppio insieme no, la camera e' una")
        if q.get("pilota") == "tuffo" and not ("kt" in q and 1 <= q.get("mira", 0) <= mire): err.append(f"passo {i}: il pilota tuffo vuole kt e una mira del poligono")
        if q.get("pilota") == "sali" and not {"kt", "quota_ft"} <= set(q): err.append(f"passo {i}: il pilota sali vuole kt e quota_ft")
        t += q.get("durata", 0)
    s["limite_s"] = s.get("limite_s", t + 30)
    if t > s["limite_s"]: err.append(f"i passi durano {t} s, il limite e' {s['limite_s']}")
    fasi = {q.get("fase") for q in s["passi"]}
    err += [f"attesa su una fase che non c'e': {a['fase']}" for a in s.get("attese", []) if a.get("fase") and a["fase"] not in fasi]
    err += [f"azione di missione sconosciuta: {a}" for a in s.get("missione", []) if a.get("tipo") not in ("scoppio", "messaggio", "truppe", "sali", "segui", "prova_lancio", "insegui", "faro", "argomenti", "squadra", "salta", "conta")]
    if s.get("script") and not (MOD / s["script"]).exists(): err.append(f"script che non c'e': {s['script']}")
    err += [f"azione con \"quando\": servono sopra_m, sotto_kt, vs_max ed entro: {a}" for a in s.get("missione", []) if "quando" in a and not ({"sopra_m", "sotto_kt", "vs_max"} <= set(a["quando"]) and "entro" in a)]
    note = set(re.findall(r'\{ id = "(\w+)"', (MOD / "OV-10D.lua").read_text(encoding="utf-8", errors="replace")))
    err += [f"avaria {a['id']}: non e' in Failures di OV-10D.lua" for a in s.get("avarie", []) if a["id"] not in note]
    defs = (MOD / "Cockpit/Scripts/command_defs.lua").read_text(encoding="utf-8", errors="replace")
    for k, c in COMANDI.items():
        if c.get("nome") and not re.search(rf"\b{c['nome']}\s*=\s*{c['tasto']}\b", defs): err.append(f"{k}: {c['nome']} = {c['tasto']} non e' piu' in command_defs.lua")
    if err: raise SystemExit(f"{p}:\n  " + "\n  ".join(err))
    return s

def aeroporti():
    """magazzini dei 21 aeroporti del Caucaso (12..32): tutte le missioni ufficiali ne hanno uno per aeroporto, mai la tabella vuota. Tutto illimitato, come i valori di partenza dell'editor"""
    pieno = lambda: dict(InitFuel=100)
    return {i: dict(coalition="BLUE" if i == KRYMSK else "NEUTRAL", unlimitedAircrafts=True, unlimitedFuel=True, unlimitedMunitions=True, OperatingLevel_Air=10, OperatingLevel_Eqp=10, OperatingLevel_Fuel=10, speed=16.666666, size=100, periodicity=30,
                    allowHotStart=False, dynamicSpawn=False, dynamicCargo=False, suppliers={}, aircrafts={}, weapons={}, gasoline=pieno(), diesel=pieno(), jet_fuel=pieno(), methanol_mixture=pieno()) for i in range(12, 33)}

def punto(x, y, alt, v, aereo=True, **k):
    q = dict(alt=alt, action="Turning Point", alt_type="BARO", properties=dict(addopt={}), speed=v, task=dict(id="ComboTask", params=dict(tasks={})), type="Turning Point",
             ETA=0, ETA_locked=False, x=x, y=y, speed_locked=True, formation_template="")
    if not aereo: q.update(action="Off Road", properties={})
    q.update(k); return q

def riserve(s):
    """terza via dei comandi: la leva mossa dal motore dei trigger di missione, solo se l'argomento non e' al suo posto. Vale solo finche' i tempi dei passi sono certi."""
    lista, t, out = [], 0.0, []
    for q in s["passi"]:
        lista += [(t + i * .5, COMANDI[c]) for i, c in enumerate(q.get("comandi", []))]
        if q.get("finche"): break
        t += q["durata"]
    for k, (t, d) in enumerate(lista):
        if "leve" in d and "int" in d:
            a = t + 2 * d["dopo"] + 3; v = d["val"]
            b = min([a + 3] + [t2 for t2, d2 in lista[k + 1:] if d2.get("int") == d["int"]])      # la riserva finisce prima del comando dopo sulla stessa leva
            if b <= a: continue
            out.append((f'return(c_time_after({a:g}) and c_time_before({b:g}) and not c_argument_in_range({d["int"]}, {v - .1:.3f}, {v + .1:.3f}, "") )',
                        "".join(f'a_cockpit_perform_clickable_action({d.get("disp", 3)}, {n}, {x:.4g}, ""); ' for n, x, *_ in d["leve"])))
    return out

# ---- prove del lancio di uomini (l_lancio_*): squadre in piu' e aerei dell'IA che lanciano, coi campi letti nelle missioni ufficiali e in Scripts/GeneratedTasks/modules/one_plane_airborn_4sq_blue.lua
def lungo_pista(avanti, destra):
    """punto (nord, est) in metri dalla SOGLIA lungo la prua della pista: la' il terreno e' piano, 5-20 m [telemetria di l_lancio, 28/12]"""
    h = math.radians(PRUA_PISTA); return SOGLIA[0] + avanti * math.cos(h) - destra * math.sin(h), SOGLIA[1] + avanti * math.sin(h) + destra * math.cos(h)

def squadra(q, nome, gid, uid, x, y, prua, sale=None, tardi=False):
    """uomini in fila a 2 m; sale = tipo di aereo su cui possono salire; tardi = compaiono solo quando qualcuno li attiva (il lancio dell'IA)"""
    h = math.radians(prua); us = [dict(skill="High", coldAtStart=False, type=q.get("tipo", "Soldier M4"), unitId=uid + i, name=f"{nome}{i + 1}", heading=h, playerCanDrive=False, x=x - 2 * i * math.sin(h), y=y + 2 * i * math.cos(h)) for i in range(q.get("quanti", 3))]
    compiti = [dict(enabled=True, auto=False, id="EmbarkToTransport", number=1, params=dict(x=x, y=y, zoneRadius=100, selectedType=sale))] if sale else {}
    g = dict(visible=False, tasks={}, uncontrollable=False, task="Ground Nothing", groupId=gid, hidden=False, units=us, x=x, y=y, name=nome, start_time=0, route=dict(spans={}, points=[punto(x, y, 13, 0, False, ETA_locked=True, task=dict(id="ComboTask", params=dict(tasks=compiti)))]))
    if tardi: g["lateActivation"] = True
    return g

def aereo_ia(q, k, paese):
    """aereo dell'IA su una retta parallela alla pista. "ParatroopersDrop" al punto "a"; con "decolla" e' un elicottero che parte da terra con gli uomini gia' a bordo (Embarking con onStartMission) e poi vola e basta"""
    gid, tid, uid, tr, v = 60 + 2 * k, 61 + 2 * k, 300 + 20 * k, q["truppe"], q["kmh"] / 3.6; nomi = tr["nome"]; su = q["quota_m"]
    verso = 1 if q["a_m"] > q["da_m"] else -1; prua = PRUA_PISTA if verso > 0 else PRUA_PISTA + 180; h = math.radians(prua) % (2 * math.pi); lato = q.get("destra_m", 0)
    p = lambda d, **z: punto(*lungo_pista(d, lato), su, v, **z); compito = lambda c, **z: dict(id="ComboTask", params=dict(tasks=[dict(enabled=True, auto=False, id=c, number=1, params=z)]))
    ax, ay = lungo_pista(q["da_m"], lato); bx, by = lungo_pista(q["a_m"], lato)
    if q.get("decolla"):
        punti = [punto(ax, ay, 20, v, ETA_locked=True, type="TakeOffGroundHot", action="From Ground Area Hot", task=compito("Embarking", x=ax, y=ay, duration=300, durationFlag=False, distributionFlag=False, distribution={uid: [tid]}, groupsForEmbarking=[tid], onStartMission=True)),
                 p(q["da_m"] + verso * 800, alt_type="RADIO"), p(q["a_m"], alt_type="RADIO")]
        gente = squadra(tr, nomi, tid, uid + 1, *lungo_pista(q["da_m"], lato + 25), prua, sale=q["tipo"])
    else:
        lancio = compito("ParatroopersDrop", groupAttack=False, attackQtyLimit=False, attackQty=1, attackType="Carpet", altitude=q["lancio_m"], altitudeEnabled=True, altitudeEdited=True, groupsOnBoard=[tid], carpetLength=500, x=bx, y=by, scriptFileName="")
        punti = [p(q["da_m"], ETA_locked=True), p(q["a_m"] - verso * q["compito_m"], task=lancio), p(q["a_m"] + verso * 12000)]
        gente = squadra(tr, nomi, tid, uid + 1, bx, by, prua, tardi=True)
    u = dict(alt=20 if q.get("decolla") else su, alt_type="BARO", livery_id="", skill="High", speed=v, type=q["tipo"], unitId=uid, psi=-h, heading=h, onboard_num=f"{20 + k:03d}", x=ax, y=ay, name=q["nome"], payload=dict(pylons={}, fuel=q.get("carburante_kg", 600), flare=0, chaff=0, gun=0), callsign={1: 2 + k, 2: 1, 3: 1, "name": f"Springfield{k + 1}1"})
    paese(2).setdefault("helicopter" if q.get("decolla") else "plane", dict(group=[]))["group"].append(dict(modulation=0, tasks={}, radioSet=False, task="Transport", uncontrolled=False, route=dict(points=punti), groupId=gid, hidden=False, units=[u], x=ax, y=ay, name=q["nome"], communication=True, start_time=0, frequency=251))
    paese(tr.get("paese", 2)).setdefault("vehicle", dict(group=[]))["group"].append(gente)

def uomini(s):
    """chi segue l'azione "segui": gruppo, aereo che li porta, nomi"""
    l = [("TRUPPE", NOME, s["truppe"].get("quanti", 5))] if s.get("truppe") else []
    l += [(q["nome"], NOME, q.get("quanti", 3)) for q in s.get("altre_truppe", [])] + [(q["truppe"]["nome"], q["nome"], q["truppe"].get("quanti", 3)) for q in s.get("ia", [])]
    dati = [dict(gruppo=a["nome"], mezzo=NOME, script=True, nomi=[f"{a['nome']}{i + 1}" for i in range(len(a["tipi"]))]) for a in s.get("missione", []) if a["tipo"] == "squadra"]      # uomini dati allo script della mod
    return dati + [dict(gruppo=g, mezzo=m, nomi=[f"{g}{i + 1}" for i in range(n)]) for g, m, n in l]

# ---- poligono di misura delle armi (arm_*): poligono.lua accodato a missione.lua
TIPI = dict(fanteria="Soldier M4", camion="Ural-375", blindato="BTR-80", carro="T-72B", edificio=dict(type="Small house 1A", shape_name="domik1a", category="Fortifications"))      # nomi letti nelle missioni ufficiali; i primi quattro gia' visti in DCS (l_lancio_paracadute, s_mezzi)
def poligono(s):
    """campo "poligono": raggi (m), anello (tipi su ogni raggio), minimo (raggio minimo per tipo), anticipo_s (bersagli posati quanti s prima dell'arrivo), lento (m/s: solo sotto questa velocita'), letture (s),
    mire [{avanti_m, destra_m, reticolo} | {unita}] dalla partenza lungo la prua, riferimento [{t, kg, avanti_m, destra_m, attesa_s, raggi}], senza [numeri dei lanci senza bersagli attorno, per una foto pulita], ripiego (tappeto se i sottomunizionamenti non si vedono), altri (unita' da misurare), cerca (armi vicine all'aereo anche senza S_EVENT_SHOT)"""
    q = dict(s["poligono"]); h = math.radians(s.get("prua", ROTTA))
    qui = lambda z: dict({k: v for k, v in z.items() if k not in ("avanti_m", "destra_m", "nota")}, **({} if "unita" in z else dict(x=ARIA[0] + z["avanti_m"] * math.cos(h) - z.get("destra_m", 0) * math.sin(h), z=ARIA[1] + z["avanti_m"] * math.sin(h) + z.get("destra_m", 0) * math.cos(h))))
    q["mire"] = [dict(qui(z), nome=z.get("nome", f"MIRA{i}")) for i, z in enumerate(q.get("mire", []), 1)]; q["riferimento"] = [qui(z) for z in q.get("riferimento", [])]
    q.setdefault("anello", ["fanteria", "camion", "fanteria", "blindato", "edificio"]); q.setdefault("minimo", dict(camion=5, blindato=5, edificio=15, carro=5)); q.setdefault("letture", [.3, 1, 3, 8])
    q["senza"] = {f"C{n:02d}": True for n in q.get("senza", [])}
    return dict(q, tipi=TIPI, paese=80, prua=h, fine_s=min(s["limite_s"], sum(z["durata"] for z in s["passi"])) - 2)

def missione(s):
    terra = s["partenza"] == "terra"; h = math.radians(s.get("prua", ROTTA)); quota = s.get("quota_ft", 5000) * FT
    v = s.get("kt", 150) * KT * (1 + .02 * quota / 304.8)                        # vera dalla indicata: 2% ogni 1000 ft, regola pratica
    x, y = PISTA if terra else ARIA; lung = 60000.0
    if "finale_m" in s: h = math.radians(PRUA_PISTA); x, y = SOGLIA[0] - s["finale_m"] * math.cos(h), SOGLIA[1] - s["finale_m"] * math.sin(h)      # in volo sul prolungamento della pista 03 di Krymsk
    p1 = punto(x, y, 13 if terra else quota, 0 if terra else v, ETA_locked=True)
    if terra: p1.update(type="TakeOff", action="From Runway", airdromeId=KRYMSK)   # From Runway: motori accesi
    unit = dict(alt=p1["alt"], alt_type="BARO", livery_id=s.get("livrea", "USMC mimetica" if "tipo" not in s else ""), skill="Player", speed=p1["speed"], type=s.get("tipo", TIPO), unitId=1, psi=-h, heading=h, onboard_num="010", x=x, y=y, name=NOME,
                payload=dict(pylons={int(k): dict(CLSID=v, **({"settings": s["spoletta"]} if "spoletta" in s else {})) for k, v in s.get("carichi", {}).items()}, fuel=s.get("carburante_kg", 600), flare=s.get("bengala", 0), chaff=s.get("chaff", 0), gun=100), callsign={1: 1, 2: 1, 3: 1, "name": "Enfield11"})
    if s.get("proprieta"): unit["AddPropAircraft"] = s["proprieta"]                # caselle dell'editor (AddPropAircraft di OV-10D.lua)
    aereo = dict(modulation=0, tasks={}, radioSet=False, task="CAS", uncontrolled=False, route=dict(points=[p1, punto(x + lung * math.cos(h), y + lung * math.sin(h), quota, v)]),
                 groupId=1, hidden=False, units=[unit], x=x, y=y, name=NOME, communication=True, start_time=0, frequency=251, uncontrollable=False)
    blu = [dict(id=2, name="USA", plane=dict(group=[aereo]))]; rossi = []
    if s.get("zu23"):
        z = s["zu23"]; us = []
        for i in range(z.get("quanti", 4)):
            d, lat = z.get("distanza_m", 5000) + 60 * (i // 2), (-1) ** i * z.get("lato_m", 150)
            us.append(dict(skill=z.get("abilita", "High"), coldAtStart=False, type="ZU-23 Emplacement", unitId=10 + i, name=f"ZU{i + 1}", heading=(h + math.pi) % (2 * math.pi), playerCanDrive=False,
                           x=x + d * math.cos(h) - lat * math.sin(h), y=y + d * math.sin(h) + lat * math.cos(h)))
        g = dict(visible=False, tasks={}, uncontrollable=False, task="Ground Nothing", route=dict(spans={}, points=[punto(us[0]["x"], us[0]["y"], 20, 0, False, ETA_locked=True)]),
                 groupId=2, hidden=False, units=us, x=us[0]["x"], y=us[0]["y"], name="ZU", start_time=0)
        rossi = [dict(id=0, name="Russia", vehicle=dict(group=[g]))]
    paesi = {2: blu[0]}                                   # id del paese -> tabella; 80 = CJTF Blue, che ha i soldati di tutti
    def paese(i): return paesi.setdefault(i, dict(id=i, name={2: "USA", 80: "CJTF Blue"}[i]))
    if s.get("poligono"): paese(80)                       # i bersagli nascono dallo script, il loro paese deve gia' stare con i blu
    if s.get("bersaglio_ia"):                             # aereo rosso davanti a noi, stessa rotta, per i missili: {"tipo", "avanti_m", "alto_m", "kt" veri}
        q = s["bersaglio_ia"]; vb = q["kt"] * KT; qb = quota + q["alto_m"]; bx, by = x + q["avanti_m"] * math.cos(h), y + q["avanti_m"] * math.sin(h)
        u = dict(alt=qb, alt_type="BARO", livery_id="", skill="Average", speed=vb, type=q["tipo"], unitId=391, psi=-h, heading=h, onboard_num="012", x=bx, y=by, name="BERSAGLIO_IA", payload=dict(pylons={}, fuel=q.get("carburante_kg", 2000), flare=0, chaff=0, gun=0), callsign=101)
        rossi.append(dict(id=0, name="Russia", plane=dict(group=[dict(modulation=0, tasks={}, radioSet=False, task="Nothing", uncontrolled=False, route=dict(points=[punto(bx, by, qb, vb, ETA_locked=True), punto(bx + 60000 * math.cos(h), by + 60000 * math.sin(h), qb, vb)]), groupId=91, hidden=False, units=[u], x=bx, y=by, name="BERSAGLIO_IA", communication=True, start_time=0, frequency=124)])))
    for k, q in enumerate(s.get("altre_truppe", [])): paese(q.get("paese", 2)).setdefault("vehicle", dict(group=[]))["group"].append(squadra(q, q["nome"], 40 + k, 200 + 10 * k, *lungo_pista(-q.get("dietro_m", 25), q.get("destra_m", 0)), PRUA_PISTA, sale=TIPO))
    for k, q in enumerate(s.get("ia", [])): aereo_ia(q, k, paese)
    if s.get("gregario"):                                 # un aereo dell'IA nella stessa direzione e alla stessa velocita': {"avanti_m", "destra_m"}. Per guardarlo (luci, livrea), non vola in formazione
        q = s["gregario"]; gx, gy = x + q["avanti_m"] * math.cos(h) - q["destra_m"] * math.sin(h), y + q["avanti_m"] * math.sin(h) + q["destra_m"] * math.cos(h)
        u = dict(alt=quota, alt_type="BARO", livery_id=s["gregario"].get("livrea", "USMC mimetica"), skill="High", speed=v, type=TIPO, unitId=390, psi=-h, heading=h, onboard_num="011", x=gx, y=gy, name="GREGARIO", payload=dict(pylons={}, fuel=600, flare=0, chaff=0, gun=100), callsign={1: 2, 2: 1, 3: 1, "name": "Springfield11"})
        paese(2).setdefault("plane", dict(group=[]))["group"].append(dict(modulation=0, tasks={}, radioSet=False, task="Nothing", uncontrolled=False, route=dict(points=[punto(gx, gy, quota, v, ETA_locked=True), punto(gx + 60000 * math.cos(h), gy + 60000 * math.sin(h), quota, v)]), groupId=90, hidden=False, units=[u], x=gx, y=gy, name="GREGARIO", communication=True, start_time=0, frequency=251))
    if s.get("truppe"):                                   # squadra blu ferma dietro la coda, col compito EmbarkToTransport (campi letti nelle missioni ufficiali del Mi-8 e del CH-47F)
        q = s["truppe"]; d = q.get("dietro_m", 25); ax, ay, h = (*SOGLIA, math.radians(PRUA_PISTA)) if terra else (x, y, h); tx, ty = ax - d * math.cos(h), ay - d * math.sin(h)
        us = [dict(skill="High", coldAtStart=False, type=q.get("tipo", "Soldier M4"), unitId=30 + i, name=f"TRUPPE{i + 1}", heading=h, playerCanDrive=False, x=tx - 2 * i * math.sin(h), y=ty + 2 * i * math.cos(h)) for i in range(q.get("quanti", 5))]
        sale = dict(enabled=True, auto=False, id="EmbarkToTransport", number=1, params=dict(x=tx, y=ty, zoneRadius=q.get("raggio_m", 100), selectedType=TIPO))
        blu[0].setdefault("vehicle", dict(group=[]))["group"].insert(0, dict(visible=False, tasks={}, uncontrollable=False, task="Ground Nothing", groupId=3, hidden=False, units=us, x=tx, y=ty, name="TRUPPE", start_time=0,
                                              route=dict(spans={}, points=[punto(tx, ty, 13, 0, False, ETA_locked=True, task=dict(id="ComboTask", params=dict(tasks=[sale])))])))
    for k, q in enumerate(s.get("bersagli", [])):         # mezzi blu da guardare col FLIR, davanti alla partenza: una fila in marcia verso di noi (M), una ferma a motore caldo (C), una ferma e fredda (F, coldAtStart)
        for r, (fila, fondo) in enumerate((("M", -50 + q["ms"] * q["a_s"]), ("C", 0), ("F", 70))):      # la fila in marcia passa 50 m prima delle altre all'istante a_s
            for i, tipo in enumerate(q["tipi"]):
                lat = 40 * (i - (len(q["tipi"]) - 1) / 2) + (20 if fila == "M" else 0); p = lambda f: (x + (q["avanti_m"] + f) * math.cos(h) - lat * math.sin(h), y + (q["avanti_m"] + f) * math.sin(h) + lat * math.cos(h))
                n = 100 * k + 10 * r + i; nome = f"B{k + 1}_{fila}{i + 1}"; prua = (h + math.pi) % (2 * math.pi); vm = q["ms"] if fila == "M" else 0
                u = dict(skill="Average", coldAtStart=fila == "F", type=tipo, unitId=1000 + n, name=nome, heading=prua, playerCanDrive=False, x=p(fondo)[0], y=p(fondo)[1])
                punti = [punto(*p(fondo), 13, vm, False, ETA_locked=True)] + ([punto(*p(fondo - 3000), 13, vm, False)] if vm else [])
                paese(80).setdefault("vehicle", dict(group=[]))["group"].append(dict(visible=False, tasks={}, uncontrollable=False, task="Ground Nothing", groupId=1000 + n, hidden=False, units=[u], x=p(fondo)[0], y=p(fondo)[1], name=nome, start_time=0, route=dict(spans={}, points=punti)))
    for k, q in enumerate(s.get("marcia", [])):           # un mezzo in marcia che all'istante a_s passa a avanti_m e destra_m dalla partenza, con rotta "verso" (gradi dalla prua dell'aereo) e ms; compare 5 s prima
        c = h + math.radians(q["verso"]); p = lambda d: (x + q["avanti_m"] * math.cos(h) - q["destra_m"] * math.sin(h) + d * math.cos(c), y + q["avanti_m"] * math.sin(h) + q["destra_m"] * math.cos(h) + d * math.sin(c)); p0 = p(-5 * q["ms"])
        paese(80).setdefault("vehicle", dict(group=[]))["group"].append(dict(visible=False, tasks={}, uncontrollable=False, task="Ground Nothing", groupId=2000 + k, hidden=False, x=p0[0], y=p0[1], name=q["nome"], start_time=max(0, q["a_s"] - 5),
            units=[dict(skill="Average", coldAtStart=False, type=q["tipo"], unitId=2000 + k, name=q["nome"], heading=c % (2 * math.pi), playerCanDrive=False, x=p0[0], y=p0[1])], route=dict(spans={}, points=[punto(*p0, 13, q["ms"], False, ETA_locked=True), punto(*p(2000), 13, q["ms"], False)])))
    for k, q in enumerate(s.get("navi", [])):             # nave USA ferma o in moto con il TACAN acceso (campi letti nelle missioni di DCS): {"tipo","x","y","canale","sigla","ms","prua"}
        f = 962 + q["canale"] - 1 if q["canale"] < 64 else 1151 + q["canale"] - 64; c = math.radians(q.get("prua", 0)); vm = q.get("ms", 0); uid = 3000 + k
        faro = dict(id="ComboTask", params=dict(tasks=[dict(number=1, auto=False, id="WrappedAction", enabled=True, params=dict(action=dict(id="ActivateBeacon", params=dict(type=4, AA=False, unitId=uid, modeChannel="X", channel=q["canale"],
                    system=3, callsign=q["sigla"], bearing=True, frequency=f * 1000000))))]))
        punti = [punto(q["x"], q["y"], 0, vm, ETA_locked=True, task=faro)] + ([punto(q["x"] + 20000 * math.cos(c), q["y"] + 20000 * math.sin(c), 0, vm)] if vm else [])
        paese(2).setdefault("ship", dict(group=[]))["group"].append(dict(visible=False, tasks={}, uncontrollable=False, groupId=uid, hidden=False, x=q["x"], y=q["y"], name=q["sigla"], start_time=0, route=dict(points=punti),
            units=[dict(skill="Average", type=q["tipo"], unitId=uid, name=q["sigla"], heading=c, modulation=0, frequency=127500000, x=q["x"], y=q["y"])]))
    blu += [v for i, v in paesi.items() if i != 2]
    # il motore dei trigger: stringhe Lua compilate da DCS, stessa forma delle missioni ufficiali
    cond, act = ["return(c_time_after(1) )"], ['a_do_script_file(getValueResourceByKey("ResKey_Action_1")); ']
    if s.get("script"): cond.append("return(c_time_after(2) )"); act.append('a_do_script_file(getValueResourceByKey("ResKey_Action_2")); ')      # uno script della mod, com'e', dopo quello di collaudo
    for c, a in riserve(s): cond.append(c); act.append(a)
    n = range(1, len(cond) + 1)
    trig = dict(actions=[a + f"mission.trig.func[{i}]=nil;" for i, a in zip(n, act)], events={}, custom={}, func=[f"if mission.trig.conditions[{i}]() then mission.trig.actions[{i}]() end" for i in n],
                flag=[True for _ in n], conditions=cond, customStartup={}, funcStartup={})
    rules = [dict(rules=[dict(predicate="c_time_after", seconds=1)], eventlist="", predicate="triggerOnce", comment="script di collaudo", actions=[dict(predicate="a_do_script_file", file="ResKey_Action_1")])]
    if s.get("script"): rules.append(dict(rules=[dict(predicate="c_time_after", seconds=2)], eventlist="", predicate="triggerOnce", comment="script della mod", actions=[dict(predicate="a_do_script_file", file="ResKey_Action_2")]))
    # avarie programmate, stessi campi della finestra Failures dell'editor: dopo hh:mm, entro mmint minuti (passo 0.01), probabilita' prob
    avarie = {a["id"]: dict(id=a["id"], enable=True, hh=0, mm=int(a["minuto"]), mmint=a.get("entro_min", .02), prob=100) for a in s.get("avarie", [])}
    lato = lambda nome, paesi: dict(bullseye=dict(x=ARIA[0], y=ARIA[1]), nav_points={}, name=nome, country=paesi)
    vento = s.get("vento", [0, 0]); w = dict(speed=vento[0], dir=vento[1])
    return dict(groundControl=dict(isPilotControlVehicles=False, roles={}), requiredModules={}, date=dict(Day=21, Year=1992, Month=6), trig=trig, maxDictId=10,
                result=dict(offline=dict(conditions={}, actions={}, func={}), total=0, blue=dict(conditions={}, actions={}, func={}), red=dict(conditions={}, actions={}, func={})),
                pictureFileNameN={}, pictureFileNameServer={}, pictureFileNameR={}, pictureFileNameB={}, descriptionNeutralsTask="", descriptionText=f"Collaudo automatico: {s['nome']}",
                descriptionBlueTask="", descriptionRedTask="", sortie=f"OV-10 {s['nome']}",
                weather=dict(wind=dict(at8000=w, atGround=w, at2000=w), enable_fog=False, season=dict(temperature=15), qnh=760, cyclones={}, dust_density=0, enable_dust=False,      # aria tipo, come i banchi
                             clouds=dict(thickness=200, density=0, base=s.get("nuvole_base_m", 5000), iprecptns=0, **(dict(preset=s["nuvole"]) if "nuvole" in s else {})), atmosphere_type=0, groundTurbulence=s.get("turbolenza", 0), halo=dict(preset="off"), type_weather=0, modifiedTime=False,
                             name="collaudo", fog=dict(visibility=0, thickness=0), visibility=dict(distance=80000)),
                theatre="Caucasus", triggers=dict(zones={}), map=dict(centerX=x, centerY=y, zoom=200000), coalitions=dict(neutrals={}, blue=sorted(paesi), red=[0]), goals={},
                coalition=dict(neutrals=lato("neutrals", {}), blue=lato("blue", blu), red=lato("red", rossi)), version=23, trigrules=rules, currentKey=10, failures=avarie,
                forcedOptions=dict(externalViews=True, optionsView="optview_all", easyFlight=False, permitCrash=False, immortal=bool(s.get("immortale", False)), fuel=False, wakeTurbulence=False, birds=0),
                start_time=s.get("ora_s", 43200))

def script(s):
    dati = dict(nome=s["nome"], azioni=[{k: v for k, v in a.items() if k != "nota"} for a in s.get("missione", [])])
    if any(a["tipo"] == "segui" for a in dati["azioni"]): dati["uomini"] = uomini(s)
    if s.get("impostazioni"): dati["impostazioni"] = s["impostazioni"]
    if s.get("poligono"): dati["poligono"] = poligono(s)
    t = (QUI / "missione.lua").read_text(encoding="utf-8") + ("\n" + (QUI / "poligono.lua").read_text(encoding="utf-8") if s.get("poligono") else ""); assert "--@DATI@" in t
    return t.replace("--@DATI@", "local DATI = " + lua(dati), 1)

def scrivi_miz(s, out):
    out = pathlib.Path(out); out.mkdir(parents=True, exist_ok=True); p = out / f"ov10_{s['nome']}.miz"
    if s.get("miz"): p.write_bytes((RAD / s["miz"]).read_bytes()); return p        # una missione della mod (tools/make_missions.py), com'e'
    if s.get("completa"):                                                      # la missione della prova con una persona: qui si guarda solo che si carichi
        import missione_completa; missione_completa.scrivi(out, s["completa"] == "pista").replace(p); return p
    m = missione(s)
    diff = dict(m["forcedOptions"], labels=0, geffect="realistic", units="imperial", miniHUD=False, padlock=False, setGlobal=False, map=True, weapons=False, radio=False, tips=False, reports=False, easyCommunication=bool(s.get("facili", False)), hideStick=False, userMarks=True, iconsTheme="nato", RBDAI=False,
                cockpitVisualRM=False, cockpitStatusBarAllowed=False, controlsIndicator=False, autoTrimmer=False, unrestrictedSATNAV=False, avionicsLanguage="native", userSnapView=False, spectatorExternalViews=True)      # tutti i nomi delle missioni ufficiali
    f = {"mission": "mission = \n" + lua(m) + "\n", "options": "options = \n" + lua(dict(playerName="collaudo", difficulty=diff)) + "\n", "theatre": "Caucasus",
         "warehouses": "warehouses = \n" + lua(dict(airports=aeroporti(), warehouses={})) + "\n", "l10n/DEFAULT/dictionary": "dictionary = \n{\n}\n",
         "l10n/DEFAULT/mapResource": 'mapResource = \n{\n\t["ResKey_Action_1"] = "ov10_missione.lua",\n}\n', "l10n/DEFAULT/ov10_missione.lua": script(s)}
    if any(a["tipo"] == "faro" for a in s.get("missione", [])):              # tono a 1020 Hz, 2 s
        import io, wave; b = io.BytesIO(); w = wave.open(b, "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(22050)
        w.writeframes(b"".join(int(12000 * math.sin(2 * math.pi * 1020 * i / 22050)).to_bytes(2, "little", signed=True) for i in range(44100))); w.close(); f["l10n/DEFAULT/faro.wav"] = b.getvalue()
    if s.get("script"):
        n = pathlib.Path(s["script"]).name; f[f"l10n/DEFAULT/{n}"] = (MOD / s["script"]).read_text(encoding="utf-8")
        f["l10n/DEFAULT/mapResource"] = f'mapResource = \n{{\n\t["ResKey_Action_1"] = "ov10_missione.lua",\n\t["ResKey_Action_2"] = "{n}",\n}}\n'
    with zipfile.ZipFile(p, "w", zipfile.ZIP_DEFLATED) as z:
        for k, v in f.items(): z.writestr(k, v)
    return p

def scrivi_consegna(s, miz, out, uscita, scade, chiudi=True, riga=False):
    """il gancio la esegue in un ambiente vuoto: solo dati. scade: dopo quell'ora il gancio la ignora e la cancella, cosi' una consegna dimenticata non tocca una partita vera"""
    passi = [dict({k: v for k, v in q.items() if k not in ("t_max", "nota", "comandi")}, comandi=[dict(COMANDI[c], id=c) for c in q.get("comandi", [])]) for q in s["passi"]]
    d = dict(nome=s["nome"], missione=pathlib.Path(miz).as_posix(), uscita=pathlib.Path(uscita).as_posix() + "/", scade=int(time.time() + scade), partenza=s["partenza"], carichi=bool(s.get("carichi")), radio=[[9, ""], [10, "FM1 "], [11, "FM2 "], [12, "HF "]] if s.get("radio") else None, pista=dict(x=SOGLIA[0], z=SOGLIA[1], prua=PRUA_PISTA, quota=QUOTA_PISTA),
             limite_s=s["limite_s"], limite_reale_s=s.get("limite_reale_s", int(s["limite_s"] * 2 + 180)), chiudi=chiudi, riga=riga, perso_s=s.get("perso_s", 5), perso_attesa_s=s.get("perso_attesa_s", 2), minimo_m=s.get("minimo_m"), poligono=dict(prua=(p := poligono(s))["prua"], mire=[{k: v for k, v in m.items() if k in ("x", "z", "unita")} for m in p["mire"]]) if s.get("poligono") else None, foto_perso=s.get("foto_perso", []), passi=passi)
    p = pathlib.Path(out) / "consegna.lua"; p.write_text("return " + lua(d) + "\n", encoding="utf-8"); return p

if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("scenario"); a.add_argument("--out", required=True); a.add_argument("--uscita"); a.add_argument("--riga", action="store_true", help="la missione arriva dalla riga di comando di DCS"); a.add_argument("--scade", type=float, default=1800)
    a = a.parse_args()
    for f in sorted((QUI / "scenari").glob("*.json")) if a.scenario == "tutti" else [pathlib.Path(a.scenario)]:
        s = leggi(f); miz = scrivi_miz(s, a.out); print("missione", miz, miz.stat().st_size, "byte")
        if a.scenario != "tutti": print("consegna", scrivi_consegna(s, miz, a.out, a.uscita or a.out, a.scade, riga=a.riga))
