"""
Comandi azionabili: ogni leva, manopola o pulsante con una voce nel contratto (reference/dcs/07_contratto.md, cap. 3) e' un oggetto a se'.
  PIV_<ID> = Empty sul pannello (x destra, y in alto, z verso chi guarda)     SW_<ID> = parte mobile, azione "<arg>_<ID>"     PNT_<arg> = connettore
Il disegno chiama bind(ID) subito dopo aver registrato il pezzo in C.FEAT: la parte fissa resta in Detail_*, quella mobile nasce qui.
Angoli dei selettori letti sulle figure; corse di tiranti e pulsanti e misure dei connettori: STIMA.
"""
import bpy
from math import sin, cos, pi, radians
from mathutils import Vector, Matrix
import build_exterior as bx
import cockpit_dials as CD
C = CF = None
BIND, LIVE, HOLES = {}, [], []                      # indice in FEAT -> comando; contatori veri; finestre aperte nei pannelli rialzati (pixel)
NOTCH = []                                          # intagli nel bordo sinistro dei pannelli rialzati (pixel): x0 e' il bordo del pannello
UP, T2, T3 = -20, {0: 20, 1: -20}, {-1: 20, 0: 0, 1: -20}
SPRING, LAT, KN = {0: 0, 1: -20}, {-1: -20, 0: 0, 1: 20}, {0: -135, 1: 135}
turn = lambda a, n, d=30: {q / (n - 1): a + d * q for q in range(n)}
even = lambda a, n, d: {q / 10: a + d * (n - 1) * q / 10 for q in range(11)}      # come turn, per tanti scatti: chiavi ai decimi, che animate() non arrotonda
ICS_MON = ("INT", "UHF", "VHF1", "HF", "HM", "VHF2", "TCN", "MSL")
# ID: (arg, moto, chiavi, significato).  T = asse 0, L = asse 1 (laterale), R = asse 2 in gradi ORARI, P = lungo la normale in metri
CT = {
    "AIR_START_L": (200, "T", T3, "+1 ON, 0 AUTO, -1 CRANK"), "AIR_START_R": (201, "T", T3, "+1 ON, 0 AUTO, -1 CRANK"),
    "START_L": (202, "T", T3, "+1 START, 0 RUN, -1 ABORT"), "START_R": (203, "T", T3, "+1 START, 0 RUN, -1 ABORT"),
    "INST_PWR": (204, "T", T3, "+1 INV NO.1, 0 OFF, -1 INV NO.2"), "BATTERY": (205, "T", T3, "+1 EMERG, 0 ON, -1 OFF"),
    "GEN_L": (206, "T", T3, "+1 RESET, 0 NORM, -1 TRIP"), "GEN_R": (207, "T", T3, "+1 RESET, 0 NORM, -1 TRIP"),
    "GUARD_AIR_L": (208, "T", {0: 0, 1: -90}, "guardia, 1 aperta"), "GUARD_AIR_R": (209, "T", {0: 0, 1: -90}, "guardia, 1 aperta"),
    "SEAT_ADJ": (211, "T", T3, "+1 su, -1 giu'"), "RUD_TRIM": (215, "L", LAT, "-1 NL, +1 NR"),
    "ALT_ELEV": (216, "T", T3, "+1 ND (in alto), -1 NU"), "ALT_AIL": (217, "L", LAT, "-1 LWD, +1 RWD"),
    "ALT_FLAPS": (218, "T", T3, "+1 UP, 0 HOLD, -1 DOWN"), "YAW_DAMP": (219, "T", T3, "+1 ON, 0 OFF, -1 TEST"),
    "ALT_RUD": (220, "L", LAT, "-1 NL, +1 NR"), "TRIM_SEL": (221, "T", T2, "1 NORM, 0 ALT"),
    "XFER_L": (223, "T", T2, "1 ON"), "XFER_C": (224, "T", T2, "1 ON"), "XFER_R": (225, "T", T2, "1 ON"),
    "FUEL_SOV_L": (226, "T", {0: -20, 1: 20}, "1 SHUT OFF (in basso: STIMA)"), "FUEL_SOV_R": (227, "T", {0: -20, 1: 20}, "1 SHUT OFF (in basso: STIMA)"),
    "GAGE_SEL": (228, "T", {0: -20, .5: 0, 1: 20}, "0 FEED, .5 INT, 1 CTR EXT"), "GAGE_TEST": (229, "T", SPRING, "1 TEST"),
    "TACAN_PWR": (230, "T", T2, "1 NORM, 0 ALT"), "GYRO_ERECT": (231, "T", SPRING, "1 premuto"), "LTS_TEST": (232, "T", T3, "+1 WARN LTS, -1 FIRE DET"),
    "COMP_SET": (343, "P", {0: 0, 1: -.0022}, "PUSH TO SET"), "RALT_KNOB": (344, "R", KN, "0 OFF .. 1"), "BARO": (298, "R", {0: 0, 1: 360}, "regolazione barometrica, senza fine"),
    "G_RESET": (300, "P", {0: 0, 1: -.0020}, "azzeramento accelerometro"),
    "MASTER_ARM": (233, "T", T2, "1 ON"), "LASER_ENABLE": (234, "T", T2, "1 ON"), "FLIR_CMD": (235, "T", T3, "+1 NARROW, 0 WIDE, -1 OPERATOR"),
    "GUNS_L": (236, "T", T2, "1 READY"), "GUNS_R": (237, "T", T2, "1 READY"), "BOMB_ARM": (238, "T", T3, "+1 NOSE & TAIL, 0 SAFE, -1 TAIL"),
    "STA_LW": (239, "T", T3, "+1 FIRE, 0 SAFE, -1 DROP"), **{"STA_%d" % i: (239 + i, "T", T3, "+1 FIRE, 0 SAFE, -1 DROP") for i in range(1, 6)}, "STA_RW": (245, "T", T3, "+1 FIRE, 0 SAFE, -1 DROP"),
    "EMER_REL": (246, "P", {0: 0, 1: -.0040}, "STORES EMER REL, 1 premuto"),
    "EXT_MASTER": (214, "T", T3, "+1 EXT LTS & LDG LTS, 0 EXT LTS, -1 OFF"), "ANTI_COLL": (252, "T", T2, "1 ON"), "FORM": (253, "T", T3, "+1 BRT, 0 OFF, -1 DIM"),
    "WING_TAIL": (254, "T", T3, "+1 BRT, 0 OFF, -1 DIM"), "CONSOLES": (255, "R", KN, "0 OFF .. 1 BRT"), "INSTRUMENTS": (256, "R", KN, "0 OFF .. 1 BRT"),
    "FLT_INSTR": (257, "R", KN, "0 OFF .. 1 BRT"), "FLOOD": (258, "T", T3, "+1 BRT, 0 OFF, -1 DIM"), "HIGH_INT": (259, "T", T2, "1 ON"), "STBY_COMP": (260, "T", T2, "1 ON"),
    "INDEXER": (261, "T", T2, "1 MDM, 0 DIM"), "R_CONSOLES": (338, "R", KN, "posto dietro, 0 DIM .. 1 BRT"), "R_INSTR": (339, "R", KN, "posto dietro, 0 DIM .. 1 BRT"), "R_LTS_TEST": (288, "T", T2, "1 TEST"),
    "SIGHT_DEPR": (355, "R", {0: 0, 1: 1080}, "0..1 = 0..270 mil, tre giri [STIMA]"), "SIGHT_BRT": (356, "R", KN, "0 OFF .. 1"), "SIGHT_FIL": (357, "T", T2, "1 NO.1, 0 NO.2"),
    "CM_PWR": (360, "T", T3, "+1 SALVO FLARE, 0 PWR, -1 OFF"), "CM_CHF": (361, "R", turn(0, 4, 36), "O, S, P, R"), "CM_FLR": (362, "R", turn(0, 8, 36), "O, S, M, O, P, G, O, R"), "CM_JMR": (363, "R", turn(0, 4, 36), "O, S, P, R"),
    "CM_INIT_F": (364, "T", SPRING, "INITIATE FLARE"), "CM_INIT_CJ": (365, "L", LAT, "-1 CHF, +1 JMR"),
    "FLIR_MODE": (270, "R", {q / 5: a for q, a in enumerate((-90, -54, -18, 18, 54, 90))}, "OFF, STBY, MAN TRK, CPTR TRK, POS, FWD"),
    "FLIR_FOV": (271, "T", T2, "1 WIDE, 0 NAR"), "FLIR_POL": (272, "T", T2, "1 WHT HOT"), "FLIR_GRAY": (273, "T", T2, "1 ON"),
    "FLIR_POS_AZ": (274, "R", {0: -200 * 150 / 180, 1: 200 * 150 / 180}, "azimut -200..+200 gradi"), "FLIR_POS_EL": (275, "R", {0: -75, 1: -174}, "elevazione +15..-84 gradi, antioraria come sulla foto"),
    "FLIR_GAIN": (276, "R", KN, "0..1"), "FLIR_LEVEL": (277, "R", KN, "0..1"), "FLIR_RTCL": (278, "R", KN, "0..1"), "FLIR_FOCUS": (279, "R", {q / 4: a for q, a in enumerate((-74, -32, 37, 74, 90))}, "300, 700, 2000, 5000 ft, infinito [8-9]"),
    "LASER_ARM": (280, "T", T2, "1 ARM"), "RANGE_DISP": (281, "R", KN, "0 DIM .. 1 BRT"), "VIDEO_PWR": (282, "T", T2, "1 ON"), "VIDEO_BRT": (283, "R", KN, "0..1"), "VIDEO_CON": (284, "R", KN, "0..1"), "PLT_BRT": (423, "R", KN, "schermo del pilota, 0..1"), "PLT_CTRS": (424, "R", KN, "schermo del pilota, 0..1"),
    "RALT_TEST": (425, "P", {0: 0, 1: -.0015}, "PUSH TO TEST, corsa 1.5 mm [STIMA]"),
    "FLIR_DEPR": (285, "R", {0: 0, 1: 1080}, "0..995 mil, tre giri [STIMA]"), "TRACK_SENS": (286, "R", {q / 9: -130 + 260 * q / 9 for q in range(10)}, "0,4,5,6,7,8,9,10,11,12"), "INV3_CB": (287, "P", {0: 0, 1: .0060}, "1 tirato"),
    "TCN_TENS": (307, "R", {q / 12: 27.7 * q for q in range(13)}, "decine 0..12"), "TCN_UNITS": (308, "R", {0: 0, 1: 360}, "unita', valore = cifra / 10"),
    "TCN_FUNC": (309, "R", {0: -122.5, 1 / 3: -105, 2 / 3: -87, 1: -71}, "OFF, REC, T/R, A/A"), "TCN_VOL": (310, "R", KN, "0..1"),
    "UHF_MHZ10": (316, "R", turn(0, 18, 20), "22..39"), "UHF_MHZ1": (317, "R", {0: 0, 1: 360}, "0..9, valore = cifra / 10"), "UHF_KHZ": (318, "R", turn(0, 20, 18), ".00...95"), "UHF_PRESET": (319, "R", turn(0, 20, 18), "canale 1..20"),
    "UHF_MODE": (321, "R", {0: 68, .5: 93, 1: 121}, "PRESET, MAN, GD XMIT"), "UHF_FUNC": (322, "R", {0: 41, 1 / 3: 74, 2 / 3: 102, 1: 135}, "OFF, T/R, T/R+G, ADF"), "UHF_VOL": (323, "R", KN, "0..1"), "UHF_SQ": (324, "L", {0: -20, 1: 20}, "1 ON"),
    "AM_SEL": (248, "T", T2, "1 NO.1 GEN, 0 NO.2 GEN"), "BLEED_L": (249, "T", {0: -20, 1: 20}, "1 NORM (in basso)"), "BLEED_R": (250, "T", {0: -20, 1: 20}, "1 NORM (in basso)"), "PITOT_HEAT": (251, "T", T2, "1 ON"),
    "TEMP": (262, "P", {0: 0, 1: .030}, "1 fuori, corsa 30 mm [STIMA]"), "RAM_AIR": (263, "P", {0: 0, 1: .030}, "1 fuori"), "CKPT_AIR": (264, "P", {0: 0, 1: .030}, "1 fuori"),
    "WIPER": (265, "T", T3, "+1 ON, 0 OFF, -1 PARK"), "WIPER_FAST": (266, "T", T2, "1 FAST"), "COMP_SLAVE": (289, "T", T2, "1 SLAVED, 0 FREE"),
    # radio e interfono [07_contratto.md, "Aggiunte RADIO"]. Scatti a 30 gradi letti sulle foto 7-4, 7-6, 7-7 e 7-8; passo delle manopole di frequenza e corsa dei pomelli: STIMA
    **{r + i: (a + q, *k) for r, a in (("FM1_", 500), ("RFM1_", 505)) for q, (i, *k) in enumerate((
        ("MHZ", "R", even(-28, 46, 18), "30..75 MHz"), ("KHZ", "R", even(-38, 20, 18), ".00...95"), ("MODE", "R", turn(-45, 4), "OFF, PTT, RETRAN, HOME"),
        ("SQ", "R", {0: 0, 1: -30}, "0 CARR, 1 DIS"), ("VOL", "R", KN, "0..1")))},
    "FM_CMD": (510, "T", T2, "VHF-FM TAKE CMD"), "RFM_CMD": (511, "T", T2, "FM TAKE CMD dell'osservatore"),
    "FM2_MHZ10": (514, "R", turn(-20, 5, 36), "3..7"), "FM2_MHZ1": (515, "R", {0: -20, 1: 340}, "0..9, valore = cifra / 10"), "FM2_KHZ100": (516, "R", {0: -20, 1: 340}, "decimi, valore = cifra / 10"),
    "FM2_KHZ50": (517, "R", {0: -20, 1: 16}, ".00 / .05"), "FM2_MODE": (518, "R", turn(-45, 4), "OFF, T/R, RETRAN, HOME"), "FM2_SQ": (519, "R", {0: 0, 1: -30}, "0 CARR, 1 DIS"), "FM2_VOL": (520, "R", KN, "0..1"),
    "HF_MHZ": (533, "R", even(0, 28, 360 / 28), "2..29 MHz"), "HF_K100": (534, "R", {0: 0, 1: 360}, "centinaia di kHz, valore = cifra / 10"), "HF_K10": (535, "R", {0: 0, 1: 360}, "decine di kHz"), "HF_K1": (536, "R", {0: 0, 1: 360}, "kHz"),
    "HF_MODE": (537, "R", turn(-60, 6), "OFF, USB, LSB, AM, DATA, CW"), "HF_SENS": (538, "R", KN, "0..1"),
    # le scritte girano con la manopola e si leggono sotto la tacca fissa in alto [foto 7-4]: percio' gira al contrario dell'ordine
    "ICS_XMIT": (544, "R", turn(90, 5, -30), "INT, UHF, VHF n. 1, HF, VHF n. 2"),
    **{"ICS_" + i: (545 + q, "P", {0: 0, 1: .0060}, "1 tirato = si ascolta, corsa 6 mm [STIMA]") for q, i in enumerate(ICS_MON)},
    **{"ICS_%s_V" % i: (553 + q, "R", KN, "volume, 0..1") for q, i in enumerate(ICS_MON)},
    # IFF [07_contratto.md, "Aggiunte IFF"; foto fig. 7-12]: le scritte stanno sul disco che gira sotto l'indice fisso, 45 gradi per scatto. Corsa delle manopole tirate: STIMA
    "IFF_MASTER": (564, "R", turn(0, 5, 45), "OFF, STBY, LOW, NORM, EMER"), "IFF_MASTER_P": (565, "P", {0: 0, 1: .0040}, "MASTER tirata (serve per EMER)"),
    "IFF_CODE": (566, "R", turn(0, 4, -45), "ZERO, B, A, HOLD"), "IFF_CODE_P": (567, "P", {0: 0, 1: .0040}, "CODE tirata (serve per ZERO)"),
    "IFF_AUDIO": (568, "T", T3, "+1 AUDIO, 0 OUT, -1 LIGHT"), **{"IFF_" + i: (569 + q, "T", T3, "+1 TEST, 0 ON, -1 OUT") for q, i in enumerate(("M1", "M2", "M3", "MC"))},
    "IFF_RAD": (573, "T", T3, "+1 RAD TEST, 0 OUT, -1 MON"), "IFF_IDENT": (574, "T", T3, "+1 IDENT, 0 OUT, -1 MIC"), "IFF_M4": (575, "T", T2, "MODE 4: 1 ON, 0 OUT"),
    "IFF_ANT": (586, "T", T3, "+1 TOP, 0 BOTH, -1 BOTTOM"), "IFF_EMER_G": (587, "T", {0: 0, 1: -90}, "guardia dell'EMERGENCY IFF, 1 aperta"), "IFF_EMER": (588, "T", T2, "1 ON, 0 NORMAL"),
    "ICS_HOT": (561, "P", {0: 0, 1: .0060}, "HOT MIKE (TALK), 1 tirato"), "ICS_VOL": (562, "R", KN, "0..1"), "ICS_CALL": (563, "P", {0: 0, 1: -.0020}, "CALL, 1 premuto"),
}
COMMANDS = []                                       # (arg, oggetto, connettore) di tutto quel che e' stato costruito


def bind(cid, inner=None, rear=False):
    BIND[len(C.FEAT) - 1] = dict(id=cid, inner=inner, rear=rear)


def empty(name, M, parent=None):
    e = bpy.data.objects.new(name, None)
    e.empty_display_type, e.empty_display_size = 'CUBE', 1.0
    bpy.context.scene.collection.objects.link(e)
    if parent:
        e.parent = parent
        e.matrix_parent_inverse = Matrix.Identity(4)
    e.matrix_basis = M
    return e


def connector(arg, parent, at, scale, suffix="", world=False):
    """at: centro in coordinate locali della parte mobile, o del mondo con world=True (oggetti senza rotazione propria ne' padre)"""
    assert min(scale) > 0, f"PNT_{arg}: scatola rovesciata {scale}"          # a specchio il clic non prende
    M = Matrix.Translation(Vector(at)) @ Matrix.Diagonal((*scale, 1.0))
    if world:
        M = Matrix.Translation(-parent.location) @ M
    c = empty("PNT_%d%s" % (arg, suffix), M, parent)
    C.SCREEN_POINTS.append(c)
    COMMANDS.append((arg, parent.name, c.name))
    return c


def animate(o, cid):
    arg, mode, keys, txt = CT[cid]
    if mode == "P":
        C.animate_loc(o, arg, cid, keys, 2)
    elif mode == "R":
        bx.animate(o, arg, cid, C.spread({a: -d for a, d in keys.items()}), axis=2)
    else:
        bx.animate(o, arg, cid, keys, axis=0 if mode == "T" else 1)
    C.note(arg, cid, min(keys), max(keys), txt)
    return arg


# ------------------------------------------------------------------ pezzi: parte fissa e parte mobile
def nut(acc, c, rb):
    acc.revolve(c, [(0, 0.0), (rb, 0.0), (rb, 0.0020), (rb * 0.70, 0.0020), (rb * 0.66, 0.0042), (0, 0.0042)], "metal", n=20)


def lever(a, rb, tip="std", M=None):
    """levetta con la base in z = 0; tip "ball" = pomello bianco tondo [fig. 1-11, 1-14], "paddle" = paletta"""
    z = (0, 0)
    if tip == "ball":
        a.revolve(z, [(0, 0.0), (rb * 0.32, 0.0), (rb * 0.40, 0.0120), (0, 0.0122)], "metal", n=14, M=M)
        r = rb * 0.86
        a.revolve(z, [(0, 0.0110)] + [(r * sin(radians(t)), 0.0110 + r - r * cos(radians(t))) for t in range(25, 180, 22)] + [(0, 0.0110 + 2 * r)], "white", n=18, M=M)
    elif tip == "paddle":
        a.revolve(z, [(0, 0.0), (rb * 0.32, 0.0), (rb * 0.40, 0.0100), (0, 0.0102)], "metal", n=14, M=M)
        w = rb * 1.05
        for u0, u1, d0, d1 in ((-w, w, .0095, .0170),):
            pts = [(r, u, d) for d in (d0, d1) for r, u in ((-w * .45, u0), (w * .45, u0), (w * .45, u1), (-w * .45, u1))]
            a.add(pts, [(3, 2, 1, 0), (4, 5, 6, 7)] + [(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)], "white", M=M)
    elif tip == "short":                            # sotto una protezione bassa
        a.revolve(z, [(0, 0.0), (rb * 0.32, 0.0), (rb * 0.40, 0.0072), (rb * 0.58, 0.0098), (rb * 0.58, 0.0118), (rb * 0.34, 0.0134), (0, 0.0137)], "metal", n=16, M=M)
    else:
        a.revolve(z, [(0, 0.0), (rb * 0.32, 0.0), (rb * 0.40, 0.0095), (rb * 0.62, 0.0130), (rb * 0.62, 0.0155), (rb * 0.36, 0.0180), (0, 0.0184)], "metal", n=16, M=M)


GUARD_PX = (3712, 8192 + 1700, 156, 340)            # scritta AIR START della guardia, nel secondo atlante


def paint_guard(img):
    import panel_paint as pp
    x, y, w, h = GUARD_PX
    pp.rect(img, x, y, x + w, y + h, (0.62, 0.07, 0.05), clean=True)
    pp.rect(img, x + 46, y + 22, x + 110, y + h - 22, (0.62, 0.07, 0.05), border=4, bcolor=pp.WHITE, clean=True)
    for i, ch in enumerate("AIR START"):
        pp.text(img, x + 78, y + h - 48 - i * 31, ch, 3.6)


GUARD_W = 0.0068                                    # mezza larghezza [fig. 1-11: 95 pixel su 1050 di pannello]


def guard(a, art=True):
    """protezione rossa incernierata in alto, bassa e a dorso tondo: gobba vicino alla cerniera e faccia che scende verso il bordo libero, aperta sotto
    [foto fig. 1-11, disegno fig. 1-3]. Lunga 34 mm, alta 19 sul pannello [STIMA], quanto basta alla levetta corta. art = con la scritta AIR START"""
    x, y, pw, ph = GUARD_PX
    w, e, th = GUARD_W, .0014, .0009
    pr = [(.0018, -.0045), (.0018, .0035), (.0010, .0070), (-.0010, .0104), (-.0040, .0128), (-.0078, .0139), (-.0120, .0138), (-.0200, .0127), (-.0280, .0115), (-.0312, .0104), (-.0334, .0080), (-.0342, .0050), (-.0342, -.0045)]
    n = len(pr)

    def inset(t):                                   # profilo rientrato di t, coi due capi alla stessa quota
        out = []
        for i, (u, d) in enumerate(pr):
            (u0, d0), (u1, d1) = pr[max(i - 1, 0)], pr[min(i + 1, n - 1)]
            m = ((u1 - u0) ** 2 + (d1 - d0) ** 2) ** .5
            out.append((u - (d1 - d0) / m * t, d + (u1 - u0) / m * t if 0 < i < n - 1 else d))
        return out
    rows = [(-w, inset(e)), (-w + e * .3, inset(e * .3)), (-w + e, pr), (w - e, pr), (w - e * .3, inset(e * .3)), (w, inset(e))]
    for (r0, p0), (r1, p1) in zip(rows, rows[1:]):
        for i in range(n - 1):                      # la scritta va dalla gobba al bordo libero
            q = [(r0, *p0[i]), (r0, *p0[i + 1]), (r1, *p1[i + 1]), (r1, *p1[i])]
            lab = art and 5 <= i <= 10
            v = lambda u: min(max((u + .0342) / (.0342 - .0078), 0), 1)
            a.add(q, [(0, 1, 2, 3)], [(x + pw * (r + w) / (2 * w), y + ph * v(u)) for r, u, d in q] if lab else "red")
    a.add([(-w, *p) for p in rows[0][1]] + [(w, *p) for p in rows[0][1]], [tuple(reversed(range(n))), tuple(range(n, 2 * n))], "red")
    q = inset(e + th)                               # interno, si vede a protezione aperta
    v = [(r, u, d) for r in (-w + th, w - th) for u, d in q]
    a.add(v, [tuple(range(n)), tuple(reversed(range(n, 2 * n)))] + [(i + 1, i, n + i, n + i + 1) for i in range(n - 1)], "red")
    for i in (0, n - 1):                            # bordo aperto, cosi' dentro e fuori sono un solido solo
        a.add([(r, *p[i]) for r, p in rows] + [(w - th, *q[i]), (-w + th, *q[i])], [tuple(range(8))], "red")
    for s_ in (-1, 1):
        a.add([(s_ * w, *rows[0][1][0]), (s_ * w, *rows[0][1][-1]), (s_ * (w - th), *q[-1]), (s_ * (w - th), *q[0])], [(0, 1, 2, 3)], "red")
    a.revolve((0, 0), [(0, -w * 1.32), (.0010, -w * 1.32), (.0010, w * 1.32), (0, w * 1.32)], "metal", n=12, M=Matrix.Rotation(radians(90), 4, 'Y'))


def decal(a, f, k, r, d, n=28):
    """dischetto con il disegno che nell'atlante sta sotto il pezzo"""
    q = [(r * cos(2 * pi * i / n), r * sin(2 * pi * i / n)) for i in range(n)]
    a.add([(x, y, d) for x, y in q], [tuple(range(n))], [(f[1] + x * k, f[2] + y * k) for x, y in q])


def bar(a, r, T, w, col, z0, z1, mark=True):
    """manopola a barra: mozzo tondo, barra lunga 2 T e larga 2 w (frazioni di r), riga sulla meta' che indica"""
    h, T, w = r * max(w * 1.25, .55), r * T, r * w
    a.revolve((0, 0), [(0, z0), (h, z0), (h, z0 + .0040), (h * .92, z0 + .0050), (0, z0 + .0050)], col, n=32)
    q = [(-w, -T), (w, -T), (w, T * .72), (w * .60, T), (-w * .60, T), (-w, T * .72)]
    e = .0008
    pts = [(x, y, z0 + .0010) for x, y in q] + [(x, y, z1 - e) for x, y in q] + [(x - e if x > 0 else x + e, y - e if y > 0 else y + e, z1) for x, y in q]
    a.add(pts, [(5, 4, 3, 2, 1, 0), tuple(range(12, 18))] + [(j * 6 + i, j * 6 + (i + 1) % 6, j * 6 + 6 + (i + 1) % 6, j * 6 + 6 + i) for j in (0, 1) for i in range(6)], col)
    if mark:
        a.box(-r * .05, r * .05, T * .12, T - e * 1.2, z1, z1 + .0002, "black" if col == "ivory" else "white")


def block(a, T, w, z0, z1, rot=0.0, col="knob"):
    """impugnatura a blocco: rettangolo coi capi appena arcuati e gli spigoli smussati [foto fig. 7-4 e 7-12]. T, w = mezza lunghezza e mezza larghezza in metri"""
    q = [(w, -T * .93), (w, T * .93), (w * .5, T * .985), (0, T), (-w * .5, T * .985), (-w, T * .93), (-w, -T * .93), (-w * .5, -T * .985), (0, -T), (w * .5, -T * .985)]
    n, e, M = len(q), .0009, Matrix.Rotation(radians(-rot), 4, 'Z')
    pts = [(x, y, z0) for x, y in q] + [(x, y, z1 - e) for x, y in q] + [(x * (1 - e / w), y * (1 - e / T), z1) for x, y in q]
    a.add(pts, [tuple(reversed(range(n))), tuple(range(2 * n, 3 * n))] + [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in (0, 1) for i in range(n)], col, M=M)


def static(acc, c, f, k):
    """parte fissa; rende la quota del perno"""
    t = f[0]
    if t == "bar":
        if f[4]:
            r = f[3] / k
            acc.revolve(c, [(0, 0.0), (r, 0.0), (r, 0.0022), (r * 0.94, 0.0030), (0, 0.0030)], f[4], n=40)
        return 0.0030 if f[4] else 0.0
    if t == "dial" and len(f) > 8 and f[8]:         # manopola che si tira: sotto il disco sollevato non si deve vedere il suo disegno
        r = f[3] / k
        acc.revolve(c, [(0, 0.0), (r, 0.0), (r, .0003), (0, .0003)], "black", n=48)
        return 0.0
    if t == "tognut":                               # dado esagonale del pulsante CALL
        r = f[3] / k
        acc.revolve(c, [(0, 0.0), (r * 1.3, 0.0), (r * 1.3, .0026), (r * .85, .0026), (r * .85, .0048), (0, .0048)], "metal", n=6)
        return 0.0
    if t == "tog":
        nut(acc, c, f[4]); return 0.0020
    if t == "sw":
        rb = min(max(f[4] / k, 0.0042), 0.0062)
        nut(acc, c, rb); return 0.0020
    if t == "cross":                                # borchia tonda chiara con quattro feritoie [fig. 1-14]
        acc.revolve(c, [(0, 0.0), (0.0080, 0.0), (0.0080, 0.0010), (0.0073, 0.0018), (0, 0.0018)], "white", n=36)      # 15 % della larghezza del pannello
        for w, h in ((.0068, .0021), (.0021, .0068)):
            acc.box(c[0] - w, c[0] + w, c[1] - h, c[1] + h, 0.0017, 0.0020, "black")
        acc.revolve(c, [(0, 0.0018), (0.0030, 0.0018), (0.0025, 0.0040), (0, 0.0040)], "metal", n=18)
        return 0.0020
    if t == "selector":
        if len(f) < 6 or f[5] == "ivory":
            r = f[3] / k
            acc.revolve(c, [(0, 0.0), (r, 0.0), (r, 0.0022), (r * 0.90, 0.0034), (r * 0.55, 0.0040), (0, 0.0040)], "ivory", n=40)
        return 0.0
    if t == "pull":                                 # boccola
        acc.revolve(c, [(0, 0.0), (0.0072, 0.0), (0.0072, 0.0016), (0.0058, 0.0024), (0, 0.0024)], "metal", n=6)
        return 0.0024
    if t == "breaker":
        r = f[3] / k
        acc.revolve(c, [(0, 0.0), (r, 0.0), (r, 0.0024), (r * .82, 0.0030), (0, 0.0030)], "metal", n=6)
        return 0.0030
    if t == "button":
        r = f[3] / k
        # bicchiere a righe gialle e nere che ripara il pulsante [foto fig. 8-1 D]; colori STIMA
        acc.revolve(c, [(r * .80, 0.0), (r * .92, 0.0), (r, 0.0150), (r * .97, 0.0165), (r * .86, 0.0165), (r * .76, 0.0040), (r * .76, 0.0)], "yellow", n=40, closed=True)
        n = 20
        for i in range(n):                          # righe oblique sul bordo e sull'imboccatura
            q = []
            for rr, d, o in ((.985, .0160, .0), (.970, .0169, .02), (.860, .0169, .10), (.800, .0090, .17)):
                q += [(c[0] + r * rr * cos(2 * pi * (i + o * 2 + e) / n), c[1] + r * rr * sin(2 * pi * (i + o * 2 + e) / n), d + .0002) for e in (0, .5)]
            acc.add(q, [(2 * j, 2 * j + 1, 2 * j + 3, 2 * j + 2) for j in range(3)], "black")
        acc.revolve(c, [(0, 0.0), (r * .77, 0.0), (r * .77, 0.0025), (0, 0.0025)], "black", n=32)
        acc.revolve(c, [(r * .54, 0.0020), (r * .64, 0.0020), (r * .64, 0.0070), (r * .60, 0.0080), (r * .54, 0.0080)], "metal", n=32, closed=True)
    if t == "guard":                                # cerniera: piastrina e due nodi fissi ai lati della protezione
        w = GUARD_W
        acc.box(c[0] - w * 1.32, c[0] + w * 1.32, c[1] + .0012, c[1] + .0062, 0.0, .0022, "black", chamfer=.0005)
        for s_ in (-1, 1):
            acc.box(c[0] + s_ * w * 1.18 - .0010, c[0] + s_ * w * 1.18 + .0010, c[1] - .0016, c[1] + .0045, 0.0, .0066, "metal", chamfer=.0004)
        return 0.0050
    return 0.0


def moving(a, f, k):
    """parte mobile attorno all'origine, all'angolo 0; rende (centro, scala) del connettore"""
    t, z = f[0], (0, 0)
    if t in ("tog", "sw"):
        rb = f[4] if t == "tog" else min(max(f[4] / k, 0.0042), 0.0062)
        lever(a, rb, f[5] if len(f) > 5 and t == "tog" else "std")
        return ((0, 0, 0.0095), (0.0055, 0.0055, 0.0135)) if rb > 0.0041 else ((0, 0, 0.0095), (0.0038, 0.0038, 0.0100))
    if t == "cross":
        lever(a, 0.0050, "ball"); return (0, 0, 0.0150), (0.0060, 0.0060, 0.0042)
    if t == "guard":
        guard(a, f[3] == "AIR START"); return (0, -0.0163, 0.0045), (0.0070, 0.0180, 0.0095)
    r = f[3] / k
    if t == "scallop":
        n, pts = 72, []
        for d, s in ((0.0008, 1.0), (0.0085, 0.97), (0.0098, 0.90)):
            pts += [(r * s * (0.945 + 0.055 * cos(12 * 2 * pi * i / n)) * cos(2 * pi * i / n), r * s * (0.945 + 0.055 * cos(12 * 2 * pi * i / n)) * sin(2 * pi * i / n), d) for i in range(n)]
        a.add(pts, [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in (0, 1) for i in range(n)] + [tuple(range(2 * n, 3 * n))], "ivory")
        a.revolve(z, [(0, 0.0098), (r * 0.30, 0.0098), (r * 0.30, 0.0104), (0, 0.0104)], "gray", n=16)
        if len(f) > 4:                              # indice nero
            a.box(-r * .05, r * .05, r * .42, r * .86, 0.0098, 0.0101, "black")
        return (0, 0, 0.0050), (r, r, 0.0065)
    if t == "selector":
        a.revolve(z, [(0, 0.0036), (r * 0.52, 0.0036), (r * 0.50, 0.0085), (r * 0.36, 0.0105), (0, 0.0108)], "knob", n=28)
        w, z0, z1 = r * 0.13, 0.0075, 0.0145
        pts = [(-w, -r * 1.45, z0), (w, -r * 1.45, z0), (w, r * 0.45, z0), (0, r * 0.80, z0), (-w, r * 0.45, z0),
               (-w * 0.8, -r * 1.42, z1), (w * 0.8, -r * 1.42, z1), (w * 0.8, r * 0.42, z1), (0, r * 0.72, z1), (-w * 0.8, r * 0.42, z1)]
        a.add(pts, [(4, 3, 2, 1, 0), (5, 6, 7, 8, 9)] + [(i, (i + 1) % 5, 5 + (i + 1) % 5, 5 + i) for i in range(5)], "ivory")
        q = min(r * .95, 0.014)
        return (0, 0, 0.0100), (q, q, 0.0050)
    if t == "skirt":                                # corona esterna zigrinata sotto un selettore
        n, pts = 48, []
        for d, s in ((0.0, 1.0), (0.0048, 0.97), (0.0056, 0.90)):
            pts += [(r * s * (1.0 if i % 3 else 0.94) * cos(2 * pi * i / n), r * s * (1.0 if i % 3 else 0.94) * sin(2 * pi * i / n), d) for i in range(n)]
        q = f[4] / f[3]                             # corona: dentro si vede la finestra delle cifre
        pts += [(r * q * cos(2 * pi * i / n), r * q * sin(2 * pi * i / n), d) for d in (0.0036, 0.0) for i in range(n)]
        a.add(pts, [(j * n + i, j * n + (i + 1) % n, (j + 1) % 5 * n + (i + 1) % n, (j + 1) % 5 * n + i) for j in range(5) for i in range(n)], "knob")
        return (0, 0, 0.0018), (r, r, 0.0016)
    if t == "bar":                                  # f = (.., r, base, colore, mezza lunghezza, mezza larghezza, altezza)
        z1 = f[8] if len(f) > 8 else .0115
        bar(a, r, f[6], f[7], f[5], 0.0, z1)
        q = r * max(f[6] * .85, .8)
        return (0, 0, z1 / 2 + .0003), (q, q, z1 / 2 + .0003)
    if t == "dial":                                 # disco con le scritte che gira insieme al blocco: f = (.., r, mezza lunghezza, mezza larghezza, altezza, mozzo, si tira, angolo del blocco)
        T_, w_, z1, hub, pull, rot = f[4:10]
        a.revolve(z, [(0, 0.0004), (r, 0.0004), (r, 0.0018), (r * .985, 0.0023), (0, 0.0023)], "black", n=56)
        decal(a, f, k, r * .985, 0.0024, n=56)
        if pull:
            a.revolve(z, [(0, -0.0075), (r * .40, -0.0075), (r * .40, 0.0006), (0, 0.0006)], "metal", n=20)
        if hub:
            a.revolve(z, [(0, .0022), (r * hub, .0022), (r * hub, .0062), (r * hub * .94, .0070), (0, .0070)], "knob", n=36)
        block(a, r * T_, r * w_, .0022, z1, rot)
        return (0, 0, z1 / 2 + .0010), (r * .65, r * .65, z1 / 2)
    if t == "fluted":                               # VOL dell'AN/ARC-131: faccia chiara, fianchi a righe chiare e scure, un puntino al centro [foto fig. 7-7]
        H = f[4]
        a.revolve(z, [(0, 0.0), (r * .90, 0.0), (r * .90, H - .0010), (0, H - .0010)], "black", n=36)
        for i in range(12):
            q = [(rr * cos(radians(30 * i + d)), rr * sin(radians(30 * i + d)), h) for h in (.0005, H - .0010) for rr, d in ((r * .86, -9), (r * .985, -8), (r, 0), (r * .985, 8), (r * .86, 9))]
            a.add(q, [(4, 3, 2, 1, 0), (5, 6, 7, 8, 9)] + [(j, (j + 1) % 5, 5 + (j + 1) % 5, 5 + j) for j in range(5)], "ivory")
        a.revolve(z, [(0, H - .0014), (r, H - .0014), (r, H - .0005), (r * .94, H), (0, H)], "ivory", n=36)
        a.revolve(z, [(0, H), (r * .07, H), (r * .07, H + .0002), (0, H + .0002)], "black", n=10)
        return (0, 0, H / 2), (r, r, H / 2 + .0010)
    if t == "pullknob":                             # pomello su un'asta che esce [7-4]
        a.revolve(z, [(0, -0.0075), (r * .45, -0.0075), (r * .45, 0.0010), (0, 0.0010)], "metal", n=16)
        a.revolve(z, [(0, 0.0004), (r * .97, 0.0004), (r, 0.0014), (r, 0.0092), (r * .90, 0.0102), (0, 0.0104)], f[4], n=28)
        if f[5]:
            a.box(-r * .08, r * .08, r * .28, r * .88, 0.0101, 0.0106, "white")
        return (0, 0, 0.0055), (r, r, 0.0060)
    if t == "tognut":
        a.revolve(z, [(0, .0030), (r * .62, .0030), (r * .62, .0072), (r * .5, .0080), (0, .0082)], "gray", n=20)
        return (0, 0, 0.0050), (r * 1.1, r * 1.1, 0.0050)
    if t == "small":
        a.revolve(z, [(0, 0.0), (r, 0.0), (r, 0.0080), (r * 0.85, 0.0092), (0, 0.0094)], f[4], n=24)
        a.box(-r * .07, r * .07, r * .30, r * .82, 0.0092, 0.0095, "white" if f[4] in ("knob", *f[5:]) else "black")       # tacca per vedere la rotazione [STIMA]
        return (0, 0, 0.0050), (r, r, 0.0070)
    if t == "dome":
        a.revolve(z, [(0, 0.0), (r, 0.0), (r, r * .9), (r * .8, r * 1.35), (r * .4, r * 1.6), (0, r * 1.65)], f[4] if len(f) > 4 else "gray", n=18)
        a.box(-r * .07, r * .07, r * .55, r * .80, r * 1.30, r * 1.53, "white")
        return (0, 0, r * .9), (r, r, r * .9)
    if t == "knob":
        C.knob3d(a, z, r, f[4] if len(f) > 4 else "knob", skirt=False)
        return (0, 0, 0.0060), (r, r, 0.0080)
    if t == "pull":                                 # manopola chiara grande su un'asta che esce
        a.revolve(z, [(0, -0.034), (0.0034, -0.034), (0.0034, 0.004), (0, 0.004)], "metal", n=14)
        a.revolve(z, [(0, 0.0030), (r * .86, 0.0030), (r, 0.0044), (r, 0.0120), (r * .90, 0.0136), (0, 0.0140)], "white", n=32)
        decal(a, f, k, r * .80, 0.0142)
        return (0, 0, 0.0085), (r, r, 0.0070)
    if t == "breaker":
        a.revolve(z, [(0, -0.008), (r * .60, -0.008), (r * .60, 0.0040), (r * .50, 0.0046), (0, 0.0046)], "knob", n=20)
        decal(a, f, k, r * .50, 0.0048)
        return (0, 0, 0.0030), (r, r, 0.0050)
    if t == "button":
        a.revolve(z, [(0, 0.0060), (r * 0.52, 0.0060), (r * 0.52, 0.0110)] + [(r * .52 * cos(radians(t_)), 0.0110 + .0035 * sin(radians(t_))) for t_ in (25, 50, 72)] + [(0, 0.0145)], "red", n=32)
        return (0, 0, 0.0100), (r, r, 0.0075)
    if t == "push":                                 # pulsantino di uno strumento
        a.revolve(z, [(0, -0.004), (r, -0.004), (r, 0.0062), (r * .8, 0.0072), (0, 0.0074)], f[4], n=20)
        return (0, 0, 0.0040), (r * 1.1, r * 1.1, 0.0060)
    raise KeyError(t)


KINDS = ("base", "pull", "guard", "cross", "breaker", "skirt", "push", "ringlet", "bar", "dial", "pullknob")


def feature(acc, f, c, k, b):
    """b = legame del pezzo o None. Vero se il pezzo e' stato costruito qui"""
    if b is None and f[0] not in KINDS:
        return False
    if f[0] == "ringlet":                           # ghiera dell'annunciatore della bussola
        r = f[3] / k
        acc.revolve(c, [(r * 1.18, 0.0), (r * 1.18, 0.0024), (r * 1.06, 0.0032), (r * .92, 0.0012), (r * .92, 0.0)], "bezel", n=32, closed=True)
        p, g = CF.place(f[1], f[2], 0.0006)         # indice bianco, arg 409: +1 verso il segno +, a sinistra come sulla foto [7-1]. Corsa di 40 gradi: STIMA
        piv = empty("PIV_COMP_ANN", frame_of(p, g))
        piv.empty_display_size = 0.01
        a = local()
        a.box(-r * .10, r * .10, -r * .15, r * .76, 0.0, 0.0004, "white")
        o = a.build("COMP_ANN")
        o.parent, o.matrix_parent_inverse = piv, Matrix.Identity(4)
        bx.animate(o, 409, "COMP_ANN", {-1: -40, 0: 0, 1: 40}, axis=2)
        C.note(409, "COMP_ANN", -1, 1, "annunciatore della bussola, +1 = verso il +")
        return True
    if f[0] == "base":                              # disco basso sotto una manopola
        r = f[3] / k
        acc.revolve(c, [(0, 0.0), (r, 0.0), (r, 0.0018), (r * .94, 0.0026), (0, 0.0026)], f[4], n=36)
        return True
    d = static(acc, c, f, k)
    if b is None:                                   # solo figura: la parte mobile resta unita al pannello, a riposo
        a = local()
        moving(a, f, k)
        n = len(acc.verts)
        g = acc.reg
        acc.verts += [g["O"] + g["right"] * (p.x + c[0]) + g["up"] * (p.y + c[1]) + g["n"] * (p.z + d + acc.lift) for p in a.verts]
        acc.faces += [tuple(n + i for i in q) for q in a.faces]
        acc.uvs += a.uvs
        return True
    p, g = CF.place(f[1], f[2], d)
    make(b, p, g, lambda a: moving(a, f, k))
    return True


def local():
    return C.Acc(dict(name="", O=Vector((0, 0, 0)), right=Vector((1, 0, 0)), up=Vector((0, 1, 0)), n=Vector((0, 0, 1))))


def frame_of(p, g):
    M = Matrix((g["right"], g["up"], g["n"])).transposed().to_4x4()
    M.translation = p
    return M


SHRINK = {319: 0.78, 321: 0.95, 322: 0.92, 323: 0.90, 356: 0.95, 357: 0.80}


def make(b, p, g, build):
    """perno, parte mobile, animazione e connettore di un comando"""
    cid, suf = b["id"], "R" if b.get("rear") else ""
    tag = cid + ("_R" if suf else "")
    piv = empty("PIV_" + tag, frame_of(p, g))
    piv.empty_display_size = 0.01
    a = local()
    at, sc = build(a)
    par, first = piv, None
    if b.get("inner"):                              # due assi: Empty esterno, leva figlia
        first = cid
        par = empty("SW_" + tag, Matrix.Identity(4), piv)
        par.empty_display_size = 0.01
        animate(par, cid)
        cid = b["inner"]
        tag = cid + ("_R" if suf else "")
    o = a.build("SW_" + tag)
    o.parent, o.matrix_parent_inverse = par, Matrix.Identity(4)
    arg = animate(o, cid)
    q = SHRINK.get(arg, 1.0)                        # scatole strette dove i comandi sono vicini: tools/check_clicks.py
    sc = (sc[0] * q, sc[1] * q, sc[2])
    if first and CT[first][1] == "P":               # una scatola sola: clic = premi o tira, rotella = gira. ICS: il numero e' quello del tirare
        connector(arg if first in ("RALT_TEST", "IFF_MASTER_P", "IFF_CODE_P") else CT[first][0], o, at, sc, suf)
    elif first:
        connector(CT[first][0], o, at, sc, suf)
        connector(arg, o, (0, 0, 0.0044), (0.0060, 0.0060, 0.0042), suf)
    else:
        connector(arg, o, at, sc, suf)
    return o


# ------------------------------------------------------------------ contatori con i tamburi veri
def live(x0, y0, x1, y1, items, strip, step, tag, codes=(), wheel=None):
    """finestra (pixel) in un pannello rialzato; items = [(x centro, arg)], step = passo delle cifre in pixel; codes = ID delle rotelle da cliccare;
    wheel = (x0, y0, x1, y1) feritoia accanto alla finestra da cui sporge la corona zigrinata della rotella"""
    HOLES.append((x0, y0, x1, y1))
    if wheel:
        HOLES.append(wheel)
    LIVE.append(dict(box=(x0, y0, x1, y1), items=items, strip=strip, step=step, tag=tag, codes=codes, wheel=wheel))


WHEEL_OUT = .0016                                   # quanto la corona zigrinata sporge dal pannello [STIMA]


def thumbwheel(name, u0, u1, r):
    """corona zigrinata delle rotelle MODE 1 e MODE 3/A, solidale al tamburo: denti, e una lineetta bianca accanto a ogni cifra [foto fig. 7-12]"""
    a, n, pts = local(), 40, []
    for u in (u0, u1):
        for i in range(n):
            for d, q in ((-2.9, r - .0007), (-1.6, r), (1.6, r), (2.9, r - .0007)):
                t = 2 * pi * i / n + radians(d)
                pts.append((u, q * sin(t), q * cos(t)))
    m = 4 * n
    a.add(pts, [tuple(range(m)), tuple(reversed(range(m, 2 * m)))] + [(i, (i + 1) % m, m + (i + 1) % m, m + i) for i in range(m)], "black")
    for i in range(10):
        t, e = 2 * pi * i / 10, .00015
        c_, s_ = cos(t), sin(t)
        q = [(u, v * c_ + h * s_, h * c_ - v * s_) for h in (r - .0004, r + .00012) for u, v in ((u0 + e, -.00022), (u1 - e, -.00022), (u1 - e, .00022), (u0 + e, .00022))]
        a.add(q, [(3, 2, 1, 0), (4, 5, 6, 7)] + [(j, (j + 1) % 4, 4 + (j + 1) % 4, 4 + j) for j in range(4)], "white")
    return a.build(name)


def drums():
    for L in LIVE:
        x0, y0, x1, y1 = L["box"]
        xs = [q[0] for q in L["items"]]
        for i, (x, arg) in enumerate(L["items"]):
            p, g = CF.place(x, (y0 + y1) / 2, -0.0006)
            near = min([abs(x - q) for q in xs if q != x] or [2 * min(x - x0, x1 - x)])
            hw = min(near / 2, x - x0 + 2, x1 - x + 2) / g["k"] - 0.00005
            name = "Drum_%s_%d" % (L["tag"], i)
            piv = empty("PIV_" + name, frame_of(p, g))
            piv.empty_display_size = 0.01
            r, o = drum_local(name, hw, L["step"] / g["k"], L["strip"])
            W = L.get("wheel")
            if W:
                u0, u1 = (W[0] - x) / g["k"] + .0002, (W[2] - x) / g["k"] - .0002
                o = C.join([o, thumbwheel("tw", u0, u1, r + .0006 + WHEEL_OUT)], name)
            o.parent, o.matrix_parent_inverse = piv, Matrix.Identity(4)
            o.location = (0, 0, -r)
            n = CD.CELLS.get(L["strip"], 10)
            top = {10: 10}.get(n, n - 1) if L["strip"] not in "CF" else {"C": 3, "F": 7}[L["strip"]]
            bx.animate(o, arg, name, C.spread({0: 0, 1: 360.0 / max(n, 10) * top}), axis=0)
            C.note(arg, name, 0, 1, "tamburo %d di %s, valore = cifra / %d" % (i + 1, L["tag"], top))
            if L["codes"]:
                q = r + .0006 + WHEEL_OUT if W else r
                connector(arg, o, ((u1 - hw) / 2 if W else 0, 0, 0), ((u1 + hw) / 2 if W else hw, q + 0.0015, q + 0.0015))


def drum_local(name, hw, pitch, strip):
    """tamburo ad asse x attorno all'origine: la cifra 0 guarda verso +z, le cifre maggiori stanno sopra e scendono"""
    import panel_paint as pp
    n = max(CD.CELLS.get(strip, 10), 10)
    r, S = pitch * n / (2 * pi), 6
    sx, sy, cw, ch = CD.strip_cell(strip)
    v, f, uv = [], [], []
    for i in range(n * S):
        d, q = divmod(i, S)
        for kk, t in ((i, q / S), (i + 1, (q + 1) / S)):
            a = 2 * pi * kk / (n * S) - pi / n
            for x, u in ((-hw, 0.0), (hw, 1.0)):
                v.append((x, r * sin(a), r * cos(a)))
                uv.append((sx + 2 + u * (cw - 4), sy + (d + t) * ch))
        f.append((4 * i, 4 * i + 1, 4 * i + 3, 4 * i + 2))
    a_ = local()
    a_.add(v, f, uv)
    for x, s in ((-hw, -1), (hw, 1)):
        a_.add([(x, r * .998 * sin(2 * pi * i / 24), r * .998 * cos(2 * pi * i / 24)) for i in range(24)], [tuple(range(24)) if s < 0 else tuple(reversed(range(24)))], "black")
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(q) for q in a_.verts], [], a_.faces)
    lay = me.uv_layers.new(name="UVMap")
    for lp in me.loops:
        px, py = a_.uvs[lp.vertex_index]
        lay.data[lp.index].uv = (px / pp.SIZE, py / pp.SIZE_Y)
    for p in me.polygons:
        side = len(p.vertices) == 4
        out = p.center.copy() if side else Vector((p.center.x, 0, 0))
        if side:
            out.x = 0
        if p.normal.dot(out) < 0:
            p.flip()
        p.use_smooth = side
    me.materials.append(C.MAT)
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    return r, o
