"""Quadranti della fig. 1-27: la punta di ogni lancetta cade sul numero che la DLL vuole mostrare.
blender -b blender/ov10d_cockpit.blend --python tools/check_scales.py"""
import bpy, os, re, sys
from math import atan2, degrees
from mathutils import Vector
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "blender", "scripts", "cockpit_dials.py"), encoding="utf8").read()
class pp: RED = None
ns = {"pp": pp}; exec(re.search(r"^YEL = .*?^MAJOR", src, re.S | re.M).group(0)[:-5], ns)
sc, O, bad, n = bpy.context.scene, bpy.data.objects, [], 0
for o in [o for o in O if o.name.startswith("N_")]:
    m = re.match(r"N_(.+)_(\d+)_(front|rear)$", o.name)
    if not m: continue
    key, arg, tag = m.groups()
    s = ns["SCALES"].get(key.split("_")[0])
    if not s or arg in ("180", "181"): continue
    (a, b), q = s[:2]; c = o.matrix_world.translation; e = 0
    act = o.animation_data.action; f0, f1 = 100, 200                   # argomento 0..1 = fotogrammi 100..200
    for v, d in q.items():
        f = f0 + (v - a) / (b - a) * (f1 - f0); sc.frame_set(int(f), subframe=f - int(f))
        P = [o.matrix_world @ w.co - c for w in o.data.vertices]; m = max(p.length for p in P)
        p = sum((p for p in P if p.length > .985 * m), Vector())        # mezzeria della punta, non lo spigolo
        e = max(e, abs((degrees(atan2(-p.y, p.z)) - d + 180) % 360 - 180))
    n += 1; print("SCALA %-18s errore massimo %.1f gradi" % (o.name, e))
    if e > 1: bad.append(o.name)
print("LANCETTE", n, "ERRORI", len(bad), bad)
