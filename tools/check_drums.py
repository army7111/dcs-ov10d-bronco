"""Tamburi dell'altimetro e finestrelle del carrello: cifra che si legge davvero al centro della finestra, e punti degli schermi davanti alla lastra.
blender -b blender/ov10d_cockpit.blend --python tools/check_drums.py"""
import bpy, os, sys
from math import floor, fmod
from mathutils import Vector
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "blender", "scripts"))
import cockpit_dials as CD
sc, O, bad = bpy.context.scene, bpy.data.objects, 0
def drums(ft):                                      # come alt_drums() in fm/src/ov10_dials.h
    roll = lambda x: floor(x) + max(0.0, (x - floor(x) - .9) / .1)
    th = roll(fmod(ft, 1e4) / 1e3); return fmod((floor(ft / 1e4) + max(0, th - 9)) / 10, 1), fmod(th / 10, 1), fmod(ft, 1e3) / 1e3
def shown(o, val, c):
    """cella della striscia nel punto del tamburo rivolto al pilota"""
    c = Vector((c.x, sum((o.matrix_world @ Vector(q)).y for q in o.bound_box) / 8, c.z))
    fr = round(100 + val * 100, 4); sc.frame_set(int(fr), subframe=fr % 1); dg = bpy.context.evaluated_depsgraph_get(); e = o.evaluated_get(dg); M = e.matrix_world.inverted()
    ok, p, n, i = e.ray_cast(M @ (c + Vector((-.05, 0, 0))), M.to_3x3() @ Vector((1, 0, 0)))
    f, uv, me = o.data.polygons[i], o.data.uv_layers["UVMap"].data, o.data
    lo = min(f.loop_indices, key=lambda l: uv[l].uv.y); hi = max(f.loop_indices, key=lambda l: uv[l].uv.y)
    a, b = me.vertices[me.loops[lo].vertex_index].co, me.vertices[me.loops[hi].vertex_index].co; w = b - a; w.y = 0
    v = uv[lo].uv.y + (uv[hi].uv.y - uv[lo].uv.y) * max(0, min(1, (p - a).dot(w) / w.length_squared))
    return (v * 4096 - 40) / CD.CELL_H - .5, (M.inverted().to_3x3() @ n).x
for tag in ("front", "rear"):
    for ft in (0, 330, 980, 5250, 9950, 10000, 12750, 29990):
        out = []
        for i, val in enumerate(drums(ft)):
            o = O[f"Drum_ALT_{i}_{tag}"]; d, nx = shown(o, val, o.matrix_world.translation); want = val * 10
            e = abs((d - want + 5) % 10 - 5); out.append("%.2f" % (d % 10)); bad += e > .06 or nx > 0
        print("ALT", tag, ft, "ft: tamburi", out, "| attesi", ["%.2f" % (v * 10) for v in drums(ft)])
for val, want in ((0, 0), (.5, 1), (1, 2)):
    r = [shown(O[f"Drum_FLAP_{i}_front"], val, O[f"Drum_FLAP_{i}_front"].matrix_world.translation)[0] for i in range(3)]; bad += any(abs(x - want) > .06 for x in r); print("CARRELLO", val, ["%.2f" % x for x in r], "atteso", want)
sc.frame_set(100); dg = bpy.context.evaluated_depsgraph_get()
for n in ("FLIR_OBS", "LASER_RANGE"):
    q = {s: O[f"PNT_{n}_{s}"].matrix_world.translation for s in ("CENTER", "DOWN", "RIGHT")}
    g = []
    for p in q.values():
        ok, h, _, _, o, _ = sc.ray_cast(dg, p + Vector((-.0001, 0, 0)), Vector((1, 0, 0)), distance=.05); g.append((round((h.x - p.x) * 1000, 2), o.name if o else None))
    bad += any(not 0 < x[0] < 4 for x in g); print("SCHERMO", n, "mezza larghezza %.1f mm, mezza altezza %.1f mm" % ((q["CENTER"] - q["RIGHT"]).length * 1000, (q["CENTER"] - q["DOWN"]).length * 1000), "distanza dalla faccia (mm)", g)
print("ERRORI", bad); sys.exit(1 if bad else 0)
