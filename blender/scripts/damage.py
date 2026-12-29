"""
Danni visibili dell'OV-10, applicati alla scena aperta prima dell'esportazione (export_edm.py; il .blend non si salva). Contratto: reference/dcs/08_danni.md, cap. 1.

Fatti di riferimento:
  - Manuale del plugin ED, pag. 44-47: materiale danno, argomento per oggetto (DAMAGE_ARG) OPPURE gruppi di vertici DMG_<argomento>, mai tutti e due.
    mesh_storage.py del plugin: un triangolo prende l'argomento solo se tutti e tre i vertici stanno nel gruppo; senza gruppo resta intatto.
  - Il danno ha UV sue (nodo UVMap): la maschera usa le stesse UV del colore (shader di serie, DAMAGE_UV). Qui sono in metri, uguali per tutti gli atlanti
    (livello "DMG", 4.096 m di lato: damage_paint.py), quindi un foro ha la misura vera ovunque.
  - Fotogrammi: 0.1, 0.4, 0.7, 1.0 (shader di serie, damage.hlsl). DCS scarta le facce viste da dietro: un foro mostrerebbe il cielo attraverso l'aereo, quindi ogni
    pezzo colpibile ha un guscio interno rovesciato, visibile appena l'argomento passa 0.1.
  - Pezzi che si staccano: visibili sotto 0.99, moncone da 0.99 in su, come f-15.edm e C-101 (tools/edm_visibility.py). Pneumatici: scambio a meta' corsa,
    come su-25t.edm e f-15.edm. Un oggetto puo' avere un solo argomento d'animazione: la visibilita' sta su un vuoto padre.

STIME: struttura del moncone (posizione dei longheroni, centina), profondita' dei gusci interni, forma della gomma sgonfia.
"""
import bpy, bmesh
import numpy as np
from math import pi, atan2
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import convex_hull_2d
import os

TILE = 4.096                                        # lato in metri della texture dei danni (damage_paint.py)
GLASS_TILE, IN_TILE = .8192, .8
G_TOP, E_LOW, E_TOP = 2.75, 2.80, 4.05              # zone della texture: generica e motore
ON, OFF, FLAT = .09, .99, .5                        # soglie: interni visibili, pezzo staccato, gomma a terra
CUT_Y = 2.56                                        # taglio dell'ala, filo esterno della trave
ENGINE_X, NOSE_X, REAR_X = -.65, 4.15, .75          # confini delle celle lungo x (contratto)
UV = "DMG"

SIDE = {"L": dict(wing=225, out=223, flap_in=227, flap_out=228, ail=226, fin=244, rud=248, eng=167, tail=158, spon=154, wheel=136, spin=102),
        "R": dict(wing=215, out=213, flap_in=217, flap_out=218, ail=216, fin=241, rud=247, eng=161, tail=157, spon=153, wheel=135, spin=103)}


def parts():
    """(oggetto, funzione punto -> argomento, tipo di mappa, triangoli del guscio interno per livello 0, 1, 2)"""
    P = []
    P.append(("Fuselage", lambda c: 146 if c.x > NOSE_X else 65 if c.x > REAR_X else 152, "tube", (440, 220, 60)))
    for n in ("CargoDoor", "Shoulder_L", "Shoulder_R"):
        P.append((n, lambda c: 152, "tube", (90, 60, 16) if n == "CargoDoor" else None))
    for n in ("Turret_ball", "Turret_collar", "Turret_flange", "Nose_scoop_L", "Nose_scoop_R"):
        P.append((n, lambda c: 146, "side", None))
    P.append(("Canopy", lambda c: 151, "glass", None))
    for s in "LR":
        for q in ("front", "rear"):
            P.append(("CanopyDoor_%s_%s_glass" % (s, q), lambda c: 151, "glass", None))
            P.append(("CanopyDoor_%s_%s_frame" % (s, q), lambda c: 151, "side", None))
        a = SIDE[s]
        P.append(("Sponson_" + s, lambda c, a=a: a["spon"], "side", (100, 60, 16)))
        P.append(("Boom_" + s, lambda c, a=a: a["eng"] if c.x > ENGINE_X else a["tail"], "tube", (300, 160, 40)))
        for n in ("Spinner_", "Shroud_", "Exhaust_", "CowlScoop_", "CowlDoor_"):
            P.append((n + s, lambda c, a=a: a["eng"], "engine", None))
        for n in ("CowlFillet_%s_in", "CowlFillet_%s_out"):
            P.append((n % s, lambda c, a=a: a["eng"], "engine", None))
        P.append(("CowlFillet_%s_tip" % s, lambda c, a=a: a["out"], "engine", None))
        P.append(("Fin_" + s, lambda c, a=a: a["fin"], "side", (70, 36, 12)))
        for n in ("FinFairing_", "FinHinge_", "FinApr_", "FinApr_disc_"):
            P.append((n + s, lambda c, a=a: a["fin"], "side", None))
        P.append(("Rudder_" + s, lambda c, a=a: a["rud"], "side", (50, 28, 12)))
        P.append(("Flap_%s_in" % s, lambda c, a=a: a["flap_in"], "top", (40, 28, 12)))
        P.append(("Flap_%s_out" % s, lambda c, a=a: a["flap_out"], "top", (40, 28, 12)))
        P.append(("Aileron_" + s, lambda c, a=a: a["ail"], "top", (40, 28, 12)))
        P.append(("AileronTab_" + s, lambda c, a=a: a["ail"], "top", None))
        P.append(("Wing_%s_out" % s, lambda c, a=a: a["out"], "top", (170, 80, 24)))
    P.append(("Wing", lambda c: SIDE["L"]["wing"] if c.y > 0 else SIDE["R"]["wing"], "top", (200, 90, 30)))
    P.append(("Stabilizer", lambda c: 159, "top", (90, 44, 12)))
    P.append(("Elevator", lambda c: 240, "top", (60, 32, 12)))
    for n in ("Dorsal_hump", "RootFairing_L", "RootFairing_R"):          # carenature sopra la pelle della fusoliera (come gli Shoulder: dal foro si vede la pelle). In fondo: il posto degli altri pezzi non cambia
        P.append((n, lambda c: 152, "side", None))
    P.append(("StabilizerVG", lambda c: 159, "top", None))
    P.append(("ElevatorRods", lambda c: 240, "top", None))
    return P


# ---------------------------------------------------------------- attrezzi

def tris(o):
    return sum(len(p.vertices) - 2 for p in o.data.polygons)


def key_visible(o, arg, keys):
    """visibilita' a gradini, come show_between in export_edm.py"""
    for a, on in sorted(keys.items()):
        o.VISIBLE = on
        o.keyframe_insert("VISIBLE", frame=round((a + 1) * 100))
    o.VISIBLE = True
    o.animation_data.action.name = "%d_%s_dmg" % (arg, o.name)
    for fc in o.animation_data.action.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = 'CONSTANT'


def gate(arg, keys, name, children, parent=None):
    """vuoto con la visibilita', messo fra i figli e il loro padre: le trasformazioni restano quelle di prima"""
    e = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(e)
    e.parent = parent
    for o in children:
        if o.parent is parent:
            inv = o.matrix_parent_inverse.copy()
            o.parent = e
            o.matrix_parent_inverse = inv
    key_visible(e, arg, keys)
    return e


def rest(o):
    return o.matrix_world.copy()


def cut_planes(o, planes):
    """taglia la mesh lungo i piani (punto, normale) senza cambiarne l'aspetto: le normali degli spigoli passano per un attributo e tornano come normali proprie"""
    me = o.data if o.data.users == 1 else o.data.copy()
    o.data = me
    nr = np.empty(len(me.loops) * 3, np.float32)
    me.loops.foreach_get("normal", nr)
    at = me.attributes.new("n0", 'FLOAT_VECTOR', 'CORNER')
    at.data.foreach_set("vector", nr)
    bm = bmesh.new(); bm.from_mesh(me)
    for co, no in planes:
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-5, plane_co=co, plane_no=no)
    bm.to_mesh(me); bm.free()


def restore_normals(me):
    at = me.attributes["n0"]
    nr = np.empty(len(me.loops) * 3, np.float32)
    at.data.foreach_get("vector", nr)
    nr = nr.reshape(-1, 3)
    nr /= np.maximum(np.linalg.norm(nr, axis=1, keepdims=True), 1e-9)
    me.attributes.remove(at)
    me.normals_split_custom_set(nr.tolist())


def subset(me, keep, name):
    """copia della mesh con le sole facce per cui keep(faccia)"""
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if not keep(f)], context='FACES')
    out = me.copy(); out.name = name
    bm.to_mesh(out); bm.free()
    return out


def split_wing():
    """ala in tre pezzi: il centrale "Wing" (celle WING_L e WING_R) e i due esterni, col bordo a CUT_Y in comune: stessi punti, nessuna fessura"""
    w = bpy.data.objects["Wing"]
    cut_planes(w, [((0, y, 0), (0, 1, 0)) for y in (-CUT_Y, 0, CUT_Y)])
    out = {}
    for s, sg in (("L", 1), ("R", -1)):
        o = w.copy()
        o.name = "Wing_%s_out" % s
        o.data = subset(w.data, lambda f: f.calc_center_median().y * sg > CUT_Y, o.name)
        bpy.context.scene.collection.objects.link(o)
        restore_normals(o.data)
        out[s] = o
    me = subset(w.data, lambda f: abs(f.calc_center_median().y) < CUT_Y, "Wing")
    old, w.data = w.data, me
    bpy.data.meshes.remove(old)
    restore_normals(me)
    for s, sg in (("L", 1), ("R", -1)):                                # il raccordo esterno con la gondola scavalca il taglio: la sua punta va via con l'ala
        f = bpy.data.objects.get("CowlFillet_%s_out" % s)
        if f:
            cut_planes(f, [((0, sg * CUT_Y, 0), (0, 1, 0))])
            tip = f.copy()
            tip.name = "CowlFillet_%s_tip" % s
            bpy.context.scene.collection.objects.link(tip)
            tip.data, f.data = (subset(f.data, lambda q, k=k: (q.calc_center_median().y * sg > CUT_Y) == k, n) for k, n in ((True, tip.name), (False, f.name)))
            restore_normals(tip.data)
            restore_normals(f.data)
    bpy.context.view_layer.update()
    return out


def split_cells():
    """fusoliera e travi tagliate ai confini delle celle: la mesh ha triangoli lunghi oltre un metro e il confine del danno verrebbe a denti"""
    for n, xs in (("Fuselage", (NOSE_X, REAR_X)), ("Boom_L", (ENGINE_X,)), ("Boom_R", (ENGINE_X,))):
        o = bpy.data.objects[n]
        cut_planes(o, [((x, 0, 0), (1, 0, 0)) for x in xs])
        restore_normals(o.data)


# ---------------------------------------------------------------- UV in metri

class Tube:
    """sviluppo di un corpo lungo x: per ogni sezione il contorno convesso, e la lunghezza d'arco dalla cima in funzione dell'angolo, per lato"""
    ANG = np.linspace(0, pi, 49)

    def __init__(self, o):
        M = o.matrix_world
        P = np.array([(M @ v.co)[:] for v in o.data.vertices])
        E = np.array([e.vertices[:] for e in o.data.edges])
        a, b = P[E[:, 0]], P[E[:, 1]]
        self.x = np.arange(P[:, 0].min() + .02, P[:, 0].max() - .01, .10)
        self.c, self.arc = [], []
        for x in self.x:
            t = (x - a[:, 0]) / np.where(np.abs(b[:, 0] - a[:, 0]) < 1e-9, 1e-9, b[:, 0] - a[:, 0])
            q = (a + (b - a) * t[:, None])[(t >= 0) & (t <= 1)][:, 1:]
            if len(q) < 3:
                q = P[np.argsort(np.abs(P[:, 0] - x))[:12]][:, 1:]
            h = q[convex_hull_2d(q.tolist())]
            c = (h.min(0) + h.max(0)) / 2
            row = []
            for side in (1, -1):
                pts = []
                for th in self.ANG:                                    # raggio del contorno nella direzione th dalla cima
                    d = np.array((side * np.sin(th), np.cos(th)))
                    p, r = h - c, np.roll(h, -1, 0) - c
                    e = r - p
                    den = d[0] * e[:, 1] - d[1] * e[:, 0]
                    den = np.where(np.abs(den) < 1e-12, 1e-12, den)
                    k = (p[:, 0] * e[:, 1] - p[:, 1] * e[:, 0]) / den
                    m = (p[:, 0] * d[1] - p[:, 1] * d[0]) / den
                    ok = (k > 0) & (m >= -1e-6) & (m <= 1 + 1e-6)
                    pts.append(d * (k[ok].max() if ok.any() else .1))
                pts = np.array(pts)
                row.append(np.r_[0, np.cumsum(np.hypot(*np.diff(pts, axis=0).T))])
            self.c.append(c); self.arc.append(row)
        self.c, self.arc = np.array(self.c), np.array(self.arc)

    def __call__(self, p, side):
        i = np.interp(p.x, self.x, np.arange(len(self.x)))
        k = min(int(i), len(self.x) - 2)
        f = i - k
        cy, cz = self.c[k] * (1 - f) + self.c[k + 1] * f
        th = atan2(side * (p.y - cy), p.z - cz)                        # 0 in cima, cresce verso il lato della faccia
        if th < -pi / 2: th += 2 * pi
        t = min(max(th, 0), pi)
        s = np.interp(t, self.ANG, self.arc[k][0 if side > 0 else 1] * (1 - f) + self.arc[k + 1][0 if side > 0 else 1] * f)
        return s + (th - t) * .1


def flat_uv(o, kind, tube=None):
    """per ogni faccia (chiave del pezzo, punti uv in metri). La chiave separa i lati: ognuno avra' il suo posto nella texture"""
    M = o.matrix_world
    R = M.to_3x3().inverted().transposed()
    P = [M @ v.co for v in o.data.vertices]
    out = []
    for f in o.data.polygons:
        n = (R @ f.normal).normalized()
        c = sum((P[i] for i in f.vertices), Vector()) / len(f.vertices)
        if kind in ("tube", "glass"):
            s = 1 if c.y - np.interp(c.x, tube.x, tube.c[:, 0]) >= 0 else -1
            out.append((s, [(P[i].x, tube(P[i], s)) for i in f.vertices]))
        elif kind == "top":
            s = 1 if n.z >= 0 else -1
            out.append((s, [(P[i].y, P[i].x) for i in f.vertices]))
        elif kind == "side" and abs(n.z) > .75 and not o.name.startswith(("Fin_", "Rudder")):
            out.append((2 if n.z > 0 else -2, [(P[i].x, P[i].y) for i in f.vertices]))
        else:
            s = 1 if n.y >= 0 else -1
            out.append((s, [(P[i].x, P[i].z) for i in f.vertices]))
    return out


_mask, _used = None, []


def mask_small():
    """maschera ridotta a 512 texel (8 mm): quanto danno e quanti fori ci sono in ogni punto, per fotogramma"""
    global _mask
    if _mask is None:
        im = bpy.data.images["ov10d_dmg_mask"]
        n = im.size[0]
        a = np.empty(n * n * 4, np.float32); im.pixels.foreach_get(a)
        a = a.reshape(n, n, 4)
        q = n // 512
        _mask = np.stack([(a[::2, ::2, f] > (.35 if f else .5)).reshape(512, q // 2, 512, q // 2).mean((1, 3)) for f in range(4)])
    return _mask


def place(uvs):
    """posto nella zona generica per un pezzo (elenco di facce in metri): quello in cui i quattro fotogrammi mostrano danni crescenti e ben distribuiti.
    Correlazione via FFT fra l'impronta e la maschera: tutti gli spostamenti a passi di 8 mm in un colpo"""
    from numpy.fft import rfft2, irfft2
    k = 512 / TILE
    pts = np.array([p for f in uvs for p in f])
    lo, hi = pts.min(0), pts.max(0)
    foot = np.zeros((512, 512), np.float32)
    for f in uvs:                                                      # impronta: campioni dentro ogni triangolo
        p = (np.array(f) - lo) * k
        for i in range(1, len(p) - 1):
            a, b, c = p[0], p[i], p[i + 1]
            m = int(max(np.ptp([a[0], b[0], c[0]]), np.ptp([a[1], b[1], c[1]]))) + 2
            w = np.linspace(0, 1, m)
            s, t = np.meshgrid(w, w)
            q = (s + t) <= 1
            r = a + s[q][:, None] * (b - a) + t[q][:, None] * (c - a)
            foot[r[:, 1].astype(int).clip(0, 511), r[:, 0].astype(int) % 512] = 1
    F = np.conj(rfft2(foot))
    M = mask_small()
    room = G_TOP - .02 - (hi[1] - lo[1])
    rows = max(int(room * k), 1)
    score = np.zeros((rows, 512), np.float32)
    for f, want in enumerate((.0035, .05, .16, .42)):
        cov = irfft2(rfft2(M[f]) * F, (512, 512))[:rows] / foot.sum()
        score -= np.abs(np.log((cov.clip(0) + want * .05) / want)) * (1.5, 1.2, 1, .6)[f]
    for pj, pi_, ph, pw in _used:                                       # due pezzi (o due lati dello stesso) non mostrano lo stesso pezzo di texture
        dj = np.abs(np.arange(rows) - pj)[:, None] / max(ph, 30)
        di = np.abs((np.arange(512) - pi_ + 256) % 512 - 256)[None, :] / max(pw, 30)
        score -= 1.6 * np.clip(1 - np.hypot(dj, di) / .8, 0, 1)
    j, i = np.unravel_index(score.argmax(), score.shape)
    if (hi - lo).max() > .3:
        _used.append((j, i, (hi[1] - lo[1]) * k, (hi[0] - lo[0]) * k))
    cov = [float(irfft2(rfft2(M[f]) * F, (512, 512))[j, i] / foot.sum()) for f in range(4)]
    return i / k - lo[0], j / k + .01 - lo[1], cov


def layout():
    """da chiamare sul modello intero, prima di semplificare: posto nella texture di ogni pezzo e lato, uguale poi in tutti i livelli"""
    where, tubes = {}, {}
    for name, cell, kind, _ in parts():
        o = bpy.data.objects.get("Wing" if name.startswith("Wing_") else name)
        if o is None:
            continue
        if kind in ("tube", "glass"):
            tubes[name] = Tube(o)
        if kind in ("glass", "engine"):
            continue
        groups = {}
        for f, (side, uv) in zip(o.data.polygons, flat_uv(o, kind, tubes.get(name))):
            c = o.matrix_world @ f.center
            if name == "Wing" and abs(c.y) > CUT_Y or name.startswith("Wing_") and c.y * (1 if "_L_" in name else -1) < CUT_Y:
                continue
            a = cell(c)
            if a in (161, 167):
                continue                                               # la gondola ha la sua zona
            groups.setdefault((a, side), []).append(uv)
        for key, uvs in groups.items():
            u, v, cov = place(uvs)
            where[(name,) + key] = (u, v)
            print("DANNO %-24s arg %d lato %+d: danno per fotogramma %s" % (name, key[0], key[1], " ".join("%.1f%%" % (c * 100) for c in cov)))
    return where, tubes


def engine_uv(p, side_out, arc):
    """gondola: u = quota lungo x (muso verso +u), v = arco dalla cima; a sinistra nella texture il lato esterno, a destra l'interno"""
    return ((min(max((p.x - ENGINE_X) * .95, .01), 2.02) + (0 if side_out else 2.05)) / TILE, (E_LOW + min(max(arc, 0), E_TOP - E_LOW - .01)) / TILE)


def damage_uv(o, name, cell, kind, where, tube, boom=None):
    """livello UV dei danni e argomento: per oggetto se la cella e' una, altrimenti gruppi DMG_<argomento>"""
    from objects_custom_props import get_edm_props
    me = o.data
    if me.users > 1:
        me = o.data = me.copy()
    lay = me.uv_layers.new(name=UV)
    me.uv_layers.active_index = 0
    me.uv_layers[0].active_render = True
    lay = me.uv_layers[UV]
    P = [o.matrix_world @ v.co for v in me.vertices]
    args = []
    for f, (side, uv) in zip(me.polygons, flat_uv(o, "side" if kind == "engine" else kind, tube)):
        c = o.matrix_world @ f.center
        a = cell(c)
        args.append(a)
        for li, vi, (u, v) in zip(f.loop_indices, f.vertices, uv):
            if kind == "glass":
                q = (u / GLASS_TILE + (.37 if side < 0 else 0), v / GLASS_TILE)
            elif a in (161, 167):
                s = side if kind == "tube" else 1 if c.y >= boom.c[0][0] else -1
                q = engine_uv(P[vi], (c.y > 0) == (s > 0), boom(P[vi], s))
            else:
                du, dv = where.get((name, a, side)) or next((w for k, w in where.items() if k[0] == name and k[1] == a), (0, 0))
                q = ((u + du) / TILE, (v + dv) / TILE)
            lay.data[li].uv = q
    kinds = sorted(set(args))
    if len(kinds) == 1:
        get_edm_props(o).DAMAGE_ARG = kinds[0]
    else:
        for a in kinds:
            g = o.vertex_groups.new(name="DMG_%d" % a)
            g.add(sorted({i for f, k in zip(me.polygons, args) if k == a for i in f.vertices}), 1.0, 'ADD')
    return args


# ---------------------------------------------------------------- interni visti dai fori

def sink(tree, q, no, t):
    """punto rientrato dalla pelle: 14 mm, mai oltre un terzo dello spessore; dimezzato finche' resta dentro (su uno spigolo sottile la normale media e' obliqua e uscirebbe dall'altra pelle)"""
    d = min(.014, t * .33)
    while d > .0004:
        p = q - no * d
        c, n, _i, _d = tree.find_nearest(p)
        if (p - c).dot(n) < -.0003:
            return p
        d /= 2
    return q - no * d


def keep_inside(bm, tree, room):
    """le facce larghe del guscio semplificato tagliano le zone concave e bucherebbero la pelle. Dove un campione della faccia sporge si divide il suo lato piu' lungo e il punto nuovo si appoggia
    alla pelle vera, rientrato come gli altri (al massimo room triangoli in piu'). Alla fine si tolgono solo i ritagli che sporgono ancora: bordi d'uscita spessi pochi millimetri"""
    grid = [(i / 8, j / 8) for i in range(9) for j in range(9 - i)]
    def out(f):
        a, b, c = (v.co for v in f.verts)
        w = 0
        for s, t in grid:
            x = a + s * (b - a) + t * (c - a)
            q, no, _i, _d = tree.find_nearest(x)
            w = max(w, (x - q).dot(no))
        return w
    def settle(co, side):
        """punto del guscio sotto la pelle che guarda dalla stessa parte della faccia: il piu' vicino in assoluto, sul bordo d'uscita, sarebbe spesso sull'altra pelle"""
        h = tree.ray_cast(co + side * .10, -side, .20)
        q, no = (h[0], h[1]) if h[0] and h[1].dot(side) > .3 else tree.find_nearest(co)[:2]
        hit = tree.ray_cast(q - no * 1e-4, -no)
        return sink(tree, q, no, hit[3] if hit[0] else .2)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
    start = len(bm.faces)
    while len(bm.faces) < start + room:
        bm.normal_update()
        todo = max(((w * f.calc_area(), f.index) for f in bm.faces if f.calc_area() > .002 for w in (out(f),) if w > .0005), default=None)
        if todo is None:
            break
        bm.faces.ensure_lookup_table()
        f = bm.faces[todo[1]]
        e = max(f.edges, key=lambda e: e.calc_length())
        side = sum((g.normal for g in e.link_faces), Vector()).normalized()
        v = bmesh.ops.subdivide_edges(bm, edges=[e], cuts=1)["geom_inner"][0]
        v.co = settle(v.co, side)
        bmesh.ops.triangulate(bm, faces=[g for g in v.link_faces if len(g.verts) > 3])
        bm.faces.index_update(); bm.faces.ensure_lookup_table()
    bad = [f for f in bm.faces if out(f) > .0005 and f.calc_area() < .02]
    bmesh.ops.delete(bm, geom=bad, context='FACES')


def inner_shell(o, args, want, budget, name):
    """guscio interno di una cella: copia leggera della pelle, rovesciata e rientrata; texture a ordinate e correnti in metri"""
    from mount_pilot import reduce
    me = subset(o.data, lambda f: args[f.index] == want, name)
    for a in [a.name for a in me.attributes if a.name == "custom_normal"]:
        me.attributes.remove(me.attributes[a])
    n = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(n)
    n.matrix_world = o.matrix_world
    bpy.context.view_layer.update()
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    if o.name.startswith("Wing"):                                      # le feritoie dei diruttori restano fuori dal guscio: hanno i loro pozzetti
        from lod import fill_holes
        fill_holes(bm)
    if sum(len(f.verts) - 2 for f in bm.faces) > budget:               # prima le facce quasi complanari (l'ala ha sezione costante): non spostano nulla, la decimazione si'
        bmesh.ops.dissolve_limit(bm, angle_limit=.05, verts=bm.verts, edges=bm.edges)
        bmesh.ops.triangulate(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    if tris(n) > budget:
        reduce(n, budget)
        me = n.data
    # rientro (sink). Si misura contro la pelle vera, cosi' il guscio semplificato non sporge
    bm0 = bmesh.new(); bm0.from_mesh(o.data)
    tree = BVHTree.FromBMesh(bm0)
    bm = bmesh.new(); bm.from_mesh(me); bm.normal_update()
    mv = {}
    for v in bm.verts:
        co, no, _i, _d = tree.find_nearest(v.co)
        no = v.normal if v.normal.length > .5 and v.normal.dot(no) > .2 else no
        hit = tree.ray_cast(co - no * 1e-3, -no)
        t = hit[3] if hit[0] else .2
        mv[v] = sink(tree, co, no, t)
    for v, co in mv.items():
        v.co = co
    bm.faces.index_update()
    keep_inside(bm, tree, max(int(budget * .6), 10))
    bmesh.ops.reverse_faces(bm, faces=bm.faces)
    lay = bm.loops.layers.uv.get("UVMap")
    dmg = bm.loops.layers.uv.get(UV)
    for f in bm.faces:
        f.smooth, f.material_index = True, 0
        for l in f.loops:
            l[lay].uv = l[dmg].uv * (TILE / IN_TILE)
    bm.to_mesh(me); bm.free(); bm0.free()
    me.uv_layers.remove(me.uv_layers[UV])
    me.materials.clear(); me.materials.append(bpy.data.materials["OV10_DmgInner"])
    n.vertex_groups.clear()
    if o.animation_data and o.animation_data.action:                  # flap e alettoni: la corsa sta sulla mesh stessa, il guscio la segue solo se ne e' figlio
        n.parent = o
        n.matrix_parent_inverse, n.matrix_basis = Matrix.Identity(4), Matrix.Identity(4)
    else:
        n.parent = o.parent
        n.matrix_parent_inverse = o.matrix_parent_inverse.copy()
        n.matrix_basis = o.matrix_basis.copy()
    key_visible(n, want, {-1: False, ON: True})
    return n


# ---------------------------------------------------------------- moncone

def cut_outline(o, y):
    """contorno del taglio: anello dei bordi liberi della mesh a quota y, in ordine, con le UV della vernice"""
    bm = bmesh.new(); bm.from_mesh(o.data)
    M, lay = o.matrix_world, bm.loops.layers.uv["UVMap"]
    edges = [e for e in bm.edges if e.is_boundary and all(abs((M @ v.co).y - y) < 1e-4 for v in e.verts)]
    link, uv = {}, {}
    key = lambda v: tuple(round(c, 4) for c in M @ v.co)
    for e in edges:
        a, b = map(key, e.verts)
        link.setdefault(a, set()).add(b); link.setdefault(b, set()).add(a)
        l = e.link_loops[0]
        uv[key(l.vert)] = l[lay].uv.copy(); uv[key(l.link_loop_next.vert)] = l.link_loop_next[lay].uv.copy()
    best = []
    todo = set(link)
    while todo:
        start = max(todo, key=lambda p: p[0])
        ring, prev = [start], None
        while True:
            nxt = [q for q in link[ring[-1]] if q != prev and (q not in ring or q == start and len(ring) > 2)]
            if not nxt or nxt[0] == start: break
            prev = ring[-1]; ring.append(nxt[0])
        todo -= set(ring)
        if len(ring) > len(best): best = ring
    bm.free()
    return [Vector(p) for p in best], [uv[p] for p in best]


RIB = lambda x, z: (x / 2.4, z / .6)                # striscia ov10d_dmg_rib: 2.4 x 0.6 m (damage_paint.structure)


def add_mesh(name, V, F, UVs, mat, two=False):
    from objects_custom_props import get_edm_props
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in V], [], F)
    lay = me.uv_layers.new(name="UVMap")
    for p in me.polygons:
        for li, vi in zip(p.loop_indices, p.vertices):
            lay.data[li].uv = UVs[vi]
    me.materials.append(bpy.data.materials[mat])
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    get_edm_props(o).TWO_SIDED = two
    return o


def stump(piece, y0, out, name, level, seed):
    """radice strappata dell'ala. piece = mesh che ha il bordo del taglio, out = +1 se la rottura guarda verso +y. Centina rientrata, due longheroni tranciati, lamiera a brandelli"""
    from mathutils.geometry import tessellate_polygon
    rng = np.random.default_rng(seed)
    P, U = cut_outline(piece, y0)
    if len(P) < 3:
        raise RuntimeError("taglio dell'ala non trovato: " + piece.name)
    if sum(P[i].x * P[i - 1].z - P[i - 1].x * P[i].z for i in range(len(P))) < 0:
        P, U = P[::-1], U[::-1]                                       # verso unico: antiorario visto da +y
    n = len(P)
    x0, x1 = min(p.x for p in P), max(p.x for p in P)
    zc = lambda x: np.mean([p.z for p in sorted(P, key=lambda p: abs(p.x - x))[:4]])
    made = []
    deep = 0.0 if level >= 3 else .02 if out * y0 > 0 else .010                                  # piu' in dentro la pelle della trave, che buca la sezione, coprirebbe la centina; nel rottame lo farebbe la faccia di testa del tratto d'ala a y = 2.575
    # centina, chiude la sezione
    C = [Vector((p.x, y0 - out * deep, p.z)) for p in P]
    zmid = (min(p.z for p in P) + max(p.z for p in P)) / 2
    ruv = [RIB(p.x - x0, .45 + max(min(p.z - zmid, .145), -.145)) for p in P]
    F = [tuple(t) for t in tessellate_polygon([[Vector((p.x, p.z, 0)) for p in P]])]
    def facing(f, V):
        a, b, c = (V[i] for i in f)
        return f if (b - a).cross(c - a).y * out > 0 else f[::-1]
    F = [facing(f, C) for f in F if (C[f[1]] - C[f[0]]).cross(C[f[2]] - C[f[0]]).length > 1e-9]
    V, Q = list(C), list(ruv)
    if deep:                                                          # parete interna fra il taglio e la centina
        k = len(V)
        V += [p.copy() for p in P]
        Q = Q + [RIB(p.x - x0, .02) for p in P]
        for i in range(n):
            j = (i + 1) % n
            quad = (i, j, k + j, k + i)
            nr = (V[quad[1]] - V[quad[0]]).cross(V[quad[2]] - V[quad[0]])
            inward = Vector(((x0 + x1) / 2 - V[i].x, 0, zmid - V[i].z))
            F.append(quad if nr.dot(inward) > 0 else quad[::-1])
    made.append(add_mesh(name + "_rib", V, F, Q, "OV10_DmgRib"))
    if level >= 3:
        return made
    # longheroni: due anime con le solette, tranciate a dente. Al 22% e al 62% della corda STIMA
    V, F, Q = [], [], []
    for frac, ln in ((.78, .16), (.38, .22)):
        x = x0 + frac * (x1 - x0)
        zs = [p.z for p in P if abs(p.x - x) < .16]
        lo, hi = min(zs) + .012, max(zs) - .012
        steps = 6 if level == 0 else 3
        tip = ln * (1 + rng.uniform(-.45, .45, steps + 1))
        k = len(V)
        for i in range(steps + 1):
            z = lo + (hi - lo) * i / steps
            for y in (-deep, tip[i]):
                V.append(Vector((x + (.012 * rng.uniform(-1, 1) if y > 0 else 0), y0 + out * y, z)))
                Q.append(RIB(.2 + y + frac, .155 + .14 * i / steps))
        F += [(k + 2 * i, k + 2 * i + 1, k + 2 * i + 3, k + 2 * i + 2) for i in range(steps)]
        for z, t in ((lo, tip[0]), (hi, tip[-1])):                    # solette
            k = len(V)
            for dx in (-.028, .028):
                for y in (-deep, t * rng.uniform(.6, 1.1)):
                    V.append(Vector((x + dx, y0 + out * y, z))); Q.append(RIB(.5 + y + frac, .20 + dx))
            F.append((k, k + 1, k + 3, k + 2))
    made.append(add_mesh(name + "_spar", V, F, Q, "OV10_DmgRib", two=True))
    # lamiera strappata: brandelli dal bordo, fuori con la vernice dell'ala, dentro nuda
    L = [0.0]
    for i in range(n): L.append(L[-1] + (P[(i + 1) % n] - P[i]).length)
    step = {0: .034, 1: .09, 2: .22}[level]
    m = max(int(L[-1] / step), 12)
    base, buv, tips = [], [], []
    walk = 0.0
    for i in range(m):
        q = L[-1] * i / m
        k = min(int(np.searchsorted(L, q, 'right')) - 1, n - 1)
        f = (q - L[k]) / max(L[k + 1] - L[k], 1e-9)
        a, b = P[k], P[(k + 1) % n]
        base.append(a.lerp(b, f)); buv.append(U[k].lerp(U[(k + 1) % n], f) if (U[k] - U[(k + 1) % n]).length < .05 else U[k].copy())
        walk = .65 * walk + rng.normal(0, .030)
        reach = max(.006, .040 + walk + (rng.uniform(.03, .11) if rng.random() < .16 else 0) - (.03 if i % 2 else 0))
        c = Vector((base[-1].x, 0, zc(base[-1].x)))
        off = Vector((0, 0, 1 if base[-1].z > c.z else -1)) * reach * rng.uniform(-.35, .45)
        tips.append(base[-1] + Vector((rng.normal(0, .008), out * reach, 0)) + off)
    V = base + tips
    F = []
    for i in range(m):
        j = (i + 1) % m
        for f in ((i, j, m + j), (i, m + j, m + i)):
            a, b, c = (V[q] for q in f)
            nr = (b - a).cross(c - a)
            outw = Vector((0, 0, 1 if (a.z + b.z + c.z) / 3 > zc((a.x + b.x + c.x) / 3) else -1))
            if a.x > x1 - .04: outw = Vector((1, 0, 0))
            if a.x < x0 + .04: outw = Vector((-1, 0, 0))
            F.append(f if nr.dot(outw) > 0 else f[::-1])
    made.append(add_mesh(name + "_skin", V, F, buv + buv, "OV10_Paint_B"))
    V2 = [v - Vector((0, 0, .0015 if v.z > zc(v.x) else -.0015)) for v in V]
    made.append(add_mesh(name + "_skin_in", V2, [f[::-1] for f in F], [RIB(L[-1] * (i % m) / m % 2.4, .13 if i < m else .01) for i in range(2 * m)], "OV10_DmgRib"))
    if level == 0:                                                    # tubo del carburante e due cavi che pendono
        for x, z, r, ln, dr in ((x0 + .60 * (x1 - x0), 0, .016, .17, .02), (x0 + .52 * (x1 - x0), .03, .005, .26, .10), (x0 + .47 * (x1 - x0), -.02, .004, .20, .12)):
            V, F, Q, ring = [], [], [], 6
            zz = zc(x) if abs(z) > 1 else zmid + z
            for i in range(5):
                t = i / 4
                cc = Vector((x + .02 * np.sin(3 * t), y0 + out * (-deep + (ln + deep) * t), zz - dr * t * t))
                for a in range(ring):
                    w = 2 * pi * a / ring
                    V.append(cc + Vector((r * np.cos(w), 0, r * np.sin(w)))); Q.append(RIB(.3 * t, .16 + .1 * a / ring))
            for i in range(4):
                for a in range(ring):
                    b = (a + 1) % ring
                    F.append((i * ring + a, i * ring + b, (i + 1) * ring + b, (i + 1) * ring + a))
            made.append(add_mesh(name + "_line%d" % int(r * 1000), V, F, Q, "OV10_DmgRib", two=True))
    return made


def join(objs, name):
    """unisce le mesh (stessi materiali restano gruppi) in un oggetto solo, fermo nel mondo"""
    for o in objs:
        w = o.matrix_world.copy()
        o.animation_data_clear()
        o.data = o.data.copy()
        o.parent = None
        o.matrix_world = w
    bpy.context.view_layer.update()
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    objs[0].name = name
    return objs[0]


# ---------------------------------------------------------------- pneumatici

def gear_down():
    """posa col carrello esteso e tutto il resto a zero (ruote dritte e ferme, ammortizzatori scarichi); rende la funzione che rimette le animazioni"""
    sc = bpy.context.scene
    sc.frame_set(100)
    bpy.context.view_layer.update()
    held = []
    for o in bpy.data.objects:
        if o.animation_data and o.animation_data.action and o.animation_data.action.name.split("_")[0] not in ("0", "3", "5"):
            held.append((o, o.animation_data.action, o.matrix_basis.copy()))
    for o, _a, m in held:
        o.animation_data.action = None
        o.matrix_basis = m
    sc.frame_set(200)
    bpy.context.view_layer.update()
    def back():
        for o, act, _m in held: o.animation_data.action = act
        sc.frame_set(100)
        bpy.context.view_layer.update()
    return back


def flat_tyre(wheel, spin, arg, level):
    """gomma a terra: toro ridisegnato attorno al cerchio, fermo (figlio di chi porta il vuoto che gira: l'impronta resta in basso), schiacciato e allargato sotto.
    Il fondo sta 25 mm sopra il suolo (gear.py disegna la gomma gonfia piu' grande del raggio schiacciato dal peso: si parte da quello): DCS non risulta abbassare la gamba per una gomma a terra (NON verificato) e di piu' la ruota
    galleggerebbe. Schiacciamento e rigonfiamento STIMA"""
    from mathutils.geometry import barycentric_transform
    back = gear_down()
    M = wheel.matrix_world.copy()
    H = spin.parent.matrix_world.copy()
    c = spin.matrix_world.translation.copy()
    pts = [M @ v.co - c for v in wheel.data.vertices]
    yc = (min(p.y for p in pts) + max(p.y for p in pts)) / 2
    half_w = (max(p.y for p in pts) - min(p.y for p in pts)) / 2
    rad = [(p.x ** 2 + p.z ** 2) ** .5 for p in pts]
    R, r0 = max(rad), min(rad)
    seg, arc = {0: (32, 11), 1: (24, 7), 2: (12, 4)}[level]
    prof = []                                                          # sezione: arco esterno da un tallone all'altro, poi il canale del cerchio
    for i in range(arc):
        f = pi * (-.60 + 1.20 * i / (arc - 1))
        rc, rh = (R + r0 * 1.04) / 2, (R - r0 * 1.04) / 2
        prof.append((rc + rh * np.sign(np.cos(f)) * abs(np.cos(f)) ** .75, half_w * np.sign(np.sin(f)) * abs(np.sin(f)) ** .8))
    prof += [(r0, prof[-1][1] * .55), (r0, prof[0][1] * .55)]
    import gear
    D = gear.NOSE if wheel.name.startswith("Nose") else gear.MAIN
    h, m = R - (D["RV"] - D["R"]) - .025, len(prof)
    V, rest_pts = [], []
    for j in range(seg):
        th = 2 * pi * j / seg
        th -= .35 * np.sin(th) if level < 2 else 0                     # anelli piu' fitti in basso (th = 0)
        for r, y in prof:
            out = min(max((r - r0) / (R - r0), 0), 1)
            rest_pts.append(Vector((r * np.sin(th), y + yc, -r * np.cos(th))))
            r2 = r - out * (.010 + .004 * np.sin(5 * th))              # pelle floscia
            x, d = r2 * np.sin(th), r2 * np.cos(th)
            near = np.exp(-(((th + pi) % (2 * pi) - pi) / .62) ** 2)
            if d > h * .985: d = h * .985 + (d - h * .985) * .3
            y2 = y * (1 + .34 * near * np.sin(pi * min(out * 1.05, 1)) ** .7 + .20 * near * out)
            V.append(Vector((x, y2 + yc, -min(d, h))))
    bm = bmesh.new(); bm.from_mesh(wheel.data); bm.transform(M); bmesh.ops.translate(bm, verts=bm.verts, vec=-c)
    bmesh.ops.triangulate(bm, faces=bm.faces); bm.faces.ensure_lookup_table()
    tree, lay = BVHTree.FromBMesh(bm), bm.loops.layers.uv["UVMap"]
    F, U = [], []
    for j in range(seg):
        k = (j + 1) % seg
        for i in range(m):
            l = (i + 1) % m
            f = (j * m + i, j * m + l, k * m + l, k * m + i)
            mid = sum((rest_pts[q] for q in f), Vector()) / 4
            tri = bm.faces[tree.find_nearest(mid)[2]]                  # UV della faccia piu' vicina della gomma vera: stessa vernice, stesse scanalature
            A = [x.vert.co for x in tri.loops]
            B = [Vector((*x[lay].uv, 0)) for x in tri.loops]
            F.append(f); U.append([barycentric_transform(rest_pts[q], *A, *B).xy for q in f])
    bm.free()
    a, b, d = (V[q] for q in F[0][:3])                                 # verso delle facce: la prima e' sul fianco o sul battistrada, fuori dal toro
    mid = V[0] - Vector((((R + r0) / 2) * 0, yc, -(R + r0) / 2))
    flip = (b - a).cross(d - a).dot(mid) < 0
    inv = H.inverted()
    me = bpy.data.meshes.new("Flat_" + wheel.name)
    me.from_pydata([inv @ (v + c) for v in V], [], [f[::-1] if flip else f for f in F])
    uvl = me.uv_layers.new(name="UVMap")
    for p, u in zip(me.polygons, U):
        for li, q in zip(p.loop_indices, u[::-1] if flip else u): uvl.data[li].uv = q
        p.use_smooth = True
    me.materials.append(wheel.data.materials[0])
    o = bpy.data.objects.new("Flat_" + wheel.name, me)
    bpy.context.scene.collection.objects.link(o)
    o.parent = spin.parent
    back()
    key_visible(o, arg, {-1: False, FLAT: True})
    key_visible(wheel, arg, {-1: True, FLAT: False})
    return o


def bay_liner(name, budget, arg=152):
    """fuori di un vano (carico, carrello): senza, da un foro della pelle si vedrebbe l'interno chiaro del vano, le cui facce verso di noi sono scartate"""
    from mount_pilot import reduce
    src = bpy.data.objects.get(name)
    if src is None:
        return []
    n = src.copy(); n.data = src.data.copy(); n.name = "Inner_%s_%d" % (name, arg)
    bpy.context.scene.collection.objects.link(n)
    if tris(n) > budget:
        reduce(n, budget)
    me = n.data
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.reverse_faces(bm, faces=bm.faces)
    lay = bm.loops.layers.uv["UVMap"]
    for f in bm.faces:
        for l in f.loops:
            p = n.matrix_world @ l.vert.co
            l[lay].uv = (p.x / IN_TILE, (p.z + p.y) / IN_TILE)
    bm.to_mesh(me); bm.free()
    me.materials.clear(); me.materials.append(bpy.data.materials["OV10_DmgInner"])
    key_visible(n, arg, {-1: False, ON: True})
    return [n]


def buried_wing(level):
    """l'ala passa dentro le travi e la fusoliera: da un foro si vedrebbe la sua vernice mimetica al posto dell'interno. La copre una striscia di struttura per ventre e dorso, 6 mm fuori
    dalla pelle dell'ala e larga quanto il corpo la nasconde (il corpo sta da tutti e due i lati, lungo y): ad aereo intatto non la vede nessuno, quindi non serve una visibilita'"""
    def tree(n):
        b = bmesh.new(); b.from_mesh(bpy.data.objects[n].data); b.transform(bpy.data.objects[n].matrix_world)
        t = BVHTree.FromBMesh(b); b.free()
        return t
    wing = tree("Wing")
    V, F = [], []
    for name, mid in (("Fuselage", 0), ("Boom_L", 2.2), ("Boom_R", -2.2)):
        body = tree(name)
        for up in (1, -1):
            row = None
            for x in (.605, .57, .48, .30, .05, -.25, -.55, -.85, -1.15, -1.40, -1.60):
                def at(y):
                    h = wing.ray_cast(Vector((x, y, .6 + up)), Vector((0, 0, -up)))[0]
                    if not h: return None
                    p = h + Vector((0, 0, .006 * up))
                    d = [body.ray_cast(p, Vector((0, k, 0))) for k in (1, -1)]
                    return p if all(q[0] and q[3] > .015 for q in d) else None
                ends = []
                for k in (1, -1):                                      # dal mezzo verso i lati, finche' il corpo copre
                    y = mid
                    while at(y) and abs(y) < CUT_Y - .01: y += .01 * k
                    ends.append(at(y - .01 * k))
                new = None
                if all(ends) and ends[0].y - ends[1].y > .06:
                    new = len(V); V += ends
                if row is not None and new is not None:
                    f = (row, row + 1, new + 1, new)
                    F.append(f if (V[f[1]] - V[f[0]]).cross(V[f[2]] - V[f[0]]).z * up > 0 else f[::-1])
                row = new
    o = add_mesh("Lining_wing", V, F, [(p.x / IN_TILE, p.y / IN_TILE) for p in V], "OV10_DmgInner")
    print("DANNI livello %d: striscia sull'ala dentro travi e fusoliera, %d triangoli" % (level, tris(o)))
    return [o]


def dispenser_back(s, sg):
    """la pelle della trave e' aperta dietro gli scaricatori ALE-39: un fondo scuro, visto da dentro, chiude la luce che passerebbe fra le cartucce"""
    q = [o.matrix_world @ v.co for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith("Dispenser_") and o.name.endswith("_" + s) for v in o.data.vertices]
    if not q:
        return []
    x0, x1, z0, z1 = min(p.x for p in q), max(p.x for p in q), min(p.z for p in q), max(p.z for p in q)
    y = min(p.y * sg for p in q) * sg - sg * .012
    V = [Vector(p) for p in ((x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1))]
    f = (0, 1, 2, 3)
    if (V[1] - V[0]).cross(V[2] - V[0]).y * sg > 0:                    # guarda verso l'interno della trave
        f = f[::-1]
    a = SIDE[s]["tail"]
    o = add_mesh("Inner_Dispenser_%s_%d" % (s, a), V, [f], [(p.x / IN_TILE, p.z / IN_TILE) for p in V], "OV10_DmgInner")
    key_visible(o, a, {-1: False, ON: True})
    return [o]


def trim_pylons():
    """la testa dei piloni alari sporge dentro l'ala: da uno squarcio si vedrebbe. La si accorcia a 12 mm sopra la pelle inferiore, dove resta nascosta;
    i punti scorrono lungo i loro spigoli (e cosi' le UV), quindi la parte in vista non cambia"""
    for s in "LR":
        o, w = bpy.data.objects.get("WingPylon_" + s), bpy.data.objects.get("Wing_%s_out" % s)
        if not o or not w:
            continue
        me = o.data = o.data.copy()
        nr = np.empty(len(me.loops) * 3, np.float32); me.loops.foreach_get("normal", nr)
        at = me.attributes.new("n0", 'FLOAT_VECTOR', 'CORNER'); at.data.foreach_set("vector", nr)
        bw = bmesh.new(); bw.from_mesh(w.data); bw.transform(w.matrix_world)
        tree = BVHTree.FromBMesh(bw)
        M, inv = o.matrix_world, o.matrix_world.inverted()
        bm = bmesh.new(); bm.from_mesh(me)
        lay = bm.loops.layers.uv["UVMap"]
        move = {}
        for v in bm.verts:
            p = M @ v.co
            low = min((e.other_vert(v) for e in v.link_edges), key=lambda u: (M @ u.co).z, default=None)
            if low is None or (M @ low.co).z > p.z - .01:
                continue
            q = M @ low.co
            d = p - q
            hit = tree.ray_cast(q, d.normalized(), d.length)
            if hit[0] and hit[3] + .012 < d.length:
                move[v] = (low, (hit[3] + .012) / d.length)
        for v, (low, k) in move.items():
            for l in v.link_loops:
                for m in (l.link_loop_next, l.link_loop_prev):
                    if m.vert is low:
                        l[lay].uv = m[lay].uv.lerp(l[lay].uv, k)
        done = {v: low.co.lerp(v.co, k) for v, (low, k) in move.items()}
        for v, co in done.items():
            v.co = co
        caps = [f for f in bm.faces if len(f.verts) > 6 and f.normal.z > .7 and (M @ f.calc_center_median()).z > .3]       # coperchio della testa: sta tutto dentro l'ala e scavalca la pelle concava
        bmesh.ops.delete(bm, geom=caps, context='FACES')
        bm.to_mesh(me); bm.free(); bw.free()
        restore_normals(me)
        print("DANNI pilone %s: %d punti accorciati, %d coperchi tolti" % (s, len(done), len(caps)))


# ---------------------------------------------------------------- materiali

def images():
    d = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "textures")
    for n in ("diff", "mask", "normal", "in_diff", "in_roughmet", "rib_diff", "rib_roughmet", "glass_diff", "glass_mask", "glass_normal"):
        n = "ov10d_dmg_" + n
        if n not in bpy.data.images:
            im = bpy.data.images.load(os.path.join(d, n + ".png"))
            im.name = n
            if n.endswith(("mask", "normal", "roughmet")):
                im.colorspace_settings.name = 'Non-Color'
                im.alpha_mode = 'CHANNEL_PACKED'
            elif n.endswith("glass_diff"):
                im.alpha_mode = 'CHANNEL_PACKED'


def materials():
    """materiali della struttura, come Principled: to_edm in export_edm.py li converte con gli altri (diff e roughmet dal nome)"""
    images()
    for name, img in (("OV10_DmgInner", "ov10d_dmg_in_diff"), ("OV10_DmgRib", "ov10d_dmg_rib_diff")):
        if name in bpy.data.materials:
            continue
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        t = m.node_tree.nodes.new("ShaderNodeTexImage")
        t.image = bpy.data.images[img]
        b = m.node_tree.nodes["Principled BSDF"]
        m.node_tree.links.new(t.outputs["Color"], b.inputs["Base Color"])
        b.inputs["Roughness"].default_value = .8


def link_damage(mat, grp):
    """texture dei danni su un materiale ED gia' convertito (vernici e vetro)"""
    pre = "ov10d_dmg_glass" if "Glass" in mat.name else "ov10d_dmg"
    nt = mat.node_tree
    uv = nt.nodes.new("ShaderNodeUVMap")
    uv.uv_map = UV
    for img, out, sock in ((pre + "_diff", "Color", "Damage Base"), (pre + "_normal", "Color", "Damage Normal (Non-Color)"),
                           (pre + "_mask", "Color", "Damage Map (Non-Color)")):
        n = nt.nodes.new("ShaderNodeTexImage")
        n.image = bpy.data.images[img]
        nt.links.new(uv.outputs["UV"], n.inputs["Vector"])
        nt.links.new(n.outputs[out], grp.inputs[sock])


# ---------------------------------------------------------------- tutto insieme

FIXED = ("Spoiler_%s_", "Lamp_tip_%s", "WingTipBase_%s", "Static_wing_%s", "WingFit_%s", "AileronRod_%s", "WingPylon_%s", "CowlFillet_%s_tip")      # solidali all'ala esterna; del raccordo della gondola solo la parte oltre il taglio (split_wing)
WITH_WING = ("Aileron_%s", "Flap_%s_out") + FIXED      # squadretta, contrappesi e generatori di vortici sono figli dell'alettone e lo seguono


def prepare():
    """prima di lod.simplify"""
    images()
    _used.clear()
    fr = bpy.context.scene.frame_current
    bpy.context.scene.frame_set(100)                                   # superfici neutre, porte chiuse
    bpy.context.view_layer.update()
    plan = layout()
    bpy.context.scene.frame_set(fr)
    return plan


def apply(level, plan):
    """dopo lod.simplify, prima dei materiali e delle altre visibilita' di export_edm.py"""
    where, tubes = plan
    materials()
    sc = bpy.context.scene
    fr = sc.frame_current
    sc.frame_set(100)
    bpy.context.view_layer.update()
    wings = split_wing()
    if level <= 2:
        split_cells()
    get = bpy.data.objects.get
    inner = {}
    if level <= 2:                                                     # oltre 1000 m un foro e' sotto il pixel e la maschera, letta senza mipmap, sfarfallerebbe
        for name, cell, kind, budget in parts():
            o = get(name)
            if o is None:
                continue
            args = damage_uv(o, name, cell, kind, where, tubes.get(name), tubes.get("Boom_" + (name.split("_")[1] if name.startswith("Cowl") else name[-1])))
            if budget:
                for a in sorted(set(args)):
                    q = budget[level] * sum(1 for k in args if k == a) / len(args)
                    inner.setdefault(name, []).append(inner_shell(o, args, a, max(int(q), 12), "Inner_%s_%d" % (name, a)))
        inner["Fuselage"] += bay_liner("CargoBay", (100, 60, 20)[level]) + bay_liner("CargoDoor_in", (80, 50, 16)[level])
        inner["Fuselage"] += bay_liner("GearBay_nose", 20, 146) + bay_liner("GearBay_nose", 20, 65) + bay_liner("GearBay_nose_aft", 20, 65)
        for s, sg in (("L", 1), ("R", -1)):
            inner["Boom_" + s] += bay_liner("GearBay_" + s, 20, SIDE[s]["eng"]) + bay_liner("GearBay_" + s, 20, SIDE[s]["tail"]) + dispenser_back(s, sg)
        inner["Fuselage"] += buried_wing(level)
        if not level:                                                  # da 100 m in su non si distingue, e sulle mesh semplificate sposterebbe punti in vista
            trim_pylons()
    for o in inner.get("Fuselage", []) + inner.get("CargoDoor", []):   # dall'abitacolo si vedrebbero da dentro: spariscono con gli altri interni (114)
        p = o.parent
        e = gate(114, {-1: True, .99: False}, "Hide_" + o.name, [o], p)
    # pezzi che si staccano
    for s, sg in (("L", 1), ("R", -1)):
        a = SIDE[s]
        made = stump(wings[s], sg * CUT_Y, sg, "Stump_" + s, level, 11 if s == "L" else 12)
        g = gate(a["out"], {-1: False, OFF: True}, "Stump_%s_on" % s, made)
        kids = [o for o in bpy.data.objects if o.parent is None and o.type in ('MESH', 'EMPTY') and not o.name.startswith("CONN_")
                and (o.name.startswith(tuple(n % s for n in WITH_WING)) or o in [wings[s]] + sum((inner.get(n % s, []) for n in ("Wing_%s_out", "Aileron_%s", "Flap_%s_out")), []))]
        for n, arg in (("Aileron_%s" % s, a["ail"]), ("Flap_%s_out" % s, a["flap_out"])):
            one = [o for o in kids if o.name == n or o in inner.get(n, []) or n == "Aileron_" + s and o.name == "AileronRod_" + s]      # l'asta senza squadretta resterebbe per aria
            if one:
                kids = [o for o in kids if o not in one] + [gate(arg, {-1: True, OFF: False}, "Off_" + n, one)]
        gate(a["out"], {-1: True, OFF: False}, "Off_Wing_" + s, kids)
        n = "Flap_%s_in" % s
        gate(a["flap_in"], {-1: True, OFF: False}, "Off_" + n, [o for o in [get(n)] + inner.get(n, []) if o])
        root = get("Rudder_%s_hinge" % s) or get("Rudder_" + s)
        gate(a["rud"], {-1: True, OFF: False}, "Off_Rudder_" + s, [root])
    root = get("Elevator_ax") or get("Elevator")
    gate(240, {-1: True, OFF: False}, "Off_Elevator", [root])
    # gomme
    if level <= 2:
        for w, spin, arg in (("NoseWheel", "NoseSpin", 134), ("MainWheel_L", "MainSpin_L", 136), ("MainWheel_R", "MainSpin_R", 135)):
            if get(w) and get(spin):
                flat_tyre(get(w), get(spin), arg, level)
    sc.frame_set(fr)
    new = [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith(("Inner_", "Lining_", "Stump_", "Flat_"))]
    print("DANNI livello %d: triangoli in piu' %d (interni %d, monconi %d, gomme %d)" % (
        (level, sum(map(tris, new))) + tuple(sum(tris(o) for o in new if o.name.startswith(k)) for k in (("Inner_", "Lining_"), "Stump_", "Flat_"))))


# ---------------------------------------------------------------- rottami

def debris():
    """nome del file -> oggetti, dalla scena intera appena aperta (niente apply): stessi assi e stessa origine dell'aereo, come i rottami di MB-339 e C-101"""
    sc = bpy.context.scene
    sc.frame_set(100)
    bpy.context.view_layer.update()
    materials()
    wings = split_wing()
    out = {}
    get = bpy.data.objects.get
    for s, tag, sg in (("L", "sx", 1), ("R", "dx", -1)):
        made = stump(wings[s], sg * CUT_Y, -sg, "Root_" + s, 0, 21 if s == "L" else 22)
        names = [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith(tuple(n % s for n in FIXED if n != "AileronRod_%s"))]
        out["ov10_rottame_ala_" + tag] = [wings[s]] + made + names
        out["ov10_rottame_alettone_" + tag] = [get(n + s) for n in ("Aileron_", "AileronTab_", "AileronHorn_", "AileronBalance_", "AileronVG_")]
        out["ov10_rottame_flap_int_" + tag] = [get("Flap_%s_in" % s)]
        out["ov10_rottame_flap_est_" + tag] = [get("Flap_%s_out" % s)]
        out["ov10_rottame_timone_" + tag] = [get("Rudder_" + s), get("Static_rudder_" + s)]
    out["ov10_rottame_equilibratore"] = [get("Elevator"), get("ElevatorBalance"), get("ElevatorRods")]
    return out
