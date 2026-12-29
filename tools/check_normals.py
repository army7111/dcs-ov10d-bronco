"""Facce viste da dietro: DCS non le disegna, Blender si'. Raggi a ventaglio dai due occhi, piu' uno per ogni cifra dei contatori.
blender -b blender/ov10d_cockpit.blend --python tools/check_normals.py"""
import bpy, collections, sys
from math import radians, sin, cos
from mathutils import Vector
P = lambda s, y, h: Vector((5.00 - s, y, h - 1.90))
sc = bpy.context.scene; sc.frame_set(100); dg = bpy.context.evaluated_depsgraph_get()
for o in bpy.data.objects:
    if any(m and "Glass" in m.name for m in getattr(o.data, "materials", []) or []): o.hide_viewport = True
bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
bad, tot = collections.Counter(), 0
for eye in (P(2.36, 0, 2.19), P(3.62, 0, 2.30)):
    for i in range(-300, 301):                      # +-75 gradi in orizzontale, da +20 a -75 in verticale, passo 0.25
        for j in range(-300, 81):
            a, b = radians(i * .25), radians(j * .25)
            v = Vector((cos(a) * cos(b), sin(a) * cos(b), sin(b)))
            ok, _, n, _, o, _ = sc.ray_cast(dg, eye, v, distance=3.0)
            if ok:
                tot += 1
                if n.dot(v) > 0.02: bad[o.name] += 1
print("RAGGI", tot, "da dietro", sum(bad.values()), "=", "%.3f%%" % (100 * sum(bad.values()) / tot)); print("ROVESCI", bad.most_common(25))
flip = n_ = 0                                       # cifre: facce su CPT_Panel2 nella striscia dei numeri
for o in bpy.data.objects:
    if not o.name.startswith("Detail_"): continue
    nm = [m.name for m in o.data.materials]
    if "CPT_Panel2" not in nm: continue
    uv, mi = o.data.uv_layers["UVMap"].data, nm.index("CPT_Panel2")
    eye = P(2.36, 0, 2.19) if "rear" not in o.name else P(3.62, 0, 2.30)
    for p in o.data.polygons:
        if p.material_index == mi and uv[p.loop_start].uv.x > .879 and uv[p.loop_start].uv.y < .40:
            n_ += 1; flip += (o.matrix_world.to_3x3() @ p.normal).dot(o.matrix_world @ p.center - eye) > 0
print("CIFRE", n_, "rovesciate", flip)
