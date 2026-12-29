"""
Rendering di prova dei danni: applica damage.py alla scena, mette gli argomenti richiesti e imita gli shader di DCS (fotogramma della maschera secondo
l'argomento, foro oltre 0.85, facce viste da dietro scartate, visibilita' lette dalle animazioni vere che finiranno nell'EDM).

    blender -b blender/ov10d_exterior.blend --python blender/scripts/render_damage.py -- [--level=0] [scena ...]

Scrive blender/renders/danni_<scena>.png. "confronto" rende l'aereo com'e' nel .blend e poi coi danni applicati e tutti gli argomenti a zero, e ne misura la differenza.
"""
import bpy, os, sys
import numpy as np
from math import radians
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import damage, lod

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
OUT = os.path.join(ROOT, "blender", "renders")
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
LEVEL = next((int(a[8:]) for a in argv if a.startswith("--level=")), 0)
want = [a for a in argv if not a.startswith("--")]
sc = bpy.context.scene

L, R = damage.SIDE["L"], damage.SIDE["R"]
ALL = [146, 65, 152, 151, 159] + [v for s in (L, R) for k, v in s.items() if k in ("wing", "eng", "tail", "fin", "spon", "flap_in", "flap_out", "ail", "rud", "out")] + [240]
STAY = [a for a in ALL if a not in (240, *[s[k] for s in (L, R) for k in ("flap_in", "flap_out", "ail", "rud", "out")])]
AILE = {223: 1, 226: 1, 228: 1}
VIEWS = {                                            # posizione, mira, focale
    "davanti": ((13, 11, 4.5), (-.4, 0, 0), 55), "dietro": ((-15, 11, 5.0), (-1.2, 0, .4), 55), "sotto": ((9, 9, -7), (-.5, 0, 0), 50),
    "moncone": ((1.6, 7.2, 2.0), (-.45, 2.6, .55), 60), "moncone_dietro": ((-4.2, 6.6, 1.6), (-.6, 2.6, .55), 60), "motore": ((2.6, 6.2, 1.2), (.1, 2.3, 0), 60),
    "cabina": ((6.2, 4.6, 1.6), (2.8, 0, 0), 60), "coda": ((-11.5, 5.4, 4.2), (-6.0, 0, 1.6), 55), "fusoliera": ((-2.6, 5.0, -2.2), (-.6, 0, -.1), 50),
    "ala_sopra": ((2.4, 4.6, 5.2), (-.4, 3.4, .5), 50), "vicino": ((.6, 3.9, 2.0), (-.3, 3.3, .6), 60), "ruota": ((1.6, 2.1, .12), "MainWheel_L", 62),
    "ruotino": ((1.6, 1.8, .12), "NoseWheel", 62), "moncone_vicino": ((.9, 4.3, 1.15), (-.45, 2.56, .58), 65),
}
SCENES = {                                           # vista, argomenti, carrello giu'
    "intatto": ("davanti", {}, 0), "lieve_0.2": ("davanti", dict.fromkeys(ALL, .2), 0), "medio_0.5": ("davanti", dict.fromkeys(ALL, .5), 0),
    "medio_0.5_dietro": ("dietro", dict.fromkeys(ALL, .5), 0), "medio_0.5_sotto": ("sotto", dict.fromkeys(ALL, .5), 0),
    "grave_0.8": ("davanti", dict.fromkeys(ALL, .8), 0), "distrutto": ("davanti", dict.fromkeys(ALL, 1), 0), "distrutto_dietro": ("dietro", dict.fromkeys(ALL, 1), 0),
    "ala_staccata": ("moncone", {**AILE, 225: .5}, 0), "ala_staccata_dietro": ("moncone_dietro", {**AILE, 225: .5}, 0), "moncone_vicino": ("moncone_vicino", {**AILE, 225: .3}, 0),
    "motore_0.2": ("motore", {167: .2}, 0), "motore_0.5": ("motore", {167: .5}, 0), "motore_1": ("motore", {167: 1}, 0),
    "cabina_0.5": ("cabina", {151: .5, 65: .5, 146: .5}, 0), "cabina_1": ("cabina", {151: 1, 65: 1, 146: 1}, 0),
    "coda_0.5": ("coda", dict.fromkeys((244, 241, 248, 247, 159, 240, 158, 157), .5), 0), "coda_1": ("coda", dict.fromkeys((244, 241, 248, 247, 159, 240, 158, 157), 1), 0),
    "fusoliera_1": ("fusoliera", {152: 1, 154: 1, 65: .5}, 0), "ala_1": ("ala_sopra", {225: 1, 223: .8, 226: .8, 228: .8}, 0), "ala_vicino_0.5": ("vicino", {223: .5, 228: .5}, 0),
    "flap_via": ("moncone_dietro", {227: 1, 228: 1, 226: 1}, 0), "gomma": ("ruota", {136: 1}, 1), "gomma_sana": ("ruota", {}, 1), "ruotino": ("ruotino", {134: 1}, 1),
}


def stage():
    try: sc.render.engine = 'BLENDER_EEVEE_NEXT'
    except TypeError: sc.render.engine = 'BLENDER_EEVEE'
    sc.eevee.taa_render_samples = 48
    sc.eevee.use_raytracing = False
    sc.render.film_transparent = False
    sc.render.image_settings.file_format = 'PNG'
    sc.view_settings.view_transform = 'AgX'
    sc.render.resolution_x, sc.render.resolution_y = 1600, 900
    w = sc.world or bpy.data.worlds.new("w"); sc.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes.get("Background") or w.node_tree.nodes.new("ShaderNodeBackground")
    for l in list(bg.inputs["Color"].links): w.node_tree.links.remove(l)
    bg.inputs["Color"].default_value = (.42, .55, .75, 1); bg.inputs["Strength"].default_value = .9
    for o in list(bpy.data.objects):
        if o.type in ('LIGHT', 'CAMERA'): bpy.data.objects.remove(o)
        elif o.type == 'MESH' and o.name.startswith("PropBlur"): o.hide_render = True
    sun = bpy.data.objects.new("sole", bpy.data.lights.new("sole", 'SUN')); sc.collection.objects.link(sun)
    sun.data.energy, sun.data.angle, sun.rotation_euler = 4.5, .01, (radians(-32), radians(28), 0)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
    cam.data.clip_start = .05
    return cam


def shot(cam, view, path):
    pos, tgt, lens = VIEWS[view]
    if isinstance(tgt, str):                         # posizione relativa al centro della ruota
        o = bpy.data.objects[tgt]
        tgt = sum((o.matrix_world @ v.co for v in o.data.vertices), Vector()) / len(o.data.vertices)
        pos = tgt + Vector(pos)
    cam.location, cam.data.lens = pos, lens
    cam.rotation_euler = (Vector(tgt) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


def dcs_materials():
    """imita DCS: attributo "dlev" (0 niente, 1..4 fotogramma) sulle facce"""
    for m in bpy.data.materials:
        if not m.use_nodes: continue
        m.use_backface_culling = "PropBlur" not in m.name and "_two" not in m.name
        if not m.name.startswith(("OV10_Paint", "OV10_Glass")): continue
        glass = "Glass" in m.name
        nt = m.node_tree
        out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL' and n.is_active_output)
        base = out.inputs["Surface"].links[0].from_socket
        uv = nt.nodes.new("ShaderNodeUVMap"); uv.uv_map = damage.UV
        pre = "ov10d_dmg_glass_" if glass else "ov10d_dmg_"
        tex = {}
        for k in ("diff", "mask", "normal"):
            n = tex[k] = nt.nodes.new("ShaderNodeTexImage"); n.image = bpy.data.images[pre + k]
            nt.links.new(uv.outputs["UV"], n.inputs["Vector"])
        at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_name = "dlev"
        sep = nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(tex["mask"].outputs["Color"], sep.inputs[0])
        def math(op, a, b, c=None):
            n = nt.nodes.new("ShaderNodeMath"); n.operation = op
            for i, x in enumerate((a, b, c)):
                if x is None: continue
                if isinstance(x, (int, float)): n.inputs[i].default_value = x
                else: nt.links.new(x, n.inputs[i])
            return n.outputs[0]
        tot = 0.0
        for i, ch in enumerate((sep.outputs[0], sep.outputs[1], sep.outputs[2], tex["mask"].outputs["Alpha"])):
            on = math('COMPARE', at.outputs["Fac"], float(i + 1), .1)
            tot = math('MULTIPLY_ADD', ch, on, tot)
        hole = math('GREATER_THAN', tot, .85)
        b = nt.nodes.new("ShaderNodeBsdfPrincipled")
        nt.links.new(tex["diff"].outputs["Color"], b.inputs["Base Color"])
        nt.links.new(tot, b.inputs["Roughness"])
        if glass: nt.links.new(tex["diff"].outputs["Alpha"], b.inputs["Alpha"])
        else:
            bw = nt.nodes.new("ShaderNodeRGBToBW"); nt.links.new(tex["diff"].outputs["Color"], bw.inputs[0])
            nt.links.new(math('MULTIPLY', math('GREATER_THAN', bw.outputs[0], .5), .6), b.inputs["Metallic"])
        inv = nt.nodes.new("ShaderNodeRGBCurve")                      # verde DirectX -> OpenGL
        c = inv.mapping.curves[1]; c.points[0].location, c.points[1].location = (0, 1), (1, 0); inv.mapping.update()
        nm = nt.nodes.new("ShaderNodeNormalMap"); nm.uv_map = damage.UV
        nt.links.new(tex["normal"].outputs["Color"], inv.inputs["Color"]); nt.links.new(inv.outputs["Color"], nm.inputs["Color"]); nt.links.new(nm.outputs[0], b.inputs["Normal"])
        mix = nt.nodes.new("ShaderNodeMixShader"); nt.links.new(tot, mix.inputs[0]); nt.links.new(base, mix.inputs[1]); nt.links.new(b.outputs[0], mix.inputs[2])
        tr = nt.nodes.new("ShaderNodeBsdfTransparent")
        fin = nt.nodes.new("ShaderNodeMixShader"); nt.links.new(hole, fin.inputs[0]); nt.links.new(mix.outputs[0], fin.inputs[1]); nt.links.new(tr.outputs[0], fin.inputs[2])
        nt.links.new(fin.outputs[0], out.inputs["Surface"])
    from objects_custom_props import get_edm_props
    for o in bpy.data.objects:                       # oggetti a due facce: copia del materiale senza scarto
        if o.type == 'MESH' and get_edm_props(o).TWO_SIDED and o.data.materials and o.data.materials[0]:
            m = o.data.materials[0].copy(); m.name += "_two"; m.use_backface_culling = False; o.data.materials[0] = m


def frame_of(v):
    return 0 if v < .1 else 1 if v < .4 else 2 if v < .7 else 3 if v < 1 else 4


def set_args(args, gear):
    """argomenti: visibilita' e fotogrammi del danno; le pose vengono dalle animazioni (carrello 0, 3, 5)"""
    from objects_custom_props import get_edm_props
    val = dict(args)
    if gear: val.update({0: 1, 3: 1, 5: 1})
    acts = [o for o in bpy.data.objects if o.animation_data and o.animation_data.action]
    pose, vis = {}, {}
    for f in (100, 200):
        sc.frame_set(f)
        for o in acts:
            if val.get(int(o.animation_data.action.name.split("_")[0]), 0) == (f - 100) / 100: pose[o] = o.matrix_basis.copy()
    saved = {}
    for o in acts:
        n = int(o.animation_data.action.name.split("_")[0])
        fc = next((c for c in o.animation_data.action.fcurves if c.data_path == "VISIBLE"), None)
        vis[o] = fc.evaluate((val.get(n, 0) + 1) * 100) > .5 if fc else True
        saved[o] = o.animation_data.action
        o.animation_data.action = None
        if o in pose: o.matrix_basis = pose[o]
    for o in bpy.data.objects:
        if o.type != 'MESH': continue
        p, on = o, not o.name.startswith("PropBlur")
        while p: on, p = on and vis.get(p, True), p.parent
        o.hide_render = not on
        a = get_edm_props(o).DAMAGE_ARG
        at = o.data.attributes.get("dlev") or o.data.attributes.new("dlev", 'FLOAT', 'FACE')
        lev = np.full(len(o.data.polygons), frame_of(val.get(a, 0)) if a >= 0 else 0, np.float32)
        groups = {g.index: int(g.name[4:]) for g in o.vertex_groups if g.name.startswith("DMG_")}
        if groups:
            vg = [[groups[g.group] for g in v.groups if g.group in groups] for v in o.data.vertices]
            for f in o.data.polygons:                # stessa regola del plugin: il primo gruppo comune
                c = [k for k in vg[f.vertices[0]] if all(k in vg[i] for i in f.vertices)]
                lev[f.index] = frame_of(val.get(c[0], 0)) if c else 0
        at.data.foreach_set("value", lev)
        o.data.update()
    bpy.context.view_layer.update()
    return saved


def restore(saved):
    for o, a in saved.items(): o.animation_data.action = a


cam = stage()
plan = damage.prepare()
if LEVEL: lod.simplify(LEVEL)
if "confronto" in want or not want:
    tmp = os.environ.get("OV10_TMP") or bpy.app.tempdir
    res = {}
    for when in ("prima", "dopo"):
        if when == "dopo":
            damage.apply(LEVEL, plan)
        sc.frame_set(100)
        for m in bpy.data.materials: m.use_backface_culling = True
        saved = set_args({}, 0)
        for v in ("davanti", "dietro", "sotto", "ala_sopra", "coda", "cabina", "moncone_vicino"):
            p = os.path.join(tmp, "cfr_%s_%s.png" % (when, v)); shot(cam, v, p)
            im = bpy.data.images.load(p, check_existing=False); a = np.empty(len(im.pixels), np.float32); im.pixels.foreach_get(a); bpy.data.images.remove(im)
            res[when, v] = a
        restore(saved)
    for (w, v), a in res.items():
        if w == "prima":
            d = np.abs(a - res["dopo", v]).reshape(-1, 4)[:, :3].max(1) * 255
            print("CONFRONTO %-15s differenza media %.4f/255, massima %.0f, pixel oltre 8/255: %d su %d" % (v, d.mean(), d.max(), (d > 8).sum(), len(d)))
else:
    damage.apply(LEVEL, plan)
dcs_materials()
for name, (view, args, gear) in SCENES.items():
    if want and name not in want: continue
    saved = set_args(args, gear)
    shot(cam, view, os.path.join(OUT, "danni_%s%s.png" % (name, "_lod%d" % LEVEL if LEVEL else "")))
    restore(saved)
    print("RESO", name)
