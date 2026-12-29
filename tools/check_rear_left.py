"""Leva carrello e impugnatura di tiro dell'osservatore: verso, corsa e urti: blender -b blender/ov10d_cockpit.blend --python tools/check_rear_left.py"""
import bpy
from mathutils.bvhtree import BVHTree
sc, D = bpy.context.scene, bpy.data.objects
def tree(o):
    M = o.matrix_world; return BVHTree.FromPolygons([M @ v.co for v in o.data.vertices], [tuple(p.vertices) for p in o.data.polygons])
def run(n):
    out = []
    for f in range(100, 201, 10):
        sc.frame_set(f); bpy.context.view_layer.update(); o = D[n]
        out.append((tree(o), sum((o.matrix_world @ v.co for v in o.data.vertices), o.location * 0) / len(o.data.vertices)))
    return out
MOV = ("Gear_lever", "Gear_lever_rear", "Fire_grip_button")
R = {n: run(n) for n in MOV}
for n in MOV:
    d = R[n][-1][1] - R[n][0][1]
    print("COMANDO %s: arg 0->1 avanti %+.1f mm, alto %+.1f mm" % (n, d.x * 1000, d.z * 1000))
sc.frame_set(100); bpy.context.view_layer.update()
for n in MOV[1:] + ("Fire_grip", "Gear_bracket_rear"):
    own = {"Fire_grip_button": ("Fire_grip",), "Gear_lever_rear": ("Gear_bracket_rear",)}.get(n, ())
    ts = [t for t, _ in R[n]] if n in R else [tree(D[n])]
    hit = {x.name: k for x in D if x.type == "MESH" and x.name != n and x.name not in own + MOV and not x.name.startswith("Pilot") for t in (tree(x),) for k in (sum(bool(a.overlap(t)) for a in ts),) if k}
    print("URTI", n, hit or "nessuno")
