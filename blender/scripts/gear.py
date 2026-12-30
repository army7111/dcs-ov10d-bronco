"""
Carrello dell'OV-10D: gambe, ruote, vani e portelli. Chiamato da build_exterior.py.

Fonti:
  - NR70H-570 (DTIC AD0729685): schemi cinematici pag. 4-10 e 4-16; assi ruota sul trittico A3-3 (principale FS 214.42 WP -53.44 statico,
    anteriore 74.83 / -48.1; bordo d'attacco alare FS 166.07 = 187.88 - 21.81), ruotati di 3 gradi: le stazioni corrono lungo la fusoliera,
    s lungo la corda, che a terra e' parallela al suolo. Corse della ruota 0.442 e 0.420 m; pneumatici 29x11-10 e 7.50x10.
  - NATOPS OV-10D fig. 1-6: passo 11 ft 7.5 in, carreggiata 14 ft 10 in; fig. 1-1: ruota principale retratta a s 6.17, vano fino a 6.73.
  - Foto su Wikimedia Commons (solo confronto visivo): OV-10B 99+16 a Hermeskeil, OV-10D 155494 e 155472.
  - Foto dell'OV-10D 155494 su net-maquettes.com (walk around, solo confronto visivo): forcelle, manovella, freno, vani, portelli, lamine.
Principale: il montante a Y scende in avanti e finisce in una forcella che abbraccia il braccio; il braccio porta la ruota all'indietro; ammortizzatore e
controvento stanno dietro il montante, su una manovella imperniata fra i bracci della Y [foto 25, 55, 57, 76]. Che la manovella giri verso coda e che
l'ammortizzatore, rigido, ripieghi cosi' il braccio e' una DEDUZIONE: con i perni di fig. 4-16 porta la ruota dove la disegna la fig. 1-1 (s 6.17).
Lo stelo cromato sta in alto, la canna sul braccio [NATOPS fig. 1-24 J].
Anteriore: gamba quasi verticale, biscottino davanti, forcella incernierata al biscottino.
Sterzo: 55 gradi per lato [NATOPS 1-33], argomento 2, +1 = ruota a sinistra: lo scrive DCS, negativo quando si gira a destra [z_rullaggio, 29/12/2026]: collare, biscottino, forcella e ruota girano attorno all'asse della gamba.
STIME: diametri dei tubi, posizione dei perni dentro la cellula, controvento anteriore telescopico, tempi del ripiegamento, misure prese a occhio dalle foto (+-1-3 cm).

Pose: rotazioni a zero = carrello giu', ammortizzatore esteso. Argomenti DCS: gambe 0/5/3, ammortizzatori 1/6/4, ruote 101/102/103, sterzo 2.
"""
from math import sin, cos, pi, radians, degrees, atan2, hypot, sqrt, acos
from mathutils import Vector, Matrix
import bpy, bmesh

# (s, h) in metri; h = 0 e' il suolo con l'aereo fermo a terra. SAG e STROKE devono coincidere con OV-10D.lua e Suspension.lua:
# DCS fa compiere alla ruota STROKE, e a terra l'ammortizzatore e' compresso di SAG.
# axle = asse ruota da fermo a 5315 kg; SAG calcolato da fm/test/gear.cpp [STIMA +-0.06: sul trittico 0.36 e 0.35].
# R = quota dell'asse a terra, cioe' il raggio della gomma schiacciata dal peso: e' quello del modello di volo e della collisione. RV = raggio disegnato, a gomma
# scarica: 29x11 e 7.50x10 [NATOPS 1-56; 0.61 m di diametro per la seconda: misura di catalogo]. A terra il disegno entra nel suolo di RV - R, come lo schiacciamento vero.
# W: il 29x11 e' largo 0.279 al massimo; 0.274 per passare fra i bordi del taglio, che dietro si stringe.
MAIN = dict(axle=(5.729, 0.330), y=2.26, R=0.330, RV=0.368, W=0.137, SAG=0.317, STROKE=0.442)
NOSE = dict(axle=(2.180, 0.290), y=0.0, R=0.290, RV=0.307, W=0.095, SAG=0.309, STROKE=0.420)
BAY_W = .26                                          # semilarghezza del vano principale sopra la soglia
MARKS = {}                                           # dove texture_paint.py dipinge fasce e targhetta, riempito da main_gear
STEPS = [i / 20 for i in range(21)]


def sub(a, b): return (a[0] - b[0], a[1] - b[1])
def add(a, b): return (a[0] + b[0], a[1] + b[1])
def dist(a, b): return hypot(a[0] - b[0], a[1] - b[1])


def phi(v):
    """angolo di un vettore (ds, dh), crescente con la rotazione positiva attorno all'asse Y di Blender"""
    return degrees(atan2(-v[0], v[1]))


def rot(p, c, deg):
    x, z = -(p[0] - c[0]), p[1] - c[1]
    a = radians(deg)
    return (c[0] - (x * cos(a) + z * sin(a)), c[1] - x * sin(a) + z * cos(a))


def wrap(d): return (d + 180) % 360 - 180


def circles(a, ra, b, rb, front):
    """intersezione di due cerchi; front = quella con s minore"""
    d = dist(a, b)
    u = ((b[0] - a[0]) / d, (b[1] - a[1]) / d)
    x = (ra * ra - rb * rb + d * d) / (2 * d)
    y = sqrt(max(ra * ra - x * x, 0))
    c = [(a[0] + u[0] * x - u[1] * y * k, a[1] + u[1] * x + u[0] * y * k) for k in (1, -1)]
    return min(c) if front else max(c)


def se(v, k): return (abs(v) ** k) * (1 if v >= 0 else -1)                       # potenza col segno: arrotonda o squadra i contorni


def catm(p, i, t):
    """Catmull-Rom fra p[i] e p[i + 1], componente per componente"""
    a, b, c, d = p[max(i - 1, 0)], p[i], p[i + 1], p[min(i + 2, len(p) - 1)]
    return [.5 * (2 * q1 + (q2 - q0) * t + (2 * q0 - 5 * q1 + 4 * q2 - q3) * t * t + (3 * q1 - q0 - 3 * q2 + q3) * t ** 3) for q0, q1, q2, q3 in zip(a, b, c, d)]


def floor_at(g, s, y):
    """quota della griglia g[riga][colonna] = (s, y, h) nel punto (s, y)"""
    a, b = next(((a, b) for a, b in zip(g, g[1:]) if s <= b[0][0]), (g[-2], g[-1]))
    t = (s - a[0][0]) / (b[0][0] - a[0][0])
    row = [tuple(p + (q - p) * t for p, q in zip(u, v)) for u, v in zip(a, b)]
    c, d = next(((c, d) for c, d in zip(row, row[1:]) if min(c[1], d[1]) <= y <= max(c[1], d[1])), (row[0], row[1]))
    return c[2] + (d[2] - c[2]) * (y - c[1]) / (d[1] - c[1])


def hull2(circ, n=18):
    """involucro convesso di piu' cerchi ((s, h), raggio)"""
    pts = sorted({(round(c[0] + r * cos(2 * pi * i / n), 6), round(c[1] + r * sin(2 * pi * i / n), 6)) for c, r in circ for i in range(n)})
    def half(pp):
        o = []
        for p in pp:
            while len(o) > 1 and (o[-1][0] - o[-2][0]) * (p[1] - o[-2][1]) - (o[-1][1] - o[-2][1]) * (p[0] - o[-2][0]) <= 1e-10:
                o.pop()
            o.append(p)
        return o[:-1]
    return half(pts) + half(pts[::-1])


def solve(f, lo, hi):
    a = f(lo)
    for _ in range(60):
        m = (lo + hi) / 2
        if (f(m) > 0) == (a > 0):
            lo = m
        else:
            hi = m
    return (lo + hi) / 2


class Mesh:
    """raccoglie piu' solidi in un oggetto solo; punti (s, y, h)"""
    def __init__(self, X): self.X, self.v, self.f = X, [], []

    def rings(self, rings, closed=False, caps=True):
        n, o = len(rings[0]), len(self.v)
        for r in rings:
            self.v += r
        m = len(rings)
        for k in range(m if closed else m - 1):
            a, b = o + k * n, o + ((k + 1) % m) * n
            self.f += [(a + i, a + (i + 1) % n, b + (i + 1) % n, b + i) for i in range(n)]
        if caps and not closed:
            self.f += [tuple(range(o, o + n)), tuple(range(o + (m - 1) * n, o + m * n))]
        return self

    def tube(self, a, b, prof, n=16):
        """a, b = (s, y, h); prof = raggio, oppure [(frazione della lunghezza, raggio), ...]"""
        a, b = self.X.P(*a), self.X.P(*b)
        if not isinstance(prof, (list, tuple)):
            prof = [(0, prof), (1, prof)]
        w = (b - a).normalized()
        u = w.cross(Vector((0, 1, 0)) if abs(w.y) < 0.9 else Vector((1, 0, 0))).normalized()
        t = w.cross(u)
        return self.rings([[a + (b - a) * k + (u * cos(2 * pi * i / n) + t * sin(2 * pi * i / n)) * r for i in range(n)] for k, r in prof])

    def lathe(self, c, y, prof, sd, n=36, closed=True):
        """solido di rotazione attorno all'asse ruota; prof = [(raggio, distanza dal piano ruota verso l'esterno), ...]"""
        P = self.X.P
        return self.rings([[P(c[0] + r * cos(2 * pi * i / n), y + sd * d, c[1] + r * sin(2 * pi * i / n)) for i in range(n)]
                           for r, d in prof], closed=closed)

    def plate(self, poly, y0, y1):
        """sagoma nel piano (s, h) estrusa tra y0 e y1"""
        P = self.X.P
        return self.rings([[P(s, y, h) for s, h in poly] for y in (y0, y1)])

    def link(self, a, b, ra, rb, y0, y1, n=8):
        """biella: due occhielli e le tangenti"""
        f = atan2(b[1] - a[1], b[0] - a[0])
        pts = [(a[0] + ra * cos(f + pi / 2 + pi * i / n), a[1] + ra * sin(f + pi / 2 + pi * i / n)) for i in range(n + 1)]
        pts += [(b[0] + rb * cos(f - pi / 2 + pi * i / n), b[1] + rb * sin(f - pi / 2 + pi * i / n)) for i in range(n + 1)]
        return self.plate(pts, y0, y1)

    def pin(self, c, y0, y1, r, n=14): return self.tube((c[0], y0, c[1]), (c[0], y1, c[1]), r, n)

    def hull(self, circ, y0, y1, n=18): return self.plate(hull2(circ, n), y0, y1)

    def turned(self, a, u, prof, n=20, closed=False, caps=True):
        """solido di rotazione: a = origine (s, y, h), u = asse unitario (ds, dy, dh), prof = [(distanza lungo l'asse, raggio), ...]; puo' tornare indietro (fori ciechi)"""
        a, w = self.X.P(*a), Vector((-u[0], u[1], u[2])).normalized()
        p = w.cross(Vector((0, 1, 0)) if abs(w.y) < .9 else Vector((1, 0, 0))).normalized()
        q = w.cross(p)
        return self.rings([[a + w * d + (p * cos(2 * pi * i / n) + q * sin(2 * pi * i / n)) * r for i in range(n)] for d, r in prof], closed=closed, caps=caps)

    def ring3(self, c, u, R, r, n=20, k=8):
        """anello (toro) di raggio medio R e tondino r, asse u"""
        return self.turned(c, u, [(r * sin(2 * pi * i / k), R + r * cos(2 * pi * i / k)) for i in range(k)], n, closed=True)

    def pipe(self, pts, r, n=6, sub=6):
        """tubo o flessibile curvo per i punti (s, y, h): spline, sezione trasportata senza torsioni. r = raggio, o due raggi alternati (corrugato)"""
        q = [Vector(self.X.P(*catm(pts, i, k / sub))) for i in range(len(pts) - 1) for k in range(sub)] + [Vector(self.X.P(*pts[-1]))]
        w = (q[1] - q[0]).normalized()
        u = w.cross(Vector((0, 0, 1)) if abs(w.z) < .9 else Vector((1, 0, 0))).normalized()
        rings = []
        for i, c in enumerate(q):
            w = (q[min(i + 1, len(q) - 1)] - q[max(i - 1, 0)]).normalized()
            u = (u - w * u.dot(w)).normalized()
            t = w.cross(u)
            rings.append([c + (u * cos(2 * pi * j / n) + t * sin(2 * pi * j / n)) * (r[i % 2] if isinstance(r, tuple) else r) for j in range(n)])
        return self.rings(rings)

    def box(self, c, half, up3=(1, 0, 0), bev=.003):
        """scatola smussata: c = centro, half = semilati (lungo up3, y, terzo asse), up3 nel piano (s, h)"""
        c, u = self.X.P(*c), Vector((-up3[0], 0, up3[2])).normalized()
        v = Vector((0, 1, 0))
        t = u.cross(v)
        a, b, d = half
        e = min(bev, a * .5, b * .5, d * .5)
        def sec(k, z):
            A, B = a - k, b - k
            return [c + u * x + v * y + t * z for x, y in ((-A + e, -B), (A - e, -B), (A, -B + e), (A, B - e), (A - e, B), (-A + e, B), (-A, B - e), (-A, -B + e))]
        return self.rings([sec(e, -d), sec(0, -d + e), sec(0, d - e), sec(e, d)])

    def sheet(self, g, tf, thick):
        """lamiera sulla griglia g[riga][colonna] = (s, y, h), spessore verso l'alto; tf: trasformazione dei punti"""
        n, m, o = len(g[0]), len(g), len(self.v)
        self.v += [self.X.P(*tf((s, y, h + k * thick))) for k in (0, 1) for row in g for s, y, h in row]
        q = lambda k, r, c: o + k * m * n + r * n + c
        f = [(q(k, r, c), q(k, r, c + 1), q(k, r + 1, c + 1), q(k, r + 1, c)) for k in (0, 1) for r in range(m - 1) for c in range(n - 1)]
        edge = [(0, c) for c in range(n)] + [(r, n - 1) for r in range(1, m)] + [(m - 1, c) for c in range(n - 2, -1, -1)] + [(r, 0) for r in range(m - 2, 0, -1)]
        self.f += f + [(q(0, *a), q(0, *b), q(1, *b), q(1, *a)) for a, b in zip(edge, edge[1:] + edge[:1])]
        return self

    def lips(self, g, tf, k0, k1, w):
        """bordo rialzato lungo tutto il contorno della griglia: da k0 a k1 sopra la lamiera, spesso w verso l'interno"""
        n, m = len(g[0]), len(g)
        cy = sum(p[1] for r in g for p in r) / (n * m)
        sg = 1 if g[0][-1][1] > g[0][0][1] else -1
        rows = []
        inner = lambda r, c, w: (g[r][c][0] + (w if r == 0 else -w if r == m - 1 else 0), g[r][c][1] + (w * sg if c == 0 else -w * sg if c == n - 1 else 0), g[r][c][2])
        edge = [(0, c) for c in range(n)] + [(r, n - 1) for r in range(1, m)] + [(m - 1, c) for c in range(n - 2, -1, -1)] + [(r, 0) for r in range(m - 2, 0, -1)]
        for r, c in edge:
            (s, y, h), (s2, y2, h2) = inner(r, c, .0004), inner(r, c, w)          # staccato di 0.4 mm: solidi separati, normali giuste
            rows.append([self.X.P(*tf(p)) for p in ((s, y, h + k0), (s, y, h + k1), (s2, y2, h2 + k1), (s2, y2, h2 + k0))])
        return self.rings(rows, closed=True)

    def out(self, name, material, smooth=35, frame=None):
        o = self.X.new_object(name, self.v, self.f, material, smooth_angle=smooth, frame=frame)
        # il ricalcolo di Blender a volte rovescia i solidi di rotazione cavi (i cerchi): in DCS si vedrebbero da dentro. Ogni solido chiuso con volume negativo si gira
        bm = bmesh.new()
        bm.from_mesh(o.data)
        todo = set(bm.faces)
        flip = []
        while todo:
            isl, st = [], [todo.pop()]
            while st:
                f = st.pop()
                isl.append(f)
                for g in {g for e in f.edges for g in e.link_faces} & todo:
                    todo.discard(g)
                    st.append(g)
            c = isl[0].verts[0].co.copy()
            if sum((f.calc_center_median() - c).dot(f.normal) * f.calc_area() for f in isl) < 0 and all(len(e.link_faces) == 2 for f in isl for e in f.edges):
                flip += isl
        if flip:
            bmesh.ops.reverse_faces(bm, faces=flip)
            bm.to_mesh(o.data)
        bm.free()
        return o


def node(X, name, at, y, children, *anims):
    """un vuoto per ogni animazione, uno dentro l'altro, tutti nello stesso perno. anims = (argomento, {valore: gradi}), dal piu' esterno"""
    e = None
    for k, (arg, keys) in reversed(list(enumerate(anims))):
        nm = name if k == 0 else f"{name}_{k}"
        e = X.pivot_group(nm, X.P(at[0], y, at[1]), children if e is None else [e])
        X.animate(e, arg, nm, keys)
    return e


def wheel(X, name, c, y, sd, R, W, rim, M, main=True):
    """pneumatico, cerchio e bulloni. sd = lato esterno (+1 sinistra). R, W = gomma scarica; rim = raggio del tallone.
    main: quattro scanalature e cerchio a catino [foto 76, 89]; altrimenti tre scanalature [NATOPS fig. 1-24]"""
    H, sh = R - rim, W * (.80 if main else .66)
    half = [(rim, W * .66), (rim + .016, W * .80), (rim + H * .22, W * .94), (rim + H * .45, W), (rim + H * .66, W * .97), (rim + H * .82, W * .90)]
    crown = lambda d: R - (.016 if main else .012) * (d / sh) ** 2
    half += [(crown(sh) - .004, sh + .004)]
    if main:
        cuts, gw, gd = ((.099, .003), (.043, .003)), .003, .008                 # 6 mm di larghezza, 8 di profondita'
    else:
        cuts, gw, gd = ((W * .30, .004),), .004, .010
    tread = []
    for g, w_ in cuts:
        tread += [(crown(g) , g + w_ + .001), (R - gd - .002, g + w_ - .001), (R - gd - .002, g - w_ + .001), (crown(g), g - w_ - .001)]
    if not main:
        tread += [(R, .005), (R - .010, .003)]
    prof = half + tread
    prof += [(r, -d) for r, d in reversed(prof)]
    tyre = Mesh(X).lathe(c, y, prof, sd, n=56).out(name, M["dark"])
    w = W * .66
    d = Mesh(X)
    if main:
        # labbro da 315 mm, catino profondo 5 cm, anello, cupola parapolvere con 3 viti; dentro resta la sede del pacco dischi
        r = Mesh(X).lathe(c, y, [(rim - .003, w - .010), (.1575, w - .002), (.1575, w + .004), (.152, w + .006), (.1355, w + .004), (.1335, w - .004), (.128, w - .040), (.120, w - .050), (.098, w - .050), (.086, w - .040),
                                 (.056, w - .030), (.0525, w - .024), (.0525, w - .014), (.045, w - .012), (.044, w - .002), (.034, w + .010), (.018, w + .017), (.001, w + .018),
                                 (.001, w - .066), (.120, w - .066), (.130, w - .074), (.134, -w - .004), (.1575, -w - .004), (.1575, -w + .002), (rim - .003, -w + .010)], sd, n=36)
        for i in range(10):
            a = 2 * pi * i / 10 + .2
            d.pin((c[0] + .109 * cos(a), c[1] + .109 * sin(a)), y + sd * (w - .052), y + sd * (w - .040), .009, 6)
        for i in range(3):
            a = 2 * pi * i / 3 + .5
            r.pin((c[0] + .038 * cos(a), c[1] + .038 * sin(a)), y + sd * (w - .004), y + sd * (w + .009), .0045, 8)
        a = .2 + pi / 10
        q = lambda k: (c[0] + k * cos(a), c[1] + k * sin(a))
        d.tube((q(.124)[0], y + sd * (w - .046), q(.124)[1]), (q(.120)[0], y + sd * (w - .016), q(.120)[1]), .005, 8)          # valvola
    else:
        r = Mesh(X).lathe(c, y, [(rim + .010, w + .004), (rim + .010, w - .008), (rim - .012, w - .016), (rim - .020, w * .35), (rim * .50, w * .25),
                                 (rim * .42, w * .62), (rim * .30, w * .72), (.002, w * .72), (.002, -w * .2), (rim * .8, -w * .2),
                                 (rim - .008, -w), (rim + .010, -w), (rim + .003, 0)], sd, n=36)
        for i in range(8):
            a = 2 * pi * i / 8 + .2
            q = (c[0] + rim * .68 * cos(a), c[1] + rim * .68 * sin(a))
            (r if i % 2 else d).tube((q[0], y + sd * w * .15, q[1]), (q[0], y + sd * w * (.45 if i % 2 else .34), q[1]), .009 if i % 2 else .013, 8)
    return [tyre, r.out("GearWhite_rim_" + name, M["body"]), d.out("GearDark_rim_" + name, M["dark"])]


def skin(X, stations, y0, n_pts, s0, s1, ia, ib):
    """griglia dei punti della superficie (loft) tra le stazioni s0..s1 e gli indici ia..ib"""
    al = []
    for s, top, bot, w, e, *lo in X.resample(stations, 4):
        pts = X.superellipse(n_pts, max(w, .004), (top - bot) / 2, max(e, 2.0), *lo)
        al.append([(s, y0 + pts[i][0], (top + bot) / 2 + pts[i][1]) for i in range(ia, ib + 1)])
    def at(s):                                       # bordi anche tra una stazione e l'altra
        a, b = next((a, b) for a, b in zip(al, al[1:]) if a[0][0] - 1e-6 <= s <= b[0][0] + 1e-6)
        k = (s - a[0][0]) / (b[0][0] - a[0][0])
        return [tuple(u + (v - u) * k for u, v in zip(p, q)) for p, q in zip(a, b)]
    return [at(s0)] + [g for g in al if s0 + .004 < g[0][0] < s1 - .004] + [at(s1)]


def panel(X, name, grid, material, tf=lambda p: p, thick=.012, frame=None):
    """portello che riprende la superficie: griglia piu' spessore verso l'alto. tf: trasformazione dei punti (s, y, h)"""
    n, m = len(grid[0]), len(grid)
    v = [X.P(*tf((s, y, h + k * thick))) for k in (0, 1) for row in grid for s, y, h in row]
    q = lambda k, r, c: k * m * n + r * n + c
    f = [(q(k, r, c), q(k, r, c + 1), q(k, r + 1, c + 1), q(k, r + 1, c)) for k in (0, 1) for r in range(m - 1) for c in range(n - 1)]
    edge = [(0, c) for c in range(n)] + [(r, n - 1) for r in range(1, m)] + [(m - 1, c) for c in range(n - 2, -1, -1)] + [(r, 0) for r in range(m - 2, 0, -1)]
    f += [(q(0, *a), q(0, *b), q(1, *b), q(1, *a)) for a, b in zip(edge, edge[1:] + edge[:1])]
    if frame is None:
        return X.new_object(name, v, f, material)
    inv = frame.inverted()
    return X.new_object(name, [inv @ p for p in v], f, material)


def swing_door(X, name, grid, hinge, material, arg, keys, thick=.012, pans=0):
    """portello incernierato sul bordo della griglia (hinge = 0 primo indice, -1 ultimo). pans: bugne nella faccia interna"""
    a, b = X.P(*grid[0][hinge]), X.P(*grid[-1][hinge])
    if pans:                                         # il bordo e' curvo, l'asse diritto: passa 8 mm sopra il punto piu' alto, cosi' il portello aperto si sposta in fuori, non verso la ruota
        k = lambda p: (p.x - a.x) / (b.x - a.x)
        up_ = max(p.z - (a.z + (b.z - a.z) * k(p)) for p in (X.P(*r[hinge]) for r in grid)) + .008
        a, b = a + Vector((0, 0, up_)), b + Vector((0, 0, up_))
    u = (a - b).normalized()
    v = Vector((0, 0, 1)).cross(u).normalized()
    fr = Matrix((u, v, u.cross(v))).transposed().to_4x4()
    fr.translation = a
    if pans:
        m = pan_door(X, grid, hinge, thick, pans)
        so = 1 if grid[0][hinge][1] > grid[0][-1 - hinge if hinge == 0 else 0][1] else -1
        m.pipe([(p[0], p[1] + so * .004, p[2] + .001) for p in (r[hinge] for r in grid)], .005, 8, 1)          # cerniera a pianoforte
        inv = fr.inverted()
        m.v = [inv @ Vector(p) for p in m.v]
        o = m.out(name, material)
    else:
        o = panel(X, name, grid, material, thick=thick, frame=fr)
    e = bpy.data.objects.new(name + "_hinge", None)
    bpy.context.scene.collection.objects.link(e)
    e.matrix_world = fr
    o.parent = e
    X.animate(o, arg, name, keys, axis=0)
    return o


def pan_door(X, grid, hinge, thick, pans):
    """portello scatolato in un solido solo: pelle liscia fuori, dentro un telaio alto 14 mm col bordo smussato e le bugne profonde 10 mm
    [155472, 155494 foto 18, 69, 76: quattro per portello, passo 0.36, 0.22 x 0.13, raggio 0.04]"""
    g = [list(r) if hinge == 0 else list(r)[::-1] for r in grid]
    s0, s1, n = g[0][0][0], g[-1][0][0], len(g[0])
    L, Wd = s1 - s0, abs(g[0][-1][1] - g[0][0][1])
    def S(u, v, k):                                  # u da davanti a dietro, v dalla cerniera al bordo libero, k = quota sopra la pelle
        s = s0 + L * u
        i = next((i for i in range(len(g) - 1) if s <= g[i + 1][0][0] + 1e-9), len(g) - 2)
        t = (s - g[i][0][0]) / (g[i + 1][0][0] - g[i][0][0])
        j = min(int(v * (n - 1)), n - 2)
        f = v * (n - 1) - j
        p = [sum(c * q[w] for c, q in (((1 - t) * (1 - f), g[i][j]), ((1 - t) * f, g[i][j + 1]), (t * (1 - f), g[i + 1][j]), (t * f, g[i + 1][j + 1]))) for w in range(3)]
        return X.P(p[0], p[1], p[2] + k)
    m, top = Mesh(X), .014
    eu, v0, v1 = .030 / L, .030 / Wd, 1 - .030 / Wd
    da, db = (-1, -.7, 0, .7, 1), (-1, -.5, .5, 1)
    cu = [eu + (1 - 2 * eu) * (i + .5) / pans for i in range(pans)]
    hu = (1 - 2 * eu) / pans / 2
    U = [0] + [cu[0] - hu] + [c + hu * a for c in cu for a in da[1:]] + [1]
    V = [0] + [(v0 + v1) / 2 + (v1 - v0) / 2 * b for b in db] + [1]
    ids = {}
    def vid(key, p):
        if key not in ids:
            ids[key] = len(m.v)
            m.v.append(p)
        return ids[key]
    nu, nv = len(U), len(V)
    A = lambda i, j: vid(("o", i, j), S(U[i], V[j], 0))                          # pelle
    B = lambda i, j: vid(("i", i, j), S(U[i], V[j], thick if i in (0, nu - 1) or j in (0, nv - 1) else top))
    m.f += [(A(i, j), A(i + 1, j), A(i + 1, j + 1), A(i, j + 1)) for i in range(nu - 1) for j in range(nv - 1)]
    m.f += [(B(i, j), B(i + 1, j), B(i + 1, j + 1), B(i, j + 1)) for i in range(nu - 1) for j in range(nv - 1) if i in (0, nu - 2) or j in (0, nv - 2)]
    edge = [(0, j) for j in range(nv)] + [(i, nv - 1) for i in range(1, nu)] + [(nu - 1, j) for j in range(nv - 2, -1, -1)] + [(i, 0) for i in range(nu - 2, 0, -1)]
    m.f += [(A(*a), A(*b), B(*b), B(*a)) for a, b in zip(edge, edge[1:] + edge[:1])]
    vm = (v0 + v1) / 2
    for k, c in enumerate(cu):
        i0 = 1 + 4 * k
        loop = [(i0 + i, 1) for i in range(4)] + [(i0 + 4, 1 + j) for j in range(3)] + [(i0 + 4 - i, 4) for i in range(4)] + [(i0, 4 - j) for j in range(3)]
        rings = [[B(*q) for q in loop]]
        for hs, hv, r, kk in ((.110, .062, .040, top), (.101, .053, .034, .0045)):
            ring = []
            for i, j in loop:
                q = (da[i - i0] * hs, db[j - 1] * hv)
                e = (max(-hs + r, min(hs - r, q[0])), max(-hv + r, min(hv - r, q[1])))
                d = hypot(q[0] - e[0], q[1] - e[1])
                q = (e[0] + (q[0] - e[0]) / d * r, e[1] + (q[1] - e[1]) / d * r) if d else q
                ring.append(vid((k, kk, i, j), S(c + q[0] / L, vm + q[1] / Wd, kk)))
            rings.append(ring)
        for a, b in zip(rings, rings[1:]):
            m.f += [(a[i], a[(i + 1) % 14], b[(i + 1) % 14], b[i]) for i in range(14)]
        m.f.append(tuple(rings[-1]))
    return m


def hinge_strip(X, name, g, material):
    """nastro fisso sulla trave lungo i due bordi del taglio: il taglio e' curvo e la cerniera diritta, senza si vede luce sopra il portello aperto"""
    m = Mesh(X)
    for c, sg in ((0, 1 if g[0][0][1] > g[0][-1][1] else -1), (-1, 1 if g[0][-1][1] > g[0][0][1] else -1)):
        (sa, _, ha), (sb, _, hb) = g[0][c], g[-1][c]
        rows = []
        for r in g:
            s, y, h = r[c]
            lo = min(h, ha + (hb - ha) * (s - sa) / (sb - sa)) - .003
            rows.append([X.P(s, y + sg * a, b) for a, b in ((.0055, lo), (.0080, lo), (.0080, h + .014), (.0055, h + .014))])
        m.rings(rows)
    return m.out(name, material)


def bay_main(X, side, sy, by, boom, M):
    """vano principale: pareti, cielo sotto l'ala, ordinate, batteria, scatola, traversa, tubi, telo [foto 22-24, 26-37; fig. 1-1 n. 46]. Misure STIMA +-3 cm.
    La batteria sta 11 cm piu' in alto del disegno: a carrello su li' sotto passano la manovella e la testa dell'ammortizzatore"""
    sk = skin(X, boom, by, 40, 4.5, 7.0, BOOM_I[0], BOOM_I[0])                   # sul bordo del taglio, piu' alto della mezzeria: le pareti non spuntano sotto la pelle
    def low(s):
        a, b = next((a[0], b[0]) for a, b in zip(sk, sk[1:]) if a[0][0] - 1e-6 <= s <= b[0][0] + 1e-6)
        return a[2] + (b[2] - a[2]) * (s - a[0]) / (b[0] - a[0]) + .010
    sky = ((4.9, 2.314), (5.2, 2.320), (5.4, 2.330), (5.6, 2.344), (5.8, 2.360), (6.0, 2.378), (6.2, 2.396), (6.4, 2.402), (6.9, 2.402))      # 1 cm sotto la pelle dell'ala
    top = lambda s: next(a[1] + (b[1] - a[1]) * (s - a[0]) / (b[0] - a[0]) for a, b in zip(sky, sky[1:]) if s <= b[0])
    st = [4.90, BOOM_CUT[0], 5.2, 5.4, 5.6, 5.8, 6.0, 6.2, 6.4, BOOM_CUT[2]]
    hw, W_ = .206, BAY_W
    rows = [[X.P(s, by + k * a, h) for k, a, h in ((-1, hw, low(s)), (-1, hw, low(s) + .050), (-1, W_, low(s) + .056), (-1, W_, top(s) - .03), (-1, W_ - .03, top(s)),
                                                  (1, W_ - .03, top(s)), (1, W_, top(s) - .03), (1, W_, low(s) + .056), (1, hw, low(s) + .050), (1, hw, low(s)))] for s in st]
    n = len(rows[0])
    v = [p for r in rows for p in r]
    f = [(i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j) for i in range(len(rows) - 1) for j in range(n - 1)]
    f += [tuple(range(n)), tuple(range((len(rows) - 1) * n, len(rows) * n))]
    c, out = X.P(5.85, by, 1.95), []
    for q in f:                                      # facce verso l'interno; il gradino sopra la soglia guarda in su
        nn = newell([v[i] for i in q])               # normale del poligono intero: i primi tre vertici delle due testate cadono sullo spigolo concavo del gradino
        out.append(q if nn.dot(c - v[q[0]]) > 0 else tuple(reversed(q)))
    X.new_object(f"GearBay_{side}", v, out, M["body"], recalc=False)
    Y = lambda d: by + sy * d                        # d > 0 verso fuori
    m = Mesh(X)
    for s in (5.36, 5.71, 6.06, 6.41):               # ordinate a C
        for k in (-1, 1):
            a, b, e = k * W_, k * (W_ - .030), k * (W_ - .004)
            q = ((s - .020, a), (s + .020, a), (s + .020, b), (s + .016, b), (s + .016, e), (s - .016, e), (s - .016, b), (s - .020, b))
            m.rings([[X.P(p, Y(d), h) for p, d in q] for h in (low(s) + .062, top(s) - .034)])
    BS, BH = 5.53, 1.995                             # batteria con coperchio, due mensole al cielo del vano
    m.box((BS, by, BH - .015), (.110, .150, .095), bev=.022).box((BS, by, BH + .092), (.112, .152, .016), bev=.008)
    for k in (-1, 1):
        m.box((BS, Y(k * .100), (BH + .105 + top(BS)) / 2), (.012, .015, (top(BS) - BH - .105) / 2), bev=.002)
    m.box((5.13, Y(-W_ + .062), 2.10), (.110, .060, .075), bev=.012)             # scatola elettrica sulla parete interna, col connettore tondo dietro
    m.turned((5.24, Y(-W_ + .065), 2.10), (1, 0, 0), [(0, .024), (.014, .024), (.014, .019), (.034, .019)], 16)
    m.tube((5.40, Y(-.170), 1.835), (5.40, Y(.170), 1.835), .014, 14)            # traversa di torsione con le due levette
    for k in (-1, 1):
        m.hull([((5.40, 1.835), .022), ((5.375, 1.900), .014)], Y(k * .170), Y(k * .182))
        m.box((5.372, Y(k * .215), 1.905), (.014, .045, .014), bev=.002)
    for k, h in ((1, 2.22), (1, 2.18)):              # due tubi idraulici sulla parete esterna, dentro le ordinate
        m.pipe([(5.02, Y(k * (W_ - .037)), h), (5.60, Y(k * (W_ - .037)), h), (6.20, Y(k * (W_ - .037)), h + .02), (6.60, Y(k * (W_ - .037)), h + .02)], .006, 8, 3)
    for s in (5.36, 5.71, 6.06, 6.41):
        m.box((s, Y(W_ - .036), 2.21 + (.02 if s > 6 else 0)), (.010, .006, .038), bev=.002)
    m.rings([[X.P(6.52 + .055 * cos(2 * pi * i / 20), by + .085 * sin(2 * pi * i / 20), top(6.52) - h) for i in range(20)] for h in (0, .005)])   # piastra ovale sul cielo
    m.out(f"GearBay_{side}_fit", M["body"])
    d = Mesh(X)
    for k in (-1, 1):                                # due corrugati neri ai lati della batteria
        pts = [(BS - .02, Y(k * .148), BH + .02), (BS - .05, Y(k * .200), BH + .04), (BS - .12, Y(k * .212), BH + .11), (BS - .22, Y(k * .212), BH + .19), (BS - .33, Y(k * .19), top(BS - .33) - .02)]
        d.pipe(pts, (.021, .025), 10, 7)
    d.box((BS - .1105, by - .05, BH), (.0012, .045, .030), bev=.0005).box((BS - .1105, by + .07, BH - .01), (.0012, .030, .018), bev=.0005)     # etichette
    d.out(f"GearDark_bay_{side}", M["dark"])
    s, rows = BOOM_CUT[2] - .012, []                 # telo sulla parete dietro, a pieghe
    for i in range(29):
        yy = -(W_ - .012) + 2 * (W_ - .012) * i / 28
        e = .010 * (sin(i * 1.35) + .4 * sin(i * 2.9))
        rows.append([X.P(s + a + e, Y(yy), h) for a, h in ((0, top(s) - .035), (-.004, 2.10), (0, low(s) + .062), (.003, low(s) + .062), (.003, top(s) - .035))])
    Mesh(X).rings(rows).out(f"GearCloth_{side}", M["body"])


def newell(p):
    """normale (non unitaria) di un poligono anche concavo"""
    return sum((a.cross(b) for a, b in zip(p, p[1:] + p[:1])), Vector())


def liner(X, name, s0, s1, y0, hw, h0, h1, material, step=None):
    """pareti e cielo del vano, facce verso l'interno, aperto sotto. h0 = funzione: quota del bordo basso.
    step = quota: la parete dietro comincia da li' (il vano continua piu' basso); False: senza parete davanti"""
    P = X.P
    v = [P(s, y0 + k * hw, h) for s in (s0, s1) for k in (-1, 1) for h in (h0(s), h1)]
    f = [(1, 3, 7, 5), (0, 1, 5, 4), (2, 6, 7, 3), (0, 2, 3, 1), (4, 5, 7, 6)]
    if step is False:
        f.pop(3)
    elif step:
        v += [P(s1, y0 - hw, step), P(s1, y0 + hw, step)]
        f[4] = (8, 5, 7, 9)
    c = P((s0 + s1) / 2, y0, (h0(s0) + h1) / 2 - .05)
    out = []
    for q in f:
        out.append(q if newell([v[i] for i in q]).dot(c - v[q[0]]) > 0 else tuple(reversed(q)))
    return X.new_object(name, v, out, material, recalc=False)


def u3_(a, b): return ((b[0] - a[0]) / dist(a, b), (b[1] - a[1]) / dist(a, b))


def aim(p, q, rest): return wrap(phi(sub(q, p)) - rest)


def smooth_keys(keys):
    """toglie i salti di 360 gradi tra un fotogramma e l'altro, partendo da 1 (posa a zero)"""
    out, last = {}, 0.0
    for a in sorted(keys, reverse=True):
        v = keys[a]
        v = last + wrap(v - last)
        out[a] = last = v
    return out


# controvento | gamba e ruota: posizione di foto 89 (5.35-6.80), 1.45 m; la fig. 1-1 foglio 2 li mette 11 cm piu' avanti (5.24-6.67), ma a carrello su la forcella
# arriva a s 6.73 e li' il vano deve essere aperto [STIMA +-5 cm]
BOOM_CUT = (4.9575, 5.35, 6.80)
BOOM_I = (28, 32)
FUS_CUT = (0.270, 1.825, 2.275)
FUS_I = (23, 25)
NOSE_DOORS = 1.795                                   # fine dei portelli lunghi [fig. 1-1: s 0.14-1.80], poi quello sul controvento
STEER_DEG = 55
DOORS_FIRST = .10                                    # argomento a cui la gamba principale comincia a scendere: i portelli lunghi sono aperti da .07 [STIMA]
# lamine dei portelli anteriori, viste col portello aperto: (s, sporgenza verso la mezzeria, sporgenza verso fuori) dal bordo basso del portello
# [foto 3-5: 16 cm in tutto +-2; dove si stringono e' STIMA]. Verso la mezzeria: niente davanti al portello (da chiuse entrerebbero nella pancia) e poco sotto la ruota retratta
SPLITTER = ((.090, .000, .048), (.098, .000, .082), (.120, .000, .105), (.280, .000, .105), (.300, .040, .105), (.330, .055, .105), (.450, .055, .105), (.560, .014, .092), (.700, .006, .076),
            (.850, .004, .062), (1.000, .004, .054), (1.400, .004, .054), (1.700, .004, .054), (1.775, .004, .050), (1.790, .004, .036))


def main_gear(X, side, sy, by, boom, M):
    D = MAIN
    y = sy * D["y"]
    yp = sy * (D["y"] - .185)                        # montante, braccio e ammortizzatore stanno all'interno della ruota
    Y = lambda d: yp + sy * d                        # d > 0 verso fuori, uguale sui due lati
    garg, oarg, warg = (5, 6, 102) if side == "L" else (3, 4, 103)
    ax = D["axle"]
    K = add(ax, (-.527, .164))                       # perno del braccio
    T = add(ax, (-.288, 1.379))                      # perno del montante [fig. 4-16 in scala sul montante di 1.238 m, girata di 3 gradi: +-2 cm]
    LEV, TK = dist(K, ax), dist(T, K)
    lever = lambda h: (K[0] + sqrt(LEV ** 2 - (K[1] - h) ** 2), h)
    A0 = lever(ax[1] - D["SAG"])                     # asse con ammortizzatore esteso
    base = phi(sub(A0, K))
    A_ = lambda b: lever(A0[1] + b * D["STROKE"])
    comp = {b: wrap(phi(sub(A_(b), K)) - base) for b in STEPS}
    ux = ((K[0] - T[0]) / TK, (K[1] - T[1]) / TK)
    up = lambda x, o=0.0: (T[0] + ux[0] * x - ux[1] * o, T[1] + ux[1] * x + ux[0] * o)      # metri da T lungo il montante, o > 0 dietro
    onlev = lambda A, a, o: (K[0] + ((A[0] - K[0]) * a - (A[1] - K[1]) * o) / LEV, K[1] + ((A[1] - K[1]) * a + (A[0] - K[0]) * o) / LEV)
    # controvento e ammortizzatore stanno dietro il montante, su una manovella imperniata fra i bracci della Y [foto 25, 55, 57, 76; perni di fig. 4-16]
    BB, BP, SP = (4.9445, 1.611), (5.474, 1.2895), (5.462, 1.215)
    C = up(.2645, .0345)                             # perno della manovella [STIMA +-3 cm: e' il punto che ripiega il braccio con l'ammortizzatore rigido]
    SL = onlev(A0, .268, .045)                       # attacco basso, sul braccio [fig. 4-16: .234 e .048; +3 cm perche' la canna retratta non tocchi il montante]
    LO, LB = dist(SP, SL), dist(BB, BP)
    LSTAT = dist(SP, onlev(ax, .268, .045))

    # Ritrazione: la manovella gira verso coda, il controvento passa il punto morto e tiene il montante, l'ammortizzatore esteso (rigido) tira su il braccio.
    # Tempi STIMATI: prima si sblocca la manovella, poi parte il montante.
    G0 = wrap(phi((1.0, .065)) - phi(sub(K, T))) % 360
    run = lambda a: 1 - max(0.0, (a - DOORS_FIRST) / (1 - DOORS_FIRST))          # 0 = giu', 1 = su; un argomento solo per tutti
    G, Q, F = {}, {}, {}
    sl, stretch, last_q, qend = SL, 0.0, 0.0, 142.4
    for a in reversed(STEPS):
        r = run(a)
        G[a] = G0 * max(0.0, r - .15) / .85
        b = rot(BB, T, -G[a])                        # nel sistema del montante
        d, rc = dist(b, C), dist(BP, C)
        cs = max(-1.0, min(1.0, (LB ** 2 - d ** 2 - rc ** 2) / (2 * d * rc)))    # angolo fra C-BP e il prolungamento di BB-C
        full = (phi(sub(C, b)) + degrees(acos(cs)) - phi(sub(BP, C))) % 360      # la posa oltre il punto morto; l'altra soluzione, a carrello giu', e' zero
        Q[a] = min(full, qend) * min(1.0, r / .28)   # il ramo rigido andrebbe 4 gradi oltre e tornerebbe: li' il controvento scorre di un centimetro
        stretch = max(stretch, abs(dist(b, rot(BP, C, Q[a])) - LB))
        # l'angolo del braccio passo passo, per restare sullo stesso ramo
        n = 12
        q0 = last_q
        for i in range(1, n + 1):
            sp = rot(SP, C, q0 + (Q[a] - q0) * i / n)
            sl = min((circles(sp, LO, K, dist(K, SL), f) for f in (True, False)), key=lambda p: dist(p, sl))
        last_q = Q[a]
        F[a] = wrap(phi(sub(sl, K)) - phi(sub(SL, K)))
    F = smooth_keys(F)
    print("CARRELLO %s: controvento allungato al massimo di %.3f m; retratto: montante %.1f manovella %.1f braccio %.1f gradi, asse ruota s %.3f h %.3f" % (
        (side, stretch, G[0.0], Q[0.0], F[0.0]) + rot(rot(A0, K, F[0.0]), T, G[0.0])))
    QP = rot((C[0] + (BP[0] - C[0]) * .055 / dist(BP, C), C[1] + (BP[1] - C[1]) * .055 / dist(BP, C)), C, 140)     # attacco del martinetto sulla manovella [STIMA]
    r_ol, r_br, r_ac = phi(sub(SL, SP)), phi(sub(BP, BB)), phi(sub(QP, T))
    ol, li, bar, rod, act, acr = {}, {}, {}, {}, {}, {}
    for a in STEPS:
        w = lambda p, c, k: rot(rot(p, c, k), T, G[a])
        o, b, m = aim(w(SP, C, Q[a]), w(SL, K, F[a]), r_ol), aim(BB, w(BP, C, Q[a]), r_br), aim(T, rot(QP, C, Q[a]), r_ac)
        ol[a], li[a], bar[a], rod[a], act[a], acr[a] = o - G[a] - Q[a], o - G[a] - F[a], b, b - G[a] - Q[a], m, m - Q[a]
    ol6 = {b: aim(SP, rot(SL, K, comp[b]), r_ol) for b in STEPS}
    li6 = {b: ol6[b] - comp[b] for b in STEPS}
    ol, li, rod, act, acr = map(smooth_keys, (ol, li, rod, act, acr))

    p3 = lambda q, d=0.0: (q[0], Y(d), q[1])
    u3 = lambda a, b: (lambda v, n: (v[0] / n, 0.0, v[1] / n))(sub(b, a), dist(a, b))
    W = lambda: Mesh(X)
    MARKS[side] = dict(T=T, ux=ux, yp=yp, sy=sy, SP=SP, SL=SL, head=LSTAT - .203, BB=BB, BP=BP)

    # --- montante: bracci a doppio T, culla, tubo, forcella attorno al braccio [foto 14-16, 25, 55-58, 76]
    m = W()
    hin = ((.030, -.095, .022), (.09, -.082, .020), (.205, -.0595, .0160), (.30, -.0595, .0160), (.40, -.0530, .0165), (.52, -.036, .020))
    hou = ((.030, .220, .026), (.09, .193, .0225), (.205, .142, .0225), (.30, .112, .0225), (.38, .067, .0225), (.44, .048, .0225), (.52, .036, .020))
    for path in (hin, hou):                          # (x, scarto y, semilarghezza)
        rings = []
        fine = [tuple(catm(path, i, k / 3)) for i in range(len(path) - 1) for k in range(3)] + [path[-1]]
        for x, d, hw in fine:
            wb = hw + (.006 - hw) * min(1, max(0, (x - .045) / .03)) * min(1, max(0, (.47 - x) / .05))       # anima 12 mm, piena agli estremi
            ho = .0375 - .005 * max(0, (x - .46) / .06)
            fl = ho - .012
            sec = [(-ho, -hw), (-ho, hw), (-fl, hw), (-fl, wb), (fl, wb), (fl, hw), (ho, hw), (ho, -hw), (fl, -hw), (fl, -wb), (-fl, -wb), (-fl, -hw)]
            rings.append([X.P(*p3(up(x, o), d + q)) for o, q in sec])
        m.rings(rings)
        e = path[0][1]
        m.pin(T, Y(e - .025), Y(e + .025), .040, 24)
    m.pin(T, sy * (by * sy - BAY_W + .001), Y(-.118), .022).pin(T, Y(.244), sy * (by * sy + BAY_W - .001), .022)     # perni fino alle pareti
    m.pin(T, Y(.062), Y(.197), .014, 12)             # prolungamento interno: regge il martinetto
    m.pin(C, Y(-.0735), Y(-.034), .024, 18).pin(C, Y(.046), Y(.128), .020, 18)                                      # perni della manovella, uno per braccio
    rnd = lambda x, a, b, k, o=0.0, n=24: [X.P(*p3(up(x, o + b * se(sin(2 * pi * i / n), k)), .011 * max(0, a - .043) / .033 * (x > FT) + a * se(cos(2 * pi * i / n), k))) for i in range(n)]
    OT = -.007                                       # il tubo sta 7 mm avanti alla retta dei perni: lascia posto alla canna retratta
    FT = TK - .27                                    # fine del tubo tondo
    m.rings([rnd(x, a, b, k, o) for x, a, b, k, o in ((.455, .046, .034, .4, 0), (.470, .060, .040, .35, 0), (.490, .0605, .043, .38, 0), (.525, .0585, .044, .5, 0), (.580, .047, .045, 1, -.006), (.582, .052, .050, 1, OT), (.598, .052, .050, 1, OT),
             (.600, .043, .043, 1, OT), (FT, .043, .043, 1, OT), (FT + .035, .048, .0435, .95, OT * .8), (FT + .07, .058, .044, .8, OT * .5), (FT + .10, .070, .038, .6, -.007), (TK - .153, .076, .030, .5, -.015))])
    # forcella: arco da una guancia all'altra; fra (xi, yi) dentro e (xo, yo) fuori. Nelle foto e' larga 18.3 cm: qui 15.5, con la guancia interna piu' sottile e senza
    # testa di bullone, perche' ritraendosi deve passare il bordo interno del taglio (|y| 2.006 a s 6.7)
    arch = []
    IN0, IN1, OU0, OU1 = -.0485, -.0665, .0560, .0885
    mi = lambda q, a, b: (a + b) / 2 + (b - a) / 2 * q
    n = 10
    for i in range(n + 1):
        t = pi * i / n
        xi, yi = TK - .075 - .075 * sin(t), mi(se(cos(t), .8), IN0, OU0)
        xo, yo = TK - .075 - .110 * se(sin(t), .5), mi(se(cos(t), .45), IN1, OU1)
        arch.append((xi, yi, xo, yo, .045 - .033 * sin(t) ** 2))
    arch = [(TK, OU0, TK, OU1, .045), (TK - .04, OU0, TK - .04, OU1, .045)] + arch + [(TK - .04, IN0, TK - .04, IN1, .045), (TK, IN0, TK, IN1, .045)]
    m.rings([[X.P(*p3(up(x, o), d)) for x, d, o in ((xi, yi, -.041), (xi + (xo - xi) * .15, yi + (yo - yi) * .15, -.045), (xi + (xo - xi) * .85, yi + (yo - yi) * .85, -.045), (xo, yo, -.040),
              (xo, yo, ob - .005), (xi + (xo - xi) * .85, yi + (yo - yi) * .85, ob), (xi + (xo - xi) * .15, yi + (yo - yi) * .15, ob), (xi, yi, ob))] for xi, yi, xo, yo, ob in arch])
    m.pin(K, Y(IN0), Y(IN1), .0475, 28).pin(K, Y(OU0), Y(OU1), .0475, 28)
    m.pin(K, Y(OU1), Y(.0925), .030, 20).pin(K, Y(.0925), Y(.1020), .023, 6).pin(K, Y(IN1 - .0008), Y(.107), .017, 14)
    # anello d'ormeggio sul braccio esterno, con il suo bottone [foto 25, 56-58]
    RG = .197
    m.pin(up(RG, 0), Y(.142), Y(.176), .025, 20)
    m.ring3(p3(up(RG + .038, 0), .178), (0, 1, 0), .036, .010, 24, 8)
    post = m.out(f"GearWhite_post_{side}", M["body"])
    # fascette sottili e corpo valvola, grigi [foto 57, 58; la valvola nel vero e' circa 20 cm piu' in basso, li' da noi passa la ruota retratta]
    m = W()
    for x in (TK * .52, TK * .80):
        m.turned(p3(up(x, OT)), (ux[0], 0, ux[1]), [(0, .0425), (0, .0452), (.008, .0452), (.008, .0425)], 24, closed=True)
        m.box(p3(up(x + .004, OT - .047), -.012), (.006, .010, .006), up3=(ux[0], 0, ux[1]))
    VX, VO, VY = .302, .080, .088
    m.box(p3(up(VX, VO), VY), (.040, .026, .032), up3=(ux[0], 0, ux[1]), bev=.006)
    m.tube(p3(up(VX, .035), VY), p3(up(VX, .050), VY), .012, 10)
    for dx, dy_ in ((-.020, -.012), (-.020, .012)):  # raccordi dei due flessibili
        m.tube(p3(up(VX + dx - .020, VO), VY + dy_), p3(up(VX + dx - .042, VO), VY + dy_), .0095, 6)
    grey = m.out(f"GearGrey_post_{side}", M["body"])
    # due flessibili neri ad ansa: partono dall'asse del perno, che non si sposta, e scendono alla valvola [percorso STIMA]
    h = W()
    for k, (dy_, amp) in enumerate(((-.012, .055), (.012, .075))):
        h.pipe([p3(up(.000, .000), .150 + .025 * k), p3(up(.030, .050 + amp * .4), .150 + .022 * k), p3(up(.110, .070 + amp), .135 + .018 * k), p3(up(.190, .070 + amp * .75), VY + dy_ + .012),
                p3(up(VX - .062, VO), VY + dy_)], .006, 7, 6)
    hose = h.out(f"GearDark_post_{side}", M["dark"])
    # tubo rigido bianco del freno: dalla valvola, attorno alla culla passando davanti (dietro c'e' la canna quando il carrello e' su), lungo il montante e davanti alla forcella fino all'asse del perno K
    ring = lambda x, r, g: p3(up(x, OT + r * cos(radians(g))), -r * sin(radians(g)))
    PH = p3(K, .113)
    pipe = W().pipe([p3(up(VX + .036, .060), VY - .008), p3(up(.375, .046), .080), p3(up(.425, .020), .0725), ring(.50, .064, -95), ring(.565, .058, -135), ring(.625, .049, 180), ring(.70, .0475, 150), ring(.85, .0475, 150),
                     ring(TK - .30, .0475, 155), ring(TK - .20, .049, 190), p3(up(TK - .13, -.052), .035), p3(up(TK - .06, -.048), .076), p3(up(TK - .012, -.020), .104), PH], .004, 5, 4)
    for x in (.76, .90):
        pipe.box(ring(x, .046, 150), (.006, .008, .008), up3=(ux[0], 0, ux[1]))
    pipe = pipe.out(f"GearWhite_pipe_{side}", M["body"])

    # --- braccio: tubo tondo, testa cava in avanti, mozzo con orecchietta d'ormeggio [foto 14-16, 58]
    ul = u3(K, A0)
    m = W().turned(p3(K), ul, [(.008, .001), (.008, .030), (-.046, .030), (-.046, .0485), (-.042, .0525), (.045, .0525), (.062, .0475), (LEV - .035, .0475), (LEV, .043), (LEV, .001)], 28)
    m.turned(p3(A0, -.052), (0, -sy, 0), [(-.02, .001), (-.02, .025), (.003, .025), (.003, .043), (0, .045), (-.082, .045), (-.082, .001)], 28)
    m.pin(A0, Y(.030), y, .030, 20)
    lug = onlev(A0, LEV - .020, -.058)
    m.hull([(onlev(A0, LEV - .055, -.036), .012), (onlev(A0, LEV + .010, -.036), .012), (lug, .024)], Y(-.052), Y(-.037))      # orecchietta sotto il mozzo
    m.ring3(p3(lug, -.0445), (0, 1, 0), .016, .0095, 18, 6)
    m.hull([(onlev(A0, .225, .030), .012), (onlev(A0, .312, .030), .012), (SL, .026)], Y(-.013), Y(.013))                     # orecchia dell'ammortizzatore
    m.pin(SL, Y(-.041), Y(.041), .013, 12)
    for k in (-1, 1):
        m.pin(SL, Y(k * .036), Y(k * .044), .020, 6)
    lev = m.out(f"GearWhite_lever_{side}", M["body"])
    # tubo sul braccio, dal perno K al freno
    q = [PH, p3(onlev(A0, .035, -.024), .106), p3(onlev(A0, .085, -.050), .060), p3(onlev(A0, .135, -.054), .008), p3(onlev(A0, .20, -.047), -.024), p3(onlev(A0, .38, -.047), -.024), p3(onlev(A0, .455, -.060), -.018),
         p3(onlev(A0, .49, -.066), .000), p3(onlev(A0, LEV - .01, -.088), .026)]
    m = W().pipe(q, .004, 5, 5)
    for a_ in (.21, .36):
        m.box(p3(onlev(A0, a_, -.046), -.0235), (.006, .008, .008), up3=ul)
    # --- freno: pinza chiara a C, 200 gradi verso dietro, bordo a smerli e 4 bulloni; dietro il pacco dischi bruno [foto 14, 21, 64, 70]. Misure STIMA +-1 cm
    cal, a0, nn = [], atan2(ul[2], ul[0]), 33
    for i in range(nn):
        f = -1 + 2 * i / (nn - 1)
        an = a0 + radians(100) * f
        ro = .146 - .010 * max(0, cos(f * pi * 3.5)) ** 4 - (.022 if i in (0, nn - 1) else 0)
        ri = .078 + (.012 if i in (0, nn - 1) else 0)
        cal.append([X.P(A0[0] + r * cos(an), Y(d), A0[1] + r * sin(an)) for r, d in ((ri, .036), (ro - .008, .036), (ro, .043), (ro, .074), (ri, .074))])
    m.rings(cal)
    for f in (-.78, -.27, .27, .78):
        an = a0 + radians(100) * f
        q = (A0[0] + .110 * cos(an), A0[1] + .110 * sin(an))
        m.pin(q, Y(.024), Y(.040), .013, 12).pin(q, Y(.018), Y(.024), .010, 6)
    q = onlev(A0, LEV - .01, -.100)
    m.pin(q, Y(.020), Y(.028), .012, 6).pin(q, Y(.0283), Y(.037), .0115, 6)
    cal = m.out(f"GearWhite_brake_{side}", M["body"])
    brk = W().lathe(A0, Y(0), [(.046, .076), (.124, .076), (.124, .089), (.118, .089), (.118, .094), (.124, .094), (.124, .107), (.118, .107), (.118, .112), (.124, .112), (.124, .124), (.046, .124)], sy, 28)
    brk = brk.out(f"GearDark_brake_{side}", M["dark"])
    wh = node(X, f"MainSpin_{side}", A0, y, wheel(X, f"MainWheel_{side}", A0, y, sy, D["RV"], D["W"], .150, M),
              (warg, {k / 4: 90 * k for k in range(5)}))

    # --- ammortizzatore: stelo e valvola dell'aria in alto, canna sul braccio [NATOPS fig. 1-24 J: 8 in fra perno alto e testa della canna, a terra]
    uo = u3(SP, SL)
    po = (uo[2], 0, -uo[0])                          # normale nel piano (s, h)
    if po[0] < 0: po = (-po[0], 0, -po[2])
    o3 = lambda t, o=0.0, d=0.0: (SP[0] + uo[0] * t + po[0] * o, Y(d), SP[1] + uo[2] * t + po[2] * o)
    m = W().pin(SP, Y(-.0175), Y(.0175), .025, 20)
    m.rings([[X.P(*o3(t, a_ * o, d * b_)) for o, d in ((-1, -.7), (-.7, -1), (.7, -1), (1, -.7), (1, .7), (.7, 1), (-.7, 1), (-1, .7))]
             for t, a_, b_ in ((.012, .021, .0175), (.045, .025, .0175), (.085, .025, .0175), (.100, .027, .026), (.110, .027, .026))])
    m.tube(o3(.070, .020), o3(.070, .055), [(0, .010), (.4, .010), (.41, .008), (1, .008)], 10)        # valvola dell'aria, verso dietro
    c1 = m.out(f"GearWhite_oleo_{side}", M["body"])
    HD = LO - (LSTAT - .203)                         # testa della canna con l'ammortizzatore esteso
    c2 = W().tube(o3(.108), o3(HD + .085), .0235, 24).out(f"GearChrome_oleo_{side}", M["metal"])
    CL = LO - HD
    m = W().turned(o3(HD), uo, [(0, .001), (0, .040), (.003, .0475), (.020, .0475), (.022, .041), (.040, .041), (.042, .0455), (.052, .0455), (.054, .041), (CL - .075, .041), (CL - .073, .044), (CL - .050, .044),
                                (CL - .046, .038), (CL - .038, .036), (CL - .038, .001)], 28)
    for k in (-1, 1):
        m.hull([(sub(SL, (uo[0] * .044, uo[2] * .044)), .022), (SL, .0235)], Y(k * .0145), Y(k * .034))
    c3 = m.out(f"GearWhite_oleo_low_{side}", M["body"])
    # --- manovella: due piastre fra i bracci, col controvento e l'ammortizzatore in mezzo
    m = W()
    for d0, d1 in ((-.0425, -.034), (.046, .056)):
        m.hull([(C, .036), (BP, .033), (SP, .031)], Y(d0), Y(d1))
    m.hull([(C, .030), (QP, .020)], Y(.0565), Y(.064))                           # squadretta del martinetto
    for q in (BP, SP):
        m.pin(q, Y(-.050), Y(.063), .013, 14).pin(q, Y(-.0495), Y(-.0425), .021, 6).pin(q, Y(.056), Y(.063), .021, 6)
    m.pin(QP, Y(.056), Y(.0885), .008, 10)
    crk = m.out(f"GearWhite_crank_{side}", M["body"])
    # --- controvento: tubo da 75 mm; in basso una forchetta che scorre pochi centimetri mentre la manovella passa il punto morto e lascia passare la testa dell'ammortizzatore
    ub = u3(BB, BP)
    bd = .006                                        # il tubo sta 6 mm fuori mezzeria, fra le due piastre
    b3 = lambda t, d=0.0: (BB[0] + ub[0] * t, Y(bd + d), BB[1] + ub[2] * t)
    BL = LB - .150
    m = W().turned(b3(0), ub, [(-.030, .001), (-.030, .024), (.030, .026), (.050, .0375), (BL - .195, .0375), (BL - .115, .0375), (BL - .075, .0375), (BL - .022, .0375), (BL - .020, .0405), (BL, .0405), (BL, .001)], 28)
    m.pin(BB, Y(-.050), Y(.062), .030, 20).pin(BB, sy * (by * sy - BAY_W + .002), sy * (by * sy + BAY_W - .002), .015, 12)
    barrel = [m.out(f"GearWhite_brace_{side}", M["body"])]
    m = W().tube(b3(BL - .10), b3(LB - .118), .031, 24)
    m.turned(b3(LB - .124), ub, [(0, .001), (0, .033), (.012, .033), (.012, .001)], 24)
    v = (ub[2], -ub[0])
    e3 = lambda t, o, d: (BP[0] - ub[0] * t + v[0] * o, Y(d), BP[1] - ub[2] * t + v[1] * o)
    for d0, d1 in ((-.033, -.0265), (.0265, .0335)):
        m.hull([(sub(BP, (ub[0] * .108, ub[2] * .108)), .024), (BP, .026)], Y(d0), Y(d1))
    m.hull([(sub(BP, (ub[0] * .108, ub[2] * .108)), .024), (sub(BP, (ub[0] * .118, ub[2] * .118)), .024)], Y(-.0265), Y(.0265))
    rods = m.out(f"GearWhite_brace_low_{side}", M["body"])
    # --- martinetto di retrazione, fra il controvento e il braccio esterno [foto 25, 57: nel vero sta verso il braccio interno, da noi li' non c'e' posto; funzione DEDOTTA]
    ua, LA = u3(T, QP), dist(T, QP)
    a3 = lambda t: (T[0] + ua[0] * t, Y(.080), T[1] + ua[2] * t)
    mart = W().pin(T, Y(.071), Y(.089), .020, 16).turned(a3(.015), ua, [(0, .001), (0, .017), (.010, .021), (.140, .021), (.142, .0225), (.155, .0225), (.155, .001)], 20)
    mart = mart.out(f"GearWhite_actuator_{side}", M["body"])
    marr = W().tube(a3(.075), a3(LA - .012), .010, 14).pin(QP, Y(.074), Y(.086), .015, 14).out(f"GearChrome_actuator_{side}", M["metal"])

    piston = node(X, f"MainPiston_{side}", SL, yp, [c3], (garg, li), (oarg, li6))
    cyl = node(X, f"MainOleo_{side}", SP, yp, [c1, c2], (garg, ol), (oarg, ol6))
    rd = node(X, f"MainRod_{side}", BP, yp, [rods], (garg, rod))
    ar = node(X, f"MainActRod_{side}", QP, yp, [marr], (garg, acr))
    lv = node(X, f"MainLever_{side}", K, yp, [lev, cal, brk, wh, piston], (garg, F), (oarg, comp))
    ck = node(X, f"MainCrank_{side}", C, yp, [crk, cyl, rd, ar], (garg, Q))
    am = node(X, f"MainActuator_{side}", T, yp, [mart], (garg, act))

    # --- portello corto: sotto il controvento, staccato, su due staffe a fascetta; bordi rialzati [foto 56, 57]. Disegnato chiuso, poi portato nella posa a carrello giu'
    tf = lambda p: (lambda r: (r[0], p[1], r[1]))(rot((p[0], p[2]), BB, -bar[0.0]))
    g = skin(X, boom, by, 40, BOOM_CUT[0] + .002, BOOM_CUT[1] - .002, *BOOM_I)
    fd = Mesh(X)
    fd.sheet(g, tf, .004)
    fd.lips(g, tf, .0035, .017, .003)
    bz = lambda t, d=0.0: rot((BB[0] + ub[0] * t, BB[1] + ub[2] * t), BB, bar[0.0])           # asse del controvento da chiuso
    fs = Mesh(X)                                     # staffe: oggetto a parte, bianche
    for t in (.240, .345):
        c = bz(t)
        fl = lambda s, y: floor_at(g, s, y) + .003
        uz = u3(BB, bz(1))
        fs.turned(tf((c[0] - uz[0] * .02, Y(bd), c[1] - uz[2] * .02)), ub, [(0, .0378), (0, .0415), (.04, .0415), (.04, .0378)], 24, closed=True)
        for d in (-.034, .030):                      # due piattine dalla fascetta al portello
            P4 = [(c[0] - .02, c[1] - .022), (c[0] + .02, c[1] - .022), (c[0] + .02, fl(c[0] + .02, Y(bd + d))), (c[0] - .02, fl(c[0] - .02, Y(bd + d)))]
            fs.rings([[X.P(*tf((a_, Y(bd + d + e), b_))) for a_, b_ in P4] for e in (0, .004)])
            fs.rings([[X.P(*tf((a_, Y(bd + d + e), fl(a_, Y(bd + d + e)) + b_))) for a_, b_ in ((c[0] - .02, 0), (c[0] + .02, 0), (c[0] + .02, .004), (c[0] - .02, .004))] for e in ((-.028, -.0003) if d < 0 else (.0043, .032))])
    fs = fs.out(f"GearWhite_doorfit_{side}", M["body"])
    fd = fd.out(f"GearDoor_{side}", M["body"])
    node(X, f"MainBrace_{side}", BB, yp, [*barrel, fs, fd], (garg, bar))
    node(X, f"MainGear_{side}", T, yp, [post, grey, hose, pipe, lv, ck, am], (garg, G))
    # --- portelli lunghi: lamiera, faccia interna scatolata con 4 bugne, cerniera a pianoforte
    OPEN = 108                                       # si aprono oltre la verticale [foto 76; gradi STIMA, il minimo perche' forcella e ruota passino fra i telai]
    mid = (BOOM_I[1] - BOOM_I[0]) // 2
    g = skin(X, boom, by, 40, BOOM_CUT[1], BOOM_CUT[2], *BOOM_I)
    for tag, part, hinge in (("a", [r[:mid + 1] for r in g], 0), ("b", [r[mid:] for r in g], -1)):
        yh = part[0][hinge][1]
        swing_door(X, f"MainDoor_{side}_{tag}", part, hinge, M["body"], garg, {0: 0, .07: OPEN if yh > by else -OPEN, 1: OPEN if yh > by else -OPEN}, thick=.0035, pans=4)
    hinge_strip(X, f"GearDoor_{side}_strip", g, M["body"])
    bay_main(X, side, sy, by, boom, M)
    return dict(T=T, K=K, axle=A0)


NOSE_UP = .155                                       # pendenza della forcella retratta: porta la ruota sopra i portelli


def nose_gear(X, fus, M):
    D = NOSE
    ax = D["axle"]
    T = (1.845, .987)                                # la s si corregge sotto; il vero e' 9 cm piu' alto, qui c'e' il pavimento: gamba piu' corta di 9 cm
    d = (0.0, -1.0)                                  # asse della gamba: verticale [NR70H-570: FS 63.5 -> 61.881 meno i 3 gradi]
    a0, OFF = .369, .0736                            # occhiello alto del biscottino: lungo la gamba e davanti
    KO, OB, KA, LT = .1646, radians(20.5), .525, .2017      # forcella: perno biscottino-stelo, angolo tra stelo e asse, perno-asse; biscottino [NR70H-570 indice 234]
    def pose(L):
        O = (T[0] + d[0] * L, T[1] + d[1] * L)
        A = (T[0] + d[0] * a0 + d[1] * OFF, T[1] + d[1] * a0 - d[0] * OFF)
        Kn = circles(A, LT, O, KO, True)
        w = ((O[0] - Kn[0]) / KO, (O[1] - Kn[1]) / KO)
        return O, A, Kn, (Kn[0] + KA * (w[0] * cos(OB) + w[1] * sin(OB)), Kn[1] + KA * (w[1] * cos(OB) - w[0] * sin(OB)))
    length = lambda h: solve(lambda L: pose(L)[3][1] - h, .48, .70)
    ext = length(ax[1] - D["SAG"])
    shift = ax[0] - pose(length(ax[1]))[3][0]
    print("CARRELLO anteriore: asse statico spostato di %.3f m rispetto alla cinematica" % shift)
    T = (T[0] + shift, T[1])
    O, A, Kn, A0 = pose(ext)
    tq, fk, ps = {}, {}, {}
    for b in STEPS:
        o, a_, k, x = pose(length(A0[1] + b * D["STROKE"]))
        t = wrap(phi(sub(k, a_)) - phi(sub(Kn, A)))
        f = wrap(phi(sub(x, k)) - phi(sub(A0, Kn)))
        tq[b], fk[b], ps[b] = t, f - t, -f
    # retrazione: gamba in avanti orizzontale, forcella distesa in avanti
    LST = length(ax[1])                              # distanza del perno O a terra
    G0 = wrap(phi((-1.0, -.098)) - phi(d))
    F0 = wrap(phi((-.545, NOSE_UP)) - phi(sub(A0, Kn)) - G0)
    G = {a: G0 * (1 - a) for a in STEPS}
    F = {a: F0 * (1 - a) for a in STEPS}
    AP = (T[0] + d[0] * .15, T[1] + d[1] * .15)      # lo stelo punta verso l'alto della gamba
    r0 = phi(sub(AP, O))
    ps0 = smooth_keys({a: wrap(phi(sub((AP[0] + .060 * (1 - a), AP[1]), rot(O, Kn, F[a]))) - r0) - F[a] for a in STEPS})      # a carrello su lo stelo passa dietro il biscottino
    BL = .262                                        # attacco del controvento lungo la gamba: il suo portello deve passare dietro il montante
    BP = (T[0] + d[0] * BL + .052, T[1] + d[1] * BL)
    BB = (2.321, 1.020)
    r_br = phi(sub(BP, BB))
    bar = {a: aim(BB, rot(BP, T, G[a]), r_br) for a in STEPS}
    rod = smooth_keys({a: bar[a] - G[a] for a in STEPS})

    p3 = lambda q, yy=0.0: (q[0], yy, q[1])
    on = lambda L, off=0.0, yy=0.0: (T[0] + d[0] * L + d[1] * off, yy, T[1] + d[1] * L - d[0] * off)
    W = lambda: Mesh(X)
    END = LST - .093                                 # fondo della gamba: 3.66 in dal perno basso, a terra [NATOPS fig. 1-24 H]
    m = W().pin(T, -.15, .15, .026).tube(on(0), on(END), [(0, .040), (.24, .046), (.28, .066), (.45, .066), (.49, .052), (.92, .052), (.93, .0575), (.99, .0575), (1, .054)], 28)
    m.hull([((on(BL, -.02)[0], on(BL, -.02)[2]), .036), (BP, .024)], -.024, .024).pin(BP, -.045, .045, .013)
    for k in (-1, 1):
        m.pin(BP, k * .043, k * .052, .020, 6)
    m.tube(on(.185, .0, -.075), on(.185, .0, .075), [(0, .020), (.2, .030), (.8, .030), (1, .020)], 14)      # attuatore dello sterzo
    post = m.out("GearWhite_nose_post", M["body"])
    m = W().tube(on(.335), on(.400), [(0, .055), (.08, .061), (.92, .061), (1, .055)], 28)                  # collare dello sterzo: porta l'attacco del biscottino
    for y in (-.031, .031):
        m.hull([((on(a0, .03)[0], on(a0, .03)[2]), .030), (A, .024)], y - .010, y + .010)
    m.pin(A, -.084, .084, .014)
    for k in (-1, 1):
        m.pin(A, k * .076, k * .087, .0225, 6)
    collar = m.out("GearWhite_nose_collar", M["body"])
    # luci d'avvicinamento a triangolo su una piastra scura [foto 3]: ambra giusta in alto al centro, rossa veloce e verde lenta in basso [NATOPS 1-34; argomenti 195-197].
    # Quale delle due stia a destra non si legge: STIMA. Sulla D+ la piastra e' bianca. Nel vero sporge 4 cm: qui 1.8, perche' retratta sta sotto il nostro pavimento
    LC, OF = .264, .044
    m = W()
    sec = lambda e: [(-.050 + e, -.075 + e), (-.050 + e, .075 - e), (.022, .075 - e), (.050 - e, .048), (.050 - e, -.048), (.022, -.075 + e)]
    m.rings([[X.P(*on(LC + a_, o_, b_)) for a_, b_ in sec(e)] for o_, e in ((OF, 0), (OF + .015, 0), (OF + .018, .003))])
    LAMPS = ((.049, .018, "fast", "red", 195), (0, -.018, "on", "amber", 196), (-.049, .018, "slow", "green", 197))
    for y, dl, *_ in LAMPS:                          # ghiere, e palpebre sopra le due luci basse
        m.turned(on(LC + dl, OF + .016, y), (-1, 0, 0), [(0, .0150), (0, .0185), (.006, .0180), (.006, .0150)], 18, closed=True)
        if y:
            ar = [(LC + dl - .0200 * sin(pi * i / 8), y - .0200 * cos(pi * i / 8)) for i in range(9)]
            ab = [(LC + dl - .0220 * sin(pi * i / 8), y - .0220 * cos(pi * i / 8)) for i in range(9)]
            m.rings([[X.P(*on(p[0], o_, p[1])) for p, o_ in ((p, OF + .016), (q, OF + .016), (q, OF + .024 + .006 * sin(pi * i / 8)), (p, OF + .024 + .006 * sin(pi * i / 8)))] for i, (p, q) in enumerate(zip(ar, ab))])
    lamp = [m.out("GearDark_nose_lamp", M["dark"])]
    from exterior_parts import as_lamp
    for y, dl, nm, cell, arg in LAMPS:
        g = W().tube(on(LC + dl, OF + .012, y), on(LC + dl, OF + .026, y), [(0, .0150), (.35, .0150), (.70, .012), (.92, .007), (1, .002)], 16)
        lamp.append(as_lamp(g.out("Lamp_approach_" + nm, M["dark"]), cell, arg, M["lamp"]))
    # biscottino alto: un pezzo solo ad A con finestra triangolare [foto 3, 7, 82; fig. 1-24 H]; davanti a Kn due ganci curvi da traino
    m = W()
    dk = ((Kn[0] - A[0]) / LT, (Kn[1] - A[1]) / LT)
    nk = (dk[1], -dk[0])                             # verso davanti
    q3 = lambda t, y, z: (A[0] + dk[0] * t + nk[0] * z, y, A[1] + dk[1] * t + nk[1] * z)
    outer = ((.020, -.076), (.020, .076), (.075, .070), (LT - .020, .029), (LT - .020, -.029), (.075, -.070))
    inner_ = ((.058, -.038), (.058, .038), (.070, .036), (.146, .005), (.146, -.005), (.070, -.036))
    zz = lambda t: .006 * max(0, 1 - t / .06)        # la piastra sta davanti alla retta dei perni: dietro, a carrello su, passa lo stelo
    m.rings([[X.P(*q3(t, y, z + zz(t))) for t, y, z in ((t0, y0, .001), (t0 * .8 + t1 * .2, y0 * .8 + y1 * .2, -.002), (t1, y1, .001), (t1, y1, .019), (t0 * .8 + t1 * .2, y0 * .8 + y1 * .2, .022), (t0, y0, .019))]
             for (t0, y0), (t1, y1) in zip(inner_, outer)], closed=True)
    for k in (-1, 1):
        m.hull([(A, .024), ((A[0] + dk[0] * .040, A[1] + dk[1] * .040), .014)], k * .044, k * .075)
    m.pin(Kn, -.029, .029, .019, 20).pin(Kn, -.066, .066, .013)
    for k in (-1, 1):
        m.pin(Kn, k * .064, k * .075, .0225, 6)
        y = k * .054                                 # nel vero i ganci sporgono 8 cm in avanti: qui 3, il resto in giu', perche' a carrello su bucherebbero il pavimento
        m.hull([(Kn, .021), ((Kn[0] - .006, Kn[1] - .022), .011)], y - .007, y + .007)
        m.pipe([(Kn[0] - .006, y, Kn[1] - .018), (Kn[0] - .016, y, Kn[1] - .044), (Kn[0] - .010, y, Kn[1] - .068), (Kn[0] + .012, y, Kn[1] - .072), (Kn[0] + .024, y, Kn[1] - .054)], .008, 8, 5)
    tor = m.out("GearWhite_nose_torque", M["body"])
    # forcella: testa tra biscottino e stelo, poi due rebbi attorno alla ruota
    lerp = lambda a, b, t: (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
    # traversa coi due gomiti cavi e rebbi scatolati [foto 3, 4, 7]; sta 3 cm sotto la retta Kn-asse, per lasciare posto al piede dello stelo
    fu = (( A0[0] - Kn[0]) / KA, (A0[1] - Kn[1]) / KA)
    fn = (-fu[1], fu[0]) if (O[0] - Kn[0]) * -fu[1] + (O[1] - Kn[1]) * fu[0] < 0 else (fu[1], -fu[0])      # dalla parte opposta a O
    fp = lambda t, o_: (Kn[0] + fu[0] * t + fn[0] * o_, Kn[1] + fu[1] * t + fn[1] * o_)
    H = fp(.162, .026)
    w = .119
    m = W()
    for k in (-1, 1):
        m.hull([(Kn, .025), (H, .034)], k * .031, k * .042).hull([(O, .028), (H, .038)], k * .033, k * .046)
        m.pin(O, k * .046, k * .060, .0225, 6)
    m.pin(O, -.060, .060, .015)
    m.turned((H[0], -.1425, H[1]), (0, 1, 0), [(.060, .001), (.060, .0275), (0, .0275), (0, .040), (.005, .045), (.280, .045), (.285, .040), (.285, .0275), (.225, .0275), (.225, .001)], 28)
    ha, hu_ = u3_(H, A0), dist(H, A0)
    hv = (ha[1], -ha[0])
    for k in (-1, 1):                                # rebbi: sezione rettangolare smussata, da 85 a 55 mm
        rows = []
        for t, b_ in ((.020, .0425), (.35, .037), (.75, .030), (1, .0275)):
            c_ = lerp(H, A0, t)
            rows.append([X.P(c_[0] + hv[0] * o_ * b_, k * (w + d_), c_[1] + hv[1] * o_ * b_) for o_, d_ in ((-1, -.010), (-.88, -.014), (.88, -.014), (1, -.010), (1, .010), (.88, .014), (-.88, .014), (-1, .010))])
        m.rings(rows)
        m.pin(A0, k * (w - .014), k * (w + .014), .0275, 24)
        m.turned((A0[0], k * (w + .012), A0[1]), (0, k, 0), [(.018, .001), (.018, .009), (.024, .009), (.024, .0225), (0, .0225), (0, .001)], 6)       # dado con l'asse forato
    m.pin(A0, -w, w, .016)
    fork = m.out("GearWhite_nose_fork", M["body"])
    wh = node(X, "NoseSpin", A0, 0, wheel(X, "NoseWheel", A0, 0, 1, D["RV"], D["W"], .134, M, main=False), (101, {k / 4: 90 * k for k in range(5)}))
    up_ = lambda t: p3(lerp(O, AP, t))
    st = W().tube(up_(.10), up_(.74), .031, 20).out("GearChrome_nose_oleo", M["metal"])
    sb = W().pin(O, -.031, .031, .027, 20).tube(up_(.03), up_(.16), [(0, .024), (.3, .040), (1, .042)], 24).out("GearWhite_nose_oleo", M["body"])
    pist = node(X, "NosePiston", O, 0, [st, sb], (0, ps0), (1, ps))
    fo = node(X, "NoseFork", Kn, 0, [fork, wh, pist], (0, F), (1, fk))
    to = node(X, "NoseTorque", A, 0, [tor, fo], (1, tq))
    up3 = (X.P(*on(0)) - X.P(*on(a0))).normalized()                            # sterzo: vuoto fermo orientato con Z lungo la gamba, dentro quello animato
    xa = Vector((0, 1, 0)).cross(up3).normalized()
    fr = Matrix((xa, up3.cross(xa), up3)).transposed().to_4x4()
    fr.translation = X.P(*on(a0))
    sax, steer = (bpy.data.objects.new(n, None) for n in ("NoseSteer_axis", "NoseSteer"))
    for e in (sax, steer):
        bpy.context.scene.collection.objects.link(e)
    sax.matrix_world = fr
    steer.parent = sax
    X.animate(steer, 2, "NoseSteer", {-1: -STEER_DEG, -.5: -STEER_DEG / 2, 0: 0, .5: STEER_DEG / 2, 1: STEER_DEG}, axis=2)
    bpy.context.view_layer.update()
    for c in (collar, to):
        c.parent = steer
        c.matrix_parent_inverse = fr.inverted()
    br = sub(BP, BB)
    ub = (br[0] / hypot(*br), br[1] / hypot(*br))
    along = lambda p, t: p3((p[0] + ub[0] * t, p[1] + ub[1] * t))
    # controvento: cilindro idraulico da 75 mm con testa svasata, a terra stelo quasi tutto dentro; due flessibili, due tubetti rigidi [foto 7, 8, 82, 83; diametri STIMA]
    LB = dist(BB, BP)
    u3 = (ub[0], 0, ub[1])
    m = W().turned(p3(BB), u3, [(-.030, .001), (-.030, .026), (.030, .028), (.050, .0375), (LB - .142, .0375), (LB - .140, .0425), (LB - .094, .0425), (LB - .090, .038), (LB - .090, .001)], 28)
    m.pin(BB, -.060, .060, .030, 20).pin(BB, -.120, .120, .014, 12)
    nb = (ub[1], -ub[0]) if -ub[0] > 0 else (-ub[1], ub[0])                      # verso l'alto
    c3 = lambda t, r, g: (BB[0] + ub[0] * t + nb[0] * r * cos(radians(g)), r * sin(radians(g)), BB[1] + ub[1] * t + nb[1] * r * cos(radians(g)))
    for g in (62, -62):                              # raccordi esagonali a meta' cilindro
        m.tube(c3(.225, .047, g), c3(.285, .047, g), .014, 6)
    m.pipe([c3(.285, .047, 62), c3(.330, .046, 60), c3(.380, .045, 48), c3(LB - .150, .046, 40), c3(LB - .130, .046, 40)], .005, 8, 5)
    m.pipe([c3(.285, .047, -62), c3(.330, .052, -58), c3(.375, .060, -35), c3(.390, .062, 0), c3(.375, .058, 30), c3(.320, .050, 38), c3(.250, .0445, 30), c3(.245, .036, 30)], .005, 8, 5)       # quello a U sopra il cilindro
    barrel = m.out("GearWhite_nose_brace", M["body"])
    m = W()
    for g, k in ((62, 1), (-62, -1)):                # due flessibili neri dal vano: partono dall'asse del perno, che non si sposta
        m.pipe([(BB[0] + .010, k * .125, BB[1] + .006), c3(.045, .062, k * 88), c3(.110, .062, k * 74), c3(.170, .052, k * 64), c3(.226, .047, g)], .009, 8, 6)
    hoses = m.out("GearDark_nose_brace", M["dark"])
    m = W().tube(p3(BP), along(BP, -.45), .0175, 16)
    m.hull([(BP, .0155), ((BP[0] - ub[0] * .036, BP[1] - ub[1] * .036), .019)], -.038, .038)
    rd = node(X, "NoseRod", BP, 0, [m.out("GearChrome_nose_brace", M["metal"])], (0, rod))
    g = skin(X, fus, 0, 32, NOSE_DOORS + .002, FUS_CUT[2] - .002, *FUS_I)
    tf = lambda p: (lambda r: (r[0], p[1], r[1]))(rot((p[0], p[2]), BB, -bar[0.0]))
    fd = Mesh(X).sheet(g, tf, .004).lips(g, tf, .0035, .017, .003)
    uz = rot(BP, T, G[0.0])                          # staffe a fascetta fra cilindro e portello, da chiuso
    uz = ((uz[0] - BB[0]) / dist(uz, BB), (uz[1] - BB[1]) / dist(uz, BB))
    fs = Mesh(X)
    for t in (.180, .360):
        c_ = (BB[0] + uz[0] * t, BB[1] + uz[1] * t)
        fs.turned(tf((c_[0] - uz[0] * .015, 0, c_[1] - uz[1] * .015)), u3, [(0, .0378), (0, .0410), (.03, .0410), (.03, .0378)], 24, closed=True)
        for k in (-1, 1):
            fl = lambda s: floor_at(g, s, k * .032) + .003
            P4 = [(c_[0] - .015, c_[1] - .020), (c_[0] + .015, c_[1] - .020), (c_[0] + .015, fl(c_[0] + .015)), (c_[0] - .015, fl(c_[0] - .015))]
            fs.rings([[X.P(*tf((a_, k * d_, b_))) for a_, b_ in P4] for d_ in (.030, .034)])
    fs = fs.out("GearWhite_nose_doorfit", M["body"])
    fd = fd.out("GearDoor_nose", M["body"])
    node(X, "NoseBrace", BB, 0, [barrel, hoses, fs, fd], (0, bar))
    node(X, "NoseGear", T, 0, [post, *lamp, sax, rd], (0, G))
    g = skin(X, fus, 0, 32, FUS_CUT[0], NOSE_DOORS, *FUS_I)
    for tag, part, hinge in (("a", [r[:2] for r in g], 0), ("b", [r[1:] for r in g], -1)):
        dg = 92 if part[0][hinge][1] > 0 else -92
        dr = swing_door(X, f"NoseDoor_{tag}", part, hinge, M["body"], 0, {0: 0, .08: dg, 1: dg})
        # "aerodynamic splitter plates on the nose wheel door" [1-1]: a portello aperto piastra orizzontale sul bordo basso, a T rovesciata; da chiuso diventa una pinna
        # verticale vicina alla mezzeria (per geometria: nessuna foto in volo la mostra). Labbro di fuori piegato di 12 mm
        sd = 1 if part[0][hinge][1] > 0 else -1
        sk = skin(X, fus, 0, 32, SPLITTER[0][0] - .02, SPLITTER[-1][0] + .004, 24, 24)
        sm = Mesh(X)
        rows = []
        for i in range(len(SPLITTER)):
            s, in_, ou = SPLITTER[i]
            a_, b_ = next((a[0], b[0]) for a, b in zip(sk, sk[1:]) if a[0][0] - 1e-6 <= s <= b[0][0] + 1e-6)
            h = a_[2] + (b_[2] - a_[2]) * (s - a_[0]) / (b_[0] - a_[0])
            rows.append([X.P(s, sd * y, h + q) for y, q in ((.0200, in_), (.0160, in_), (.0160, .009 - ou), (.0060, .001 - ou), (.0060, -.003 - ou), (.0085, -.004 - ou), (.0200, .006 - ou))])
        sm.rings(rows)
        sp = sm.out(f"NoseDoor_{tag}_splitter", M["body"])
        bpy.context.view_layer.update()
        rest = bpy.data.objects[f"NoseDoor_{tag}_hinge"].matrix_world
        sp.parent = dr
        sp.matrix_parent_inverse = rest.inverted()
    sk = skin(X, fus, 0, 32, 0.2, 2.4, FUS_I[0], FUS_I[0])
    low = lambda s: min(sk, key=lambda r: abs(r[0][0] - s))[0][2] + .010
    liner(X, "GearBay_nose", FUS_CUT[0], 1.19, 0, .212, low, 1.525, M["body"], step=1.097)
    liner(X, "GearBay_nose_aft", 1.19, 2.37, 0, .222, low, 1.097, M["body"], step=False)
    return dict(T=T, axle=A0)
