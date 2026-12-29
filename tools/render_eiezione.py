"""La scena dell'eiezione ricostruita dagli EDM ESPORTATI (edm_anim.py), non dal .blend: aereo, vetri che volano, sedili in volo, uomini col paracadute, ognuno coi suoi argomenti.
Facce di spalle trasparenti, come in DCS: una normale rovescia si vede subito. Serve a guardare insieme pezzi che nascono da script diversi.
    blender -b -t 4 --python tools/render_eiezione.py -- --out=C:/.../cartella [--shapes=C:/.../Shapes] [--scene=volo,pilota,osservatore]
Moto del sedile: STIMA (13 g lungo lo schienale, aereo a 100 nodi), solo per il render; in DCS lo muove il gioco."""
import os, sys
import bpy
import numpy as np
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from edm_anim import Edm
ROOT = os.path.normpath(os.path.join(HERE, ".."))
opt = lambda k, d: next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--%s=" % k)), d)
OUT, SH, OWN = opt("out", bpy.app.tempdir), opt("shapes", os.path.join(ROOT, "mod", "OV-10D", "Shapes")), os.path.join(ROOT, "mod", "OV-10D", "Shapes")
TEX = os.path.join(ROOT, "blender", "textures")
SEAT = {"front": ("ov10_seat_pilot", (2.70, -.10, 0), (-4.0, 15, -.4), 440, 50), "rear": ("ov10_seat_observer", (1.45, 0, 0), (-3.9, 14.5, .4), 441, 472)}
for o in list(bpy.data.objects): bpy.data.objects.remove(o)


def names(e, i):
    o = []
    while i >= 0:
        o.append(e.L[i]["name"]); i = e.par[i]
    return " ".join(o)


def material(name, tex=None, color=(.2, .22, .18, 1), alpha=1.0):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value, b.inputs["Base Color"].default_value = .7, color
    if tex:
        t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(os.path.join(TEX, tex + ".png"), check_existing=True)
        nt.links.new(t.outputs[0], b.inputs["Base Color"])
    g, mix, tr = (nt.nodes.new("ShaderNode" + k) for k in ("NewGeometry", "MixShader", "BsdfTransparent"))
    cull = nt.nodes.new("ShaderNodeMath"); cull.operation = 'MAXIMUM'; cull.inputs[1].default_value = 1 - alpha
    nt.links.new(g.outputs["Backfacing"], cull.inputs[0]); nt.links.new(cull.outputs[0], mix.inputs[0])
    nt.links.new(b.outputs[0], mix.inputs[1]); nt.links.new(tr.outputs[0], mix.inputs[2]); nt.links.new(mix.outputs[0], nt.nodes["Material Output"].inputs[0])
    return m


def add(e, args, at=(0, 0, 0), pick=lambda n: True, mat=None):
    """triangoli visibili con questi argomenti (nei nostri modelli la lunghezza del vertice dice il materiale: uomo 19, sedile 15, vela 13 o 9) -> oggetti Blender (X avanti, Y a sinistra, Z su)"""
    for p in e.parts:
        if not isinstance(p, dict): continue
        V, I = p["V"], p["I"]; st = V.shape[1]
        uv = V[:, 13:15] if st >= 15 else V[:, 7:9]
        runs = []
        if p["k"] == "RenderNode":
            for nd, ix in e.runs(p):
                n = names(e, nd)
                if e.visible(nd, args) and pick(n):
                    runs.append(((np.c_[V[:, :3], np.ones(len(V))] @ e.world(nd, args).T)[:, :3], ix, n))
        else:
            P = e.points(p, args)
            if len(P): runs.append((P, I, names(e, p["par"][0])))
        for P, ix, n in runs:
            ix = ix.reshape(-1, 3); u, inv = np.unique(ix, return_inverse=True); Q = P[u] + np.array(at)
            me = bpy.data.meshes.new("m"); me.from_pydata(np.c_[Q[:, 0], -Q[:, 2], Q[:, 1]].tolist(), [], inv.reshape(-1, 3).tolist())
            lay = me.uv_layers.new(name="UVMap"); lay.data.foreach_set("uv", np.c_[uv[u, 0], -uv[u, 1]][inv.reshape(-1)].astype(np.float32).ravel())
            me.materials.append(mat(n) if mat else material(*{19: ("OV10_Pilot", "ov10d_pilot_diff"), 15: ("OV10_Seat_ej", "ov10d_seat_diff")}.get(st, ("OV10_Parachute", "ov10_parachute_diff"))))
            o = bpy.data.objects.new("x_" + n.split()[0] if n.strip() else "x", me); bpy.context.scene.collection.objects.link(o)
            me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))


def paint(n):
    if "CanopyBreak" in n: return material("rotto", None, (.8, .9, .9, 1), .55)
    if "CanopyTop" in n or "Canopy " in n + " " and "Frame" not in n: return material("vetro", None, (.5, .7, .75, 1), .18)
    if "CanopyFrame" in n or "CanopyDoor" in n: return material("telaio", None, (.07, .07, .08, 1))
    if "Seat" in n: return material("OV10_Seat_ej", "ov10d_seat_diff")
    if "Pilot" in n: return material("OV10_Pilot", "ov10d_pilot_diff")
    return material("aereo", None, (.16, .18, .12, 1))


sc = bpy.context.scene
sc.render.engine, sc.cycles.device, sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.transparent_max_bounces = 'CYCLES', 'CPU', 24, True, 32
sc.render.threads_mode, sc.render.threads = 'FIXED', 4
sc.view_settings.view_transform = 'Standard'
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value, w.node_tree.nodes["Background"].inputs[1].default_value = (.45, .58, .75, 1), .8
sun = bpy.data.objects.new("sole", bpy.data.lights.new("sole", 'SUN')); sc.collection.objects.link(sun); sun.data.energy, sun.rotation_euler = 3.2, (.7, .35, 1.9)
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam


def shoot(name, pos, tgt, lens, size=(1100, 750)):
    cam.location, cam.data.lens = pos, lens
    cam.rotation_euler = (Vector(tgt) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler()
    sc.render.resolution_x, sc.render.resolution_y = size
    sc.render.filepath = os.path.join(OUT, name + ".png"); bpy.ops.render.render(write_still=True)


def wipe():
    for o in [o for o in bpy.data.objects if o.type == 'MESH']:
        me = o.data; bpy.data.objects.remove(o); bpy.data.meshes.remove(me)


def path(speed, t):
    """posizione del sedile rispetto all'aereo dopo t secondi: 13 g per 0.1 s lungo la direzione d'uscita, poi libero, con la resistenza dell'aria"""
    d = np.array(speed, float); d /= np.linalg.norm(d)
    p, v = np.zeros(3), np.zeros(3)
    for _ in range(int(round(t / .001))):
        k = _ * .001
        v = v + ((d * 130 if k < .1 else np.zeros(3)) + np.array((-9.0 if k > .05 else 0, -9.81 if k > .1 else 0, 0))) * .001
        p = p + v * .001
    return p


want = opt("scene", "volo,pilota,osservatore").split(",")
air = Edm(os.path.join(SH, "ov10d_open.edm")) if {"volo", "pilota", "osservatore"} & set(want) else None
near = lambda n: not any(k in n for k in ("Prop", "Stabilizer", "Lamp", "Gear", "Wheel", "v_Off", "Inner", "Stump", "Flat"))
for tag in ("front", "rear"):
    if {"front": "pilota", "rear": "osservatore"}[tag] not in want: continue
    name, pos, sp, brk, body = SEAT[tag]
    e = Edm(os.path.join(OWN, name + ".edm"))
    for t in (.0, .06, .09, .13, .18):
        wipe()
        args = {body: 1, brk: 0 if t < .06 else (t - .05) / .9}
        if tag == "front": args.update({472: 1, 441: 1})                          # l'osservatore e' gia' fuori
        add(air, args, pick=near, mat=paint)
        add(e, {}, np.array(pos) + path(sp, t))
        shoot("%s_%03d" % ({"front": "pilota", "rear": "osservatore"}[tag], t * 1000), (7.2, 5.2, 3.2) if tag == "front" else (6.0, 5.4, 3.2), (2.2 if tag == "front" else 1.0, 0, .9), 42)
