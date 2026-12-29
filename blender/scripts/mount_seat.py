"""
Sedili LW-3B: prende "Seat" da blender/import/sedile/sedile.blend (prep_seat.py) e lo mette sui due posti.
Quello dell'osservatore e' specchiato: il suo paracadute sta dal lato opposto [NATOPS fig. 1-20].
Scala [STIMA]: larghezza della vasca 0.45 m, altezza totale circa 1.05 m; il manuale non da' le misure del sedile.
"""
import bpy, os
from math import radians
from mathutils import Vector, Matrix
SRC = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "import", "sedile", "sedile.blend"))
SCALE = Vector((0.52, 0.60, 0.56))
TILT = 8.0                                          # [STIMA] inclinazione in piu' verso dietro: il modello e' quasi dritto
DEPTH_FROM, DEPTH_K = 0.12, 0.5                     # la parte dietro lo schienale (non documentata) e' troppo profonda: dimezzata
JOINT = Vector((0.0, -0.02, -0.56))                 # incontro tra cuscino e schienale nel file


def mount(places):
    """places: {"front": punto, "rear": punto} = incontro tra cuscino e schienale (coordinate Blender)"""
    with bpy.data.libraries.load(SRC, link=False) as (a, b):
        b.objects = ["Seat"]
        b.images = [n for n in a.images if n.startswith("ov10d_seat_")]
    seat = b.objects[0]
    for i in b.images:
        i.use_fake_user = True
        i.filepath = os.path.join(os.path.dirname(SRC), "..", "..", "textures", i.name + ".png")          # sorgenti; nella mod vanno i DDS
        i.reload()
    for tag, at in places.items():
        me = seat.data.copy()
        for v in me.vertices:
            if v.co.y > DEPTH_FROM:
                v.co.y = DEPTH_FROM + (v.co.y - DEPTH_FROM) * DEPTH_K
        # nel file guarda verso -Y con la sinistra a +X: ruotato di 90 gradi guarda verso +X con la sinistra a +Y
        M = Matrix.Translation(Vector(at)) @ Matrix.Rotation(radians(-TILT), 4, 'Y') @ Matrix.Rotation(radians(90), 4, 'Z') @ Matrix.Diagonal(SCALE.to_4d()) @ Matrix.Translation(-JOINT)
        if tag == "rear":
            M = Matrix.Diagonal((1, -1, 1, 1)) @ M
        me.transform(M)
        if tag == "rear":
            me.flip_normals()
        o = bpy.data.objects.new("Seat_" + tag, me)
        me.name = o.name
        bpy.context.scene.collection.objects.link(o)
        print("SEDILE", tag, [(round(min(v.co[i] for v in me.vertices), 3), round(max(v.co[i] for v in me.vertices), 3)) for i in range(3)])
    bpy.data.objects.remove(seat)
