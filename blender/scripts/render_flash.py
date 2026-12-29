"""
Anteprima della vampa dei cannoni (muzzle_flash.py), di giorno e di notte, con ogni arma sotto l'aereo. Non salva il .blend.
La luce di FireEffect qui e' una lampada finta di pari colore: quanto illumina davvero si vede solo in DCS.
Uso: blender -b blender/ov10d_exterior.blend --python-exit-code 1 --python blender/scripts/render_flash.py [-- m60 suu11 gpu2 ...]       -> blender/renders/vampa_<arma>_<ora>[_vista].png
"""
import bpy, os, sys
from math import radians
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_exterior as bx
import build_stores, gpu2a, muzzle_flash

ARMS = [a for a in sys.argv[sys.argv.index("--") + 1:]] if "--" in sys.argv else ["m60", "suu11", "gpu2"]
OUT = os.path.join(bx.PROJECT, "blender", "renders")
sc = bpy.context.scene
STA = {2: (.160, .46, -1.050), 4: (.160, -.46, -1.050)}               # attacchi delle stazioni 2 e 4 in assi Blender: Pylons di OV-10D.lua
sc.render.engine = 'BLENDER_EEVEE_NEXT'
sc.eevee.taa_render_samples = 48
sc.render.image_settings.file_format = 'PNG'
sc.view_settings.view_transform = 'AgX'
sc.world = w = sc.world or bpy.data.worlds.new("w")
w.use_nodes = True
sky = w.node_tree.nodes.get("Background") or w.node_tree.nodes.new("ShaderNodeBackground")
for l in list(sky.inputs["Color"].links): w.node_tree.links.remove(l)
sky.inputs["Color"].default_value = (.42, .55, .75, 1)
sun = bpy.data.objects.new("sole", bpy.data.lights.new("sole", 'SUN')); sc.collection.objects.link(sun)
sun.rotation_euler = (radians(-32), radians(28), 0)
sc.camera = cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam)
cam.data.clip_start = .05
sc.frame_set(100)                                   # carrello su: porte e gambe nascondono i cannoni
for o in bpy.data.objects:
    if o.type == 'MESH' and any(m and "PropBlur" in m.name for m in o.data.materials): o.hide_render = True
for m in bpy.data.materials:
    if m.use_nodes and not m.name.startswith("OV10_Flash"): m.use_backface_culling = True
sc.use_nodes = True                                 # un poco di alone, come l'HDR di DCS
nt = sc.node_tree
nt.nodes.clear()
rl, gl, co = nt.nodes.new("CompositorNodeRLayers"), nt.nodes.new("CompositorNodeGlare"), nt.nodes.new("CompositorNodeComposite")
gl.glare_type = 'BLOOM'
gl.inputs["Threshold"].default_value, gl.inputs["Strength"].default_value, gl.inputs["Size"].default_value = 1.5, .25, .35
nt.links.new(rl.outputs["Image"], gl.inputs["Image"]); nt.links.new(gl.outputs["Image"], co.inputs["Image"])


def pod(name, st):
    """il contenitore vero, dalla stessa funzione che fa l'EDM"""
    t = next(t for t in build_stores.TANKS if t[0] == name)
    d = os.path.join(bx.PROJECT, "blender", "textures")
    v, f, uv = gpu2a.geometry(False) if name == "ov10_gpu2a" else suu11(t)
    me = bpy.data.meshes.new(name)
    me.from_pydata(v, [], f)
    lay = me.uv_layers.new(name="UVMap")
    for lp in me.loops: lay.data[lp.index].uv = uv[lp.vertex_index]
    m = bx.make_material(name, (.2, .2, .2), 0, .5)
    tx = m.node_tree.nodes.new("ShaderNodeTexImage"); tx.image = bpy.data.images.load(os.path.join(d, t[9] + "_diff.png"), check_existing=True)
    m.node_tree.links.new(tx.outputs["Color"], m.node_tree.nodes["Principled BSDF"].inputs["Base Color"])
    me.materials.append(m)
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o)
    o.location = STA[st]
    return o


def suu11(t):
    from math import cos, pi, sin
    _n, L, D, _l, at, _a, P = t[:7]
    R, v, f, uv, q = D / 2, [], [], [], build_stores.rows(P)
    for a, r in q:
        for i in range(33): v.append((at * L - a * L, r * R * sin(2 * pi * i / 32), -R - r * R * cos(2 * pi * i / 32))); uv.append((.002 + .996 * a, i / 32))
    f = [(k * 33 + i, k * 33 + i + 1, k * 33 + i + 34, k * 33 + i + 33) for k in range(len(q) - 1) for i in range(32)]
    for i in range(6): gpu2a.tube(v, f, uv, at * L + .08, at * L - .05, .045 * sin(2 * pi * i / 6), -R - .045 * cos(2 * pi * i / 6), .0095, 8, (.993, .03))
    return v, f, uv


def fire_at(arm, k):
    """accende la forma k; None = spenta. Torna i punti di volata"""
    pts = []
    for o in bpy.data.objects:
        if o.name.startswith("Flash_"):
            mine = o.name.startswith("Flash_Gun") == (arm == "m60")
            n = int(o.name[-1])
            j = (k + (hash_of(o.name) if arm == "m60" else 0)) % 8 if k is not None else -1        # le quattro canne non vanno in fila
            o.hide_render = o.hide_viewport = not (mine and n == j)
    return pts


def hash_of(name): return {"Gun_L_1": 0, "Gun_L_2": 3, "Gun_R_1": 5, "Gun_R_2": 6}[name[6:13]]


def shoot(arm, tag, view, night, k, at, power):
    pos, tgt, lens = view
    sc.view_settings.exposure = 0
    sun.data.energy, sky.inputs["Strength"].default_value = (.05, .012) if night else (4.5, .9)
    fire_at(arm, k)
    lamps = []
    for p in at if k is not None else ():
        l = bpy.data.lights.new("lampo", 'POINT'); l.energy, l.color, l.shadow_soft_size = power, (1, .55, .2), .05
        o = bpy.data.objects.new("lampo", l); sc.collection.objects.link(o); o.location = Vector(p) + Vector((.25, 0, 0)); lamps.append(o)
    cam.location, cam.data.lens = pos, lens
    cam.rotation_euler = (Vector(tgt) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler()
    sc.render.resolution_x, sc.render.resolution_y = 1280, 720
    sc.render.filepath = os.path.join(OUT, "vampa_%s_%s%s.png" % (arm, "notte" if night else "giorno", tag))
    bpy.ops.render.render(write_still=True)
    for o in lamps: bpy.data.objects.remove(o)


for arm in ARMS:
    if arm == "m60":
        at = [bpy.data.objects["CONN_" + g].location[:] for g in muzzle_flash.GUN_ARGS]
        views = {"": ((3.6, 3.4, -.75), (1.15, .75, -.84), 55), "_fronte": ((6.0, 1.4, -1.0), (1.0, .0, -.75), 55)}
        power = .35
    else:
        name, kind = {"suu11": ("ov10_suu11", "m134"), "gpu2": ("ov10_gpu2a", "m197")}[arm]
        t = next(t for t in build_stores.TANKS if t[0] == name)
        muzzle = (t[4] * t[1] + .09, 0, -t[2] / 2) if arm == "suu11" else gpu2a.MUZZLE_POS
        muzzle_flash.images()
        at, pods = [], []
        for st in STA:
            pods.append(pod(name, st))
            p = Vector(STA[st]) + Vector(muzzle)
            muzzle_flash.add(kind, "%s_%d" % (name, st), p, muzzle_flash.POD_ARG)
            at.append(p[:])
        x = at[0][0]
        views = {"": ((x + 2.6, 3.6, -1.2), (x - .15, .3, -1.25), 45), "_fronte": ((x + 4.6, 1.5, -1.5), (x, 0, -1.1), 50)}
        power = 2.5
    for tag, v in views.items():
        for night in (False, True):
            shoot(arm, tag, v, night, 2, at, power)
    if arm != "m60":
        for o in pods + [o for o in bpy.data.objects if o.name.startswith("Flash_ov10")]: bpy.data.objects.remove(o)
