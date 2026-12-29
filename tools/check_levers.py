"""Leve: verso, corsa e urti lungo tutta la corsa: blender -b blender/ov10d_cockpit.blend --python tools/check_levers.py"""
import bpy
from mathutils.bvhtree import BVHTree
sc = bpy.context.scene
def tree(o):
    M = o.matrix_world; return BVHTree.FromPolygons([M @ v.co for v in o.data.vertices], [tuple(p.vertices) for p in o.data.polygons])
def at(o, f):
    sc.frame_set(f); bpy.context.view_layer.update(); return tree(o), max((o.matrix_world @ v.co for v in o.data.vertices), key=lambda c: c.z)
for tag in ("front", "rear"):
    L = [bpy.data.objects[f"{n}_{tag}"] for n in ("Throttle_L", "Throttle_R", "Condition_L", "Condition_R")]
    F = range(100, 201, 10); T = {o.name: [at(o, f) for f in F] for o in L}
    for o in L:
        a, b = T[o.name][0][1], T[o.name][-1][1]
        print("LEVA %s: punta avanti di %.0f mm con arg 0->1, altezza max %.3f" % (o.name, (b.x - a.x) * 1000, max(c.z for _, c in T[o.name])))
    fixed = [o for o in bpy.data.objects if o.type == 'MESH' and o not in L and not o.name.startswith(("Pilot", "Seat"))]
    hit = {}
    for x in fixed:
        t = tree(x)
        for o in L:
            n = sum(bool(k.overlap(t)) for k, _ in T[o.name])
            if n: hit[(o.name, x.name)] = n
    print("URTI con parti fisse", tag, hit or "nessuno")
    print("URTI tra leve", tag, {(a.name, b.name) for i, a in enumerate(L) for b in L[i + 1:] for k, _ in T[a.name] for q, _ in T[b.name] if k.overlap(q)} or "nessuno")
