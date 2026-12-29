"""Pedali: versi, corsa e urti con timone e freni: blender -b blender/ov10d_cockpit.blend --python tools/check_pedals.py"""
import bpy
from mathutils.bvhtree import BVHTree
sc, D = bpy.context.scene, bpy.data.objects
def tree(o):
    M = o.matrix_world; return BVHTree.FromPolygons([M @ v.co for v in o.data.vertices], [tuple(p.vertices) for p in o.data.polygons])
def state(yaw, brk):
    """gli argomenti condividono i fotogrammi: si valuta il timone, si congela il carrello, poi si valuta il freno"""
    sc.frame_set(round((yaw + 1) * 100)); loc = {n: D[n].location.copy() for n in CARR}
    sc.frame_set(round((brk + 1) * 100)); acts = {n: D[n].animation_data.action for n in CARR}
    for n in CARR: D[n].animation_data.action = None; D[n].location = loc[n]
    bpy.context.view_layer.update()
    out = {n: (tree(D[n]), max((D[n].matrix_world @ v.co for v in D[n].data.vertices), key=lambda c: c.z)) for n in MOV}
    for n in CARR: D[n].animation_data.action = acts[n]
    return out
for tag in ("front", "rear"):
    CARR = [f"Pedal_{k}_{tag}" for k in "LR"]; PL = [f"Pedal_plate_{k}_{tag}" for k in "LR"]; MOV = CARR + PL + [f"Pedal_rod_{k}_{tag}" for k in "LR"]
    S = {(y, b): state(y, b) for y in (-1, 0, 1) for b in (0, 1)}
    for n in PL:
        x = lambda y, b: S[y, b][n][1].x * 1000
        print("PEDALE %s: timone -1 -> %+.0f mm, +1 -> %+.0f mm (avanti = +); freno: punta %+.0f mm" % (n, x(-1, 0) - x(0, 0), x(1, 0) - x(0, 0), x(0, 1) - x(0, 0)))
    hit = {}
    for x in [o for o in D if o.type == "MESH" and o.name not in MOV and not o.name.startswith("Pilot")]:
        t = tree(x)
        for k, st in S.items():
            for n in MOV:
                if st[n][0].overlap(t): hit.setdefault((n, x.name), []).append(k)
    print("URTI con altre parti", tag, hit or "nessuno")
    print("URTI sinistro-destro", tag, {(a, b) for st in S.values() for a in MOV if "_L_" in a for b in MOV if "_R_" in b if st[a][0].overlap(st[b][0])} or "nessuno")
