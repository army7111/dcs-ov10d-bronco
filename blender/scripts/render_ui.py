"""
Rendering dell'aereo per le immagini dell'interfaccia di DCS (le compone poi tools/make_images.py):

    blender -b blender/ov10d_exterior.blend --python blender/scripts/render_ui.py

Scrive in blender/renders/ui: fronte.png (ortografica, carrello su, fondo trasparente), volo.png, terra.png e volo_grigio.png (prospettiva,
fondo trasparente). Fotogrammi: 100 = argomento 0, 200 = argomento 1; carrello su e portelli chiusi a 100.
"""
import os, sys
from math import radians
import bpy
from mathutils import Vector

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
OUT = os.path.join(ROOT, "blender", "renders", "ui")
os.makedirs(OUT, exist_ok=True)
sc = bpy.context.scene
sc.render.engine = 'BLENDER_EEVEE_NEXT'
sc.eevee.taa_render_samples = 64
sc.eevee.use_raytracing = True
sc.render.film_transparent = True
sc.render.image_settings.file_format = 'PNG'
sc.render.image_settings.color_mode = 'RGBA'
sc.view_settings.view_transform = 'AgX'

world = sc.world or bpy.data.worlds.new("ui"); sc.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background") or world.node_tree.nodes.new("ShaderNodeBackground")
for l in list(bg.inputs["Color"].links): world.node_tree.links.remove(l)
bg.inputs["Color"].default_value = (0.55, 0.65, 0.80, 1); bg.inputs["Strength"].default_value = 1.5
for o in list(bpy.data.objects):
    if o.type in ('LIGHT', 'CAMERA'): bpy.data.objects.remove(o)
sun = bpy.data.objects.new("sole", bpy.data.lights.new("sole", 'SUN')); sc.collection.objects.link(sun)
sun.data.energy = 9.0; sun.data.angle = 0.01; sun.data.color = (1, .95, .87)
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
TAGS = (("", "OV10_Paint"), ("_b", "OV10_Paint_B"), ("_c", "OV10_Paint_C"))          # texture_paint.ATLAS
paint = {t: next(n for n in bpy.data.materials[m].node_tree.nodes if n.type == 'TEX_IMAGE') for t, m in TAGS}
print("TEXTURE", [(n.image.filepath, tuple(n.image.size)) for n in paint.values()])
# il disco dell'elica veloce (argomenti 475 e 476) e' un oggetto a parte
blur = [o for o in bpy.data.objects if o.type == 'MESH' and o.data.materials and o.data.materials[0] and o.data.materials[0].name == "OV10_PropBlur"]
blades = [o for o in bpy.data.objects if o.name.startswith(("Prop_", "Blade", "PropBlade"))]
print("PALE", [o.name for o in blades], "DISCO", [o.name for o in blur])


def aim(pos, target):
    cam.location = pos
    cam.rotation_euler = (Vector(target) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler()


def shot(name, size, frame, spin):
    sc.frame_set(frame)
    for o in blur: o.hide_render = not spin
    for o in blades: o.hide_render = spin
    sc.render.resolution_x, sc.render.resolution_y = size
    sc.render.filepath = os.path.join(OUT, name + ".png")
    bpy.ops.render.render(write_still=True)


# il muso guarda +x
cam.data.type = 'ORTHO'
sun.rotation_euler = (radians(15), radians(50), 0)
cam.data.ortho_scale = 15.5
aim((40, 0, 0.35), (0, 0, 0.35)); shot("fronte", (1240, 620), 100, True)
cam.data.type = 'PERSP'; cam.data.lens = 85
sun.rotation_euler = (radians(-25), radians(30), 0)
aim((33, -18, -6.0), (-0.7, 0, 0.7)); shot("volo", (1920, 1080), 100, True)
sc.frame_set(100)                                    # a terra: comandi al centro, diruttori chiusi, ruotino diritto
for o in bpy.data.objects:
    if o.animation_data and o.animation_data.action and o.animation_data.action.name.split("_")[0] in ("2", "11", "12", "15", "17", "18", "120", "123"):
        o.animation_data_clear()
aim((33, 18, 3.5), (-0.7, 0, 0.35)); shot("terra", (1920, 1080), 200, False)
grey = {t: os.path.join(ROOT, f"blender/textures/liveries/Grigio uniforme/ov10d_grigio{t}_diff.png") for t in paint}
if all(map(os.path.exists, grey.values())):
    for t, n in paint.items(): n.image = bpy.data.images.load(grey[t])
    aim((30, -21, 9.0), (-0.7, 0, 0.7)); shot("volo_grigio", (1920, 1080), 100, True)
