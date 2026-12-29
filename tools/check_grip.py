"""Movimento dei tasti dell'impugnatura rispetto alla barra: blender -b blender/ov10d_cockpit.blend --python tools/check_grip.py"""
import bpy
from mathutils import Vector
sc = bpy.context.scene; S = bpy.data.objects["Stick_front"]
def pts(o):
    bpy.context.view_layer.update(); M = S.matrix_world.inverted() @ o.matrix_world; return [M @ v.co for v in o.data.vertices]
for n in ("Grip_trigger_front", "Grip_bomb_front", "Grip_nws_front", "Grip_hat_front", "Grip_body_front"):
    o = bpy.data.objects[n]; sc.frame_set(100); a = pts(o); c = sum(a, Vector()) / len(a); r = []
    for f in (0, 200):
        sc.frame_set(f); b = pts(o); i = max(range(len(a)), key=lambda k: (b[k] - a[k]).length); d = (b[i] - a[i]) * 1000
        r.append("arg %+d: max %.1f mm (avanti %+.1f, sinistra %+.1f, alto %+.1f)" % (f / 100 - 1, d.length, d.x, d.y, d.z))
    print("TASTO", n, "centro", [round(x, 3) for x in c], "|", " | ".join(r))
