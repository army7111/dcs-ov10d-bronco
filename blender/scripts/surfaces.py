"""
Ala, ipersostentatori, alettoni, diruttori, piano di coda ed equilibratore. Chiamato da build_exterior.py (X).

Fonti: NR70H-570 (DTIC AD0729685) pag. A3-3 e A3-4, "OV-10A General Data", dati dell'OV-10A ritenuti validi per il D: flap 28.5% della corda e 40 gradi,
doppia fessura con deflettore, cerniera W.P. 26.80; alettone 79.25 in, cerniera al 15%, +-25; alette larghe 4 in; diruttori W.S. 104.25-154.0 al 58.7%, sporgenza
7.625%; piano di coda 58 in, 66-012, equilibratore 28%, 35 su e 25 giu', alette 3.75 in. NATOPS OV-10D 1-29: quattro piastre a ventaglio, 10 gradi sotto il
dorso, circa 86 a fondo corsa. Fig. 1-6: tratti delle feritoie dei diruttori, linee di flap e alettoni in pianta. Fig. 1-1 foglio 2: braccio di equilibrio.
Dettagli dell'ala rivisti sulle foto il 29/12/2026: estremita' tonda, doppia fessura del flap, contrappesi, generatori di vortici, aletta comandata, feritoie dei
diruttori. Foto (solo guardate): OV-10D 155494 (net-maquettes, serie OV-10D_Bronco_96, n. 47, 51, 52, 73, 89, 93, 94), OV-10D con ALQ-144 a Point Mugu 1983
(Wikimedia Commons), OV-10A 155443 in volo (Commons, "OV-10A VMO-1 1982": usata per misurare). Precisione delle misure sul dorso +-3 cm.
STIME: raggi del naso, forma del vano, faccia inferiore del deflettore, bordi delle pelli, lato del perno dei diruttori, sezione del braccio.
"""
from math import sin, cos, pi, radians, degrees, atan2, sqrt
from mathutils import Vector, Matrix
from mathutils.geometry import tessellate_polygon
import bpy

FLAP_PIV = (5.932, 2.413)                            # F.S. 226.76; W.P. 26.80 riportata sull'ala senza calettamento
FLAP_SPANS = ((0.487, 1.838), (2.575, 3.968))        # NR70H-570: .502-1.873 e 2.572-3.969; il primo accorciato in fuori perche' la nostra trave arriva a 1.845, e in dentro
                                                     # portato a 2 mm dal fianco della fusoliera (.485): a .505 restava una tacca aperta nel bordo d'uscita
AIL_SPAN, TAB_SPLIT, TAB_C = (3.970, 5.985), 4.900, 0.102
AIL_X, ELE_X = 0.8496, 0.72                          # cerniere, frazione di corda
STAB = (10.70, 1.473, 4.31, 0.12)                    # bordo d'attacco, corda, quota, spessore relativo. F.S. 429.012 al 25%
ELE_Y, ELE_SPLIT, ELE_TAB = 2.10, 1.064, 0.095       # apertura vera +-2.129 con le derive a 2.223; le nostre stanno a 2.20
# feritoie: quattro uguali a passo costante, misurate sulla foto dell'OV-10D del 1983; i bordi estremi tornano con W.S. 104.25-154.0 (NR70H-570)
SPOILER_S, SPOILER_R = 5.7005, 0.1694                # mezzeria della feritoia; raggio della piastra = 7.625% della corda / sen 86
SPOILERS = ((2.65, 2.90), (2.98, 3.23), (3.315, 3.56), (3.65, 3.905))     # |y| delle feritoie
SLOT_W, SLOT_R, SLOT_D = 0.035, 0.008, 0.050         # larghezza misurata; raggio degli angoli e fondo del pozzetto STIMA
BAND = (SPOILER_S - 0.030, SPOILER_S + 0.030)        # fascia piana del dorso in cui si tagliano
SPOILER_DOWN, SPOILER_UP = -10.0, 86.0
# fessure del flap sul dorso, a flap su: pelle dell'ala, deflettore a filo, flap (s di inizio e fine). Foto ALQ-144 e 155494 n. 94
SLIT = (5.995, 6.005, 6.100, 6.112)
# linea esterna dell'estremita' in pianta: (x/c, |y|)
TIP_LINE = ((0.0, 5.94), (0.07, 6.00), (0.17, 6.065), (0.45, 6.095), (1.0, 6.06))
BAL = dict(y=4.88, s=6.505, ball=(6.43, 2.56, 2.35), r=0.0225)            # contrappesi: base sulla cerniera dell'aletta, sfere (s, h sopra, h sotto). Altezza e diametro STIMA
VG_S, VG = 6.31, (0.040, 0.020, 0.002, 15.0)         # generatori di vortici: stazione; lunghezza, altezza, spessore [STIMA] e angolo alternato
VG_Y = (5.92, 5.81, 5.75, 5.64, 5.57, 5.47, 5.39, 5.29, 5.21, 5.12, 5.02, 4.94, 4.88, 4.80, 4.71, 4.65, 4.56, 4.48, 4.40, 4.33, 4.23, 4.16, 4.03)      # 4.80 interpolata
HORN = dict(y=3.995, tip=(6.51, 2.54), fit=(6.21, 2.568))                  # squadretta dell'aletta interna e attacco dell'asta sull'ala. Altezza della squadretta STIMA


def join(objs, name):
    with bpy.context.temp_override(active_object=objs[0], object=objs[0], selected_objects=objs, selected_editable_objects=objs):
        bpy.ops.object.join()
    objs[0].name = objs[0].data.name = name
    return objs[0]


class Foil:
    """sezione costante lungo l'apertura: quote (s, h) del dorso e del ventre"""
    def __init__(self, X, le, chord, h, t, m):
        self.X, self.le, self.c, self.h, self.t, self.m = X, le, chord, h, t, m

    def at(self, x, k):                              # k = 1 dorso, -1 ventre, 0 linea media
        return (self.le + x * self.c, self.h + self.c * (self.X.naca_yc(self.m, 0.4, x) + k * self.X.naca_yt(self.t, x)))

    def x(self, s): return (s - self.le) / self.c      # stazione -> frazione di corda

    def run(self, x0, x1, k, n):
        """punti da x0 a x1, piu' fitti verso il bordo d'attacco"""
        a, b = sqrt(max(x0, 0)), sqrt(max(x1, 0))
        return [self.at((a + (b - a) * i / n) ** 2, k) for i in range(n + 1)]


def prism(X, name, ring, ys, mat, frame=None, shape=None, smooth=40):
    """anello (s, h) estruso tra le y; shape(k, s, h): sagoma diversa per ogni y (estremita')"""
    n = len(ring)
    v = [X.P(*(lambda q: (q[0], y, q[1]))(shape(k, *p) if shape else p)) for k, y in enumerate(ys) for p in ring]
    f = [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for k in range(len(ys) - 1) for i in range(n)]
    f += [tuple(range(n)), tuple((len(ys) - 1) * n + i for i in range(n))]
    return X.new_object(name, v, f, mat, smooth_angle=smooth, frame=frame)


def arc(c, r, a0, a1, n):
    """archi in gradi: 0 = verso coda, 90 = in alto, 180 = verso il muso"""
    return [(c[0] + r * cos(radians(a0 + (a1 - a0) * i / n)), c[1] + r * sin(radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def flap_cut(F, extra=()):
    """ala davanti a un flap: la pelle finisce a SLIT[0] sopra e .712 sotto, in mezzo il vano concavo. extra = stazioni in piu' sul dorso"""
    u, l = (lambda x, d: (F.at(x, 1)[0], F.at(x, 1)[1] - d)), (lambda x, d: (F.at(x, -1)[0], F.at(x, -1)[1] + d))
    xu = F.x(SLIT[0])
    cove = [l(.712, .004), l(.697, .010), l(.680, .028), l(.667, .060), l(.661, .100), u(.663, .060), u(.671, .030), u(.684, .012), u(.702, .006), u(xu, .004)]
    top = [p for p in F.run(xu, 0, 1, 24) if all(abs(p[0] - q) > .012 for q in extra)] + [F.at(F.x(q), 1) for q in extra]
    return sorted(top, reverse=True) + F.run(0, .712, -1, 22)[1:] + cove


def flap_ring(F):
    """flap: la pelle comincia dietro la seconda fessura, poi il naso scende sotto il deflettore [forma del naso STIMA]"""
    n = 7
    xn, xu, xl = .715, F.x(SLIT[3]), .733
    top, bot = F.at(xu, 1), F.at(xl, -1)
    hn = F.at(xn, -1)[1] + .34 * (F.at(xn, 1)[1] - F.at(xn, -1)[1])
    s0 = F.at(xn, 0)[0]
    up = [(top[0] - (top[0] - s0) * u, hn + (top[1] - hn) * (1 - u ** 1.05) ** (1 / 1.05)) for u in (0, .04, .14, .30, .48, .66, .82, .94, 1)]
    lo = [(bot[0] - (bot[0] - s0) * cos(pi / 2 * i / n), hn + (bot[1] - hn) * sin(pi / 2 * i / n)) for i in range(1, n + 1)]
    return F.run(1, xu, 1, 8)[:-1] + [F.at(F.x(SLIT[3] + .003), 1)] + up + lo + F.run(xl, 1, -1, 8)[1:]


def vane_ring(F):
    """deflettore davanti al flap, solidale: a flap su riempie a filo il dorso fra le due fessure [foto ALQ-144, 155494 n. 94; faccia di sotto STIMA]"""
    a, b = SLIT[1], SLIT[2]
    top = [F.at(F.x(b + (a + .009 - b) * i / 5), 1) for i in range(6)]
    nose = arc((a + .009, top[-1][1] - .0085), .0085, 90, 270, 6)
    return top[:-1] + nose + [(6.035, 2.5480), (6.060, 2.5480), (6.085, 2.5518), (b, top[0][1] - .0015)]


def hinged(F, xh, xt, gap=.008):
    """superficie con naso tondo sulla cerniera: (anello del corpo fino all'aletta, anello dell'aletta, taglio della parte fissa, perno)"""
    H = F.at(xh, 0)
    R = F.c * F.X.naca_yt(F.t, xh)
    body = F.run(xt, xh, 1, 6)[:-1] + arc(H, R, 90, 270, 12) + F.run(xh, xt, -1, 6)[1:]
    e = .001 / F.c
    tab = F.run(1, xt + 2 * e, 1, 3) + F.run(xt + 2 * e, 1, -1, 3)
    d = 0.0                                          # dove la pelle fissa incontra l'arco del vano
    while sqrt((R + gap) ** 2 - d * d) > F.c * F.X.naca_yt(F.t, xh - d / F.c) - .003:
        d += .0005
    a = 180 - degrees(atan2(sqrt((R + gap) ** 2 - d * d), d))
    cove = arc(H, R + gap, 360 - a, a, 12)           # dal ventre al dorso, concavo
    x1 = xh - d / F.c
    fixed = F.run(x1, 0, 1, 24) + F.run(0, x1, -1, 24)[1:] + cove
    return body, tab, fixed, H


def tip_line(x):
    """|y| della linea esterna dell'estremita': Hermite monotona fra i punti di TIP_LINE, senza spigoli"""
    P = TIP_LINE
    d = [(b[1] - a[1]) / (b[0] - a[0]) for a, b in zip(P, P[1:])]
    m = [d[0]] + [0.0 if p * q <= 0 else 2 * p * q / (p + q) for p, q in zip(d, d[1:])] + [d[-1]]
    k = next((i for i in range(len(P) - 1) if x <= P[i + 1][0]), len(P) - 2)
    w = P[k + 1][0] - P[k][0]
    t = (x - P[k][0]) / w
    return P[k][1] * (1 + 2 * t) * (1 - t) ** 2 + m[k] * w * t * (1 - t) ** 2 + P[k + 1][1] * t * t * (3 - 2 * t) - m[k + 1] * w * t * t * (1 - t)


def tip_at(F, x, a, off=0.0):
    """punto (s, y, h) della calotta d'estremita': a gradi sopra (+) o sotto (-) la linea media, off metri fuori dalla pelle"""
    s, h = F.at(x, 0)
    t = F.c * F.X.naca_yt(F.t, x)
    return (s, tip_line(x) - t + (t + off) * cos(radians(a)), h + (t + off) * sin(radians(a)))


def tip(X, name, F, x1, cove, y0, y1, sy, mat, n=10):
    """ala esterna in un pezzo solo: davanti all'alettone la pelle va da y0 fino alla calotta, dietro il labbro x1 riprende da y1, fuori dall'alettone.
    La calotta e' a mezzo tondo lungo tutta la corda [155494 n. 51, 52, 89] e muore da se' nel bordo d'uscita, dove lo spessore e' zero"""
    rear = [1.0, .985, .965, .94, .915, .89, .865]
    front = [(sqrt(x1) * (1 - i / 24)) ** 2 for i in range(25)]
    xs, lip = rear + front, len(rear)
    v, f, P = [], [], lambda s, y, h: X.P(s, sy * y, h)

    def add(p):
        v.append(P(*p))
        return len(v) - 1
    cap = [[add(tip_at(F, x, 90 - 180 * k / n)) for k in range(n + 1)] for x in xs]
    side = lambda x, y, k: add((F.at(x, k)[0], y, F.at(x, k)[1]))
    top, bot = [[side(x, y1 if i < lip else y0, k) for i, x in enumerate(xs)] for k in (1, -1)]
    top1, bot1 = side(x1, y1, 1), side(x1, y1, -1)             # sul labbro, al filo del taglio dell'alettone
    c0, c1 = [[add((s, y, h)) for s, h in cove] for y in (y0, y1)]
    for i in range(len(xs) - 1):
        a, b = cap[i], cap[i + 1]
        f += [(a[k], a[k + 1], b[k + 1], b[k]) for k in range(n)]
        for row, mid, k in ((top, top1, 0), (bot, bot1, n)):
            if i == lip - 1: f.append((row[i], mid, b[k], a[k]))
            elif i == lip: f.append((row[i], row[i + 1], b[k], a[k], mid))
            else: f.append((row[i], row[i + 1], b[k], a[k]))
    r0, r1 = [bot[lip]] + c0 + [top[lip]], [bot1] + c1 + [top1]                # vano dell'alettone, dal ventre al dorso
    f += [(r0[i], r0[i + 1], r1[i + 1], r1[i]) for i in range(len(r0) - 1)]
    f.append(tuple([top1] + top[:lip][::-1] + bot[1:lip] + r1[:-1]))           # fianco del taglio
    f.append(tuple(top[lip:] + bot[lip:-1][::-1] + c0))                        # chiusura verso la fusoliera, nascosta
    return X.new_object(name, v, f, mat, smooth_angle=40)


def slot_ring(y0, y1, n=3):
    """contorno (s, |y|) di una feritoia, ad angoli tondi"""
    q = []
    for (ks, ky), a0 in (((1, 1), 0), ((-1, 1), 90), ((-1, -1), 180), ((1, -1), 270)):
        cs, cy = SPOILER_S + ks * (SLOT_W / 2 - SLOT_R), (y1 if ky > 0 else y0) - ky * SLOT_R
        q += [(cs + SLOT_R * cos(radians(a0 + 90 * i / (n - 1))), cy + SLOT_R * sin(radians(a0 + 90 * i / (n - 1)))) for i in range(n)]
    return q


def slots(X, o, F, side, sy, mat):
    """feritoie dei diruttori: fori veri nella pelle del dorso, fatti nella fascia piana fra le due stazioni BAND, e pozzetti neri sotto"""
    me = o.data
    inside = lambda c: all(BAND[0] - 1e-4 < X.ORIGIN_S - (o.matrix_world @ me.vertices[i].co).x < BAND[1] + 1e-4 for i in c.vertices) and c.normal.z > .5
    band = [p for p in me.polygons if inside(p)]
    assert len(band) == 1, (o.name, len(band))
    vs = [v.co[:] for v in me.vertices]
    fs = [tuple(p.vertices) for p in me.polygons if p != band[0]]
    (sa, ha), (sb, hb) = (F.at(F.x(s), 1) for s in BAND)
    skin = lambda s: ha + (hb - ha) * (s - sa) / (sb - sa)     # sulla corda della fascia, non sul profilo: la pelle resta piana attorno al foro
    loops, idx = [[Vector(vs[i]) for i in band[0].vertices]], list(band[0].vertices)
    wv, wf = [], []
    for y0, y1 in SPOILERS:
        ring = slot_ring(y0, y1)
        loops.append([X.P(s, sy * y, skin(s)) for s, y in ring])
        idx += range(len(vs), len(vs) + len(ring))
        vs += [p[:] for p in loops[-1]]
        k, n = len(wv), len(ring)
        wv += loops[-1] + [p - Vector((0, 0, SLOT_D)) for p in loops[-1]]
        mid = sum(loops[-1], Vector()) / n
        wf += [X.oriented(wv, (k + i, k + (i + 1) % n, k + n + (i + 1) % n, k + n + i), mid - (wv[k + i] + wv[k + (i + 1) % n]) / 2) for i in range(n)]
        wf.append(X.oriented(wv, tuple(range(k + n, k + 2 * n)), (0, 0, 1)))
    flat = sum(loops, [])
    fs += [tuple(idx[i] for i in X.oriented(flat, t, (0, 0, 1))) for t in tessellate_polygon([[Vector((p.x, p.y, 0)) for p in q] for q in loops])]
    new = X.new_object("w", vs, fs, mat, recalc=False)
    bpy.data.objects.remove(o)
    X.new_object(f"Spoiler_{side}_well", wv, wf, mat, smooth_angle=50, recalc=False)
    return new


def wing(X, mat):
    """ala in tratti, ognuno col suo taglio; un oggetto solo di nome Wing (lo usa make_collision.py)"""
    F = Foil(X, X.WING_LE_S, X.WING_CHORD, X.WING_H, 0.15, 0.02)
    full = F.run(1, 0, 1, 28) + F.run(0, 1, -1, 28)[1:]
    cut, holed = flap_cut(F), flap_cut(F, BAND)
    flap, vane = flap_ring(F), vane_ring(F)
    body, tab, fixed, H = hinged(F, AIL_X, 1 - TAB_C / F.c)
    lip, cove = F.x(fixed[0][0]), fixed[49:]
    (a0, a1), (b0, b1), (c0, c1) = *FLAP_SPANS, AIL_SPAN
    g = .0003                                         # fessure di .3 mm ai fianchi delle parti mobili: a 3 mm da sotto si vedeva il cielo
    parts = [prism(X, "w", full, (-.4835, .4835), mat)] + [prism(X, "w", cut, q, mat) for q in ((-a0 + g, -.4835), (.4835, a0 - g))]     # il bordo d'uscita non esce dai fianchi dritti della fusoliera (|y| .485)
    for side, sy in (("L", 1), ("R", -1)):
        span = lambda a, b: tuple(sorted((sy * a, sy * b)))
        parts += [prism(X, "w", cut, span(a0 - g, a1 + g), mat), prism(X, "w", full, span(a1 + g, b0 - g), mat),
                  slots(X, prism(X, "w", holed, span(b0 - g, b1 + g), mat), F, side, sy, mat), tip(X, "w", F, lip, cove, b1 + g, c1 + g, sy, mat)]
        for tag, (ya, yb) in zip(("in", "out"), FLAP_SPANS):
            mid = Matrix.Translation(X.P(FLAP_PIV[0], sy * (ya + yb) / 2, FLAP_PIV[1]))
            f = join([prism(X, "f", flap, span(ya, yb), mat, frame=mid), prism(X, "f", vane, span(ya + .002, yb - .002), mat, frame=mid)], f"Flap_{side}_{tag}")
            X.animate(f, 10 if side == "L" else 9, f.name, {0: 0, 1: -X.FLAP_DEG})
        fr = Matrix.Translation(X.P(H[0], sy * (c0 + c1) / 2, H[1]))
        a = join([prism(X, "a", body, span(c0, c1), mat, frame=fr), prism(X, "a", tab, span(TAB_SPLIT + .001, c1), mat, frame=fr)], f"Aileron_{side}")
        aileron_parts(X, F, a, tab, H, side, sy, mat)
        X.animate(a, 12 if side == "L" else 11, a.name, {-1: -X.AIL_DEG, 0: 0, 1: X.AIL_DEG})
        spoilers(X, F, side, sy, mat)
    return join(parts, "Wing")


def child(o, parent):
    """figlio che resta dov'e'"""
    bpy.context.view_layer.update()
    o.parent = parent
    o.matrix_parent_inverse = parent.matrix_world.inverted()
    return o


def geared(anchor, hinge, tab_h, tip, deg):
    """aletta comandata [1-28: "spring and gear tab-boosted ailerons"; le esterne sono quelle a molla, quindi l'interna segue l'asta]: angolo dell'aletta
    rispetto all'alettone e angolo dell'asta nel mondo, con l'asta di lunghezza fissa. Punti (s, h), angoli in gradi, + = bordo d'uscita in su"""
    rot = lambda p, c, a: (c[0] + (p[0] - c[0]) * cos(a) - (p[1] - c[1]) * sin(a), c[1] + (p[0] - c[0]) * sin(a) + (p[1] - c[1]) * cos(a))
    L = lambda p: sqrt((p[0] - anchor[0]) ** 2 + (p[1] - anchor[1]) ** 2)
    end = lambda t: rot(rot(tip, tab_h, t), hinge, radians(deg))
    lo, hi = radians(-60), radians(60)                # girando in su la squadretta va avanti e la distanza cala
    for _ in range(50):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if L(end(m)) > L(tip) else (lo, m)
    p = end(lo)
    return degrees(lo), degrees(atan2(p[1] - anchor[1], p[0] - anchor[0]) - atan2(tip[1] - anchor[1], tip[0] - anchor[0]))


def aileron_parts(X, F, a, tab, H, side, sy, mat):
    """sull'alettone: aletta interna mobile con squadretta e asta, contrappesi, generatori di vortici. Pezzi a parte, figli dell'alettone: lod.py li toglie da lontano"""
    import gear
    arg = 12 if side == "L" else 11
    c0 = AIL_SPAN[0]
    # aletta interna: gira attorno al suo bordo anteriore
    th = F.at(1 - TAB_C / F.c, 0)
    t = prism(X, f"AileronTab_{side}", tab, tuple(sorted((sy * c0, sy * (TAB_SPLIT - .001)))), mat, frame=Matrix.Translation(X.P(th[0], sy * (c0 + TAB_SPLIT) / 2, th[1])))
    child(t, a)
    # squadretta [155494 n. 73, 93, 94]
    y, top, fit = sy * HORN["y"], HORN["tip"], HORN["fit"]
    G = gear.Mesh(X)
    r = .010
    G.plate([(6.577, 2.4575), (6.540, 2.4655)] + arc(top, r, 200, 20, 6), y - .003, y + .003)
    G.plate([(6.583, 2.4550), (6.583, 2.4585), (6.532, 2.4695), (6.532, 2.4660)], y - .012, y + .012)                 # piede avvitato sull'aletta
    child(G.out(f"AileronHorn_{side}", mat), t)
    # asta: gira attorno all'attacco sull'ala
    G = gear.Mesh(X)
    d = Vector((top[0] - fit[0], top[1] - fit[1])).normalized()
    at = lambda k: (top[0] - d.x * k, y, top[1] - d.y * k) if k >= 0 else (fit[0] - d.x * k, y, fit[1] - d.y * k)
    G.tube(at(.034), at(-.034), .007, 10)
    for p, k in ((top, 1), (fit, -1)):                 # due terminali a forcella con il perno
        G.tube(at(k * .038), at(k * .020), [(0, .0085), (.3, .011), (1, .011)], 10)
        for e in (-1, 1):
            G.link((p[0] - k * d.x * .024, p[1] - k * d.y * .024), p, .008, .009, y + e * .0045, y + e * .0085, 5)
        G.pin(p, y - .012, y + .012, .004, 8)
    rod = X.new_object(f"AileronRod_{side}", G.v, G.f, mat, smooth_angle=35, frame=Matrix.Translation(X.P(fit[0], y, fit[1])))
    keys = [k / 4 for k in range(-4, 5)]
    move = {k: geared(fit, H, th, top, k * X.AIL_DEG) for k in keys}
    X.animate(t, arg, t.name, {k: q[0] for k, q in move.items()})
    X.animate(rod, arg, rod.name, {k: q[1] for k, q in move.items()})
    print("ALETTA %s: a fondo corsa %.1f e %.1f gradi rispetto all'alettone" % (side, move[-1][0], move[1][0]))
    # contrappesi: braccio a lama curvo in avanti, sfera in punta, forcella alla base [155494 n. 51, 73, 93]
    G = gear.Mesh(X)
    y, (bs, hu, hl), br = sy * BAL["y"], BAL["ball"], BAL["r"]
    for h1, k in ((hu, 1), (hl, -1)):
        h0 = F.at(F.x(BAL["s"]), k)[1]
        p0, p1, p2, p3 = (BAL["s"] + .012, h0 - k * .003), (BAL["s"] + .006, h0 + k * .040), (bs + .050, h1 - k * .022), (bs, h1)
        path = [tuple((1 - u) ** 3 * p0[i] + 3 * u * (1 - u) ** 2 * p1[i] + 3 * u * u * (1 - u) * p2[i] + u ** 3 * p3[i] for i in (0, 1)) for u in [j / 6 for j in range(7)]]
        rows = []
        for i, p in enumerate(path):
            q = Vector(path[min(i + 1, 6)]) - Vector(path[max(i - 1, 0)])
            nn = Vector((-q.y, q.x)).normalized() * (.0140 - .0035 * i / 6)
            c, w = Vector(p), .0050
            rows.append([X.P(c.x + e * nn.x, y + j * w, c.y + e * nn.y) for e, j in ((1, .5), (.8, 1), (-.8, 1), (-1, .5), (-1, -.5), (-.8, -1), (.8, -1), (1, -.5))])
        G.rings(rows)
        for e in (-1, 1):
            G.plate([(BAL["s"] - .020, h0 - k * .004), (BAL["s"] + .034, h0 - k * .006), (BAL["s"] + .026, h0 + k * .010), (BAL["s"] - .002, h0 + k * .013)][::k], y + e * .0055, y + e * .0095)
        G.rings([[X.P(bs + br * cos(pi * i / 8), y + br * sin(pi * i / 8) * cos(2 * pi * j / 12), h1 + br * sin(pi * i / 8) * sin(2 * pi * j / 12)) for j in range(12)] for i in range(1, 8)])
    child(G.out(f"AileronBalance_{side}", mat, 50), a)
    # generatori di vortici: piastrine alternate a +-15 gradi, uguali sulle due facce [posizioni 155443, forma 155494 n. 73]
    L, hh, w, deg = VG
    v, f = [], []
    for i, yy in enumerate(VG_Y):
        sg = 1 if i % 2 else -1
        for k in (1, -1):
            o = len(v)
            for e in (-1, 1):
                for u, z in ((-L / 2, 0), (L / 2, 0), (L / 2, hh), (-L / 2 + .012, hh), (-L / 2, hh * .55)):
                    cs, sn = cos(radians(deg)), sg * sin(radians(deg))
                    s, q = VG_S + u * cs - e * w / 2 * sn, yy + u * sn + e * w / 2 * cs
                    v.append(X.P(s, sy * q, F.at(F.x(VG_S + u * cs), k)[1] + k * (z - (0 if z else .0015))))
            mid = sum(v[o:o + 10], Vector()) / 10
            for q in [(0, 1, 2, 3, 4), (5, 6, 7, 8, 9)] + [(j, j + 1, j + 6, j + 5) for j in (1, 2, 3)] + [(4, 0, 5, 9)]:         # senza la faccia di base
                q = tuple(o + j for j in q)
                f.append(X.oriented(v, q, sum((v[j] for j in q), Vector()) / len(q) - mid))
    child(X.new_object(f"AileronVG_{side}", v, f, mat, smooth_angle=30, recalc=False), a)


def spoilers(X, F, side, sy, mat):
    """quattro piastre a settore per lato: ruotano attorno a un perno longitudinale all'estremo interno della feritoia [lato del perno: STIMA].
    Argomento 0 = 10 gradi sotto il dorso, 1 = 86 gradi fuori"""
    h = F.at((SPOILER_S - F.le) / F.c, 1)[1]
    for k, (y0, _) in enumerate(SPOILERS):
        y0 += .012
        n = 12
        ang = [radians(SPOILER_DOWN - 90 * i / n) for i in range(n + 1)]
        sect = [(0.0, 0.0)] + [(SPOILER_R * cos(a), SPOILER_R * sin(a)) for a in ang]
        v = [X.P(SPOILER_S + ds, sy * (y0 + u), h + w) for ds in (-.006, .006) for u, w in sect]
        m = len(sect)
        f = [(i, (i + 1) % m, m + (i + 1) % m, m + i) for i in range(m)] + [tuple(range(m)), tuple(range(m, 2 * m))]
        o = X.new_object(f"Spoiler_{side}_{k + 1}", v, f, mat, smooth_angle=30, frame=Matrix.Translation(X.P(SPOILER_S, sy * y0, h)))
        d = SPOILER_UP - SPOILER_DOWN
        X.animate(o, 123 if side == "L" else 120, o.name, {0: 0, .5: sy * d / 2, 1: sy * d}, axis=0)


def tail(X, mat, dark):
    """piano di coda ed equilibratore con naso tondo, quattro alette, braccio di equilibrio in mezzeria"""
    le, c, h, t = STAB
    F = Foil(X, le, c, h, t, 0.0)
    body, tab, fixed, H = hinged(F, ELE_X, 1 - ELE_TAB / c, gap=.007)
    full = F.run(1, 0, 1, 24) + F.run(0, 1, -1, 24)[1:]
    e = ELE_Y + .004
    join([prism(X, "s", fixed, (-e, e), mat)] + [prism(X, "s", full, tuple(sorted((sy * e, sy * (X.BOOM_Y - X.FIN_T + .004)))), mat) for sy in (1, -1)], "Stabilizer")
    ax = bpy.data.objects.new("Elevator_ax", None)
    bpy.context.scene.collection.objects.link(ax)
    ax.location = X.P(H[0], 0, H[1])
    bpy.context.view_layer.update()
    fr = Matrix.Translation(ax.location)
    cuts = (-ELE_Y, -ELE_SPLIT, 0, ELE_SPLIT, ELE_Y)
    ele = join([prism(X, "e", body, (-ELE_Y, ELE_Y), mat, frame=fr)] +
               [prism(X, "e", tab, (a + .001, b - .001), mat, frame=fr) for a, b in zip(cuts, cuts[1:])], "Elevator")
    import empennage
    empennage.vortex_generators(X, F, mat)
    bal, rods = empennage.balance(X, H, mat), empennage.tab_rods(X, F, H, mat)
    for o in (ele, bal, rods):
        o.parent = ax
        o.matrix_parent_inverse = ax.matrix_world.inverted()
    X.animate(ax, 15, "Elevator", {-1: -X.ELEV_DN, 0: 0, 1: X.ELEV_DEG})
    return ele
