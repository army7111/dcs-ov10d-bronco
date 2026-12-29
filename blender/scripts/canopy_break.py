"""
Eiezione, quello che cambia sull'aereo: il pannello superiore del tettuccio che si rompe, il sedile che non c'e' piu', le guide che restano.

Fatti:
  - "The top panels are penetrated by the seats in the event of ejection" [NATOPS OV-10D 1-41]: niente sgancio, porte, telai e parabrezza restano.
  - Rompitettuccio in cima al sedile [fig. 1-20, n. 1]: il vetro si apre da li'. Osservatore fuori a 0.4 s, pilota a 0.8 s [1-43]: due pannelli, due argomenti.
  - Pianta del tetto [fig. 1-1 e 1-6, concordi]: due pannelli e una traversa sola, 0.12 m dietro il montante delle porte (s 2.88, misurata: 2.90 e 2.86). Il modello
    ne aveva tre: una troppo avanti e due (s 3.54 e 3.90) sopra l'osservatore. Il sedile, inclinato di 15 gradi, le avrebbe attraversate: fix_bars() le corregge.
  - "Four sets of slides mounted on brackets for the catapult on the cockpit bulkheads" [ejectionsite.com/lw3bseat.htm, solo il testo].
STIME: vetro da 6 mm, disegno della rottura, orlo che resta, velocita' dei frammenti (aereo a 100 nodi), forma e misure di guide, staffe e tubo della catapulta.

Argomenti (contratto, cap. 2), uguali nell'esterno e nell'abitacolo:
  440 pannello del pilota, 441 dell'osservatore: 0 intero, sopra ON rotto; da 0 a 1 in T secondi volano i frammenti, a 1 resta solo l'orlo.
  50 e 472 (pilot_body_arg, li scrive DCS): figura fino a 0.5 (export_edm.py), sedile fino a 0.99, guide in vista da 0.99, come C-101 e MB-339.

install()  nel .blend (patch_ejection.py, build_exterior.py): traverse, orlo, frammenti, guide, vuoti dei sedili. Si puo' ripetere: rifa' da capo quello che e' suo.
split()    all'esportazione, dopo i danni e i livelli: stacca i due pannelli interi da "Canopy", che nel .blend resta un pezzo solo per tutti gli altri strumenti.
"""
import os
import textwrap
from math import cos, pi, radians, sin

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import tessellate_polygon

ARG = {"front": 440, "rear": 441}
BODY = {"front": 50, "rear": 472}
ON, GONE = .004, .99
T = .9                                              # secondi per portare l'argomento da 0 a 1: e' il numero da scrivere in Bailout [STIMA]
BAR = 2.88                                          # stazione della traversa fra i due pannelli [fig. 1-1, 1-6]
THICK = .006
WIND = 50.0                                         # m/s, 100 nodi
TILT = radians(15)                                  # inclinazione dello schienale misurata sul sedile del modello: e' la direzione d'uscita
CUT = .352                                          # il taglio lungo le guide laterali: sotto CanopyFrame_rail a ogni stazione
OWN = ("CanopyBreak_", "SeatRail_", "SeatOff_")
GLASS, EDGE = "OV10_GlassBreak", "OV10_GlassEdge"
KEYS = (0, .015, .035, .06, .09, .13, .18, .24, .31, .39, .48, .58, .69, .80, .9)      # s
GRAY = ((133, 655), (395, 895), (820, 895))         # crepe a stella della texture dei vetri rotti che ci sono gia' dal primo fotogramma (pixel su 1024)


# ---------------------------------------------------------------- attrezzi

def props(o):
    from objects_custom_props import get_edm_props
    return get_edm_props(o)


def shape(bx):
    """superficie esatta del tettuccio (canopy.py); la tabella della fusoliera sta dentro build(), come in patch_doors_wiper.py"""
    import canopy, fuselage
    src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "build_exterior.py"), encoding="utf8").read()
    env = dict(vars(bx), fuselage=fuselage)
    exec(textwrap.dedent(src[src.index("    FUS = [\n"):src.index("    TUB_S0, TUB_S1")]), env)
    return canopy.Canopy(bx, env["FUS"])


def plane(cn, bx, s):
    """piano dell'anello alla stazione s: (punto, normale verso coda)"""
    r = cn.ring(s)
    a, b = bx.P(r[0], 0, r[1]), bx.P(r[2], 0, r[3])
    n = (b - a).cross(Vector((0, 1, 0))).normalized()
    return a, n if n.x < 0 else -n


def key_vis(o, arg, keys):
    """visibilita' a gradini sull'argomento; se l'oggetto si muove gia' con lo stesso argomento le chiavi vanno nella stessa azione"""
    for a, on in sorted(keys.items()):
        o.VISIBLE = on
        o.keyframe_insert("VISIBLE", frame=(a + 1) * 100)
    o.VISIBLE = True
    act = o.animation_data.action
    act.name = "%d_%s" % (arg, o.name)
    for fc in act.fcurves:
        if fc.data_path == "VISIBLE":
            for kp in fc.keyframe_points:
                kp.interpolation = 'CONSTANT'


def empty(name, parent=None):
    e = bpy.data.objects.new(name, None)
    e.empty_display_size = .05
    bpy.context.scene.collection.objects.link(e)
    e.parent = parent
    return e


def hang(o, parent):
    """cambia padre senza muovere (prop_blur.hang); parent sta fermo nell'origine"""
    inv = o.matrix_parent_inverse.copy()
    o.parent = parent
    o.matrix_parent_inverse = inv


def materials():
    """vetro rotto: come il vetro, ma con un nome suo, cosi' nell'abitacolo prende le texture dei danni senza toccare gli altri vetri. Bordo: la frattura, opaca e chiara"""
    import damage
    name = "ov10d_dmg_glass_diff"
    im = bpy.data.images.get(name)
    if im is None:
        im = bpy.data.images.load(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "textures", name + ".png"))
        im.name, im.alpha_mode = name, 'CHANNEL_PACKED'
        if bpy.data.filepath:
            im.filepath = "//textures/%s.png" % name
    if GLASS not in bpy.data.materials:
        bpy.data.materials["OV10_Glass"].copy().name = GLASS
    if EDGE not in bpy.data.materials:
        m = bpy.data.materials.new(EDGE)
        m.use_nodes = True
        m.diffuse_color = (.80, .88, .87, 1)
        t = m.node_tree.nodes.new("ShaderNodeTexImage")
        t.image = im
        b = m.node_tree.nodes["Principled BSDF"]
        m.node_tree.links.new(t.outputs["Color"], b.inputs["Base Color"])
        b.inputs["Roughness"].default_value = .35
    return [bpy.data.materials[GLASS], bpy.data.materials[EDGE]], damage.UV, damage.GLASS_TILE


# ---------------------------------------------------------------- traverse del tetto

def fix_bars(cn):
    """CanopyFrame_3 e _4 finiscono alle guide laterali; la traversa di CanopyFrame_2 arretra a BAR. UV e materiali restano"""
    done = []
    for n, s in (("CanopyFrame_2", None), ("CanopyFrame_3", 3.54), ("CanopyFrame_4", 3.90)):
        o = bpy.data.objects.get(n)
        if o is None:
            continue
        mid = [v.co.x for v in o.data.vertices if abs(v.co.y) < .30]
        if not mid or s is None and sum(mid) / len(mid) < 2.18:         # gia' a posto
            continue
        bm = bmesh.new(); bm.from_mesh(o.data)
        for y in (-.360, .360):
            bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-5, plane_co=(0, y, 0), plane_no=(0, 1, 0))
        roof = [f for f in bm.faces if abs(f.calc_center_median().y) < .360]
        if s is not None:
            bmesh.ops.delete(bm, geom=roof, context='FACES')
        else:
            got = bmesh.ops.split(bm, geom=roof)["geom"]
            a, b = cn.ring(2.755), cn.ring(BAR)
            for v in got:
                if isinstance(v, bmesh.types.BMVert):
                    y = min(abs(v.co.y), .372)
                    p, q = cn.at_y(a, y), cn.at_y(b, y)
                    v.co += Vector((p.x - q.x, 0, q.z - p.z))
        bm.to_mesh(o.data); bm.free()
        done.append(n)
    return done


# ---------------------------------------------------------------- disegno della rottura, nel piano (stazione s, y)

def pattern(cn, tag, seed):
    """(orlo esterno, orlo interno, frammenti, centro dell'urto). Crepe a raggiera dal rompitettuccio: i denti restano nel telaio, il resto vola"""
    rng = np.random.default_rng(seed)
    import canopy
    s0, s1 = (canopy.BOW, BAR) if tag == "front" else (BAR, canopy.ROOF)
    C = np.array((2.673 if tag == "front" else 3.905, .0))               # cima del sedile portata sul tetto lungo TILT
    H = np.array(((s0 + s1) / 2, 0.0)) * .6 + C * .4
    rail = lambda s: cn.rail(s)
    corners = [(s0, -1), (s0, 1), (s1, 1), (s1, -1)]
    outer, inner, notch = [], [], []
    for k in range(4):
        (a, u), (b, w) = corners[k], corners[(k + 1) % 4]
        along = np.array((b - a, (w - u) * .36))
        L = np.hypot(*along)
        cuts, x = [0.0], 0.0
        while True:
            x += rng.uniform(.035, .11)
            if x > L - .035: break
            cuts.append(x)
        for x in cuts:
            f = x / L
            s, side = a + (b - a) * f, u + (w - u) * f
            p = np.array((s, side * rail(s)))
            perp = abs(H[0] - a) if k in (0, 2) else rail(s)
            i = len(inner)
            tip = i % 2 == 1 and x > 0
            d = rng.uniform(.027, .042) if not tip else .040 + .13 * rng.random() ** 2.2
            if x == 0: d = rng.uniform(.05, .10); perp = min(perp, rail(s))                 # negli angoli resta di piu'
            if not tip: notch.append(i)
            outer.append(p)
            inner.append(p + (H - p) * min(d / perp, .55))
    n = len(inner)
    rays, last = [], None
    for i in notch:                                                                          # raggi: tacche distanti almeno 0.13 m
        if last is None or np.hypot(*(inner[i] - inner[last])) > .13:
            rays.append(i); last = i
    if np.hypot(*(inner[rays[0]] - inner[rays[-1]])) < .08: rays.pop()
    cells = []
    for q, a in enumerate(rays):
        b = rays[(q + 1) % len(rays)]
        rim = [inner[(a + j) % n] for j in range((b - a) % n + 1)]
        A, B = rim[0] - C, rim[-1] - C
        r = (np.hypot(*A) + np.hypot(*B)) / 2
        m = max(int(round((r - .07) / rng.uniform(.20, .30))), 1)
        fa = [min(.07 / np.hypot(*A), .5)] + [0] * (m - 1) + [1.0]
        fb = [min(.07 / np.hypot(*B), .5)] + [0] * (m - 1) + [1.0]
        for j in range(1, m):
            fa[j] = fa[0] + (1 - fa[0]) * (j / m + rng.uniform(-.13, .13) / m)
            fb[j] = fb[0] + (1 - fb[0]) * (j / m + rng.uniform(-.13, .13) / m)
        for j in range(m):
            far = rim if j == m - 1 else [C + A * fa[j + 1], C + (A * fa[j + 1] + B * fb[j + 1]) / 2 * rng.uniform(.96, 1.04), C + B * fb[j + 1]]
            near = [C + B * fb[j], C + A * fa[j]]
            cells.append([np.array(p) for p in far + near])
    return outer, inner, cells, C


def slab(name, polys, at, normal, origin, mats, uv_dmg, dmg_at, rim=None):
    """lastre spesse THICK: polys = poligoni di punti (s, y); sopra e sotto vetro, bordo di frattura opaco. rim = lati (per poligono) senza bordo, dove il vetro entra nel telaio"""
    V, F, M, U, D = [], [], [], [], []
    for k, poly in enumerate(polys):
        n = len(poly)
        P = [at(*p) for p in poly]
        N = [normal(*p) for p in poly]
        c = len(V)
        V += [p - origin for p in P] + [p - q * THICK - origin for p, q in zip(P, N)]
        tr = tessellate_polygon([[Vector((p[0], p[1], 0)) for p in poly]])
        mean = sum(N, Vector())
        uv = [(p[0] / .8, p[1] / .8) for p in poly]
        dm = [dmg_at(k, p) for p in poly]
        for t in tr:
            a, b, d = (P[i] for i in t)
            if (b - a).cross(d - a).length < 1e-9: continue
            t = tuple(t) if (b - a).cross(d - a).dot(mean) > 0 else tuple(t)[::-1]
            F.append(tuple(c + i for i in t)); M.append(0); U.append([uv[i] for i in t]); D.append([dm[i] for i in t])
            t = t[::-1]
            F.append(tuple(c + n + i for i in t)); M.append(0); U.append([uv[i] for i in t]); D.append([dm[i] for i in t])
        mid = sum(P, Vector()) / n
        for i in range(n):
            j = (i + 1) % n
            if rim and i in rim[k]: continue
            f = (i, j, n + j, n + i)
            q = (P[j] - P[i]).cross(P[i] - N[i] * THICK - P[i])
            area = sum(poly[x][0] * poly[(x + 1) % n][1] - poly[(x + 1) % n][0] * poly[x][1] for x in range(n))
            out = Vector((-(poly[j][1] - poly[i][1]), -(poly[j][0] - poly[i][0]), 0)) * (1 if area > 0 else -1)          # x = 5 - s: il verso si ribalta
            F.append(tuple(c + x for x in (f if q.dot(out) > 0 else f[::-1]))); M.append(1); U.append([uv[x % n] for x in (f if q.dot(out) > 0 else f[::-1])]); D.append([(.02, .02)] * 4)
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in V], [], F)
    for m in mats: me.materials.append(m)
    for ly, src in (("UVMap", U), (uv_dmg, D)):
        lay = me.uv_layers.new(name=ly)
        for p, q in zip(me.polygons, src):
            for li, w in zip(p.loop_indices, q): lay.data[li].uv = w
    me.polygons.foreach_set("material_index", M)
    me.uv_layers.active_index = 0
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    o.hide_render = True                                                 # nei render dell'aereo intero starebbe sopra il vetro sano; l'esportazione non guarda questo
    return o


# ---------------------------------------------------------------- volo dei frammenti

def fly(p0, v0, k, t0):
    """posizioni ai tempi KEYS rispetto all'aereo: spinta iniziale, vento relativo WIND, resistenza k |v| v, peso. k = rho Cd A / 2 m di una lastra che rotola"""
    p, v, out, t, dt = Vector(p0), Vector(v0), [], 0.0, .001
    wind, g = Vector((-WIND, 0, 0)), Vector((0, 0, -9.81))
    for goal in KEYS:
        while t < goal - 1e-9:
            if t >= t0:
                r = v - wind
                v = v + (g - r * r.length * k) * dt
                p = p + v * dt
            t += dt
        out.append(p.copy())
    return out


def animate(o, arg, path, axis, w, t0, end):
    o.rotation_mode = 'QUATERNION'
    for t, p in zip(KEYS, path):
        f = 100 + 100 * t / T
        o.location = p
        o.keyframe_insert("location", frame=f)
        h = w * max(t - t0, 0) / 2                                        # a mano: Quaternion(asse, angolo) riporta l'angolo fra -180 e 180 e il segno salta da una chiave all'altra
        o.rotation_quaternion = (cos(h), *(axis * sin(h)))
        o.keyframe_insert("rotation_quaternion", frame=f)
    o.location, o.rotation_quaternion = path[0], (1, 0, 0, 0)
    for fc in o.animation_data.action.fcurves:
        for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
    key_vis(o, arg, {-1: False, ON: True, end: False})


def obstacles():
    """aereo com'e' a riposo: i frammenti non devono attraversarlo"""
    bm = bmesh.new()
    for o in bpy.data.objects:
        if o.type == 'MESH' and o.name.startswith(("Fuselage", "Dorsal_hump", "RootFairing", "Wing", "Boom_", "Fin", "Rudder", "Stabilizer", "Elevator", "Antenna", "Shoulder", "CanopyFrame_aft")):
            t = o.data.copy(); t.transform(o.matrix_world); bm.from_mesh(t); bpy.data.meshes.remove(t)
    tree = BVHTree.FromBMesh(bm)
    bm.free()
    return tree


def clear(tree, path, size):
    for a, b in zip(path[1:], path[2:]):
        d = b - a
        if d.length < 1e-6: continue
        u = d.normalized()
        side = u.cross(Vector((0, 0, 1))).normalized()
        for off in (Vector(), side * size, -side * size, Vector((0, 0, size)), Vector((0, 0, -size))):
            if tree.ray_cast(a + off, u, d.length)[0]: return False
    return not any(abs(abs(p.y) - 2.2) < 1.45 and .55 < p.x < 1.25 and abs(p.z) < 1.5 for p in path)          # dischi delle eliche


def panel(cn, bx, tag, mats, uv_dmg, tile, tree):
    arg, seed = ARG[tag], 40 if tag == "front" else 41
    rng = np.random.default_rng(seed + 100)
    outer, inner, cells, C = pattern(cn, tag, seed)
    at = lambda s, y: bx.P(*cn.at_y(cn.ring(min(max(s, 1.65), 4.6)), y))

    def normal(s, y):
        a, b = at(s + .01, y) - at(s - .01, y), at(s, y + .01) - at(s, y - .01)
        n = a.cross(b).normalized()
        return n if n.z > 0 else -n
    root = empty("CanopyBreak_%s" % tag)
    # orlo: la striscia della texture senza i fori grandi (righe 830-1042), u = lunghezza lungo il telaio
    n = len(inner)
    run = [0.0]
    for i in range(n): run.append(run[-1] + float(np.hypot(*(outer[(i + 1) % n] - outer[i]))))
    polys = [[outer[i], outer[(i + 1) % n], inner[(i + 1) % n], inner[i]] for i in range(n)]

    def rim_uv(k, p):
        a, b = outer[k], outer[(k + 1) % n]
        L = max(float(np.hypot(*(b - a))), 1e-6)
        u = float(np.dot(p - a, b - a)) / L
        d = abs(float((p - a)[0] * (b - a)[1] - (p - a)[1] * (b - a)[0])) / L
        return (run[k] + u) / tile, 1 - (830 / 1024 + d / tile)
    o = slab("CanopyBreak_%s_rim" % tag, polys, at, normal, Vector(), mats, uv_dmg, rim_uv, rim=[{0, 1, 3}] * n)
    o.parent = root
    props(o).DAMAGE_ARG = arg
    key_vis(o, arg, {-1: False, ON: True})
    # frammenti
    hits = 0
    for q, cell in enumerate(cells):
        c = sum(cell) / len(cell)
        o0 = at(*c)
        size = max(float(np.hypot(*(p - c))) for p in cell)
        gx, gy = GRAY[q % 3]
        ang = rng.uniform(0, 2 * pi)
        ca, sa, off = cos(ang), sin(ang), rng.uniform(.02, .05)

        def star(_k, p, c=c, ca=ca, sa=sa, gx=gx, gy=gy, off=off):
            d = p - c
            k = min(1, .085 / size)                                       # i pezzi grandi restano dentro la stella: fuori ci sono i fori degli altri fotogrammi
            return gx / 1024 + (d[0] * ca - d[1] * sa) * k / tile + off / tile, 1 - (gy / 1024 + (d[0] * sa + d[1] * ca) * k / tile)
        o = slab("CanopyBreak_%s_bit%02d" % (tag, q), [cell], at, normal, o0, mats, uv_dmg, star)
        o.parent = root
        props(o).DAMAGE_ARG = arg
        r = float(np.hypot(*(c - C)))
        out = (o0 - at(*C)) / max((o0 - at(*C)).length, .05)
        t0 = .010 * rng.random() + .02 * r
        for go in range(40):
            up = (12.5 - 6.0 * min(r / 1.1, 1)) * rng.uniform(.80, 1.15) + go * .35
            v = Vector((-sin(TILT), 0, cos(TILT))) * up + Vector((out.x * rng.uniform(0, 2.0), out.y * rng.uniform(.5, 3.2) + rng.normal(0, .4), 0))
            path = fly(o0, v, .0515 * rng.uniform(.75, 1.35), t0)
            if clear(tree, path, size): break
            hits += 1
        else:
            print("ATTENZIONE frammento", o.name, "attraversa l'aereo")
        axis = Vector(rng.normal(size=3)).normalized()
        animate(o, arg, path, axis, rng.uniform(5, 15) * (1.6 if size < .10 else 1), t0, rng.uniform(.72, .97))
    # briciole: dove urta il rompitettuccio
    for g in range(5):
        tri = []
        for _ in range(22):
            a, r = rng.uniform(0, 2 * pi), .13 * rng.random() ** .5
            c = C + np.array((cos(a), sin(a))) * r
            e, b = rng.uniform(.004, .015), rng.uniform(0, 2 * pi)
            tri.append([c + e * np.array((cos(b + w), sin(b + w))) for w in (0, rng.uniform(1.6, 2.4), rng.uniform(3.6, 4.6))])
        o0 = at(*C)
        o = slab("CanopyBreak_%s_dust%d" % (tag, g), tri, at, normal, o0, mats, uv_dmg, lambda k, p: (GRAY[k % 3][0] / 1024 + .03, 1 - GRAY[k % 3][1] / 1024))
        for v in o.data.vertices: v.co.z += float(rng.uniform(-.03, .05))
        o.parent = root
        props(o).DAMAGE_ARG = arg
        for go in range(40):
            v = Vector((-sin(TILT), 0, cos(TILT))) * (rng.uniform(8, 15) + go * .35) + Vector((rng.normal(0, 1.2), rng.normal(0, 2.0), 0))
            path = fly(o0, v, .10 * rng.uniform(.8, 1.3), 0)
            if clear(tree, path, .1): break
        animate(o, arg, path, Vector(rng.normal(size=3)).normalized(), rng.uniform(4, 9), 0, rng.uniform(.45, .75))
    mine = [o for o in bpy.data.objects if o.name.startswith("CanopyBreak_%s_" % tag)]
    print("ROTTURA %s: argomento %d, frammenti %d, triangoli %d, traiettorie rifatte per non toccare l'aereo %d" % (
        tag, arg, len(cells), sum(len(p.vertices) - 2 for o in mine for p in o.data.polygons), hits))


# ---------------------------------------------------------------- guide della catapulta

def rails(bx, tag):
    """quello che resta sulla paratia: tubo esterno della catapulta, due staffe, quattro guide corte. Visibile solo a sedile partito (prima lo copre lo schienale)"""
    dx, dz, wall = (0, 0, 2.272) if tag == "front" else (-1.25, .10, 1.040)
    ax = Vector((-sin(TILT), 0, cos(TILT)))
    fw = Vector((cos(TILT), 0, sin(TILT)))
    foot = Vector((2.500 + dx, 0, -.640 + dz))
    V, F = [], []

    def box(c, half):
        """scatola: c = centro, half = mezzi lati lungo fw, y, ax"""
        k = len(V)
        for a in (-1, 1):
            for b in (-1, 1):
                for d in (-1, 1):
                    V.append(c + fw * half[0] * a + Vector((0, half[1] * b, 0)) + ax * half[2] * d)
        F.extend(tuple(k + i for i in f) for f in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)))

    def tube(a, b, r0, r1, m=16):
        """tubo aperto in cima, con la parete interna"""
        k = len(V)
        for p, r in ((a, r0), (b, r0), (b, r1), (a + ax * .02, r1)):
            for i in range(m):
                w = 2 * pi * i / m
                V.append(p + fw * r * cos(w) + Vector((0, r * sin(w), 0)))
        for q in range(3):
            F.extend((k + q * m + i, k + q * m + (i + 1) % m, k + (q + 1) * m + (i + 1) % m, k + (q + 1) * m + i) for i in range(m))
        F.append(tuple(k + 3 * m + i for i in range(m)))
        F.append(tuple(k + i for i in reversed(range(m))))
    tube(foot, foot + ax * .72, .030, .025)
    for h in (.10, .47):
        c = foot + ax * h - fw * .046
        box(c, (.010, .150, .035))                                        # traversa
        for y in (-.125, .125):
            box(c + fw * .022 + Vector((0, y, 0)), (.013, .006, .080))   # guida a U: due ali e il fondo
            box(c + fw * .022 + Vector((0, y * .80, 0)), (.013, .004, .080))
            box(c + fw * .012 + Vector((0, y * .90, 0)), (.003, .016, .080))
            gap = c.x - .010 - wall
            m = Vector((wall + gap / 2, y * .7, c.z))
            k = len(V)                                                    # mensola fino alla paratia
            for sx, zz in ((-1, .045), (1, .030)):
                for a in (-1, 1):
                    for b in (-1, 1): V.append(m + Vector((sx * gap / 2, a * .008, b * zz)))
            F.extend(tuple(k + i for i in f) for f in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)))
    me = bpy.data.meshes.new("SeatRail_" + tag)
    me.from_pydata([tuple(v) for v in V], [], F)
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    src = bpy.data.objects["CanopyFrame_base"].data                       # grigio scuro del telaio: un texel solo, come lod.hull
    uv = src.uv_layers.active.data[0].uv.copy()
    for d in me.uv_layers.new(name="UVMap").data: d.uv = uv
    me.materials.append(src.materials[0])
    for p in me.polygons: p.use_smooth = True
    me.set_sharp_from_angle(angle=.7)
    o = bpy.data.objects.new("SeatRail_" + tag, me)
    bpy.context.scene.collection.objects.link(o)
    o.hide_render = True
    e = empty("SeatRail_%s_on" % tag)
    o.parent = e
    key_vis(e, BODY[tag], {-1: False, GONE: True})
    return o


# ---------------------------------------------------------------- montaggio

def remove():
    for o in [o for o in bpy.data.objects if o.name.startswith("SeatOff_")]:
        for c in list(o.children): hang(c, o.parent)
    for o in [o for o in bpy.data.objects if o.name.startswith(OWN)]:
        me, act = o.data if o.type == 'MESH' else None, o.animation_data.action if o.animation_data else None
        bpy.data.objects.remove(o)
        if me and not me.users: bpy.data.meshes.remove(me)
        if act and not act.users: bpy.data.actions.remove(act)


def install(bx):
    sc = bpy.context.scene
    fr = sc.frame_current
    sc.frame_set(100)
    bpy.context.view_layer.update()
    remove()
    cn = shape(bx)
    print("TRAVERSE corrette:", fix_bars(cn) or "gia' a posto")
    mats, uv_dmg, tile = materials()
    tree = obstacles()
    for tag in ARG:
        panel(cn, bx, tag, mats, uv_dmg, tile, tree)
        rails(bx, tag)
        seat = bpy.data.objects.get("Seat_" + tag)
        if seat:
            e = empty("SeatOff_" + tag, seat.parent)
            hang(seat, e)
            key_vis(e, BODY[tag], {-1: True, GONE: False})
        else: print("ATTENZIONE: manca Seat_" + tag)
    sc.frame_set(fr)


# ---------------------------------------------------------------- esportazione

def split(bx):
    """stacca da "Canopy" i due pannelli del tetto, coi loro danni (argomento 151) e le loro UV, e li fa sparire con 440 e 441. Il taglio sta sotto i telai.
    Dopo damage.apply e lod.simplify (livelli 0-2); nell'abitacolo cosi' com'e'"""
    import canopy
    import damage
    cn, o = shape(bx), bpy.data.objects["Canopy"]
    M = o.matrix_world.copy()
    me = o.data = o.data.copy()
    nr = np.empty(len(me.loops) * 3, np.float32); me.loops.foreach_get("normal", nr)
    me.attributes.new("n0", 'FLOAT_VECTOR', 'CORNER').data.foreach_set("vector", nr)
    bow, bar = plane(cn, bx, canopy.BOW), plane(cn, bx, BAR)
    inv = M.inverted()
    bm = bmesh.new(); bm.from_mesh(me)
    top = lambda f: (M @ f.calc_center_median() - bow[0]).dot(bow[1]) > 0 and (M @ f.calc_center_median()).z > .45 and min(abs((M @ v.co).y) for v in f.verts) < .40
    for co, no in ((Vector((0, -CUT, 0)), Vector((0, 1, 0))), (Vector((0, CUT, 0)), Vector((0, 1, 0))), bar):
        fs = [f for f in bm.faces if top(f)]
        geom = fs + list({e for f in fs for e in f.edges}) + list({v for f in fs for v in f.verts})
        bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-5, plane_co=inv @ co, plane_no=(inv.to_3x3() @ no).normalized())
    bm.to_mesh(me); bm.free()

    def zone(f):
        c = M @ f.calc_center_median()
        if (c - bow[0]).dot(bow[1]) <= 0 or abs(c.y) > CUT or c.z < .45: return None
        return "rear" if (c - bar[0]).dot(bar[1]) > 0 else "front"
    out = []
    for tag in ARG:
        n = o.copy()
        n.name = "CanopyTop_" + tag
        n.data = damage.subset(me, lambda f: zone(f) == tag, n.name)
        bpy.context.scene.collection.objects.link(n)
        damage.restore_normals(n.data)
        e = empty("CanopyTop_%s_on" % tag, o.parent)
        hang(n, e)
        for k in ("vent", "ventin"):                                      # bocchetta dell'aria avvitata al vetro (canopy.vents): va via col pannello
            v = bpy.data.objects.get("CanopyFrame_%s_%s" % (k, tag))
            if v: hang(v, e)
        key_vis(e, ARG[tag], {-1: True, ON: False})
        out.append(n)
        assert len(n.data.polygons), "pannello del tetto vuoto: " + tag
    o.data = damage.subset(me, lambda f: zone(f) is None, "Canopy")
    bpy.data.meshes.remove(me)
    o.data.name = "Canopy"
    damage.restore_normals(o.data)
    print("TETTO staccato: facce", len(o.data.polygons), [len(n.data.polygons) for n in out])
    return out


def cockpit(bx):
    """nell'EDM dell'abitacolo, dopo l'ombra cotta: pannelli staccati, orlo e frammenti gli stessi; col vetro dell'osservatore sparisce anche il suo sedile"""
    split(bx)
    e = empty("Seat_rear_gone")
    for o in [o for o in bpy.data.objects if o.type == 'MESH' and o.parent is None and o.name in ("Seat_rear", "Seat_cushions_rear")]: hang(o, e)
    key_vis(e, ARG["rear"], {-1: True, .05: False})
