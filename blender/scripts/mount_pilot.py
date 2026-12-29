"""
Equipaggio: importa il modello con scheletro (generato, licenza in LICENSE.md), lo mette in posa su barra, manette e pedali dei due posti, lo riduce a
mesh statiche "Pilot_front" e "Pilot_rear" da TRIS triangoli e prepara le texture per DCS. Richiamato da build_exterior.py.
Visibilita' (export_edm.py): 114 sulla mesh, 50 (pilota) e 472 (osservatore) sul vuoto padre.

Scala [STIMA]: 0.83, statura da seduto con casco circa 0.92 m. Il file arriva alto 1.73 m gia' da seduto.
"""
import bpy, os
import numpy as np
from math import radians
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.normpath(os.path.join(HERE, "..", ".."))
SRC = os.path.join(PROJECT, "blender", "import", "pilota_rig", "pilota_animato.fbx")
TEX = os.path.join(PROJECT, "blender", "textures")            # PNG sorgenti; nella mod vanno i DDS (tools/make_dds.py)
SCALE = 0.83
TRIS = 12000                                        # per figura, dai 31450 del file
TILT = 8.0                                          # come il sedile (mount_seat.py); la testa resta dritta
HIP_FILE = Vector((-0.155, 0.399, 0.740))           # centro delle anche nel file


def controlla():
    if not os.path.isfile(SRC):
        raise SystemExit("MANCA " + SRC + "\nIl file di partenza dell'equipaggio non e' nella repo pubblica (docs/COMPILARE.md): senza, l'esterno non si ricostruisce da zero.\n"
                         "Per lavorare sul modello si parte da blender/ov10d_exterior.blend, che ha gia' tutto dentro.")


def pixels(img):
    a = np.empty(img.size[0] * img.size[1] * 4, dtype=np.float32)
    img.pixels.foreach_get(a)
    return a.reshape(img.size[1], img.size[0], 4)


def save(name, rgb, non_color):
    img = bpy.data.images.new(name, rgb.shape[1], rgb.shape[0], alpha=False)
    if non_color:
        img.colorspace_settings.name = 'Non-Color'
    out = np.ones(rgb.shape[:2] + (4,), dtype=np.float32)
    out[:, :, :3] = rgb
    img.pixels.foreach_set(out.ravel())
    img.filepath_raw = os.path.join(TEX, name + ".png")
    img.file_format = 'PNG'
    img.save()
    return img


def textures(images):
    def pick(*keys):
        return next(i for i in images if all(k in i.name for k in keys))
    metal, rough, normal = pick("metallic"), pick("roughness"), pick("normal")
    color = next(i for i in images if i not in (metal, rough, normal))
    save("ov10d_pilot_diff", pixels(color)[:, :, :3], False)
    r, m = pixels(rough)[:, :, 0], pixels(metal)[:, :, 0]
    save("ov10d_pilot_roughmet", np.stack([np.ones_like(r), r, m], axis=2), True)       # R occlusione, G ruvidita', B metallo
    # Il file e' gia' in convenzione DirectX, come DCS: misurato, le derivate incrociate di rosso e verde concordano (+0.85). Prima lo si invertiva a torto.
    save("ov10d_pilot_normal", pixels(normal)[:, :, :3], True)


def mount(crew):
    """crew: {"front" | "rear": dict(hip=centro delle anche, hands={"Left": polso, "Right": polso}, feet={caviglie}, turn=gradi della testa, + = sinistra)}
    (coordinate Blender). Stesso modello e stesse texture, una posa per posto: con una copia spostata le mani resterebbero in aria"""
    controlla()
    before, img_before = set(bpy.data.objects), set(bpy.data.images)
    bpy.ops.import_scene.fbx(filepath=SRC)
    new = [o for o in bpy.data.objects if o not in before]
    images = [i for i in bpy.data.images if i not in img_before]
    arm = next(o for o in new if o.type == 'ARMATURE')
    body = next(o for o in new if o.type == 'MESH')
    arm0 = arm.matrix_world.copy()
    textures(images)
    mat = bpy.data.materials.new("OV10_Pilot")
    mat.use_nodes = True
    nt, bsdf = mat.node_tree, mat.node_tree.nodes["Principled BSDF"]
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = bpy.data.images["ov10d_pilot_diff"]
    nt.links.new(t.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.7
    for n in ("ov10d_pilot_roughmet", "ov10d_pilot_normal"):    # servono a export_edm.py: restano nel .blend
        bpy.data.images[n].use_fake_user = True
    out = []
    for tag, c in crew.items():
        out.append(pose(tag, arm, body, arm0, mat, **c))
    for o in new:
        bpy.data.objects.remove(o)
    for i in images:
        bpy.data.images.remove(i)
    return out


def pose(tag, arm, body, arm0, mat, hip, hands, feet, turn=0.0):
    for b in arm.pose.bones:
        b.matrix_basis.identity()
        for c in list(b.constraints):
            b.constraints.remove(c)
    # nel file guarda verso -Y con la sinistra a +X: ruotato di 90 gradi guarda verso +X con la sinistra a +Y
    M = Matrix.Translation(Vector(hip)) @ Matrix.Rotation(radians(-TILT), 4, 'Y') @ Matrix.Rotation(radians(90), 4, 'Z') @ Matrix.Scale(SCALE, 4) @ Matrix.Translation(-HIP_FILE)
    arm.matrix_world = M @ arm0
    bpy.context.view_layer.update()
    hb = arm.pose.bones["mixamorig:Head"]
    W = arm.matrix_world @ hb.matrix
    at = Matrix.Translation(W.translation)
    hb.matrix = arm.matrix_world.inverted() @ at @ Matrix.Rotation(radians(turn), 4, 'Z') @ Matrix.Rotation(radians(TILT), 4, 'Y') @ at.inverted() @ W
    helpers = []
    for side in ("Left", "Right"):
        for bone, target in (("ForeArm", hands[side]), ("Leg", feet[side])):
            e = bpy.data.objects.new("ik", None)
            bpy.context.scene.collection.objects.link(e)
            e.location = target
            helpers.append(e)
            c = arm.pose.bones["mixamorig:" + side + bone].constraints.new('IK')
            c.target, c.chain_count, c.iterations = e, 2, 200
    bpy.context.view_layer.update()
    for side in ("Left", "Right"):
        for bone, target in (("Hand", hands[side]), ("Foot", feet[side])):
            p = arm.matrix_world @ arm.pose.bones["mixamorig:" + side + bone].head
            print("PILOTA %s %s %s errore %.3f m" % (tag, side, bone, (p - Vector(target)).length))
    for name in ("Head", "LeftLeg", "RightLeg", "LeftForeArm", "RightForeArm"):
        p = arm.matrix_world @ arm.pose.bones["mixamorig:" + name].head
        print("PILOTA %s osso %s x %.3f y %.3f z %.3f" % (tag, name, p.x, p.y, p.z))
    dg = bpy.context.evaluated_depsgraph_get()
    ev = body.evaluated_get(dg)
    me = bpy.data.meshes.new_from_object(ev, depsgraph=dg)
    me.transform(ev.matrix_world)
    me.materials.clear()
    me.materials.append(mat)
    for o in helpers:
        bpy.data.objects.remove(o)
    obj = bpy.data.objects.new("Pilot_" + tag, me)
    me.name = obj.name
    bpy.context.scene.collection.objects.link(obj)
    reduce(obj, TRIS)
    xs = [v.co for v in obj.data.vertices]
    print("PILOTA", tag, "triangoli", len(obj.data.loop_triangles), "min", [round(min(v[i] for v in xs), 3) for i in range(3)], "max", [round(max(v[i] for v in xs), 3) for i in range(3)])
    return obj


def reduce(obj, tris):
    """decima la mesh a circa tris triangoli, UV comprese"""
    me = obj.data
    me.calc_loop_triangles()
    n = len(me.loop_triangles)
    if n <= tris:
        return
    m = obj.modifiers.new("d", 'DECIMATE')
    m.ratio, m.use_collapse_triangulate = tris / n, True
    dg = bpy.context.evaluated_depsgraph_get()
    new = bpy.data.meshes.new_from_object(obj.evaluated_get(dg), depsgraph=dg)
    obj.modifiers.remove(m)
    name = me.name
    obj.data = new
    bpy.data.meshes.remove(me)
    new.name = name
    new.calc_loop_triangles()
