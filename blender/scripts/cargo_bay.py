"""
Interno del vano di carico e del portellone (LOD 0), con materiale e texture suoi: OV10_Cargo (ov10d_cargo_*) e OV10_CargoKit (ov10d_cargokit_*).
Nessuna livrea li tocca. Fonti, misure e sigle: reference/vano_di_carico.md; qui STIMA = scelta nostra, SPOSTATO = misura vera che il modello non puo' ospitare li'.

    install(X)   monta tutto dagli oggetti gia' nella scena (Fuselage, CargoDoor, CargoDoor_ax), cuoce la luce e dipinge: lo chiamano build_exterior.py e patch_cargo_bay.py
    dress(level) prima di lod.simplify: al livello 0 apre il vano sull'abitacolo e taglia le radici degli sponson; dal livello 1 toglie i pezzi fini
    strip(level) dopo damage.apply: al livello 0 toglie il vano semplice di cargo.py, che resta ai livelli lontani e alle fodere dei danni

Oggetti: Bay_* fissi, BayDoor_* appesi al portellone (argomento 86), BayLoop_* anse dei cavi (86, spariscono con 437), BayPara_* corredo di lancio (437 = 1).

Riferimento: il modello poggia a terra e la fusoliera della fig. 1-1 [D p014] e' disegnata 3 gradi piu' picchiata [MIS]; fondo e tetto in FUS salgono verso coda.
Quindi pavimento e soffitto salgono di 0.0524 m al metro: h 1.235 alla soglia (com'era), 1.098 a s 4.00. Verso prua resta piu' spazio dalla pancia, non meno.
"""
from math import sin, cos, pi, atan2, hypot, radians, sqrt
import random
from mathutils import Vector, Matrix, Quaternion
from mathutils.bvhtree import BVHTree
import bpy, bmesh
from cargo_mesh import Soup, frame

S, SLOPE, H0 = 6.62, .0524, 1.235                     # soglia, salita del pavimento (3 gradi), quota alla soglia
W, CLEAR = .381, .99                                  # 30 in di larghezza (meta') e 39 in d'altezza [D 1-47]
CEIL, LID = 1.045, 1.15                               # lamiera del soffitto; tratto aperto verso la soglia, col gruppo idraulico [STIMA]
OPEN_S = 5.78                                         # da qui in dietro il soffitto e' aperto (gruppo idraulico a s 5.82-6.05 [MIS])
FRONT, PLAIN = 4.00, 4.66                             # parete della vasca posteriore; davanti a s 4.66 la fusoliera cala sotto il tettuccio: fianchi lisci
HEAD_S, HEAD_H = 4.263, 2.06                          # architrave dietro la paratia del tettuccio
FRAMES = [6.5375 - .1675 * k for k in range(12)]      # 12 ordinate, passo 16.75 cm [STIMA della scheda: 12-15, 15-20 cm]
SKIN, FLANGE = .022, .385                             # rivestimento interno a 22 mm dalla pelle (il guscio dei danni sta a 14), ala interna delle ordinate
RINGS = [.50, 1.00, 1.65, 1.95, 2.35, 2.55]           # anelli, metri dalla soglia [LET +/-15 cm]; quello a 2.65 anticipato di 10 cm, quello a 3.15 cadrebbe nell'abitacolo
A, L, U = Vector((-cos(atan2(SLOPE, 1)), 0, sin(atan2(SLOPE, 1)))), Vector((0, 1, 0)), Vector((sin(atan2(SLOPE, 1)), 0, cos(atan2(SLOPE, 1))))
X, Z = Vector((1, 0, 0)), Vector((0, 0, 1))
ARG, KIT_ARG = 86, 437
NEAR = ("Bay_", "BayDoor_", "BayLoop_", "BayPara_")   # solo LOD 0
FAR = ("CargoBay", "CargoRails", "CargoDoor_in", "CargoDoor_racks")           # vano semplice: livelli 1-4 e fodere dei danni


def floor(s): return H0 - SLOPE * (S - s)
def p(s, y, d): return Vector((5.0 - s, y, floor(s) + d - 1.9))
def at(s, y, d): return frame(p(s, y, d), A, L, U)                             # x verso coda, y a sinistra, z su
def wall(s, sg, d, y=.383): return frame(p(s, sg * y, d), A, U, -sg * L)       # parete: x verso coda, y su, z verso il centro
def plumb(s, y, d): return frame(p(s, y, d), -X, -L, Z)                         # come at() ma a piombo
def aft(s, y, d): return frame(p(s, y, d), L, U, A)                            # piano trasversale, z verso coda
def circle(c, r, n=10, a0=0.0): return [(c[0] + r * cos(a0 + 2 * pi * i / n), c[1] + r * sin(a0 + 2 * pi * i / n)) for i in range(n)]


def rounded(x0, y0, x1, y1, r, n=5):
    out = []
    for cx, cy, a in ((x1 - r, y1 - r, 0), (x0 + r, y1 - r, 1), (x0 + r, y0 + r, 2), (x1 - r, y0 + r, 3)):
        out += [(cx + r * cos((a + i / n) * pi / 2), cy + r * sin((a + i / n) * pi / 2)) for i in range(n + 1)]
    return out


def smooth(pts, n=6):
    """Catmull-Rom per i punti dati"""
    pts = [Vector(q) for q in pts]
    q = [pts[0] * 2 - pts[1]] + pts + [pts[-1] * 2 - pts[-2]]
    out = []
    for i in range(1, len(q) - 2):
        a, b, c, d = q[i - 1:i + 3]
        for k in range(n):
            t = k / n
            out.append(.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return out + [pts[-1]]


ROUND = {"Fuselage": (6.19, 6.625), "CargoDoor": (6.615, 7.05)}                 # tratto infittito: dal taglio della bocca in la' il ritocco sfuma a zero


def rounder(o):
    """copia della mesh con gli anelli presso la bocca infittiti tre volte su una curva che passa per i punti di prima: l'orlo aperto si vede da vicino e i 32 lati si contavano.
    Lo spostamento e' di pochi millimetri, pieno al taglio e nullo in fondo al tratto. Il portellone va letto chiuso"""
    s0, s1 = ROUND[o.name]
    sc = bpy.context.scene
    was = sc.frame_current
    if o.parent: sc.frame_set(100)
    M = o.matrix_world.copy()
    if o.parent: sc.frame_set(was)
    inv = M.inverted()
    me = o.data.copy()
    if "orlo" in me: return me                                                  # gia' fatto
    bm = bmesh.new(); bm.from_mesh(me)
    st = lambda v: 5 - (M @ v.co).x
    weight = lambda s: min(max((s - s0) / (S - .03 - s0) if o.name == "Fuselage" else (s1 - s) / (s1 - S - .03), 0), 1)
    ring = {e for e in bm.edges if s0 < st(e.verts[0]) < s1 and s0 < st(e.verts[1]) < s1 and abs(st(e.verts[0]) - st(e.verts[1])) < .002 and e.calc_length() > .01}
    near = {}
    for e in ring:
        for v in e.verts: near.setdefault(v, []).append(e)
    tan = {}
    for v, es in near.items():
        if len(es) == 2:                                                        # tangente pesata: conta di piu' il lato corto
            a, b = (M @ es[0].other_vert(v).co - M @ v.co), (M @ es[1].other_vert(v).co - M @ v.co)
            t = b / b.length_squared - a / a.length_squared
            if a.normalized().dot(b.normalized()) < -.7: tan[v] = t.normalized()
    moves = {}
    for e in ring:
        a, b = e.verts
        if a not in tan or b not in tan: continue
        pa, pb = M @ a.co, M @ b.co
        d = pb - pa
        if d.length > .15: continue                                             # fianchi e ponte piatti
        ta, tb = (tan[q] * (1 if tan[q].dot(d) > 0 else -1) * d.length for q in (a, b))
        for t in (1 / 3, 2 / 3):
            h = pa * (2 * t ** 3 - 3 * t * t + 1) + ta * (t ** 3 - 2 * t * t + t) + pb * (3 * t * t - 2 * t ** 3) + tb * (t ** 3 - t * t)
            moves[tuple(round(q, 5) for q in pa.lerp(pb, t))] = h
    old = set(bm.verts)
    bmesh.ops.subdivide_edges(bm, edges=[e for e in ring if e.verts[0] in tan and e.verts[1] in tan], cuts=2, use_grid_fill=False)
    n, far = 0, 0.0
    for v in bm.verts:
        if v in old: continue
        w = M @ v.co
        key = min(moves, key=lambda q: (Vector(q) - w).length_squared)
        if (Vector(key) - w).length > .0005: continue
        h = w.lerp(moves[key], weight(5 - w.x)); h.x = w.x
        far = max(far, (h - w).length); n += 1
        v.co = inv @ h
    bm.to_mesh(me); bm.free()
    me["orlo"] = 1
    print("ORLO %s: %d punti in piu', spostamento massimo %.1f mm, facce %d -> %d" % (o.name, n, far * 1000, len(o.data.polygons), len(me.polygons)))
    return me


class Hull:
    """misure sulla pelle vera (con l'orlo della bocca come lo esporta il LOD 0), coi raggi"""
    def __init__(self, name):
        o = bpy.data.objects[name]
        me = rounder(o) if name in ROUND else o.data
        self.t = BVHTree.FromPolygons([o.matrix_world @ v.co for v in me.vertices], [q.vertices for q in me.polygons])
        if me is not o.data: bpy.data.meshes.remove(me)

    def side(self, s, d, default=0.0):
        r = self.t.ray_cast(p(s, 0, d), Vector((0, 1, 0)))
        return r[0].y if r[0] else default

    def loop(self, s, inset, n, angles=None, hc=1.72):
        """contorno alla stazione s, rientrato: punti (y, h) agli angoli dati, visti da (0, hc)"""
        c = Vector((5.0 - s, 0, hc - 1.9))
        out = []
        for i in range(n):
            a = angles[i] if angles else 2 * pi * i / n
            r = self.t.ray_cast(c, Vector((0, cos(a), sin(a))))
            out.append((r[0].y, r[0].z + 1.9) if r[0] else None)
        good = []
        for i, q in enumerate(out):
            a, b = out[i - 1], out[(i + 1) % n]
            t = Vector((b[0] - a[0], b[1] - a[1])).normalized()
            good.append((q[0] - t.y * inset, q[1] + t.x * inset))
        return good


def mouth(n=6):
    """bocca del vano: 30 x 39 in, angoli tondi (raggio 7.5 cm, STIMA); lati spezzati, perche' la pelle fuori e' bombata"""
    q, out = rounded(-W, 0, W, CLEAR, .075, n), []
    for a, b in zip(q, q[1:] + q[:1]):
        m = max(int(hypot(b[0] - a[0], b[1] - a[1]) / .035), 1)
        out += [(a[0] + (b[0] - a[0]) * i / m, a[1] + (b[1] - a[1]) * i / m) for i in range(m)]
    return out


# ---------------------------------------------------------------------------------------------------------------- struttura
def structure(G, F):
    G.obj = "Bay_struct"
    skin = lambda s, d: F.side(s, d, .46) - SKIN
    edge = lambda s: min(W, F.side(s, 0) - .018)                                # orlo del pavimento
    top = lambda s: LID if s > OPEN_S else CEIL
    st = [PLAIN] + sorted(FRAMES) + [6.555]
    ds = [.0, .03, .07, .12, .20, .35, .55, .75, .90, .98, 1.045]
    for sg in (1, -1):
        G.grid([[p(s, sg * skin(s, d), d) for d in ds] for s in st], "chrom", lambda q: (0, -sg, 0), True)
        G.grid([[p(s, sg * skin(s, d), d) for d in (1.045, 1.10, LID)] for s in [OPEN_S] + [q for q in st if q > OPEN_S]], "chrom", lambda q: (0, -sg, 0), True)
        for d in (.30, .52, .72, .90):                                         # correnti a L sul rivestimento, passanti nelle ordinate
            for k, (dy, dz, dy1, dz1, nv) in enumerate(((0, 0, .015, 0, (0, 0, -1)), (.015, 0, .015, .014, (0, -sg, 0)), (.015, .014, 0, .014, (0, 0, 1)))):
                G.grid([[p(s, sg * (skin(s, d) - dy), d + dz), p(s, sg * (skin(s, d) - dy1), d + dz1)] for s in st], "chrom", nv)
        for a, b in zip(st, st[1:]):                                           # chiodi del rivestimento
            for s in (a + .017, b - .017):
                for k in range(26):
                    d = .05 + k * .038
                    G.rivet(p(s, sg * skin(s, d), d), (0, -sg, 0), .0030)
            for d in (.30, .52, .72, .90):
                for k in range(4):
                    s = a + (b - a) * (k + .5) / 4
                    G.rivet(p(s, sg * skin(s, d + .024), d + .024), (0, -sg, 0), .0030)

    for k, s in enumerate(FRAMES):                                              # ordinate a C coi fori di alleggerimento
        t = top(s)
        for sg in (1, -1):
            inner = [(edge(s) + .004, .0), (FLANGE, .095), (FLANGE, t - .10)] + [(FLANGE - .085 * (1 - cos(a)), t - .10 + .10 * sin(a)) for a in (pi / 8, pi / 4, 3 * pi / 8, pi / 2)]
            outer = [(skin(s, d) + .001, d) for d in ds if d < t - .01] + [(skin(s, t) + .001, t)]
            poly = [(sg * y, d) for y, d in inner + outer[::-1]]
            holes = []
            nh = 22 if k < 5 else 16                                            # lati dei fori: da vicino si contano
            big = k < 5                                                         # i fori piu' grandi verso la soglia [F2]
            d = .175
            while d < t - .13:
                a, b = FLANGE, skin(s, d)
                r = min((b - a) / 2 - .009, .026 if big else .021)
                holes.append(((a + b) / 2, d, r))
                d += .092 if big else .088
            M = aft(s, 0, 0)
            G.flat([M @ Vector((y, d, .0006)) for y, d in poly], "chrom", A, None, [[M @ Vector((y, d, .0006)) for y, d in circle((sg * c, e), r, nh)] for c, e, r in holes])
            G.flat([M @ Vector((y, d, -.0006)) for y, d in poly], "chrom", -A, .7, [[M @ Vector((y, d, -.0006)) for y, d in circle((sg * c, e), r, nh)] for c, e, r in holes])
            for c, e, r in holes:                                               # labbro imbutito, verso prua
                o = M @ Vector((sg * c, e, 0))
                ring = lambda rr, z: [o + L * (rr * cos(2 * pi * i / nh)) + U * (rr * sin(2 * pi * i / nh)) + A * z for i in range(nh)]
                G.grid([ring(r, .0006), ring(r - .0035, -.005)], "chrom", lambda q, o=o: o - q, True, True)
                G.grid([ring(r, -.0006), ring(r - .0025, -.0055)], "chrom", lambda q, o=o: (q - o) - A * .02, True, True)
            fl = [(y, d) for y, d in inner]                                     # ala interna, 24 mm verso coda, con bordino
            row = lambda z, dy=0: [p(s, 0, 0) + L * (sg * (y + dy)) + U * d + A * z for y, d in fl]
            mid = lambda q, sg=sg: Vector((0, -sg, 0)) + Vector((0, 0, -1)) * (max(0, (q.z + 1.9 - floor(s) - t + .10) * 12))
            G.grid([row(-.0006), row(.024)], "chrom", mid, True)
            G.grid([row(.0006, .0012), row(.024, .0012)], "chrom", lambda q: -mid(q), True, dens=.5)
            G.grid([row(.024), row(.024, .009)], "chrom", A)
            for z, r in ((.012, .0032),):
                n = 22
                for i in range(n):
                    d = .11 + (t - .22) * i / (n - 1)
                    G.rivet(p(s, 0, 0) + L * (sg * FLANGE) + U * d + A * z, (0, -sg, 0), r)
            for i in range(24):                                                 # fila contro il rivestimento
                d = .06 + (t - .12) * i / 23
                q = M @ Vector((sg * (skin(s, d) - .006), d, 0))
                G.rivet(q + A * .0006, A, .0028); G.rivet(q - A * .0006, -A, .0028)

    # davanti a s 4.66: fianchi lisci fino al montante dell'abitacolo
    for sg in (1, -1):
        G.grid([[p(s, sg * (edge(s) if d < .02 else .383), d) for d in (0, .09, .3, .5, .7)] + [p(s, sg * .383, 0) + Vector((0, 0, z)) for z in (.80, 2.0 - floor(s))]
                for s in (FRONT + .02, 4.13, HEAD_S)], "chrom", (0, -sg, 0))
        G.grid([[p(s, sg * (edge(s) if d < .02 else .383), d) for d in (0, .09, .3, .5, .7, .85, CEIL)] for s in (HEAD_S, 4.40, 4.53, PLAIN)], "chrom", (0, -sg, 0))
        G.grid([[p(PLAIN, sg * (edge(PLAIN) if d < .02 else .383), d), p(PLAIN, sg * (skin(PLAIN, d) + .002), d)] for d in ds], "chrom", A)
        G.flat([p(FRONT, sg * .383, 0) + Vector((-.0, 0, 2.0 - floor(FRONT))), p(HEAD_S, sg * .383, 0) + Vector((0, 0, 2.0 - floor(HEAD_S))),
                p(HEAD_S, sg * .40, 0) + Vector((0, 0, 2.0 - floor(HEAD_S))), p(FRONT, sg * .40, 0) + Vector((0, 0, 2.0 - floor(FRONT)))], "chrom", (0, 0, 1))
        for s in (4.055, 4.24, 4.31, 4.45, 4.62):
            G.rivet_line(p(s, sg * .383, .12), p(s, sg * .383, .85), (0, -sg, 0), .03)
        G.rivet_line(p(4.05, sg * .383, .47), p(4.62, sg * .383, .47), (0, -sg, 0), .03)
        for s0, s1 in ((4.075, 4.22), (4.33, 4.62)):                            # nervature stampate
            G.box(wall((s0 + s1) / 2, sg, .30), (-(s1 - s0) / 2, -.007, -.002), ((s1 - s0) / 2, .007, .006), "chrom", .005, ('+z', '+x', '-x', '+y', '-y'))
        G.box(plumb(FRONT + .014, sg * .384, .47), (-.012, -.024, -.48), (.012, .024, .425), "chrom", .003)       # montante a piombo, dietro la parete dell'abitacolo (s 4.00)
        G.rivet_line(p(FRONT + .026, sg * .372, .03), p(FRONT + .026, sg * .372, .86), -X, .03)
    G.box(plumb(FRONT + .014, 0, 0), (-.0112, -.374, -.012), (.0112, .374, 1.2265 - floor(FRONT)), "chrom", .003)            # gradino verso il pavimento dell'osservatore, h 1.22
    G.rivet_line(p(FRONT + .0252, -.34, .06), p(FRONT + .0252, .34, .06), -X, .03)
    # architrave: scende dal soffitto dietro la paratia del tettuccio
    hh, hc = HEAD_H - floor(HEAD_S), CEIL + .004
    arch = [(-.386, hc), (-.386, hh - .08)] + [(-.36 + .10 * (1 - cos(a)), hh - .08 + .08 * sin(a)) for a in (0, pi / 8, pi / 4, 3 * pi / 8, pi / 2)]
    arch = arch + [(-y, d) for y, d in arch[::-1]]
    G.prism(frame(p(HEAD_S, 0, 0), L, Z, -X), arch, .0, .020, "chrom")          # a piombo come la paratia, non inclinato col pavimento: se no lascia una fessura
    G.rivet_line(p(HEAD_S + .021, -.27, hh + .015), p(HEAD_S + .021, .27, hh + .015), A, .025)
    G.rivet_line(p(HEAD_S + .021, -.36, hc - .02), p(HEAD_S + .021, .36, hc - .02), A, .025)

    # soffitto: lamiera chiusa con due fasce longitudinali [F1]; dietro s 5.78 cassone aperto
    cs = [HEAD_S + .015, 4.53, PLAIN] + [q for q in sorted(FRAMES) if q < OPEN_S] + [OPEN_S]
    wide = lambda s, d: (.386 if s < PLAIN - .001 else skin(s, d) + .001)
    G.grid([[p(s, y * wide(s, CEIL), CEIL) for y in (-1, -.5, 0, .5, 1)] for s in cs], "ceil", (0, 0, -1))
    cs2 = [OPEN_S] + [q for q in sorted(FRAMES) if q > OPEN_S] + [6.556]
    G.grid([[p(s, y * wide(s, LID), LID) for y in (-1, 0, 1)] for s in cs2], "ceil", (0, 0, -1))
    G.grid([[p(OPEN_S, y * .455, CEIL), p(OPEN_S, y * .43, LID)] for y in (-1, 0, 1)], "ceil", A)
    for y in (-.17, .17):
        G.box(at((4.30 + OPEN_S) / 2, y, CEIL), (-(OPEN_S - 4.30) / 2, -.05, -.004), ((OPEN_S - 4.30) / 2, .05, .003), "chrom", .0015, ('-z', '+x', '-x', '+y', '-y'))
        for dy in (-.038, .038):
            G.rivet_line(p(4.32, y + dy, CEIL - .004), p(OPEN_S - .01, y + dy, CEIL - .004), (0, 0, -1), .028)
    for s in [q + .084 for q in FRAMES if q + .05 < OPEN_S] + [4.56, 4.42]:     # traversine del soffitto
        G.box(at(s, 0, CEIL), (-.010, -.35, -.016), (.010, .35, .002), "ceil", .004, ('-z', '+x', '-x', '+y', '-y'))
        G.rivet_line(p(s, -.34, CEIL - .016), p(s, .34, CEIL - .016), (0, 0, -1), .034, .0028)
    for y in (-.24, 0, .24):                                                    # correnti del cassone aperto
        G.box(at((OPEN_S + 6.55) / 2, y, LID), (-(6.55 - OPEN_S) / 2, -.012, -.028), ((6.55 - OPEN_S) / 2, .012, .002), "chrom", .002, ('-z', '+y', '-y'))
        G.rivet_line(p(OPEN_S + .02, y, LID - .028), p(6.54, y, LID - .028), (0, 0, -1), .03, .0028)

    # cornice della bocca: piatta, rivettata, angoli tondi [F3, F5, F6]; il piano sta un millimetro dentro il taglio
    s0 = S - .0025
    inn = mouth()
    hc0 = floor(S) + .47
    q = [(y, d + floor(S)) for y, d in inn]
    ang = [atan2(h - hc0, y) for y, h in q]
    out = F.loop(S - .0035, .0015, len(q), ang, hc0)
    P0 = lambda s, r: [Vector((5 - s, y, h - 1.9)) for y, h in r]
    side = {}                                                                   # UV piane: sopra la bocca la cornice e' alta e a strisce i chiodi venivano ovali
    va, vb = P0(s0, q), P0(s0, out)
    for i in range(len(q)):
        j = (i + 1) % len(q)
        y, h = (q[i][0] + q[j][0]) / 2, (q[i][1] + q[j][1]) / 2 - hc0
        k = ("d" if y > 0 else "s") if abs(y) > .379 else "alto" if h > 0 else "basso"
        if k not in side: side[k] = G.chart()
        o = len(G.v)
        G.v += [va[i], va[j], vb[j], vb[i]]
        idx, uv = [o, o + 1, o + 2, o + 3], [(-v.y, v.z) for v in G.v[o:o + 4]]  # visto da dietro: x a destra
        if (G.v[o + 1] - G.v[o]).cross(G.v[o + 2] - G.v[o]).x > 0: idx, uv = idx[::-1], uv[::-1]
        G.face(idx, uv, "frame", side[k])
    for k, f in ((.18, 1), (.80, 1), (.49, 0)):                                 # la terza fila solo sopra la bocca [STIMA]
        ring = [Vector((5 - s0, a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k - 1.9)) for a, b in zip(q, out)]
        run = 0.0                                                               # passo costante lungo tutto l'anello
        for a, b in zip(ring, ring[1:] + ring[:1]):
            m = (b - a).length
            while run < m:
                c = a.lerp(b, run / m)
                if f or c.z + 1.9 > floor(S) + CLEAR + .04: G.rivet(c, (-1, 0, 0), .0034)
                run += .027
            run -= m
    for d in (.16, .50, .84):                                                   # riscontri dei chiavistelli, lato destro [scheda, 5: "fori dei chiavistelli a destra"]; numero e forma STIMA
        M = frame(Vector((5 - s0, -(W + .043), floor(S) + d - 1.9)), -L, Z, Vector((-1, 0, 0)))
        G.box(M, (-.016, -.026, -.001), (.016, .026, .0012), "steel", .0006, ('+z', '+x', '-x', '+y', '-y'))
        G.flat([M @ Vector((x, y, .0014)) for x, y in rounded(-.007, -.013, .007, .013, .0065, 4)], "black", (-1, 0, 0))
        for y in (-.020, .020): G.lathe(M @ Vector((0, y, .0012)), (-1, 0, 0), [(.0034, 0), (.0030, .0007), (0, .0009)], "steel", 8)
    c = Vector((0, 0, hc0 - 1.9))
    inwards = lambda v: Vector((0, -v.y, c.z - v.z))
    lip = [(y * .9985, h + (.001 if h > hc0 else -.0005)) for y, h in q]
    G.grid([P0(s0, q), P0(6.553, lip)], "frame", inwards, True, True)
    back = F.loop(6.553, SKIN - .003, len(q), ang, hc0)                          # chiude il cassone fino al rivestimento e al dorso
    G.grid([P0(6.553, lip), P0(6.553, back)], "chrom", (1, 0, 0), False, True)

    # pavimento in tre pezzi, nervature basse a coppie [A fig. 1-23], angolari di bordo, soglia
    cuts = [FRONT + .02, 4.86, 5.74, 6.585]
    for a, b in zip(cuts, cuts[1:]):
        m = max(int((b - a) / .22), 2)
        G.grid([[p(a + .0008 + (b - a - .0016) * i / m, y * (edge(a + (b - a) * i / m) + .006), 0) for y in (-1, 0, 1)] for i in range(m + 1)], "floor", (0, 0, 1))
        for s in (a + .014, b - .014):
            G.rivet_line(p(s, -.34, 0), p(s, .34, 0), (0, 0, 1), .032, .0036)
        for y in (-.19, .19):
            for dy in (-.030, .030):
                M = at((a + b) / 2, y + dy, 0)
                h = (b - a) / 2 - .03
                G.box(M, (-h, -.008, -.001), (h, .008, .0045), "floor", .004, ('+z', '+x', '-x', '+y', '-y'))
    for s in (4.10, 4.22, 4.34, 4.46, 4.58, 4.70):                              # il pezzo davanti ha file di rivetti [F1]
        G.rivet_line(p(s, -.33, 0), p(s, .33, 0), (0, 0, 1), .05, .0036)
    G.box(at(6.60, 0, 0), (-.017, -.31, -.002), (.0145, .31, .0025), "steel", .002, ('+z', '+x', '-x', '+y', '-y'))
    G.rivet_line(p(6.592, -.30, .0025), p(6.592, .30, .0025), (0, 0, 1), .04, .004)
    ss = [FRONT + .021, 4.4, 4.8, 5.2, 5.6, 6.0, 6.3, 6.545]
    for sg in (1, -1):
        e = lambda s: sg * (edge(s) - .002)
        up = lambda s: sg * .3815
        prof = lambda s: [p(s, e(s) - sg * .048, .0005), p(s, e(s) - sg * .048, .0035), p(s, e(s) - sg * .004, .0035), p(s, up(s) - sg * .003, .088), p(s, up(s), .088)]
        want = lambda v, sg=sg: Vector((0, -sg, .7))
        for i in range(4):
            G.grid([prof(s)[i:i + 2] for s in ss], "angle", want)
        G.flat([v for v in prof(ss[-1])], "angle", A)
        for s in [6.50 - .11 * i for i in range(22)]:
            G.rivet(p(s, e(s) - sg * .036, .0035), (0, 0, 1), .0036)
            q = p(s, (e(s) * .5 + up(s) * .5) - sg * .0035, .05)
            G.rivet(q, (0, -sg, .12), .0036)
        for r in RINGS:                                                         # anelli ribaltabili, abbattuti verso il centro
            s = S - r
            y = e(s) - sg * .024
            G.box(at(s, y, .0035), (-.030, -.019, -.001), (.030, .019, .003), "steel", .002, ('+z', '+x', '-x', '+y', '-y'))
            for ds1 in (-.0185, .0185):
                G.box(at(s + ds1, y + sg * .006, .0065), (-.004, -.008, -.001), (.004, .008, .009), "steel", .002, ('+z', '+x', '-x', '+y', '-y'))
            o = p(s, y + sg * .006, .0125)
            ax2 = (Vector((0, -sg, 0)) + U * .10).normalized()
            pts = [o + A * -.019] + [o + ax2 * .016 + (A * -cos(a) + ax2 * sin(a)) * .019 for a in [pi * i / 8 for i in range(9)]] + [o + A * .019]
            G.tube(pts, .0032, "steel", 6)
            G.tube([o + A * -.024, o + A * .024], .0028, "steel", 6)

    # traversa di protezione sotto il gruppo idraulico, larga quasi quanto il vano, alta 12 cm [F8, F3; STIMA]
    hol = [circle((y, .062), .030, 14) for y in (-.27, -.18, -.09, 0, .09, .18, .27)]
    for s in (5.86, 6.00):
        G.prism(aft(s, 0, CLEAR), [(-.36, .002), (.36, .002), (.36, .118), (-.36, .118)], -.0015, .0015, "beam", hol)
    G.box(at(5.93, 0, CLEAR), (-.0715, -.36, .0), (.0715, .36, .003), "beam", .0)
    for y in (-1, 1):
        for s in (5.875, 5.985):
            G.rivet_line(p(s, -.34, CLEAR), p(s, .34, CLEAR), (0, 0, -1), .03)
        G.box(at(5.93, y * .372, CLEAR + .06), (-.05, -.012, -.05), (.05, .012, .05), "chrom", .003)
        for a in (-.03, .03):
            for b in (-.03, .03): G.rivet(p(5.93 + a, y * .360, CLEAR + .06 + b), (0, -y, 0), .006)


# ---------------------------------------------------------------------------------------------------------------- scritte
WH, YE, BK, RD = (.86, .86, .80), (.80, .66, .16), (.03, .03, .03), (.52, .05, .035)


# Vere [NATOPS]: quadri di interruttori, 1800 PSI BREATHING OXYGEN, LOCK/UNLOCK, RED/OFF/WHITE, READY e DROP/JUMP, sigle MD-1, ABU-13A, AN/ARC-120. Tutte le altre targhette
# (CARGO LTS sull'interruttore, OXYGEN, EXTERNAL POWER 28V DC, VIDEO TRACKER, FLIR ..., INVERTER NO. 3, BIT, PRESS TO TEST, ICS, VOL, HEADSET) sono STIMA: dicono che cos'e' il pezzo.


def text(x, y, h, s, c=WH, anchor=0): return ("text", x, y, h, s, c, anchor)
def rect(x0, y0, x1, y1, c): return ("rect", x0, y0, x1, y1, c)


def breakers(G, M, w, h, rows, head=None, dens=4.0, pitch=None, brackets=()):
    """quadro di interruttori: lastra nera con le scritte vere (NATOPS D fig. 1-12) e i pulsanti; M = centro, x a destra di chi legge, y su, z verso di lui"""
    G.box(M, (-w / 2, -h / 2, -.004), (w / 2, h / 2, .003), "panel", .0015, front=("+z", "panel", dens))
    items = [("frame", w / 2 - .002, h / 2 - .002, .0006, WH)]
    y1 = h / 2 - (.022 if head else .012)
    if head: items.append(text(0, h / 2 - .010, .0042, head))
    dy = (h - (.030 if head else .020)) / len(rows)
    R = M.to_3x3()
    n = R @ Vector((0, 0, 1))
    for i, row in enumerate(rows):
        y = y1 - dy * (i + .42)
        for j, it in enumerate(row):
            if it is None: continue
            name, amp = it
            cw = (w - .010) / len(row)                                          # le scritte stanno dentro la cornicetta e non toccano le vicine
            x = -w / 2 + .005 + cw * (j + .5)
            c = M @ Vector((x, y, .003))
            if amp is None:                                                    # foro vuoto con tappo
                G.lathe(c, n, [(.0045, 0), (.0040, .0012)], "steel", 8)
                continue
            G.lathe(c, n, [(.0050, 0), (.0050, .0022), (.0034, .0028), (.0031, .0092)], "black", 6)
            items.append(text(x, y, .0032, str(amp), WH))
            words = name.split()
            lines, cur = [], ""
            mx = max(int(cw * .92 / .0021 / .72), 6)
            for q in words:
                if cur and len(cur) + 1 + len(q) > mx: lines.append(cur); cur = q
                else: cur = (cur + " " + q).strip()
            lines.append(cur)
            for k, q in enumerate(lines[:3]):
                items.append(text(x, y - .0088 - k * .0030, min(.0021, cw * .92 / max(len(q), 1) / .72), q))
    for a, b, s in brackets:
        items.append(text(0, h / 2 - (.030 if head else .020) - dy * a + .010 + .001, .0024, s, YE))
    G.label(M @ Vector((0, 0, .003)), R @ Vector((1, 0, 0)), R @ Vector((0, 1, 0)), w, h, items)
    for x in (-1, 1):
        for y in (-1, 1): screw(G, M @ Vector((x * (w / 2 - .006), y * (h / 2 - .006), .003)), n, .0034)


def screw(G, c, n, r=.004): G.lathe(c, n, [(r, 0), (r * .95, r * .35), (r * .55, r * .6)], "steel", 6)


def plate(G, M, w, h, items, kind="panel", dens=2.5):
    G.box(M, (-w / 2, -h / 2, -.001), (w / 2, h / 2, .0010), kind, .0004, ('+z', '+x', '-x', '+y', '-y'), dens)
    R = M.to_3x3()
    G.label(M @ Vector((0, 0, .001)), R @ Vector((1, 0, 0)), R @ Vector((0, 1, 0)), w, h, items)


# righe di NATOPS D fig. 1-12 (reference/natops_ov10d_aircraft.md 4.6). Le voci illeggibili restano senza nome
SPECIAL = [[("NOS IND LIGHTS", 5), ("OPR IND LIGHTS TEST", 5), ("CARGO DOOR CAUTION", 5), ("FLIR DRIVE REL", 5), ("", None), ("", None), ("", None)],
           [("28V REG PWR SUPPLY", 5), ("LASER LOW PWR", 5), ("FLIR CONT", 5), ("OPR NO.1 MON BUS", 10), ("LASER HI PWR NO. 2", 15), ("LASER HI PWR", 15), ("LASER LOW PWR NO. 2", 5)]]
DC1 = [[("LG HANDLE BUS", 5), ("NO 1 GEN FAIL IND & VM", 5), ("WARN & CAUTION LTS TEST", "7.5"), ("TRIM ALT CONT", "7.5"), ("MON BUS CONT", 5), ("FUEL WARN", 5), ("FUEL QTY IND SEL", 5)],
       [("PLT HI INTENSITY LTS", 5), ("PLT FLOOD LTS", 5), ("CARGO LTS", "7.5"), ("TRIM NORM CONT", "7.5"), ("INST UTILITY LTS", 5), ("WHEELS & FLAP IND", 5), ("TRIM IND", 5)],
       [("APX 64 NO 1 PWR", 5), ("APX 64 NO 2 PWR", 5), ("RH GUNS SAFE", "7.5"), ("WSHLD WIPER", 10), ("LH GUNS SAFE", "7.5"), ("HYD PRESS CAUTION", 5), ("BDHI SERVO", 5)],
       [("LG WARN & IFF DISABLE", 5), ("NOSE STEER", 5), ("PLT SEAT ACT", "7.5"), ("OBS SEAT ACT", "7.5"), ("ENG OVER TOR IND", 5), ("ALE 39 LH", 7), ("SEC BUS CONT", 5)],
       [("APPROACH LIGHTS", 5), ("TURN & SLIP IND", 5), ("ANGLE OF ATTACK HEATER", 5), ("PITOT HEATER", 15), ("ANGLE OF ATTACK IND", 5), ("PWR LEV STOP OVERRIDE", 5), ("ENG CHIP DET", 5)],
       [("STALL WARN", 5), ("NO 1 INV CONT", 5), ("NO 2 GEN FAIL IND", 5), ("PRI BUS FEED", 20), ("INST PWR CAUTION", 5), ("RADAR ALT", 5), ("AFT ALT", 5)],
       [("ALE 39 RH", 7), ("COUNT ACCEL", 5), ("R AUX FUEL PWR", 10), ("L AUX FUEL PWR", 10), ("L AUX FUEL CONT", 5), ("R AUX FUEL CONT", 5), ("APX 64 TEST", 5)]]
DC2 = [[("UTILITY PWR CONT", 5), ("CL AUX FUEL CONT", 5), ("STALL WARN HTR", 15), ("CL AUX FUEL PWR", 10), ("ENG TORQUE INDS", 5)],
       [("GRD & AIR SAFETY", 5), ("NO 2 ENG EMER FUEL SOV", "7.5"), ("NO 2 ENG IGN", 10), ("NO 2 ENG HEAT SOV", 5), ("NO 2 GEN CONT", 5)],
       [("PILOT CONSOLE LTS", 5), ("INST LTS", 5), ("MAIN BUS FEED", 35), ("FIRE DET TEST", 5), ("ENG OVERTEMP WARN", 5)],
       [("START IGN ADV LT", 5), ("NO 1 ENG EMER FUEL SOV", "7.5"), ("NO 1 ENG IGN", 10), ("NO 1 GEN CONT", 5), ("NO 1 ENG HEAT SOV", 5)],
       [("FUEL PRESS CAUTION", 5), ("BOOST PUMP CONT", 5), ("BOOST PUMP PWR", 15), ("PRIMARY BUS CONT", 5), ("INTER COM", 5)],
       [("SPARE", 7), ("ANTI COLL LTS", 7), ("UHF COMM", 15), ("FORM LTS", 10), ("POS LTS", 7)],
       [("", 5), ("VHF FM COMM", "7.5"), ("LDG & TAXI LT", 20), ("VHF FM COMM NO 2", "7.5"), ("", 5)]]
DC3 = [[("NO 1 FIRE DETECT", 5), ("NO 2 FIRE DETECT", 5), ("STORES EMERG REL 1", 15), ("SPARE", 5), ("NO 1 GEN RESET", 5), ("NO 2 GEN RESET", 5)],
       [("NO 1 ENG START", 5), ("NO 2 ENG START", 5), ("OIL PRESS IND", 5), ("STORES EMERG REL 2", 15), ("BAT BUS CONT", 5), ("EMERG REL CONT", 5)],
       [("NO 1 ENG TIT", 5), ("NO 2 ENG TIT", 5), ("START INTLK", 5), ("ALE 39 CONT", 5), ("INT GUN CHG PWR LH", 30), ("INT GUN CHG PWR RH", 30)],
       [("STA 1 WPN SEL", 5), ("STA 2 WPN SEL", 5), ("STA 1 WPN PWR", 30), ("STA 2 WPN PWR", 30), ("STA 3 WPN SEL", 5), ("STA 4 WPN SEL", 5)],
       [("STA 5 WPN SEL", 5), ("BOMB & FLARE ARM", "7.5"), ("STA 3 WPN PWR", 30), ("INT GUN FIRE LH OUTBD", 10), ("LH WING WPN PWR", "7.5"), ("SPARE", 5)],
       [("INT GUN CHARGE LH", 5), ("RH WING WPN PWR", "7.5"), ("INT GUN FIRE LH INBD", 10), ("STA 4 WPN PWR", 30), ("INT GUN CHARGE RH", 5), ("ARMT DROP CONT", 5)],
       [("ARMT FIRE CONT", 5), ("INT GUN FIRE RH OUTBD", 10), ("STA 5 WPN PWR", 30), ("INT GUN FIRE RH INBD", 10), ("LH WING WPN SEL", 5), ("RH WING WPN SEL", 5)]]
DC4 = [[("NO 1 INV PWR", 60), ("", None)], [("HYD PUMP PWR", 100), ("", None)], [("HF SSB PWR", 60), ("", None)], [("NO 2 INV PWR", 60), ("UHF ADF", 5)],
       [("YAW DAMPER", 10), ("HF SSB COMM CONT", 10)], [("", 5), ("SPARE", 5)], [("ARM BUS CONT", 10), ("SMOKE GEN PUMP", 15)], [("TACAN", 5), ("GUN SIGHT", 5)]]
FLIR = [[("FLIR HEATER PH A", 5), ("FLIR HEATER PH B", 5), ("FLIR HEATER PH C", 5)], [("FLIR POWER PH A", 5), ("FLIR POWER PH B", 5), ("FLIR POWER PH C", 5)],
        [("VIDEO TRACKER PH A", 5), ("VIDEO TRACKER PH B", 5), ("VIDEO TRACKER PH C", 5)], [("FLIR COMPT FAN", 5), ("ACCEL", 5), ("", None)]]       # gli ampere del quadro sul portellone: STIMA


def dome(G, c, n, up, kind="chrom"):
    """plafoniera: base, ghiera, cupola ovale [F3, F8]. Spenta: nessun argomento esistente comanda le luci del vano"""
    n, up = Vector(n).normalized(), Vector(up).normalized()
    w = n.cross(up)
    ring = lambda a, b, z: [c + (w * a * cos(2 * pi * i / 24) + up * b * sin(2 * pi * i / 24)) + n * z for i in range(24)]
    k = len(G.f)
    G.grid([ring(.060, .044, -.002), ring(.060, .044, .010), ring(.056, .040, .013), ring(.050, .034, .013)], "grey", None, True, True)
    G.close(k)
    k = len(G.f)
    G.grid([ring(.050 * cos(a), .034 * cos(a), .010 + .024 * sin(a)) for a in (0, .35, .7, 1.0, 1.25, 1.45)] + [[c + n * .0342] * 24], "lens", lambda q: q - (c - n * .02), True, True)
    for i in range(4):
        a = pi / 4 + i * pi / 2
        screw(G, c + w * .0555 * cos(a) + up * .0395 * sin(a) + n * .0115, n, .0036)


def connector(G, o, n, r=.013, ln=.030, body="steel", sides=12):
    """connettore a vite: flangia, ghiera zigrinata, coda; ritorna il punto da cui esce il cavo"""
    n = Vector(n).normalized()
    G.lathe(o, n, [(r * 1.25, 0), (r * 1.25, .003), (r, .003), (r, ln * .25), (r * 1.12, ln * .28), (r * 1.12, ln * .70), (r * .85, ln * .75), (r * .75, ln)], body, sides)
    return Vector(o) + n * ln


def clamp(G, c, t, r, n):
    """fascetta con la vite: c sull'asse del cavo, t direzione, n verso la struttura"""
    t = Vector(t).normalized(); n = Vector(n); n = (n - t * n.dot(t)).normalized(); w = t.cross(n)
    ring = lambda z, rr: [c + t * z + (n * cos(2 * pi * i / 10) + w * sin(2 * pi * i / 10)) * rr for i in range(10)]
    k = len(G.f)
    G.grid([ring(-.006, r * .9), ring(-.006, r + .0018), ring(.006, r + .0018), ring(.006, r * .9)], "rubber", None, True, True); G.close(k)
    G.box(frame(c + n * (r + .006), t, w, n), (-.006, -.004, -.007), (.006, .004, .007), "steel", .001)


def wavy(pts, amp, seed, n=3):
    """curva morbida per cavi: piccole ondulazioni fra i sostegni"""
    rnd = random.Random(seed)
    q = smooth(pts, n)
    q = [v + (Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))) * amp if i % n else Vector()) for i, v in enumerate(q)]
    return smooth(q, 2)                                                         # arrotonda le pieghe senza cambiare il percorso


# ---------------------------------------------------------------------------------------------------------------- impianti
def systems(G, F):
    G.obj = "Bay_sys"
    skin = lambda s, d: F.side(s, d, .46) - SKIN
    # bombole d'ossigeno: 514 cu in, 0.42 x diam. 0.19, valvole verso coda. SPOSTATE 0.45 m indietro (vere s 3.86-4.28: li' il modello ha la cupola del tettuccio)
    for y in (-.104, .104):
        d = CEIL - .118
        o = p(4.315, y, d)
        prof = [(0, 0)] + [(.095 * sin(a), .075 * (1 - cos(a))) for a in (.35, .7, 1.05, 1.35, pi / 2)] + [(.095, .315)]
        prof += [(.095 * cos(a), .315 + .070 * sin(a)) for a in (.25, .55, .85, 1.1)] + [(.022, .392), (.020, .408), (.0, .409)]
        G.lathe(o, A, prof, "green", 28)
        for z in (.095, .285):                                                  # due fascette metalliche
            c = o + A * z
            r = .0965
            ring = lambda zz, rr: [c + A * zz + (L * cos(2 * pi * i / 28) + U * sin(2 * pi * i / 28)) * rr for i in range(28)]
            k = len(G.f)
            G.grid([ring(-.014, .094), ring(-.014, r), ring(.014, r), ring(.014, .094)], "steel", None, True, True); G.close(k)
            for sg in (-1, 1): G.box(frame(c + L * (sg * .082) + U * .075, A, L, U), (-.014, -.003, -.02), (.014, .003, .043), "steel", .001)
            G.box(frame(c - U * .101, A, L, U), (-.010, -.016, -.006), (.010, .016, .006), "steel", .002)
            G.tube([c - U * .101 - L * .026, c - U * .101 + L * .026], .0035, "steel", 6)
        c = o + A * .408                                                        # valvola, manopola, tubicino verso l'alto
        G.box(frame(c + A * .018, A, L, U), (-.018, -.013, -.013), (.018, .013, .013), "steel", .003)
        G.lathe(c + A * .018 - U * .012, -U, [(.006, 0), (.006, .012), (.020, .013), (.021, .022), (.017, .026)], "green", 12)
        G.tube(smooth([c + A * .036, c + A * .055, c + A * .062 + U * .03, c + A * .060 + U * .112], 5), .004, "steel", 7)
        G.label(o + A * .19 - U * .095, A, L, .16, .05, [text(0, .0, .013, "OXYGEN", WH)])                       # scritta sulla pancia
    G.box(at(4.52, 0, CEIL), (-.215, -.205, -.010), (.215, .205, .002), "chrom", .003, ('-z', '+x', '-x', '+y', '-y'))
    # presa di carica: parete sinistra in fondo [D fig. 1-24 F]
    M = wall(4.17, 1, .62)
    G.box(M, (-.045, -.050, -.001), (.045, .050, .004), "chrom", .002, ('+z', '+x', '-x', '+y', '-y'))
    G.box(M, (-.034, -.020, .004), (.034, .020, .030), "chrom", .004, ('+z', '+x', '-x', '+y', '-y'))
    n = M.to_3x3() @ Vector((0, 0, 1))
    c = M @ Vector((0, 0, .030))
    G.lathe(c, n, [(.014, 0), (.014, .006), (.010, .007), (.010, .014), (.0135, .015), (.0135, .030), (.011, .032)], "green", 14)
    ch = [c + n * .024 + L * 0 + A * (.013 * cos(t) + .024 * t / 6) - U * (.0 + .05 * sin(pi * t / 6)) for t in range(7)]
    G.tube(ch, .0011, "steel", 4)
    plate(G, frame(p(4.17, .383, .72), -A, U, -L), .105, .034, [text(0, .006, .0075, "1800 PSI", WH), text(0, -.007, .0060, "BREATHING OXYGEN", WH)])
    G.tube(smooth([p(4.17, .377, .672), p(4.17, .374, .70), p(4.20, .372, .78), p(4.24, .370, .90), p(4.36, .33, .985), p(4.72, .20, 1.018)], 6), .0045, "steel", 7)

    # quadri in corrente continua e "special systems": fianco destro subito dietro l'abitacolo [D fig. 1-12: il disegno non dice il lato: STIMA]
    R = lambda s, d, z=.018: frame(p(s, -(.383 - z), d), A, U, L)
    G.box(R(4.405, .705, .0), (-.262, -.158, -.001), (.262, .158, .0135), "chrom", .003, ('+z', '+x', '-x', '+y', '-y'))
    x, w = 4.405 - .246, (.152, .112, .134, .094)
    for (rows, head), q in zip(((DC1, "PRIMARY BUS"), (DC2, "MAIN BUS  SEC BUS"), (DC3, "BATTERY BUS  ARMAMENT BUS"), (DC4, "NO 1 MONT BUS")), w):
        breakers(G, R(x + q / 2, .705), q - .003, .29, rows, head)
        x += q
    breakers(G, R(4.53, .925), .19, .100, SPECIAL, "SPECIAL SYSTEMS", 4.0)
    G.box(R(4.53, .925, 0), (-.099, -.054, -.001), (.099, .054, .0135), "chrom", .003, ('+z', '+x', '-x', '+y', '-y'))
    # giroscopio MD-1 e accelerometro ABU-13A: 0.49-0.70 sotto il soffitto [MIS]; lato STIMA; SPOSTATI 0.33 m indietro (veri s 3.74-4.01, dentro la vasca)
    G.box(at(4.46, .30, .275), (-.15, -.085, -.004), (.15, .083, .0), "chrom", .001)
    for s in (4.33, 4.59):
        G.prism(frame(p(s, 0, 0), L, U, A), [(.383, .272), (.215, .272), (.383, .15)], -.001, .001, "chrom")
    G.lathe(p(4.40, .295, .277), U, [(.070, 0), (.070, .010), (.064, .014), (.064, .120), (.058, .130), (.030, .134), (.028, .150), (.0, .151)], "black", 24)
    G.box(at(4.535, .295, .277), (-.045, -.055, 0), (.045, .055, .105), "blackbox", .004)
    plate(G, frame(p(4.535, .239, .345), -A, U, -L), .06, .022, [text(0, 0, .0085, "ABU-13A", WH)])
    plate(G, frame(p(4.40, .2305, .335), -A, U, -L), .034, .016, [text(0, 0, .0070, "MD-1", WH)])
    for s, y, a in ((4.40, .295, -1), (4.535, .295, 1)):
        c = connector(G, p(s + .02 * a, y, .427 if a < 0 else .382), U, .010, .026)
        G.tube(smooth([c, c + U * .04 + L * .02, p(s + .05 * a, .368, .52), p(s + .06 * a, .374, .66), p(s + .09, .374, .80), p(max(s + .06, 4.49), .372, .88), p(max(s + .04, 4.50), .371, .930)], 6), .006, "wire", 8)

    # dietro il sedile dell'osservatore, com'e' in F1: trave chiara a tutta altezza e fianchi grigi con le nervature stampate. Misure STIMA dalla proporzione col sedile;
    # oggetto a se': dall'abitacolo si nasconde col sedile (export_edm.HIDE_IN_COCKPIT)
    G.obj = "Bay_seat"
    V = lambda s, y, h: Vector((5 - s, y, h - 1.9))
    B0 = frame(V(3.958, 0, 0) + Vector((0, 0, 1.9)), L, Z, -X)                  # x a sinistra, y = quota da terra - 1.9 + 1.9, z verso coda
    B0.translation = Vector((5 - 3.958, 0, -1.9))
    for sg in (1, -1):
        G.prism(B0, [(sg * .088, 1.33), (sg * .222, 1.33), (sg * .230, 1.36), (sg * .230, 2.10), (sg * .205, 2.20), (sg * .150, 2.285), (sg * .088, 2.285)], 0, .012, "greybox", dens=1.0)
        for h in (1.47, 1.63, 1.79, 1.95, 2.10):
            G.box(B0 @ Matrix.Translation((sg * .160, h, .012)), (-.058, -.006, -.001), (.058, .006, .005), "greybox", .0045, ('+z', '+x', '-x', '+y', '-y'), 1.0)
        for h in (1.40, 1.55, 1.71, 1.87, 2.03, 2.17):
            for x in (.108, .212): screw(G, B0 @ Vector((sg * (x if h < 2.1 else min(x, .185)), h, .012)), -X, .0036)
        G.lathe(B0 @ Vector((sg * .155, 1.405, .012)), -X, [(.016, 0), (.016, .003), (.012, .004), (.012, .016), (.009, .019), (0, .0195)], "green" if sg < 0 else "steel", 14)
    G.box(B0, (-.092, 1.245, .010), (.092, 2.275, .030), "alu", .004, ('+z', '+x', '-x', '+y', '-y'), 1.0)
    for h in (1.33, 1.37, 1.66, 1.94, 2.05, 2.20):
        for x in (-.068, .068): G.lathe(B0 @ Vector((x * (.62 if h == 1.66 else 1), h, .030)), -X, [(.0075, 0), (.0075, .0014), (.0050, .0016), (.0050, .0040), (0, .0042)], "black", 10)
    G.box(B0, (-.105, 2.262, .008), (.105, 2.330, .034), "grey", .003)          # staffa in testa
    for x in (-.075, -.025, .025, .075): screw(G, B0 @ Vector((x, 2.298, .034)), -X, .005)
    G.obj = "Bay_sys"

    # plafoniere: due a destra (stazioni STIMA), la terza sul soffitto sopra la soglia [D 1-35]
    for s in (5.23, 6.02):
        q = p(s, -.383, .82)
        G.box(wall(s, -1, .82, .3835), (-.095, -.052, -.002), (.095, .052, .002), "chrom", .001)
        dome(G, q + L * .002, L, A)
    G.box(at(6.42, 0, 1.012), (-.055, -.30, -.0), (.055, .30, .003), "chrom", .001)
    for y in (-.30, .30): G.box(at(6.42, y, 1.012), (-.055, -.0015, 0), (.055, .0015, .115), "chrom", 0)
    G.rivet_line(p(6.38, -.28, 1.012), p(6.38, .28, 1.012), (0, 0, -1), .03); G.rivet_line(p(6.46, -.28, 1.012), p(6.46, .28, 1.012), (0, 0, -1), .03)
    dome(G, p(6.42, 0, 1.012), -U, L)

    # interruttore di manutenzione delle luci: parete sinistra, stazione STIMA
    M = frame(p(6.455, .3835, .80), -A, U, -L)
    G.box(M, (-.030, -.042, -.001), (.030, .042, .022), "grey", .003, ('+z', '+x', '-x', '+y', '-y'))
    plate(G, frame(M @ Vector((0, 0, .0225)), -A, U, -L), .052, .074, [text(0, .031, .0062, "CARGO LTS", WH), text(.004, .013, .0050, "RED", WH, -1), text(.004, -.002, .0050, "OFF", WH, -1), text(.004, -.017, .0050, "WHITE", WH, -1)])
    n = -L
    c = M @ Vector((-.016, -.002, .0235))
    G.lathe(c, n, [(.0075, 0), (.0075, .003), (.0055, .004)], "steel", 6)
    G.tube([c, c + n * .009, c + n * .018], .0026, "steel", 7, r_at=lambda l, t: .0020 + .0012 * l / t)

    # maniglia interna: destra, poco prima della soglia; rossa sul B [F4]; giu' = UNLOCK [D 1-47]
    M = frame(p(6.500, -.3835, .515), A, U, L)
    G.box(M, (-.075, -.045, -.002), (.045, .045, .004), "chrom", .002, ('+z', '+x', '-x', '+y', '-y'))
    c = M @ Vector((.022, 0, .004))
    G.lathe(c, L, [(.017, 0), (.017, .010), (.012, .012), (.012, .022), (.015, .023), (.015, .030), (.012, .032)], "steel", 14)
    lev = [(.022 + .017 * cos(t), .017 * sin(t)) for t in [pi / 2 - pi * i / 8 for i in range(9)]] + [(-.030, -.0125), (-.112, -.0125)] + [(-.112 - .0125 * sin(t), -.0125 * cos(t)) for t in [pi * i / 8 for i in range(1, 8)]] + [(-.112, .0125), (-.030, .0125)]
    G.prism(M @ Matrix.Translation((0, 0, .0245)), lev, 0, .0075, "red")        # leva piatta coi capi tondi [F4]
    G.lathe(M @ Vector((.022, 0, .032)), L, [(.0095, 0), (.0095, .004), (.007, .006), (0, .0065)], "steel", 6, None, False)
    plate(G, frame(p(6.500 - .060, -.3835, .515 + .064), A, U, L), .075, .020, [text(0, 0, .0072, "LOCK", WH)])
    plate(G, frame(p(6.500 - .060, -.3835, .515 - .064), A, U, L), .075, .020, [text(0, 0, .0072, "UNLOCK", WH)])

    # presa elettrica esterna: cassetta che sporge dentro, s 6.22-6.39 alta 0.27 [MIS]
    M = wall(6.29, -1, .20, .413)
    G.box(M, (-.092, -.135, 0), (.092, .135, .052), "chrom", .004, ('+z', '+x', '-x', '+y', '-y'))
    G.box(M, (-.070, -.110, .052), (.070, .110, .0545), "chrom", .002, ('+z', '+x', '-x', '+y', '-y'))
    for a in (-.061, .061):
        for b in (-.10, -.035, .035, .10): screw(G, M @ Vector((a, b, .0545)), L, .0045)
    plate(G, frame(M @ Vector((0, .055, .0545)), A, U, L), .10, .030, [text(0, .006, .0068, "EXTERNAL POWER", YE), text(0, -.006, .0068, "28V DC", YE)])
    c = connector(G, M @ Vector((-.045, .135, .028)), U, .014, .034)
    G.tube(wavy([c, c + U * .06, p(6.240, -.395, .55), p(6.238, -.398, .80), p(6.245, -.40, 1.02), p(6.262, -.35, 1.088), p(6.265, -.28, 1.100)], .0015, 5), .0125, "wire", 9)

    # fasci di cavi: longitudinali in alto a sinistra e a destra, verticali sulle ordinate dietro, trasversali nel cassone [F2, F8]
    for sg, d, r, seed in ((1, .955, .017, 1), (1, .918, .010, 2), (-1, .960, .013, 3)):
        y = FLANGE - r - .003                                                   # davanti alle ali delle ordinate: i cavi corrono all'interno, appesi alle fascette
        if sg > 0: ahead = [p(4.44 + 3 * (.017 - r), y, 1.050), p(4.445 + 3 * (.017 - r), y, 1.00), p(4.49, y, d + .016), p(4.57, y, d + .004)]      # a sinistra sale nel soffitto
        else: ahead = [p(4.622, -.377, .935), p(4.645, -.372, .950)]             # a destra entra nel quadro "special systems"
        pts = ahead + [p(s, sg * y, d - .006 * (i % 2)) for i, s in enumerate(sorted(FRAMES)[:-1])]
        pts += [p(6.44, sg * y, d + .02), p(6.485, sg * .362, 1.065), p(6.50, sg * .325, 1.091), p(6.50, sg * (.26 - 6 * (.017 - r)), 1.095)]           # dietro confluisce nel fascio della soglia
        G.tube(wavy(pts, .0016, seed), r, "wire", 9)
        clamp(G, pts[-1], L, r, U)
        for s in sorted(FRAMES)[:-1:2]:
            i = min(pts, key=lambda q: abs(q.x - (5 - s - .012)))
            clamp(G, Vector((5 - s - .012, i.y, i.z)), A, r, (0, sg, 0))
    for s, sg, r, seed, d0 in ((6.475, 1, .014, 11, .12), (6.300, 1, .011, 12, .30), (6.330, 1, .008, 13, .16), (6.475, -1, .011, 14, .66)):
        y = lambda d: sg * (F.side(s, d, .46) - SKIN - .017 - r)
        pts = [p(s + .008 * ((i + seed) % 2), y(d), d) for i, d in enumerate([d0 + (1.03 - d0) * k / 6 for k in range(7)])]
        t, td = (6.50, 1.095) if s > 6.4 else (6.265, 1.100)                    # in alto confluisce nel fascio trasversale piu' vicino
        pts += [p((s + t) / 2, sg * .372, 1.074), p(t, sg * .335, td - .004), p(t, sg * (.29 - 4 * (r - .008)), td)]
        clamp(G, pts[-1], L, r, U)
        G.tube(wavy(pts, .002, seed), r, "wire", 9)
        for d in (d0 + .15, d0 + .45, .90):
            if d < 1: clamp(G, p(s + .004, y(d), d), U, r, (0, sg, 0))
        if d0 < .2: connector(G, p(s + .008 * (seed % 2), y(d0), d0), -U, r * 1.05, .03)
    for s, d, r, seed in ((6.155, 1.092, .017, 21), (6.265, 1.100, .014, 22), (6.50, 1.095, .019, 23), (6.105, 1.105, .008, 24)):
        e = skin(s, d) + .004
        G.tube(wavy([p(s + .008 * (i % 2), y, d + .004 * (i % 2)) for i, y in enumerate((-e, -.33, -.22, -.11, 0, .11, .22, .33, e))], .002, seed), r, "wire", 10)
        for sg in (1, -1): G.lathe(p(s, sg * (e - .003), d), -sg * L, [(r + .009, 0), (r + .009, .004), (r + .004, .007), (r + .001, .007)], "rubber", 14)       # gommino dove passa la lamiera
        for y in (-.24, 0, .24): clamp(G, p(s + .004, y + .016, d + .002), L, r, U)

    # tubi: parete sinistra, fra le ordinate; raccordi blu [F2]
    for d, y0, r in ((.615, .413, .0055), (.590, .415, .0045), (.245, .425, .0060)):
        G.tube([p(s, y0, d) for s in (PLAIN + .01, 5.2, 5.75, 6.25, 6.52)], r, "chrom", 8)
        for s in (5.10, 5.78, 6.42):
            c = p(s + d * .1, y0, d)
            G.lathe(c - A * .020, A, [(r * 1.35, 0), (r * 1.7, .003), (r * 1.7, .013), (r * 1.4, .015), (r * 1.4, .021), (r * 2.0, .023), (r * 2.0, .036), (r * 1.35, .040)], "blue", 6, None, False)
        for s in FRAMES[::2]: clamp(G, p(s + .016, y0, d), A, r, (0, 1, 0))
    for a, b in ((5.46, .615), (6.12, .245)):                                   # diramazioni verso l'alto
        G.tube(smooth([p(a, .425, b), p(a + .02, .426, b + .015), p(a + .03, .428, b + .06), p(a + .03, .425, .85), p(a + .03, .405, 1.02)], 5), .0045, "chrom", 7)
        G.lathe(p(a + .03, .4275, b + .10), U, [(.006, 0), (.0085, .002), (.0085, .014), (.0065, .016), (.0095, .018), (.0095, .030), (.006, .033)], "blue", 6, None, False)

    # gruppo idraulico sopra la traversa [D fig. 1-1 n. 10]: pompa nera, serbatoio, tubi. Forme STIMA
    G.lathe(p(5.845, -.07, 1.083), A, [(.030, 0), (.038, .004), (.038, .10), (.032, .104), (.032, .118), (.042, .120), (.042, .165), (.02, .170), (.02, .185)], "black", 18)
    G.lathe(p(5.835, .13, 1.090), A, [(.02, 0), (.040, .010), (.042, .03), (.042, .15), (.036, .17), (.012, .176), (.012, .19)], "grey", 18)
    G.tube(smooth([p(6.03, -.07, 1.083), p(6.06, -.07, 1.083), p(6.075, -.03, 1.075), p(6.075, .06, 1.075), p(6.06, .11, 1.085), p(6.02, .13, 1.09)], 5), .0065, "blue", 8)
    for y, d, seed in ((-.20, 1.10, 1), (.03, 1.115, 2), (.22, 1.105, 3)):
        G.tube(smooth([p(5.79, y, d), p(5.90, y + .01, d + .005), p(6.05, y - .012, d), p(6.18, y - .03 * (seed - 2), d + .012), p(6.40, y, d + .02), p(6.55, y, d + .015)], 5), .005, "chrom", 7)


# ---------------------------------------------------------------------------------------------------------------- portellone (chiuso, argomento 86 a 0)
DOORBOX = {                                          # s0, s1, quota dal pavimento (d = 0.99 - "sotto"), y; quote dalla fig. 1-1 [MIS], larghezze STIMA
    "tracker": (6.655, 7.18, .690, .925, -.175, .175), "hf": (6.655, 7.25, .425, .635, .020, .270), "psu": (6.655, 7.16, .160, .345, .075, .285),
    "servo": (6.655, 7.16, .160, .345, -.285, -.075), "bit": (6.655, 6.70, .020, .115, .060, .130), "cb": (7.25, 7.34, .200, .360, -.09, .09),
    "inverter": (7.38, 7.58, .240, .480, -.105, .105), "recorder": (6.665, 7.20, .410, .432, -.270, -.030)}


def door(G, D):
    skin = lambda s, d: D.side(s, d, 0.0)
    G.obj = "BayDoor_in"
    # guscio di vetroresina ambra [F3], a 26 mm dalla pelle; nervature di rinforzo
    st = [S + .0035, 6.66, 6.75, 6.86, 6.97, 7.08, 7.19, 7.30, 7.41, 7.52, 7.60, 7.67, 7.73]
    n = 64
    mid = lambda s: 1.86 + max(0, s - 7.0) * .11
    rows, cen = [], []
    for s in st:
        hc = mid(s)
        rows.append([Vector((5 - s, y, h - 1.9)) for y, h in D.loop(s, .026, n, None, hc)]); cen.append(hc - 1.9)
    c = lambda q: Vector((0, -q.y, (mid(5 - q.x) - 1.9) - q.z))
    G.grid(rows, "amber", c, True, True)
    G.flat(rows[-1], "amber", (1, 0, 0))
    for s in (6.99, 7.31, 7.60):
        a = lambda ss, k: [Vector((5 - ss, y, h - 1.9)) for y, h in D.loop(ss, k, n, None, mid(ss))]
        G.grid([a(s - .020, .027), a(s - .013, .036), a(s + .013, .036), a(s + .020, .027)], "amber", lambda q, s=s: c(q) * 3 + Vector((5 - s - q.x, 0, 0)) * -20, False, True)
    # telaio metallico della bocca, coi bulloni; un millimetro dietro il taglio
    s = S + .0025
    a, b = D.loop(S + .004, .0015, 96, None, 1.72), D.loop(S + .004, .036, 96, None, 1.72)
    V = lambda s, r: [Vector((5 - s, y, h - 1.9)) for y, h in r]
    G.grid([V(s, a), V(s, b)], "frame", (1, 0, 0), False, True)
    c0 = Vector((0, 0, 1.72 - 1.9))
    G.grid([V(s, b), V(s + .030, b)], "frame", lambda q: Vector((0, -q.y, c0.z - q.z)), True, True)
    e = D.loop(S + .034, .027, 96, None, 1.72)
    G.grid([V(s + .030, b), V(s + .030, e)], "frame", (-1, 0, 0), False, True)
    m = [Vector((5 - s, (x[0] + y[0]) / 2, (x[1] + y[1]) / 2 - 1.9)) for x, y in zip(a, b)]
    for i in range(0, 96, 1): G.rivet(m[i], (1, 0, 0), .0036)

    G.obj = "BayDoor_sys"
    # ripiani e montanti
    def shelf(d, s0, s1, marg=.045):
        ss = [s0 + (s1 - s0) * i / 5 for i in range(6)]
        w = [max(min(skin(q, d - .008), skin(q, d + .004)) - marg, .03) for q in ss]
        poly = [(q - s0, -y) for q, y in zip(ss, w)] + [(q - s0, y) for q, y in zip(ss[::-1], w[::-1])]
        hol = [circle((x, y), .022, 12) for x in ((s1 - s0) * .5, (s1 - s0) * .8) for y in (-.16, 0, .16) if abs(y) + .05 < w[4]]
        G.prism(at(s0, 0, d), poly, -.0022, 0, "chrom", hol)
        G.box(at(s0 + .001, 0, d), (0, -w[0], -.024), (.002, w[0], -.002), "chrom", 0)              # bordo ripiegato
        G.rivet_line(p(s0 + .0005, -w[0] + .02, d - .013), p(s0 + .0005, w[0] - .02, d - .013), -A, .03)
        for sg in (1, -1):                                                      # squadrette al guscio
            for q in (ss[1], ss[3]):
                y = skin(q, d) - .027
                G.box(at(q, sg * (y - .010), d - .012), (-.02, -.013, -.012), (.02, .013, .010), "chrom", .003)
    G.dens = .75                                                                # ripiani: lamiera liscia, meno texel
    shelf(.684, 6.655, 7.20)
    shelf(.404, 6.655, 7.26)
    shelf(.150, 6.655, 7.17, .055)
    G.dens = 1.0
    for y in (-.004,):
        G.box(at(6.668, y, .417), (-.008, -.012, -.265), (.008, .012, .265), "chrom", .002)
        for d in (.20, .34, .46, .62): G.rivet(p(6.660, y, d), -A, .004)
    for sg in (1, -1):
        G.box(at(7.19, sg * .15, .417), (-.006, -.010, -.262), (.006, .010, .262), "chrom", .002)

    face = lambda s, y, d: frame(p(s, y, d), L, U, -A)                          # frontale visto dal vano: x a sinistra dell'aereo
    def case(k, kind="blackbox", bev=.005):
        s0, s1, d0, d1, y0, y1 = DOORBOX[k]
        M = at((s0 + s1) / 2, (y0 + y1) / 2, (d0 + d1) / 2)
        h = ((s1 - s0) / 2, (y1 - y0) / 2, (d1 - d0) / 2)
        G.box(M, tuple(-q for q in h), h, kind, bev)
        return face(s0, (y0 + y1) / 2, (d0 + d1) / 2), 2 * h[1], 2 * h[2]
    def handle(M, x, y, ln, vert=False):
        a = Vector((0, 1, 0)) if vert else Vector((1, 0, 0))
        o = Vector((x, y, 0))
        G.tube([M @ (o - a * ln / 2), M @ (o - a * ln / 2 + Vector((0, 0, .018))), M @ (o - a * (ln / 2 - .006) + Vector((0, 0, .024))), M @ (o + a * (ln / 2 - .006) + Vector((0, 0, .024))),
                M @ (o + a * ln / 2 + Vector((0, 0, .018))), M @ (o + a * ln / 2)], .0042, "steel", 7)
    def frontal(M, w, h, t, kind="blackbox"):
        G.box(M, (-w / 2 + .004, -h / 2 + .004, 0), (w / 2 - .004, h / 2 - .004, t), kind, .002, ('+z', '+x', '-x', '+y', '-y'), 1.6)
        nn = M.to_3x3() @ Vector((0, 0, 1))
        for x in (-1, 0, 1):
            for y in (-1, 1): screw(G, M @ Vector((x * (w / 2 - .012), y * (h / 2 - .012), t)), nn, .0045)
        return nn
    plugs = {}
    # 12 inseguitore video
    M, w, h = case("tracker", "greybox")
    nn = frontal(M, w, h, .004, "greybox")
    handle(M, -.135, 0, .13, True); handle(M, .135, 0, .13, True)
    plate(G, M @ Matrix.Translation((0, .070, .0045)), .125, .024, [text(0, 0, .011, "VIDEO TRACKER", WH)])
    for i, x in enumerate((-.085, -.030, .030, .085)):
        plugs["t%d" % i] = connector(G, M @ Vector((x, -.062, .004)), nn, .015 if i % 2 else .012)
    for x in range(9): G.box(M @ Matrix.Translation((-.048 + .012 * x, .022, .004)), (-.0035, -.026, -.001), (.0035, .026, .0025), "black", .001, ('+z', '+x', '-x', '+y', '-y'))
    # 13 radio HF AN/ARC-120: a sinistra, il frontale arriva a s 6.56 [MIS]
    M, w, h = case("hf", "blackbox")
    nn = frontal(M, w, h, .030)
    M2 = M @ Matrix.Translation((0, 0, .030))
    handle(M2, -.100, .01, .13, True); handle(M2, .100, .01, .13, True)
    plate(G, M2 @ Matrix.Translation((0, .080, .0005)), .115, .024, [text(0, 0, .0115, "AN/ARC-120", WH)])
    for x, y, r in ((-.045, .030, .016), (.040, .032, .012), (.0, -.010, .013)):
        G.lathe(M2 @ Vector((x, y, 0)), nn, [(r * 1.2, 0), (r * 1.2, .003), (r, .004), (r * .92, .018), (r * .7, .020)], "black", 14)
    for i, x in enumerate((-.062, 0, .062)): plugs["h%d" % i] = connector(G, M2 @ Vector((x, -.066, 0)), nn, (.016, .012, .014)[i])
    s0, s1, d0, d1, y0, y1 = DOORBOX["hf"]                                       # alette di raffreddamento sul fianco e sopra
    for i in range(13): G.box(at(6.76 + .034 * i, (y0 + y1) / 2, d1), (-.002, -.10, -.001), (.002, .10, .008), "blackbox", .0015, ('+z', '+x', '-x', '+y', '-y'))
    # 17 alimentatore del FLIR a sinistra, servocomando a destra
    for k, nm, sg in (("psu", "FLIR POWER SUPPLY", 1), ("servo", "FLIR SERVO", -1)):
        M, w, h = case(k, "greybox" if sg < 0 else "blackbox")
        nn = frontal(M, w, h, .004, "greybox" if sg < 0 else "blackbox")
        plate(G, M @ Matrix.Translation((0, .066, .0045)), .150, .020, [text(0, 0, .0088, nm, WH)])
        handle(M, sg * .078, .0, .10, True)
        for i, (x, y) in enumerate(((-.060, .022), (-.012, .022), (-.060, -.045), (-.012, -.045))):
            plugs["%s%d" % (k[0], i)] = connector(G, M @ Vector((sg * x, y, .004)), nn, .013 if i % 2 else .016)
        for i in range(5): G.box(M @ Matrix.Translation((sg * .036, -.062 + .011 * i, .004)), (-.022, -.0028, -.001), (.022, .0028, .002), "black", .001, ('+z', '+x', '-x', '+y', '-y'))
    # 14 posto del videoregistratore: vassoio vuoto con le cinghiette
    s0, s1, d0, d1, y0, y1 = DOORBOX["recorder"]
    G.box(at((s0 + s1) / 2, (y0 + y1) / 2, d0), (-(s1 - s0) / 2, -.112, -.003), ((s1 - s0) / 2, .112, .004), "steel", .002)
    for y in (-1, 1): G.box(at((s0 + s1) / 2, (y0 + y1) / 2 + y * .112, d0), (-(s1 - s0) / 2, -.002, 0), ((s1 - s0) / 2, .002, .030), "steel", .001)
    for s in (6.75, 7.05):
        c = (y0 + y1) / 2
        G.ribbon(smooth([p(s, c - .108, d0 + .028), p(s, c - .07, d0 + .010), p(s + .012, c - .01, d0 + .0075), p(s - .006, c + .05, d0 + .013), p(s, c + .108, d0 + .028)], 5), A, .025, .0016, "web")
        G.box(at(s + .003, c - .02, d0 + .011), (-.017, -.016, -.003), (.017, .016, .003), "steel", .002)
    # 18 indicatore BIT
    M, w, h = case("bit", "greybox", .003)
    for i in range(4): G.lathe(M @ Vector((-.018 if i % 2 else .014, .024 - .022 * (i // 2), 0)), -A, [(.0065, 0), (.0065, .003), (.005, .004), (.0045, .008), (0, .010)], "lens" if i else "red", 10)
    plate(G, M @ Matrix.Translation((0, -.032, .0005)), .042, .018, [text(0, 0, .0095, "BIT", WH)])
    # 16 interruttori FLIR/LRD/AVT
    s0, s1, d0, d1, y0, y1 = DOORBOX["cb"]
    G.box(at((s0 + s1) / 2, 0, (d0 + d1) / 2), (-(s1 - s0) / 2 + .004, -.089, -.079), ((s1 - s0) / 2, .089, .079), "chrom", .003)
    breakers(G, face(s0, 0, (d0 + d1) / 2), .18, .16, FLIR, None, 3.0)
    # 15 inverter n. 3
    s0, s1, d0, d1, y0, y1 = DOORBOX["inverter"]
    G.lathe(p(s0, 0, (d0 + d1) / 2), A, [(.060, 0), (.095, .010), (.100, .018), (.100, .165), (.092, .180), (.04, .192)], "greybox", 28)
    G.box(at((s0 + s1) / 2, 0, d0 + .008), (-.085, -.080, .002), (.060, .080, .020), "chrom", .003)
    plate(G, face(s0 - .0005, 0, (d0 + d1) / 2 + .02), .085, .024, [text(0, 0, .0085, "INVERTER NO. 3", WH)])
    G.box(at(7.40, 0, .36), (-.012, -.115, -.012), (.012, .115, -.002), "chrom", .002)
    # ventola del vano FLIR, verso la punta a sinistra [fig. 1-12: FLIR COMPT FAN; griglia F7b]: solo il lato interno, forma STIMA
    o = p(7.48, .175, .62)
    ax = (L + A * .35).normalized()
    G.lathe(o - ax * .045, ax, [(.040, 0), (.048, .004), (.048, .055), (.053, .058), (.053, .066)], "black", 20)
    for i in range(3): G.tube([o - ax * .047 + (U * cos(i * pi / 3) + ax.cross(U) * sin(i * pi / 3)) * .040, o - ax * .047 - (U * cos(i * pi / 3) + ax.cross(U) * sin(i * pi / 3)) * .040], .0022, "steel", 5)
    # tubo dell'asta telescopica nella punta e corda elastica [D 1-47]
    G.lathe(Vector((5 - 7.36, 0, 1.95 - 1.9)), (-1, 0, 0), [(.013, 0), (.0165, .003), (.0165, .06), (.0145, .062), (.0145, .30), (.0165, .302), (.0165, .345), (.013, .347)], "steel", 14)
    for s in (7.40, 7.58):
        G.box(frame(Vector((5 - s, 0, .05)), Vector((-1, 0, 0)), L, Vector((0, 0, 1))), (-.012, -.022, -.020), (.012, .022, .020), "chrom", .003)
        top = D.t.ray_cast(Vector((5 - s, 0, .1)), Vector((0, 0, 1)))[0].z - .028
        G.box(frame(Vector((5 - s, 0, (.07 + top) / 2)), Vector((-1, 0, 0)), L, Vector((0, 0, 1))), (-.010, -.002, -(top - .07) / 2), (.010, .002, (top - .07) / 2), "chrom", 0)
    a, b = Vector((5 - 7.36, 0, .05)), p(7.21, -.10, .70)
    G.tube(smooth([a, a + Vector((.02, -.01, .01)), a.lerp(b, .5) - U * .022, b - A * .01, b], 6), .0045, "bungee", 7)
    G.lathe(b - A * .01, U, [(.010, -.004), (.010, .004)], "steel", 10)
    # borsa di tela coi piastrini per i martinetti [D 1-56]: a destra in basso, posto STIMA
    o = Vector(p(6.80, -.165, .055))
    k = len(G.f)
    ring = lambda z, a, b: [o + A * (a * (abs(cos(t)) ** .6) * (1 if cos(t) > 0 else -1)) + L * (b * (abs(sin(t)) ** .6) * (1 if sin(t) > 0 else -1) + z * .1) + U * z for t in [2 * pi * i / 20 for i in range(20)]]
    G.grid([ring(-.036, .070, .055), ring(-.026, .092, .072), ring(0, .100, .080), ring(.030, .095, .072), ring(.050, .080, .052), ring(.060, .070, .022), ring(.064, .066, .006)], "canvas", None, True, True)
    for row in (0, 6):
        q = [ring(-.036, .070, .055), ring(.064, .066, .006)][row > 0]
        G.flat(q, "canvas", U * (1 if row else -1))
    G.close(k)
    lev = [(-.036, .070, .055), (-.026, .092, .072), (0, .100, .080), (.030, .095, .072), (.050, .080, .052), (.060, .070, .022), (.0645, .066, .006)]
    for a1 in (-.045, .045):                                                    # cinghie aderenti alla tela
        half = [((z, b * (1 - min(a1 / a, 1) ** (2 / .6)) ** .3) if a1 > 0 else (z, b * (1 - min(-a1 / a, 1) ** (2 / .6)) ** .3)) for z, a, b in lev]
        path = [o + A * a1 + L * (y + z * .1 + .0015) + U * (z + .0012) for z, y in half] + [o + A * a1 + L * (-y + z * .1 - .0015) + U * (z + .0012) for z, y in half[::-1]]
        G.ribbon(smooth(path, 2), A, .022, .0016, "web")
        G.box(frame(path[4] + (U + L).normalized() * .002, A, (L - U).normalized(), (U + L).normalized()), (-.014, -.010, -.001), (.014, .010, .003), "steel", .001)
    side = [o + A * a + L * (z * .1) + U * z for z, a, b in lev]                # la terza corre sulla punta e chiude la bocca della borsa
    side = [v + A * .002 for v in side] + [o - A * a + L * (z * .1) + U * z - A * .002 for z, a, b in lev[::-1]]
    G.ribbon(smooth([v + U * .0015 for v in side], 2), L, .024, .0016, "web")
    G.box(frame(o - A * .1035 + U * .010, U, L, -A), (-.016, -.017, -.001), (.016, .017, .003), "steel", .001)

    # cavi fissi al portellone: dalla piastra dei connettori, lato cerniere, ai frontali
    s1 = 6.672
    M = face(s1, .345, .53)
    G.box(M, (-.030, -.235, -.004), (.030, .235, 0), "chrom", .001)
    G.rivet_line(M @ Vector((.024, -.22, 0)), M @ Vector((.024, .22, 0)), -A, .04)
    hub = [M @ Vector((-.004, y, -.004)) for y in (.19, .11, .03, -.06, -.14, -.21)]
    runs = [(0, "t3", .010), (0, "t2", .008), (1, "t1", .010), (1, "h2", .012), (2, "h1", .009), (3, "p3", .010), (3, "p2", .009), (4, "p1", .011), (4, "s1", .009), (5, "p0", .009), (5, "s0", .010), (2, "h0", .010)]
    for i, (j, k, r) in enumerate(runs):
        a, b = plugs[k], hub[j] + U * (.012 * (i % 3 - 1))
        far = (b - a).length
        out1 = .020 + .012 * (i % 3)
        G.tube(wavy([a, a - A * out1, a.lerp(b, .30) - A * (out1 + .012) - U * (.03 + .05 * far), a.lerp(b, .72) - A * (out1 + .004) - U * (.02 + .03 * far), b - A * .022, b + A * .004], .0012, i, 5), r, "wire", 8)
    a, b = plugs["t0"], plugs["s3"]                                              # inseguitore - servocomando, lungo il lato destro
    G.tube(wavy([a, a - A * .022, a - A * .026 - L * .06 - U * .03, p(6.664, -.312, .60), p(6.662, -.322, .46), p(6.658, -.318, .30), b - A * .028 - L * .035 + U * .02, b - A * .020, b], .0012, 41, 4), .009, "wire", 8)
    clamp(G, p(6.663, -.319, .40), U, .009, (0, -1, 0))
    G.tube(wavy([p(7.30, .088, .30), p(7.31, .13, .30), p(7.34, .15, .37), p(7.39, .12, .44), p(7.40, .07, .43)], .001, 60), .009, "wire", 8)
    return {"hub": [M @ Vector((.006, y, .002)) for y in (.165, .035, -.10)]}


# ---------------------------------------------------------------------------------------------------------------- corredo di lancio (437 = 1)
def kit(G, F):
    G.obj = "BayPara_kit"
    skin = lambda s, d: F.side(s, d, .46) - SKIN
    rnd = random.Random(4)
    # schienale dell'addetto: due montanti tubolari con le cinghie avvolte e un telo [A fig. 1-23], rivolto a coda; misure STIMA
    lean = lambda y, h: p(4.52 - .16 * h / .80, y, h)
    for y in (-.215, .215):
        G.tube([p(4.60, y, .012), lean(y, .02), lean(y, .40), lean(y, .83)], .0145, "steel", 12)
        G.lathe(p(4.52, y, .003), U, [(.034, 0), (.034, .005), (.018, .007), (.018, .022)], "steel", 14)
        for h in (.13, .20, .27, .70, .76):                                     # cinghie avvolte
            c = lean(y, h)
            t = (lean(y, h + .1) - lean(y, h)).normalized()
            w = t.cross(L).normalized()
            ring = lambda z, r: [c + t * z + (L * cos(2 * pi * i / 12) + w * sin(2 * pi * i / 12)) * (r + .0012 * sin(3 * i)) + t * .006 * cos(2 * pi * i / 12) for i in range(12)]
            k = len(G.f)
            G.grid([ring(-.022, .0148), ring(-.022, .0185), ring(.022, .0190), ring(.022, .0148)], "web", None, True, True); G.close(k)
    for h in (.06, .80): G.tube([lean(-.215, h), lean(.215, h)], .010, "steel", 10)
    back = []
    for i in range(9):                                                          # telo con la pancia
        h = .34 + .34 * i / 8
        back.append([lean(-.225 + .45 * j / 10, h) + A * (.022 + .020 * sin(pi * i / 8) * sin(pi * j / 10) * -1.0 + .0025 * sin(j * 2.1 + i)) for j in range(11)])
    G.grid(back, "canvas", A, True); G.grid([[q - A * .004 for q in r] for r in back], "canvas", -A, True)
    for r in (back[0], back[-1]):
        G.tube([q - A * .002 for q in r], .0045, "canvas", 6)
    for q in (0, -1): G.tube([r[q] - A * .002 for r in back], .0045, "canvas", 6)
    for h in (.40, .62):                                                        # due nastri dietro e davanti al telo, con fibbia
        G.ribbon([lean(-.235, h) + A * .020, lean(-.12, h) + A * .024, lean(0, h) + A * .022, lean(.12, h) + A * .024, lean(.235, h) + A * .020], U, .044, .002, "web")
        G.box(frame(lean(.05, h) + A * .026, L, U, A), (-.030, -.026, -.003), (.030, .026, .006), "steel", .002)
    # cinture: cinque, da bordo a bordo sul pavimento [A 1-50]; quella dell'addetto e' la piu' avanti; la seconda dalla soglia sta a 1 m [T]
    edge = lambda s: min(W, F.side(s, 0) - .018) - .026
    for k, r in enumerate((.50, 1.00, 1.65, 1.95, 2.35)):
        s = S - r
        e = edge(s)
        for sg in (1, -1):
            o = p(s, sg * (e - .020), .014)
            G.box(frame(o + A * .0, A, L, U), (-.014, -.020, -.002), (.014, .012, .002), "steel", .001)      # gancio all'anello
            end = .055 * (-1 if sg > 0 else 1) + rnd.uniform(-.04, .04)
            pts, m = [], 9
            for i in range(m + 1):
                t = i / m
                y = sg * (e - .035) * (1 - t) + end * t
                pts.append(p(s + .030 * sin(t * 4.1 + k + sg) * t + (.012 if sg > 0 else -.008), y, .0085 + .010 * abs(sin(t * 5.3 + k * 1.7 + sg)) * (1 if i not in (0, m) else .2) + (.006 if sg > 0 and t > .7 else 0)))
            G.ribbon(smooth(pts, 3), A, .048, .0022, "web")
            if sg > 0: G.box(frame(pts[-1] + U * .006, A, L, U), (-.031, -.030, -.004), (.031, .026, .006), "steel", .003)
            else: G.box(frame(pts[-1] + U * .003, A, L, U), (-.027, -.012, -.002), (.027, .034, .003), "steel", .002)
        y0 = rnd.uniform(-.12, .0)                                              # capo libero
        G.ribbon(smooth([p(s + .02, y0, .014), p(s + .07, y0 - .05, .012), p(s + .10, y0 - .12, .008), p(s + .08, y0 - .19, .007)], 4), lambda i: (A * 1 + L * .5), .046, .0020, "web")
    # cavo per le funi di vincolo: staffa a sinistra presso la soglia, 0.17 sotto il soffitto, poi in diagonale al centro del soffitto davanti [A fig. 1-23, LET]
    a, b = p(6.34, .345, CLEAR - .17), p(4.80, 0, CEIL - .042)
    G.box(frame(p(6.34, FLANGE, CLEAR - .17), A, U, -L), (-.035, -.030, -.001), (.035, .030, .005), "steel", .002)
    G.prism(frame(p(6.34, FLANGE, CLEAR - .17), -L, U, A), [(.004, -.022), (.045, -.008), (.050, 0), (.045, .010), (.004, .022)], -.003, .003, "steel", [circle((.038, 0), .007, 8)])
    G.box(at(4.80, 0, CEIL), (-.05, -.03, -.012), (.05, .03, -.004), "steel", .003)
    G.prism(frame(p(4.80, 0, CEIL - .012), A, -U, L), [(-.022, 0), (.022, 0), (.012, .034), (0, .040), (-.012, .034)], -.003, .003, "steel", [circle((0, .028), .006, 8)])
    t = (b - a).normalized()
    pts = [a.lerp(b, k / 10) - U * (.020 * sin(pi * k / 10)) for k in range(11)]
    G.tube(pts, .0032, "cable", 7)
    for q, sg in ((a, 1), (b, -1)):                                             # redance, manicotti, tenditore
        G.lathe(q + t * sg * .025, t * sg, [(.0050, 0), (.0062, .002), (.0062, .038), (.0045, .040)], "steel", 8)
        w = t.cross(U).normalized()
        G.tube([q + t * sg * (.012 - .014 * cos(x)) + U * .008 * sin(x) for x in [2 * pi * i / 10 for i in range(11)]], .0030, "steel", 6)
    c = a.lerp(b, .10) - U * .006
    G.lathe(c, t, [(.004, 0), (.008, .004), (.008, .018), (.0055, .024), (.0055, .066), (.008, .072), (.008, .086), (.004, .090)], "steel", 8)
    for k in (.30, .36):                                                        # due moschettoni gia' infilati, con la spoletta corta
        q = pts[0].lerp(pts[-1], k) - U * (.020 * sin(pi * k))
        G.tube([q + (t * cos(x) * .013 - U * (sin(x) * .024 + .018)) for x in [2 * pi * i / 12 for i in range(13)]], .0030, "steel", 6)
        G.ribbon(smooth([q - U * .040, q - U * .085 + L * .006, q - U * .14 - L * .004, q - U * .19 + L * .010], 4), t, .026, .0024, "webyellow")
    # pannelli laterali di vetroresina: tre per lato, 27 / 35 / 38 per cento da soglia in avanti; feritoie verticali, tacche sugli anelli e in alto, bordi nastrati
    y0 = .3775
    span = (6.535, 4.72)
    ln = span[0] - span[1]
    cuts = [span[0], span[0] - .27 * ln, span[0] - .62 * ln, span[1]]
    lo, hi = .098, .800
    for sg in (1, -1):
        for k, (a, b) in enumerate(zip(cuts, cuts[1:])):
            a, b = a - .004, b + .004
            if sg < 0 and not k: a = 6.412                                      # a destra il primo si ferma prima della maniglia interna [STIMA]
            w = a - b
            M = frame(p(a, sg * y0, 0), -A, U, -sg * L)
            nx = [q for q in ((a - (S - r)) for r in RINGS) if .04 < q < w - .04]
            bot = [(0, lo)]
            for q in sorted(nx):                                                # tacca tonda sopra l'anello
                bot += [(q + .040 * -cos(x), lo + .045 * sin(x)) for x in [pi * i / 14 for i in range(15)]]
            bot.append((w, lo))
            tops = [(w, hi)]
            for q in ((w * .72, w * .28) if k else (w * .5,)):
                tops += [(q + .045 * cos(x), hi - .035 * sin(x)) for x in [pi * i / 14 for i in range(15)]]
            tops.append((0, hi))
            n = 4 if k == 0 else 5
            slots = [rounded(w * (i + .5) / n - .012, .30, w * (i + .5) / n + .012, .62, .0115, 4) for i in range(n)]
            G.prism(M, bot + tops, 0, .0035, "ivory", slots)
            rim = [Vector((x, y, 0)) for x, y in bot + tops]                    # nastro telato a cavallo del bordo, continuo
            m = len(rim)
            row0, row1 = [], []
            for i in range(m):
                q0, q1 = (rim[i] - rim[i - 1]), (rim[(i + 1) % m] - rim[i])
                if q0.length < 1e-6: q0 = rim[i - 1] - rim[i - 2]
                if q1.length < 1e-6: q1 = rim[(i + 2) % m] - rim[i]
                nv = (q0.normalized() + q1.normalized()).normalized()
                nv = Vector((-nv.y, nv.x, 0))
                nv *= .020 / max(nv.dot(Vector((-q1.normalized().y, q1.normalized().x, 0))), .6)
                row0.append(M @ (rim[i] - nv * .04 + Vector((0, 0, .0042)))); row1.append(M @ (rim[i] + nv * (1 + rnd.uniform(-.06, .06)) + Vector((0, 0, .0041))))
            G.grid([row0, row1], "tape", -sg * L, False, True)
            for i in range(n + 1):
                for d in (.20, .72):
                    x = min(max(w * i / n, .035), w - .035)
                    if all(abs(x - q) > .05 for q in nx) or d > .3:
                        screw(G, M @ Vector((x, d if not any(abs(x - q) < .055 for q in (w * .72, w * .28, w * .5)) or d < .5 else .70, .0035)), -sg * L, .0055)
    # pannello segnali: sinistra, in alto, primo pannello dalla soglia: verde DROP/JUMP, ambra READY, premi-per-provare
    M = frame(p(6.255, .374, .725), -A, U, -L)
    G.box(M, (-.075, -.055, 0), (.075, .055, .035), "blackbox", .004, front=("+z", "panel", 2.5))
    n = -L
    G.label(M @ Vector((0, 0, .035)), -A, U, .15, .11, [("frame", .070, .050, .0010, WH), text(-.035, .040, .0085, "READY", WH), text(.035, .040, .0085, "DROP/JUMP", WH), text(0, -.043, .0062, "PRESS TO TEST", WH)])
    for x, kind in ((-.035, "amberlens"), (.035, "greenlens")):
        c = M @ Vector((x, -.002, .035))
        G.lathe(c, n, [(.021, 0), (.021, .006), (.0175, .008), (.0175, .012)], "steel", 18)
        G.lathe(c + n * .010, n, [(.0165, 0), (.0165, .008), (.012, .013), (.005, .0155), (0, .016)], kind, 18)
    c = connector(G, M @ Vector((.045, .055, .012)), U, .010, .026)
    G.tube(smooth([c, c + U * .03, p(6.205, .371, .86), p(6.200, .372, .905), p(6.19, .372, .925)], 5), .0065, "wire", 8)          # sale nel fascio longitudinale
    # interfono accanto al pannello segnali: scatola col volume; cuffia nera appesa [T; F5]
    M = frame(p(6.405, .374, .600), -A, U, -L)
    G.box(M, (-.042, -.060, 0), (.042, .060, .040), "blackbox", .004, front=("+z", "panel", 2.5))
    G.label(M @ Vector((0, 0, .040)), -A, U, .084, .12, [("frame", .037, .055, .0010, WH), text(0, .046, .0085, "ICS", WH), text(0, .000, .0065, "VOL", WH), text(0, -.0145, .0055, "HEADSET", WH)])
    G.lathe(M @ Vector((0, .023, .040)), n, [(.014, 0), (.014, .003), (.0115, .004), (.0105, .017), (.008, .019)], "black", 14)
    jack = M @ Vector((0, -.034, .040))
    G.lathe(jack, n, [(.008, 0), (.008, .004), (.0055, .005), (.0055, .030), (.004, .034)], "steel", 10)
    hook = p(6.255, .352, .60)
    G.tube([p(6.255, .374, .60), hook, hook + U * .012], .003, "steel", 6)
    c = hook - U * .085                                                         # cuffia: archetto e due padiglioni
    arc = [c + A * (.072 * cos(x)) + U * (.082 * sin(x)) for x in [pi * i / 14 for i in range(15)]]
    G.ribbon(arc, L, .022, .005, "rubber")
    for sg in (1, -1):
        o = c + A * (sg * .070) - U * .012
        G.lathe(o + A * (sg * .012), A * -sg, [(.0, -.010), (.024, -.008), (.034, .0), (.036, .010), (.033, .022), (.030, .034), (.018, .036)], "rubber", 18)
    G.tube(smooth([c + A * .085 - U * .02, c + A * .075 - U * .06 - L * .02, c + A * .02 - U * .08 - L * .03], 5), .0022, "steel", 6)        # braccio del microfono
    G.box(frame(c + A * .01 - U * .083 - L * .031, A, L, U), (-.012, -.007, -.006), (.012, .007, .006), "rubber", .003)
    G.tube(smooth([jack + n * .032, jack + n * .055 - U * .02, p(6.40, .325, .42), p(6.36, .335, .36), p(6.31, .330, .39), p(6.24, .338, .43), c - A * .080 - U * .045], 6), .0042, "rubber", 7)
    # sirena: angolo posteriore sinistro, in alto; forma STIMA
    M = frame(p(6.50, .383, .905), A, U, -L)
    G.box(M, (-.030, -.030, 0), (.030, .030, .022), "grey", .003)
    o = M @ Vector((0, 0, .022))
    G.lathe(o, -L, [(.026, 0), (.026, .020), (.012, .023), (.012, .034), (.018, .044), (.030, .054), (.045, .060), (.047, .062), (.044, .0625), (.028, .055), (.010, .046), (0, .045)], "grey", 22)
    # cavi del FLIR riposti: fascio legato a sinistra sopra i pannelli, connettori coperti [T, controllo 8]; posto STIMA
    for k, (dy, dd, r) in enumerate(((0, 0, .011), (.020, .012, .009), (.004, .024, .008))):
        e = 5.62 + .12 * k
        pts = [p(6.545, .335, (.90, .62, .30)[k] + .06), p(6.50, .350 - dy * .3, .872 + dd * .8)] + [p(s, .352 - dy, .867 + dd + .008 * sin(s * 9 + k) - .010 * (i % 2)) for i, s in enumerate((6.36, 6.20, 6.02, 5.86, 5.74))] + [p(e, .350 - dy, .862 + dd)]
        G.tube(wavy(pts, .0015, 70 + k), r, "wire", 9)
        G.lathe(p(e, .350 - dy, .862 + dd), -A, [(r * 1.2, -.004), (r * 1.45, 0), (r * 1.45, .042), (r * 1.1, .048)], "redcap", 12)
    for s in (6.30, 6.10, 5.90, 5.76):
        c = p(s, .347, .878)
        ring = lambda z, r: [c + A * z + (L * .024 * cos(2 * pi * i / 12) + U * .030 * sin(2 * pi * i / 12)) * r for i in range(12)]
        k = len(G.f)
        G.grid([ring(-.011, .9), ring(-.011, 1.0), ring(.011, 1.0), ring(.011, .9)], "web", None, True, True); G.close(k)
        G.box(at(s, .374, .878), (-.011, -.010, -.004), (.011, .012, .004), "web", .001)
    # nastro sui bordi della porta e del pavimento [T, controllo 7]
    q = [(y, d) for y, d in mouth()]
    for i in range(len(q)):
        a, b = q[i], q[(i + 1) % len(q)]
        m = max(int(hypot(b[0] - a[0], b[1] - a[1]) / .16), 1)
        for j in range(m):
            f = lambda t: Vector((5 - S, a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t + H0 - 1.9))
            u, v = f(j / m), f((j + 1) / m)
            c = Vector((5 - S, 0, H0 + .47 - 1.9))
            out = lambda k: Vector((0, k.y - 0, k.z - c.z)).normalized()
            if abs(a[0]) > .379 and abs(b[0]) > .379: ou = ov = Vector((0, 1 if a[0] > 0 else -1, 0))
            elif abs(a[1] - b[1]) < 1e-6: ou = ov = Vector((0, 0, 1 if a[1] > .5 else -1))
            else:
                cc = Vector((0, (W - .075) * (1 if a[0] > 0 else -1), (CLEAR - .075 if a[1] > .5 else .075) + H0 - 1.9))
                ou, ov = Vector((0, u.y - cc.y, u.z - cc.z)).normalized(), Vector((0, v.y - cc.y, v.z - cc.z)).normalized()
            x = Vector((.0014, 0, 0))                                           # faccia della cornice, poi il labbro
            G.flat([u + x, v + x, v + x + ov * .024, u + x + ou * .024], "tape", (-1, 0, 0))
            G.flat([u + x - ou * .0010, v + x - ov * .0010, v + Vector((.040, 0, 0)) - ov * .0012, u + Vector((.040, 0, 0)) - ou * .0012], "tape", -(ou + ov))
    for s in (4.86, 5.74, 6.572):                                               # giunti del pavimento
        for a, b in ((-.33, -.23), (-.15, .15), (.23, .33)):
            G.box(at(s, (a + b) / 2, 0), (-.024, (a - b) / 2, .0002), (.024, (b - a) / 2, .0012), "tape", .0005, ('+z', '+x', '-x', '+y', '-y'))


# ---------------------------------------------------------------------------------------------------------------- cerniere e anse dei cavi
AXIS = Vector((5 - S, .487, 0))


def swing(q, deg):
    """punto del portellone ruotato attorno alla cerniera (0 chiuso, 90 aperto)"""
    r = Matrix.Rotation(-radians(deg), 3, 'Z')
    d = Vector(q) - AXIS
    d2 = r @ Vector((d.x, d.y, 0))
    return Vector((AXIS.x + d2.x, AXIS.y + d2.y, q.z))


def rope(a, ta, b, tb, ln, n, start=None, r=.012):
    """cavo di lunghezza data fra due uscite dirette, con peso e rigidezza: posizioni di n + 1 nodi"""
    h = ln / n
    if start is None:
        x = [a.lerp(b, i / n) - Vector((0, 0, .10 * sin(pi * i / n))) - ta * -.02 for i in range(n + 1)]
    else:
        x = [v.copy() for v in start]
    fix = {0: a, 1: a + ta * h, n: b, n - 1: b + tb * h}
    for it in range(1500):
        k = 1 - it / 1500
        y = [v + Vector((0, 0, -.0012 * k)) for v in x]
        for i in range(2, n - 1):                                               # rigidezza
            m = (x[i - 2] * -1 + x[i - 1] * 4 + x[min(i + 1, n)] * 4 - x[min(i + 2, n)]) / 6
            y[i] = y[i].lerp(m, .35)
        for i in range(2, n - 1):                                               # non tocca il bordo della bocca ne' la cornice del portellone
            if y[i].x > 5 - S - .004 and y[i].y > W - r - .008: y[i].y = W - r - .008
        for i, v in fix.items(): y[i] = v.copy()
        for _ in range(12):
            for i in range(n):
                d = y[i + 1] - y[i]
                e = d * (.5 * (1 - h / max(d.length, 1e-9)))
                if i not in fix: y[i] += e
                if i + 1 not in fix: y[i + 1] -= e
            for i, v in fix.items(): y[i] = v.copy()
        x = y
    return x


LOOPS = [("a", .0125, .50), ("b", .0105, .49), ("c", .0115, .50)]                # nome, raggio, lunghezza [STIMA]
KEYS = [0, 10, 20, 30, 40, 50, 60, 70, 80, 90]


def loops(X, G, ends):
    """anse: una fila di segmenti rigidi, tagliati dalla curva a portello aperto (la posa che si vede), con le pose intermedie calcolate dal filo appeso.
    Ritorna {nome: [(matrice per ogni chiave)]}"""
    n = 14
    poses = {}
    for (nm, r, ln), hub in zip(LOOPS, ends):
        d = (hub.z + 1.9 - floor(5 - hub.x)) + .035
        a = p(6.505, .352, min(d, .88))
        ta = A * .8 - L * .6
        ta.normalize()
        solve = {}
        x = None
        for deg in KEYS[::-1]:
            b = swing(hub, deg)
            tb = Matrix.Rotation(-radians(deg), 3, 'Z') @ Vector((1, 0, 0))
            x = rope(a, ta, b, tb, ln, n, x, r)
            solve[deg] = x
        G.obj = "Bay_sys"                                                       # staffa e connettore fissi sulla cornice
        G.box(frame(a - A * .012, A, L, U), (-.004, -.022, -.030), (.004, .034, .030), "chrom", .002)
        G.box(frame(a - A * .012, A, L, U), (.0, .028, -.022), (.060, .034, .022), "chrom", .001)
        connector(G, a - ta * .020, ta, r * 1.36, .026, sides=20)               # in asse col cavo, che esce dalla coda
        base = solve[90]
        fine = smooth(base, 5)
        seam = None
        for k in range(n):
            G.obj = "BayLoop_%s_%02d" % (nm, k)
            seg = fine[k * 5:(k + 1) * 5 + 1]
            t0, t1 = (seg[1] - seg[0]).normalized(), (seg[-1] - seg[-2]).normalized()
            o = base[k]
            pts = ([seg[0] - t0 * .004] if k else []) + seg + ([seg[-1] + t1 * .004] if k < n - 1 else [])
            G.tube(pts, r, "wire", 14, u0=seam)
            seam = G.seam
            ms = []
            q0 = (base[k + 1] - base[k]).normalized()
            for deg in KEYS:
                u = (solve[deg][k + 1] - solve[deg][k]).normalized()
                ms.append((solve[deg][k], q0.rotation_difference(u)))
            poses[G.obj] = (o, ms)
        gap = max(abs((solve[g][i + 1] - solve[g][i]).length - ln / n) for g in KEYS for i in range(n))
        print("ANSA %s: errore massimo di lunghezza dei segmenti %.4f m" % (nm, gap))
    return poses


def hinges():
    """le due cerniere agli angoli alto e basso [F3, F7]: i pezzi di cargo.py salgono e scendono, l'asse e l'animazione non cambiano; mezza cerniera resta sulla cornice"""
    o = bpy.data.objects["CargoDoor_pins"]
    if "Bay_hinge" in bpy.data.objects: return
    hull = Hull("Fuselage")
    me = o.data
    M, inv = o.matrix_world, o.matrix_world.inverted()
    side = lambda h: hull.side(6.60, h - floor(6.60))
    ref = {h: side(h) for h in (1.50, 1.95, 1.42, 2.17)}
    for v in me.vertices:
        w = M @ v.co
        h = w.z + 1.9
        a, b = (1.50, 1.42) if h < 1.72 else (1.95, 2.17)
        k = min(max((.487 - w.y) / .03, 0), 1)                                   # il perno sta sull'asse, la piastra segue il fianco
        w.z += b - a
        w.y += (ref[b] - ref[a]) * k
        v.co = inv @ w
    half = o.copy(); half.data = o.data.copy(); half.name = half.data.name = "Bay_hinge"
    half.animation_data_clear()
    bpy.context.scene.collection.objects.link(half)
    half.parent, half.matrix_world = None, M.copy()
    bm = bmesh.new(); bm.from_mesh(half.data)                                    # specchio davanti al taglio, solo le piastre
    seen, isl = set(), []
    for f in bm.faces:
        if f in seen: continue
        todo, cur = [f], []
        seen.add(f)
        while todo:
            q = todo.pop(); cur.append(q)
            for e in q.edges:
                for g in e.link_faces:
                    if g not in seen: seen.add(g); todo.append(g)
        isl.append(cur)
    for cur in isl:
        vs = {v for f in cur for v in f.verts}
        s = [5 - (M @ v.co).x for v in vs]
        if max(s) - S < .03: bmesh.ops.delete(bm, geom=list(vs), context='VERTS')
    for v in bm.verts:
        w = M @ v.co
        w.x = 2 * (5 - S) - w.x
        v.co = inv @ w
    bmesh.ops.reverse_faces(bm, faces=bm.faces)
    bm.to_mesh(half.data); bm.free()


# ---------------------------------------------------------------------------------------------------------------- montaggio
def material(name, stem):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out, b, t = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled"), nt.nodes.new("ShaderNodeTexImage")
    b.location, t.location, out.location = (300, 0), (0, 0), (600, 0)
    t.image = bpy.data.images.get(stem + "_diff")
    nt.links.new(b.outputs[0], out.inputs[0]); nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = .6
    return m


def clean():
    """toglie un montaggio precedente: lo script di aggiunta si puo' rilanciare"""
    for o in [o for o in bpy.data.objects if o.name.startswith(NEAR) or o.name in ("BayPara_on", "BayLoop_off")]:
        if o.name != "Bay_hinge": bpy.data.objects.remove(o)
    for name in [q.name for q in bpy.data.objects if q.name.startswith("CONN_SIT") or q.name.startswith("SIT_POINT") or q.name.startswith("CARGO_VOLUME")]:
        bpy.data.objects.remove(bpy.data.objects[name])


def build(X):
    """ritorna la zuppa di facce, le UV e gli oggetti: li usa cargo_paint.py"""
    clean()
    bpy.context.scene.frame_set(100)
    hinges()
    F, D = Hull("Fuselage"), Hull("CargoDoor")
    G = Soup()
    structure(G, F)
    systems(G, F)
    ends = door(G, D)
    poses = loops(X, G, ends["hub"])
    kit(G, F)
    kits = {f[6] for f in G.f if f[6].startswith("BayPara")}
    rest = {f[6] for f in G.f} - kits
    uvs = {**G.pack(rest), **G.pack(kits, .0016)}
    mats = {False: material("OV10_Cargo", "ov10d_cargo"), True: material("OV10_CargoKit", "ov10d_cargokit")}
    made = G.objects(uvs, lambda n: mats[n in kits])
    ax = bpy.data.objects["CargoDoor_ax"]
    for n in ("BayDoor_in", "BayDoor_sys"):
        made[n].parent = ax
        made[n].matrix_parent_inverse = ax.matrix_world.inverted()
    e = bpy.data.objects.new("BayLoop_off", None)                                # 437 sul padre, 86 sui segmenti: il plugin accetta un argomento per oggetto
    bpy.context.scene.collection.objects.link(e)
    for n, (o, ms) in poses.items():
        ob = made[n]
        ob.data.transform(Matrix.Translation(-o))
        ob.parent = e
        ob.rotation_mode = 'QUATERNION'
        last = None
        for deg, (q, r) in zip(KEYS, ms):
            a = .08 + .84 * deg / 90
            if last is not None and r.dot(last) < 0: r = -r
            last = r
            ob.location, ob.rotation_quaternion = q, r
            for fr in ([100] if deg == 0 else []) + [100 + 100 * a] + ([200] if deg == 90 else []):
                ob.keyframe_insert("location", frame=round(fr, 2)); ob.keyframe_insert("rotation_quaternion", frame=round(fr, 2))
        ob.animation_data.action.name = f"{ARG}_{n}"
        for fc in ob.animation_data.action.fcurves:
            for k in fc.keyframe_points: k.interpolation = 'LINEAR'
    e = bpy.data.objects.new("BayPara_on", None)
    bpy.context.scene.collection.objects.link(e)
    for n in kits:
        made[n].parent = e
        made[n].hide_render = True                                               # nel .blend il portellone c'e': il corredo si vede solo con 437 = 1
    for n in FAR: bpy.data.objects[n].hide_render = True
    seats()
    bpy.context.view_layer.update()
    tri = {n: sum(len(q.vertices) - 2 for q in o.data.polygons) for n, o in made.items()}
    tot = lambda t: sum(v for k, v in tri.items() if k.startswith(t))
    print("VANO triangoli: struttura e impianti %d, portellone %d, anse %d, corredo %d; chiodi dipinti %d, scritte %d" %
          (tot("Bay_"), tot("BayDoor_"), tot("BayLoop_"), tot("BayPara_"), len(G.rivets), len(G.labels)))
    return G, uvs, made


def far_colours(G, uvs):
    """il vano semplice prende tinta e luce dal nuovo atlante, un punto per materia: nessuna livrea ci passa sopra e da lontano il colore non salta"""
    def spot(name, kind):
        best = max((k for k in uvs if G.f[k][2] == kind and G.f[k][6] == name), key=lambda k: abs(sum(uvs[k][i - 1][0] * uvs[k][i][1] - uvs[k][i][0] * uvs[k][i - 1][1] for i in range(len(uvs[k])))))
        q = uvs[best]
        return sum(u for u, _ in q) / len(q), sum(v for _, v in q) / len(q)
    for n, (src, kind) in {"CargoBay": ("Bay_struct", "chrom"), "CargoRails": ("Bay_struct", "floor"), "CargoDoor_in": ("BayDoor_in", "amber"), "CargoDoor_racks": ("BayDoor_sys", "blackbox")}.items():
        me, c = bpy.data.objects[n].data, spot(src, kind)
        low = spot("Bay_struct", "floor")
        me.materials.clear(); me.materials.append(bpy.data.materials["OV10_Cargo"])
        for q in me.polygons:
            deck = n == "CargoBay" and all(me.vertices[i].co.z + 1.9 < H0 + .012 for i in q.vertices)
            for l in q.loop_indices: me.uv_layers["UVMap"].data[l].uv = low if deck else c


def install(X, folder, size=4096, kit_size=2048, bake=2048, samples=96):
    """geometria, luce cotta a portello aperto (corredo a parte), pittura, materiali"""
    import numpy as np
    import cargo_paint as cp
    G, uvs, made = build(X)
    kits = [o for n, o in made.items() if n.startswith("BayPara")]
    rest = [o for n, o in made.items() if not n.startswith("BayPara")]
    keep = {n: bpy.data.objects[n].data.copy() for n in OPENED}                  # il taglio davanti serve alla luce, poi la mesh torna intera
    bpy.context.scene.frame_set(200)
    dress(0)
    glass = [o for o in bpy.data.objects if o.type == 'MESH' and (o.name in FAR or o.name.startswith("PropBlur") or any(m and "Glass" in m.name for m in o.data.materials))]
    ax = bpy.data.objects["CargoDoor_ax"]
    def up(a, n):
        a = np.repeat(np.repeat(a, n, 0), n, 1)
        for _ in range(n):
            a = (a * 2 + np.roll(a, 1, 0) + np.roll(a, -1, 0) + np.roll(a, 1, 1) + np.roll(a, -1, 1)) / 6
        return a
    a = up(cp.bake(rest, bake, glass + kits, samples), size // bake) ** .75        # 0.75: in ombra DCS toglie gia' la sua parte [STIMA]
    b = cp.bake(kits, kit_size, glass + [o for o in ax.children_recursive] + [o for o in rest if o.name.startswith(("BayLoop", "BayDoor"))], samples) ** .75
    for n, me in keep.items():
        old = bpy.data.objects[n].data
        bpy.data.objects[n].data = me
        name = old.name; bpy.data.meshes.remove(old); me.name = name
    for o in kits + [bpy.data.objects[n] for n in FAR]: o.hide_render = True
    main = {k: q for k, q in uvs.items() if not G.f[k][6].startswith("BayPara")}
    extra = {k: q for k, q in uvs.items() if G.f[k][6].startswith("BayPara")}
    rv, lb = G.rivets, G.labels
    for uv, stem, n, ao, is_kit in ((main, "ov10d_cargo", size, a, False), (extra, "ov10d_cargokit", kit_size, b, True)):
        G.rivets, G.labels = [r for r in rv if r[-1].startswith("BayPara") == is_kit], [q for q in lb if q[-1].startswith("BayPara") == is_kit]
        cp.paint(G, uv, stem, n, folder, ao)
    G.rivets, G.labels = rv, lb
    material("OV10_Cargo", "ov10d_cargo"); material("OV10_CargoKit", "ov10d_cargokit")
    far_colours(G, main)
    bpy.context.scene.frame_set(200)


# ---------------------------------------------------------------------------------------------------------------- posti per la truppa
SEATS = [(5.95, .19), (5.95, -.19), (5.35, .19), (5.35, -.19), (4.85, .19), (4.85, -.19)]                    # s, y di sei uomini seduti sul pavimento; i tre del lancio sono i primi [STIMA]


def seats():
    """connettori come nel CH-47F (letti dal suo EDM): SIT_POINT_<fila>_<n> sul pavimento, X locale = dove guarda l'uomo, Y locale = su;
    CARGO_VOLUME = scatola: centro nel mezzo del volume, assi lunghi quanto i lati. Qui tutti guardano a coda [T]. DA PROVARE IN DCS"""
    fix = Matrix.Rotation(radians(-90), 4, 'X')                                  # il plugin aggiunge 90 gradi su X ai connettori
    def put(name, o, x, y, z):
        e = bpy.data.objects.new(name, None)
        e.empty_display_size = .15
        bpy.context.scene.collection.objects.link(e)
        e.matrix_world = frame(o, x, y, z) @ fix
        e["connector"] = 1
    for i, (s, y) in enumerate(SEATS):
        put("SIT_POINT_0_%d" % i, p(s, y, .004), A, U, A.cross(U))
    s0, s1 = 4.05, 6.60
    o = p((s0 + s1) / 2, 0, CLEAR / 2)
    e = bpy.data.objects.new("CARGO_VOLUME", None)
    bpy.context.scene.collection.objects.link(e)
    m = frame(o, -A, U, (-A).cross(U)) @ Matrix.Diagonal((s1 - s0, CLEAR, 2 * W, 1))
    e.matrix_world = m @ fix
    e["connector"] = 1


# ---------------------------------------------------------------------------------------------------------------- livelli di dettaglio
def cut(name, *regions):
    """toglie da una mesh le zone date: ogni zona e' un elenco di piani (punto, normale verso la parte che resta). Le UV si interpolano sul taglio"""
    o = bpy.data.objects.get(name)
    if o is None: return
    M = o.matrix_world
    inv, R = M.inverted(), M.to_3x3().transposed()
    bm = bmesh.new(); bm.from_mesh(o.data)
    n0 = len(bm.faces)
    for region in regions:
        pl = [(inv @ Vector(q), (R @ Vector(n)).normalized()) for q, n in region]
        inside = lambda c: all((c - q).dot(n) < 1e-6 for q, n in pl)
        for q, n in pl:
            fs = [f for f in bm.faces if all(min((v.co - a).dot(b) for v in f.verts) < -1e-6 for a, b in pl)]       # solo le facce che toccano la zona
            geom = list({x for f in fs for x in [f, *f.edges, *f.verts]})
            if geom: bmesh.ops.bisect_plane(bm, geom=geom, plane_co=q, plane_no=n, dist=1e-5)
        dead = [f for f in bm.faces if inside(f.calc_center_median())]
        bmesh.ops.delete(bm, geom=dead, context='FACES')
    print("TAGLIO %s: facce %d -> %d" % (name, n0, len(bm.faces)))
    bm.to_mesh(o.data); bm.free()


def zone(s0, s1, y0, y1, h0, h1):
    """scatola (s, y, h) come elenco di piani"""
    return [((5 - s0, 0, 0), (1, 0, 0)), ((5 - s1, 0, 0), (-1, 0, 0)), ((0, y0, 0), (0, -1, 0)), ((0, y1, 0), (0, 1, 0)), ((0, 0, h0 - 1.9), (0, 0, -1)), ((0, 0, h1 - 1.9), (0, 0, 1))]


OPENED = ("Fuselage", "CargoDoor", "CanopyFrame_aft", "CanopyFrame_sill_L", "CanopyFrame_sill_R", "CockpitInterior", "Sponson_L", "Sponson_R")


def dress(level):
    if level:
        for o in [o for o in bpy.data.objects if o.name.startswith(NEAR) and (o.name != "Bay_hinge" or level > 1)]: bpy.data.objects.remove(o)
        for n in FAR: bpy.data.objects[n].hide_render = False
        return
    for n in ROUND: bpy.data.objects[n].data = rounder(bpy.data.objects[n])
    # il vano si apre sull'abitacolo dietro lo schienale dell'osservatore: via dorso, parete della vasca, basso della paratia, risvolti dei longheroni
    y = .3835
    cut("Fuselage", zone(3.9985, 4.50, -y, y, 1.80, 2.30))
    cut("CanopyFrame_aft", zone(3.95, HEAD_S + .012, -y, y, 1.50, HEAD_H + .02), zone(HEAD_S + .005, 4.70, -y, y, 1.50, floor(4.5) + CEIL + .012))
    for sg in "LR": cut("CanopyFrame_sill_" + sg, zone(3.99, 4.70, -y - .001, y + .001, 1.50, 2.30))
    cut("CockpitInterior", zone(3.9985, 4.02, -.42, .42, 1.10, 2.10))
    for sg in (1, -1):                                                           # radici degli sponson: via sopra il pavimento e dentro il rivestimento
        cut("Sponson_" + "RL"[sg > 0], [((0, 0, floor(5.0) - .004 - 1.9), (-SLOPE, 0, -1)), ((0, sg * .459, 0), (0, sg, 0)), ((0, sg * .441, floor(5.0) + .05 - 1.9), (-.0335, sg, -.22))])


def strip(level):
    if level: return
    for n in FAR:
        o = bpy.data.objects.get(n)
        if o: bpy.data.objects.remove(o)
