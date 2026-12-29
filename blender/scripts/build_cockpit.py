"""
Abitacolo in prima persona dell'OV-10 (modello EDM separato da quello esterno). Variante D di base, A con OV10_VARIANT=A.

Uso (dopo build_exterior.py --save):
    blender --background blender/ov10d_exterior.blend --python blender/scripts/build_cockpit.py -- [--render]

Parte dagli interni del modello esterno (vasca, sedili, console, montanti) e aggiunge:
  - cruscotti con quadranti disegnati in un atlante dedicato (ov10d_cpt_panel.png)
  - lancette, orizzonte, bussola e comandi animati (argomenti in blender/cockpit_args.json)
Disposizione: OV-10D dalle fig. 1-3 e 1-5 del NATOPS NAVAIR 01-OV10D-1; OV-10A dalle fig. 1-3 e 1-5 del NAVAIR 01-60GCB-1.
"""
import bpy, os, sys, json
from math import radians, sin, cos, pi
import numpy as np
from mathutils import Vector, Matrix

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_exterior as bx
import panel_paint as pp
import cockpit_front as CF
import cockpit_dials as CD
import cockpit_controls as K
import cockpit_panels as PN

P = bx.P
VARIANT = bx.VARIANT
IS_D = VARIANT != "A"
TEX_DIR = os.path.join(bx.PROJECT, "blender", "textures")         # PNG sorgenti; nella mod vanno i DDS (tools/make_dds.py)
OUT = os.environ.get("OV10_COCKPIT_OUT") or os.path.join(bx.PROJECT, "mod", "OV-10D", "Cockpit", "Shape", "Cockpit_ov10d_open.edm")
SIZE = pp.SIZE
EYE = P(2.36, 0, 2.19)                              # occhio del pilota anteriore (quote aereo)
ARGS = []                                           # documentazione degli argomenti creati
SCREEN_POINTS = []                                  # connettori degli schermi del sensore


def note(arg, name, lo, hi, meaning):
    if not any(a["arg"] == arg for a in ARGS):
        ARGS.append(dict(arg=arg, name=name, min=lo, max=hi, meaning=meaning))


# ------------------------------------------------------------------ utilita'
def map_uv(obj, fn):
    """fn(punto mondo) -> (px, py) nell'atlante"""
    me = obj.data
    uv = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap")
    M = obj.matrix_world
    for loop in me.loops:
        px, py = fn(M @ me.vertices[loop.vertex_index].co)
        uv.data[loop.index].uv = (px / SIZE, py / pp.SIZE_Y)
    return obj


def swatch(obj, name):
    u, v = pp.swatch_uv(name)
    return map_uv(obj, lambda w: (u * SIZE, v * SIZE))


def reorigin(obj, pivot):
    pivot = Vector(pivot)
    obj.data.transform(Matrix.Translation(-pivot))
    obj.location = pivot
    bpy.context.view_layer.update()
    return obj


def join(objs, name):
    with bpy.context.temp_override(active_object=objs[0], object=objs[0], selected_objects=objs,
                                   selected_editable_objects=objs):
        bpy.ops.object.join()
    objs[0].name = objs[0].data.name = name
    return objs[0]


def spread(keys, step=90.0):
    """aggiunge chiavi intermedie: tra due chiavi mai piu' di 'step' gradi"""
    out = {}
    items = sorted(keys.items())
    for (a0, d0), (a1, d1) in zip(items, items[1:]):
        n = max(int(np.ceil(abs(d1 - d0) / step)), 1)
        for k in range(n):
            out[a0 + (a1 - a0) * k / n] = d0 + (d1 - d0) * k / n
    out[items[-1][0]] = items[-1][1]
    return out


def animate_loc(obj, arg, label, keys, axis):
    base = obj.location[axis]
    for a, d in sorted(keys.items()):
        obj.location[axis] = base + d
        obj.keyframe_insert("location", index=axis, frame=round((a + 1) * 100))
    obj.location[axis] = base
    act = obj.animation_data.action
    act.name = f"{arg}_{label}"
    for fc in act.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = 'LINEAR'
    return obj


def aft(c, d):
    """punto spostato di d metri verso il pilota (poppa = -X)"""
    return Vector(c) + Vector((-d, 0, 0))


def slab(name, c, d0, d1, y, z, color):
    """lastrina davanti al cruscotto: da d0 a d1 metri verso il pilota, estesa y/z attorno a c"""
    o = bx.obox(name, Matrix.Translation(Vector(c)), (-d1, -d0), y, z, MAT)
    swatch(o, color)
    return reorigin(o, c)


def disc(name, c, d0, d1, R, n=40):
    c = Vector(c)
    verts = [c + Vector((-d, R * cos(2 * pi * i / n), R * sin(2 * pi * i / n))) for d in (d0, d1) for i in range(n)]
    faces = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    faces += [tuple(range(n)), tuple(n + i for i in reversed(range(n)))]
    return reorigin(bx.new_object(name, verts, faces, MAT), c)


# ------------------------------------------------------------------ parti in rilievo
# Durante il disegno dell'atlante ogni interruttore, spia e manopola viene anche registrato (in pixel dell'atlante);
# build_details() li ricostruisce come geometria sul pannello a cui appartengono.
FEAT = []                                           # (tipo, pixel..., parametri)
RAISED = []                                         # (x0, y0, x1, y1 in pixel, spessore): pannelli che sporgono dalla lastra
WELL = 0.005                                        # quadranti arretrati rispetto alla lastra [STIMA]
GLASS = {}                                          # tag -> [(centro, raggio)] dei vetrini
REGIONS = []                                        # dict(name, x0, y0, x1, y1, k, O, right, up, n)


def sw(img, cx, cy, label, cell=3, up=True, sc=1.0):
    pp.switch(img, cx, cy, label, cell, up, sc, lever=False)
    FEAT.append(("sw", cx, cy, up, 20.0 * sc))


def lampf(img, x0, y0, x1, y1, label, color, cell=3):
    if label:                                       # scritta grande quanto la spia permette (prima era illeggibile)
        fit = min(0.86 * (x1 - x0) / (4.3 * len(label)), 0.50 * (y1 - y0) / 7.0)
        cell = min(cell, fit)
    pp.lamp(img, x0, y0, x1, y1, label, color, cell)
    FEAT.append(("lamp", (x0 + x1) / 2, (y0 + y1) / 2, x0, y0, x1, y1))


def raised(x0, y0, x1, y1, h):
    RAISED.append((x0, y0, x1, y1, h))


def lift_at(x, y):
    return max((q[4] for q in RAISED if q[0] <= x <= q[2] and q[1] <= y <= q[3]), default=0.0)


def well(key, R):
    """profondita' del quadrante; l'orizzonte e' piu' fondo perche' dentro c'e' la sfera"""
    return 0.002 + 0.95 * R * 0.30 if key == "ADI" else WELL


def region(name, x0, y0, w, h, k, O, right=(0, -1, 0), up=(0, 0, 1), n=(-1, 0, 0)):
    REGIONS.append(dict(name=name, x0=x0, y0=y0, x1=x0 + w, y1=y0 + h, k=k, O=Vector(O), right=Vector(right),
                        up=Vector(up), n=Vector(n)))


class Acc:
    """accumula solidi chiusi in coordinate locali del pannello (r a destra, u in alto, d verso il pilota), in metri"""

    def __init__(self, reg):
        self.reg, self.verts, self.faces, self.uvs = reg, [], [], []
        self.lift = 0.0                             # quota del pannello rialzato su cui poggia il pezzo

    def add(self, pts, faces, uv, M=None):
        """uv: nome di un campione di colore oppure una lista di pixel dell'atlante, una coppia per vertice"""
        g = self.reg
        base = len(self.verts)
        for p in pts:
            p = Vector(p)
            if M is not None:
                p = M @ p
            self.verts.append(g["O"] + g["right"] * p.x + g["up"] * p.y + g["n"] * (p.z + self.lift))
        if isinstance(uv, str):
            u, v = pp.swatch_uv(uv)
            uv = [(u * SIZE, v * SIZE)] * len(pts)
        self.uvs += list(uv)
        self.faces += [tuple(base + i for i in f) for f in faces]

    def revolve(self, c, profile, uv, n=20, closed=False, M=None, phase=0.0):
        """profile: [(raggio, profondita')...] attorno all'asse uscente dal pannello in c=(r, u).
        closed: il profilo e' un anello chiuso (ghiera); altrimenti deve partire e finire sull'asse."""
        pts, faces = [], []
        m = len(profile)
        for rr, d in profile:
            for i in range(n):
                a = 2 * pi * i / n + phase
                pts.append((c[0] + rr * cos(a), c[1] + rr * sin(a), d))
        for j in range(m if closed else m - 1):
            k = (j + 1) % m
            for i in range(n):
                i2 = (i + 1) % n
                if profile[j][0] < 1e-9 and profile[k][0] < 1e-9:
                    continue
                if profile[j][0] < 1e-9:
                    faces.append((j * n, k * n + i2, k * n + i))
                elif profile[k][0] < 1e-9:
                    faces.append((j * n + i, j * n + i2, k * n))
                else:
                    faces.append((j * n + i, j * n + i2, k * n + i2, k * n + i))
        self.add(pts, faces, uv, M)

    def box(self, r0, r1, u0, u1, d0, d1, uv, front_px=None, chamfer=0.0):
        c = chamfer
        pts = [(r0, u0, d0), (r1, u0, d0), (r1, u1, d0), (r0, u1, d0),
               (r0, u0, d1 - c), (r1, u0, d1 - c), (r1, u1, d1 - c), (r0, u1, d1 - c)]
        faces = [(0, 3, 2, 1), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
        self.add(pts, faces, uv)
        top = [(r0 + c, u0 + c, d1), (r1 - c, u0 + c, d1), (r1 - c, u1 - c, d1), (r0 + c, u1 - c, d1)]
        if c > 0:
            self.add(pts[4:] + top, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], uv)
        self.add(top, [(0, 1, 2, 3)], front_px if front_px else uv)

    def pierced(self, box, holes, d, ch, notch=()):
        """pannello rialzato con finestre rettangolari passanti e intagli nel bordo sinistro (box, holes e notch in pixel)"""
        from mathutils.geometry import tessellate_polygon
        g, k, q = self.reg, self.reg["k"], ch * self.reg["k"]
        loc = lambda p, z: ((p[0] - g["x0"]) / k, (p[1] - g["y0"]) / k, z)
        rect = lambda b: [(b[0], b[1]), (b[2], b[1]), (b[2], b[3]), (b[0], b[3])]
        out, hs = rect(box), [rect(h) for h in holes]
        for _, a, x, b in sorted(notch, key=lambda h: -h[3]):
            out += [(box[0], b), (x, b), (x, a), (box[0], a)]
        N, inn = len(out), []                       # contorno interno: ogni lato rientra di q
        for i in range(N):
            (ax, ay), (bx_, by), (cx, cy) = out[i - 1], out[i], out[(i + 1) % N]
            s = lambda v: (v > 0) - (v < 0)
            inn.append((bx_ - q * (s(by - ay) + s(cy - by)), by + q * (s(bx_ - ax) + s(cx - bx_))))
        for loop, z, px in ((inn, d, True), (out, 0.0, False)):
            pts = loop + [p for h in hs for p in h]
            tri = tessellate_polygon([[Vector((*p, 0)) for p in lp] for lp in [loop] + hs])
            self.add([loc(p, z) for p in pts], [tuple(t) for t in tri], pts if px else "bezel")
        ring4 = lambda a, b: (a + b, [(i, (i + 1) % len(a), len(a) + (i + 1) % len(a), len(a) + i) for i in range(len(a))])
        self.add(*ring4([loc(p, 0.0) for p in out], [loc(p, d - ch) for p in out]), "bezel")
        self.add(*ring4([loc(p, d - ch) for p in out], [loc(p, d) for p in inn]), "bezel")
        for h in hs:
            self.add(*ring4([loc(p, 0.0) for p in h], [loc(p, d) for p in h]), "black")

    def build(self, name):
        if not self.faces:
            return None
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata([tuple(v) for v in self.verts], [], self.faces)
        uv = mesh.uv_layers.new(name="UVMap")
        for loop in mesh.loops:
            px, py = self.uvs[loop.vertex_index]
            uv.data[loop.index].uv = (px / SIZE, py / pp.SIZE_Y)
        import bmesh
        bm = bmesh.new()
        bm.from_mesh(mesh)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=2e-5)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        seen = set()                                # pezzi aperti (targhette, tagli delle viti, cifre): Blender non sa qual e' il davanti, DCS non disegna il dietro
        for f0 in bm.faces:
            if f0 in seen:
                continue
            isl, st = [], [f0]
            seen.add(f0)
            while st:
                f_ = st.pop()
                isl.append(f_)
                for e in f_.edges:
                    for h_ in e.link_faces:
                        if h_ not in seen:
                            seen.add(h_)
                            st.append(h_)
            if any(e.is_boundary for f_ in isl for e in f_.edges) and sum(f_.calc_area() * f_.normal.dot(self.reg["n"]) for f_ in isl) < 0:
                bmesh.ops.reverse_faces(bm, faces=isl)
        bm.to_mesh(mesh)
        bm.free()
        mesh.validate()
        for p in mesh.polygons:
            p.use_smooth = True
        mesh.set_sharp_from_angle(angle=radians(35))
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        mesh.materials.append(MAT)
        return obj


def bezel(acc, c, R, w=WELL, hub=True, corner=()):
    """strumento incassato: flangia, ghiera bassa e svasata che scende fino al quadrante, viti, mozzo delle lancette"""
    if R > 0.022:                                   # flangia quadrata con gli angoli tagliati
        q, e, d = R * 1.05, R * 0.70, 0.0022
        oc = [(q, -e), (q, e), (e, q), (-e, q), (-q, e), (-q, -e), (-e, -q), (e, -q)]
        ring = [(c[0] + R * 0.99 * cos(radians(45 * i - 22.5)), c[1] + R * 0.99 * sin(radians(45 * i - 22.5))) for i in range(8)]
        oc = [(c[0] + x, c[1] + y) for x, y in oc]
        inn = [(c[0] + (x - c[0]) * 0.985, c[1] + (y - c[1]) * 0.985) for x, y in oc]
        pts = [(x, y, 0.0) for x, y in oc] + [(x, y, d - 0.0006) for x, y in oc] + [(x, y, d) for x, y in inn] + [(x, y, d) for x, y in ring]
        acc.add(pts, [(b * 8 + i, b * 8 + (i + 1) % 8, b * 8 + 8 + (i + 1) % 8, b * 8 + 8 + i) for b in range(3) for i in range(8)], "bezel")
    acc.revolve(c, [(R * 1.02, 0.0), (R * 1.02, 0.0034), (R * 1.00, 0.0042), (R * 0.965, 0.0042), (R * 0.945, 0.0030), (R * 0.885, -w),
                    (R * 0.93, -w), (R * 0.93, 0.0)], "bezel", n=48, closed=True)
    for q in range(4):
        if q in corner:                             # li' c'e' una manopola
            continue
        a = radians(45 + 90 * q)
        sc = (c[0] + R * 1.16 * cos(a), c[1] + R * 1.16 * sin(a))
        acc.revolve(sc, [(0, 0.0), (0.0021, 0.0), (0.0021, 0.0012), (0.0014, 0.0018), (0, 0.0018)], "metal", n=8)
    if hub:
        acc.revolve(c, [(0, 0.0030 - w), (R * 0.085, 0.0030 - w), (R * 0.085, 0.0044 - w), (R * 0.05, 0.0050 - w), (0, 0.0050 - w)], "knob", n=14)


def toggle(acc, c, up, rb):
    """interruttore a levetta: dado esagonale, collare, levetta inclinata di 20 gradi"""
    rb = min(max(rb, 0.0042), 0.0062)
    acc.revolve(c, [(0, 0.0), (rb, 0.0), (rb, 0.0022), (rb * 0.62, 0.0022), (rb * 0.62, 0.0045), (0, 0.0045)], "metal", n=6)
    M = Matrix.Translation(Vector((c[0], c[1], 0.003))) @ Matrix.Rotation(radians(-20 if up else 20), 4, 'X') \
        @ Matrix.Translation(Vector((-c[0], -c[1], -0.003)))
    acc.revolve(c, [(0, 0.003), (rb * 0.30, 0.003), (rb * 0.42, 0.0150), (rb * 0.46, 0.0178), (rb * 0.30, 0.0192), (0, 0.0194)],
                "metal", n=10, M=M)


def knob3d(acc, c, r, col="knob", skirt=True):
    """manopola zigrinata con gonna e indice bianco"""
    r = min(max(r, 0.0040), 0.014)
    H_ = min(0.014, r * 1.5)
    if skirt:
        acc.revolve(c, [(0, 0.0), (r * 1.15, 0.0), (r * 1.12, 0.0022), (0, 0.0024)], "knob", n=20)
    n, pts = 36, []
    for d, f in ((0.0020, 0.98), (H_ * 0.90, 0.88), (H_, 0.80)):
        pts += [(c[0] + r * f * (1.0 if i % 3 else 0.88) * cos(2 * pi * i / n), c[1] + r * f * (1.0 if i % 3 else 0.88) * sin(2 * pi * i / n), d) for i in range(n)]
    faces = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in (0, 1) for i in range(n)] + [tuple(range(2 * n, 3 * n))]
    acc.add(pts, faces, col)
    acc.box(c[0] - r * 0.07, c[0] + r * 0.07, c[1] + r * 0.10, c[1] + r * 0.72, H_, H_ + 0.0004, "white" if col == "knob" else "black")


def frame(acc, r0, r1, u0, u1, wd, d, uv="bezel"):
    """cornice rettangolare in rilievo: quattro listelli larghi wd e alti d"""
    acc.box(r0, r1, u0, u0 + wd, 0.0, d, uv, chamfer=min(d, wd) * 0.3)
    acc.box(r0, r1, u1 - wd, u1, 0.0, d, uv, chamfer=min(d, wd) * 0.3)
    acc.box(r0, r0 + wd, u0 + wd, u1 - wd, 0.0, d, uv, chamfer=min(d, wd) * 0.3)
    acc.box(r1 - wd, r1, u0 + wd, u1 - wd, 0.0, d, uv, chamfer=min(d, wd) * 0.3)


def dzus(acc, c):
    """fermo a quarto di giro: testa bombata con taglio"""
    acc.revolve(c, [(0, 0.0), (0.0042, 0.0), (0.0042, 0.0006), (0.0030, 0.0014), (0, 0.0016)], "metal", n=12)
    acc.box(c[0] - 0.0028, c[0] + 0.0028, c[1] - 0.0004, c[1] + 0.0004, 0.0015, 0.0018, "black")


def wear_marks():
    """dove il panello si consuma: (tipo, x, y, raggio) attorno a viti, interruttori, manopole; ("box", x0, y0, x1, y1) i bordi dei pannelli"""
    kind = {"sw": "tog", "tog": "tog", "knob": "knob", "scallop": "knob", "selector": "knob", "small": "knob", "dome": "", "screw": "screw", "phil": "screw", "tognut": "tog", "button": "knob", "key": "tog", "pull": "knob", "bar": "knob", "dial": "knob", "fluted": "knob", "pullknob": "knob", "cross": "tog", "breaker": "screw"}
    out = []
    for f in FEAT:
        t = kind.get(f[0])
        if t:
            g = next((q for q in REGIONS if q["x0"] <= f[1] <= q["x1"] and q["y0"] <= f[2] <= q["y1"]), None)
            r = f[3] if f[0] in ("knob", "scallop", "selector", "small", "screw", "phil", "button", "tognut", "pull", "bar", "dial", "fluted", "pullknob", "breaker") else 0.0055 * (g["k"] if g else 4000)
            out.append([t, f[1], f[2], r])
    return out + [["box", *q[:4]] for q in RAISED]


def build_details():
    for g in REGIONS:
        acc = Acc(g)
        k = g["k"]
        w, h = (g["x1"] - g["x0"]) / k, (g["y1"] - g["y0"]) / k
        if g["name"].startswith("Flir"):            # cornice sporgente attorno al tubo catodico, come in paint_extras()
            frame(acc, 0.03 * w - 0.004, 0.97 * w + 0.004, CRT0 * h - 0.004, 0.97 * h + 0.004, 0.009, 0.011)
        elif g["name"] == "pedestal":
            frame(acc, 0.0, w, 0.0, h, 0.0025, 0.003)
        elif g["name"].startswith("console"):       # guide tra un pannello e l'altro, fermi ai quattro angoli di ognuno
            for u0, u1, title in g["cuts"]:
                if title in PN.DZUS:
                    for cr in ((0.006, u0 + 0.0065), (w - 0.006, u0 + 0.0065), (0.006, u1 - 0.0065), (w - 0.006, u1 - 0.0065)):
                        acc.lift = lift_at(g["x0"] + cr[0] * k, g["y0"] + cr[1] * k)
                        dzus(acc, cr)
                    acc.lift = 0.0
        elif g["name"] == "heat":
            for cr in ((0.006, 0.006), (w - 0.006, 0.006), (0.006, h - 0.006), (w - 0.006, h - 0.006)):
                dzus(acc, cr)
        for x0, y0, x1, y1, d in RAISED:            # pannelli e apparati che sporgono, con la grafica sulla faccia
            if g["x0"] <= (x0 + x1) / 2 <= g["x1"] and g["y0"] <= (y0 + y1) / 2 <= g["y1"]:
                ch_ = min(0.0012, d * 0.4)
                q = ch_ * k
                holes = [h_ for h_ in K.HOLES if x0 < (h_[0] + h_[2]) / 2 < x1 and y0 < (h_[1] + h_[3]) / 2 < y1]
                notch = [h_ for h_ in K.NOTCH if h_[0] == x0 and y0 < h_[1] < h_[3] < y1]
                if holes or notch:
                    acc.pierced((x0, y0, x1, y1), holes, d, ch_, notch)
                else:
                    acc.box((x0 - g["x0"]) / k, (x1 - g["x0"]) / k, (y0 - g["y0"]) / k, (y1 - g["y0"]) / k, 0.0, d, "bezel",
                            front_px=[(x0 + q, y0 + q), (x1 - q, y0 + q), (x1 - q, y1 - q), (x0 + q, y1 - q)], chamfer=ch_)
        for i_, f in enumerate(FEAT):
            if not (g["x0"] <= f[1] <= g["x1"] and g["y0"] <= f[2] <= g["y1"]):
                continue
            c = ((f[1] - g["x0"]) / k, (f[2] - g["y0"]) / k)
            acc.lift = lift_at(f[1], f[2])
            if K.feature(acc, f, c, k, K.BIND.get(i_)):
                pass
            elif f[0] == "ring":                    # quadrantino senza incasso: ghiera e lancetta a riposo
                rr = f[3] / k
                if len(f) > 5:                      # strumento a se': corpo cilindrico e quadrante
                    acc.revolve(c, [(0, -0.022), (rr * 0.9, -0.022), (rr * 1.10, -0.016), (rr * 1.10, 0.0), (0, 0.0)], "black", n=32)
                    acc.add([(c[0] + rr * 0.94 * cos(2 * pi * i / 32), c[1] + rr * 0.94 * sin(2 * pi * i / 32), 0.0006) for i in range(32)], [tuple(range(32))],
                            [(f[1] + f[3] * 0.94 * cos(2 * pi * i / 32), f[2] + f[3] * 0.94 * sin(2 * pi * i / 32)) for i in range(32)])
                acc.revolve(c, [(rr * 1.10, 0.0), (rr * 1.10, 0.0030), (rr * 1.02, 0.0038), (rr * 0.92, 0.0012), (rr * 0.92, 0.0)], "bezel", n=32, closed=True)
                M = Matrix.Translation(Vector((c[0], c[1], 0))) @ Matrix.Rotation(radians(-(f[4] or 0)), 4, 'Z')
                if f[4] is not None:                # None = lancetta animata, costruita altrove
                    acc.add([(-rr * 0.05, -rr * 0.15, 0.0012), (rr * 0.05, -rr * 0.15, 0.0012), (rr * 0.02, rr * 0.75, 0.0012), (-rr * 0.02, rr * 0.75, 0.0012)],
                        [(0, 1, 2, 3)], "white", M=M)
            elif f[0] == "frame":
                a_ = [(q - o) / k for q, o in zip(f[3:7], (g["x0"], g["x0"], g["y0"], g["y0"]))]
                frame(acc, *a_, *(f[7:9] or (0.0022, 0.0022)))
            elif f[0] == "sw":
                toggle(acc, c, f[3], f[4] / k)
            elif f[0] == "knob":
                knob3d(acc, c, f[3] / k, f[4] if len(f) > 4 else "knob")
            elif f[0] in CF.KINDS:
                CF.feature(acc, f, c, k)
            elif f[0] in CD.KINDS:
                CD.feature(acc, f, c, k)
            elif f[0] == "lamp":
                x0, y0, x1, y1 = f[3:7]
                px = [(x0 + 3, y0 + 3), (x1 - 3, y0 + 3), (x1 - 3, y1 - 3), (x0 + 3, y1 - 3)]
                acc.box((x0 - g["x0"]) / k, (x1 - g["x0"]) / k, (y0 - g["y0"]) / k, (y1 - g["y0"]) / k, 0.0, 0.0022,
                        "black", front_px=px, chamfer=0.0005)
            acc.lift = 0.0
        for key, (u, v, R) in g.get("layout", {}).items():
            bezel(acc, (u, v), R, well(key, R), hub=key not in ("ADI", "HSI"), corner=(2,) if key in ("ALT", "G") else (2, 3) if key == "RALT" and g["name"] == "panel_front" else ())
            CD.dial_details(acc, key, (u, v), R, well(key, R), g["name"] == "panel_front")
        acc.build("Detail_" + g["name"])


# ------------------------------------------------------------------ strumenti
def gauge(title, labels, args, a0=-135.0, sweep=270.0, nmin=5, title2="", red=None, lengths=(0.80, 0.52), keys=None):
    return dict(title=title, labels=labels, args=args, a0=a0, sweep=sweep, nmin=nmin, title2=title2, red=red,
                lengths=lengths, keys=keys)


# Scale e limiti: NATOPS NAVAIR 01-60GCB-1 (ott. 1980), fig. 1-29/1-30 e Sezione I parte 2 (reference/natops_cockpit.md).
# OV-10D: i quadranti di fig. 1-27 sono in CD.SCALES, non lineari; le altre scale restano lineari fra gli estremi reali [semplificazione].
# OV-10D: NATOPS NAVAIR 01-OV10D-1 fig. 1-27 (coppia "LB-FT X 100" fino a 35, limite militare 3282 lb ft e 1108 C).
TQ_MAX = 3500.0 if IS_D else 2500.0
ENG = dict(
    TQ=gauge("TORQUE", ["0", "5", "10", "15", "20", "25", "30", "35"] if IS_D else ["0", "5", "10", "15", "20", "25"], None,
             red=(3282.0 if IS_D else 2200.0) / TQ_MAX),
    RPM=gauge("% RPM", ["0", "20", "40", "60", "80", "100", "120"], None, red=101.0 / 120.0),
    TIT=gauge("TIT", ["0", "2", "4", "6", "8", "10", "12"], None, red=(1108.0 if IS_D else 1004.0) / 1200.0))
T = {
    "ASI":   gauge("KNOTS", ["40", "100", "160", "220", "280", "340", "400"], [100], 20, 310, 6, red=310.0 / 360.0),
    "ALT":   gauge("ALT", [str(i) for i in range(10)] + [""], [101], 0, 360, title2="FEET"),
    "VSI":   gauge("VERT SPEED", ["6", "4", "2", "0", "2", "4", "6"], [103], -260, 340, 2, title2="1000 FT/MIN",      # migliaia di piedi al minuto [ND 1-33: "calibrated from 0 to 6000 feet per minute"]; parole e posto della scritta STIMA
                   keys={-1: -260, 0: -90, 1: 80}),
    "TURN":  gauge("", ["L", "", "R"], [121], -30, 60, 2, keys={-1: -30, 0: 0, 1: 30}),
    "RALT":  gauge("RAD ALT", ["0", "5000"], [107], CD.RALT_A[0], CD.RALT_A[-1] - CD.RALT_A[0], 2, lengths=(0.72, 0.5)),      # non lineare: scala in cockpit_dials.py
    "CLOCK": gauge("", ["12"] + [str(i) for i in range(1, 12)] + [""], [125, 124], 0, 360, lengths=(0.80, 0.50)),
    "TQ_L":  dict(ENG["TQ"], args=[110]), "TQ_R": dict(ENG["TQ"], args=[111]),
    "RPM_L": dict(ENG["RPM"], args=[112]), "RPM_R": dict(ENG["RPM"], args=[113]),
    "EGT_L": dict(ENG["TIT"], args=[114]), "EGT_R": dict(ENG["TIT"], args=[115]),
    "OIL":   gauge("OIL PSI", ["0", "50", "100", "150", "200"], [118, 119], lengths=(0.80, 0.80)),
    "FUEL":  gauge("FUEL", ["0", "3", "6", "9", "12", "15", "18"], [120], nmin=3, title2="LBS X 100"),      # "pounds x 100", 1750 lb al pieno [1-21]; fondo scala 1800 STIMA
    "G":     gauge("G", ["-4", "-2", "0", "2", "4", "6", "8", "10"], [126], -160, 320, 2),
    "AOA":   gauge("AOA", ["0", "10", "20", "30"], [129], CD.AOA_A0, 270, 5),
    "TRIM":  gauge("ELEV TRIM", ["DN", "0", "UP"], [139], -60, 120, 4, keys={-1: -60, 0: 0, 1: 60}),
    "FLAP":  gauge("", ["UP", "", "1/2", "", "DN"], [128], -60, 120, 1),
}
MEANING = {100: "anemometro 40..400 kt", 101: "altimetro, lancetta e tamburo delle centinaia (un giro = 1000 ft)",
           102: "altimetro, tamburo delle migliaia (un giro = 10000 ft)", 103: "variometro -6000..+6000 ft/min",
           104: "orizzonte: beccheggio -1..1", 105: "orizzonte: rollio -1..1 = -180..180 gradi",
           106: "bussola BDHI 0..1 = 0..360 gradi", 107: "radar altimetro, frazione della corsa della lancetta (scala non lineare 0..5000 ft)", 110: "coppia motore sinistro 0..%d lb ft" % TQ_MAX,
           111: "coppia motore destro 0..%d lb ft" % TQ_MAX, 112: "giri motore sinistro 0..120 %", 113: "giri motore destro 0..120 %",
           114: "temperatura ingresso turbina sinistra 0..1200 C", 115: "temperatura ingresso turbina destra 0..1200 C",
           118: "pressione olio sinistro 0..200 psi", 119: "pressione olio destro 0..200 psi",
           120: "quantita' carburante 0..1800 lb",
           121: "virosbandometro, lancetta", 124: "orologio ore", 125: "orologio minuti", 126: "accelerometro -4..10 g",
           128: "indicatore flap 0 = UP, 1 = DOWN", 129: "angolo d'attacco 0..30 unita'",
           130: "leva carrello 0 = su, 1 = giu'",
           132: "barra: beccheggio (+1 = a cabrare)", 133: "barra: rollio (+1 = a destra)",
           134: "manetta sinistra", 135: "manetta destra", 136: "leva condizione sinistra",
           137: "leva condizione destra", 138: "pedaliera (-1 = piede sinistro avanti)",
           139: "indicatore trim di profondita' -1 = picchiare, +1 = cabrare"}
# Cruscotto anteriore: posizioni misurate sulla fig. 1-3 del NATOPS (pag. 1-6), come frazioni di larghezza (u, da
# sinistra) e altezza (v, dal basso) del pannello; diametro come frazione della larghezza. Larghezza 0.70 m [STIMA dalla
# figura: radio UHF larga 0.21 del cruscotto e strumenti 0.108, cioe' 146 mm (pannello standard da 5.75 pollici) e 79 mm (custodia da
# 3 1/8); 0.70 e' anche quanto passa fra i bordi della nostra vasca]. Altezza 0.27 m: rapporto 0.386, nella figura 0.36.
FW, FH = 0.70, 0.27


def F(u, v, d):
    return (u * FW, v * FH, d * FW * 0.5)


# Diametri dalla fig. 1-3 (pixel della figura / larghezza del cruscotto): flangia 0.112 per i quattro strumenti grandi,
# 0.080 per i medi, 0.069 per quelli dei motori.
FRONT = dict(tag="front", s=1.634, yl=0.35, h0=1.69, W=FW, H=FH, k=5800.0, px=(0, 1690), layout={
    "AOA": F(0.292, 0.83, 0.076), "G": F(0.292, 0.58, 0.076), "CLOCK": F(0.292, 0.32, 0.076),
    "ASI": F(0.393, 0.645, 0.108), "ADI": F(0.508, 0.645, 0.108), "ALT": F(0.393, 0.325, 0.108), "HSI": F(0.508, 0.325, 0.108),
    "TURN": F(0.612, 0.82, 0.076), "VSI": F(0.612, 0.58, 0.076), "RALT": F(0.618, 0.325, 0.090),
    "TQ_L": F(0.705, 0.765, 0.064), "TQ_R": F(0.780, 0.765, 0.064), "RPM_L": F(0.705, 0.55, 0.064), "RPM_R": F(0.780, 0.55, 0.064),
    "EGT_L": F(0.705, 0.335, 0.064), "EGT_R": F(0.780, 0.335, 0.064), "FUEL": F(0.855, 0.335, 0.064), "OIL": F(0.930, 0.335, 0.064),
    "TRIM": F(0.165, 0.20, 0.052), "FLAP": F(0.080, 0.19, 0.075)})
# Piantana centrale sotto il cruscotto (fig. 1-3): larga circa 0.19 della larghezza del pannello.
PED = dict(u0=0.395, u1=0.605, drop=0.24, k=2700.0, px=(40, 3330))
# Cruscotto posteriore (osservatore): fig. 1-5 del NATOPS (pag. 1-8). Solo altimetro, orizzonte, anemometro, BDHI,
# orologio e i due indicatori di coppia: l'osservatore non ha giri, temperatura, variometro ne' virosbandometro.
RW, RH = (0.68, 0.27) if IS_D else (0.60, 0.22)       # D: come davanti, dall'ICS largo 0.18 della fila bassa [STIMA]


def FR(u, v, d):
    return (u * RW, v * RH, d * RW * 0.47)


REAR = dict(tag="rear", s=2.854, yl=RW / 2, h0=1.88, W=RW, H=RH, k=5250.0, px=(0, CD.B + 20), layout={
    "ALT": FR(0.14, 0.43, 0.13), "ADI": FR(0.29, 0.42, 0.14), "ASI": FR(0.48, 0.37, 0.14), "HSI": FR(0.64, 0.37, 0.14),
    "CLOCK": FR(0.48, 0.84, 0.07), "TQ_L": FR(0.77, 0.27, 0.08), "TQ_R": FR(0.87, 0.27, 0.08)} if not IS_D else {
    # OV-10D fig. 1-5: la meta' sinistra e' del sensore (schermo video, pannelli FLIR, laser e inseguitore); a destra
    # orologio, anemometro, radar altimetro, BDHI, altimetro, orizzonte e i due indicatori di temperatura turbina.
    # Posizioni lette sulla figura: u = (x - 330) / 535, v = (497 - y) / 239 in pixel della pagina a 150 punti per pollice.
    "CLOCK": FR(0.546, 0.462, 0.066), "ASI": FR(0.542, 0.225, 0.110), "RALT": FR(0.672, 0.500, 0.092), "HSI": FR(0.668, 0.222, 0.114),
    "ALT": FR(0.790, 0.376, 0.108), "ADI": FR(0.912, 0.364, 0.110), "EGT_L": FR(0.780, 0.130, 0.060), "EGT_R": FR(0.912, 0.130, 0.060)})
# Sagoma del cruscotto posteriore D [fig. 1-5]: blocco del sensore alto a sinistra, quello degli strumenti piu' basso a destra.
def rear_outline():
    arc = lambda cx, cy, r, a0, a1, n=6: [((cx + r * cos(radians(a0 + (a1 - a0) * i / n))) / RW, (cy + r * sin(radians(a0 + (a1 - a0) * i / n))) / RH) for i in range(n + 1)]
    r, st, tp = 0.020, 0.474 * RW, 0.745 * RH
    return [(0.0, 0.0), (1.0, 0.0)] + arc(RW - 0.030, tp - 0.030, 0.030, 0, 90) + arc(st + r, tp + r, r, 270, 180) + arc(st - 0.012, RH - 0.012, 0.012, 0, 90) + arc(r, RH - r, r, 90, 180)
# OV-10D, sopra il cruscotto anteriore (fig. 1-3): schermo FLIR del pilota al centro, a sinistra il pannello AN/ALE-39 con
# LASER ENABLE, FLIR COMMAND e MASTER ARMAMENT, a destra il pannello di controllo delle armi.
# (nome, u0, u1, v0, v1 in frazioni del cruscotto, angolo nell'atlante). Dimensioni [STIMA: la figura non e' quotata].
EK = 4000.0
CRT0 = 0.225                                         # bordo basso del tubo del pilota: sotto restano libere le scritte BRT e CONT, che la cornice copriva
RAISED_EXTRA = 0.012                                 # i pannelli sopra il cruscotto sporgono verso il pilota [fig. 1-3; misura STIMA]
EU = lambda u: (0.62 * u + 0.04) / FW                # stesse posizioni in metri di quando il cruscotto era largo 0.62
EXTRAS = (("FlirDisplay_front", EU(0.40), EU(0.62), 1.03, 1.45, (20, 1040)), ("AlePanel_front", EU(0.15), EU(0.39), 1.045, 1.325, (640, 1040)),
          ("WeaponsPanel_front", EU(0.63), EU(0.87), 1.045, 1.325, (1300, 1040))) if IS_D else ()


def crt(img, x0, y0, x1, y1, m=0.10):
    """schermo a tubo catodico spento, verde scuro. Il reticolo lo disegna FLIR/flir_page.lua: dipinto qui si vedeva anche a sensore spento"""
    pp.rect(img, x0, y0, x1, y1, (0.16, 0.16, 0.16), border=4, bcolor=(0.45, 0.45, 0.44))
    w, h = x1 - x0, y1 - y0
    a0, b0, a1, b1 = x0 + w * m, y0 + h * m, x1 - w * m, y1 - h * m
    pp.rect(img, a0, b0, a1, b1, (0.03, 0.08, 0.05), border=3, bcolor=(0.02, 0.02, 0.02))


def knob(img, cx, cy, r, label="", cell=2, color="knob"):
    pp.circle(img, cx, cy, r * 1.25, (0.06, 0.06, 0.062))
    for a in range(-135, 136, 45):
        pp.ray(img, cx, cy, a, r * 1.32, r * 1.52, r * 0.07)
    FEAT.append(("knob", cx, cy, r, color))
    if label:
        pp.text(img, cx, cy - r * 1.55 - 5 * cell, label, cell * 1.3)


def paint_extras(img):
    amber, red, green = (0.85, 0.62, 0.08), (0.70, 0.06, 0.05), (0.10, 0.45, 0.12)
    for name, u0, u1, v0, v1, (x0, y0) in EXTRAS:
        x0, y0, EK_ = CF.EXTRA_PX.get(name, (x0, y0, EK))
        w, h = (u1 - u0) * FW * EK_, (v1 - v0) * FH * EK_
        X = lambda f: x0 + f * w
        Y = lambda f: y0 + f * h
        pp.rect(img, x0, y0, x0 + w, y0 + h, pp.PANEL, border=5, bcolor=(0.10, 0.10, 0.10))
        region(name, x0, y0, w, h, EK_, P(FRONT["s"], FRONT["yl"] - u0 * FW, FRONT["h0"] + v0 * FH))
        if name.startswith("Flir"):
            crt(img, X(0.03), Y(CRT0), X(0.97), Y(0.97), 0.09)
            for j, lab in enumerate(("BRT", "CTRS")):                      # [8-12]
                knob(img, X(0.25 + 0.5 * j), Y(0.062), h * 0.035)
                K.bind("PLT_" + lab)
                pp.text(img, X(0.25 + 0.5 * j) + w * 0.14, Y(0.060), lab, 2)
            CF.lampr(img, "STAT_P", X(0.5), Y(0.062), h * 0.018, CF.GRN)      # STATUS verde [8-12]; sulla fig. 8-7 sta su un fianco, qui fra le manopole perche' si veda [STIMA]
        elif name.startswith("Ale"):
            CF.ale(img, x0, y0, w, h)
        else:
            CF.weapons(img, x0, y0, w, h)


CARD_R = 600
HSI_CARD = (650, CD.B + 2960)
ADI_BALL = (2520, 5200, 1560, 780)                 # sviluppo della sfera dell'orizzonte: x, y, 360 gradi, 180 gradi


def paint_atlas():
    img = ATLAS
    CD.paint_card(img, *HSI_CARD, CARD_R)
    CD.paint_strips(img)
    K.paint_guard(img)
    pp.adi_ball(img, *ADI_BALL)
    for pd in (FRONT, REAR):
        k, (x0, y0) = pd["k"], pd["px"]
        X = lambda u: x0 + u * k
        Y = lambda v: y0 + v * k
        pp.rect(img, X(0), Y(0), X(pd["W"]), Y(pd["H"]), pp.PANEL, border=int(k * 0.002), bcolor=(0.10, 0.10, 0.10))
        region("panel_" + pd["tag"], x0, y0, pd["W"] * k, pd["H"] * k, k, P(pd["s"], pd["yl"], pd["h0"]))
        REGIONS[-1]["layout"] = pd["layout"]
        pp.screws(img, X(0), Y(0), X(pd["W"]), Y(pd["H"]), inset=int(k * 0.008), r=int(k * 0.003))
        if pd is REAR and IS_D:                     # prima dei quadranti: ha il fondo della meta' destra
            CD.rear_panel(img, lambda u: X(u * pd["W"]), lambda v: Y(v * pd["H"]))
        for key, (u, v, R) in pd["layout"].items():
            CD.instrument_controls(key, X(u), Y(v), R * k, pd is FRONT)
            if key in ("ADI", "HSI"):
                sub, d, ang, dx, dy = pp._polar(img, X(u), Y(v), R * k)
                sub[d < R * k] = pp.BEZEL
                sub[d < R * k * 0.90] = pp.FACE
                if key == "ADI":                    # scala di rollio sull'anello fisso
                    for a in (-60, -30, -20, -10, 0, 10, 20, 30, 60):
                        pp.ray(img, X(u), Y(v), a, R * k * (0.735 if a % 30 == 0 else 0.775), R * k * 0.86, R * k * 0.022)
                continue
            if key == "ALT":
                CD.altimeter(img, X(u), Y(v), R * k)
                continue
            if key == "RALT":
                CD.face(img, key, X(u), Y(v), R * k)
                continue
            g = T[key]
            if not CD.scale(key): pp.dial(img, X(u), Y(v), R * k, g["title"], g["labels"], g["a0"], g["sweep"], g["nmin"], g["red"], g["title2"])
            CD.face(img, key, X(u), Y(v), R * k)
        cell = k / 2000.0
        if pd is REAR and not IS_D:
            W, H = pd["W"], pd["H"]
            c2 = cell * 0.9
            for u, v, lab, col in ((0.14, 0.78, "WHEELS", (0.70, 0.06, 0.05)), (0.78, 0.73, "FUEL LOW", (0.85, 0.62, 0.08)),
                                   (0.88, 0.73, "FUEL FEED", (0.85, 0.62, 0.08)), (0.78, 0.57, "L FIRE", (0.70, 0.06, 0.05)),
                                   (0.88, 0.57, "R FIRE", (0.70, 0.06, 0.05))):
                lampf(img, X((u - 0.04) * W), Y((v - 0.06) * H), X((u + 0.04) * W), Y((v + 0.06) * H), lab, col, c2 * 0.7)
            pp.rect(img, X(0.57 * W), Y(0.74 * H), X(0.72 * W), Y(0.96 * H), (0.78, 0.76, 0.66), border=3, bcolor=(0.2, 0.2, 0.2))
            pp.text(img, X(0.645 * W), Y(0.90 * H), "LANDING", c2 * 0.7, (0.05, 0.05, 0.05))
        if pd is FRONT:
            W, H = pd["W"], pd["H"]
            U = lambda u: X(u * W)
            V = lambda v: Y(v * H)
            amber, red, green = (0.85, 0.62, 0.08), (0.70, 0.06, 0.05), (0.10, 0.45, 0.12)
            c2 = cell * 0.55
            c2 = 1.75                               # maiuscole alte 2 mm
            GR = (0.30, 0.30, 0.295)
            # 53 e 23 liste di controllo negli angoli alti
            for (u0, u1, v0, v1, lab, rows) in (
                    (0.055, 0.215, 0.775, 0.955, "LANDING", ("1 HARNESS", "2 WHEELS", "3 FLAPS", "4 COND LEVER", "5 BRAKES")),
                    (0.870, 0.964, 0.740, 0.955, "TAKE OFF", ("1 TRIM", "2 FUEL", "3 EXT FUEL", "4 FLAPS", "5 FLT INST", "6 HARNESS", "7 COND LEVER", "8 CANOPY"))):
                pp.rect(img, U(u0), V(v0), U(u1), V(v1), pp.SUB, border=2, bcolor=GR, radius=30, h=112)
                pp.text(img, (U(u0) + U(u1)) / 2, V(v1) - 24, lab, 2.7)
                raised(U(u0), V(v0), U(u1), V(v1), 0.0016)
                for j, r_ in enumerate(rows):
                    pp.text(img, (U(u0) + U(u1)) / 2, V(v1) - 58 - j * 34, r_, 2.5)      # la seconda lista si legge solo in parte nella figura [STIMA]
            # 52 radio UHF, dalla foto
            CF.uhf(img, U(0.040), V(0.340), U(0.243), V(0.760))
            # 47 luci di trim neutro
            pp.text(img, U(0.228), V(0.300), "TRIM NEUT", 2.1)
            # 11, 20, 21, 24, 47 spie; 2 e 19 sono in CF.extra_lamps(). 12 TACAN, 14 raddrizzamento giroscopio, 15 prova luci
            CF.annunciators(img, U, V)
            PN.checks(img, U, V)
            # 27, 28, 30, 31 pannello carburante
            PN.fuel(img, U, V)
            # 30A-37: le didascalie degli strumenti sono sui quadranti. Piantana centrale:
            pk, (qx, qy) = PED["k"], PED["px"]
            pw, ph = (PED["u1"] - PED["u0"]) * W * pk, PED["drop"] * pk
            pp.rect(img, qx, qy, qx + pw, qy + ph, pp.PANEL, border=4, bcolor=(0.45, 0.45, 0.44))
            region("pedestal", qx, qy, pw, ph, pk, P(pd["s"], pd["yl"] - PED["u0"] * W, pd["h0"] - PED["drop"]))
            QX, QY = (lambda f: qx + f * pw), (lambda f: qy + f * ph)
            pp.rect(img, qx, qy, qx + pw, qy + ph, pp.PANEL, h=100)
            CF.tacan(img)
            raised(QX(0.03), QY(0.40), QX(0.97), QY(0.675), 0.003)
            pp.rect(img, QX(0.03), QY(0.40), QX(0.97), QY(0.675), pp.SUB, border=2, bcolor=GR, radius=8, h=116)
            pp.text(img, QX(0.5), QY(0.645), "PARK BRAKE", 1.4)
            for f_, lab in ((0.34, "HYD PUMP"), (0.66, "HYD PRESS")):
                pp.text(img, QX(f_), QY(0.500), lab, 1.2)
                CF.lampr(img, "PUMP" if f_ < 0.5 else "HYDP", QX(f_), QY(0.450), 0.0062 * pk, CF.GRN if f_ < 0.5 else CF.AMB)
            pp.rect(img, QX(0.03), QY(0.02), QX(0.97), QY(0.385), pp.PANEL, border=2, bcolor=(0.20, 0.20, 0.20), radius=8, h=112)
            volt_ammeter(img, QX(0.5), QY(0.20), ph * 0.115)
            next(q for q in REGIONS if q["name"] == "pedestal")["layout"] = {"VOLT": (0.5 * pw / pk, 0.20 * ph / pk, 0.115 * ph / pk)}
    paint_extras(img)
    return img


# Console laterali: ordine e proporzioni dei pannelli dalle foto delle fig. 1-2, 1-4 e dalla fig. 1-5 del NATOPS.
# Ogni pannello: titolo, lunghezza in metri, comandi (tipo, x da sinistra, y dal basso, scritta, su/raggio in mm). Le scritte dei
# comandi vengono dal testo del manuale dove esiste (fig. 1-14), altrimenti sono quelle tipiche dell'apparato [STIMA].
S_, K_ = "sw", "knob"
# Larghezza: un pannello standard e' largo 146 mm (5.75 pollici), ma i bordi della nostra vasca ne lasciano 135 [STIMA]. Le lunghezze
# seguono il rapporto delle figure: FLAP-TRIM 1-14, VHF-FM 7-6 e 7-7, ICS 7-4, HF 7-8, ossigeno 1-18, IFF 7-12, bussola 7-1, KY-28 7-9, luci 1-15.
CY, CW = (0.225, 0.360), 0.135
CONSOLES = (  # tag, c0, c1, quota, lato (+1 sinistra), riquadri (titolo, lunghezza)
    ("front", 1.775, 2.53, 1.60, 1, (("", 0.250), ("FLAP - TRIM", 0.184), ("VHF-FM 1", 0.071), ("ICS", 0.092), ("HF COMM", 0.061), ("SPARE LAMPS", 0.055), ("", 0.042))),
    ("front", 1.775, 2.53, 1.60, -1, (("OXYGEN", 0.067), ("IFF - SIF", 0.123), ("VHF-FM 2", 0.067), ("COMPASS", 0.065), ("KY-28 VHF", 0.0365), ("KY-28 UHF", 0.0365),
                                      ("INTERIOR LIGHTS", 0.126), ("MAP CASE", 0.165), ("", 0.069))),
    # posto dietro, fig. 1-5: radio, ICS e luci stanno nella fila sotto il cruscotto (cockpit_trim.py), non sulle console
    ("rear", 3.00, 3.72, 1.70, 1, (("FLIR RTC", 0.102), ("", 0.250), ("PULSE CODER", 0.131), ("", 0.237))),
    ("rear", 3.00, 3.72, 1.70, -1, (("", 0.190), ("OXYGEN", 0.067), ("", 0.463))),
)
QUAD_S = {"front": 1.900, "rear": 3.227}             # asse del quadrante delle manette
CK = 4320.0


def console_region(i):
    return 20 + i * 620, 4180


def paint_consoles(img):
    for i, (tag, c0, c1, ch, side, sections) in enumerate(CONSOLES):
        x0, y0 = console_region(i)
        w, h = CW * CK, (c1 - c0) * CK
        pp.rect(img, x0, y0, x0 + w, y0 + h, (0.33, 0.345, 0.345))             # guide grigie su cui sono montati i pannelli
        region("console_%s_%s" % (tag, "L" if side > 0 else "R"), x0, y0, w, h, CK,
               P(c1, max(side * CY[0], side * CY[1]), ch + 0.002), up=(1, 0, 0), n=(0, 0, 1))
        tot, top, cuts = sum(q[1] for q in sections), y0 + h, []
        for title, L in sections:
            bot = top - h * L / tot
            cuts.append(((bot - y0) / CK, (top - y0) / CK, title))
            a, b, c, d_ = x0 + 0.010 * w, bot + 3, x0 + 0.990 * w, top - 3
            if title and not (IS_D and CD.console_art(img, title, a, b, c, d_)):
                pp.rect(img, a, b, c, d_, pp.SUB, border=2, bcolor=(0.20, 0.20, 0.20), radius=10, h=135)
                raised(a, b, c, d_, 0.0045)
                PN.DRAWN[title](img, a, b, c, d_)   # copiati dalle figure: titolo e scritte sono nel disegno
            top = bot
        REGIONS[-1]["cuts"] = cuts
    # piani inclinati fra il cruscotto e le console: a destra riscaldamento e aria (29), a sinistra avviamento ed elettrico (fig. 1-2, n. 11)
    for g, draw, l, bot, top in ((HEAT, PN.heat, 0.010, 0.0, 1.0), (START, PN.start, *START_IN)):
        x0, y0, w, h = *g["px"], CW * CK, g["L"] * CK
        pp.rect(img, x0, y0, x0 + w, y0 + h, (0.33, 0.345, 0.345))
        region(g["name"], x0, y0, w, h, CK, g["O"], up=g["up"], n=g["n"])
        a, b, c, d_ = x0 + l * w, y0 + h * bot + 4, x0 + 0.990 * w, y0 + h * top - 4
        pp.rect(img, a, b, c, d_, pp.SUB, border=2, bcolor=(0.20, 0.20, 0.20), radius=10, h=135)
        raised(a, b, c, d_, 0.0045)
        draw(img, a, b, c, d_)


_hu = Vector((0.138, 0.0, 0.088))                   # dal bordo anteriore della console (s 1.775, h 1.60) al bordo basso del cruscotto
SLOPE = dict(L=_hu.length, up=_hu.normalized(), n=Vector((-0.088, 0.0, 0.138)).normalized())
HEAT = dict(SLOPE, name="heat", px=(820, 7460), O=P(1.775, -CY[0], 1.602))
START = dict(SLOPE, name="start", px=(20, 7460), O=P(1.775, CY[1], 1.602))
# bordo esterno, basso e alto del pannello d'avviamento sul suo piano: 15 mm dalla parete e 13 mm sopra la console, perche' dall'occhio del pilota la sponda copriva
# "L START" e il quadrante delle manette "BATTERY". Nella foto di fig. 1-2 resta una striscia chiara fra il quadrante e il pannello
START_IN = (0.110, 0.080, 0.945)


# ------------------------------------------------------------------ costruzione
def holed(name, outline, holes, x):
    """lastra con fori tondi: outline e centri in coordinate Blender (y, z), alla quota x"""
    import bmesh
    bm, ed = bmesh.new(), []
    for loop in [outline] + [[(y + rr * cos(2 * pi * i / 48), z + rr * sin(2 * pi * i / 48)) for i in range(48)] for y, z, rr in holes]:
        vs = [bm.verts.new((x, y, z)) for y, z in loop]
        ed += [bm.edges.new((vs[i], vs[(i + 1) % len(vs)])) for i in range(len(vs))]
    bmesh.ops.triangle_fill(bm, use_beauty=True, use_dissolve=False, edges=ed, normal=(-1, 0, 0))
    for f in bm.faces:
        f.normal_update()
        if f.normal.x > 0:
            f.normal_flip()
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.uv_layers.new(name="UVMap")
    me.materials.append(MAT)
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    return o


def ring(name, c, d, r0, r1, n=48):
    """corona piana (o disco se r0 = 0) a d metri dalla lastra, rivolta verso il pilota"""
    c = aft(c, d)
    pt = lambda rr, i: c + Vector((0, rr * cos(2 * pi * i / n), rr * sin(2 * pi * i / n)))
    if r0 <= 0:
        v, f = [pt(r1, i) for i in range(n)], [tuple(range(n))]
    else:
        v, f = [pt(q, i) for q in (r0, r1) for i in range(n)], [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    return bx.new_object(name, v, [bx.oriented(v, q, (-1, 0, 0)) for q in f], MAT, recalc=False)


def adi_ball(tag, c, R):
    """orizzonte a sfera: il beccheggio gira la sfera (arg 104, +-90 gradi), il rollio tutto il gruppo (arg 105)"""
    rb, N, L = 0.95 * R, 48, 24
    ctr = aft(c, -0.002 - rb)
    me = bpy.data.meshes.new("ADI_ball_" + tag)
    ang = lambda i, j: (2 * pi * i / N - pi, pi * j / L - pi / 2)
    pt = lambda lo, la: (-rb * cos(la) * cos(lo), -rb * cos(la) * sin(lo), rb * sin(la))
    v = [pt(*ang(i, j)) for j in range(L + 1) for i in range(N + 1)]
    f = [(j * (N + 1) + i, j * (N + 1) + i + 1, (j + 1) * (N + 1) + i + 1, (j + 1) * (N + 1) + i) for j in range(L) for i in range(N)]
    me.from_pydata(v, [], f)
    uv = me.uv_layers.new(name="UVMap")
    x0, y0, w, h = ADI_BALL
    for lp in me.loops:
        j, i = divmod(lp.vertex_index, N + 1)
        uv.data[lp.index].uv = ((x0 + w * i / N) / SIZE, (y0 + h * j / L) / pp.SIZE_Y)
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-7)
    for q in bm.faces:
        q.normal_update()
        q.smooth = True
        if q.normal.dot(q.calc_center_median()) < 0:
            q.normal_flip()
    bm.to_mesh(me)
    bm.free()
    me.materials.append(MAT)
    o = bpy.data.objects.new("ADI_ball_" + tag, me)
    bpy.context.scene.collection.objects.link(o)
    o.location = ctr
    bpy.context.view_layer.update()
    pd_ = -(0.002 + 0.95 * R * 0.243) + 0.0010        # indice di rollio appena davanti alla sfera, sul bordo dell'anello
    ptr = slab(f"ADI_index_{tag}", c, pd_, pd_ + 0.0004, (-R * 0.03, R * 0.03), (R * 0.60, R * 0.715), "white")
    e = bx.pivot_group(f"ADI_roll_{tag}", ctr, [o, ptr])
    bx.animate(e, 105, f"ADI_bank_{tag}", spread({-1: 180, 0: 0, 1: -180}), axis=0)
    bx.animate(o, 104, f"ADI_pitch_{tag}", {-1: 90, 0: 0, 1: -90}, axis=1)


def build_glass():
    """un vetrino per strumento, uniti in un solo oggetto per posto"""
    import texture_paint as tp
    one = np.ones((16, 16, 3), dtype=np.float32)
    tp.save_image("ov10d_cpt_glass_filter", one * (0.96, 0.97, 0.965), TEX_DIR)
    tp.save_image("ov10d_cpt_glass_dirt", one * (0.50, 0.51, 0.50), TEX_DIR, alpha=0.02)
    tp.save_image("ov10d_cpt_glass_roughmet", one * (1.00, 0.05, 0.00), TEX_DIR, non_color=True)
    m = bpy.data.materials.new("CPT_Glass")
    m.use_nodes = True
    m.surface_render_method = 'BLENDED'
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Alpha"].default_value, b.inputs["Roughness"].default_value = 0.05, 0.05
    b.inputs["Base Color"].default_value = (0.02, 0.02, 0.02, 1)       # solo anteprima: in DCS contano le texture qui sopra
    for tag, items in GLASS.items():
        v, f, n = [], [], 32
        for c, R in items:
            c = aft(c, 0.0012)
            q = [c + Vector((0, R * cos(2 * pi * i / n), R * sin(2 * pi * i / n))) for i in range(n)]
            f.append(tuple(len(v) + i for i in bx.oriented(q, tuple(range(n)), (-1, 0, 0))))
            v += q
        # niente vetro davanti agli schermi FLIR: DCS vi riflette la mappa dell'abitacolo ripresa vicino all'occhio, e lo schermo piano diventava
        # tutto rosso (il poggiatesta ingrandito; visto in DCS il 27/12, a_terra e b_volo)
        o = bx.new_object("Instrument_glass_" + tag, v, f, m, recalc=False)
        map_uv(o, lambda w: (w.y * SIZE, w.z * SIZE))


VA = ((108, -150, -30, "voltmetro, V/30"), (109, 150, 30, "amperometro, A/400"))


def volt_ammeter(img, x, y, R):
    """un quadrante con due archi: volt a sinistra 0-30, ampere a destra 0-400. L'impaginazione non si legge nelle figure: STIMA"""
    pp.circle(img, x, y, R, pp.BEZEL)
    pp.circle(img, x, y, R * 0.90, pp.FACE)
    for (arg, a0, a1, _), labs, t in ((VA[0], ("0", "10", "20", "30"), "VOLTS"), (VA[1], ("0", "100", "200", "300", "400"), "AMP")):
        n = (len(labs) - 1) * 2
        for i in range(n + 1):
            pp.ray(img, x, y, a0 + (a1 - a0) * i / n, R * (0.70 if i % 2 == 0 else 0.77), R * 0.86, R * (0.030 if i % 2 == 0 else 0.014))
        for i, s_ in enumerate(labs):
            a = radians(a0 + (a1 - a0) * i / (len(labs) - 1))
            pp.text(img, x + R * 0.53 * sin(a), y + R * 0.55 * cos(a), s_, R * (0.022 if arg == 108 else 0.0175))
        pp.text(img, x + R * (-.20 if arg == 108 else .20), y + R * .20, t, R * 0.0125)


def needle(name, c, R, arg, length, keys, layer):
    o = slab(name, c, 0.0026 + 0.0006 * layer, 0.0030 + 0.0006 * layer, (-R * 0.035, R * 0.035),
             (-R * 0.18, R * length), "white")
    return bx.animate(o, arg, name, spread(keys), axis=0)


def build_panel(pd):
    tag, s, k, (x0, y0) = pd["tag"], pd["s"], pd["k"], pd["px"]
    origin = P(s, pd["yl"], pd["h0"])
    verts = [P(s, pd["yl"], pd["h0"]), P(s, pd["yl"] - pd["W"], pd["h0"]),
             P(s, pd["yl"] - pd["W"], pd["h0"] + pd["H"]), P(s, pd["yl"], pd["h0"] + pd["H"])]
    if pd is FRONT:
        # Sagoma dalla fig. 1-3 (reference/natops_cockpit.md, 3.2): due archi per le ginocchia ai lati della piantana
        # (u 0.19-0.38 e 0.60-0.81, alti 0.17), estremita' destra arrotondata, spigolo sinistro quasi verticale.
        def arch(a, b, t, m=9):
            return [((a + b) / 2 - (b - a) / 2 * cos(pi * i / m), t * sin(pi * i / m) ** 0.55) for i in range(m + 1)]
        out = [(0.0, 0.0)] + arch(0.19, 0.38, 0.17) + arch(0.60, 0.81, 0.165) + [(1.0, 0.0)]
        out += [(0.93 + 0.07 * cos(radians(a)), 0.5 + 0.5 * sin(radians(a))) for a in range(0, 91, 15)]
        out += [(0.07 - 0.07 * sin(radians(a)), 0.5 + 0.5 * cos(radians(a))) for a in range(0, 91, 15)]
        verts = [P(s, pd["yl"] - u * pd["W"], pd["h0"] + v * pd["H"]) for u, v in out]
        ev, ef = [], []
        m = len(out)
        for i in range(m):                          # spessore della lamiera: 6 mm verso prua
            (ua, va), (ub, vb) = out[i], out[(i + 1) % m]
            a, b = verts[i], verts[(i + 1) % m]
            q = [a, b, b + Vector((0.006, 0, 0)), a + Vector((0.006, 0, 0))]
            want = (0, -(vb - va), -(ub - ua))
            base = len(ev)
            ev += q
            ef.append(tuple(base + j for j in bx.oriented(q, (0, 1, 2, 3), want)))
        swatch(bx.new_object("Panel_edge_front", ev, ef, MAT, recalc=False), "bezel")
    elif IS_D:
        verts = [P(s, pd["yl"] - u * pd["W"], pd["h0"] + v * pd["H"]) for u, v in rear_outline()]
    on_plate = lambda w: (x0 + (origin.y - w.y) * k, y0 + (w.z - origin.z) * k)
    plate = holed(f"Panel_{tag}", [(q.y, q.z) for q in verts], [(origin.y - u, origin.z + v, R * 0.94) for u, v, R in pd["layout"].values()], origin.x)
    map_uv(plate, on_plate)
    for key, (u, v, R) in pd["layout"].items():
        c = P(s, pd["yl"] - u, pd["h0"] + v)
        w_ = well(key, R)
        holes = CD.rects(key, R, pd is FRONT)
        map_uv(CD.face_mesh(f"Face_{key}_{tag}", aft(c, -w_), 0.90 * R, holes) if holes else
               ring(f"Face_{key}_{tag}", c, -w_, 0.69 * R if key == "ADI" else 0.0, 0.90 * R), on_plate)
        GLASS.setdefault(tag, []).append((c, R * 0.935))
        if key == "ADI":
            adi_ball(tag, c, R)
            CD.adi_flag(tag, c, R)
            for nm, yy, zz in (("l", (R * 0.18, R * 0.52), (-R * 0.025, R * 0.025)), ("r", (-R * 0.52, -R * 0.18), (-R * 0.025, R * 0.025)),
                               ("c", (-R * 0.04, R * 0.04), (-R * 0.04, R * 0.04))):
                slab(f"ADI_sym_{nm}_{tag}", c, -0.0014, -0.0008, yy, zz, "orange")
            continue
        c = aft(c, -w_)                             # da qui in poi le quote partono dal quadrante arretrato
        if key == "HSI":
            card = reorigin(ring(f"HSI_card_{tag}", c, 0.0014, R * 0.44, R * 0.86), c)
            kk = CARD_R / (R * 0.86)
            map_uv(card, lambda w, c=c, kk=kk: (HSI_CARD[0] + (c.y - w.y) * kk, HSI_CARD[1] + (w.z - c.z) * kk))
            bx.animate(card, 106, f"HSI_card_{tag}", spread({0: 0, 1: -360}), axis=0)       # la rosa gira contro la prua: a 060 il 6 sta in alto
            CD.bdhi(tag, c, R)
            continue
        CD.moving_parts(key, tag, c, R)
        CD.window_flag(key, tag, c, R)
        g = T[key]
        for j, arg in enumerate(g["args"]):
            keys = CD.scale_keys(key) or g["keys"] or {0: g["a0"], 1: g["a0"] + g["sweep"]}
            needle(f"N_{key}_{arg}_{tag}", c, R, arg, g["lengths"][j], keys, j)
            note(arg, key, min(keys), max(keys), MEANING.get(arg, ""))
    if pd is FRONT:
        for name, u0, u1, v0, v1, (ex, ey) in EXTRAS:
            ex, ey, ek = CF.EXTRA_PX.get(name, (ex, ey, EK))
            corner = P(s, pd["yl"] - u0 * FW, pd["h0"] + v0 * FH)
            for a_, b_, c_, d_ in CF.SUBS.get(name, ((0.0, 1.0, 0.0, 1.0),)):     # sagoma a L di alcune custodie
                ya, yb = pd["yl"] - (u0 + a_ * (u1 - u0)) * FW, pd["yl"] - (u0 + b_ * (u1 - u0)) * FW
                za, zb = pd["h0"] + (v0 + c_ * (v1 - v0)) * FH, pd["h0"] + (v0 + d_ * (v1 - v0)) * FH
                ev = [P(s, ya, za), P(s, yb, za), P(s, yb, zb), P(s, ya, zb)]
                eo = bx.new_object(name, ev, [bx.oriented(ev, (0, 1, 2, 3), (-1, 0, 0))], MAT, recalc=False)
                o0 = corner
                map_uv(eo, lambda w, o0=o0, ex=ex, ey=ey, ek=ek: (ex + (o0.y - w.y) * ek, ey + (w.z - o0.z) * ek))
                # scatola dietro lo schermo: fianchi e tetto scuri, profondi 0.12 m verso prua
                bv = [P(s, ya, za), P(s, yb, za), P(s, yb, zb), P(s, ya, zb),
                      P(s - 0.12, ya, za), P(s - 0.12, yb, za), P(s - 0.12, yb, zb), P(s - 0.12, ya, zb)]
                swatch(bx.new_object(name + "_box", bv, [(0, 4, 7, 3), (1, 2, 6, 5), (3, 7, 6, 2), (4, 5, 6, 7)], MAT), "black")
    # punti d'appoggio degli schermi del sensore (Cockpit/Scripts/device_init.lua): centro, bordo inferiore, bordo destro
    def screen_points(name, u0, u1, v0, v1):
        uc, vc = (u0 + u1) / 2, (v0 + v1) / 2
        for suffix, (u, v) in (("CENTER", (uc, vc)), ("DOWN", (uc, v0)), ("RIGHT", (u1, vc))):
            c = bx.connector(f"PNT_{name}_{suffix}", P(s + 0.003, pd["yl"] - u, pd["h0"] + v))
            c.name = f"PNT_{name}_{suffix}"         # DCS cerca il nome esatto, senza il prefisso CONN_
            SCREEN_POINTS.append(c)
    if IS_D and pd is FRONT:
        name, u0, u1, v0, v1, _ = EXTRAS[0]
        w, h = (u1 - u0) * FW, (v1 - v0) * FH
        # stessa area dello schermo disegnata da crt() in paint_extras(): margine 0.09 dentro (0.03..0.97, CRT0..0.97)
        screen_points("FLIR_PILOT", u0 * FW + w * (0.03 + 0.94 * 0.09), u0 * FW + w * (0.97 - 0.94 * 0.09),
                      v0 * FH + h * (CRT0 + (0.97 - CRT0) * 0.09), v0 * FH + h * (0.97 - (0.97 - CRT0) * 0.09))
    if IS_D and pd is REAR:
        W, H = pd["W"], pd["H"]
        for nm, box, ph, uv_ in (("FLIR_OBS", CD.SCREEN_PH, CD.VIDEO_PH, CD.VIDEO_UV), ("LASER_RANGE", CD.RANGE_PH, CD.LASER_PH, CD.LASER_UV)):
            u0, u1, v0, v1 = CD.on_photo(box, ph, uv_)
            screen_points(nm, u0 * W, u1 * W, v0 * H, v1 * H)
    # fascia scura sotto il cruscotto, fino alle ginocchia (copre la paratia)
    e0, e1, zl = (0.085, 0.988, -0.101) if IS_D else (0.0, 1.0, -0.14)  # sulla D la fila bassa comincia piu' a destra del blocco del sensore [fig. 1-5]
    lv = [P(s - 0.002, pd["yl"] - u * pd["W"], pd["h0"] + z) for u, z in ((e0, zl), (e1, zl), (e1, 0.0), (e0, 0.0))]
    if pd is not FRONT:
        lo = bx.new_object(f"Panel_lower_{tag}", lv, [bx.oriented(lv, (0, 1, 2, 3), (-1, 0, 0))], MAT, recalc=False)
        import cockpit_trim as ct
        map_uv(lo, lambda w: (ct.LOW_PX[0] + (pd["yl"] - w.y) * k, ct.LOW_PX[1] + (w.z - P(s, 0, pd["h0"] - 0.14).z) * k))
    if pd is FRONT:
        pk, (qx, qy) = PED["k"], PED["px"]
        ya, yb = pd["yl"] - PED["u0"] * pd["W"], pd["yl"] - PED["u1"] * pd["W"]
        pv = [P(s, ya, pd["h0"] - PED["drop"]), P(s, yb, pd["h0"] - PED["drop"]), P(s, yb, pd["h0"]), P(s, ya, pd["h0"])]
        zb = pv[0].z
        vu, vv, vr = next(q for q in REGIONS if q["name"] == "pedestal")["layout"]["VOLT"]
        vc = Vector((pv[0].x, ya - vu, zb + vv))
        ped = holed("Pedestal_front", [(q.y, q.z) for q in pv], [(vc.y, vc.z, vr * 0.94)], pv[0].x)
        on_ped = lambda w, ya=ya, zb=zb: (qx + (ya - w.y) * pk, qy + (w.z - zb) * pk)
        map_uv(ped, on_ped)
        map_uv(ring("Face_VOLT_front", vc, -WELL, 0.0, 0.90 * vr), on_ped)
        GLASS[tag].append((vc, vr * 0.935))
        for j, (arg, a0, a1, tx) in enumerate(VA):
            needle(f"N_VOLT_{arg}_front", aft(vc, -WELL), vr, arg, 0.62, {0: a0, 1: a1}, j)
            note(arg, "VOLT" if arg == 108 else "AMP", 0, 1, tx)
    for a in (104, 105, 106):
        note(a, "ADI" if a < 106 else "HSI", -1 if a < 106 else 0, 1, MEANING[a])
    return plate


def build_console_tops():
    for i, (tag, c0, c1, ch, side, sections) in enumerate(CONSOLES):
        x0, y0 = console_region(i)
        ya, yb = sorted((side * CY[0], side * CY[1]))
        verts = [P(c0, ya, ch + 0.002), P(c1, ya, ch + 0.002), P(c1, yb, ch + 0.002), P(c0, yb, ch + 0.002)]
        o = bx.new_object(f"ConsoleTop_{tag}_{'L' if side > 0 else 'R'}", verts, [bx.oriented(verts, (0, 1, 2, 3), (0, 0, 1))],
                          MAT, recalc=False)
        s_aft = bx.ORIGIN_S - c1                     # X Blender del bordo posteriore
        map_uv(o, lambda w, yb=yb, s_aft=s_aft, x0=x0, y0=y0: (x0 + (yb - w.y) * CK, y0 + (w.x - s_aft) * CK))


def to_edm(mat, kind, descs, extra=()):
    color = tuple(mat.diffuse_color)
    nt = mat.node_tree
    image = next((n.image for n in nt.nodes if n.type == 'TEX_IMAGE' and n.image
                  and not n.image.name.endswith(("_roughmet", "_normal", "_lightmap", "_lamps_on", "_glow"))), None)
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    grp = nt.nodes.new(type=kind.node_group_name)
    grp.post_init(descs[kind.name])
    for sock in grp.inputs:
        if sock.type == 'RGBA' and "base" in sock.name.lower():
            sock.default_value = (color[0], color[1], color[2], 1.0)
    links = list(extra)
    if image:
        base = next(sk.name for sk in grp.inputs if sk.type == 'RGBA' and "base" in sk.name.lower())
        links.insert(0, (image.name, "Color", base))
    for img_name, out_sock, in_name in links:
        img = bpy.data.images.get(img_name)
        if not img:
            print("IMMAGINE MANCANTE", img_name)
            continue
        node = next((n for n in nt.nodes if n.type == 'TEX_IMAGE' and n.image == img), None)
        if not node:
            node = nt.nodes.new("ShaderNodeTexImage")
            node.image = img
        nt.links.new(node.outputs[out_sock], grp.inputs[in_name])
    lm = bpy.data.images.get("ov10d_cpt_lightmap")
    if lm and "LightMap (Non-Color)" in grp.inputs and "Glass" not in mat.name:       # seconda mappatura, vedi cockpit_ao.py
        uv, tx = nt.nodes.new("ShaderNodeUVMap"), nt.nodes.new("ShaderNodeTexImage")
        uv.uv_map, tx.image = "LightMap", lm
        nt.links.new(uv.outputs[0], tx.inputs[0])
        nt.links.new(tx.outputs["Color"], grp.inputs["LightMap (Non-Color)"])
    nt.links.new(grp.outputs[0], out.inputs["Surface"])


def group_glass(mat):
    return next(n for n in mat.node_tree.nodes if "Damage Base" in n.inputs)


def group_of(mat):
    return next(n for n in mat.node_tree.nodes if "Emissive Value" in n.inputs)


def render():
    scene = bpy.context.scene
    scene.render.engine = 'BLENDER_EEVEE_NEXT'
    scene.render.resolution_x, scene.render.resolution_y = 1600, 900
    scene.view_settings.view_transform = 'AgX'
    world = bpy.data.worlds.new("World")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.62, 0.72, 0.85, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = 1.2
    scene.world = world
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", 'SUN'))
    sun.data.energy = 2.5
    sun.rotation_euler = (radians(35), 0, radians(-150))
    scene.collection.objects.link(sun)
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    cam.data.clip_start = 0.02
    scene.collection.objects.link(cam)
    scene.camera = cam
    scene.eevee.use_raytracing = True
    for o in bpy.data.objects:                       # il vetro vela l'anteprima: si giudica l'interno senza
        if o.name == "Canopy" or (o.name.startswith("CanopyDoor") and o.name.endswith("_glass")):
            o.hide_render = True
    shots = {"pilot_view": (EYE, P(1.63, 0, 1.86), 17), "panel": (P(2.05, 0, 1.80), P(1.63, 0, 1.76), 22),
             "radio": (P(1.93, 0.16, 1.93), P(1.63, 0.222, 1.838), 38), "tacan": (P(1.86, 0.0, 1.78), P(1.63, 0.0, 1.655), 38), "top_left": (P(1.95, 0.12, 2.12), P(1.63, 0.142, 2.01), 34), "top_right": (P(1.95, -0.13, 2.12), P(1.63, -0.155, 2.01), 34),
             "strumenti": (P(1.93, 0.03, 1.86), P(1.63, 0.03, 1.80), 50), "altimetro": (P(1.80, 0.066, 1.80), P(1.63, 0.066, 1.778), 60),
             "rear_sensor": (P(3.20, 0.14, 2.03), P(2.854, 0.145, 1.985), 38), "rear_strumenti": (P(3.20, -0.15, 2.03), P(2.854, -0.15, 1.98), 38), "rear_basso": (P(3.17, 0.0, 1.95), P(2.854, 0.0, 1.83), 28),
             "rear_coder": (P(3.50, 0.20, 2.10), P(3.42, 0.28, 1.70), 40), "rear_rtc": (P(3.18, 0.20, 2.05), P(3.06, 0.28, 1.70), 40),
             "left_console": (EYE, P(1.95, 0.30, 1.55), 24), "right_console": (EYE, P(1.95, -0.30, 1.55), 24), "grip": (P(2.20, -0.16, 1.88), P(1.985, 0, 1.70), 40), "rear_left": (P(3.40, 0.05, 2.22), P(2.88, 0.27, 1.82), 38), "rear_view": (P(3.62, 0, 2.30), P(2.85, 0, 1.95), 17)}
    scene.frame_set(130)
    for name, (loc, tgt, lens) in shots.items():
        cam.location = loc
        cam.data.lens = lens
        cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        scene.render.filepath = os.path.join(bx.PROJECT, "blender", "renders", f"cpt_{name}.png")
        bpy.ops.render.render(write_still=True)
    lm = bpy.data.materials["CPT_Lamps"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
    lm.default_value = 2.5                           # prova luci: tutte accese
    for name in ("panel", "rear_view"):
        cam.location, cam.data.lens = shots[name][0], shots[name][2]
        cam.rotation_euler = (Vector(shots[name][1]) - Vector(shots[name][0])).to_track_quat('-Z', 'Y').to_euler()
        scene.render.filepath = os.path.join(bx.PROJECT, "blender", "renders", f"cpt_{name}_spie.png")
        bpy.ops.render.render(write_still=True)
    lm.default_value = 0.0
    scene.frame_set(100)
    for o in (sun, cam):
        bpy.data.objects.remove(o)


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    bpy.context.scene.frame_set(100)
    for o in list(bpy.data.objects):
        if o.name in ("CockpitInterior", "Canopy", "Seat_front", "Seat_rear") or o.name.startswith(("CanopyFrame", "CanopyDoor", "CanopyBreak")):      # porte coi loro vuoti: argomento 38; vetro del tetto rotto: 440, 441
            continue
        bpy.data.objects.remove(o)
    import texture_paint
    CF.C = CD.C = K.C = PN.C = sys.modules["__main__"]
    K.CF = CF
    ATLAS = pp.Canvas()
    atlas = paint_atlas()
    CF.extra_lamps()
    paint_consoles(atlas)
    import cockpit_trim
    cockpit_trim.paint(atlas, sys.modules["__main__"])
    cockpit_trim.lamps()
    import cockpit_light, cockpit_sight
    cockpit_light.C = sys.modules["__main__"]
    pp.raster(atlas, TEX_DIR, os.path.join(bx.PROJECT, "blender"), wear=wear_marks(), ball=ADI_BALL, unlit=(K.GUARD_PX, cockpit_sight.FLAP_PX, cockpit_sight.TAB_PX))

    def textured(name, base):
        """materiale con colore, RoughMet e normali DirectX (il verde si inverte solo per l'anteprima in Blender)"""
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        nt, bs = mat.node_tree, mat.node_tree.nodes["Principled BSDF"]
        t = {}
        for suf in ("", "_roughmet", "_normal"):
            worn = base in ("ov10d_grip", "ov10d_levers", "ov10d_pedal")          # colore e RoughMet vissuti: parts_raster.py
            fn = {"ov10d_cpt_panel": "ov10d_cpt"}.get(base, base) + ("_worn" if worn and suf != "_normal" else "") + suf if suf or worn else base
            im = bpy.data.images.load(os.path.join(TEX_DIR, fn + ".png"), check_existing=False)
            im.name = fn
            im.use_fake_user = True
            if suf:
                im.colorspace_settings.name = 'Non-Color'
            t[suf] = nt.nodes.new("ShaderNodeTexImage")
            t[suf].image = im
        nt.links.new(t[""].outputs["Color"], bs.inputs["Base Color"])
        sp = nt.nodes.new("ShaderNodeSeparateColor")
        nt.links.new(t["_roughmet"].outputs["Color"], sp.inputs[0])
        nt.links.new(sp.outputs[1], bs.inputs["Roughness"])
        nt.links.new(sp.outputs[2], bs.inputs["Metallic"])
        s2, co, inv, nm = (nt.nodes.new("ShaderNode" + x) for x in ("SeparateColor", "CombineColor", "Math", "NormalMap"))
        inv.operation = 'SUBTRACT'
        inv.inputs[0].default_value = 1.0
        nt.links.new(t["_normal"].outputs["Color"], s2.inputs[0])
        nt.links.new(s2.outputs[1], inv.inputs[1])
        for q, src in enumerate((s2.outputs[0], inv.outputs[0], s2.outputs[2])):
            nt.links.new(src, co.inputs[q])
        nt.links.new(co.outputs[0], nm.inputs["Color"])
        nt.links.new(nm.outputs[0], bs.inputs["Normal"])
        nt.nodes.active = t[""]
        return mat
    MAT = textured("CPT_Panel", "ov10d_cpt_panel")
    TUB = textured("CPT_Tub", "ov10d_cpt_tub")
    PANEL2, PARTS = textured("CPT_Panel2", "ov10d_cpt_panel2"), textured("CPT_Parts", "ov10d_cpt_parts")
    cockpit_light.materials(MAT, PANEL2, PARTS)
    bx_I = Matrix.Translation(P(0, 0, 0)) @ Matrix.Diagonal((-1, 1, 1, 1))
    build_panel(FRONT)
    build_panel(REAR)
    TUB  # la vasca e i comandi sono in cockpit_tub.py
    import cockpit_tub
    cockpit_tub.setup(sys.modules["__main__"])
    textured("OV10_Grip", "ov10d_grip").use_fake_user = True
    textured("OV10_Levers", "ov10d_levers").use_fake_user = True
    textured("OV10_Pedal", "ov10d_pedal").use_fake_user = True
    import cockpit_seat
    cockpit_seat.C = sys.modules["__main__"]
    cockpit_seat.textures(TEX_DIR)
    CLOTH_WEB = textured("CPT_Cloth", "ov10d_seat_cloth"), textured("CPT_Web", "ov10d_seat_web")
    cockpit_tub.build_tub()
    cockpit_tub.build_controls()
    cockpit_seat.build(CLOTH_WEB)
    build_console_tops()
    build_glass()
    cockpit_trim.build()
    build_details()
    cockpit_trim.hang_oat()
    K.drums()
    CF.raster_lamps(TEX_DIR, os.path.join(bx.PROJECT, "blender"))
    CF.build(TEX_DIR)
    if IS_D:
        CD.clinometer()
    import cockpit_finish
    cockpit_finish.run(sys.modules["__main__"], MAT, PANEL2, PARTS)
    cockpit_light.assign(PARTS)
    import cockpit_ao
    AO = cockpit_ao.bake(TEX_DIR)
    cockpit_ao.preview(AO)
    cockpit_light.lights()
    import canopy_break
    for tag, arg in canopy_break.ARG.items():
        note(arg, "OV10_BREAK_" + tag[0].upper(), 0, 1, "eiezione, pannello del tetto %s: 0 intero, poi frammenti in volo, 1 resta l'orlo" % ("del pilota" if tag == "front" else "dell'osservatore"))
    ARGS.sort(key=lambda a: a["arg"])
    with open(os.path.join(bx.PROJECT, "blender", "cockpit_args.json"), "w", encoding="utf8") as f:
        json.dump(dict(eye_point_blender=list(EYE), eye_point_dcs=[EYE.x, EYE.z, -EYE.y], args=ARGS), f, indent=1, ensure_ascii=False)
    tris = sum(len(p.vertices) - 2 for o in bpy.data.objects if o.type == 'MESH' for p in o.data.polygons)
    print("COCKPIT oggetti %d, triangoli %d, argomenti %d" % (len(bpy.data.objects), tris, len(ARGS)))
    bpy.ops.outliner.orphans_purge(do_recursive=True)       # materiali e immagini delle parti importate, sostituiti dai nostri
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(bx.PROJECT, "blender", "ov10d_cockpit.blend"))
    import clean_blend; clean_blend.clean()         # percorsi relativi e niente cartelle di questo PC
    bpy.ops.wm.save_mainfile()
    if "--render" in args:
        render()
    canopy_break.cockpit(bx)                        # dopo l'ombra cotta e il salvataggio, come il nodo qui sotto
    # DCS vuole l'origine del modello dell'abitacolo nell'occhio del pilota (CockpitLocalPoint in Views.lua):
    # tutto il modello viene appeso a un nodo spostato di -EYE. Il file .blend resta in coordinate aereo.
    root = bpy.data.objects.new("CockpitRoot", None)
    bpy.context.scene.collection.objects.link(root)
    for o in list(bpy.data.objects):
        if o is not root and o.parent is None:
            o.parent = root
    root.location = -EYE
    from objects_custom_props import get_edm_props
    for o in SCREEN_POINTS:
        get_edm_props(o).SPECIAL_TYPE = 'CONNECTOR'
    print("SCREEN_POINTS", len(SCREEN_POINTS))
    bpy.context.view_layer.update()
    from materials.materials import build_material_descriptions
    from materials.material_default import DefaultMaterial
    from materials.material_glass import GlassMaterial
    descs = build_material_descriptions()
    for mat in bpy.data.materials:
        if not mat.use_nodes or mat.users == 0:
            continue
        if mat.name == "CPT_Mirror":                # superficie che DCS riempie con l'immagine dello specchio [plugin ED, material_mirror.py]
            from materials.material_mirror import MirrorMaterial
            to_edm(mat, MirrorMaterial, descs)
        elif mat.name in ("CPT_Glass", "CPT_Glass_smoke", "CPT_Glass_sight"):     # tipo "Instrumental" (predefinito) [manuale del plugin ED], senza ombra sui quadranti
            own = mat.name == "CPT_Glass_sight"          # vetro riflettente del mirino, quasi senza riflesso: cockpit_sight.combiner_material
            dirt = "ov10d_cpt_glass_sight" if own else "ov10d_cpt_glass_dirt"
            to_edm(mat, GlassMaterial, descs, (("ov10d_cpt_glass_" + ("smoke" if "smoke" in mat.name else "filter"), "Color", "Glass Color (Color Filter)"),
                                               (dirt, "Color", "Diffuse Color (Dirt)"),
                                               (dirt, "Alpha", "Diffuse Alpha*"),
                                               ("ov10d_cpt_glass_sight_roughmet" if own else "ov10d_cpt_glass_roughmet", "Color", "RoughMet (Non-Color)")))
            gn = next(n for n in mat.node_tree.nodes if n.bl_idname == GlassMaterial.node_group_name)
            gn.glass_shadow_caster, gn.glass_type = 'SHADOW_CASTER_NO', 'GLASS_INSTRUMENTAL'
        elif mat.name == canopy_break.EDGE:         # bordo dei vetri rotti: opaco, senza seconda mappatura
            to_edm(mat, DefaultMaterial, descs)
        elif "Glass" in mat.name:
            to_edm(mat, GlassMaterial, descs, (("ov10d_open_glass_filter", "Color", "Glass Color (Color Filter)"),
                                               ("ov10d_open_glass_dirt", "Color", "Diffuse Color (Dirt)"),
                                               ("ov10d_open_glass_dirt", "Alpha", "Diffuse Alpha*"),
                                               ("ov10d_open_glass_roughmet", "Color", "RoughMet (Non-Color)")))
            next(n for n in mat.node_tree.nodes if n.bl_idname == GlassMaterial.node_group_name).glass_type = 'GLASS_COCKPIT'      # vetri del tettuccio [manuale del plugin ED: "Cockpit - for cockpit glass"]
            if mat.name == canopy_break.GLASS:      # crepe: le texture dei danni dell'esterno, argomento 440 o 441
                import damage
                damage.images()
                damage.link_damage(mat, group_glass(mat))
        elif mat.name == "CPT_Panel":
            to_edm(mat, DefaultMaterial, descs, (("ov10d_cpt_roughmet", "Color", "RoughMet (Non-Color)"),
                                                 ("ov10d_cpt_normal", "Color", "Normal (Non-Color)"), ("ov10d_cpt_panel_glow", "Alpha", "Emissive Mask")))
            cockpit_light.edm(mat, group_of(mat))
        elif mat.name in ("CPT_Cloth", "CPT_Web", "CPT_Tub", "CPT_Panel2", "CPT_Parts", "CPT_Needles", "OV10_Grip", "OV10_Levers", "OV10_Pedal"):
            t_ = {"CPT_Cloth": "ov10d_seat_cloth", "CPT_Web": "ov10d_seat_web", "CPT_Tub": "ov10d_cpt_tub", "CPT_Panel2": "ov10d_cpt_panel2", "CPT_Parts": "ov10d_cpt_parts", "CPT_Needles": "ov10d_cpt_parts", "OV10_Grip": "ov10d_grip", "OV10_Levers": "ov10d_levers", "OV10_Pedal": "ov10d_pedal"}[mat.name]
            to_edm(mat, DefaultMaterial, descs, ((t_ + ("_worn" if mat.name.startswith("OV10_") else "") + "_roughmet", "Color", "RoughMet (Non-Color)"), (t_ + "_normal", "Color", "Normal (Non-Color)"))
                   + ((("ov10d_cpt_panel2_glow" if mat.name == "CPT_Panel2" else "ov10d_cpt_parts_glow", "Alpha", "Emissive Mask"),) if mat.name in ("CPT_Panel2", "CPT_Needles") else ()))
            if mat.name in ("CPT_Panel2", "CPT_Needles"):
                cockpit_light.edm(mat, group_of(mat))
        elif mat.name == "CPT_Lamps":               # luce propria: la texture accesa, intensita' animata dall'argomento di ogni vetrino (EMISSIVE_ARG) [manuale ED pag. 37-44]
            to_edm(mat, DefaultMaterial, descs, (("ov10d_cpt_lamps_roughmet", "Color", "RoughMet (Non-Color)"),
                                                 ("ov10d_cpt_lamps_on", "Color", "Emissive"), ("ov10d_cpt_lamps_on", "Alpha", "Emissive Mask")))
            gn = next(n for n in mat.node_tree.nodes if n.bl_idname == DefaultMaterial.node_group_name)
            gn.transparency, gn.shadow_caster = 'ALPHA_BLENDING', 'SHADOW_CASTER_NO'      # opaco, DCS taglierebbe la luce a 0.1: vedi LAMP_ON in cockpit_front.py
            ev = gn.inputs["Emissive Value"]
            for q, v in CF.LAMP_KEYS:
                ev.default_value = v
                ev.keyframe_insert("default_value", frame=100 + q * 100)
            ev.default_value = 0.0
        elif mat.name == "OV10_Seat":
            to_edm(mat, DefaultMaterial, descs, (("ov10d_seat_roughmet", "Color", "RoughMet (Non-Color)"),
                                                 ("ov10d_seat_normal", "Color", "Normal (Non-Color)")))
        else:
            to_edm(mat, DefaultMaterial, descs, (("ov10d_open_roughmet", "Color", "RoughMet (Non-Color)"),
                                                 ("ov10d_open_normal", "Color", "Normal (Non-Color)")))
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    res = bpy.ops.edm.export(filepath=OUT, check_existing=False)
    print("EXPORT", res, OUT, os.path.getsize(OUT) if os.path.exists(OUT) else "MISSING")
