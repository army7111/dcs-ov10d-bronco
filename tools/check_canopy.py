"""Cupolino: quote del manuale, normali in fuori, niente dell'abitacolo o dell'equipaggio che buca il vetro.
Uso: blender -b blender/ov10d_cockpit.blend (o ov10d_exterior.blend) --python tools/check_canopy.py"""
import bpy, sys, os
from mathutils import Vector
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "blender", "scripts"))
from mathutils.bvhtree import BVHTree
import build_exterior as bx
err = 0
def ck(ok, txt):
    global err
    err += not ok
    print("CANOPY", "ok " if ok else "ERRORE", txt)
G = bpy.data.objects["Canopy"]
GLASS = [G] + [o for o in bpy.data.objects if o.name.startswith("CanopyDoor") and o.name.endswith("_glass")]      # porte chiuse (argomento 38 a 0)
bpy.context.scene.frame_set(100)
v, faces, polys = [], [], []
for o in GLASS:
    m = o.matrix_world.copy()
    faces += [tuple(i + len(v) for i in p.vertices) for p in o.data.polygons]
    polys += [(m @ p.center, m.to_3x3() @ p.normal) for p in o.data.polygons]
    v += [m @ p.co for p in o.data.vertices]
top, wid = max(p.z for p in v) + bx.ORIGIN_H, 2 * max(p.y for p in v)
ck(abs(top - 2.667) < 0.03, f"altezza {top:.3f} (manuale 2.667)")
ck(abs(wid - 1.149) < 0.02, f"larghezza {wid:.3f} (pianta 1.149)")
def inner(q): return Vector((min(max(q.x, 1.3), 3.0), 0, -0.05))   # centro dell'abitacolo alla stessa stazione
bad = [c for c, n in polys if n.dot(c - inner(c)) < 0]
for q in bad: print("  girata", tuple(round(x, 3) for x in (bx.ORIGIN_S - q.x, q.y, q.z + bx.ORIGIN_H)))
bad = len(bad)
ck(bad == 0, f"facce del vetro girate {bad}/{len(polys)}")
dg = bpy.context.evaluated_depsgraph_get()
bv = BVHTree.FromPolygons(v, faces)
SKIP = ("Canopy", "Fuselage", "Wing", "Prop", "Boom", "Nacelle", "Spinner", "Fin", "Rudder", "Aileron", "Flap", "Spoiler", "Antenna", "Wiper")
n = 0
for o in bpy.data.objects:
    if o.type != 'MESH' or o.hide_render or o.name.startswith(SKIP): continue
    e = o.evaluated_get(dg); m = e.to_mesh(); worst = 0
    for p in m.vertices:
        q = e.matrix_world @ p.co
        if not (0.9 < bx.ORIGIN_S - q.x < 4.0 and abs(q.y) < 0.7 and -0.35 < q.z < 0.95): continue
        n += 1
        inside = inner(q)        # se tra il punto e il centro dell'abitacolo c'e' il vetro, il punto e' fuori
        d = q - inside
        hit = bv.ray_cast(inside, d.normalized(), d.length)
        if hit[0] and (q - hit[0]).length > worst: worst, where = (q - hit[0]).length, (round(bx.ORIGIN_S - q.x, 3), round(q.y, 3), round(q.z + bx.ORIGIN_H, 3))
    e.to_mesh_clear()
    if worst > 0.004: ck(False, f"{o.name} buca il vetro di {worst * 1000:.0f} mm in {where}")
ck(n > 0, f"{n} vertici dell'abitacolo confrontati col vetro")
print("CANOPY ERRORI", err)
