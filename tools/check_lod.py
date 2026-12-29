"""Controllo dei livelli di dettaglio (lod.py) sul modello esterno, senza esportare: scaricatori ALE-39 chiusi, ruote a terra ad ammortizzatori carichi,
nessuna parte rovescia o aperta da cui si veda il cielo (raggi da 26 direzioni su tutto il velivolo, carrello fuori).
Uso: blender -b blender/ov10d_exterior.blend --python-exit-code 1 --python tools/check_lod.py"""
import bpy, math, os, sys
from collections import Counter
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "blender", "scripts"))
import cargo_bay, gear, lod

BLEND = bpy.data.filepath
STROKE = {1: .309 / .420, 4: .317 / .442, 6: .317 / .442}      # corsa statica: OV-10D.lua, Suspension.lua
SKY = {0: 160, 1: 200, 2: 160, 3: 20, 4: 20}                       # raggi ammessi che entrano da un rovescio ed escono nel cielo, su circa 320 mila: sono spigoli e fessure di pochi mm
SEE = ("CanopyBreak", "Flash_", "PropBlur", "SeatRail", "Pilot", "Seat_")
bad = 0


def pose(vals):
    """argomenti -> valori: ogni oggetto prende la posa dal fotogramma del suo argomento, poi perde l'animazione"""
    sc, M = bpy.context.scene, {}
    acts = {o: int(o.animation_data.action.name.split("_")[0]) for o in bpy.data.objects if o.animation_data and o.animation_data.action}
    for v in {vals.get(a, 0) for a in acts.values()}:
        f = (v + 1) * 100
        sc.frame_set(int(f), subframe=f % 1)
        M.update({o: o.matrix_basis.copy() for o, a in acts.items() if vals.get(a, 0) == v})
    for o, m in M.items():
        o.animation_data_clear()
        o.matrix_basis = m
    bpy.context.view_layer.update()


def front_hit(dg, o, d, far):
    """prima faccia colpita di fronte (le altre in DCS non si vedono)"""
    left = far
    while left > 0:
        hit, loc, nor, _i, ob, _m = bpy.context.scene.ray_cast(dg, o, d, distance=left)
        if not hit:
            return None
        if nor.dot(d) < 0:
            return ob.name
        left -= (loc - o).length + 1e-4
        o = loc + d * 1e-4


def through(dg, level):
    """raggi che bucano il modello: la prima faccia che incontrano e' vista da dietro (in DCS non si vede) e dopo non ce n'e' nessuna di fronte"""
    V, F, own = [], [], []
    for o in bpy.data.objects:
        if o.type != 'MESH' or o.hide_render or any(k in o.name for k in SEE) or o.name.endswith("_glass") or level < 3 and (o.name == "Canopy" or o.name.startswith("CanopyTop")):
            continue
        me, n = o.evaluated_get(dg).to_mesh(), len(V)
        me.calc_loop_triangles()
        turn = o.matrix_world.determinant() < 0
        V += [o.matrix_world @ v.co for v in me.vertices]
        F += [tuple(n + i for i in (reversed(t.vertices) if turn else t.vertices)) for t in me.loop_triangles]
        own += [o.name] * len(me.loop_triangles)
    T = BVHTree.FromPolygons(V, F, all_triangles=True)
    c, step, n = Counter(), .05, 160
    for i in range(26):
        z = 1 - 2 * (i + .5) / 26
        r, a = math.sqrt(1 - z * z), i * 2.399963
        d = -Vector((r * math.cos(a), r * math.sin(a), z))
        u = d.orthogonal().normalized()
        w = d.cross(u)
        for p in range(-n, n):
            for q in range(-n, n):
                loc, nor, ix, _d = T.ray_cast(Vector((-1, 0, .6)) + u * p * step + w * q * step - d * 15, d)
                if loc is None or nor.dot(d) < 0:
                    continue
                first, k = own[ix], 0
                while loc is not None and nor.dot(d) >= 0 and k < 60:
                    loc, nor, ix, _d = T.ray_cast(loc + d * 1e-4, d)
                    k += 1
                c[first] += loc is None
    return +c


for level in range(len(lod.DIST)):
    if level:
        bpy.ops.wm.open_mainfile(filepath=BLEND)
    box = {}
    for side in "LR":                                # contorno della cornice nel modello intero
        q = [bpy.data.objects["Dispenser_frame_" + side].matrix_world @ v.co for v in bpy.data.objects["Dispenser_frame_" + side].data.vertices]
        box[side] = [f(p[k] for p in q) for k in (0, 2) for f in (min, max)]
    bpy.context.scene.frame_set(200)
    cargo_bay.dress(level)                               # come export_edm: dal LOD 1 il vano fine sparisce
    lod.simplify(level)
    pose({0: 1, 3: 1, 5: 1, **STROKE})
    dg = bpy.context.evaluated_depsgraph_get()
    out = []
    for side, sy in (("L", 1), ("R", -1)):
        x0, x1, z0, z1 = box[side]
        c = Counter()
        for tilt in ((0, 0), (.5, 0), (-.5, 0), (0, .5), (0, -.5)):               # di fianco e di sbieco
            d = Vector((tilt[0], -sy, tilt[1])).normalized()
            for i in range(20):
                for k in range(20):
                    p = Vector((x0 + (x1 - x0) * (i + .5) / 20, sy * 2.45, z0 + (z1 - z0) * (k + .5) / 20))
                    c[front_hit(dg, p - d * .3, d, 1.0)] += 1
        bad += c[None]
        out.append("%s %d raggi passano su %d" % (side, c[None], sum(c.values())))
    low = {}
    for n in ("NoseWheel", "MainWheel_L", "MainWheel_R"):
        o = bpy.data.objects[n]
        low[n] = min((o.matrix_world @ v.co).z for v in o.data.vertices) + 1.9
        D = gear.NOSE if n == "NoseWheel" else gear.MAIN            # disegnata a gomma scarica: a terra entra nel suolo di RV - R
        bad += abs(low[n] - (D["R"] - D["RV"])) > .03
    sky = through(dg, level)
    bad += max(sum(sky.values()) - SKY[level], 0)
    print("LOD", level, "raggi nel cielo attraverso rovesci: %d (limite %d)" % (sum(sky.values()), SKY[level]), ", ".join("%s %d" % x for x in sky.most_common(4)))
    print("LOD", level, "ALE-39:", ", ".join(out), "| fondo ruote dal suolo:", ", ".join("%s %+.3f" % x for x in low.items()))
print("LOD errori", bad)
if bad:
    raise SystemExit(1)
