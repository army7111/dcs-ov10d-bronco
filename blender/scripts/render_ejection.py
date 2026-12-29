"""
Rendering di prova dell'eiezione per fasi, col vetro del tetto staccato come all'esportazione e le visibilita' lette dalle animazioni che finiranno nell'EDM.
    blender -b -t 4 prova.blend --python blender/scripts/render_ejection.py -- --out=C:/.../cartella [--viste=vicino,lato] [--fasi=0,0.1,0.3,0.6,1] [--solo=front]
Il .blend dev'essere passato per patch_ejection.py. Cycles sul processore, per non togliere la scheda video a DCS. --solo: si rompe un pannello solo.
Con l'argomento sopra ON l'uomo e il sedile di quel posto sono gia' partiti (50 e 472 a 1): il sedile in volo e' un altro modello e qui non c'e'.
"""
import os, sys
from math import radians
import bpy
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_exterior as bx
import canopy_break, damage

opt = lambda k, d: next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--%s=" % k)), d)
OUT, ONLY = opt("out", bpy.app.tempdir), opt("solo", "")
PHASES = [float(v) for v in opt("fasi", "0,0.1,0.3,0.6,1").split(",")]
VIEWS = {                                            # posizione, mira, focale
    "vicino": ((5.6, 2.7, 2.9), (2.1, 0, .45), 50), "sopra": ((3.0, -1.2, 4.6), (1.9, 0, .4), 45), "lato": ((-2.5, -19, 2.6), (-3.2, 0, 2.2), 42),
    "dietro": ((-2.6, 2.4, 3.4), (2.0, 0, .4), 40), "orlo": ((3.5, .95, 1.55), (2.55, 0, .62), 40), "pilota": ((2.36, 0, .29), (2.95, 0, 1.0), 15), "guide": ((3.75, .35, 1.6), (2.2, 0, -.25), 38), "guide_dietro": ((2.05, .15, 1.45), (.95, 0, -.1), 30),
}
want = opt("viste", "vicino,sopra,lato").split(",")
sc = bpy.context.scene
sc.frame_set(100)
for o in bpy.data.objects:                           # tutto a riposo, resta vivo solo cio' che riguarda l'eiezione
    act = o.animation_data.action if o.animation_data else None
    if act and act.name.split("_")[0] not in ("440", "441", "50", "472"):
        m = o.matrix_basis.copy(); o.animation_data_clear(); o.matrix_basis = m
damage.images()
canopy_break.split(bx)
for tag, arg in canopy_break.BODY.items():
    if bpy.data.objects.get("Pilot_" + tag):
        e = canopy_break.empty("Crew_" + tag); canopy_break.hang(bpy.data.objects["Pilot_" + tag], e); canopy_break.key_vis(e, arg, {-1: True, .5: False})

m = bpy.data.materials["OV10_GlassBreak"]            # crepe: canale 3 della maschera, senza argomento
nt = m.node_tree
out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
base = out.inputs[0].links[0].from_socket
uv, t, sep, b, mx = (nt.nodes.new("ShaderNode" + k) for k in ("UVMap", "TexImage", "SeparateColor", "BsdfPrincipled", "MixShader"))
uv.uv_map, t.image = damage.UV, bpy.data.images["ov10d_dmg_glass_mask"]
b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value = (.75, .83, .83, 1), .5
nt.links.new(uv.outputs[0], t.inputs[0]); nt.links.new(t.outputs[0], sep.inputs[0]); nt.links.new(sep.outputs[2], mx.inputs[0])
nt.links.new(base, mx.inputs[1]); nt.links.new(b.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs[0])

sc.render.engine, sc.cycles.device, sc.cycles.samples, sc.cycles.use_denoising = 'CYCLES', 'CPU', 40, True
sc.cycles.transparent_max_bounces = 24
sc.render.threads_mode, sc.render.threads = 'FIXED', 4
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1200, 700, 100
sc.view_settings.view_transform = 'AgX'
w = sc.world or bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
bg = w.node_tree.nodes.get("Background"); bg.inputs[0].default_value, bg.inputs[1].default_value = (.38, .55, .80, 1), 1.0
for o in list(bpy.data.objects):
    if o.type in ('LIGHT', 'CAMERA'): bpy.data.objects.remove(o)
sun = bpy.data.objects.new("sole", bpy.data.lights.new("sole", 'SUN')); sc.collection.objects.link(sun)
sun.data.energy, sun.data.angle, sun.rotation_euler = 4.5, .01, (radians(-32), radians(28), 0)
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
cam.data.clip_start = .02


def shown(o, val):
    while o:
        act = o.animation_data.action if o.animation_data else None
        fc = next((c for c in act.fcurves if c.data_path == "VISIBLE"), None) if act else None
        if fc and fc.evaluate((val.get(int(act.name.split("_")[0]), 0) + 1) * 100) < .5: return False
        o = o.parent
    return True


for a in PHASES:
    val = {}
    for tag in canopy_break.ARG:
        v = a if ONLY in ("", tag) else 0
        val.update({canopy_break.ARG[tag]: v, canopy_break.BODY[tag]: 1 if v > canopy_break.ON else 0})
    f = 100 + 100 * a
    sc.frame_set(int(f), subframe=f % 1)
    for name in want:
        eye = name == "pilota"                       # in prima persona sedili e figure non ci sono
        for o in bpy.data.objects:
            if o.type == 'MESH':
                o.hide_render = o.name.startswith("PropBlur") or not shown(o, val) or eye and o.name.startswith(("Seat", "Pilot"))
        pos, tgt, lens = VIEWS[name]
        cam.location, cam.data.lens = pos, lens
        cam.rotation_euler = (Vector(tgt) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = os.path.join(OUT, "%s_%s%.2f.png" % (name, ONLY + "_" if ONLY else "", a))
        bpy.ops.render.render(write_still=True)
