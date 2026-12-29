"""
Cupolino dell'OV-10D: parabrezza in tre pezzi, quattro porte laterali, due pannelli di tetto [NATOPS 1-41].

Fonti, nell'ordine in cui comandano:
  - quota massima 8 ft 9 in e profilo laterale: trittico NATOPS fig. 1-6 (54.5 px/m);
  - larghezza in pianta: stessa figura, stessa scala: 1.15 m tra le due porte, 1.02 all'arco, 1.05 dietro;
  - forma della sezione (tonda, massima larghezza a meta' vetro, rientrante verso il bordo): vista frontale della fig. 1-6,
    riscontrata a occhio su una foto frontale dell'OV-10D+ BuNo 155493 (Wikimedia Commons). La foto non e' copiata nel progetto.
La vista frontale del manuale non e' in scala con le altre due (quote verticali fino a 15 cm diverse): se ne usa solo la forma.
  - porte, maniglie e gradini: fig. 1-19 (p054) e testo 1-41, 1-43. Quattro porte incernierate in alto; tutte e quattro si aprono verso l'alto
    (1-41): destre argomento 38, sinistre 87. L'asta sinistra tiene la porta aperta a meta', la destra del tutto [1-43]. Il finestrino dietro la porta
    posteriore e' fisso.
  - tetto [revisione 3D, M01]: una centina sola, 0.12 m dietro il montante delle porte (fig. 1-1 pianta e fig. 1-19; foto OV-10D CV-60 1985, 155470, 155477, Cherry Point
    1984); gli altri montanti finiscono alla guida. Il vetro arriva a s 4.38 (pianta 4.38-4.43);
  - profilo della guida [M04]: quasi piatto fino a s 1.87, poi giu' di colpo verso l'arco, con l'incavo a V contro il telaio della porta (fianco di fig. 1-1, foto 155477).
STIME: angolo d'apertura (80 gradi, a sinistra la meta'), corsa delle maniglie esterne, gioco delle porte, larghezza dei telai (0.045-0.05 dalle foto) e raggi dei loro angoli,
forma della maniglia, asta di sostegno, esponente della sezione, pendenza della paratia dietro l'osservatore, passo di rivetti e viti (contati sulle foto del 155477, +-20%).
"""
from math import sin, cos, pi, radians, degrees, atan2
from mathutils import Vector, Matrix
import bpy

# un anello per riga: s e h in mezzeria, s e h al bordo, y al bordo, y massima, h della y massima
RINGS = [
    (1.65, 2.420, 1.850, 1.565, 0.458, 0.512, 2.00),        # arco del parabrezza, inclinato
    (2.20, 2.560, 2.315, 1.655, 0.476, 0.564, 2.02),
    (2.755, 2.607, 2.805, 1.743, 0.488, 0.574, 2.08),        # montante tra le due porte
    (3.15, 2.632, 3.180, 1.815, 0.490, 0.560, 2.11),
    (3.54, 2.645, 3.570, 1.885, 0.490, 0.538, 2.14),        # fine della porta posteriore
    (3.90, 2.642, 3.920, 1.945, 0.488, 0.518, 2.16),        # fine del finestrino fisso
    (4.25, 2.630, 4.260, 1.985, 0.487, 0.506, 2.18),        # fine del vetro sul tetto
    (4.60, 2.600, 4.600, 2.010, 0.486, 0.495, 2.20),
]
BOW, MID, DOOR, SIDE, ROOF = 1.65, 2.755, 3.54, 3.90, 4.38
BAR = 2.88                                          # l'unica centina del tetto: 2.86 in pianta, 2.90 di fianco. Lo stesso numero e' in canopy_break.py
BULK, BULK_H = 4.25, 2.22                           # paratia dietro l'osservatore: a piombo fin qui (sopra il soffitto del vano, cargo_bay.py), poi inclinata fino al bordo del vetro
# esponente della sezione sopra la massima larghezza, stazione per stazione: 1.95 dietro [vista frontale]; davanti quello che porta la guida alle quote di fig. 1-1,
# filo esterno: h 2.35 a s 1.69, 2.40 a 1.78, 2.435 a 1.87, 2.455 a 2.00, 2.47 a 2.20, 2.494 a 2.755
EXP = [(1.65, 2.15), (1.672, 2.26), (1.771, 2.77), (1.863, 3.12), (1.99, 2.72), (2.186, 2.27), (2.46, 2.05), (2.755, 1.95), (4.60, 1.95)]
RAIL_Y = 0.372                                      # cerniere delle porte [pianta]
# base del parabrezza: (s, h); la y si ricava dal guscio della fusoliera. Primo punto = spigolo del vetro centrale
BASE = [(0.860, None), (1.03, None), (1.22, 1.625), (1.43, 1.605), (1.62, 1.585), (1.85, 1.565)]
BASE_Y = {0.860: 0.165, 1.03: 0.245}                # [pianta]
PIL_TOP = 0.138                                     # montanti del parabrezza in alto [vista frontale]
DOOR_ARG = {(-1, "front"): 38, (1, "front"): 87, (-1, "rear"): 426, (1, "rear"): 427}      # lato destro -1, sinistro 1. Contratto cap. 2: 0 chiuse, 0.9 aperte
DOOR_DEG, DOOR_OPEN = {-1: 80.0, 1: 40.0}, 0.9                                          # angolo STIMA
LEVER_DEG, LEVER_T = 120.0, 0.12                    # la maniglia gira di circa 120 gradi verso l'alto [1-43] nel primo tratto dell'argomento
GAP, DFR = 0.005, 0.024                             # gioco attorno alla porta [STIMA] e mezza larghezza del suo telaio [0.045-0.05 dalle foto del 155477]
R_TOP, R_DOOR = 0.110, 0.030                        # raggio dell'angolo alto davanti della porta anteriore e degli altri [foto 155477, +-2 cm]
SEAL = 0.006                                        # filo nero di guarnizione lungo i vetri
DOORS = (("front", BOW, MID, 0.020, 0.030, 2.20), ("rear", MID, DOOR, 0.030, 0.024, 3.10))      # nome, arco davanti e dietro, loro mezze larghezze, perno della maniglia
NL, NU = 8, 20                                      # punti sotto / sopra la massima larghezza, per lato


def lerp(a, b, t):
    return a + (b - a) * t


def exponent(s):
    """EXP interpolato con pendenze monotone (Fritsch-Carlson)"""
    T = EXP
    slope = [(b[1] - a[1]) / (b[0] - a[0]) for a, b in zip(T, T[1:])]
    m = [slope[0]] + [0.0 if a * b <= 0 else 2 * a * b / (a + b) for a, b in zip(slope, slope[1:])] + [0.0]
    for i, (a, b) in enumerate(zip(T, T[1:])):
        if s <= b[0] or i == len(T) - 2:
            d = b[0] - a[0]
            t = min(max((s - a[0]) / d, 0), 1)
            return (2 * t ** 3 - 3 * t * t + 1) * a[1] + (t ** 3 - 2 * t * t + t) * d * m[i] + (3 * t * t - 2 * t ** 3) * b[1] + (t ** 3 - t * t) * d * m[i + 1]


def even(pts, step):
    """punti a passo costante lungo una spezzata, meta' passo dai capi"""
    L = sum((b - a).length for a, b in zip(pts, pts[1:]))
    n = max(int(L / step), 1)
    out, x, i, d = [], L / n / 2, 0, 0.0
    for k in range(n):
        q = x + L * k / n
        while i < len(pts) - 2 and d + (pts[i + 1] - pts[i]).length < q:
            d += (pts[i + 1] - pts[i]).length
            i += 1
        out.append(pts[i].lerp(pts[i + 1], (q - d) / max((pts[i + 1] - pts[i]).length, 1e-9)))
    return out


def heads(o, pts, r):
    """teste di rivetti e viti da dipingere (texture_paint.shade_d): (s, y, h, raggio) di seguito in una proprieta' dell'oggetto, che resta nel .blend"""
    o["Teste"] = [float(x) for x in o.get("Teste", [])] + [float(x) for p in pts for x in (*p, r)]


class Canopy:
    def __init__(self, bx, fus):
        self.bx, self.fus = bx, fus
        rows, more = bx.resample([list(r) for r in RINGS], 8), (1.672, 1.6955, 1.7535, 1.822, ROOF)        # sei tratti nella curva davanti [M04] e il bordo dietro del vetro
        new = [next([lerp(p, q, (s - a[0]) / (b[0] - a[0])) for p, q in zip(a, b)] for a, b in zip(rows, rows[1:]) if a[0] <= s <= b[0]) for s in more]
        rows = sorted([r for r in rows if min(abs(r[0] - s) for s in more) > .004] + new)
        self.rows = [r + [exponent(r[0])] for r in rows]
        self.base = []
        for s, h in BASE:
            y = BASE_Y.get(s)
            if y is not None:
                h = self.fus_h(s, y) + 0.004
            else:
                y = self.fus_y(s, h) + 0.004
            self.base.append((s, y, h))
        self.base[-1] = (RINGS[0][2], RINGS[0][4], RINGS[0][3])

    # --- fusoliera
    def fus_h(self, s, y):
        top, bot, w, e, *_ = self.bx.section_at(self.fus, s)
        r = min(abs(y) / w, 1.0)
        return (top + bot) / 2 + (top - bot) / 2 * (1 - r ** e) ** (1 / e)

    def fus_y(self, s, h):
        top, bot, w, e, *_ = self.bx.section_at(self.fus, s)
        r = min(abs(h - (top + bot) / 2) / ((top - bot) / 2), 1.0)
        return w * (1 - r ** e) ** (1 / e)

    # --- sezioni
    def ring(self, s):
        for a, b in zip(self.rows, self.rows[1:]):
            if a[0] - 1e-9 <= s <= b[0]:
                t = (s - a[0]) / (b[0] - a[0])
                return [lerp(p, q, t) for p, q in zip(a, b)]
        return self.rows[0] if s < self.rows[0][0] else self.rows[-1]

    @staticmethod
    def on(r, y, h, off=0.0):
        """punto dell'anello alla quota h (l'anello giace in un piano inclinato)"""
        return Vector((lerp(r[0], r[2], (r[1] - h) / (r[1] - r[3])), y, h))

    def half(self, r):
        """mezza sezione sinistra, dal bordo alla mezzeria"""
        st, ht, sf, hf, yf, ym, hw, ex = r
        out = []
        for i in range(NL):
            t = 1 - i / NL
            out.append(self.on(r, ym - (ym - yf) * t ** 1.8, hw - (hw - hf) * t))
        for i in range(NU + 1):
            a = pi / 2 * i / NU
            out.append(self.on(r, ym * max(cos(a), 0) ** (2 / ex), hw + (ht - hw) * sin(a) ** (2 / ex)))
        return out

    def full(self, r):
        L = self.half(r)
        return L + [Vector((p.x, -p.y, p.z)) for p in reversed(L[:-1])]

    def at_y(self, r, y):
        """punto sopra la massima larghezza con quella y"""
        b = r[1] - r[6]
        return self.on(r, y, r[6] + b * (1 - (abs(y) / r[5]) ** r[7]) ** (1 / r[7]))

    @staticmethod
    def wide(r, h):
        """semilarghezza dell'anello alla quota h"""
        st, ht, sf, hf, yf, ym, hw, ex = r
        if h >= hw: return ym * max(1 - ((h - hw) / (ht - hw)) ** ex, 0) ** (1 / ex)
        return ym - (ym - yf) * min((hw - h) / (hw - hf), 1.0) ** 1.8

    def y_at(self, s, h):
        """semilarghezza del vetro in un punto dietro l'arco (per i controlli e per le parti fissate al vetro)"""
        lo, hi = self.rows[0][0], self.rows[-1][0]
        for _ in range(40):
            m = (lo + hi) / 2
            lo, hi = (m, hi) if self.on(self.ring(m), 0, h).x < s else (lo, m)
        return self.wide(self.ring(lo), h)

    def foot(self, s):
        """bordo inferiore del vetro alla stazione s: (y, h)"""
        pts = self.base + [(r[2], r[4], r[3]) for r in self.rows[1:]]
        for a, b in zip(pts, pts[1:]):
            if a[0] <= s <= b[0]:
                t = (s - a[0]) / (b[0] - a[0])
                return lerp(a[1], b[1], t), lerp(a[2], b[2], t)
        return pts[0][1:] if s < pts[0][0] else pts[-1][1:]

    @staticmethod
    def rail(s):
        """y della cerniera: verso l'arco il tetto e' un po' piu' stretto"""
        return lerp(0.352, RAIL_Y, min((s - BOW) / 0.5, 1))

    def column(self, s):
        """fianco sinistro alla stazione s, dal bordo alla cerniera"""
        r = self.ring(s)
        top, hw = self.at_y(r, self.rail(s)), r[6]
        up = []
        for i in range(1, 11):
            h = lerp(hw, top.z, i / 10)
            up.append(self.on(r, self.wide(r, h), h))
        return self.half(r)[:NL + 1] + up

    def lateral(self, s, sd):
        """come column, ma da sinistra a destra (per grid) sul lato sd"""
        c = self.column(s)
        return c if sd > 0 else [Vector((q.x, -q.y, q.z)) for q in reversed(c)]

    def walk(self, s, d, sd, inward=0.0):
        """punto del fianco a distanza d dal bordo (d < 0: dalla cerniera), spostato verso l'interno"""
        c = self.column(s)
        if d < 0: c, d = list(reversed(c)), -d
        for a, b in zip(c, c[1:]):
            q = (b - a).length
            if d <= q: break
            d -= q
        p = a.lerp(b, d / q)
        o = Vector((0, p.y, p.z - (self.ring(s)[6] - .05))).normalized()
        p = p - o * inward
        return Vector((p.x, sd * p.y, p.z)), Vector((0, sd * o.y, o.z))

    # --- costruzione
    def grid(self, rows, faces, verts, flip=False):
        """rows: file di punti ordinate dal muso alla coda, ogni fila da sinistra a destra: normali in fuori"""
        n0, m = len(verts), len(rows[0])
        verts += [self.bx.P(*p) for row in rows for p in row]
        for k in range(len(rows) - 1):
            for i in range(m - 1):
                f = (n0 + k * m + i, n0 + (k + 1) * m + i, n0 + (k + 1) * m + i + 1, n0 + k * m + i + 1)
                faces.append(tuple(reversed(f)) if flip else f)

    def sweep(self, name, pts, outs, half, grow=0.006, deep=0.020, mat=None, seal=(0, 0)):
        """profilo rettangolare lungo i punti; outs = direzione verso l'esterno in ogni punto; seal: smusso di guarnizione verso il vetro sui due lati (t x fuori, opposto).
        Le prime facce sono quelle interne, nere: lod.hull e canopy_break.py prendono di li' la tinta scura"""
        P = self.bx.P
        q = [P(*p) for p in pts]
        verts, faces, n = [], [], len(q)
        for i in range(n):
            t = (q[min(i + 1, n - 1)] - q[max(i - 1, 0)]).normalized()
            o = Vector((-outs[i].x, outs[i].y, outs[i].z))          # s cresce verso coda, X verso il muso
            b = t.cross(o).normalized()
            o = b.cross(t).normalized()
            prof = [(-deep, -half), (-deep, half)] + [(.0006, half + w) for w in seal[:1] if w] + [(grow, half), (grow, -half)] + [(.0006, -half - w) for w in seal[1:] if w]
            verts += [q[i] + o * d + b * w for d, w in prof]
        m = len(prof)
        for i in range(n - 1):
            for k in range(m):
                j = (k + 1) % m
                faces.append((i * m + k, i * m + j, i * m + m + j, i * m + m + k))
        faces += [tuple(range(m)), tuple(m * n - m + k for k in reversed(range(m)))]
        return self.bx.new_object(name, verts, faces, mat)

    def windshield(self):
        """(vetro centrale, laterale sinistro): file di punti dalla base all'arco"""
        r = self.ring(BOW)
        h = self.half(r)
        k = next(i for i, p in enumerate(h) if p.y < PIL_TOP)
        top = [self.at_y(r, PIL_TOP)] + list(reversed(h[:k]))        # dal montante al bordo
        base = [Vector(p) for p in self.base]

        def even(pts, n=24):                                        # n+1 punti a passo costante
            d = [0.0]
            for a, b in zip(pts, pts[1:]): d.append(d[-1] + (b - a).length)
            out = []
            for q in range(n + 1):
                x = d[-1] * q / n
                i = min(max(j for j in range(len(d)) if d[j] <= x + 1e-9), len(pts) - 2)
                out.append(pts[i].lerp(pts[i + 1], (x - d[i]) / (d[i + 1] - d[i])))
            return out
        # base infittita con la stessa spline degli anelli
        base = [Vector(p) for p in self.bx.resample([list(p) for p in base], 5)]
        A, B = even(base), even(top)
        side = [[a.lerp(b, t / 10) for a, b in zip(A, B)] for t in range(11)]
        c = [[Vector((p.x, p.y * (1 - i / 4), p.z)) for i in range(9)] for p in (A[0].lerp(B[0], t / 10) for t in range(11))]
        return c, side

    def build(self, glass, body, tub0, tub1):
        bx = self.bx
        mir = lambda p: Vector((p.x, -p.y, p.z))
        verts, faces = [], []
        c, side = self.windshield()
        self.grid(c, faces, verts)
        self.grid([list(reversed(row)) for row in side], faces, verts)
        self.grid([[mir(p) for p in row] for row in side], faces, verts)
        S = [r[0] for r in self.rows]
        ys = [RAIL_Y * (1 - i / 8) for i in range(17)]
        # tetto tra le cerniere, dall'arco alla paratia; finestrini fissi dietro le porte. I vetri delle porte sono in door()
        self.grid([[self.at_y(self.ring(s), y / RAIL_Y * self.rail(s)) for y in ys] for s in S if s <= ROOF + 1e-6], faces, verts)
        for sd in (1, -1):
            self.grid([self.lateral(s, sd) for s in S if DOOR - 1e-6 <= s <= SIDE + 1e-6], faces, verts)
        bx.new_object("Canopy", verts, faces, glass, recalc=False)

        cen = lambda r, p: Vector((0, p.y, p.z - (r[6] - 0.05)))
        # montanti trasversali
        import surfaces
        r = self.ring(BOW)
        p = self.full(r)
        o = self.sweep("CanopyFrame_1", p, [cen(r, q) for q in p], 0.020, mat=body, seal=(0, SEAL))
        heads(o, [q + Vector((.007, 0, 0)) + cen(r, q).normalized() * .006 for q in even(p, .045)], .0040)              # borchie chiare dell'arco [foto 155477]
        for i, (s, half, a, b) in enumerate(((MID, 0.030, 0, 0), (DOOR, 0.024, SEAL, 0), (SIDE, 0.018, 0, SEAL))):       # dal davanzale alla guida, un oggetto per coppia
            r, parts, pts = self.ring(s), [], []
            for sd in (1, -1):
                p = [Vector((q.x, sd * q.y, q.z)) for q in self.column(s)]
                parts.append(self.sweep("post", p, [cen(r, q) for q in p], half, mat=body, seal=(a, b) if sd > 0 else (b, a)))
                pts += [q + cen(r, q).normalized() * .006 for q in even(p, .025)]
            heads(surfaces.join(parts, f"CanopyFrame_{i + 2}"), pts, .0025)
        for nm, s, half, sl in (("CanopyFrame_bar", BAR, .025, (SEAL, SEAL)), ("CanopyFrame_5", ROOF, .020, (0, SEAL))):
            r = self.ring(s)
            p = [self.at_y(r, y) for y in ys]
            heads(self.sweep(nm, p, [cen(r, q) for q in p], half, mat=body, seal=sl), [q + cen(r, q).normalized() * .006 for q in even(p, .025)], .0025)
        for sd, t in ((1, "L"), (-1, "R")):
            # cerniere: dal punto dell'arco, dove il tetto e' un po' piu' stretto
            p = [self.at_y(self.ring(s), sd * self.rail(s)) for s in [BOW + .012] + S[1:] if s <= ROOF + 1e-6]      # comincia sotto l'arco, non davanti
            o = self.sweep(f"CanopyFrame_rail_{t}", p, [Vector((0, q.y, q.z - 2.05)) for q in p], 0.022, mat=body, seal=(0, SEAL) if sd > 0 else (SEAL, 0))
            heads(o, [q + Vector((0, q.y, q.z - 2.05)).normalized() * .006 for q in even(p, .025)], .0025)
            a, b = c[0][0], c[-1][0]
            p = [Vector((q.x, sd * q.y, q.z)) for q in (a.lerp(b, k / 8) for k in range(9))]
            out = Vector((-0.55, sd * 0.25, 0.8))
            o = self.sweep(f"CanopyFrame_wsh_{t}", p, [out] * 9, 0.024, mat=body, seal=(SEAL, SEAL))
            heads(o, [q + out.normalized() * .006 for q in even(p, .080)], .0040)
        L = [Vector(q) for q in bx.resample([list(q) for q in self.base], 4)]
        p = list(reversed(L)) + [Vector((L[0].x, 0, self.fus_h(L[0].x, 0) + 0.004))] + [mir(q) for q in L]
        o = self.sweep("CanopyFrame_base", p, [Vector((0, q.y * 1.6, 0.6)) for q in p], 0.020, grow=0.005, deep=0.015, mat=body)
        heads(o, [q + Vector((0, q.y * 1.6, 0.6)).normalized() * .005 for q in even(p, .025)], .0025)
        self.sill(body, tub0, tub1)
        self.stops(body)
        for sd, t in ((1, "L"), (-1, "R")):
            for d in DOORS:
                self.door(sd, t, d, glass, body)
        self.aft(body, [s for s in S if s >= SIDE - 1e-6], [s for s in S if s >= ROOF - 1e-6])
        self.shoulder(body)
        self.vents(body)
        self.ducts(body)

    def vents(self, body):
        """bocchette orientabili dell'aria [NATOPS fig. 1-1 n. 4; 1-41: "left forward corner of the canopy center panel" e valvola a sfera a destra dell'osservatore]:
        due sul vetro del tetto, una sul fianco destro sotto il davanzale. Posti dalla pianta; quella sul fianco 0.20 m dietro il triangolo DANGER come sul 155477 (in pianta s 2.86: +-0.10); diametro 45 mm, altezza e bocca obliqua STIMA dalle foto (155470, Cherry Point)"""
        import gear
        P = self.bx.P
        for tag, s, y in (("front", 1.78, .265), ("rear", 2.95, .27), ("side", 2.97, 0)):
            if tag == "side":
                c, o = Vector((s, -self.fus_y(s, 1.65), 1.65)), Vector((0, -1, .10)).normalized()
            else:
                r = self.ring(s)
                c = self.at_y(r, y)
                o = (c - self.at_y(r, y - .01)).cross(Vector((1, 0, 0)))
                o = (o if o.z > 0 else -o).normalized()
            u = Vector((1, 0, 0))                                          # verso coda
            w = o.cross(u)
            ring = lambda rr, z, tilt=0.0: [P(*(c + o * (z + tilt * cos(a)) + (u * cos(a) + w * sin(a)) * rr)) for a in (2 * pi * k / 16 for k in range(16))]
            tl = -.010 if tag != "side" else 0.0                           # bocca rivolta un po' indietro
            G = gear.Mesh(self.bx)
            G.rings([ring(.030, -.002), ring(.030, .003), ring(.0285, .0045), ring(.0225, .0050), ring(.0225, .030, tl), ring(.0205, .032, tl), ring(.0180, .032, tl), ring(.0175, .012)])
            if tag != "side":                                              # dentro: ghiera sul vetro e corpo della valvola, che il pilota spinge, gira e tira [NATOPS 1-39]; misure STIMA
                G.rings([ring(.0285, -.0021), ring(.0285, -.0070), ring(.0270, -.0085), ring(.0205, -.0088), ring(.0205, -.0300), ring(.0228, -.0315), ring(.0228, -.0405), ring(.0212, -.0420), ring(.0182, -.0420), ring(.0178, -.0200)])
            G.out(f"CanopyFrame_vent_{tag}", body, 40)
            G = gear.Mesh(self.bx)
            G.rings([ring(.0172, .0125), ring(.0172, .0135)])
            if tag != "side": G.rings([ring(.0177, -.0205), ring(.0177, -.0215)])
            G.out(f"CanopyFrame_ventin_{tag}", body)

    def ducts(self, body):
        """tubi bianchi dietro il finestrino fisso e ripiano nero [foto 155477, 155470, CV-60 1985]. Diametro e percorso STIMA"""
        import gear
        P = self.bx.P
        for sd, t in ((1, "L"), (-1, "R")):
            G = gear.Mesh(self.bx)
            for k in range(3):
                a = [Vector((3.62 + .052 * k, .385 - .012 * k, 2.36 - .012 * k)), Vector((3.70 + .050 * k, .425 - .012 * k, 2.29 - .010 * k)), Vector((3.745 + .048 * k, .435 - .010 * k, 2.16)), Vector((3.765 + .045 * k, .425 - .008 * k, 1.97))]
                pts = [((a[0] * (1 - x) + a[1] * 3 * x) * (1 - x) + a[2] * 3 * x * x) * (1 - x) + a[3] * x ** 3 for x in (q / 7 for q in range(8))]
                rows = []
                for i, p in enumerate(pts):
                    d = (pts[min(i + 1, 7)] - pts[max(i - 1, 0)]).normalized()
                    u = d.cross(Vector((0, 1, 0))).normalized()
                    v = d.cross(u)
                    rows.append([P(*(lambda q: (q.x, sd * q.y, q.z))(p + (u * cos(2 * pi * j / 10) + v * sin(2 * pi * j / 10)) * .020)) for j in range(10)])
                G.rings(rows)
            G.out(f"CanopyFrame_duct_{t}", body, 50)
            G = gear.Mesh(self.bx)
            G.rings([[P(s, sd * y, h) for s, y in ((3.60, .30), (3.88, .30), (3.88, .468), (3.60, .468))] for h in (2.146, 2.150)])
            G.out(f"CanopyFrame_shelf_{t}", body)

    def stops(self, body):
        """battute fisse dietro le fessure delle porte: chiudono la luce e si vedono a porta aperta"""
        import surfaces
        parts = []
        for sd in (1, -1):
            for s, half in ((BOW + .024, 0), (MID, .032), (DOOR - .028, 0)):              # all'arco e dietro solo dalla parte della porta
                q = [self.walk(s, d, sd) for d in (.001, .08, .16, .24, .32, .40, .48, .56)] + [self.walk(s, -.001, sd)]
                q = [a for a in q if a[0].z <= q[-1][0].z]
                parts.append(self.sweep("st", [a for a, _ in q], [b for _, b in q], half + .012, grow=-.0125, deep=.019, mat=body))
            for d, half in ((-.001, .036), (.001, .034)):
                q = [self.walk(BOW + (DOOR - BOW) * k / 20, d, sd) for k in range(21)]
                parts.append(self.sweep("st", [a for a, _ in q], [b for _, b in q], half, grow=-.0125, deep=.019, mat=body))
            parts.append(self.gusset(sd, body))
        surfaces.join(parts, "CanopyFrame_stop")

    def gusset(self, sd, body):
        """fondo dell'incavo a V fra l'arco e l'angolo tondo della porta davanti [M04, M09]: ribassato e scuro come le battute"""
        s0, top = BOW + .020 + GAP, .022 + GAP
        rows = []
        for k in range(7):
            a, e, r = pi / 2 + pi / 2 * k / 6, .010, R_TOP - .010
            s = s0 + e + r + r * cos(a)
            d = top + e + r - r * sin(a)                                   # dalla guida in giu'
            so, do = (s if k < 3 else s0 - .008), (d if k > 3 else top - .008)
            rows.append([self.bx.P(*self.walk(x, -max(y, .001), sd, w)[0]) for x, y, w in ((s, d, .0125), (so, do, .0125), (so, do, .019), (s, d, .019))])
        v = [p for r in rows for p in r]
        f = [(q * 4 + i, q * 4 + (i + 1) % 4, q * 4 + 4 + (i + 1) % 4, q * 4 + 4 + i) for q in range(6) for i in range(4)] + [(0, 1, 2, 3), (27, 26, 25, 24)]
        return self.bx.new_object("st", v, f, body)

    def door(self, sd, t, spec, glass, body):
        """porta laterale: vetro, telaio, maniglia esterna; appesa a un vuoto animato col suo argomento"""
        import surfaces, gear
        bx, P = self.bx, self.bx.P
        tag, sa, sb, ha, hb, hs = spec
        name = f"CanopyDoor_{t}_{tag}"
        s0, s1 = sa + ha + GAP, sb - hb - GAP
        n = 12
        S = [s0 + (s1 - s0) * k / n for k in range(n + 1)]
        verts, faces = [], []
        lo = .020 + GAP + DFR                                                 # mezzeria del telaio basso
        length = lambda s: sum((b - a).length for a, b in zip(self.column(s), self.column(s)[1:]))
        R = R_TOP if tag == "front" else R_DOOR                               # angolo alto davanti; gli altri R_DOOR
        bot, top = .020 + GAP, lambda s: length(s) - .022 - GAP               # bordi della porta lungo il fianco

        def loop(e):
            """contorno ad angoli tondi, rientrato di e: (s, distanza dal bordo del vetro). Stesso numero di punti per ogni e"""
            a, b, r, rt = s0 + e, s1 - e, max(R_DOOR - e, .006), max(R - e, .006)
            arc = lambda c, rr, f, a0, m: [(c + rr * cos(x), (bot + e + rr + rr * sin(x)) if f else None, rr, x) for x in (a0 + pi / 2 * k / m for k in range(m + 1))]
            hi = lambda s, rr, x: top(s) - e - rr + rr * sin(x)
            fix = lambda q: [(s, d if d is not None else hi(s, rr, x)) for s, d, rr, x in q]
            mid = lambda p, q, m, f=None: [(p[0] + (q[0] - p[0]) * k / m, p[1] + (q[1] - p[1]) * k / m if f is None else f(p[0] + (q[0] - p[0]) * k / m)) for k in range(1, m)]
            c1, c2, c3, c4 = fix(arc(a + r, r, 1, pi, 3)), fix(arc(b - r, r, 1, 1.5 * pi, 3)), fix(arc(b - r, r, 0, 0, 3)), fix(arc(a + rt, rt, 0, pi / 2, 6))
            return c1 + mid(c1[-1], c2[0], 12) + c2 + mid(c2[-1], c3[0], 13) + c3 + mid(c3[-1], c4[0], 12, lambda s: top(s) - e) + c4 + mid(c4[-1], c1[0], 12)

        def span(s, e):
            """estremi del contorno rientrato di e alla stazione s"""
            a, b, r, rt = s0 + e, s1 - e, R_DOOR - e, R - e
            cut = lambda x, rr: rr - max(rr * rr - max(rr - x, 0) ** 2, 0) ** .5 if rr > 0 else 0.0
            return bot + e + max(cut(s - a, r), cut(b - s, r)), top(s) - e - max(cut(s - a, rt), cut(b - s, r))
        a, b, rt = s0 + DFR, s1 - DFR, R - DFR                                 # il vetro finisce a meta' del telaio, con gli stessi angoli tondi
        G_S = [a + rt * (1 - cos(pi / 2 * k / 5)) for k in range(5)] if tag == "front" else [a, a + .003]
        G_S += [a + max(rt, .010) + (b - .006 - a - max(rt, .010)) * k / 10 for k in range(11)] + [b - .003, b]
        rows = []
        for s in G_S:
            d0, d1 = span(s, DFR)
            rows.append([self.walk(s, d0 + (d1 - d0) * k / 20, sd)[0] for k in range(21)])
        self.grid([r if sd > 0 else r[::-1] for r in rows], faces, verts)
        g = bx.new_object(name + "_glass", verts, faces, glass, recalc=False)
        # telaio: anello chiuso; dal retro (nero) al filo esterno, alla faccia in tinta, alla guarnizione sul vetro
        prof = [(2 * DFR, .012), (0, .012), (0, -.006), (2 * DFR, -.006), (2 * DFR + SEAL, -.0006)]
        v = [P(*self.walk(s, d, sd, w)[0]) for e, w in prof for s, d in loop(e)]
        m, q = len(v) // len(prof), len(prof)
        parts = [bx.new_object("dr", v, [(k * m + i, k * m + (i + 1) % m, (k + 1) % q * m + (i + 1) % m, (k + 1) % q * m + i) for k in range(q) for i in range(m)], body)]
        mid = loop(DFR)
        nails = even([self.walk(s, d, sd, -.006)[0] for s, d in mid + mid[:1]], .025)
        # maniglia esterna [fig. 1-19]: piastra che sporge sopra il telaio basso, leva piegata verso coda, lunga 0.17
        p, o = self.walk(hs, lo, sd)
        aft = (self.walk(hs + .05, lo, sd)[0] - p).normalized()
        up = (self.walk(hs, lo + .02, sd)[0] - p).normalized()
        at = lambda a, u, w: P(*(p + aft * a + up * u + o * w))
        G = gear.Mesh(bx)
        prof = [(-.030, -.014), (.030, -.014), (.030, .006), (.017, .034), (-.010, .036), (-.024, .020)]
        G.rings([[at(a, u, w) for a, u in prof] for w in (.004, .011)])
        parts.append(G.out("dr", body, 50))                                   # la piastra resta col telaio, la leva gira
        G = gear.Mesh(bx)
        path = [(0, .012, .009, .010), (.004, .012, .026, .0095), (.022, .012, .036, .0085), (.060, .013, .040, .0080), (.120, .010, .040, .0075), (.170, .004, .037, .0065)]
        rows = []
        for i, (a, u, w, r) in enumerate(path):
            d = Vector(path[min(i + 1, 5)][:3]) - Vector(path[max(i - 1, 0)][:3])
            b = d.normalized().cross(Vector((0, 1, 0))).normalized()
            c = Vector((0, 1, 0))
            rows.append([at(*(Vector((a, u, w)) + (b * cos(2 * pi * j / 10) + c * sin(2 * pi * j / 10) * 1.25) * r)) for j in range(10)])
        G.rings(rows)
        lever = G.out(name + "_lever", body, 50)
        f = surfaces.join(parts, name + "_frame")
        heads(f, nails, .0025)
        kids = [g, f]
        if sd > 0 and tag == "front":                                         # sonda della temperatura esterna sul vetro del pilota [1-33; fig. 1-1 n. 5]: stesso asse del
            c, n = Vector((2.02, .480, 1.85)), Vector((-.45, .89, 0)).normalized()        # termometro in cockpit_trim.py. Disco Ø 32 mm e bulbo da 35 mm STIMA
            lo_, hi_ = 0.0, .15                                               # dal termometro verso fuori fino al vetro
            for _ in range(30):
                m_ = (lo_ + hi_) / 2
                q = c + n * m_
                lo_, hi_ = (m_, hi_) if q.y < self.y_at(q.x, q.z) else (lo_, m_)
            c = c + n * lo_
            u, w = Vector((n.y, -n.x, 0)), Vector((0, 0, 1))
            G = gear.Mesh(bx)
            G.rings([[P(*(c + n * z + (u * cos(2 * pi * k / 12) + w * sin(2 * pi * k / 12)) * r)) for k in range(12)]
                     for r, z in ((.016, -.001), (.016, .004), (.012, .006), (.005, .007), (.005, .036), (.0025, .040))])
            kids.append(G.out(name + "_oat", body, 40))
        ax = self.hang(name, tag, s0, s1, S, sd, kids, body)
        # leva su un perno normale al telaio: a riposo verso coda, in basso; a porta aperta in alto
        c = at(0, .012, .020)
        u, w = (at(.05, .012, .020) - c).normalized(), (at(0, .012, .070) - c).normalized()
        fr = Matrix((u, w.cross(u), w)).transposed().to_4x4()
        fr.translation = c
        e = [bpy.data.objects.new(name + q, None) for q in ("_lever_axis", "_lever_ax")]
        for q in e:
            q.empty_display_size = .05
            bpy.context.scene.collection.objects.link(q)
        e[0].parent = ax
        e[0].matrix_parent_inverse = ax.matrix_world.inverted()
        e[0].matrix_basis = fr
        e[1].parent = e[0]
        sg = 1 if w.cross(u).dot(at(0, .062, .020) - c) > 0 else -1
        bx.animate(e[1], DOOR_ARG[sd, tag], name + "_lever", {0: 0, LEVER_T: sg * LEVER_DEG, 1: sg * LEVER_DEG}, axis=2)
        bpy.context.view_layer.update()
        lever.parent = e[1]
        lever.matrix_parent_inverse = fr.inverted()

    def hang(self, name, tag, s0, s1, S, sd, kids, body):
        """cerniera della porta: retta sopra il punto piu' alto della guida, cosi' il bordo non rientra nel tetto; asta telescopica sulla porta del pilota"""
        bx, P = self.bx, self.bx.P
        T = [P(*self.walk(s, -.001, sd)[0]) for s in S]
        a = (T[0] - T[-1]).normalized()                                       # lungo la cerniera, verso il muso
        low = P(*self.walk((s0 + s1) / 2, -.08, sd)[0]) - P(*self.walk((s0 + s1) / 2, -.001, sd)[0])
        c = (low - a * low.dot(a)).normalized()                               # verso il basso lungo il fianco
        b = c.cross(a)
        fr = Matrix((a, b, c)).transposed().to_4x4()
        out = P(0, sd, 0) - P(0, 0, 0)
        bo = b if b.dot(out) > 0 else -b                                      # verso l'esterno
        fr.translation = T[0] + c * min((q - T[0]).dot(c) for q in T) + bo * (max((q - T[0]).dot(bo) for q in T) + .004)
        sg = 1 if a.cross(c).dot(out) > 0 else -1

        def empty(nm, m, parent=None):
            e = bpy.data.objects.new(nm, None)
            e.empty_display_size = .1
            bpy.context.scene.collection.objects.link(e)
            e.parent = parent
            e.matrix_basis = m
            bpy.context.view_layer.update()
            return e
        hinge = empty(name + "_hinge", fr)
        ax = empty(name + "_open", Matrix.Identity(4), hinge)
        V = [DOOR_OPEN * k / 9 for k in range(10)] + [1.0]
        ang = lambda v: sg * DOOR_DEG[sd] * min(v / DOOR_OPEN, 1)
        bx.animate(ax, DOOR_ARG[sd, tag], name, {v: ang(v) for v in V}, axis=0)
        if tag == "front":                                                    # asta [1-43: destra porta tutta aperta, sinistra a meta'; misure STIMA]
            B, E = (P(*self.walk(s0 + .034, -d, sd, .042)[0]) for d in (.150, .440))
            loc = fr.inverted()
            B_, E_ = loc @ B, loc @ E
            B_.x = E_.x = (B_.x + E_.x) / 2                                   # piano perpendicolare alla cerniera
            plane = lambda q: degrees(atan2(q.z, q.y))
            E_at = lambda v: Matrix.Rotation(radians(ang(v)), 4, 'X') @ E_
            f0, L0, L1 = plane(E_ - B_), (E_ - B_).length, (E_at(DOOR_OPEN) - B_).length
            keys, last = {}, 0.0
            for v in V:
                w = (plane(E_at(v) - B_) - f0 + 180) % 360 - 180
                keys[v] = w
            print("PORTA asta: chiusa %.3f aperta %.3f" % (L0, L1))
            u = (E_ - B_).normalized()
            wB, wE = fr @ B_, fr @ E_
            du = (wE - wB).normalized()
            tube = L0 - .012
            barrel = bx.cylinder(name + "_rod_barrel", wB, wB + du * tube, .008, body, n=12)
            rod = bx.cylinder(name + "_rod", wE, wE - du * tube, .006, body, n=12)
            e1 = empty(name + "_rodA", Matrix.Translation(B_), hinge)
            e2 = empty(name + "_rodB", Matrix.Translation(E_), ax)
            bx.animate(e1, DOOR_ARG[sd, tag], name + "_rodA", keys, axis=0)
            bx.animate(e2, DOOR_ARG[sd, tag], name + "_rodB", {v: keys[v] - ang(v) for v in V}, axis=0)
            for o, e in ((barrel, e1), (rod, e2)):
                o.parent = e
                o.matrix_parent_inverse = (fr @ Matrix.Translation(B_ if e is e1 else E_)).inverted()
            print("PORTA asta: sovrapposizione a porta aperta %.3f" % (2 * tube - L1))
        for o in kids:
            o.parent = ax
            o.matrix_parent_inverse = fr.inverted()
        return ax

    def sill(self, body, tub0, tub1):
        """bordo dell'abitacolo: fianco fino al vetro, piano d'appoggio, bordo interno sulla vasca. Dietro la vasca prosegue fino
        all'ala (4.62): li' il guscio della fusoliera ha le spalle tonde e lasciava un buco sotto CanopyFrame_aft [fianco continuo: fig. 1-6]"""
        bx = self.bx
        for sd, t in ((1, "L"), (-1, "R")):
            verts, faces, end = [], [], tub1 + 0.05
            stations = [tub0 - 0.06 + (end - tub0 + 0.06) * k / 30 for k in range(31)] + [end + (4.62 - end) * k / 8 for k in range(1, 9)]
            n = len(stations) - 1
            for s in stations:
                aft = min(max((s - tub1) / 0.05, 0), 1)      # 0 sulla vasca, 1 dietro
                sec = bx.section_at(self.fus, s)
                yd, hd = bx.ring_pt(sec, 4)
                y, h = self.foot(s)
                yd = lerp(yd, 0.230, aft)
                hd = lerp(hd, h, aft)
                ha = lerp(min(h - 0.03, bx.ring_pt(sec, 2)[1]), 1.72, aft)
                o = lerp(-0.008, 0.007, min(max((s - 1.59) / 0.06, 0), 1))                       # sotto il parabrezza resta sotto la pelle: il giunto e' CanopyFrame_base
                row = [(self.fus_y(s, ha) - 0.004 - (0.007 - o) / 2, ha), (y + o, h - 0.004), (y + o, h + 0.008)]
                for q in range(1, 6):
                    yy = lerp(y + o, yd - 0.030, q / 5)
                    row.append((yy, max(lerp(h, hd, q / 5) + 0.008, min(self.fus_h(s, yy) + 0.006, h + 0.06) if yy > yd else 0)))
                row.append((yd - 0.030, row[-1][1] - 0.050))
                verts += [bx.P(s, sd * a, b) for a, b in row]
            m = len(row)
            for k in range(n):
                for i in range(m):
                    j = (i + 1) % m
                    faces.append((k * m + i, k * m + j, k * m + m + j, k * m + m + i))
            faces += [tuple(range(m)), tuple(n * m + i for i in reversed(range(m)))]
            bx.new_object(f"CanopyFrame_sill_{t}", verts, faces, body)

    def aft(self, body, sides, full):
        """dietro: fianchi opachi, paratia, carenatura fino all'ala"""
        def puff(row, d):
            return [q + Vector((0, q.y, q.z - 2.1)).normalized() * d for q in row]
        verts, faces = [], []
        self.grid([puff(self.full(self.ring(s)), 0.006) for s in full], faces, verts)
        for flip, d in ((False, 0.006), (True, -0.004)):
            for sd in (1, -1):
                rows = []
                for s in sides:
                    if s > ROOF + 1e-6: continue
                    r = self.ring(s)
                    top = self.at_y(r, RAIL_Y)
                    # stesso numero di punti in ogni fila: sotto quelli della sezione, sopra fino alla cerniera
                    low = self.half(r)[:NL + 1]
                    up = []
                    hw = r[6]
                    for i in range(1, 9):
                        h = lerp(hw, top.z, i / 8)
                        up.append(self.on(r, self.wide(r, h), h))
                    row = puff(low + up, d)
                    rows.append(row if sd > 0 else [Vector((q.x, -q.y, q.z)) for q in reversed(row)])
                self.grid(rows, faces, verts, flip)
        # paratia dietro l'osservatore, a due facce
        r, e = self.ring(BULK), self.ring(ROOF)
        f = [q for q in self.half(r) if q.z < BULK_H - .01] + [self.on(r, self.wide(r, BULK_H), BULK_H)]
        f = [Vector((f[0].x, 0.46, 1.62))] + f
        f += [Vector((q.x, -q.y, q.z)) for q in reversed(f)]
        arc = [self.on(e, self.wide(e, BULK_H), BULK_H)] + [q for q in self.half(e) if q.z > BULK_H + .01]
        arc += [Vector((q.x, -q.y, q.z)) for q in reversed(arc[:-1])]
        k = self.wide(r, BULK_H) / arc[0].y
        low = [self.on(r, q.y * k, BULK_H) for q in arc]                     # sopra: parete inclinata fino al bordo del vetro
        for rev in (False, True):
            n0, off = len(verts), 0.004 if rev else 0
            verts += [self.bx.P(q.x + off, q.y, q.z) for q in f]
            idx = [n0 + i for i in range(len(f))]
            faces.append(tuple(reversed(idx)) if rev else tuple(idx))
            self.grid([[q + Vector((off, 0, 0)) for q in row] for row in (low, arc)], faces, verts, flip=rev)
        self.bx.new_object("CanopyFrame_aft", verts, faces, body, recalc=False)

    def shoulder(self, body, s0=4.590, s1=5.60):
        """raccordo sotto l'ala: dietro il tettuccio il fianco era 2-4 cm piu' largo del guscio della fusoliera e finiva in uno scalino a s 4.62.
        In pianta e di fianco la fig. 1-1 da' una linea continua [lunghezza del raccordo STIMA]"""
        bx = self.bx
        r = self.ring(s0)
        y0, h0 = self.foot(s0)
        low = 1.70
        H = [low, low + .004] + [low + .02 + (h0 - low - .02) * k / 5 for k in range(6)] + [h0 + .012] + [h0 + .012 + (2.44 - h0 - .012) * k / 9 for k in range(1, 10)]

        def front(h):
            if h <= h0 + .010:                       # bordo dell'abitacolo (sill)
                return lerp(self.fus_y(s0, 1.72) - .001, y0 + .009, max(0.0, (h - 1.72) / (h0 - 1.72)))
            return self.wide(r, h) + .009
        for sd, t in ((1, "L"), (-1, "R")):
            verts, faces, rows = [], [], []
            for k in range(17):
                u = k / 16
                s, e = s0 + (s1 - s0) * u, u * u * (3 - 2 * u)
                row = []
                for i, h in enumerate(H):
                    f = self.fus_y(s, h)
                    y = lerp(front(h), f, e) + (.0015 if 0 < i else 0)
                    if i == 0 or k == 16:            # bordi dentro la pelle
                        y = f - .003
                    row.append(Vector((s, sd * max(y, f - .003), h)))
                rows.append(row if sd > 0 else row[::-1])
            self.grid(rows, faces, verts)
            bx.new_object(f"Shoulder_{t}", verts, faces, body, recalc=False)
