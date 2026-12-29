"""
Gondole dei motori dell'OV-10D: muso della cappottatura con le due bocche, presa laterale, raccordi con l'ala, portello del radiatore olio, soppressore
infrarosso, ogiva. Chiamato da build_exterior.py (X). Quote P(s, y, h).

Fonti: NATOPS NAVAIR 01-OV10D-1 fig. 1-1 foglio 2 (p015, 117.6 px/m), fig. 1-6 (p021), testo 1-11 e 1-12; foto net-maquettes dell'OV-10D 155494 (n. 17, 18, 38-45, 77, 78,
88, 89); conferme d'epoca su Wikimedia Commons: OV-10D a Point Mugu 1983, Cherry Point 1984, CV-60 1985.
Nessuna di queste parti e' quotata: le misure vengono dalle foto (+-10-15%) e sono STIME, salvo dove e' citata una figura.
"""
from math import acos, atan2, copysign, cos, pi, radians, sin, sqrt
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt
import bpy, bmesh

FRONT, JOIN = 3.965, 4.25                            # orlo della cappottatura, a filo dietro l'ogiva; anello dove comincia il loft della trave (e' una stazione di BOOM)
CRESCENT, RING_R = 0.082, 0.238                      # mezzaluna: r 0.32 in alto, 0.26 a 45 gradi, poi il giro dell'ogiva
SLOT = (2.268, 0.108, 0.036)                         # feritoia: quota del centro, mezza larghezza, mezza altezza
SCOOP = dict(s=4.555, h=1.75)                        # bocca della presa laterale: s rimisurata sulle foto 43 e 44 fra orlo dell'ogiva e paratia
SUPP_H = 1.96                                        # asse del soppressore: foto 17 (la fig. 1-6, che disegna ancora il moncone dell'A, darebbe 1.84-1.90)
NOZZLE = (5.56, 0.575, SUPP_H)                       # centro della bocca posteriore, dall'asse trave: engines_nozzles in OV-10D.lua
OIL = (4.43, 4.58, 0.22)                             # portello del radiatore olio: s davanti, s dietro, mezza larghezza [pianta di fig. 1-6]
OIL_OPEN = 25                                        # apertura in gradi [STIMA: bordo 6 cm sopra l'ala]


# ------------------------------------------------------------------ attrezzi
class Bag:
    """raccoglie piu' superfici in un oggetto solo; punti Blender, facce gia' orientate"""
    def __init__(self, X): self.X, self.v, self.f = X, [], []

    def add(self, v, f):
        o = len(self.v)
        self.v += [Vector(p) for p in v]
        self.f += [tuple(o + i for i in q) for q in f]
        return self

    def rings(self, rr, inward=False, closed=True, ref=None):
        """pelle fra anelli. Verso: fuori dall'asse degli anelli (o da ref), dentro con inward"""
        n, m = len(rr[0]), len(rr)
        v = [Vector(p) for r in rr for p in r]
        f = [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for k in range(m - 1) for i in range(n if closed else n - 1)]
        s = 0.0
        for q in f:
            k = q[0] // n
            c = ref or sum((v[j] for j in range(k * n, k * n + 2 * n)), Vector()) / (2 * n)
            a, b, d = v[q[0]], v[q[1]], v[q[2]]
            e = v[q[3]]
            s += (d - a).cross(e - b).dot((a + b + d + e) / 4 - c)
        if (s < 0) != inward:
            f = [tuple(reversed(q)) for q in f]
        return self.add(v, f)

    def cap(self, ring, want):
        v = [Vector(p) for p in ring]
        nn = sum(((v[i] - v[0]).cross(v[i + 1] - v[0]) for i in range(1, len(v) - 1)), Vector())
        idx = tuple(range(len(v)))
        return self.add(v, [idx if nn.dot(Vector(want)) >= 0 else tuple(reversed(idx))])

    def box(self, a, b):
        """scatola fra due angoli (s, y, h)"""
        lo, hi = [min(p, q) for p, q in zip(a, b)], [max(p, q) for p, q in zip(a, b)]
        v = [self.X.P(s, y, h) for s in (hi[0], lo[0]) for y in (lo[1], hi[1]) for h in (lo[2], hi[2])]
        return self.add(v, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])

    def stud(self, p, n, r, up, k=8):
        """testa di vite bombata sul punto p, normale n"""
        n = Vector(n).normalized()
        u = n.cross(Vector((0.3, 0.2, 1))).normalized()
        w = n.cross(u)
        ring = lambda rr, z: [p + (u * cos(2 * pi * i / k) + w * sin(2 * pi * i / k)) * rr + n * z for i in range(k)]
        a, b = ring(r, -0.001), ring(r * 0.65, up)
        self.rings([a, b])
        return self.cap(b, n)

    def out(self, name, mat, smooth=40):
        return self.X.new_object(name, self.v, self.f, mat, smooth_angle=smooth, recalc=False)


class Skin:
    """pelle della trave come funzione: sezioni infittite una volta sola"""
    def __init__(self, X, boom, by):
        self.X, self.by, self.rows = X, by, X.resample([list(r) for r in boom], 16)

    def sec(self, s):
        for a, b in zip(self.rows, self.rows[1:]):
            if s <= b[0]:
                t = max((s - a[0]) / (b[0] - a[0]), 0.0)
                return [p + (q - p) * t for p, q in zip(a[1:], b[1:])]
        return self.rows[-1][1:]

    def side(self, s, h):
        """semilarghezza a quota h"""
        top, bot, w, e, lo = self.sec(s)
        q = h - (top + bot) / 2
        k = lo if q < 0 else e
        return w * (1 - min(abs(q) / ((top - bot) / 2), 1) ** k) ** (1 / k)

    def reach(self, s, a):
        """distanza della pelle dall'asse dell'elica nella direzione a (0 = in alto, pi/2 = verso +y)"""
        top, bot, w, e, lo = self.sec(s)
        hc, hh, x, z = (top + bot) / 2, (top - bot) / 2, abs(sin(a)), cos(a)
        r0, r1 = 0.0, 1.2
        for _ in range(40):
            r = (r0 + r1) / 2
            q = self.X.PROP_H + r * z - hc
            k = lo if q < 0 else e
            if (r * x / w) ** k + (abs(q) / hh) ** k < 1: r0 = r
            else: r1 = r
        return r0

    def at(self, s, a):
        """punto della sezione all'angolo a della superellisse (come il loft): (scarto dall'asse trave >= 0, h)"""
        top, bot, w, e, lo = self.sec(s)
        k = 2 / (lo if sin(a) < 0 else e)
        return w * abs(cos(a)) ** k, (top + bot) / 2 + (top - bot) / 2 * copysign(abs(sin(a)) ** k, sin(a))

    def angle(self, s, h):
        """angolo a cui il fianco passa per la quota h"""
        top, bot, w, e, lo = self.sec(s)
        q = (h - (top + bot) / 2) / ((top - bot) / 2)
        k = (lo if q < 0 else e) / 2
        x = min(abs(q), 1) ** k
        return copysign(atan2(x, sqrt(max(1 - x * x, 0))), q)

    def P(self, sd, s, h, d=0.0):
        """punto del fianco sd, d metri fuori dalla pelle"""
        return self.X.P(s, self.by + sd * (self.side(s, h) + d), h)


def inside(poly, p):
    c = False
    for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]):
        if (y0 > p[1]) != (y1 > p[1]) and p[0] < (x1 - x0) * (p[1] - y0) / (y1 - y0) + x0:
            c = not c
    return c


def weave(outer, holes, extra):
    """triangoli nel piano fra un contorno, i suoi fori e i punti sparsi: (indici su outer + fori + extra), antiorari"""
    pts, edges = [], []
    for loop in [outer] + holes:
        o, n = len(pts), len(loop)
        pts += loop
        edges += [(o + i, o + (i + 1) % n) for i in range(n)]
    pts += extra
    vs, _e, fs, src, _es, _fs = delaunay_2d_cdt([Vector(p) for p in pts], edges, [], 0, 1e-7)
    assert len(vs) == len(pts), "punti in piu' nella triangolazione"
    back = [s[0] for s in src]
    out = []
    for f in fs:
        c = sum((vs[i] for i in f), Vector((0, 0))) / 3
        if inside(outer, c) and not any(inside(h, c) for h in holes):
            a, b, d = (vs[i] for i in f)
            out.append(tuple(back[i] for i in (f if (b - a).cross(d - a) > 0 else tuple(reversed(f)))))
    return out


# ------------------------------------------------------------------ muso della cappottatura
def lip_r(a):
    """raggio della bocca attorno all'ogiva nella direzione a: mezzaluna in alto, altrove un giro sottile"""
    x = abs((a + pi) % (2 * pi) - pi) / radians(70)
    return RING_R + (CRESCENT * cos(pi / 2 * x) ** 2 if x < 1 else 0)


def cowl(X, side, by, boom, cut, body, dark):
    """gondola e trave in un guscio solo: loft da s 4.25 in poi, davanti la pelle che si chiude tonda sull'ogiva, con la mezzaluna dell'aria motore e la feritoia
    del radiatore olio nella corona [funzioni dedotte: 'sopra il mozzo', 1-11]. Ritorna (trave, pelle, raccolta dei condotti neri)"""
    K, H = Skin(X, boom, by), X.PROP_H
    P = lambda a, r, s: X.P(s, by + r * sin(a), H + r * cos(a))
    N, W = 72, 0.058                                 # colonne; lunghezza dello smusso della faccia
    ang = [2 * pi * j / N for j in range(N)]

    def edge(a):
        e = lip_r(a)
        return e, max(min(0.012, 0.45 * (K.reach(FRONT + 0.02, a) - e)), 0.002)

    def face(a, q):
        """profilo della faccia: q da 0 (orlo) a pi/2 (fianco)"""
        e, l = edge(a)
        s = FRONT + W * (1 - cos(q))
        return max(e + l + (K.reach(s, a) - e - l) * sin(q), e + l), s
    rows = []
    for k in range(4):                               # labbro tondo, dal condotto alla faccia
        q = pi / 2 * k / 4
        rows.append([P(a, e + l * (1 - cos(q)), FRONT + l * (1 - sin(q))) for a in ang for e, l in (edge(a),)])
    qs = [pi / 2 * k / 9 for k in range(10)]
    first = len(rows)
    rows += [[P(a, *face(a, q)) for a in ang] for q in qs]
    rows += [[P(a, K.reach(s, a), s) for a in ang] for s in (4.06, 4.10, 4.15, 4.20)]
    v = [p for r in rows for p in r]
    B, lastq = 5, first + 9                          # zona della feritoia: colonne -B..B, righe della faccia, tolta dalla griglia e rifatta col foro
    f = [(k * N + j, (k + 1) * N + j, (k + 1) * N + (j + 1) % N, k * N + (j + 1) % N) for k in range(len(rows) - 1) for j in range(N)
         if not (first <= k < lastq and (j < B or j >= N - B))]
    # cucitura con l'anello da 40 punti del loft
    top, bot, w, e, lo = next(r for r in boom if abs(r[0] - JOIN) < 1e-6)[1:]
    ring = [(atan2(y, (top + bot) / 2 + z - H) % (2 * pi), y, (top + bot) / 2 + z) for y, z in X.superellipse(40, w, (top - bot) / 2, e, lo)]
    ring.sort()
    o, base = len(v), (len(rows) - 1) * N
    v += [X.P(JOIN, by + y, h) for _a, y, h in ring]
    i = j = 0
    A, C = ang + [2 * pi], [r[0] for r in ring] + [2 * pi + ring[0][0]]
    while i < N or j < len(ring):
        if j >= len(ring) or i < N and A[i + 1] <= C[j + 1]:
            f.append((base + i, o + j % len(ring), base + (i + 1) % N)); i += 1
        else:
            f.append((base + i % N, o + j, o + (j + 1) % len(ring))); j += 1
    # feritoia: contorno a superellisse un po' arcuato, nella vista di fronte
    h0, hw, hh = SLOT
    n = 36
    hole = [(x, h0 - 0.55 * x * x + z) for x, z in X.superellipse(n, hw, hh, 2.7)]

    def on_face(x, h):
        a, r = atan2(x, h - H), sqrt(x * x + (h - H) ** 2)
        lo_, hi_ = 0.0, pi / 2
        for _ in range(40):
            m = (lo_ + hi_) / 2
            lo_, hi_ = (m, hi_) if face(a, m)[0] < r else (lo_, m)
        return X.P(face(a, lo_)[1], by + x, h)
    cols = [(j % N) for j in range(-B, B + 1)]
    flat = lambda p: (p.y - by, p.z + X.ORIGIN_H)
    loop = [first * N + c for c in cols] + [k * N + cols[-1] for k in range(first + 1, lastq + 1)] + [lastq * N + c for c in reversed(cols[:-1])] + [k * N + cols[0] for k in range(lastq - 1, first, -1)]
    extra = []
    for k in range(first + 1, lastq):
        for c in cols[1:-1]:
            x, h = flat(v[k * N + c])
            if ((abs(x) / (hw + 0.010)) ** 2.7 + (abs(h - h0 + 0.55 * x * x) / (hh + 0.009)) ** 2.7) > 1:
                extra.append(k * N + c)
    halo = [(x * (1 + 0.007 / hw), h0 - 0.55 * x * x + (h - h0 + 0.55 * x * x) * (1 + 0.006 / hh)) for x, h in hole]       # giro di punti attorno al foro: triangoli regolari
    o = len(v)
    v += [on_face(*p) for p in hole] + [on_face(*p) for p in halo]
    idx = loop + list(range(o, o + n)) + extra + list(range(o + n, o + 2 * n))
    tri = weave([flat(v[q]) for q in loop], [hole], [flat(v[q]) for q in extra] + halo)
    f += [tuple(idx[q] for q in reversed(t)) for t in tri]
    back = Vector((-0.21, 0, 0.045)).normalized()    # condotto alto: inclinato verso il portello del radiatore sul dorso
    lips, l = [], 0.007
    for k in range(1, 5):
        q = pi / 2 * k / 4
        ring_ = []
        for i in range(n):
            (x0, z0), (x1, z1) = hole[i - 1], hole[(i + 1) % n]
            d = Vector((0, -(z1 - z0), x1 - x0)).normalized()        # verso il centro del foro
            ring_.append(v[o + i] + d * l * sin(q) + back * l * (1 - cos(q)))
        lips.append(ring_)
    # orientamento della griglia: fuori = lontano dall'asse / in avanti
    a_, b_, c_ = (v[q] for q in f[N * 6][:3])
    if (b_ - a_).cross(c_ - a_).dot(a_ - X.P(4.3, by, 2.0)) < 0:
        f = [tuple(reversed(q)) for q in f]
    bag = Bag(X)
    bag.add(v, f)
    bag.rings([v[o:o + n]] + lips, inward=True)
    st = [r for r in X.resample([list(r) for r in boom], 4) if r[0] > JOIN - 1e-6]
    tail = X.loft("tmp_boom", st, y0=by, material=body, n_pts=40, sub=1, cut=cut, caps=(False, True))
    bag.add([q.co for q in tail.data.vertices], [tuple(p.vertices) for p in tail.data.polygons])
    bpy.data.objects.remove(tail)
    skin = X.new_object(f"Boom_{side}", bag.v, bag.f, body)
    # condotti veri, neri: mezzaluna profonda 0.20 attorno a un tamburo, feritoia 0.21
    duct = Bag(X)
    duct.rings([[P(a, edge(a)[0], s + (0 if s > 4 else edge(a)[1])) for a in ang] for s in (FRONT, 4.05, 4.17)], inward=True)
    hub = [[P(a, r, s) for a in ang] for r, s in ((0.150, FRONT + 0.004), (0.222, FRONT + 0.004), (0.222, 4.17))]
    duct.rings(hub[1:])
    duct.rings(hub[:2], ref=X.P(4.3, by, H))
    duct.rings([hub[2], [P(a, edge(a)[0], 4.17) for a in ang]], ref=X.P(4.6, by, H))
    deep = [p + back * 0.20 for p in lips[-1]]
    duct.rings([lips[-1], deep], inward=True)
    duct.cap(deep, (1, 0, 0))
    return skin, K, duct


# ------------------------------------------------------------------ presa laterale
def recut(X, obj, by, sd, box, loop):
    """toglie dal fianco sd della trave le facce col centro nel riquadro (s0, s1, h0, h1) e richiude attorno a loop = [((s, h), punto), ...]"""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    co = lambda c: (X.ORIGIN_S - c.x, c.z + X.ORIGIN_H)
    fs = []
    for q in bm.faces:
        c = q.calc_center_median()
        s, h = co(c)
        if (c.y - by) * sd > 0.2 and box[0] < s < box[1] and box[2] < h < box[3]:
            fs.append(q)
    rim = [e for q in fs for e in q.edges if sum(g in fs for g in e.link_faces) == 1]
    link = {}
    for e in rim:
        a, b = e.verts
        link.setdefault(a, []).append(b); link.setdefault(b, []).append(a)
    assert fs and all(len(q) == 2 for q in link.values()), "contorno non semplice nella pelle della trave"
    ring, prev = [rim[0].verts[0]], None
    while True:
        nxt = next(q for q in link[ring[-1]] if q is not prev)
        if nxt is ring[0]: break
        prev = ring[-1]; ring.append(nxt)
    assert len(ring) == len(link)
    outer = [co(q.co) for q in ring]
    assert all(inside(outer, p) for p, _ in loop), "foro fuori dal riquadro"
    bmesh.ops.delete(bm, geom=fs, context='FACES')
    vs = ring + [bm.verts.new(p) for _, p in loop]
    for t in weave(outer, [[p for p, _ in loop]], []):
        a, b, c = (vs[i] for i in t)
        flip = (b.co - a.co).cross(c.co - a.co).y * sd < 0
        q = bm.faces.new((c, b, a) if flip else (a, b, c))
        q.smooth = True
    bm.normal_update()
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.set_sharp_from_angle(angle=radians(40))


def scoop(X, side, by, boom_obj, K, duct, body):
    """presa sul lato DESTRO di tutte e due le gondole (esterna a destra, interna a sinistra: non e' speculare) [foto 42-44 e 04; CV-60 1985]:
    rampa incavata che si apre in avanti, fessura sottile, montante, bocca con labbro tondo e gobba che si spegne prima della paratia.
    In fig. 1-7 li' c'e' lo starter-generatore: raffreddamento del generatore e' una deduzione"""
    sd, h0, sm = -1, SCOOP["h"], SCOOP["s"]
    S = lambda s, z, d=0.0: K.P(sd, s, h0 + z, d)
    out = Vector((0, sd, 0))
    bag = Bag(X)
    # rampa: contorno sulla pelle, pareti e fondo
    st = [(sm - 0.150, 0.084, 0.0), (sm - 0.125, 0.080, 0.004), (sm - 0.100, 0.0755, 0.010), (sm - 0.075, 0.0715, 0.0165), (sm - 0.050, 0.068, 0.0225), (sm - 0.030, 0.066, 0.027)]
    end = sm + 0.050
    loop = [(s, w) for s, w, _ in st] + [(end, 0.064)]
    zs = [-1, -0.94, -0.6, -0.2, 0.2, 0.6, 0.94, 1]
    path = [(s, w) for s, w in loop] + [(end, 0.064 * z) for z in (0.4, -0.4)] + [(s, -w) for s, w in reversed(loop)] + [(st[0][0], st[0][1] * z) for z in (-0.6, -0.2, 0.2, 0.6)]
    recut(X, boom_obj, by, sd, (sm - 0.215, sm + 0.12, h0 - 0.14, h0 + 0.20), [((s, h0 + z), S(s, z)) for s, z in path])
    deep = lambda d, z: -d * min(1.0, (1 - abs(z)) / 0.045)          # il fondo sale dritto ai bordi: spigolo appena smussato
    rows = [[S(s, w * z, deep(d, z)) for z in zs] for s, w, d in st]
    bag.rings(rows, closed=False, ref=X.P(sm, by, h0))
    dk = [[S(s, w * z, -d if abs(z) < 0.99 else 0.0) for z in zs] for s, w, d in ((sm - 0.030, 0.066, 0.027), (sm - 0.026, 0.066, 0.050), (end, 0.064, 0.050), (end + 0.001, 0.064, 0.0))]
    duct.rings(dk, closed=False, ref=X.P(sm, by, h0))
    # montante fra fessura e bocca, tondo davanti e dietro
    bar = [(sm - 0.017 + 0.0135 * (1 - cos(pi * i / 6)), -0.013 + 0.010 * sin(pi * i / 6)) for i in range(7)] + [(sm - 0.017 + 0.0135 * (1 + cos(pi * i / 6)), -0.013 - 0.010 * sin(pi * i / 6)) for i in range(1, 6)]
    bag.rings([[S(s, z, d) for s, d in bar] for z in (-0.064, -0.03, 0.03, 0.064)])
    # gobba: sezioni a U appoggiate alla pelle
    m = 15

    def arch(s, w, p, low=-0.004):
        r = []
        for i in range(m):
            a = pi * i / (m - 1)
            r.append(S(s, w * copysign(abs(cos(a)) ** 0.42, cos(a)) + 0.0, low + (p - low) * sin(a) ** 0.42))
        return r
    p = lambda s: 0.065 * max(1 - max((s - sm - 0.03) / 0.225, 0) ** 2.3, 0) ** 0.75
    lip = [arch(sm + 0.012, 0.074, 0.052)] + [arch(sm + 0.006 - 0.006 * sin(q) * 1.0, 0.0805 - 0.0065 * cos(q), 0.0585 - 0.0065 * cos(q)) for q in (0.0, pi / 4, pi / 2, 3 * pi / 4)]
    rr = lip + [arch(s, 0.087 - 0.010 * max((s - sm - 0.03) / 0.225, 0) ** 2, p(s)) for s in (sm + 0.008, sm + 0.05, sm + 0.10, sm + 0.145, sm + 0.18, sm + 0.21, sm + 0.232, sm + 0.246, sm + 0.253)]
    rr.append(arch(sm + 0.256, 0.074, -0.003))
    ref = X.P(sm + 0.1, by + sd * (K.side(sm, h0) - 0.05), h0)
    bag.rings(rr[4:], closed=False, ref=ref)
    bag.rings(rr[:5], closed=False, ref=X.P(sm + 0.05, by + sd * (K.side(sm, h0) + 0.02), h0))
    # interno nero
    inner = [arch(s, 0.074, 0.052) for s in (sm + 0.012, sm + 0.120)]
    duct.rings(inner, closed=False, inward=True, ref=ref)
    duct.cap(inner[1], (1, 0, 0))
    return bag.out(f"CowlScoop_{side}", body, 50)


# ------------------------------------------------------------------ raccordi con l'ala
def wing_pt(X, q):
    """profilo dell'ala: q < 0 ventre, 0 bordo d'attacco, > 0 dorso; frazione di corda = q^2. Rende (s, h) e la normale (ds, dh)"""
    def at(q):
        x = q * q
        return X.WING_LE_S + X.WING_CHORD * x, X.WING_H + X.WING_CHORD * (X.naca_yc(0.02, 0.4, x) + copysign(X.naca_yt(0.15, x), q))
    (s0, z0), (s1, z1) = at(q - 1e-3), at(q + 1e-3)
    return at(q), Vector((z1 - z0, 0, s1 - s0)).normalized()


def roof(X, K, s, y):
    """quota del dorso, gondola o ala, a y metri dall'asse della trave"""
    t, b, hw, e, _lo = K.sec(s)
    g = (t + b) / 2 + (t - b) / 2 * (1 - min(abs(y) / hw, 1) ** e) ** (1 / e)
    return max(g, wing_pt(X, sqrt((s - X.WING_LE_S) / X.WING_CHORD))[0][1]) if s > X.WING_LE_S else g


def lerp(pts, x):
    for (a, *u), (b, *w) in zip(pts, pts[1:]):
        if x <= b:
            t = min(max((x - a) / (b - a), 0), 1)
            t = t * t * (3 - 2 * t)
            return [p + (q - p) * t for p, q in zip(u, w)]
    return list(pts[-1][1:])


# bordo del raccordo sull'ala: (q, distanza dall'asse della gondola); q^2 = frazione di corda, negativo sul ventre
WING_EDGE = ((-0.454, 0.402), (-0.16, 0.487), (0.15, 0.487), (0.31, 0.375))
BULKHEAD = ((4.81, 2.30), (4.86, 1.45))              # paratia, un po' inclinata [linea di fig. 1-1 foglio 2]


def panel_lines(name, s, y, h, nrm, cfg):
    """per livery.py: distanza dalle giunzioni vere della cappottatura, dalle file di chiodi e dal centro delle chiusure (con il loro raggio). Al posto degli anelli a 4.42 e 5.07 e
    della riga a h 1.95, che nelle foto 18, 43 e 44 non ci sono. Coordinate STIMA +-4 cm"""
    import numpy as np
    far = np.full(len(s), 9.0)
    line, row, lock = far.copy(), far.copy(), far.copy()
    dy = np.abs(y) - cfg["BOOM_Y"]
    if name.startswith("CowlFillet"):                # giunto nastrato sull'ala e bordo basso sul fianco
        q = np.sqrt(np.clip((s - cfg["WING_LE_S"]) / (27.03 / cfg["SPAN"]), 0, 1)) * np.where(h > 2.45, 1, -1)
        grid = np.linspace(-0.454, 0.31, 60)
        edge = np.interp(q, grid, [lerp(WING_EDGE, g)[0] for g in grid])
        line = np.where(s < 4.835, np.abs(np.abs(dy) - edge), far)
        low = np.abs(h - (2.33 - 0.11 * (s - 4.33) / 0.50)) if abs(nrm[1]) > 0.5 else far
        line = np.minimum(line, np.where(s < 4.835, low, far))
        cell = lambda a, p: np.abs(a / p - np.floor(a / p) - 0.5) * p
        row = np.where(s > 4.85, np.hypot(np.abs(dy) - 0.385, cell(s, 0.08)), far)          # striscia sotto l'ala: viti ogni 8 cm
        return line, row, lock, 0.0125
    side = abs(nrm[1]) > 0.3
    (s0, h0), (s1, h1) = BULKHEAD
    b = s0 + (s1 - s0) * (h0 - h) / (h0 - h1)
    line = np.where(h < 2.32, np.abs(s - b), far)
    along = h if abs(nrm[2]) < 0.7 else y
    row = np.where(h < 2.25, np.hypot(s - b - 0.014, np.abs(along / 0.025 - np.floor(along / 0.025) - 0.5) * 0.025), far)
    radius = 0.0125
    u, v = 0.36, 0.28                                # diagonale dietro l'ogiva, da (3.97, 2.05) a (4.33, 2.33), poi l'anello della corona
    L = (u * u + v * v) ** 0.5
    u, v = u / L, v / L
    if side:
        t = np.clip((s - 3.97) * u + (h - 2.05) * v, 0, L)
        line = np.minimum(line, np.hypot(s - 3.97 - t * u, h - 2.05 - t * v))
        for k in (0.07, 0.19, 0.31):                 # tre coppie sotto la diagonale, tre davanti alla paratia, una chiusura grande sulla corona
            for d in (0.060, 0.108):
                p = (4.33 - k * u + d * v, 2.33 - k * v - d * u)
                lock = np.minimum(lock, np.hypot(s - p[0], h - p[1]))
        for p in (2.12, 1.955, 1.79):
            for d in (0.036, 0.068):
                lock = np.minimum(lock, np.hypot(s - (s0 + (s1 - s0) * (h0 - p) / (h0 - h1)) + d, h - p))
        lock = np.minimum(lock, np.maximum(np.hypot(s - 4.20, h - 2.40) - 0.0075, 0))
        if np.mean(y) * nrm[1] < 0:                  # piastra ovale chiodata sul fianco interno [foto 18, 69, 70: solo sul 155494]: coprirebbe l'uscita di scarico opposta (deduzione)
            e = np.hypot((s - 5.13) / 0.11, (h - 1.98) / 0.165)
            line = np.minimum(line, np.abs(e - 1) * 0.13)
            a = np.arctan2((s - 5.13) / 0.11, (h - 1.98) / 0.165) * 20 / (2 * np.pi)
            row = np.minimum(row, np.hypot((e - 0.90) * 0.13, np.abs(a - np.floor(a) - 0.5) * 0.043))
    line = np.where(h > 2.33, np.minimum(line, np.abs(s - 4.33)), line)
    return line, row, lock, radius


def fillets(X, side, by, K, body):
    """raccordo concavo fra gondola e bordo d'attacco ai due lati, e striscia sotto l'ala fino al vano dei flap [foto 18, 41, 43, 46; fig. 1-6: la linea sull'ala cade a 0.49 m
    dall'asse della gondola]. Il bordo basso e' la linea quasi dritta da (4.33, 2.33) alla paratia. Raggi STIMA: 0.12-0.18 in pianta, 0.045 sotto"""
    for tag, sd in (("out", copysign(1, by)), ("in", -copysign(1, by))):
        bag = Bag(X)

        def nose(s, a):                              # punto e normale della gondola
            q = lambda s_, a_: (lambda c: X.P(s_, by + sd * c[0], c[1]))(K.at(s_, a_))
            p = q(s, a)
            n = (q(s + 0.004, a) - q(s - 0.004, a)).cross(q(s, a + 0.02) - q(s, a - 0.02)).normalized()
            return p, n if n.dot(p - X.P(s, by, 2.0)) > 0 else -n

        def strip(pairs, m=9, flat=None):
            rows = []
            for n_, (A, nA, B, nB) in enumerate(pairs):
                d = B - A
                L = d.length
                tA, tB = (d - nA * d.dot(nA)).normalized(), (Vector((0, sd, 0)) - nB * nB.y * sd).normalized()
                c = tA.dot(tB)                       # quarto di ellisse fra le due tangenti: ognuna lunga quanto il suo tratto fino allo spigolo
                k = max(1 - c * c, 0.05)
                p, q = (d.dot(tA) - c * d.dot(tB)) / k, (d.dot(tB) - c * d.dot(tA)) / k
                tA, tB = tA * 1.6 * min(max(p, 0.15 * L), L), tB * 1.6 * min(max(q, 0.15 * L), L)
                A1, B1 = A + nA * 0.0015, B + nB * 0.0015
                row = [A - nA * 0.006]
                for i in range(m + 1):
                    t = i / m
                    row.append(A1 * (2 * t ** 3 - 3 * t * t + 1) + tA * (t ** 3 - 2 * t * t + t) + B1 * (3 * t * t - 2 * t ** 3) + tB * (t ** 3 - t * t))
                for p in row[1:] if flat and flat[n_] >= 0 else ():    # sul dorso mai sotto la pelle di ala e gondola; verso il fondo ci si posa sopra e sfuma
                    s = X.ORIGIN_S - p.x
                    if s > X.WING_LE_S + 0.002:
                        z = roof(X, K, s, p.y - by) - X.ORIGIN_H + 0.003
                        p.z = max(p.z, z)
                        p.z += (z - p.z) * flat[n_]
                row.append(B - nB * 0.006)
                rows.append(row)
            if flat:
                rows.append([p - Vector((0.002, 0, 0.008)) for p in rows[-1]])
            bag.rings(rows, closed=False, ref=X.P(4.80, by + sd * 0.12, 2.36))

        def wing(q, dy):
            (s, h), n = wing_pt(X, q)
            return X.P(s, by + sd * dy, h), n
        pairs = []
        qs = [-0.4540 + 0.0454 * k for k in range(9)] + [-0.062, -0.035, -0.010, 0.015, 0.045, 0.075, 0.105, 0.130, 0.155, 0.180, 0.205, 0.230, 0.256, 0.283, 0.310]
        a1 = K.angle(4.33, 2.33)
        for q in qs:
            if q < -0.05:                            # sotto: bordo dritto sul fianco
                u = (-q - 0.05) / 0.404
                s = 4.33 + 0.50 * u ** 1.25
                A = nose(s, K.angle(s, 2.33 - 0.11 * (s - 4.33) / 0.50))
            else:                                    # davanti risale l'anello della corona, sopra torna indietro sulla spalla
                s, a = lerp(((-0.05, 4.33, a1), (0.10, 4.335, radians(52)), (0.31, 4.60, radians(64))), q)
                A = nose(s, a)
            if q > 0.10:                             # dietro il bordo d'attacco l'ala e' piu' alta della spalla
                (_, hw), nw = wing_pt(X, sqrt(max(s - X.WING_LE_S, 0) / X.WING_CHORD))
                if hw - X.ORIGIN_H > A[0].z:
                    A = Vector((A[0].x, A[0].y, hw - X.ORIGIN_H)), nw
                y, k = abs(A[0].y - by), max((0.16 - q) / 0.06, 0)          # e il bordo interno entra sotto la guancia del portello
                if y > 0.205:
                    y = 0.205 + (y - 0.205) * k
                    A = Vector((A[0].x, by + sd * y, roof(X, K, s, y) - X.ORIGIN_H)), A[1]
            dy = lerp(WING_EDGE, q)[0]
            pairs.append((*A, *wing(q, dy)))
        strip(pairs, flat=[min(max((q - 0.12) / 0.17, 0), 1) if q > 0.01 else -1 for q in qs])
        pairs = []
        for k in range(13):                          # striscia sotto l'ala
            s = 4.846 + (5.845 - 4.846) * k / 12
            q = -sqrt((s - X.WING_LE_S) / X.WING_CHORD)
            w = wing_pt(X, q)[0][1]
            pairs.append((*nose(s, K.angle(s, w - 0.048)), *wing(q, K.side(s, w - 0.01) + 0.043)))
        strip(pairs, 4)
        bag.out(f"CowlFillet_{side}_{tag}", body, 60)


# ------------------------------------------------------------------ portello del radiatore olio
def oil_door(X, side, by, K, body, dark, arg):
    """portello sul bordo d'attacco sopra la gondola, si apre col carrello [1-12; rettangolo nella pianta di fig. 1-6, gradino in fig. 1-1 foglio 2]: cerniera davanti,
    dietro sale. Chiuso lascia un gradino di 1.5 cm. Segue l'argomento della gamba (5 sinistra, 3 destra): 0 su e chiuso, 1 giu' e aperto"""
    s0, s1, w = OIL
    top = lambda s, y: roof(X, K, s, y)
    ys = [w * k / 5 for k in range(-5, 6)]
    ss = [s0 + (s1 - s0) * k / 4 for k in range(5)]
    camber = lambda y: 0.016 * (y / w) ** 2
    lift = lambda s: 0.002 + 0.013 * (s - s0) / (s1 - s0)
    H = lambda s, y, d=0.0: X.P(s, by + y, top(s, 0) - camber(y) + lift(s) + d)
    bag = Bag(X)
    up, lo = [[H(s, y) for y in ys] for s in ss], [[H(s, y, -0.006) for y in ys] for s in ss]
    bag.rings(up, closed=False, ref=X.P(4.5, by, 2.0))
    bag.rings(lo, closed=False, inward=True, ref=X.P(4.5, by, 2.0))
    bag.rings([up[-1], lo[-1]], closed=False, ref=X.P(s0, by, 2.57))
    bag.rings([up[0], lo[0]], closed=False, ref=X.P(s1, by, 2.57))
    for k, y in ((-1, 0), (1, -1)):                  # guance triangolari: chiudono i fianchi anche da aperto, dentro la pelle quando e' chiuso
        a = [up[i][y] for i in range(5)]
        b = [Vector((p.x, p.y, X.P(0, 0, min(top(ss[i], w), top(ss[i], 0) - 0.02)).z - 0.004 - 0.050 * (i / 4))) for i, p in enumerate(a)]
        for inw in (False, True):
            bag.rings([[p - Vector((0, k * 0.0015 * inw, 0)) for p in r] for r in (a, b)], closed=False, inward=inw, ref=X.P(4.5, by, 2.5))
    hinge = X.P(s0, 0, 0)
    fr = X.Matrix.Translation(Vector((hinge.x, by, up[0][5].z - 0.003)))
    o = X.new_object(f"CowlDoor_{side}", bag.v, bag.f, body, smooth_angle=35, frame=fr, recalc=False)
    X.animate(o, arg, f"CowlDoor_{side}", {0: 0, 1: OIL_OPEN})
    # sotto: fascio del radiatore, nero con la rete in texture (texture_paint.py), a filo sopra pelle e ala
    net = Bag(X)
    ys2 = [0.965 * y for y in ys]
    net.rings([[X.P(s, by + y, top(s, y) + 0.0025) for y in ys2] for s in (s0 + 0.012, 4.47, 4.51, 4.55, s1 + 0.002)], closed=False, ref=X.P(4.5, by, 2.0))
    net.out(f"Intake_{side}_oil", dark, 60)
    return o


# ------------------------------------------------------------------ soppressore infrarosso
# (s, centro e raggio del cerchio esterno, centro e raggio di quello verso la trave): la sezione e' l'involucro dei due cerchi, tonda davanti, a uovo dietro
SUPP = [(5.012, 0.530, 0.1000, 0.530, 0.1000), (5.040, 0.531, 0.1070, 0.531, 0.1070), (5.090, 0.535, 0.1160, 0.535, 0.1160), (5.160, 0.541, 0.1290, 0.535, 0.1240), (5.240, 0.547, 0.1370, 0.525, 0.1250),
        (5.330, 0.556, 0.1390, 0.505, 0.1120), (5.420, 0.573, 0.1340, 0.480, 0.0870), (5.500, 0.592, 0.1275, 0.458, 0.0610), (5.560, 0.606, 0.1245, 0.445, 0.0430), (5.600, 0.613, 0.1260, 0.440, 0.0350)]
GOUT = (4.895, 5.050, 0.090, 0.078)                  # goccia davanti: punta, taglio dietro, mezza altezza, sporgenza


def egg(c1, r1, c2, r2, n=44):
    """involucro convesso di due cerchi sull'asse orizzontale, n punti dal lato esterno: [(y, z)]. Passo a meta' fra arco e angolo: la punta stretta resta tonda"""
    r1, r2 = max(r1, 1e-4), max(r2, 1e-4)
    d = c1 - c2
    k = min(max((r1 - r2) / d, -1), 1) if d > 1e-6 else 1.0
    t = acos(-k)                                     # normale del tratto dritto
    A = r1 * t                                       # arco esterno, tratto dritto, arco interno (mezzo giro)
    p1, p2 = (c1 + r1 * cos(t), r1 * sin(t)), (c2 + r2 * cos(t), r2 * sin(t))
    L = sqrt((p1[0] - p2[0]) ** 2 + (p1[1] - p2[1]) ** 2) if k < 1 else 0.0
    C = r2 * (pi - t) if k < 1 else 0.0
    if k >= 1: t, A = pi, r1 * pi
    out = []
    T = A + L + C
    grid = [T * j / 200 for j in range(201)]
    turn = lambda q: q / r1 if q <= A else t if q <= A + L else t + (q - A - L) / r2
    mix = [0.5 * q / T + 0.5 * turn(q) / pi for q in grid]
    for i in range(n):
        u = 2 * i / n
        sg = 1 if u <= 1 else -1
        u = u if u <= 1 else 2 - u
        j = next(j for j in range(1, 201) if u <= mix[j] + 1e-9)
        q = grid[j - 1] + (grid[j] - grid[j - 1]) * min(max((u - mix[j - 1]) / (mix[j] - mix[j - 1]), 0), 1)
        if q <= A: p = (c1 + r1 * cos(q / r1), r1 * sin(q / r1))
        elif q <= A + L: p = tuple(a + (b - a) * (q - A) / L for a, b in zip(p1, p2))
        else:
            b = t + (q - A - L) / r2
            p = (c2 + r2 * cos(b), r2 * sin(b))
        out.append((p[0], sg * p[1]))
    return out


def suppressor(X, side, sy, by, K, body, dark):
    """soppressore infrarosso del D: gondoletta di lamiera nuda, staccata dalla trave, aperta davanti e dietro, col condotto caldo che ci entra dal fianco [1-11 'IR suppression
    exhaust stacks'; foto 17, 38-41, 44, 77, 78; Point Mugu 1983, Cherry Point 1984, CV-60 1985]. La rete sulla bocca posteriore del 155494 non c'e' nelle foto d'epoca: omessa.
    STIME: quota dell'asse, interno"""
    P = lambda s, y, z: X.P(s, by + sy * y, SUPP_H + z)
    st = X.resample([list(r) for r in SUPP], 2)

    def ring(row, off=0.0, ds=0.0):
        s, c1, r1, c2, r2 = row
        k = min(max((s - 5.24) / 0.36, 0), 1) ** 2                   # bocca posteriore obliqua: la punta verso la trave sta 8 cm piu' indietro
        return [P(s + ds - 0.08 * k * (y - 0.405) / 0.333, y, z) for y, z in egg(c1, r1 + off, c2, r2 + off)]
    metal, soot = Bag(X), Bag(X)
    hole, tube = 0.0680, 0.0145                      # labbro: tubo tondo fra il foro e il corpo
    lip = [[P(4.980 + tube - tube * sin(q) + (0.02 if k == 0 else 0), y, z) for y, z in egg(0.53, hole + tube - tube * cos(q), 0.53, hole + tube - tube * cos(q))]
           for k, q in enumerate((0.0, 0.0, pi / 4, pi / 2, 3 * pi / 4))]
    metal.rings([lip[1], lip[0]], inward=True)
    metal.rings(lip[1:4], ref=P(5.3, 0.53, 0))
    metal.rings(lip[3:5] + [ring(r) for r in st])
    band = [ring((5.572, *[a + (b - a) * 0.3 for a, b in zip(SUPP[-2][1:], SUPP[-1][1:])]), o_) for o_ in (0.0, 0.0018)] + [ring(SUPP[-1], 0.0018), ring(SUPP[-1], 0.0018, 0.003)]
    metal.rings(band[:2], ref=P(5.9, 0.57, 0))
    metal.rings(band[1:])
    metal.rings([band[3], ring(SUPP[-1], -0.004, 0.003)], ref=P(5.2, 0.57, 0))
    # interno: fodera, tre alette verticali, condotto obliquo con la bocca in fondo
    back = [ring(SUPP[-1], -0.004, 0.003)] + [ring(r, -0.005) for r in reversed(st[2:-1:2])] + [lip[0]]
    soot.rings(back, inward=True)
    row = lambda s: next([p + (q - p) * (s - a[0]) / (b[0] - a[0]) for p, q in zip(a, b)] for a, b in zip(SUPP, SUPP[1:]) if s <= b[0] + 1e-9)

    def height(s, y):                                # mezza altezza della fodera a y, 3 mm piu' in fuori: le alette ci entrano, senza uscire dal mantello
        s_, c1, r1, c2, r2 = row(s)
        q = egg(c1, r1 - 0.002, c2, r2 - 0.002, n=96)[:49]
        return next(b + (d - b) * (a - y) / (a - c) for (a, b), (c, d) in zip(q, q[1:]) if c <= y <= a)
    for y in (0.475, 0.550, 0.625):
        s1 = 5.592 - 0.08 * (y - 0.405) / 0.333
        soot.v += [P(s1 - d, y + e, k * height(5.592 - d, y)) for d in (0.0, 0.05, 0.10) for e, k in ((-0.002, -1), (0.002, -1), (0.002, 1), (-0.002, 1))]
        o = len(soot.v) - 12
        q = [(o, o + 1, o + 2, o + 3), (o + 8, o + 9, o + 10, o + 11)] + [(o + 4 * k + i, o + 4 * k + (i + 1) % 4, o + 4 * k + 4 + (i + 1) % 4, o + 4 * k + 4 + i) for k in (0, 1) for i in range(4)]
        mid = sum(soot.v[o:], Vector()) / 12
        soot.f += [X.oriented(soot.v, t, sum((soot.v[i] for i in t), Vector()) / 4 - mid) for t in q]
    path = [Vector(p) for p in ((5.060, 0.300), (5.110, 0.382), (5.170, 0.455), (5.240, 0.512), (5.320, 0.545), (5.410, 0.558))]

    def pipe(i, r, n=20):
        t = (path[min(i + 1, 5)] - path[max(i - 1, 0)]).normalized()
        return [P(path[i].x - t.y * r * cos(2 * pi * k / n), path[i].y + t.x * r * cos(2 * pi * k / n), r * sin(2 * pi * k / n)) for k in range(n)]
    metal.rings([pipe(i, 0.084) for i in range(2)])
    soot.rings([pipe(i, 0.083) for i in range(1, 6)])
    soot.rings([pipe(5, 0.083), pipe(5, 0.076)], ref=P(5.2, 0.53, 0))
    soot.rings([pipe(5, 0.076), pipe(4, 0.076)], inward=True)
    # chiusura nera fra condotto e fodera, a due facce: attorno al condotto si vedeva il cielo da parte a parte, nelle foto 17 e 41 dentro e' buio [posto e forma STIMA]
    a, n = row(5.400), 44
    wall = [(p[0], p[1]) for p in egg(a[1], a[2] - 0.003, a[3], a[4] - 0.003, n)]
    for d, ref in ((0.0, P(5.9, 0.53, 0)), (0.002, P(4.9, 0.53, 0))):
        soot.rings([[P(5.398 + d, y, z) for y, z in wall], [P(5.398 + d, 0.557 + 0.080 * cos(2 * pi * i / n), 0.080 * sin(2 * pi * i / n)) for i in range(n)]], ref=ref)
    soot.cap(pipe(4, 0.076), P(9, 0.53, 0) - P(5, 0.53, 0))
    metal.out(f"Exhaust_{side}", dark, 50)
    # goccia, piastra ovale con le viti, staffa dietro, tubetto [n. MOT-11: visto solo sul 155494, funzione non trovata]: verniciati
    paint = Bag(X)
    g0, g1, gh, gp = GOUT
    S = lambda s, h, d=0.0: K.P(sy, s, h, d)
    m, rr = 13, []
    for t in (0.02, 0.10, 0.22, 0.36, 0.52, 0.70, 0.86, 1.0):
        k = (1 - (1 - t) ** 2.2) ** 0.55
        rr.append([S(g0 + (g1 - g0) * t, SUPP_H + gh * k * cos(pi * i / (m - 1)), -0.004 + (gp + 0.004) * k * sin(pi * i / (m - 1)) ** 0.85) for i in range(m)])
    ref = S(5.02, SUPP_H, -0.03)
    paint.rings(rr, closed=False, ref=ref)
    paint.cap(rr[0], (1, 0, 0))
    soot.cap([p + Vector((0.006, 0, 0)) for p in rr[-1]], (-1, 0, 0))
    n, oval = 32, lambda q, d: [S(5.020 + 0.165 * q * cos(2 * pi * i / 32), SUPP_H + 0.150 * q * sin(2 * pi * i / 32), d) for i in range(32)]
    paint.rings([oval(1.0, -0.002), oval(0.992, 0.003), oval(0.70, 0.003), oval(0.35, 0.003)], ref=S(5.0, SUPP_H, -0.2))
    for i in range(12):
        a = 2 * pi * (i + 0.5) / 12
        paint.stud(S(5.020 + 0.150 * cos(a), SUPP_H + 0.135 * sin(a), 0.003), (0, sy, 0), 0.0075, 0.0035)
    y0, y1 = sorted((by + sy * (K.side(5.60, SUPP_H) - 0.004), by + sy * 0.410))
    paint.box((5.572, y0, SUPP_H - 0.020), (5.622, y1, SUPP_H - 0.012)).box((5.572, y0, SUPP_H + 0.012), (5.622, y1, SUPP_H + 0.020))
    yb = sorted((by + sy * (K.side(5.60, SUPP_H) - 0.004), by + sy * (K.side(5.60, SUPP_H) + 0.005)))
    paint.box((5.560, yb[0], SUPP_H - 0.055), (5.640, yb[1], SUPP_H + 0.045))
    ds, dh = 5.70, 1.82
    c = S(ds, dh)
    q = lambda r, d: [c + Vector((r * cos(2 * pi * i / 12), sy * d, r * sin(2 * pi * i / 12))) for i in range(12)]
    paint.rings([q(0.0185, -0.008), q(0.0185, 0.015)])
    paint.rings([q(0.0185, 0.015), q(0.0155, 0.015)], ref=c)
    soot.rings([q(0.0155, 0.015), q(0.0155, -0.015)], inward=True)
    soot.cap(q(0.0155, -0.015), (0, sy, 0))
    paint.out(f"Shroud_{side}", body, 40)
    soot.out(f"ExhaustIn_{side}", dark, 50)


# ------------------------------------------------------------------ ogiva
SPIN = ((0.05, 0.045), (0.15, 0.090), (0.30, 0.138), (0.50, 0.186), (0.70, 0.216), (0.85, 0.228), (1.0, 0.230))
SPIN_S = (3.46, 3.955)                               # lunghezza 0.50: STIMA fra fig. 1-1 (0.44) e le foto (rapporto col diametro almeno 1.09); diametro 0.46 dalla figura


def spinner_r(x):
    """raggio dell'ogiva alla frazione x della lunghezza dalla punta: r^2 interpolato, tonda in punta"""
    pts = [(0.0, 0.0)] + [(a, r * r) for a, r in SPIN]
    k = next(i for i in range(len(pts) - 1) if x <= pts[i + 1][0] + 1e-9)
    p = [pts[max(k - 1, 0)], pts[k], pts[k + 1], pts[min(k + 2, len(pts) - 1)]]
    h = p[2][0] - p[1][0]
    m1 = (p[2][1] - p[0][1]) / (p[2][0] - p[0][0]) if k else (p[2][1] - p[1][1]) / h
    m2 = (p[3][1] - p[1][1]) / (p[3][0] - p[1][0]) if p[3] is not p[2] else 0.0
    t = (x - p[1][0]) / h
    v = (2 * t ** 3 - 3 * t * t + 1) * p[1][1] + (t ** 3 - 2 * t * t + t) * h * m1 + (3 * t * t - 2 * t ** 3) * p[2][1] + (t ** 3 - t * t) * h * m2
    return sqrt(max(v, 0.0))


def spinner(X, side, by, dark):
    """ogiva a 48 lati con la vite in punta [foto 17, 43, 45, 89]; linea del disco e fori delle pale sono in texture (texture_paint.py)"""
    s0, s1 = SPIN_S
    n = 48
    ring = lambda s, r, k=n: [X.P(s, by + r * cos(2 * pi * i / k), X.PROP_H + r * sin(2 * pi * i / k)) for i in range(k)]
    bag = Bag(X)
    xs = (0.012, 0.035, 0.08, 0.15, 0.24, 0.35, 0.48, 0.62, 0.76, 0.89, 1.0)
    rr = [ring(s0 + (s1 - s0) * x, spinner_r(x)) for x in xs]
    bag.rings(rr)
    bag.cap(rr[0], (1, 0, 0))
    bag.cap(rr[-1], (-1, 0, 0))
    for r, a, b, k in ((0.015, s0 + 0.012, s0 + 0.002, 16), (0.011, s0 + 0.003, s0 - 0.010, 6)):       # rondella e dado
        bag.rings([ring(a, r, k), ring(b, r, k)])
        bag.cap(ring(b, r, k), (1, 0, 0))
    return bag.out(f"Spinner_{side}", dark, 35)


# ------------------------------------------------------------------ tutto insieme
def build(X, side, sy, by, boom, cut, body, dark):
    """gondola completa; ritorna la trave, che riceve ancora scaricatori e carrello"""
    skin, K, duct = cowl(X, side, by, boom, cut, body, dark)
    scoop(X, side, by, skin, K, duct, body)
    duct.out(f"Intake_{side}", dark, 50)
    fillets(X, side, by, K, body)
    oil_door(X, side, by, K, body, dark, 5 if side == "L" else 3)
    if X.VARIANT != "A":
        suppressor(X, side, sy, by, K, body, dark)
    spinner(X, side, by, dark)
    return skin
