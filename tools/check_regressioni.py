"""Difetti del modello gia' corretti che non devono tornare: ogni prova falliva col modello del 28/12/2026.
Serve blender/pannelli_disegno.json, che scrive build_cockpit.py.
Uso: blender -b blender/ov10d_cockpit.blend --python-exit-code 1 --python tools/check_regressioni.py      (apre poi anche ov10d_exterior.blend)"""
import bpy, json, mathutils, os, sys
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda s, y, h: Vector((5.00 - s, y, h - 1.90))
EYE = P(2.36, 0, 2.19)
D, sc, err = bpy.data.objects, bpy.context.scene, []


def say(ok, msg):
    print("ok    " if ok else "ERRORE", msg)
    if not ok: err.append(msg)


def tree(o):
    M = o.matrix_world
    return BVHTree.FromPolygons([M @ v.co for v in o.data.vertices], [tuple(p.vertices) for p in o.data.polygons])


def pts(o): return [o.matrix_world @ v.co for v in o.data.vertices]


def go(f):
    sc.frame_set(f); bpy.context.view_layer.update()


go(100)
dg = bpy.context.evaluated_depsgraph_get()
PD = os.path.join(R, "blender/pannelli_disegno.json")
if not os.path.isfile(PD): sys.exit("Manca blender/pannelli_disegno.json: lancia prima build_cockpit.py (docs/COMPILARE.md, percorso 3)")
J = json.load(open(PD, encoding="utf8")); jw, jh = J["w"], J["h"]
text = [o for o in J["ops"] if o[0] == "text"]

# 2) moltiplicatore del variometro
say(any(o[3] == "1000 FT/MIN" for o in text), "variometro: scritta 1000 FT/MIN sul quadrante")

# 3) scritte del pannello d'avviamento: il quadro inclinato di sinistra visto dall'occhio normale
cand = {}
for w in ("BATTERY", "L", "R GEN", "ABORT", "START", "CRANK"):
    for o in text:
        if o[3] == w and o[1] < 800 and o[2] > 7440: cand.setdefault(w, []).append((o[1], o[2], o[4]))
face = []                                            # facce che portano quel pezzo di disegno: da UV a punto nello spazio
for o in D:
    if o.type != 'MESH' or not any(m and m.name == "CPT_Panel" for m in o.data.materials) or "UVMap" not in o.data.uv_layers: continue
    uv = o.data.uv_layers["UVMap"].data
    for p in o.data.polygons:
        q = [uv[i].uv for i in p.loop_indices]
        x, y = [u.x * jw for u in q], [(1 - u.y) * jh for u in q]
        if max(x) < 15 or min(x) > 800 or min(y) < 7440 or (max(x) - min(x)) * (max(y) - min(y)) < 400: continue
        face.append((o, [o.matrix_world @ o.data.vertices[v].co for v in p.vertices], [Vector((a, b, 0)) for a, b in zip(x, y)]))
lost = []
n = 0
for w, l in cand.items():
    for x, y, px in l:
        for dx in (-.28 * len(w) * px, 0, .28 * len(w) * px):
            n += 1; ok = False
            for o, v, q in face:
                for k in range(1, len(v) - 1):
                    t = (q[0], q[k], q[k + 1])
                    c = Vector((x + dx, y, 0))
                    if abs((t[1] - t[0]).cross(t[2] - t[0]).z) < 1 or not mathutils.geometry.intersect_point_tri_2d(c, *t): continue
                    g = mathutils.geometry.barycentric_transform(c, *t, v[0], v[k], v[k + 1])
                    d = g - EYE
                    h = sc.ray_cast(dg, EYE, d.normalized(), distance=d.length - .0015)
                    ok |= not h[0]
            if not ok: lost.append((w, round(x), round(y)))
say(n > 12 and not lost, f"IGNITION: {n} punti di scritte, coperti dall'occhio del pilota: {lost or 'nessuno'}")

# 4) guardie AIR START basse
for k in ("L", "R"):
    v = pts(D["SW_GUARD_AIR_" + k]); up = Vector((-0.088, 0.0, 0.138)).normalized()
    z = [p.dot(up) for p in v]; t = [p.dot(up) for p in pts(D["SW_AIR_" + k])] if "SW_AIR_" + k in D else [0]
    say(max(z) - min(z) < .0215, f"guardia AIR START {k}: alta {1000 * (max(z) - min(z)):.1f} mm chiusa")

# 5) leva del carrello davanti al cruscotto, pomello grande, corsa senza urti
G = D["Gear_lever"]
face_x = min(p.x for p in pts(D["Panel_front"]))
other = [(o.name, tree(o)) for o in D if o.type == 'MESH' and o is not G and o not in G.children_recursive and not o.name.startswith(("Pilot", "Seat"))]
hit, out = {}, []
for f in range(100, 201, 10):
    go(f); t = tree(G); v = pts(G)
    out.append(face_x - min(p.x for p in v))
    for nm, q in other:
        if not nm.startswith("Lamp_GEAR") and t.overlap(q): hit.setdefault(nm, []).append(f - 100)
say(min(out) > .05, f"leva del carrello: pomello {1000 * min(out):.0f} mm davanti al cruscotto in tutta la corsa")
go(200); t = tree(G); far = 9.0                       # carrello giu': la guardia AIR START sinistra che si apre non deve toccare il pomello
low = min(pts(G), key=lambda p: p.z)
for f in range(100, 201, 10):
    go(f); g = tree(D["SW_GUARD_AIR_L"])
    if t.overlap(g): hit.setdefault("SW_GUARD_AIR_L", []).append(f - 100)
    far = min(far, min(t.find_nearest(p)[3] for p in pts(D["SW_GUARD_AIR_L"])))
say(far > .002, f"leva del carrello giu': {1000 * far:.1f} mm dalla guardia AIR START che si apre")
say(not hit, f"leva del carrello: urti in corsa {hit or 'nessuno'}")
go(100)

# 6) pedali: larghezza vista dall'occhio in rapporto alla scatola TACAN [fig. 1-3: 280 contro 320 pixel]
v = pts(D["Pedal_plate_L_front"]); k = min(range(len(v)), key=lambda i: v[i].x)
ang = lambda q: (q.y - EYE.y) / (EYE - q).length
wide = max(map(ang, v)) - min(map(ang, v))
say(wide > .098, f"pedale davanti largo {1000 * wide:.0f} mrad dall'occhio (prima 86)")

cov = [h[4].name for p in v for h in [sc.ray_cast(dg, EYE, (p - EYE).normalized(), distance=(p - EYE).length - .002)] if h[0] and h[4].name.startswith(("Detail_tacan", "Detail_pedestal", "Pedestal"))]
say(len(cov) < .02 * len(v), f"pedale davanti: {len(cov)} punti su {len(v)} coperti dal piantone, nessuno in fig. 1-3")

# 7) barra nascondibile
for tag, a in (("front", 590), ("rear", 591)):
    V = D.get("Stick_vis_" + tag)
    if not V: say(False, f"barra {tag}: manca il vuoto con l'argomento {a}"); continue
    kids = {o.name for o in V.children_recursive}
    vis = []
    for f in (100, 200, 198): go(f); vis.append(bool(V.VISIBLE))
    say(V.animation_data.action.name.startswith(f"{a}_") and vis == [True, False, False], f"barra {tag}: argomento {a}, visibile {vis}")
    loose = [o.name for o in D if o.name.startswith(("Stick_", "Grip_")) and o.type == 'MESH' and (tag in o.name or (tag == "rear" and "front" not in o.name)) and o.name not in kids and not o.name.startswith("Stick_base")]
    say(not loose and f"PNT_{a}" not in kids, f"barra {tag}: pezzi che resterebbero visibili {loose or 'nessuno'}")
go(100)

# 8) sedili: trama fine, niente dominante azzurra, niente resti delle cinghie del sedile importato davanti ai cuscini
a = np.empty(2048 * 2048 * 4, np.float32) if "ov10d_seat_cloth" in bpy.data.images else None
if a is None: say(False, "sedile: manca la tela")
else:
    bpy.data.images["ov10d_seat_cloth"].pixels.foreach_get(a); m = a.reshape(-1, 4)[:, :3].mean(0)
    say(m[2] / m[0] < 1.06, f"tela dei cuscini: azzurro su rosso {m[2] / m[0]:.3f}")
    for tag, m_, ds, dh in (("front", 1, 0, 0), ("rear", -1, 1.25, .10)):
        o = D["Seat_cushions_" + tag]; me = o.data; uv = me.uv_layers["UVMap"].data; A = B = 0.0
        for p in me.polygons:
            if me.materials[p.material_index].name != "CPT_Cloth" or len(p.vertices) != 4: continue
            q = [uv[i].uv for i in p.loop_indices]
            A += p.area; B += abs(sum(q[i].x * q[i - 1].y - q[i - 1].x * q[i].y for i in range(4))) / 2
        dens = 2048 * (B / A) ** .5 / 1000
        say(dens > 6, f"sedile {tag}: {dens:.1f} pixel per millimetro sulla tela (prima 1.8, misurati)")
        s, c = tree(D["Seat_" + tag]), tree(o); bad = 0
        for i in range(60):
            for j in range(40):
                e = P(1.6 + ds, m_ * (-.13 + j * .0065), 1.53 + i * .007 + dh); d = Vector((-1, 0, 0))
                x, y = s.ray_cast(e, d)[0], c.ray_cast(e, d)[0]
                bad += bool(x and y and x.x > y.x + 1e-4)
        say(bad == 0, f"sedile {tag}: punti in cui la vecchia maglia esce dal cuscino {bad}")

# 9) tergicristallo [fig. 1-1: spazzola 0.59 del vetro centrale]
bpy.ops.wm.open_mainfile(filepath=os.path.join(R, "blender/ov10d_exterior.blend"))
D, sc = bpy.data.objects, bpy.context.scene
L = 1.089                                            # lunghezza del vetro centrale, canopy.windshield()
hit = {}
fix = [(o.name, tree(o)) for o in D if o.type == 'MESH' and o.name.startswith(("Canopy", "Fuselage", "Intake", "RamInlet")) and "ollision" not in o.name]
for f in range(100, 201, 20):
    go(f)
    for k in ("Wiper_arm", "Wiper_blade"):
        t = tree(D[k])
        for nm, q in fix:
            if t.overlap(q): hit.setdefault((k, nm), []).append(f - 100)
v = pts(D["Wiper_blade"]); n = max((a - b).length for a in v for b in v)
say(.55 < n / L < .63, f"tergicristallo: spazzola {n:.2f} m, {n / L:.2f} del vetro (figura 0.59)")
say(not hit, f"tergicristallo: urti in corsa {hit or 'nessuno'}")
print("ERRORI", len(err))
sys.exit(1 if err else 0)
