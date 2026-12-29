"""
Pannelli del posto anteriore ridisegnati sulle figure del NATOPS NAVAIR 01-OV10D-1. Coordinate = pixel della figura.
  avviamento ed elettrico: fig. 1-11 (pag. 1-24)      flap e trim: fig. 1-14 (pag. 1-30)     luci interne ed esterne: fig. 1-15 (pag. 1-36)
  riscaldamento e aria spillata: fig. 1-16 (pag. 1-38)     interruttori a parete: fig. 1-12 foglio 2 (pag. 1-27)     bussola: fig. 7-1 (pag. 7-1)
  radio e ossigeno delle console: VHF-FM 7-6 (AN/ARC-54) e 7-7 (AN/ARC-131), ICS 7-4, HF 7-8, KY-28 7-9, IFF 7-12, ossigeno 1-18
  carburante: fig. 1-3 (pag. 1-6) e testo 1-21, 1-22
Le misure in metri restano [STIMA]: nessuna figura e' quotata.
"""
from math import sin, cos, radians
import panel_paint as pp
import cockpit_controls as K
C = None
WH, BK, INK = pp.WHITE, (0.035, 0.035, 0.037), (0.05, 0.05, 0.05)


def photo(img, a, b, c, e, ph):
    """disegna nel riquadro (a, b)-(c, e) dell'atlante con le coordinate ph = (x0, y0, x1, y1) della figura"""
    import cockpit_front as CF
    sx, sy = (c - a) / (ph[2] - ph[0]), (e - b) / (ph[3] - ph[1])
    return CF.mapper(img, a - ph[0] * sx, e + ph[1] * sy, sx, sy)


def words(d, cap, items):
    for x, y, s in items:
        d.t(x, y, s, cap)


def lights(d, r, pts):
    """luci di bordo del pannello: capsule nere"""
    for x, y in pts:
        d.k("dome", x, y, r, "knob")


def start(img, a, b, c, e):
    d = photo(img, a, b, c, e, (170, 12, 1290, 1160))
    words(d, 34, ((725, 75, "IGNITION &"), (725, 120, "UNFEATHER"), (560, 237, "ON"), (583, 322, "AUTO"), (601, 412, "CRANK"), (1102, 237, "ON"), (1125, 325, "AUTO"), (1143, 414, "CRANK"),
                  (437, 515, "L"), (978, 517, "R"), (458, 566, "START"), (480, 655, "RUN"), (458, 740, "ABORT"), (315, 780, "L"), (315, 823, "START"), (752, 566, "START"), (773, 655, "RUN"),
                  (748, 742, "ABORT"), (672, 782, "R"), (672, 825, "START"), (1075, 574, "INV NO.1"), (1110, 658, "OFF"), (1068, 746, "INV NO.2"), (970, 788, "INST"), (970, 830, "PWR"),
                  (502, 920, "RESET"), (500, 991, "NORM"), (503, 1068, "TRIP"), (430, 1108, "L GEN"), (598, 1108, "R GEN"), (1075, 927, "EMERG"), (1078, 998, "ON"), (1065, 1068, "OFF"), (1105, 1108, "BATTERY")))
    for x, cid, g in ((430, "AIR_START_L", "GUARD_AIR_L"), (972, "AIR_START_R", "GUARD_AIR_R")):
        d.l((x - 78, 485), (x - 78, 118), (x + 85, 118), w=5); d.l((x + 85, 118), (x + 85, 265), w=5); d.l((x - 78, 485), (x + 85, 485), w=5)
        d.f("tog", x, 322, None, .0044, "short"); K.bind(cid)
        d.f("guard", x, 148, "AIR START"); K.bind(g)
    for x, y, cid in ((365, 645, "START_L"), (660, 645, "START_R"), (370, 990, "GEN_L"), (655, 990, "GEN_R"), (975, 990, "BATTERY")):
        d.f("tog", x, y, None, .0050, "ball"); K.bind(cid)
    d.f("tog", 978, 645, None, .0050); K.bind("INST_PWR")
    lights(d, 36, ((740, 425), (505, 812), (1170, 815), (1160, 95)))
    d.k("phil", 305, 105, 30)


def flap_trim(img, a, b, c, e):
    d = photo(img, a, b, c, e, (232, -30, 1190, 1278))
    words(d, 33, ((428, 80, "EXT LTS"), (428, 121, "MASTER"), (427, 180, "EXT LTS &"), (427, 217, "LDG LTS"), (556, 285, "EXT LTS"), (424, 352, "OFF"), (875, 174, "NORM"), (875, 212, "RUD TRIM"),
                  (772, 293, "NL"), (973, 291, "NR"), (717, 410, "ALT ELEV"), (717, 452, "& AIL TRIM"), (714, 500, "ND"), (583, 601, "LWD"), (845, 605, "RWD"), (711, 708, "NU"), (1038, 503, "ALT"), (1038, 544, "FLAPS"),
                  (944, 579, "UP"), (918, 658, "HOLD"), (916, 737, "DOWN"), (354, 650, "UP"), (376, 752, "HOLD"), (360, 853, "T/O"), (376, 968, "DOWN"), (531, 740, "TRIM"), (531, 780, "SELECT"), (531, 818, "NORM"),
                  (524, 985, "ALT"), (1035, 807, "YAW"), (1035, 848, "DAMPER"), (940, 884, "ON"), (926, 964, "OFF"), (914, 1042, "TEST"), (656, 988, "ALT"), (656, 1028, "RUD TRIM"), (562, 1108, "NL"), (750, 1108, "NR"),
                  (305, 1140, "FLAPS")))
    # intaglio nel bordo sinistro dove corre la leva dei flap [foto fig. 1-14 e 1-2]; sotto si vede il piano della console con la feritoia della leva [feritoia STIMA]
    x0, y0, y1 = 320, 500, 1075
    d.r(228, y0, x0, y1, (0.33, 0.345, 0.345), clean=True); d.r(284, 652, x0 - 1, 966, BK, clean=True)
    K.NOTCH.append((a, d.Y(y1), d.X(x0), d.Y(y0)))
    d.f("tog", 428, 285, None, .0050, "ball"); K.bind("EXT_MASTER")
    d.f("tog", 876, 293, None, .0050, "paddle"); K.bind("RUD_TRIM")
    d.f("cross", 713, 603); K.bind("ALT_ELEV", inner="ALT_AIL")
    for x, y, cid, tip in ((1040, 658, "ALT_FLAPS", "std"), (528, 900, "TRIM_SEL", "ball"), (1038, 964, "YAW_DAMP", "std"), (656, 1108, "ALT_RUD", "std")):
        d.f("tog", x, y, None, .0050, tip); K.bind(cid)
    lights(d, 40, ((690, 195), (950, 425), (370, 470), (706, 893), (462, 1160)))


def interior(img, a, b, c, e):
    d = photo(img, a, b, c, e, (108, 873, 490, 1230))
    words(d, 12, ((213, 890, "CONSOLES"), (383, 893, "INSTRUMENTS"), (143, 996, "OFF"), (280, 997, "BRT"), (314, 997, "OFF"), (451, 997, "BRT"), (210, 1070, "FLT INSTR"), (150, 1101, "OFF"),
                  (276, 1104, "BRT"), (276, 1136, "OFF"), (276, 1168, "DIM"), (313, 1083, "FLOOD"), (410, 1064, "INDEXER"), (441, 1095, "MDM"), (437, 1114, "DIM"), (370, 1133, "HIGH"), (370, 1147, "INTENSITY"),
                  (440, 1135, "STBY"), (444, 1149, "COMPASS"), (400, 1162, "ON"), (400, 1213, "OFF")))
    for x, y, cid in ((207, 958, "CONSOLES"), (383, 958, "INSTRUMENTS"), (209, 1137, "FLT_INSTR")):
        d.l(*[(x + 49 * sin(radians(t)), y - 49 * cos(radians(t))) for t in range(-135, 136, 9)], w=1.6)
        d.k("scallop", x, y, 32, "idx"); K.bind(cid)
    for x, y, cid in ((406, 1103, "INDEXER"), (317, 1136, "FLOOD"), (371, 1188, "HIGH_INT"), (430, 1186, "STBY_COMP")):
        d.f("tog", x, y, None, .0044); K.bind(cid)
    lights(d, 13, ((298, 900), (137, 1022), (298, 1034), (451, 1024), (291, 1194)))


def heat(img, a, b, c, e):
    """29: in alto fig. 1-16 A, in basso la striscia EXT LIGHTS della fig. 1-15 B (e' lo stesso pannello)"""
    m = b + (e - b) * .41
    d = photo(img, a, m, c, e, (693, 310, 1080, 572))
    words(d, 12, ((760, 328, "PITOT"), (760, 344, "HEAT"), (783, 378, "ON"), (783, 440, "OFF"), (945, 323, "PULL TO INCREASE"), (872, 346, "CKPT AIR/DEFR"), (1010, 346, "TEMP"), (803, 470, "WIPER"),
                  (712, 494, "ON"), (712, 523, "OFF"), (716, 551, "PARK"), (803, 492, "FAST"), (937, 473, "RAM AIR")))
    d.f("tog", 783, 409, None, .0046); K.bind("PITOT_HEAT")
    for x, y, r in ((850, 400, 34), (1013, 400, 34), (935, 526, 31)):       # le facce delle manopole prendono il disegno da qui
        d.c(x, y, r, (0.80, 0.80, 0.76))
    d.t(935, 520, "LOCK", 11, INK); d.l((918, 532), (952, 532), w=2, color=INK); d.l((945, 527), (952, 532), (945, 537), w=2, color=INK)
    d.k("pull", 850, 400, 40, ""); K.bind("CKPT_AIR")
    d.k("pull", 1013, 400, 40, ""); K.bind("TEMP")
    d.k("pull", 935, 526, 37, "LOCK"); K.bind("RAM_AIR")
    d.f("tog", 768, 525, None, .0046); K.bind("WIPER")
    d.f("tog", 842, 525, None, .0046); K.bind("WIPER_FAST")
    lights(d, 14, ((725, 423), (936, 366)))
    d = photo(img, a, b, c, m, (718, 215, 1065, 372))
    words(d, 11.5, ((872, 230, "EXT"), (985, 226, "LIGHTS"), (745, 280, "ANTI"), (762, 296, "COLLISION"), (735, 317, "ON"), (738, 347, "OFF"), (883, 266, "FORM"), (987, 246, "WING"), (987, 264, "& TAIL"),
                    (935, 295, "BRT"), (935, 319, "OFF"), (935, 342, "DIM")))
    for x, y, cid in ((797, 335, "ANTI_COLL"), (883, 322, "FORM"), (987, 322, "WING_TAIL")):
        d.f("tog", x, y, None, .0046); K.bind(cid)
    lights(d, 13, ((797, 255), (928, 236)))


def compass(img, a, b, c, e):
    d = photo(img, a, b, c, e, (115, 600, 592, 830))
    words(d, 14, ((356, 628, "COMPASS"), (356, 671, "SLAVED"), (356, 774, "FREE"), (502, 774, "PUSH TO"), (503, 794, "SET"), (180, 665, "+"), (532, 667, "+")))
    for x in (232, 477):
        d.c(x, 666, 5, WH)
    d.l((482, 672), (505, 677), (524, 671), w=2.5)
    d.c(205, 722, 38, (0.30, 0.30, 0.29)); d.c(205, 722, 30, BK); # annunciatore: l'indice e' un pezzo mobile, cockpit_controls.py
    C.FEAT.append(("ringlet", d.X(205), d.Y(722), 34 * d.sx))
    d.f("tog", 356, 722, None, .0048); K.bind("COMP_SLAVE")
    d.k("scallop", 507, 722, 31, "idx"); K.bind("COMP_SET")
    lights(d, 16, ((283, 720), (432, 718)))


def fuel(img, U, V):
    """27, 28, 30, 31 [fig. 1-3]. Posizioni FEED, INT, CTR EXT e SHUT OFF dal testo 1-21 e 1-22; quale stia in alto: STIMA"""
    GR = (0.30, 0.30, 0.295)
    pp.rect(img, U(.823), V(.02), U(.985), V(.20), pp.SUB, border=2, bcolor=GR, radius=10, h=118)
    C.raised(U(.823), V(.02), U(.985), V(.20), 0.004)
    pp.rect(img, U(.9085), V(.030), U(.9790), V(.1190), (0.62, 0.50, 0.08), radius=4)
    for q in range(7):
        x = U(.9110) + q * 36
        pp.line(img, x, V(.034), x + 28, V(.1150), 11, (0.05, 0.05, 0.05))
    pp.rect(img, U(.9135), V(.037), U(.9740), V(.1120), pp.SUB)
    t = lambda u, v, s, k=1.25: pp.text(img, U(u), V(v), s, k)
    t(.904, .189, "EXT FUEL TRANS", 2.2)
    for u, s, cid in ((.863, "L", "XFER_L"), (.906, "CTR", "XFER_C"), (.943, "R", "XFER_R")):
        C.FEAT.append(("tog", U(u), V(.163), None, .0040)); K.bind(cid)
        t(u, .1365, s, 2.0); t(u + .0145, .172, "ON", 1.9); t(u + .0145, .152, "OFF", 1.9)
    C.FEAT.append(("tog", U(.886), V(.113), None, .0036)); K.bind("GAGE_TEST")
    t(.8640, .121, "GAGE", 1.9); t(.8640, .105, "TEST", 1.9)
    C.FEAT.append(("tog", U(.846), V(.070), None, .0040)); K.bind("GAGE_SEL")
    t(.8475, .034, "GAGE SEL", 1.9)
    for v, s in ((.088, "FEED"), (.070, "INT"), (.052, "CTR EXT")):
        t(.878, v, s, 1.8)
    t(.944, .1040, "FUEL EMERG", 1.8); t(.944, .0455, "SHUT OFF", 1.8)
    for u, s, cid in ((.926, "L", "FUEL_SOV_L"), (.960, "R", "FUEL_SOV_R")):
        C.FEAT.append(("tog", U(u), V(.074), None, .0040)); K.bind(cid)
        t(u + .0110, .074, s, 1.4)


# ------------------------------------------------------------------ pannellini a parete
def wall_a(img, x0, y0, x1, y1):
    """6, 9: fig. 1-16 B"""
    d = photo(img, x0, y0, x1, y1, (700, 783, 1075, 922))
    import cockpit_front as CF
    words(d, 12, ((800, 806, "LH"), (853, 810, "EMERG"), (853, 829, "OFF"), (853, 850, "NORM"), (907, 806, "RH"), (806, 908, "BLEED"), (900, 908, "AIR"), (1031, 800, "VHF-FM"), (1031, 817, "TAKE CMD")))
    for x, cid in ((800, "BLEED_L"), (907, "BLEED_R")):
        d.f("tog", x, 858, None, .0048); K.bind(cid)
    d.f("tog", 1030, 866, None, .0048); K.bind("FM_CMD")
    lights(d, 15, ((853, 884), (972, 822)))
    CF.lampr(img, "FM_CMD", d.X(975), d.Y(886), 17 * d.sx, CF.GRN)


def wall_b(img, x0, y0, x1, y1):
    """11, 12: fig. 1-4. AM SEL NO.1/NO.2 GEN [1-23]; antenna IFF: TOP in alto, BOTH, BOTTOM [7-13]"""
    d = photo(img, x0, y0, x1, y1, (0, 0, 240, 110))
    words(d, 8.5, ((66, 18, "AM SEL"), (108, 40, "NO.1"), (108, 51, "GEN"), (108, 74, "NO.2"), (108, 85, "GEN"), (172, 18, "IFF ANT SEL"), (210, 38, "TOP"), (212, 58, "BOTH"), (212, 80, "BOTTOM")))
    d.f("tog", 66, 62, None, .0048); K.bind("AM_SEL")
    d.f("tog", 172, 60, None, .0048); K.bind("IFF_ANT")


def wall_c(img, x0, y0, x1, y1):
    """14, 15, 16: fig. 1-12 foglio 2"""
    d = photo(img, x0, y0, x1, y1, (803, 155, 1215, 377))
    words(d, 9, ((855, 190, "UP"), (858, 247, "DN"), (876, 262, "SEAT ADJ"), (964, 169, "UNFEATHER"), (940, 183, "NO.1"), (940, 196, "PROP"), (994, 183, "NO.2"), (994, 196, "PROP"), (1090, 172, "CARGO"), (1090, 186, "LTS"),
                 (1056, 205, "RED"), (1055, 228, "OFF"), (1062, 254, "WHITE"), (944, 274, "FLAP"), (944, 287, "CONT"), (994, 274, "HYD PUMP"), (994, 287, "CONT"), (1046, 268, "FLAP"), (1046, 281, "CONT"), (1046, 294, "ALT"),
                 (1097, 274, "ARM"), (1097, 287, "MASTER")))
    d.l((911, 162), (1021, 162), (1021, 206), (911, 206), (911, 162), w=1.5); d.l((911, 262), (972, 262), (972, 296), (911, 296), (911, 262), w=1.5)
    d.f("tog", 887, 217, None, .0048); K.bind("SEAT_ADJ")
    d.f("tog", 1092, 229, None, .0048)
    for x, y, s in ((940, 232, "15"), (994, 232, "15"), (944, 330, "5"), (994, 330, "5"), (1046, 330, "7"), (1097, 330, "5")):
        breaker(d, x, y, s)


def breaker(d, x, y, amp):
    """interruttore automatico: dado esagonale e pulsante nero con gli ampere in bianco"""
    d.c(x, y, 11, BK); d.t(x, y, amp, 9)
    d.k("breaker", x, y, 11)


def inverter(img, x0, y0, x1, y1):
    """pannellino dell'osservatore, NO. 3 INVERTER CONTROL 2 A [fig. 1-12 foglio 2]"""
    d = photo(img, x0, y0, x1, y1, (905, 690, 1165, 806))
    words(d, 11, ((1058, 733, "NO. 3"), (1052, 747, "INVERTER"), (1052, 761, "CONTROL")))
    breaker(d, 1126, 748, "2"); K.bind("INV3_CB")
    for x, y in ((925, 780), (1150, 712)):
        d.k("screw", x, y, 9, 30)


def checks(img, U, V):
    """12, 14, 15: pannellino a destra di WHEELS [fig. 1-3]; scritte dal testo del manuale; quale posizione sia in alto: STIMA"""
    pp.rect(img, U(.4215), V(.858), U(.5700), V(.972), pp.SUB, border=2, bcolor=(0.20, 0.20, 0.20), radius=8, h=112)
    C.raised(U(.4215), V(.858), U(.5700), V(.972), 0.0016)
    t = lambda u, v, s, k=2.0: pp.text(img, U(u), V(v), s, k)
    for u, cid in ((.4430, "TACAN_PWR"), (.4960, "GYRO_ERECT"), (.5440, "LTS_TEST")):
        C.FEAT.append(("tog", U(u), V(.905), None, .0040)); K.bind(cid)
    t(.4430, .958, "TACAN", 2.1); t(.4430, .935, "NORM"); t(.4430, .870, "ALT"); t(.4960, .958, "GYRO"); t(.4960, .935, "ERECT"); t(.5400, .958, "WARN LTS"); t(.5440, .935, "TEST"); t(.5400, .870, "FIRE DET")


# ------------------------------------------------------------------ apparati sulle console: coordinate della figura portata a 1000 pixel di larghezza
def ground(d, x1, y1, color):
    """fondo di tinta propria: gli apparati di marche diverse non sono mai dello stesso nero [tinte STIMA: le foto sono in bianco e nero]"""
    d.r(3, 3, x1 - 3, y1 - 3, color, h=135)


def ears(d, pts, r=26):
    for i, (x, y) in enumerate(pts):
        d.k("screw", x, y, r, 25 + 40 * i)


def fm54(img, a, b, c, e):
    """VHF-FM AN/ARC-54 [foto fig. 7-6]; lo stesso apparato sta nella fila bassa dell'osservatore"""
    import cockpit_dials as CD
    CD.arc54(photo(img, a, b, c, e, (1048, 128, 1950, 603)), "FM1")


def fm131(img, a, b, c, e):
    """VHF-FM AN/ARC-131 [foto fig. 7-7]. Quale dei due apparati stia sul numero 2: STIMA (HOME funziona solo col numero 2)"""
    import cockpit_dials as CD
    d = photo(img, a, b, c, e, (0, 0, 1000, 495))
    ground(d, 1000, 495, (0.062, 0.062, 0.064))
    for x in (207, 407, 612, 813):
        q = (207, 407, 612, 813).index(x)
        d.r(x - 19, 40, x + 19, 92, BK, clean=True); d.l((x - 34, 44), (x - 24, 99), (x + 16, 99), w=5)
        CD.count_live(d, (x,), 66, 34, (521 + q,), "FM2_D%d" % (q + 1))
        d.k("bar", x + 25, 175, 46, None, "knob", 1.15, .42); K.bind(("FM2_MHZ10", "FM2_MHZ1", "FM2_KHZ100", "FM2_KHZ50")[q])
    words(d, 32, ((220, 268, "CARR"), (130, 296, "DIS"), (208, 469, "SQUEL"), (507, 312, "VOL"), (655, 312, "OFF"), (700, 270, "T/R"), (850, 270, "RETRAN"), (889, 308, "HOME")))
    for i, ch in enumerate("COMM"): d.t(966, 175 + 42 * i, ch, 38)
    d.t(44, 235, "F", 38); d.t(48, 278, "M", 38)
    d.l((440, 365), (450, 325), (468, 316), w=5); d.l((548, 316), (566, 325), (578, 362), w=5)
    d.k("bar", 226, 372, 78, "ivory", "knob", .66, .28, .0050); K.bind("FM2_SQ"); d.k("fluted", 520, 400, 48, .0105); K.bind("FM2_VOL"); d.k("bar", 768, 372, 78, "ivory", "knob", .66, .28, .0050); K.bind("FM2_MODE")
    ears(d, ((44, 110), (44, 414), (968, 92), (958, 400)))


def ics(img, a, b, c, e):
    import cockpit_dials as CD
    CD.ics(photo(img, a, b, c, e, (25, 115, 950, 740)), True)


def hf(img, a, b, c, e):
    """HF COMM AN/ARC-120 [foto fig. 7-8]"""
    import cockpit_dials as CD
    d = photo(img, a, b, c, e, (0, 0, 1000, 446))
    ground(d, 1000, 446, (0.092, 0.093, 0.096))
    words(d, 28, ((490, 36, "FREQ"), (120, 248, "USB"), (190, 232, "LSB"), (256, 248, "AM"), (82, 294, "OFF"), (305, 294, "DATA"), (302, 346, "CW"), (868, 356, "RF"), (868, 392, "SENS")))
    d.t(24, 185, "H", 38); d.t(24, 246, "F", 38)
    d.r(330, 64, 664, 132, BK, clean=True)
    d.l((322, 74), (322, 140), (670, 140), (670, 62), w=7); d.l((670, 106), (718, 106), w=6); d.l((265, 125), (322, 162), (432, 162), w=6); d.l((512, 145), (512, 165), (458, 290), w=6); d.l((576, 145), (576, 165), (645, 290), w=6)
    for q, x in enumerate((356, 422, 517, 578, 636)):
        CD.count_live(d, (x,), 98, 42, (539 + q,), "HF_D%d" % (q + 1))
    d.l((469, 76), (469, 102), w=5); CD.dot(d, 469, 124, 26)     # segno del decimale: lineetta e punto
    for x, y, cid in ((205, 98, "HF_MHZ"), (786, 100, "HF_K1"), (435, 350, "HF_K100"), (680, 350, "HF_K10")):
        d.k("scallop", x, y, 66); K.bind(cid)
    d.k("bar", 190, 345, 84, "ivory", "ivory", .97, .24); K.bind("HF_MODE"); d.k("small", 878, 292, 34, "ivory"); K.bind("HF_SENS")
    for x, y in ((348, 230), (766, 220)):
        d.k("dome", x, y, 34, "gray")
    d.k("screw", 217, 183, 24, 30); d.k("screw", 764, 306, 24, 50)
    ears(d, ((28, 82), (968, 92), (30, 348), (965, 356)))


def ky28(img, a, b, c, e):
    """KY-28 [disegno fig. 7-9]: interruttore ZEROIZE sotto un coperchio a strisce (colori STIMA), selettore P/C, manopola OFF ON RLY"""
    d = photo(img, a, b, c, e, (0, 0, 1000, 270))
    ground(d, 1000, 270, (0.078, 0.079, 0.081))
    words(d, 32, ((44, 34, "KY"), (42, 82, "28"), (212, 34, "ZEROIZE"), (490, 60, "C"), (494, 230, "P"), (775, 42, "ON"), (682, 86, "OFF"), (862, 86, "RLY")))
    d.r(146, 66, 280, 244, (0.62, 0.52, 0.10), clean=True)
    for x0_, y0_, x1_, y1_ in ((150, 128, 204, 74), (150, 196, 272, 74), (154, 240, 276, 118), (222, 240, 276, 186)):
        d.l((x0_, y0_), (x1_, y1_), w=17, color=BK)
    C.FEAT.append(("frame", d.X(213), d.Y(155), d.X(136), d.X(290), d.Y(254), d.Y(56), .0014, .0060))
    for x, y in ((357, 95), (630, 176)):
        d.c(x, y, 58, (0.30, 0.30, 0.29)); d.c(x, y, 50, BK); d.k("dome", x, y, 30, "gray")
    d.f("tog", 490, 148, 180, .0050, "ball"); d.k("selector", 772, 143, 46, -58, "knob")
    ears(d, ((40, 158), (958, 100)), 30)


def arrow(d, x, y, w, h):
    """triangolino pieno: la punta sta in (x + w, y), la base a x (w negativo = punta a sinistra)"""
    for q in range(9):
        t = q / 8
        d.l((x + w * t, y - h * (1 - t)), (x + w * t, y + h * (1 - t) + .01), w=abs(w) / 6)


def index(d, x, y):
    """indice fisso di CODE e MASTER: triangolo con la punta in basso [foto fig. 7-12]"""
    for q in range(9):
        t = q / 8
        d.l((x - 13 * (1 - t), y + 15 * t), (x + 13 * (1 - t) + .01, y + 15 * t), w=2.6)


def iff(img, a, b, c, e):
    """IFF-SIF AN/APX-64 [foto fig. 7-12]: pixel della foto = (x - 14, y - 45) x 0.689"""
    import cockpit_dials as CD
    import cockpit_front as CF
    d = photo(img, a, b, c, e, (0, 0, 1000, 913))
    ground(d, 1000, 913, (0.105, 0.107, 0.110))
    words(d, 25, ((210, 18, "CODE"), (425, 18, "REPLY"), (582, 18, "TEST"), (788, 18, "MASTER"), (141, 328, "AUDIO"), (140, 470, "LIGHT"), (285, 330, "M-1"), (427, 330, "M-2"), (570, 332, "M-3/A"), (712, 332, "M-C"),
                  (280, 473, "OUT"), (425, 473, "OUT"), (568, 474, "OUT"), (712, 476, "OUT"), (498, 306, "TEST"), (856, 306, "RAD"), (856, 338, "TEST"), (854, 480, "MON"), (103, 530, "MODE 4"), (145, 590, "ON"),
                  (325, 646, "MODE 1"), (595, 650, "MODE 3/A"), (846, 602, "IDENT"), (846, 744, "MIC")))
    for i, ch in enumerate("IFF"): d.t(30, 640 + 45 * i, ch, 38)
    for x, y0 in ((52, 372), (938, 382), (930, 650)):
        for i, ch in enumerate("OUT"): d.t(x, y0 + 26 * i, ch, 22)
    arrow(d, 66, 398, 18, 13); arrow(d, 924, 408, -18, 13); arrow(d, 916, 676, -18, 13)
    for x in (353, 641):
        d.t(x, 386, "O", 22); d.t(x, 418, "N", 22)
    for q in (((498, 20), (498, 238), (478, 238)), ((342, 238), (314, 238), (268, 290), (212, 290), (212, 770)), ((252, 322), (262, 310), (450, 310)), ((548, 310), (736, 314), (746, 322)), ((800, 306), (786, 306), (786, 502), (930, 502)),
              ((236, 655), (246, 646), (270, 646)), ((378, 650), (402, 650), (414, 662), (414, 716)), ((414, 662), (426, 650), (520, 650)), ((668, 652), (756, 652), (768, 664))):
        d.l(*q, w=5)
    # CODE e MASTER: il disegno del disco sta qui sotto con la prima posizione in alto; il pezzo che gira se lo porta via. Il blocco del CODE punta 45 gradi prima dello ZERO, come sulla foto
    for x, rot, cid, labs in ((212, -45, "IFF_CODE", ((0, "ZERO"), (45, "B"), (90, "A"), (135, "HOLD"))), (792, 0, "IFF_MASTER", ((0, "OFF"), (-45, "STBY"), (-90, "LOW"), (-135, "NORM"), (180, "EMER")))):
        index(d, x, 36)
        d.c(x, 168, 113, (0.42, 0.42, 0.41)); d.c(x, 168, 110.5, (0.088, 0.089, 0.092))
        X, Y, r = d.X(x), d.Y(168), d.sx
        for t, s in labs:                           # lettere una per una, piegate lungo il bordo
            st = 9.6
            for i, ch in enumerate(s):
                u = t + (i - (len(s) - 1) / 2) * st
                pp.text(img, X + 91 * r * sin(radians(u)), Y + 91 * r * cos(radians(u)), ch, 20 * r / 7, rot=u)
        d.k("dial", x, 168, 113, .55, .37, .0072, 0, True, rot); K.bind(cid + "_P", inner=cid)
    # REPLY e TEST: spie da premere. La ghiera zigrinata porta la scritta, girandola si attenua: PRESS TO TEST e DIM si leggono appena [foto fig. 7-12].
    # Il verde di REPLY lo dice il testo [7-15]; TEST verde come lei perche' sulla foto le due lenti sono uguali [STIMA]
    for x, key, a0 in ((422, "IFF_REPLY", 22), (580, "IFF_TEST", -138)):
        X, Y, r = d.X(x), d.Y(108), d.sx
        d.c(x, 108, 70, BK)
        for s, t0 in (("PRESS TO TEST", a0), ("DIM", a0 + 210)):
            for i, ch in enumerate(s):
                u = t0 + 12.5 * i
                pp.text(img, X + 49 * r * sin(radians(u)), Y + 49 * r * cos(radians(u)), ch, 12 * r / 7, rot=u)
        CF.lampr(img, key, X, Y, 34 * r, CF.GRN, body=False, z=.0046)
        d.k("capring", x, 108, 70, 34 / 70)
        d.k("dome", x, 236, 52, "knob", .6)         # cappucci neri delle luci di bordo [foto fig. 7-12; altezza STIMA]
    for x in (285, 498, 710):
        d.k("dome", x, 566, 52, "knob", .6)
    for x, y, cid in ((143, 398, "AUDIO"), (285, 398, "M1"), (428, 398, "M2"), (570, 398, "M3"), (714, 398, "MC"), (856, 402, "RAD"), (848, 666, "IDENT")):
        d.f("tog", x, y, None, .0048); K.bind("IFF_" + cid)
    d.f("tog", 140, 658, None, .0056, "ball"); K.bind("IFF_M4")      # levetta col fermo: si tira per metterla su OUT [7-15]
    # rotelle: finestra della cifra e, attaccata, la feritoia dove sporge la corona zigrinata
    for x, arg in zip((276, 366, 476, 566, 652, 736), range(576, 582)):
        d.r(x - 32, 722, x - 3, 798, BK, clean=True); d.r(x - 1, 666, x + 17, 858, BK, clean=True)
        d.l((x - 32, 803), (x - 4, 803), w=4); d.l((x + 20, 664), (x + 20, 861), (x - 1, 861), w=3.5)
        K.live(d.X(x - 32), d.Y(798), d.X(x - 3), d.Y(722), [(d.X(x - 17.5), arg)], "W", 35.5 * d.sy / .65, "IFF_%d" % arg, codes=(arg,), wheel=(d.X(x - 1), d.Y(858), d.X(x + 17), d.Y(666)))
    for x, y in ((96, 256), (900, 258), (150, 815), (848, 822)): d.k("screw", x, y, 24, x)
    ears(d, ((28, 86), (968, 100), (28, 812), (966, 822)), 30)


def oxygen(img, a, b, c, e):
    """regolatore dell'ossigeno [foto fig. 1-18]. Manometro 0-2000 psi; lancetta fissa vicino al pieno: impianto non simulato"""
    d = photo(img, a, b, c, e, (0, 0, 1000, 496))
    col = (0.175, 0.178, 0.180)
    ground(d, 1000, 496, col)
    d.t(428, 55, "OXYGEN REGULATOR", 36); d.t(430, 94, "PRESSURE DEMAND", 24)
    d.c(800, 158, 130, BK)
    for q in range(17):
        an = radians(-90 + 180 * q / 16)
        d.l((800 + (92 if q % 4 == 0 else 100) * sin(an), 152 - (92 if q % 4 == 0 else 100) * cos(an)), (800 + 114 * sin(an), 152 - 114 * cos(an)), w=4)
    for t, s in ((-45, "500"), (0, "1000"), (45, "1500")): d.t(800 + 72 * sin(radians(t)), 150 - 72 * cos(radians(t)), s, 17)
    d.t(792, 118, "PSI", 19); d.l((800, 152), (893, 128), w=6)
    d.r(662, 176, 938, 296, col, h=135)
    d.t(796, 204, "OXYGEN", 26); d.t(796, 236, "P.S.I.", 26); d.t(770, 288, "SUPPLY", 28)
    d.r(152, 146, 270, 210, BK, border=2, bcolor=(0.45, 0.45, 0.44), clean=True); d.t(212, 232, "FLOW", 30)
    for y, s in ((324, "EMERGENCY"), (394, "NORMAL"), (463, "TEST MASK")): d.t(250 + 9 * len(s), y, s, 24); d.c(233, y, 8, WH)
    d.t(585, 328, "100%", 24); d.t(628, 358, "OXYGEN", 24); d.t(628, 432, "NORMAL", 24); d.t(608, 463, "OXYGEN", 24); d.l((553, 356), (553, 420), w=5)
    d.t(770, 326, "ON", 24); d.t(760, 463, "OFF", 24); d.l((779, 350), (779, 432), w=5)
    for x, y0, t in ((172, 330, 180), (492, 330, 0), (828, 330, 0)):
        d.r(x - 32, y0, x + 32, 474, (0.42, 0.42, 0.41), radius=5); d.r(x - 25, y0 + 7, x + 25, 467, BK, radius=4)
        d.f("tog", x, 402, t, .0046, "paddle")
    d.k("dome", 520, 240, 58, "knob"); d.k("dome", 126, 270, 22, "ivory"); d.k("dome", 882, 296, 24, "ivory")
    ears(d, ((30, 80), (30, 414), (970, 90), (968, 416)), 30)


def spare_lamps(img, a, b, c, e):
    """17: lamierino chiaro con il tappo del portalampade di scorta e la targhetta [foto fig. 1-2]"""
    d = photo(img, a, b, c, e, (0, 0, 1000, 407))
    ground(d, 1000, 407, (0.300, 0.312, 0.314))
    d.r(90, 120, 330, 290, (0.070, 0.070, 0.072), radius=6); d.t(210, 178, "SPARE", 40); d.t(210, 238, "LAMPS", 40)
    d.k("knob", 610, 205, 80); ears(d, ((60, 60), (940, 60), (60, 345), (940, 345)), 26)


def map_case(img, a, b, c, e):
    """13: custodia con coperchio e due cartoncini [foto fig. 1-4]"""
    d = photo(img, a, b, c, e, (0, 0, 1000, 1222))
    ground(d, 1000, 1222, (0.080, 0.081, 0.083))
    d.r(55, 70, 945, 1150, (0.125, 0.128, 0.128), border=3, bcolor=(0.050, 0.050, 0.052), radius=14, h=100)
    ink = (0.33, 0.33, 0.31)
    for q, (x, y, s) in enumerate(((110, 190, "CHECKLIST"), (530, 240, "FREQUENCIES"))):
        d.r(x, y, x + 370, y + 620, ((0.70, 0.68, 0.60), (0.66, 0.65, 0.585))[q], clean=True)
        d.t(x + 185, y + 55, s, 34, INK)
        for r in range(11):
            d.l((x + 35, y + 125 + 44 * r), (x + 330 - 55 * ((r * 7 + q) % 4), y + 125 + 44 * r), w=6, color=ink)
    d.l((60, 1010), (940, 1010), w=5, color=(0.045, 0.045, 0.047))
    d.k("tognut", 500, 1085, 34)
    ears(d, ((32, 40), (968, 40), (32, 1180), (968, 1180)), 22)


DRAWN = {"FLAP - TRIM": flap_trim, "INTERIOR LIGHTS": interior, "COMPASS": compass, "VHF-FM 1": fm54, "VHF-FM 2": fm131, "ICS": ics, "HF COMM": hf, "KY-28 VHF": ky28, "KY-28 UHF": ky28,
         "IFF - SIF": iff, "OXYGEN": oxygen, "SPARE LAMPS": spare_lamps, "MAP CASE": map_case}
DZUS = ("FLAP - TRIM", "INTERIOR LIGHTS", "COMPASS")   # gli altri disegni hanno gia' le loro viti
