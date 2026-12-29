"""
Portellone e vano di carico dell'OV-10D. Chiamato da build_exterior.py (X).
Dal 28/12 l'interno che si vede da vicino (LOD 0) lo fa cargo_bay.py; vano, guide e apparati di questo file restano per i LOD da 1 in giu'. cargo_bay sposta anche le quote delle cerniere.

Fonti: NATOPS OV-10D 1-47 (p059): portello di coda a mano, incernierato a sinistra, si apre di 90 gradi; maniglia sul fianco destro davanti all'ingresso, giu' = UNLOCK,
allineata alla fusoliera = LOCK; asta telescopica nella punta del cono agganciata agli anelli della trave sinistra; vano 30 x 39 x 105 in.
Fig. 1-1 (p014): cerniera a s 6.63 e y +0.48, posizione aperta tratteggiata in pianta; apparati nel cono (n. 12, 13, 17) nel fianco, 101.2 px/m.
STIME: spessore delle pareti, ordinate e guide del pavimento, tinta, larghezza degli apparati, quota della cerniera, corsa e diametro dell'asta, rotazione della maniglia (90 gradi).
I 105 in del manuale sono misurati CON il posto dell'osservatore montato e senza l'interno del portellone [1-47]: dalla soglia arrivano a s 3.95.
Qui il vano finisce a s 4.29 (2.33 m, 92 in): a s 4.26 il modello ha la paratia sotto il tettuccio (CanopyFrame_aft, da h 1.62 in su) e a 4.00 la parete dell'abitacolo.
Alto 0.99 come il manuale fino a s 4.78; piu' avanti il dorso della fusoliera scende a 1.99-2.45, coi longheroni del tettuccio sotto, e il cielo cala a 1.80
[STIMA; li' il manuale mette le bombole d'ossigeno, appese al soffitto: 1-39, fig. 1-1 n. 8]. OV-10D.lua (InternalCargo) usa i 105 in del manuale, non il tunnel.

Argomento 86 [contratto, aggiunte ASPETTO]: 0 chiuso, 1 aperto. Da 0 a 0.08 gira la maniglia, da 0.08 a 0.92 il portello, poi esce l'asta.
"""
from math import sin, cos, pi
from mathutils import Vector, Matrix
import bpy, bmesh
import fuselage

ARG, DEG = 86, 90.0
S, GAP = 6.62, .0015                                 # taglio, mezza fessura
AXIS_Y = .497                                        # perno appena fuori dal fianco (.485) col suo raggio di 11 mm
BAY_W, BAY_H = .381, (1.235, 2.225)                  # 30 in e 39 in
BAY_S = 4.29                                         # parete davanti
LOW_S, LOW_H, BEND = (4.64, 4.78), 1.80, 1.50        # il cielo scende da s 4.78 a 4.64; sotto h 1.50 la sezione non cambia
UNLOCK, SWUNG = .08, .92


def row(rows, s):
    """sezione del loft alla stazione s, sulla stessa corda delle facce"""
    a, b = next((a, b) for a, b in zip(rows, rows[1:]) if a[0] <= s <= b[0])
    t = (s - a[0]) / (b[0] - a[0])
    return [s] + [p + (q - p) * t for p, q in zip(a[1:], b[1:])]


def split(rows):
    """stazioni della fusoliera davanti al taglio e del cono dietro"""
    return [r for r in rows if r[0] < S - GAP] + [row(rows, S - GAP)], [row(rows, S + GAP)] + [r for r in rows if r[0] > S + GAP]


def section(X, r, inset=0.0, n=32):
    s, top, bot, w, e, *lo = r
    if s > S:                                        # portellone: sopra lo chiude il piano del ponte
        return [(y, min(h, fuselage.DECK - inset)) for y, h in section(X, [S, *r[1:]], inset, n)]
    return [(y, (top + bot) / 2 + z) for y, z in X.superellipse(n, max(w - inset, .004), max((top - bot) / 2 - inset, .004), max(e, 2.0), *lo)]


def flank(r, h):
    """|y| del fianco alla quota h"""
    s, top, bot, w, e, *lo = r
    k = lo[0] if lo and h < (top + bot) / 2 else e
    return w * (1 - (abs(h - (top + bot) / 2) / ((top - bot) / 2)) ** k) ** (1 / k)


def empty(name, m, parent=None):
    e = bpy.data.objects.new(name, None)
    e.empty_display_size = .1
    bpy.context.scene.collection.objects.link(e)
    e.parent = parent
    e.matrix_basis = m
    bpy.context.view_layer.update()
    return e


def hang(kids, e):
    for o in kids:
        o.parent = e
        o.matrix_parent_inverse = e.matrix_world.inverted()


class Skin:
    """facce con la normale voluta"""
    def __init__(self, X): self.X, self.v, self.f = X, [], []

    def strip(self, a, b, want):
        """quadrilateri fra due anelli (s, [(y, h)]); want(punto medio y, h) = verso della normale in (X, Y, Z)"""
        n = len(a[1])
        o = len(self.v)
        self.v += [self.X.P(s, y, h) for s, q in (a, b) for y, h in q]
        for i in range(n):
            j = (i + 1) % n
            y, h = a[1][i]
            self.f.append(self.X.oriented(self.v, (o + i, o + j, o + n + j, o + n + i), want(y, h)))

    def cap(self, a, want):
        o = len(self.v)
        self.v += [self.X.P(a[0], y, h) for y, h in a[1]]
        self.f.append(self.X.oriented(self.v, list(range(o, o + len(a[1]))), want))

    def out(self, name, mat): return self.X.new_object(name, self.v, self.f, mat, recalc=False)


def build(X, fore, aft, boom, M):
    import gear, surfaces
    P = X.P
    hc = (BAY_H[0] + BAY_H[1]) / 2
    def mouth(s, k=0.0):
        t = min(max((s - LOW_S[0]) / (LOW_S[1] - LOW_S[0]), 0.0), 1.0)
        q = (LOW_H + (BAY_H[1] - LOW_H) * t - BEND) / (BAY_H[1] - BEND)
        return s, [(y, hc + z if hc + z < BEND else BEND + (hc + z - BEND) * q) for y, z in X.superellipse(32, BAY_W - k, (BAY_H[1] - BAY_H[0]) / 2 - k, 8.0)]
    inward = lambda y, h: (0, -y, hc - h)
    # vano: cornice dell'apertura, tunnel, parete davanti
    K = Skin(X)
    K.strip((fore[-1][0] - .001, section(X, fore[-1], .001)), mouth(S - .004), lambda y, h: (-1, 0, 0))
    for a, b in ((S - .004, LOW_S[1]), LOW_S[::-1], (LOW_S[0], BAY_S)):
        K.strip(mouth(a), mouth(b), inward)
    K.cap(mouth(BAY_S), (-1, 0, 0))
    for s in (4.49, 4.90, 5.31, 5.72, 6.13):               # ordinate
        K.strip(mouth(s, .014), mouth(s + .030, .014), inward)
        K.strip(mouth(s), mouth(s, .014), lambda y, h: (1, 0, 0))
        K.strip(mouth(s + .030), mouth(s + .030, .014), lambda y, h: (-1, 0, 0))
    bay = K.out("CargoBay", M["body"])
    G = gear.Mesh(X)
    for y in (-.20, .20):                            # guide del carico
        G.plate([(4.35, BAY_H[0] + .002), (6.58, BAY_H[0] + .002), (6.58, BAY_H[0] + .016), (4.35, BAY_H[0] + .016)], y - .020, y + .020)
    G.out("CargoRails", M["dark"])

    # cono: guscio dal loft, dentro una parete a 25 mm e gli apparati
    shell = fuselage.tail(X, aft, fore, M["body"])
    K = Skin(X)
    rows = [r for r in aft if r[0] < 7.66]
    K.strip((aft[0][0] + .001, section(X, aft[0], .001)), (aft[0][0] + .001, section(X, aft[0], .030)), lambda y, h: (1, 0, 0))
    inn = [(r[0] + .001 * (i == 0), section(X, r, .030 if i == 0 else .026)) for i, r in enumerate(rows)]
    for r, a, b in zip(rows, inn, inn[1:]):
        c = (r[1] + r[2]) / 2
        K.strip(a, b, lambda y, h, c=c: (0, -y, c - h))
    K.cap(inn[-1], (1, 0, 0))
    G = gear.Mesh(X)
    for s0, s1, h0, h1, y0, y1 in ((6.66, 7.00, 2.17, 2.33, -.20, .20), (6.66, 7.19, 1.87, 2.13, .06, .31), (6.66, 7.08, 1.62, 1.83, .08, .30), (6.66, 7.08, 1.62, 1.83, -.30, -.08)):
        G.plate([(s0, h0), (s1, h0), (s1, h1), (s0, h1)], y0, y1)
        for h in (h0 + .3 * (h1 - h0), h0 + .7 * (h1 - h0)):                  # maniglie del pannello frontale
            G.tube((s0 - .010, y0 + .05, h), (s0 - .010, y1 - .05, h), .005, 6)
    G.plate([(6.65, 1.835), (7.08, 1.835), (7.08, 1.862), (6.65, 1.862)], -.37, .37)
    G.plate([(6.65, 2.140), (7.00, 2.140), (7.00, 2.165), (6.65, 2.165)], -.33, .33)
    out = 0                                          # niente deve bucare il guscio
    for p in G.v:
        r = row(aft, 5.0 - p.x)
        c, hh = (r[1] + r[2]) / 2, (r[1] - r[2]) / 2 - .012
        k = r[4] if p.z + 1.9 > c else r[5]
        out += (abs(p.y) / (r[3] - .012)) ** k + (abs(p.z + 1.9 - c) / hh) ** k > 1
    print("PORTELLONE vertici degli apparati fuori dal guscio", out)
    gearbox = G.out("CargoDoor_racks", M["dark"])
    inner = K.out("CargoDoor_in", M["body"])
    G = gear.Mesh(X)
    for h in (1.50, 1.95):                           # cerniere, dove il fianco e' verticale
        side = flank(aft[0], h)
        G.tube((S, AXIS_Y, h - .045), (S, AXIS_Y, h + .045), [(0, .009), (.03, .011), (.97, .011), (1, .009)], 12)
        G.plate([(S + .004, h - .032), (S + .040, h - .032), (S + .040, h + .032), (S + .004, h + .032)], side - .020, side + .003)
    pins = G.out("CargoDoor_pins", M["body"])
    ax = empty("CargoDoor_ax", Matrix.Translation(P(S, AXIS_Y, 1.9)))
    X.animate(ax, ARG, "CargoDoor", {0: 0, UNLOCK: 0, SWUNG: -DEG, 1: -DEG}, axis=2)
    hang([shell, inner, gearbox, pins, *fuselage.door_fittings(X, shell, M["body"], M["dark"])], ax)

    # asta nella punta: esce verso la trave sinistra a portello aperto
    h = fuselage.POLE_H
    s_open = S + AXIS_Y                              # stazione della punta a 90 gradi
    r = X.section_at(boom, s_open)
    side = X.BOOM_Y - r[2] * max(0.0, 1 - (abs(h - (r[0] + r[1]) / 2) / ((r[0] - r[1]) / 2)) ** r[4]) ** (1 / r[4])
    tip = aft[-1][0] - .004
    reach = side - .010 - (AXIS_Y + tip - S)         # dalla punta alla trave
    rod = X.cylinder("CargoDoor_rod", P(tip - .24, 0, h), P(tip, 0, h), .009, M["metal"], n=12)
    e = empty("CargoDoor_slide", Matrix.Translation(P(tip, 0, h) - ax.matrix_world.translation), ax)
    base = e.location.copy()
    for a, d in ((0, 0), (SWUNG, 0), (1, reach)):
        e.location = base + Vector((-d, 0, 0))
        e.keyframe_insert("location", frame=round((a + 1) * 100))
    e.location = base
    e.animation_data.action.name = f"{ARG}_CargoRod"
    for fc in e.animation_data.action.fcurves:
        for k in fc.keyframe_points:
            k.interpolation = 'LINEAR'
    bpy.context.view_layer.update()
    hang([rod], e)
    print("PORTELLONE asta: corsa %.3f, punta aperta y %.3f, trave %.3f" % (reach, AXIS_Y + tip - S, side))
    G = gear.Mesh(X)                                 # anello sulla trave
    n = 16
    G.rings([[P(s_open + (.020 + .004 * cos(2 * pi * j / 8)) * cos(2 * pi * i / n), side - .012 + .004 * sin(2 * pi * j / 8), h + (.020 + .004 * cos(2 * pi * j / 8)) * sin(2 * pi * i / n))
              for j in range(8)] for i in range(n)], closed=True)
    G.tube((s_open, side + .010, h + .020), (s_open, side - .012, h + .020), .005, 8)
    G.out("CargoRing", M["metal"])

    # maniglia: fianco destro, perno davanti; gira in giu'
    from livery import HANDLE
    s0, s1, h0, h1 = HANDLE
    hh = (h0 + h1) / 2
    y = -flank(row(fore, s0 + .018), hh)
    G = gear.Mesh(X)
    G.tube((s0 + .018, y + .010, hh), (s0 + .018, y - .012, hh), .013, 14)
    G.link((s0 + .018, hh), (s1 - .012, hh), .013, .009, y - .012, y - .004)
    lever = G.out("CargoHandle", M["dark"])
    e = X.pivot_group("CargoHandle_ax", P(s0 + .018, y, hh), [lever])
    X.animate(e, ARG, "CargoHandle", {0: 0, UNLOCK: -90, 1: -90})


def close_up():
    """rimette il cono sulla fusoliera (portello chiuso): collisioni e livelli di dettaglio lontani"""
    f, d = bpy.data.objects["Fuselage"], bpy.data.objects["CargoDoor"]
    w = d.matrix_world.copy()
    d.parent, d.matrix_world = None, w
    bpy.context.view_layer.update()
    with bpy.context.temp_override(active_object=f, object=f, selected_objects=[f, d], selected_editable_objects=[f, d]):
        bpy.ops.object.join()
    bm = bmesh.new()
    bm.from_mesh(f.data)
    edge = [v for v in bm.verts if v.is_boundary and abs(5.0 - (f.matrix_world @ v.co).x - S) < .01]
    bmesh.ops.remove_doubles(bm, verts=edge, dist=GAP * 2 + .003)
    left = len([v for v in bm.verts if v.is_boundary and abs(5.0 - (f.matrix_world @ v.co).x - S) < .01])
    bm.to_mesh(f.data)
    bm.free()
    print("PORTELLONE unito alla fusoliera, vertici ancora aperti", left)
