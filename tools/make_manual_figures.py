"""
Figure del manuale fatte con immagini vere: abitacolo e aereo resi dal nostro modello, schermate di DCS. Niente strumenti disegnati.
Le fotografie senza numeri, dai rendering di render_photos.py e dalle schermate di DCS, le fa make_manual_photos.py.

    python tools/make_manual_figures.py                         tutte le figure
    python tools/make_manual_figures.py --solo 03_uhf 03_spie   solo queste
    python tools/make_manual_figures.py --richiami              ridisegna i numeri sui rendering gia' fatti
    altre opzioni: --progetto CARTELLA, --uscita CARTELLA, --lavoro CARTELLA, --collaudo CARTELLA (schermate di DCS, norma blender/renders/collaudo),
                   --thread N (di Blender, norma 10), --blender ESEGUIBILE (o variabile BLENDER)

Lo stesso file gira due volte. Dentro Blender apre blender/ov10d_cockpit.blend o ov10d_exterior.blend (non li salva mai), mette strumenti,
levette e spie nello stato chiesto (argomenti, con le scale di blender/scripts/cockpit_dials.py), inquadra, salva il rendering e scrive in un
JSON dove cadono sull'immagine i connettori PNT_<argomento>. Fuori, con Pillow, disegna i cerchietti arancio coi numeri. I numeri seguono il
modello: se un comando si sposta basta rilanciare; se un comando cambia nome lo script si ferma e lo dice.
Tre gradini: FIG = un rendering, coi numeri nell'ordine delle tabelle del capitolo; i nomi che cominciano con _ sono pezzi, non figure;
COMPOSTE = figure fatte di piu' pezzi o di schermate di DCS, con le parole nelle due lingue solo quando servono (nome_it, nome_en);
SAGOME = l'aereo di fianco, di fronte e dall'alto dentro gli schemi SVG (<image id="aereo_lato"> e simili): --sagome le rinfresca.
"""
import fnmatch, json, math, os, re, sys

ORANGE, SAND = (217, 119, 43), (236, 234, 224)
P = lambda s, y, h: (5.0 - s, y, h - 1.90)                       # stazione, laterale (+ a sinistra), quota -> assi di Blender
F = lambda u, v: (3.366, .35 - u * .70, -.21 + v * .27)          # frazioni del cruscotto anteriore
R = lambda u, v: (2.146, .34 - u * .68, -.02 + v * .27)          # frazioni del cruscotto posteriore
STICK, RSTICK = ["Stick_front", "Grip_*_front"], ["Stick_rear", "Grip_*_rear", "Grip_*_cap"]
SEATS, GLASS = ["Seat_*"], ["Canopy", "CanopyDoor*_glass*", "Instrument_glass_*"]

# argomenti in volo: 180 nodi, 4500 piedi, virata dolce a sinistra. Quelli che mancano valgono 0
VOLO = {100: 140 / 360, 101: .5, 102: .4, 179: 0, 103: .08, 104: .02, 105: -.08, 106: 35 / 360, 107: .82, 108: .93, 109: .18, 110: .41, 111: .42, 112: .83, 113: .83,
        114: .74, 115: .75, 117: 7.2 / 14, 118: .5, 119: .48, 120: .72, 121: -.25, 122: .6, 123: .13, 124: .43, 125: .2, 126: 5 / 14, 127: 4.2 / 14, 129: .33, 131: 1, 134: .55, 135: .55,
        136: .667, 137: .667, 139: .1, 180: .96, 181: .98, 204: 1, 219: 1, 221: 1, 230: 1, 249: 1, 250: 1, 251: 1, 248: 1, 252: 1, 223: 0, 228: .5, 255: .5, 256: .5, 257: .5, 262: 0,
        270: .4, 271: 1, 272: 1, 282: 1, 283: .5, 284: .5, 276: .5, 277: .5, 278: .5, 281: .6, 289: 1, 290: .2, 291: .9, 292: .9, 293: .2, 298: .1, 301: .0, 302: .4, 303: .2, 304: 0, 305: .7, 306: .4,
        307: 7 / 12, 308: .4, 309: 2 / 3, 310: .5, 311: .2, 312: .5, 313: .1, 314: 0, 315: 0, 316: 3 / 17, 317: .1, 319: 0, 321: .5, 322: 1 / 3, 323: .6, 325: .1, 326: .6, 327: .8, 328: .8,
        338: .5, 339: .5, 344: .3, 345: .25, 354: 35 / 360, 356: .5, 361: 1 / 3, 362: 1 / 7, 366: .3, 367: 0, 368: .3, 369: 0, 423: .5, 424: .5,
        521: .3, 523: 0, 524: .5, 525: .3, 528: .5, 529: .3, 532: .5, 540: .3, 541: .9}      # frequenze: FM 30.05, HF 3.900

FIG = {}


def fig(name, points=(), cam=None, look=None, lens=None, normal=None, margin=.03, dist=.7, shift=(0, 0), size=(1600, 1000), hide=(), aree=(), lampade=False, args=None, luce=1.0, r=None, bollini=False, posto=None, num=None,
        spie=(), base=None, larga=None, orto=None, modello="cockpit", solo=None, alto=None, mira=()):
    """Un punto e' una chiave: numero = connettore PNT_<numero> (o PNT_<numero>R); "L:NOME" = spia Lamp_NOME_n; "A:NOME" e "B:NOME" = i suoi angoli
    sinistri in basso e in alto; "O:NOME" = centro dell'oggetto; "T:NOME" = la sua cima; terna = punto nello spazio. (chiave, dx, dy) sposta il cerchietto a mano, in pixel dal comando.
    Inquadratura: cam, look e lens, oppure normal: di fronte al pannello, larga quanto serve ai punti piu' il margine in metri.
    aree: riquadri numerati, ognuno l'inviluppo di oggetti (nomi) o di punti (terne). I punti seguono le aree nella numerazione.
    posto: {numero dell'area: spostamento del cerchietto}. bollini: numeri senza filo. shift: sposta l'inquadratura, in metri.
    num: numeri da scrivere al posto di 1, 2, 3..., per gli ingrandimenti.
    spie: solo queste spie accese (nomi senza Lamp_ e senza numero, oppure col numero: "FEED_39"). base: argomenti di partenza al posto di VOLO.
    larga: larghezza inquadrata in metri, al posto di quella che si ricava dai punti. orto: camera ortografica, larghezza in metri.
    modello: "cockpit" o "exterior". solo: si vedono solo gli oggetti con questi nomi.
    alto: verso l'alto dell'immagine, quando non e' la verticale. mira: punti che decidono l'inquadratura al posto dei punti numerati."""
    FIG[name] = dict(points=list(points), cam=cam, look=look, lens=lens, normal=normal, margin=margin, dist=dist, shift=shift, size=size, hide=list(hide), aree=list(aree), lampade=lampade,
                     args=args or {}, luce=luce, r=r, bollini=bollini, posto=posto or {}, num=num, spie=list(spie), base=VOLO if base is None else base, larga=larga, orto=orto,
                     modello=modello, solo=list(solo) if solo else None, alto=alto, mira=list(mira))


def spostato(k):
    """(chiave, dx, dy): una terna di soli numeri con la virgola e' invece un punto nello spazio"""
    return isinstance(k, tuple) and not isinstance(k[0], float)


def quad(a, b):
    """quattro angoli di un riquadro sul piano di un cruscotto o di una console"""
    return [a, (a[0], b[1], a[2]), b, (b[0], a[1], b[2])]


def top(x0, x1, side, z=-.297):
    """sezione di console: da x0 a x1, lato +1 sinistra o -1 destra"""
    return [(x0, side * .228, z), (x0, side * .357, z), (x1, side * .357, z), (x1, side * .228, z)]


FACE, SLOPE, DOWN = (-1, 0, .12), (-.60, 0, .80), (-.22, 0, .97)
PORTE, LEVE = ["CanopyDoor*", "Canopy_*", "CanopyFrame_*", "Defrost_*", "N_OAT", "Detail_fat", "Fat_stem", "Rivets_bow*", "Rivets_sill*"], ["Throttle_*_front", "Condition_*_front"]
VUOTO = STICK + SEATS + PORTE                                    # tutto quello che copre le console

# ------------------------------------------------------------------ posto del pilota
fig("03_mappa", [("130", -76, 0), ("247", -76, 24), ("246", -76, 10), ("O:Approach_indexer", -80, -10), ("O:Standby_compass_card", -90, 0), ("O:Detail_wall_a", 80, -40), ("O:N_OAT", 0, 90)], cam=P(2.92, 0, 2.50), look=P(1.80, 0, 1.755), lens=31, size=(1600, 1240), hide=STICK + SEATS + ["Slip_*"], aree=[
    ["Gunsight", "Gunsight_glass_rim"], ["AlePanel_front_box", "AlePanel_front_box.001"], ["FlirDisplay_front_box"], ["WeaponsPanel_front_box", "WeaponsPanel_front_box.001"],
    quad(F(.245, .97), F(.97, .20)), quad(F(.012, .75), F(.235, .235)), quad(F(.83, .185), F(.985, -.02)),
    ["Panel_start"], ["Quadrant_front"], top(2.975, 2.791, 1), top(2.791, 2.60, 1), ["Pedestal_front"], ["Panel_heat"], ["ConsoleTop_front_R"]],
    posto={7: (62, 0), 8: (16, 28), 14: (-60, -290)})
fig("03_console_sx", cam=(2.44, .24, .95), look=(2.94, .24, -.297), lens=76, size=(700, 1200), hide=VUOTO, posto=dict.fromkeys(range(1, 8), (150, 0)),
    aree=[["Panel_start"], ["Quadrant_front"], top(2.975, 2.791, 1), top(2.791, 2.720, 1), top(2.720, 2.628, 1), top(2.628, 2.567, 1), top(2.567, 2.512, 1)])
fig("03_console_dx", cam=(2.44, -.24, .95), look=(2.94, -.24, -.297), lens=76, size=(700, 1200), hide=VUOTO, posto={**dict.fromkeys(range(1, 10), (-150, 0)), 4: (-150, -13), 5: (-150, -12), 6: (-150, 2), 7: (-150, 28), 8: (-150, 8)},
    aree=[["Panel_heat"], top(3.225, 3.158, -1), top(3.158, 3.035, -1), top(3.035, 2.968, -1), top(2.968, 2.903, -1), top(2.903, 2.8665, -1), top(2.8665, 2.830, -1), top(2.830, 2.704, -1), top(2.704, 2.539, -1)])
D, d_ = (58, 58), (40, 44)                                       # bollini in basso a destra dei quadranti grandi e piccoli
fig("03_strumenti", [(F(.393, .645), *D), (F(.508, .645), *D), (F(.612, .58), 44, 44), (F(.612, .82), 44, 44), (F(.393, .325), *D), (F(.508, .325), *D), (F(.618, .325), 52, 52),
                     (F(.292, .83), 44, 44), (F(.292, .58), 44, 44), (F(.292, .32), 44, 44), (F(.705, .765), *d_), (F(.780, .765), *d_), (F(.705, .55), *d_), (F(.780, .55), *d_),
                     (F(.705, .335), *d_), (F(.780, .335), *d_), (F(.855, .335), *d_), (F(.930, .335), *d_), (F(.165, .20), *d_), (F(.080, .19), 46, 46)],
    normal=FACE, margin=.05, dist=1.0, hide=STICK + SEATS, size=(1600, 800), bollini=True, r=21)
fig("03_strumenti_volo", [(F(.393, .645), 90, 90), (F(.508, .645), 90, 90), (F(.612, .58), 66, 66), (F(.612, .82), 66, 66), (F(.393, .325), 90, 90), (F(.508, .325), 90, 90), (F(.618, .325), 80, 80)],
    normal=FACE, margin=.045, hide=STICK + SEATS, size=(1300, 1050), bollini=True, r=33)
fig("03_strumenti_motore", [(F(*q), 70, 74) for q in ((.705, .765), (.780, .765), (.705, .55), (.780, .55), (.705, .335), (.780, .335), (.855, .335), (.930, .335))],
    normal=FACE, margin=.03, hide=STICK + SEATS, size=(1300, 1050), bollini=True, r=33, num=range(11, 19))
fig("03_spie", [("A:WHEELS", -46, 40)] + ["L:" + n for n in "TOR_L TIT_L TIT_R".split()] + [("L:TOR_R", 62, -20), ("A:FIRE_L", -52, 30), ("A:FIRE_R", 0, 62), "376", "377", "L:RALT", "130"],
    normal=FACE, margin=.045, shift=(.02, 0), dist=1.0, hide=STICK + SEATS, lampade=True, luce=.45, size=(1600, 760))
fig("03_spie_blocco", ["AB"[n[:3] in ("CHI", "MTV", "AUX")] + ":" + n for n in "BOOST IGN FEED GEN_L GEN_R LOW CHIP_L CHIP_R IFF INST MTV_L MTV_R AUX_L AUX_C AUX_R".split()] + [("A:DOOR", 22, 18)],
    normal=FACE, margin=.02, hide=STICK + SEATS, lampade=True, luce=.45, size=(1000, 1050), bollini=True, r=25)
fig("03_avviamento", [(205, -92, 0), (204, -92, 10), (206, 0, -90), (207, 0, -90), (208, -94, 0), (209, -94, 0), (202, -90, 0), (203, -90, 0)], normal=SLOPE, hide=VUOTO + LEVE, margin=.03, size=(1300, 1100))
fig("03_manette", ["T:Throttle_L_front", "T:Throttle_R_front", 136, 137, "O:Friction_lever", "T:Flap_handle_front", 130], cam=(2.36, .12, .42), look=(3.03, .265, -.13), lens=45, hide=VUOTO)
fig("03_flap_trim", ["T:Flap_handle_front", 218, 221, (216, 84, -84), (220, 0, 92), (215, 0, 110), 219, (214, -94, 14)], normal=DOWN, hide=VUOTO + ["Console_hold*"], margin=.03, size=(1300, 1100))
fig("03_uhf", [316, 317, 318, 319, (321, 0, 92), (322, 0, 92), (323, 84, -18), (324, 0, 78)], normal=FACE, hide=STICK + SEATS + ["Gear_lever", "Lamp_GEAR*"], margin=.035, size=(1300, 900))
fig("03_piantana", [(307, -40, 95), 309, 310, 210, "L:PUMP", "L:HYDP", ("O:Face_VOLT_front", 0, 108), 247], normal=(-1, 0, .25), hide=STICK + SEATS, margin=.03, size=(1000, 1300))
fig("03_carburante", [223, 224, 225, (226, -60, 30), (227, 60, 30), (228, -92, 0), 229], normal=FACE, hide=STICK + SEATS, margin=.028, size=(1300, 700))
fig("03_ale39", [(360, 62, 40), (361, -110, 20), (362, -4, 95), (363, 8, 130), (365, 0, 88)], normal=FACE, hide=STICK + SEATS + ["Approach_indexer", "Lamp_IDX*"], margin=.035, size=(1300, 760), shift=(-.012, .008))
fig("03_arma_sx", [234, 235, 233, 246], normal=FACE, hide=STICK + SEATS + ["Approach_indexer", "Lamp_IDX*"], margin=.035, size=(1300, 760), shift=(0, .004))
fig("03_armi", [(236, -84, 6), (237, -76, 14), (238, -84, 14), (239, 0, -70), (240, 0, -70), (241, 0, -70), (242, 0, -70), (243, 0, -70), (244, 0, -70), (245, 0, -70)], normal=FACE, hide=STICK + SEATS, margin=.03, size=(1300, 860))
fig("03_schermo", ["PNT_FLIR_PILOT_CENTER", (423, -40, 60), (424, 40, 60), "L:STAT_P"], normal=FACE, hide=STICK + SEATS, margin=.045, size=(1000, 760))
fig("03_mirino", ["O:Gunsight_glass", 355, 356, 357, "O:Slip_ball_sight", "O:Standby_compass_card", "O:Mirror_L", "O:Mirror_R", "O:Approach_indexer"],
    cam=P(2.55, .02, 2.24), look=(3.30, 0, .33), lens=44, hide=STICK + SEATS + ["CanopyFrame_vent*"])
fig("03_aria_luci", [251, 264, 262, 265, 266, 263, 252, (253, -14, 72), 254], normal=SLOPE, hide=VUOTO, margin=.03, size=(1300, 1100))
fig("03_bussola", [289, 343, ("O:COMP_ANN", 0, 100)], normal=DOWN, hide=VUOTO + ["Detail_wall_a", "SW_BLEED*"], margin=.035, size=(1000, 560))
fig("03_luci_interne", [255, 256, 257, (258, 0, 85), 259, 260, (261, -78, 0)], normal=DOWN, hide=VUOTO, margin=.03, size=(1000, 900))
fig("03_parete_dx", [(249, -76, 10), (250, 80, 66), (248, -80, 0)], cam=(2.78, .10, .04), look=(2.785, -.345, -.268), lens=54, hide=VUOTO, size=(1600, 620))
fig("03_sedile", [211], cam=(2.42, .05, -.12), look=(2.44, -.365, -.225), lens=66, hide=VUOTO + ["Hose_*", "Light_hi", "Utility_light"], size=(1300, 760))
fig("03_barra", ["O:Grip_trigger_front", "O:Grip_bomb_front", "O:Grip_hat_front", "O:Grip_nws_front"], cam=(2.93, -.30, .02), look=(3.01, 0, -.165), lens=46, hide=SEATS + PORTE, size=(1000, 1000))
fig("03_prove", [230, 231, 232, 300], normal=FACE, hide=STICK + SEATS, margin=.04, size=(1300, 800))
fig("03_quadranti", [298, (344, -30, 86), "L:RALT"], normal=FACE, hide=STICK + SEATS, margin=.035, size=(1300, 620), shift=(0, .025))

# ------------------------------------------------------------------ posto dell'osservatore
fig("03_dietro_mappa", ["130R", ("T:Throttle_L_rear", -80, -10), "O:Fire_grip_button", "O:Sight_control", "O:Clinometer_rear", "O:Foot_label_L", "O:Foot_label_R"],
    cam=P(3.95, 0, 2.52), look=P(2.95, 0, 1.86), lens=27, size=(1600, 1240), hide=RSTICK + SEATS,
    aree=[quad((2.146, .332, .235), (2.146, .157, .043)), quad((2.146, .146, .225), (2.146, .020, .043)), quad((2.146, .146, .041), (2.146, .020, -.012)),
          quad((2.146, .002, .165), (2.146, -.332, -.015)), quad((2.148, .280, -.022), (2.148, -.330, -.119)), top(2.0, 1.915, 1, -.197), top(1.655, 1.535, 1, -.197), top(1.782, 1.712, -1, -.197)])
fig("03_dietro_sensore", [(270, -70, 45), 271, 272, 273, 274, 275, 276, 277, 278, 279, 385, 386, 280, 281, 282, 283, 284, "L:PLT_43"], normal=FACE, hide=RSTICK + SEATS, margin=.03, size=(1600, 1150))
fig("03_dietro_strumenti", [(R(.542, .225), 76, 76), (R(.668, .222), 76, 76), (R(.912, .364), 72, 72), (R(.790, .376), 72, 72), (R(.672, .50), 62, 62), (R(.546, .462), 50, 50), (R(.780, .130), 46, 46),
                            (R(.912, .130), 46, 46), ("O:Clinometer_rear", 60, 60)], normal=FACE, hide=RSTICK + SEATS, margin=.04, size=(1600, 1000), bollini=True, r=26)
fig("03_dietro_spie", [("A:" + n, -10, -34) for n in "FIRE_L_36 FIRE_R_37 WHEELS_38 FEED_39 TIT_L_40 TIT_R_41 LOW_42".split()], normal=FACE, hide=RSTICK + SEATS, margin=.03, lampade=True, luce=.45, size=(1600, 763), bollini=True, r=30)
fig("03_dietro_basso", ["365R", 338, 339, 288], normal=FACE, hide=RSTICK + SEATS, margin=.045, size=(1600, 460), shift=(.01, 0))
fig("03_dietro_rtc", [285, 286], normal=DOWN, hide=RSTICK + SEATS + PORTE + ["Throttle_*_rear", "Condition_*_rear"], margin=.05, size=(1000, 700))
fig("03_dietro_codice", [(325, -60, 80), (326, -20, 90), (327, 20, 90), (328, 60, 80), 387], normal=DOWN, hide=RSTICK + SEATS + PORTE, margin=.045, size=(1000, 700))


# ------------------------------------------------------------------ altri capitoli: pezzi (nomi con _) e figure intere
MOTORI = lambda k, giri, temp, coppia=0, olio=0: {110 + k: coppia / 3500, 112 + k: giri / 120, 180 + k: giri / 10 % 1, 114 + k: temp / 1200, 118 + k: olio / 200}
CIFRE = lambda a, s: {a + i: int(c) / 10 for i, c in enumerate(s)}
DAVANTI = dict(normal=FACE, hide=STICK + SEATS)

# avviamento: quattro momenti, coi numeri del capitolo 05 (giri, temperatura, volt, spie)
QUATTRO = [({**MOTORI(0, 0, 15), **MOTORI(1, 0, 15), 108: 24 / 30}, "GEN_L GEN_R BOOST INST MTV_L MTV_R"),
           ({**MOTORI(0, 30, 695, 0, 20), **MOTORI(1, 0, 15), 108: 0}, "IGN BOOST MTV_L MTV_R"),
           ({**MOTORI(0, 52, 650, 200, 48), **MOTORI(1, 0, 15), 108: 28 / 30}, "GEN_R INST MTV_R"),
           ({**MOTORI(0, 65, 650, 220, 58), **MOTORI(1, 65, 650, 220, 58), 108: 28 / 30}, "")]
for i, (a, l) in enumerate(QUATTRO, 1):
    fig("_avvio%d" % i, mira=[F(.812, .588)], larga=.262, dist=1.0, size=(1000, 790), args=a, spie=l.split(), luce=.8, **DAVANTI)
    fig("_volt%d" % i, mira=["O:Face_VOLT_front"], normal=(-1, 0, .25), larga=.074, size=(500, 500), args=a, hide=STICK + SEATS)

# indicatore d'avvicinamento
for n in ("SLOW", "ON", "FAST"):
    fig("_idx_" + n, mira=["O:Approach_indexer"], larga=.085, size=(640, 900), spie=["IDX_" + n], luce=.8, **DAVANTI)
    fig("_ruotino_" + n, modello="exterior", mira=["O:Lamp_approach_on"], normal=(1, 0, -.45), dist=6, larga=.27, size=(640, 640), args={0: 1, 3: 1, 5: 1}, base={}, spie=["approach_" + {"SLOW": "slow", "ON": "on", "FAST": "fast"}[n]], hide=["PropBlur*"], luce=.6)
fig("05_angolo", ["O:Approach_indexer", F(.292, .83)], cam=(2.45, .02, .34), look=(3.35, .085, .115), lens=100, size=(1300, 1050), hide=STICK + SEATS, spie=["IDX_ON", "PUMP"], args={129: .5, 100: 65 / 360, 128: 1, 182: 1, 130: 0}, luce=.8)

# leva di condizione, blocchi di passo
for i, v in enumerate((1, 2 / 3, 1 / 3, 0), 1):
    fig("_cond%d" % i, cam=(2.62, .10, .12), look=(3.10, .272, -.235), lens=78, size=(760, 760), hide=VUOTO + ["Throttle_*"], args={136: v, 137: v})
for n, a in (("piatta", -25 / 37), ("inversione", -1), ("tira", 0), ("bandiera", 1)):
    fig("_pala_" + n, modello="exterior", cam=(1.0, 2.2, 20), look=(1.0, 2.2, 0), alto=(0, 1, 0), orto=1.1, size=(760, 760), base={}, args={407: 0, 408: 0, 413: a, 414: a}, hide=["PropBlur*"])

fig("04_quadro_manette", [("T:Throttle_L_front", -10, -62), ("T:Condition_R_front", 66, -30), ("T:Flap_handle_front", -84, 10), (218, 90, 0), (219, 84, 10), (214, -90, 0), ("O:Panel_start", 130, 110)],
    cam=P(2.36, 0, 2.19), look=P(1.95, .30, 1.636), lens=44, size=(1400, 1080), hide=STICK + PORTE)

# flap e carrello
for i, (fl, ca) in enumerate(((0, 0), (.5, .5), (1, 1)), 1):
    fig("_flap%d" % i, modello="exterior", cam=(-13, 10, -1.2), look=(-.9, 1.6, -.15), lens=88, size=(1000, 760), base={}, args={9: fl, 10: fl, 0: ca, 3: ca, 5: ca, 420: 1}, hide=["PropBlur*"])
    fig("_flapind%d" % i, mira=["O:Drum_FLAP_1_front"], shift=(0, .009), larga=.082, size=(640, 640), args={128: fl, 182: ca}, normal=FACE, hide=STICK + SEATS + ["Throttle_*", "Condition_*"])

# radio e navigazione
fig("07_uhf", [(322, -58, -66), (321, -74, 58), (319, 64, -50), (316, -66, 26), (317, 66, 26), (318, 66, 26), (323, 72, 0), (324, -4, 62), ("O:Drum_UHF_D3_0", 0, 66), ("O:Drum_UHF_CH_0", -78, 0)], mira=[316, 318, "O:Drum_UHF_CH_0"], margin=.029, size=(1300, 960),
    args={316: 8 / 17, 317: .5, 318: 0, 319: 0, 320: 0, 321: .5, 322: 1 / 3, 323: .5, 324: 0, **CIFRE(311, "30500")}, normal=FACE, hide=STICK + SEATS + ["Gear_lever", "Lamp_GEAR*"])
fig("07_tacan", [("P:307:.0195:-.004", -90, 40), ("P:308:-.004:.006", 170, 130), (309, 95, 0), (310, 95, 0), ("O:Drum_TCN_1", 30, -170)], normal=(-1, 0, .25), hide=STICK + SEATS, margin=.03, size=(1300, 860), args={307: 1 / 12, 308: .6, 309: 2 / 3, 310: .5, **CIFRE(304, "016")})
BX, BR = (3.366, -.006, -.122), lambda a, r: (3.366, -.006 - r * math.sin(math.radians(a)), -.122 + r * math.cos(math.radians(a)))
fig("_trim", mira=[F(.165, .20)], larga=.070, size=(640, 640), args={139: -.5}, **DAVANTI)
for n, fl in (("0", 0), ("20", .5)):                                  # checklist A5: carrello giu' e bloccato
    fig("_flap_dn" + n, mira=["O:Drum_FLAP_1_front"], shift=(0, .009), larga=.082, size=(640, 640), args={128: fl, 182: 1}, normal=FACE, hide=STICK + SEATS + ["Throttle_*", "Condition_*"])
fig("_bdhi", r=36, points=[BR(0, .036), BR(35, .024), "O:Drum_DME_1_front", BR(2, .017), BR(-60, .030)], mira=[BX], larga=.096, size=(1000, 1000), args={106: 60 / 360, 122: 0, 123: 35 / 360, 131: 1, **CIFRE(301, "024")}, **DAVANTI)
for i, (p, d) in enumerate(((35, "087"), (35, None), (100, None)), 1):
    fig("_bdhi%d" % i, mira=[BX], larga=.092, size=(700, 700), args={106: 100 / 360, 122: 0, 123: p / 360, 131: 1 if d else 0, **CIFRE(301, d or "087")}, **DAVANTI)
fig("07_bussola", [("O:COMP_ANN", 0, 100), 289, 343], normal=DOWN, hide=VUOTO + ["Detail_wall_a", "SW_BLEED*"], margin=.035, size=(1300, 640), args={409: 1, 289: 1})

# console: le altre radio, l'interfono e l'IFF come nascono a motori accesi
CONSOLE = dict(normal=DOWN, hide=VUOTO + ["Console_hold*", "Hose_antig*"])
fig("07_interfono", [(544, 0, 110), (546, 90, -30), (547, 90, -30), (548, 90, -30), (550, 88, 24), (551, 88, 24), (552, -70, 80), (562, -100, 20), (545, 90, -30), (549, 78, 60), (561, -40, 80), (563, 95, 20)], margin=.022, size=(1300, 960), args={544: 1 / 4, **dict.fromkeys((545, 546, 547, 548, 550, 551, 552), 1), **dict.fromkeys(range(553, 561), .8), 562: .8}, **CONSOLE)
fig("07_fm1", [502, 500, 501, 504, 503], margin=.022, size=(1300, 640), args={502: 1 / 3, 504: .5, **CIFRE(525, "3000")}, **CONSOLE)
fig("07_fm2", [518, (514, 95, 0), (515, 95, 0), (516, 95, 0), (517, 95, 0), 520, 519], margin=.022, size=(1300, 640), args={518: 1 / 3, 520: .5, **CIFRE(521, "3000")}, **CONSOLE)
fig("07_hf", [537, 533, 534, 535, 536, 538], margin=.022, size=(1300, 700), args={537: 3 / 5, 533: 1 / 27, 534: .9, 538: .5, **CIFRE(539, "03900")}, **CONSOLE)
fig("07_iff", [(564, 40, 68), (566, 52, 62), (575, -98, 40), (568, 0, -100), (582, -82, 0), (583, 82, -20), (569, 0, 165), (570, 0, 165), (571, 0, 165), (572, 0, 165), (574, -90, 0), (576, 45, 118), (578, 190, 118), (573, 72, -72)], margin=.022, size=(1300, 1000), args={564: 3 / 4, 566: 2 / 3, 575: 1, 568: -1, 578: .1, 579: .2}, **CONSOLE)

# armamento
fig("08_impugnatura", cam=P(2.20, -.16, 1.88), look=P(1.985, -.001, 1.742), lens=125, size=(600, 800), hide=SEATS + PORTE)
GOBBE = dict(normal=(-1, 0, .28), hide=STICK + SEATS + ["Approach_indexer", "Lamp_IDX*", "Canopy*", "Windshield*"])
fig("_gobba_sx", [(233, 66, 6), (360, 75, 0), (365, 34, 60), (235, -62, 10), 234], mira=["O:AlePanel_front_box", 365], shift=(-.032, -.006), larga=.29, size=(1572, 680), **GOBBE)
fig("_gobba_dx", [(236, -70, 0), (238, -66, 44), (239, 0, 150)], mira=[239, 245, 237], shift=(0, .004), larga=.25, size=(1572, 600), num=[6, 7, 8], **GOBBE)
for n, k, a in (("arm", 233, {233: 1}), ("guns", (236, 237), {236: 1, 237: 1}), ("bomb", 238, {238: 1}), ("fire", 240, {240: 1}), ("drop", 240, {240: -1})):
    fig("_lev_" + n, mira=list(k) if isinstance(k, tuple) else [k], normal=FACE, hide=STICK + SEATS, larga=.062, size=(620, 440), args=a)
for n, a in (("S", {362: 1 / 7}), ("M", {362: 2 / 7}), ("P", {362: 4 / 7}), ("G", {362: 5 / 7}), ("R", {362: 1})):
    fig("_modo_" + n, mira=["O:Drum_CM_MODE1_0"], larga=.016, size=(300, 220), args=a, **DAVANTI)

# sensore
fig("09_pannelli", [(270, -52, 52), (275, -56, -52), (274, 0, 112), ("A:COOL", -62, 20), (385, 74, 0), (271, 60, 40), (272, 74, 0), (279, 0, 66), (280, -4, -84), ("PNT_LASER_RANGE_CENTER", 84, 0)], mira=[270, 279, 280, R(.42, .1)], shift=(.006, .009), normal=FACE, hide=RSTICK + SEATS, margin=.026,
    size=(1100, 1360), spie=["NOTRDY", "COOL"], luce=.85, args={270: .2})
for i, n in enumerate(("STBY", "MANTRK", "CPTRTRK", "POS", "FWD"), 1):
    fig("_modo%d" % i, mira=[270], normal=FACE, hide=RSTICK + SEATS, larga=.066, size=(600, 460), args={270: i / 5}, shift=(0, .004))
fig("_manopole", mira=[274, 275], normal=FACE, hide=RSTICK + SEATS, larga=.105, size=(900, 480), args={274: .75, 275: .5})

# spie
fig("_spie_destra", [("A:FIRE_L", 0, 26), ("B:TIT_R", -52, 14), ("B:TOR_R", 100, 14), ("A:CHIP_L", -30, -40), ("A:GEN_L", -30, -40), ("A:INST", 230, -40), ("A:LOW", 230, -40), ("A:AUX_L", 30, 28), ("A:DOOR", 100, -40), ("A:FEED", -30, -40), ("A:BOOST", -30, -50)],
    mira=[F(.68, 1.0), F(.985, .44)], margin=.012, dist=1.0, size=(1572, 860), lampade=True, luce=.45, bollini=True, r=26, num=[1, 2, 3, 4, 5, 6, 10, 12, 13, 11, 9], **DAVANTI)
fig("_spia_wheels", [("A:WHEELS", -30, -40)], num=[8], r=26, bollini=True, mira=["L:WHEELS"], larga=.085, size=(780, 250), lampade=True, luce=.45, **DAVANTI)
fig("_spia_idraulica", [("O:Lamp_HYDP_23", -75, 0)], num=[7], r=26, bollini=True, mira=["L:PUMP", "L:HYDP"], normal=(-1, 0, .25), hide=STICK + SEATS, shift=(0, .004), larga=.095, size=(780, 250), lampade=True, luce=.45)

for n, k, w in (("wheels", ["L:WHEELS"], .048), ("fire", ["L:FIRE_L", "L:FIRE_R"], .100), ("tor", ["L:TOR_L", "L:TIT_L"], .044)):      # 04_spie: ogni pezzo grande come il suo riquadro
    fig("_sp_" + n, mira=k, larga=w, dist=1.0, size=(500, {"wheels": 230, "fire": 120, "tor": 218}[n]), lampade=True, luce=.45, **DAVANTI)
fig("_sp_radar", mira=[F(.622, .315)], larga=.074, dist=1.0, size=(240, 240), lampade=True, luce=.45, **DAVANTI)
RIGHE = {"BOOST": 5, "IGN": 6, "FEED": 7, "GEN_L": 8, "CHIP_L": 10, "MTV_L": 12, "LOW": 9, "INST": 11, "DOOR": 14, "AUX_L": 13, "AUX_R": 13}      # spia: numero della tabella
fig("_sp_blocco", ["L:" + n for n in RIGHE], mira=[(3.363, -.2755, -.015)], larga=.104, dist=1.0, size=(610, 870), lampade=True, luce=.45, **DAVANTI)

# luci, tergicristallo
fig("_luci", [257, 256, 255, (258, 0, 85), 259, 260, (261, -78, 0)], normal=DOWN, hide=VUOTO, margin=.03, size=(1000, 760))
fig("_flir_brt", [423], normal=FACE, hide=STICK + SEATS, larga=.13, mira=["PNT_FLIR_PILOT_CENTER", 423, 424], size=(700, 760), num=[8])
fig("_tergi_comandi", [265, 266], normal=SLOPE, hide=VUOTO, margin=.03, size=(700, 700))
for i, v in enumerate((0, .5, 1), 1):
    fig("_tergi%d" % i, modello="exterior", cam=(9.2, 0, .75), look=(3.7, 0, .12), lens=135, size=(900, 700), base={}, args={428: v}, hide=["PropBlur*"])

# aereo intero
EST = dict(modello="exterior", base={}, hide=["PropBlur*"])
fig("_lato", modello="exterior", base={}, cam=(-.9, 40, .35), look=(-.9, 0, .35), orto=13.6, size=(1600, 640), args={0: 1, 3: 1, 5: 1, 420: 0}, hide=["PropBlur*"])
for n, lato, ca in (("_lato_dx", -1, 1), ("_volo", 1, 0), ("_volo_dx", -1, 0)):
    fig(n, modello="exterior", base={}, cam=(-.9, 40 * lato, .35), look=(-.9, 0, .35), orto=13.6, size=(1600, 640), args={0: ca, 3: ca, 5: ca, 420: 0}, hide=["PropBlur*", "Canopy_int*"])
fig("_sopra", modello="exterior", base={}, cam=(-.9, 0, 40), look=(-.9, 0, 0), alto=(0, 1, 0), orto=13.6, size=(1600, 1500), args={420: 0}, hide=["PropBlur*"])
fig("_fronte", modello="exterior", base={}, cam=(40, 0, .4), look=(0, 0, .4), orto=13.0, size=(1600, 560), args={420: 0}, hide=["PropBlur*"])
fig("_vano", modello="exterior", base={}, cam=(-.9, 40, .35), look=(-.9, 0, .35), orto=13.6, size=(1600, 640), args={0: 1, 3: 1, 5: 1}, hide=["PropBlur*", "Wing*", "Boom_L"], aree=[["CargoBay"], ["CargoDoor"]])
fig("_vano_sopra", modello="exterior", base={}, cam=(-1.9, 0, 40), look=(-1.9, 0, 0), alto=(0, 1, 0), orto=5.2, size=(1000, 900), args={86: 1}, hide=["PropBlur*", "Wing", "WingPylon*", "Stabilizer", "Elevator*", "HF_*", "Spoiler*", "Flap*"])
fig("_porte", modello="exterior", base={}, cam=(2.6, 0, 40), look=(2.6, 0, 0), alto=(1, 0, 0), orto=3.0, size=(1000, 900), args={38: .9, 87: .9, 426: .9, 427: .9}, hide=["PropBlur*"])


# ================================================================== dentro Blender
def in_blender(progetto, lavoro, nomi):
    import bpy
    from bpy_extras.object_utils import world_to_camera_view
    from mathutils import Vector
    scn, V = bpy.context.scene, Vector
    scn.frame_set(100)                                          # argomenti a zero
    anim = []
    for o in list(bpy.data.objects) + list(bpy.data.lights):
        a = o.animation_data and o.animation_data.action
        m = a and re.match(r"(\d+)_", a.name)
        if m:
            a.use_fake_user = True
            anim.append((int(m.group(1)), o, a))
            o.animation_data_clear()

    def stato(extra, base):
        for arg, o, a in anim:
            for c in a.fcurves:
                v = c.evaluate(100 + 100 * extra.get(arg, base.get(arg, 0)))
                if c.data_path == "energy": o.energy = v
                elif c.data_path != "VISIBLE": getattr(o, c.data_path)[c.array_index] = v      # VISIBLE vale solo per DCS (barre nascondibili): qui decide hide
        bpy.context.view_layer.update()

    scn.render.engine = 'BLENDER_EEVEE_NEXT'
    scn.render.image_settings.file_format = 'PNG'
    scn.render.film_transparent = True
    scn.view_settings.view_transform, scn.view_settings.exposure = 'AgX', 0.0
    try: scn.view_settings.look = 'AgX - Medium High Contrast'
    except TypeError: pass
    scn.eevee.use_raytracing = True
    scn.eevee.taa_render_samples = 48
    w = bpy.data.worlds.new("Manuale")
    scn.world, w.use_nodes = w, True
    bg = w.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.90, 0.93, 1.0, 1)
    d = bpy.data.lights.new("Manuale_area", 'AREA')
    d.size, d.color, d.use_shadow = .8, (1.0, .97, .92), True
    lampada = bpy.data.objects.new("Manuale_area", d)
    scn.collection.objects.link(lampada)
    c = bpy.data.cameras.new("Manuale")
    cam = bpy.data.objects.new("Manuale", c)
    scn.collection.objects.link(cam)
    scn.camera, c.clip_start = cam, 0.02
    spenta = next(m for m in bpy.data.materials if m.name in ("CPT_Lamps", "OV10_Lamps"))
    accesa = spenta.copy()
    principale = lambda m: next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    principale(accesa).inputs["Emission Strength"].default_value = 1.1 if "Fuselage" in bpy.data.objects else 2.5
    spie = [o for o in bpy.data.objects if o.name.startswith("Lamp_") and o.type == "MESH"]
    lampada_ = lambda n, k: n == "Lamp_" + k or re.fullmatch(re.escape("Lamp_" + k) + r"_\d+", n)
    riflettori = [o for o in bpy.data.objects if o.type == "LIGHT" and o is not lampada]
    esterno = "Fuselage" in bpy.data.objects
    if esterno:
        for o in riflettori: o.hide_render = True
        sole = bpy.data.objects.new("Manuale_sole", bpy.data.lights.new("Manuale_sole", "SUN"))
        sole.data.energy, sole.data.angle, sole.data.color = 5.0, .03, (1, .96, .90)
        scn.collection.objects.link(sole)
    nascosti = {o.name: o.hide_render for o in bpy.data.objects}

    def trova(k):
        if isinstance(k, (tuple, list)): return V(k)
        if isinstance(k, int) or re.fullmatch(r"\d+R?", k): k = "PNT_%s" % k
        if k.startswith("P:"):                                   # P:argomento:y:z = connettore piu' uno spostamento in metri
            n, y, z = k[2:].split(":")
            return trova(int(n)) + V((0, float(y), float(z)))
        if k.startswith("PNT_"): return bpy.data.objects[k].matrix_world.translation.copy()
        angolo = k[:2]
        if angolo in ("L:", "A:", "B:"):
            n = [o for o in bpy.data.objects if o.name == "Lamp_" + k[2:] or re.fullmatch(re.escape("Lamp_" + k[2:]) + r"_\d+", o.name)]
            n = sorted(n, key=lambda o: -(o.matrix_world @ V(o.bound_box[0])).x)[:1]      # la piu' avanti: spia del pilota, non dell'osservatore
            if not n: raise KeyError(k)
            k = "O:" + n[0].name
        o = bpy.data.objects[k[2:]]
        q = [o.matrix_world @ V(v) for v in o.bound_box]
        c = sum(q, V((0, 0, 0))) / 8
        if angolo == "A:": return V((c.x, max(p.y for p in q), min(p.z for p in q)))
        if angolo == "B:": return V((c.x, max(p.y for p in q), max(p.z for p in q)))
        if angolo == "T:": c.z = max(p.z for p in q)
        return c

    def vertici(area):
        if isinstance(area[0], str):
            return [o.matrix_world @ v.co for n in area for o in [bpy.data.objects[n]] for v in o.data.vertices]
        return [V(p) for p in area]

    for nome in nomi:
        f = FIG[nome]
        if (f["modello"] == "exterior") != esterno: continue
        stato(f["args"], f["base"])
        for o in bpy.data.objects:
            o.hide_render = nascosti.get(o.name, False) or any(fnmatch.fnmatch(o.name, h) for h in ([] if esterno else GLASS) + f["hide"])
            if f["solo"] and o.type == "MESH" and not any(fnmatch.fnmatch(o.name, h) for h in f["solo"]): o.hide_render = True
        for k in f["spie"]:
            if not any(lampada_(o.name, k) for o in spie): sys.exit("ERRORE %s: manca la spia %s" % (nome, k))
        for o in spie: o.data.materials[0] = accesa if f["lampade"] or any(lampada_(o.name, k) for k in f["spie"]) else spenta
        W, H = f["size"]
        scn.render.resolution_x, scn.render.resolution_y = W, H
        pts = [k[0] if spostato(k) else k for k in f["points"]]
        mancano = []
        for k in pts:
            try: trova(k)
            except KeyError: mancano.append(k)
        if mancano: sys.exit("ERRORE %s: nel modello mancano %s" % (nome, mancano))
        numerati = [trova(k) for k in pts]
        q = [trova(k) for k in f["mira"]] or numerati
        if f["cam"]:
            loc, look, c.lens = V(f["cam"]), V(f["look"]), f["lens"] or 50
        else:
            n = V(f["normal"]).normalized()
            rx = V((0, 0, 1)).cross(n).normalized() if abs(n.z) < .999 else V((0, -1, 0))
            up = n.cross(rx)
            a, b = [p.dot(rx) for p in q], [p.dot(up) for p in q]
            look = rx * (min(a) + max(a)) / 2 + up * (min(b) + max(b)) / 2 + n * sum(p.dot(n) for p in q) / len(q) + rx * f["shift"][0] + up * f["shift"][1]
            larga = f["larga"] or max(max(a) - min(a) + 2 * f["margin"], (max(b) - min(b) + 2 * f["margin"]) * W / H)
            loc, c.lens = look + n * f["dist"], 36 * f["dist"] / larga
        c.sensor_fit, c.sensor_width = 'HORIZONTAL', 36
        c.type = 'ORTHO' if f["orto"] else 'PERSP'
        if f["orto"]: c.ortho_scale = f["orto"]
        cam.location, cam.rotation_euler = loc, (look - loc).to_track_quat('-Z', 'Y').to_euler()
        if f["alto"]:                                           # assi della camera a mano: z indietro, y verso l'alto chiesto
            from mathutils import Matrix
            z = (loc - look).normalized(); x = V(f["alto"]).cross(z).normalized(); y = z.cross(x)
            cam.rotation_euler = Matrix((x, y, z)).transposed().to_euler()
        lampada.location = loc + V((-.1, .25, .45))
        lampada.rotation_euler = (look - lampada.location).to_track_quat('-Z', 'Y').to_euler()
        d.energy = 14 * 1.35 * f["luce"] * (look - lampada.location).length ** 2
        bg.inputs[1].default_value = 1.5 * f["luce"]
        if esterno:
            lampada.hide_render = True
            sole.data.energy = 4.0 * f["luce"]
            sole.rotation_euler = (V((0, 0, 0)) - V((.55, .62 if loc.y >= -1 else -.62, 1.0) if loc.z < 15 else (.5, .5, 1.4))).to_track_quat('-Z', 'Y').to_euler()
        bpy.context.view_layer.update()
        px = lambda p: (lambda t: (round(t.x * W, 1), round((1 - t.y) * H, 1)))(world_to_camera_view(scn, cam, p))
        out = dict(size=[W, H], points=[px(p) for p in numerati], aree=[[px(p) for p in vertici(a)] for a in f["aree"]])
        with open(os.path.join(lavoro, nome + ".json"), "w") as h: json.dump(out, h)
        scn.render.filepath = os.path.join(lavoro, nome + ".png")
        bpy.ops.render.render(write_still=True)
        print("FIGURA", nome, "obiettivo %.0f mm" % c.lens, flush=True)


# ================================================================== fuori: numeri e richiami
def inviluppo(p):
    """involucro convesso (catena monotona)"""
    p = sorted(set(map(tuple, p)))
    cr = lambda o, a, b: (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    def meta(q):
        h = []
        for x in q:
            while len(h) > 1 and cr(h[-2], h[-1], x) <= 0: h.pop()
            h.append(x)
        return h[:-1]
    return meta(p) + meta(p[::-1])


def dist_seg(p, a, b):
    vx, vy = b[0] - a[0], b[1] - a[1]
    t = max(0, min(1, ((p[0] - a[0]) * vx + (p[1] - a[1]) * vy) / (vx * vx + vy * vy or 1)))
    return math.hypot(p[0] - a[0] - t * vx, p[1] - a[1] - t * vy)


def incrocia(a, b, c, d):
    s = lambda p, q, r: (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
    return s(a, b, c) * s(a, b, d) < 0 and s(c, d, a) * s(c, d, b) < 0


def disponi(pts, mano, W, H, r, passo):
    """posto di ogni cerchietto: lontano dagli altri comandi, dagli altri cerchietti e dai fili, piu' vicino possibile al suo"""
    n = len(pts)
    cand = []
    for i, (x, y) in enumerate(pts):
        if mano[i]:
            cand.append([(x + mano[i][0], y + mano[i][1])])
            continue
        cand.append([(x + d * math.cos(a), y + d * math.sin(a)) for d in (passo, passo * 1.35, passo * 1.8, passo * 2.4) for a in [k * math.pi / 12 for k in range(24)]
                     if r + 6 < x + d * math.cos(a) < W - r - 6 and r + 6 < y + d * math.sin(a) < H - r - 6])
    pos = [c[0] for c in cand]

    def costo(i, p):
        s = math.hypot(p[0] - pts[i][0], p[1] - pts[i][1]) / passo * 2
        for j in range(n):
            if j == i: continue
            s += 40 * max(0, 1 - math.hypot(p[0] - pts[j][0], p[1] - pts[j][1]) / (r * 2.3)) + 12 * max(0, 1 - dist_seg(pts[j], pts[i], p) / (r * .9))
            s += 80 * max(0, 1 - math.hypot(p[0] - pos[j][0], p[1] - pos[j][1]) / (r * 2.35)) + 25 * max(0, 1 - dist_seg(pos[j], pts[i], p) / (r * 1.3))
            s += 25 * max(0, 1 - dist_seg(p, pts[j], pos[j]) / (r * 1.3)) + (20 if incrocia(pts[i], p, pts[j], pos[j]) else 0)
        return s
    for _ in range(12):
        prima = list(pos)
        for i in range(n): pos[i] = min(cand[i], key=lambda p: costo(i, p))
        if pos == prima: break
    return pos


def carattere(px):
    from PIL import ImageFont
    for n in ("bahnschrift.ttf", "segoeuib.ttf", "DejaVuSans-Bold.ttf"):
        try: return ImageFont.truetype(n, px)
        except OSError: pass
    return ImageFont.load_default(px)


def annota(nome, lavoro, uscita):
    im = segnata(nome, lavoro)
    if isinstance(im, str): return im
    os.makedirs(uscita, exist_ok=True)
    im.save(os.path.join(uscita, nome + ".jpg"), quality=88, optimize=True)


def segnata(nome, lavoro):
    """il rendering coi suoi numeri, oppure la frase dell'errore"""
    from PIL import Image, ImageDraw
    f = FIG[nome]
    with open(os.path.join(lavoro, nome + ".json")) as h: j = json.load(h)
    im = Image.open(os.path.join(lavoro, nome + ".png")).convert("RGBA")
    W, H = im.size
    fondo = Image.new("RGBA", im.size, SAND + (255,))
    im = Image.alpha_composite(fondo, im)
    K = 2                                                       # sovracampionamento dei soli segni
    seg = Image.new("RGBA", (W * K, H * K), (0, 0, 0, 0))
    g = ImageDraw.Draw(seg)
    r = f["r"] or (30 if W > 1300 else max(28, W * .0265))        # cifre di almeno 8 punti: a tutta pagina sopra i 1300 pixel, a meta' pagina sotto
    ft = carattere(int(r * 1.25 * K))

    def cerchio(x, y, t):
        g.ellipse([(x - r) * K, (y - r) * K, (x + r) * K, (y + r) * K], fill=ORANGE + (255,), outline=(255, 255, 255, 255), width=int(3 * K))
        g.text((x * K, y * K), t, font=ft, fill=(255, 255, 255, 255), anchor="mm")

    for i, a in enumerate(j["aree"]):
        q = inviluppo(a)
        dx, dy = f["posto"].get(i + 1, (0, 0))
        cx, cy = (min(p[0] for p in q) + max(p[0] for p in q)) / 2 + dx, (min(p[1] for p in q) + max(p[1] for p in q)) / 2 + dy
        q = [(x * K, y * K) for x, y in q]
        g.polygon(q, fill=ORANGE + (30,))
        g.line(q + q[:2], fill=ORANGE + (255,), width=5 * K, joint="curve")
        cerchio(min(max(cx, r + 6), W - r - 6), min(max(cy, r + 6), H - r - 6), str(i + 1))
    mano = [k[1:] if spostato(k) else {"A:": (r * .7, -r * .7), "B:": (r * .35, r * .35)}.get(str(k)[:2]) for k in f["points"]]
    pts = j["points"]
    fuori = [k for k, (x, y) in zip(f["points"], pts) if not (0 < x < W and 0 < y < H)]
    if fuori: return "%s: fuori dall'inquadratura %s" % (nome, fuori)
    if pts:
        pos = disponi(pts, mano, W, H, r, r * 2.6)
        for (x, y), (u, v) in zip(pts, pos) if not f["bollini"] else ():
            for col, s in (((255, 255, 255, 230), 7), (ORANGE + (255,), 4)):
                g.line([x * K, y * K, u * K, v * K], fill=col, width=s * K)
        for (x, y) in pts if not f["bollini"] else ():
            g.ellipse([(x - 9) * K, (y - 9) * K, (x + 9) * K, (y + 9) * K], fill=(255, 255, 255, 255))
            g.ellipse([(x - 6.5) * K, (y - 6.5) * K, (x + 6.5) * K, (y + 6.5) * K], fill=ORANGE + (255,))
        for i, (u, v) in enumerate(pos): cerchio(u, v, str(f["num"][i] if f["num"] else len(j["aree"]) + i + 1))
    return Image.alpha_composite(im, seg.resize((W, H), Image.LANCZOS)).convert("RGB")


# ================================================================== figure composte: piu' rendering insieme, oppure schermate di DCS coi richiami
GREEN, INK, GREY, WHITE = (0x34, 0x46, 0x3A), (0x24, 0x28, 0x2A), (0x6B, 0x72, 0x6E), (255, 255, 255)
FONT = {"titolo": "bahnschrift.ttf", "testo": "segoeui.ttf", "forte": "segoeuib.ttf", "pannello": "consolab.ttf"}


class Tavola:
    """un foglio color sabbia su cui si posano rendering, schermate, numeri e, se servono, poche parole nella lingua chiesta"""
    def __init__(s, W, H, lavoro, collaudo, lingua, fondo=SAND):
        from PIL import Image
        s.im, s.lavoro, s.collaudo, s.lingua, s.fondo = Image.new("RGB", (W, H), fondo), lavoro, collaudo, lingua, fondo
    def t(s, it, en): return en if s.lingua == "en" else it
    def pezzo(s, nome, taglio=None):
        im = segnata(nome, s.lavoro)
        if isinstance(im, str): sys.exit("ERRORE " + im)
        return s.ritaglia(im, taglio)
    def nudo(s, nome):                                              # il rendering col fondo trasparente, per posarlo su altro
        from PIL import Image
        return Image.open(os.path.join(s.lavoro, nome + ".png")).convert("RGBA")
    def schermata(s, scenario, foto, x0, y0, x1, y1):                # riquadro in pixel di una schermata larga 2560
        from PIL import Image
        return s.ritaglia(Image.open(schermata(s.collaudo, scenario, foto)).convert("RGB"), (x0 / 2560, y0 / 1440, x1 / 2560, y1 / 1440))
    def ritaglia(s, im, taglio):
        if not taglio: return im
        W, H = im.size
        return im.crop((round(taglio[0] * W), round(taglio[1] * H), round(taglio[2] * W), round(taglio[3] * H)))
    def posa(s, im, x, y, w, h, r=12):                              # riempie il riquadro, tagliando ai lati quello che avanza
        from PIL import Image, ImageDraw
        k = max(w / im.width, h / im.height)
        im = im.resize((max(round(im.width * k), w), max(round(im.height * k), h)), Image.LANCZOS)
        dx, dy = (im.width - w) // 2, (im.height - h) // 2
        im = im.crop((dx, dy, dx + w, dy + h))
        m = Image.new("L", (w * 3, h * 3), 0)
        ImageDraw.Draw(m).rounded_rectangle([0, 0, w * 3 - 1, h * 3 - 1], r * 3, fill=255)
        m = m.resize((w, h), Image.LANCZOS)
        if im.mode == "RGBA":
            from PIL import ImageChops
            m = ImageChops.multiply(m, im.getchannel("A"))
        s.im.paste(im.convert("RGB"), (x, y), m)
    def segni(s, f):                                                # disegna a tre volte la misura e rimpicciolisce: bordi lisci
        from PIL import Image, ImageDraw
        W, H = s.im.size
        q = Image.new("RGBA", (W * 3, H * 3), (0, 0, 0, 0))
        f(ImageDraw.Draw(q), 3)
        s.im = Image.alpha_composite(s.im.convert("RGBA"), q.resize((W, H), Image.LANCZOS)).convert("RGB")
    def numeri(s, cose, r=30):
        """cose: (n, x, y) oppure (n, x, y, dx, dy) con la linea che arriva al punto x, y"""
        def f(g, K):
            ft = carattere(int(r * 1.25 * K))
            for c in cose:
                n, x, y = c[:3]
                if len(c) > 3:
                    u, v = x + c[3], y + c[4]
                    for col, w in ((WHITE + (230,), 7), (ORANGE + (255,), 4)): g.line([x * K, y * K, u * K, v * K], fill=col, width=w * K)
                    for col, w in ((WHITE, 9), (ORANGE, 6.5)): g.ellipse([(x - w) * K, (y - w) * K, (x + w) * K, (y + w) * K], fill=col + (255,))
                    x, y = u, v
                g.ellipse([(x - r) * K, (y - r) * K, (x + r) * K, (y + r) * K], fill=ORANGE + (255,), outline=WHITE + (255,), width=3 * K)
                g.text((x * K, y * K), str(n), font=ft, fill=WHITE + (255,), anchor="mm")
        s.segni(f)
    def testo(s, x, y, t, corpo=30, col=INK, font="testo", anchor="ls"):
        from PIL import ImageDraw, ImageFont
        ImageDraw.Draw(s.im).text((x, y), t, font=ImageFont.truetype(FONT[font], corpo), fill=col, anchor=anchor)
    def fascia(s, x, y, w, h, t, corpo=32, col=GREEN, tinta=WHITE, font="titolo"):
        s.segni(lambda g, K: g.rounded_rectangle([x * K, y * K, (x + w) * K, (y + h) * K], 10 * K, fill=col + (255,)))
        s.testo(x + w / 2, y + h / 2 + 1, t, corpo, tinta, font, "mm")
    def scheda(s, x, y, w, h, col=WHITE):
        s.segni(lambda g, K: g.rounded_rectangle([x * K, y * K, (x + w) * K, (y + h) * K], 12 * K, fill=col + (255,), outline=(0xCF, 0xCB, 0xBB, 255), width=2 * K))
    def linea(s, p, col=GREEN, w=4, tratto=None, freccia=False):
        def f(g, K):
            (x0, y0), (x1, y1) = p
            L = math.hypot(x1 - x0, y1 - y0); u, v = (x1 - x0) / L, (y1 - y0) / L
            if tratto:
                a = 0
                while a < L:
                    b = min(a + tratto, L); g.line([(x0 + u * a) * K, (y0 + v * a) * K, (x0 + u * b) * K, (y0 + v * b) * K], fill=col + (255,), width=w * K); a += tratto * 1.7
            else: g.line([x0 * K, y0 * K, x1 * K, y1 * K], fill=col + (255,), width=w * K)
            if freccia: g.polygon([((x1 + u * 22) * K, (y1 + v * 22) * K), ((x1 - v * 13) * K, (y1 + u * 13) * K), ((x1 + v * 13) * K, (y1 - u * 13) * K)], fill=col + (255,))
        s.segni(f)


COMPOSTE = {}                                                       # nome: (funzione, larghezza, altezza, con parole?)
# figure fatte con schermate del collaudo (tools/dcs_test): (scenario, foto). Senza, la figura resta quella di prima
SCHERMATE = {"a5_mirino": [("p_cabina", "02_flir_pos_cabina")], "08_mirino": [("p_cabina", "02_flir_pos_cabina")], "09_schermo": [("s_ripresa", "02_caldo_nero_cabina"), ("p_cabina", "06_mirino_spento_cabina")]}
schermata = lambda collaudo, scenario, foto: os.path.join(collaudo, scenario, "ov10_collaudo_%s_%s.png" % (scenario, foto))


def composta(nome, W, H, parole=False, fondo=SAND):
    def f(fn): COMPOSTE[nome] = (fn, W, H, parole, fondo); return fn
    return f


def componi(nome, collaudo, lavoro, uscita):
    fn, W, H, parole, fondo = COMPOSTE[nome]
    manca = [os.path.basename(f) for f in [schermata(collaudo, *q) for q in SCHERMATE.get(nome, ())] if not os.path.exists(f)]
    if manca:
        print("AVVISO %s: manca %s; resta la figura di prima" % (nome, ", ".join(manca)))
        return 0
    for l in ("it", "en") if parole else ("",):
        s = Tavola(W, H, lavoro, collaudo, l, fondo)
        fn(s)
        s.im.save(os.path.join(uscita, nome + ("_" + l if l else "") + ".jpg"), quality=88, optimize=True)
    return 1


@composta("04_leva_condizione", 1600, 560)
def _(s):
    for i in range(4):
        x = 14 + i * 396
        s.posa(s.pezzo("_cond%d" % (i + 1), (.12, .0, .84, 1)), x, 14, 384, 532)
    s.numeri([(i + 1, 14 + i * 396 + 44, 58) for i in range(4)], 32)


def eliche(s, stati, larga, alta):
    """la pala vista di punta, dall'alto e col muso a destra; la freccia e' il verso della spinta"""
    n = len(stati); L = (larga - 14 - 12 * n) // n + 1
    for i, (pala, verso) in enumerate(stati):
        x = 14 + i * (L + 12)
        s.posa(s.pezzo("_pala_" + pala, (.36, .10, 1, .90)), x, 14, L, alta - 28)
        y = alta - 62
        if verso: s.linea(((x + L / 2 - 70 * verso, y), (x + L / 2 + 50 * verso, y)), ORANGE, 12, None, True)
    s.numeri([(i + 1, 14 + i * (L + 12) + 44, 58) for i in range(n)], 32)


@composta("04_blocchi_passo", 1600, 520)
def _(s): eliche(s, (("piatta", 0), ("piatta", 0), ("inversione", -1), ("tira", 1)), 1600, 520)


@composta("05_blocchi", 1600, 560)
def _(s): eliche(s, (("piatta", 0), ("inversione", -1), ("tira", 1)), 1600, 560)


@composta("04_luci_aoa", 1600, 520)
def _(s):
    for i, n in enumerate(("SLOW", "ON", "FAST")):
        x = 14 + i * 528
        s.posa(s.pezzo("_idx_" + n, (.30, .06, .70, .70)), x, 14, 206, 492)
        s.posa(s.pezzo("_ruotino_" + n, (.20, .02, .80, .98)), x + 216, 14, 300, 492)
    s.numeri([(i + 1, 14 + i * 528 + 40, 54) for i in range(3)], 30)


@composta("04_flap_carrello", 1600, 860)
def _(s):
    for i in range(3):
        x = 14 + i * 528
        s.posa(s.pezzo("_flap%d" % (i + 1)), x, 14, 516, 400)
        s.posa(s.pezzo("_flapind%d" % (i + 1), (.10, .08, .90, .92)), x, 426, 516, 420)
    s.numeri([(i + 1, 14 + i * 528 + 46, 60) for i in range(3)], 32)


@composta("05_strumenti", 1600, 1420, True)
def _(s):
    T = [s.t("BATTERY su ON, motori fermi", "BATTERY ON, engines stopped"), s.t("Il motorino gira, 30%", "Starter turning, 30%"),
         s.t("Il primo motore passa il 50%", "First engine past 50%"), s.t("Tutti e due al minimo, 65%", "Both at idle, 65%")]
    for i in range(4):
        x, y = 14 + (i % 2) * 792, 14 + (i // 2) * 702
        s.fascia(x, y, 780, 58, T[i])
        s.posa(s.pezzo("_avvio%d" % (i + 1)), x, y + 68, 780, 616)
        s.posa(s.pezzo("_volt%d" % (i + 1), (.12, .12, .88, .88)), x + 580, y + 68 + 26, 176, 176, 88)
    s.numeri([(i + 1, 14 + (i % 2) * 792 + 34, 14 + (i // 2) * 702 + 29) for i in range(4)], 25)


@composta("05_luci_notte", 1600, 700)
def _(s):
    s.posa(s.pezzo("_luci"), 14, 14, 884, 672)
    s.posa(s.pezzo("_flir_brt", (0, .2, 1, 1)), 910, 14, 676, 672)


@composta("05_tergicristallo", 1600, 620)
def _(s):
    s.posa(s.pezzo("_tergi1", (.12, .02, .88, .98)), 14, 14, 480, 592)
    s.posa(s.pezzo("_tergi3", (.12, .02, .88, .98)), 506, 14, 480, 592)
    s.posa(s.pezzo("_tergi_comandi"), 998, 14, 588, 592)
    s.numeri([("A", 60, 60), ("B", 552, 60)], 32)


@composta("07_bdhi", 1600, 800)
def _(s):
    from PIL import Image
    s.posa(s.pezzo("_bdhi"), 14, 14, 772, 772)
    s.scheda(800, 14, 786, 772, (0xDC, 0xE4, 0xDA))
    ax, ay, R = 960, 470, 470
    a = s.nudo("_sopra").rotate(30, resample=Image.BICUBIC, expand=True)                  # il rendering ha il muso a destra (090): 30 gradi in senso antiorario fanno 060
    a.thumbnail((330, 330), Image.LANCZOS)
    p = lambda b, r: (ax + r * math.sin(math.radians(b)), ay - r * math.cos(math.radians(b)))
    s.linea((p(0, 0), p(0, 330)), GREY, 4, 16, True)
    s.linea((p(60, 90), p(60, 400)), GREEN, 6, None, True)
    s.linea((p(95, 60), p(95, R)), ORANGE, 6, 20)
    s.im.paste(a.convert("RGB"), (ax - a.width // 2, ay - a.height // 2), a.getchannel("A"))
    s.testo(*p(0, 385), "N", 44, GREY, "titolo", "mm")
    s.testo(p(60, 440)[0] - 10, p(60, 440)[1] - 18, "060°", 44, GREEN, "titolo", "mm")
    x, y = p(95, R)
    s.segni(lambda g, K: (g.regular_polygon((x * K, y * K, 34 * K), 6, fill=WHITE + (255,), outline=GREEN + (255,), width=6 * K), g.ellipse([(x - 8) * K, (y - 8) * K, (x + 8) * K, (y + 8) * K], fill=GREEN + (255,))))
    s.testo(x + 4, y + 66, "TACAN", 38, GREEN, "titolo", "mm")
    s.testo(p(95, 270)[0], p(95, 270)[1] - 40, "095°, 24 NM", 44, ORANGE, "titolo", "mm")


@composta("07_bdhi_casi", 1600, 544)
def _(s):
    for i in range(3): s.posa(s.pezzo("_bdhi%d" % (i + 1)), 14 + i * 528, 14, 516, 516)
    s.numeri([(i + 1, 14 + i * 528 + 46, 60) for i in range(3)], 32)


@composta("08_pannelli", 1600, 1320)
def _(s):
    s.posa(s.pezzo("_gobba_sx"), 14, 14, 1572, 680)
    s.posa(s.pezzo("_gobba_dx"), 14, 706, 1572, 600)


# fotografie per la checklist A5: caselle quadrate in fila, senza numeri; docs/manuale/checklist/disegni.py le ritaglia e scrive i testi
@composta("a5_trim", 1440, 480)
def _(s):
    s.posa(s.nudo("_trim").crop((100, 100, 540, 540)), 0, 0, 480, 480, 0)
    for i, n in enumerate(("0", "20"), 1): s.posa(s.nudo("_flap_dn" + n).crop((80, 80, 560, 560)), 480 * i, 0, 480, 480, 0)


@composta("a5_indicatore", 720, 640)
def _(s):
    for i, n in enumerate(("SLOW", "ON", "FAST")): s.posa(s.nudo("_idx_" + n).crop((214, 62, 420, 611)), 240 * i, 0, 240, 640, 0)


@composta("a5_bdhi", 760, 760)
def _(s):
    s.posa(s.nudo("_bdhi").crop((90, 90, 910, 910)), 0, 0, 760, 760, 0)


@composta("a5_pioggia", 1500, 500)
def _(s):
    s.posa(s.pezzo("_tergi1", (.12, .02, .88, .98)), 0, 0, 420, 500, 0); s.posa(s.pezzo("_tergi3", (.12, .02, .88, .98)), 440, 0, 420, 500, 0)
    s.posa(s.nudo("_tergi_comandi"), 880, 0, 620, 500, 0)


@composta("a5_mirino", 1000, 720)
def _(s):
    x0, y0 = 1165, 397
    s.posa(s.schermata("p_cabina", "02_flir_pos_cabina", x0, y0, x0 + 230, y0 + 165.6), 0, 0, 1000, 720, 0)


@composta("08_mirino", 1000, 860)
def _(s):
    x0, y0, k = 1165, 397, 1000 / 230                                   # la schermata e' larga 2560: qui il mirino, ingrandito
    s.posa(s.schermata("p_cabina", "02_flir_pos_cabina", x0, y0, x0 + 230, y0 + 198), 0, 0, 1000, 860, 0)
    cx, cy, a, b = (1280 - x0) * k, (511.1 - y0) * k, 24.9 * k, 49.9 * k
    s.linea(((cx, cy + 40), (cx + a, cy + 40)), ORANGE, 5); s.linea(((cx, cy - 118), (cx + b, cy - 118)), ORANGE, 5)
    for x, y in ((cx, cy + 40), (cx + a, cy + 40), (cx, cy - 118), (cx + b, cy - 118)): s.linea(((x, y - 12), (x, y + 12)), ORANGE, 5)
    s.testo(cx + a / 2 + 8, cy + 84, "25 mil", 38, (0x9A, 0x48, 0x0C), "titolo", "mm"); s.testo(cx + b / 2 + 22, cy - 150, "50 mil", 38, (0x9A, 0x48, 0x0C), "titolo", "mm")
    s.numeri([(1, cx, cy, -52, 78), (2, cx - a, cy - 12, -10, -92), (3, cx - b, cy - 14, -20, -92)], 32)


@composta("08_levette", 1600, 1130, True)
def _(s):
    X, L = [330, 580, 830, 1080, 1330], 238
    s.fascia(14, 14, 1572, 60, "", 30)
    for x, t in zip(X, ("MSTR ARM", "INTL GUNS", "BOMB ARM", s.t("STAZIONE", "STATION"), s.t("SPARO", "TO FIRE"))): s.testo(x + L / 2, 45, t, 31, WHITE, "titolo", "mm")
    R = [((s.t("Mitragliatrici", "Machine guns"), "M60C"), "arm guns - -".split(), (s.t("grilletto", "trigger"), "Space")),
         ((s.t("Razzi,", "Rockets,"), "SUU-11, SUU-25,", "AIM-9"), "arm - - fire".split(), (s.t("pulsante armi", "weapons button"), "RAlt + Space")),
         ((s.t("Bombe,", "Bombs,"), "CBU-55"), "arm - bomb drop".split(), (s.t("pulsante armi", "weapons button"), "RAlt + Space")),
         ((s.t("Serbatoi", "Tanks"), s.t("e pod", "and pods")), "arm - - drop".split(), (s.t("pulsante armi", "weapons button"), "RAlt + Space"))]
    TG = {"arm": (.12, 0, .88, 1), "guns": (.14, 0, .86, 1), "bomb": (.12, 0, .88, 1), "fire": (0, .14, .665, 1), "drop": (0, .02, .665, .88)}
    for i, (nome, lev, (c, k)) in enumerate(R):
        y = 86 + i * 258
        s.scheda(14, y, 1572, 246)
        for j, n in enumerate(nome): s.testo(36, y + 123 + (j - (len(nome) - 1) / 2) * 44, n, 34, INK, "forte", "lm")
        for x, n in zip(X, lev):
            if n == "-": s.linea(((x + L / 2 - 22, y + 123), (x + L / 2 + 22, y + 123)), (0xB9, 0xB5, 0xA6), 5)
            else: s.posa(s.pezzo("_lev_" + n, TG[n]), x, y + 14, L, 218)
        s.testo(X[4] + L / 2, y + 100, c, 32, INK, "testo", "mm"); s.testo(X[4] + L / 2, y + 150, k, 32, GREEN, "pannello", "mm")


@composta("09_modi", 1600, 330)
def _(s):
    for i in range(5): s.posa(s.pezzo("_modo%d" % (i + 1), (.02, .02, .98, .98)), 14 + i * 316, 14, 306, 302)
    s.numeri([(i + 1, 14 + i * 316 + 36, 278) for i in range(5)], 28)


@composta("09_schermo", 1600, 538)
def _(s):
    # a sinistra lo schermo con l'immagine; a destra GRAY SCALE acceso e sensore in cerca, in una prova senza l'immagine
    s.posa(s.schermata("s_ripresa", "02_caldo_nero_cabina", 1210, 668.5, 1368, 771), 14, 14, 780, 510)
    s.posa(s.schermata("p_cabina", "06_mirino_spento_cabina", 1204, 667, 1373, 777), 806, 14, 780, 510)
    s.numeri([(1, 14 + 392, 118, 66, 34), (2, 14 + 122, 268, 58, 66), (3, 14 + 440, 272, 74, -52), (4, 806 + 448, 250, 72, -46), (5, 806 + 545, 440, 84, -48)], 30)


@composta("04_spie", 1600, 930)
def _(s):
    y = 30
    for i, (n, w, h) in enumerate((("wheels", 500, 230), ("fire", 500, 120), ("tor", 500, 218), ("radar", 240, 240)), 1):
        s.posa(s.nudo("_sp_" + n), 110, y, w, h, 0)
        s.segni(lambda g, K: g.rectangle([108 * K, (y - 2) * K, (111 + w) * K, (y + h + 1) * K], outline=GREEN + (255,), width=4 * K))
        s.linea(((48, y + h // 2), (108, y + h // 2)), ORANGE, 4); s.numeri([(i, 48, y + h // 2)], 27)
        y += h + 21
    X, Y, W, H = 770, 30, 610, 870
    s.posa(s.nudo("_sp_blocco"), X, Y, W, H, 0)
    s.segni(lambda g, K: g.rectangle([(X - 2) * K, (Y - 2) * K, (X + W + 1) * K, (Y + H + 1) * K], outline=GREEN + (255,), width=4 * K))
    with open(os.path.join(s.lavoro, "_sp_blocco.json")) as h: p = dict(zip(RIGHE, json.load(h)["points"]))
    for n, (x, y) in p.items():
        if n[:3] == "AUX": continue
        fuori = X + W if n in ("LOW", "INST", "DOOR") else X
        v = 54 if fuori > X else -54
        s.linea(((fuori, Y + y), (fuori + v, Y + y)), ORANGE, 4); s.numeri([(RIGHE[n], fuori + v, Y + y)], 27)
    a, b, y = X + p["AUX_L"][0] - 42, X + p["AUX_R"][0] + 42, Y + p["AUX_L"][1] + 66
    s.linea(((a, y), (b, y)), ORANGE, 4); s.numeri([(13, (a + b) / 2, y)], 27)


@composta("10_spie_mappa", 1600, 1150)
def _(s):
    s.posa(s.pezzo("_spie_destra"), 14, 14, 1572, 860)
    s.posa(s.pezzo("_spia_wheels"), 14, 886, 780, 250)
    s.posa(s.pezzo("_spia_idraulica"), 806, 886, 780, 250)


def aereo(s, vista, scala, gira=0):
    """un rendering intero ritagliato al vivo, a scala pixel per metro: (immagine, x e y dell'angolo nel foglio originale, metri per pixel)"""
    from PIL import Image
    im = s.nudo(vista); m = FIG[vista]["orto"] / im.width
    q = im.getchannel("A").point(lambda v: 255 if v > 40 else 0).getbbox()
    im = im.crop(q)
    im = im.resize((round(im.width * m * scala), round(im.height * m * scala)), Image.LANCZOS)
    return im.rotate(gira, expand=True) if gira else im


def quota(s, p, q, t, verticale=False):
    s.linea((p, q), GREY, 4)
    for x, y in (p, q): s.linea(((x - 14, y), (x + 14, y)) if verticale else ((x, y - 14), (x, y + 14)), GREY, 4)
    x, y = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
    w = 9 * len(t)
    s.segni(lambda g, K: g.rectangle([(x - w) * K, (y - 22) * K, (x + w) * K, (y + 22) * K], fill=s.fondo + (255,)))
    s.testo(x, y, t, 32, GREY, "titolo", "mm")


@composta("01_anatomia", 1600, 900)
def _(s):
    k = 60
    a, b, c = aereo(s, "_lato", k), aereo(s, "_fronte", k), aereo(s, "_sopra", k, 90)
    xa, ya, xb, yb, xc, yc = 24, 40, 24, 500, 1586 - c.width - 10, 40
    for im, x, y in ((a, xa, ya), (b, xb, yb), (c, xc, yc)): s.im.paste(im.convert("RGB"), (x, y), im.getchannel("A"))
    quota(s, (xa, ya + a.height + 34), (xa + a.width, ya + a.height + 34), "42 ft 3 in"); quota(s, (xb, yb + b.height + 34), (xb + b.width, yb + b.height + 34), "40 ft")
    A = lambda u, v: (xa + u * a.width, ya + v * a.height); B = lambda u, v: (xb + u * b.width, yb + v * b.height); C = lambda u, v: (xc + u * c.width, yc + v * c.height)
    s.numeri([(1, *A(.045, .78), -4, 72), (2, *A(.195, .45), -30, -78), (3, *A(.285, .42), 6, -84), (4, *B(.545, .86), 78, 28), (5, *A(.50, .62), 60, 78),
              (6, *C(.315, .385), -64, -72), (7, *C(.31, .66), -90, 10), (8, *C(.90, .42), 0, 96), (9, *B(.50, .90), -92, 24), (10, *C(.5, .94), 0, -84)], 27)


@composta("11_porte_quando", 1000, 860)
def _(s):
    s.posa(s.pezzo("_porte", (0, 0, 1, .9556)), 0, 0, 1000, 860, 0)
    s.numeri([(1, 180, 377, -84, -40), (2, 872, 368, 80, -40), (3, 198, 680, -84, 40), (4, 843, 676, 84, 40)], 34)


@composta("11_vano", 1600, 560)
def _(s):
    s.posa(s.pezzo("_vano", (.16, .0, .84, 1)), 14, 14, 900, 532)
    s.posa(s.pezzo("_vano_sopra", (.0, .06, 1, .94)), 926, 14, 660, 532)
    k = 660 / 1000; hx, hy, r = 926 + 552 * k, 14 + (355 - 54) * k + (532 - 792 * k) / 2, 300 * k          # il cardine del portellone, dov'e' nel rendering
    s.segni(lambda g, K: g.arc([(hx - r) * K, (hy - r) * K, (hx + r) * K, (hy + r) * K], 160, 210, fill=ORANGE + (255,), width=8 * K))
    a = math.radians(208); x, y = hx + r * math.cos(a), hy + r * math.sin(a)
    s.linea(((x, y), (x - math.sin(a) * 6, y + math.cos(a) * 6)), ORANGE, 8, None, True)
    s.testo(hx - r - 14, hy + 10, "90°", 44, ORANGE, "titolo", "rm")
    s.numeri([(2, hx - 90 * k, hy - 120 * k)], 26)


# ================================================================== immagini vere dentro gli schemi SVG: <image data-vista="lato" ...>
# vista: (pezzo, ritaglio in frazioni o None = ritagliato al vivo, larghezza in pixel)
SAGOME = {"lato": ("_lato", None, 900), "lato_dx": ("_lato_dx", None, 700), "volo": ("_volo", None, 1000), "volo_dx": ("_volo_dx", None, 800), "sopra": ("_sopra", None, 600), "fronte": ("_fronte", None, 1500),
          "pompa": ("_spia_idraulica", (.155, .28, .355, .905), 160), "pressione": ("_spia_idraulica", (.645, .28, .845, .905), 160), **{"modo_" + m: ("_modo_" + m, (.375, .33, .625, .80), 130) for m in "SMPGR"}}


def sagoma(vista, lavoro):
    from PIL import Image
    pezzo, taglio, w = SAGOME[vista]
    im = Image.open(os.path.join(lavoro, pezzo + ".png")).convert("RGBA")
    if taglio: im = im.crop(tuple(round(v * im.size[i % 2]) for i, v in enumerate(taglio)))
    else: im = im.crop(im.getchannel("A").point(lambda v: 255 if v > 40 else 0).getbbox())
    return im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)


def sagome(lavoro, uscita):
    import base64, glob, io
    quante, fatte = 0, {}
    for f in sorted(glob.glob(os.path.join(uscita, "*.svg"))):
        with open(f, encoding="utf-8", newline="") as h: t = h.read()
        def nuova(m):
            v = m.group(2)
            if v not in fatte:
                b = io.BytesIO(); sagoma(v, lavoro).save(b, "WEBP", quality=86, method=6)
                fatte[v] = "data:image/webp;base64," + base64.b64encode(b.getvalue()).decode()
            return m.group(1) + fatte[v] + '"'
        u = re.sub(r'(<image data-vista="(\w+)"[^>]*? href=")[^"]*"', nuova, t)
        if u != t:
            quante += 1
            with open(f, "w", encoding="utf-8", newline="") as h: h.write(u)
    print("sagome rinfrescate in", quante, "schemi")


def main():
    import argparse, glob, subprocess, tempfile
    qui = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    ap = argparse.ArgumentParser(description="Figure del manuale: rendering del modello, schermate di DCS, richiami numerati")
    ap.add_argument("--progetto", default=qui)
    ap.add_argument("--uscita")
    ap.add_argument("--lavoro", default=os.path.join(tempfile.gettempdir(), "ov10_figure_manuale"))
    ap.add_argument("--collaudo", help="cartella con le schermate del collaudo in DCS, una sottocartella per scenario")
    ap.add_argument("--thread", type=int, default=10)
    ap.add_argument("--blender", default=os.environ.get("BLENDER"))
    ap.add_argument("--solo", nargs="*", help="nomi delle figure")
    ap.add_argument("--sagome", action="store_true", help="solo le immagini dentro gli schemi SVG, coi rendering gia' fatti")
    ap.add_argument("--richiami", action="store_true", help="solo i numeri, sui rendering gia' fatti")
    a = ap.parse_args()
    uscita = a.uscita or os.path.join(a.progetto, "docs", "manuale", "img")
    collaudo = a.collaudo or os.path.join(a.progetto, "blender", "renders", "collaudo")
    if a.sagome: return sagome(a.lavoro, uscita)
    nomi = a.solo or list(FIG)
    ignoti = [n for n in nomi if n not in FIG and n not in COMPOSTE]
    if ignoti: sys.exit("figure sconosciute: %s" % ignoti)
    composte = [n for n in nomi if n in COMPOSTE] if a.solo else list(COMPOSTE)
    nomi = [n for n in nomi if n in FIG]
    os.makedirs(a.lavoro, exist_ok=True); os.makedirs(uscita, exist_ok=True)
    if not a.richiami:
        exe = a.blender or (sorted(glob.glob(os.path.join(os.environ.get("ProgramFiles", ""), "Blender Foundation", "Blender*", "blender.exe"))) or ["blender"])[-1]
        for modello in ("cockpit", "exterior"):
            lista = [n for n in nomi if FIG[n]["modello"] == modello]
            if not lista: continue
            cmd = [exe, "-b", "-t", str(a.thread), os.path.join(a.progetto, "blender", "ov10d_%s.blend" % modello), "--python-exit-code", "1", "--python", os.path.abspath(__file__), "--", a.progetto, a.lavoro] + lista
            p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace")
            print("\n".join(l for l in p.stdout.splitlines() if l.startswith(("FIGURA", "ERRORE", "Error", "Traceback", "  File")) or "Error:" in l))
            if p.returncode: sys.exit("Blender si e' fermato, codice %d" % p.returncode)
    errori = [e for e in [annota(n, a.lavoro, a.lavoro if n[0] == "_" else uscita) for n in nomi] if e]
    fatte = sum(componi(n, collaudo, a.lavoro, uscita) for n in composte)
    if not a.solo: sagome(a.lavoro, uscita)
    print(len(nomi) - len(errori) + fatte, "figure in", uscita)
    if errori: sys.exit("ERRORE " + "\nERRORE ".join(errori))


if __name__ == "__main__":
    if "bpy" in sys.modules:
        v = sys.argv[sys.argv.index("--") + 1:]
        in_blender(v[0], v[1], v[2:])
    else:
        main()
