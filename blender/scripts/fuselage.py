"""
Fusoliera dell'OV-10D da vicino: coda col ponte fisso, gobba dorsale, carenature alla radice dell'ala, sponson con le asole delle M60C, bossoli, sportelli.
Chiamato da build_exterior.py (X) e da cargo.py. Quote P(s, y, h).

Fonti (rilievi F01-F15 della revisione del 29/12/2026):
  - 155494, museo Flying Leathernecks, net-maquettes.com: foto NM nn = North-American-OV-10D-Bronco-000nn.jpg. Catalogato D+, cellula del D; guardate e basta, nessuna copia nel progetto;
  - "ALQ-144 IRCM.jpg" (OV-10D, 1983) su Wikimedia Commons: gobba dorsale, flangia, attacco del filo HF, bocchettone idraulico;
  - NATOPS OV-10D fig. 1-1 (p014), 1-6 (p021: pianta 54.5 px/m, fronte 55.7), 1-23 (p064); TACMAN 1992 fig. 1-6 (piloni) e 4-10 (M60C).
STIME: tutto cio' che viene da una foto (errore tipico 2-4 cm) e non da una figura; raggi dei raccordi, spessori, viti.
"""
from math import sin, cos, pi, sqrt, copysign, atan2
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import bpy, bmesh

# ------------------------------------------------------------------ coda
S0, POLE, POLE_H = 6.62, 7.90, 1.93                  # soglia del portellone, punta e sua quota
DECK, DECK_GAP, DECK_END = 2.42, .0035, 7.12         # taglio sopra il portellone, fessura (3.5 mm: a 5 da dentro si vedeva il cielo), fine del ponte [fig. 1-6: 7.12-7.15]
MOUTH = (2.458, 1.175, .485, 20.0, 6.0)              # sezione alla soglia: fianchi dritti fino al ponte, spigolo alto di circa 3 cm, bassi di 15-18 cm [NM 66, 68]; ponte a filo del bordo d'uscita dell'ala (h 2.45)
# profili della coda (s, valore, peso), lisciati con un polinomio nella radice della distanza dalla punta: tonda e senza increspature, come nose_tip()
TAIL_W = ((6.62, .485, 9), (6.80, .477, 1), (7.00, .452, 1), (7.12, .430, 1), (7.40, .355, 2), (7.60, .285, 2), (7.75, .205, 1), (7.84, .135, 1), (7.88, .075, 1))
TAIL_T = ((6.62, 2.458, 9), (7.12, 2.42, 9), (7.40, 2.36, 2), (7.60, 2.28, 2), (7.75, 2.19, 1), (7.84, 2.10, 1), (7.88, 2.02, 1))
TAIL_B = ((6.62, 1.175, 9), (6.80, 1.212, 2), (7.00, 1.262, 2), (7.40, 1.40, 2), (7.60, 1.53, 2), (7.75, 1.66, 1), (7.84, 1.76, 1), (7.88, 1.84, 1))
TAIL_S = (6.66, 6.70, 6.75, 6.80, 6.85, 6.90, 6.95, 7.00, 7.04, 7.07, 7.09, 7.105, 7.1145, 7.13, 7.18, 7.24, 7.31, 7.38, 7.45, 7.52, 7.585, 7.645, 7.70, 7.75, 7.79, 7.825, 7.85, 7.87, 7.885, 7.894, 7.899)


def tail_rows():
    """stazioni dietro la soglia: (s, alto, basso, semilarghezza, esponente sopra, sotto). Fino a s 7.12 l'esponente di sopra e' quello che da' al ponte (il taglio a h 2.42)
    il bordo ellittico della pianta di fig. 1-6: da solo scende da 15 a 3, cioe' lo spigolo si apre andando verso la punta come nelle foto"""
    import numpy as np
    def fit(pts, z):
        q, w = np.array([sqrt(POLE - p[0]) for p in pts]), np.array([p[2] for p in pts], float)
        A = np.stack([q ** (k + 1) for k in range(4)], 1)
        c = np.linalg.lstsq(A * w[:, None], (np.array([p[1] for p in pts]) - z) * w, rcond=None)[0]
        return lambda r: z + float(sum(a * r ** (k + 1) for k, a in enumerate(c)))
    fw, ft, fb = fit(TAIL_W, 0.0), fit(TAIL_T, POLE_H), fit(TAIL_B, POLE_H)
    edge = MOUTH[2] * (1 - ((DECK - (MOUTH[0] + MOUTH[1]) / 2) / ((MOUTH[0] - MOUTH[1]) / 2)) ** MOUTH[3]) ** (1 / MOUTH[3])
    out = []
    for s in TAIL_S:
        q = sqrt(POLE - s)
        w, t, b = fw(q), ft(q), fb(q)
        u = q / sqrt(POLE - DECK_END)
        e = 2.0 + .95 * min(u, 1.0) ** 1.2
        if s < DECK_END - .005:
            y = edge * sqrt(1 - ((s - S0) / (DECK_END - S0)) ** 2)
            r, lo, hi = (DECK - (t + b) / 2) / ((t - b) / 2), 2.0, 40.0
            for _ in range(50):
                m = (lo + hi) / 2
                lo, hi = (m, hi) if r ** m + (y / w) ** m > 1 else (lo, m)
            e = max(lo, e)
        k = q / sqrt(POLE - S0)
        out.append((s, t, b, w, e, 2.0 + (MOUTH[4] - 2.0) * k ** 1.7))
    return out


def rim(bm, at):
    """giro dei vertici sul piano h = at, in ordine"""
    es = [e for e in bm.edges if all(abs(v.co.z + 1.9 - at) < 1e-5 for v in e.verts)]
    near = {}
    for e in es:
        for a, b in (e.verts, reversed(e.verts)): near.setdefault(a, []).append(b)
    a = min((v for v in near if len(near[v]) == 1), key=lambda v: v.co.y)        # estremo destro, alla soglia
    out, was = [a], None
    while True:
        nxt = [v for v in near[out[-1]] if v is not was]
        if not nxt: return out
        was = out[-1]
        out.append(nxt[0])


def slice_top(o, at, below):
    """taglia il guscio col piano h = at, tiene la parte bassa (below) o alta e chiude il taglio con una faccia piana"""
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-6, plane_co=(0, 0, at - 1.9), plane_no=(0, 0, 1), clear_outer=below, clear_inner=not below)
    near = [v for v in bm.verts if abs(v.co.z + 1.9 - at) < 1e-5]
    bmesh.ops.remove_doubles(bm, verts=near, dist=.004)
    # orlo infittito sull'ellisse vera: coi soli incroci fra piano e facce si contavano i lati
    a, b = DECK_END - S0, max(abs(v.co.y) for v in rim(bm, at))
    ang = lambda v: atan2(v.co.y / b, max(5.0 - v.co.x - S0, 0) / a)
    old = rim(bm, at)
    for e in [next(e for e in p.link_edges if q in e.verts) for p, q in zip(old, old[1:])]:
        n = int(e.calc_length() / .025)
        if n:
            for v in bmesh.ops.subdivide_edges(bm, edges=[e], cuts=n)["geom_inner"]:
                if isinstance(v, bmesh.types.BMVert): v.co.z = at - 1.9
    for v in rim(bm, at)[1:-1]:
        t = ang(v)
        v.co.x, v.co.y = 5.0 - S0 - a * cos(t), b * sin(t)
    ring = rim(bm, at)
    f = bm.faces.new(ring)
    f.normal_update()
    if (f.normal.z > 0) != below: f.normal_flip()
    f.smooth = True
    bmesh.ops.triangulate(bm, faces=[q for q in bm.faces if len(q.verts) > 4])
    bm.to_mesh(o.data); bm.free()
    o.data.set_sharp_from_angle(angle=.70)
    return len(ring)


def tail(X, rows, fore, material):
    """portellone (oggetto CargoDoor) tagliato in piano sotto il ponte, e ponte fisso saldato alla fusoliera. rows, fore = le due meta' di cargo.split"""
    import surfaces
    door = X.loft("CargoDoor", rows, material=material, sub=1, caps=(False, True))
    n = slice_top(door, DECK, True)
    deck = X.loft("deck", [fore[-1]] + [r for r in rows[1:] if r[1] > DECK + DECK_GAP] + [next(r for r in rows if r[1] <= DECK + DECK_GAP)], material=material, sub=1, caps=(False, False))
    slice_top(deck, DECK + DECK_GAP, False)
    f = surfaces.join([bpy.data.objects["Fuselage"], deck], "Fuselage")
    bm = bmesh.new(); bm.from_mesh(f.data)
    bmesh.ops.remove_doubles(bm, verts=[v for v in bm.verts if abs(5.0 - v.co.x - fore[-1][0]) < 1e-4], dist=2e-4)
    bm.to_mesh(f.data); bm.free()
    f.data.set_sharp_from_angle(angle=.70)
    print("PONTE bordo del taglio: %d punti" % n)
    return door


# ------------------------------------------------------------------ pelle gia' costruita, coi raggi
class Skin:
    def __init__(self, names):
        v, f = [], []
        for n in names:
            o = bpy.data.objects.get(n)
            if o is None: continue
            k = len(v)
            v += [o.matrix_world @ q.co for q in o.data.vertices]
            f += [[k + i for i in p.vertices] for p in o.data.polygons]
        self.t = BVHTree.FromPolygons(v, f)

    def side(self, s, h, sd, default=.485):
        """|y| della pelle vista da fuori, di lato"""
        r = self.t.ray_cast(Vector((5.0 - s, sd * 3.0, h - 1.9)), Vector((0, -sd, 0)))
        return abs(r[0].y) if r[0] else default

    def top(self, s, y, default=2.47):
        r = self.t.ray_cast(Vector((5.0 - s, y, 2.0)), Vector((0, 0, -1)))
        return r[0].z + 1.9 if r[0] else default


def one_side(o):
    """verso uguale per tutte le facce di ogni isola, quello che aveva la maggior parte dell'area: nelle punte le facce sottili, orientate una per una, venivano girate"""
    bm = bmesh.new(); bm.from_mesh(o.data)
    want = {f: f.normal * f.calc_area() for f in bm.faces}
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    left = set(bm.faces)
    while left:
        isl, todo = [], [left.pop()]
        while todo:
            f = todo.pop(); isl.append(f)
            for e in f.edges:
                for g in e.link_faces:
                    if g in left: left.remove(g); todo.append(g)
        if sum(f.normal.dot(want[f]) for f in isl) < 0: bmesh.ops.reverse_faces(bm, faces=isl)
    bm.to_mesh(o.data); bm.free()


# ------------------------------------------------------------------ gobba dorsale
HUMP = (6.00, 6.35, 7.03, .217)                      # davanti, dove e' piu' larga, dietro, mezza larghezza: ovale interno di fig. 1-6, 290 px/m sul ritaglio
HUMP_TOP = 2.64                                      # .17 sul ponte [NM 67, 68]; in fig. 1-6 di fianco pare piu' bassa
CAP = (6.34, .125)                                   # sommita' piatta e tonda col coperchio: centro e raggio [ALQ-144, NM 68]


def hump_half(s):
    a, m, b, w = HUMP
    if s <= m: return w * sqrt(max(1 - ((m - s) / (m - a)) ** 2, 0))
    u = min((s - m) / (b - m), 1)
    return w * max(1 - u ** 2.4, 0) ** .45 * (1 - .10 * u)


def hump(X, body, dark):
    """carenatura a goccia avvitata sul ponte e sul dorso dell'ala, flangia chiara con le viti, coperchio tondo. Il tamburo dell'ALQ-144 era una prova: non c'e'"""
    from exterior_parts import shell
    sk = Skin(("Fuselage", "Wing"))
    base = lambda s: max(sk.top(s, y) for y in (0, .12, -.12))
    a, m, b, _ = HUMP
    def crest(s):
        if s < 6.22: return base(a) + (HUMP_TOP - base(a)) * sqrt(max(1 - ((6.22 - s) / .22) ** 2, 0))
        if s < 6.46: return HUMP_TOP
        u = (s - 6.46) / (b - 6.46)
        return HUMP_TOP + (base(b) - .004 - HUMP_TOP) * (u ** 1.35 * .55 + u * .45)
    n, st = 20, [a + (m - a) * (1 - cos(pi / 2 * k / 9)) for k in range(1, 10)] + [m + (b - m) * sin(pi / 2 * k / 12) for k in range(1, 12)]
    rings = []
    for s in st:
        w, z0 = hump_half(s), base(s)
        z = crest(s) - z0
        e = 2.7
        pts = [X.P(s, w, z0 - .012)]
        for i in range(n + 1):
            t = pi * i / n
            pts.append(X.P(s, copysign(abs(cos(t)) ** (2 / e), cos(t)) * w, z0 + abs(sin(t)) ** (2 / e) * z))
        rings.append(pts + [X.P(s, -w, z0 - .012)])
    k = len(rings[0])
    tip0, tip1 = X.P(a, 0, base(a) - .002), X.P(b, 0, base(b) - .004)
    v = [tip0] + [p for r in rings for p in r] + [tip1]
    f = [(0, 1 + i, 2 + i) for i in range(k - 1)] + [(1 + q * k + i, 1 + (q + 1) * k + i, 1 + (q + 1) * k + i + 1, 1 + q * k + i + 1) for q in range(len(rings) - 1) for i in range(k - 1)]
    f += [(len(v) - 1, 1 + (len(rings) - 1) * k + i + 1, 1 + (len(rings) - 1) * k + i) for i in range(k - 1)]
    one_side(X.new_object("Dorsal_hump", v, [X.oriented(v, q, sum((Vector(v[i]) for i in q), Vector()) / len(q) - X.P(6.4, 0, 2.30)) for q in f], body, smooth_angle=45, recalc=False))
    # coperchio: disco di 4 mm con lo spigolo smussato
    s, r = CAP
    ring = lambda rr, h: [X.P(s + rr * cos(2 * pi * i / 28), rr * sin(2 * pi * i / 28), h) for i in range(28)]
    h = HUMP_TOP
    X.ruled("Dorsal_cap", [ring(r, h - .030), ring(r, h + .003), ring(r - .004, h + .005)], body, smooth_angle=30)
    # flangia di 15 mm che segue il ponte e l'ala, e viti ogni 8 cm
    out = [(s, hump_half(s)) for s in [a + .0004] + st + [b - .0004]]
    edge = out + [(s, -y) for s, y in reversed(out)]
    m_ = len(edge)
    nrm = []
    for i in range(m_):
        p, q = edge[i - 1], edge[(i + 1) % m_]
        d = Vector((q[0] - p[0], q[1] - p[1])).normalized()
        nrm.append((-d.y, d.x) if (-d.y) * (edge[i][0] - 6.45) + d.x * edge[i][1] > 0 else (d.y, -d.x))
    def line(d, up): return [X.P(s + d * u, y + d * w, max(sk.top(s + d * u, y + d * w), 0) + up) for (s, y), (u, w) in zip(edge, nrm)]
    shell(X, "Dorsal_flange", [line(-.006, .003), line(.015, .003), line(.016, -.003)], body, smooth=30, inward=True)      # anello piatto: la regola "fuori dal centro" di shell() qui da' la faccia in giu'
    import gear
    G = gear.Mesh(X)
    run, step = .02, .080
    for i in range(m_):
        (s, y), (u, w), (s2, y2) = edge[i], nrm[i], edge[(i + 1) % m_]
        ln = sqrt((s2 - s) ** 2 + (y2 - y) ** 2)
        while run < ln:
            q = (s + (s2 - s) * run / ln + u * .008, y + (y2 - y) * run / ln + w * .008)
            z = sk.top(*q) + .003
            G.tube((q[0], q[1], z - .001), (q[0], q[1], z + .002), [(0, .0045), (1, .0030)], 6)
            run += step
        run -= ln
    G.out("Dorsal_screws", dark)
    # bocchettone del serbatoio idraulico, sul dorso davanti a sinistra della gobba [ALQ-144; fig. 1-1 n. 10]: piastra ottagonale rivettata, coperchio con quattro viti
    s, y, r = 6.05, .30, .100
    G = gear.Mesh(X)
    oc = lambda rr, up: [X.P(s + rr * cos(pi / 8 + pi / 4 * i), y + rr * sin(pi / 8 + pi / 4 * i), sk.top(s + rr * cos(pi / 8 + pi / 4 * i), y + rr * sin(pi / 8 + pi / 4 * i)) + up) for i in range(8)]
    G.rings([oc(r + .022, -.004), oc(r + .022, .0015), oc(r + .020, .0025)])
    dc = lambda rr, up: [X.P(s + rr * cos(pi / 10 * i), y + rr * sin(pi / 10 * i), sk.top(s + rr * cos(pi / 10 * i), y + rr * sin(pi / 10 * i)) + up) for i in range(20)]
    G.rings([dc(.085, 0), dc(.085, .0045), dc(.082, .0060)])
    G.out("Dorsal_filler", body, 30)
    G = gear.Mesh(X)
    for i in range(4):
        q = (s + .068 * cos(pi / 4 + pi / 2 * i), y + .068 * sin(pi / 4 + pi / 2 * i))
        z = sk.top(*q) + .006
        G.tube((*q, z - .001), (*q, z + .002), [(0, .006), (1, .004)], 6)
    G.out("Dorsal_filler_screws", dark)


# ------------------------------------------------------------------ carenatura alla radice dell'ala
ROOT = dict(s0=4.20, s1=5.50, h=2.335, up=.115, low=.140, out=.072, joint=4.50)        # s dove finisce, quota dell'asse, raggi [NM 74, 75; a destra 155477]


def wing_root(X, body, dark):
    """bombatura fra il fianco e il ventre dell'ala, davanti tonda attorno al bordo d'attacco, dietro chiusa a s 5.5: il flap comincia a 5.9. Flangia bassa di 2 cm"""
    sk = Skin(("Fuselage", "Shoulder_L", "Shoulder_R", "CanopyFrame_aft", "Canopy"))
    import gear
    G = gear.Mesh(X)
    R = ROOT
    st = [R["s0"] + .26 * (1 - cos(pi / 2 * k / 7)) for k in range(8)] + [4.60, 4.75, 4.90, 5.05, 5.20, 5.33] + [R["s1"] - .11 + .11 * sin(pi / 2 * k / 6) for k in range(7)]
    for sd, t in ((1, "L"), (-1, "R")):
        rows, fl = [], []
        n = 14
        for s in st:
            k = sqrt(max(1 - ((R["s0"] + .26 - s) / .26) ** 2, 0)) if s < R["s0"] + .26 else sqrt(max(1 - ((s - R["s1"] + .11) / .11) ** 2, 0)) if s > R["s1"] - .11 else 1.0
            back = s > 5.0
            row = []
            for i in range(n + 1):
                a = -pi / 2 + pi * i / n
                vz = (R["up"] if a > 0 else R["low"]) * (1 if back else .35 + .65 * k)
                h = R["h"] + copysign(abs(sin(a)) ** .85, a) * vz
                y = sk.side(s, h, sd)
                row.append(X.P(s, sd * (y - .003 + abs(cos(a)) ** .85 * R["out"] * k + .001), h))
            rows.append(row)
            h0 = R["h"] - R["low"] * (1 if back else .35 + .65 * k)
            fl.append([X.P(s, sd * (sk.side(s, q, sd) + d), q) for q, d in ((h0 + .006, .0035), (h0 - .018, .0030), (h0 - .019, -.002))])
        v, f = [], []
        for g in (rows, fl):
            o, m = len(v), len(g[0])
            v += [p for r in g for p in r]
            f += [X.oriented(v, (o + a * m + i, o + a * m + i + 1, o + (a + 1) * m + i + 1, o + (a + 1) * m + i), (0, sd, 0) if g is fl else None or
                             sum((v[o + x] for x in (a * m + i, a * m + i + 1, (a + 1) * m + i + 1, (a + 1) * m + i)), Vector()) / 4 - X.P(4.9, sd * .38, 2.335)) for a in range(len(g) - 1) for i in range(m - 1)]
        one_side(X.new_object(f"RootFairing_{t}", v, f, body, smooth_angle=50, recalc=False))
        s = R["s0"] + .30                            # viti della flangia ogni 5 cm
        while s < R["s1"] - .13:
            h = R["h"] - R["low"] - .006
            y = sk.side(s, h, sd) + .003
            G.tube((s, sd * (y - .001), h), (s, sd * (y + .002), h), [(0, .0045), (1, .0030)], 6)
            s += .05
    G.out("Root_screws", dark)


# ------------------------------------------------------------------ sponson
# Pianta di fig. 1-6 invariata (bordo d'attacco 4.05-4.17, d'uscita 5.87-5.93 dritto, estremita' |y| 1.035); fronte della stessa figura, 333 px/m sul ritaglio:
# dorso h 1.315 a |y| .52 e 1.120 a .925, ventre .993 a .68. Estremita' con parete quasi verticale alta .16-.20 e raccordo concavo alla radice [NM 10, 59, 74, 75]
SP_LE = ((.30, 3.84), (.44, 3.90), (.50, 3.955), (.58, 4.055), (.68, 4.125), (.80, 4.150), (1.04, 4.170))
SP_UP, SP_LO, SP_TIP = .137, .105, 1.035             # spessori sopra e sotto il piano medio, estremita'
SP_BLUNT, SP_TAIL = .93, .080                        # frazione di corda da cui la coda si arrotonda all'estremita', raggio in pianta dell'angolo posteriore [STIMA, 155494 foto 74]
SP_Y0, SP_ROOT = .4865, .13                          # fianco della fusoliera, raggio del raccordo sul dorso [STIMA]
SLOT_W, SLOT_LOW, SLOT_LEN = .0325, .050, .185       # asole delle armi: mezza larghezza, quanto scendono sotto la canna, lunghezza dal bordo d'attacco [NM 10, 11, 61; 155477]
CASE_R = (4.25, 4.60, .905, .955)                    # feritoia dei bossoli nella parete d'estremita', solo a destra [NM 11, 59]: s, s, h, h
CASE_L = (4.50, 4.65, .285, .345)                    # apertura con deflettore fra sponson e pancia, solo a sinistra [NM 12, 13, 60, 62]: s, s, |y|, |y|. Dalla foto .33-.40 +-4 cm: accostata alla pancia perche' li' comincia il raccordo del pilone


def lin(t, x):
    for (a, p), (b, q) in zip(t, t[1:]):
        if x <= b: return p + (q - p) * max(x - a, 0) / (b - a)
    return t[-1][1]


def sp_mid(y): return 1.101 - .46 * (y - .68)
def sp_le(y): return sum(lin(SP_LE, y + d) for d in (-.03, -.015, 0, .015, .03)) / 5
def sp_te(y): return 5.930 - .11 * (y - .50)
def ease(t): return (lambda t: t * t * (3 - 2 * t))(min(max(t, 0), 1))


class Sponson:
    """superficie dello sponson: dorso e ventre in funzione della frazione di corda e di |y|"""
    def __init__(self, X, fus): self.X, self.b = X, [r[:3] for r in X.resample(fus, 4) if 3.2 < r[0] < 6.6]

    def belly(self, s):
        a, b = next((a, b) for a, b in zip(self.b, self.b[1:]) if s <= b[0])
        return a[2] + (b[2] - a[2]) * (s - a[0]) / (b[0] - a[0])

    def z(self, x): return min(max(2 * self.X.naca_yt(1.0, x), .012), 1.0) if x else 0.0      # bordo d'uscita di 3 mm

    def thick(self, x, y):
        """spessore relativo: come z, ma verso l'estremita' la coda si chiude tonda invece che a lama [155494 foto 67 e 74: angolo posteriore pieno e smussato; ultimi 12 cm, STIMA]"""
        if x <= SP_BLUNT: return self.z(x)
        full = self.z(SP_BLUNT) * sqrt(max(1 - ((x - SP_BLUNT) / (1 - SP_BLUNT)) ** 2, 0))
        return max(self.z(x), self.z(x) + (full - self.z(x)) * ease((y - .72) / .20))

    def tip(self, x):
        """|y| della parete d'estremita': in pianta tondi lo spigolo del bordo d'attacco e, con raggio SP_TAIL, quello d'uscita"""
        le, te = sp_le(.97), sp_te(.97)
        s = le + x * (te - le)
        y = .92 + (SP_TIP - .92) * sqrt(max(1 - (min(max(4.50 - s, 0), .33) / .335) ** 2, 0))
        return y - SP_TAIL * (1 - sqrt(max(1 - (max(SP_TAIL - (te - s), 0) / SP_TAIL) ** 2, 0)))

    def top(self, x, y):
        d = min(max((y - SP_Y0) / SP_ROOT, 0), 1)
        return sp_mid(y) + SP_UP * self.thick(x, y) + SP_ROOT * (1 - sqrt(1 - (1 - d) ** 2)) * self.z(x) ** .6

    def low(self, x, y):
        t = self.thick(x, y)                         # oltre .90 il ventre resta piu' alto del piano medio, ma mai oltre meta' dello spessore: verso la coda le due pelli si incrociavano
        line = sp_mid(y) - SP_LO * t + min((sp_mid(min(y, .90)) - sp_mid(y)) * t ** .5, .5 * (SP_UP + SP_LO) * t)
        s = sp_le(y) + x * (sp_te(y) - sp_le(y))
        belly = self.belly(s) + .012
        k = (1 - ease((y - .30) / .30)) * self.z(x) ** .6
        return line + (min(belly, line) - line) * k

    def ring(self, x, sy):
        """giro a corda costante: dorso dalla radice, spigolo tondo, parete, spigolo basso, ventre fino sotto la pancia"""
        P, ye = self.X.P, self.tip(x)
        th = self.top(x, ye) - self.low(x, ye)
        rt, rb = min(.070, .55 * th), min(.040, .35 * th)
        out = []
        def add(y, h):
            le, te = sp_le(min(y, .97)), sp_te(y)
            out.append(P(le + x * (te - le), sy * y, h))
        s, h = sp_le(.4865) + x * (sp_te(.4865) - sp_le(.4865)), self.top(x, .4865)
        b = self.belly(s)                            # appena dentro il fianco, che in basso si stringe: piu' in dentro si vedrebbe dal vano di carico
        y = min(.485 * max(1 - (abs((2.47 + b) / 2 - h) / ((2.47 - b) / 2)) ** 6, .01) ** (1 / 6) - .006, .4845)
        add(y, h + 1.4 * (.4865 - y) * ease((x - .45) / .3))             # il raccordo continua a salire fin dentro il fianco: in piano, dietro, resterebbe una mensola chiara
        root = (.4865, .489, .496, .509, .530, .565, .615)                          # stesse |y| sopra e sotto: al bordo d'attacco le due pelli si saldano
        for y in root: add(y, self.top(x, y))
        yc = ye - rt
        for k in range(1, 6): add(.615 + (yc - .615) * k / 5, self.top(x, .615 + (yc - .615) * k / 5))
        for k in range(1, 7):
            a = pi / 2 * k / 6
            y = yc + rt * sin(a)
            add(y, self.top(x, y) - rt * (1 - cos(a)))
        yb = ye - rb
        for k in range(5):
            a = pi / 2 * (1 - k / 4)
            y = yb + rb * sin(a)
            add(y, self.low(x, y) + rb * (1 - cos(a)))
        for k in range(1, 6): add(yb + (.615 - yb) * k / 5, self.low(x, yb + (.615 - yb) * k / 5))
        for y in root[-2::-1] + (.45, .41, .37, .33, .30): add(y, self.low(x, y))
        return out


def boolean(o, cut):
    m = o.modifiers.new("cut", 'BOOLEAN')
    m.operation, m.solver, m.object = 'DIFFERENCE', 'EXACT', cut
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    assert len(me.polygons) > .8 * len(o.data.polygons), (o.name, "taglio fallito", len(me.polygons))
    o.modifiers.clear()
    o.data = me
    bpy.data.objects.remove(cut)


def slot_end(gy): return sp_le(gy) + SLOT_LEN


def sponson(X, name, sy, fus, body, guns):
    S = Sponson(X, fus)
    n = 24
    xs = [(1 - cos(pi * i / n)) / 2 for i in range(n + 1)]
    xs = [0, .0002, .0008, .0020] + xs[1:-1] + [.9985, 1.0]
    rings = [S.ring(x, sy) for x in xs]
    m = len(rings[0])
    v = [p for r in rings for p in r]
    f = [(a * m + i, a * m + i + 1, (a + 1) * m + i + 1, (a + 1) * m + i) for a in range(len(rings) - 1) for i in range(m - 1)]
    f += [((a + 1) * m, a * m, a * m + m - 1, (a + 1) * m + m - 1) for a in range(len(rings) - 1)] + [(0, 1, *range(m - 5, m))]
    e, last = (len(rings) - 1) * m, rings[-1]        # bordo d'uscita: strisce fra dorso e ventre in ordine di |y| (un poligono solo, concavo, verrebbe diviso male)
    out = max(range(m), key=lambda i: abs(last[i].y))
    i, j = out, out + 1
    f.append((e + out - 1, e + out, e + out + 1)); i -= 1
    while i > 0 or j < m - 1:
        if j == m - 1 or i > 0 and abs(last[i - 1].y) >= abs(last[j + 1].y): f.append((e + i - 1, e + i, e + j)); i -= 1
        else: f.append((e + i, e + j, e + j + 1)); j += 1
    o = X.new_object(name, v, f, body, recalc=False)
    bm = bmesh.new(); bm.from_mesh(o.data)
    bm.verts.ensure_lookup_table()
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:m], dist=1e-4)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    assert all(e.is_manifold for e in bm.edges), name
    bm.to_mesh(o.data); bm.free()
    for gy, gh in guns:                              # asole: stadio visto di fronte, fondo tondo in pianta; salgono sul dorso
        r, se, s0 = SLOT_W, slot_end(gy), 3.70
        rr = []
        for s, w in [(s0, r), (se - r, r)] + [(se - r + r * sin(pi / 2 * k / 6), r * cos(pi / 2 * k / 6)) for k in range(1, 6)] + [(se, .001)]:
            low = gh - SLOT_LOW + r
            rr.append([X.P(s, sy * gy + w * cos(pi + pi * i / 10), low + r * sin(pi + pi * i / 10)) for i in range(11)] + [X.P(s, sy * gy + w, gh + .26), X.P(s, sy * gy - w, gh + .26)])
        boolean(o, X.ruled("tmp_cut", rr, None))
    if sy < 0:                                       # bossoli a destra: due finestre con un montante di 14 mm
        a, b, h0, h1 = CASE_R
        c = (a + b) / 2
        for q0, q1 in ((a, c - .007), (c + .007, b)):
            boolean(o, X.ruled("tmp_cut", [[X.P(s, sy * y, h) for s, h in ((q0, h0), (q1, h0), (q1, h1), (q0, h1))] for y in (.965, 1.10)], None))
    # la chiusura verso l'interno risale dietro la pelle della fusoliera: dritta com'e' taglierebbe l'angolo del vano di carico. Dopo i tagli, che vogliono un solido semplice
    bm = bmesh.new(); bm.from_mesh(o.data)
    es = [e for e in bm.edges if min(abs(v.co.y) for v in e.verts) < .3001 and max(abs(v.co.y) for v in e.verts) > .40 and abs(e.verts[0].co.x - e.verts[1].co.x) < .30]
    assert len(es) >= len(xs) - 2, len(es)
    new = {v for v in bmesh.ops.subdivide_edges(bm, edges=es, cuts=5)["geom_inner"] if isinstance(v, bmesh.types.BMVert)}
    for v in new:
        y = .30 + (abs(v.co.y) - .30) ** .5 * .40 if abs(v.co.y) > .30 else .30
        b = S.belly(5.0 - v.co.x)
        y = min(y, .464)
        v.co.y, v.co.z = sy * y, max((2.47 + b) / 2 - (2.47 - b) / 2 * (1 - (y / .485) ** 6) ** (1 / 6) + .006 - 1.9, b + .012 - 1.9)
    bm.to_mesh(o.data); bm.free()
    for q in o.data.polygons: q.use_smooth = True
    o.data.set_sharp_from_angle(angle=.70)
    return o


def casing_ports(X, fus, body, dark):
    """uscite dei bossoli: a destra lo scivolo tondo sotto lo sponson, sul fianco esterno del pilone interno; a sinistra la bocca scura col deflettore piegato. Forma dalle foto, quote STIMA"""
    from exterior_parts import shell
    import gear
    S = Sponson(X, fus)
    def low(s, y): return S.low((s - sp_le(y)) / (sp_te(y) - sp_le(y)), y)
    # destra: mezzo tubo inclinato che esce dal ventre e guarda in avanti [NM 11: bocca ovale a filo del bordo]
    y0, rad = .615, .050
    rows = []
    for k in range(9):
        t = k / 8
        s, r = 4.62 + .34 * t, rad * (1 - .55 * ease(t))
        c = low(s, y0) - .030 * (1 - ease(t)) + .014 * ease(t)
        rows.append([X.P(s, -(y0 + r * cos(pi * i / 10)), c - r * .95 * sin(pi * i / 10) if 0 < i < 10 else low(s, y0 + r * cos(pi * i / 10)) + .004) for i in range(11)])
    shell(X, "CaseChute_R", rows, body, closed=False, smooth=50)
    mouth = rows[0]
    c = sum(mouth, Vector()) / len(mouth)
    lipv = mouth + [c + (p - c) * .84 for p in mouth]
    X.new_object("CaseChute_R_lip", lipv, [X.oriented(lipv, (i, i + 1, 12 + i, 11 + i), (1, 0, 0)) for i in range(10)], body, recalc=False)
    inn = [c + (p - c) * .84 + Vector((-.004, 0, 0)) for p in mouth]
    X.new_object("CaseHole_R", inn, [X.oriented(inn, list(range(11)), (1, 0, 0))], dark, recalc=False)
    # sinistra: bocca scura appena sotto la pelle visibile, cornice e lamiera piegata in giu' e indietro
    s0, s1, ya, yb = CASE_L
    sk = Skin(("Fuselage", "Sponson_L"))
    def under(s, y):
        r = sk.t.ray_cast(X.P(s, y, .5), Vector((0, 0, 1)))
        return r[0].z + 1.9
    g = [[X.P(s0 + (s1 - s0) * i / 3, ya + (yb - ya) * j / 2, under(s0 + (s1 - s0) * i / 3, ya + (yb - ya) * j / 2) - .0015) for j in range(3)] for i in range(4)]
    v = [p for r in g for p in r]
    X.new_object("CaseHole_L", v, [X.oriented(v, (i * 3 + j, i * 3 + j + 1, i * 3 + j + 4, i * 3 + j + 3), (0, 0, -1)) for i in range(3) for j in range(2)], dark, recalc=False)
    G = gear.Mesh(X)
    t = .0022
    fold = [(s0 - .012, .0005), (s0 + .012, .004), (s0 + .060, .020), (s0 + .105, .026)]        # (s, distanza sotto la pelle)
    z = lambda s, d, y: under(s, y) - d
    for y, w in (((ya + yb) / 2, (yb - ya) / 2),):
        top = [[X.P(s, q, z(s, d, y)) for q in (y - w, y + w)] for s, d in fold]
        bot = [[X.P(s, q, z(s, d, y) - t) for q in (y - w, y + w)] for s, d in fold]
        G.rings([[a[0], a[1], b[1], b[0]] for a, b in zip(top, bot)])
    G.out("CaseDeflector_L", body, 25)


# ------------------------------------------------------------------ piloni di fusoliera (stazioni 1-5)
# sagome di TACMAN fig. 1-6 (stazioni 1-5, A e D): gamba interna raccordata a pancia e sponson, piede esterno corto, carenatura centrale coi puntelli a parte
def foot(X, name, y, low, bot, top, t, R, skin, mat, bevel=.006, tail=.22):
    """gamba profilata col raccordo concavo. low = quota del fondo, bot e top = (s davanti, s dietro) al fondo e alla pelle, t = mezzo spessore al fondo e in alto, R = raggio"""
    def ring(sf, sa, r, h):                          # contorno orario visto da sotto: naso tondo, fianchi, coda sottile
        nose = 1.6 * r
        c = sa - (sa - sf) * tail
        half = [(sf + nose * (1 - cos(pi / 2 * i / 5)), r * sin(pi / 2 * i / 5)) for i in range(6)] + [(sf + (c - sf) * .55, r), (c, r), ((c + sa) / 2, r * .70), (sa, r * .20)]
        pts = [(s, d) for s, d in half] + [(s, -d) for s, d in reversed(half[1:])]
        return [X.P(s, y + d, h(s, y + d)) for s, d in pts]
    mix = lambda k: tuple(a + (b - a) * k for a, b in zip(bot + (t[0],), top + (t[1],)))
    H = skin((bot[0] + bot[1]) / 2, y) - low         # altezza della gamba
    rows = []
    a, b, r = mix(0)
    rows.append(ring(a + bevel, b - bevel, r - bevel, lambda s, q: low))
    for k in (.0, .5, 1.0):                          # tratto dritto, fino a R sotto la pelle
        a, b, r = mix(k * (1 - R / H))
        d = H - bevel - (H - bevel - R) * k
        rows.append(ring(a, b, r, lambda s, q, d=d: skin(s, q) - d if k else low + bevel))
    for i in range(1, 7):                            # quarto di cerchio
        g = pi / 2 * i / 6
        a, b, r = mix(1 - R * (1 - sin(g)) / H)
        e = R * (1 - cos(g))
        rows.append(ring(a - e, b + e * .8, r + e, lambda s, q, d=R * (1 - sin(g)) - (.003 if i == 6 else 0): skin(s, q) - d))
    rows.append([p + Vector((0, 0, .025)) for p in rows[-1]])                               # chiusura ben dentro la pelle
    return X.ruled(name, rows, mat, smooth_angle=50)


def aero65(X, name, s, y, h, lugs, braces, mat, pads=True):
    """fondo della rastrelliera Aero 65A a filo del pilone: piastra, ganci, solenoide; traverse coi due spinotti inclinati in fuori [TACMAN fig. 1-6]. I piattelli stanno dov'erano"""
    import gear
    G = gear.Mesh(X)
    e = max(lugs) / 2 + .030
    G.plate([(s - e, h + .016), (s + e, h + .016), (s + e - .010, h + .004), (s - e + .010, h + .004)], y - .022, y + .022)
    for d in lugs:
        for k in (-1, 1):                            # gancio: staffa a L sotto la piastra
            q = s + k * d / 2
            G.plate([(q - .026, h + .012), (q + .010, h + .012), (q + .010, h - .001), (q + .024, h - .001), (q + .024, h - .009), (q - .012, h - .009), (q - .026, h + .001)], y - .008, y + .008)
    G.plate([(s + .030, h + .010), (s + .115, h + .010), (s + .115, h - .002), (s + .030, h - .002)], y - .017, y + .017)      # solenoide di sgancio
    G.tube((s, y, h + .02), (s, y, h - .004), .013, 10)
    if pads:
        for q in braces:
            a = [(-.082, .046), (-.050, .046), (-.036, .010), (.036, .010), (.050, .046), (.082, .046)]                     # traversa a gradino, estremita' piu' alte
            lo = [(-.082, .032), (-.054, .032), (-.040, -.002), (.040, -.002), (.054, .032), (.082, .032)]
            for (y0, z0), (y1, z1), (y2, z2), (y3, z3) in zip(a, a[1:], lo[1:], lo):
                G.rings([[X.P(q + w, y + p, h + z) for p, z in ((y0, z0), (y1, z1), (y2, z2), (y3, z3))] for w in (-.014, .014)])
            for k in (-1, 1):
                at = lambda z, k=k, q=q: (q, y + k * (.0690 - .13 * (z + .012)), h + z)
                G.tube(at(.066), at(-.002), [(0, .0045), (.06, .0060), (1, .0060)], 8)                                      # vite
                G.tube(at(.058), at(.047), .0100, 6)                                                                      # dado e controdado
                G.tube(at(.031), at(.022), .0100, 6)
                G.tube(at(.004), at(-.012), [(0, .0075), (.80, .0180), (1, .0180)], 12)                                    # piattello conico
    return G.out(name, mat)


CENTER = dict(s=(4.50, 5.32), nose=.25, half=.073, strut=(4.74, .155), pad=-.037)       # larghezza .146 e puntelli dalla figura; nasce tonda fra s 4.50 e 4.75 [NM 60]


def center_pylon(X, name, mid, low, lugs, body, dark):
    """stazione 3: carenatura a U con la flangia sulla pancia, rastrelliera a vista dietro, una coppia di puntelli tubolari [TACMAN fig. 1-6, NM 60, 62].
    I piattelli arrivano a 3.7 cm sotto l'attacco: toccano i serbatoi da 150 e 230 galloni (raggio 27 e 34 cm) a meno di 1 cm"""
    import gear
    sk = Skin(("Fuselage",))
    under = lambda s, y: sk.t.ray_cast(X.P(s, y, .3), Vector((0, 0, 1)))[0].z + 1.9
    C = CENTER
    a, b = C["s"]
    st = [a + C["nose"] * (1 - cos(pi / 2 * i / 7)) for i in range(1, 8)] + [4.90, 5.08, b - .03, b]
    rows = []
    for s in [a + .002] + st:
        k = sqrt(max(1 - (max(a + C["nose"] - s, 0) / C["nose"]) ** 2, 0))
        k = max(k, .08)
        w, z1 = C["half"] * k, under(s, 0)
        z0 = z1 - (z1 - low - .014) * min(1.0, .62 + .5 * k)                              # il naso sale appena verso la pancia
        r, R = min(.020, w * .6), .024 * min(1, k + .2)
        q = [(w + R + .014, z1 + .004), (w + R + .013, z1 - .0025), (w + R, z1 - .0030)] + [(w + R * (1 - sin(pi / 2 * i / 4)), z1 - .0030 - R * (1 - cos(pi / 2 * i / 4))) for i in range(1, 5)]
        q += [(w - .002 - r + r * cos(pi / 2 * i / 4), z0 + r - r * sin(pi / 2 * i / 4)) for i in range(5)]
        # sotto la pelle, dove la pancia curva, la flangia la segue
        q = [(y, min(z, under(s, y) + (.004 if i == 0 else -.0025))) if i < 3 else (y, z) for i, (y, z) in enumerate(q)]
        rows.append([X.P(s, y, z) for y, z in q] + [X.P(s, -y, z) for y, z in reversed(q)])
    X.ruled(name, rows, body, smooth_angle=45)
    aero65(X, name + "_rack", mid, 0.0, low, lugs, (), dark, pads=False)
    G = gear.Mesh(X)
    z1 = under(b + .02, 0)
    G.plate([(b - .02, low + .014), (b + .085, low + .014), (b + .085, z1 + .01), (b - .02, z1 + .01)], -.024, .024)          # rastrelliera oltre la carenatura
    s, y = C["strut"]
    for k in (-1, 1):
        z1 = under(s, y)
        lean = lambda z, k=k: (s, k * (y + .06 * (low - z)), z)
        zp = low + C["pad"]
        G.tube(lean(z1 + .01), lean(z1 - .012), [(0, .036), (.8, .036), (1, .027)], 14)                                  # basetta
        G.tube(lean(z1 - .004), lean(low + .042), .0250, 14)                                                             # manicotto
        G.tube(lean(low + .048), lean(low + .032), .0300, 6)
        G.tube(lean(low + .034), lean(zp + .012), .0105, 10)                                                             # tratto filettato
        for q in range(4): G.tube(lean(low + .026 - q * .007), lean(low + .0225 - q * .007), [(0, .0105), (.5, .0135), (1, .0105)], 10)
        G.tube(lean(zp + .030), lean(zp + .020), .0190, 6)
        G.tube(lean(zp + .020), lean(zp), [(0, .010), (.82, .030), (1, .030)], 14)
    G.out(name + "_struts", dark)
    X.connector(name, X.P(mid, 0.0, low))


def side_pylons(X, side, sy, body, dark, lug):
    """stazioni 1, 2, 4, 5: connettori invariati"""
    sk = Skin(("Fuselage", f"Sponson_{side}"))
    def skin(s, y):
        r = sk.t.ray_cast(X.P(s, y, .3), Vector((0, 0, 1)))
        return r[0].z + 1.9
    y, mid, low = sy * .46, 4.84, .85
    foot(X, f"Pylon_{side}_1", y, low + .012, (4.49, 5.17), (4.37, 5.21), (.050, .053), .055, skin, body)
    aero65(X, f"Pylon_{side}_1_rack", mid, y, low, (lug,), (mid - .26, mid + .26), dark)
    X.connector(f"Pylon_{side}_1", X.P(mid, y, low))
    y, mid, low = sy * .90, 4.98, .80
    foot(X, f"Pylon_{side}_2", y, low + .012, (4.64, 5.30), (4.60, 5.33), (.038, .050), .022, skin, body)
    aero65(X, f"Pylon_{side}_2_rack", mid, y, low, (lug,), (mid - .26, mid + .26), dark)
    X.connector(f"Pylon_{side}_2", X.P(mid, y, low))


# ------------------------------------------------------------------ sportelli piccoli
MSG = ((2.592, .086), (2.592, -.086), (2.742, -.055), (2.742, .117))                   # lancio messaggi, parallelogramma sulla pancia: (s, y) [fig. 1-1 n. 23 per s, fig. 1-23 per la forma]; cerniera sul lato davanti [STIMA: quale lato]
PANEL = (7.18, 7.48, 1.45, 1.90, .04)                # portello d'accesso a sinistra del portellone [NM 67, 68, 74]: s, s, h, h, raggio


def small_doors(X, body):
    """cerniere a piano a vista: sportello dei messaggi sotto la pancia, pannello sinistro del portellone"""
    import gear
    sk = Skin(("Fuselage",))
    G = gear.Mesh(X)
    (s, y0), (_, y1) = MSG[0], MSG[1]
    h = sk.t.ray_cast(X.P(s, 0, .3), Vector((0, 0, 1)))[0].z + 1.9
    G.tube((s, y0 - .004, h - .0005), (s, y1 + .004, h - .0005), .0032, 6)
    G.out("Hinge_message", body)


def door_fittings(X, door, body, dark):
    """sul portellone: cerniera del pannello sinistro, boccola dell'asta nella punta con le sue due viti [NM 66, 67]. Ritorna gli oggetti da appendere all'asse"""
    import gear
    sk = Skin(("CargoDoor",))
    s0, s1, _, h1, r = PANEL
    G = gear.Mesh(X)
    st = [s0 + .02 + (s1 - s0 - .04) * i / 5 for i in range(6)]
    c = [Vector((s, sk.side(s, h1, 1), h1)) for s in st]
    G.rings([[X.P(p.x, p.y + .0035 * cos(2 * pi * i / 6), p.z + .0045 * sin(2 * pi * i / 6)) for i in range(6)] for p in c])
    a = G.out("CargoDoor_panel", body)
    G = gear.Mesh(X)
    n, q = 20, POLE_H
    ring = lambda rr, s: [X.P(s, rr * cos(2 * pi * i / n), q + rr * sin(2 * pi * i / n)) for i in range(n)]
    G.rings([ring(.022, POLE - .012), ring(.022, POLE + .004), ring(.019, POLE + .007), ring(.0125, POLE + .007), ring(.0125, POLE - .004)], caps=False)
    for sd in (1, -1):                               # linguette con le viti
        z = q - .022
        s = 5.0 - sk.t.ray_cast(X.P(9, sd * .034, z), Vector((1, 0, 0)))[0].x
        G.tube((s - .004, sd * .034, z), (s + .005, sd * .034, z), [(0, .009), (.8, .009), (1, .006)], 8)
    b = G.out("CargoDoor_boss", dark, 40)
    return [a, b]
