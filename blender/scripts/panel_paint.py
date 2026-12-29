"""
Disegno dei pannelli dell'abitacolo. Qui i comandi di disegno vengono solo registrati; panel_raster.py (Python di sistema con
Pillow) li trasforma in colore, RoughMet e normali con caratteri veri e bordi puliti. Coordinate in pixel, riga 0 in basso.
"""
import json, math, os, shutil, subprocess

SIZE, SIZE_Y = 4096, 8192
SIZE2 = 4096                                        # secondo atlante: righe da SIZE_Y a SIZE_Y + SIZE2
# caratteri 5x7: li usa ancora texture_paint.py per le scritte dell'esterno
FONT = {
    "A": "01110 10001 10001 11111 10001 10001 10001", "B": "11110 10001 10001 11110 10001 10001 11110",
    "C": "01110 10001 10000 10000 10000 10001 01110", "D": "11110 10001 10001 10001 10001 10001 11110",
    "E": "11111 10000 10000 11110 10000 10000 11111", "F": "11111 10000 10000 11110 10000 10000 10000",
    "G": "01110 10001 10000 10111 10001 10001 01111", "H": "10001 10001 10001 11111 10001 10001 10001",
    "I": "01110 00100 00100 00100 00100 00100 01110", "J": "00111 00010 00010 00010 00010 10010 01100",
    "K": "10001 10010 10100 11000 10100 10010 10001", "L": "10000 10000 10000 10000 10000 10000 11111",
    "M": "10001 11011 10101 10101 10001 10001 10001", "N": "10001 11001 10101 10011 10001 10001 10001",
    "O": "01110 10001 10001 10001 10001 10001 01110", "P": "11110 10001 10001 11110 10000 10000 10000",
    "Q": "01110 10001 10001 10001 10101 10010 01101", "R": "11110 10001 10001 11110 10100 10010 10001",
    "S": "01111 10000 10000 01110 00001 00001 11110", "T": "11111 00100 00100 00100 00100 00100 00100",
    "U": "10001 10001 10001 10001 10001 10001 01110", "V": "10001 10001 10001 10001 10001 01010 00100",
    "W": "10001 10001 10001 10101 10101 11011 10001", "X": "10001 10001 01010 00100 01010 10001 10001",
    "Y": "10001 10001 01010 00100 00100 00100 00100", "Z": "11111 00001 00010 00100 01000 10000 11111",
    "0": "01110 10001 10011 10101 11001 10001 01110", "1": "00100 01100 00100 00100 00100 00100 01110",
    "2": "01110 10001 00001 00010 00100 01000 11111", "3": "11110 00001 00001 01110 00001 00001 11110",
    "4": "00010 00110 01010 10010 11111 00010 00010", "5": "11111 10000 11110 00001 00001 10001 01110",
    "6": "00110 01000 10000 11110 10001 10001 01110", "7": "11111 00001 00010 00100 01000 01000 01000",
    "8": "01110 10001 10001 01110 10001 10001 01110", "9": "01110 10001 10001 01111 00001 00010 01100",
    " ": "00000 00000 00000 00000 00000 00000 00000", ".": "00000 00000 00000 00000 00000 01100 01100",
    "-": "00000 00000 00000 11111 00000 00000 00000", "/": "00001 00001 00010 00100 01000 10000 10000",
    "%": "11001 11010 00010 00100 01000 01011 10011", "+": "00000 00100 00100 11111 00100 00100 00000",
}
WHITE = (0.86, 0.86, 0.82)
FACE = (0.045, 0.045, 0.047)
BEZEL = (0.10, 0.10, 0.105)
PANEL = (0.135, 0.138, 0.142)
SUB = (0.100, 0.102, 0.105)
RED = (0.75, 0.08, 0.05)
SWATCH = {"white": 0, "black": 1, "gray": 2, "red": 3, "yellow": 4, "orange": 5, "intgray": 6, "metal": 7, "bezel": 8, "knob": 9,
          "ivory": 10, "rubber": 11}
SWATCH_RGB = [(0.88, 0.88, 0.84), (0.07, 0.07, 0.072), (0.40, 0.41, 0.41), (0.62, 0.07, 0.05), (0.85, 0.66, 0.10),
              (0.90, 0.40, 0.05), (0.47, 0.49, 0.49), (0.60, 0.60, 0.61), (0.105, 0.105, 0.11), (0.085, 0.085, 0.088),
              (0.62, 0.61, 0.56), (0.06, 0.06, 0.06)]
SWATCH_RM = {"metal": (0.34, 0.85), "bezel": (0.42, 0.0), "knob": (0.45, 0.0), "white": (0.5, 0.0), "ivory": (0.48, 0.0), "rubber": (0.85, 0.0)}


class Canvas:
    def __init__(self):
        self.ops = []


def swatch_uv(name):
    """in frazioni di SIZE su entrambi gli assi: chi chiama moltiplica per SIZE e ottiene pixel"""
    return ((SWATCH[name] + 0.5) * 128.0 / SIZE, 64.0 / SIZE)


def text(img, cx, cy, s, cell, color=WHITE, rot=0.0):
    """scritta centrata; le maiuscole sono alte 7 * cell pixel"""
    if s:
        img.ops.append(["text", cx, cy, s, 7.0 * cell, list(color), rot])


def rect(img, x0, y0, x1, y1, color, border=0, bcolor=WHITE, radius=0, h=None, clean=False):
    img.ops.append(["rect", x0, y0, x1, y1, list(color), border, list(bcolor), radius, h, clean])


def circle(img, cx, cy, r, color, h=None, clean=True):
    img.ops.append(["circle", cx, cy, r, list(color), h, clean])


def line(img, x0, y0, x1, y1, w, color):
    img.ops.append(["line", x0, y0, x1, y1, w, list(color)])


class _Dist:
    def __lt__(self, r):
        return r


class _Sub:
    def __init__(self, img, cx, cy):
        self.a = (img, cx, cy)

    def __setitem__(self, r, color):
        circle(*self.a, r, color)


def _polar(img, cx, cy, R):
    """compatibilita' con il vecchio disegno a maschere: sub[d < r] = colore registra un cerchio"""
    return _Sub(img, cx, cy), _Dist(), None, None, None


def ray(img, cx, cy, a, r0, r1, w, color=WHITE):
    s, c = math.sin(math.radians(a)), math.cos(math.radians(a))
    line(img, cx + r0 * s, cy + r0 * c, cx + r1 * s, cy + r1 * c, w, color)


def dial(img, cx, cy, R, title="", labels=(), a0=-135.0, sweep=270.0, nmin=5, red=None, title2=""):
    """quadrante: angoli in gradi in senso orario da ore 12. labels: una per tacca principale."""
    circle(img, cx, cy, R, BEZEL)
    circle(img, cx, cy, R * 0.90, FACE)
    nmaj = max(len(labels) - 1, 1)
    for k in range(nmaj * nmin + 1):
        major = k % nmin == 0
        ray(img, cx, cy, a0 + sweep * k / (nmaj * nmin), R * (0.70 if major else 0.77), R * 0.86, R * (0.030 if major else 0.014))
    if red is not None:
        ray(img, cx, cy, a0 + sweep * red, R * 0.68, R * 0.88, R * 0.045, RED)
    n = len([x for x in labels if x])
    cell = R * (0.0275 if n <= 9 else 0.024) * (0.86 if max([len(x) for x in labels] + [0]) > 2 else 1.0)
    for k, lab in enumerate(labels):
        a = math.radians(a0 + sweep * k / nmaj)
        text(img, cx + R * 0.555 * math.sin(a), cy + R * 0.555 * math.cos(a), lab, cell)
    full = abs(sweep) >= 300 or a0 > -90
    text(img, cx, cy - R * (0.27 if full else 0.60), title, R * 0.0150)
    text(img, cx, cy + R * 0.25, title2, R * 0.0135)


def adi_card(img, cx, cy, R):
    """sfera dell'indicatore d'assetto: grigia sopra e nera sotto [STIMA dai modelli ARU della stessa epoca]"""
    img.ops.append(["half", cx, cy, R, [0.52, 0.55, 0.57], [0.05, 0.05, 0.052]])
    line(img, cx - R, cy, cx + R, cy, R * 0.022, WHITE)
    for a in (-60, -30, -20, -10, 0, 10, 20, 30, 60):
        ray(img, cx, cy, a, R * (0.82 if a % 30 == 0 else 0.88), R * 0.99, R * 0.024)
    for q in (1, 2, 3):
        for sg, col in ((1, (0.06, 0.06, 0.06)), (-1, WHITE)):
            w, y = R * (0.30 if q % 2 else 0.18) / 2, cy + sg * q * R * 0.17
            line(img, cx - w, y, cx + w, y, R * 0.013, col)
            if q % 2 == 0:
                text(img, cx - w - R * 0.10, y, str(q * 15), R * 0.010, col)
                text(img, cx + w + R * 0.10, y, str(q * 15), R * 0.010, col)
    text(img, cx - R * 0.45, cy + R * 0.42, "CLIMB", R * 0.0095, (0.06, 0.06, 0.06))
    text(img, cx - R * 0.45, cy - R * 0.42, "DIVE", R * 0.0095)


def adi_ball(img, x0, y0, w, h):
    """sviluppo della sfera d'assetto (360 x 180 gradi): grigia sopra, nera sotto, scala di beccheggio ogni 10 gradi [STIMA]"""
    g, cx, cy = h / 180.0, x0 + w / 2, y0 + h / 2
    rect(img, x0, cy, x0 + w, y0 + h, (0.52, 0.55, 0.57), clean=True)
    rect(img, x0, y0, x0 + w, cy, (0.05, 0.05, 0.052), clean=True)
    line(img, x0, cy, x0 + w, cy, 5, WHITE)
    for a in range(-80, 81, 5):
        if a == 0:
            continue
        col, half = ((0.06, 0.06, 0.06) if a > 0 else WHITE), g * (4 if a % 10 else 11 if a % 30 else 17)
        line(img, cx - half, cy + a * g, cx + half, cy + a * g, 3, col)
        if a % 10 == 0 and a % 30:
            for sg in (-1, 1):
                text(img, cx + sg * (half + 5 * g), cy + a * g, str(abs(a)), 2.3, col)
    text(img, cx - 24 * g, cy + 24 * g, "CLIMB", 2.3, (0.06, 0.06, 0.06))
    text(img, cx - 24 * g, cy - 24 * g, "DIVE", 2.3)


def hsi_card(img, cx, cy, R):
    circle(img, cx, cy, R, FACE)
    for k in range(72):
        ray(img, cx, cy, k * 5.0, R * (0.82 if k % 2 == 0 else 0.89), R * 0.97, R * 0.020)
    for k, lab in enumerate(("N", "3", "6", "E", "12", "15", "S", "21", "24", "W", "30", "33")):
        a = math.radians(k * 30.0)
        text(img, cx + R * 0.67 * math.sin(a), cy + R * 0.67 * math.cos(a), lab, R * (0.027 if len(lab) == 1 else 0.022), rot=k * 30.0)


def screws(img, x0, y0, x1, y1, inset=26, r=9):
    pass                                            # le viti sono geometria


def switch(img, cx, cy, label, cell=3, up=True, sc=1.0, lever=True):
    circle(img, cx, cy, 21 * sc, (0.06, 0.06, 0.062))
    text(img, cx, cy - 44 * sc, label, cell * 1.3)


def lamp(img, x0, y0, x1, y1, label, color, cell=3):
    """spia spenta: vetrino scuro con la scritta appena leggibile, tinta del colore che avrebbe accesa"""
    r, g, b = color
    glass = (0.075 + 0.10 * r, 0.075 + 0.085 * g, 0.075 + 0.05 * b)
    legend = (0.20 + 0.52 * r, 0.20 + 0.50 * g, 0.20 + 0.45 * b)
    rect(img, x0, y0, x1, y1, glass, border=3, bcolor=(0.19, 0.19, 0.19), clean=True)
    text(img, (x0 + x1) / 2, (y0 + y1) / 2, label, cell, legend)


def raster(img, tex_dir, work, wear=(), ball=(0, 0, 0, 0), unlit=()):
    """disegna i comandi registrati: ov10d_cpt_panel, _roughmet, _normal e il materiale della vasca ov10d_cpt_tub*"""
    path = os.path.join(work, "pannelli_disegno.json")
    with open(path, "w", encoding="utf8") as f:
        json.dump(dict(w=SIZE, h=SIZE_Y + SIZE2, split=SIZE_Y, wear=list(wear), names=list(SWATCH), rm=[SWATCH_RM.get(n, (0.6, 0.0)) for n in SWATCH], panel=PANEL, swatches=SWATCH_RGB, swatch_rm=[SWATCH_RM.get(n, (0.6, 0.0)) for n in SWATCH],
                       ops=img.ops, ball=list(ball), unlit=[list(u) for u in unlit]), f)
    py = os.environ.get("OV10_PYTHON") or shutil.which("python")
    env = {k: v for k, v in os.environ.items() if not k.startswith("PYTHON")}
    here = os.path.dirname(os.path.abspath(__file__))
    jobs = [subprocess.Popen([py, os.path.join(here, s), path, tex_dir], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=env) for s in ("panel_raster.py", "parts_raster.py")]
    for s, j in zip(("panel_raster.py", "parts_raster.py"), jobs):
        print(s, j.communicate()[0][-2500:])
    if any(j.returncode for j in jobs):
        raise RuntimeError("disegno delle texture non riuscito")
