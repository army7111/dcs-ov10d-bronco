"""
Livrea dell'OV-10D: mimetica a tre toni dei Marines (verde, grigio chiaro, nero), scritte a bassa visibilita'.

Riferimenti (solo confronto visivo, foto su Wikimedia Commons):
  - OV-10D sulla USS Independence (CV-60), 1985: punta verde, fascia grigia dietro il muso, chiazze grigie su ala, travi e derive;
  - OV-10D 155489, numero 05, sulla USS Roosevelt (CVN-71), 1990: posizione del numero sul muso e della matricola in cima alla deriva;
  - OV-10 della VMO-4, 1990: cima delle derive grigia, "MARINES" nero sulla trave.
STIME: contorno esatto delle macchie, tinte (tarate a occhio sulle foto), corpo delle scritte, posizione delle giunzioni dei pannelli.
"""
import numpy as np

GREEN = np.array((0.222, 0.246, 0.170))
LIGHT = np.array((0.560, 0.605, 0.625))
DARK  = np.array((0.105, 0.108, 0.105))
INK   = np.array((0.055, 0.055, 0.055))
WARN  = np.array((0.560, 0.100, 0.070))

# carattere a tratti con angoli smussati, come quello delle marche della US Navy: spezzate su griglia 4 x 6
G = {
    "0": [[(1, 0), (3, 0), (4, 1), (4, 5), (3, 6), (1, 6), (0, 5), (0, 1), (1, 0)]], "1": [[(1, 5), (2, 6), (2, 0)]],
    "2": [[(0, 5), (1, 6), (3, 6), (4, 5), (4, 3.6), (0, 0.6), (0, 0), (4, 0)]],
    "3": [[(0, 5), (1, 6), (3, 6), (4, 5), (4, 4), (3, 3), (4, 2), (4, 1), (3, 0), (1, 0), (0, 1)], [(1.5, 3), (3, 3)]],
    "4": [[(3, 0), (3, 6), (0, 2), (4, 2)]], "5": [[(4, 6), (0, 6), (0, 3.5), (3, 3.5), (4, 2.6), (4, 1), (3, 0), (1, 0), (0, 1)]],
    "6": [[(4, 5), (3, 6), (1, 6), (0, 5), (0, 1), (1, 0), (3, 0), (4, 1), (4, 2), (3, 3), (0, 3)]], "7": [[(0, 6), (4, 6), (1.5, 0)]],
    "8": [[(1, 0), (3, 0), (4, 1), (4, 2.3), (3.3, 3), (4, 3.7), (4, 5), (3, 6), (1, 6), (0, 5), (0, 3.7), (0.7, 3), (0, 2.3), (0, 1), (1, 0)], [(0.7, 3), (3.3, 3)]],
    "9": [[(0, 1), (1, 0), (3, 0), (4, 1), (4, 5), (3, 6), (1, 6), (0, 5), (0, 4), (1, 3), (4, 3)]],
    "A": [[(0, 0), (0, 5), (1, 6), (3, 6), (4, 5), (4, 0)], [(0, 2.7), (4, 2.7)]], "C": [[(4, 5), (3, 6), (1, 6), (0, 5), (0, 1), (1, 0), (3, 0), (4, 1)]],
    "D": [[(0, 0), (0, 6), (3, 6), (4, 5), (4, 1), (3, 0), (0, 0)]], "E": [[(4, 0), (0, 0), (0, 6), (4, 6)], [(0, 3), (3, 3)]],
    "F": [[(0, 0), (0, 6), (4, 6)], [(0, 3), (3, 3)]], "I": [[(2, 0), (2, 6)]], "M": [[(0, 0), (0, 6), (2, 3), (4, 6), (4, 0)]],
    "G": [[(4, 5), (3, 6), (1, 6), (0, 5), (0, 1), (1, 0), (3, 0), (4, 1), (4, 2.8), (2.4, 2.8)]], "L": [[(0, 6), (0, 0), (4, 0)]], "P": [[(0, 0), (0, 6), (3, 6), (4, 5), (4, 3.8), (3, 2.8), (0, 2.8)]],
    "N": [[(0, 0), (0, 6), (4, 0), (4, 6)]], "O": [[(1, 0), (3, 0), (4, 1), (4, 5), (3, 6), (1, 6), (0, 5), (0, 1), (1, 0)]],
    "R": [[(0, 0), (0, 6), (3, 6), (4, 5), (4, 4), (3, 3), (0, 3)], [(2, 3), (4, 0)]],
    "S": [[(0, 1), (1, 0), (3, 0), (4, 1), (4, 2), (3, 3), (1, 3), (0, 4), (0, 5), (1, 6), (3, 6), (4, 5)]],
    "U": [[(0, 6), (0, 1), (1, 0), (3, 0), (4, 1), (4, 6)]], "V": [[(0, 6), (2, 0), (4, 6)]], "-": [[(1, 3), (3, 3)]], ".": [[(0, 0), (0.1, 0)]], " ": [],
}


def text(col, u, v, string, height, color, stroke=0.17, soft=0.0016):
    """scritta centrata in u = v = 0 (u nel verso di lettura, v in alto). Ritorna la maschera del riquadro"""
    k = height / 6.0 / (1 + stroke)                  # l'altezza comprende lo spessore del tratto
    adv = [3.4 if c in "I1" else 2.0 if c == "." else 5.6 for c in string]
    x = -(sum(adv) - 1.6) / 2
    pu, pv = u / k, v / k + 3
    box = (np.abs(pu) < -x + 1.5) & (np.abs(pv - 3) < 4.2)
    if not box.any():
        return box
    q = np.stack([pu[box], pv[box]], 1)
    best = np.full(len(q), 9.0)
    for c, a in zip(string, adv):
        off = np.array((x - (0.8 if c in "I1" else 0.0), 0.0))
        for line in G[c]:
            p = np.array(line, float) + off
            for p0, p1 in zip(p, p[1:]):
                d = p1 - p0
                t = np.clip(((q - p0) @ d) / (d @ d), 0, 1)
                best = np.minimum(best, np.hypot(*(q - p0 - t[:, None] * d).T))
        x += a
    m = np.clip(((stroke * 3 - best) * k) / soft * 0.5 + 0.5, 0, 1)[:, None]
    col[box] = col[box] * (1 - m) + color * m
    return box


def low_star(col, u, v, R, color=INK):
    """coccarda a bassa visibilita': sola sagoma nera, stella e barre lasciate del colore di fondo"""
    x, y = u / R, v / R
    r = np.hypot(x, y)
    t = np.mod(np.arctan2(x, y), 2 * np.pi / 5)
    t = np.minimum(t, 2 * np.pi / 5 - t)
    star = r <= 0.382 * np.sin(np.pi / 5) / (np.sin(t) + 0.382 * np.sin(np.pi / 5 - t))
    disc = r <= 1.0
    bar = (np.abs(x) <= 2.0) & (y <= 0.309) & (y >= -0.191) & ~disc
    edge = (np.abs(x) <= 2.10) & (y <= 0.409) & (y >= -0.291) & ~disc & ~bar
    stripe = bar & (np.abs(y - 0.059) <= 0.075)
    col[(disc & ~star) | edge | stripe] = color


def noise(s, y, h):
    """rumore liscio, ampiezza circa 1, continuo tra pezzi vicini"""
    return (np.sin(2.3 * s + 1.1 * y + 0.7) * np.sin(1.9 * y - 1.3 * h + 2.1) + 0.6 * np.sin(4.7 * s - 3.1 * h + 1.9 * y)
            + 0.45 * np.sin(6.1 * y + 5.3 * h + 2.2 * s + 1.0) + 0.25 * np.sin(11.3 * s + 7.9 * h - 8.3 * y))


# macchie: (s, t, semiasse in s, semiasse in t); t = y sull'ala e sul piano di coda, h altrove
SPOTS = {
    "fus": ([(4.95, 2.70, 0.75, 0.32), (6.95, 1.15, 0.55, 0.28)],
            [(2.15, 1.15, 0.80, 0.52), (4.05, 1.55, 0.62, 0.75), (6.25, 2.25, 0.60, 0.50), (7.70, 1.85, 0.42, 0.45)]),
    "wing": ([(4.70, 5.45, 1.25, 1.05), (5.75, -4.45, 0.95, 0.80), (4.95, 1.05, 0.70, 0.62), (4.55, -1.45, 0.62, 0.60), (6.35, 3.00, 0.50, 0.80)],
             [(6.00, 4.20, 0.75, 0.62), (4.75, 2.65, 0.62, 0.72), (6.15, 0.60, 0.55, 0.85), (5.10, -2.90, 0.95, 0.62), (6.30, -1.70, 0.50, 0.70), (4.95, -5.75, 1.00, 0.48)]),
    "boom": ([(7.75, 2.62, 0.95, 0.42), (5.70, 2.75, 0.50, 0.20)],
             [(4.95, 1.50, 0.85, 0.50), (6.12, 2.00, 0.46, 0.40), (9.35, 2.30, 0.48, 0.48), (11.30, 2.95, 0.42, 0.55)]),
    "stab": ([(11.10, 1.45, 0.95, 0.70), (11.80, -1.95, 0.50, 0.50)], [(11.60, -0.75, 0.75, 0.70)]),
}


CFG = dict(BOOM_Y=2.20, WING_LE_S=4.39, SPAN=12.19)   # come in build_exterior.py


def zone(name):
    if name.startswith(("Wing", "Flap", "Aileron", "Spoiler")):
        return "wing"
    if name.startswith(("Boom", "Fin", "Rudder", "Shroud", "Cowl", "Antenna_base", "Antenna_uhf", "Antenna_iff", "Dispenser", "MainDoor", "GearDoor_L", "GearDoor_R")):
        return "boom"
    return "stab" if name.startswith(("Stabilizer", "Elevator", "BeaconFairing_up")) else "fus"


def wing_share(s, h):
    """quanto contano le macchie dell'ala sui pezzi della gondola: 1 all'altezza dell'ala, 0 sotto 13 cm e dietro il bordo d'uscita. Cosi' gondola, raccordi, portello e ala
    hanno la stessa macchia nello stesso punto"""
    x = np.clip((s - CFG["WING_LE_S"]) / (27.03 / CFG["SPAN"]), 0, 1)
    yt = 0.75 * (0.2969 * np.sqrt(x) - 0.1260 * x - 0.3516 * x ** 2 + 0.2843 * x ** 3 - 0.1036 * x ** 4)
    yc = np.where(x < 0.4, 0.02 / 0.16 * (0.8 * x - x * x), 0.02 / 0.36 * (0.2 + 0.8 * x - x * x))
    low = 2.45 + 27.03 / CFG["SPAN"] * (yc - yt)     # ventre dell'ala [surfaces.Foil]
    a, b = np.clip((h - low + 0.16) / 0.13, 0, 1), np.clip((7.25 - s) / 0.60, 0, 1)
    return a * a * (3 - 2 * a) * b * b * (3 - 2 * b)


def spots(z, k, s, y, h, n):
    """campo delle macchie: negativo dentro, in unita' di semiasse"""
    t = y if z in ("wing", "stab") else h
    f = np.array([np.hypot((s - s0) / rs, (t - t0) / rt) for s0, t0, rs, rt in SPOTS[z][k]])
    d = f.min(0)
    if z == "boom":                                  # sulle travi due macchie vicine si fondono con una curva larga: con l'incrocio secco il fianco pareva tagliato in verticale
        d = d - np.log(np.exp(-7.0 * (f - d)).sum(0)) / 7.0
    return np.minimum(d - 1, 1.0) + 0.17 * n


def camo(name, s, y, h):
    z = zone(name)
    n = noise(s, y, h)
    soft = 0.05                                      # bordo a spruzzo, in unita' di semiasse
    col = np.tile(GREEN, (len(s), 1))
    share = wing_share(s, h) if z == "boom" else None

    def lay(f, c):
        nonlocal col
        m = np.clip(0.5 - f / soft, 0, 1)[:, None]
        col = col * (1 - m) + c * m
    for k, c in ((1, DARK), (0, LIGHT)):
        f = spots(z, k, s, y, h, n)
        lay(f if share is None else f * (1 - share) + spots("wing", k, s, y, h, n) * share, c)
    if z == "fus":                                   # fascia grigia dietro la punta verde
        lay(np.maximum(0.26 + 0.05 * n - s, s - 1.38 - 0.35 * (h - 1.3) - 0.07 * n) * 4, LIGHT)
    if z == "boom":                                  # cima delle derive
        lay((4.00 + 0.07 * n + 0.12 * (s - 11.2) - h) * 4 + np.where(s < 10, 9, 0), LIGHT)
    return col


# giunzioni: s delle ordinate, e quote (o |y| sull'ala) delle giunzioni longitudinali
JOINTS = {
    "fus": ((0.178, 0.955, 2.45, 3.34, 4.05, 4.62, 5.50, 6.10, 6.62), (1.05,)),
    "wing": ((4.64,), (0.50, 1.855, 2.573, 3.97, 5.985)),        # le altre righe a griglia non hanno riscontro nelle foto: i pannelli veri stanno in wing_panels
    "boom": ((5.75, 6.79, 7.60, 8.40, 9.20, 10.10), (1.95,)),
    "stab": ((10.95,), (0.0, 0.75, 1.50)),
}


# coperchi dei serbatoi sul dorso dell'ala, estremita' tonde: pianta di fig. 1-1, 74.3 px/m, da |y| a |y|; quello centrale e' a cavallo dell'asse
COVER_S, COVER_R = 5.21, 0.13
COVERS = ((-0.32, 0.32), (0.835, 1.50), (2.05, 2.41), (2.62, 3.28))
# presa elettrica esterna, fianco destro: vano tratteggiato del n. 19 di fig. 1-1 (s, s, h, h), misurato a 101.2 px/m [sportello grande quanto il vano: STIMA]
POWER = (6.205, 6.363, 1.318, 1.585)
HANDLE = (6.54, 6.66, 1.825, 1.855)                  # maniglia del portellone: fianco destro, a cavallo della giunzione, allineata alla fusoliera se chiusa [1-47; 155494 foto 66: h 1.80-1.87]


# pannelli dell'ala letti sulle foto del 155494 (n. 20, 47, 49, 51, 52, 53) e dell'OV-10D con ALQ-144 (dorso). Quote del ventre +-5-10 cm. Passo dei chiodi STIMA
CAPS_LOW = ((4.67, 3.88), (4.56, 4.77), (4.56, 4.97), (4.67, 2.80), (4.67, 3.05))              # coperchi tondi avvitati del ventre (s, |y|); gli ultimi due STIMA
CAP_R, CAP_N = 0.080, 16
STRIP = (4.75, 5.57, 5.37, 5.57, 5.14, 5.29)         # striscia chiodata: s, s, |y|, |y|, e il riquadro in mezzo
OBLIQUE = ((5.63, 5.81), (5.61, 5.22))               # fila di chiodi quasi parallela al bordo
FRAMES_R = ((5.99, 5.53), (5.21, 5.50))              # cornici chiodate 0.17 x 0.14, viste solo sotto l'ala destra (s, |y|); a che servono non e' provato. La seconda cade sul riquadro della striscia
NOTCH = (0.55, 0.75, 1.40, 2.73, 3.81, 3.95)         # tacche delle cerniere sul bordo anteriore basso dei flap (|y|) [n. 20 e 50; le prime tre STIMA]
SMALL_WING = ("AileronVG", "AileronHorn", "AileronRod", "AileronBalance", "WingFit", "WingTipBase")
# pilone alare, fianco [155494 n. 52, 53, 81, scala presa sui controventi]: carenatura anteriore, sportello basso, giunto verticale; viti e foro (s, h)
PYLON_LINES = (((4.72, 2.36), (4.72, 2.234), (4.565, 2.234), (4.456, 1.90)), ((4.565, 2.105), (5.33, 2.105)), ((5.33, 2.40), (5.33, 1.90)))
PYLON_SCREWS = ((4.702, 2.300), (4.702, 2.252), (4.640, 2.310), (4.640, 2.252), (4.580, 2.300), (4.541, 2.200), (4.512, 2.110), (4.483, 2.020))
PYLON_HOLE = (5.015, 2.085, 0.010)


def path(p, q, pts):
    """distanza da una spezzata"""
    d = np.full(len(p), 9.0)
    for (a0, b0), (a1, b1) in zip(pts, pts[1:]):
        u, w = a1 - a0, b1 - b0
        t = np.clip(((p - a0) * u + (q - b0) * w) / (u * u + w * w), 0, 1)
        d = np.minimum(d, np.hypot(p - a0 - t * u, q - b0 - t * w))
    return d


def rect(p, q, p0, p1, q0, q1):
    """distanza dal contorno di un rettangolo, con il segno: negativa dentro"""
    a, b = np.abs(p - (p0 + p1) / 2) - (p1 - p0) / 2, np.abs(q - (q0 + q1) / 2) - (q1 - q0) / 2
    return np.minimum(np.maximum(a, b), 0) + np.hypot(np.maximum(a, 0), np.maximum(b, 0))


def wing_panels(name, s, y, nrm, pitch=0.025):
    """(distanza dalla linea piu' vicina, distanza dalla testa di chiodo piu' vicina) dei pannelli veri dell'ala"""
    d, r, ya = np.full(len(s), 9.0), np.full(len(s), 9.0), np.abs(y)
    cell = lambda q, p: np.abs(q / p - np.floor(q / p) - 0.5) * p
    if nrm[2] > 0.5:                                 # dorso, fra fusoliera e gondola
        on = (ya > 0.50) & (ya < 1.855)
        for q in (5.68, 5.80):
            d = np.where(on, np.minimum(d, np.abs(s - q)), d)
            r = np.where(on, np.minimum(r, np.hypot(np.abs(s - q) - 0.012, cell(y, pitch))), r)
        return d, r
    d = np.where(ya < 5.90, np.abs(s - 5.75), d)     # giunto lungo l'apertura
    r = np.where(ya < 5.90, np.hypot(np.abs(s - 5.75) - 0.012, cell(y, pitch)), r)
    for q, t in CAPS_LOW:
        e = np.hypot(s - q, ya - t)
        d = np.minimum(d, np.abs(e - CAP_R))
        r = np.minimum(r, np.hypot(e - CAP_R + 0.010, cell(np.arctan2(s - q, ya - t) * CAP_R, 2 * np.pi * CAP_R / CAP_N)))
    s0, s1, y0, y1, a, b = STRIP
    boxes = [(s0, s1, y0, y1, 0), (a, b, y0 + .02, y1 - .02, 0)] + [(q - .07, q + .07, t - .085, t + .085, 1) for q, t in FRAMES_R[:1]]
    for p0, p1, q0, q1, right in boxes:
        e = rect(s, ya, p0, p1, q0, q1)
        if right: e = np.where(y < 0, e, 9.0)
        d = np.minimum(d, np.abs(e))
        along = np.where(np.minimum(np.abs(s - p0), np.abs(s - p1)) < np.minimum(np.abs(ya - q0), np.abs(ya - q1)), ya, s)
        for off in (0.012, 0.030) if right else (0.012,):      # le cornici hanno due file di chiodi
            r = np.minimum(r, np.hypot(np.abs(e - off), cell(along, pitch)))
    r = np.minimum(r, np.hypot(path(s, ya, OBLIQUE), cell(ya, pitch)))
    return d, r


# portelli del carrello: (oggetti, |y| dell'asse, s, semilarghezza misurata sul modello, tagli trasversali, tratto diviso in due)
GEAR_DOORS = ((("Boom", "MainDoor", "GearDoor_L", "GearDoor_R"), 2.20, (4.957, 5.60, 6.10, 6.45, 6.80), (.2070, .2082, .2029, .1988, .1907), (4.9575, 5.35, 6.80), 5.35, 6.80),
              (("Fuselage", "NoseDoor", "GearDoor_nose"), 0.0, (.27, .42, .60, .84, 1.22, 1.795, 2.275), (.1976, .2106, .2252, .2391, .2530, .2705, .2765), (.27, 1.795, 2.275), .27, 1.795))


TAIL_BITS = ("StabilizerVG", "ElevatorRods", "ElevatorBalance")              # pezzi piccoli: ne' giunti ne' chiodi


for _k, _v in {"H": [[(0, 0), (0, 6)], [(4, 0), (4, 6)], [(0, 3), (4, 3)]], "Y": [[(0, 6), (2, 3), (4, 6)], [(2, 3), (2, 0)]], "L": [[(0, 6), (0, 0), (4, 0)]]}.items():
    G.setdefault(_k, _v)


def rounded_box(u, v, s0, s1, h0, h1, r):
    """distanza dal contorno di un rettangolo ad angoli tondi"""
    a, b = np.abs(u - (s0 + s1) / 2) - (s1 - s0) / 2 + r, np.abs(v - (h0 + h1) / 2) - (h1 - h0) / 2 + r
    return np.abs(np.hypot(np.maximum(a, 0), np.maximum(b, 0)) + np.minimum(np.maximum(a, b), 0) - r)


def fuselage_doors(name, s, y, h, nrm):
    """linee degli sportelli di fusoliera e sponson; quote e fonti in fuselage.py"""
    import fuselage as fu
    d, ya = np.full(len(s), 9.0), np.abs(y)
    if name.startswith("Sponson") and nrm[2] > 0.3:       # due portelli delle armi contigui su quasi tutto il dorso, chiusure alla giunzione [155494 foto 10, 59, 75; 155477]
        for a, b in ((4.27, 4.78), (4.78, 5.25)):
            d = np.minimum(d, rounded_box(s, ya, a, b, .55, .95, .020))
        for q in (.66, .84):                              # coppie di chiusure
            for e in (-.022, .022):
                d = np.minimum(d, np.abs(np.hypot(s - 4.78 - e, ya - q) - .011))
        d = np.minimum(d, np.where((ya > .56) & (ya < .94), np.abs(s - 4.262), 9.0))                      # cerniera davanti
        d = np.minimum(d, np.maximum(np.hypot(s - 5.02, ya - .785) - .0065, 0))                            # foro della spina di sicurezza: c'e' [TACMAN 4.3.1], posto STIMA
    if name.startswith("Sponson") and abs(nrm[1]) > 0.6:  # pannello incernierato dietro la feritoia [155494 foto 11, 59]
        d = np.minimum(d, np.where(ya > .97, np.minimum(rounded_box(s, h, 4.62, 5.05, .885, .975, .010), np.where((s > 4.63) & (s < 5.04), np.abs(h - .966), 9.0)), 9.0))
    if name in ("Sponson_L", "Fuselage") and nrm[2] < -0.3:
        a, b, c, e = 4.40, 4.76, .262, .352               # pannello dell'uscita dei bossoli a sinistra: un angolo ad arco, cerniera a piano sul lato dritto [155494 foto 60, STIMA]
        u, v = np.maximum(a + .09 - s, 0), np.maximum(y - e + .09, 0)
        arch = np.where((u > 0) & (v > 0), np.abs(np.hypot(u, v) - .09), 9.0)
        box = np.where((u > 0) & (v > 0), 9.0, np.abs(np.maximum(np.abs(s - (a + b) / 2) - (b - a) / 2, np.abs(y - (c + e) / 2) - (e - c) / 2)))
        d = np.minimum(d, np.minimum(np.minimum(arch, box), np.where((s > a) & (s < b), np.abs(y - c - .009), 9.0)))
    if name == "Fuselage" and nrm[2] < -0.5:              # sportello di lancio dei messaggi
        q = fu.MSG
        for (a, b), (c, e) in zip(q, q[1:] + q[:1]):
            t = np.clip(((s - a) * (c - a) + (y - b) * (e - b)) / ((c - a) ** 2 + (e - b) ** 2), 0, 1)
            d = np.minimum(d, np.hypot(s - a - t * (c - a), y - b - t * (e - b)))
        d = np.minimum(d, np.where((y < q[0][1]) & (y > q[1][1]), np.abs(s - q[0][0] - .010), 9.0))
    if name == "CargoDoor" and nrm[1] > 0.3:              # pannello d'accesso [155494 foto 67, 68, 74]
        d = np.minimum(d, rounded_box(s, h, *fu.PANEL))
    if name == "Wing" and nrm[2] > 0.5:                   # il bordo del ponte prosegue sull'ala: ovale esterno della pianta di fig. 1-6
        d = np.minimum(d, np.where((ya < .48) & (s > 5.76), np.abs(np.hypot(np.minimum(s - 6.62, 0) / .83, ya / .4736) - 1) * .47, 9.0))
    return d


def joints(name, s, y, h, nrm, width=0.0042):
    if name.startswith(SMALL_WING):
        return np.zeros(len(s))
    if name.startswith("WingPylon"):
        d = np.full(len(s), 9.0)
        if abs(nrm[1]) > 0.5 and not name.endswith("_fit"):
            for q in PYLON_LINES:
                d = np.minimum(d, path(s, h, q))
        return np.clip(1.5 - d / (width / 2), 0, 1)
    z = zone(name)
    a, b = JOINTS[z]
    if name.startswith(("Fin", "Rudder") + TAIL_BITS):
        a, b = (), ()
    t = np.abs(y) if z in ("wing", "stab") else h
    if name.startswith("Cowl") and not name.startswith("CowlFillet"):
        return np.zeros(len(s))
    d = fuselage_doors(name, s, y, h, nrm)
    if name.startswith(("Dorsal", "Case", "Pylon", "RootFairing", "CargoDoor_")):
        a, b = (4.50,) if name.startswith("Root") else (), ()                      # il giunto dietro il naso tondo della carenatura d'ala [155494 foto 75]
    import empennage
    tail = empennage.panels(name, s, y, h, nrm)
    if tail:
        d = np.minimum(d, tail[0])
    for q in a:
        if not (q == 6.62 and nrm[2] > 0.5):         # il ponte e' un pezzo solo sopra il taglio del portellone
            d = np.minimum(d, np.abs(s - q))
    if z in ("wing", "stab") or abs(nrm[2]) < 0.75:
        for q in b:
            d = np.minimum(d, np.where((s > 5.10) | (z != "boom"), np.abs(t - q), 9.0))      # davanti alla paratia il fianco e' liscio
    if name.startswith(("Boom", "CowlFillet")):
        import nacelle
        d = np.minimum(d, nacelle.panel_lines(name, s, y, h, nrm, CFG)[0])
    if name in ("Fuselage", "CargoDoor") and abs(nrm[1]) > 0.5:
        import details
        d = np.minimum(d, details.access_lines(s, h))
        if nrm[1] < 0:                               # lato destro: gradini a molla, sportello e scaletta [fig. 1-19]
            box = lambda s0, s1, h0, h1: np.abs(np.maximum(np.abs(s - (s0 + s1) / 2) - (s1 - s0) / 2, np.abs(h - (h0 + h1) / 2) - (h1 - h0) / 2))
            for a_, b_ in details.STEPS:
                w_, h_ = details.STEP_W / 2, details.STEP_H / 2
                d = np.minimum(d, np.minimum(box(a_ - w_, a_ + w_, b_ - h_, b_ + h_), box(a_ - w_ + .016, a_ + w_ - .016, b_ - h_ + .016, b_ + h_ - .016)))
            for q in details.LADDER:
                d = np.minimum(d, box(*q))
            for a_, b_, r_ in details.DISCS:         # dischi a filo
                d = np.minimum(d, np.abs(np.hypot(s - a_, h - b_) - r_))
            for q in (POWER, HANDLE):
                d = np.minimum(d, box(*q))
    if z == "wing":
        d = np.where((s < 6.2) & (np.abs(y) > 5.935), 9.0, d)       # davanti all'alettone la calotta e' tutt'uno con l'ala
    if name == "Wing" and abs(nrm[2]) > 0.5:
        d = np.minimum(d, wing_panels(name, s, y, nrm)[0])
    if name == "Wing" and nrm[2] > 0.5:
        for y0, y1 in COVERS:
            c, half = (y0 + y1) / 2, (y1 - y0) / 2 - COVER_R
            v = np.abs(y) - c if c else y
            d = np.minimum(d, np.abs(np.hypot(s - COVER_S, np.maximum(np.abs(v) - half, 0)) - COVER_R))
    if name == "Fuselage" and nrm[2] > 0.5:          # due piastrine sul dorso del muso [foto 155494, 155477]: funzione non nota, 0.11 x 0.06 STIMA
        d = np.minimum(d, np.abs(np.maximum(np.abs(s - .20) - .030, np.abs(np.abs(y) - .17) - .055)))
    if nrm[2] < -0.5:                                # fessure dei portelli del carrello chiusi, da una parte e dall'altra del taglio
        for names, yc, ss, ee, cuts, c0, c1 in GEAR_DOORS:
            if name.startswith(names):
                v, e, s0, s1 = np.abs(np.abs(y) - yc), np.interp(s, ss, ee), cuts[0], cuts[-1]
                on = (s > s0 - .003) & (s < s1 + .003)
                q = np.where(on, np.abs(v - e), 9.0)
                q = np.where((s > c0) & (s < c1), np.minimum(q, v), q)
                for c in cuts:
                    q = np.minimum(q, np.where(v < e + .003, np.abs(s - c), 9.0))
                d = np.minimum(d, q)
    return np.clip(1.5 - d / (width / 2), 0, 1)


def rivets(name, s, y, h, nrm, pitch=0.025, r=0.0025):
    """file di chiodi a filo ai due lati di ogni giunto, a 12 mm; chiusure tonde a filo della cappottatura (nacelle.panel_lines).
    Passo e posto STIMA: nessuna figura disegna i chiodi"""
    if name.startswith("WingPylon") and abs(nrm[1]) > 0.5 and not name.endswith("_fit"):
        d = np.min([np.hypot(s - a, h - b) for a, b in PYLON_SCREWS], axis=0)
        return np.clip(1.5 - np.abs(d - 0.0045) / 0.0015, 0, 1)
    if name.startswith(SMALL_WING + ("Sponson", "Pylon", "Dorsal", "Case", "RootFairing", "Hinge", "CargoDoor_", "Wing_", "WingPylon", "Main", "Nose", "GearDoor", "CowlScoop", "CowlDoor", "Shroud", "Antenna", "Beacon", "Dispenser", "Ram", "AoA", "Pitot", "Turret", "Belly", "APR39")):
        return np.zeros(len(s))
    z = zone(name)
    a, b = JOINTS[z]
    if name.startswith(("Fin", "Rudder") + TAIL_BITS):
        a, b = (), ()
    flat = z in ("wing", "stab")
    t = np.abs(y) if flat else h
    along = y if flat or abs(nrm[2]) > 0.7 else h    # ascissa lungo le ordinate: proiettata, il passo vero cresce fino a 1.4 volte
    cell = lambda q, p: np.abs(q / p - np.floor(q / p) - 0.5) * p
    d, ring = np.full(len(s), 9.0), 0.0
    if name.startswith(("Boom", "CowlFillet")):
        import nacelle
        _, d, lock, big = nacelle.panel_lines(name, s, y, h, nrm, CFG)
        ring = np.clip(1.5 - np.abs(lock - big) / 0.0018, 0, 1)
        if name.startswith("CowlFillet"):
            return np.clip(1.5 - d / 0.004, 0, 1)
    for q in a:
        d = np.minimum(d, np.hypot(np.abs(np.abs(s - q) - 0.012), cell(along, pitch)))
    if flat or abs(nrm[2]) < 0.75:
        for q in b:
            off = np.abs(np.abs(t - q) - 0.012)
            near = np.hypot(off, cell(s, pitch))
            if name.startswith("Boom"):
                near = np.where(s < 5.10, 9.0, near)
            d = np.minimum(d, near)
    if z == "wing":
        d = np.where((s < 6.2) & (np.abs(y) > 5.935), 9.0, d)
    if name == "Wing" and abs(nrm[2]) > 0.5:
        d = np.minimum(d, wing_panels(name, s, y, nrm, pitch)[1])
    import empennage
    tail = empennage.panels(name, s, y, h, nrm)
    if tail:
        d = np.minimum(d, tail[1])
    if name == "Wing" and nrm[2] > 0.5:              # viti dei coperchi dei serbatoi
        for y0, y1 in COVERS:
            c, half = (y0 + y1) / 2, (y1 - y0) / 2 - COVER_R
            v = np.abs(y) - c if c else y
            e = np.maximum(np.abs(v) - half, 0)
            turn = np.arctan2(e, np.abs(s - COVER_S)) * COVER_R
            d = np.minimum(d, np.hypot(np.hypot(s - COVER_S, e) - (COVER_R - 0.014), cell(np.where(e > 0, turn, np.abs(v)), 0.040)))
    return np.maximum(np.clip(1.5 - d / r, 0, 1), ring)


def weather(name, col, rough, s, y, h, cfg):
    """scolorito dal sole, fuliggine degli scarichi e delle armi, colature leggere"""
    n1 = noise(s * 0.8 + 3, y * 0.9, h * 1.1)
    n2 = noise(s * 3.7, y * 3.1 + 5, h * 3.3)
    n3 = noise(s * 1.2, y * 13.0, h * 1.5)            # striature nel senso del vento
    col *= (1 + 0.045 * n1 + 0.025 * n2 + 0.015 * n3)[:, None]
    col += (0.010 + 0.008 * n1)[:, None]              # sbiadito
    rough += 0.04 * n2
    ya = np.abs(y)
    if name.startswith("Boom"):
        out = ya > cfg["BOOM_Y"]
        k = np.clip((s - 5.62) / 0.35, 0, 1) * np.exp(-np.maximum(s - 5.90, 0) / 1.3)         # dietro la bocca del soppressore, s 5.60; leggera: nelle foto del D non se ne vede una marcata
        soot = 0.28 * k * np.exp(-((h - 1.96 - 0.05 * (s - 5.6)) / (0.12 + 0.07 * np.maximum(s - 5.6, 0))) ** 2) * out
        col *= (1 - soot * (0.85 + 0.15 * n3))[:, None]
    if name.startswith("Sponson"):
        for gy, gh in cfg["GUNS"]:
            col *= (1 - 0.5 * np.exp(-((ya - gy) / 0.07) ** 2 - np.maximum(s - 4.2, 0) / 0.35))[:, None]


def danger(col, u, v, side=0.22):
    """triangolo unico del seggiolino eiettabile al montante centrale, punta in basso: fondo nero, DANGER lungo i tre lati nel colore di fondo [fig. 1-19, foto 155477 e
    Cherry Point 1984]. Lato 0.22 +-0.03 dalla foto, corpo delle lettere STIMA; le righe piccole al centro non si leggono in nessuna foto e non ci sono"""
    ap = side * 0.866
    inside = lambda q: (v < ap / 3 - q) & (np.abs(u) * 0.866 - v * 0.5 < ap / 3 - q)       # q = distanza dai lati
    col[inside(0) & ~inside(.033)] = INK
    for a in (0, 2 * np.pi / 3, -2 * np.pi / 3):
        x, w = u * np.cos(a) + v * np.sin(a), -u * np.sin(a) + v * np.cos(a)
        text(col, x, w - (ap / 3 - .0165), "DANGER", .022, GREEN, stroke=0.15, soft=0.0010)


def side_marks(col, side, s, h):
    """targa PROPELLER e cornici dei gradini: anche sui bordi dell'abitacolo (texture_paint.shade_d): la targa comincia subito sotto il finestrino fisso, sopra il bordo della fusoliera"""
    import details
    # PROPELLER in verticale, lettere dritte una sotto l'altra: targa nera, lettere del colore di fondo [foto 155477 e 155470]
    a, b, c, d = details.PROPELLER
    plate = (s > a) & (s < b) & (h > c) & (h < d)
    col[plate] = INK
    step = (d - c - .024) / 9
    for k, q in enumerate("PROPELLER"):
        text(col, side * (s - (a + b) / 2), h - (d - .012 - step * (k + .5)), q, step * .76, GREEN, stroke=0.15)
    if side < 0:                                     # cornici nere degli sportelli dei gradini, 10 mm [foto 155477]
        for a, b in details.STEPS:
            q = np.maximum(np.abs(s - a) - details.STEP_W / 2, np.abs(h - b) - details.STEP_H / 2)
            col[(q < 0) & (q > -.010)] = INK



def markings(name, col, s, y, h, nrm):
    import details
    side = 1.0 if y.mean() > 0 else -1.0
    if name.startswith("Boom") and side * nrm[1] < -0.5:       # foro sul fianco interno [foto 18 e 69; posto STIMA +-5 cm, funzione non trovata]
        col[np.hypot(s - 5.35, h - 1.72) < 0.015] = INK * 0.4
    r = side * nrm[1] > 0.5
    if name.startswith("Boom") and r:
        text(col, side * (s - 8.80), h - 2.31, "MARINES", 0.28, INK)        # dietro il modulo ALE-39, coccarda davanti [155489 nel 1990, 155499, 155494]
        low_star(col, s - 6.87, h - 2.20, 0.150)
    if name.startswith(("Fin_", "Rudder_")) and r:   # misure prese sulle foto di 155489, 155499 e 155494 (+-3 cm)
        text(col, side * (s - 11.16), h - 4.235, "55489", 0.26, INK)
        text(col, side * (s - 10.08), h - 3.035, "OV-10D", 0.05, INK)      # tutta sul fianco piano, dietro la curva del bordo d'attacco [foto 90]
        text(col, side * (s - 10.08), h - 2.950, "155489", 0.10, INK)
        # codice di reparto a cavallo della cerniera, lettere inclinate come la deriva: la prima in alto davanti a sinistra, in basso dietro a destra
        for c, (s0, h0) in zip("ER" if side > 0 else "RE", ((10.84, 3.72), (11.24, 3.37))):
            text(col, side * (s - s0 - 0.534 * (h - h0)), h - h0, c, 0.42, INK, stroke=0.21)
    if name == "Fuselage" and r:
        text(col, side * (s - 0.79), h - 1.38, "05", 0.25, INK, stroke=0.20)
        danger(col, side * (s - 2.77), h - 1.597)
        side_marks(col, side, s, h)
    if name == "Fuselage" and nrm[2] > 0.5:          # piastrine chiare sul dorso del muso
        q = (np.abs(s - .20) < .028) & (np.abs(np.abs(y) - .17) < .053)
        col[q] = col[q] * 0.5 + LIGHT * 0.5
    if name == "Dorsal_filler" and nrm[2] > 0.5:     # "HYDR RESERVOIR FILL" [OV-10D con ALQ-144, 1983]; verso di lettura STIMA
        for k, t in enumerate(("HYDR", "RESERVOIR", "FILL")):
            text(col, -(y - .30), -(s - 6.05) + .022 * (k - 1), t, 0.014, INK if col.mean() > .15 else LIGHT * .8)      # cade su una macchia nera
    if name in ("Fuselage", "CargoDoor") and nrm[1] < -0.5:         # fondo dell'incavo della maniglia del portellone
        a, b, c, d = HANDLE
        col[(s > a + .004) & (s < b - .004) & (h > c + .004) & (h < d - .004)] = DARK * 0.7
    if name == "Wing" and nrm[2] > 0.5:
        low_star(col, y - 3.62, -(s - 5.30), 0.26)
    if name == "Wing" and nrm[2] < -0.5:
        low_star(col, -(y + 3.62), -(s - 5.30), 0.26)
