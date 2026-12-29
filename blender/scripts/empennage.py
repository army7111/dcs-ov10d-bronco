"""
Coda dell'OV-10D: fine delle travi, derive con la testa, timoni con le cerniere a vista, raccordi, generatori di vortici, rinvii delle alette,
antenne in cima alle derive e sulle travi. Chiamato da build_exterior.py (X); le quote s/y/h di deriva e timone stanno in cima a quel file.

Fonti:
  - NATOPS NAVAIR 01-OV10D-1: fig. 1-1 foglio 2 (p015, fianco della trave), fig. 1-6 (p021, pianta, fianco e fronte);
  - foto viste e non copiate: net-maquettes.com, serie OV-10D_Bronco_96 (155494, museo) n. 65, 71, 72, 88, 90, 95, 96; Wikimedia Commons: 155499_ER, AN1236004 (155470),
    OV-10D CV-60 1985, Point Mugu 1983, Cherry Point 1984, Nassau 1983, 155489 sulla CVN-71 1990;
  - TACMAN NWP 55-6-OV10A/D 1992 fig. 17-1: antenne a spirale dell'AN/APR-39, due sul muso e due in coda.
Misure prese sulle foto col passo delle parti quotate (+-2 cm): STIMA, e cosi' ogni quota che il commento non attribuisce a una figura.

Configurazione: quella della livrea predefinita (155489, 1990). Per un aereo del 1979-84 si mette APR39 = False e STILO = True (sotto): il resto della coda e' uguale.
"""
from math import sin, cos, pi, sqrt
from mathutils import Vector, Matrix
import bpy, os

_D = os.environ.get("OV10_VARIANT", "D").upper() != "A"
# Antenne che dipendono dalla data. 155489 nel 1990: la foto sulla CVN-71 non basta a vederle, si seguono gli aerei di pari epoca (155470, 155499) [STIMA].
APR39 = _D                      # spirali in cima alle derive: assenti in NATOPS 1982, Point Mugu 1983 e Cherry Point 1984. Vanno insieme a quelle del muso (M13)
STILO = not _D                  # True = stilo VHF-FM di fig. 1-1 n. 47, ancora visto nel 1983-84; False = pala nera con piastra, vista su CV-60 1985 e 155499

SLIT0, SLIT1 = (10.3665, 2.250), (11.250, 3.905)     # fessura del timone: una retta sola, dal fondo della trave alla testa [fig. 1-1; foto 72]
K = (SLIT1[0] - SLIT0[0]) / (SLIT1[1] - SLIT0[1])     # ds / dh
CO = 1 / sqrt(1 + K * K)
AFT, UP = (CO, -K * CO), (K * CO, CO)                 # (s, h): perpendicolare alla fessura verso coda, e lungo la fessura
GAP = .005                                            # luce della fessura in mezzeria; col naso tondo diventa 3 cm a filo dei fianchi, 2-3 in foto 72
AXIS = .125                                           # asse del timone dietro la fessura: il bullone in fondo al braccio, visto in foto 72, 88 e 90 [distanza STIMA]
SLOTS = ((2.620, .160, .045, .040), (3.710, .140, .020, .011))      # feritoie delle cerniere: h sulla fessura, lunghezza, altezza, altezza del braccio alla radice
POCKET = .036                                         # mezzo spessore dell'anima fra le due feritoie [STIMA]


def slit(h): return SLIT0[0] + (h - SLIT0[1]) * K
def lerp(a, b, t): return a + (b - a) * t


def ease(x, a, b):
    t = min(max((x - a) / (b - a), 0), 1)
    return t * t * (3 - 2 * t)


def inset(d, r, half):
    """quanto rientra il fianco a distanza d dall'orlo raggiato (raggio r in altezza)"""
    ry = min(r, half * .95)
    return ry * (1 - sqrt(max(1 - (1 - min(d / r, 1)) ** 2, 0)))


class Skin:
    """facce per punti, saldati da subito: niente facce degeneri dove i due fianchi si toccano"""
    def __init__(self): self.v, self.f, self.k = [], [], {}

    def p(self, q):
        k = tuple(round(c, 5) for c in q)
        if k not in self.k:
            self.k[k] = len(self.v)
            self.v.append(q)
        return self.k[k]

    def face(self, *pts):
        i = []
        for q in pts:
            j = self.p(q)
            if j not in i:
                i.append(j)
        if len(i) > 2:
            self.f.append(tuple(i))

    def grid(self, rows):
        for a, b in zip(rows, rows[1:]):
            for j in range(len(a) - 1):
                self.face(a[j], a[j + 1], b[j + 1], b[j])

    def out(self, X, name, mat, smooth, frame=None):
        return X.new_object(name, self.v, self.f, mat, smooth_angle=smooth, frame=frame)


# ------------------------------------------------------------------ travi
def boom_end(o):
    """la trave finisce in pieno sulla fessura del timone, non a punta [fig. 1-1; foto 71, 72, 90]: taglio col piano della fessura"""
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(o.data)
    c, no = o.matrix_world.inverted() @ point(*SLIT0), Vector((-AFT[0], 0, AFT[1]))
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-5, plane_co=c, plane_no=no, clear_outer=True)
    rim = [e for e in bm.edges if e.is_boundary and all(abs((v.co - c).dot(no)) < 1e-4 for v in e.verts)]
    f = bmesh.ops.contextual_create(bm, geom=rim)["faces"]
    for q in f:
        q.normal_update()
        if q.normal.dot(no) < 0:
            q.normal_flip()
        q.smooth = False
        for e in q.edges:
            e.smooth = False
    bm.to_mesh(o.data)
    bm.free()
    if not f:
        raise RuntimeError("fine della trave aperta: " + o.name)
    return o


def point(s, h, y=0.0):
    import build_exterior as be
    return be.P(s, y, h)


# ------------------------------------------------------------------ deriva
# dorso della testa, dal bordo d'attacco alla punta: fig. 1-1 (la punta e' a s 12.20, h 4.27)
TOP = ((10.528, 4.374), (10.560, 4.412), (10.620, 4.438), (10.700, 4.455), (10.820, 4.482), (10.950, 4.500), (11.100, 4.504), (11.250, 4.500), (11.500, 4.478),
       (11.720, 4.445), (11.900, 4.398), (12.050, 4.343), (12.140, 4.303), (12.200, 4.268))
SIDE_H = 3.909                                        # spigolo basso della testa, 6 mm sopra il timone: contro il cielo la luce non si deve vedere [foto 90]


def under(s): return SIDE_H + max(s - slit(SIDE_H), 0) * .1


def outer(X, s):
    """fianco esterno della testa: a filo fino a s 11.30, poi rientra verso la punta, che sta sul lato interno [pianta di fig. 1-6; foto 65 e 90]"""
    return X.FIN_T - .122 * max((s - 11.30) / .90, 0) ** 1.25


def inner(X, s):
    """fianco interno: piatto da s 10.60 fino alla punta, per l'attacco del piano di coda"""
    return -X.FIN_T + .014 * max((s - 12.08) / .12, 0) ** 2


def fin(X, side, by, boom, mat):
    """deriva e testa in una pelle sola: bordo d'attacco tondo, fianchi piatti, tagliata sulla fessura del timone; sopra il timone arriva alla punta.
    Il piede sta dentro la trave e si allarga col raccordo; spessore dalla corda 1.483 x 12% del 64A012 [NR70H-570 A3-4]"""
    from exterior_parts import side_y
    sy, T = (1 if by > 0 else -1), X.FIN_T
    Q = lambda s, n, h: X.P(s, by + sy * n, h)        # n = verso l'esterno
    S = Skin()
    NOSE, MID = 7, (.25, .5, .75, 1)

    def width(s, h):
        dorsal = .72 + .28 * min(max((h - 2.56) / .44, 0), 1)                  # la pinna dorsale e' piu' sottile
        return T * lerp(dorsal, 1, ease(s, 9.60, 10.20))

    def cols(le, te):
        nose = min(.34, (te - le) * .4)
        c = [(le + nose * (1 - cos(k * pi / 12)), sin(k * pi / 12) ** .9) for k in range(NOSE)]
        return c + [(lerp(le + nose, te, t), 1.0) for t in MID]
    R, L = [], []                                     # righe dei due fianchi, dal piede in su
    for h in (2.530, 2.550, 2.575, 2.600, 2.625, 2.660, 2.720, 2.784, 2.850, 2.920, 2.982, 3.030, 3.080, 3.500, SIDE_H):
        r, l = [], []
        for s, k in cols(X.interp(X.FIN_LE, h), slit(h)):
            z = h - .050 * ease(s, 9.70, 10.10) if h == 2.530 else h
            w = width(s, h) * k
            if h < 2.62:                              # raccordo concavo con la spalla della trave, che sfuma verso la fessura e verso la pinna dorsale
                yb = side_y(X, boom, s, z if h == 2.530 else 2.53) - .001
                w += max(yb - w, 0) * (1 - (h - 2.53) / .09) ** 2 * ease(s, 9.50, 9.95)
            if h == 2.530:
                s = s - slit(h) + slit(z) if k == 1 and s > slit(h) - 1e-6 else s
            r.append(Q(s, w, z)); l.append(Q(s, -w, z))
        R.append(r); L.append(l)
    n0 = len(R[0])                                    # colonne davanti alla fessura
    # testa
    a, AFTC = slit(SIDE_H), 8
    low = cols(X.interp(X.FIN_LE, SIDE_H), a)
    s0 = low[0][0]
    bot = [(s, SIDE_H, k) for s, k in low] + [(lerp(a, 11.765, j / AFTC), under(lerp(a, 11.765, j / AFTC)), 1.0) for j in range(1, AFTC + 1)]
    tops = [lerp(10.557, 11.50, (s - s0) / (a - s0)) for s, _ in low] + [lerp(11.50, 12.196, j / AFTC) for j in range(1, AFTC + 1)]

    def crest(s):
        for (s1, h1), (s2, h2) in zip(TOP, TOP[1:]):
            if s <= s2:
                return lerp(h1, h2, max(s - s1, 0) / (s2 - s1))
        return TOP[-1][1]
    HR, HL = [], []
    levels = [("body", t) for t in (0, .13, .28, .45, .62, .80)] + [("cap", d) for d in (1, .75, .5, .27, .1, 0)]
    for kind, t in levels:
        r, l = [], []
        for j, ((sb, hb, k), st) in enumerate(zip(bot, tops)):
            rc = .060 - .032 * max(j - n0 + 1, 0) / AFTC                       # l'orlo tondo si stringe verso la punta
            ht = crest(st)
            back = .045 * max(1 - j / (n0 - 1), 0)                             # spigolo fra bordo d'attacco e dorso: raggio circa 5 cm [foto 90]
            if kind == "body":
                s, h, d = lerp(sb, st - back, t), lerp(hb, ht - rc, t), rc
            else:
                s, h, d = st - back * sqrt(1 - (1 - t) ** 2), ht - rc * t, rc * t
            g = max(j - n0 + 1, 0) / AFTC
            wl = lerp(T, .006, g)                     # sopra il timone la testa ha il suo spessore
            b = ease(h, 3.95, 4.16)
            no, ni = lerp(wl, outer(X, s), b) * k, lerp(-wl, inner(X, s), b) * k
            e = inset(d, rc, (no - ni) / 2)
            r.append(Q(s, no - e, h)); l.append(Q(s, ni + e, h))
        HR.append(r); HL.append(l)
    for rows in (R + [HR[0][:n0]], L + [HL[0][:n0]], HR, HL):
        S.grid(rows)
    S.grid([R[0], L[0]])                              # piede, dentro la trave
    S.grid([HR[-1], HL[-1]])
    S.grid([[q[n0 - 1] for q in R], [q[n0 - 1] for q in L]])                   # faccia della fessura
    S.grid([HR[0][n0 - 1:], HL[0][n0 - 1:]])
    S.grid([[q[-1] for q in HR], [q[-1] for q in HL]])
    o = S.out(X, f"Fin_{side}", mat, 35)
    import surfaces                                   # a parte: nel guscio di collisione della deriva non servono
    surfaces.join([bump(X, by, mat), stab_fillet(X, by, sy, mat)], f"FinFairing_{side}")
    return o


def bump(X, by, mat):
    """bozza sul dorso della testa attorno all'antenna [gradino di fig. 1-1, ovale di fig. 1-6: s 10.94-11.33, larga .12, alta .04]; davanti piu' ripida"""
    S, rows = Skin(), []
    n = 20
    for t in (1.0, .86, .68, .45, .22):
        z = .040 * (1 - t ** 2.2) - (.012 if t == 1 else 0)
        q = []
        for i in range(n):
            c, s_ = cos(2 * pi * i / n), sin(2 * pi * i / n)
            s = 11.10 + (.230 if c > 0 else .160) * t * c
            q.append(X.P(s, by + .060 * t * s_, 4.4995 + z - .05 * max(s - 11.25, 0)))
        rows.append(q + q[:1])
    S.grid(rows)
    S.face(*rows[-1][:-1])
    return S.out(X, "tmp_bump", mat, 50)


def stab_fillet(X, by, sy, mat):
    """raccordo concavo di 35 mm fra il fianco interno della testa e il piano di coda [foto 65, 95], attorno al bordo d'attacco e fin davanti all'equilibratore"""
    import surfaces as sf
    F = sf.Foil(X, sf.STAB[0], sf.STAB[1], sf.STAB[2], sf.STAB[3], 0.0)
    x1 = .700
    ring = F.run(x1, 0, 1, 20) + F.run(0, x1, -1, 20)[1:]
    wall = by - sy * X.FIN_T
    S, rows = Skin(), []
    for i, (s, h) in enumerate(ring):
        p, q = ring[max(i - 1, 0)], ring[min(i + 1, len(ring) - 1)]
        ds, dh = q[0] - p[0], q[1] - p[1]
        l = sqrt(ds * ds + dh * dh)
        ns, nh = dh / l, -ds / l                      # verso fuori dal profilo: si percorre dal dorso in avanti al ventre
        r = .035 - .023 * ease(s, sf.STAB[0] + .52 * sf.STAB[1], sf.STAB[0] + x1 * sf.STAB[1])
        arc = [(-r - .004, -.0015)] + [(-r + r * sin(a * pi / 10), r - r * cos(a * pi / 10)) for a in range(6)] + [(.004, r + .004)]
        rows.append([X.P(s + ns * d, wall + sy * y, h + nh * d) for y, d in arc])
    S.grid(rows)
    o = X.new_object("tmp_fillet", S.v, S.f, mat, smooth_angle=50, recalc=False)
    me = o.data                                       # foglio aperto: normali verso la fusoliera e verso l'aria
    mid = me.polygons[len(me.polygons) // 4]
    want = Vector((0, -sy, 0)) + Vector((0, 0, 1 if mid.center.z > X.P(0, 0, sf.STAB[2]).z else -1))
    if mid.normal.dot(want) < 0:
        me.flip_normals()
    return o


# ------------------------------------------------------------------ timone
def hinge_box(h, u0, u1, v0, v1, y0, y1):
    """parallelepipedo orientato come le cerniere: u lungo AFT dalla fessura, v lungo UP. (lista di 8 punti (s, y, h))"""
    c = (slit(h), h)
    return [(c[0] + AFT[0] * u + UP[0] * v, y, c[1] + AFT[1] * u + UP[1] * v) for y in (y0, y1) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]


BOX = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]


def rudder(X, side, by, mat):
    """timone in un pezzo solo dalla testa al fondo della trave, naso raggiato davanti all'asse, fondo tondo, spigolo basso anteriore raggiato
    [foto 72 e 90], lista sul bordo d'uscita [doppia linea di fig. 1-1], due feritoie per le cerniere.
    L'asse passa per i bulloni, AXIS dietro la fessura: il naso a +-25 gradi non tocca la deriva. Il vuoto orientato resta fermo, dentro gira quello animato"""
    import surfaces, details
    T, sy = X.FIN_T, (1 if by > 0 else -1)
    nose = [(.005, 0), (.007, .020), (.011, .042), (.0195, .064), (.0255, .077), (.0320, .087)]    # (dietro la fessura, |y|): girato di 25 gradi resta 2 mm dietro la fessura
    te = lambda h: X.interp(X.RUD_TE, h)
    f0, r0 = X.RUD_TE[0], .040

    def col(h, j):
        """(s, mezzo spessore) della colonna j a quota h"""
        if j < len(nose):
            return slit(h) + nose[j][0] / CO, nose[j][1] * T / .087
        t = (.5, 1.0)[j - len(nose)]
        a = slit(h) + nose[-1][0] / CO
        return lerp(a, te(h), t), lerp(T, .005, t)
    n = len(nose) + 2
    low = []                                          # fondo: dal piede della fessura all'angolo basso del bordo d'uscita [fig. 1-1]
    a = (slit(SLIT0[1]) + GAP / CO, SLIT0[1])
    m = (f0[1] - a[1]) / (f0[0] - a[0])
    for j in range(n):
        if j < len(nose):
            off = (nose[j][0] - GAP) / CO
            h = a[1] + m * off / (1 - m * K)
            h += r0 - sqrt(max(r0 ** 2 - (r0 - off) ** 2, 0)) if off < r0 else 0
            low.append([slit(h) + nose[j][0] / CO, h])
        else:
            t = (.5, 1.0)[j - len(nose)]
            low.append([lerp(low[len(nose) - 1][0], f0[0], t), lerp(low[len(nose) - 1][1], f0[1], t)])
    R, L = [], []
    Q = lambda s, n_, h: X.P(s, by + n_, h)
    for d in (0, .0035, .012, .024, .040, None, "a", "b", "top"):
        r = []
        for j in range(n):
            if d in (None, "a", "b"):
                h = {None: 2.44, "a": 2.95, "b": 3.45}[d]
                s, w = col(h, j)
            elif d == "top":
                h = 3.905
                for _ in range(4):
                    s, w = col(h, j)
                    h = 3.903 + max(s - 11.25, 0) * .1
            else:
                (s1, h1), (s2, w) = low[j], col(2.44, j)
                t = min(d / (2.44 - h1), 1)
                s, h = lerp(s1, s2, t), lerp(h1, 2.44, t)
                w = max(w - inset(d, r0, w), 0)
            r.append((s, w, h))
        R.append([Q(*q) for q in r]); L.append([Q(q[0], -q[1], q[2]) for q in r])
    S = Skin()
    for g in (R, L, [R[0], L[0]], [R[-1], L[-1]], [[q[-1] for q in R], [q[-1] for q in L]], [[q[0] for q in R], [q[0] for q in L]]):
        S.grid(g)
    axis = lambda h: (slit(h) + AFT[0] * AXIS, h + AFT[1] * AXIS)
    h0, h1 = X.P(axis(2.50)[0], by, axis(2.50)[1]), X.P(axis(3.90)[0], by, axis(3.90)[1])
    yax = (h1 - h0).normalized()
    xax = (Vector((1, 0, 0)) - yax * yax.x).normalized()
    frame = Matrix.Translation(h0) @ Matrix((xax, yax, xax.cross(yax).normalized())).transposed().to_4x4()
    o = S.out(X, "r", mat, 40, frame)
    v, f = [], []                                     # feritoie: tasche cieche sui due fianchi
    for h, ln, hh, _ in SLOTS:
        for k in (1, -1):
            f += [tuple(len(v) + i for i in q) for q in BOX]
            v += [X.P(*q) for q in hinge_box(h, -.05, ln, -hh / 2, hh / 2, by + k * POCKET, by + k * .20)]
    cut = X.new_object("tmp_cut", v, f)
    md = o.modifiers.new("cut", 'BOOLEAN')
    md.operation, md.solver, md.object = 'DIFFERENCE', 'EXACT', cut
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    o.modifiers.clear()
    o.data = me
    bpy.data.objects.remove(cut)
    for q in me.polygons:
        q.use_smooth = True
    me.set_sharp_from_angle(angle=0.70)
    if len(me.polygons) < 60 or not me.materials:
        raise RuntimeError("feritoie del timone: taglio fallito")
    rows = [[(te(h) - .010, .0030, h), (te(h) + .030, .0030, h), (te(h) + .030, -.0030, h), (te(h) - .010, -.0030, h)] for h in (2.480, 2.950, 3.430, 3.900)]
    strip = X.ruled("r", [[Q(*q) for q in r] for r in rows], mat, smooth_angle=30, frame=frame)
    o = surfaces.join([o, strip], f"Rudder_{side}")
    pivot, ax = (bpy.data.objects.new(f"Rudder_{side}_{k}", None) for k in ("hinge", "ax"))
    for e in (pivot, ax):
        e.empty_display_size = 0.15
        bpy.context.scene.collection.objects.link(e)
    pivot.matrix_world = frame
    wick = details.rudder_wick(X, side, by, bpy.data.materials["OV10_Dark"])
    ax.parent = pivot
    for c in (o, wick):
        c.parent = ax
        c.matrix_parent_inverse = Matrix.Identity(4)
    o.matrix_basis = Matrix.Identity(4)
    wick.matrix_parent_inverse = frame.inverted()
    arms(X, side, by, mat)
    return ax


def arms(X, side, by, mat):
    """bracci delle cerniere, fissi alla deriva: due guance per braccio, a filo dei fianchi del timone, piu' strette verso il bullone [foto 72, 88, 90]"""
    import gear
    v, f = [], []
    B = gear.Mesh(X)
    for i, (h, ln, _, ha) in enumerate(SLOTS):
        end = AXIS + .016 if i == 0 else ln - .025
        for k in (1, -1):
            y = lambda u: (.082 - .0052) - max(u - .032, 0) * .205 + (.0 if u > 0 else .002)      # 5 mm sotto la pelle del timone, che si assottiglia
            pts = []
            for u, z in ((-.020, 1.0), (.045, .80), (end, .46)):
                for a, yy in ((-1, POCKET + .004), (1, POCKET + .004), (1, y(u)), (-1, y(u))):
                    q = hinge_box(h, u, u, a * ha * z / 2, 0, by + k * yy, 0)[0]
                    pts.append(X.P(*q))
            o = len(v)
            v += pts
            f += [(o + r * 4 + j, o + r * 4 + (j + 1) % 4, o + r * 4 + 4 + (j + 1) % 4, o + r * 4 + 4 + j) for r in (0, 1) for j in range(4)] + [(o, o + 1, o + 2, o + 3), (o + 8, o + 11, o + 10, o + 9)]
            if i == 0:
                c = hinge_box(h, AXIS, AXIS, 0, 0, 0, 0)[0]
                B.tube((c[0], by + k * (y(AXIS) - .012), c[2]), (c[0], by + k * (y(AXIS) + .006), c[2]), .010, 10)
    # labbro nero in mezzeria che chiude la vista attraverso la fessura e sopra il timone [foto 72 e 90: nera anche controluce; forma STIMA]
    hs = [2.340 + (SIDE_H - .010 - 2.340) * i / 4 for i in range(5)]
    for rows in ([[(slit(h) + u / CO, by + n, h) for u, n in ((-.010, -.005), (.008, -.005), (.008, .005), (-.010, .005))] for h in hs],
                 [[(s, by + n, under(s) + d) for d, n in ((.006, -.0025), (-.008, -.0025), (-.008, .0025), (.006, .0025))] for s in (slit(SIDE_H) + .004, 11.50, 11.758)]):
        o = len(v)
        v += [X.P(*q) for r in rows for q in r]
        m = len(rows)
        f += [(o + r * 4 + j, o + r * 4 + (j + 1) % 4, o + r * 4 + 4 + (j + 1) % 4, o + r * 4 + 4 + j) for r in range(m - 1) for j in range(4)] + [(o, o + 1, o + 2, o + 3), tuple(o + m * 4 - 4 + j for j in (0, 3, 2, 1))]
    a = X.new_object("tmp_arms", v, f, mat, smooth_angle=30)
    import surfaces
    return surfaces.join([a, B.out("tmp_bolts", mat, 40)], f"FinHinge_{side}")


# ------------------------------------------------------------------ antenne
def warning_antenna(X, side, sy, by, mat):
    """antenna a spirale posteriore dell'AN/APR-39, sul fianco esterno della testa, rivolta 45 gradi indietro e in fuori [TACMAN fig. 17-1; foto 90, 96, 155470, 155499].
    Disco chiaro con anello rialzato, corpo tondo che diventa squadrato dove entra nella pelle. Diametro .14, posto e lunghezza STIMA"""
    c, a = Vector((12.045, .072, 4.190)), Vector((1, 1, 0)).normalized()       # (s, verso l'esterno, h)
    e, u = Vector((-a.y, a.x, 0)), Vector((0, 0, 1))
    Q = lambda q: X.P(q.x, by + sy * q.y, q.z)
    N = 24

    def ring(d, r, p=2.0, kz=1.0):
        q = []
        for i in range(N):
            co, si = cos(2 * pi * i / N), sin(2 * pi * i / N)
            m = (abs(co) ** p + abs(si) ** p) ** (-1 / p)
            q.append(Q(c + a * d + e * r * m * co + u * r * kz * m * si))
        return q + q[:1]
    rows = [ring(-.150, .030, 4, 1.8), ring(-.125, .055, 5, 1.2), ring(-.098, .068, 4), ring(-.055, .070, 2.6), ring(-.012, .070), ring(-.003, .069), ring(0, .066), ring(0, .0525), ring(-.0065, .0515)]
    S = Skin()
    S.grid(rows)
    S.face(*rows[0][:-1])
    S.face(*rows[-1][:-1])
    S.out(X, f"FinApr_{side}", mat, 40)
    D = Skin()
    D.grid([ring(-.0065, .0512), ring(-.0040, .0440), ring(-.0028, .0300)])       # incassato e appena bombato [foto 96: disco circa .10, dentro un orlo largo 1.5 cm]
    D.face(*ring(-.0028, .0300)[:-1])
    o = D.out(X, f"FinApr_disc_{side}", mat, 40)
    if (Vector(o.data.polygons[-1].normal)).dot(Q(c + a) - Q(c)) < 0:
        o.data.flip_normals()
    return o


def comm_antenna(X, side, sy, y, dark):
    """VHF-FM: pala nera con piastra in cima, sulla stessa carenatura dello stilo [CV-60 1985, 155499; alta .23, corda .20: STIMA]"""
    import gear
    pr = X.naca(.10, n=8)
    G = gear.Mesh(X)
    G.rings([[X.P(6.785 + .055 * t + (.200 - .035 * t) * x, y + (.200 - .035 * t) * z, 2.575 + .230 * t) for x, z in pr] for t in (0, 1)])
    oval = lambda k: [X.P(6.925 + copy(cos(2 * pi * i / 20), .125), y + copy(sin(2 * pi * i / 20), .030), k) for i in range(20)]
    G.rings([oval(2.803), oval(2.811)])
    return G.out(f"Antenna_whip_{side}", dark, 35)


def copy(c, r):
    """lato di un rettangolo dagli angoli tondi"""
    return r * (abs(c) ** .5) * (1 if c > 0 else -1)


def uhf_antenna(X, by, h, mat):
    """UHF sotto la trave sinistra [fig. 1-1 n. 50]: lama semplice, corda .19-.15, alta .185 [misure STIMA]. La lama con piastra in fondo di foto 72 sta solo sul 155494:
    aggiunta tarda, non va sul 155489 (rilievo T09 respinto)"""
    import gear
    pr = X.naca(.12, n=8)
    G = gear.Mesh(X)
    G.rings([[X.P(9.700 + .012 * t + (.190 - .040 * t) * x, by + (.190 - .040 * t) * z * w, h - .185 * t) for x, z in pr] for t, w in ((0, 1), (.95, 1), (1, .45))])      # fondo raccordato
    return G.out("Antenna_uhf", mat, 35)


# ------------------------------------------------------------------ piano di coda
def vortex_generators(X, F, mat):
    """due file di piastrine alternate davanti alla cerniera dell'equilibratore: sotto 36 a passo .116 [contate in foto 95 e 96; anche Cherry Point 1984, 155470],
    sopra 28 a passo circa .15 [CV-60 1985 e Nassau 1983]. Lunghe .05, alte .025, spesse .002, girate di 15 gradi a destra e a sinistra [STIMA]"""
    v, f = [], []
    x = (11.600 - F.le) / F.c
    for k, n, pitch in ((-1, 36, .116), (1, 28, .151)):
        h0 = F.at(x, k)[1]
        m = (F.at(x + .01, k)[1] - F.at(x - .01, k)[1]) / (.02 * F.c)          # pendenza della pelle
        for i in range(n):
            y = (i - (n - 1) / 2) * pitch
            a = pi / 12 * (1 if i % 2 else -1)
            o = len(v)
            for z in (-.003, .025):
                q = 1 if z < 0 else .86              # appena rastremate
                for t, w in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                    ds, dy = t * .025 * q * cos(a) - w * .001 * sin(a), t * .025 * q * sin(a) + w * .001 * cos(a)
                    v.append(X.P(11.600 + ds, y + dy, h0 + m * ds + k * z))
            f += [tuple(o + j for j in q) for q in BOX]
    return X.new_object("StabilizerVG", v, f, mat, smooth_angle=30)


def tab_rods(X, F, hinge, mat):
    """rinvii delle alette sul dorso dell'equilibratore, a |y| .90 [foto 95 e 96; stazione STIMA]: squadretta triangolare a s 11.93 e astina fino alla base dell'aletta"""
    import gear
    top = lambda s: F.at((s - F.le) / F.c, 1)[1]
    G = gear.Mesh(X)
    for y in (.90, -.90):
        G.plate([(11.900, top(11.900) - .004), (11.962, top(11.962) - .004), (11.940, top(11.930) + .062), (11.930, top(11.930) + .070), (11.920, top(11.930) + .062)], y - .005, y + .005)
        a, b = (11.930, top(11.930) + .058), (12.084, top(12.084) + .014)
        G.tube((a[0], y + .013, a[1]), (b[0], y + .013, b[1]), .006, 8)
        G.pin(a, y - .008, y + .021, .008, 8)
        G.pin(b, y + .003, y + .023, .007, 8)
        G.plate([(b[0] - .016, top(b[0] - .016) - .004), (b[0] + .016, top(b[0] + .016) - .003), (b[0] + .006, b[1] + .006), (b[0] - .006, b[1] + .006)], y + .000, y + .006)
    return G.out("ElevatorRods", mat, 35)


def balance(X, H, mat):
    """equilibratura: due piastre curve [fig. 1-1 foglio 2] larghe .085 e spesse .025, teste ovali-trapezie .14 x .12 spesse .05 con tre bulloni per faccia [foto 95 e 96].
    Nasce dietro la cerniera, sull'equilibratore: il piano fisso non ha bisogno di feritoia. Gli assi delle teste restano quelli della figura: +-0.31 dalla corda, 0.14 davanti alla cerniera"""
    import gear
    G = gear.Mesh(X)
    path = [(.050, .040), (.052, .120), (.040, .165), (.005, .215), (-.060, .262), (-.110, .292)]
    for k in (1, -1):
        q = [Vector((H[0] + a, 0, H[1] + k * b)) for a, b in path]
        rows = []
        for i, p in enumerate(q):
            d = (q[min(i + 1, len(q) - 1)] - q[max(i - 1, 0)]).normalized()
            w = Vector((-d.z, 0, d.x))
            hw = (.034, .040, .0425, .0425, .0425, .0425)[i]
            rows.append([X.P(*(p + w * hw * a + Vector((0, .0125 * b, 0)))) for a, b in ((1, .6), (.93, 1), (-.93, 1), (-1, .6), (-1, -.6), (-.93, -1), (.93, -1), (1, -.6))])
        G.rings(rows)
        c, d = Vector((H[0] - .140, 0, H[1] + k * .310)), (q[-1] - q[-2]).normalized()      # testa: piu' larga verso l'estremita' libera
        w = Vector((-d.z, 0, d.x))
        head = []
        for i in range(24):
            co, si = cos(2 * pi * i / 24), sin(2 * pi * i / 24)
            m = (abs(co) ** 2.8 + abs(si) ** 2.8) ** (-1 / 2.8)
            head.append((.060 * m * co, .062 * m * si * (1 + .13 * co * m)))
        G.rings([[X.P(*(c + d * a * z + w * b * z + Vector((0, y, 0)))) for a, b in head] for y, z in ((-.025, .87), (-.021, .96), (-.014, 1), (.014, 1), (.021, .96), (.025, .87))])
        for a, b in ((.028, .030), (.028, -.030), (-.028, 0)):
            p = c + d * a + w * b
            for y in (1, -1):
                G.tube((p.x, y * .023, p.z), (p.x, y * .031, p.z), [(0, .011), (.7, .011), (1, .008)], 8)
    return G.out("ElevatorBalance", mat, 35)


# ------------------------------------------------------------------ pannelli e rivetti (livery.py): solo texture
DOOR = (10.05, 2.78, .300, .250)                      # sportello alla radice della deriva: centro, larghezza, altezza [foto 72, 90]
HATCH = (6.45, 2.25, .350, .450 * .67, .06)           # sportello ad angoli tondi sul fianco interno della trave [foto 69: s 6.2-6.7, h 2.1-2.4; STIMA]


def panels(name, s, y, h, nrm, pitch=.027):
    """(distanza dal giunto, distanza dal rivetto, in unita' di livery.rivets: teste di 6 mm invece di 5) per travi, derive, timoni ed equilibratore, o None. Centine perpendicolari alla cerniera, longheroni paralleli [foto 72, 90, 96]:
    7 centine sulla deriva a passo .20, 10 sul timone a .15; correnti delle travi a h 2.50 e 2.20 e ordinate ogni .30, con rivetti ogni 27 mm [conteggi dalle foto, posti STIMA]"""
    import numpy as np
    far = np.full(len(s), 9.0)
    cell = lambda q, p: np.abs(q / p - np.floor(q / p) - .5) * p
    fin_, rud = name in ("Fin_L", "Fin_R"), name.startswith("Rudder_")
    if fin_ or rud:
        if abs(nrm[1]) < .5:
            return far, far
        u = (s - SLIT0[0]) * AFT[0] + (h - SLIT0[1]) * AFT[1]                  # dietro la fessura
        v = (s - SLIT0[0]) * UP[0] + (h - SLIT0[1]) * UP[1]                    # lungo la fessura
        j, r = far.copy(), far.copy()
        if rud:
            for k in range(10):
                r = np.minimum(r, np.where(u > .03, np.hypot(v - .28 - .15 * k, cell(u, pitch)), 9.0))
            for q in (.30, .92):                      # due giunti lungo l'apertura
                d = np.abs(u - (.045 + (.385 - .045) * q))
                j = np.minimum(j, np.where(h < 3.90, d, 9.0))
                r = np.minimum(r, np.hypot(np.abs(d - .012), cell(v, pitch)))
            return j, r * .8
        low = (h > 2.62) & (h < 4.02)
        for k in range(7):
            r = np.minimum(r, np.where(low & (u < -.02), np.hypot(v - .53 - .20 * k, cell(u, pitch)), 9.0))
        for q in (-.030, -.62):                       # longheroni
            r = np.minimum(r, np.where(low & (h > 2.95), np.hypot(u - q, cell(v, pitch)), 9.0))
        d = np.where((s > 10.2) & (s < 11.45), np.abs(h - 4.25), 9.0)          # giunto della testa
        j = np.minimum(j, d)
        r = np.minimum(r, np.hypot(np.abs(d - .012), cell(s, pitch)))
        d = np.where((h > 3.98) & (h < 4.46), np.abs(s - 11.72), 9.0)
        r = np.minimum(r, np.hypot(d, cell(h, pitch)))
        d = np.abs(np.maximum(np.abs(s - DOOR[0]) - DOOR[2] / 2, np.abs(h - DOOR[1]) - DOOR[3] / 2))
        j = np.minimum(j, d)
        inside = np.maximum(np.abs(s - DOOR[0]) - DOOR[2] / 2, np.abs(h - DOOR[1]) - DOOR[3] / 2)
        r = np.where(inside < 0, 9.0, r)              # dentro lo sportello non passano centine
        r = np.minimum(r, np.hypot(np.abs(inside + .012), np.where(np.abs(s - DOOR[0]) > DOOR[2] / 2 - .02, cell(h, pitch), cell(s, pitch))))
        d = np.where((s > 8.70) & (s < 9.95), np.abs(h - 2.600), 9.0)          # piede della pinna dorsale
        return j, .8 * np.minimum(r, np.hypot(d, cell(s, pitch)))
    if name.startswith("Boom_"):
        side = abs(nrm[1]) > .5
        j, r = far.copy(), far.copy()
        t = h if side else np.abs(y) - 2.20
        for q in (7.00, 7.30, 7.90, 8.15, 8.65, 8.90, 9.45, 9.75):             # le altre ordinate sono giunti: livery.JOINTS
            r = np.minimum(r, np.hypot(s - q, cell(t, pitch)))
        if side:
            for q, s0 in ((2.50, 6.95), (2.20, 7.95)):
                d = np.where((s > s0) & (s < slit(h) - .01), np.abs(h - q), 9.0)
                j = np.minimum(j, d)
                r = np.minimum(r, np.hypot(np.abs(d - .014), cell(s, pitch)))
            if nrm[1] * np.sign(np.mean(y)) < -.5:    # fianco interno
                c, z, w, hh, rr = HATCH
                a, b = np.abs(s - c) - w / 2 + rr, np.abs(h - z) - hh / 2 + rr
                e = np.hypot(np.maximum(a, 0), np.maximum(b, 0)) + np.minimum(np.maximum(a, b), 0) - rr
                j = np.minimum(j, np.abs(e))
        return j, r * .8
    if name == "Elevator" and abs(nrm[2]) > .5:       # giunto in mezzeria con doppia fila di rivetti [foto 95, 96]
        d = np.abs(y)
        return d, np.minimum(np.hypot(np.abs(d - .014), cell(s, pitch)), np.hypot(np.abs(d - .040), cell(s, pitch)))
    return None


def dark(name, s, y, h, nrm):
    """texel neri: facce della fessura e fondo delle feritoie"""
    import numpy as np
    if name.startswith("FinHinge_"):                  # il labbro
        return np.abs(np.abs(y) - 2.20) < .0055
    if not name.startswith(("Fin_", "Rudder_", "Boom_")):
        return np.zeros(len(s), bool)
    u = (s - SLIT0[0]) * AFT[0] + (h - SLIT0[1]) * AFT[1]
    v = (s - SLIT0[0]) * UP[0] + (h - SLIT0[1]) * UP[1]
    m = np.zeros(len(s), bool)
    if name.startswith("Rudder_"):
        m |= (u < .021) & (v > .02)
        m |= (h > 3.89) & (nrm[2] > .8)
        for q, ln, hh, _ in SLOTS:
            w = (q - SLIT0[1]) / CO
            m |= (np.abs(v - w) < hh / 2 + .0006) & (u < ln + .0006)
    elif -nrm[0] * AFT[0] + nrm[2] * AFT[1] > .9:     # facce rivolte alla fessura
        m |= np.abs(u) < .01
    if name.startswith("Fin_"):
        m |= (np.abs(h - under(0) - np.maximum(s - 11.255, 0) * .1) < .004) & (nrm[2] < -.8)
    return m
