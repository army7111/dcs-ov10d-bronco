"""Strumenti incassati: lancette tra quadrante e vetro, dentro la ghiera, su tutta la corsa; versi dell'orizzonte.
blender -b blender/ov10d_cockpit.blend --python tools/check_panel.py"""
import bpy, sys, os
from mathutils import Vector
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "blender", "scripts"))
sc = bpy.context.scene; O = bpy.data.objects; bad = []; n = 0
def ev(o): return [o.matrix_world @ v.co for v in o.data.vertices]
for tag in ("front", "rear"):
    X = O["Panel_" + tag].matrix_world @ O["Panel_" + tag].data.vertices[0].co
    faces = {o.name.split("_", 1)[1].rsplit("_", 1)[0]: ev(o) for o in O if o.name.startswith("Face_") and o.name.endswith("_" + tag)}
    for o in [o for o in O if o.name.startswith("N_") and o.name.endswith("_" + tag)]:
        key = o.name[2:].rsplit("_", 2)[0]; F = faces[key]; c = sum(F, Vector()) / len(F); R = max((p - c).length for p in F); n += 1
        for f in range(0, 201, 20):
            sc.frame_set(f); P = ev(o)
            r = max((Vector((0, p.y - c.y, p.z - c.z))).length for p in P); d0, d1 = min(c.x - p.x for p in P), max(X.x - p.x for p in P)
            if r > R * 1.0 or d0 <= 0 or d1 >= 0.0012: bad.append((o.name, f, round(r / R, 2), round(d0 * 1000, 2), round(d1 * 1000, 2)))
    b = O["ADI_ball_" + tag]
    front = lambda: (b.matrix_world.to_3x3().inverted() @ Vector((-1, 0, 0))).z            # latitudine mostrata al centro: + = cielo
    sc.frame_set(100); z0 = front(); g = X.x - min(p.x for p in ev(b)); m = O["ADI_roll_" + tag].animation_data.action, b.animation_data.action
    r = {}
    for nm, act, fr in (("rollio", m[0], 125), ("beccheggio", m[1], 125)):
        O["ADI_roll_" + tag].animation_data.action = m[0] if nm == "rollio" else None; b.animation_data.action = m[1] if nm == "beccheggio" else None
        O["ADI_roll_" + tag].rotation_euler = (0, 0, 0); b.rotation_euler = (0, 0, 0); sc.frame_set(fr)
        r[nm] = round((b.matrix_world.to_3x3() @ Vector((0, -1, 0))).z, 2) if nm == "rollio" else round(front(), 2)
    O["ADI_roll_" + tag].animation_data.action, b.animation_data.action = m
    print("ADI", tag, "neutro", round(z0, 3), "| muso su 22 gradi: centro sfera %+.2f (atteso +0.38, cielo) | rollio destra 45: lato destro dell'orizzonte %+.2f (atteso +0.71, in alto)" % (r["beccheggio"], r["rollio"]), "| sfera a %.1f mm dalla lastra" % (g * 1000))
print("LANCETTE", n, "fuori posto:", bad[:8] or "nessuna")
